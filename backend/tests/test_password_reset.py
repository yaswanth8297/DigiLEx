"""Tests for Gmail SMTP 6-digit OTP password reset flow."""

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.main import app
from app.models import PasswordResetCode, User
from app.services.email import EmailDeliveryError, send_password_reset_code


def _smtp_settings(base: Settings) -> Settings:
    return base.model_copy(
        update={
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "digilex.sender@gmail.com",
            "smtp_password": "abcd efgh ijkl mnop",
            "smtp_from_name": "DigiLEx Support",
            "password_reset_rate_limit_per_minute": 3,
            "password_reset_max_attempts": 5,
            "password_reset_code_expire_minutes": 15,
        }
    )


def _register_citizen(client: TestClient, email: str = "citizen@example.com") -> None:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "OldPassword123"},
    )
    assert res.status_code == 201


def test_forgot_password_returns_503_when_smtp_not_configured(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nobody@example.com"},
    )
    assert res.status_code == 503
    assert res.json()["error"]["code"] == "EMAIL_UNAVAILABLE"


def test_forgot_and_reset_password_happy_path_and_single_use(
    client: TestClient,
    test_settings: Settings,
    db_session_factory: sessionmaker[Session],
) -> None:
    smtp_cfg = _smtp_settings(test_settings)
    app.dependency_overrides[get_settings] = lambda: smtp_cfg
    _register_citizen(client, "user@example.com")

    sent: list[dict[str, str]] = []

    def fake_send(**kwargs: object) -> None:
        sent.append({"to": str(kwargs["to_email"]), "code": str(kwargs["code"])})

    with patch("app.api.auth.send_password_reset_code", side_effect=fake_send):
        res = client.post("/api/v1/auth/forgot-password", json={"email": "user@example.com"})
    assert res.status_code == 200
    assert len(sent) == 1
    code = sent[0]["code"]
    assert len(code) == 6 and code.isdigit()

    # Only the hash is stored in the database, never the raw 6-digit code.
    with db_session_factory() as db:
        row = db.scalar(select(PasswordResetCode))
        assert row is not None
        assert row.code_hash != code
        assert len(row.code_hash) == 64

    # Reset succeeds with valid code.
    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "user@example.com",
            "code": code,
            "new_password": "NewStrongPassword456",
        },
    )
    assert reset_res.status_code == 200

    # Code cannot be reused.
    reuse_res = client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "user@example.com",
            "code": code,
            "new_password": "AnotherPassword789",
        },
    )
    assert reuse_res.status_code == 400
    assert reuse_res.json()["error"]["code"] == "INVALID_RESET_CODE"

    # Old password fails, new password succeeds.
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "OldPassword123"},
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "NewStrongPassword456"},
    )
    assert new_login.status_code == 200


def test_forgot_password_no_enumeration_for_unknown_or_admin_email(
    client: TestClient,
    test_settings: Settings,
    db_session_factory: sessionmaker[Session],
) -> None:
    smtp_cfg = _smtp_settings(test_settings)
    app.dependency_overrides[get_settings] = lambda: smtp_cfg

    with db_session_factory() as db:
        db.add(
            User(
                email="admin@example.com",
                password_hash=hash_password("AdminSecret1234"),
                role="admin",
                status="active",
                language="en",
                text_size="normal",
            )
        )
        db.commit()

    with patch("app.api.auth.send_password_reset_code") as mock_send:
        r_unknown = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "ghost@example.com"},
        )
        r_admin = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "admin@example.com"},
        )
        assert r_unknown.status_code == 200
        assert r_admin.status_code == 200
        assert r_unknown.json() == r_admin.json()
        mock_send.assert_not_called()


def test_reset_password_invalidates_after_max_wrong_attempts(
    client: TestClient,
    test_settings: Settings,
) -> None:
    smtp_cfg = _smtp_settings(test_settings)
    app.dependency_overrides[get_settings] = lambda: smtp_cfg
    _register_citizen(client, "attempts@example.com")

    captured: list[str] = []
    with patch(
        "app.api.auth.send_password_reset_code",
        side_effect=lambda **kw: captured.append(str(kw["code"])),
    ):
        assert (
            client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "attempts@example.com"},
            ).status_code
            == 200
        )

    real_code = captured[0]
    wrong_code = "000000" if real_code != "000000" else "999999"
    for _ in range(5):
        res = client.post(
            "/api/v1/auth/reset-password",
            json={
                "email": "attempts@example.com",
                "code": wrong_code,
                "new_password": "NewStrongPassword456",
            },
        )
        assert res.status_code == 400
        assert res.json()["error"]["code"] == "INVALID_RESET_CODE"

    # Even the real code must now fail because the token was burned.
    after = client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "attempts@example.com",
            "code": real_code,
            "new_password": "NewStrongPassword456",
        },
    )
    assert after.status_code == 400
    assert after.json()["error"]["code"] == "INVALID_RESET_CODE"


