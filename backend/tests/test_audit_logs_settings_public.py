"""Tests for R2: audit_logs, request_logs, llm_usage, flags, maintenance, and public API."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import Session, sessionmaker

import app.services.audit as audit_module
from app.core.config import get_settings
from app.models import (
    Announcement,
    AuditLog,
    Chat,
    Clause,
    ContentItem,
    Document,
    FeatureFlag,
    Job,
    LlmUsage,
    Message,
    RequestLog,
    SecurityEvent,
    SiteSetting,
    User,
)
from app.services.audit import audit
from app.services.llm import LLMProvider, LLMResponse
from app.services.llm_usage import UsageLoggingLLMProvider, llm_usage_context
from app.services.request_logs import cleanup_old_request_logs
from app.services.settings_store import invalidate_runtime_caches, is_feature_enabled


class _FakeUsageLLM(LLMProvider):
    provider_name = "fake_gemini"
    model_name = "gemini-3.5-flash-lite"

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        del prompt, expect_json, temperature
        return LLMResponse(
            text="SECRET_MODEL_OUTPUT_DO_NOT_LOG",
            provider=self.provider_name,
            model=self.model_name,
            prompt_tokens=1000,
            completion_tokens=500,
            total_tokens=1500,
            latency_ms=123.4,
        )

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        del image_bytes, language_hint
        return None


def test_audit_service_is_append_only_and_redacts_secrets(
    db_session_factory: sessionmaker[Session],
) -> None:
    """audit_logs service exposes no update/delete functions and masks secrets/PII."""
    public_names = {name.lower() for name in dir(audit_module) if not name.startswith("_")}
    assert not any("update" in name or "delete" in name for name in public_names)

    with db_session_factory() as db:
        actor = User(
            email="actor@example.com",
            password_hash="hashed",
            role="admin",
            status="active",
        )
        db.add(actor)
        db.commit()
        db.refresh(actor)

        row = audit(
            db,
            None,
            actor,
            action="user.suspend",
            target_type="user",
            target_id="target-1",
            before={"status": "active", "password": "SuperSecretPassword!"},
            after={"status": "suspended", "email": "alice.rao@example.com"},
        )
        assert row.actor_id == actor.id
        assert row.actor_role == "admin"
        assert row.before_json is not None
        assert row.before_json["password"] == "[REDACTED]"
        assert row.after_json is not None
        assert "alice.rao@example.com" not in str(row.after_json)
        assert db.query(AuditLog).count() == 1


def test_request_logs_store_route_template_without_body_or_query(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """request_logs stores metadata only and never persists raw IDs, bodies, or query strings."""
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "logtest@example.com", "password": "UniqueBodyPassword123"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    res = client.get(
        "/api/v1/documents/nonexistent-secret-id?debug=SuperSecretQuery",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 404

    with db_session_factory() as db:
        logs = list(db.scalars(select(RequestLog)).all())
        assert len(logs) >= 2
        blob = " ".join(f"{r.method} {r.path_template} {r.request_id}" for r in logs)
        assert "UniqueBodyPassword123" not in blob
        assert "SuperSecretQuery" not in blob
        assert "nonexistent-secret-id" not in blob
        assert any(r.path_template == "/api/v1/documents/{document_id}" for r in logs)
        assert any(r.user_id == reg.json()["user"]["id"] for r in logs)


def test_cleanup_old_request_logs_respects_retention_days(
    db_session_factory: sessionmaker[Session],
) -> None:
    """Retention cleanup removes only rows older than retention_days."""
    now = datetime.now(UTC)
    with db_session_factory() as db:
        db.add(
            RequestLog(
                method="GET",
                path_template="/api/v1/health",
                status=200,
                latency_ms=1.0,
                created_at=now - timedelta(days=120),
            )
        )
        db.add(
            RequestLog(
                method="GET",
                path_template="/api/v1/health",
                status=200,
                latency_ms=1.0,
                created_at=now - timedelta(days=5),
            )
        )
        db.commit()

        deleted = cleanup_old_request_logs(db, retention_days=90)
        assert deleted == 1
        assert db.query(RequestLog).count() == 1


def test_llm_usage_wrapper_logs_metadata_only_and_cost(
    db_session_factory: sessionmaker[Session],
) -> None:
    """UsageLoggingLLMProvider records tokens, cost, and feature without prompt/output text."""
    wrapped = UsageLoggingLLMProvider(
        _FakeUsageLLM(),
        session_factory=db_session_factory,
    )
    with llm_usage_context(feature="chat", user_id="user-123"):
        resp = wrapped.generate_text("SECRET_PROMPT_DO_NOT_LOG")
    assert resp.text == "SECRET_MODEL_OUTPUT_DO_NOT_LOG"

    with db_session_factory() as db:
        rows = list(db.scalars(select(LlmUsage)).all())
        assert len(rows) == 1
        row = rows[0]
        assert row.feature == "chat"
        assert row.user_id == "user-123"
        assert row.provider == "fake_gemini"
        assert row.model == "gemini-3.5-flash-lite"
        assert row.tokens_in == 1000
        assert row.tokens_out == 500
        assert row.status == "ok"
        assert row.estimated_cost > 0
        serialized = repr(row.__dict__)
        assert "SECRET_PROMPT_DO_NOT_LOG" not in serialized
        assert "SECRET_MODEL_OUTPUT_DO_NOT_LOG" not in serialized


def test_feature_flag_cache_and_invalidation(
    db_session_factory: sessionmaker[Session],
) -> None:
    """is_feature_enabled caches values for 30s until invalidated."""
    invalidate_runtime_caches()
    with db_session_factory() as db:
        db.add(FeatureFlag(key="chat", enabled=True, description="chat flag"))
        db.commit()
        assert is_feature_enabled(db, "chat") is True

        flag = db.get(FeatureFlag, "chat")
        assert flag is not None
        flag.enabled = False
        db.commit()

        # Still reads cached True before invalidation.
        assert is_feature_enabled(db, "chat") is True

        invalidate_runtime_caches()
        assert is_feature_enabled(db, "chat") is False


def test_maintenance_mode_returns_503_except_health_and_admin(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Maintenance mode blocks non-admin routes with 503 + Retry-After while exempting health."""
    invalidate_runtime_caches()
    with db_session_factory() as db:
        db.add(
            SiteSetting(
                key="maintenance_mode",
                value_json={
                    "enabled": True,
                    "message": "Down for upgrade",
                    "retry_after_seconds": 120,
                },
            )
        )
        db.commit()

    health = client.get("/api/v1/health")
    assert health.status_code == 200

    blocked = client.get("/api/v1/public/glossary")
    assert blocked.status_code == 503
    assert blocked.json()["error"]["code"] == "MAINTENANCE_MODE"
    assert blocked.json()["error"]["message"] == "Down for upgrade"
    assert blocked.headers.get("retry-after") == "120"

    # Admin prefix stays exempt from maintenance mode (returns 404 until R3 adds admin routes).
    admin_path = client.get("/api/v1/admin/health")
    assert admin_path.status_code != 503


