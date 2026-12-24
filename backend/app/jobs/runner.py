"""Background document processing pipeline (PRD section 5 steps 1 to 4)."""

import logging
import re
import time
from datetime import UTC, datetime

from sqlalchemy import delete
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import get_session_factory
from app.models import Clause, Deadline, Document, DocumentPage, DocumentPiiMap, Job
from app.services.analysis import normalize_output_language, run_and_persist_analysis
from app.services.clauses import segment_clauses
from app.services.dates import (
    DetectedDeadline,
    detect_deadlines,
    parse_absolute_date,
    parse_relative_days,
)
from app.services.embeddings import EmbeddingError, EmbeddingProvider, get_embedding_provider
from app.services.language import detect_language_and_script
from app.services.llm import LLMError, LLMProvider, get_llm_provider
from app.services.ocr import (
    TesseractNotAvailableError,
    extract_document_pages,
    sanitize_extracted_text,
)
from app.services.pii import mask_pages, mask_pii
from app.services.storage import StorageError, StorageService, get_storage_service

logger = logging.getLogger(__name__)
_HTTP_STATUS_RE = re.compile(r"\bHTTP\s+(\d{3})\b")


def _safe_http_status(exc: Exception) -> str | None:
    """Extract only a 3-digit HTTP status code if present; never return message text."""
    if not isinstance(exc, LLMError | EmbeddingError):
        return None
    match = _HTTP_STATUS_RE.search(str(exc))
    return match.group(1) if match else None


def _safe_job_error_message(step: str, exc: Exception) -> str:
    """Map an exception and pipeline step to a safe, non-sensitive user-facing message."""
    if isinstance(exc, StorageError):
        return "Storage error while reading or saving the document"
    if isinstance(exc, EmbeddingError):
        return "Embedding service error while indexing the document"
    if isinstance(exc, LLMError):
        return "AI analysis service error while processing the document"
    step_label = step.replace("_", " ").strip()
    if step_label and step_label != "queued":
        return f"Document processing failed during {step_label}"
    return "Document processing failed"


def _update_job(
    session: Session,
    job: Job,
    step: str,
    status: str = "running",
    error: str | None = None,
) -> None:
    job.step = step
    job.status = status
    job.error = error
    job.updated_at = datetime.now(UTC)
    session.commit()


