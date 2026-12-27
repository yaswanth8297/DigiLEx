"""Role and permission matrix test generated from the live FastAPI OpenAPI schema (R12).

Fails if any route is added to or removed from the API without being explicitly
assigned an expected access tier in EXPECTED_ROUTE_PERMISSIONS, and verifies runtime
role boundaries and cross-user isolation.
"""

from datetime import UTC, date, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.security import create_admin_access_token, hash_password
from app.main import app
from app.models import Deadline, Document, LawyerProfile, User

# Every (METHOD, PATH) exposed in OpenAPI mapped to its required access tier:
#   public | signed_token | user | verified_lawyer | admin_pre_auth |
#   admin_pre_or_access | admin | admin_recent_password
EXPECTED_ROUTE_PERMISSIONS: dict[tuple[str, str], str] = {
    # Public & health
    ("GET", "/api/v1/health"): "public",
    ("GET", "/api/v1/public/announcements/active"): "public",
    ("GET", "/api/v1/public/glossary"): "public",
    ("GET", "/api/v1/public/legal-aid"): "public",
    ("GET", "/api/v1/public/stats"): "public",
    ("GET", "/api/v1/content/aid"): "public",
    ("GET", "/api/v1/content/checklists"): "public",
    ("GET", "/api/v1/content/glossary"): "public",
    ("GET", "/api/v1/content/rights"): "public",
    ("GET", "/api/v1/drafts/templates"): "public",
    ("GET", "/api/v1/files/{token}"): "signed_token",
    # Auth (public entrypoints)
    ("POST", "/api/v1/auth/register"): "public",
    ("POST", "/api/v1/auth/lawyer/register"): "public",
    ("POST", "/api/v1/auth/login"): "public",
    ("POST", "/api/v1/auth/refresh"): "public",
    ("POST", "/api/v1/auth/forgot-password"): "public",
    ("POST", "/api/v1/auth/reset-password"): "public",
    # Authenticated user (citizen or lawyer)
    ("GET", "/api/v1/me"): "user",
    ("PATCH", "/api/v1/me"): "user",
    ("DELETE", "/api/v1/me"): "user",
    ("POST", "/api/v1/documents"): "user",
    ("GET", "/api/v1/documents"): "user",
    ("GET", "/api/v1/documents/{document_id}"): "user",
    ("PATCH", "/api/v1/documents/{document_id}"): "user",
    ("DELETE", "/api/v1/documents/{document_id}"): "user",
    ("GET", "/api/v1/documents/{document_id}/analysis"): "user",
    ("GET", "/api/v1/documents/{document_id}/clauses"): "user",
    ("GET", "/api/v1/documents/{document_id}/chat"): "user",
    ("POST", "/api/v1/documents/{document_id}/chat"): "user",
    ("POST", "/api/v1/messages/{message_id}/feedback"): "user",
    ("GET", "/api/v1/deadlines"): "user",
    ("PATCH", "/api/v1/deadlines/{deadline_id}"): "user",
    ("DELETE", "/api/v1/deadlines/{deadline_id}"): "user",
    ("GET", "/api/v1/deadlines/{deadline_id}/ics"): "user",
    ("POST", "/api/v1/drafts"): "user",
    ("POST", "/api/v1/compare"): "user",
    ("GET", "/api/v1/cases/{case_id}/timeline"): "user",
    # Verified lawyer only
    ("GET", "/api/v1/lawyer/profile"): "verified_lawyer",
    ("PATCH", "/api/v1/lawyer/profile"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/dashboard"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/hearings/upcoming"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/search/law"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/drafts"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/documents/{document_id}/clauses"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}"): "verified_lawyer",
    ("PATCH", "/api/v1/lawyer/cases/{case_id}"): "verified_lawyer",
    ("DELETE", "/api/v1/lawyer/cases/{case_id}"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/documents"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/documents"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/documents/link"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/notes"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/notes"): "verified_lawyer",
    ("PATCH", "/api/v1/lawyer/cases/{case_id}/notes/{note_id}"): "verified_lawyer",
    ("DELETE", "/api/v1/lawyer/cases/{case_id}/notes/{note_id}"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/hearings"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/hearings"): "verified_lawyer",
    ("PATCH", "/api/v1/lawyer/cases/{case_id}/hearings/{hearing_id}"): "verified_lawyer",
    ("DELETE", "/api/v1/lawyer/cases/{case_id}/hearings/{hearing_id}"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/tasks"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/tasks"): "verified_lawyer",
    ("PATCH", "/api/v1/lawyer/cases/{case_id}/tasks/{task_id}"): "verified_lawyer",
    ("DELETE", "/api/v1/lawyer/cases/{case_id}/tasks/{task_id}"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/evidence"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/evidence"): "verified_lawyer",
    ("PATCH", "/api/v1/lawyer/cases/{case_id}/evidence/{evidence_id}"): "verified_lawyer",
    ("DELETE", "/api/v1/lawyer/cases/{case_id}/evidence/{evidence_id}"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/authorities"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/authorities"): "verified_lawyer",
    ("DELETE", "/api/v1/lawyer/cases/{case_id}/authorities/{authority_id}"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/timeline"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/chat"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/chat"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/brief"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/brief"): "verified_lawyer",
    ("PATCH", "/api/v1/lawyer/cases/{case_id}/brief"): "verified_lawyer",
    ("POST", "/api/v1/lawyer/cases/{case_id}/compare"): "verified_lawyer",
    ("GET", "/api/v1/lawyer/cases/{case_id}/export"): "verified_lawyer",
    # Admin authentication
    ("POST", "/api/v1/admin/auth/login"): "public",
    ("POST", "/api/v1/admin/auth/change-password"): "admin_pre_or_access",
    ("POST", "/api/v1/admin/auth/totp/setup"): "admin_pre_auth",
    ("POST", "/api/v1/admin/auth/totp/verify"): "admin_pre_auth",
    ("POST", "/api/v1/admin/auth/logout"): "admin",
    ("GET", "/api/v1/admin/auth/me"): "admin",
    # Admin portal read/write
    ("GET", "/api/v1/admin/metrics"): "admin",
    ("GET", "/api/v1/admin/users"): "admin",
    ("GET", "/api/v1/admin/users/{user_id}"): "admin",
    ("POST", "/api/v1/admin/users/{user_id}/suspend"): "admin",
    ("POST", "/api/v1/admin/users/{user_id}/reactivate"): "admin",
    ("PATCH", "/api/v1/admin/users/{user_id}/role"): "admin_recent_password",
    ("POST", "/api/v1/admin/users/{user_id}/force-password-reset"): "admin",
    ("DELETE", "/api/v1/admin/users/{user_id}"): "admin_recent_password",
    ("GET", "/api/v1/admin/lawyers/pending"): "admin",
    ("POST", "/api/v1/admin/lawyers/{user_id}/decision"): "admin",
    ("GET", "/api/v1/admin/audit-logs"): "admin",
    ("GET", "/api/v1/admin/logs/requests"): "admin",
    ("GET", "/api/v1/admin/logs/errors"): "admin",
    ("GET", "/api/v1/admin/logs/llm"): "admin",
    ("GET", "/api/v1/admin/security-events"): "admin",
    ("GET", "/api/v1/admin/content/laws"): "admin",
    ("POST", "/api/v1/admin/content/laws/ingest"): "admin",
    ("GET", "/api/v1/admin/content/{kind}"): "admin",
    ("POST", "/api/v1/admin/content/{kind}"): "admin",
    ("PATCH", "/api/v1/admin/content/{kind}/{item_id}"): "admin",
    ("DELETE", "/api/v1/admin/content/{kind}/{item_id}"): "admin",
    ("GET", "/api/v1/admin/ai/settings"): "admin",
    ("PATCH", "/api/v1/admin/ai/settings"): "admin_recent_password",
    ("POST", "/api/v1/admin/ai/test"): "admin",
    ("GET", "/api/v1/admin/flags"): "admin",
    ("PATCH", "/api/v1/admin/flags/{key}"): "admin",
    ("GET", "/api/v1/admin/settings"): "admin",
    ("PATCH", "/api/v1/admin/settings"): "admin_recent_password",
    ("GET", "/api/v1/admin/announcements"): "admin",
    ("POST", "/api/v1/admin/announcements"): "admin",
    ("DELETE", "/api/v1/admin/announcements/{announcement_id}"): "admin",
    ("GET", "/api/v1/admin/feedback"): "admin",
    ("POST", "/api/v1/admin/feedback/{message_id}/resolve"): "admin",
    ("GET", "/api/v1/admin/admins"): "admin",
    ("POST", "/api/v1/admin/admins"): "admin_recent_password",
    ("POST", "/api/v1/admin/admins/{user_id}/disable"): "admin_recent_password",
    ("POST", "/api/v1/admin/admins/{user_id}/reset-totp"): "admin_recent_password",
}


def test_openapi_routes_match_expected_permission_matrix() -> None:
    """Every OpenAPI route must appear in EXPECTED_ROUTE_PERMISSIONS (no drift)."""
    schema = app.openapi()
    actual_routes = {
        (method.upper(), path)
        for path, ops in schema["paths"].items()
        for method in ops
        if method.lower() in {"get", "post", "put", "patch", "delete"}
    }
    expected_routes = set(EXPECTED_ROUTE_PERMISSIONS.keys())

    missing_from_table = sorted(actual_routes - expected_routes)
    stale_in_table = sorted(expected_routes - actual_routes)
    assert not missing_from_table, f"Unclassified OpenAPI routes: {missing_from_table}"
    assert not stale_in_table, f"Stale routes in permission matrix: {stale_in_table}"


def _register_citizen(client: TestClient, email: str) -> tuple[str, dict[str, str]]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123"},
    )
    assert res.status_code == 201
    data = res.json()
    return str(data["user"]["id"]), {"Authorization": f"Bearer {data['access_token']}"}


def _register_lawyer(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    email: str,
    enrolment_no: str,
    *,
    verified: bool,
) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/lawyer/register",
        json={
            "email": email,
            "password": "StrongPassword123",
            "full_name": "Matrix Lawyer",
            "enrolment_no": enrolment_no,
            "state_bar_council": "Bar Council of Telangana",
            "practice_areas": ["Civil"],
            "courts": ["High Court"],
            "languages": ["en", "te"],
        },
    )
    assert res.status_code == 201
    if verified:
        user_id = res.json()["user"]["id"]
        with db_session_factory() as db:
            profile = db.get(LawyerProfile, user_id)
            assert profile is not None
            profile.verification_status = "verified"
            db.commit()
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _make_admin_headers(
    db_session_factory: sessionmaker[Session],
    test_settings: Settings,
    email: str,
) -> dict[str, str]:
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
    pwd_at = int((datetime.now(UTC) - timedelta(seconds=10)).timestamp())
    token = create_admin_access_token(admin_id, test_settings, pwd_at=pwd_at)
    return {"Authorization": f"Bearer {token}"}


