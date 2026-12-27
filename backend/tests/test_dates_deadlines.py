"""Tests for date parsing, relative deadlines, base-date resolution, .ics export, and ownership."""

import json
from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from app.services.dates import (
    build_ics_calendar,
    compute_due_date_from_base,
    detect_deadlines,
    parse_absolute_date,
    parse_relative_days,
)
from app.services.llm import LLMProvider, LLMResponse

SAMPLES_DIR = Path(__file__).parent / "samples"


class _FakeDateLLM(LLMProvider):
    provider_name = "fake_dates"
    model_name = "fake-dates-v1"

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.0,
    ) -> LLMResponse:
        del prompt, expect_json, temperature
        return LLMResponse(
            text=json.dumps(
                {
                    "deadlines": [
                        {
                            "title": "Submit written reply",
                            "due_date": None,
                            "base_text": "Reply within 21 days of receiving the demand letter.",
                            "relative_days": 21,
                        }
                    ]
                }
            ),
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


def test_parse_english_and_telugu_dates_and_relative_offsets() -> None:
    """Absolute dates and relative deadlines parse in both English and Telugu."""
    assert parse_absolute_date("15 January 2027") == date(2027, 1, 15)
    assert parse_absolute_date("20 జనవరి 2027") == date(2027, 1, 20)
    assert parse_relative_days("Please reply within 15 days of receipt.") == 15
    assert parse_relative_days("ఈ నోటీసుకు 30 రోజులలోపు సమాధానం ఇవ్వాలి.") == 30
    assert compute_due_date_from_base(date(2027, 1, 1), "within 15 days of receipt") == date(
        2027, 1, 16
    )


def test_detect_deadlines_combines_regex_and_llm() -> None:
    """Detector extracts relative English/Telugu deadlines and merges LLM results."""
    text = (
        "Hearing is scheduled on 10 March 2027.\n"
        "Please reply within 15 days of receipt of this notice.\n"
        "ఈ నోటీసుకు 30 రోజులలోపు స్పందించాలి."
    )
    without_base = detect_deadlines(text, llm_provider=_FakeDateLLM())
    assert any(d.due_date == date(2027, 3, 10) for d in without_base)
    assert any(d.relative_days == 15 and d.needs_base_date for d in without_base)
    assert any(d.relative_days == 30 and d.needs_base_date for d in without_base)
    assert any(d.relative_days == 21 and d.needs_base_date for d in without_base)

    with_base = detect_deadlines(text, base_date=date(2027, 3, 1))
    assert any(d.due_date == date(2027, 3, 16) for d in with_base)
    assert any(d.due_date == date(2027, 3, 31) for d in with_base)


def test_build_ics_calendar_includes_three_alarms() -> None:
    """ICS export conforms to RFC 5545 with 7-day, 1-day, and same-day VALARM entries."""
    ics = build_ics_calendar(
        deadline_id="dl-123",
        title="Reply to legal notice",
        due_date=date(2027, 2, 10),
        description="Reply within 15 days of receipt.",
    )
    assert "BEGIN:VCALENDAR" in ics
    assert "BEGIN:VEVENT" in ics
    assert "DTSTART;VALUE=DATE:20270210" in ics
    assert "TRIGGER:-P7D" in ics
    assert "TRIGGER:-P1D" in ics
    assert "TRIGGER:PT9H" in ics
    assert "END:VCALENDAR" in ics


def test_deadline_endpoints_base_date_confirm_ics_and_ownership(client: TestClient) -> None:
    """Upload detects relative deadline, base_date computes due_date, .ics downloads, isolated."""
    alice = _auth_headers(client, "alice.dl@example.com")
    bob = _auth_headers(client, "bob.dl@example.com")
    pdf_bytes = (SAMPLES_DIR / "english_notice.pdf").read_bytes()

    upload = client.post(
        "/api/v1/documents",
        headers=alice,
        files={"file": ("english_notice.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload.status_code == 202
    doc_id = upload.json()["document_id"]

    dl_list = client.get(f"/api/v1/deadlines?document_id={doc_id}", headers=alice)
    assert dl_list.status_code == 200
    items = dl_list.json()
    assert len(items) >= 1
    relative = next(item for item in items if item["relative_days"] == 15)
    assert relative["needs_base_date"] is True
    assert relative["due_date"] is None

    # Exporting before setting base_date or due_date returns 400.
    unready_ics = client.get(f"/api/v1/deadlines/{relative['id']}/ics", headers=alice)
    assert unready_ics.status_code == 400
    assert unready_ics.json()["error"]["code"] == "BASE_DATE_REQUIRED"

    # Providing base_date computes due_date and confirms the deadline.
    patched = client.patch(
        f"/api/v1/deadlines/{relative['id']}",
        headers=alice,
        json={"base_date": "2027-01-10", "confirmed": True},
    )
    assert patched.status_code == 200
    assert patched.json()["due_date"] == "2027-01-25"
    assert patched.json()["confirmed"] is True
    assert patched.json()["needs_base_date"] is False

    # ICS export now succeeds.
    ics_res = client.get(f"/api/v1/deadlines/{relative['id']}/ics", headers=alice)
    assert ics_res.status_code == 200
    assert "text/calendar" in ics_res.headers["content-type"]
    assert "DTSTART;VALUE=DATE:20270125" in ics_res.text

    # Bob cannot list, patch, or export Alice's deadline.
    assert client.get("/api/v1/deadlines", headers=bob).json() == []
    assert (
        client.patch(
            f"/api/v1/deadlines/{relative['id']}",
            headers=bob,
            json={"confirmed": True},
        ).status_code
        == 404
    )
    assert client.get(f"/api/v1/deadlines/{relative['id']}/ics", headers=bob).status_code == 404

    # Bob cannot delete Alice's deadline.
    assert client.delete(f"/api/v1/deadlines/{relative['id']}", headers=bob).status_code == 404

    # Alice can clear the due date without deleting the deadline.
    cleared = client.patch(
        f"/api/v1/deadlines/{relative['id']}",
        headers=alice,
        json={"clear_due_date": True},
    )
    assert cleared.status_code == 200
    assert cleared.json()["due_date"] is None
    assert cleared.json()["confirmed"] is False

    # Alice can delete her own deadline.
    deleted = client.delete(f"/api/v1/deadlines/{relative['id']}", headers=alice)
    assert deleted.status_code == 204
    remaining_ids = [item["id"] for item in client.get("/api/v1/deadlines", headers=alice).json()]
    assert relative["id"] not in remaining_ids
