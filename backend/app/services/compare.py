"""Document comparison service with deterministic diff + optional LLM plain summaries (FR24)."""

import json
import re
from difflib import SequenceMatcher
from typing import Any

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Clause, Document
from app.schemas.analysis import DISCLAIMER_BY_LANG, OutputLanguage
from app.schemas.compare import ComparedClause, CompareResponse
from app.services.analysis import extract_json_payload, get_pii_mapping
from app.services.llm import LLMError, LLMProvider
from app.services.pii import mask_pii, restore_pii
from app.services.prompts import load_prompt

_WHITESPACE_RE = re.compile(r"\s+")
_LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "te": "Telugu (తెలుగు)",
}
_DEFAULT_SUMMARIES: dict[str, dict[str, str]] = {
    "en": {
        "added": "This clause was added in the newer document.",
        "removed": "This clause was removed from the newer document.",
        "changed": "This clause wording was changed between the two documents.",
    },
    "te": {
        "added": "ఈ నిబంధన కొత్త పత్రంలో కొత్తగా చేర్చబడింది.",
        "removed": "ఈ నిబంధన కొత్త పత్రం నుండి తొలగించబడింది.",
        "changed": "రెండు పత్రాల మధ్య ఈ నిబంధనలోని పదాలు మార్చబడ్డాయి.",
    },
}


class _SummaryItem(BaseModel):
    index: int
    summary: str
    risk_level: str | None = None


class _CompareLLMOutput(BaseModel):
    summaries: list[_SummaryItem] = Field(default_factory=list)


def _normalize(text: str) -> str:
    return _WHITESPACE_RE.sub(" ", text.strip()).lower()


def _clause_sort_key(clause_no: str) -> tuple[int, str]:
    match = re.search(r"\d+", clause_no or "")
    return (int(match.group(0)) if match else 10**9, clause_no or "")


def _load_clauses(db: Session, document_id: str) -> list[Clause]:
    clauses = list(
        db.scalars(select(Clause).where(Clause.document_id == document_id)).all()
    )
    clauses.sort(key=lambda c: (c.page_no, _clause_sort_key(c.clause_no), c.id))
    return clauses


def compute_clause_diff(
    clauses_a: list[Clause],
    clauses_b: list[Clause],
    output_language: OutputLanguage,
) -> list[ComparedClause]:
    """Deterministically detect added, removed, and changed clauses between two versions."""
    norm_a = [_normalize(c.text) for c in clauses_a]
    norm_b = [_normalize(c.text) for c in clauses_b]

    matcher = SequenceMatcher(a=norm_a, b=norm_b)
    changes: list[ComparedClause] = []
    defaults = _DEFAULT_SUMMARIES[output_language]

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag == "insert":
            for cb in clauses_b[j1:j2]:
                changes.append(
                    ComparedClause(
                        change_type="added",
                        clause_no_a=None,
                        clause_no_b=cb.clause_no,
                        text_a=None,
                        text_b=cb.text,
                        summary=defaults["added"],
                        risk_level=cb.risk_level,
                    )
                )
        elif tag == "delete":
            for ca in clauses_a[i1:i2]:
                changes.append(
                    ComparedClause(
                        change_type="removed",
                        clause_no_a=ca.clause_no,
                        clause_no_b=None,
                        text_a=ca.text,
                        text_b=None,
                        summary=defaults["removed"],
                        risk_level=ca.risk_level,
                    )
                )
        elif tag == "replace":
            slice_a = clauses_a[i1:i2]
            slice_b = clauses_b[j1:j2]
            paired = min(len(slice_a), len(slice_b))
            for k in range(paired):
                ca = slice_a[k]
                cb = slice_b[k]
                if _normalize(ca.text) == _normalize(cb.text):
                    continue
                changes.append(
                    ComparedClause(
                        change_type="changed",
                        clause_no_a=ca.clause_no,
                        clause_no_b=cb.clause_no,
                        text_a=ca.text,
                        text_b=cb.text,
                        summary=defaults["changed"],
                        risk_level=cb.risk_level or ca.risk_level,
                    )
                )
            for ca in slice_a[paired:]:
                changes.append(
                    ComparedClause(
                        change_type="removed",
                        clause_no_a=ca.clause_no,
                        clause_no_b=None,
                        text_a=ca.text,
                        text_b=None,
                        summary=defaults["removed"],
                        risk_level=ca.risk_level,
                    )
                )
            for cb in slice_b[paired:]:
                changes.append(
                    ComparedClause(
                        change_type="added",
                        clause_no_a=None,
                        clause_no_b=cb.clause_no,
                        text_a=None,
                        text_b=cb.text,
                        summary=defaults["added"],
                        risk_level=cb.risk_level,
                    )
                )

    return changes


