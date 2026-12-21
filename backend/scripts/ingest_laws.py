"""Ingest law texts from backend/data/laws/ into law_chunks with pgvector embeddings.

Supports:
  - .json files: { "law_name", "source_url", "sections": [{ "section", "text" }] }
  - .txt / .md files: optional metadata header (`Law:`, `Source:`) + `Section ...` headings

Run from backend/:
    python scripts/ingest_laws.py
"""

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_LAWS_DIR = BACKEND_DIR / "data" / "laws"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.core.database import get_session_factory  # noqa: E402
from app.models import LawChunk  # noqa: E402
from app.services.embeddings import EmbeddingProvider, get_embedding_provider  # noqa: E402

_SECTION_HEADING_RE = re.compile(
    r"^(?:section|sec\.?|article|धारा)\s+[0-9A-Za-z.\-()]+",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ParsedLawChunk:
    """Single law section parsed from a corpus file."""

    law_name: str
    section: str
    text: str
    source_url: str


def _parse_json_law(path: Path) -> list[ParsedLawChunk]:
    data = json.loads(path.read_text(encoding="utf-8"))
    law_name = str(data.get("law_name") or path.stem).strip()
    source_url = str(data.get("source_url") or "").strip()
    chunks: list[ParsedLawChunk] = []
    for entry in data.get("sections", []):
        if not isinstance(entry, dict):
            continue
        section = str(entry.get("section") or "").strip()
        text = str(entry.get("text") or "").strip()
        entry_url = str(entry.get("source_url") or source_url).strip()
        if section and text:
            chunks.append(
                ParsedLawChunk(
                    law_name=law_name,
                    section=section,
                    text=text,
                    source_url=entry_url,
                )
            )
    return chunks


def _parse_text_law(path: Path) -> list[ParsedLawChunk]:
    lines = path.read_text(encoding="utf-8").splitlines()
    law_name = path.stem.replace("_", " ").title()
    source_url = ""
    body_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.lower().startswith("law:") and not body_lines:
            law_name = stripped.split(":", 1)[1].strip() or law_name
        elif stripped.lower().startswith("source:") and not body_lines:
            source_url = stripped.split(":", 1)[1].strip()
        else:
            body_lines.append(stripped)

    chunks: list[ParsedLawChunk] = []
    current_section: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        if current_section and buffer:
            text = " ".join(part for part in buffer if part).strip()
            if text:
                chunks.append(
                    ParsedLawChunk(
                        law_name=law_name,
                        section=current_section,
                        text=text,
                        source_url=source_url,
                    )
                )

    for line in body_lines:
        if not line:
            continue
        if _SECTION_HEADING_RE.match(line):
            flush()
            parts = line.split(":", 1)
            current_section = parts[0].strip()
            buffer = [parts[1].strip()] if len(parts) > 1 and parts[1].strip() else []
        else:
            if current_section is None:
                current_section = "Section 1"
            buffer.append(line)
    flush()
    return chunks


def load_law_chunks_from_dir(laws_dir: Path = DEFAULT_LAWS_DIR) -> list[ParsedLawChunk]:
    """Read and section-chunk every .json, .txt, or .md law file in laws_dir."""
    if not laws_dir.is_dir():
        return []
    parsed: list[ParsedLawChunk] = []
    for path in sorted(laws_dir.iterdir()):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix == ".json":
            parsed.extend(_parse_json_law(path))
        elif suffix in {".txt", ".md"}:
            parsed.extend(_parse_text_law(path))
    return parsed


def ingest_laws(
    db: Session,
    embedding_provider: EmbeddingProvider,
    laws_dir: Path = DEFAULT_LAWS_DIR,
) -> int:
    """Embed and idempotently upsert parsed law chunks into the law_chunks table."""
    chunks = load_law_chunks_from_dir(laws_dir)
    if not chunks:
        return 0

    embeddings = embedding_provider.embed_texts(
        [f"{c.law_name} {c.section}: {c.text}" for c in chunks]
    )

    law_names = sorted({chunk.law_name for chunk in chunks})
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


def main() -> None:
    """CLI entrypoint for ingesting backend/data/laws/."""
    settings = get_settings()
    provider = get_embedding_provider(settings)
    factory = get_session_factory()
    with factory() as db:
        count = ingest_laws(db=db, embedding_provider=provider, laws_dir=DEFAULT_LAWS_DIR)
    print(f"Ingested {count} law chunks using {provider.model_name}")


if __name__ == "__main__":
    main()
