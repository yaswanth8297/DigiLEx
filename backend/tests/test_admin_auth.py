"""Tests for R3: admin bootstrap, lockout, TOTP 2FA, recovery codes, and token isolation."""

import sys
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated

import jwt
import pyotp
import pytest
from alembic import command
from alembic.config import Config
from cryptography.fernet import Fernet
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_current_admin, require_recent_password
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import register_exception_handlers
from app.core.rate_limit import admin_login_rate_limiter
from app.core.security import create_admin_access_token
from app.models import AuditLog, SecurityEvent, User
from app.services.totp import decrypt_totp_secret

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts.create_admin import create_or_update_admin  # noqa: E402
from scripts.create_admin import main as create_admin_main  # noqa: E402


def _seed_admin(
    db_session_factory: sessionmaker[Session],
    email: str = "admin@digilex.example",
    password: str = "InitialAdminPass123!",
) -> User:
    with db_session_factory() as db:
        user, _ = create_or_update_admin(db, email, password)
        return user


def _complete_first_login(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    test_settings: Settings,
    email: str = "admin@digilex.example",
    initial_password: str = "InitialAdminPass123!",
    new_password: str = "NewStrongAdminPass99!",
) -> tuple[str, str, list[str]]:
    """Run initial admin login -> forced password change -> TOTP setup -> verify."""
    login_res = client.post(
        "/api/v1/admin/auth/login",
        json={"email": email, "password": initial_password},
    )
    assert login_res.status_code == 200
    pre = login_res.json()
    assert pre["must_change_password"] is True
    assert pre["totp_enabled"] is False

    pre_headers = {"Authorization": f"Bearer {pre['pre_auth_token']}"}
    # must_change_password blocks TOTP setup until password is changed.
    blocked_setup = client.post("/api/v1/admin/auth/totp/setup", headers=pre_headers)
    assert blocked_setup.status_code == 403
    assert blocked_setup.json()["error"]["code"] == "PASSWORD_CHANGE_REQUIRED"

    change_res = client.post(
        "/api/v1/admin/auth/change-password",
        headers=pre_headers,
        json={"current_password": initial_password, "new_password": new_password},
    )
    assert change_res.status_code == 200
    pre_token_2 = change_res.json()["pre_auth_token"]
    pre_headers_2 = {"Authorization": f"Bearer {pre_token_2}"}

    setup_res = client.post("/api/v1/admin/auth/totp/setup", headers=pre_headers_2)
    assert setup_res.status_code == 200
    assert setup_res.json()["provisioning_uri"].startswith("otpauth://totp/")
    assert setup_res.json()["qr_code_data_url"].startswith("data:image/png;base64,")

    with db_session_factory() as db:
        admin = db.scalar(select(User).where(User.email == email))
        assert admin is not None and admin.totp_secret_encrypted is not None
        secret = decrypt_totp_secret(admin.totp_secret_encrypted, test_settings)

    code = pyotp.TOTP(secret).now()
    verify_res = client.post(
        "/api/v1/admin/auth/totp/verify",
        headers=pre_headers_2,
        json={"code": code},
    )
    assert verify_res.status_code == 200
    body = verify_res.json()
    assert "refresh_token" not in body
    assert body["expires_in"] == 1800
    assert body["recovery_codes"] is not None and len(body["recovery_codes"]) == 10
    return body["access_token"], secret, body["recovery_codes"]


def test_create_admin_script_refuses_missing_or_short_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """create_admin.py refuses to run without env vars or with a password < 12 chars."""
    monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("ADMIN_INITIAL_PASSWORD", raising=False)
    assert create_admin_main() == 1

    monkeypatch.setenv("ADMIN_EMAIL", "admin@digilex.example")
    monkeypatch.setenv("ADMIN_INITIAL_PASSWORD", "short")
    assert create_admin_main() == 1


