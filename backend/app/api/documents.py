"""Document upload, listing, detail, and deletion routes (FR3, FR14, FR15)."""

import logging
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Response, UploadFile
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_current_user, get_storage
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.jobs.runner import run_document_job
from app.models import Document, Job, User
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentListItem,
    DocumentUploadResponse,
    JobSummary,
)
from app.services.storage import StorageError, StorageService
from app.services.uploads import read_and_validate_upload

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])


def _latest_job_for_document(db: Session, document_id: str) -> JobSummary | None:
    job = db.scalar(
        select(Job)
        .where(Job.document_id == document_id)
        .order_by(desc(Job.updated_at))
        .limit(1)
    )
    if job is None:
        return None
    return JobSummary.model_validate(job)


def _get_owned_document(db: Session, document_id: str, user_id: str) -> Document:
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.user_id == user_id)
    )
    if document is None:
        raise AppError(status_code=404, code="DOCUMENT_NOT_FOUND", message="Document not found")
    return document


@router.post("", response_model=DocumentUploadResponse, status_code=202)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: Annotated[UploadFile, File(...)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    storage: Annotated[StorageService, Depends(get_storage)],
    title: Annotated[str | None, Form()] = None,
    doc_type: Annotated[str | None, Form()] = None,
    case_id: Annotated[str | None, Form()] = None,
    language: Annotated[str | None, Form()] = None,
) -> DocumentUploadResponse:
    """Validate and store a document, enqueue a processing job, and return HTTP 202."""
    validated = await read_and_validate_upload(
        upload=file,
        max_bytes=settings.max_upload_bytes,
        override_title=title,
    )

    document_id = str(uuid4())
    object_key = f"users/{current_user.id}/documents/{document_id}{validated.extension}"

    try:
        storage.put_object(object_key, validated.data, validated.content_type)
    except StorageError as exc:
        logger.error("Failed to persist uploaded document: %s", type(exc).__name__)
        raise AppError(
            status_code=500,
            code="STORAGE_ERROR",
            message="Failed to store uploaded file",
        ) from exc

    doc_language = (language or current_user.language or "en").strip()[:16]
    document = Document(
        id=document_id,
        user_id=current_user.id,
        title=validated.safe_title,
        doc_type=doc_type.strip()[:64] if doc_type else None,
        language=doc_language,
        case_id=case_id.strip()[:128] if case_id else None,
        file_path=object_key,
        status="uploaded",
    )
    job = Job(
        id=str(uuid4()),
        document_id=document_id,
        step="queued",
        status="queued",
    )
    db.add(document)
    db.add(job)
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        try:
            storage.delete_object(object_key)
        except StorageError:
            logger.error("Failed to clean up stored file after DB error")
        raise AppError(
            status_code=500,
            code="INTERNAL_ERROR",
            message="Failed to save document metadata",
        ) from exc

    bound_factory = sessionmaker(bind=db.get_bind(), autoflush=False, expire_on_commit=False)
    background_tasks.add_task(run_document_job, job.id, document.id, bound_factory)

    return DocumentUploadResponse(
        id=document.id,
        document_id=document.id,
        job_id=job.id,
        title=document.title,
        status=document.status,
    )


@router.get("", response_model=list[DocumentListItem])
def list_documents(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[DocumentListItem]:
    """List documents owned by the authenticated user, newest first."""
    documents = list(
        db.scalars(
            select(Document)
            .where(Document.user_id == current_user.id)
            .order_by(desc(Document.created_at))
        ).all()
    )
    return [
        DocumentListItem(
            id=doc.id,
            title=doc.title,
            doc_type=doc.doc_type,
            language=doc.language,
            case_id=doc.case_id,
            status=doc.status,
            ocr_confidence=doc.ocr_confidence,
            created_at=doc.created_at,
            latest_job=_latest_job_for_document(db, doc.id),
        )
        for doc in documents
    ]


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(
    document_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    storage: Annotated[StorageService, Depends(get_storage)],
) -> DocumentDetailResponse:
    """Return metadata, latest job status, and a signed URL for an owned document."""
    document = _get_owned_document(db, document_id, current_user.id)
    download_url = storage.get_signed_url(
        document.file_path,
        expires_in_seconds=settings.signed_url_expire_seconds,
    )
    return DocumentDetailResponse(
        id=document.id,
        title=document.title,
        doc_type=document.doc_type,
        language=document.language,
        case_id=document.case_id,
        status=document.status,
        ocr_confidence=document.ocr_confidence,
        created_at=document.created_at,
        latest_job=_latest_job_for_document(db, document.id),
        download_url=download_url,
    )


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[StorageService, Depends(get_storage)],
) -> Response:
    """Delete an owned document, its stored file, and all related database rows."""
    document = _get_owned_document(db, document_id, current_user.id)
    try:
        storage.delete_object(document.file_path)
    except StorageError:
        logger.error("Failed to remove stored file during document deletion")

    db.delete(document)
    db.commit()
    return Response(status_code=204)
