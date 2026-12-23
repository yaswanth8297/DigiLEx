"""Document upload, listing, detail, update, and deletion routes (FR3, FR4, FR5, FR14, FR15)."""

import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_current_user, get_llm, get_storage
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.jobs.runner import run_document_job
from app.models import Analysis, Clause, Document, Job, User
from app.schemas.analysis import (
    DISCLAIMER_BY_LANG,
    AnalysisResponse,
    ClauseResponse,
    DocumentSummary,
    OutputLanguage,
    ReadingLevel,
    StructuredFields,
)
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentListItem,
    DocumentUpdateRequest,
    DocumentUploadResponse,
    JobSummary,
)
from app.services.analysis import (
    get_latest_analysis,
    get_pii_mapping,
    normalize_output_language,
    restore_pii_in_value,
    run_and_persist_analysis,
    sort_clauses_by_risk,
)
from app.services.llm import LLMError, LLMProvider
from app.services.ocr import LOW_CONFIDENCE_THRESHOLD
from app.services.storage import StorageError, StorageService
from app.services.uploads import read_and_validate_upload

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])

# If a worker restarts, sleeps, or is OOM-killed mid-job (e.g. free-tier Render),
# mark orphaned jobs failed instead of spinning in "processing" forever.
STALE_JOB_SECONDS = 300


def _fail_stale_job_if_needed(db: Session, document: Document, job: Job | None) -> Job | None:
    if job is None or job.status not in {"queued", "running"}:
        return job
    updated_at = job.updated_at
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=UTC)
    if datetime.now(UTC) - updated_at < timedelta(seconds=STALE_JOB_SECONDS):
        return job
    job.step = "failed"
    job.status = "failed"
    job.error = "Processing timed out. Please re-upload or try again."
    job.updated_at = datetime.now(UTC)
    document.status = "failed"
    db.add(job)
    db.add(document)
    db.commit()
    db.refresh(job)
    db.refresh(document)
    return job


def _has_ocr_warning(ocr_confidence: float | None) -> bool:
    return ocr_confidence is not None and ocr_confidence < LOW_CONFIDENCE_THRESHOLD


def _latest_job_for_document(db: Session, document_id: str) -> JobSummary | None:
    job = db.scalar(
        select(Job)
        .where(Job.document_id == document_id)
        .order_by(desc(Job.updated_at))
        .limit(1)
    )
    if job is None:
        return None
    document = db.get(Document, document_id)
    if document is not None:
        job = _fail_stale_job_if_needed(db, document, job)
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
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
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
    background_tasks.add_task(
        run_document_job,
        job.id,
        document.id,
        bound_factory,
        storage,
        llm_provider,
    )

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
        _build_list_item(db, doc)
        for doc in documents
    ]


def _build_list_item(db: Session, doc: Document) -> DocumentListItem:
    latest_job = _latest_job_for_document(db, doc.id)
    return DocumentListItem(
        id=doc.id,
        title=doc.title,
        doc_type=doc.doc_type,
        language=doc.language,
        case_id=doc.case_id,
        status=doc.status,
        ocr_confidence=doc.ocr_confidence,
        ocr_warning=_has_ocr_warning(doc.ocr_confidence),
        created_at=doc.created_at,
        latest_job=latest_job,
    )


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
    latest_job = _latest_job_for_document(db, document.id)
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
        ocr_warning=_has_ocr_warning(document.ocr_confidence),
        created_at=document.created_at,
        latest_job=latest_job,
        download_url=download_url,
    )


