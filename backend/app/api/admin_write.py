"""Admin write routes (A2-A13). Every route requires get_current_admin and calls audit()."""

import logging
import time
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import (
    get_current_admin,
    get_embeddings,
    get_llm,
    get_storage,
    require_recent_password,
)
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import hash_password
from app.models import (
    AdminRecoveryCode,
    Announcement,
    ContentItem,
    Document,
    FeatureFlag,
    LawyerProfile,
    Message,
    SiteSetting,
    User,
)
from app.schemas.admin import (
    AdminActionResponse,
    AdminAiSettingsUpdateRequest,
    AdminAiTestResponse,
    AdminAnnouncementCreateRequest,
    AdminContentCreateRequest,
    AdminContentItemResponse,
    AdminContentUpdateRequest,
    AdminCreateRequest,
    AdminFeedbackResolveRequest,
    AdminFlagUpdateRequest,
    AdminLawIngestRequest,
    AdminLawyerDecisionRequest,
    AdminReasonRequest,
    AdminSettingsUpdateRequest,
    AdminUserRoleUpdateRequest,
    ContentKind,
)
from app.services.audit import audit
from app.services.embeddings import EmbeddingProvider
from app.services.law_ingest import ingest_law_sections, parse_law_json_payload
from app.services.llm import LLMError, LLMProvider
from app.services.llm_usage import llm_usage_context
from app.services.security_events import record_security_event
from app.services.settings_store import invalidate_runtime_caches
from app.services.storage import StorageError, StorageService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])

_FIXED_AI_TEST_PROMPT = (
    "System health check only. Respond with a single short sentence confirming readiness."
)


def _active_admin_count(db: Session) -> int:
    return int(
        db.scalar(
            select(func.count(User.id)).where(User.role == "admin", User.status == "active")
        )
        or 0
    )


def _get_user_or_404(db: Session, user_id: str) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise AppError(status_code=404, code="USER_NOT_FOUND", message="User not found")
    return user


def _delete_user_background(
    target_user_id: str,
    target_email: str,
    actor_id: str,
    session_factory: sessionmaker[Session],
    storage: StorageService,
) -> None:
    """Remove all stored files, DB rows, vectors, and chats for a user, then audit."""
    session = session_factory()
    deleted_files = 0
    failed_files = 0
    try:
        file_paths = list(
            session.scalars(
                select(Document.file_path).where(Document.user_id == target_user_id)
            ).all()
        )
        for key in file_paths:
            try:
                storage.delete_object(key)
                deleted_files += 1
            except StorageError:
                failed_files += 1
                logger.warning("admin_delete_user_file_error user_id=%s", target_user_id)

        target = session.get(User, target_user_id)
        if target is not None:
            session.delete(target)
            session.commit()

        actor = session.get(User, actor_id)
        audit(
            session,
            None,
            actor,
            action="user.delete.completed",
            target_type="user",
            target_id=target_user_id,
            before={"email": target_email},
            after={
                "deleted": True,
                "files_deleted": deleted_files,
                "files_failed": failed_files,
            },
        )
    except Exception as exc:
        session.rollback()
        logger.error(
            "admin_delete_user_failed user_id=%s error=%s",
            target_user_id,
            type(exc).__name__,
        )
        actor = session.get(User, actor_id)
        audit(
            session,
            None,
            actor,
            action="user.delete.failed",
            target_type="user",
            target_id=target_user_id,
            after={"error_type": type(exc).__name__},
        )
    finally:
        session.close()


