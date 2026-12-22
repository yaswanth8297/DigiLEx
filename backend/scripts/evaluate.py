"""Evaluation runner for PRD Section 11 metrics on sample documents and Q&A sets.

Prints strictly what is measured — never invents missing metrics.

Usage:
    python scripts/evaluate.py
    python scripts/evaluate.py --samples-dir tests/samples \
        --questions-file tests/samples/questions_template.json
    python scripts/evaluate.py --use-llm   # requires GEMINI_API_KEY / configured LLM provider
"""

import argparse
import json
import sys
import time
from pathlib import Path
from statistics import mean
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.services.analysis import analyze_masked_document  # noqa: E402
from app.services.clauses import segment_clauses  # noqa: E402
from app.services.dates import detect_deadlines  # noqa: E402
from app.services.embeddings import LocalHashEmbeddingProvider, cosine_similarity  # noqa: E402
from app.services.llm import LLMError, get_llm_provider  # noqa: E402
from app.services.ocr import (  # noqa: E402
    TesseractNotAvailableError,
    extract_document_pages,
    is_tesseract_available,
)
from app.services.pii import mask_pages  # noqa: E402


def _levenshtein(a: str, b: str) -> int:
    """Compute character-level Levenshtein edit distance."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _char_accuracy(expected: str, actual: str) -> float:
    exp_norm = " ".join(expected.split())
    act_norm = " ".join(actual.split())
    if not exp_norm:
        return 1.0 if not act_norm else 0.0
    dist = _levenshtein(exp_norm, act_norm)
    return max(0.0, 1.0 - (dist / len(exp_norm)))


def _evaluate_samples(
    samples_dir: Path,
    use_llm: bool,
) -> dict[str, Any]:
    expected_files = sorted(samples_dir.glob("*.expected.json"))
    date_hits = 0
    date_total = 0
    json_valid = 0
    json_total = 0
    ocr_by_lang: dict[str, list[float]] = {}
    ocr_conf_by_lang: dict[str, list[float]] = {}
    extract_latencies_ms: list[float] = []
    date_latencies_ms: list[float] = []
    llm_latencies_ms: list[float] = []
    docs_evaluated = 0
    docs_skipped_no_tesseract: list[str] = []

    llm_provider = get_llm_provider(get_settings()) if use_llm else None

    for exp_path in expected_files:
        doc_name = exp_path.name[: -len(".expected.json")]
        doc_path = samples_dir / doc_name
        if not doc_path.is_file():
            continue

        expected = json.loads(exp_path.read_text(encoding="utf-8"))
        lang_hint = expected.get("language")
        raw_bytes = doc_path.read_bytes()

        t0 = time.perf_counter()
        try:
            extraction = extract_document_pages(raw_bytes, doc_name, language_hint=lang_hint)
        except TesseractNotAvailableError:
            docs_skipped_no_tesseract.append(doc_name)
            continue
        extract_latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        docs_evaluated += 1

        full_text = "\n\n".join(p.text for p in extraction.pages)

        # OCR character accuracy per language (when ground-truth expected_text supplied)
        if extraction.pages and any(p.used_ocr for p in extraction.pages):
            lang_key = str(lang_hint or "unknown")
            ocr_conf_by_lang.setdefault(lang_key, []).append(extraction.average_confidence)
            exp_text = expected.get("expected_text")
            if isinstance(exp_text, str) and exp_text.strip():
                ocr_by_lang.setdefault(lang_key, []).append(_char_accuracy(exp_text, full_text))

        # Date detection accuracy (deterministic regex + dateparser)
        expected_dates: list[str] = [str(d) for d in expected.get("expected_dates", [])]
        if expected_dates:
            td = time.perf_counter()
            found_deadlines = detect_deadlines(full_text, llm_provider=None)
            date_latencies_ms.append((time.perf_counter() - td) * 1000.0)
            found_haystack = " ".join(
                f"{dl.due_date.isoformat() if dl.due_date else ''} {dl.base_text}"
                for dl in found_deadlines
            ).lower()
            for target in expected_dates:
                date_total += 1
                if target.lower() in found_haystack:
                    date_hits += 1

        # Optional LLM JSON validity rate
        if use_llm and llm_provider is not None and llm_provider.is_enabled:
            masked_pages, _ = mask_pages([p.text for p in extraction.pages])
            clauses = segment_clauses(
                [(p.page_no, masked_pages[i]) for i, p in enumerate(extraction.pages)]
            )
            tl = time.perf_counter()
            json_total += 1
            try:
                bundle = analyze_masked_document(
                    masked_text="\n\n".join(masked_pages),
                    masked_clauses=[
                        {"page_no": c.page_no, "clause_no": c.clause_no, "text": c.text}
                        for c in clauses
                    ],
                    output_language="te" if lang_hint == "te" else "en",
                    provider=llm_provider,
                )
                if (
                    bundle.summary_status == "ok"
                    and bundle.fields_status == "ok"
                    and bundle.risks_status == "ok"
                ):
                    json_valid += 1
            except LLMError:
                pass
            llm_latencies_ms.append((time.perf_counter() - tl) * 1000.0)

    return {
        "samples_with_expected_json": len(expected_files),
        "documents_evaluated": docs_evaluated,
        "tesseract_available": is_tesseract_available(),
        "skipped_no_tesseract": docs_skipped_no_tesseract,
        "date_detection": {
            "found": date_hits,
            "total": date_total,
            "accuracy_pct": round((date_hits / date_total) * 100, 2) if date_total else None,
        },
        "json_validity": {
            "valid": json_valid,
            "total": json_total,
            "rate_pct": round((json_valid / json_total) * 100, 2) if json_total else None,
        },
        "ocr_char_accuracy_pct_by_lang": {
            k: round(mean(vals) * 100, 2) for k, vals in sorted(ocr_by_lang.items())
        },
        "ocr_word_confidence_pct_by_lang": {
            k: round(mean(vals), 2) for k, vals in sorted(ocr_conf_by_lang.items())
        },
        "latency_ms": {
            "extract_avg": round(mean(extract_latencies_ms), 2) if extract_latencies_ms else None,
            "date_detect_avg": round(mean(date_latencies_ms), 2) if date_latencies_ms else None,
            "llm_analysis_avg": round(mean(llm_latencies_ms), 2) if llm_latencies_ms else None,
        },
    }


def _evaluate_questions(samples_dir: Path, questions_file: Path | None) -> dict[str, Any]:
    if questions_file is None or not questions_file.is_file():
        return {"total": 0, "retrieval_hits": 0, "citation_correctness_pct": None}

    items = json.loads(questions_file.read_text(encoding="utf-8"))
    if not isinstance(items, list) or not items:
        return {"total": 0, "retrieval_hits": 0, "citation_correctness_pct": None}

    embedder = LocalHashEmbeddingProvider()
    hits = 0
    evaluated = 0
    latencies_ms: list[float] = []

    for item in items:
        doc_name = item.get("document")
        question = str(item.get("question", "")).strip()
        expected_clause = str(item.get("expected_clause_no", "")).strip()
        if not doc_name or not question or not expected_clause:
            continue
        doc_path = samples_dir / str(doc_name)
        if not doc_path.is_file():
            continue

        try:
            extraction = extract_document_pages(doc_path.read_bytes(), str(doc_name))
        except TesseractNotAvailableError:
            continue

        clauses = segment_clauses([(p.page_no, p.text) for p in extraction.pages])
        if not clauses:
            continue

        t0 = time.perf_counter()
        q_vec = embedder.embed_query(question)
        c_vecs = embedder.embed_texts([c.text for c in clauses])
        scored = sorted(
            zip(clauses, c_vecs, strict=True),
            key=lambda pair: cosine_similarity(q_vec, pair[1]),
            reverse=True,
        )[:3]
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        evaluated += 1
        top_clause_nos = {str(c.clause_no).strip() for c, _ in scored}
        if expected_clause in top_clause_nos:
            hits += 1

    return {
        "total": evaluated,
        "retrieval_hits_at_3": hits,
        "citation_correctness_pct": round((hits / evaluated) * 100, 2) if evaluated else None,
        "retrieval_latency_ms_avg": round(mean(latencies_ms), 2) if latencies_ms else None,
        "note": (
            "Measures local-hash top-3 clause retrieval recall; supply full 30-question "
            "set and enable --use-llm + Gemini embeddings for full end-to-end citation audit."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run DigiLEx evaluation metrics (PRD Section 11)")
    parser.add_argument(
        "--samples-dir",
        type=Path,
        default=BACKEND_ROOT / "tests" / "samples",
        help="Directory containing sample docs and *.expected.json files",
    )
    parser.add_argument(
        "--questions-file",
        type=Path,
        default=BACKEND_ROOT / "tests" / "samples" / "questions_template.json",
        help="JSON list of {document, question, expected_clause_no}",
    )
    parser.add_argument(
        "--use-llm",
        action="store_true",
        help="Call configured LLM provider to measure JSON validity rate and LLM latency",
    )
    args = parser.parse_args()

    sample_metrics = _evaluate_samples(args.samples_dir, use_llm=args.use_llm)
    qa_metrics = _evaluate_questions(args.samples_dir, args.questions_file)

    report = {"samples": sample_metrics, "questions": qa_metrics}
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
