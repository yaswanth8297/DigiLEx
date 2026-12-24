"""Idempotent demo seed script for presentations (R13).

Refuses to run unless DEMO_SEED=true and DEMO_PASSWORD is provided in the environment.
Creates:
  - 1 demo citizen account (demo.citizen@digilex.example)
  - 1 verified demo lawyer account (demo.lawyer@digilex.example)
  - 1 sample case owned by the demo lawyer containing English and Telugu sample docs,
    clauses, local-hash embeddings, deadlines, 2 hearings, and 2 tasks.

Security rule: NEVER creates an admin account.

Usage (from backend/):
    DEMO_SEED=true DEMO_PASSWORD="ChangeMeDemo123!" python scripts/seed_demo.py
"""

import os
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.database import get_session_factory  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models import (  # noqa: E402
    Case,
    CaseTask,
    Clause,
    Deadline,
    Document,
    DocumentPage,
    DocumentPiiMap,
    Hearing,
    LawyerProfile,
    User,
)
from app.services.clauses import segment_clauses  # noqa: E402
from app.services.dates import detect_deadlines  # noqa: E402
from app.services.embeddings import LocalHashEmbeddingProvider  # noqa: E402
from app.services.language import detect_language_and_script  # noqa: E402
from app.services.ocr import extract_document_pages  # noqa: E402
from app.services.pii import mask_pages  # noqa: E402

SAMPLES_DIR = BACKEND_ROOT / "tests" / "samples"
DEMO_CITIZEN_EMAIL = "demo.citizen@digilex.example"
DEMO_LAWYER_EMAIL = "demo.lawyer@digilex.example"
DEMO_CASE_NUMBER = "DEMO-2026-01"
DEMO_SAMPLE_DOCS: tuple[tuple[str, str, str], ...] = (
    ("english_rent.docx", "Rental Agreement (Demo)", "rent_agreement"),
    ("english_notice.pdf", "Legal Notice (Demo)", "legal_notice"),
    ("telugu_clauses.docx", "Telugu Rental Clauses (Demo)", "rent_agreement"),
)


def _require_demo_env() -> str:
    if os.environ.get("DEMO_SEED", "").strip().lower() != "true":
        raise SystemExit("Refusing to seed demo data: set DEMO_SEED=true to confirm.")
    password = os.environ.get("DEMO_PASSWORD", "")
    if len(password) < 10:
        raise SystemExit("Refusing to seed demo data: DEMO_PASSWORD must be at least 10 chars.")
    return password


def _upsert_user(
    db: Session,
    email: str,
    password: str,
    role: str,
    language: str = "en",
) -> User:
    if role not in {"citizen", "lawyer"}:
        raise ValueError("seed_demo.py may only create citizen or lawyer accounts")
    user = db.scalar(select(User).where(User.email == email))
    if user is not None:
        return user
    user = User(
        email=email,
        password_hash=hash_password(password),
        role=role,
        status="active",
        language=language,
        text_size="normal",
    )
    db.add(user)
    db.flush()
    return user


