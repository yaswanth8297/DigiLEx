"""Verified-lawyer workspace routes: profile, cases, sub-resources, hearings, law search (R5).

Every route requires `require_verified_lawyer`. Lawyers can access only their own cases;
any attempt to read or modify another lawyer's case returns 404 (never 403).
"""

import logging
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_embeddings, get_llm, get_storage, require_verified_lawyer
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import ai_rate_limiter
from app.jobs.runner import run_document_job
from app.models import (
    Case,
    CaseAuthority,
    CaseEvidence,
    CaseNote,
    CaseTask,
    Clause,
    Deadline,
    Document,
    Hearing,
    Job,
    LawChunk,
    LawyerProfile,
    Message,
    User,
)
from app.schemas.chat import CitationSource
from app.schemas.compare import CompareResponse
from app.schemas.document import DocumentListItem, DocumentUploadResponse, JobSummary
from app.schemas.lawyer import (
    CaseAuthorityCreateRequest,
    CaseAuthorityResponse,
    CaseBriefData,
    CaseBriefGenerateRequest,
    CaseBriefPatchRequest,
    CaseBriefResponse,
    CaseChatAnswerResponse,
    CaseChatHistoryResponse,
    CaseChatMessageItem,
    CaseChatRequest,
    CaseCompareRequest,
    CaseCreateRequest,
    CaseEvidenceCreateRequest,
    CaseEvidenceResponse,
    CaseEvidenceUpdateRequest,
    CaseExportResponse,
    CaseListResponse,
    CaseNoteCreateRequest,
    CaseNoteResponse,
    CaseNoteUpdateRequest,
    CaseResponse,
    CaseTaskCreateRequest,
    CaseTaskResponse,
    CaseTaskUpdateRequest,
    CaseUpdateRequest,
    ClauseViewMode,
    HearingCreateRequest,
    HearingResponse,
    HearingUpdateRequest,
    LawSearchResultItem,
    LawyerClauseItem,
    LawyerClausesResponse,
    LawyerDashboardResponse,
    LawyerDraftRequest,
    LawyerDraftResponse,
    LawyerProfileResponse,
    LawyerProfileUpdateRequest,
    LawyerTimelineEvent,
    LawyerTimelineResponse,
    LinkDocumentRequest,
)
from app.services.analysis import normalize_output_language
from app.services.case_brief import (
    BRIEF_DISCLAIMER_BY_LANG,
    case_brief_to_response,
    generate_case_brief,
    get_latest_case_brief,
    mark_case_brief_stale,
)
from app.services.chat import answer_case_question
from app.services.clauses import extract_section_references, format_clause_wording
from app.services.compare import compare_documents
from app.services.embeddings import EmbeddingProvider, cosine_similarity
from app.services.lawyer_drafts import generate_lawyer_draft
from app.services.llm import LLMError, LLMProvider
from app.services.llm_usage import llm_usage_context
from app.services.ocr import LOW_CONFIDENCE_THRESHOLD
from app.services.storage import StorageError, StorageService
from app.services.timeline import build_case_timeline
from app.services.uploads import read_and_validate_upload

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/lawyer", tags=["lawyer"])

_FILING_DOC_TYPES = frozenset({"legal_notice", "court_order", "fir", "petition", "filing"})


def _get_owned_case(db: Session, case_id: str, owner_id: str) -> Case:
    case = db.scalar(select(Case).where(Case.id == case_id, Case.owner_id == owner_id))
    if case is None:
        raise AppError(status_code=404, code="CASE_NOT_FOUND", message="Case not found")
    return case


def _compute_reminder_times(hearing_date: date, offsets: list[int]) -> list[datetime]:
    unique_offsets = sorted({int(o) for o in offsets if int(o) >= 0}, reverse=True)
    return [
        datetime.combine(hearing_date - timedelta(days=offset), time(9, 0), tzinfo=UTC)
        for offset in unique_offsets
    ]


def _hearing_to_response(hearing: Hearing, case_title: str | None = None) -> HearingResponse:
    offsets = [int(x) for x in (hearing.reminder_offsets_days or [7, 1, 0])]
    return HearingResponse(
        id=hearing.id,
        case_id=hearing.case_id,
        case_title=case_title,
        hearing_date=hearing.hearing_date,
        stage=hearing.stage,
        outcome=hearing.outcome,
        next_date=hearing.next_date,
        notes=hearing.notes,
        reminder_offsets_days=offsets,
        reminder_times=_compute_reminder_times(hearing.hearing_date, offsets),
    )


def _case_to_response(db: Session, case: Case) -> CaseResponse:
    doc_count = int(
        db.scalar(
            select(func.count(Document.id)).where(
                Document.user_id == case.owner_id,
                Document.case_ref == case.id,
            )
        )
        or 0
    )
    today = date.today()
    next_h = db.scalar(
        select(func.min(Hearing.hearing_date)).where(
            Hearing.case_id == case.id,
            Hearing.hearing_date >= today,
        )
    )
    return CaseResponse(
        id=case.id,
        owner_id=case.owner_id,
        title=case.title,
        case_number=case.case_number,
        court=case.court,
        case_type=case.case_type,
        stage=case.stage,
        client_name=case.client_name,
        opposite_party=case.opposite_party,
        status=case.status,
        tags=list(case.tags or []),
        created_at=case.created_at,
        document_count=doc_count,
        next_hearing_date=next_h,
    )


# ---- Profile ----