def _enrich_with_llm(
    changes: list[ComparedClause],
    output_language: OutputLanguage,
    llm_provider: LLMProvider,
    pii_mapping: dict[str, str],
) -> tuple[list[ComparedClause], str]:
    if not changes or not llm_provider.is_enabled:
        return changes, "deterministic-diff-v1"

    updated_map = dict(pii_mapping)
    diff_entries: list[dict[str, Any]] = []
    for idx, item in enumerate(changes[:30]):
        masked_a = None
        masked_b = None
        if item.text_a:
            ma = mask_pii(item.text_a[:600], existing_mapping=updated_map)
            updated_map = ma.mapping
            masked_a = ma.masked_text
        if item.text_b:
            mb = mask_pii(item.text_b[:600], existing_mapping=updated_map)
            updated_map = mb.mapping
            masked_b = mb.masked_text
        diff_entries.append(
            {
                "index": idx,
                "change_type": item.change_type,
                "clause_a": masked_a,
                "clause_b": masked_b,
            }
        )

    prompt = load_prompt("compare").format(
        output_language_name=_LANGUAGE_NAMES[output_language],
        diff_payload=json.dumps(diff_entries, ensure_ascii=False),
    )

    try:
        response = llm_provider.generate_text(prompt, expect_json=True, temperature=0.1)
        raw_obj = extract_json_payload(response.text)
        parsed = _CompareLLMOutput.model_validate(raw_obj)
    except (LLMError, ValueError, ValidationError):
        return changes, "deterministic-diff-v1"

    by_index = {entry.index: entry for entry in parsed.summaries}
    enriched: list[ComparedClause] = []
    for idx, item in enumerate(changes):
        llm_item = by_index.get(idx)
        if llm_item is None or not llm_item.summary.strip():
            enriched.append(item)
            continue
        risk = (
            llm_item.risk_level
            if llm_item.risk_level in {"green", "yellow", "red"}
            else item.risk_level
        )
        enriched.append(
            item.model_copy(
                update={
                    "summary": restore_pii(llm_item.summary.strip(), updated_map),
                    "risk_level": risk,
                }
            )
        )
    return enriched, response.model


def compare_documents(
    db: Session,
    doc_a: Document,
    doc_b: Document,
    output_language: OutputLanguage,
    llm_provider: LLMProvider,
) -> CompareResponse:
    """Compare clauses of two owned documents and return plain-language diffs."""
    clauses_a = _load_clauses(db, doc_a.id)
    clauses_b = _load_clauses(db, doc_b.id)

    changes = compute_clause_diff(clauses_a, clauses_b, output_language)
    combined_map = {**get_pii_mapping(db, doc_a.id), **get_pii_mapping(db, doc_b.id)}
    enriched, model_used = _enrich_with_llm(changes, output_language, llm_provider, combined_map)

    return CompareResponse(
        document_a_id=doc_a.id,
        document_a_title=doc_a.title,
        document_b_id=doc_b.id,
        document_b_title=doc_b.title,
        language=output_language,
        added_count=sum(1 for c in enriched if c.change_type == "added"),
        removed_count=sum(1 for c in enriched if c.change_type == "removed"),
        changed_count=sum(1 for c in enriched if c.change_type == "changed"),
        changes=enriched,
        model=model_used,
        disclaimer=DISCLAIMER_BY_LANG[output_language],
    )
