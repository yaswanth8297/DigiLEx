"""Deadline listing, confirmation/editing, and .ics calendar export endpoints (FR12, FR13)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import asc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.errors import AppError
from app.models import Deadline, Document, User
from app.schemas.deadlines import DeadlineResponse, DeadlineUpdateRequest
from app.services.dates import (
    build_ics_calendar,
    compute_due_date_from_base,
    parse_relative_days,
)

router = APIRouter(prefix="/deadlines", tags=["deadlines"])


def _to_response(deadline: Deadline, document_title: str) -> DeadlineResponse:
    rel_days = parse_relative_days(deadline.base_text)
    return DeadlineResponse(
        id=deadline.id,
        document_id=deadline.document_id,
        document_title=document_title,
        title=deadline.title,
        due_date=deadline.due_date,
        base_text=deadline.base_text,
        confirmed=deadline.confirmed,
        reminder_sent=deadline.reminder_sent,
        needs_base_date=deadline.due_date is None and rel_days is not None,
        relative_days=rel_days,
    )


def _get_owned_deadline(
    db: Session,
    deadline_id: str,
    user_id: str,
) -> tuple[Deadline, Document]:
    row = db.execute(
        select(Deadline, Document)
        .join(Document, Document.id == Deadline.document_id)
        .where(Deadline.id == deadline_id, Document.user_id == user_id)
    ).one_or_none()
    if row is None:
        raise AppError(status_code=404, code="DEADLINE_NOT_FOUND", message="Deadline not found")
    return row[0], row[1]


@router.get("", response_model=list[DeadlineResponse])
def list_deadlines(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    document_id: Annotated[str | None, Query()] = None,
) -> list[DeadlineResponse]:
    """List deadlines owned by the authenticated user, upcoming dates first."""
    stmt = (
        select(Deadline, Document.title)
        .join(Document, Document.id == Deadline.document_id)
        .where(Document.user_id == current_user.id)
        .order_by(Deadline.due_date.is_(None), asc(Deadline.due_date), asc(Deadline.title))
    )
    if document_id:
        stmt = stmt.where(Deadline.document_id == document_id)
    rows = list(db.execute(stmt).all())
    return [_to_response(deadline, doc_title) for deadline, doc_title in rows]


@router.patch("/{deadline_id}", response_model=DeadlineResponse)
def update_deadline(
    deadline_id: str,
    payload: DeadlineUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DeadlineResponse:
    """Confirm or edit a deadline, or supply base_date to resolve a relative deadline."""
    deadline, document = _get_owned_deadline(db, deadline_id, current_user.id)

    if payload.title is not None:
        deadline.title = payload.title.strip()
    if payload.base_date is not None:
        computed = compute_due_date_from_base(payload.base_date, deadline.base_text)
        if computed is None:
            raise AppError(
                status_code=400,
                code="NOT_RELATIVE_DEADLINE",
                message="Could not compute a due date from base_date for this deadline text",
            )
        deadline.due_date = computed
    if payload.clear_due_date:
        deadline.due_date = None
        if payload.confirmed is None:
            deadline.confirmed = False
    elif payload.due_date is not None:
        deadline.due_date = payload.due_date
    if payload.confirmed is not None:
        deadline.confirmed = payload.confirmed

    db.add(deadline)
    db.commit()
    db.refresh(deadline)
    return _to_response(deadline, document.title)


@router.delete("/{deadline_id}", status_code=204)
def delete_deadline(
    deadline_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Permanently delete a deadline owned by the authenticated user."""
    deadline, _document = _get_owned_deadline(db, deadline_id, current_user.id)
    db.delete(deadline)
    db.commit()
    return Response(status_code=204)


@router.get("/{deadline_id}/ics")
def export_deadline_ics(
    deadline_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Export a confirmed or dated deadline as an RFC 5545 .ics calendar file."""
    deadline, document = _get_owned_deadline(db, deadline_id, current_user.id)
    if deadline.due_date is None:
        raise AppError(
            status_code=400,
            code="BASE_DATE_REQUIRED",
            message="Set a due date or base date before exporting this deadline to calendar",
        )

    ics_text = build_ics_calendar(
        deadline_id=deadline.id,
        title=deadline.title,
        due_date=deadline.due_date,
        description=f"{document.title}: {deadline.base_text}",
    )
    return Response(
        content=ics_text,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="digilex-deadline-{deadline.id[:8]}.ics"'
        },
    )
