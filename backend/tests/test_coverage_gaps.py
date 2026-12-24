"""Targeted unit tests closing backend coverage gaps below 70% (R12).

Covers app/core/database.py, app/services/embeddings.py, and app/services/ocr.py
without requiring external Gemini credentials or a local Tesseract binary.
"""

import io
from pathlib import Path
from typing import Any

import httpx
import pytest
from PIL import Image

from app.core.config import Settings, get_settings
from app.core.database import get_db, get_engine, get_session_factory
from app.services.embeddings import (
    EmbeddingError,
    GeminiEmbeddingProvider,
    LocalHashEmbeddingProvider,
    _normalize,
    cosine_similarity,
    get_embedding_provider,
)
from app.services.llm import LLMProvider, LLMResponse
from app.services.ocr import (
    ExtractedPage,
    TesseractNotAvailableError,
    _extract_image_page,
    _infer_script_hint,
    _is_corrupted_pdf_text,
    _ocr_page_with_fallback,
    _preprocess_image,
    _run_tesseract_on_image,
    _summarize_pages,
    extract_document_pages,
    extract_multipage_images,
    sanitize_extracted_text,
)


class _VisionStubLLM(LLMProvider):
    provider_name = "stub"
    model_name = "stub-vision"

    def __init__(self, vision_text: str | None) -> None:
        self._vision_text = vision_text

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        del prompt, expect_json, temperature
        return LLMResponse(text="{}", provider=self.provider_name, model=self.model_name)

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        del image_bytes, language_hint
        return self._vision_text


def _png_bytes(size: tuple[int, int] = (80, 40)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color="white").save(buf, format="PNG")
    return buf.getvalue()


