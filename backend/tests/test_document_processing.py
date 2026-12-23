"""Tests for FR4, FR5, FR15 (PII masking), clause segmentation, and the job pipeline."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.jobs.runner import run_document_job
from app.models import Clause, Document, DocumentPage, DocumentPiiMap, Job
from app.services.clauses import segment_clauses
from app.services.language import detect_language_and_script
from app.services.llm import DisabledLLMProvider, LLMProvider, LLMResponse
from app.services.ocr import (
    LOW_CONFIDENCE_THRESHOLD,
    DocumentExtractionResult,
    ExtractedPage,
    extract_document_pages,
    extract_multipage_images,
    is_tesseract_available,
    sanitize_extracted_text,
)
from app.services.pii import mask_pages, mask_pii, restore_pii
from app.services.storage import LocalStorageService

SAMPLES_DIR = Path(__file__).parent / "samples"


class _StubVisionProvider(LLMProvider):
    def __init__(self, replacement_text: str) -> None:
        self.replacement_text = replacement_text
        self.calls = 0

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        del prompt, expect_json, temperature
        return LLMResponse(text="", provider="stub", model="stub")

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        del image_bytes, language_hint
        self.calls += 1
        return self.replacement_text


def test_language_and_script_detection() -> None:
    """Detect English, Telugu, Hindi, and Sanskrit scripts accurately."""
    en = detect_language_and_script("This rental agreement requires 30 days notice.")
    assert en.language == "en"
    assert en.script == "latin"

    te = detect_language_and_script("అద్దెదారు ప్రతి నెలా 5వ తేదీలోపు అద్దె చెల్లించాలి.")
    assert te.language == "te"
    assert te.script == "telugu"
    assert "tel" in te.tesseract_langs

    hi = detect_language_and_script("यह किराया समझौता है और इसमें नियम दिए गए हैं।")
    assert hi.language == "hi"
    assert hi.script == "devanagari"

    sa = detect_language_and_script("अयं नियमः सर्वेषु अपि तथा एव विधेयः अस्ति इति।")
    assert sa.language == "sa"
    assert sa.script == "devanagari"


def test_seeded_pii_always_masked_and_restored() -> None:
    """Seeded Aadhaar, PAN, phone, email, and labeled names are always masked and restored."""
    seeded = {
        "aadhaar_spaced": "2345 6789 0123",
        "aadhaar_compact": "345678901234",
        "pan": "ABCDE1234F",
        "phone_intl": "+91 98765 43210",
        "phone_local": "9123456789",
        "email": "anitha.rao@example.com",
        "name": "Anitha Rao",
    }
    text = (
        f"Tenant: Ms. {seeded['name']}\n"
        f"Aadhaar: {seeded['aadhaar_spaced']} and {seeded['aadhaar_compact']}\n"
        f"PAN: {seeded['pan']}\n"
        f"Phone: {seeded['phone_intl']} or {seeded['phone_local']}\n"
        f"Email: {seeded['email']}\n"
        "1. Monthly rent is Rs. 15,000."
    )

    result = mask_pii(text)
    for label, secret_value in seeded.items():
        assert secret_value not in result.masked_text, f"{label} leaked into masked text"

    assert "[AADHAAR_1]" in result.masked_text
    assert "[PAN_1]" in result.masked_text
    assert "[PHONE_1]" in result.masked_text
    assert "[EMAIL_1]" in result.masked_text
    assert "[PERSON_1]" in result.masked_text

    restored = restore_pii(result.masked_text, result.mapping)
    assert restored == text


def test_mask_pages_reuses_consistent_placeholders() -> None:
    """Same PII across pages receives identical placeholders."""
    masked, mapping = mask_pages(
        [
            "PAN: ABCDE1234F email: user@example.com",
            "Repeated PAN: ABCDE1234F and email: user@example.com",
        ]
    )
    assert "[PAN_1]" in masked[0]
    assert "[PAN_1]" in masked[1]
    assert "[EMAIL_1]" in masked[0]
    assert "[EMAIL_1]" in masked[1]
    assert len(mapping) == 2


def test_clause_segmentation_preserves_page_numbers() -> None:
    """Numbered English and Telugu clauses retain their source page numbers."""
    segments = segment_clauses(
        [
            (
                1,
                "TERMS AND CONDITIONS\n"
                "1. Rent is payable by the 5th day.\n"
                "2. Security deposit is refundable.",
            ),
            (
                2,
                "నిబంధన 1: అద్దె ప్రతి నెలా చెల్లించాలి.\n"
                "నిబంధన 2: 30 రోజుల ముందు నోటీసు ఇవ్వాలి.",
            ),
        ]
    )
    page_one = [s for s in segments if s.page_no == 1]
    page_two = [s for s in segments if s.page_no == 2]
    assert any(s.clause_no == "1" and "Rent" in s.text for s in page_one)
    assert any(s.clause_no == "2" and "deposit" in s.text for s in page_one)
    assert len(page_two) == 2
    assert [s.clause_no for s in page_two] == ["1", "2"]


def test_direct_extraction_english_pdf_and_docx_and_telugu_docx() -> None:
    """Text PDF and DOCX files extract directly without OCR at 100% confidence."""
    pdf_bytes = (SAMPLES_DIR / "english_notice.pdf").read_bytes()
    pdf_result = extract_document_pages(pdf_bytes, "english_notice.pdf")
    assert len(pdf_result.pages) == 1
    assert pdf_result.pages[0].method == "direct_pdf"
    assert pdf_result.average_confidence == 100.0
    assert not pdf_result.low_confidence_warning
    assert "LEGAL NOTICE" in pdf_result.pages[0].text

    en_docx = (SAMPLES_DIR / "english_rent.docx").read_bytes()
    en_result = extract_document_pages(en_docx, "english_rent.docx")
    assert en_result.pages[0].method == "direct_docx"
    assert "ABCDE1234F" in en_result.pages[0].text

    te_docx = (SAMPLES_DIR / "telugu_clauses.docx").read_bytes()
    te_result = extract_document_pages(te_docx, "telugu_clauses.docx")
    assert te_result.pages[0].method == "direct_docx"
    detection = detect_language_and_script(te_result.pages[0].text)
    assert detection.language == "te"


def test_disabled_llm_provider_stub_returns_none() -> None:
    """DisabledLLMProvider stub safely returns None without external calls."""
    stub = DisabledLLMProvider()
    assert stub.extract_text_from_image(b"fake", language_hint="en") is None


@pytest.mark.skipif(not is_tesseract_available(), reason="Tesseract binary not installed")
def test_ocr_on_english_and_telugu_sample_images() -> None:
    """Run real Tesseract OCR on synthetic English and Telugu PNGs and multi-page combine."""
    en_bytes = (SAMPLES_DIR / "english_scan.png").read_bytes()
    en_res = extract_document_pages(en_bytes, "english_scan.png", language_hint="en")
    assert en_res.pages[0].used_ocr is True
    assert en_res.pages[0].method == "tesseract"
    assert "NOTICE" in en_res.pages[0].text.upper()
    assert en_res.average_confidence >= 0.0

    te_bytes = (SAMPLES_DIR / "telugu_notice.png").read_bytes()
    te_res = extract_document_pages(te_bytes, "telugu_notice.png", language_hint="te")
    assert te_res.pages[0].used_ocr is True
    assert detect_language_and_script(te_res.pages[0].text).language == "te"
    assert te_res.average_confidence >= 0.0

    combined = extract_multipage_images(
        [(en_bytes, "english_scan.png"), (te_bytes, "telugu_notice.png")],
        language_hint=None,
    )
    assert [p.page_no for p in combined.pages] == [1, 2]
    assert combined.low_confidence_warning == (
        combined.average_confidence < LOW_CONFIDENCE_THRESHOLD
    )


@pytest.mark.skipif(not is_tesseract_available(), reason="Tesseract binary not installed")
def test_ocr_uses_llm_vision_fallback_when_confidence_is_low(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When OCR confidence is below 70%, LLMProvider fallback is invoked."""
    monkeypatch.setattr(
        "app.services.ocr._run_tesseract_on_image",
        lambda _img, language_hint=None: ("blurry", 42.0),
    )
    vision_stub = _StubVisionProvider("Recovered text from vision fallback")
    en_bytes = (SAMPLES_DIR / "english_scan.png").read_bytes()
    result = extract_document_pages(
        en_bytes,
        "english_scan.png",
        language_hint="en",
        llm_provider=vision_stub,
    )
    assert vision_stub.calls == 1
    assert result.pages[0].method == "llm_vision"
    assert result.pages[0].text == "Recovered text from vision fallback"
    assert result.low_confidence_warning is True


