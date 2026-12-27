"""Shared pytest fixtures with isolated SQLite DB and local temp storage."""

from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

import app.models  # noqa: F401
from app.api.deps import get_embeddings, get_llm, get_storage
from app.api.public import invalidate_public_stats_cache
from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.core.rate_limit import (
    admin_login_rate_limiter,
    ai_rate_limiter,
    login_rate_limiter,
    password_reset_rate_limiter,
)
from app.main import app
from app.services.embeddings import LocalHashEmbeddingProvider
from app.services.llm import DisabledLLMProvider
from app.services.settings_store import invalidate_runtime_caches
from app.services.storage import LocalStorageService


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    except Exception:
        pass
    finally:
        cursor.close()


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    """Return isolated Settings pointing at a temp directory."""
    return Settings(
        environment="test",
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        jwt_secret_key="test-jwt-secret-key-at-least-32-chars-long",
        storage_backend="local",
        storage_local_dir=str(tmp_path / "storage"),
        storage_signing_secret="test-storage-signing-secret-key",
        login_rate_limit_per_minute=5,
        max_upload_mb=15,
    )


@pytest.fixture
def db_session_factory(test_settings: Settings) -> Generator[sessionmaker[Session], None, None]:
    """Create all tables in a fresh temp SQLite DB and tear down after the test."""
    engine = create_engine(
        test_settings.database_url,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    try:
        yield factory
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def storage_service(test_settings: Settings) -> LocalStorageService:
    """Return a LocalStorageService backed by a temp folder."""
    return LocalStorageService(
        base_dir=test_settings.storage_local_dir,
        signing_secret=test_settings.storage_signing_secret,
    )


@pytest.fixture
def client(
    test_settings: Settings,
    db_session_factory: sessionmaker[Session],
    storage_service: LocalStorageService,
) -> Generator[TestClient, None, None]:
    """Return a TestClient wired to isolated DB, storage, and settings."""
    login_rate_limiter.reset()
    admin_login_rate_limiter.reset()
    password_reset_rate_limiter.reset()
    ai_rate_limiter.reset()
    invalidate_runtime_caches()
    invalidate_public_stats_cache()

    def override_get_db() -> Generator[Session, None, None]:
        session = db_session_factory()
        try:
            yield session
        finally:
            session.close()

    def override_get_settings() -> Settings:
        return test_settings

    def override_get_storage() -> LocalStorageService:
        return storage_service

    def override_get_llm() -> DisabledLLMProvider:
        return DisabledLLMProvider()

    def override_get_embeddings() -> LocalHashEmbeddingProvider:
        return LocalHashEmbeddingProvider()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    app.dependency_overrides[get_storage] = override_get_storage
    app.dependency_overrides[get_llm] = override_get_llm
    app.dependency_overrides[get_embeddings] = override_get_embeddings

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        login_rate_limiter.reset()
        admin_login_rate_limiter.reset()
        password_reset_rate_limiter.reset()
        ai_rate_limiter.reset()
        invalidate_runtime_caches()
        invalidate_public_stats_cache()
