"""Tests for GET /api/v1/health and uniform error shape."""

from datetime import datetime

from fastapi.testclient import TestClient

from app.core.config import get_settings


def test_health_endpoint_returns_ok_version_and_time(client: TestClient) -> None:
    """Health endpoint returns HTTP 200 with status, version, and ISO timestamp."""
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["version"] == get_settings().app_version
    parsed_time = datetime.fromisoformat(payload["time"].replace("Z", "+00:00"))
    assert parsed_time.tzinfo is not None
    assert "x-request-id" in response.headers
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
    assert response.headers.get("referrer-policy") == "strict-origin-when-cross-origin"


def test_not_found_uses_uniform_error_shape(client: TestClient) -> None:
    """Unknown routes return the standard error envelope."""
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    payload = response.json()
    assert "error" in payload
    assert payload["error"]["code"] == "NOT_FOUND"
    assert isinstance(payload["error"]["message"], str)
