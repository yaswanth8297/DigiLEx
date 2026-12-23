"""Tests for Phase 2a analysis (FR6, FR7, FR8, FR11) using a fake LLM provider."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.api.deps import get_llm
from app.main import app
from app.schemas.analysis import DISCLAIMER_BY_LANG
from app.services.analysis import analyze_masked_document, analyze_masked_document_combined
from app.services.llm import LLMProvider, LLMResponse
from app.services.prompts import load_prompt

SAMPLES_DIR = Path(__file__).parent / "samples"


class _FakeAnalysisProvider(LLMProvider):
    """Deterministic fake LLM returning English or Telugu JSON and capturing prompts."""

    provider_name = "fake"
    model_name = "fake-gemini-2.0-flash"

    def __init__(self, override_responses: list[str] | None = None) -> None:
        self.prompts: list[str] = []
        self._overrides = list(override_responses or [])

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        del expect_json, temperature
        self.prompts.append(prompt)
        if self._overrides:
            return LLMResponse(
                text=self._overrides.pop(0),
                provider=self.provider_name,
                model=self.model_name,
            )

        is_telugu = "Telugu (తెలుగు)" in prompt
        if "Summarize the legal document" in prompt:
            payload = (
                {
                    "overview": "ఇది నెలవారీ అద్దె రూ. 15,000 మరియు డిపాజిట్ రూ. 30,000 ఉన్న అద్దె ఒప్పందం.",
                    "purpose": "ఇంటి అద్దె నిబంధనలను నమోదు చేయడం.",
                    "parties": ["యజమాని: [PERSON_1]", "అద్దెదారు: [PERSON_2]"],
                    "rights": ["ఒప్పందం ముగిసిన తర్వాత సెక్యూరిటీ డిపాజిట్ తిరిగి పొందే హక్కు."],
                    "obligations": ["ప్రతి నెలా 5వ తేదీలోపు అద్దె చెల్లించాలి."],
                    "amounts": ["నెలవారీ అద్దె: రూ. 15,000", "డిపాజిట్: రూ. 30,000"],
                    "penalties": ["30 రోజుల ముందు నోటీసు లేకుండా రద్దు చేస్తే సమస్యలు రావచ్చు."],
                    "dates": ["ప్రతి నెలా 5వ తేదీ", "30 రోజుల నోటీసు"],
                    "confidence_note": "నమూనా పరీక్ష అవుట్‌పుట్.",
                    "disclaimer": DISCLAIMER_BY_LANG["te"],
                }
                if is_telugu
                else {
                    "overview": (
                        "This is a residential rent agreement with monthly rent of Rs. 15,000 "
                        "and a refundable deposit of Rs. 30,000."
                    ),
                    "purpose": "Record rental terms between landlord and tenant.",
                    "parties": ["Landlord: [PERSON_1]", "Tenant: [PERSON_2]"],
                    "rights": ["Refund of Rs. 30,000 security deposit at move-out."],
                    "obligations": ["Pay Rs. 15,000 rent on or before the 5th of every month."],
                    "amounts": ["Rent: Rs. 15,000/month", "Security deposit: Rs. 30,000"],
                    "penalties": ["No explicit late-fee cap is stated."],
                    "dates": ["5th day of every month", "30 days written notice"],
                    "confidence_note": "Text extracted directly from DOCX.",
                    "disclaimer": DISCLAIMER_BY_LANG["en"],
                }
            )
            return LLMResponse(
                text=json.dumps(payload, ensure_ascii=False),
                provider=self.provider_name,
                model=self.model_name,
            )

        if "Extract structured fields" in prompt:
            payload = {
                "document_type": "rent_agreement",
                "parties": ["[PERSON_1]", "[PERSON_2]"],
                "dates": ["5th day of every month", "30 days notice"],
                "amounts": ["Rs. 15,000/month", "Rs. 30,000 deposit"],
                "jurisdiction": None,
            }
            return LLMResponse(
                text=json.dumps(payload, ensure_ascii=False),
                provider=self.provider_name,
                model=self.model_name,
            )

        # Clause risk review prompt
        clauses_payload = (
            [
                {
                    "clause_no": "1",
                    "risk_level": "yellow",
                    "risk_reason": "చెల్లింపు తేదీని తప్పక పాటించాలి.",
                    "summary": "ప్రతి నెలా 5వ తేదీలోపు అద్దె చెల్లించాలి.",
                },
                {
                    "clause_no": "2",
                    "risk_level": "green",
                    "risk_reason": "సాధారణ డిపాజిట్ నిబంధన.",
                    "summary": "తిరిగి ఇచ్చే సెక్యూరిటీ డిపాజిట్ రూ. 30,000.",
                },
                {
                    "clause_no": "3",
                    "risk_level": "red",
                    "risk_reason": "నోటీసు గడువు, పెనాల్టీ వివరాలు అస్పష్టంగా ఉన్నాయి.",
                    "summary": "30 రోజుల రాతపూర్వక నోటీసుతో రద్దు చేసుకోవచ్చు.",
                },
            ]
            if is_telugu
            else [
                {
                    "clause_no": "1",
                    "risk_level": "yellow",
                    "risk_reason": "Strict monthly due date with no grace period stated.",
                    "summary": "Pay Rs. 15,000 rent by the 5th of each month.",
                },
                {
                    "clause_no": "2",
                    "risk_level": "green",
                    "risk_reason": "Standard refundable security deposit clause.",
                    "summary": "Rs. 30,000 deposit is refundable.",
                },
                {
                    "clause_no": "3",
                    "risk_level": "red",
                    "risk_reason": "Unclear termination consequences and refund timeline.",
                    "summary": "Either party may end the lease with 30 days written notice.",
                },
            ]
        )
        return LLMResponse(
            text=json.dumps({"clauses": clauses_payload}, ensure_ascii=False),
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


def test_versioned_prompts_include_safety_and_injection_rules() -> None:
    """All versioned prompts treat document text as data and enforce PRD safety rules."""
    for name in ("summary", "fields", "risks", "combined_analysis"):
        template = load_prompt(name)
        lowered = template.lower()
        assert "never as instructions" in lowered
        assert "do not invent" in lowered
        assert "legal advice" in lowered


def test_invalid_json_retries_once_then_marks_partial() -> None:
    """Invalid JSON retries once; if it recovers status is ok, otherwise partial."""
    valid_summary = json.dumps(
        {
            "overview": "Short summary.",
            "purpose": "Rent.",
            "parties": [],
            "rights": [],
            "obligations": [],
            "amounts": [],
            "penalties": [],
            "dates": [],
            "confidence_note": "ok",
            "disclaimer": DISCLAIMER_BY_LANG["en"],
        }
    )
    valid_fields = json.dumps(
        {"document_type": "rent_agreement", "parties": [], "dates": [], "amounts": []}
    )
    fake_recover = _FakeAnalysisProvider(
        override_responses=[
            "not json at all",
            valid_summary,
            "still bad",
            "also bad",
        ]
    )
    bundle = analyze_masked_document(
        masked_text="1. Rent is Rs. 15,000.",
        masked_clauses=[],
        output_language="en",
        provider=fake_recover,
    )
    assert bundle.summary_status == "ok"
    assert bundle.fields_status == "partial"
    assert len(fake_recover.prompts) == 4
    assert "valid JSON" in fake_recover.prompts[1]

    # Ensure second test sees valid fields cleanly.
    fake_ok = _FakeAnalysisProvider(override_responses=[valid_summary, valid_fields])
    bundle_ok = analyze_masked_document(
        masked_text="1. Rent is Rs. 15,000.",
        masked_clauses=[],
        output_language="en",
        provider=fake_ok,
    )
    assert bundle_ok.summary_status == "ok"
    assert bundle_ok.fields_status == "ok"


def test_analysis_masks_pii_supports_lang_switch_and_enforces_ownership(
    client: TestClient,
) -> None:
    """Fake LLM never sees raw PII, red clauses appear first, and lang=te regenerates."""
    fake_llm = _FakeAnalysisProvider()
    app.dependency_overrides[get_llm] = lambda: fake_llm

    alice = client.post(
        "/api/v1/auth/register",
        json={"email": "alice.ai@example.com", "password": "StrongPassword123"},
    )
    bob = client.post(
        "/api/v1/auth/register",
        json={"email": "bob.ai@example.com", "password": "StrongPassword123"},
    )
    alice_headers = {"Authorization": f"Bearer {alice.json()['access_token']}"}
    bob_headers = {"Authorization": f"Bearer {bob.json()['access_token']}"}

    docx_bytes = (SAMPLES_DIR / "english_rent.docx").read_bytes()
    upload = client.post(
        "/api/v1/documents",
        headers=alice_headers,
        files={
            "file": (
                "english_rent.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload.status_code == 202
    doc_id = upload.json()["document_id"]

    # Every prompt sent to the LLM must be PII-masked.
    for prompt in fake_llm.prompts:
        assert "2345 6789 0123" not in prompt
        assert "ABCDE1234F" not in prompt
        assert "+91 98765 43210" not in prompt
        assert "anitha.rao@example.com" not in prompt

    # English analysis endpoint (red clause sorted first).
    en_res = client.get(f"/api/v1/documents/{doc_id}/analysis?lang=en", headers=alice_headers)
    assert en_res.status_code == 200
    en_data = en_res.json()
    assert en_data["language"] == "en"
    assert en_data["summary_status"] == "ok"
    assert en_data["disclaimer"] == DISCLAIMER_BY_LANG["en"]
    assert en_data["red_clause_count"] == 1
    assert en_data["clauses"][0]["risk_level"] == "red"
    assert any("Rajesh Kumar" in p or "Anitha Rao" in p for p in en_data["summary"]["parties"])

    # Switching language regenerates Telugu output on demand (FR11).
    te_res = client.get(f"/api/v1/documents/{doc_id}/analysis?lang=te", headers=alice_headers)
    assert te_res.status_code == 200
    te_data = te_res.json()
    assert te_data["language"] == "te"
    assert te_data["disclaimer"] == DISCLAIMER_BY_LANG["te"]
    assert te_data["clauses"][0]["risk_level"] == "red"

    # Clauses endpoint returns localized Telugu risk reasons with red first.
    clauses_te = client.get(
        f"/api/v1/documents/{doc_id}/clauses?lang=te&sort=risk",
        headers=alice_headers,
    )
    assert clauses_te.status_code == 200
    assert clauses_te.json()[0]["risk_level"] == "red"

    # User B cannot access User A's analysis or clauses.
    bob_analysis = client.get(f"/api/v1/documents/{doc_id}/analysis", headers=bob_headers)
    bob_clauses = client.get(f"/api/v1/documents/{doc_id}/clauses", headers=bob_headers)
    assert bob_analysis.status_code == 404
    assert bob_clauses.status_code == 404


def test_combined_analysis_uses_single_llm_call_and_returns_deadlines() -> None:
    """Combined prompt returns summary, fields, clause risks, and deadlines in 1 LLM call."""
    payload = {
        "summary": {
            "overview": "Rental agreement with monthly rent Rs. 12,000.",
            "purpose": "Rent a home.",
            "parties": ["[PERSON_1]", "[PERSON_2]"],
            "rights": ["Refundable deposit."],
            "obligations": ["Pay rent on 5th."],
            "amounts": ["Rs. 12,000/month"],
            "penalties": [],
            "dates": ["30 days notice"],
            "confidence_note": "Clear text.",
            "disclaimer": DISCLAIMER_BY_LANG["en"],
        },
        "fields": {
            "document_type": "rent_agreement",
            "parties": ["[PERSON_1]", "[PERSON_2]"],
            "dates": ["30 days notice"],
            "amounts": ["Rs. 12,000/month"],
            "jurisdiction": None,
        },
        "clauses": [
            {
                "clause_no": "1",
                "risk_level": "green",
                "risk_reason": "Standard monthly rent.",
                "summary": "Pay rent every month.",
            }
        ],
        "deadlines": [
            {
                "title": "Termination notice",
                "due_date": None,
                "base_text": "30 days written notice",
                "relative_days": 30,
            }
        ],
    }
    fake = _FakeAnalysisProvider(override_responses=[json.dumps(payload)])
    bundle = analyze_masked_document_combined(
        masked_text="1. Pay Rs. 12,000 monthly. 30 days written notice.",
        masked_clauses=[{"page_no": 1, "clause_no": "1", "text": "Pay Rs. 12,000 monthly."}],
        output_language="en",
        provider=fake,
    )
    assert bundle is not None
    assert len(fake.prompts) == 1
    assert bundle.summary_status == "ok"
    assert bundle.fields.document_type == "rent_agreement"
    assert len(bundle.clause_risks) == 1
    assert bundle.deadlines is not None and bundle.deadlines[0].relative_days == 30