def test_production_startup_requires_valid_totp_encryption_key() -> None:
    """Non-local environments fail validation if TOTP_ENCRYPTION_KEY is missing or invalid."""
    strong_jwt = "x" * 40
    with pytest.raises(ValueError, match="TOTP_ENCRYPTION_KEY"):
        Settings(
            environment="prod",
            jwt_secret_key=strong_jwt,
            storage_backend="local",
            storage_signing_secret="y" * 40,
            totp_encryption_key="",
        )
    with pytest.raises(ValueError, match="Fernet"):
        Settings(
            environment="prod",
            jwt_secret_key=strong_jwt,
            storage_backend="local",
            storage_signing_secret="y" * 40,
            totp_encryption_key="not-a-valid-fernet-key",
        )
    valid = Settings(
        environment="prod",
        jwt_secret_key=strong_jwt,
        storage_backend="local",
        storage_signing_secret="y" * 40,
        totp_encryption_key=Fernet.generate_key().decode("ascii"),
    )
    assert valid.totp_encryption_key != ""


def test_admin_login_no_enumeration_rate_limit_and_lockout(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Unknown email and wrong password return identical 401; 3/min limit and 5-fail lockout."""
    _seed_admin(db_session_factory)

    unknown = client.post(
        "/api/v1/admin/auth/login",
        json={"email": "nobody@digilex.example", "password": "WrongPassword123!"},
    )
    wrong = client.post(
        "/api/v1/admin/auth/login",
        json={"email": "admin@digilex.example", "password": "WrongPassword123!"},
    )
    assert unknown.status_code == 401
    assert wrong.status_code == 401
    assert unknown.json() == wrong.json()

    # 3rd attempt from same IP allowed; 4th is rate limited (3/min per IP and account).
    third = client.post(
        "/api/v1/admin/auth/login",
        json={"email": "admin@digilex.example", "password": "WrongPassword123!"},
    )
    assert third.status_code == 401
    fourth = client.post(
        "/api/v1/admin/auth/login",
        json={"email": "admin@digilex.example", "password": "WrongPassword123!"},
    )
    assert fourth.status_code == 429
    assert fourth.json()["error"]["code"] == "RATE_LIMITED"

    # Reset sliding window to trigger the remaining wrong attempts up to 5-failure lockout.
    admin_login_rate_limiter.reset()
    for _ in range(3):
        r = client.post(
            "/api/v1/admin/auth/login",
            json={"email": "admin@digilex.example", "password": "WrongPassword123!"},
        )
        assert r.status_code == 401

    admin_login_rate_limiter.reset()
    # Even the CORRECT password is now rejected while locked for 15 minutes.
    locked = client.post(
        "/api/v1/admin/auth/login",
        json={"email": "admin@digilex.example", "password": "InitialAdminPass123!"},
    )
    assert locked.status_code == 401
    assert locked.json() == unknown.json()

    with db_session_factory() as db:
        kinds = {e.kind for e in db.scalars(select(SecurityEvent)).all()}
        actions = {a.action for a in db.scalars(select(AuditLog)).all()}
        assert "admin_account_locked" in kinds
        assert "admin.auth.account_locked" in actions


def test_admin_first_login_totp_expired_code_and_single_use_recovery_code(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    test_settings: Settings,
) -> None:
    """Full first login, expired TOTP rejection, and single-use recovery code login."""
    _seed_admin(db_session_factory)
    access_token, secret, recovery_codes = _complete_first_login(
        client, db_session_factory, test_settings
    )
    claims = jwt.decode(
        access_token,
        test_settings.jwt_secret_key,
        algorithms=[test_settings.jwt_algorithm],
        audience="digilex-admin",
    )
    assert claims["role"] == "admin"
    assert claims["aud"] == "digilex-admin"

    # Normal login now requires 2FA again and accepts a valid TOTP code, not an expired one.
    step1 = client.post(
        "/api/v1/admin/auth/login",
        json={"email": "admin@digilex.example", "password": "NewStrongAdminPass99!"},
    ).json()
    pre_headers = {"Authorization": f"Bearer {step1['pre_auth_token']}"}

    expired_code = pyotp.TOTP(secret).at(datetime.now(UTC) - timedelta(minutes=10))
    bad_totp = client.post(
        "/api/v1/admin/auth/totp/verify",
        headers=pre_headers,
        json={"code": expired_code},
    )
    assert bad_totp.status_code == 401
    assert bad_totp.json()["error"]["code"] == "INVALID_TOTP_CODE"

    # Recovery code works ONCE.
    one_code = recovery_codes[0]
    ok_rec = client.post(
        "/api/v1/admin/auth/totp/verify",
        headers=pre_headers,
        json={"recovery_code": one_code},
    )
    assert ok_rec.status_code == 200
    assert ok_rec.json()["recovery_codes"] is None

    reused_rec = client.post(
        "/api/v1/admin/auth/totp/verify",
        headers=pre_headers,
        json={"recovery_code": one_code},
    )
    assert reused_rec.status_code == 401


def test_token_isolation_logout_denylist_and_recent_password_guard(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
    test_settings: Settings,
) -> None:
    """Admin and user tokens stay strictly isolated; logout revokes; recent password enforced."""
    admin = _seed_admin(db_session_factory)
    admin_token, _secret, _codes = _complete_first_login(
        client, db_session_factory, test_settings
    )
    citizen = client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "StrongPassword123"},
    ).json()

    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    citizen_headers = {"Authorization": f"Bearer {citizen['access_token']}"}

    # Admin accounts cannot log in through regular user /auth/login.
    regular_admin = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@digilex.example", "password": "NewStrongAdminPass99!"},
    )
    assert regular_admin.status_code == 401

    # Admin token rejected on user routes; user token rejected on admin routes.
    assert client.get("/api/v1/me", headers=admin_headers).status_code == 401
    assert client.get("/api/v1/documents", headers=admin_headers).status_code == 401
    assert client.get("/api/v1/admin/auth/me", headers=citizen_headers).status_code == 401
    assert client.get("/api/v1/admin/auth/me", headers=admin_headers).status_code == 200

    # require_recent_password(minutes=5) rejects stale pwd_at timestamps.
    probe = FastAPI()
    register_exception_handlers(probe)
    probe.dependency_overrides[get_settings] = lambda: test_settings

    def _get_db() -> Generator[Session, None, None]:
        s = db_session_factory()
        try:
            yield s
        finally:
            s.close()

    probe.dependency_overrides[get_db] = _get_db

    @probe.post("/probe/danger")
    def _danger(
        _a: Annotated[User, Depends(get_current_admin)],
        _r: Annotated[User, Depends(require_recent_password(minutes=5))],
    ) -> dict[str, str]:
        return {"ok": "yes"}

    stale_ts = int((datetime.now(UTC) - timedelta(minutes=10)).timestamp())
    stale_token = create_admin_access_token(admin.id, test_settings, pwd_at=stale_ts)
    probe_client = TestClient(probe)
    assert probe_client.post("/probe/danger", headers=admin_headers).status_code == 200
    stale_res = probe_client.post(
        "/probe/danger",
        headers={"Authorization": f"Bearer {stale_token}"},
    )
    assert stale_res.status_code == 403
    assert stale_res.json()["error"]["code"] == "RECENT_PASSWORD_REQUIRED"

    # Logout revokes the token immediately.
    logout_res = client.post("/api/v1/admin/auth/logout", headers=admin_headers)
    assert logout_res.status_code == 200
    after_logout = client.get("/api/v1/admin/auth/me", headers=admin_headers)
    assert after_logout.status_code == 401
    assert after_logout.json()["error"]["code"] == "TOKEN_REVOKED"


def test_migration_0006_upgrades_and_downgrades_on_sqlite(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Alembic 0006 creates admin_recovery_codes and revoked_tokens cleanly on SQLite."""
    db_url = f"sqlite:///{(tmp_path / 'mig0006.db').as_posix()}"
    backend_dir = Path(__file__).resolve().parent.parent
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    try:
        cfg = Config(str(backend_dir / "alembic.ini"))
        cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        command.upgrade(cfg, "0006_add_admin_auth_tables")

        engine = create_engine(db_url)
        tables = set(inspect(engine).get_table_names())
        assert {"admin_recovery_codes", "revoked_tokens"}.issubset(tables)
        engine.dispose()

        command.downgrade(cfg, "0005_add_audit_logs_settings")
        engine = create_engine(db_url)
        tables_after = set(inspect(engine).get_table_names())
        assert "admin_recovery_codes" not in tables_after
        assert "revoked_tokens" not in tables_after
        engine.dispose()
    finally:
        get_settings.cache_clear()
