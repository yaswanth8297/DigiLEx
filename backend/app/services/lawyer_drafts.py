"""Lawyer drafting service with explicit case-fact selection (R6, L12)."""

import json
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Case, CaseNote, Clause, Document, User
from app.schemas.analysis import DISCLAIMER_BY_LANG, OutputLanguage
from app.schemas.lawyer import LawyerDraftResponse, LawyerDraftTemplateId
from app.services.analysis import extract_json_payload, get_pii_mapping, normalize_output_language
from app.services.llm import LLMProvider
from app.services.llm_usage import llm_usage_context
from app.services.pii import mask_pii, restore_pii
from app.services.prompts import load_prompt

DRAFT_PREFIX = "Draft for lawyer review"

_LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "te": "Telugu (తెలుగు)",
}

_LAWYER_TEMPLATE_TITLES: dict[LawyerDraftTemplateId, dict[str, str]] = {
    "reply_to_notice": {
        "en": "Reply to Legal Notice (Advocate Draft)",
        "te": "లీగల్ నోటీసుకు న్యాయవాది సమాధానం",
    },
    "written_statement_outline": {
        "en": "Written Statement Outline",
        "te": "లిఖితపూర్వక ప్రకటన రూపరేఖ",
    },
    "affidavit_skeleton": {
        "en": "Affidavit Skeleton",
        "te": "అఫిడవిట్ నమూనా",
    },
}


class _LawyerDraftLLMOutput(BaseModel):
    title: str
    draft_text: str
    disclaimer: str = ""


def _ensure_review_prefix(text: str) -> str:
    stripped = text.strip()
    if stripped.lower().startswith(DRAFT_PREFIX.lower()):
        return stripped
    return f"{DRAFT_PREFIX}\n\n{stripped}".strip()


def generate_lawyer_draft(
    *,
    db: Session,
    user: User,
    template_id: LawyerDraftTemplateId,
    answers: dict[str, str],
    llm_provider: LLMProvider,
    requested_lang: str | None = None,
    case_id: str | None = None,
    selected_clause_ids: list[str] | None = None,
    selected_note_ids: list[str] | None = None,
) -> LawyerDraftResponse:
    """Generate a lawyer draft; includes case facts ONLY when explicitly selected."""
    output_lang: OutputLanguage = normalize_output_language(requested_lang, fallback=user.language)
    disclaimer = DISCLAIMER_BY_LANG[output_lang]
    template_title = _LAWYER_TEMPLATE_TITLES[template_id][output_lang]

    pii_mapping: dict[str, str] = {}
    selected_facts: list[dict[str, Any]] = []

    if case_id:
        case = db.scalar(select(Case).where(Case.id == case_id, Case.owner_id == user.id))
        if case is None:
            raise AppError(status_code=404, code="CASE_NOT_FOUND", message="Case not found")

        clause_ids = [cid.strip() for cid in (selected_clause_ids or []) if cid.strip()]
        note_ids = [nid.strip() for nid in (selected_note_ids or []) if nid.strip()]

        if clause_ids:
            rows = db.execute(
                select(Clause, Document)
                .join(Document, Document.id == Clause.document_id)
                .where(
                    Clause.id.in_(clause_ids),
                    Document.user_id == user.id,
                    Document.case_ref == case.id,
                )
            ).all()
            for clause, doc in rows:
                pii_mapping.update(get_pii_mapping(db, doc.id))
                masked = mask_pii(clause.text, existing_mapping=pii_mapping)
                pii_mapping = masked.mapping
                selected_facts.append(
                    {
                        "source": f"{doc.title}, page {clause.page_no}, clause {clause.clause_no}",
                        "text": masked.masked_text,
                    }
                )

        if note_ids:
            notes = list(
                db.scalars(
                    select(CaseNote).where(
                        CaseNote.id.in_(note_ids),
                        CaseNote.case_id == case.id,
                    )
                ).all()
            )
            for note in notes:
                masked = mask_pii(note.body, existing_mapping=pii_mapping)
                pii_mapping = masked.mapping
                selected_facts.append(
                    {
                        "source": "Selected lawyer note",
                        "text": masked.masked_text,
                    }
                )

    masked_answers: dict[str, Any] = {}
    for key, raw_value in answers.items():
        cleaned = str(raw_value).strip()
        if not cleaned:
            continue
        masked = mask_pii(cleaned, existing_mapping=pii_mapping)
        pii_mapping = masked.mapping
        masked_answers[str(key).strip()] = masked.masked_text

    if selected_facts:
        masked_answers["selected_case_facts"] = selected_facts

    prompt = load_prompt("draft").format(
        template_title=f"{DRAFT_PREFIX} — {template_title}",
        output_language_name=_LANGUAGE_NAMES[output_lang],
        disclaimer_text=disclaimer,
        masked_answers_json=json.dumps(masked_answers, ensure_ascii=False, indent=2),
    )

    with llm_usage_context(feature="lawyer_draft", user_id=user.id):
        llm_response = llm_provider.generate_text(prompt, expect_json=True, temperature=0.2)

    try:
        parsed = _LawyerDraftLLMOutput.model_validate(extract_json_payload(llm_response.text))
        title = restore_pii(parsed.title.strip(), pii_mapping) or template_title
        body = restore_pii(parsed.draft_text.strip(), pii_mapping)
    except (ValueError, ValidationError):
        title = template_title
        body = restore_pii(llm_response.text.strip(), pii_mapping)

    draft_text = _ensure_review_prefix(body)
    if disclaimer.lower() not in draft_text.lower():
        draft_text = f"{draft_text}\n\n---\n{disclaimer}"

    return LawyerDraftResponse(
        template=template_id,
        language=output_lang,
        title=title,
        draft_text=draft_text,
        case_id=case_id,
        used_case_facts_count=len(selected_facts),
        disclaimer=disclaimer,
        model=llm_response.model,
    )