def seed_demo_data(
    db: Session,
    demo_password: str,
    samples_dir: Path = SAMPLES_DIR,
) -> dict[str, int]:
    """Idempotently populate demo citizen, verified lawyer, case, docs, hearings, and tasks."""
    if len(demo_password) < 10:
        raise ValueError("demo_password must be at least 10 characters")

    embedder = LocalHashEmbeddingProvider()
    _upsert_user(db, DEMO_CITIZEN_EMAIL, demo_password, role="citizen", language="en")
    lawyer = _upsert_user(db, DEMO_LAWYER_EMAIL, demo_password, role="lawyer", language="en")

    profile = db.get(LawyerProfile, lawyer.id)
    if profile is None:
        profile = LawyerProfile(
            user_id=lawyer.id,
            full_name="Ananya Rao (Demo Advocate)",
            enrolment_no="TS/DEMO/2026",
            state_bar_council="Bar Council of Telangana",
            practice_areas=["Civil", "Tenancy", "Property"],
            courts=["City Civil Court, Hyderabad"],
            languages=["en", "te"],
            verification_status="verified",
            verified_at=datetime.now(UTC),
        )
        db.add(profile)
        db.flush()

    case = db.scalar(
        select(Case).where(Case.owner_id == lawyer.id, Case.case_number == DEMO_CASE_NUMBER)
    )
    if case is None:
        case = Case(
            owner_id=lawyer.id,
            title="Rao v. Sharma — Tenancy & Notice (Demo)",
            case_number=DEMO_CASE_NUMBER,
            court="City Civil Court, Hyderabad",
            case_type="Civil",
            stage="Pre-trial",
            client_name="Srinivas Rao",
            opposite_party="Vikram Sharma",
            status="open",
            tags=["demo", "tenancy", "notice"],
        )
        db.add(case)
        db.flush()

    docs_created = 0
    for filename, title, doc_type in DEMO_SAMPLE_DOCS:
        doc_path = samples_dir / filename
        if not doc_path.is_file():
            continue
        existing_doc = db.scalar(
            select(Document).where(
                Document.user_id == lawyer.id,
                Document.case_ref == case.id,
                Document.title == title,
            )
        )
        if existing_doc is not None:
            continue

        extraction = extract_document_pages(doc_path.read_bytes(), filename)
        page_texts = [p.text for p in extraction.pages]
        full_text = "\n\n".join(page_texts)
        detected = detect_language_and_script(full_text)
        masked_texts, pii_map = mask_pages(page_texts)

        document = Document(
            user_id=lawyer.id,
            title=title,
            doc_type=doc_type,
            language=detected.language,
            case_id=case.case_number,
            case_ref=case.id,
            file_path=f"demo/{filename}",
            status="ready",
            ocr_confidence=extraction.average_confidence,
        )
        db.add(document)
        db.flush()

        for page, masked_text in zip(extraction.pages, masked_texts, strict=True):
            db.add(
                DocumentPage(
                    document_id=document.id,
                    page_no=page.page_no,
                    text=page.text,
                    masked_text=masked_text,
                )
            )
        db.add(
            DocumentPiiMap(
                document_id=document.id,
                mapping_json=pii_map,
                updated_at=datetime.now(UTC),
            )
        )

        clauses = segment_clauses([(p.page_no, p.text) for p in extraction.pages])
        vectors = embedder.embed_texts([c.text for c in clauses]) if clauses else []
        for clause, vector in zip(clauses, vectors, strict=True):
            db.add(
                Clause(
                    document_id=document.id,
                    page_no=clause.page_no,
                    clause_no=clause.clause_no,
                    text=clause.text,
                    risk_level="yellow" if "notice" in clause.text.lower() else "green",
                    risk_reason="Seeded demo risk marker for review.",
                    summary=clause.text[:160],
                    embedding=vector,
                )
            )

        for dl in detect_deadlines(full_text, llm_provider=None):
            db.add(
                Deadline(
                    document_id=document.id,
                    title=dl.title,
                    due_date=dl.due_date,
                    base_text=dl.base_text,
                    confirmed=False,
                )
            )
        docs_created += 1

    today = date.today()
    db.execute(delete(Hearing).where(Hearing.case_id == case.id))
    db.add_all(
        [
            Hearing(
                case_id=case.id,
                hearing_date=today + timedelta(days=6),
                stage="Arguments on interim deposit",
                notes="Verify original lease agreement and notice delivery receipt.",
                reminder_offsets_days=[7, 1, 0],
            ),
            Hearing(
                case_id=case.id,
                hearing_date=today + timedelta(days=21),
                stage="Evidence marking",
                notes="Prepare Telugu translation affidavit for Exhibit A3.",
                reminder_offsets_days=[7, 1, 0],
            ),
        ]
    )

    db.execute(delete(CaseTask).where(CaseTask.case_id == case.id))
    db.add_all(
        [
            CaseTask(
                case_id=case.id,
                title="Confirm notice receipt date with client",
                due_date=today + timedelta(days=2),
                priority="high",
                done=False,
            ),
            CaseTask(
                case_id=case.id,
                title="Review Telugu clauses summary with client",
                due_date=today + timedelta(days=4),
                priority="medium",
                done=False,
            ),
        ]
    )
    db.commit()

    return {
        "citizens": 1,
        "lawyers": 1,
        "cases": 1,
        "documents_created": docs_created,
        "hearings": 2,
        "tasks": 2,
    }


def main() -> None:
    """CLI entrypoint gated by DEMO_SEED=true and DEMO_PASSWORD."""
    demo_password = _require_demo_env()
    factory = get_session_factory()
    with factory() as db:
        counts = seed_demo_data(db, demo_password=demo_password)
    print(f"Seeded demo data: {counts}")


if __name__ == "__main__":
    main()
