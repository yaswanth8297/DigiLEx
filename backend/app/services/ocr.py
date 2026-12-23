"""Direct text extraction (PDF/DOCX) and Tesseract OCR service (FR4, FR5)."""

import io
import logging
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium
import pytesseract
from docx import Document as DocxDocument
from PIL import Image, ImageFilter, ImageOps
from pypdf import PdfReader
from pytesseract import Output

from app.services.language import tesseract_langs_for_hint
from app.services.llm import LLMProvider

logger = logging.getLogger(__name__)

LOW_CONFIDENCE_THRESHOLD = 70.0
MIN_DIRECT_PDF_CHARS = 40
CORRUPTED_CHAR_RATIO_THRESHOLD = 0.05
CONTROL_CHAR_CORRUPTION_THRESHOLD = 0.15
TESSERACT_PAGE_TIMEOUT_SECONDS = 45
PDF_RENDER_SCALE = 200 / 72  # ~200 DPI (fast on free CPU while keeping Telugu crisp)

# Prevent Tesseract OpenMP from spawning host-core thread pools on low-vCPU
# containers (e.g. Render free tier 0.1 vCPU), which otherwise causes severe
# thrashing or apparent hangs during Telugu OCR.
os.environ.setdefault("OMP_THREAD_LIMIT", "1")

# Strip NUL bytes, lone UTF-16 surrogates, and disallowed C0 control chars that
# PostgreSQL TEXT/JSON columns reject (common in Telugu/CID PDF ToUnicode tables).
_BAD_TEXT_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]")
_SEVERE_CORRUPTION_RE = re.compile(r"[\ufffd\ud800-\udfff]")


def sanitize_extracted_text(text: str) -> str:
    """Remove NUL bytes, lone UTF-16 surrogates, and invalid control characters."""
    if not text:
        return ""
    return _BAD_TEXT_CHARS_RE.sub("", text)


def _is_corrupted_pdf_text(raw_text: str, clean_text: str) -> bool:
    """Return True when direct PDF extraction looks broken and needs OCR fallback."""
    clean_non_ws = len("".join(clean_text.split()))
    if clean_non_ws < MIN_DIRECT_PDF_CHARS:
        return True

    raw_non_ws = len("".join(raw_text.split()))
    if raw_non_ws == 0:
        return True

    severe_count = len(_SEVERE_CORRUPTION_RE.findall(raw_text))
    if severe_count > 0 and (severe_count / raw_non_ws) >= CORRUPTED_CHAR_RATIO_THRESHOLD:
        return True

    # Digital Telugu PDFs often emit ~5-8% NUL glyph slots while keeping 90%+ valid
    # Unicode Telugu; only force OCR when control-character corruption is widespread.
    bad_count = len(_BAD_TEXT_CHARS_RE.findall(raw_text)) + severe_count
    if bad_count == 0:
        return False

    return (bad_count / raw_non_ws) >= CONTROL_CHAR_CORRUPTION_THRESHOLD


class TesseractNotAvailableError(RuntimeError):
    """Raised when Tesseract OCR is required but the binary is not installed."""


@dataclass(frozen=True)
class ExtractedPage:
    """Extracted text and OCR metadata for one document page."""

    page_no: int
    text: str
    ocr_confidence: float
    method: str  # "direct_pdf", "direct_docx", "tesseract", or "llm_vision"
    used_ocr: bool


@dataclass(frozen=True)
class DocumentExtractionResult:
    """Aggregated page extraction result across a document or combined photos."""

    pages: list[ExtractedPage]
    average_confidence: float
    low_confidence_warning: bool


def is_tesseract_available() -> bool:
    """Return True if the Tesseract executable is discoverable on PATH."""
    return shutil.which("tesseract") is not None


_DEVANAGARI_HINTS = {"hi", "hin", "hindi", "sa", "san", "sanskrit", "devanagari"}


def _is_devanagari_hint(language_hint: str | None) -> bool:
    return bool(language_hint and language_hint.strip().lower() in _DEVANAGARI_HINTS)


def _preprocess_image(image: Image.Image, language_hint: str | None = None) -> Image.Image:
    gray = ImageOps.grayscale(image)
    if _is_devanagari_hint(language_hint):
        # Upscale small scans so Devanagari shirorekha bars and matras stay distinct.
        width, height = gray.size
        if width < 1400 and width > 0:
            scale = min(2.0, 1400.0 / width)
            gray = gray.resize(
                (int(width * scale), int(height * scale)),
                Image.Resampling.LANCZOS,
            )
        contrasted = ImageOps.autocontrast(gray, cutoff=1)
        return contrasted.filter(ImageFilter.SHARPEN)
    return ImageOps.autocontrast(gray)


