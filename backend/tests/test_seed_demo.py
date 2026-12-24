"""Tests for scripts/seed_demo.py environment gating, idempotency, and no-admin rule (R13)."""

import sys
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models import Case, CaseTask, Document, Hearing, LawyerProfile, User

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts.seed_demo import (  # noqa: E402
    DEMO_CITIZEN_EMAIL,
    DEMO_LAWYER_EMAIL,
    _require_demo_env,
    seed_demo_data,
)


def test_seed_demo_refuses_without_env_flag_or_password(monkeypatch: pytest.MonkeyPatch) -> None:
    """seed_demo.py refuses to run unless DEMO_SEED=true and DEMO_PASSWORD is long enough."""
    monkeypatch.delenv("DEMO_SEED", raising=False)
    monkeypatch.setenv("DEMO_PASSWORD", "StrongDemo123!")
    with pytest.raises(SystemExit):
        _require_demo_env()

    monkeypatch.setenv("DEMO_SEED", "true")
    monkeypatch.setenv("DEMO_PASSWORD", "short")
    with pytest.raises(SystemExit):
        _require_demo_env()

    monkeypatch.setenv("DEMO_PASSWORD", "StrongDemo123!")
    assert _require_demo_env() == "StrongDemo123!"


def test_seed_demo_is_idempotent_and_never_creates_admin(
    db_session_factory: sessionmaker[Session],
) -> None:
    """Creates 1 citizen, 1 verified lawyer, 1 case, EN+TE sample docs, hearings, and tasks."""
    with db_session_factory() as db:
        first = seed_demo_data(db, demo_password="StrongDemoPassword123!")
        second = seed_demo_data(db, demo_password="StrongDemoPassword123!")

        admins = list(db.scalars(select(User).where(User.role == "admin")).all())
        citizen = db.scalar(select(User).where(User.email == DEMO_CITIZEN_EMAIL))
        lawyer = db.scalar(select(User).where(User.email == DEMO_LAWYER_EMAIL))
        assert admins == []
        assert citizen is not None and citizen.role == "citizen"
        assert lawyer is not None and lawyer.role == "lawyer"

        profile = db.get(LawyerProfile, lawyer.id)
        assert profile is not None and profile.verification_status == "verified"

        cases = list(db.scalars(select(Case).where(Case.owner_id == lawyer.id)).all())
        assert len(cases) == 1
        docs = list(db.scalars(select(Document).where(Document.case_ref == cases[0].id)).all())
        assert len(docs) == 3
        langs = {d.language for d in docs}
        assert "en" in langs and "te" in langs

        hearings = list(db.scalars(select(Hearing).where(Hearing.case_id == cases[0].id)).all())
        tasks = list(db.scalars(select(CaseTask).where(CaseTask.case_id == cases[0].id)).all())
        assert len(hearings) == 2
        assert len(tasks) == 2

    assert first["documents_created"] == 3
    assert second["documents_created"] == 0
