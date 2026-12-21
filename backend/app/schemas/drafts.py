"""Pydantic schemas for template-based draft generation (FR20)."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.analysis import OutputLanguage

DraftTemplateId = Literal["reply_to_notice", "rti_application", "complaint_letter"]


class DraftQuestion(BaseModel):
    """Guided prompt question shown for a draft template."""

    key: str
    label: str
    required: bool = True


class DraftTemplateInfo(BaseModel):
    """Metadata and guided questions for one draft template."""

    id: DraftTemplateId
    title: str
    description: str
    questions: list[DraftQuestion]


class DraftRequest(BaseModel):
    """Input payload for POST /api/v1/drafts."""

    template: DraftTemplateId
    answers: dict[str, str] = Field(default_factory=dict)
    lang: OutputLanguage | None = None


class DraftResponse(BaseModel):
    """Editable generated draft with mandatory disclaimer."""

    template: DraftTemplateId
    language: OutputLanguage
    title: str
    draft_text: str
    disclaimer: str
    needs_lawyer_review: bool = True
    model: str
