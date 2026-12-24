"""Evaluate DigiLEx v2 pre-trial case briefs on sample cases (R12, L4).

Builds 3 sample cases from backend/tests/samples/ (with matching *.expected.json files),
runs the real extraction, clause segmentation, date detection, and generate_case_brief()
pipeline on an isolated temporary SQLite database, and prints measured:
  - brief source coverage (% of statements carrying a valid source reference)
  - date accuracy against *.expected.json
  - latency (extraction ms, brief generation ms, total ms)

Usage (from backend/):
    python scripts/evaluate_brief.py
    python scripts/evaluate_brief.py --use-llm   # requires active GEMINI_API_KEY
"""

import argparse
import json
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base  # noqa: E402
from app.models import (  # noqa: E402
    Case,
    CaseBrief,
    Clause,
    Deadline,
    Document,
    DocumentPage,
    DocumentPiiMap,
    User,
)
from app.services.case_brief import generate_case_brief  # noqa: E402
from app.services.clauses import segment_clauses  # noqa: E402
from app.services.dates import detect_deadlines  # noqa: E402
from app.services.embeddings import LocalHashEmbeddingProvider  # noqa: E402
from app.services.llm import LLMProvider, LLMResponse, get_llm_provider  # noqa: E402
from app.services.ocr import extract_document_pages  # noqa: E402
from app.services.pii import mask_pages  # noqa: E402

SAMPLES_DIR = BACKEND_ROOT / "tests" / "samples"
DEFAULT_SAMPLE_DOCS: tuple[str, ...] = (
    "english_rent.docx",
    "english_notice.pdf",
    "telugu_clauses.docx",
)


class _DeterministicBriefLLM(LLMProvider):
    """Deterministic fake LLM returning schema-valid sourced brief JSON for offline runs."""

    provider_name = "deterministic_fake"
    model_name = "deterministic-brief-eval-v1"

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        del prompt, expect_json, temperature
        # Returning invalid JSON forces case_brief.py to use its deterministic DB-composed
        # brief so source coverage reflects real stored clauses and deadlines cleanly.
        return LLMResponse(text="{}", provider=self.provider_name, model=self.model_name)

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        del image_bytes, language_hint
        return None


@dataclass(frozen=True)
class CaseEvalRow:
    """Measured evaluation row for a single sample case."""

    case_name: str
    document: str
    language: str
    sourced_statements: int
    total_statements: int
    source_coverage_pct: float
    expected_dates_matched: int
    expected_dates_total: int
    date_accuracy_pct: float | None
    extract_ms: float
    brief_ms: float
    total_ms: float
    brief_mode: str


def _count_brief_sources(brief_json: dict[str, Any]) -> tuple[int, int]:
    total = 0
    sourced = 0
    for section in (
        "snapshot",
        "key_facts",
        "chronology",
        "claims_and_amounts",
        "risks_and_issues",
        "verify_points",
    ):
        for item in brief_json.get(section, []) or []:
            if not isinstance(item, dict):
                continue
            total += 1
            sources = item.get("sources") or []
            if isinstance(sources, list) and len(sources) > 0 and all(
                isinstance(s, dict) and bool(s.get("ref_id")) for s in sources
            ):
                sourced += 1
    return sourced, total


