"""Tests for curated content seeding and public content endpoints (FR17, FR18, FR21, FR23)."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts.seed_content import seed_content, seed_content_if_empty  # noqa: E402


def test_seed_content_is_idempotent_and_marks_review_required(
    db_session_factory: sessionmaker[Session],
) -> None:
    """Seeding twice produces identical counts with 50 glossary terms in both EN and TE."""
    with db_session_factory() as db:
        first = seed_content(db)
        second = seed_content(db)

    assert first == second
    assert first["glossary"] == 100  # 50 English + 50 Telugu
    assert first["rights_card"] == 8  # 4 cards x 2 languages
    assert first["checklist"] == 12  # 6 doc types x 2 languages
    assert first["aid_contact"] >= 16  # 8+ contacts x 2 languages


def test_public_content_endpoints_search_and_filter(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """All 4 public content endpoints return EN/TE data marked needs_human_review."""
    with db_session_factory() as db:
        seed_content(db)

    glossary_en = client.get("/api/v1/content/glossary?lang=en")
    glossary_te = client.get("/api/v1/content/glossary?lang=te")
    assert glossary_en.status_code == 200
    assert glossary_te.status_code == 200
    assert len(glossary_en.json()) == 50
    assert len(glossary_te.json()) == 50
    assert all(item["needs_human_review"] is True for item in glossary_en.json())
    assert all(item["needs_human_review"] is True for item in glossary_te.json())

    glossary_search = client.get("/api/v1/content/glossary?lang=en&q=eviction")
    assert any("Eviction" in item["term"] for item in glossary_search.json())

    rights_en = client.get("/api/v1/content/rights?lang=en&topic=tenant")
    assert rights_en.status_code == 200
    assert len(rights_en.json()) == 1
    assert rights_en.json()[0]["needs_human_review"] is True

    checklists_en = client.get("/api/v1/content/checklists?lang=en")
    assert checklists_en.status_code == 200
    assert len(checklists_en.json()) == 6
    fir_checklist = client.get("/api/v1/content/checklists?lang=en&doc_type=fir").json()
    assert len(fir_checklist) == 1
    assert fir_checklist[0]["urgent"] is True
    assert "lawyer" in fir_checklist[0]["lawyer_warning"].lower()

    aid_15100 = client.get("/api/v1/content/aid?lang=en&q=15100").json()
    assert any("NALSA" in item["name"] for item in aid_15100)
    assert any("DLSA" in item["name"] for item in aid_15100)
    assert all(item["needs_human_review"] is True for item in aid_15100)


def test_seed_content_if_empty_preserves_existing_rows(
    db_session_factory: sessionmaker[Session],
) -> None:
    """Auto-seeding populates an empty DB once and never overwrites existing admin edits."""
    from sqlalchemy import select

    from app.models import ContentItem

    with db_session_factory() as db:
        seeded = seed_content_if_empty(db)
        assert seeded is not None
        assert seeded["glossary"] == 100

        row = db.scalar(select(ContentItem).where(ContentItem.kind == "glossary").limit(1))
        assert row is not None
        edited = dict(row.data_json or {})
        edited["term"] = "Admin Edited Term"
        row.data_json = edited
        db.commit()
        edited_id = row.id

        skipped = seed_content_if_empty(db)
        assert skipped is None
        reloaded = db.get(ContentItem, edited_id)
        assert reloaded is not None
        assert reloaded.data_json["term"] == "Admin Edited Term"
