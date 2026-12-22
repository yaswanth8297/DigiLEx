"""Document comparison (FR24) and case timeline (FR25) API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_llm
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import ai_rate_limiter
from app.models import Document, User
from app.schemas.compare import CaseTimelineResponse, CompareRequest, CompareResponse
from app.services.analysis import normalize_output_language
from app.services.compare import compare_documents
from app.services.llm import LLMProvider
from app.services.timeline import build_case_timeline

router = APIRouter(tags=["compare-timeline"])


def _get_owned_document(db: Session, document_id: str, user_id: str) -> Document:
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.user_id == user_id)
    )
    if document is None:
        raise AppError(status_code=404, code="DOCUMENT_NOT_FOUND", message="Document not found")
    return document


@router.post("/compare", response_model=CompareResponse)
def compare_two_documents(
    payload: CompareRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
) -> CompareResponse:
    """Compare two owned documents and return added, removed, and changed clauses (FR24)."""
    allowed, retry_after = ai_rate_limiter.check_and_record(
        key=f"ai:{current_user.id}",
        limit=settings.ai_rate_limit_per_minute,
        window_seconds=60.0,
    )
    if not allowed:
        raise AppError(
            status_code=429,
            code="RATE_LIMITED",
            message=f"Too many AI requests. Please retry in {retry_after} seconds.",
        )
    if payload.document_a_id == payload.document_b_id:
        raise AppError(
            status_code=400,
            code="SAME_DOCUMENT",
            message="Choose two different documents to compare",
        )
    doc_a = _get_owned_document(db, payload.document_a_id, current_user.id)
    doc_b = _get_owned_document(db, payload.document_b_id, current_user.id)
    target_lang = normalize_output_language(payload.lang, fallback=current_user.language)
    return compare_documents(
        db=db,
        doc_a=doc_a,
        doc_b=doc_b,
        output_language=target_lang,
        llm_provider=llm_provider,
    )


@router.get("/cases/{case_id}/timeline", response_model=CaseTimelineResponse)
def get_case_timeline(
    case_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseTimelineResponse:
    """Return chronological documents and deadlines for one owned case tag (FR25)."""
    result = build_case_timeline(db=db, user_id=current_user.id, case_id=case_id)
    if result is None:
        raise AppError(status_code=404, code="CASE_NOT_FOUND", message="Case not found")
    return result
