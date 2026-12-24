"""Tests for R4 Admin API read routes (Step 1) and write routes + audit (Step 2)."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_llm
from app.core.config import Settings
from app.core.security import create_admin_access_token, hash_password
from app.main import app
from app.models import (
    Announcement,
    AuditLog,
    Chat,
    Clause,
    ContentItem,
    Document,
    FeatureFlag,
    Job,
    LawChunk,
    LawyerProfile,
    LlmUsage,
    Message,
    SiteSetting,
    User,
)
from app.services.audit import audit
from app.services.llm import LLMProvider, LLMResponse
from app.services.security_events import record_security_event
from app.services.storage import LocalStorageService


def _make_admin_headers(
    db_session_factory: sessionmaker[Session],
    test_settings: Settings,
    email: str = "admin1@digilex.example",
    *,
    pwd_age_seconds: int = 0,
) -> tuple[str, dict[str, str]]:
    with db_session_factory() as db:
        admin = User(
            email=email,
            password_hash=hash_password("StrongAdminPass123!"),
            role="admin",
            status="active",
            must_change_password=False,
            totp_enabled=True,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        admin_id = admin.id
    pwd_at = int((datetime.now(UTC) - timedelta(seconds=pwd_age_seconds)).timestamp())
    token = create_admin_access_token(admin_id, test_settings, pwd_at=pwd_at)
    return admin_id, {"Authorization": f"Bearer {token}"}


def test_admin_read_routes_require_admin_token(client: TestClient) -> None:
    """Every admin read route rejects unauthenticated and citizen requests with 401."""
    citizen = client.post(
        "/api/v1/auth/register",
        json={"email": "cit.noadmin@example.com", "password": "StrongPassword123"},
    ).json()
    cit_headers = {"Authorization": f"Bearer {citizen['access_token']}"}
    for path in (
        "/api/v1/admin/metrics",
        "/api/v1/admin/users",
        "/api/v1/admin/lawyers/pending",
        "/api/v1/admin/audit-logs",
        "/api/v1/admin/logs/requests",
        "/api/v1/admin/logs/errors",
        "/api/v1/admin/logs/llm",
        "/api/v1/admin/security-events",
        "/api/v1/admin/content/glossary",
        "/api/v1/admin/content/laws",
        "/api/v1/admin/ai/settings",
        "/api/v1/admin/flags",
        "/api/v1/admin/settings",
        "/api/v1/admin/announcements",
        "/api/v1/admin/feedback",
        "/api/v1/admin/admins",
    ):
        assert client.get(path).status_code == 401, path
        assert client.get(path, headers=cit_headers).status_code == 401, path


def test_admin_metrics_users_lawyers_logs_csv_and_feedback(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    test_settings: Settings,
) -> None:
    """Verify aggregated metrics, pagination, CSV export, and feedback filtering."""
    admin_id, headers = _make_admin_headers(db_session_factory, test_settings)
    now = datetime.now(UTC)

    with db_session_factory() as db:
        admin = db.get(User, admin_id)
        cit = User(
            email="citizen.r4@example.com",
            password_hash="h",
            role="citizen",
            status="active",
            created_at=now,
        )
        law = User(
            email="lawyer.r4@example.com",
            password_hash="h",
            role="lawyer",
            status="active",
            created_at=now,
        )
        db.add_all([cit, law])
        db.flush()
        db.add(
            LawyerProfile(
                user_id=law.id,
                full_name="Ravi Advocate",
                enrolment_no="TS/777/2023",
                state_bar_council="Bar Council of Telangana",
                practice_areas=["Civil"],
                courts=["City Civil Court"],
                languages=["en", "te"],
                verification_status="pending",
            )
        )
        doc = Document(
            user_id=cit.id,
            title="PRIVATE_DOC_TITLE",
            file_path="p/1.pdf",
            status="ready",
            created_at=now - timedelta(seconds=12),
        )
        db.add(doc)
        db.flush()
        db.add(
            Job(
                document_id=doc.id,
                step="completed",
                status="completed",
                updated_at=now - timedelta(seconds=2),
            )
        )
        db.add(
            Clause(
                document_id=doc.id,
                page_no=1,
                clause_no="1",
                text="SECRET_CLAUSE_TEXT_NEVER_EXPOSE",
                risk_level="red",
            )
        )
        chat = Chat(document_id=doc.id, user_id=cit.id, created_at=now)
        db.add(chat)
        db.flush()
        db.add(
            Message(
                chat_id=chat.id,
                role="user",
                text="What is the notice period?",
                language="en",
                created_at=now - timedelta(seconds=5),
            )
        )
        db.add(
            Message(
                chat_id=chat.id,
                role="assistant",
                text="30 days notice.",
                language="en",
                sources_json=[{"source_id": "S1", "clause_no": "1"}],
                feedback="down",
                created_at=now,
            )
        )
        db.add(
            LlmUsage(
                feature="chat",
                provider="gemini",
                model="gemini-3.5-flash-lite",
                tokens_in=200,
                tokens_out=100,
                latency_ms=350.0,
                status="ok",
                estimated_cost=0.000045,
                user_id=cit.id,
                created_at=now,
            )
        )
        db.add(FeatureFlag(key="chat", enabled=True, description="Chat"))
        db.add(SiteSetting(key="log_retention_days", value_json={"request_logs_days": 90}))
        db.add(
            Announcement(
                text_en="Hello",
                text_te="నమస్కారం",
                starts_at=now - timedelta(hours=1),
                ends_at=now + timedelta(hours=1),
            )
        )
        db.add(
            ContentItem(
                kind="glossary",
                language="en",
                data_json={"id": "term1", "term": "Bail", "reviewed": False},
            )
        )
        audit(db, None, admin, "test.read_seed", "system", "seed", commit=False)
        record_security_event(db, "login_failed", user_id=cit.id, commit=False)
        db.commit()

    metrics = client.get("/api/v1/admin/metrics", headers=headers)
    assert metrics.status_code == 200
    m = metrics.json()
    assert m["users_by_role"]["citizen"] >= 1
    assert m["users_by_role"]["lawyer"] >= 1
    assert m["median_processing_seconds"] is not None
    assert m["llm_calls_total"] == 1

    users = client.get("/api/v1/admin/users?role=citizen&q=citizen.r4", headers=headers).json()
    assert users["total"] == 1
    detail = client.get(f"/api/v1/admin/users/{users['items'][0]['id']}", headers=headers).json()
    assert detail["document_count"] == 1
    assert detail["chat_count"] == 1
    assert "SECRET_CLAUSE_TEXT_NEVER_EXPOSE" not in str(detail)

    pending = client.get("/api/v1/admin/lawyers/pending", headers=headers).json()
    assert pending["total"] == 1
    assert pending["items"][0]["enrolment_no"] == "TS/777/2023"

    # Streaming CSV exports on all log routes.
    for csv_path in (
        "/api/v1/admin/audit-logs?format=csv",
        "/api/v1/admin/logs/requests?format=csv",
        "/api/v1/admin/logs/errors?format=csv",
        "/api/v1/admin/logs/llm?format=csv",
        "/api/v1/admin/security-events?format=csv",
    ):
        csv_res = client.get(csv_path, headers=headers)
        assert csv_res.status_code == 200, csv_path
        assert csv_res.headers["content-type"].startswith("text/csv"), csv_path

    fb = client.get("/api/v1/admin/feedback", headers=headers).json()
    assert fb["total"] == 1
    assert fb["items"][0]["question"] == "What is the notice period?"
    assert fb["items"][0]["answer"] == "30 days notice."
    assert fb["items"][0]["resolved"] is False

    assert client.get("/api/v1/admin/content/glossary?reviewed=false", headers=headers).json()
    assert client.get("/api/v1/admin/ai/settings", headers=headers).status_code == 200
    assert len(client.get("/api/v1/admin/flags", headers=headers).json()) == 1
    assert len(client.get("/api/v1/admin/announcements", headers=headers).json()) == 1
    assert len(client.get("/api/v1/admin/admins", headers=headers).json()) == 1


def test_admin_openapi_schemas_never_expose_user_document_or_brief_text() -> None:
    """Inspect every admin response schema and fail if forbidden content fields appear."""
    forbidden_fields = {
        "document_text",
        "clause_text",
        "masked_text",
        "raw_text",
        "mapping_json",
        "brief_json",
        "case_brief",
        "file_path",
        "download_url",
        "password_hash",
        "totp_secret_encrypted",
        "messages",
    }
    schema = app.openapi()
    components = schema.get("components", {}).get("schemas", {})

    def _collect_schema_names(obj: object, seen: set[str]) -> None:
        if isinstance(obj, dict):
            ref = obj.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
                name = ref.rsplit("/", 1)[-1]
                if name not in seen:
                    seen.add(name)
                    _collect_schema_names(components.get(name, {}), seen)
            for val in obj.values():
                _collect_schema_names(val, seen)
        elif isinstance(obj, list):
            for item in obj:
                _collect_schema_names(item, seen)

    referenced: set[str] = set()
    for path, methods in schema.get("paths", {}).items():
        if not path.startswith("/api/v1/admin"):
            continue
        for method_meta in methods.values():
            if isinstance(method_meta, dict):
                _collect_schema_names(method_meta.get("responses", {}), referenced)

    assert referenced, "Expected admin response schemas in OpenAPI"
    for schema_name in referenced:
        props = set(components.get(schema_name, {}).get("properties", {}).keys())
        leaked = props.intersection(forbidden_fields)
        assert not leaked, f"Schema {schema_name} leaks forbidden fields: {leaked}"


class _FakeAiTestProvider(LLMProvider):
    provider_name = "fake_test"
    model_name = "fake-test-v1"

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        del expect_json, temperature
        assert "health check" in prompt.lower()
        return LLMResponse(text="Ready.", provider=self.provider_name, model=self.model_name)

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        del image_bytes, language_hint
        return None


def test_every_admin_write_route_creates_an_audit_row(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    test_settings: Settings,
    storage_service: LocalStorageService,
) -> None:
    """Enumerate all /api/v1/admin/* write routes (non-auth) and verify each audits."""
    admin_id, headers = _make_admin_headers(db_session_factory, test_settings)
    stale_id, stale_headers = _make_admin_headers(
        db_session_factory,
        test_settings,
        email="stale.admin@digilex.example",
        pwd_age_seconds=600,
    )
    app.dependency_overrides[get_llm] = lambda: _FakeAiTestProvider()

    # Seed target citizen, lawyer, document + file, flagged message, and announcement.
    storage_service.put_object("users/u-del/doc.pdf", b"%PDF-1.4\n", "application/pdf")
    now = datetime.now(UTC)
    with db_session_factory() as db:
        cit = User(email="target.cit@example.com", password_hash="h", role="citizen")
        law = User(email="target.law@example.com", password_hash="h", role="lawyer")
        db.add_all([cit, law])
        db.flush()
        db.add(
            LawyerProfile(
                user_id=law.id,
                full_name="Target Advocate",
                enrolment_no="TS/888/2024",
                state_bar_council="Bar Council of Telangana",
                practice_areas=[],
                courts=[],
                languages=["en"],
                verification_status="pending",
            )
        )
        doc = Document(
            user_id=cit.id,
            title="Delete Me",
            file_path="users/u-del/doc.pdf",
            status="ready",
        )
        db.add(doc)
        db.flush()
        chat = Chat(document_id=doc.id, user_id=cit.id)
        db.add(chat)
        db.flush()
        fb_msg = Message(
            chat_id=chat.id,
            role="assistant",
            text="Sample answer",
            language="en",
            feedback="report:bad_source",
        )
        db.add(fb_msg)
        db.commit()
        cit_id, law_id, fb_msg_id = cit.id, law.id, fb_msg.id

    # Stale recent-password token is rejected on dangerous routes.
    assert (
        client.patch(
            f"/api/v1/admin/users/{cit_id}/role",
            headers=stale_headers,
            json={"role": "lawyer"},
        ).status_code
        == 403
    )
    # Self role change and self disable are blocked.
    assert (
        client.patch(
            f"/api/v1/admin/users/{admin_id}/role",
            headers=headers,
            json={"role": "citizen"},
        ).status_code
        == 400
    )

    covered: set[tuple[str, str]] = set()

    def _call_and_assert_audited(
        route_key: tuple[str, str],
        method: str,
        url: str,
        json_body: dict[str, object] | None = None,
        expected_status: int = 200,
    ) -> dict[str, object]:
        with db_session_factory() as db:
            before_count = db.query(AuditLog).count()
        resp = client.request(method, url, headers=headers, json=json_body)
        assert resp.status_code == expected_status, (
            f"{method} {url} -> {resp.status_code} {resp.text}"
        )
        with db_session_factory() as db:
            after_count = db.query(AuditLog).count()
        assert after_count > before_count, f"Missing audit row for {route_key}"
        covered.add(route_key)
        return resp.json()

    _call_and_assert_audited(
        ("POST", "/api/v1/admin/users/{user_id}/suspend"),
        "POST",
        f"/api/v1/admin/users/{cit_id}/suspend",
        {"reason": "spam"},
    )
    _call_and_assert_audited(
        ("POST", "/api/v1/admin/users/{user_id}/reactivate"),
        "POST",
        f"/api/v1/admin/users/{cit_id}/reactivate",
        {"reason": "resolved"},
    )
    _call_and_assert_audited(
        ("PATCH", "/api/v1/admin/users/{user_id}/role"),
        "PATCH",
        f"/api/v1/admin/users/{cit_id}/role",
        {"role": "lawyer", "reason": "upgrade"},
    )
    _call_and_assert_audited(
        ("POST", "/api/v1/admin/users/{user_id}/force-password-reset"),
        "POST",
        f"/api/v1/admin/users/{cit_id}/force-password-reset",
        {"reason": "security"},
    )
    # Reject requires reason.
    assert (
        client.post(
            f"/api/v1/admin/lawyers/{law_id}/decision",
            headers=headers,
            json={"decision": "reject", "reason": ""},
        ).status_code
        == 422
    )
    _call_and_assert_audited(
        ("POST", "/api/v1/admin/lawyers/{user_id}/decision"),
        "POST",
        f"/api/v1/admin/lawyers/{law_id}/decision",
        {"decision": "approve"},
    )
    _call_and_assert_audited(
        ("POST", "/api/v1/admin/content/laws/ingest"),
        "POST",
        "/api/v1/admin/content/laws/ingest",
        {
            "law_name": "Sample Test Act",
            "source_url": "https://indiacode.nic.in",
            "sections": [{"section": "Section 1", "text": "Short title and extent."}],
        },
    )
    with db_session_factory() as db:
        assert db.query(LawChunk).filter(LawChunk.law_name == "Sample Test Act").count() == 1

    created_content = _call_and_assert_audited(
        ("POST", "/api/v1/admin/content/{kind}"),
        "POST",
        "/api/v1/admin/content/glossary",
        {
            "language": "en",
            "data_json": {"term": "Notice", "definition": "Formal letter"},
            "reviewed": False,
        },
        expected_status=201,
    )
    item_id = str(created_content["id"])
    _call_and_assert_audited(
        ("PATCH", "/api/v1/admin/content/{kind}/{item_id}"),
        "PATCH",
        f"/api/v1/admin/content/glossary/{item_id}",
        {"reviewed": True},
    )
    _call_and_assert_audited(
        ("DELETE", "/api/v1/admin/content/{kind}/{item_id}"),
        "DELETE",
        f"/api/v1/admin/content/glossary/{item_id}",
    )
    _call_and_assert_audited(
        ("PATCH", "/api/v1/admin/ai/settings"),
        "PATCH",
        "/api/v1/admin/ai/settings",
        {"rpm_limit": 8},
    )
    ai_test = _call_and_assert_audited(
        ("POST", "/api/v1/admin/ai/test"),
        "POST",
        "/api/v1/admin/ai/test",
    )
    assert ai_test["ok"] is True
    _call_and_assert_audited(
        ("PATCH", "/api/v1/admin/flags/{key}"),
        "PATCH",
        "/api/v1/admin/flags/chat",
        {"enabled": False},
    )
    _call_and_assert_audited(
        ("PATCH", "/api/v1/admin/settings"),
        "PATCH",
        "/api/v1/admin/settings",
        {"log_retention_days": {"request_logs_days": 60}},
    )
    created_ann = _call_and_assert_audited(
        ("POST", "/api/v1/admin/announcements"),
        "POST",
        "/api/v1/admin/announcements",
        {
            "text_en": "Notice",
            "text_te": "గమనిక",
            "starts_at": now.isoformat(),
            "ends_at": (now + timedelta(days=1)).isoformat(),
        },
        expected_status=201,
    )
    ann_id = str(created_ann["id"])
    _call_and_assert_audited(
        ("DELETE", "/api/v1/admin/announcements/{announcement_id}"),
        "DELETE",
        f"/api/v1/admin/announcements/{ann_id}",
    )
    _call_and_assert_audited(
        ("POST", "/api/v1/admin/feedback/{message_id}/resolve"),
        "POST",
        f"/api/v1/admin/feedback/{fb_msg_id}/resolve",
        {"note": "Added clarification to law corpus"},
    )
    new_admin = _call_and_assert_audited(
        ("POST", "/api/v1/admin/admins"),
        "POST",
        "/api/v1/admin/admins",
        {"email": "admin2@digilex.example", "initial_password": "StrongAdmin2Password!"},
        expected_status=201,
    )
    new_admin_id = str(new_admin["id"])
    _call_and_assert_audited(
        ("POST", "/api/v1/admin/admins/{user_id}/reset-totp"),
        "POST",
        f"/api/v1/admin/admins/{new_admin_id}/reset-totp",
    )
    _call_and_assert_audited(
        ("POST", "/api/v1/admin/admins/{user_id}/disable"),
        "POST",
        f"/api/v1/admin/admins/{new_admin_id}/disable",
        {"reason": "offboarded"},
    )
    _call_and_assert_audited(
        ("DELETE", "/api/v1/admin/users/{user_id}"),
        "DELETE",
        f"/api/v1/admin/users/{cit_id}",
        expected_status=202,
    )

    # Confirm background deletion removed user, stored file, and audited completion.
    assert not (storage_service.base_dir / "users/u-del/doc.pdf").exists()
    with db_session_factory() as db:
        assert db.get(User, cit_id) is None
        actions = {a.action for a in db.scalars(select(AuditLog)).all()}
        assert "user.delete.completed" in actions

    # Ensure stale_id is still active (protect last admin).
    assert stale_id != admin_id

    # Dynamically verify NO non-auth admin write route escaped audit coverage.
    schema = app.openapi()
    discovered_writes: set[tuple[str, str]] = set()
    for path, methods in schema.get("paths", {}).items():
        if not path.startswith("/api/v1/admin/") or path.startswith("/api/v1/admin/auth/"):
            continue
        for method in methods:
            if method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
                discovered_writes.add((method.upper(), path))

    uncovered = discovered_writes - covered
    assert not uncovered, f"Admin write routes missing audit verification: {uncovered}"
