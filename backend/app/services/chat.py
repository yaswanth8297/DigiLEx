"""Grounded RAG chat orchestration with strict citation verification (FR9, FR10)."""

import logging
import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import Case, Chat, Clause, Document, Message, User
from app.schemas.analysis import DISCLAIMER_BY_LANG, OutputLanguage
from app.schemas.chat import ChatAnswerResponse, CitationSource
from app.schemas.lawyer import CaseChatAnswerResponse
from app.services.analysis import extract_json_payload, get_pii_mapping, normalize_output_language
from app.services.embeddings import EmbeddingProvider
from app.services.language import detect_language_and_script
from app.services.llm import LLMProvider
from app.services.llm_usage import llm_usage_context
from app.services.pii import mask_pii, restore_pii
from app.services.prompts import load_prompt
from app.services.rag import (
    RetrievedPassage,
    retrieve_case_hybrid_passages,
    retrieve_hybrid_passages,
)

logger = logging.getLogger(__name__)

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


_DOC_LANG_TO_SCRIPT: dict[str, str] = {
    "en": "latin",
    "te": "telugu",
    "hi": "devanagari",
    "sa": "devanagari",
}

_OVERVIEW_EN_RE = re.compile(
    r"\b(?:"
    r"what(?:'s|s|\s+is|\s+are)?\s+(?:this|the)\s+"
    r"(?:document|agreement|contract|notice|deed|letter|pdf|file|paper|lease)\s+"
    r"(?:about|saying|for)"
    r"|what(?:'s|s|\s+is)?\s+(?:it|this)\s+about"
    r"|what\s+does\s+(?:this|the)\s+"
    r"(?:document|agreement|contract|notice|deed|letter|pdf|file|paper|lease)\s+say"
    r"|summari[sz]e(?:\s+(?:this|the)\s+\w+)?"
    r"|give\s+(?:me\s+)?(?:an?\s+)?(?:(?:quick|short|brief|simple|plain)\s+)?(?:overview|summary|gist)"
    r"|explain\s+(?:this|the)\s+"
    r"(?:document|agreement|contract|notice|deed|letter|pdf|file|paper|lease)"
    r"|tl;?dr"
    r")\b",
    re.IGNORECASE,
)
_OVERVIEW_TE_MARKERS: tuple[str, ...] = (
    "సారాంశం",
    "దేని గురించి",
    "ఈ పత్రం గురించి",
    "ఈ ఒప్పందం గురించి",
    "క్లుప్తంగా వివరించండి",
)


def is_overview_query(question: str) -> bool:
    """Return True for broad summary/overview questions that need top document clauses."""
    text = question.strip()
    if not text:
        return False
    if _OVERVIEW_EN_RE.search(text):
        return True
    return any(marker in text for marker in _OVERVIEW_TE_MARKERS)


def _clause_sort_key(clause: Clause) -> tuple[int, tuple[int, ...], str]:
    nums = tuple(int(part) for part in re.findall(r"\d+", clause.clause_no))
    return (clause.page_no, nums, clause.clause_no)


def _is_cross_script_query(question: str, document_language: str | None) -> bool:
    """Return True when question script differs from the stored document script."""
    doc_script = _DOC_LANG_TO_SCRIPT.get((document_language or "").strip().lower())
    if not doc_script:
        return False
    detected = detect_language_and_script(question)
    if detected.confidence == 0.0:
        return False
    return detected.script != doc_script


def _load_document_clause_passages(
    db: Session,
    document_id: str,
    limit: int,
) -> list[RetrievedPassage]:
    """Load ordered clauses from the owned document for cross-script grounded chat."""
    clauses = list(
        db.scalars(select(Clause).where(Clause.document_id == document_id)).all()
    )
    clauses.sort(key=_clause_sort_key)
    selected = clauses[: max(1, limit)]
    return [
        RetrievedPassage(
            source_id=f"S{index}",
            kind="document_clause",
            text=clause.text,
            score=1.0,
            vector_score=0.0,
            lexical_overlap=0.0,
            document_id=clause.document_id,
            page_no=clause.page_no,
            clause_no=clause.clause_no,
        )
        for index, clause in enumerate(selected, start=1)
    ]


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
            title_prefix = f"{passage.document_title}, " if passage.document_title else "Document "
            label = f"{title_prefix}page {passage.page_no}, clause {passage.clause_no}"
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
        document_title=passage.document_title,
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

    # Local hash embeddings cannot align tokens across scripts (e.g. English question
    # on a Telugu PDF), and broad overview questions ("what is this agreement about")
    # rarely match clause vocabulary lexically. In either case, pass ordered document
    # clauses straight to the grounded LLM so it still answers strictly with citations
    # (and abstains honestly if the answer is absent).
    passages = retrieval.passages
    weak_retrieval = retrieval.weak_retrieval
    is_local_embedder = getattr(embedding_provider, "model_name", "").startswith("local-hash")
    should_use_doc_clauses = is_overview_query(masked_q.masked_text) or (
        is_local_embedder and _is_cross_script_query(masked_q.masked_text, document.language)
    )
    if should_use_doc_clauses:
        doc_clause_count = sum(1 for p in passages if p.kind == "document_clause")
        if weak_retrieval or doc_clause_count < 2:
            doc_passages = _load_document_clause_passages(db, document.id, limit=top_k)
            if doc_passages:
                passages = doc_passages
                weak_retrieval = False

    if weak_retrieval or not passages:
        logger.warning(
            "chat_weak_retrieval document_id=%s lang=%s passages=%d",
            document.id,
            output_lang,
            len(passages),
        )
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

    formatted_sources, pii_mapping = _format_sources_for_prompt(passages, pii_mapping)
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
    except (ValueError, ValidationError) as exc:
        logger.warning(
            "chat_llm_parse_failed document_id=%s error=%s",
            document.id,
            type(exc).__name__,
        )
        parsed = _ChatLLMOutput(found=False, answer=not_found_text, cited_source_ids=[])

    citations, dropped = verify_citations(parsed.cited_source_ids, passages)
    if parsed.found and citations:
        final_found = True
        final_answer = restore_pii(parsed.answer.strip(), pii_mapping)
    else:
        if parsed.found and not citations:
            logger.warning(
                "chat_citations_dropped document_id=%s dropped=%s",
                document.id,
                dropped,
            )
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