def test_role_boundaries_and_admin_blocked_from_user_data(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    test_settings: Settings,
) -> None:
    """Enforce matrix boundaries across unauth, citizen, pending/verified lawyer, and admin."""
    _, cit_headers = _register_citizen(client, "matrix.cit@example.com")
    pending_headers = _register_lawyer(
        client, db_session_factory, "matrix.pend@example.com", "TS/101/2026", verified=False
    )
    verified_headers = _register_lawyer(
        client, db_session_factory, "matrix.ver@example.com", "TS/102/2026", verified=True
    )
    admin_headers = _make_admin_headers(db_session_factory, test_settings, "matrix.adm@example.com")

    # Public routes work without auth.
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/public/stats").status_code == 200

    # User routes reject unauth and admin tokens.
    for path in ("/api/v1/me", "/api/v1/documents", "/api/v1/deadlines"):
        assert client.get(path).status_code == 401, path
        assert client.get(path, headers=admin_headers).status_code == 401, path
        assert client.get(path, headers=cit_headers).status_code == 200, path
        assert client.get(path, headers=pending_headers).status_code == 200, path
        assert client.get(path, headers=verified_headers).status_code == 200, path

    # Verified-lawyer routes reject unauth (401), admin (401), citizen (403), pending (403).
    for path in ("/api/v1/lawyer/dashboard", "/api/v1/lawyer/cases", "/api/v1/lawyer/profile"):
        assert client.get(path).status_code == 401, path
        assert client.get(path, headers=admin_headers).status_code == 401, path
        assert client.get(path, headers=cit_headers).status_code == 403, path
        assert client.get(path, headers=pending_headers).status_code == 403, path
        assert client.get(path, headers=verified_headers).status_code == 200, path

    # Admin routes reject unauth (401), citizen (401), pending (401), verified lawyer (401).
    for path in ("/api/v1/admin/metrics", "/api/v1/admin/users", "/api/v1/admin/audit-logs"):
        assert client.get(path).status_code == 401, path
        assert client.get(path, headers=cit_headers).status_code == 401, path
        assert client.get(path, headers=pending_headers).status_code == 401, path
        assert client.get(path, headers=verified_headers).status_code == 401, path
        assert client.get(path, headers=admin_headers).status_code == 200, path


