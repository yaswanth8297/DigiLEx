"""Pydantic schemas for cited Q&A chat and answer feedback (FR9, FR10)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.analysis import OutputLanguage

FeedbackRating = Literal["up", "down", "report"]


class CitationSource(BaseModel):
    """Verified source passage cited by a chat answer."""

    source_id: str
    kind: Literal["document_clause", "law_chunk"]
    document_id: str | None = None
    document_title: str | None = None
    page_no: int | None = None
    clause_no: str | None = None
    law_name: str | None = None
    section: str | None = None
    source_url: str | None = None
    excerpt: str
    score: float = 0.0


class ChatRequest(BaseModel):
    """Question submitted to POST /api/v1/documents/{document_id}/chat."""

    question: str = Field(min_length=2, max_length=1000)
    lang: OutputLanguage | None = None


class ChatAnswerResponse(BaseModel):
    """Cited chat answer returned and saved to history."""

    chat_id: str
    message_id: str
    question_message_id: str
    answer: str
    found: bool
    weak_retrieval: bool = False
    unverified_citations_dropped: bool = False
    language: OutputLanguage
    citations: list[CitationSource] = Field(default_factory=list)
    disclaimer: str


class ChatMessageResponse(BaseModel):
    """Saved message row returned by GET /api/v1/documents/{document_id}/chat."""

    id: str
    role: Literal["user", "assistant"]
    text: str
    language: str
    sources: list[CitationSource] = Field(default_factory=list)
    feedback: str | None = None


class ChatHistoryResponse(BaseModel):
    """Saved conversation history for one document."""

    chat_id: str | None = None
    document_id: str
    created_at: datetime | None = None
    messages: list[ChatMessageResponse] = Field(default_factory=list)


class FeedbackRequest(BaseModel):
    """Thumbs up, thumbs down, or report submission for an assistant message."""

    rating: FeedbackRating
    reason: str | None = Field(default=None, max_length=24)


class FeedbackResponse(BaseModel):
    """Confirmation returned by POST /api/v1/messages/{message_id}/feedback."""

    message_id: str
    feedback: str
