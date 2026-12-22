"""Tests for document comparison (FR24), case timeline (FR25), and Devanagari FR5."""

from datetime import UTC, date, datetime
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.database import get_db
from app.main import create_app
from app.models import Clause, Deadline, Document
from app.services.language import detect_language_and_script
from app.services.llm import LLMProvider, LLMResponse


class _FakeCompareLLM(LLMProvider):
    is_enabled = True
    provider_name = "fake"
    model_name = "fake-compare-v1"

    def __init__(self, response_text: str) -> None:
        self._response_text = response_text
        self.last_prompt = ""

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        return None

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        self.last_prompt = prompt
        return LLMResponse(
            text=self._response_text,
            provider=self.provider_name,
            model=self.model_name,
            prompt_tokens=10,
            completion_tokens=20,
            total_tokens=30,
            estimated_cost_usd=0.0,
        )


def _setup_test_app(fake_llm: LLMProvider | None = None):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    from app.core.database import Base

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    app = create_app()

    def _override_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    if fake_llm is not None:
        from app.api.deps import get_llm

        app.dependency_overrides[get_llm] = lambda: fake_llm

    _ = Settings()
    return app, factory


def _register_and_headers(client: TestClient, email: str) -> tuple[str, dict[str, str]]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123!", "language": "en"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return res.json()["user"]["id"], {"Authorization": f"Bearer {token}"}


def _seed_doc_with_clauses(
    db: Session,
    user_id: str,
    title: str,
    clauses: list[tuple[str, str]],
    *,
    case_id: str | None = None,
    created_at: datetime | None = None,
    doc_type: str | None = "rent_agreement",
) -> Document:
    doc = Document(
        id=str(uuid4()),
        user_id=user_id,
        title=title,
        doc_type=doc_type,
        language="en",
        case_id=case_id,
        file_path=f"users/{user_id}/{uuid4()}.pdf",
        status="ready",
        created_at=created_at or datetime(2026, 12, 1, tzinfo=UTC),
    )
    db.add(doc)
    db.flush()
    for idx, (clause_no, text) in enumerate(clauses, start=1):
        db.add(
            Clause(
                id=str(uuid4()),
                document_id=doc.id,
                page_no=1,
                clause_no=clause_no,
                text=text,
                risk_level="green" if idx == 1 else "yellow",
            )
        )
    db.commit()
    db.refresh(doc)
    return doc


