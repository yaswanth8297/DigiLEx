"""Tests for R1: roles, lawyer registration, RBAC deps, suspension, and migration 0004."""

from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import require_role, require_verified_lawyer
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import register_exception_handlers
from app.models import LawyerProfile, User


def _lawyer_payload(
    email: str = "advocate@example.com",
    enrolment_no: str = "TS/1234/2020",
) -> dict[str, object]:
    return {
        "email": email,
        "password": "StrongPassword123",
        "full_name": "Ananya Reddy",
        "enrolment_no": enrolment_no,
        "state_bar_council": "Bar Council of Telangana",
        "practice_areas": ["Civil", "Property"],
        "courts": ["Telangana High Court"],
        "languages": ["en", "te"],
    }


def _build_rbac_probe_client(
    test_settings: Settings,
    db_session_factory: sessionmaker[Session],
) -> TestClient:
    """Create a tiny isolated FastAPI app to exercise role and lawyer dependencies."""
    probe = FastAPI()
    register_exception_handlers(probe)

    def _get_db() -> Generator[Session, None, None]:
        session = db_session_factory()
        try:
            yield session
        finally:
            session.close()

    probe.dependency_overrides[get_db] = _get_db
    probe.dependency_overrides[get_settings] = lambda: test_settings

    @probe.get("/probe/lawyer-role")
    def _lawyer_role(user: Annotated[User, Depends(require_role("lawyer"))]) -> dict[str, str]:
        return {"role": user.role, "user_id": user.id}

    @probe.get("/probe/verified-lawyer")
    def _verified_lawyer(
        user: Annotated[User, Depends(require_verified_lawyer)],
    ) -> dict[str, str]:
        return {"role": user.role, "user_id": user.id}

    @probe.get("/probe/admin-only")
    def _admin_only(user: Annotated[User, Depends(require_role("admin"))]) -> dict[str, str]:
        return {"role": user.role}

    return TestClient(probe)


def test_citizen_register_ignores_supplied_role_and_sets_jwt_claim(
    client: TestClient,
    test_settings: Settings,
) -> None:
    """POST /auth/register always creates a citizen even if role=admin is supplied."""
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "sneaky@example.com",
            "password": "StrongPassword123",
            "role": "admin",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["user"]["role"] == "citizen"
    assert body["user"]["status"] == "active"
    assert body["user"]["verification_status"] is None

    claims = jwt.decode(
        str(body["access_token"]),
        test_settings.jwt_secret_key,
        algorithms=[test_settings.jwt_algorithm],
    )
    assert claims["role"] == "citizen"

    # Login and refresh preserve the role claim as well.
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "sneaky@example.com", "password": "StrongPassword123"},
    )
    assert login_res.status_code == 200
    login_claims = jwt.decode(
        login_res.json()["access_token"],
        test_settings.jwt_secret_key,
        algorithms=[test_settings.jwt_algorithm],
    )
    assert login_claims["role"] == "citizen"

    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_res.json()["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    refresh_claims = jwt.decode(
        refresh_res.json()["access_token"],
        test_settings.jwt_secret_key,
        algorithms=[test_settings.jwt_algorithm],
    )
    assert refresh_claims["role"] == "citizen"


