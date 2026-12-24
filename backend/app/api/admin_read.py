"""Admin read-only endpoints: metrics, users, verification queue, logs, CSV, settings (A1-A13).

Every route requires get_current_admin. No route returns document text, clause text,
raw chat histories, case briefs, or secrets.
"""

import csv
import io
import statistics
from collections import defaultdict
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import asc, desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models import (
    Announcement,
    AuditLog,
    Chat,
    ContentItem,
    Document,
    FeatureFlag,
    Job,
    LawChunk,
    LawyerProfile,
    LlmUsage,
    Message,
    RequestLog,
    SecurityEvent,
    SiteSetting,
    User,
)
from app.schemas.admin import (
    AdminAccountItem,
    AdminAiSettingsResponse,
    AdminAnnouncementItem,
    AdminAuditLogItem,
    AdminAuditLogListResponse,
    AdminContentItemResponse,
    AdminErrorLogsResponse,
    AdminFailedJobItem,
    AdminFeatureFlagItem,
    AdminFeedbackItem,
    AdminFeedbackListResponse,
    AdminLawSummaryItem,
    AdminLlmLogItem,
    AdminLlmLogListResponse,
    AdminMetricsResponse,
    AdminPendingLawyerItem,
    AdminPendingLawyerListResponse,
    AdminRequestLogItem,
    AdminRequestLogListResponse,
    AdminSecurityEventItem,
    AdminSecurityEventListResponse,
    AdminSiteSettingItem,
    AdminUserDetail,
    AdminUserItem,
    AdminUserListResponse,
    ContentKind,
    DailyCountPoint,
    DailyLlmPoint,
)
from app.services.llm_usage import DEFAULT_PRICE_TABLE_PER_1M
from app.services.prompts import PROMPT_VERSIONS
from app.services.settings_store import get_site_setting

router = APIRouter(prefix="/admin", tags=["admin"])


def _escape_csv_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@"):
        return f"'{text}"
    return text