@router.post("/users/{user_id}/suspend", response_model=AdminActionResponse)
def admin_suspend_user(
    user_id: str,
    payload: AdminReasonRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Suspend a user account (A2)."""
    target = _get_user_or_404(db, user_id)
    if target.id == admin.id:
        raise AppError(status_code=400, code="CANNOT_MODIFY_SELF", message="Cannot suspend self")
    if target.role == "admin" and target.status == "active" and _active_admin_count(db) <= 1:
        raise AppError(
            status_code=400,
            code="LAST_ADMIN_PROTECTED",
            message="Cannot suspend the last active admin",
        )
    before = {"status": target.status}
    target.status = "suspended"
    db.add(target)
    db.commit()
    record_security_event(db, "user_suspended", user_id=target.id, request=request)
    audit(
        db,
        request,
        admin,
        action="user.suspend",
        target_type="user",
        target_id=target.id,
        before=before,
        after={"status": "suspended", "reason": payload.reason},
    )
    return AdminActionResponse(id=target.id, detail="User suspended")


@router.post("/users/{user_id}/reactivate", response_model=AdminActionResponse)
def admin_reactivate_user(
    user_id: str,
    payload: AdminReasonRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Reactivate a suspended user account (A2)."""
    target = _get_user_or_404(db, user_id)
    before = {"status": target.status}
    target.status = "active"
    target.failed_login_count = 0
    target.locked_until = None
    db.add(target)
    db.commit()
    audit(
        db,
        request,
        admin,
        action="user.reactivate",
        target_type="user",
        target_id=target.id,
        before=before,
        after={"status": "active", "reason": payload.reason},
    )
    return AdminActionResponse(id=target.id, detail="User reactivated")


@router.patch("/users/{user_id}/role", response_model=AdminActionResponse)
def admin_change_user_role(
    user_id: str,
    payload: AdminUserRoleUpdateRequest,
    request: Request,
    admin: Annotated[User, Depends(require_recent_password(minutes=5))],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Change a user's role; never change own role or remove the last admin (A2)."""
    target = _get_user_or_404(db, user_id)
    if target.id == admin.id:
        raise AppError(
            status_code=400,
            code="CANNOT_CHANGE_OWN_ROLE",
            message="You cannot change your own role",
        )
    if target.role == "admin" and payload.role != "admin" and _active_admin_count(db) <= 1:
        raise AppError(
            status_code=400,
            code="LAST_ADMIN_PROTECTED",
            message="Cannot demote the last active admin",
        )
    before = {"role": target.role}
    target.role = payload.role
    db.add(target)
    db.commit()
    record_security_event(db, "role_changed", user_id=target.id, request=request)
    audit(
        db,
        request,
        admin,
        action="user.role_change",
        target_type="user",
        target_id=target.id,
        before=before,
        after={"role": payload.role, "reason": payload.reason},
    )
    return AdminActionResponse(id=target.id, detail=f"Role updated to {payload.role}")


@router.post("/users/{user_id}/force-password-reset", response_model=AdminActionResponse)
def admin_force_password_reset(
    user_id: str,
    payload: AdminReasonRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Flag a user account as requiring a password reset (A2)."""
    target = _get_user_or_404(db, user_id)
    before = {"must_change_password": bool(target.must_change_password)}
    target.must_change_password = True
    db.add(target)
    db.commit()
    audit(
        db,
        request,
        admin,
        action="user.force_password_reset",
        target_type="user",
        target_id=target.id,
        before=before,
        after={"must_change_password": True, "reason": payload.reason},
    )
    return AdminActionResponse(id=target.id, detail="Password reset required")


@router.delete("/users/{user_id}", response_model=AdminActionResponse, status_code=202)
def admin_delete_user(
    user_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    admin: Annotated[User, Depends(require_recent_password(minutes=5))],
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[StorageService, Depends(get_storage)],
) -> AdminActionResponse:
    """Schedule full user data removal in the background and audit initiation + result (A2)."""
    target = _get_user_or_404(db, user_id)
    if target.id == admin.id:
        raise AppError(status_code=400, code="CANNOT_DELETE_SELF", message="Cannot delete self")
    if target.role == "admin" and _active_admin_count(db) <= 1:
        raise AppError(
            status_code=400,
            code="LAST_ADMIN_PROTECTED",
            message="Cannot delete the last active admin",
        )

    audit(
        db,
        request,
        admin,
        action="user.delete.requested",
        target_type="user",
        target_id=target.id,
        before={"role": target.role, "status": target.status},
        after={"scheduled": True},
    )
    bound_factory = sessionmaker(bind=db.get_bind(), autoflush=False, expire_on_commit=False)
    background_tasks.add_task(
        _delete_user_background,
        target.id,
        target.email,
        admin.id,
        bound_factory,
        storage,
    )
    return AdminActionResponse(status="accepted", id=target.id, detail="Deletion scheduled")


@router.post("/lawyers/{user_id}/decision", response_model=AdminActionResponse)
def admin_lawyer_decision(
    user_id: str,
    payload: AdminLawyerDecisionRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Approve, reject (with reason), or revoke a lawyer's verification (A3)."""
    profile = db.get(LawyerProfile, user_id)
    if profile is None:
        raise AppError(
            status_code=404,
            code="LAWYER_PROFILE_NOT_FOUND",
            message="Lawyer profile not found",
        )
    if payload.decision == "reject" and not payload.reason.strip():
        raise AppError(
            status_code=422,
            code="VALIDATION_ERROR",
            message="A reason is required when rejecting a lawyer application",
        )

    before = {
        "verification_status": profile.verification_status,
        "rejection_reason": profile.rejection_reason,
    }
    if payload.decision == "approve":
        profile.verification_status = "verified"
        profile.verified_by = admin.id
        profile.verified_at = datetime.now(UTC)
        profile.rejection_reason = None
    elif payload.decision == "reject":
        profile.verification_status = "rejected"
        profile.verified_by = admin.id
        profile.verified_at = None
        profile.rejection_reason = payload.reason.strip()
    else:  # revoke
        profile.verification_status = "rejected"
        profile.verified_by = admin.id
        profile.verified_at = None
        profile.rejection_reason = payload.reason.strip() or "Verification revoked by admin"

    db.add(profile)
    db.commit()
    record_security_event(db, f"lawyer_{payload.decision}", user_id=user_id, request=request)
    audit(
        db,
        request,
        admin,
        action=f"lawyer.{payload.decision}",
        target_type="lawyer_profile",
        target_id=user_id,
        before=before,
        after={
            "verification_status": profile.verification_status,
            "rejection_reason": profile.rejection_reason,
        },
    )
    return AdminActionResponse(id=user_id, detail=profile.verification_status)


# Declare static /content/laws/ingest before /content/{kind} routes.
@router.post("/content/laws/ingest", response_model=AdminActionResponse)
def admin_ingest_law_json(
    payload: AdminLawIngestRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    embedding_provider: Annotated[EmbeddingProvider, Depends(get_embeddings)],
) -> AdminActionResponse:
    """Ingest and embed a law JSON payload using the shared corpus ingest service (A7)."""
    try:
        chunks = parse_law_json_payload(payload.model_dump())
    except ValueError as exc:
        raise AppError(status_code=422, code="VALIDATION_ERROR", message=str(exc)) from exc

    count = ingest_law_sections(db, embedding_provider, chunks)
    audit(
        db,
        request,
        admin,
        action="content.law_ingest",
        target_type="law",
        target_id=payload.law_name[:128],
        after={"law_name": payload.law_name, "sections_ingested": count},
    )
    return AdminActionResponse(id=payload.law_name, detail=f"Ingested {count} sections")


@router.post("/content/{kind}", response_model=AdminContentItemResponse, status_code=201)
def admin_create_content(
    kind: ContentKind,
    payload: AdminContentCreateRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminContentItemResponse:
    """Create a bilingual curated content entry with a reviewed flag (A7)."""
    data = dict(payload.data_json)
    data["reviewed"] = bool(payload.reviewed)
    item = ContentItem(kind=kind, language=payload.language, data_json=data)
    db.add(item)
    db.commit()
    db.refresh(item)
    audit(
        db,
        request,
        admin,
        action="content.create",
        target_type=kind,
        target_id=item.id,
        after={"language": item.language, "reviewed": data["reviewed"]},
    )
    return AdminContentItemResponse(
        id=item.id,
        kind=item.kind,
        language=item.language,
        data_json=dict(item.data_json or {}),
    )


@router.patch("/content/{kind}/{item_id}", response_model=AdminContentItemResponse)
def admin_update_content(
    kind: ContentKind,
    item_id: str,
    payload: AdminContentUpdateRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminContentItemResponse:
    """Update a curated content entry and/or its reviewed status (A7)."""
    item = db.scalar(
        select(ContentItem).where(ContentItem.id == item_id, ContentItem.kind == kind)
    )
    if item is None:
        raise AppError(status_code=404, code="CONTENT_NOT_FOUND", message="Content item not found")
    before = dict(item.data_json or {})
    updated = dict(before)
    if payload.data_json is not None:
        updated.update(payload.data_json)
    if payload.reviewed is not None:
        updated["reviewed"] = bool(payload.reviewed)
    item.data_json = updated
    db.add(item)
    db.commit()
    db.refresh(item)
    audit(
        db,
        request,
        admin,
        action="content.update",
        target_type=kind,
        target_id=item.id,
        before=before,
        after=updated,
    )
    return AdminContentItemResponse(
        id=item.id,
        kind=item.kind,
        language=item.language,
        data_json=dict(item.data_json or {}),
    )


@router.delete("/content/{kind}/{item_id}", response_model=AdminActionResponse)
def admin_delete_content(
    kind: ContentKind,
    item_id: str,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Delete a curated content entry (A7)."""
    item = db.scalar(
        select(ContentItem).where(ContentItem.id == item_id, ContentItem.kind == kind)
    )
    if item is None:
        raise AppError(status_code=404, code="CONTENT_NOT_FOUND", message="Content item not found")
    before = {"language": item.language, "data_json": dict(item.data_json or {})}
    db.delete(item)
    db.commit()
    audit(
        db,
        request,
        admin,
        action="content.delete",
        target_type=kind,
        target_id=item_id,
        before=before,
    )
    return AdminActionResponse(id=item_id, detail="Content item deleted")


@router.patch("/ai/settings", response_model=AdminActionResponse)
def admin_update_ai_settings(
    payload: AdminAiSettingsUpdateRequest,
    request: Request,
    admin: Annotated[User, Depends(require_recent_password(minutes=5))],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Update AI provider, model, rate limit, or price table overrides (A8)."""
    row = db.get(SiteSetting, "ai_settings")
    before = dict(row.value_json or {}) if row is not None else {}
    after = dict(before)
    if payload.provider is not None:
        after["provider"] = payload.provider
    if payload.model is not None:
        after["model"] = payload.model
    if payload.rpm_limit is not None:
        after["rpm_limit"] = payload.rpm_limit
    if payload.price_table_per_1m is not None:
        after["price_table_per_1m"] = payload.price_table_per_1m

    if row is None:
        row = SiteSetting(
            key="ai_settings",
            value_json=after,
            updated_by=admin.id,
            updated_at=datetime.now(UTC),
        )
    else:
        row.value_json = after
        row.updated_by = admin.id
        row.updated_at = datetime.now(UTC)
    db.add(row)
    db.commit()
    invalidate_runtime_caches()
    audit(
        db,
        request,
        admin,
        action="ai.settings_update",
        target_type="site_setting",
        target_id="ai_settings",
        before=before,
        after=after,
    )
    return AdminActionResponse(id="ai_settings", detail="AI settings updated")


@router.post("/ai/test", response_model=AdminAiTestResponse)
def admin_test_ai_provider(
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
) -> AdminAiTestResponse:
    """Run a fixed sample prompt against the active LLM provider (zero user data) (A8)."""
    started = time.perf_counter()
    ok = False
    preview = ""
    if not llm_provider.is_enabled:
        preview = "LLM provider is disabled."
    else:
        try:
            with llm_usage_context(feature="admin_ai_test", user_id=admin.id):
                resp = llm_provider.generate_text(_FIXED_AI_TEST_PROMPT, temperature=0.0)
            ok = True
            preview = resp.text[:160]
        except LLMError as exc:
            preview = f"LLM call failed: {type(exc).__name__}"

    latency_ms = round((time.perf_counter() - started) * 1000, 1)
    audit(
        db,
        request,
        admin,
        action="ai.test_call",
        target_type="llm_provider",
        target_id=llm_provider.provider_name,
        after={"ok": ok, "model": llm_provider.model_name, "latency_ms": latency_ms},
    )
    return AdminAiTestResponse(
        ok=ok,
        provider=llm_provider.provider_name,
        model=llm_provider.model_name,
        latency_ms=latency_ms,
        sample_output_preview=preview,
    )


@router.patch("/flags/{key}", response_model=AdminActionResponse)
def admin_update_flag(
    key: str,
    payload: AdminFlagUpdateRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Toggle a runtime feature flag and clear the 30s cache (A9)."""
    flag = db.get(FeatureFlag, key)
    before = {"enabled": bool(flag.enabled)} if flag is not None else None
    if flag is None:
        flag = FeatureFlag(
            key=key[:64],
            enabled=bool(payload.enabled),
            description="",
            updated_by=admin.id,
            updated_at=datetime.now(UTC),
        )
    else:
        flag.enabled = bool(payload.enabled)
        flag.updated_by = admin.id
        flag.updated_at = datetime.now(UTC)
    db.add(flag)
    db.commit()
    invalidate_runtime_caches()
    audit(
        db,
        request,
        admin,
        action="flag.update",
        target_type="feature_flag",
        target_id=flag.key,
        before=before,
        after={"enabled": bool(flag.enabled)},
    )
    return AdminActionResponse(id=flag.key, detail=f"enabled={flag.enabled}")


@router.patch("/settings", response_model=AdminActionResponse)
def admin_update_settings(
    payload: AdminSettingsUpdateRequest,
    request: Request,
    admin: Annotated[User, Depends(require_recent_password(minutes=5))],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Update maintenance mode or retention settings (requires recent password) (A9, A12)."""
    changes: dict[str, Any] = {}
    before_all: dict[str, Any] = {}

    for key, new_val in (
        ("maintenance_mode", payload.maintenance_mode),
        ("log_retention_days", payload.log_retention_days),
    ):
        if new_val is None:
            continue
        row = db.get(SiteSetting, key)
        before_all[key] = dict(row.value_json or {}) if row is not None else None
        if row is None:
            row = SiteSetting(
                key=key,
                value_json=dict(new_val),
                updated_by=admin.id,
                updated_at=datetime.now(UTC),
            )
        else:
            row.value_json = dict(new_val)
            row.updated_by = admin.id
            row.updated_at = datetime.now(UTC)
        db.add(row)
        changes[key] = dict(new_val)

    db.commit()
    invalidate_runtime_caches()
    audit(
        db,
        request,
        admin,
        action="settings.update",
        target_type="site_setting",
        target_id=",".join(sorted(changes.keys())) or "none",
        before=before_all,
        after=changes,
    )
    return AdminActionResponse(detail="Settings updated")


@router.post("/announcements", response_model=AdminActionResponse, status_code=201)
def admin_create_announcement(
    payload: AdminAnnouncementCreateRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Create a scheduled bilingual banner announcement (A10)."""
    if payload.ends_at <= payload.starts_at:
        raise AppError(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Announcement end time must be after start time",
        )
    ann = Announcement(
        text_en=payload.text_en.strip(),
        text_te=payload.text_te.strip(),
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        created_by=admin.id,
    )
    db.add(ann)
    db.commit()
    db.refresh(ann)
    audit(
        db,
        request,
        admin,
        action="announcement.create",
        target_type="announcement",
        target_id=ann.id,
        after={
            "text_en": ann.text_en,
            "text_te": ann.text_te,
            "starts_at": ann.starts_at,
            "ends_at": ann.ends_at,
        },
    )
    return AdminActionResponse(id=ann.id, detail="Announcement created")


@router.delete("/announcements/{announcement_id}", response_model=AdminActionResponse)
def admin_delete_announcement(
    announcement_id: str,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Delete an announcement banner (A10)."""
    ann = db.get(Announcement, announcement_id)
    if ann is None:
        raise AppError(
            status_code=404,
            code="ANNOUNCEMENT_NOT_FOUND",
            message="Announcement not found",
        )
    before = {"text_en": ann.text_en, "text_te": ann.text_te}
    db.delete(ann)
    db.commit()
    audit(
        db,
        request,
        admin,
        action="announcement.delete",
        target_type="announcement",
        target_id=announcement_id,
        before=before,
    )
    return AdminActionResponse(id=announcement_id, detail="Announcement deleted")


@router.post("/feedback/{message_id}/resolve", response_model=AdminActionResponse)
def admin_resolve_feedback(
    message_id: str,
    payload: AdminFeedbackResolveRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Mark a thumbs-down or reported answer as resolved (A11)."""
    msg = db.get(Message, message_id)
    if msg is None or not msg.feedback:
        raise AppError(
            status_code=404,
            code="FEEDBACK_NOT_FOUND",
            message="Feedback item not found",
        )
    row = db.get(SiteSetting, "feedback_resolutions")
    mapping = dict(row.value_json or {}) if row is not None else {}
    before = mapping.get(message_id)
    after_entry = {
        "resolved": True,
        "note": payload.note.strip(),
        "resolved_by": admin.id,
        "resolved_at": datetime.now(UTC).isoformat(),
    }
    mapping[message_id] = after_entry
    if row is None:
        row = SiteSetting(
            key="feedback_resolutions",
            value_json=mapping,
            updated_by=admin.id,
            updated_at=datetime.now(UTC),
        )
    else:
        row.value_json = mapping
        row.updated_by = admin.id
        row.updated_at = datetime.now(UTC)
    db.add(row)
    db.commit()
    invalidate_runtime_caches()
    audit(
        db,
        request,
        admin,
        action="feedback.resolve",
        target_type="message_feedback",
        target_id=message_id,
        before=before if isinstance(before, dict) else None,
        after=after_entry,
    )
    return AdminActionResponse(id=message_id, detail="Feedback resolved")


@router.post("/admins", response_model=AdminActionResponse, status_code=201)
def admin_create_admin(
    payload: AdminCreateRequest,
    request: Request,
    admin: Annotated[User, Depends(require_recent_password(minutes=5))],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Create a new admin account with forced password change & 2FA setup (A13)."""
    normalized_email = payload.email.strip().lower()
    if db.scalar(select(User).where(User.email == normalized_email)) is not None:
        raise AppError(
            status_code=409,
            code="EMAIL_ALREADY_EXISTS",
            message="An account with this email already exists",
        )
    new_admin = User(
        email=normalized_email,
        password_hash=hash_password(payload.initial_password),
        role="admin",
        status="active",
        must_change_password=True,
        totp_enabled=False,
        language="en",
        text_size="normal",
    )
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)
    record_security_event(db, "admin_created", user_id=new_admin.id, request=request)
    audit(
        db,
        request,
        admin,
        action="admin.create",
        target_type="user",
        target_id=new_admin.id,
        after={"role": "admin", "status": "active", "must_change_password": True},
    )
    return AdminActionResponse(id=new_admin.id, detail="Admin account created")


@router.post("/admins/{user_id}/disable", response_model=AdminActionResponse)
def admin_disable_admin(
    user_id: str,
    payload: AdminReasonRequest,
    request: Request,
    admin: Annotated[User, Depends(require_recent_password(minutes=5))],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Disable another admin account; cannot disable self or the last active admin (A13)."""
    target = _get_user_or_404(db, user_id)
    if target.role != "admin":
        raise AppError(status_code=404, code="ADMIN_NOT_FOUND", message="Admin account not found")
    if target.id == admin.id:
        raise AppError(status_code=400, code="CANNOT_MODIFY_SELF", message="Cannot disable self")
    if target.status == "active" and _active_admin_count(db) <= 1:
        raise AppError(
            status_code=400,
            code="LAST_ADMIN_PROTECTED",
            message="Cannot disable the last active admin",
        )
    before = {"status": target.status}
    target.status = "suspended"
    db.add(target)
    db.commit()
    record_security_event(db, "admin_disabled", user_id=target.id, request=request)
    audit(
        db,
        request,
        admin,
        action="admin.disable",
        target_type="user",
        target_id=target.id,
        before=before,
        after={"status": "suspended", "reason": payload.reason},
    )
    return AdminActionResponse(id=target.id, detail="Admin disabled")


@router.post("/admins/{user_id}/reset-totp", response_model=AdminActionResponse)
def admin_reset_totp(
    user_id: str,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminActionResponse:
    """Reset an admin's TOTP secret and delete their recovery codes (A13)."""
    target = _get_user_or_404(db, user_id)
    if target.role != "admin":
        raise AppError(status_code=404, code="ADMIN_NOT_FOUND", message="Admin account not found")
    before = {"totp_enabled": bool(target.totp_enabled)}
    target.totp_secret_encrypted = None
    target.totp_enabled = False
    db.execute(delete(AdminRecoveryCode).where(AdminRecoveryCode.user_id == target.id))
    db.add(target)
    db.commit()
    record_security_event(db, "admin_totp_reset", user_id=target.id, request=request)
    audit(
        db,
        request,
        admin,
        action="admin.reset_totp",
        target_type="user",
        target_id=target.id,
        before=before,
        after={"totp_enabled": False},
    )
    return AdminActionResponse(id=target.id, detail="Admin TOTP reset")
