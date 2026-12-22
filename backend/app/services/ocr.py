"""Direct text extraction (PDF/DOCX) and Tesseract OCR service (FR4, FR5)."""

import io
import logging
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
PDF_RENDER_SCALE = 250 / 72  # ~250 DPI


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
    data = pytesseract.image_to_data(
        processed,
        lang=lang_code,
        config=config,
        output_type=Output.DICT,
    )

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
    extracted_text = "\n".join(text_lines).strip()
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

    if confidence < LOW_CONFIDENCE_THRESHOLD and llm_provider is not None:
        fallback_text = llm_provider.extract_text_from_image(
            _image_to_bytes(image),
            language_hint=language_hint,
        )
        if fallback_text and fallback_text.strip():
            text = fallback_text.strip()
            method = "llm_vision"

    return ExtractedPage(
        page_no=page_no,
        text=text,
        ocr_confidence=confidence,
        method=method,
        used_ocr=True,
    )


def _extract_pdf_pages(
    file_bytes: bytes,
    language_hint: str | None,
    llm_provider: LLMProvider | None,
) -> list[ExtractedPage]:
    reader = PdfReader(io.BytesIO(file_bytes))
    pdf_doc: pdfium.PdfDocument | None = None
    pages: list[ExtractedPage] = []

    try:
        for index, page in enumerate(reader.pages):
            page_no = index + 1
            direct_text = (page.extract_text() or "").strip()
            non_ws_len = len("".join(direct_text.split()))
            if non_ws_len >= MIN_DIRECT_PDF_CHARS:
                pages.append(
                    ExtractedPage(
                        page_no=page_no,
                        text=direct_text,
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
            pages.append(
                _ocr_page_with_fallback(
                    image=pil_image,
                    page_no=page_no,
                    language_hint=language_hint,
                    llm_provider=llm_provider,
                )
            )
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
        joined = "\n".join(buffer).strip()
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
