"""Case timeline builder aggregating documents and deadlines by case_id (FR25)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Deadline, Document
from app.schemas.compare import CaseTimelineResponse, TimelineEvent


def build_case_timeline(
    db: Session,
    user_id: str,
    case_id: str,
) -> CaseTimelineResponse | None:
    """Return chronological documents and deadlines for one user's case tag."""
    normalized_case = case_id.strip()
    if not normalized_case:
        return None

    docs = list(
        db.scalars(
            select(Document)
            .where(
                Document.user_id == user_id,
                func.lower(Document.case_id) == normalized_case.lower(),
            )
            .order_by(Document.created_at.asc())
        ).all()
    )
    if not docs:
        return None

    doc_ids = [doc.id for doc in docs]
    doc_by_id = {doc.id: doc for doc in docs}
    deadlines = list(
        db.scalars(
            select(Deadline).where(Deadline.document_id.in_(doc_ids))
        ).all()
    )

    events: list[TimelineEvent] = []
    undated: list[TimelineEvent] = []

    for doc in docs:
        events.append(
            TimelineEvent(
                event_type="document",
                date=doc.created_at.date().isoformat() if doc.created_at else None,
                title=doc.title,
                document_id=doc.id,
                document_title=doc.title,
                doc_type=doc.doc_type,
                context=f"status:{doc.status}",
            )
        )

    for dl in deadlines:
        parent = doc_by_id.get(dl.document_id)
        item = TimelineEvent(
            event_type="deadline",
            date=dl.due_date.isoformat() if dl.due_date else None,
            title=dl.title,
            document_id=dl.document_id,
            document_title=parent.title if parent else "",
            doc_type=parent.doc_type if parent else None,
            confirmed=dl.confirmed,
            needs_base_date=dl.due_date is None,
            context=dl.base_text,
        )
        if dl.due_date is not None:
            events.append(item)
        else:
            undated.append(item)

    events.sort(
        key=lambda e: (e.date or "9999-12-31", 0 if e.event_type == "document" else 1, e.title)
    )

    canonical_case_id = docs[0].case_id or normalized_case
    return CaseTimelineResponse(
        case_id=canonical_case_id,
        document_count=len(docs),
        events=events,
        undated_events=undated,
    )
