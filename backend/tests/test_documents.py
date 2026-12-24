"""Tests for document upload validation, ownership isolation, signed URLs, and delete."""

import io
import zipfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.services.ocr import DocumentExtractionResult, ExtractedPage
from app.services.storage import LocalStorageService

PDF_BYTES = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDRfake-png-body"
JPG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"


def _make_docx_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types></Types>")
        archive.writestr("word/document.xml", "<w:document></w:document>")
    return buffer.getvalue()


def _auth_headers(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123"},
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_upload_supported_types_and_job_completes(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PDF, DOCX, JPG, and PNG uploads return 202 and finish the processing job pipeline."""
    monkeypatch.setattr(
        "app.jobs.runner.extract_document_pages",
        lambda file_bytes, filename, language_hint=None, llm_provider=None: (
            DocumentExtractionResult(
                pages=[
                    ExtractedPage(
                        page_no=1,
                        text="1. Sample legal clause for testing.",
                        ocr_confidence=95.0,
                        method="direct_pdf",
                        used_ocr=False,
                    )
                ],
                average_confidence=95.0,
                low_confidence_warning=False,
            )
        ),
    )
    headers = _auth_headers(client, "uploader@example.com")
    samples = [
        ("rent.pdf", PDF_BYTES, "application/pdf"),
        (
            "contract.docx",
            _make_docx_bytes(),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        ("scan.jpg", JPG_BYTES, "image/jpeg"),
        ("photo.png", PNG_BYTES, "image/png"),
    ]

    for filename, content, mime in samples:
        upload = client.post(
            "/api/v1/documents",
            headers=headers,
            files={"file": (filename, content, mime)},
        )
        assert upload.status_code == 202, filename
        payload = upload.json()
        assert payload["document_id"] == payload["id"]
        assert payload["job_id"]

        detail = client.get(f"/api/v1/documents/{payload['document_id']}", headers=headers)
        assert detail.status_code == 200
        doc = detail.json()
        assert doc["status"] == "ready"
        assert doc["latest_job"]["status"] == "completed"
        assert doc["download_url"].startswith("/api/v1/files/")

        downloaded = client.get(doc["download_url"])
        assert downloaded.status_code == 200
        assert downloaded.content == content


def test_upload_rejects_bad_type_spoofed_bytes_and_empty_file(client: TestClient) -> None:
    """Unsupported extensions, spoofed magic bytes, and empty files are rejected."""
    headers = _auth_headers(client, "validator@example.com")

    bad_ext = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("script.exe", b"MZ-fake", "application/octet-stream")},
    )
    assert bad_ext.status_code == 415
    assert bad_ext.json()["error"]["code"] == "UNSUPPORTED_FILE_TYPE"

    spoofed_pdf = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("fake.pdf", b"not really a pdf", "application/pdf")},
    )
    assert spoofed_pdf.status_code == 415
    assert spoofed_pdf.json()["error"]["code"] == "UNSUPPORTED_FILE_TYPE"

    empty_pdf = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert empty_pdf.status_code == 400
    assert empty_pdf.json()["error"]["code"] == "EMPTY_FILE"


def test_upload_rejects_oversized_file(client: TestClient) -> None:
    """Files larger than 15 MB are rejected with 413 FILE_TOO_LARGE."""
    headers = _auth_headers(client, "bigfile@example.com")
    oversized = PDF_BYTES + (b"0" * (15 * 1024 * 1024))

    resp = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("huge.pdf", oversized, "application/pdf")},
    )
    assert resp.status_code == 413
    assert resp.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_ownership_isolation_between_users(client: TestClient) -> None:
    """User A cannot list, read, or delete User B's documents."""
    alice_headers = _auth_headers(client, "alice.owner@example.com")
    bob_headers = _auth_headers(client, "bob.other@example.com")

    upload = client.post(
        "/api/v1/documents",
        headers=alice_headers,
        files={"file": ("private.pdf", PDF_BYTES, "application/pdf")},
    )
    assert upload.status_code == 202
    doc_id = upload.json()["document_id"]

    bob_list = client.get("/api/v1/documents", headers=bob_headers)
    assert bob_list.status_code == 200
    assert bob_list.json() == []

    bob_get = client.get(f"/api/v1/documents/{doc_id}", headers=bob_headers)
    assert bob_get.status_code == 404
    assert bob_get.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"

    bob_delete = client.delete(f"/api/v1/documents/{doc_id}", headers=bob_headers)
    assert bob_delete.status_code == 404
    assert bob_delete.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"

    # Alice still owns and can see her document.
    alice_list = client.get("/api/v1/documents", headers=alice_headers)
    assert alice_list.status_code == 200
    assert len(alice_list.json()) == 1


def test_delete_document_and_tampered_signed_url(
    client: TestClient,
    storage_service: LocalStorageService,
) -> None:
    """Deleting a document removes its DB row and stored file; tampered URLs fail."""
    headers = _auth_headers(client, "cleanup@example.com")
    upload = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("lease.pdf", PDF_BYTES, "application/pdf")},
    )
    doc_id = upload.json()["document_id"]
    detail = client.get(f"/api/v1/documents/{doc_id}", headers=headers).json()

    tampered = detail["download_url"] + "x"
    assert client.get(tampered).status_code == 403

    assert list(storage_service.base_dir.rglob("*.pdf"))
    delete_res = client.delete(f"/api/v1/documents/{doc_id}", headers=headers)
    assert delete_res.status_code == 204
    assert list(storage_service.base_dir.rglob("*.pdf")) == []

    assert client.get(f"/api/v1/documents/{doc_id}", headers=headers).status_code == 404


