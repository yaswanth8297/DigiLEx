"""Cited RAG Q&A chat and answer feedback endpoints (FR9, FR10)."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_embeddings, get_llm
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import ai_rate_limiter
from app.models import Chat, Document, Message, User
from app.schemas.chat import (
    ChatAnswerResponse,
    ChatHistoryResponse,
    ChatMessageResponse,
    ChatRequest,
    CitationSource,
    FeedbackRequest,
    FeedbackResponse,
)
from app.services.chat import answer_document_question
from app.services.embeddings import EmbeddingProvider
from app.services.llm import LLMError, LLMProvider

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])


def _get_owned_document(db: Session, document_id: str, user_id: str) -> Document:
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.user_id == user_id)
    )
    if document is None:
        raise AppError(status_code=404, code="DOCUMENT_NOT_FOUND", message="Document not found")
    return document


@router.post("/documents/{document_id}/chat", response_model=ChatAnswerResponse)
def ask_document(
    document_id: str,
    payload: ChatRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
    embedding_provider: Annotated[EmbeddingProvider, Depends(get_embeddings)],
) -> ChatAnswerResponse:
    """Answer a question strictly from retrieved document and law passages with citations."""
    allowed, retry_after = ai_rate_limiter.check_and_record(
        key=f"ai:{current_user.id}",
        limit=settings.ai_rate_limit_per_minute,
        window_seconds=60.0,
    )
    if not allowed:
        raise AppError(
            status_code=429,
            code="RATE_LIMITED",
            message=f"Too many AI requests. Please retry in {retry_after} seconds.",
        )
    document = _get_owned_document(db, document_id, current_user.id)
    if not llm_provider.is_enabled:
        raise AppError(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message="Chat is not available because no LLM provider is configured",
        )

    try:
        return answer_document_question(
            db=db,
            document=document,
            user=current_user,
            question=payload.question,
            llm_provider=llm_provider,
            embedding_provider=embedding_provider,
            requested_lang=payload.lang,
            top_k=settings.rag_top_k,
            min_similarity=settings.rag_min_similarity,
        )
    except LLMError as exc:
        logger.error("Chat LLM call failed: %s", type(exc).__name__)
        raise AppError(
            status_code=502,
            code="LLM_ERROR",
            message="Could not answer your question right now. Please retry shortly.",
        ) from exc


@router.get("/documents/{document_id}/chat", response_model=ChatHistoryResponse)
def get_document_chat_history(
    document_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatHistoryResponse:
    """Load saved chat history and sources for an owned document."""
    document = _get_owned_document(db, document_id, current_user.id)
    chat = db.scalar(
        select(Chat)
        .where(Chat.document_id == document.id, Chat.user_id == current_user.id)
        .order_by(desc(Chat.created_at))
        .limit(1)
    )
    if chat is None:
        return ChatHistoryResponse(document_id=document.id, messages=[])

    rows = list(
        db.scalars(
            select(Message)
            .where(Message.chat_id == chat.id)
            .order_by(asc(Message.created_at), asc(Message.id))
        ).all()
    )
    messages = [
        ChatMessageResponse(
            id=row.id,
            role="user" if row.role == "user" else "assistant",
            text=row.text,
            language=row.language,
            sources=[
                CitationSource.model_validate(src)
                for src in (row.sources_json or [])
                if isinstance(src, dict)
            ],
            feedback=row.feedback,
        )
        for row in rows
    ]
    return ChatHistoryResponse(
        chat_id=chat.id,
        document_id=document.id,
        created_at=chat.created_at,
        messages=messages,
    )


@router.post("/messages/{message_id}/feedback", response_model=FeedbackResponse)
def submit_message_feedback(
    message_id: str,
    payload: FeedbackRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> FeedbackResponse:
    """Record thumbs up, thumbs down, or report feedback for an owned message."""
    row = db.execute(
        select(Message)
        .join(Chat, Chat.id == Message.chat_id)
        .where(Message.id == message_id, Chat.user_id == current_user.id)
    ).scalar_one_or_none()
    if row is None:
        raise AppError(status_code=404, code="MESSAGE_NOT_FOUND", message="Message not found")

    if payload.rating == "report" and payload.reason and payload.reason.strip():
        stored_feedback = f"report:{payload.reason.strip()}"[:32]
    else:
        stored_feedback = payload.rating

    row.feedback = stored_feedback
    db.add(row)
    db.commit()
    return FeedbackResponse(message_id=row.id, feedback=stored_feedback)