def test_ocr_retries_multilingual_when_wrong_language_hint_scores_low(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When UI hint 'en' reads a Telugu scan poorly, retry with multilingual auto-detect."""
    calls: list[str | None] = []

    def _fake_tesseract(_img: object, language_hint: str | None = None) -> tuple[str, float]:
        calls.append(language_hint)
        if language_hint == "en":
            return "garbled latin noise", 34.5
        return "నిబంధన 1: అద్దె రూ. 12,000 చెల్లించాలి.", 90.8

    monkeypatch.setattr("app.services.ocr._run_tesseract_on_image", _fake_tesseract)
    vision_stub = _StubVisionProvider("should not be called")
    te_bytes = (SAMPLES_DIR / "telugu_notice.png").read_bytes()

    result = extract_document_pages(
        te_bytes,
        "telugu_notice.png",
        language_hint="en",
        llm_provider=vision_stub,
    )
    assert calls == ["en", None]
    assert vision_stub.calls == 0
    assert result.pages[0].method == "tesseract"
    assert result.average_confidence == 90.8
    assert result.low_confidence_warning is False


def test_pipeline_writes_pages_masked_text_pii_map_and_clauses(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    storage_service: LocalStorageService,
) -> None:
    """Upload english_rent.docx and verify pages, PII map, clauses, and language edit."""
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "pipeline@example.com", "password": "StrongPassword123"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    docx_bytes = (SAMPLES_DIR / "english_rent.docx").read_bytes()

    upload = client.post(
        "/api/v1/documents",
        headers=headers,
        files={
            "file": (
                "english_rent.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload.status_code == 202
    doc_id = upload.json()["document_id"]
    job_id = upload.json()["job_id"]

    # Ensure pipeline runs deterministically against test DB/storage without external LLM.
    run_document_job(
        job_id=job_id,
        document_id=doc_id,
        session_factory=db_session_factory,
        storage=storage_service,
        llm_provider=DisabledLLMProvider(),
    )

    with db_session_factory() as db:
        doc = db.get(Document, doc_id)
        job = db.get(Job, job_id)
        pages = list(db.scalars(select(DocumentPage).where(DocumentPage.document_id == doc_id)))
        clauses = list(db.scalars(select(Clause).where(Clause.document_id == doc_id)))
        pii_map = db.get(DocumentPiiMap, doc_id)

        assert doc is not None and doc.status == "ready"
        assert doc.language == "en"
        assert doc.ocr_confidence == 100.0
        assert job is not None and job.status == "completed" and job.step == "completed"

        assert len(pages) == 1
        assert "2345 6789 0123" not in pages[0].masked_text
        assert "ABCDE1234F" not in pages[0].masked_text
        assert "anitha.rao@example.com" not in pages[0].masked_text
        assert "+91 98765 43210" not in pages[0].masked_text
        assert pii_map is not None
        assert restore_pii(pages[0].masked_text, pii_map.mapping_json) == pages[0].text
        assert len(clauses) >= 3
        assert all(c.page_no == 1 for c in clauses)

    # User can correct detected language via PATCH /api/v1/documents/{id} (FR5).
    patch_res = client.patch(
        f"/api/v1/documents/{doc_id}",
        headers=headers,
        json={"language": "te"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["language"] == "te"
    assert patch_res.json()["ocr_warning"] is False


def test_sanitize_extracted_text_strips_nul_and_surrogates_preserves_telugu() -> None:
    """NUL bytes, control chars, and lone surrogates are stripped without harming Telugu."""
    dirty = "తెలుగు\x00 ఒప్పందం\x07\n\tనిబంధన 1: \ud800రూ. 12,000"
    cleaned = sanitize_extracted_text(dirty)
    assert "\x00" not in cleaned
    assert "\x07" not in cleaned
    assert "\ud800" not in cleaned
    assert cleaned == "తెలుగు ఒప్పందం\n\tనిబంధన 1: రూ. 12,000"


def test_pdf_extraction_falls_back_to_ocr_on_corrupted_telugu_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Broken PDF ToUnicode output with NUL/replacement chars triggers Telugu OCR fallback."""

    class _FakePage:
        def extract_text(self) -> str:
            return "తెలుగు\x00\x00\ufffd\x00నోటీసు " * 10

    class _FakeReader:
        def __init__(self, _stream: object) -> None:
            self.pages = [_FakePage()]

    class _FakeBitmap:
        def to_pil(self) -> object:
            return object()

    class _FakePdfDoc:
        def __init__(self, _bytes: bytes) -> None:
            pass

        def __getitem__(self, _idx: int) -> object:
            return type("_P", (), {"render": lambda self, scale: _FakeBitmap()})()

        def close(self) -> None:
            pass

    captured_hints: list[str | None] = []

    def _fake_ocr(
        image: object,
        page_no: int,
        language_hint: str | None,
        llm_provider: object,
    ) -> ExtractedPage:
        del image, llm_provider
        captured_hints.append(language_hint)
        return ExtractedPage(
            page_no=page_no,
            text="నిబంధన 1: అద్దె రూ. 12,000.",
            ocr_confidence=86.0,
            method="tesseract",
            used_ocr=True,
        )

    monkeypatch.setattr("app.services.ocr.PdfReader", _FakeReader)
    monkeypatch.setattr("app.services.ocr.pdfium.PdfDocument", _FakePdfDoc)
    monkeypatch.setattr("app.services.ocr._ocr_page_with_fallback", _fake_ocr)

    result = extract_document_pages(b"%PDF-1.4\nfake", "telugu.pdf", language_hint=None)
    assert captured_hints == ["te"]
    assert result.pages[0].used_ocr is True
    assert result.pages[0].method == "tesseract"
    assert "\x00" not in result.pages[0].text


def test_digital_telugu_pdf_with_minor_nul_bytes_uses_direct_extraction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Digital Telugu PDFs with ~6% NUL glyph slots stay on fast direct_pdf extraction."""

    class _FakePage:
        def extract_text(self) -> str:
            return ("నిబంధన 1: అద్దెదారు ప్రతి నెలా అద్దె చెల్లించాలి.\x00 " * 5)

    class _FakeReader:
        def __init__(self, _stream: object) -> None:
            self.pages = [_FakePage()]

    monkeypatch.setattr("app.services.ocr.PdfReader", _FakeReader)
    result = extract_document_pages(b"%PDF-1.4\nfake", "telugu_digital.pdf", language_hint="en")
    assert result.pages[0].method == "direct_pdf"
    assert result.pages[0].used_ocr is False
    assert result.average_confidence == 100.0
    assert "\x00" not in result.pages[0].text


def test_pipeline_sanitizes_nul_bytes_and_supports_telugu_filename(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    storage_service: LocalStorageService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Pipeline succeeds on Telugu filenames and strips NUL/surrogates before DB insert."""
    monkeypatch.setattr(
        "app.jobs.runner.extract_document_pages",
        lambda file_bytes, filename, language_hint=None, llm_provider=None: (
            DocumentExtractionResult(
                pages=[
                    ExtractedPage(
                        page_no=1,
                        text="నిబంధన 1:\x00 అద్దె\ud800 రూ. 12,000 చెల్లించాలి.",
                        ocr_confidence=100.0,
                        method="direct_pdf",
                        used_ocr=False,
                    )
                ],
                average_confidence=100.0,
                low_confidence_warning=False,
            )
        ),
    )

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "telugu@example.com", "password": "StrongPassword123"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    docx_bytes = (SAMPLES_DIR / "telugu_clauses.docx").read_bytes()

    upload = client.post(
        "/api/v1/documents",
        headers=headers,
        data={"language": "te"},
        files={
            "file": (
                "అద్దె_ఒప్పందం.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload.status_code == 202
    doc_id = upload.json()["document_id"]
    job_id = upload.json()["job_id"]

    run_document_job(
        job_id=job_id,
        document_id=doc_id,
        session_factory=db_session_factory,
        storage=storage_service,
        llm_provider=DisabledLLMProvider(),
    )

    with db_session_factory() as db:
        doc = db.get(Document, doc_id)
        job = db.get(Job, job_id)
        pages = list(db.scalars(select(DocumentPage).where(DocumentPage.document_id == doc_id)))
        assert doc is not None and doc.status == "ready"
        assert doc.language == "te"
        assert doc.title == "అద్దె_ఒప్పందం"
        assert job is not None and job.status == "completed"
        assert len(pages) == 1
        assert "\x00" not in pages[0].text
        assert "\ud800" not in pages[0].text
        assert "\x00" not in pages[0].masked_text
