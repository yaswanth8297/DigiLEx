"""Pydantic schemas for document upload, listing, detail, update, and deletion."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

DocumentLanguage = Literal["en", "te", "hi", "sa"]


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


class DocumentUpdateRequest(BaseModel):
    """User corrections allowed on document metadata (FR5 language override)."""

    title: str | None = None
    language: DocumentLanguage | None = None
    doc_type: str | None = None


class DocumentListItem(BaseModel):
    """Document summary item returned by GET /api/v1/documents."""

    id: str
    title: str
    doc_type: str | None = None
    language: str
    case_id: str | None = None
    status: str
    ocr_confidence: float | None = None
    ocr_warning: bool = False
    created_at: datetime
    latest_job: JobSummary | None = None


class DocumentDetailResponse(DocumentListItem):
    """Full document metadata including a short-lived signed file URL."""

    download_url: str