def test_public_stats_thresholds_caching_and_public_routes(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Public stats return null below 50, real aggregates >= 50, and cache for 10 min."""
    now = datetime.now(UTC)
    with db_session_factory() as db:
        user = User(email="stats@example.com", password_hash="h", role="citizen", status="active")
        db.add(user)
        db.flush()
        db.add(
            ContentItem(
                kind="glossary",
                language="en",
                data_json={"id": "affidavit", "term": "Affidavit", "definition": "Sworn text"},
            )
        )
        db.add(
            ContentItem(
                kind="aid_contact",
                language="en",
                data_json={"id": "nalsa", "name": "NALSA Helpline", "phone": "15100"},
            )
        )
        db.add(
            Announcement(
                text_en="Scheduled update tonight",
                text_te="ఈ రాత్రి నవీకరణ",
                starts_at=now - timedelta(hours=1),
                ends_at=now + timedelta(hours=1),
            )
        )
        db.add(
            Announcement(
                text_en="Expired notice",
                text_te="గడువు ముగిసిన నోటీసు",
                starts_at=now - timedelta(days=5),
                ends_at=now - timedelta(days=2),
            )
        )
        # Seed 3 documents (< 50 threshold).
        for i in range(3):
            doc = Document(
                id=f"small-doc-{i}",
                user_id=user.id,
                title=f"Doc {i}",
                file_path=f"k/{i}.pdf",
                status="ready",
                created_at=now - timedelta(seconds=10),
            )
            db.add(doc)
        db.commit()

    small = client.get("/api/v1/public/stats")
    assert small.status_code == 200
    assert small.json()["documents_processed"] is None
    assert small.json()["questions_answered"] is None
    assert small.json()["clauses_flagged"] is None
    assert small.json()["median_processing_seconds"] is None

    # Public content & active announcement routes work without auth.
    assert client.get("/api/v1/public/glossary?lang=en").json()[0]["term"] == "Affidavit"
    assert client.get("/api/v1/public/legal-aid?lang=en").json()[0]["phone"] == "15100"
    ann_en = client.get("/api/v1/public/announcements/active?lang=en").json()
    assert len(ann_en) == 1
    assert ann_en[0]["text"] == "Scheduled update tonight"

    # Now add 50 more ready docs, 50 assistant messages, and 50 flagged clauses.
    with db_session_factory() as db:
        user_id = db.scalar(select(User.id).where(User.email == "stats@example.com"))
        assert user_id is not None
        chat = Chat(document_id="small-doc-0", user_id=user_id, created_at=now)
        db.add(chat)
        db.flush()
        for i in range(50):
            did = f"big-doc-{i}"
            created = now - timedelta(seconds=20)
            db.add(
                Document(
                    id=did,
                    user_id=user_id,
                    title=f"Big {i}",
                    file_path=f"b/{i}.pdf",
                    status="ready",
                    created_at=created,
                )
            )
            db.add(
                Job(
                    id=str(uuid4()),
                    document_id=did,
                    step="completed",
                    status="completed",
                    updated_at=now - timedelta(seconds=5),
                )
            )
            db.add(
                Clause(
                    document_id=did,
                    page_no=1,
                    clause_no="1",
                    text="Clause text",
                    risk_level="red",
                )
            )
            db.add(
                Message(
                    chat_id=chat.id,
                    role="assistant",
                    text="Answer",
                    language="en",
                    created_at=now,
                )
            )
        db.commit()

    # Cached response still returns None until cache is invalidated.
    still_cached = client.get("/api/v1/public/stats").json()
    assert still_cached["documents_processed"] is None

    from app.api.public import invalidate_public_stats_cache

    invalidate_public_stats_cache()
    fresh = client.get("/api/v1/public/stats").json()
    assert fresh["documents_processed"] == 53
    assert fresh["questions_answered"] == 50
    assert fresh["clauses_flagged"] == 50
    assert fresh["median_processing_seconds"] == pytest.approx(15.0, abs=1.0)


def test_failed_login_records_security_event(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Wrong password login writes a failed login event in security_events."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "sec@example.com", "password": "StrongPassword123"},
    )
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "sec@example.com", "password": "WrongPassword123"},
    )
    assert bad.status_code == 401

    with db_session_factory() as db:
        events = list(db.scalars(select(SecurityEvent)).all())
        assert any(ev.kind == "login_failed" for ev in events)


def test_migration_0005_creates_tables_seeds_flags_and_downgrades(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Alembic 0005 creates all R2 tables, seeds feature flags & settings, and downgrades."""
    db_url = f"sqlite:///{(tmp_path / 'mig0005.db').as_posix()}"
    backend_dir = Path(__file__).resolve().parent.parent
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    try:
        cfg = Config(str(backend_dir / "alembic.ini"))
        cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        command.upgrade(cfg, "0005_add_audit_logs_settings")

        engine = create_engine(db_url)
        tables = set(inspect(engine).get_table_names())
        assert {
            "audit_logs",
            "request_logs",
            "llm_usage",
            "feature_flags",
            "site_settings",
            "announcements",
            "security_events",
        }.issubset(tables)

        with engine.connect() as conn:
            flag_keys = {
                row[0] for row in conn.execute(text("SELECT key FROM feature_flags")).fetchall()
            }
            assert flag_keys == {
                "chat",
                "drafts",
                "compare",
                "timeline",
                "voice",
                "lawyer_module",
                "public_stats",
            }
            setting_keys = {
                row[0] for row in conn.execute(text("SELECT key FROM site_settings")).fetchall()
            }
            assert {"maintenance_mode", "log_retention_days"}.issubset(setting_keys)
        engine.dispose()

        command.downgrade(cfg, "0004_add_roles_and_lawyer")
        engine = create_engine(db_url)
        tables_after = set(inspect(engine).get_table_names())
        assert "audit_logs" not in tables_after
        assert "feature_flags" not in tables_after
        engine.dispose()
    finally:
        get_settings.cache_clear()
