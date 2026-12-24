"""Hybrid retrieval combining pgvector cosine search and Postgres FTS (FR9)."""

import re
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Clause, LawChunk
from app.services.embeddings import EmbeddingProvider, cosine_similarity

_TOKEN_RE = re.compile(r"[\w\u0900-\u097F\u0C00-\u0C7F]+", re.UNICODE)
_STOPWORDS = frozenset(
    {
        "the",
        "is",
        "are",
        "was",
        "were",
        "a",
        "an",
        "of",
        "to",
        "in",
        "on",
        "for",
        "by",
        "with",
        "and",
        "or",
        "what",
        "whats",
        "when",
        "who",
        "where",
        "how",
        "can",
        "this",
        "that",
        "my",
        "me",
        "i",
        "do",
        "does",
        "it",
        "about",
        "tell",
        "say",
        "says",
        "please",
        "give",
    }
)
_RRF_K = 60


@dataclass(frozen=True)
class RetrievedPassage:
    """Single ranked candidate passage from a user document or the law corpus."""

    source_id: str
    kind: str  # "document_clause" | "law_chunk"
    text: str
    score: float
    vector_score: float
    lexical_overlap: float
    document_id: str | None = None
    document_title: str | None = None
    page_no: int | None = None
    clause_no: str | None = None
    law_name: str | None = None
    section: str | None = None
    source_url: str | None = None


@dataclass(frozen=True)
class RetrievalResult:
    """Top-K reranked passages plus weak-retrieval indicator."""

    passages: list[RetrievedPassage]
    weak_retrieval: bool


def _content_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in _TOKEN_RE.findall(text.lower())
        if len(tok) >= 2 and tok not in _STOPWORDS
    }


def _lexical_overlap_score(query_tokens: set[str], passage_text: str) -> float:
    if not query_tokens:
        return 0.0
    passage_tokens = _content_tokens(passage_text)
    if not passage_tokens:
        return 0.0
    matches = query_tokens.intersection(passage_tokens)
    return len(matches) / len(query_tokens)


