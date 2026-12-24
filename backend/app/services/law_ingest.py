"""Reusable law corpus JSON/text ingestion service shared by CLI and Admin API (A7)."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import LawChunk
from app.services.embeddings import EmbeddingProvider


@dataclass(frozen=True)
class LawSectionInput:
    """Normalized law section ready for embedding and insertion."""

    law_name: str
    section: str
    text: str
    source_url: str


def parse_law_json_payload(payload: dict[str, Any]) -> list[LawSectionInput]:
    """Validate and parse a law JSON payload into LawSectionInput rows."""
    law_name = str(payload.get("law_name") or "").strip()
    source_url = str(payload.get("source_url") or "").strip()
    sections = payload.get("sections")
    if not law_name or not isinstance(sections, list):
        raise ValueError("Law JSON must include non-empty 'law_name' and a 'sections' list")

    chunks: list[LawSectionInput] = []
    for entry in sections:
        if not isinstance(entry, dict):
            continue
        section = str(entry.get("section") or "").strip()
        text = str(entry.get("text") or "").strip()
        entry_url = str(entry.get("source_url") or source_url).strip()
        if section and text:
            chunks.append(
                LawSectionInput(
                    law_name=law_name[:255],
                    section=section[:128],
                    text=text,
                    source_url=entry_url[:512],
                )
            )
    if not chunks:
        raise ValueError("Law JSON did not contain any valid sections with 'section' and 'text'")
    return chunks


def ingest_law_sections(
    db: Session,
    embedding_provider: EmbeddingProvider,
    chunks: list[LawSectionInput],
) -> int:
    """Idempotently replace and embed law_chunks for all law names in chunks."""
    if not chunks:
        return 0

    embeddings = embedding_provider.embed_texts(
        [f"{c.law_name} {c.section}: {c.text}" for c in chunks]
    )
    law_names = sorted({c.law_name for c in chunks})
    existing_laws = set(
        db.scalars(select(LawChunk.law_name).where(LawChunk.law_name.in_(law_names))).all()
    )
    if existing_laws:
        db.execute(delete(LawChunk).where(LawChunk.law_name.in_(existing_laws)))

    for chunk, vector in zip(chunks, embeddings, strict=True):
        db.add(
            LawChunk(
                law_name=chunk.law_name,
                section=chunk.section,
                text=chunk.text,
                source_url=chunk.source_url,
                embedding=vector,
            )
        )
    db.commit()
    return len(chunks)
