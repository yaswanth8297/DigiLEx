"""Pydantic schemas for AI analysis, structured extraction, and clause risks (FR6-FR8, FR11)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

OutputLanguage = Literal["en", "te"]
ReadingLevel = Literal["simple", "detailed"]
RiskLevel = Literal["green", "yellow", "red"]
SectionStatus = Literal["ok", "partial"]

DISCLAIMER_BY_LANG: dict[str, str] = {
    "en": "This is information, not legal advice.",
    "te": "ఇది కేవలం సమాచారం మాత్రమే, న్యాయ సలహా కాదు.",
}


class DocumentSummary(BaseModel):
    """Plain-language summary schema validated against LLM output (FR6)."""

    overview: str = ""
    purpose: str = ""
    parties: list[str] = Field(default_factory=list)
    rights: list[str] = Field(default_factory=list)
    obligations: list[str] = Field(default_factory=list)
    amounts: list[str] = Field(default_factory=list)
    penalties: list[str] = Field(default_factory=list)
    dates: list[str] = Field(default_factory=list)
    confidence_note: str = ""
    disclaimer: str = DISCLAIMER_BY_LANG["en"]


class StructuredFields(BaseModel):
    """Structured legal document metadata validated against LLM output (FR7)."""

    document_type: str = "other"
    parties: list[str] = Field(default_factory=list)
    dates: list[str] = Field(default_factory=list)
    amounts: list[str] = Field(default_factory=list)
    jurisdiction: str | None = None


class ClauseRiskItem(BaseModel):
    """Per-clause risk classification returned by the LLM (FR8)."""

    clause_no: str
    risk_level: RiskLevel
    risk_reason: str
    summary: str = ""


class ClauseRiskList(BaseModel):
    """Wrapper schema for validating clause risk JSON responses."""

    clauses: list[ClauseRiskItem] = Field(default_factory=list)


class ClauseResponse(BaseModel):
    """API response item for GET /api/v1/documents/{id}/clauses."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    page_no: int
    clause_no: str
    text: str
    risk_level: RiskLevel | None = None
    risk_reason: str | None = None
    summary: str | None = None


class AnalysisResponse(BaseModel):
    """API response for GET /api/v1/documents/{id}/analysis?lang=."""

    document_id: str
    language: OutputLanguage
    model: str
    created_at: datetime
    summary_status: SectionStatus = "ok"
    fields_status: SectionStatus = "ok"
    risks_status: SectionStatus = "ok"
    summary: DocumentSummary
    fields: StructuredFields
    clauses: list[ClauseResponse] = Field(default_factory=list)
    red_clause_count: int = 0
    yellow_clause_count: int = 0
    green_clause_count: int = 0
    disclaimer: str