def _fetch_vector_and_fts_rankings(
    db: Session,
    document_ids: list[str],
    query_text: str,
    query_vector: list[float],
    candidate_limit: int = 12,
    doc_titles: dict[str, str] | None = None,
) -> tuple[dict[tuple[str, str], dict[str, object]], list[tuple[str, str]], list[tuple[str, str]]]:
    """Fetch candidate records and vector/FTS rank lists using pgvector+FTS on Postgres."""
    candidates: dict[tuple[str, str], dict[str, object]] = {}
    dialect_name = db.get_bind().dialect.name
    titles = doc_titles or {}

    # Load all clauses for the owner-verified document(s).
    clauses = (
        list(db.scalars(select(Clause).where(Clause.document_id.in_(document_ids))).all())
        if document_ids
        else []
    )
    for clause in clauses:
        key = ("document_clause", clause.id)
        candidates[key] = {
            "kind": "document_clause",
            "text": clause.text,
            "document_id": clause.document_id,
            "document_title": titles.get(clause.document_id),
            "page_no": clause.page_no,
            "clause_no": clause.clause_no,
            "law_name": None,
            "section": None,
            "source_url": None,
            "embedding": clause.embedding,
            "fts_rank": 0.0,
        }

    if dialect_name == "postgresql":
        # Vector top candidates from document clauses via pgvector cosine distance.
        vec_clauses = (
            list(
                db.scalars(
                    select(Clause)
                    .where(Clause.document_id.in_(document_ids), Clause.embedding.is_not(None))
                    .order_by(Clause.embedding.cosine_distance(query_vector))
                    .limit(candidate_limit)
                ).all()
            )
            if document_ids
            else []
        )
        vec_laws = list(
            db.scalars(
                select(LawChunk)
                .where(LawChunk.embedding.is_not(None))
                .order_by(LawChunk.embedding.cosine_distance(query_vector))
                .limit(candidate_limit)
            ).all()
        )
        for law in vec_laws:
            candidates[("law_chunk", law.id)] = {
                "kind": "law_chunk",
                "text": law.text,
                "document_id": None,
                "document_title": None,
                "page_no": None,
                "clause_no": None,
                "law_name": law.law_name,
                "section": law.section,
                "source_url": law.source_url,
                "embedding": law.embedding,
                "fts_rank": 0.0,
            }

        ts_query = func.plainto_tsquery("simple", query_text)
        clause_tsv = func.to_tsvector("simple", Clause.text)
        fts_clause_rows = (
            list(
                db.execute(
                    select(Clause, func.ts_rank_cd(clause_tsv, ts_query).label("rank"))
                    .where(Clause.document_id.in_(document_ids), clause_tsv.op("@@")(ts_query))
                    .order_by(func.ts_rank_cd(clause_tsv, ts_query).desc())
                    .limit(candidate_limit)
                ).all()
            )
            if document_ids
            else []
        )
        for clause, rank in fts_clause_rows:
            key = ("document_clause", clause.id)
            if key in candidates:
                candidates[key]["fts_rank"] = float(rank or 0.0)

        law_tsv = func.to_tsvector("simple", LawChunk.text)
        fts_law_rows = list(
            db.execute(
                select(LawChunk, func.ts_rank_cd(law_tsv, ts_query).label("rank"))
                .where(law_tsv.op("@@")(ts_query))
                .order_by(func.ts_rank_cd(law_tsv, ts_query).desc())
                .limit(candidate_limit)
            ).all()
        )
        for law, rank in fts_law_rows:
            key = ("law_chunk", law.id)
            candidates[key] = {
                "kind": "law_chunk",
                "text": law.text,
                "document_id": None,
                "document_title": None,
                "page_no": None,
                "clause_no": None,
                "law_name": law.law_name,
                "section": law.section,
                "source_url": law.source_url,
                "embedding": law.embedding,
                "fts_rank": float(rank or 0.0),
            }

        vector_ranked = sorted(
            [
                (("document_clause", c.id), cosine_similarity(query_vector, c.embedding))
                for c in vec_clauses
            ]
            + [
                (("law_chunk", law.id), cosine_similarity(query_vector, law.embedding))
                for law in vec_laws
            ],
            key=lambda item: item[1],
            reverse=True,
        )
        fts_ranked = sorted(
            [
                (("document_clause", c.id), float(r or 0.0))
                for c, r in fts_clause_rows
            ]
            + [(("law_chunk", law.id), float(r or 0.0)) for law, r in fts_law_rows],
            key=lambda item: item[1],
            reverse=True,
        )
        return (
            candidates,
            [key for key, _ in vector_ranked],
            [key for key, _ in fts_ranked],
        )

    # SQLite fallback for unit tests: load law chunks and rank in Python.
    laws = list(db.scalars(select(LawChunk)).all())
    for law in laws:
        candidates[("law_chunk", law.id)] = {
            "kind": "law_chunk",
            "text": law.text,
            "document_id": None,
            "document_title": None,
            "page_no": None,
            "clause_no": None,
            "law_name": law.law_name,
            "section": law.section,
            "source_url": law.source_url,
            "embedding": law.embedding,
            "fts_rank": 0.0,
        }

    query_tokens = _content_tokens(query_text)
    vec_scores: list[tuple[tuple[str, str], float]] = []
    lex_scores: list[tuple[tuple[str, str], float]] = []
    for key, meta in candidates.items():
        emb = meta["embedding"]
        vec_scores.append((key, cosine_similarity(query_vector, emb)))
        overlap = _lexical_overlap_score(query_tokens, str(meta["text"]))
        if overlap > 0:
            meta["fts_rank"] = overlap
            lex_scores.append((key, overlap))

    vec_scores.sort(key=lambda item: item[1], reverse=True)
    lex_scores.sort(key=lambda item: item[1], reverse=True)
    return (
        candidates,
        [key for key, _ in vec_scores[: candidate_limit * 2]],
        [key for key, _ in lex_scores[: candidate_limit * 2]],
    )


