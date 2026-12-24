"""Tests for R5: lawyer cases, isolation (404), sub-resources, timeline, law search, 0007."""

from datetime import date, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.models import LawChunk, LawyerProfile
from app.services.embeddings import LocalHashEmbeddingProvider
from app.services.storage import LocalStorageService

PDF_BYTES = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def _register_lawyer(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    email: str,
    enrolment_no: str,
    *,
    verified: bool = True,
) -> tuple[str, dict[str, str]]:
    reg = client.post(
        "/api/v1/auth/lawyer/register",
        json={
            "email": email,
            "password": "StrongPassword123",
            "full_name": f"Adv {email.split('@')[0]}",
            "enrolment_no": enrolment_no,
            "state_bar_council": "Bar Council of Telangana",
            "practice_areas": ["Civil"],
            "courts": ["High Court"],
            "languages": ["en", "te"],
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    uid = str(data["user"]["id"])
    if verified:
        with db_session_factory() as db:
            profile = db.get(LawyerProfile, uid)
            assert profile is not None
            profile.verification_status = "verified"
            db.commit()
    return uid, {"Authorization": f"Bearer {data['access_token']}"}


def test_citizen_and_unverified_lawyer_blocked_from_lawyer_routes(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Citizens get 403 FORBIDDEN and pending lawyers get 403 LAWYER_NOT_VERIFIED."""
    cit = client.post(
        "/api/v1/auth/register",
        json={"email": "cit.r5@example.com", "password": "StrongPassword123"},
    ).json()
    cit_headers = {"Authorization": f"Bearer {cit['access_token']}"}
    _, pending_headers = _register_lawyer(
        client, db_session_factory, "pending.r5@example.com", "TS/101/2024", verified=False
    )

    assert client.get("/api/v1/lawyer/cases", headers=cit_headers).status_code == 403
    assert client.get("/api/v1/lawyer/dashboard", headers=cit_headers).status_code == 403
    pending_res = client.get("/api/v1/lawyer/cases", headers=pending_headers)
    assert pending_res.status_code == 403
    assert pending_res.json()["error"]["code"] == "LAWYER_NOT_VERIFIED"


def test_case_isolation_returns_404_between_lawyers(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Lawyer B gets 404 (not 403) when accessing Lawyer A's case or sub-resources."""
    _, headers_a = _register_lawyer(
        client, db_session_factory, "law.a@example.com", "TS/201/2024"
    )
    _, headers_b = _register_lawyer(
        client, db_session_factory, "law.b@example.com", "TS/202/2024"
    )
    created = client.post(
        "/api/v1/lawyer/cases",
        headers=headers_a,
        json={"title": "Rao v. Sharma", "case_number": "OS 100/2025"},
    )
    assert created.status_code == 201
    case_id = created.json()["id"]

    assert client.get(f"/api/v1/lawyer/cases/{case_id}", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/lawyer/cases/{case_id}",
            headers=headers_b,
            json={"title": "Hijacked"},
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/lawyer/cases/{case_id}?confirm=true", headers=headers_b).status_code
        == 404
    )
    assert (
        client.get(f"/api/v1/lawyer/cases/{case_id}/notes", headers=headers_b).status_code == 404
    )
    assert (
        client.get(f"/api/v1/lawyer/cases/{case_id}/timeline", headers=headers_b).status_code == 404
    )


def test_cases_pagination_filters_subresources_timeline_law_search_and_delete(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    storage_service: LocalStorageService,
) -> None:
    """Full R5 flow: search/filter/paginate, sub-resources, reminders, timeline, and delete."""
    _, headers = _register_lawyer(
        client, db_session_factory, "law.full@example.com", "TS/301/2024"
    )

    # Seed one law chunk for search and authority linking.
    embedder = LocalHashEmbeddingProvider()
    with db_session_factory() as db:
        vec = embedder.embed_texts(["Transfer of Property Act Section 106 notice lease"])[0]
        chunk = LawChunk(
            law_name="Transfer of Property Act",
            section="Section 106",
            text="A lease of immovable property may be terminated with 15 days notice.",
            source_url="https://indiacode.nic.in/tpa-106",
            embedding=vec,
        )
        db.add(chunk)
        db.commit()
        db.refresh(chunk)
        chunk_id = chunk.id

    c1 = client.post(
        "/api/v1/lawyer/cases",
        headers=headers,
        json={
            "title": "Tenant Eviction Dispute",
            "case_number": "RC 42/2026",
            "court": "City Civil Court",
            "stage": "trial",
            "client_name": "Lakshmi Devi",
            "status": "open",
            "tags": ["rent", "urgent"],
        },
    ).json()
    client.post(
        "/api/v1/lawyer/cases",
        headers=headers,
        json={"title": "Closed Property Matter", "status": "closed", "tags": ["property"]},
    )
    case_id = c1["id"]

    # Search, filter, and pagination.
    listed = client.get(
        "/api/v1/lawyer/cases?q=lakshmi&status=open&tag=urgent&page=1&page_size=1",
        headers=headers,
    ).json()
    assert listed["total"] == 1
    assert listed["items"][0]["id"] == case_id

    # Upload document into case & confirm linked.
    up = client.post(
        f"/api/v1/lawyer/cases/{case_id}/documents",
        headers=headers,
        data={"doc_type": "legal_notice"},
        files={"file": ("notice.pdf", PDF_BYTES, "application/pdf")},
    )
    assert up.status_code == 202
    doc_id = up.json()["document_id"]
    assert len(client.get(f"/api/v1/lawyer/cases/{case_id}/documents", headers=headers).json()) == 1

    # Notes, hearings (with reminder_times), tasks, evidence, authorities.
    note = client.post(
        f"/api/v1/lawyer/cases/{case_id}/notes",
        headers=headers,
        json={"body": "Check receipt date of the notice"},
    )
    assert note.status_code == 201

    h_date = date.today() + timedelta(days=3)
    hearing = client.post(
        f"/api/v1/lawyer/cases/{case_id}/hearings",
        headers=headers,
        json={
            "hearing_date": h_date.isoformat(),
            "stage": "Arguments",
            "reminder_offsets_days": [7, 1, 0],
        },
    )
    assert hearing.status_code == 201
    assert len(hearing.json()["reminder_times"]) == 3

    overdue_date = date.today() - timedelta(days=2)
    task = client.post(
        f"/api/v1/lawyer/cases/{case_id}/tasks",
        headers=headers,
        json={"title": "File affidavit", "due_date": overdue_date.isoformat(), "priority": "high"},
    )
    assert task.status_code == 201

    ev = client.post(
        f"/api/v1/lawyer/cases/{case_id}/evidence",
        headers=headers,
        json={"kind": "exhibit", "title": "Original lease deed", "status": "ready"},
    )
    assert ev.status_code == 201

    auth = client.post(
        f"/api/v1/lawyer/cases/{case_id}/authorities",
        headers=headers,
        json={"law_chunk_id": chunk_id, "note": "Key notice section"},
    )
    assert auth.status_code == 201

    # Dashboard & upcoming hearings & law search & timeline.
    dash = client.get("/api/v1/lawyer/dashboard", headers=headers).json()
    assert dash["open_cases"] == 1
    assert dash["hearings_this_week"] == 1
    assert dash["overdue_tasks"] == 1

    upcoming = client.get("/api/v1/lawyer/hearings/upcoming?days=30", headers=headers).json()
    assert len(upcoming) == 1
    assert upcoming[0]["case_title"] == "Tenant Eviction Dispute"

    law_hits = client.get(
        "/api/v1/lawyer/search/law?q=lease+notice&section=106",
        headers=headers,
    ).json()
    assert len(law_hits) == 1
    assert law_hits[0]["law_name"] == "Transfer of Property Act"

    tl = client.get(f"/api/v1/lawyer/cases/{case_id}/timeline", headers=headers).json()
    event_types = {e["event_type"] for e in tl["events"]}
    assert {"filing", "hearing", "note"}.issubset(event_types)

    # Delete requires confirm=true.
    assert client.delete(f"/api/v1/lawyer/cases/{case_id}", headers=headers).status_code == 400

    # Default delete keeps the document intact.
    assert (
        client.delete(f"/api/v1/lawyer/cases/{case_id}?confirm=true", headers=headers).status_code
        == 204
    )
    assert client.get(f"/api/v1/documents/{doc_id}", headers=headers).status_code == 200

    # Create a second case, link the doc, then delete WITH delete_documents=true.
    c2 = client.post("/api/v1/lawyer/cases", headers=headers, json={"title": "Temp"}).json()
    link = client.post(
        f"/api/v1/lawyer/cases/{c2['id']}/documents/link",
        headers=headers,
        json={"document_id": doc_id},
    )
    assert link.status_code == 200
    assert (
        client.delete(
            f"/api/v1/lawyer/cases/{c2['id']}?confirm=true&delete_documents=true",
            headers=headers,
        ).status_code
        == 204
    )
    assert client.get(f"/api/v1/documents/{doc_id}", headers=headers).status_code == 404
    assert list(storage_service.base_dir.rglob("*.pdf")) == []


def test_migration_0007_backfills_lawyer_cases_from_document_case_id(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Data migration creates one case per distinct non-empty lawyer documents.case_id."""
    db_url = f"sqlite:///{(tmp_path / 'mig0007.db').as_posix()}"
    backend_dir = Path(__file__).resolve().parent.parent
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    try:
        cfg = Config(str(backend_dir / "alembic.ini"))
        cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        command.upgrade(cfg, "0006_add_admin_auth_tables")

        engine = create_engine(db_url)
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO users (id, email, password_hash, role, status, "
                    "failed_login_count, must_change_password, totp_enabled, language, "
                    "text_size, created_at) VALUES "
                    "('u-law', 'l@example.com', 'h', 'lawyer', 'active', 0, 0, 0, 'en', "
                    "'normal', '2026-01-01'), "
                    "('u-cit', 'c@example.com', 'h', 'citizen', 'active', 0, 0, 0, 'en', "
                    "'normal', '2026-01-01')"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO documents (id, user_id, title, language, case_id, file_path, "
                    "status, created_at) VALUES "
                    "('d1', 'u-law', 'Doc 1', 'en', 'Case Alpha', 'p/1', 'ready', '2026-01-01'), "
                    "('d2', 'u-law', 'Doc 2', 'en', 'Case Alpha', 'p/2', 'ready', '2026-01-02'), "
                    "('d3', 'u-law', 'Doc 3', 'en', 'Case Beta', 'p/3', 'ready', '2026-01-03'), "
                    "('d4', 'u-cit', 'Cit Doc', 'en', 'Cit Case', 'p/4', 'ready', '2026-01-04')"
                )
            )
        engine.dispose()

        command.upgrade(cfg, "0007_add_cases_workspace")
        engine = create_engine(db_url)
        with engine.connect() as conn:
            cases = conn.execute(text("SELECT id, owner_id, title FROM cases")).fetchall()
            assert len(cases) == 2
            assert {c[2] for c in cases} == {"Case Alpha", "Case Beta"}
            assert all(c[1] == "u-law" for c in cases)

            d1_ref = conn.execute(text("SELECT case_ref FROM documents WHERE id='d1'")).scalar()
            d2_ref = conn.execute(text("SELECT case_ref FROM documents WHERE id='d2'")).scalar()
            d4_ref = conn.execute(text("SELECT case_ref FROM documents WHERE id='d4'")).scalar()
            assert d1_ref is not None and d1_ref == d2_ref
            assert d4_ref is None
        engine.dispose()

        command.downgrade(cfg, "0006_add_admin_auth_tables")
        engine = create_engine(db_url)
        assert "cases" not in inspect(engine).get_table_names()
        engine.dispose()
    finally:
        get_settings.cache_clear()
