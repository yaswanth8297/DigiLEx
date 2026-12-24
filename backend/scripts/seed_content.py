"""Idempotent seed script loading backend/data/*.json into content_items.

Run from backend/:
    python scripts/seed_content.py
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import get_session_factory  # noqa: E402
from app.models import ContentItem  # noqa: E402

CONTENT_FILES: tuple[tuple[str, str], ...] = (
    ("glossary", "glossary.json"),
    ("rights_card", "rights_cards.json"),
    ("checklist", "checklists.json"),
    ("aid_contact", "legal_aid.json"),
)


def _expand_bilingual_rows(kind: str, raw: dict[str, Any]) -> list[ContentItem]:
    rows: list[ContentItem] = []
    file_review_flag = bool(raw.get("needs_human_review", True))

    for item in raw.get("items", []):
        if not isinstance(item, dict):
            continue
        review_flag = bool(item.get("needs_human_review", file_review_flag))
        shared = {
            k: v
            for k, v in item.items()
            if k not in {"en", "te", "needs_human_review"}
        }
        for lang in ("en", "te"):
            localized = item.get(lang)
            if not isinstance(localized, dict):
                continue
            payload = {
                **shared,
                **localized,
                "needs_human_review": review_flag,
            }
            rows.append(ContentItem(kind=kind, language=lang, data_json=payload))
    return rows


def seed_content(db: Session, data_dir: Path = DATA_DIR) -> dict[str, int]:
    """Idempotently replace and seed all curated content kinds into content_items."""
    counts: dict[str, int] = {}
    for kind, filename in CONTENT_FILES:
        path = data_dir / filename
        if not path.is_file():
            counts[kind] = 0
            continue
        raw = json.loads(path.read_text(encoding="utf-8"))
        rows = _expand_bilingual_rows(kind, raw)
        db.execute(delete(ContentItem).where(ContentItem.kind == kind))
        db.add_all(rows)
        counts[kind] = len(rows)
    db.commit()
    return counts


def seed_content_if_empty(db: Session, data_dir: Path = DATA_DIR) -> dict[str, int] | None:
    """Seed curated content only when content_items is completely empty."""
    existing = int(db.scalar(select(func.count()).select_from(ContentItem)) or 0)
    if existing > 0:
        return None
    return seed_content(db, data_dir=data_dir)


def main() -> None:
    """CLI entrypoint to seed curated JSON content into the configured database."""
    parser = argparse.ArgumentParser(description="Seed DigiLEx curated content into content_items.")
    parser.add_argument(
        "--if-empty",
        action="store_true",
        help="Seed only when content_items has zero rows (preserves admin edits).",
    )
    args = parser.parse_args()

    factory = get_session_factory()
    with factory() as db:
        if args.if_empty:
            counts = seed_content_if_empty(db)
            if counts is None:
                print("Skipped seeding: content_items already populated")
                return
        else:
            counts = seed_content(db)
    print(f"Seeded content_items: {counts}")


if __name__ == "__main__":
    main()
