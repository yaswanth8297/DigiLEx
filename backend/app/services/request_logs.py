"""Metadata-only HTTP request logging and retention cleanup (A5, A12)."""

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import RequestLog

logger = logging.getLogger(__name__)

DEFAULT_REQUEST_LOG_RETENTION_DAYS = 90


def write_request_log(
    db: Session,
    *,
    request_id: str | None,
    method: str,
    path_template: str,
    status: int,
    latency_ms: float,
    user_id: str | None = None,
) -> None:
    """Persist one metadata-only request log row without bodies, queries, or headers."""
    try:
        row = RequestLog(
            request_id=str(request_id)[:64] if request_id else None,
            method=method.upper()[:12],
            path_template=path_template[:255],
            status=int(status),
            latency_ms=round(float(latency_ms), 2),
            user_id=str(user_id)[:36] if user_id else None,
            created_at=datetime.now(UTC),
        )
        db.add(row)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("request_log_write_failed error=%s", type(exc).__name__)


def cleanup_old_request_logs(
    db: Session,
    retention_days: int = DEFAULT_REQUEST_LOG_RETENTION_DAYS,
) -> int:
    """Delete request_logs older than retention_days and return the deleted count."""
    cutoff = datetime.now(UTC) - timedelta(days=max(1, int(retention_days)))
    result = db.execute(delete(RequestLog).where(RequestLog.created_at < cutoff))
    db.commit()
    return int(result.rowcount or 0)
