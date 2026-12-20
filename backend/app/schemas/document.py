"""Pydantic schemas for document upload, listing, detail, and deletion."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class JobSummary(BaseModel):
    """Status snapshot for a document processing job."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    step: str
    status: str
    error: str | None = None
    updated_at: datetime


class DocumentUploadResponse(BaseModel):
    """HTTP 202 response returned after uploading a document."""

    id: str
    document_id: str
    job_id: str
    title: str
    status: str


class DocumentListItem(BaseModel):
    """Document summary item returned by GET /api/v1/documents."""

    id: str
    title: str
    doc_type: str | None = None
    language: str
    case_id: str | None = None
    status: str
    ocr_confidence: float | None = None
    created_at: datetime
    latest_job: JobSummary | None = None


class DocumentDetailResponse(DocumentListItem):
    """Full document metadata including a short-lived signed file URL."""

    download_url: str
