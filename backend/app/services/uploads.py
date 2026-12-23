"""Upload validation helpers for allowed document types and sizes (FR3)."""

import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

from fastapi import UploadFile

from app.core.errors import AppError

ALLOWED_EXTENSIONS: dict[str, tuple[str, ...]] = {
    ".pdf": ("application/pdf",),
    ".docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    ),
    ".jpg": ("image/jpeg",),
    ".jpeg": ("image/jpeg",),
    ".png": ("image/png",),
}

CANONICAL_CONTENT_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}

_CHUNK_SIZE = 1024 * 1024  # 1 MiB


@dataclass(frozen=True)
class ValidatedUpload:
    """Validated file bytes and safe normalized metadata."""

    data: bytes
    extension: str
    content_type: str
    safe_title: str


def _has_valid_magic_bytes(extension: str, data: bytes) -> bool:
    if extension == ".pdf":
        return data.startswith(b"%PDF-")
    if extension == ".png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in {".jpg", ".jpeg"}:
        return data.startswith(b"\xff\xd8\xff")
    if extension == ".docx":
        if not data.startswith(b"PK\x03\x04"):
            return False
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                names = set(archive.namelist())
                return "word/document.xml" in names
        except zipfile.BadZipFile:
            return False
    return False


async def read_and_validate_upload(
    upload: UploadFile,
    max_bytes: int,
    override_title: str | None = None,
) -> ValidatedUpload:
    """Stream, size-check, type-check, and signature-check an uploaded file."""
    original_name = Path(upload.filename or "document").name
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise AppError(
            status_code=415,
            code="UNSUPPORTED_FILE_TYPE",
            message="Only PDF, DOCX, JPG, and PNG files are supported",
        )

    reported_type = (upload.content_type or "").split(";")[0].strip().lower()
    if reported_type and reported_type not in ALLOWED_EXTENSIONS[extension]:
        raise AppError(
            status_code=415,
            code="UNSUPPORTED_FILE_TYPE",
            message="File content type does not match the allowed file extension",
        )

    chunks: list[bytes] = []
    total_size = 0
    while True:
        chunk = await upload.read(_CHUNK_SIZE)
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > max_bytes:
            raise AppError(
                status_code=413,
                code="FILE_TOO_LARGE",
                message=f"File exceeds the maximum allowed size of {max_bytes // (1024 * 1024)} MB",
            )
        chunks.append(chunk)

    if total_size == 0:
        raise AppError(
            status_code=400,
            code="EMPTY_FILE",
            message="Uploaded file is empty",
        )

    data = b"".join(chunks)
    if not _has_valid_magic_bytes(extension, data):
        raise AppError(
            status_code=415,
            code="UNSUPPORTED_FILE_TYPE",
            message="File contents do not match the declared file type",
        )

    raw_title = (override_title or Path(original_name).stem or "Untitled document")
    cleaned_title = "".join(
        ch for ch in raw_title if ch >= " " and not (0xD800 <= ord(ch) <= 0xDFFF)
    ).strip()
    safe_title = cleaned_title[:255] or "Untitled document"

    return ValidatedUpload(
        data=data,
        extension=extension,
        content_type=CANONICAL_CONTENT_TYPES[extension],
        safe_title=safe_title,
    )
