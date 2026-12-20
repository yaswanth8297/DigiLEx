"""Background document processing job runner (no-op pipeline in Phase 1)."""

import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session, sessionmaker

from app.core.database import get_session_factory
from app.models import Document, Job

logger = logging.getLogger(__name__)


def run_document_job(
    job_id: str,
    document_id: str,
    session_factory: sessionmaker[Session] | None = None,
) -> None:
    """Process a queued document job and persist step and status transitions.

    Phase 1 intentionally runs a no-op pipeline that marks the job completed and
    the document ready. OCR, PII masking, clause segmentation, and AI analysis
    steps plug into this function in Phases 1b and 2.
    """
    factory = session_factory or get_session_factory()
    session = factory()
    try:
        job = session.get(Job, job_id)
        document = session.get(Document, document_id)
        if job is None or document is None:
            return

        job.step = "noop_pipeline"
        job.status = "running"
        job.updated_at = datetime.now(UTC)
        document.status = "processing"
        session.commit()

        # Phase 1 no-op pipeline: future phases add OCR, PII masking, clauses, and analysis here.
        job.step = "completed"
        job.status = "completed"
        job.error = None
        job.updated_at = datetime.now(UTC)
        document.status = "ready"
        session.commit()
    except Exception as exc:
        session.rollback()
        logger.error("Background job failed: job_id=%s error=%s", job_id, type(exc).__name__)
        job = session.get(Job, job_id)
        document = session.get(Document, document_id)
        if job is not None:
            job.status = "failed"
            job.error = "Document processing failed"
            job.updated_at = datetime.now(UTC)
        if document is not None:
            document.status = "failed"
        session.commit()
    finally:
        session.close()
