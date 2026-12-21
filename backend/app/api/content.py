"""Public curated content endpoints: glossary, rights, checklists, legal aid (FR17-18, 21, 23)."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import ContentItem
from app.schemas.analysis import OutputLanguage

router = APIRouter(prefix="/content", tags=["content"])


def _fetch_items(
    db: Session,
    kind: str,
    lang: OutputLanguage,
    query: str | None = None,
    filter_key: str | None = None,
    filter_value: str | None = None,
) -> list[dict[str, Any]]:
    rows = list(
        db.scalars(
            select(ContentItem).where(ContentItem.kind == kind, ContentItem.language == lang)
        ).all()
    )
    needle = (query or "").strip().lower()
    results: list[dict[str, Any]] = []
    for row in rows:
        data = dict(row.data_json or {})
        data["language"] = row.language
        if (
            filter_key
            and filter_value
            and str(data.get(filter_key, "")).strip().lower() != filter_value.strip().lower()
        ):
            continue
        if needle:
            searchable = " ".join(
                str(v) for v in data.values() if isinstance(v, str | list)
            ).lower()
            if needle not in searchable:
                continue
        results.append(data)
    return results


@router.get("/glossary")
def get_glossary(
    db: Annotated[Session, Depends(get_db)],
    lang: Annotated[OutputLanguage, Query()] = "en",
    q: Annotated[str | None, Query()] = None,
) -> list[dict[str, Any]]:
    """Return searchable legal glossary terms with definitions and examples (FR17)."""
    return _fetch_items(db, kind="glossary", lang=lang, query=q)


@router.get("/rights")
def get_rights_cards(
    db: Annotated[Session, Depends(get_db)],
    lang: Annotated[OutputLanguage, Query()] = "en",
    q: Annotated[str | None, Query()] = None,
    topic: Annotated[str | None, Query()] = None,
) -> list[dict[str, Any]]:
    """Return searchable Know Your Rights cards (FR23)."""
    return _fetch_items(
        db,
        kind="rights_card",
        lang=lang,
        query=q,
        filter_key="topic",
        filter_value=topic,
    )


@router.get("/checklists")
def get_checklists(
    db: Annotated[Session, Depends(get_db)],
    lang: Annotated[OutputLanguage, Query()] = "en",
    doc_type: Annotated[str | None, Query()] = None,
) -> list[dict[str, Any]]:
    """Return next-steps checklists by document type with urgent lawyer warnings (FR18)."""
    return _fetch_items(
        db,
        kind="checklist",
        lang=lang,
        filter_key="doc_type",
        filter_value=doc_type,
    )


@router.get("/aid")
def get_legal_aid_contacts(
    db: Annotated[Session, Depends(get_db)],
    lang: Annotated[OutputLanguage, Query()] = "en",
    q: Annotated[str | None, Query()] = None,
) -> list[dict[str, Any]]:
    """Return searchable free legal aid bodies and helplines including DLSA and 15100 (FR21)."""
    return _fetch_items(db, kind="aid_contact", lang=lang, query=q)
