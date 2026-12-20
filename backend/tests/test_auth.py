"""Tests for authentication, profile preferences, rate limiting, and account delete."""

from fastapi.testclient import TestClient

from app.services.storage import LocalStorageService

PDF_BYTES = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def _register(
    client: TestClient,
    email: str = "alice@example.com",
    password: str = "StrongPass123",
    language: str = "en",
) -> dict[str, object]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "language": language},
    )
    assert response.status_code == 201
    return response.json()


def test_register_login_me_and_refresh(client: TestClient) -> None:
    """User registers, updates profile preferences, logs in, and refreshes tokens."""
    reg = _register(client, email="alice@example.com")
    assert reg["token_type"] == "bearer"
    assert reg["expires_in"] == 3600
    assert reg["user"]["email"] == "alice@example.com"
    assert reg["user"]["language"] == "en"

    access_token = str(reg["access_token"])
    refresh_token = str(reg["refresh_token"])
    headers = {"Authorization": f"Bearer {access_token}"}

    me_res = client.get("/api/v1/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "alice@example.com"

    patch_res = client.patch(
        "/api/v1/me",
        headers=headers,
        json={"language": "te", "text_size": "large"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["language"] == "te"
    assert patch_res.json()["text_size"] == "large"

    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_res.status_code == 200
    assert refresh_res.json()["access_token"] != ""

    # Access token must not be accepted as a refresh token.
    bad_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": access_token},
    )
    assert bad_refresh.status_code == 401
    assert bad_refresh.json()["error"]["code"] == "INVALID_TOKEN_TYPE"


def test_register_validation_and_duplicate_email(client: TestClient) -> None:
    """Short passwords return 422 and duplicate emails return 409."""
    short_pw = client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "abc"},
    )
    assert short_pw.status_code == 422
    assert short_pw.json()["error"]["code"] == "VALIDATION_ERROR"

    _register(client, email="dup@example.com")
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "DUP@example.com", "password": "StrongPass123"},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


def test_login_rate_limited_to_five_per_minute(client: TestClient) -> None:
    """Wrong passwords return 401 and the 6th login attempt within a minute returns 429."""
    _register(client, email="rate@example.com", password="CorrectPassword1")

    for _ in range(5):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "rate@example.com", "password": "WrongPassword1"},
        )
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "INVALID_CREDENTIALS"

    limited = client.post(
        "/api/v1/auth/login",
        json={"email": "rate@example.com", "password": "CorrectPassword1"},
    )
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert "retry-after" in limited.headers


def test_me_requires_authentication(client: TestClient) -> None:
    """Protected endpoints reject requests without a Bearer token."""
    resp = client.get("/api/v1/me")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHORIZED"


def test_delete_me_removes_user_documents_and_files(
    client: TestClient,
    storage_service: LocalStorageService,
) -> None:
    """DELETE /api/v1/me cascades user data and deletes stored document files."""
    reg = _register(client, email="delete@example.com")
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    upload = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("notice.pdf", PDF_BYTES, "application/pdf")},
    )
    assert upload.status_code == 202
    assert list(storage_service.base_dir.rglob("*.pdf"))

    delete_res = client.delete("/api/v1/me", headers=headers)
    assert delete_res.status_code == 204
    assert list(storage_service.base_dir.rglob("*.pdf")) == []

    after_me = client.get("/api/v1/me", headers=headers)
    assert after_me.status_code == 401
