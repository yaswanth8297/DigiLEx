"""Loader for versioned prompt templates under backend/app/prompts/."""

from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

PROMPT_VERSIONS: dict[str, str] = {
    "summary": "v1",
    "fields": "v1",
    "risks": "v1",
    "combined_analysis": "v1",
    "chat": "v1",
    "dates": "v1",
    "draft": "v1",
    "compare": "v1",
    "brief": "v1",
}


@lru_cache(maxsize=16)
def load_prompt(name: str, version: str | None = None) -> str:
    """Load a versioned UTF-8 prompt template by logical name and version."""
    resolved_version = version or PROMPT_VERSIONS[name]
    path = PROMPTS_DIR / f"{name}_{resolved_version}.txt"
    if not path.is_file():
        raise FileNotFoundError(f"Prompt template not found: {path.name}")
    return path.read_text(encoding="utf-8")
