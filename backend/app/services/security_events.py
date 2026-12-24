"""Security event recording helper (A6)."""

import logging
from datetime import UTC, datetime

from fastapi import Request
from sqlalchemy.orm import Session

from app.models import SecurityEvent
from app.services.audit import extract_client_meta

logger = logging.getLogger(__name__)


def record_security_event(
    db: Session,
    kind: str,
    *,
    user_id: str | None = None,
    request: Request | None = None,
    commit: bool = True,
) -> SecurityEvent | None:
    """Write a metadata-only security event; never fail the caller on logging error."""
    ip, user_agent, _request_id = extract_client_meta(request)
    event = SecurityEvent(
        kind=kind[:64],
        user_id=user_id,
        ip=ip,
        user_agent=user_agent,
        created_at=datetime.now(UTC),
    )
    try:
        db.add(event)
        if commit:
            db.commit()
            db.refresh(event)
        else:
            db.flush()
        return event
    except Exception as exc:
        db.rollback()
        logger.warning("security_event_log_failed kind=%s error=%s", kind, type(exc).__name__)
        return None
