"""Public unauthenticated endpoints for the v2 home page (H3, A10, V2_SPEC §5)."""

import statistics
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.content import _fetch_items
from app.core.database import get_db
from app.models import Announcement, Clause, Document, Job, Message
from app.schemas.analysis import OutputLanguage
from app.services.settings_store import is_feature_enabled

router = APIRouter(prefix="/public", tags=["public"])

STATS_MIN_THRESHOLD = 50
STATS_CACHE_TTL_SECONDS = 600.0  # 10 minutes

_stats_lock = threading.Lock()
_stats_cache: tuple[float, dict[str, Any]] | None = None


def invalidate_public_stats_cache() -> None:
    """Clear the 10-minute in-process public stats cache."""
    global _stats_cache
    with _stats_lock:
        _stats_cache = None


class PublicStatsResponse(BaseModel):
    """Anonymous aggregate stats; any count below 50 is returned as null."""

    documents_processed: int | None = None
    questions_answered: int | None = None
    clauses_flagged: int | None = None
    median_processing_seconds: float | None = None
    languages_supported: int = 2
    document_types_supported: int = 6
    window_days: int = 30


class PublicAnnouncementItem(BaseModel):
    """Active banner announcement item localized to the requested language."""

    id: str
    text: str
    language: OutputLanguage
    starts_at: datetime
    ends_at: datetime


def _apply_threshold(count: int) -> int | None:
    return count if count >= STATS_MIN_THRESHOLD else None


def _compute_public_stats(db: Session) -> dict[str, Any]:
    cutoff = datetime.now(UTC) - timedelta(days=30)

    docs_processed = int(
        db.scalar(
            select(func.count(Document.id)).where(
                Document.status == "ready",
                Document.created_at >= cutoff,
            )
        )
        or 0
    )
    questions_answered = int(
        db.scalar(
            select(func.count(Message.id)).where(
                Message.role == "assistant",
                Message.created_at >= cutoff,
            )
        )
        or 0
    )
    clauses_flagged = int(
        db.scalar(
            select(func.count(Clause.id))
            .join(Document, Document.id == Clause.document_id)
            .where(
                Clause.risk_level.in_(("red", "yellow")),
                Document.created_at >= cutoff,
            )
        )
        or 0
    )

    durations: list[float] = []
    if docs_processed >= STATS_MIN_THRESHOLD:
        rows = db.execute(
            select(Document.created_at, Job.updated_at)
            .join(Job, Job.document_id == Document.id)
            .where(
                Document.status == "ready",
                Job.status == "completed",
                Document.created_at >= cutoff,
            )
        ).all()
        for created_at, completed_at in rows:
            if created_at is None or completed_at is None:
                continue
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=UTC)
            if completed_at.tzinfo is None:
                completed_at = completed_at.replace(tzinfo=UTC)
            diff = (completed_at - created_at).total_seconds()
            if diff >= 0:
                durations.append(diff)

    median_seconds: float | None = None
    if len(durations) >= STATS_MIN_THRESHOLD:
        median_seconds = round(float(statistics.median(durations)), 2)

    return {
        "documents_processed": _apply_threshold(docs_processed),
        "questions_answered": _apply_threshold(questions_answered),
        "clauses_flagged": _apply_threshold(clauses_flagged),
        "median_processing_seconds": median_seconds,
        "languages_supported": 2,
        "document_types_supported": 6,
        "window_days": 30,
    }


@router.get("/stats", response_model=PublicStatsResponse)
def get_public_stats(
    db: Annotated[Session, Depends(get_db)],
) -> PublicStatsResponse:
    """Return cached (10 min) anonymous aggregate metrics; counts < 50 return null."""
    global _stats_cache
    if not is_feature_enabled(db, "public_stats", default=True):
        return PublicStatsResponse()

    now = time.monotonic()
    with _stats_lock:
        if _stats_cache is not None and now - _stats_cache[0] < STATS_CACHE_TTL_SECONDS:
            return PublicStatsResponse.model_validate(_stats_cache[1])

    payload = _compute_public_stats(db)
    with _stats_lock:
        _stats_cache = (now, payload)
    return PublicStatsResponse.model_validate(payload)


@router.get("/legal-aid")
def get_public_legal_aid(
    db: Annotated[Session, Depends(get_db)],
    lang: Annotated[OutputLanguage, Query()] = "en",
    q: Annotated[str | None, Query()] = None,
) -> list[dict[str, Any]]:
    """Public searchable directory of free legal aid bodies and helplines."""
    return _fetch_items(db, kind="aid_contact", lang=lang, query=q)


@router.get("/glossary")
def get_public_glossary(
    db: Annotated[Session, Depends(get_db)],
    lang: Annotated[OutputLanguage, Query()] = "en",
    q: Annotated[str | None, Query()] = None,
) -> list[dict[str, Any]]:
    """Public searchable glossary terms in English or Telugu."""
    return _fetch_items(db, kind="glossary", lang=lang, query=q)


@router.get("/announcements/active", response_model=list[PublicAnnouncementItem])
def get_active_announcements(
    db: Annotated[Session, Depends(get_db)],
    lang: Annotated[OutputLanguage, Query()] = "en",
) -> list[PublicAnnouncementItem]:
    """Return announcements whose active window includes the current UTC time."""
    now = datetime.now(UTC)
    rows = list(
        db.scalars(
            select(Announcement)
            .where(Announcement.starts_at <= now, Announcement.ends_at >= now)
            .order_by(Announcement.starts_at.desc())
        ).all()
    )
    return [
        PublicAnnouncementItem(
            id=row.id,
            text=row.text_te if lang == "te" else row.text_en,
            language=lang,
            starts_at=row.starts_at,
            ends_at=row.ends_at,
        )
        for row in rows
    ]
