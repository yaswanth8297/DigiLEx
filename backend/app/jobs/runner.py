"""Background document processing pipeline (PRD section 5 steps 1 to 4)."""

import logging
from datetime import UTC, datetime

from sqlalchemy import delete
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import get_session_factory
from app.models import Clause, Deadline, Document, DocumentPage, DocumentPiiMap, Job
from app.services.analysis import normalize_output_language, run_and_persist_analysis
from app.services.clauses import segment_clauses
from app.services.dates import detect_deadlines
from app.services.embeddings import EmbeddingProvider, get_embedding_provider
from app.services.language import detect_language_and_script
from app.services.llm import LLMProvider, get_llm_provider
from app.services.ocr import TesseractNotAvailableError, extract_document_pages
from app.services.pii import mask_pages, mask_pii
from app.services.storage import StorageService, get_storage_service

logger = logging.getLogger(__name__)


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

    try:
        job = session.get(Job, job_id)
        document = session.get(Document, document_id)
        if job is None or document is None:
            return

        document.status = "processing"
        _update_job(session, job, step="extracting_text", status="running")

        file_bytes = storage_service.read_object(document.file_path)
        extraction = extract_document_pages(
            file_bytes=file_bytes,
            filename=document.file_path,
            language_hint=document.language,
            llm_provider=provider,
        )

        _update_job(session, job, step="detecting_language", status="running")
        full_text = "\n".join(page.text for page in extraction.pages if page.text)
        detection = detect_language_and_script(full_text)
        if full_text.strip():
            document.language = detection.language
        document.ocr_confidence = extraction.average_confidence
        session.commit()

        _update_job(session, job, step="masking_pii", status="running")
        masked_texts, pii_mapping = mask_pages([page.text for page in extraction.pages])

        # Replace previous page/clause/PII records atomically so retries stay idempotent.
        session.execute(delete(DocumentPage).where(DocumentPage.document_id == document.id))
        session.execute(delete(Clause).where(Clause.document_id == document.id))
        session.execute(delete(DocumentPiiMap).where(DocumentPiiMap.document_id == document.id))

        for extracted_page, masked_text in zip(extraction.pages, masked_texts, strict=True):
            session.add(
                DocumentPage(
                    document_id=document.id,
                    page_no=extracted_page.page_no,
                    text=extracted_page.text,
                    masked_text=masked_text,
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

        _update_job(session, job, step="segmenting_clauses", status="running")
        clauses = segment_clauses(
            [(page.page_no, page.text) for page in extraction.pages]
        )
        masked_clause_texts: list[str] = []
        for clause in clauses:
            masked_clause = mask_pii(clause.text, existing_mapping=pii_mapping)
            pii_mapping = masked_clause.mapping
            masked_clause_texts.append(masked_clause.masked_text)

        _update_job(session, job, step="embedding_clauses", status="running")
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

        _update_job(session, job, step="extracting_deadlines", status="running")
        masked_full_text = "\n\n".join(masked_texts)
        output_lang = normalize_output_language(document.language, fallback="en")
        detected_deadlines = detect_deadlines(
            masked_text=masked_full_text,
            output_language=output_lang,
            llm_provider=provider if provider.is_enabled else None,
        )
        session.execute(delete(Deadline).where(Deadline.document_id == document.id))
        for item in detected_deadlines:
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

        if provider.is_enabled:
            _update_job(session, job, step="analyzing_document", status="running")
            run_and_persist_analysis(
                db=session,
                document=document,
                output_language=output_lang,
                provider=provider,
            )

        document.status = "ready"
        _update_job(session, job, step="completed", status="completed", error=None)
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
        logger.error("Background job failed: job_id=%s error=%s", job_id, type(exc).__name__)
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
                error="Document processing failed",
            )
    finally:
        session.close()