def _image_to_bytes(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _run_tesseract_on_image(
    image: Image.Image,
    language_hint: str | None = None,
) -> tuple[str, float]:
    if not is_tesseract_available():
        raise TesseractNotAvailableError("tesseract executable is not installed on PATH")

    processed = _preprocess_image(image, language_hint=language_hint)
    lang_code = tesseract_langs_for_hint(language_hint)
    config = "--oem 1 --psm 6" if _is_devanagari_hint(language_hint) else ""
    try:
        data = pytesseract.image_to_data(
            processed,
            lang=lang_code,
            config=config,
            timeout=TESSERACT_PAGE_TIMEOUT_SECONDS,
            output_type=Output.DICT,
        )
    except RuntimeError as exc:
        logger.warning("tesseract_timeout_or_error lang=%s error=%s", lang_code, type(exc).__name__)
        return "", 0.0

    lines: dict[tuple[int, int, int], list[str]] = {}
    weighted_conf_sum = 0.0
    total_chars = 0

    n_items = len(data.get("text", []))
    for idx in range(n_items):
        word = str(data["text"][idx]).strip()
        if not word:
            continue
        conf_raw = str(data["conf"][idx]).strip()
        try:
            conf = float(conf_raw)
        except ValueError:
            conf = -1.0
        if conf >= 0:
            weight = max(1, len(word))
            weighted_conf_sum += conf * weight
            total_chars += weight

        line_key = (
            int(data["block_num"][idx]),
            int(data["par_num"][idx]),
            int(data["line_num"][idx]),
        )
        lines.setdefault(line_key, []).append(word)

    text_lines = [" ".join(words) for _, words in sorted(lines.items())]
    extracted_text = sanitize_extracted_text("\n".join(text_lines).strip())
    confidence = round(weighted_conf_sum / total_chars, 2) if total_chars > 0 else 0.0
    return extracted_text, confidence


def _ocr_page_with_fallback(
    image: Image.Image,
    page_no: int,
    language_hint: str | None,
    llm_provider: LLMProvider | None,
) -> ExtractedPage:
    text, confidence = _run_tesseract_on_image(image, language_hint=language_hint)
    method = "tesseract"

    # If a narrow language hint (e.g. UI language "en" on a Telugu PDF) scores low,
    # retry once with multilingual auto-detection before falling back to LLM vision.
    if (
        confidence < LOW_CONFIDENCE_THRESHOLD
        and language_hint is not None
        and tesseract_langs_for_hint(language_hint) != "eng+tel+hin+san"
    ):
        auto_text, auto_conf = _run_tesseract_on_image(image, language_hint=None)
        if auto_conf > confidence and auto_text:
            text, confidence = auto_text, auto_conf

    if confidence < LOW_CONFIDENCE_THRESHOLD and llm_provider is not None:
        fallback_text = llm_provider.extract_text_from_image(
            _image_to_bytes(image),
            language_hint=language_hint,
        )
        if fallback_text and fallback_text.strip():
            text = sanitize_extracted_text(fallback_text.strip())
            method = "llm_vision"

    return ExtractedPage(
        page_no=page_no,
        text=sanitize_extracted_text(text),
        ocr_confidence=confidence,
        method=method,
        used_ocr=True,
    )


def _infer_script_hint(text: str) -> str | None:
    """Infer 'te' or Devanagari hint when extracted text strongly shows that script."""
    telugu_chars = sum(1 for ch in text if 0x0C00 <= ord(ch) <= 0x0C7F)
    devanagari_chars = sum(1 for ch in text if 0x0900 <= ord(ch) <= 0x097F)
    latin_chars = sum(1 for ch in text if ("A" <= ch <= "Z") or ("a" <= ch <= "z"))
    total = telugu_chars + devanagari_chars + latin_chars
    if total == 0:
        return None
    if telugu_chars / total >= 0.35:
        return "te"
    if devanagari_chars / total >= 0.35:
        return "devanagari"
    return None


def _extract_pdf_pages(
    file_bytes: bytes,
    language_hint: str | None,
    llm_provider: LLMProvider | None,
) -> list[ExtractedPage]:
    reader = PdfReader(io.BytesIO(file_bytes))
    pdf_doc: pdfium.PdfDocument | None = None
    pages: list[ExtractedPage] = []
    sticky_hint: str | None = None

    try:
        for index, page in enumerate(reader.pages):
            page_no = index + 1
            raw_direct = page.extract_text() or ""
            clean_direct = sanitize_extracted_text(raw_direct).strip()
            if not _is_corrupted_pdf_text(raw_direct, clean_direct):
                pages.append(
                    ExtractedPage(
                        page_no=page_no,
                        text=clean_direct,
                        ocr_confidence=100.0,
                        method="direct_pdf",
                        used_ocr=False,
                    )
                )
                continue

            if pdf_doc is None:
                pdf_doc = pdfium.PdfDocument(file_bytes)
            bitmap = pdf_doc[index].render(scale=PDF_RENDER_SCALE)
            pil_image = bitmap.to_pil()
            detected_hint = _infer_script_hint(clean_direct)
            effective_hint = detected_hint or sticky_hint or language_hint
            try:
                extracted = _ocr_page_with_fallback(
                    image=pil_image,
                    page_no=page_no,
                    language_hint=effective_hint,
                    llm_provider=llm_provider,
                )
                if sticky_hint is None and extracted.ocr_confidence >= LOW_CONFIDENCE_THRESHOLD:
                    sticky_hint = _infer_script_hint(extracted.text)
                pages.append(extracted)
            except TesseractNotAvailableError:
                if clean_direct:
                    pages.append(
                        ExtractedPage(
                            page_no=page_no,
                            text=clean_direct,
                            ocr_confidence=50.0,
                            method="direct_pdf",
                            used_ocr=False,
                        )
                    )
                else:
                    raise
    finally:
        if pdf_doc is not None:
            pdf_doc.close()

    return pages


def _extract_docx_pages(file_bytes: bytes) -> list[ExtractedPage]:
    docx = DocxDocument(io.BytesIO(file_bytes))
    page_buffers: list[list[str]] = [[]]

    for paragraph in docx.paragraphs:
        has_page_break = any(
            'w:type="page"' in run._r.xml for run in paragraph.runs
        )
        text = paragraph.text.strip()
        if text:
            page_buffers[-1].append(text)
        if has_page_break:
            page_buffers.append([])

    for table in docx.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                page_buffers[-1].append(row_text)

    pages: list[ExtractedPage] = []
    for buffer in page_buffers:
        joined = sanitize_extracted_text("\n".join(buffer)).strip()
        if joined:
            pages.append(
                ExtractedPage(
                    page_no=len(pages) + 1,
                    text=joined,
                    ocr_confidence=100.0,
                    method="direct_docx",
                    used_ocr=False,
                )
            )

    if not pages:
        pages.append(
            ExtractedPage(
                page_no=1,
                text="",
                ocr_confidence=100.0,
                method="direct_docx",
                used_ocr=False,
            )
        )
    return pages


def _extract_image_page(
    file_bytes: bytes,
    page_no: int,
    language_hint: str | None,
    llm_provider: LLMProvider | None,
) -> ExtractedPage:
    with Image.open(io.BytesIO(file_bytes)) as img:
        return _ocr_page_with_fallback(
            image=img.copy(),
            page_no=page_no,
            language_hint=language_hint,
            llm_provider=llm_provider,
        )


def _summarize_pages(pages: list[ExtractedPage]) -> DocumentExtractionResult:
    if not pages:
        return DocumentExtractionResult(
            pages=[],
            average_confidence=0.0,
            low_confidence_warning=True,
        )
    avg_conf = round(sum(page.ocr_confidence for page in pages) / len(pages), 2)
    return DocumentExtractionResult(
        pages=pages,
        average_confidence=avg_conf,
        low_confidence_warning=avg_conf < LOW_CONFIDENCE_THRESHOLD,
    )


def extract_document_pages(
    file_bytes: bytes,
    filename: str,
    language_hint: str | None = None,
    llm_provider: LLMProvider | None = None,
) -> DocumentExtractionResult:
    """Extract text per page from PDF, DOCX, JPG, or PNG with OCR confidence."""
    extension = Path(filename).suffix.lower()
    if extension == ".pdf":
        pages = _extract_pdf_pages(file_bytes, language_hint, llm_provider)
    elif extension == ".docx":
        pages = _extract_docx_pages(file_bytes)
    elif extension in {".jpg", ".jpeg", ".png"}:
        pages = [_extract_image_page(file_bytes, 1, language_hint, llm_provider)]
    else:
        raise ValueError(f"Unsupported extension for extraction: {extension}")

    return _summarize_pages(pages)


def extract_multipage_images(
    images: list[tuple[bytes, str]],
    language_hint: str | None = None,
    llm_provider: LLMProvider | None = None,
) -> DocumentExtractionResult:
    """Combine multiple photo uploads into one multi-page extracted document."""
    pages: list[ExtractedPage] = []
    for index, (image_bytes, _filename) in enumerate(images, start=1):
        pages.append(
            _extract_image_page(
                file_bytes=image_bytes,
                page_no=index,
                language_hint=language_hint,
                llm_provider=llm_provider,
            )
        )
    return _summarize_pages(pages)
