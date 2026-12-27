"""Authentication, lawyer signup, and user profile routes (FR1, FR2, FR15, L1)."""

import hashlib
import hmac
import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_storage
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import login_rate_limiter, password_reset_rate_limiter
from app.core.security import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import Document, LawyerProfile, PasswordResetCode, User
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LawyerRegisterRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    ResetPasswordResponse,
    TokenResponse,
    UserResponse,
    UserUpdateRequest,
)
from app.services.email import EmailDeliveryError, is_smtp_configured, send_password_reset_code
from app.services.security_events import record_security_event
from app.services.storage import StorageError, StorageService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["auth"])


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client is not None and request.client.host:
        return request.client.host
    return "unknown"


def _hash_reset_code(user_id: str, code: str, settings: Settings) -> str:
    """Compute keyed HMAC-SHA256 hash so 6-digit codes cannot be brute-forced offline."""
    msg = f"{user_id}:{code}".encode()
    key = settings.jwt_secret_key.encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _build_user_response(db: Session, user: User) -> UserResponse:
    verification_status: str | None = None
    if user.role == "lawyer":
        profile = db.get(LawyerProfile, user.id)
        verification_status = profile.verification_status if profile is not None else "pending"
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        status=user.status,
        verification_status=verification_status,
        language=user.language,
        text_size=user.text_size,
        created_at=user.created_at,
    )


def _issue_auth_response(
    db: Session,
    user: User,
    settings: Settings,
) -> AuthResponse:
    return AuthResponse(
        access_token=create_access_token(user.id, settings, role=user.role),
        refresh_token=create_refresh_token(user.id, settings),
        expires_in=settings.access_token_expire_minutes * 60,
        user=_build_user_response(db, user),
    )