def test_database_helpers_with_temp_sqlite(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """get_engine, get_session_factory, and get_db work cleanly on a SQLite URL."""
    db_path = tmp_path / "cov.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    try:
        engine = get_engine()
        assert str(engine.url).startswith("sqlite:///")
        factory = get_session_factory()
        assert factory is not None
        gen = get_db()
        session = next(gen)
        assert session.is_active
        with pytest.raises(StopIteration):
            next(gen)
    finally:
        get_settings.cache_clear()
        get_engine.cache_clear()
        get_session_factory.cache_clear()


def test_embeddings_helpers_and_gemini_provider() -> None:
    """Cover _normalize, cosine_similarity edge cases, and Gemini HTTP paths."""
    assert _normalize([0.0, 0.0]) == [0.0, 0.0]
    assert LocalHashEmbeddingProvider().embed_texts(["   "]) == [[0.0] * 1024]
    assert cosine_similarity(None, [1.0]) == 0.0
    assert cosine_similarity([1.0], [1.0, 2.0]) == 0.0
    assert cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0
    assert round(cosine_similarity([1.0, 0.0], [1.0, 0.0]), 5) == 1.0

    # Factory selection
    local_cfg = Settings(embedding_provider="local", gemini_api_key="")
    assert isinstance(get_embedding_provider(local_cfg), LocalHashEmbeddingProvider)
    gem_cfg = Settings(embedding_provider="gemini", gemini_api_key="test-key")
    assert isinstance(get_embedding_provider(gem_cfg), GeminiEmbeddingProvider)

    # Mocked Gemini HTTP responses
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path.endswith(":embedContent"):
            return httpx.Response(200, json={"embedding": {"values": [3.0, 4.0]}})
        if request.url.path.endswith(":batchEmbedContents"):
            return httpx.Response(
                200,
                json={"embeddings": [{"values": [1.0, 0.0]}, {"values": [0.0, 1.0]}]},
            )
        return httpx.Response(500)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = GeminiEmbeddingProvider(api_key="k", dimensions=2, http_client=client)
    assert provider.embed_texts([]) == []
    assert len(provider.embed_texts(["only one"])) == 1
    assert len(provider.embed_texts(["first", "second"])) == 2
    q_vec = provider.embed_query("rent")
    assert round(q_vec[0], 3) == 0.6 and round(q_vec[1], 3) == 0.8
    assert any(p.endswith(":batchEmbedContents") for p in calls)

    # Error handling: batch fails -> falls back to single embedContent
    def fallback_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(":batchEmbedContents"):
            return httpx.Response(500, json={"error": "boom"})
        return httpx.Response(200, json={"embedding": {"values": [0.0, 2.0]}})

    fb_client = httpx.Client(transport=httpx.MockTransport(fallback_handler))
    fb_provider = GeminiEmbeddingProvider(api_key="k", dimensions=2, http_client=fb_client)
    assert len(fb_provider.embed_texts(["a", "b"])) == 2

    # HTTP error, network error, and malformed payload raise EmbeddingError
    def err_handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(403, json={})

    err_provider = GeminiEmbeddingProvider(
        api_key="k",
        dimensions=2,
        http_client=httpx.Client(transport=httpx.MockTransport(err_handler)),
    )
    with pytest.raises(EmbeddingError):
        err_provider.embed_query("x")

    def bad_json_handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(200, json={"embedding": {}})

    bad_provider = GeminiEmbeddingProvider(
        api_key="k",
        dimensions=2,
        http_client=httpx.Client(transport=httpx.MockTransport(bad_json_handler)),
    )
    with pytest.raises(EmbeddingError):
        bad_provider.embed_query("x")

    def net_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    net_provider = GeminiEmbeddingProvider(
        api_key="k",
        dimensions=2,
        http_client=httpx.Client(transport=httpx.MockTransport(net_handler)),
    )
    with pytest.raises(EmbeddingError):
        net_provider.embed_query("x")


def test_ocr_helpers_preprocessing_and_mocked_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cover OCR utility paths, Devanagari preprocessing, mocked Tesseract, and vision fallback."""
    assert sanitize_extracted_text("") == ""
    assert sanitize_extracted_text("ok\x00text\x07!") == "oktext!"
    assert _is_corrupted_pdf_text("", "") is True
    assert _is_corrupted_pdf_text("   ", "x" * 50) is True
    assert _is_corrupted_pdf_text("a" * 50, "a" * 50) is False
    assert _is_corrupted_pdf_text("\ufffd" * 10 + "a" * 50, "a" * 50) is True
    assert _is_corrupted_pdf_text("\x00" * 20 + "a" * 50, "a" * 50) is True

    assert _infer_script_hint("12345") is None
    assert _infer_script_hint("అద్దె ఒప్పందం నెలవారి") == "te"
    assert _infer_script_hint("किराया समझौता नोटिस") == "devanagari"
    assert _infer_script_hint("This is English rent text") is None

    assert _summarize_pages([]).low_confidence_warning is True
    summary = _summarize_pages([ExtractedPage(1, "hi", 85.0, "tesseract", True)])
    assert summary.average_confidence == 85.0

    # Devanagari preprocessing upscales small image
    small = Image.new("RGB", (400, 200), color="white")
    processed_hi = _preprocess_image(small, language_hint="hi")
    assert processed_hi.size[0] >= 800
    assert _preprocess_image(small, language_hint="en").size == (400, 200)

    # Missing Tesseract raises cleanly
    monkeypatch.setattr("app.services.ocr.is_tesseract_available", lambda: False)
    with pytest.raises(TesseractNotAvailableError):
        _run_tesseract_on_image(small, language_hint="en")

    # Mocked Tesseract output parsing + timeout
    monkeypatch.setattr("app.services.ocr.is_tesseract_available", lambda: True)

    def fake_ocr_data(*args: Any, **kwargs: Any) -> dict[str, list[Any]]:
        del args, kwargs
        return {
            "text": ["Rent", " ", "Rs.15000", "note"],
            "conf": ["90", "-1", "80", "bad"],
            "block_num": [1, 1, 1, 1],
            "par_num": [1, 1, 1, 1],
            "line_num": [1, 1, 1, 2],
        }

    monkeypatch.setattr("app.services.ocr.pytesseract.image_to_data", fake_ocr_data)
    text, conf = _run_tesseract_on_image(small, language_hint="en")
    assert "Rent Rs.15000" in text and "note" in text
    assert 80.0 <= conf <= 90.0

    def timeout_ocr(*args: Any, **kwargs: Any) -> dict[str, list[Any]]:
        del args, kwargs
        raise RuntimeError("Tesseract process timeout")

    monkeypatch.setattr("app.services.ocr.pytesseract.image_to_data", timeout_ocr)
    assert _run_tesseract_on_image(small, language_hint="en") == ("", 0.0)

    # Low-confidence retry + LLM vision fallback
    calls: list[str | None] = []

    def low_then_high(image: Image.Image, language_hint: str | None = None) -> tuple[str, float]:
        del image
        calls.append(language_hint)
        if language_hint == "en":
            return "weak", 40.0
        return "auto recovered", 55.0

    monkeypatch.setattr("app.services.ocr._run_tesseract_on_image", low_then_high)
    page = _ocr_page_with_fallback(
        small,
        page_no=1,
        language_hint="en",
        llm_provider=_VisionStubLLM("Vision transcribed text"),
    )
    assert calls == ["en", None]
    assert page.method == "llm_vision"
    assert page.text == "Vision transcribed text"

    img_bytes = _png_bytes()
    assert _extract_image_page(img_bytes, 1, "en", None).used_ocr is True
    multi = extract_multipage_images([(img_bytes, "p1.png"), (img_bytes, "p2.png")], "en")
    assert len(multi.pages) == 2

    with pytest.raises(ValueError, match="Unsupported extension"):
        extract_document_pages(b"data", "notes.txt")