def test_lawyer_registration_validation_and_me_status(
    client: TestClient,
    test_settings: Settings,
) -> None:
    """Lawyer signup creates a pending profile, validates enrolment format and uniqueness."""
    bad_enrol = client.post(
        "/api/v1/auth/lawyer/register",
        json=_lawyer_payload(email="bad@example.com", enrolment_no="TS 1234!@#"),
    )
    assert bad_enrol.status_code == 422
    assert bad_enrol.json()["error"]["code"] == "VALIDATION_ERROR"

    reg = client.post(
        "/api/v1/auth/lawyer/register",
        json=_lawyer_payload(email="advocate@example.com", enrolment_no="ts/1234/2020"),
    )
    assert reg.status_code == 201
    body = reg.json()
    assert body["user"]["role"] == "lawyer"
    assert body["user"]["verification_status"] == "pending"

    claims = jwt.decode(
        str(body["access_token"]),
        test_settings.jwt_secret_key,
        algorithms=[test_settings.jwt_algorithm],
    )
    assert claims["role"] == "lawyer"

    headers = {"Authorization": f"Bearer {body['access_token']}"}
    me_res = client.get("/api/v1/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["role"] == "lawyer"
    assert me_res.json()["verification_status"] == "pending"

    # Case-insensitive duplicate enrolment number must fail with 409.
    dup_enrol = client.post(
        "/api/v1/auth/lawyer/register",
        json=_lawyer_payload(email="other@example.com", enrolment_no="TS/1234/2020"),
    )
    assert dup_enrol.status_code == 409
    assert dup_enrol.json()["error"]["code"] == "ENROLMENT_ALREADY_EXISTS"

    dup_email = client.post(
        "/api/v1/auth/lawyer/register",
        json=_lawyer_payload(email="ADVOCATE@example.com", enrolment_no="AP-999-2021"),
    )
    assert dup_email.status_code == 409
    assert dup_email.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


def test_role_and_verification_guards_allow_and_block_correctly(
    client: TestClient,
    test_settings: Settings,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Citizens and pending lawyers are blocked from lawyer routes; verified lawyers pass."""
    citizen = client.post(
        "/api/v1/auth/register",
        json={"email": "citizen@example.com", "password": "StrongPassword123"},
    ).json()
    lawyer = client.post(
        "/api/v1/auth/lawyer/register",
        json=_lawyer_payload(email="pending.lawyer@example.com", enrolment_no="TS/555/2022"),
    ).json()

    citizen_headers = {"Authorization": f"Bearer {citizen['access_token']}"}
    lawyer_headers = {"Authorization": f"Bearer {lawyer['access_token']}"}
    probe = _build_rbac_probe_client(test_settings, db_session_factory)

    # Citizen blocked from lawyer-only and admin-only routes.
    assert probe.get("/probe/lawyer-role", headers=citizen_headers).status_code == 403
    assert probe.get("/probe/verified-lawyer", headers=citizen_headers).status_code == 403
    assert probe.get("/probe/admin-only", headers=citizen_headers).status_code == 403

    # Unverified lawyer is allowed on citizen routes, blocked from verified-lawyer routes.
    assert client.get("/api/v1/documents", headers=lawyer_headers).status_code == 200
    assert probe.get("/probe/lawyer-role", headers=lawyer_headers).status_code == 200
    unverified_res = probe.get("/probe/verified-lawyer", headers=lawyer_headers)
    assert unverified_res.status_code == 403
    assert unverified_res.json()["error"]["code"] == "LAWYER_NOT_VERIFIED"

    # Once verified in the DB, the lawyer route succeeds.
    with db_session_factory() as db:
        profile = db.get(LawyerProfile, lawyer["user"]["id"])
        assert profile is not None
        profile.verification_status = "verified"
        db.commit()

    verified_res = probe.get("/probe/verified-lawyer", headers=lawyer_headers)
    assert verified_res.status_code == 200
    assert verified_res.json()["role"] == "lawyer"
    assert client.get("/api/v1/me", headers=lawyer_headers).json()["verification_status"] == (
        "verified"
    )


def test_suspended_user_blocked_at_login_refresh_and_requests(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Suspended accounts receive 403 ACCOUNT_SUSPENDED everywhere."""
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "suspend@example.com", "password": "StrongPassword123"},
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    with db_session_factory() as db:
        user = db.get(User, reg["user"]["id"])
        assert user is not None
        user.status = "suspended"
        db.commit()

    me_res = client.get("/api/v1/me", headers=headers)
    assert me_res.status_code == 403
    assert me_res.json()["error"]["code"] == "ACCOUNT_SUSPENDED"

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "suspend@example.com", "password": "StrongPassword123"},
    )
    assert login_res.status_code == 403
    assert login_res.json()["error"]["code"] == "ACCOUNT_SUSPENDED"

    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": reg["refresh_token"]},
    )
    assert refresh_res.status_code == 403
    assert refresh_res.json()["error"]["code"] == "ACCOUNT_SUSPENDED"


def test_legacy_access_token_without_role_claim_still_works(
    client: TestClient,
    test_settings: Settings,
) -> None:
    """Pre-v2 access tokens missing a role claim continue working as citizen."""
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "legacy@example.com", "password": "StrongPassword123"},
    ).json()
    now = datetime.now(UTC)
    legacy_token = jwt.encode(
        {
            "sub": reg["user"]["id"],
            "type": "access",
            "jti": str(uuid4()),
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=30)).timestamp()),
        },
        test_settings.jwt_secret_key,
        algorithm=test_settings.jwt_algorithm,
    )
    headers = {"Authorization": f"Bearer {legacy_token}"}
    me_res = client.get("/api/v1/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["role"] == "citizen"
    assert client.get("/api/v1/documents", headers=headers).status_code == 200


def test_migration_0004_upgrades_existing_users_and_downgrades_on_sqlite(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Alembic 0004 migrates cleanly on SQLite, defaulting existing users to citizen."""
    db_file = tmp_path / "mig_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parent.parent

    # alembic/env.py reads Settings().database_url from env.
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    try:
        cfg = Config(str(backend_dir / "alembic.ini"))
        cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        command.upgrade(cfg, "0003_add_message_created_at")

        engine = create_engine(db_url)
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO users (id, email, password_hash, language, text_size, created_at) "
                    "VALUES ('u-old', 'old@example.com', 'hash', 'en', 'normal', '2026-01-01')"
                )
            )
        engine.dispose()

        command.upgrade(cfg, "0004_add_roles_and_lawyer")
        engine = create_engine(db_url)
        inspector = inspect(engine)
        user_cols = {c["name"] for c in inspector.get_columns("users")}
        assert {
            "role",
            "status",
            "last_login_at",
            "failed_login_count",
            "locked_until",
            "must_change_password",
            "totp_secret_encrypted",
            "totp_enabled",
        }.issubset(user_cols)
        assert "lawyer_profiles" in inspector.get_table_names()

        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT role, status, failed_login_count FROM users WHERE id = 'u-old'")
            ).fetchone()
            assert row == ("citizen", "active", 0)
        engine.dispose()

        command.downgrade(cfg, "0003_add_message_created_at")
        engine = create_engine(db_url)
        inspector = inspect(engine)
        assert "lawyer_profiles" not in inspector.get_table_names()
        assert "role" not in {c["name"] for c in inspector.get_columns("users")}
        engine.dispose()
    finally:
        get_settings.cache_clear()