@router.post("/auth/register", response_model=AuthResponse, status_code=201)
def register(
    payload: RegisterRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthResponse:
    """Register a new citizen account (always role=citizen) and issue tokens."""
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise AppError(
            status_code=409,
            code="EMAIL_ALREADY_EXISTS",
            message="An account with this email already exists",
        )

    user = User(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role="citizen",
        status="active",
        language=payload.language,
        text_size=payload.text_size,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return _issue_auth_response(db, user, settings)


@router.post("/auth/lawyer/register", response_model=AuthResponse, status_code=201)
def register_lawyer(
    payload: LawyerRegisterRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthResponse:
    """Register a lawyer account starting with verification_status='pending' (L1)."""
    normalized_email = payload.email.strip().lower()
    if db.scalar(select(User).where(User.email == normalized_email)) is not None:
        raise AppError(
            status_code=409,
            code="EMAIL_ALREADY_EXISTS",
            message="An account with this email already exists",
        )

    if (
        db.scalar(
            select(LawyerProfile).where(LawyerProfile.enrolment_no == payload.enrolment_no)
        )
        is not None
    ):
        raise AppError(
            status_code=409,
            code="ENROLMENT_ALREADY_EXISTS",
            message="A lawyer account with this enrolment number already exists",
        )

    user = User(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role="lawyer",
        status="active",
        language=payload.language,
        text_size=payload.text_size,
    )
    db.add(user)
    db.flush()

    profile = LawyerProfile(
        user_id=user.id,
        full_name=payload.full_name,
        enrolment_no=payload.enrolment_no,
        state_bar_council=payload.state_bar_council,
        practice_areas=payload.practice_areas,
        courts=payload.courts,
        languages=payload.languages,
        verification_status="pending",
    )
    db.add(profile)
    db.commit()
    db.refresh(user)

    return _issue_auth_response(db, user, settings)


@router.post("/auth/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthResponse:
    """Authenticate an existing user with email and password (rate limited 5/min)."""
    rate_key = f"login:{_client_key(request)}"
    allowed, retry_after = login_rate_limiter.check_and_record(
        key=rate_key,
        limit=settings.login_rate_limit_per_minute,
        window_seconds=60.0,
    )
    if not allowed:
        record_security_event(db, "login_rate_limited", request=request)
        raise AppError(
            status_code=429,
            code="RATE_LIMITED",
            message="Too many login attempts. Please wait a minute and try again.",
            headers={"Retry-After": str(retry_after)},
        )

    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    # Admin accounts must use /admin/auth/login (2FA); return identical error here.
    if (
        user is None
        or user.role == "admin"
        or not verify_password(payload.password, user.password_hash)
    ):
        record_security_event(
            db,
            "login_failed",
            user_id=user.id if user is not None else None,
            request=request,
        )
        raise AppError(
            status_code=401,
            code="INVALID_CREDENTIALS",
            message="Incorrect email or password",
        )
    if user.status == "suspended":
        raise AppError(
            status_code=403,
            code="ACCOUNT_SUSPENDED",
            message="Your account has been suspended. Please contact support.",
        )

    user.last_login_at = datetime.now(UTC)
    db.add(user)
    db.commit()
    db.refresh(user)

    return _issue_auth_response(db, user, settings)


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh_tokens(
    payload: RefreshRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenResponse:
    """Rotate access and refresh tokens using a valid refresh token."""
    try:
        decoded = decode_token(payload.refresh_token, "refresh", settings)
    except TokenError as exc:
        raise AppError(status_code=401, code=exc.code, message=exc.message) from exc

    user = db.get(User, decoded["sub"])
    if user is None:
        raise AppError(status_code=401, code="UNAUTHORIZED", message="User account not found")
    if user.status == "suspended":
        raise AppError(
            status_code=403,
            code="ACCOUNT_SUSPENDED",
            message="Your account has been suspended. Please contact support.",
        )

    return TokenResponse(
        access_token=create_access_token(user.id, settings, role=user.role),
        refresh_token=create_refresh_token(user.id, settings),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/auth/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ForgotPasswordResponse:
    """Send a 6-digit password reset code via SMTP without revealing account existence."""
    if not is_smtp_configured(settings):
        raise AppError(
            status_code=503,
            code="EMAIL_UNAVAILABLE",
            message="Password reset email is not configured on the server.",
        )

    normalized_email = payload.email.strip().lower()
    email_hash = hashlib.sha256(normalized_email.encode("utf-8")).hexdigest()[:16]
    limit = settings.password_reset_rate_limit_per_minute
    ip_allowed, ip_retry = password_reset_rate_limiter.check_and_record(
        key=f"pw_reset_ip:{_client_key(request)}",
        limit=limit,
        window_seconds=60.0,
    )
    email_allowed, email_retry = password_reset_rate_limiter.check_and_record(
        key=f"pw_reset_email:{email_hash}",
        limit=limit,
        window_seconds=60.0,
    )
    if not ip_allowed or not email_allowed:
        retry_after = max(ip_retry, email_retry)
        record_security_event(db, "password_reset_rate_limited", request=request)
        raise AppError(
            status_code=429,
            code="RATE_LIMITED",
            message="Too many reset requests. Please wait a minute and try again.",
            headers={"Retry-After": str(retry_after)},
        )

    generic_message = (
        "If an account exists for that email, a 6-digit reset code has been sent."
    )
    user = db.scalar(select(User).where(User.email == normalized_email))
    # Admin resets stay isolated to scripts/create_admin.py or another admin.
    if user is None or user.role == "admin" or user.status == "suspended":
        return ForgotPasswordResponse(message=generic_message)

    now = datetime.now(UTC)
    # Invalidate any previously issued unused reset codes for this user.
    db.execute(
        update(PasswordResetCode)
        .where(PasswordResetCode.user_id == user.id, PasswordResetCode.used_at.is_(None))
        .values(used_at=now)
    )
    code = f"{secrets.randbelow(1_000_000):06d}"
    reset_row = PasswordResetCode(
        user_id=user.id,
        code_hash=_hash_reset_code(user.id, code, settings),
        attempts=0,
        expires_at=now + timedelta(minutes=settings.password_reset_code_expire_minutes),
        created_at=now,
    )
    db.add(reset_row)
    db.commit()
    db.refresh(reset_row)

    record_security_event(db, "password_reset_requested", user_id=user.id, request=request)

    try:
        send_password_reset_code(
            to_email=user.email,
            code=code,
            expire_minutes=settings.password_reset_code_expire_minutes,
            settings=settings,
            language=user.language,
        )
    except EmailDeliveryError:
        reset_row.used_at = datetime.now(UTC)
        db.add(reset_row)
        db.commit()
        record_security_event(
            db, "password_reset_email_failed", user_id=user.id, request=request
        )

    return ForgotPasswordResponse(message=generic_message)


@router.post("/auth/reset-password", response_model=ResetPasswordResponse)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ResetPasswordResponse:
    """Verify a 6-digit email reset code and set a new password."""
    allowed, retry_after = password_reset_rate_limiter.check_and_record(
        key=f"pw_reset_verify:{_client_key(request)}",
        limit=10,
        window_seconds=60.0,
    )
    if not allowed:
        record_security_event(db, "password_reset_verify_rate_limited", request=request)
        raise AppError(
            status_code=429,
            code="RATE_LIMITED",
            message="Too many reset attempts. Please wait a minute and try again.",
            headers={"Retry-After": str(retry_after)},
        )

    invalid_error = AppError(
        status_code=400,
        code="INVALID_RESET_CODE",
        message="The reset code is invalid or has expired.",
    )

    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or user.role == "admin" or user.status == "suspended":
        raise invalid_error

    reset_row = db.scalar(
        select(PasswordResetCode)
        .where(PasswordResetCode.user_id == user.id, PasswordResetCode.used_at.is_(None))
        .order_by(PasswordResetCode.created_at.desc())
        .limit(1)
    )
    now = datetime.now(UTC)
    if reset_row is None or _as_utc(reset_row.expires_at) <= now:
        raise invalid_error

    if reset_row.attempts >= settings.password_reset_max_attempts:
        reset_row.used_at = now
        db.add(reset_row)
        db.commit()
        raise invalid_error

    expected_hash = _hash_reset_code(user.id, payload.code, settings)
    if not hmac.compare_digest(reset_row.code_hash, expected_hash):
        reset_row.attempts += 1
        if reset_row.attempts >= settings.password_reset_max_attempts:
            reset_row.used_at = now
        db.add(reset_row)
        db.commit()
        record_security_event(db, "password_reset_failed", user_id=user.id, request=request)
        raise invalid_error

    user.password_hash = hash_password(payload.new_password)
    user.failed_login_count = 0
    user.locked_until = None
    db.add(user)
    db.execute(
        update(PasswordResetCode)
        .where(PasswordResetCode.user_id == user.id, PasswordResetCode.used_at.is_(None))
        .values(used_at=now)
    )
    db.commit()

    record_security_event(db, "password_reset_completed", user_id=user.id, request=request)
    return ResetPasswordResponse(message="Password updated. You can now sign in.")


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    """Return the authenticated user's profile, role, status, and preferences."""
    return _build_user_response(db, current_user)


@router.patch("/me", response_model=UserResponse)
def update_me(
    payload: UserUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    """Update the authenticated user's preferred language or text size."""
    if payload.language is not None:
        current_user.language = payload.language
    if payload.text_size is not None:
        current_user.text_size = payload.text_size

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return _build_user_response(db, current_user)


@router.delete("/me", status_code=204)
def delete_me(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    storage: Annotated[StorageService, Depends(get_storage)],
) -> Response:
    """Permanently delete the authenticated user's account, files, and all data."""
    file_paths = list(
        db.scalars(select(Document.file_path).where(Document.user_id == current_user.id)).all()
    )
    for file_path in file_paths:
        try:
            storage.delete_object(file_path)
        except StorageError:
            logger.error("Failed to remove stored file during account deletion")

    db.delete(current_user)
    db.commit()
    return Response(status_code=204)
