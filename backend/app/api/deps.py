"""Shared FastAPI dependencies for authentication, roles, and services."""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import TokenError, decode_admin_token, decode_token
from app.models import LawyerProfile, RevokedToken, User
from app.services.embeddings import EmbeddingProvider, get_embedding_provider
from app.services.llm import LLMProvider, get_llm_provider
from app.services.llm_usage import UsageLoggingLLMProvider
from app.services.storage import StorageService, get_storage_service

bearer_scheme = HTTPBearer(auto_error=False)


def get_storage(
    settings: Annotated[Settings, Depends(get_settings)],
) -> StorageService:
    """Return the configured private storage service."""
    return get_storage_service(settings)


def get_llm(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LLMProvider:
    """Return the configured LLMProvider wrapped with metadata-only usage logging."""
    return UsageLoggingLLMProvider(get_llm_provider(settings))


def get_embeddings(
    settings: Annotated[Settings, Depends(get_settings)],
) -> EmbeddingProvider:
    """Return the configured multilingual EmbeddingProvider."""
    return get_embedding_provider(settings)


def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    """Authenticate the caller via Bearer JWT access token.

    Tokens issued before v2 (without a `role` claim) are treated as citizen so
    existing sessions remain valid. Suspended accounts receive 403 ACCOUNT_SUSPENDED.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Authentication credentials were not provided",
        )

    try:
        payload = decode_token(credentials.credentials, "access", settings)
    except TokenError as exc:
        raise AppError(status_code=401, code=exc.code, message=exc.message) from exc

    # Treat legacy tokens missing `role` as citizen for backward compatibility.
    _ = payload.get("role") or "citizen"

    user = db.get(User, payload["sub"])
    if user is None:
        raise AppError(status_code=401, code="UNAUTHORIZED", message="User account not found")
    if user.status == "suspended":
        raise AppError(
            status_code=403,
            code="ACCOUNT_SUSPENDED",
            message="Your account has been suspended. Please contact support.",
        )
    request.state.user_id = user.id
    return user


def require_role(*roles: str) -> Callable[..., User]:
    """Build a dependency enforcing that the authenticated user has an allowed role."""
    allowed = frozenset(roles)

    def _dependency(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        if current_user.role not in allowed:
            raise AppError(
                status_code=403,
                code="FORBIDDEN",
                message="You do not have permission to access this resource",
            )
        return current_user

    return _dependency


def require_verified_lawyer(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Require an active lawyer account whose Bar Council profile is verified (L1)."""
    if current_user.role != "lawyer":
        raise AppError(
            status_code=403,
            code="FORBIDDEN",
            message="A verified lawyer account is required to access this resource",
        )
    profile = db.get(LawyerProfile, current_user.id)
    if profile is None or profile.verification_status != "verified":
        raise AppError(
            status_code=403,
            code="LAWYER_NOT_VERIFIED",
            message="Lawyer verification is pending or has been rejected",
        )
    return current_user


def _is_token_revoked(db: Session, jti: str | None) -> bool:
    if not jti:
        return False
    return db.get(RevokedToken, jti) is not None


def get_current_admin_pre_auth(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    """Validate a short-lived admin pre-auth token (for change-password & TOTP only)."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Admin authentication credentials were not provided",
        )
    try:
        payload = decode_admin_token(credentials.credentials, "admin_pre_auth", settings)
    except TokenError as exc:
        raise AppError(status_code=401, code=exc.code, message=exc.message) from exc

    if _is_token_revoked(db, payload.get("jti")):
        raise AppError(status_code=401, code="TOKEN_REVOKED", message="Token has been revoked")

    user = db.get(User, payload["sub"])
    if user is None or user.role != "admin":
        raise AppError(status_code=401, code="UNAUTHORIZED", message="Admin account not found")
    if user.status == "suspended":
        raise AppError(
            status_code=403,
            code="ACCOUNT_SUSPENDED",
            message="Your account has been suspended. Please contact support.",
        )
    request.state.user_id = user.id
    request.state.admin_token_payload = payload
    return user


def get_current_admin(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    """Validate a full 30-minute admin access token (aud=digilex-admin, role=admin)."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Admin authentication credentials were not provided",
        )
    try:
        payload = decode_admin_token(credentials.credentials, "admin_access", settings)
    except TokenError as exc:
        raise AppError(status_code=401, code=exc.code, message=exc.message) from exc

    if _is_token_revoked(db, payload.get("jti")):
        raise AppError(status_code=401, code="TOKEN_REVOKED", message="Token has been revoked")

    user = db.get(User, payload["sub"])
    if user is None or user.role != "admin":
        raise AppError(status_code=401, code="UNAUTHORIZED", message="Admin account not found")
    if user.status == "suspended":
        raise AppError(
            status_code=403,
            code="ACCOUNT_SUSPENDED",
            message="Your account has been suspended. Please contact support.",
        )
    if user.must_change_password:
        raise AppError(
            status_code=403,
            code="PASSWORD_CHANGE_REQUIRED",
            message="You must change your password before accessing the admin portal",
        )
    if not user.totp_enabled:
        raise AppError(
            status_code=403,
            code="TOTP_SETUP_REQUIRED",
            message="Two-factor authentication must be enabled before accessing the admin portal",
        )
    request.state.user_id = user.id
    request.state.admin_token_payload = payload
    return user


def require_recent_password(minutes: int = 5) -> Callable[..., User]:
    """Require the admin to have verified their password within the last N minutes."""

    def _dependency(
        request: Request,
        admin: Annotated[User, Depends(get_current_admin)],
    ) -> User:
        payload = getattr(request.state, "admin_token_payload", {})
        pwd_at = payload.get("pwd_at")
        now_ts = int(datetime.now(UTC).timestamp())
        if not isinstance(pwd_at, int) or (now_ts - pwd_at) > minutes * 60:
            raise AppError(
                status_code=403,
                code="RECENT_PASSWORD_REQUIRED",
                message="Please confirm your password again to perform this action",
            )
        return admin

    return _dependency