CASE_NOT_FOUND_BY_LANG: dict[str, str] = {
    "en": "I could not find relevant information in the case documents.",
    "te": "కేసు పత్రాలలో ఈ ప్రశ్నకు సంబంధించిన సమాచారం కనిపించలేదు.",
}


def answer_case_question(
    db: Session,
    case: Case,
    user: User,
    question: str,
    llm_provider: LLMProvider,
    embedding_provider: EmbeddingProvider,
    requested_lang: str | None = None,
    top_k: int = 6,
    min_similarity: float = 0.12,
) -> CaseChatAnswerResponse:
    """Answer a lawyer question across all documents in a case plus law corpus (L6)."""
    output_lang: OutputLanguage = normalize_output_language(requested_lang, fallback=user.language)
    not_found_text = CASE_NOT_FOUND_BY_LANG[output_lang]
    disclaimer = DISCLAIMER_BY_LANG[output_lang]

    docs = list(
        db.scalars(
            select(Document).where(
                Document.user_id == user.id,
                Document.case_ref == case.id,
            )
        ).all()
    )
    doc_ids = [d.id for d in docs]
    doc_titles = {d.id: d.title for d in docs}

    if not docs:
        return CaseChatAnswerResponse(
            chat_id=None,
            case_id=case.id,
            message_id=None,
            question_message_id=None,
            answer=not_found_text,
            found=False,
            weak_retrieval=True,
            unverified_citations_dropped=False,
            language=output_lang,
            citations=[],
            disclaimer=disclaimer,
        )

    combined_map: dict[str, str] = {}
    for doc in docs:
        combined_map.update(get_pii_mapping(db, doc.id))

    masked_q = mask_pii(question.strip(), existing_mapping=combined_map)
    combined_map = masked_q.mapping

    # Anchor the case chat thread to the case's primary document (FK requirement on chats)
    # while stamping every saved Message row with case_id for case-level retrieval.
    chat = get_or_create_chat(db, docs[0], user)
    user_message = Message(
        chat_id=chat.id,
        case_id=case.id,
        role="user",
        text=question.strip(),
        language=output_lang,
        sources_json=None,
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    retrieval = retrieve_case_hybrid_passages(
        db=db,
        document_ids=doc_ids,
        doc_titles=doc_titles,
        masked_query=masked_q.masked_text,
        embedding_provider=embedding_provider,
        top_k=top_k,
        min_similarity=min_similarity,
    )
    passages = retrieval.passages
    if retrieval.weak_retrieval or not passages:
        logger.warning(
            "case_chat_weak_retrieval case_id=%s lang=%s passages=%d",
            case.id,
            output_lang,
            len(passages),
        )
        assistant_message = Message(
            chat_id=chat.id,
            case_id=case.id,
            role="assistant",
            text=not_found_text,
            language=output_lang,
            sources_json=[],
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        return CaseChatAnswerResponse(
            chat_id=chat.id,
            case_id=case.id,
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

    formatted_sources, combined_map = _format_sources_for_prompt(passages, combined_map)
    prompt = load_prompt("chat").format(
        output_language_name=_LANGUAGE_NAMES[output_lang],
        not_found_text=not_found_text,
        formatted_sources=formatted_sources,
        masked_question=masked_q.masked_text,
    )

    with llm_usage_context(feature="case_chat", user_id=user.id):
        llm_response = llm_provider.generate_text(prompt, expect_json=True, temperature=0.1)

    try:
        raw_obj: Any = extract_json_payload(llm_response.text)
        parsed = _ChatLLMOutput.model_validate(raw_obj)
    except (ValueError, ValidationError) as exc:
        logger.warning(
            "case_chat_llm_parse_failed case_id=%s error=%s",
            case.id,
            type(exc).__name__,
        )
        parsed = _ChatLLMOutput(found=False, answer=not_found_text, cited_source_ids=[])

    citations, dropped = verify_citations(parsed.cited_source_ids, passages)
    if parsed.found and citations:
        final_found = True
        final_answer = restore_pii(parsed.answer.strip(), combined_map)
    else:
        if parsed.found and not citations:
            logger.warning(
                "case_chat_citations_dropped case_id=%s dropped=%s",
                case.id,
                dropped,
            )
        final_found = False
        final_answer = not_found_text
        citations = []

    assistant_message = Message(
        chat_id=chat.id,
        case_id=case.id,
        role="assistant",
        text=final_answer,
        language=output_lang,
        sources_json=[c.model_dump() for c in citations],
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    return CaseChatAnswerResponse(
        chat_id=chat.id,
        case_id=case.id,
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
