"""Export all SQLAlchemy ORM models so Alembic metadata includes every table."""

from app.models.entities import (
    EMBEDDING_DIMENSIONS,
    Analysis,
    Chat,
    Clause,
    ContentItem,
    Deadline,
    Document,
    DocumentPage,
    DocumentPiiMap,
    Job,
    LawChunk,
    Message,
    User,
)

__all__ = [
    "EMBEDDING_DIMENSIONS",
    "Analysis",
    "Chat",
    "Clause",
    "ContentItem",
    "Deadline",
    "Document",
    "DocumentPage",
    "DocumentPiiMap",
    "Job",
    "LawChunk",
    "Message",
    "User",
]
