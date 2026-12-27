"""Pydantic schemas for detected deadlines, edits, and calendar exports (FR12, FR13)."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class DeadlineResponse(BaseModel):
    """Deadline item returned by GET/PATCH /api/v1/deadlines."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    document_title: str | None = None
    title: str
    due_date: date | None = None
    base_text: str
    confirmed: bool
    reminder_sent: bool
    needs_base_date: bool = False
    relative_days: int | None = None


class DeadlineUpdateRequest(BaseModel):
    """Editable fields to confirm, update, or resolve a relative deadline."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    due_date: date | None = None
    clear_due_date: bool = False
    base_date: date | None = None
    confirmed: bool | None = None
