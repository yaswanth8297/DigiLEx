"""Opt-in integration test calling the real configured LLM on sample documents.

Run explicitly with:
    RUN_LLM_INTEGRATION=1 GEMINI_API_KEY=<key> pytest -m integration
"""

import os
from pathlib import Path

import pytest

from app.core.config import Settings, get_settings
from app.services.analysis import analyze_masked_document
from app.services.clauses import segment_clauses
from app.services.llm import get_llm_provider
from app.services.ocr import extract_document_pages
from app.services.pii import mask_pages

SAMPLES_DIR = Path(__file__).parent / "samples"


def _configured_api_key() -> str:
    return (os.getenv("GEMINI_API_KEY") or get_settings().gemini_api_key or "").strip()


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_LLM_INTEGRATION") != "1" or not _configured_api_key(),
    reason="Opt-in real LLM integration test (set RUN_LLM_INTEGRATION=1 and GEMINI_API_KEY)",
)
@pytest.mark.parametrize(
    ("filename", "output_lang"),
    [
        ("english_rent.docx", "en"),
        ("telugu_clauses.docx", "te"),
    ],
)
def test_real_llm_analysis_on_samples(filename: str, output_lang: str) -> None:
    """Call real Gemini provider on masked English and Telugu sample documents."""
    settings = Settings(
        llm_provider="gemini",
        gemini_api_key=_configured_api_key(),
    )
    provider = get_llm_provider(settings)
    extraction = extract_document_pages((SAMPLES_DIR / filename).read_bytes(), filename)
    masked_texts, _ = mask_pages([page.text for page in extraction.pages])
    clauses = segment_clauses(
        [(page.page_no, masked_texts[i]) for i, page in enumerate(extraction.pages)]
    )

    bundle = analyze_masked_document(
        masked_text="\n\n".join(masked_texts),
        masked_clauses=[
            {"page_no": c.page_no, "clause_no": c.clause_no, "text": c.text}
            for c in clauses
        ],
        output_language="te" if output_lang == "te" else "en",
        provider=provider,
    )

    assert bundle.summary.disclaimer
    assert bundle.summary_status in {"ok", "partial"}
    assert bundle.fields_status in {"ok", "partial"}
    assert bundle.risks_status in {"ok", "partial"}
