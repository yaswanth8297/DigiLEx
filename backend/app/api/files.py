"""Signed local-storage file download endpoint (development backend only)."""

import mimetypes
from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.deps import get_storage
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.services.storage import (
    InvalidSignedTokenError,
    StorageError,
    StorageService,
    verify_signed_file_token,
)

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{token}")
def download_signed_file(
    token: str,
    settings: Annotated[Settings, Depends(get_settings)],
    storage: Annotated[StorageService, Depends(get_storage)],
) -> Response:
    """Serve a private file for a valid, unexpired local HMAC signed token."""
    if settings.storage_backend != "local":
        raise AppError(status_code=404, code="NOT_FOUND", message="Endpoint not available")

    try:
        object_key = verify_signed_file_token(token, settings.storage_signing_secret)
    except InvalidSignedTokenError as exc:
        raise AppError(status_code=403, code="INVALID_SIGNED_URL", message=str(exc)) from exc

    try:
        data = storage.read_object(object_key)
    except StorageError as exc:
        raise AppError(status_code=404, code="FILE_NOT_FOUND", message="File not found") from exc

    media_type, _ = mimetypes.guess_type(object_key)
    return Response(
        content=data,
        media_type=media_type or "application/octet-stream",
        headers={"Cache-Control": "private, no-store"},
    )