def run_document_job(
    job_id: str,
    document_id: str,
    session_factory: sessionmaker[Session] | None = None,
    storage: StorageService | None = None,
    llm_provider: LLMProvider | None = None,
    embedding_provider: EmbeddingProvider | None = None,
) -> None:
    """Run extraction, OCR, language detection, PII masking, clauses, embeddings, and analysis."""
    factory = session_factory or get_session_factory()
    storage_service = storage or get_storage_service()
    provider = llm_provider or get_llm_provider()
    embedder = embedding_provider or get_embedding_provider()
    session = factory()
    current_step = "queued"
    started_at = time.perf_counter()

    try:
        job = session.get(Job, job_id)
        document = session.get(Document, document_id)
        if job is None or document is None:
            return
        logger.info("job_started job_id=%s document_id=%s", job_id, document_id)

        # Capture the user's preferred UI language before script detection updates
        # document.language to the document's detected language. That way opening
        # the summary right after processing returns instantly instead of blocking
        # on a second round of LLM calls.
        preferred_output_lang = normalize_output_language(document.language, fallback="en")

        document.status = "processing"
        current_step = "extracting_text"
        _update_job(session, job, step=current_step, status="running")

        file_bytes = storage_service.read_object(document.file_path)
        extraction = extract_document_pages(
            file_bytes=file_bytes,
            filename=document.file_path,
            language_hint=document.language,
            llm_provider=provider,
        )

        current_step = "detecting_language"
        _update_job(session, job, step=current_step, status="running")
        clean_page_texts = [sanitize_extracted_text(page.text) for page in extraction.pages]
        full_text = "\n".join(text for text in clean_page_texts if text)
        detection = detect_language_and_script(full_text)
        if full_text.strip():
            document.language = detection.language
        document.ocr_confidence = extraction.average_confidence
        session.commit()

        current_step = "masking_pii"
        _update_job(session, job, step=current_step, status="running")
        masked_texts, pii_mapping = mask_pages(clean_page_texts)

        # Replace previous page/clause/PII records atomically so retries stay idempotent.
        session.execute(delete(DocumentPage).where(DocumentPage.document_id == document.id))
        session.execute(delete(Clause).where(Clause.document_id == document.id))
        session.execute(delete(DocumentPiiMap).where(DocumentPiiMap.document_id == document.id))

        for extracted_page, clean_text, masked_text in zip(
            extraction.pages, clean_page_texts, masked_texts, strict=True
        ):
            session.add(
                DocumentPage(
                    document_id=document.id,
                    page_no=extracted_page.page_no,
                    text=clean_text,
                    masked_text=sanitize_extracted_text(masked_text),
                )
            )
        session.add(
            DocumentPiiMap(
                document_id=document.id,
                mapping_json=pii_mapping,
                updated_at=datetime.now(UTC),
            )
        )
        session.commit()

        current_step = "segmenting_clauses"
        _update_job(session, job, step=current_step, status="running")
        clauses = segment_clauses(
            [
                (page.page_no, clean_text)
                for page, clean_text in zip(extraction.pages, clean_page_texts, strict=True)
            ]
        )
        masked_clause_texts: list[str] = []
        for clause in clauses:
            masked_clause = mask_pii(clause.text, existing_mapping=pii_mapping)
            pii_mapping = masked_clause.mapping
            masked_clause_texts.append(masked_clause.masked_text)

        current_step = "embedding_clauses"
        _update_job(session, job, step=current_step, status="running")
        clause_vectors = (
            embedder.embed_texts(masked_clause_texts) if masked_clause_texts else []
        )
        for clause, vector in zip(clauses, clause_vectors, strict=True):
            session.add(
                Clause(
                    document_id=document.id,
                    page_no=clause.page_no,
                    clause_no=clause.clause_no,
                    text=clause.text,
                    embedding=vector,
                )
            )
        session.commit()

        current_step = "extracting_deadlines"
        _update_job(session, job, step=current_step, status="running")
        masked_full_text = "\n\n".join(masked_texts)
        output_lang = preferred_output_lang
        # Regex + dateparser runs locally in <1ms; when the LLM is enabled, deadlines
        # are extracted in the same single combined call as summary/fields/risks (4x faster).
        combined_deadlines = detect_deadlines(
            masked_text=masked_full_text,
            output_language=output_lang,
            llm_provider=None,
        )

        if provider.is_enabled:
            current_step = "analyzing_document"
            _update_job(session, job, step=current_step, status="running")
            analysis_result = run_and_persist_analysis(
                db=session,
                document=document,
                output_language=output_lang,
                provider=provider,
                include_combined_deadlines=True,
            )
            llm_deadlines = (
                analysis_result[1] if isinstance(analysis_result, tuple) else None
            )
            if llm_deadlines:
                seen_keys = {
                    (d.due_date, d.relative_days, d.base_text.lower()[:60])
                    for d in combined_deadlines
                }
                for item in llm_deadlines:
                    parsed_due = parse_absolute_date(item.due_date) if item.due_date else None
                    rel_days = item.relative_days or parse_relative_days(item.base_text)
                    key = (parsed_due, rel_days, item.base_text.lower()[:60])
                    if key not in seen_keys:
                        seen_keys.add(key)
                        combined_deadlines.append(
                            DetectedDeadline(
                                title=item.title.strip()[:255],
                                due_date=parsed_due,
                                base_text=item.base_text.strip()[:500],
                                relative_days=rel_days,
                            )
                        )
            elif llm_deadlines is None:
                # Combined prompt fell back to per-section calls; extract LLM deadlines too.
                combined_deadlines = detect_deadlines(
                    masked_text=masked_full_text,
                    output_language=output_lang,
                    llm_provider=provider,
                )

        session.execute(delete(Deadline).where(Deadline.document_id == document.id))
        for item in combined_deadlines:
            session.add(
                Deadline(
                    document_id=document.id,
                    title=item.title,
                    due_date=item.due_date,
                    base_text=item.base_text,
                    confirmed=False,
                    reminder_sent=False,
                )
            )
        session.commit()

        document.status = "ready"
        current_step = "completed"
        _update_job(session, job, step=current_step, status="completed", error=None)
        logger.info(
            "job_completed job_id=%s document_id=%s lang=%s ocr_conf=%s duration_s=%.2f",
            job_id,
            document_id,
            document.language,
            document.ocr_confidence,
            time.perf_counter() - started_at,
        )
    except TesseractNotAvailableError:
        session.rollback()
        logger.error("OCR unavailable: job_id=%s", job_id)
        job = session.get(Job, job_id)
        document = session.get(Document, document_id)
        if document is not None:
            document.status = "failed"
        if job is not None:
            _update_job(
                session,
                job,
                step="failed",
                status="failed",
                error="OCR engine is not available on this server",
            )
    except Exception as exc:
        session.rollback()
        http_status = _safe_http_status(exc)
        if http_status is not None:
            logger.error(
                "Background job failed: job_id=%s step=%s error=%s http_status=%s",
                job_id,
                current_step,
                type(exc).__name__,
                http_status,
            )
        else:
            logger.error(
                "Background job failed: job_id=%s step=%s error=%s",
                job_id,
                current_step,
                type(exc).__name__,
            )
        job = session.get(Job, job_id)
        document = session.get(Document, document_id)
        if document is not None:
            document.status = "failed"
        if job is not None:
            _update_job(
                session,
                job,
                step="failed",
                status="failed",
                error=_safe_job_error_message(current_step, exc),
            )
    finally:
        session.close()