def test_reset_password_rejects_expired_and_superseded_codes(
    client: TestClient,
    test_settings: Settings,
    db_session_factory: sessionmaker[Session],
) -> None:
    smtp_cfg = _smtp_settings(test_settings)
    app.dependency_overrides[get_settings] = lambda: smtp_cfg
    _register_citizen(client, "expire@example.com")

    codes: list[str] = []
    with patch(
        "app.api.auth.send_password_reset_code",
        side_effect=lambda **kw: codes.append(str(kw["code"])),
    ):
        assert (
            client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "expire@example.com"},
            ).status_code
            == 200
        )
        assert (
            client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "expire@example.com"},
            ).status_code
            == 200
        )

    first_code, second_code = codes[0], codes[1]
    res_old = client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "expire@example.com",
            "code": first_code,
            "new_password": "NewStrongPassword456",
        },
    )
    assert res_old.status_code == 400

    # Expire the latest code directly in DB.
    with db_session_factory() as db:
        latest = db.scalar(
            select(PasswordResetCode)
            .where(PasswordResetCode.used_at.is_(None))
            .order_by(PasswordResetCode.created_at.desc())
        )
        assert latest is not None
        latest.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.add(latest)
        db.commit()

    res_expired = client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "expire@example.com",
            "code": second_code,
            "new_password": "NewStrongPassword456",
        },
    )
    assert res_expired.status_code == 400
    assert res_expired.json()["error"]["code"] == "INVALID_RESET_CODE"


def test_forgot_password_rate_limited(
    client: TestClient,
    test_settings: Settings,
) -> None:
    smtp_cfg = _smtp_settings(test_settings)
    app.dependency_overrides[get_settings] = lambda: smtp_cfg

    with patch("app.api.auth.send_password_reset_code"):
        for i in range(3):
            assert (
                client.post(
                    "/api/v1/auth/forgot-password",
                    json={"email": f"u{i}@example.com"},
                ).status_code
                == 200
            )
        limited = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "u99@example.com"},
        )
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "RATE_LIMITED"


def test_forgot_password_marks_code_used_if_smtp_fails(
    client: TestClient,
    test_settings: Settings,
    db_session_factory: sessionmaker[Session],
) -> None:
    smtp_cfg = _smtp_settings(test_settings)
    app.dependency_overrides[get_settings] = lambda: smtp_cfg
    _register_citizen(client, "smtpfail@example.com")

    with patch(
        "app.api.auth.send_password_reset_code",
        side_effect=EmailDeliveryError("boom"),
    ):
        res = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "smtpfail@example.com"},
        )
    assert res.status_code == 200
    with db_session_factory() as db:
        row = db.scalar(select(PasswordResetCode))
        assert row is not None
        assert row.used_at is not None


def test_send_password_reset_code_uses_starttls_and_from_name(test_settings: Settings) -> None:
    smtp_cfg = _smtp_settings(test_settings)
    mock_smtp = MagicMock()
    mock_instance = mock_smtp.return_value.__enter__.return_value

    with patch("app.services.email.smtplib.SMTP", mock_smtp):
        send_password_reset_code(
            to_email="recipient@example.com",
            code="123456",
            expire_minutes=15,
            settings=smtp_cfg,
            language="en",
        )

    mock_smtp.assert_called_once_with("smtp.gmail.com", 587, timeout=15.0)
    mock_instance.starttls.assert_called_once()
    mock_instance.login.assert_called_once_with("digilex.sender@gmail.com", "abcd efgh ijkl mnop")
    sent_msg = mock_instance.send_message.call_args.args[0]
    assert "DigiLEx Support" in sent_msg["From"]
    assert "digilex.sender@gmail.com" in sent_msg["From"]
    assert sent_msg["To"] == "recipient@example.com"
    assert "123456" in sent_msg.get_content()