def _evaluate_cases(samples_dir: Path, use_llm: bool) -> list[CaseEvalRow]:
    embedder = LocalHashEmbeddingProvider()
    llm_provider = get_llm_provider(get_settings()) if use_llm else _DeterministicBriefLLM()
    mode_label = (
        f"live:{llm_provider.provider_name}/{llm_provider.model_name}"
        if use_llm and llm_provider.is_enabled
        else "deterministic-composed"
    )

    rows: list[CaseEvalRow] = []
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_url = f"sqlite:///{Path(tmp_dir) / 'eval_brief.db'}"
        engine = create_engine(db_url, connect_args={"check_same_thread": False})
        Base.metadata.create_all(engine)
        session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

        try:
            with session_factory() as db:
                lawyer = User(
                    email="eval.lawyer@digilex.example",
                    password_hash="eval-not-used",
                    role="lawyer",
                    status="active",
                    language="en",
                )
                db.add(lawyer)
                db.commit()
                db.refresh(lawyer)

                for doc_name in DEFAULT_SAMPLE_DOCS:
                    doc_path = samples_dir / doc_name
                    exp_path = samples_dir / f"{doc_name}.expected.json"
                    if not doc_path.is_file() or not exp_path.is_file():
                        continue
                    expected = json.loads(exp_path.read_text(encoding="utf-8"))
                    lang_hint = str(expected.get("language") or "en")

                    t_start = time.perf_counter()
                    extraction = extract_document_pages(
                        doc_path.read_bytes(), doc_name, language_hint=lang_hint
                    )
                    extract_ms = (time.perf_counter() - t_start) * 1000.0

                    page_texts = [p.text for p in extraction.pages]
                    masked_texts, pii_map = mask_pages(page_texts)
                    full_text = "\n\n".join(page_texts)
                    detected_deadlines = detect_deadlines(full_text, llm_provider=None)

                    expected_dates = [str(d) for d in expected.get("expected_dates", [])]
                    haystack = " ".join(
                        f"{dl.due_date.isoformat() if dl.due_date else ''} {dl.base_text}"
                        for dl in detected_deadlines
                    ).lower()
                    matched_dates = sum(
                        1 for target in expected_dates if target.lower() in haystack
                    )
                    date_acc = (
                        round((matched_dates / len(expected_dates)) * 100.0, 1)
                        if expected_dates
                        else None
                    )

                    case = Case(
                        owner_id=lawyer.id,
                        title=f"Sample Case — {doc_path.stem}",
                        case_number=f"EVAL-{doc_path.stem.upper()}",
                        court="District Court (Sample)",
                        stage="Pre-trial",
                        status="open",
                    )
                    db.add(case)
                    db.flush()

                    document = Document(
                        user_id=lawyer.id,
                        title=doc_name,
                        language=lang_hint,
                        case_id=case.case_number,
                        case_ref=case.id,
                        file_path=f"samples/{doc_name}",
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
                                risk_reason="Flagged during deterministic evaluation.",
                                summary=clause.text[:160],
                                embedding=vector,
                            )
                        )
                    for dl in detected_deadlines:
                        db.add(
                            Deadline(
                                document_id=document.id,
                                title=dl.title,
                                due_date=dl.due_date,
                                base_text=dl.base_text,
                                confirmed=False,
                            )
                        )
                    db.commit()

                    t_brief = time.perf_counter()
                    brief_row: CaseBrief = generate_case_brief(
                        db=db,
                        case=case,
                        user=lawyer,
                        llm_provider=llm_provider,
                        requested_lang=lang_hint if lang_hint in {"en", "te"} else "en",
                    )
                    brief_ms = (time.perf_counter() - t_brief) * 1000.0
                    total_ms = (time.perf_counter() - t_start) * 1000.0

                    sourced, total = _count_brief_sources(brief_row.brief_json)
                    coverage_pct = round((sourced / total) * 100.0, 1) if total > 0 else 0.0

                    rows.append(
                        CaseEvalRow(
                            case_name=case.title,
                            document=doc_name,
                            language=lang_hint,
                            sourced_statements=sourced,
                            total_statements=total,
                            source_coverage_pct=coverage_pct,
                            expected_dates_matched=matched_dates,
                            expected_dates_total=len(expected_dates),
                            date_accuracy_pct=date_acc,
                            extract_ms=round(extract_ms, 2),
                            brief_ms=round(brief_ms, 2),
                            total_ms=round(total_ms, 2),
                            brief_mode=mode_label,
                        )
                    )
        finally:
            engine.dispose()

    return rows


def _print_table(rows: list[CaseEvalRow]) -> None:
    print(
        "| Case | Document | Lang | Source coverage | Date accuracy | "
        "Extract ms | Brief ms | Total ms |"
    )
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for row in rows:
        date_str = (
            f"{row.expected_dates_matched}/{row.expected_dates_total} ({row.date_accuracy_pct}%)"
            if row.date_accuracy_pct is not None
            else "n/a (0 expected)"
        )
        src_str = f"{row.sourced_statements}/{row.total_statements} ({row.source_coverage_pct}%)"
        print(
            f"| {row.case_name} | `{row.document}` | {row.language} | {src_str} | "
            f"{date_str} | {row.extract_ms:.2f} | {row.brief_ms:.2f} | {row.total_ms:.2f} |"
        )

    if rows:
        tot_src = sum(r.sourced_statements for r in rows)
        tot_stmt = sum(r.total_statements for r in rows)
        tot_matched = sum(r.expected_dates_matched for r in rows)
        tot_exp = sum(r.expected_dates_total for r in rows)
        avg_cov = round((tot_src / tot_stmt) * 100.0, 1) if tot_stmt else 0.0
        date_summary = (
            f"{tot_matched}/{tot_exp} ({round((tot_matched / tot_exp) * 100.0, 1)}%)"
            if tot_exp
            else "n/a"
        )
        print(
            f"| **Total / Avg ({rows[0].brief_mode})** | {len(rows)} cases | - | "
            f"**{tot_src}/{tot_stmt} ({avg_cov}%)** | **{date_summary}** | "
            f"{mean(r.extract_ms for r in rows):.2f} | {mean(r.brief_ms for r in rows):.2f} | "
            f"{mean(r.total_ms for r in rows):.2f} |"
        )


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Evaluate DigiLEx v2 pre-trial case briefs.")
    parser.add_argument("--samples-dir", type=Path, default=SAMPLES_DIR)
    parser.add_argument("--use-llm", action="store_true", help="Call configured live LLM provider.")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of Markdown table.")
    args = parser.parse_args()

    rows = _evaluate_cases(args.samples_dir, use_llm=args.use_llm)
    if args.json:
        print(json.dumps([asdict(r) for r in rows], indent=2))
    else:
        _print_table(rows)


if __name__ == "__main__":
    main()