def _stream_csv(headers: list[str], rows: Iterable[list[Any]], filename: str) -> StreamingResponse:
    def _generate() -> Iterator[str]:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(headers)
        yield buf.getvalue()
        buf.seek(0)
        buf.truncate(0)
        for row in rows:
            writer.writerow([_escape_csv_cell(v) for v in row])
            yield buf.getvalue()
            buf.seek(0)
            buf.truncate(0)

    return StreamingResponse(
        _generate(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _day_key(dt: datetime | None) -> str:
    if dt is None:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.strftime("%Y-%m-%d")


def _parse_iso_dt(raw: str | None) -> datetime | None:
    if not raw or not raw.strip():
        return None
    try:
        parsed = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return round(float(ordered[idx]), 2)


@router.get("/metrics", response_model=AdminMetricsResponse)
def admin_metrics(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminMetricsResponse:
    """Return SQL-aggregated platform, job, and LLM metrics with zero user content (A1)."""
    cutoff = datetime.now(UTC) - timedelta(days=30)

    role_rows = db.execute(select(User.role, func.count(User.id)).group_by(User.role)).all()
    status_rows = db.execute(select(User.status, func.count(User.id)).group_by(User.status)).all()
    users_by_role = {str(role): int(cnt) for role, cnt in role_rows}
    users_by_status = {str(st): int(cnt) for st, cnt in status_rows}

    new_users_map: dict[str, int] = defaultdict(int)
    for (created_at,) in db.execute(
        select(User.created_at).where(User.created_at >= cutoff)
    ).all():
        new_users_map[_day_key(created_at)] += 1

    docs_map: dict[str, int] = defaultdict(int)
    for (created_at,) in db.execute(
        select(Document.created_at).where(Document.status == "ready", Document.created_at >= cutoff)
    ).all():
        docs_map[_day_key(created_at)] += 1

    questions_map: dict[str, int] = defaultdict(int)
    for (created_at,) in db.execute(
        select(Message.created_at).where(Message.role == "user", Message.created_at >= cutoff)
    ).all():
        questions_map[_day_key(created_at)] += 1

    durations: list[float] = []
    for created_at, updated_at in db.execute(
        select(Document.created_at, Job.updated_at)
        .join(Job, Job.document_id == Document.id)
        .where(
            Document.status == "ready",
            Job.status == "completed",
            Document.created_at >= cutoff,
        )
    ).all():
        if created_at and updated_at:
            c = created_at if created_at.tzinfo else created_at.replace(tzinfo=UTC)
            u = updated_at if updated_at.tzinfo else updated_at.replace(tzinfo=UTC)
            diff = (u - c).total_seconds()
            if diff >= 0:
                durations.append(diff)

    failed_jobs_total = int(
        db.scalar(select(func.count(Job.id)).where(Job.status == "failed")) or 0
    )
    queue_depth = int(
        db.scalar(select(func.count(Job.id)).where(Job.status.in_(("queued", "running")))) or 0
    )

    llm_rows = db.execute(
        select(
            LlmUsage.created_at,
            LlmUsage.tokens_in,
            LlmUsage.tokens_out,
            LlmUsage.estimated_cost,
        ).where(LlmUsage.created_at >= cutoff)
    ).all()
    llm_by_day: dict[str, list[float]] = defaultdict(lambda: [0, 0, 0, 0.0])
    llm_calls_total = 0
    llm_tokens_in_total = 0
    llm_tokens_out_total = 0
    llm_cost_total = 0.0
    for created_at, t_in, t_out, cost in llm_rows:
        llm_calls_total += 1
        llm_tokens_in_total += int(t_in or 0)
        llm_tokens_out_total += int(t_out or 0)
        llm_cost_total += float(cost or 0.0)
        bucket = llm_by_day[_day_key(created_at)]
        bucket[0] += 1
        bucket[1] += int(t_in or 0)
        bucket[2] += int(t_out or 0)
        bucket[3] += float(cost or 0.0)

    return AdminMetricsResponse(
        users_by_role=users_by_role,
        users_by_status=users_by_status,
        new_users_per_day=[
            DailyCountPoint(day=d, count=c) for d, c in sorted(new_users_map.items())
        ],
        documents_processed_per_day=[
            DailyCountPoint(day=d, count=c) for d, c in sorted(docs_map.items())
        ],
        questions_per_day=[
            DailyCountPoint(day=d, count=c) for d, c in sorted(questions_map.items())
        ],
        median_processing_seconds=(
            round(float(statistics.median(durations)), 2) if durations else None
        ),
        p95_processing_seconds=_percentile(durations, 95.0),
        failed_jobs_total=failed_jobs_total,
        queue_depth=queue_depth,
        llm_calls_total=llm_calls_total,
        llm_tokens_in_total=llm_tokens_in_total,
        llm_tokens_out_total=llm_tokens_out_total,
        llm_estimated_cost_total=round(llm_cost_total, 6),
        llm_per_day=[
            DailyLlmPoint(
                day=d,
                calls=int(vals[0]),
                tokens_in=int(vals[1]),
                tokens_out=int(vals[2]),
                estimated_cost=round(float(vals[3]), 6),
            )
            for d, vals in sorted(llm_by_day.items())
        ],
    )


@router.get("/users", response_model=AdminUserListResponse)
def admin_list_users(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str | None, Query()] = None,
    role: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AdminUserListResponse:
    """List users with search, role/status filters, and server-side pagination (A2)."""
    stmt = select(User)
    count_stmt = select(func.count(User.id))
    if q and q.strip():
        pattern = f"%{q.strip().lower()}%"
        stmt = stmt.where(func.lower(User.email).like(pattern))
        count_stmt = count_stmt.where(func.lower(User.email).like(pattern))
    if role:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)
    if status:
        stmt = stmt.where(User.status == status)
        count_stmt = count_stmt.where(User.status == status)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(desc(User.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    items: list[AdminUserItem] = []
    for user in rows:
        profile = db.get(LawyerProfile, user.id) if user.role == "lawyer" else None
        items.append(
            AdminUserItem(
                id=user.id,
                email=user.email,
                role=user.role,
                status=user.status,
                verification_status=profile.verification_status if profile else None,
                last_login_at=user.last_login_at,
                created_at=user.created_at,
            )
        )
    return AdminUserListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/users/{user_id}", response_model=AdminUserDetail)
def admin_get_user(
    user_id: str,
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminUserDetail:
    """Return user metadata and activity counts without exposing any user text (A2)."""
    user = db.get(User, user_id)
    if user is None:
        raise AppError(status_code=404, code="USER_NOT_FOUND", message="User not found")
    profile = db.get(LawyerProfile, user.id) if user.role == "lawyer" else None
    doc_count = int(
        db.scalar(select(func.count(Document.id)).where(Document.user_id == user.id)) or 0
    )
    chat_count = int(db.scalar(select(func.count(Chat.id)).where(Chat.user_id == user.id)) or 0)
    return AdminUserDetail(
        id=user.id,
        email=user.email,
        role=user.role,
        status=user.status,
        verification_status=profile.verification_status if profile else None,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        document_count=doc_count,
        chat_count=chat_count,
        must_change_password=bool(user.must_change_password),
        totp_enabled=bool(user.totp_enabled),
    )


@router.get("/lawyers/pending", response_model=AdminPendingLawyerListResponse)
def admin_pending_lawyers(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    verification_status: Annotated[str, Query()] = "pending",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AdminPendingLawyerListResponse:
    """Return paginated queue of lawyer profiles for verification review (A3)."""
    base = (
        select(LawyerProfile, User)
        .join(User, User.id == LawyerProfile.user_id)
        .where(LawyerProfile.verification_status == verification_status)
    )
    total = int(
        db.scalar(
            select(func.count(LawyerProfile.user_id)).where(
                LawyerProfile.verification_status == verification_status
            )
        )
        or 0
    )
    rows = db.execute(
        base.order_by(asc(User.created_at)).offset((page - 1) * page_size).limit(page_size)
    ).all()
    items = [
        AdminPendingLawyerItem(
            user_id=profile.user_id,
            email=user.email,
            full_name=profile.full_name,
            enrolment_no=profile.enrolment_no,
            state_bar_council=profile.state_bar_council,
            practice_areas=list(profile.practice_areas or []),
            courts=list(profile.courts or []),
            languages=list(profile.languages or []),
            verification_status=profile.verification_status,
            rejection_reason=profile.rejection_reason,
            created_at=user.created_at,
        )
        for profile, user in rows
    ]
    return AdminPendingLawyerListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/audit-logs", response_model=AdminAuditLogListResponse)
def admin_audit_logs(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    actor_id: Annotated[str | None, Query()] = None,
    action: Annotated[str | None, Query()] = None,
    target_type: Annotated[str | None, Query()] = None,
    date_from: Annotated[str | None, Query()] = None,
    date_to: Annotated[str | None, Query()] = None,
    format: Annotated[Literal["json", "csv"], Query()] = "json",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Any:
    """List append-only audit logs with filters, pagination, and streaming CSV export (A4)."""
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))
    if actor_id:
        stmt = stmt.where(AuditLog.actor_id == actor_id)
        count_stmt = count_stmt.where(AuditLog.actor_id == actor_id)
    if action:
        stmt = stmt.where(AuditLog.action.like(f"%{action}%"))
        count_stmt = count_stmt.where(AuditLog.action.like(f"%{action}%"))
    if target_type:
        stmt = stmt.where(AuditLog.target_type == target_type)
        count_stmt = count_stmt.where(AuditLog.target_type == target_type)
    dt_from = _parse_iso_dt(date_from)
    dt_to = _parse_iso_dt(date_to)
    if dt_from:
        stmt = stmt.where(AuditLog.created_at >= dt_from)
        count_stmt = count_stmt.where(AuditLog.created_at >= dt_from)
    if dt_to:
        stmt = stmt.where(AuditLog.created_at <= dt_to)
        count_stmt = count_stmt.where(AuditLog.created_at <= dt_to)

    if format == "csv":
        rows = list(db.scalars(stmt.order_by(desc(AuditLog.created_at)).limit(5000)).all())
        return _stream_csv(
            [
                "id",
                "created_at",
                "actor_id",
                "actor_role",
                "action",
                "target_type",
                "target_id",
                "ip",
                "request_id",
            ],
            (
                [
                    r.id,
                    r.created_at.isoformat(),
                    r.actor_id,
                    r.actor_role,
                    r.action,
                    r.target_type,
                    r.target_id,
                    r.ip,
                    r.request_id,
                ]
                for r in rows
            ),
            "audit_logs.csv",
        )

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(desc(AuditLog.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    items = [
        AdminAuditLogItem(
            id=r.id,
            actor_id=r.actor_id,
            actor_role=r.actor_role,
            action=r.action,
            target_type=r.target_type,
            target_id=r.target_id,
            before_json=r.before_json,
            after_json=r.after_json,
            ip=r.ip,
            user_agent=r.user_agent,
            request_id=r.request_id,
            created_at=r.created_at,
        )
        for r in rows
    ]
    return AdminAuditLogListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/logs/requests", response_model=AdminRequestLogListResponse)
def admin_request_logs(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    method: Annotated[str | None, Query()] = None,
    status: Annotated[int | None, Query()] = None,
    path_template: Annotated[str | None, Query()] = None,
    user_id: Annotated[str | None, Query()] = None,
    format: Annotated[Literal["json", "csv"], Query()] = "json",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Any:
    """List metadata-only HTTP request logs with optional CSV export (A5)."""
    stmt = select(RequestLog)
    count_stmt = select(func.count(RequestLog.id))
    if method:
        stmt = stmt.where(RequestLog.method == method.upper())
        count_stmt = count_stmt.where(RequestLog.method == method.upper())
    if status is not None:
        stmt = stmt.where(RequestLog.status == status)
        count_stmt = count_stmt.where(RequestLog.status == status)
    if path_template:
        stmt = stmt.where(RequestLog.path_template.like(f"%{path_template}%"))
        count_stmt = count_stmt.where(RequestLog.path_template.like(f"%{path_template}%"))
    if user_id:
        stmt = stmt.where(RequestLog.user_id == user_id)
        count_stmt = count_stmt.where(RequestLog.user_id == user_id)

    if format == "csv":
        rows = list(db.scalars(stmt.order_by(desc(RequestLog.created_at)).limit(5000)).all())
        return _stream_csv(
            ["id", "created_at", "method", "path_template", "status", "latency_ms", "user_id"],
            (
                [
                    r.id,
                    r.created_at.isoformat(),
                    r.method,
                    r.path_template,
                    r.status,
                    r.latency_ms,
                    r.user_id,
                ]
                for r in rows
            ),
            "request_logs.csv",
        )

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(desc(RequestLog.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return AdminRequestLogListResponse(
        items=[
            AdminRequestLogItem(
                id=r.id,
                request_id=r.request_id,
                method=r.method,
                path_template=r.path_template,
                status=r.status,
                latency_ms=r.latency_ms,
                user_id=r.user_id,
                created_at=r.created_at,
            )
            for r in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/logs/errors", response_model=AdminErrorLogsResponse)
def admin_error_logs(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    format: Annotated[Literal["json", "csv"], Query()] = "json",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Any:
    """List HTTP >= 400 errors and failed jobs (metadata only) (A5)."""
    err_stmt = select(RequestLog).where(RequestLog.status >= 400)
    job_stmt = select(Job).where(Job.status == "failed")

    if format == "csv":
        err_rows = list(
            db.scalars(err_stmt.order_by(desc(RequestLog.created_at)).limit(5000)).all()
        )
        return _stream_csv(
            ["id", "created_at", "method", "path_template", "status", "latency_ms", "request_id"],
            (
                [
                    r.id,
                    r.created_at.isoformat(),
                    r.method,
                    r.path_template,
                    r.status,
                    r.latency_ms,
                    r.request_id,
                ]
                for r in err_rows
            ),
            "error_logs.csv",
        )

    total_errs = int(
        db.scalar(select(func.count(RequestLog.id)).where(RequestLog.status >= 400)) or 0
    )
    total_jobs = int(db.scalar(select(func.count(Job.id)).where(Job.status == "failed")) or 0)
    req_rows = list(
        db.scalars(
            err_stmt.order_by(desc(RequestLog.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    job_rows = list(
        db.scalars(
            job_stmt.order_by(desc(Job.updated_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return AdminErrorLogsResponse(
        request_errors=[
            AdminRequestLogItem(
                id=r.id,
                request_id=r.request_id,
                method=r.method,
                path_template=r.path_template,
                status=r.status,
                latency_ms=r.latency_ms,
                user_id=r.user_id,
                created_at=r.created_at,
            )
            for r in req_rows
        ],
        failed_jobs=[
            AdminFailedJobItem(
                id=j.id,
                document_id=j.document_id,
                step=j.step,
                status=j.status,
                error=j.error,
                updated_at=j.updated_at,
            )
            for j in job_rows
        ],
        total_request_errors=total_errs,
        total_failed_jobs=total_jobs,
        page=page,
        page_size=page_size,
    )


@router.get("/logs/llm", response_model=AdminLlmLogListResponse)
def admin_llm_logs(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    feature: Annotated[str | None, Query()] = None,
    provider: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    format: Annotated[Literal["json", "csv"], Query()] = "json",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Any:
    """List metadata-only LLM usage logs with optional CSV export (A5, A8)."""
    stmt = select(LlmUsage)
    count_stmt = select(func.count(LlmUsage.id))
    if feature:
        stmt = stmt.where(LlmUsage.feature == feature)
        count_stmt = count_stmt.where(LlmUsage.feature == feature)
    if provider:
        stmt = stmt.where(LlmUsage.provider == provider)
        count_stmt = count_stmt.where(LlmUsage.provider == provider)
    if status:
        stmt = stmt.where(LlmUsage.status == status)
        count_stmt = count_stmt.where(LlmUsage.status == status)

    if format == "csv":
        rows = list(db.scalars(stmt.order_by(desc(LlmUsage.created_at)).limit(5000)).all())
        return _stream_csv(
            [
                "id",
                "created_at",
                "feature",
                "provider",
                "model",
                "tokens_in",
                "tokens_out",
                "latency_ms",
                "status",
                "estimated_cost",
            ],
            (
                [
                    r.id,
                    r.created_at.isoformat(),
                    r.feature,
                    r.provider,
                    r.model,
                    r.tokens_in,
                    r.tokens_out,
                    r.latency_ms,
                    r.status,
                    r.estimated_cost,
                ]
                for r in rows
            ),
            "llm_usage.csv",
        )

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(desc(LlmUsage.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return AdminLlmLogListResponse(
        items=[
            AdminLlmLogItem(
                id=r.id,
                feature=r.feature,
                provider=r.provider,
                model=r.model,
                tokens_in=r.tokens_in,
                tokens_out=r.tokens_out,
                latency_ms=r.latency_ms,
                status=r.status,
                estimated_cost=r.estimated_cost,
                user_id=r.user_id,
                created_at=r.created_at,
            )
            for r in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/security-events", response_model=AdminSecurityEventListResponse)
def admin_security_events(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    kind: Annotated[str | None, Query()] = None,
    user_id: Annotated[str | None, Query()] = None,
    format: Annotated[Literal["json", "csv"], Query()] = "json",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Any:
    """List security events with filters and optional streaming CSV export (A6)."""
    stmt = select(SecurityEvent)
    count_stmt = select(func.count(SecurityEvent.id))
    if kind:
        stmt = stmt.where(SecurityEvent.kind == kind)
        count_stmt = count_stmt.where(SecurityEvent.kind == kind)
    if user_id:
        stmt = stmt.where(SecurityEvent.user_id == user_id)
        count_stmt = count_stmt.where(SecurityEvent.user_id == user_id)

    if format == "csv":
        rows = list(db.scalars(stmt.order_by(desc(SecurityEvent.created_at)).limit(5000)).all())
        return _stream_csv(
            ["id", "created_at", "kind", "user_id", "ip", "user_agent"],
            (
                [r.id, r.created_at.isoformat(), r.kind, r.user_id, r.ip, r.user_agent]
                for r in rows
            ),
            "security_events.csv",
        )

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(desc(SecurityEvent.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return AdminSecurityEventListResponse(
        items=[
            AdminSecurityEventItem(
                id=r.id,
                kind=r.kind,
                user_id=r.user_id,
                ip=r.ip,
                user_agent=r.user_agent,
                created_at=r.created_at,
            )
            for r in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


# Declare /content/laws before /content/{kind} so FastAPI matches the static path first.
@router.get("/content/laws", response_model=list[AdminLawSummaryItem])
def admin_list_laws(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[AdminLawSummaryItem]:
    """List ingested law names with section counts and source URLs (A7)."""
    rows = db.execute(
        select(
            LawChunk.law_name,
            func.count(LawChunk.id),
            func.max(LawChunk.source_url),
        )
        .group_by(LawChunk.law_name)
        .order_by(LawChunk.law_name)
    ).all()
    return [
        AdminLawSummaryItem(
            law_name=str(name),
            section_count=int(cnt),
            source_url=str(url or ""),
        )
        for name, cnt, url in rows
    ]


@router.get("/content/{kind}", response_model=list[AdminContentItemResponse])
def admin_list_content(
    kind: ContentKind,
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    lang: Annotated[Literal["en", "te"] | None, Query()] = None,
    reviewed: Annotated[bool | None, Query()] = None,
) -> list[AdminContentItemResponse]:
    """List curated content items for admin editing (A7)."""
    stmt = select(ContentItem).where(ContentItem.kind == kind)
    if lang:
        stmt = stmt.where(ContentItem.language == lang)
    rows = list(db.scalars(stmt).all())
    items: list[AdminContentItemResponse] = []
    for row in rows:
        data = dict(row.data_json or {})
        if reviewed is not None and bool(data.get("reviewed", False)) != reviewed:
            continue
        items.append(
            AdminContentItemResponse(
                id=row.id,
                kind=row.kind,
                language=row.language,
                data_json=data,
            )
        )
    return items


@router.get("/ai/settings", response_model=AdminAiSettingsResponse)
def admin_get_ai_settings(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AdminAiSettingsResponse:
    """Return active AI provider, model, rate limit, price table, and prompt versions (A8)."""
    overrides = get_site_setting(db, "ai_settings", default={})
    raw_prices = overrides.get("price_table_per_1m")
    if isinstance(raw_prices, dict):
        price_table = {str(k): list(v) for k, v in raw_prices.items()}
    else:
        price_table = {k: [v[0], v[1]] for k, v in DEFAULT_PRICE_TABLE_PER_1M.items()}
    return AdminAiSettingsResponse(
        provider=str(overrides.get("provider") or settings.llm_provider),
        model=str(overrides.get("model") or settings.gemini_model),
        fallback_provider=settings.llm_fallback_provider,
        fallback_model=settings.llm_fallback_model,
        rpm_limit=int(overrides.get("rpm_limit") or settings.llm_rpm_limit),
        price_table_per_1m=price_table,
        prompt_versions=dict(PROMPT_VERSIONS),
    )


@router.get("/flags", response_model=list[AdminFeatureFlagItem])
def admin_list_flags(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[AdminFeatureFlagItem]:
    """List all runtime feature flags (A9)."""
    rows = list(db.scalars(select(FeatureFlag).order_by(FeatureFlag.key)).all())
    return [
        AdminFeatureFlagItem(
            key=r.key,
            enabled=bool(r.enabled),
            description=r.description,
            updated_by=r.updated_by,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


@router.get("/settings", response_model=list[AdminSiteSettingItem])
def admin_list_settings(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[AdminSiteSettingItem]:
    """List runtime site settings (maintenance mode, retention, etc.) (A9, A12)."""
    rows = list(db.scalars(select(SiteSetting).order_by(SiteSetting.key)).all())
    return [
        AdminSiteSettingItem(
            key=r.key,
            value_json=dict(r.value_json or {}),
            updated_by=r.updated_by,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


@router.get("/announcements", response_model=list[AdminAnnouncementItem])
def admin_list_announcements(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[AdminAnnouncementItem]:
    """List all scheduled and historical bilingual announcements (A10)."""
    rows = list(db.scalars(select(Announcement).order_by(desc(Announcement.starts_at))).all())
    return [
        AdminAnnouncementItem(
            id=r.id,
            text_en=r.text_en,
            text_te=r.text_te,
            starts_at=r.starts_at,
            ends_at=r.ends_at,
            created_by=r.created_by,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/feedback", response_model=AdminFeedbackListResponse)
def admin_list_feedback(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    resolved: Annotated[bool | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AdminFeedbackListResponse:
    """List thumbs-down and reported answers (question, answer, cited sources only) (A11)."""
    resolutions = get_site_setting(db, "feedback_resolutions", default={})
    rows = list(
        db.scalars(
            select(Message)
            .where(
                Message.role == "assistant",
                (Message.feedback == "down") | (Message.feedback.like("report%")),
            )
            .order_by(desc(Message.created_at))
        ).all()
    )

    items: list[AdminFeedbackItem] = []
    for answer_msg in rows:
        meta = resolutions.get(answer_msg.id) if isinstance(resolutions, dict) else None
        is_resolved = bool(meta.get("resolved", False)) if isinstance(meta, dict) else False
        if resolved is not None and is_resolved != resolved:
            continue
        prev_q = db.scalar(
            select(Message.text)
            .where(
                Message.chat_id == answer_msg.chat_id,
                Message.role == "user",
                Message.created_at <= answer_msg.created_at,
            )
            .order_by(desc(Message.created_at))
            .limit(1)
        )
        items.append(
            AdminFeedbackItem(
                message_id=answer_msg.id,
                feedback=str(answer_msg.feedback or ""),
                question=str(prev_q or ""),
                answer=answer_msg.text,
                cited_sources=list(answer_msg.sources_json or []),
                language=answer_msg.language,
                resolved=is_resolved,
                resolution_note=(
                    str(meta.get("note"))
                    if isinstance(meta, dict) and meta.get("note")
                    else None
                ),
                created_at=answer_msg.created_at,
            )
        )

    total = len(items)
    start = (page - 1) * page_size
    return AdminFeedbackListResponse(
        items=items[start : start + page_size],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/admins", response_model=list[AdminAccountItem])
def admin_list_admins(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[AdminAccountItem]:
    """List administrator accounts (A13)."""
    rows = list(
        db.scalars(select(User).where(User.role == "admin").order_by(asc(User.created_at))).all()
    )
    return [
        AdminAccountItem(
            id=r.id,
            email=r.email,
            status=r.status,
            totp_enabled=bool(r.totp_enabled),
            must_change_password=bool(r.must_change_password),
            last_login_at=r.last_login_at,
            created_at=r.created_at,
        )
        for r in rows
    ]