@router.get("/profile", response_model=LawyerProfileResponse)
def get_lawyer_profile(
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> LawyerProfileResponse:
    """Return the verified lawyer's Bar Council profile (L1)."""
    profile = db.get(LawyerProfile, lawyer.id)
    if profile is None:
        raise AppError(status_code=404, code="LAWYER_PROFILE_NOT_FOUND", message="Profile missing")
    return LawyerProfileResponse(
        user_id=profile.user_id,
        full_name=profile.full_name,
        enrolment_no=profile.enrolment_no,
        state_bar_council=profile.state_bar_council,
        practice_areas=list(profile.practice_areas or []),
        courts=list(profile.courts or []),
        languages=list(profile.languages or []),
        verification_status=profile.verification_status,
        verified_at=profile.verified_at,
        rejection_reason=profile.rejection_reason,
    )


@router.patch("/profile", response_model=LawyerProfileResponse)
def update_lawyer_profile(
    payload: LawyerProfileUpdateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> LawyerProfileResponse:
    """Update editable lawyer profile fields without changing verification status (L1)."""
    profile = db.get(LawyerProfile, lawyer.id)
    if profile is None:
        raise AppError(status_code=404, code="LAWYER_PROFILE_NOT_FOUND", message="Profile missing")
    if payload.full_name is not None:
        profile.full_name = payload.full_name.strip()
    if payload.state_bar_council is not None:
        profile.state_bar_council = payload.state_bar_council.strip()
    if payload.practice_areas is not None:
        profile.practice_areas = [x.strip() for x in payload.practice_areas if x.strip()][:20]
    if payload.courts is not None:
        profile.courts = [x.strip() for x in payload.courts if x.strip()][:20]
    if payload.languages is not None:
        profile.languages = [x.strip() for x in payload.languages if x.strip()][:10]
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return LawyerProfileResponse(
        user_id=profile.user_id,
        full_name=profile.full_name,
        enrolment_no=profile.enrolment_no,
        state_bar_council=profile.state_bar_council,
        practice_areas=list(profile.practice_areas or []),
        courts=list(profile.courts or []),
        languages=list(profile.languages or []),
        verification_status=profile.verification_status,
        verified_at=profile.verified_at,
        rejection_reason=profile.rejection_reason,
    )


# ---- Dashboard, Upcoming Hearings & Law Search ----


@router.get("/dashboard", response_model=LawyerDashboardResponse)
def lawyer_dashboard(
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> LawyerDashboardResponse:
    """Return operational counts for the verified lawyer's dashboard (L2, L5, L9)."""
    today = date.today()
    week_end = today + timedelta(days=7)

    open_cases = int(
        db.scalar(
            select(func.count(Case.id)).where(Case.owner_id == lawyer.id, Case.status == "open")
        )
        or 0
    )
    hearings_this_week = int(
        db.scalar(
            select(func.count(Hearing.id))
            .join(Case, Case.id == Hearing.case_id)
            .where(
                Case.owner_id == lawyer.id,
                Hearing.hearing_date >= today,
                Hearing.hearing_date <= week_end,
            )
        )
        or 0
    )
    overdue_tasks = int(
        db.scalar(
            select(func.count(CaseTask.id))
            .join(Case, Case.id == CaseTask.case_id)
            .where(
                Case.owner_id == lawyer.id,
                CaseTask.done.is_(False),
                CaseTask.due_date.is_not(None),
                CaseTask.due_date < today,
            )
        )
        or 0
    )
    docs_processing = int(
        db.scalar(
            select(func.count(Document.id)).where(
                Document.user_id == lawyer.id,
                Document.status.in_(("uploaded", "processing")),
            )
        )
        or 0
    )
    return LawyerDashboardResponse(
        open_cases=open_cases,
        hearings_this_week=hearings_this_week,
        overdue_tasks=overdue_tasks,
        documents_processing=docs_processing,
    )


@router.get("/hearings/upcoming", response_model=list[HearingResponse])
def upcoming_hearings(
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    days: Annotated[int, Query(ge=1, le=90)] = 30,
) -> list[HearingResponse]:
    """List upcoming hearings across all owned cases for the next N days (default 30) (L5)."""
    today = date.today()
    cutoff = today + timedelta(days=days)
    rows = db.execute(
        select(Hearing, Case.title)
        .join(Case, Case.id == Hearing.case_id)
        .where(
            Case.owner_id == lawyer.id,
            Hearing.hearing_date >= today,
            Hearing.hearing_date <= cutoff,
        )
        .order_by(asc(Hearing.hearing_date))
    ).all()
    return [_hearing_to_response(hearing, case_title=title) for hearing, title in rows]


@router.get("/search/law", response_model=list[LawSearchResultItem])
def search_law_corpus(
    _lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    embedding_provider: Annotated[EmbeddingProvider, Depends(get_embeddings)],
    q: Annotated[str, Query(min_length=1, max_length=300)],
    section: Annotated[str | None, Query(max_length=128)] = None,
    limit: Annotated[int, Query(ge=1, le=30)] = 10,
) -> list[LawSearchResultItem]:
    """Hybrid keyword + section + vector search over the shared law corpus (L10)."""
    query_vec = embedding_provider.embed_query(q.strip())
    stmt = select(LawChunk)
    if section and section.strip():
        stmt = stmt.where(func.lower(LawChunk.section).like(f"%{section.strip().lower()}%"))

    rows = list(db.scalars(stmt).all())
    if not rows:
        return []

    tokens = {tok for tok in q.lower().split() if len(tok) >= 2}
    scored: list[tuple[float, LawChunk]] = []
    for row in rows:
        haystack = f"{row.law_name} {row.section} {row.text}".lower()
        kw_hits = sum(1 for tok in tokens if tok in haystack)
        kw_score = kw_hits / max(1, len(tokens))
        vec_score = cosine_similarity(query_vec, row.embedding)
        combined = (0.55 * kw_score) + (0.45 * max(0.0, vec_score))
        if section and section.strip().lower() in row.section.lower():
            combined += 0.25
        if kw_score > 0 or vec_score >= 0.12 or section:
            scored.append((round(combined, 4), row))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        LawSearchResultItem(
            law_chunk_id=row.id,
            law_name=row.law_name,
            section=row.section,
            text=row.text,
            source_url=row.source_url,
            score=score,
        )
        for score, row in scored[:limit]
    ]


# ---- Cases CRUD ----


@router.post("/cases", response_model=CaseResponse, status_code=201)
def create_case(
    payload: CaseCreateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseResponse:
    """Create a new case workspace owned by the authenticated verified lawyer (L2)."""
    case = Case(
        owner_id=lawyer.id,
        title=payload.title.strip(),
        case_number=payload.case_number.strip() if payload.case_number else None,
        court=payload.court.strip() if payload.court else None,
        case_type=payload.case_type.strip() if payload.case_type else None,
        stage=payload.stage.strip() if payload.stage else None,
        client_name=payload.client_name.strip() if payload.client_name else None,
        opposite_party=payload.opposite_party.strip() if payload.opposite_party else None,
        status=payload.status,
        tags=[t.strip() for t in payload.tags if t.strip()][:20],
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    return _case_to_response(db, case)


@router.get("/cases", response_model=CaseListResponse)
def list_cases(
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    stage: Annotated[str | None, Query()] = None,
    tag: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> CaseListResponse:
    """List owned cases with search, status/stage/tag filters, and pagination (L2)."""
    stmt = select(Case).where(Case.owner_id == lawyer.id)
    if q and q.strip():
        pattern = f"%{q.strip().lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Case.title).like(pattern),
                func.lower(func.coalesce(Case.case_number, "")).like(pattern),
                func.lower(func.coalesce(Case.client_name, "")).like(pattern),
                func.lower(func.coalesce(Case.court, "")).like(pattern),
            )
        )
    if status:
        stmt = stmt.where(Case.status == status)
    if stage:
        stmt = stmt.where(Case.stage == stage)

    rows = list(db.scalars(stmt.order_by(desc(Case.created_at))).all())
    if tag and tag.strip():
        needle = tag.strip().lower()
        rows = [r for r in rows if any(needle == str(t).lower() for t in (r.tags or []))]

    total = len(rows)
    sliced = rows[(page - 1) * page_size : page * page_size]
    return CaseListResponse(
        items=[_case_to_response(db, c) for c in sliced],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/cases/{case_id}", response_model=CaseResponse)
def get_case(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseResponse:
    """Return one owned case or 404 if absent/owned by another lawyer (L2)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    return _case_to_response(db, case)


@router.patch("/cases/{case_id}", response_model=CaseResponse)
def update_case(
    case_id: str,
    payload: CaseUpdateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseResponse:
    """Update fields on an owned case (L2)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    data = payload.model_dump(exclude_unset=True)
    for field in (
        "title",
        "case_number",
        "court",
        "case_type",
        "stage",
        "client_name",
        "opposite_party",
        "status",
    ):
        if field in data:
            val = data[field]
            setattr(case, field, val.strip() if isinstance(val, str) else val)
    if "tags" in data and data["tags"] is not None:
        case.tags = [t.strip() for t in data["tags"] if t.strip()][:20]
    db.add(case)
    db.commit()
    db.refresh(case)
    return _case_to_response(db, case)


@router.delete("/cases/{case_id}", status_code=204)
def delete_case(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[StorageService, Depends(get_storage)],
    confirm: Annotated[bool, Query()] = False,
    delete_documents: Annotated[bool, Query()] = False,
) -> Response:
    """Delete an owned case with explicit confirm=true; keeps documents by default (L2)."""
    if not confirm:
        raise AppError(
            status_code=400,
            code="CONFIRMATION_REQUIRED",
            message="Pass confirm=true to delete this case",
        )
    case = _get_owned_case(db, case_id, lawyer.id)
    linked_docs = list(
        db.scalars(
            select(Document).where(Document.user_id == lawyer.id, Document.case_ref == case.id)
        ).all()
    )
    if delete_documents:
        for doc in linked_docs:
            try:
                storage.delete_object(doc.file_path)
            except StorageError:
                logger.warning("Failed to delete case document file during case deletion")
            db.delete(doc)
    else:
        for doc in linked_docs:
            doc.case_ref = None
            db.add(doc)

    db.delete(case)
    db.commit()
    return Response(status_code=204)


# ---- Case Documents ----


@router.get("/cases/{case_id}/documents", response_model=list[DocumentListItem])
def list_case_documents(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> list[DocumentListItem]:
    """List documents linked to an owned case (L3)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    docs = list(
        db.scalars(
            select(Document)
            .where(Document.user_id == lawyer.id, Document.case_ref == case.id)
            .order_by(desc(Document.created_at))
        ).all()
    )
    results: list[DocumentListItem] = []
    for doc in docs:
        latest_job = db.scalar(
            select(Job).where(Job.document_id == doc.id).order_by(desc(Job.updated_at)).limit(1)
        )
        results.append(
            DocumentListItem(
                id=doc.id,
                title=doc.title,
                doc_type=doc.doc_type,
                language=doc.language,
                case_id=doc.case_id,
                status=doc.status,
                ocr_confidence=doc.ocr_confidence,
                ocr_warning=(
                    doc.ocr_confidence is not None
                    and doc.ocr_confidence < LOW_CONFIDENCE_THRESHOLD
                ),
                created_at=doc.created_at,
                latest_job=JobSummary.model_validate(latest_job) if latest_job else None,
            )
        )
    return results


@router.post("/cases/{case_id}/documents/link", status_code=200)
def link_existing_document_to_case(
    case_id: str,
    payload: LinkDocumentRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    """Link an existing owned document into a case (L3)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    doc = db.scalar(
        select(Document).where(
            Document.id == payload.document_id,
            Document.user_id == lawyer.id,
        )
    )
    if doc is None:
        raise AppError(status_code=404, code="DOCUMENT_NOT_FOUND", message="Document not found")
    doc.case_ref = case.id
    if not doc.case_id:
        doc.case_id = case.title[:128]
    db.add(doc)
    mark_case_brief_stale(db, case.id)
    db.commit()
    return {"case_id": case.id, "document_id": doc.id}


@router.post("/cases/{case_id}/documents", response_model=DocumentUploadResponse, status_code=202)
async def upload_case_document(
    case_id: str,
    background_tasks: BackgroundTasks,
    file: Annotated[UploadFile, File(...)],
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    storage: Annotated[StorageService, Depends(get_storage)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
    title: Annotated[str | None, Form()] = None,
    doc_type: Annotated[str | None, Form()] = None,
    language: Annotated[str | None, Form()] = None,
) -> DocumentUploadResponse:
    """Upload a new document directly into a case reusing the citizen pipeline (L3)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    validated = await read_and_validate_upload(
        upload=file,
        max_bytes=settings.max_upload_bytes,
        override_title=title,
    )
    document_id = str(uuid4())
    object_key = f"users/{lawyer.id}/documents/{document_id}{validated.extension}"
    storage.put_object(object_key, validated.data, validated.content_type)

    document = Document(
        id=document_id,
        user_id=lawyer.id,
        title=validated.safe_title,
        doc_type=doc_type.strip()[:64] if doc_type else None,
        language=(language or lawyer.language or "en").strip()[:16],
        case_id=case.title[:128],
        case_ref=case.id,
        file_path=object_key,
        status="uploaded",
    )
    job = Job(id=str(uuid4()), document_id=document_id, step="queued", status="queued")
    db.add(document)
    db.add(job)
    mark_case_brief_stale(db, case.id)
    db.commit()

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


# ---- Notes (case-level or clause-level) ----


@router.get("/cases/{case_id}/notes", response_model=list[CaseNoteResponse])
def list_notes(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> list[CaseNoteResponse]:
    case = _get_owned_case(db, case_id, lawyer.id)
    rows = list(
        db.scalars(
            select(CaseNote).where(CaseNote.case_id == case.id).order_by(desc(CaseNote.updated_at))
        ).all()
    )
    return [CaseNoteResponse.model_validate(r) for r in rows]


@router.post("/cases/{case_id}/notes", response_model=CaseNoteResponse, status_code=201)
def create_note(
    case_id: str,
    payload: CaseNoteCreateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseNoteResponse:
    case = _get_owned_case(db, case_id, lawyer.id)
    if payload.clause_id:
        clause = db.scalar(
            select(Clause)
            .join(Document, Document.id == Clause.document_id)
            .where(
                Clause.id == payload.clause_id,
                Document.user_id == lawyer.id,
                Document.case_ref == case.id,
            )
        )
        if clause is None:
            raise AppError(status_code=404, code="CLAUSE_NOT_FOUND", message="Clause not in case")
    note = CaseNote(case_id=case.id, clause_id=payload.clause_id, body=payload.body.strip())
    db.add(note)
    mark_case_brief_stale(db, case.id)
    db.commit()
    db.refresh(note)
    return CaseNoteResponse.model_validate(note)


@router.patch("/cases/{case_id}/notes/{note_id}", response_model=CaseNoteResponse)
def update_note(
    case_id: str,
    note_id: str,
    payload: CaseNoteUpdateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseNoteResponse:
    case = _get_owned_case(db, case_id, lawyer.id)
    note = db.scalar(
        select(CaseNote).where(CaseNote.id == note_id, CaseNote.case_id == case.id)
    )
    if note is None:
        raise AppError(status_code=404, code="NOTE_NOT_FOUND", message="Note not found")
    note.body = payload.body.strip()
    note.updated_at = datetime.now(UTC)
    db.add(note)
    mark_case_brief_stale(db, case.id)
    db.commit()
    db.refresh(note)
    return CaseNoteResponse.model_validate(note)


@router.delete("/cases/{case_id}/notes/{note_id}", status_code=204)
def delete_note(
    case_id: str,
    note_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    case = _get_owned_case(db, case_id, lawyer.id)
    note = db.scalar(
        select(CaseNote).where(CaseNote.id == note_id, CaseNote.case_id == case.id)
    )
    if note is None:
        raise AppError(status_code=404, code="NOTE_NOT_FOUND", message="Note not found")
    db.delete(note)
    mark_case_brief_stale(db, case.id)
    db.commit()
    return Response(status_code=204)


# ---- Hearings ----


@router.get("/cases/{case_id}/hearings", response_model=list[HearingResponse])
def list_hearings(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> list[HearingResponse]:
    case = _get_owned_case(db, case_id, lawyer.id)
    rows = list(
        db.scalars(
            select(Hearing).where(Hearing.case_id == case.id).order_by(asc(Hearing.hearing_date))
        ).all()
    )
    return [_hearing_to_response(r, case_title=case.title) for r in rows]


@router.post("/cases/{case_id}/hearings", response_model=HearingResponse, status_code=201)
def create_hearing(
    case_id: str,
    payload: HearingCreateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> HearingResponse:
    case = _get_owned_case(db, case_id, lawyer.id)
    hearing = Hearing(
        case_id=case.id,
        hearing_date=payload.hearing_date,
        stage=payload.stage,
        outcome=payload.outcome,
        next_date=payload.next_date,
        notes=payload.notes,
        reminder_offsets_days=sorted({int(o) for o in payload.reminder_offsets_days}, reverse=True),
    )
    db.add(hearing)
    mark_case_brief_stale(db, case.id)
    db.commit()
    db.refresh(hearing)
    return _hearing_to_response(hearing, case_title=case.title)


@router.patch("/cases/{case_id}/hearings/{hearing_id}", response_model=HearingResponse)
def update_hearing(
    case_id: str,
    hearing_id: str,
    payload: HearingUpdateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> HearingResponse:
    case = _get_owned_case(db, case_id, lawyer.id)
    hearing = db.scalar(
        select(Hearing).where(Hearing.id == hearing_id, Hearing.case_id == case.id)
    )
    if hearing is None:
        raise AppError(status_code=404, code="HEARING_NOT_FOUND", message="Hearing not found")
    data = payload.model_dump(exclude_unset=True)
    for field in ("hearing_date", "stage", "outcome", "next_date", "notes"):
        if field in data:
            setattr(hearing, field, data[field])
    if "reminder_offsets_days" in data and data["reminder_offsets_days"] is not None:
        hearing.reminder_offsets_days = sorted(
            {int(o) for o in data["reminder_offsets_days"]},
            reverse=True,
        )
    db.add(hearing)
    mark_case_brief_stale(db, case.id)
    db.commit()
    db.refresh(hearing)
    return _hearing_to_response(hearing, case_title=case.title)


@router.delete("/cases/{case_id}/hearings/{hearing_id}", status_code=204)
def delete_hearing(
    case_id: str,
    hearing_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    case = _get_owned_case(db, case_id, lawyer.id)
    hearing = db.scalar(
        select(Hearing).where(Hearing.id == hearing_id, Hearing.case_id == case.id)
    )
    if hearing is None:
        raise AppError(status_code=404, code="HEARING_NOT_FOUND", message="Hearing not found")
    db.delete(hearing)
    mark_case_brief_stale(db, case.id)
    db.commit()
    return Response(status_code=204)


# ---- Tasks ----


@router.get("/cases/{case_id}/tasks", response_model=list[CaseTaskResponse])
def list_tasks(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> list[CaseTaskResponse]:
    case = _get_owned_case(db, case_id, lawyer.id)
    rows = list(
        db.scalars(
            select(CaseTask)
            .where(CaseTask.case_id == case.id)
            .order_by(asc(CaseTask.done), asc(CaseTask.due_date))
        ).all()
    )
    return [CaseTaskResponse.model_validate(r) for r in rows]


@router.post("/cases/{case_id}/tasks", response_model=CaseTaskResponse, status_code=201)
def create_task(
    case_id: str,
    payload: CaseTaskCreateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseTaskResponse:
    case = _get_owned_case(db, case_id, lawyer.id)
    task = CaseTask(
        case_id=case.id,
        title=payload.title.strip(),
        due_date=payload.due_date,
        priority=payload.priority,
        done=False,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return CaseTaskResponse.model_validate(task)


@router.patch("/cases/{case_id}/tasks/{task_id}", response_model=CaseTaskResponse)
def update_task(
    case_id: str,
    task_id: str,
    payload: CaseTaskUpdateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseTaskResponse:
    case = _get_owned_case(db, case_id, lawyer.id)
    task = db.scalar(
        select(CaseTask).where(CaseTask.id == task_id, CaseTask.case_id == case.id)
    )
    if task is None:
        raise AppError(status_code=404, code="TASK_NOT_FOUND", message="Task not found")
    data = payload.model_dump(exclude_unset=True)
    for field in ("title", "due_date", "priority", "done"):
        if field in data:
            setattr(task, field, data[field])
    db.add(task)
    db.commit()
    db.refresh(task)
    return CaseTaskResponse.model_validate(task)


@router.delete("/cases/{case_id}/tasks/{task_id}", status_code=204)
def delete_task(
    case_id: str,
    task_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    case = _get_owned_case(db, case_id, lawyer.id)
    task = db.scalar(
        select(CaseTask).where(CaseTask.id == task_id, CaseTask.case_id == case.id)
    )
    if task is None:
        raise AppError(status_code=404, code="TASK_NOT_FOUND", message="Task not found")
    db.delete(task)
    db.commit()
    return Response(status_code=204)


# ---- Evidence ----


@router.get("/cases/{case_id}/evidence", response_model=list[CaseEvidenceResponse])
def list_evidence(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> list[CaseEvidenceResponse]:
    case = _get_owned_case(db, case_id, lawyer.id)
    rows = list(db.scalars(select(CaseEvidence).where(CaseEvidence.case_id == case.id)).all())
    return [CaseEvidenceResponse.model_validate(r) for r in rows]


@router.post("/cases/{case_id}/evidence", response_model=CaseEvidenceResponse, status_code=201)
def create_evidence(
    case_id: str,
    payload: CaseEvidenceCreateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseEvidenceResponse:
    case = _get_owned_case(db, case_id, lawyer.id)
    item = CaseEvidence(
        case_id=case.id,
        kind=payload.kind,
        title=payload.title.strip(),
        status=payload.status.strip(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return CaseEvidenceResponse.model_validate(item)


@router.patch("/cases/{case_id}/evidence/{evidence_id}", response_model=CaseEvidenceResponse)
def update_evidence(
    case_id: str,
    evidence_id: str,
    payload: CaseEvidenceUpdateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseEvidenceResponse:
    case = _get_owned_case(db, case_id, lawyer.id)
    item = db.scalar(
        select(CaseEvidence).where(
            CaseEvidence.id == evidence_id,
            CaseEvidence.case_id == case.id,
        )
    )
    if item is None:
        raise AppError(status_code=404, code="EVIDENCE_NOT_FOUND", message="Evidence not found")
    data = payload.model_dump(exclude_unset=True)
    for field in ("kind", "title", "status"):
        if field in data:
            setattr(item, field, data[field])
    db.add(item)
    db.commit()
    db.refresh(item)
    return CaseEvidenceResponse.model_validate(item)


@router.delete("/cases/{case_id}/evidence/{evidence_id}", status_code=204)
def delete_evidence(
    case_id: str,
    evidence_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    case = _get_owned_case(db, case_id, lawyer.id)
    item = db.scalar(
        select(CaseEvidence).where(
            CaseEvidence.id == evidence_id,
            CaseEvidence.case_id == case.id,
        )
    )
    if item is None:
        raise AppError(status_code=404, code="EVIDENCE_NOT_FOUND", message="Evidence not found")
    db.delete(item)
    db.commit()
    return Response(status_code=204)


# ---- Authorities ----


@router.get("/cases/{case_id}/authorities", response_model=list[CaseAuthorityResponse])
def list_authorities(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> list[CaseAuthorityResponse]:
    case = _get_owned_case(db, case_id, lawyer.id)
    rows = db.execute(
        select(CaseAuthority, LawChunk)
        .join(LawChunk, LawChunk.id == CaseAuthority.law_chunk_id)
        .where(CaseAuthority.case_id == case.id)
    ).all()
    return [
        CaseAuthorityResponse(
            id=auth.id,
            case_id=auth.case_id,
            law_chunk_id=chunk.id,
            law_name=chunk.law_name,
            section=chunk.section,
            text=chunk.text,
            source_url=chunk.source_url,
            note=auth.note,
        )
        for auth, chunk in rows
    ]


@router.post("/cases/{case_id}/authorities", response_model=CaseAuthorityResponse, status_code=201)
def add_authority(
    case_id: str,
    payload: CaseAuthorityCreateRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseAuthorityResponse:
    case = _get_owned_case(db, case_id, lawyer.id)
    chunk = db.get(LawChunk, payload.law_chunk_id)
    if chunk is None:
        raise AppError(status_code=404, code="LAW_CHUNK_NOT_FOUND", message="Authority not found")
    existing = db.scalar(
        select(CaseAuthority).where(
            CaseAuthority.case_id == case.id,
            CaseAuthority.law_chunk_id == chunk.id,
        )
    )
    if existing is not None:
        raise AppError(
            status_code=409,
            code="AUTHORITY_ALREADY_SAVED",
            message="This authority is already saved to the case",
        )
    auth = CaseAuthority(case_id=case.id, law_chunk_id=chunk.id, note=payload.note)
    db.add(auth)
    db.commit()
    db.refresh(auth)
    return CaseAuthorityResponse(
        id=auth.id,
        case_id=auth.case_id,
        law_chunk_id=chunk.id,
        law_name=chunk.law_name,
        section=chunk.section,
        text=chunk.text,
        source_url=chunk.source_url,
        note=auth.note,
    )


@router.delete("/cases/{case_id}/authorities/{authority_id}", status_code=204)
def delete_authority(
    case_id: str,
    authority_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    case = _get_owned_case(db, case_id, lawyer.id)
    auth = db.scalar(
        select(CaseAuthority).where(
            CaseAuthority.id == authority_id,
            CaseAuthority.case_id == case.id,
        )
    )
    if auth is None:
        raise AppError(status_code=404, code="AUTHORITY_NOT_FOUND", message="Authority not found")
    db.delete(auth)
    db.commit()
    return Response(status_code=204)


# ---- Extended Timeline (reusing services/timeline.py) ----


@router.get("/cases/{case_id}/timeline", response_model=LawyerTimelineResponse)
def get_lawyer_case_timeline(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> LawyerTimelineResponse:
    """Reuse services/timeline.py and add hearings, filings, and case notes (L7)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    docs = list(
        db.scalars(
            select(Document)
            .where(Document.user_id == lawyer.id, Document.case_ref == case.id)
            .order_by(asc(Document.created_at))
        ).all()
    )
    doc_ids = [d.id for d in docs]
    doc_by_id = {d.id: d for d in docs}

    events: list[LawyerTimelineEvent] = []
    undated: list[LawyerTimelineEvent] = []

    base_tl = build_case_timeline(db, lawyer.id, case.title)
    seen_docs: set[str] = set()
    if base_tl is not None:
        for ev in base_tl.events:
            if ev.document_id and ev.document_id not in doc_by_id:
                continue
            ev_type = (
                "filing"
                if ev.event_type == "document" and (ev.doc_type or "") in _FILING_DOC_TYPES
                else ev.event_type
            )
            if ev.document_id and ev.event_type == "document":
                seen_docs.add(ev.document_id)
            events.append(
                LawyerTimelineEvent(
                    event_type=ev_type,  # type: ignore[arg-type]
                    date=ev.date,
                    title=ev.title,
                    context=ev.context,
                    document_id=ev.document_id,
                    document_title=ev.document_title,
                    confirmed=ev.confirmed,
                )
            )
        for ev in base_tl.undated_events:
            if ev.document_id and ev.document_id not in doc_by_id:
                continue
            undated.append(
                LawyerTimelineEvent(
                    event_type="deadline",
                    date=None,
                    title=ev.title,
                    context=ev.context,
                    document_id=ev.document_id,
                    document_title=ev.document_title,
                    confirmed=ev.confirmed,
                )
            )

    # Include any case_ref-linked docs/deadlines whose string case_id differed from case.title.
    for doc in docs:
        if doc.id in seen_docs:
            continue
        is_filing = (doc.doc_type or "") in _FILING_DOC_TYPES
        events.append(
            LawyerTimelineEvent(
                event_type="filing" if is_filing else "document",
                date=doc.created_at.date().isoformat() if doc.created_at else None,
                title=doc.title,
                context=f"status:{doc.status}",
                document_id=doc.id,
                document_title=doc.title,
            )
        )
    if doc_ids:
        existing_dl_keys = {(e.document_id, e.title) for e in events + undated}
        for dl in db.scalars(select(Deadline).where(Deadline.document_id.in_(doc_ids))).all():
            if (dl.document_id, dl.title) in existing_dl_keys:
                continue
            parent = doc_by_id.get(dl.document_id)
            item = LawyerTimelineEvent(
                event_type="deadline",
                date=dl.due_date.isoformat() if dl.due_date else None,
                title=dl.title,
                context=dl.base_text,
                document_id=dl.document_id,
                document_title=parent.title if parent else "",
                confirmed=dl.confirmed,
            )
            if dl.due_date is not None:
                events.append(item)
            else:
                undated.append(item)

    for hearing in db.scalars(select(Hearing).where(Hearing.case_id == case.id)).all():
        events.append(
            LawyerTimelineEvent(
                event_type="hearing",
                date=hearing.hearing_date.isoformat(),
                title=hearing.stage or "Court hearing",
                context=hearing.outcome or hearing.notes or "",
            )
        )
    for note in db.scalars(select(CaseNote).where(CaseNote.case_id == case.id)).all():
        events.append(
            LawyerTimelineEvent(
                event_type="note",
                date=note.created_at.date().isoformat() if note.created_at else None,
                title="Case note",
                context=note.body[:240],
            )
        )

    events.sort(key=lambda e: (e.date or "9999-12-31", e.event_type, e.title))
    return LawyerTimelineResponse(
        case_id=case.id,
        title=case.title,
        document_count=len(docs),
        events=events,
        undated_events=undated,
    )


# ---- R6: Case Brief, Case Chat, Lawyer Drafts, Professional Mode, Compare, Export ----


def _check_ai_rate_limit(user_id: str, settings: Settings) -> None:
    allowed, retry_after = ai_rate_limiter.check_and_record(
        key=f"ai:{user_id}",
        limit=settings.ai_rate_limit_per_minute,
        window_seconds=60.0,
    )
    if not allowed:
        raise AppError(
            status_code=429,
            code="RATE_LIMITED",
            message=f"Too many AI requests. Please retry in {retry_after} seconds.",
        )


@router.post("/cases/{case_id}/brief", response_model=CaseBriefResponse, status_code=201)
def create_case_brief(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
    payload: CaseBriefGenerateRequest | None = None,
) -> CaseBriefResponse:
    """Generate and persist a new versioned pre-trial case brief (L4)."""
    _check_ai_rate_limit(lawyer.id, settings)
    case = _get_owned_case(db, case_id, lawyer.id)
    requested_lang = payload.lang if payload is not None else None
    row = generate_case_brief(
        db=db,
        case=case,
        user=lawyer,
        llm_provider=llm_provider,
        requested_lang=requested_lang,
    )
    return case_brief_to_response(row)


@router.get("/cases/{case_id}/brief", response_model=CaseBriefResponse)
def read_latest_case_brief(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseBriefResponse:
    """Return the latest stored brief version for an owned case (L4)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    row = get_latest_case_brief(db, case.id)
    if row is None:
        raise AppError(
            status_code=404,
            code="BRIEF_NOT_FOUND",
            message="No case brief has been generated yet",
        )
    return case_brief_to_response(row)


@router.patch("/cases/{case_id}/brief", response_model=CaseBriefResponse)
def edit_latest_case_brief(
    case_id: str,
    payload: CaseBriefPatchRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseBriefResponse:
    """Edit sections on the latest stored brief and mark edited_by_user=True (L4)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    row = get_latest_case_brief(db, case.id)
    if row is None:
        raise AppError(
            status_code=404,
            code="BRIEF_NOT_FOUND",
            message="No case brief has been generated yet",
        )
    current = CaseBriefData.model_validate(row.brief_json)
    updates = payload.model_dump(exclude_unset=True)
    merged = current.model_dump(mode="json")
    for k, v in updates.items():
        if v is not None:
            merged[k] = v
    updated_data = CaseBriefData.model_validate(merged)
    row.brief_json = updated_data.model_dump(mode="json")
    row.edited_by_user = True
    db.add(row)
    db.commit()
    db.refresh(row)
    return case_brief_to_response(row)


@router.post("/cases/{case_id}/chat", response_model=CaseChatAnswerResponse)
def chat_across_case(
    case_id: str,
    payload: CaseChatRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
    embedding_provider: Annotated[EmbeddingProvider, Depends(get_embeddings)],
) -> CaseChatAnswerResponse:
    """Ask a question across all documents in a case plus the law corpus (L6)."""
    _check_ai_rate_limit(lawyer.id, settings)
    case = _get_owned_case(db, case_id, lawyer.id)
    if not llm_provider.is_enabled:
        raise AppError(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message="Case chat is not available because no LLM provider is configured",
        )
    try:
        return answer_case_question(
            db=db,
            case=case,
            user=lawyer,
            question=payload.question,
            llm_provider=llm_provider,
            embedding_provider=embedding_provider,
            requested_lang=payload.lang,
            top_k=settings.rag_top_k,
            min_similarity=settings.rag_min_similarity,
        )
    except LLMError as exc:
        logger.error("Case chat LLM call failed: %s", type(exc).__name__)
        raise AppError(
            status_code=502,
            code="LLM_ERROR",
            message="Could not answer your question right now. Please retry shortly.",
        ) from exc


@router.get("/cases/{case_id}/chat", response_model=CaseChatHistoryResponse)
def get_case_chat_history(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseChatHistoryResponse:
    """Return saved case-scoped chat messages for an owned case (L6)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    rows = list(
        db.scalars(
            select(Message)
            .where(Message.case_id == case.id)
            .order_by(asc(Message.created_at), asc(Message.id))
        ).all()
    )
    items = [
        CaseChatMessageItem(
            id=row.id,
            role="assistant" if row.role == "assistant" else "user",
            text=row.text,
            language=row.language,
            sources=[CitationSource.model_validate(s) for s in (row.sources_json or [])],
            created_at=row.created_at,
        )
        for row in rows
    ]
    return CaseChatHistoryResponse(case_id=case.id, messages=items)


@router.post("/drafts", response_model=LawyerDraftResponse)
def create_lawyer_draft(
    payload: LawyerDraftRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
) -> LawyerDraftResponse:
    """Generate a lawyer draft using case facts only when explicitly selected (L12)."""
    _check_ai_rate_limit(lawyer.id, settings)
    if not llm_provider.is_enabled:
        raise AppError(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message="Drafting is not available because no LLM provider is configured",
        )
    try:
        return generate_lawyer_draft(
            db=db,
            user=lawyer,
            template_id=payload.template,
            answers=payload.answers,
            llm_provider=llm_provider,
            requested_lang=payload.lang,
            case_id=payload.case_id,
            selected_clause_ids=payload.selected_clause_ids,
            selected_note_ids=payload.selected_note_ids,
        )
    except LLMError as exc:
        logger.error("Lawyer draft LLM call failed: %s", type(exc).__name__)
        raise AppError(
            status_code=502,
            code="LLM_ERROR",
            message="Could not generate draft right now. Please retry shortly.",
        ) from exc


@router.get("/documents/{document_id}/clauses", response_model=LawyerClausesResponse)
def get_lawyer_document_clauses(
    document_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    mode: Annotated[ClauseViewMode, Query()] = "professional",
) -> LawyerClausesResponse:
    """Return clauses with section references/formal wording or plain citizen wording (L11)."""
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.user_id == lawyer.id)
    )
    if document is None:
        raise AppError(status_code=404, code="DOCUMENT_NOT_FOUND", message="Document not found")
    clauses = list(
        db.scalars(
            select(Clause)
            .where(Clause.document_id == document.id)
            .order_by(asc(Clause.page_no), asc(Clause.clause_no))
        ).all()
    )
    items = [
        LawyerClauseItem(
            id=c.id,
            document_id=c.document_id,
            page_no=c.page_no,
            clause_no=c.clause_no,
            text=c.text,
            risk_level=c.risk_level if c.risk_level in {"green", "yellow", "red"} else None,
            risk_reason=c.risk_reason,
            summary=c.summary,
            section_references=(
                extract_section_references(c.text) if mode == "professional" else []
            ),
            wording=format_clause_wording(
                text=c.text,
                summary=c.summary,
                risk_level=c.risk_level,
                risk_reason=c.risk_reason,
                mode=mode,
            ),
            mode=mode,
        )
        for c in clauses
    ]
    return LawyerClausesResponse(
        document_id=document.id,
        document_title=document.title,
        mode=mode,
        clauses=items,
    )


@router.post("/cases/{case_id}/compare", response_model=CompareResponse)
def compare_case_documents(
    case_id: str,
    payload: CaseCompareRequest,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
) -> CompareResponse:
    """Compare two documents belonging to the same owned case (L13)."""
    _check_ai_rate_limit(lawyer.id, settings)
    case = _get_owned_case(db, case_id, lawyer.id)
    if payload.document_a_id == payload.document_b_id:
        raise AppError(
            status_code=400,
            code="SAME_DOCUMENT",
            message="Choose two different documents to compare",
        )
    doc_a = db.scalar(
        select(Document).where(
            Document.id == payload.document_a_id,
            Document.user_id == lawyer.id,
            Document.case_ref == case.id,
        )
    )
    doc_b = db.scalar(
        select(Document).where(
            Document.id == payload.document_b_id,
            Document.user_id == lawyer.id,
            Document.case_ref == case.id,
        )
    )
    if doc_a is None or doc_b is None:
        raise AppError(
            status_code=404,
            code="DOCUMENT_NOT_FOUND",
            message="Both documents must belong to this case",
        )
    target_lang = normalize_output_language(payload.lang, fallback=lawyer.language)
    with llm_usage_context(feature="case_compare", user_id=lawyer.id):
        return compare_documents(
            db=db,
            doc_a=doc_a,
            doc_b=doc_b,
            output_language=target_lang,
            llm_provider=llm_provider,
        )


@router.get("/cases/{case_id}/export", response_model=CaseExportResponse)
def export_case_json(
    case_id: str,
    lawyer: Annotated[User, Depends(require_verified_lawyer)],
    db: Annotated[Session, Depends(get_db)],
) -> CaseExportResponse:
    """Export brief, timeline, notes, hearings, tasks, evidence, and authorities as JSON (L15)."""
    case = _get_owned_case(db, case_id, lawyer.id)
    brief_row = get_latest_case_brief(db, case.id)
    timeline = get_lawyer_case_timeline(case_id=case.id, lawyer=lawyer, db=db)
    notes = list_notes(case_id=case.id, lawyer=lawyer, db=db)
    hearings = list_hearings(case_id=case.id, lawyer=lawyer, db=db)
    tasks = list_tasks(case_id=case.id, lawyer=lawyer, db=db)
    evidence = list_evidence(case_id=case.id, lawyer=lawyer, db=db)
    authorities = list_authorities(case_id=case.id, lawyer=lawyer, db=db)
    output_lang = normalize_output_language(lawyer.language)

    return CaseExportResponse(
        case=_case_to_response(db, case),
        brief=case_brief_to_response(brief_row) if brief_row is not None else None,
        timeline=timeline,
        notes=notes,
        hearings=hearings,
        tasks=tasks,
        evidence=evidence,
        authorities=authorities,
        exported_at=datetime.now(UTC),
        disclaimer=BRIEF_DISCLAIMER_BY_LANG[output_lang],
    )
