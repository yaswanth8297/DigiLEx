"""Grounded RAG chat orchestration with strict citation verification (FR9, FR10)."""

from typing import Any

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import Chat, Document, Message, User
from app.schemas.analysis import DISCLAIMER_BY_LANG, OutputLanguage
from app.schemas.chat import ChatAnswerResponse, CitationSource
from app.services.analysis import extract_json_payload, get_pii_mapping, normalize_output_language
from app.services.embeddings import EmbeddingProvider
from app.services.llm import LLMProvider
from app.services.pii import mask_pii, restore_pii
from app.services.prompts import load_prompt
from app.services.rag import RetrievedPassage, retrieve_hybrid_passages

NOT_FOUND_BY_LANG: dict[str, str] = {
    "en": "I could not find this in the document.",
    "te": "ఈ సమాచారం పత్రంలో కనిపించలేదు.",
}
_LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "te": "Telugu (తెలుగు)",
}


class _ChatLLMOutput(BaseModel):
    found: bool
    answer: str
    cited_source_ids: list[str] = Field(default_factory=list)


def _format_sources_for_prompt(
    passages: list[RetrievedPassage],
    pii_mapping: dict[str, str],
) -> tuple[str, dict[str, str]]:
    lines: list[str] = []
    updated_map = dict(pii_mapping)
    for passage in passages:
        masked = mask_pii(passage.text, existing_mapping=updated_map)
        updated_map = masked.mapping
        if passage.kind == "document_clause":
            label = f"Document page {passage.page_no}, clause {passage.clause_no}"
        else:
            label = f"Law: {passage.law_name}, {passage.section}"
        lines.append(f"[{passage.source_id}] ({label})\n{masked.masked_text}")
    return "\n\n".join(lines), updated_map


def _passage_to_citation(passage: RetrievedPassage) -> CitationSource:
    excerpt = passage.text.strip()
    if len(excerpt) > 280:
        excerpt = excerpt[:277].rstrip() + "..."
    return CitationSource(
        source_id=passage.source_id,
        kind="document_clause" if passage.kind == "document_clause" else "law_chunk",
        document_id=passage.document_id,
        page_no=passage.page_no,
        clause_no=passage.clause_no,
        law_name=passage.law_name,
        section=passage.section,
        source_url=passage.source_url,
        excerpt=excerpt,
        score=passage.score,
    )


def verify_citations(
    cited_ids: list[str],
    passages: list[RetrievedPassage],
) -> tuple[list[CitationSource], bool]:
    """Keep only cited IDs that exist in the retrieved set; flag dropped IDs."""
    by_id = {p.source_id.upper(): p for p in passages}
    seen: set[str] = set()
    verified: list[CitationSource] = []
    dropped = False

    for raw_id in cited_ids:
        normalized = str(raw_id).strip().strip("[]").upper()
        if normalized in by_id:
            if normalized not in seen:
                seen.add(normalized)
                verified.append(_passage_to_citation(by_id[normalized]))
        else:
            dropped = True

    return verified, dropped


def get_or_create_chat(db: Session, document: Document, user: User) -> Chat:
    """Return the user's latest chat thread for a document, creating one if absent."""
    chat = db.scalar(
        select(Chat)
        .where(Chat.document_id == document.id, Chat.user_id == user.id)
        .order_by(desc(Chat.created_at))
        .limit(1)
    )
    if chat is not None:
        return chat
    chat = Chat(document_id=document.id, user_id=user.id)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


def answer_document_question(
    db: Session,
    document: Document,
    user: User,
    question: str,
    llm_provider: LLMProvider,
    embedding_provider: EmbeddingProvider,
    requested_lang: str | None = None,
    top_k: int = 6,
    min_similarity: float = 0.12,
) -> ChatAnswerResponse:
    """Mask question, run hybrid RAG, enforce citation verification, and persist messages."""
    output_lang: OutputLanguage = normalize_output_language(requested_lang, fallback=user.language)
    not_found_text = NOT_FOUND_BY_LANG[output_lang]
    disclaimer = DISCLAIMER_BY_LANG[output_lang]

    pii_mapping = get_pii_mapping(db, document.id)
    masked_q = mask_pii(question.strip(), existing_mapping=pii_mapping)
    pii_mapping = masked_q.mapping

    chat = get_or_create_chat(db, document, user)
    user_message = Message(
        chat_id=chat.id,
        role="user",
        text=question.strip(),
        language=output_lang,
        sources_json=None,
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    retrieval = retrieve_hybrid_passages(
        db=db,
        document_id=document.id,
        masked_query=masked_q.masked_text,
        embedding_provider=embedding_provider,
        top_k=top_k,
        min_similarity=min_similarity,
    )

    if retrieval.weak_retrieval or not retrieval.passages:
        assistant_message = Message(
            chat_id=chat.id,
            role="assistant",
            text=not_found_text,
            language=output_lang,
            sources_json=[],
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        return ChatAnswerResponse(
            chat_id=chat.id,
            message_id=assistant_message.id,
            question_message_id=user_message.id,
            answer=not_found_text,
            found=False,
            weak_retrieval=True,
            unverified_citations_dropped=False,
            language=output_lang,
            citations=[],
            disclaimer=disclaimer,
        )

    formatted_sources, pii_mapping = _format_sources_for_prompt(retrieval.passages, pii_mapping)
    prompt = load_prompt("chat").format(
        output_language_name=_LANGUAGE_NAMES[output_lang],
        not_found_text=not_found_text,
        formatted_sources=formatted_sources,
        masked_question=masked_q.masked_text,
    )

    llm_response = llm_provider.generate_text(prompt, expect_json=True, temperature=0.1)
    try:
        raw_obj: Any = extract_json_payload(llm_response.text)
        parsed = _ChatLLMOutput.model_validate(raw_obj)
    except (ValueError, ValidationError):
        parsed = _ChatLLMOutput(found=False, answer=not_found_text, cited_source_ids=[])

    citations, dropped = verify_citations(parsed.cited_source_ids, retrieval.passages)
    if parsed.found and citations:
        final_found = True
        final_answer = restore_pii(parsed.answer.strip(), pii_mapping)
    else:
        final_found = False
        final_answer = not_found_text
        citations = []

    assistant_message = Message(
        chat_id=chat.id,
        role="assistant",
        text=final_answer,
        language=output_lang,
        sources_json=[c.model_dump() for c in citations],
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    return ChatAnswerResponse(
        chat_id=chat.id,
        message_id=assistant_message.id,
        question_message_id=user_message.id,
        answer=final_answer,
        found=final_found,
        weak_retrieval=False,
        unverified_citations_dropped=dropped,
        language=output_lang,
        citations=citations,
        disclaimer=disclaimer,
    )
