"""Dedicated admin authentication routes with rate limits, lockout, and TOTP 2FA (R3)."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import (
    bearer_scheme,
    get_current_admin,
    get_current_admin_pre_auth,
)
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import admin_login_rate_limiter
from app.core.security import (
    TokenError,
    create_admin_access_token,
    create_admin_pre_auth_token,
    decode_admin_token,
    hash_password,
    verify_password,
)
from app.models import RevokedToken, User
from app.schemas.admin_auth import (
    AdminChangePasswordRequest,
    AdminChangePasswordResponse,
    AdminLoginRequest,
    AdminLogoutResponse,
    AdminPreAuthResponse,
    AdminTokenResponse,
    AdminTotpSetupResponse,
    AdminTotpVerifyRequest,
)
from app.services.audit import audit
from app.services.security_events import record_security_event
from app.services.totp import (
    build_provisioning_uri,
    build_qr_data_url,
    consume_recovery_code,
    decrypt_totp_secret,
    encrypt_totp_secret,
    generate_and_store_recovery_codes,
    generate_totp_secret,
    verify_totp_code,
)

router = APIRouter(prefix="/admin/auth", tags=["admin-auth"])

_GENERIC_AUTH_ERROR = "Invalid administrator credentials"


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client is not None and request.client.host:
        return request.client.host
    return "unknown"


@router.post("/login", response_model=AdminPreAuthResponse)
def admin_login(
    payload: AdminLoginRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AdminPreAuthResponse:
    """Verify admin password with 3/min per-IP & per-account limits and 5-fail lockout."""
    normalized_email = payload.email.strip().lower()
    ip_allowed, ip_retry = admin_login_rate_limiter.check_and_record(
        key=f"admin_login_ip:{_client_ip(request)}",
        limit=settings.admin_login_rate_limit_per_minute,
        window_seconds=60.0,
    )
    acct_allowed, acct_retry = admin_login_rate_limiter.check_and_record(
        key=f"admin_login_acct:{normalized_email}",
        limit=settings.admin_login_rate_limit_per_minute,
        window_seconds=60.0,
    )
    if not ip_allowed or not acct_allowed:
        retry_after = max(ip_retry, acct_retry, 1)
        record_security_event(db, "admin_login_rate_limited", request=request)
        raise AppError(
            status_code=429,
            code="RATE_LIMITED",
            message="Too many login attempts. Please wait and try again.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.scalar(select(User).where(User.email == normalized_email))
    now = datetime.now(UTC)

    # Return identical generic error for unknown email, non-admin, locked, or wrong password.
    if user is None or user.role != "admin" or user.status == "suspended":
        record_security_event(
            db,
            "admin_login_failed",
            user_id=user.id if user is not None else None,
            request=request,
        )
        audit(
            db,
            request,
            None,
            action="admin.auth.login_failed",
            target_type="user",
            target_id=user.id if user is not None else None,
            after={"reason": "invalid_credentials"},
        )
        raise AppError(status_code=401, code="INVALID_CREDENTIALS", message=_GENERIC_AUTH_ERROR)

    locked_until = user.locked_until
    if locked_until is not None:
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=UTC)
        if locked_until > now:
            record_security_event(db, "admin_login_locked", user_id=user.id, request=request)
            audit(
                db,
                request,
                user,
                action="admin.auth.login_blocked_locked",
                target_type="user",
                target_id=user.id,
            )
            raise AppError(
                status_code=401,
                code="INVALID_CREDENTIALS",
                message=_GENERIC_AUTH_ERROR,
            )

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_count = (user.failed_login_count or 0) + 1
        locked = False
        if user.failed_login_count >= settings.admin_lockout_failures:
            user.locked_until = now + timedelta(minutes=settings.admin_lockout_minutes)
            locked = True
        db.add(user)
        db.commit()

        record_security_event(
            db,
            "admin_account_locked" if locked else "admin_login_failed",
            user_id=user.id,
            request=request,
        )
        audit(
            db,
            request,
            user,
            action="admin.auth.account_locked" if locked else "admin.auth.login_failed",
            target_type="user",
            target_id=user.id,
            after={"failed_login_count": user.failed_login_count, "locked": locked},
        )
        raise AppError(status_code=401, code="INVALID_CREDENTIALS", message=_GENERIC_AUTH_ERROR)

    # Reset failed attempts after valid password verification; still require 2FA before access.
    user.failed_login_count = 0
    user.locked_until = None
    db.add(user)
    db.commit()

    pwd_at = int(now.timestamp())
    pre_auth = create_admin_pre_auth_token(user.id, settings, pwd_at=pwd_at)
    record_security_event(db, "admin_password_verified", user_id=user.id, request=request)
    audit(
        db,
        request,
        user,
        action="admin.auth.pre_auth_issued",
        target_type="user",
        target_id=user.id,
        after={
            "must_change_password": bool(user.must_change_password),
            "totp_enabled": bool(user.totp_enabled),
        },
    )
    return AdminPreAuthResponse(
        pre_auth_token=pre_auth,
        expires_in=settings.admin_pre_auth_expire_minutes * 60,
        must_change_password=bool(user.must_change_password),
        totp_enabled=bool(user.totp_enabled),
    )


@router.post("/change-password", response_model=AdminChangePasswordResponse)
def admin_change_password(
    payload: AdminChangePasswordRequest,
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AdminChangePasswordResponse:
    """Change admin password using either a pre-auth token (first login) or admin access token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(status_code=401, code="UNAUTHORIZED", message="Credentials required")

    token_kind: str | None = None
    decoded: dict[str, object] | None = None
    for candidate_type in ("admin_pre_auth", "admin_access"):
        try:
            decoded = decode_admin_token(credentials.credentials, candidate_type, settings)
            token_kind = candidate_type
            break
        except TokenError:
            continue

    if decoded is None or token_kind is None:
        raise AppError(status_code=401, code="INVALID_TOKEN", message="Invalid admin token")

    jti = decoded.get("jti")
    if isinstance(jti, str) and db.get(RevokedToken, jti) is not None:
        raise AppError(status_code=401, code="TOKEN_REVOKED", message="Token has been revoked")

    user = db.get(User, str(decoded["sub"]))
    if user is None or user.role != "admin" or user.status == "suspended":
        raise AppError(status_code=401, code="UNAUTHORIZED", message="Admin account not found")

    if not verify_password(payload.current_password, user.password_hash):
        record_security_event(db, "admin_password_change_failed", user_id=user.id, request=request)
        raise AppError(
            status_code=401,
            code="INVALID_CREDENTIALS",
            message="Current password is incorrect",
        )

    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    db.add(user)
    db.commit()

    now_ts = int(datetime.now(UTC).timestamp())
    audit(
        db,
        request,
        user,
        action="admin.auth.password_changed",
        target_type="user",
        target_id=user.id,
        after={"must_change_password": False},
    )
    record_security_event(db, "admin_password_changed", user_id=user.id, request=request)

    if token_kind == "admin_pre_auth":
        return AdminChangePasswordResponse(
            pre_auth_token=create_admin_pre_auth_token(user.id, settings, pwd_at=now_ts),
        )
    return AdminChangePasswordResponse(
        admin_access_token=create_admin_access_token(user.id, settings, pwd_at=now_ts),
    )


