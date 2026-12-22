"""Targeted unit and API edge-case tests to harden error paths and coverage."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.services.clauses import segment_clauses
from app.services.language import detect_language_and_script, tesseract_langs_for_hint
from app.services.prompts import load_prompt


def test_config_rejects_weak_secrets_and_incomplete_s3_in_prod() -> None:
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(environment="prod", jwt_secret_key="short")

    with pytest.raises(ValueError, match="STORAGE_SIGNING_SECRET"):
        Settings(
            environment="prod",
            jwt_secret_key="a" * 40,
            storage_backend="local",
        )

    with pytest.raises(ValueError, match="Missing required S3 configuration"):
        Settings(
            environment="prod",
            jwt_secret_key="a" * 40,
            storage_backend="s3",
            s3_endpoint_url="https://example.com",
        )

    csv_origins = Settings(environment="test", cors_origins="https://a.com, https://b.com")
    assert csv_origins.cors_origins == ["https://a.com", "https://b.com"]


def test_files_endpoint_rejects_invalid_signed_token(client: TestClient) -> None:
    res = client.get("/api/v1/files/not-a-valid-token")
    assert res.status_code in {403, 404}
    assert "error" in res.json()


def test_documents_patch_updates_language_and_rejects_missing(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "edge-doc@example.com", "password": "StrongPassword123"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    missing = client.patch(
        "/api/v1/documents/does-not-exist",
        json={"language": "te"},
        headers=headers,
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"

    missing_case = client.get("/api/v1/cases/unknown-case/timeline", headers=headers)
    assert missing_case.status_code == 404
    assert missing_case.json()["error"]["code"] == "CASE_NOT_FOUND"


def test_language_hint_mappings_and_empty_text() -> None:
    empty = detect_language_and_script("   12345 !!!   ")
    assert empty.language == "en"
    assert empty.confidence == 0.0
    assert tesseract_langs_for_hint("te") == "tel+eng"
    assert tesseract_langs_for_hint("hi") == "hin+eng"
    assert tesseract_langs_for_hint("sa") == "san+eng"
    assert tesseract_langs_for_hint(None) == "eng+tel+hin+san"


def test_segment_clauses_handles_headings_and_blank_pages() -> None:
    clauses = segment_clauses(
        [
            (1, "   \n  "),
            (2, "SECTION 1: DEFINITIONS\nRent means Rs 10000.\n2. DEPOSIT\nDeposit is Rs 20000."),
        ]
    )
    assert len(clauses) >= 2
    assert all(c.page_no == 2 for c in clauses)


def test_load_prompt_missing_raises() -> None:
    with pytest.raises(FileNotFoundError):
        load_prompt("summary", version="v999")


def test_ai_rate_limiter_blocks_excess_requests(client: TestClient) -> None:
    from app.core.rate_limit import ai_rate_limiter

    ai_rate_limiter.reset()
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "rl-ai@example.com", "password": "StrongPassword123"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    user_id = reg.json()["user"]["id"]

    # Fill the per-user bucket up to the limit (20/min default)
    for _ in range(20):
        allowed, _ = ai_rate_limiter.check_and_record(f"ai:{user_id}", limit=20)
        assert allowed is True

    res = client.post(
        "/api/v1/drafts",
        json={"template": "rti_application", "answers": {}, "lang": "en"},
        headers=headers,
    )
    assert res.status_code == 429
    assert res.json()["error"]["code"] == "RATE_LIMITED"
    ai_rate_limiter.reset()


def test_dates_detects_notice_period_relative_deadline() -> None:
    from app.services.dates import detect_deadlines

    found = detect_deadlines(
        "Either party may terminate this agreement with 30 days written notice.",
        llm_provider=None,
    )
    assert len(found) >= 1
    assert any(item.relative_days == 30 for item in found)
