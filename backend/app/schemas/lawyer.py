"""Pydantic schemas for lawyer profile, cases, hearings, tasks, notes, and law search (R5)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import OutputLanguage, RiskLevel
from app.schemas.chat import CitationSource

CaseStatus = Literal["open", "closed", "archived"]
TaskPriority = Literal["low", "medium", "high"]
EvidenceKind = Literal["exhibit", "witness"]
LawyerDraftTemplateId = Literal[
    "reply_to_notice",
    "written_statement_outline",
    "affidavit_skeleton",
]
ClauseViewMode = Literal["professional", "plain"]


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


# ---- R6: Case Brief, Case Chat, Lawyer Drafts, Professional Mode, Compare, Export ----


class BriefSource(BaseModel):
    """Source pointer attached to every statement in a case brief (L4)."""

    source_id: str | None = None
    source_kind: Literal[
        "clause",
        "analysis",
        "deadline",
        "hearing",
        "note",
        "task",
        "evidence",
        "authority",
        "case",
    ] = "clause"
    document_id: str | None = None
    document_title: str | None = None
    page_no: int | None = None
    clause_no: str | None = None
    ref_id: str | None = None


class SourcedStatement(BaseModel):
    """Brief statement backed by at least one verified source reference."""

    text: str = Field(min_length=1)
    sources: list[BriefSource] = Field(min_length=1)


class ChronologyItem(BaseModel):
    """Dated chronology entry in a case brief."""

    date: str | None = None
    text: str = Field(min_length=1)
    sources: list[BriefSource] = Field(min_length=1)


class RiskIssueItem(BaseModel):
    """Risk or contested issue item in a case brief."""

    risk_level: RiskLevel = "yellow"
    text: str = Field(min_length=1)
    sources: list[BriefSource] = Field(min_length=1)


class BriefTaskItem(BaseModel):
    """Open task included in the case brief."""

    task_id: str
    title: str
    due_date: str | None = None
    priority: str
    sources: list[BriefSource] = Field(min_length=1)


class BriefNoteItem(BaseModel):
    """Recent lawyer note included in the case brief."""

    note_id: str
    body: str
    clause_id: str | None = None
    created_at: str
    sources: list[BriefSource] = Field(min_length=1)


class BriefEvidenceItem(BaseModel):
    """Evidence/witness checklist item included in the case brief."""

    evidence_id: str
    kind: str
    title: str
    status: str
    sources: list[BriefSource] = Field(min_length=1)


class BriefAuthorityItem(BaseModel):
    """Saved authority item included in the case brief."""

    authority_id: str
    law_name: str
    section: str
    source_url: str
    note: str | None = None
    sources: list[BriefSource] = Field(min_length=1)


class CaseBriefHeader(BaseModel):
    """Header metadata shown at the top of the pre-trial brief."""

    case_id: str
    title: str
    case_number: str | None = None
    court: str | None = None
    client_name: str | None = None
    opposite_party: str | None = None
    stage: str | None = None
    status: str
    next_hearing_date: str | None = None
    days_to_next_hearing: int | None = None


class CaseBriefData(BaseModel):
    """Validated JSON structure stored in case_briefs.brief_json (L4)."""

    header: CaseBriefHeader
    snapshot: list[SourcedStatement] = Field(default_factory=list, max_length=5)
    key_facts: list[SourcedStatement] = Field(default_factory=list)
    chronology: list[ChronologyItem] = Field(default_factory=list)
    claims_and_amounts: list[SourcedStatement] = Field(default_factory=list)
    risks_and_issues: list[RiskIssueItem] = Field(default_factory=list)
    open_tasks: list[BriefTaskItem] = Field(default_factory=list)
    latest_notes: list[BriefNoteItem] = Field(default_factory=list)
    evidence: list[BriefEvidenceItem] = Field(default_factory=list)
    authorities: list[BriefAuthorityItem] = Field(default_factory=list)
    verify_points: list[SourcedStatement] = Field(default_factory=list)
    disclaimer: str = (
        "AI-assisted summary. Verify against the original documents before relying on it."
    )


class CaseBriefGenerateRequest(BaseModel):
    lang: OutputLanguage | None = None


class CaseBriefPatchRequest(BaseModel):
    """Editable sections on the latest stored brief (sets edited_by_user=True)."""

    snapshot: list[SourcedStatement] | None = Field(default=None, max_length=5)
    key_facts: list[SourcedStatement] | None = None
    chronology: list[ChronologyItem] | None = None
    claims_and_amounts: list[SourcedStatement] | None = None
    risks_and_issues: list[RiskIssueItem] | None = None
    verify_points: list[SourcedStatement] | None = None


class CaseBriefResponse(BaseModel):
    id: str
    case_id: str
    version: int
    generated_at: datetime
    edited_by_user: bool
    is_stale: bool
    brief: CaseBriefData


class CaseChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    lang: OutputLanguage | None = None


class CaseChatAnswerResponse(BaseModel):
    chat_id: str | None = None
    case_id: str
    message_id: str | None = None
    question_message_id: str | None = None
    answer: str
    found: bool
    weak_retrieval: bool = False
    unverified_citations_dropped: bool = False
    language: OutputLanguage
    citations: list[CitationSource] = Field(default_factory=list)
    disclaimer: str


class CaseChatMessageItem(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    text: str
    language: str
    sources: list[CitationSource] = Field(default_factory=list)
    created_at: datetime


class CaseChatHistoryResponse(BaseModel):
    case_id: str
    messages: list[CaseChatMessageItem] = Field(default_factory=list)


class LawyerDraftRequest(BaseModel):
    template: LawyerDraftTemplateId
    answers: dict[str, str] = Field(default_factory=dict)
    lang: OutputLanguage | None = None
    case_id: str | None = None
    selected_clause_ids: list[str] = Field(default_factory=list)
    selected_note_ids: list[str] = Field(default_factory=list)


class LawyerDraftResponse(BaseModel):
    template: LawyerDraftTemplateId
    language: OutputLanguage
    title: str
    draft_text: str
    case_id: str | None = None
    used_case_facts_count: int = 0
    disclaimer: str
    model: str


class LawyerClauseItem(BaseModel):
    id: str
    document_id: str
    page_no: int
    clause_no: str
    text: str
    risk_level: RiskLevel | None = None
    risk_reason: str | None = None
    summary: str | None = None
    section_references: list[str] = Field(default_factory=list)
    wording: str = ""
    mode: ClauseViewMode


class LawyerClausesResponse(BaseModel):
    document_id: str
    document_title: str
    mode: ClauseViewMode
    clauses: list[LawyerClauseItem] = Field(default_factory=list)


class CaseCompareRequest(BaseModel):
    document_a_id: str = Field(..., min_length=1)
    document_b_id: str = Field(..., min_length=1)
    lang: OutputLanguage | None = None


class CaseExportResponse(BaseModel):
    case: CaseResponse
    brief: CaseBriefResponse | None = None
    timeline: LawyerTimelineResponse
    notes: list[CaseNoteResponse] = Field(default_factory=list)
    hearings: list[HearingResponse] = Field(default_factory=list)
    tasks: list[CaseTaskResponse] = Field(default_factory=list)
    evidence: list[CaseEvidenceResponse] = Field(default_factory=list)
    authorities: list[CaseAuthorityResponse] = Field(default_factory=list)
    exported_at: datetime
    disclaimer: str