@router.post("/totp/setup", response_model=AdminTotpSetupResponse)
def admin_totp_setup(
    request: Request,
    admin: Annotated[User, Depends(get_current_admin_pre_auth)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AdminTotpSetupResponse:
    """Generate and encrypt a new TOTP secret, returning otpauth URI and QR image."""
    if admin.must_change_password:
        raise AppError(
            status_code=403,
            code="PASSWORD_CHANGE_REQUIRED",
            message="Change your initial password before setting up two-factor authentication",
        )
    if admin.totp_enabled:
        raise AppError(
            status_code=409,
            code="TOTP_ALREADY_ENABLED",
            message="Two-factor authentication is already enabled",
        )

    secret = generate_totp_secret()
    admin.totp_secret_encrypted = encrypt_totp_secret(secret, settings)
    db.add(admin)
    db.commit()

    uri = build_provisioning_uri(secret, admin.email)
    qr_data_url = build_qr_data_url(uri)
    audit(
        db,
        request,
        admin,
        action="admin.auth.totp_setup_started",
        target_type="user",
        target_id=admin.id,
    )
    return AdminTotpSetupResponse(provisioning_uri=uri, qr_code_data_url=qr_data_url)


@router.post("/totp/verify", response_model=AdminTokenResponse)
def admin_totp_verify(
    payload: AdminTotpVerifyRequest,
    request: Request,
    admin: Annotated[User, Depends(get_current_admin_pre_auth)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AdminTokenResponse:
    """Verify TOTP or single-use recovery code and issue a 30-min admin access token."""
    if admin.must_change_password:
        raise AppError(
            status_code=403,
            code="PASSWORD_CHANGE_REQUIRED",
            message="Change your initial password before completing login",
        )
    if not payload.code and not payload.recovery_code:
        raise AppError(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Provide either a 6-digit authentication code or a recovery code",
        )

    recovery_codes_to_show: list[str] | None = None
    verified = False
    used_recovery = False

    if payload.code:
        if not admin.totp_secret_encrypted:
            raise AppError(
                status_code=400,
                code="TOTP_NOT_CONFIGURED",
                message="Run TOTP setup before verifying a code",
            )
        secret = decrypt_totp_secret(admin.totp_secret_encrypted, settings)
        verified = verify_totp_code(secret, payload.code, valid_window=1)
        if verified and not admin.totp_enabled:
            admin.totp_enabled = True
            recovery_codes_to_show = generate_and_store_recovery_codes(db, admin.id)
    elif payload.recovery_code:
        if not admin.totp_enabled:
            raise AppError(
                status_code=400,
                code="TOTP_NOT_ENABLED",
                message="Two-factor authentication is not enabled",
            )
        verified = consume_recovery_code(db, admin.id, payload.recovery_code)
        used_recovery = verified

    if not verified:
        record_security_event(db, "admin_totp_failed", user_id=admin.id, request=request)
        audit(
            db,
            request,
            admin,
            action="admin.auth.totp_failed",
            target_type="user",
            target_id=admin.id,
        )
        raise AppError(
            status_code=401,
            code="INVALID_TOTP_CODE",
            message="Invalid or expired authentication code",
        )

    admin.last_login_at = datetime.now(UTC)
    db.add(admin)
    db.commit()

    pre_payload = getattr(request.state, "admin_token_payload", {})
    pwd_at = int(pre_payload.get("pwd_at") or datetime.now(UTC).timestamp())
    access_token = create_admin_access_token(admin.id, settings, pwd_at=pwd_at)

    record_security_event(
        db,
        "admin_login_recovery_code" if used_recovery else "admin_login_success",
        user_id=admin.id,
        request=request,
    )
    audit(
        db,
        request,
        admin,
        action="admin.auth.login_success",
        target_type="user",
        target_id=admin.id,
        after={
            "method": "recovery_code" if used_recovery else "totp",
            "totp_newly_enabled": recovery_codes_to_show is not None,
        },
    )
    return AdminTokenResponse(
        access_token=access_token,
        expires_in=settings.admin_access_token_expire_minutes * 60,
        email=admin.email,
        recovery_codes=recovery_codes_to_show,
    )


@router.post("/logout", response_model=AdminLogoutResponse)
def admin_logout(
    request: Request,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminLogoutResponse:
    """Revoke the current admin access token until its expiration."""
    payload = getattr(request.state, "admin_token_payload", {})
    jti = payload.get("jti")
    exp = payload.get("exp")
    if isinstance(jti, str) and isinstance(exp, int) and db.get(RevokedToken, jti) is None:
        db.add(RevokedToken(jti=jti, expires_at=datetime.fromtimestamp(exp, tz=UTC)))
        db.commit()

    audit(
        db,
        request,
        admin,
        action="admin.auth.logout",
        target_type="user",
        target_id=admin.id,
    )
    return AdminLogoutResponse()


@router.get("/me")
def admin_me(admin: Annotated[User, Depends(get_current_admin)]) -> dict[str, object]:
    """Return minimal authenticated admin profile metadata."""
    return {
        "id": admin.id,
        "email": admin.email,
        "role": admin.role,
        "totp_enabled": bool(admin.totp_enabled),
    }