def test_citizen_vs_citizen_isolation_deadlines_compare_timeline(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Citizen B cannot read Citizen A's deadlines, compare docs, or timeline."""
    alice_id, alice_headers = _register_citizen(client, "iso.alice@example.com")
    _, bob_headers = _register_citizen(client, "iso.bob@example.com")

    with db_session_factory() as db:
        doc1 = Document(
            user_id=alice_id,
            title="Alice Rent 1",
            language="en",
            case_id="ALICE-CASE-1",
            file_path="users/a/doc1.pdf",
            status="ready",
        )
        doc2 = Document(
            user_id=alice_id,
            title="Alice Rent 2",
            language="en",
            case_id="ALICE-CASE-1",
            file_path="users/a/doc2.pdf",
            status="ready",
        )
        db.add_all([doc1, doc2])
        db.flush()
        dl = Deadline(
            document_id=doc1.id,
            title="Reply notice",
            due_date=date(2026, 12, 30),
            base_text="within 15 days",
            confirmed=False,
        )
        db.add(dl)
        db.commit()
        doc1_id, doc2_id, dl_id = doc1.id, doc2.id, dl.id

    assert client.patch(
        f"/api/v1/deadlines/{dl_id}", headers=bob_headers, json={"confirmed": True}
    ).status_code == 404
    assert client.get(f"/api/v1/deadlines/{dl_id}/ics", headers=bob_headers).status_code == 404
    assert client.post(
        "/api/v1/compare",
        headers=bob_headers,
        json={"document_a_id": doc1_id, "document_b_id": doc2_id},
    ).status_code == 404
    assert client.get(
        "/api/v1/cases/ALICE-CASE-1/timeline", headers=bob_headers
    ).status_code == 404
    assert client.get(
        f"/api/v1/documents/{doc1_id}/analysis", headers=bob_headers
    ).status_code == 404
    assert client.get(
        f"/api/v1/documents/{doc1_id}/clauses", headers=bob_headers
    ).status_code == 404
    # Alice can still access her own timeline & deadline.
    assert client.get(f"/api/v1/deadlines/{dl_id}/ics", headers=alice_headers).status_code == 200