def test_stale_processing_job_times_out_instead_of_hanging_forever(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    """Jobs stuck running past STALE_JOB_SECONDS transition to failed cleanly."""
    from datetime import UTC, datetime, timedelta

    from app.models import Document, Job

    headers = _auth_headers(client, "stale@example.com")
    upload = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("stuck.pdf", PDF_BYTES, "application/pdf")},
    )
    assert upload.status_code == 202
    doc_id = upload.json()["document_id"]
    job_id = upload.json()["job_id"]

    with db_session_factory() as db:
        doc = db.get(Document, doc_id)
        job = db.get(Job, job_id)
        assert doc is not None and job is not None
        doc.status = "processing"
        job.status = "running"
        job.step = "extracting_text"
        job.updated_at = datetime.now(UTC) - timedelta(minutes=10)
        db.commit()

    detail = client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()
    assert body["status"] == "failed"
    assert body["latest_job"]["status"] == "failed"
    assert "timed out" in (body["latest_job"]["error"] or "").lower()


def test_job_failure_reports_safe_step_and_service_error(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Storage and embedding failures report safe step/service messages without leaking details."""
    from app.services.embeddings import EmbeddingError
    from app.services.storage import StorageError

    def _raise_storage(*args: object, **kwargs: object) -> object:
        del args, kwargs
        raise StorageError("internal-bucket-secret-123")

    monkeypatch.setattr("app.jobs.runner.extract_document_pages", _raise_storage)
    headers = _auth_headers(client, "safeerr@example.com")
    upload = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("err1.pdf", PDF_BYTES, "application/pdf")},
    )
    assert upload.status_code == 202
    doc_id = upload.json()["document_id"]
    detail = client.get(f"/api/v1/documents/{doc_id}", headers=headers).json()
    assert detail["status"] == "failed"
    assert detail["latest_job"]["error"] == "Storage error while reading or saving the document"
    assert "internal-bucket-secret-123" not in (detail["latest_job"]["error"] or "")

    def _raise_embedding(*args: object, **kwargs: object) -> object:
        del args, kwargs
        raise EmbeddingError("Embedding request failed with HTTP 403 secret-key")

    monkeypatch.setattr("app.jobs.runner.extract_document_pages", _raise_embedding)
    upload2 = client.post(
        "/api/v1/documents",
        headers=headers,
        files={"file": ("err2.pdf", PDF_BYTES, "application/pdf")},
    )
    assert upload2.status_code == 202
    doc_id2 = upload2.json()["document_id"]
    detail2 = client.get(f"/api/v1/documents/{doc_id2}", headers=headers).json()
    assert detail2["status"] == "failed"
    assert detail2["latest_job"]["error"] == "Embedding service error while indexing the document"
    assert "secret-key" not in (detail2["latest_job"]["error"] or "")
