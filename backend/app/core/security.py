"""Password hashing, JWT tokens, and authentication error helpers."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import Settings

_password_hasher = PasswordHasher()


class TokenError(Exception):
    """Raised when a JWT access or refresh token is invalid or expired."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2 hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


ADMIN_TOKEN_AUDIENCE = "digilex-admin"
_ADMIN_TOKEN_TYPES = frozenset({"admin_access", "admin_pre_auth"})


def _create_token(
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    settings: Settings,
    role: str | None = None,
    audience: str | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "jti": str(uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    if role is not None:
        payload["role"] = role
    if audience is not None:
        payload["aud"] = audience
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(
    user_id: str,
    settings: Settings,
    role: str = "citizen",
) -> str:
    """Issue a signed JWT access token carrying the user's role claim."""
    return _create_token(
        subject=user_id,
        token_type="access",
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        settings=settings,
        role=role,
    )


def create_refresh_token(user_id: str, settings: Settings) -> str:
    """Issue a signed JWT refresh token."""
    return _create_token(
        subject=user_id,
        token_type="refresh",
        expires_delta=timedelta(days=settings.refresh_token_expire_days),
        settings=settings,
    )


def create_admin_pre_auth_token(
    admin_id: str,
    settings: Settings,
    *,
    pwd_at: int | None = None,
) -> str:
    """Issue a short-lived pre-auth token valid only for TOTP and forced password change."""
    verified_at = pwd_at if pwd_at is not None else int(datetime.now(UTC).timestamp())
    return _create_token(
        subject=admin_id,
        token_type="admin_pre_auth",
        expires_delta=timedelta(minutes=settings.admin_pre_auth_expire_minutes),
        settings=settings,
        role="admin",
        audience=ADMIN_TOKEN_AUDIENCE,
        extra_claims={"pwd_at": verified_at},
    )


def create_admin_access_token(
    admin_id: str,
    settings: Settings,
    *,
    pwd_at: int | None = None,
) -> str:
    """Issue a 30-minute admin JWT with audience digilex-admin and no refresh token."""
    verified_at = pwd_at if pwd_at is not None else int(datetime.now(UTC).timestamp())
    return _create_token(
        subject=admin_id,
        token_type="admin_access",
        expires_delta=timedelta(minutes=settings.admin_access_token_expire_minutes),
        settings=settings,
        role="admin",
        audience=ADMIN_TOKEN_AUDIENCE,
        extra_claims={"pwd_at": verified_at},
    )


def decode_token(token: str, expected_type: str, settings: Settings) -> dict[str, Any]:
    """Decode and validate a regular user JWT token (explicitly rejecting admin tokens)."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_aud": False},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("TOKEN_EXPIRED", "Authentication token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise TokenError("INVALID_TOKEN", "Invalid authentication token") from exc

    if payload.get("aud") == ADMIN_TOKEN_AUDIENCE or payload.get("type") in _ADMIN_TOKEN_TYPES:
        raise TokenError("INVALID_TOKEN_TYPE", "Admin tokens are not accepted on user routes")

    if payload.get("type") != expected_type:
        raise TokenError("INVALID_TOKEN_TYPE", f"Expected {expected_type} token")

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise TokenError("INVALID_TOKEN", "Token subject is missing")

    return payload


def decode_admin_token(token: str, expected_type: str, settings: Settings) -> dict[str, Any]:
    """Decode and validate an admin JWT requiring audience digilex-admin and role admin."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            audience=ADMIN_TOKEN_AUDIENCE,
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("TOKEN_EXPIRED", "Admin token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise TokenError("INVALID_TOKEN", "Invalid admin authentication token") from exc

    if payload.get("type") != expected_type or payload.get("role") != "admin":
        raise TokenError("INVALID_TOKEN_TYPE", f"Expected {expected_type} admin token")

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise TokenError("INVALID_TOKEN", "Token subject is missing")

    return payload
