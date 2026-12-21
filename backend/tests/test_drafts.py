"""Tests for draft templates and POST /api/v1/drafts with fake LLM provider (FR20)."""

import json

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_llm
from app.main import app
from app.schemas.analysis import DISCLAIMER_BY_LANG
from app.services.llm import LLMProvider, LLMResponse


class _FakeDraftLLM(LLMProvider):
    provider_name = "fake_draft"
    model_name = "fake-draft-v1"

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.2,
    ) -> LLMResponse:
        del expect_json, temperature
        self.prompts.append(prompt)
        is_te = "Telugu (తెలుగు)" in prompt
        body = {
            "title": "ముసాయిదా పత్రం" if is_te else "Draft Document",
            "draft_text": (
                "గౌరవనీయులైన [PERSON_1], ఇది నమూనా సమాధానం."
                if is_te
                else "Dear [PERSON_1], this is a sample reply regarding your notice."
            ),
            "disclaimer": DISCLAIMER_BY_LANG["te" if is_te else "en"],
        }
        return LLMResponse(
            text=json.dumps(body, ensure_ascii=False),
            provider=self.provider_name,
            model=self.model_name,
        )

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        del image_bytes, language_hint
        return None


def _auth_headers(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123"},
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_draft_templates_endpoint_returns_three_templates(client: TestClient) -> None:
    """GET /api/v1/drafts/templates lists all 3 required templates in EN and TE."""
    en_res = client.get("/api/v1/drafts/templates?lang=en")
    te_res = client.get("/api/v1/drafts/templates?lang=te")
    assert en_res.status_code == 200
    assert te_res.status_code == 200
    expected = {"reply_to_notice", "rti_application", "complaint_letter"}
    assert {item["id"] for item in en_res.json()} == expected
    assert {item["id"] for item in te_res.json()} == expected


@pytest.mark.parametrize("template", ["reply_to_notice", "rti_application", "complaint_letter"])
@pytest.mark.parametrize("lang", ["en", "te"])
def test_generate_draft_masks_pii_and_includes_disclaimer(
    client: TestClient,
    template: str,
    lang: str,
) -> None:
    """POST /drafts masks PII sent to LLM, restores it in draft, and keeps disclaimer."""
    fake_llm = _FakeDraftLLM()
    app.dependency_overrides[get_llm] = lambda: fake_llm
    headers = _auth_headers(client, f"{template}.{lang}@example.com")

    resp = client.post(
        "/api/v1/drafts",
        headers=headers,
        json={
            "template": template,
            "lang": lang,
            "answers": {
                "your_name": "Ms. Anitha Rao",
                "phone": "+91 98765 43210",
                "email": "anitha.rao@example.com",
                "facts_summary": "Aadhaar 2345 6789 0123 and PAN ABCDE1234F should be masked.",
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["template"] == template
    assert body["language"] == lang
    assert body["disclaimer"] == DISCLAIMER_BY_LANG[lang]
    assert body["needs_lawyer_review"] is True
    assert "Anitha Rao" in body["draft_text"]

    sent_prompt = fake_llm.prompts[0]
    assert "2345 6789 0123" not in sent_prompt
    assert "ABCDE1234F" not in sent_prompt
    assert "+91 98765 43210" not in sent_prompt
    assert "anitha.rao@example.com" not in sent_prompt


def test_drafts_requires_auth(client: TestClient) -> None:
    """POST /api/v1/drafts rejects unauthenticated callers."""
    resp = client.post(
        "/api/v1/drafts",
        json={"template": "rti_application", "answers": {}},
    )
    assert resp.status_code == 401
