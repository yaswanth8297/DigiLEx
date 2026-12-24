"""Pydantic schemas for Admin API read and write endpoints (A1-A13).

Safety invariant: NO schema here exposes document text, clause text, masked text,
PII mappings, raw chat histories, case briefs, password hashes, or TOTP secrets.
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field

AdminRoleDecision = Literal["approve", "reject", "revoke"]
ContentKind = Literal["glossary", "rights_card", "checklist", "aid_contact"]
UserRoleValue = Literal["citizen", "lawyer", "admin"]


class DailyCountPoint(BaseModel):
    """Single day bucket for aggregate time-series charts."""

    day: str
    count: int


class DailyLlmPoint(BaseModel):
    """Single day bucket for LLM calls, tokens, and estimated cost."""

    day: str
    calls: int
    tokens_in: int
    tokens_out: int
    estimated_cost: float


class AdminMetricsResponse(BaseModel):
    """Aggregated operational and cost metrics with zero user content (A1)."""

    users_by_role: dict[str, int]
    users_by_status: dict[str, int]
    new_users_per_day: list[DailyCountPoint]
    documents_processed_per_day: list[DailyCountPoint]
    questions_per_day: list[DailyCountPoint]
    median_processing_seconds: float | None = None
    p95_processing_seconds: float | None = None
    failed_jobs_total: int
    queue_depth: int
    llm_calls_total: int
    llm_tokens_in_total: int
    llm_tokens_out_total: int
    llm_estimated_cost_total: float
    llm_per_day: list[DailyLlmPoint]


class AdminUserItem(BaseModel):
    """Summary user record for paginated admin tables (A2)."""

    id: str
    email: str
    role: str
    status: str
    verification_status: str | None = None
    last_login_at: datetime | None = None
    created_at: datetime


class AdminUserDetail(AdminUserItem):
    """Detailed user metadata with activity counts only (no document/chat content) (A2)."""

    document_count: int
    chat_count: int
    must_change_password: bool
    totp_enabled: bool


class AdminUserListResponse(BaseModel):
    """Paginated list of users."""

    items: list[AdminUserItem]
    total: int
    page: int
    page_size: int


class AdminPendingLawyerItem(BaseModel):
    """Pending lawyer verification queue record (A3)."""

    user_id: str
    email: str
    full_name: str
    enrolment_no: str
    state_bar_council: str
    practice_areas: list[str]
    courts: list[str]
    languages: list[str]
    verification_status: str
    rejection_reason: str | None = None
    created_at: datetime


class AdminPendingLawyerListResponse(BaseModel):
    """Paginated list of lawyers awaiting verification."""

    items: list[AdminPendingLawyerItem]
    total: int
    page: int
    page_size: int


class AdminAuditLogItem(BaseModel):
    """Read-only view of an append-only audit log row (A4)."""

    id: str
    actor_id: str | None = None
    actor_role: str
    action: str
    target_type: str
    target_id: str | None = None
    before_json: dict[str, Any] | None = None
    after_json: dict[str, Any] | None = None
    ip: str | None = None
    user_agent: str | None = None
    request_id: str | None = None
    created_at: datetime


class AdminAuditLogListResponse(BaseModel):
    items: list[AdminAuditLogItem]
    total: int
    page: int
    page_size: int


class AdminRequestLogItem(BaseModel):
    """Metadata-only request log entry (A5)."""

    id: str
    request_id: str | None = None
    method: str
    path_template: str
    status: int
    latency_ms: float
    user_id: str | None = None
    created_at: datetime


class AdminRequestLogListResponse(BaseModel):
    items: list[AdminRequestLogItem]
    total: int
    page: int
    page_size: int


class AdminFailedJobItem(BaseModel):
    """Metadata-only failed processing job summary (A5)."""

    id: str
    document_id: str
    step: str
    status: str
    error: str | None = None
    updated_at: datetime


class AdminErrorLogsResponse(BaseModel):
    """Combined HTTP error logs (>= 400) and failed background jobs (A5)."""

    request_errors: list[AdminRequestLogItem]
    failed_jobs: list[AdminFailedJobItem]
    total_request_errors: int
    total_failed_jobs: int
    page: int
    page_size: int


class AdminLlmLogItem(BaseModel):
    """Metadata-only LLM call log entry (A5, A8)."""

    id: str
    feature: str
    provider: str
    model: str
    tokens_in: int
    tokens_out: int
    latency_ms: float
    status: str
    estimated_cost: float
    user_id: str | None = None
    created_at: datetime


class AdminLlmLogListResponse(BaseModel):
    items: list[AdminLlmLogItem]
    total: int
    page: int
    page_size: int


class AdminSecurityEventItem(BaseModel):
    """Security event metadata entry (A6)."""

    id: str
    kind: str
    user_id: str | None = None
    ip: str | None = None
    user_agent: str | None = None
    created_at: datetime


class AdminSecurityEventListResponse(BaseModel):
    items: list[AdminSecurityEventItem]
    total: int
    page: int
    page_size: int


class AdminContentItemResponse(BaseModel):
    """Curated bilingual content record with reviewed flag (A7)."""

    id: str
    kind: str
    language: str
    data_json: dict[str, Any]


class AdminLawSummaryItem(BaseModel):
    """Aggregated law corpus summary (no user content) (A7)."""

    law_name: str
    section_count: int
    source_url: str


class AdminAiSettingsResponse(BaseModel):
    """Current AI provider, model, rate limit, price table, and prompt versions (A8)."""

    provider: str
    model: str
    fallback_provider: str
    fallback_model: str
    rpm_limit: int
    price_table_per_1m: dict[str, list[float]]
    prompt_versions: dict[str, str]


class AdminFeatureFlagItem(BaseModel):
    """Single runtime feature flag state (A9)."""

    key: str
    enabled: bool
    description: str
    updated_by: str | None = None
    updated_at: datetime


class AdminSiteSettingItem(BaseModel):
    """Runtime site setting row (A9, A12)."""

    key: str
    value_json: dict[str, Any]
    updated_by: str | None = None
    updated_at: datetime


class AdminAnnouncementItem(BaseModel):
    """Bilingual announcement banner record (A10)."""

    id: str
    text_en: str
    text_te: str
    starts_at: datetime
    ends_at: datetime
    created_by: str | None = None
    created_at: datetime


class AdminFeedbackItem(BaseModel):
    """Flagged answer feedback entry showing question, answer, and cited sources only (A11)."""

    message_id: str
    feedback: str
    question: str
    answer: str
    cited_sources: list[dict[str, Any]]
    language: str
    resolved: bool
    resolution_note: str | None = None
    created_at: datetime


class AdminFeedbackListResponse(BaseModel):
    items: list[AdminFeedbackItem]
    total: int
    page: int
    page_size: int


class AdminAccountItem(BaseModel):
    """Administrator account summary (A13)."""

    id: str
    email: str
    status: str
    totp_enabled: bool
    must_change_password: bool
    last_login_at: datetime | None = None
    created_at: datetime


# ---- Write Request Schemas (Step 2) ----


class AdminUserRoleUpdateRequest(BaseModel):
    role: UserRoleValue
    reason: str = Field(default="", max_length=255)


class AdminReasonRequest(BaseModel):
    reason: str = Field(default="", max_length=255)


class AdminLawyerDecisionRequest(BaseModel):
    decision: AdminRoleDecision
    reason: str = Field(default="", max_length=500)


class AdminContentCreateRequest(BaseModel):
    language: Literal["en", "te"] = "en"
    data_json: dict[str, Any]
    reviewed: bool = False


class AdminContentUpdateRequest(BaseModel):
    data_json: dict[str, Any] | None = None
    reviewed: bool | None = None


class AdminLawIngestRequest(BaseModel):
    law_name: str = Field(min_length=2, max_length=255)
    source_url: str = Field(default="", max_length=512)
    sections: list[dict[str, str]]


class AdminAiSettingsUpdateRequest(BaseModel):
    provider: str | None = None
    model: str | None = None
    rpm_limit: int | None = Field(default=None, ge=1, le=120)
    price_table_per_1m: dict[str, list[float]] | None = None


class AdminAiTestResponse(BaseModel):
    ok: bool
    provider: str
    model: str
    latency_ms: float
    sample_output_preview: str


class AdminFlagUpdateRequest(BaseModel):
    enabled: bool


class AdminSettingsUpdateRequest(BaseModel):
    maintenance_mode: dict[str, Any] | None = None
    log_retention_days: dict[str, Any] | None = None


class AdminAnnouncementCreateRequest(BaseModel):
    text_en: str = Field(min_length=1, max_length=500)
    text_te: str = Field(min_length=1, max_length=500)
    starts_at: datetime
    ends_at: datetime


class AdminFeedbackResolveRequest(BaseModel):
    note: str = Field(default="", max_length=500)


class AdminCreateRequest(BaseModel):
    email: EmailStr
    initial_password: str = Field(min_length=12, max_length=128)


class AdminActionResponse(BaseModel):
    status: str = "ok"
    id: str | None = None
    detail: str | None = None
