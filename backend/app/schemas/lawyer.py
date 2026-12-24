"""Pydantic schemas for lawyer profile, cases, hearings, tasks, notes, and law search (R5)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CaseStatus = Literal["open", "closed", "archived"]
TaskPriority = Literal["low", "medium", "high"]
EvidenceKind = Literal["exhibit", "witness"]


class LawyerProfileResponse(BaseModel):
    """Authenticated lawyer's Bar Council profile and verification status."""

    user_id: str
    full_name: str
    enrolment_no: str
    state_bar_council: str
    practice_areas: list[str]
    courts: list[str]
    languages: list[str]
    verification_status: str
    verified_at: datetime | None = None
    rejection_reason: str | None = None


class LawyerProfileUpdateRequest(BaseModel):
    """Editable fields on a lawyer profile (cannot change verification_status)."""

    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    state_bar_council: str | None = Field(default=None, min_length=2, max_length=128)
    practice_areas: list[str] | None = None
    courts: list[str] | None = None
    languages: list[str] | None = None


class CaseCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    case_number: str | None = Field(default=None, max_length=128)
    court: str | None = Field(default=None, max_length=255)
    case_type: str | None = Field(default=None, max_length=64)
    stage: str | None = Field(default=None, max_length=64)
    client_name: str | None = Field(default=None, max_length=255)
    opposite_party: str | None = Field(default=None, max_length=255)
    status: CaseStatus = "open"
    tags: list[str] = Field(default_factory=list)


class CaseUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    case_number: str | None = Field(default=None, max_length=128)
    court: str | None = Field(default=None, max_length=255)
    case_type: str | None = Field(default=None, max_length=64)
    stage: str | None = Field(default=None, max_length=64)
    client_name: str | None = Field(default=None, max_length=255)
    opposite_party: str | None = Field(default=None, max_length=255)
    status: CaseStatus | None = None
    tags: list[str] | None = None


class CaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_id: str
    title: str
    case_number: str | None = None
    court: str | None = None
    case_type: str | None = None
    stage: str | None = None
    client_name: str | None = None
    opposite_party: str | None = None
    status: str
    tags: list[str]
    created_at: datetime
    document_count: int = 0
    next_hearing_date: date | None = None


class CaseListResponse(BaseModel):
    items: list[CaseResponse]
    total: int
    page: int
    page_size: int


class LinkDocumentRequest(BaseModel):
    document_id: str = Field(min_length=1, max_length=64)


class CaseNoteCreateRequest(BaseModel):
    body: str = Field(min_length=1, max_length=10000)
    clause_id: str | None = Field(default=None, max_length=36)


class CaseNoteUpdateRequest(BaseModel):
    body: str = Field(min_length=1, max_length=10000)


class CaseNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    clause_id: str | None = None
    body: str
    created_at: datetime
    updated_at: datetime


class HearingCreateRequest(BaseModel):
    hearing_date: date
    stage: str | None = Field(default=None, max_length=128)
    outcome: str | None = None
    next_date: date | None = None
    notes: str | None = None
    reminder_offsets_days: list[int] = Field(default_factory=lambda: [7, 1, 0])


class HearingUpdateRequest(BaseModel):
    hearing_date: date | None = None
    stage: str | None = Field(default=None, max_length=128)
    outcome: str | None = None
    next_date: date | None = None
    notes: str | None = None
    reminder_offsets_days: list[int] | None = None


class HearingResponse(BaseModel):
    id: str
    case_id: str
    case_title: str | None = None
    hearing_date: date
    stage: str | None = None
    outcome: str | None = None
    next_date: date | None = None
    notes: str | None = None
    reminder_offsets_days: list[int]
    reminder_times: list[datetime]


class CaseTaskCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    due_date: date | None = None
    priority: TaskPriority = "medium"


class CaseTaskUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    due_date: date | None = None
    priority: TaskPriority | None = None
    done: bool | None = None


class CaseTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    title: str
    due_date: date | None = None
    priority: str
    done: bool


class CaseEvidenceCreateRequest(BaseModel):
    kind: EvidenceKind = "exhibit"
    title: str = Field(min_length=1, max_length=255)
    status: str = Field(default="pending", max_length=32)


class CaseEvidenceUpdateRequest(BaseModel):
    kind: EvidenceKind | None = None
    title: str | None = Field(default=None, min_length=1, max_length=255)
    status: str | None = Field(default=None, max_length=32)


class CaseEvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    kind: str
    title: str
    status: str


class CaseAuthorityCreateRequest(BaseModel):
    law_chunk_id: str = Field(min_length=1, max_length=36)
    note: str | None = Field(default=None, max_length=2000)


class CaseAuthorityResponse(BaseModel):
    id: str
    case_id: str
    law_chunk_id: str
    law_name: str
    section: str
    text: str
    source_url: str
    note: str | None = None


class LawyerDashboardResponse(BaseModel):
    open_cases: int
    hearings_this_week: int
    overdue_tasks: int
    documents_processing: int


class LawyerTimelineEvent(BaseModel):
    event_type: Literal["document", "filing", "deadline", "hearing", "note"]
    date: str | None = None
    title: str
    context: str = ""
    document_id: str | None = None
    document_title: str | None = None
    confirmed: bool | None = None


class LawyerTimelineResponse(BaseModel):
    case_id: str
    title: str
    document_count: int
    events: list[LawyerTimelineEvent]
    undated_events: list[LawyerTimelineEvent]


class LawSearchResultItem(BaseModel):
    law_chunk_id: str
    law_name: str
    section: str
    text: str
    source_url: str
    score: float
