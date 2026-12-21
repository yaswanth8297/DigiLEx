"""Shared FastAPI dependencies for authentication and services."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import TokenError, decode_token
from app.models import User
from app.services.embeddings import EmbeddingProvider, get_embedding_provider
from app.services.llm import LLMProvider, get_llm_provider
from app.services.storage import StorageService, get_storage_service

bearer_scheme = HTTPBearer(auto_error=False)


def get_storage(
    settings: Annotated[Settings, Depends(get_settings)],
) -> StorageService:
    """Return the configured private storage service."""
    return get_storage_service(settings)


def get_llm(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LLMProvider:
    """Return the configured LLMProvider (primary + fallback or disabled)."""
    return get_llm_provider(settings)


def get_embeddings(
    settings: Annotated[Settings, Depends(get_settings)],
) -> EmbeddingProvider:
    """Return the configured multilingual EmbeddingProvider."""
    return get_embedding_provider(settings)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    """Authenticate the caller via Bearer JWT access token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Authentication credentials were not provided",
        )

    try:
        payload = decode_token(credentials.credentials, "access", settings)
    except TokenError as exc:
        raise AppError(status_code=401, code=exc.code, message=exc.message) from exc

    user = db.get(User, payload["sub"])
    if user is None:
        raise AppError(status_code=401, code="UNAUTHORIZED", message="User account not found")
    return user
