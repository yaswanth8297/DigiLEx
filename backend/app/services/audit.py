"""Append-only audit logging service (A4).

Intentionally exposes INSERT-only functionality: there are NO update or delete
functions for `audit_logs` anywhere in the application layer. On PostgreSQL,
migration 0005 also installs a trigger rejecting UPDATE and DELETE.
"""

from datetime import UTC, datetime
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.models import AuditLog, User
from app.services.pii import mask_pii

_REDACTED_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "token",
        "access_token",
        "refresh_token",
        "secret",
        "api_key",
        "gemini_api_key",
        "totp_secret",
        "totp_secret_encrypted",
        "recovery_code",
    }
)
_MAX_VALUE_LEN = 500


def _sanitize_value(value: Any) -> Any:
    if value is None or isinstance(value, bool | int | float):
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str):
        clipped = value[:_MAX_VALUE_LEN]
        return mask_pii(clipped).masked_text
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value[:50]]
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for k, v in value.items():
            key_str = str(k)
            if key_str.lower() in _REDACTED_KEYS:
                cleaned[key_str] = "[REDACTED]"
            else:
                cleaned[key_str] = _sanitize_value(v)
        return cleaned
    return str(value)[:_MAX_VALUE_LEN]


def extract_client_meta(request: Request | None) -> tuple[str | None, str | None, str | None]:
    """Return (ip, user_agent, request_id) clipped to safe column lengths."""
    if request is None:
        return None, None, None
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        ip = forwarded.split(",")[0].strip()[:64]
    elif request.client is not None and request.client.host:
        ip = request.client.host[:64]
    else:
        ip = None
    user_agent = (request.headers.get("User-Agent") or "").strip()[:256] or None
    request_id = getattr(request.state, "request_id", None)
    return ip, user_agent, str(request_id)[:64] if request_id else None


def audit(
    db: Session,
    request: Request | None,
    actor: User | None,
    action: str,
    target_type: str,
    target_id: str | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    *,
    commit: bool = True,
) -> AuditLog:
    """Append one immutable record to `audit_logs`."""
    ip, user_agent, request_id = extract_client_meta(request)
    row = AuditLog(
        actor_id=actor.id if actor is not None else None,
        actor_role=actor.role if actor is not None else "system",
        action=action[:128],
        target_type=target_type[:64],
        target_id=str(target_id)[:128] if target_id is not None else None,
        before_json=_sanitize_value(before) if before is not None else None,
        after_json=_sanitize_value(after) if after is not None else None,
        ip=ip,
        user_agent=user_agent,
        request_id=request_id,
        created_at=datetime.now(UTC),
    )
    db.add(row)
    if commit:
        db.commit()
        db.refresh(row)
    else:
        db.flush()
    return row