@router.patch("/{document_id}", response_model=DocumentListItem)
def update_document(
    document_id: str,
    payload: DocumentUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DocumentListItem:
    """Update editable document metadata such as corrected language (FR5)."""
    document = _get_owned_document(db, document_id, current_user.id)
    if payload.title is not None and payload.title.strip():
        document.title = payload.title.strip()[:255]
    if payload.language is not None:
        document.language = payload.language
    if payload.doc_type is not None:
        document.doc_type = payload.doc_type.strip()[:64] or None

    db.add(document)
    db.commit()
    db.refresh(document)
    return DocumentListItem(
        id=document.id,
        title=document.title,
        doc_type=document.doc_type,
        language=document.language,
        case_id=document.case_id,
        status=document.status,
        ocr_confidence=document.ocr_confidence,
        ocr_warning=_has_ocr_warning(document.ocr_confidence),
        created_at=document.created_at,
        latest_job=_latest_job_for_document(db, document.id),
    )


def _build_clause_responses(
    db: Session,
    document_id: str,
    analysis: Analysis | None,
    pii_mapping: dict[str, str],
    sort_mode: Literal["risk", "order"] = "risk",
) -> list[ClauseResponse]:
    clauses = list(
        db.scalars(
            select(Clause)
            .where(Clause.document_id == document_id)
            .order_by(Clause.page_no, Clause.id)
        ).all()
    )

    localized_risks: dict[str, dict[str, str]] = {}
    if analysis is not None and isinstance(analysis.fields_json, dict):
        meta = analysis.fields_json.get("_meta")
        if isinstance(meta, dict):
            for entry in meta.get("clause_risks", []):
                if isinstance(entry, dict) and entry.get("clause_no"):
                    localized_risks[str(entry["clause_no"])] = entry

    items: list[ClauseResponse] = []
    for clause in clauses:
        localized = localized_risks.get(clause.clause_no)
        risk_level = localized.get("risk_level") if localized else clause.risk_level
        risk_reason = localized.get("risk_reason") if localized else clause.risk_reason
        summary = localized.get("summary") if localized else clause.summary
        items.append(
            ClauseResponse(
                id=clause.id,
                page_no=clause.page_no,
                clause_no=clause.clause_no,
                text=clause.text,
                risk_level=risk_level,
                risk_reason=restore_pii_in_value(risk_reason, pii_mapping),
                summary=restore_pii_in_value(summary, pii_mapping),
            )
        )

    if sort_mode == "risk":
        return sort_clauses_by_risk(items)
    return items


@router.get("/{document_id}/analysis", response_model=AnalysisResponse)
def get_document_analysis(
    document_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
    lang: Annotated[OutputLanguage | None, Query()] = None,
    reading_level: Annotated[ReadingLevel, Query()] = "simple",
) -> AnalysisResponse:
    """Return summary, structured fields, and red-first clause risks in English or Telugu."""
    document = _get_owned_document(db, document_id, current_user.id)
    target_lang = normalize_output_language(lang, fallback=current_user.language)
    analysis = get_latest_analysis(db, document.id, target_lang)

    if analysis is None:
        if not llm_provider.is_enabled:
            raise AppError(
                status_code=503,
                code="LLM_UNAVAILABLE",
                message="AI analysis is not available because no LLM provider is configured",
            )
        try:
            analysis = run_and_persist_analysis(
                db=db,
                document=document,
                output_language=target_lang,
                provider=llm_provider,
                reading_level=reading_level,
            )
        except LLMError as exc:
            logger.error("On-demand analysis failed: %s", type(exc).__name__)
            raise AppError(
                status_code=502,
                code="LLM_ERROR",
                message="Could not generate analysis right now. Please retry shortly.",
            ) from exc

    pii_mapping = get_pii_mapping(db, document.id)
    raw_fields = dict(analysis.fields_json or {})
    meta = raw_fields.pop("_meta", {}) if isinstance(raw_fields.get("_meta"), dict) else {}

    summary_data = restore_pii_in_value(dict(analysis.summary_json or {}), pii_mapping)
    fields_data = restore_pii_in_value(raw_fields, pii_mapping)
    disclaimer = DISCLAIMER_BY_LANG[target_lang]
    summary_data["disclaimer"] = disclaimer

    clause_items = _build_clause_responses(
        db=db,
        document_id=document.id,
        analysis=analysis,
        pii_mapping=pii_mapping,
        sort_mode="risk",
    )

    return AnalysisResponse(
        document_id=document.id,
        language=target_lang,
        model=analysis.model,
        created_at=analysis.created_at,
        summary_status=meta.get("summary_status", "ok"),
        fields_status=meta.get("fields_status", "ok"),
        risks_status=meta.get("risks_status", "ok"),
        summary=DocumentSummary.model_validate(summary_data),
        fields=StructuredFields.model_validate(fields_data),
        clauses=clause_items,
        red_clause_count=sum(1 for c in clause_items if c.risk_level == "red"),
        yellow_clause_count=sum(1 for c in clause_items if c.risk_level == "yellow"),
        green_clause_count=sum(1 for c in clause_items if c.risk_level == "green"),
        disclaimer=disclaimer,
    )


@router.get("/{document_id}/clauses", response_model=list[ClauseResponse])
def get_document_clauses(
    document_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    lang: Annotated[OutputLanguage | None, Query()] = None,
    sort: Annotated[Literal["risk", "order"], Query()] = "risk",
) -> list[ClauseResponse]:
    """Return segmented clauses with risk levels and reasons (red first by default)."""
    document = _get_owned_document(db, document_id, current_user.id)
    target_lang = normalize_output_language(lang, fallback=current_user.language)
    analysis = get_latest_analysis(db, document.id, target_lang)
    pii_mapping = get_pii_mapping(db, document.id)
    return _build_clause_responses(
        db=db,
        document_id=document.id,
        analysis=analysis,
        pii_mapping=pii_mapping,
        sort_mode=sort,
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
