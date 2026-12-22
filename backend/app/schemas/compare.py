"""Pydantic schemas for document comparison (FR24) and case timeline (FR25)."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.analysis import OutputLanguage


class CompareRequest(BaseModel):
    """Request body for POST /api/v1/compare."""

    document_a_id: str = Field(..., min_length=1)
    document_b_id: str = Field(..., min_length=1)
    lang: OutputLanguage | None = None


class ComparedClause(BaseModel):
    """Single added, removed, or changed clause between two document versions."""

    change_type: Literal["added", "removed", "changed"]
    clause_no_a: str | None = None
    clause_no_b: str | None = None
    text_a: str | None = None
    text_b: str | None = None
    summary: str
    risk_level: Literal["green", "yellow", "red"] | None = None


class CompareResponse(BaseModel):
    """Response body for POST /api/v1/compare."""

    document_a_id: str
    document_a_title: str
    document_b_id: str
    document_b_title: str
    language: OutputLanguage
    added_count: int = 0
    removed_count: int = 0
    changed_count: int = 0
    changes: list[ComparedClause] = Field(default_factory=list)
    model: str
    disclaimer: str


class TimelineEvent(BaseModel):
    """Single chronological event on a case timeline (FR25)."""

    event_type: Literal["document", "deadline"]
    date: str | None = None
    title: str
    document_id: str
    document_title: str
    doc_type: str | None = None
    confirmed: bool | None = None
    needs_base_date: bool | None = None
    context: str | None = None


class CaseTimelineResponse(BaseModel):
    """Response body for GET /api/v1/cases/{case_id}/timeline."""

    case_id: str
    document_count: int
    events: list[TimelineEvent] = Field(default_factory=list)
    undated_events: list[TimelineEvent] = Field(default_factory=list)