def test_compare_documents_added_removed_changed_and_ownership() -> None:
    fake_json = (
        '{"summaries": ['
        '{"index": 0, "summary": "Monthly rent increased from 10000 to 12000.",'
        ' "risk_level": "red"},'
        '{"index": 1, "summary": "Late fee clause was added.", "risk_level": "red"}'
        "]}"
    )
    fake_llm = _FakeCompareLLM(fake_json)
    app, factory = _setup_test_app(fake_llm=fake_llm)
    client = TestClient(app)

    user_a_id, headers_a = _register_and_headers(client, "comp-a@example.com")
    _user_b_id, headers_b = _register_and_headers(client, "comp-b@example.com")

    with factory() as db:
        doc_a = _seed_doc_with_clauses(
            db,
            user_a_id,
            "Rent v1",
            [
                ("1", "Parties: Tenant agrees to pay Rs 10000 per month."),
                ("2", "Notice: Either party may give 30 days notice."),
            ],
        )
        doc_b = _seed_doc_with_clauses(
            db,
            user_a_id,
            "Rent v2",
            [
                ("1", "Parties: Tenant agrees to pay Rs 12000 per month."),
                ("2", "Notice: Either party may give 30 days notice."),
                ("3", "Penalty: Late fee of Rs 500 per day applies."),
            ],
        )

    # Same document rejected
    same = client.post(
        "/api/v1/compare",
        json={"document_a_id": doc_a.id, "document_b_id": doc_a.id},
        headers=headers_a,
    )
    assert same.status_code == 400
    assert same.json()["error"]["code"] == "SAME_DOCUMENT"

    # Cross-user rejected
    forbidden = client.post(
        "/api/v1/compare",
        json={"document_a_id": doc_a.id, "document_b_id": doc_b.id},
        headers=headers_b,
    )
    assert forbidden.status_code == 404
    assert forbidden.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"

    # Owner gets structured diff with LLM plain-language summaries
    ok = client.post(
        "/api/v1/compare",
        json={"document_a_id": doc_a.id, "document_b_id": doc_b.id, "lang": "en"},
        headers=headers_a,
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["changed_count"] == 1
    assert body["added_count"] == 1
    assert body["removed_count"] == 0
    assert "information, not legal advice" in body["disclaimer"].lower()
    assert body["changes"][0]["change_type"] == "changed"
    assert body["changes"][0]["risk_level"] == "red"
    assert body["changes"][1]["change_type"] == "added"
    assert "12000" in body["changes"][0]["summary"]


def test_compare_falls_back_deterministically_on_invalid_llm_json() -> None:
    fake_llm = _FakeCompareLLM("not json at all")
    app, factory = _setup_test_app(fake_llm=fake_llm)
    client = TestClient(app)

    user_id, headers = _register_and_headers(client, "fallback@example.com")
    with factory() as db:
        doc_a = _seed_doc_with_clauses(
            db,
            user_id,
            "Notice A",
            [("1", "Reply within 15 days."), ("2", "Old removed clause.")],
        )
        doc_b = _seed_doc_with_clauses(
            db,
            user_id,
            "Notice B",
            [("1", "Reply within 15 days.")],
        )

    res = client.post(
        "/api/v1/compare",
        json={"document_a_id": doc_a.id, "document_b_id": doc_b.id, "lang": "en"},
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["removed_count"] == 1
    assert body["model"] == "deterministic-diff-v1"
    assert body["changes"][0]["change_type"] == "removed"


def test_case_timeline_orders_events_and_isolates_users() -> None:
    app, factory = _setup_test_app()
    client = TestClient(app)

    user_a_id, headers_a = _register_and_headers(client, "tl-a@example.com")
    _user_b_id, headers_b = _register_and_headers(client, "tl-b@example.com")

    with factory() as db:
        doc1 = _seed_doc_with_clauses(
            db,
            user_a_id,
            "Initial Rent Agreement",
            [("1", "Rent agreement text.")],
            case_id="Flat-402",
            created_at=datetime(2026, 10, 1, tzinfo=UTC),
        )
        doc2 = _seed_doc_with_clauses(
            db,
            user_a_id,
            "Legal Notice Received",
            [("1", "Notice text.")],
            case_id="flat-402",
            created_at=datetime(2026, 11, 10, tzinfo=UTC),
            doc_type="legal_notice",
        )
        db.add(
            Deadline(
                id=str(uuid4()),
                document_id=doc2.id,
                title="Reply deadline",
                due_date=date(2026, 11, 25),
                base_text="Reply by 25 Nov 2026",
                confirmed=True,
                reminder_sent=False,
            )
        )
        db.add(
            Deadline(
                id=str(uuid4()),
                document_id=doc1.id,
                title="Relative renewal",
                due_date=None,
                base_text="within 30 days of notice",
                confirmed=False,
                reminder_sent=False,
            )
        )
        db.commit()

    # User B cannot see User A's case timeline
    other = client.get("/api/v1/cases/Flat-402/timeline", headers=headers_b)
    assert other.status_code == 404
    assert other.json()["error"]["code"] == "CASE_NOT_FOUND"

    res = client.get("/api/v1/cases/Flat-402/timeline", headers=headers_a)
    assert res.status_code == 200
    body = res.json()
    assert body["document_count"] == 2
    dates = [e["date"] for e in body["events"]]
    assert dates == ["2026-10-01", "2026-11-10", "2026-11-25"]
    assert len(body["undated_events"]) == 1
    assert body["undated_events"][0]["needs_base_date"] is True


def test_devanagari_sanskrit_detection_and_tesseract_langs() -> None:
    sanskrit = "अत्र सर्वेषाम् नियमानाम् पालनम् अनिवार्यम् अस्ति तथा च न्यायः भवेत्।"
    result = detect_language_and_script(sanskrit)
    assert result.script == "devanagari"
    assert result.language == "sa"
    assert "san" in result.tesseract_langs

    hindi = "यह अनुबंध किराएदार और मकान मालिक के बीच है।"
    hi_result = detect_language_and_script(hindi)
    assert hi_result.script == "devanagari"
    assert hi_result.language == "hi"
    assert "hin" in hi_result.tesseract_langs