def retrieve_case_hybrid_passages(
    db: Session,
    document_ids: list[str],
    doc_titles: dict[str, str],
    masked_query: str,
    embedding_provider: EmbeddingProvider,
    top_k: int = 6,
    min_similarity: float = 0.12,
) -> RetrievalResult:
    """Retrieve, fuse (RRF), rerank, and label top-K passages across a case's docs and laws."""
    query_vector = embedding_provider.embed_query(masked_query)
    query_tokens = _content_tokens(masked_query)

    candidates, vec_rank, fts_rank = _fetch_vector_and_fts_rankings(
        db=db,
        document_ids=document_ids,
        query_text=masked_query,
        query_vector=query_vector,
        doc_titles=doc_titles,
    )
    if not candidates:
        return RetrievalResult(passages=[], weak_retrieval=True)

    rrf_scores: dict[tuple[str, str], float] = {}
    for rank, key in enumerate(vec_rank, start=1):
        rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.0 / (_RRF_K + rank))
    for rank, key in enumerate(fts_rank, start=1):
        rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.2 / (_RRF_K + rank))

    scored_keys: list[tuple[float, float, float, tuple[str, str]]] = []
    for key, meta in candidates.items():
        emb = meta["embedding"]
        vec_sim = cosine_similarity(query_vector, emb)
        overlap = _lexical_overlap_score(query_tokens, str(meta["text"]))
        doc_bonus = (
            0.05
            if meta["kind"] == "document_clause" and (overlap > 0 or vec_sim >= min_similarity)
            else 0.0
        )
        final_score = (
            rrf_scores.get(key, 0.0)
            + (0.65 * max(0.0, vec_sim))
            + (0.55 * overlap)
            + doc_bonus
        )
        scored_keys.append((final_score, vec_sim, overlap, key))

    scored_keys.sort(key=lambda item: item[0], reverse=True)
    top_items = scored_keys[:top_k]

    best_vec = max((item[1] for item in top_items), default=0.0)
    best_overlap = max((item[2] for item in top_items), default=0.0)
    weak = best_overlap == 0.0 and best_vec < max(min_similarity, 0.45)

    passages: list[RetrievedPassage] = []
    for index, (final_score, vec_sim, overlap, key) in enumerate(top_items, start=1):
        meta = candidates[key]
        passages.append(
            RetrievedPassage(
                source_id=f"S{index}",
                kind=str(meta["kind"]),
                text=str(meta["text"]),
                score=round(final_score, 4),
                vector_score=round(vec_sim, 4),
                lexical_overlap=round(overlap, 4),
                document_id=str(meta["document_id"]) if meta["document_id"] is not None else None,
                document_title=(
                    str(meta["document_title"]) if meta["document_title"] is not None else None
                ),
                page_no=int(meta["page_no"]) if isinstance(meta["page_no"], int) else None,
                clause_no=str(meta["clause_no"]) if meta["clause_no"] is not None else None,
                law_name=str(meta["law_name"]) if meta["law_name"] is not None else None,
                section=str(meta["section"]) if meta["section"] is not None else None,
                source_url=str(meta["source_url"]) if meta["source_url"] is not None else None,
            )
        )

    return RetrievalResult(passages=passages, weak_retrieval=weak)


def retrieve_hybrid_passages(
    db: Session,
    document_id: str,
    masked_query: str,
    embedding_provider: EmbeddingProvider,
    top_k: int = 6,
    min_similarity: float = 0.12,
) -> RetrievalResult:
    """Retrieve, fuse (RRF), rerank, and label the top-K passages across clauses and laws."""
    return retrieve_case_hybrid_passages(
        db=db,
        document_ids=[document_id],
        doc_titles={},
        masked_query=masked_query,
        embedding_provider=embedding_provider,
        top_k=top_k,
        min_similarity=min_similarity,
    )
