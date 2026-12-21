"""Guided draft generator for legal notice replies, RTI apps, and complaints (FR20)."""

import json
from typing import Any

from pydantic import BaseModel, ValidationError

from app.schemas.analysis import DISCLAIMER_BY_LANG, OutputLanguage
from app.schemas.drafts import (
    DraftQuestion,
    DraftResponse,
    DraftTemplateId,
    DraftTemplateInfo,
)
from app.services.analysis import extract_json_payload
from app.services.llm import LLMProvider
from app.services.pii import mask_pii, restore_pii
from app.services.prompts import load_prompt

_LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "te": "Telugu (తెలుగు)",
}

_TEMPLATES: dict[DraftTemplateId, dict[str, Any]] = {
    "reply_to_notice": {
        "en": {
            "title": "Reply to Legal Notice",
            "description": "Draft a polite, factual reply to a received legal notice.",
            "questions": [
                {"key": "sender_name", "label": "Who sent the notice?", "required": True},
                {"key": "notice_date", "label": "Date of the notice", "required": True},
                {"key": "your_name", "label": "Your full name", "required": True},
                {"key": "facts_summary", "label": "Key facts in reply", "required": True},
                {"key": "requested_action", "label": "What are you requesting?", "required": False},
            ],
        },
        "te": {
            "title": "లీగల్ నోటీసుకు సమాధానం",
            "description": "అందిన లీగల్ నోటీసుకు మర్యాదపూర్వక, వాస్తవ సమాధానం సిద్ధం చేయండి.",
            "questions": [
                {"key": "sender_name", "label": "నోటీసు పంపిన వారు ఎవరు?", "required": True},
                {"key": "notice_date", "label": "నోటీసు తేదీ", "required": True},
                {"key": "your_name", "label": "మీ పూర్తి పేరు", "required": True},
                {"key": "facts_summary", "label": "సమాధానంలోని ముఖ్య విషయాలు", "required": True},
                {"key": "requested_action", "label": "మీరు కోరుతున్న చర్య", "required": False},
            ],
        },
    },
    "rti_application": {
        "en": {
            "title": "RTI Application",
            "description": "Draft a Right to Information request to a public authority.",
            "questions": [
                {"key": "department", "label": "Government department / PIO", "required": True},
                {"key": "your_name", "label": "Applicant full name", "required": True},
                {"key": "information_requested", "label": "Information needed", "required": True},
                {"key": "time_period", "label": "Time period of records", "required": False},
            ],
        },
        "te": {
            "title": "సమాచార హక్కు (RTI) దరఖాస్తు",
            "description": "ప్రభుత్వ కార్యాలయం నుండి సమాచారం కోరడానికి ఆర్‌టీఐ దరఖాస్తు.",
            "questions": [
                {"key": "department", "label": "ప్రభుత్వ శాఖ / PIO", "required": True},
                {"key": "your_name", "label": "దరఖాస్తుదారు పూర్తి పేరు", "required": True},
                {"key": "information_requested", "label": "కావాల్సిన సమాచారం", "required": True},
                {"key": "time_period", "label": "రికార్డుల కాలపరిమితి", "required": False},
            ],
        },
    },
    "complaint_letter": {
        "en": {
            "title": "Complaint Letter",
            "description": "Draft a formal complaint about a service, product, or civic issue.",
            "questions": [
                {"key": "recipient", "label": "Recipient / authority / company", "required": True},
                {"key": "your_name", "label": "Your full name", "required": True},
                {"key": "issue_summary", "label": "Describe what happened", "required": True},
                {"key": "desired_resolution", "label": "Expected fix or refund", "required": True},
            ],
        },
        "te": {
            "title": "ఫిర్యాదు లేఖ",
            "description": "సేవ, ఉత్పత్తి లేదా పౌర సమస్యపై అధికారిక ఫిర్యాదు లేఖ.",
            "questions": [
                {"key": "recipient", "label": "స్వీకర్త / అధికారి / సంస్థ", "required": True},
                {"key": "your_name", "label": "మీ పూర్తి పేరు", "required": True},
                {"key": "issue_summary", "label": "జరిగిన విషయం", "required": True},
                {"key": "desired_resolution", "label": "ఆశించే పరిష్కారం / వాపసు", "required": True},
            ],
        },
    },
}


class _DraftLLMOutput(BaseModel):
    title: str
    draft_text: str
    disclaimer: str = ""


def list_draft_templates(language: OutputLanguage) -> list[DraftTemplateInfo]:
    """Return all supported draft templates and their localized guided questions."""
    items: list[DraftTemplateInfo] = []
    for template_id, localized in _TEMPLATES.items():
        data = localized[language]
        items.append(
            DraftTemplateInfo(
                id=template_id,
                title=data["title"],
                description=data["description"],
                questions=[DraftQuestion(**q) for q in data["questions"]],
            )
        )
    return items


def generate_draft(
    *,
    template_id: DraftTemplateId,
    answers: dict[str, str],
    output_language: OutputLanguage,
    llm_provider: LLMProvider,
) -> DraftResponse:
    """Mask PII in answers, generate an editable draft with disclaimer, and restore PII."""
    template_meta = _TEMPLATES[template_id][output_language]
    disclaimer = DISCLAIMER_BY_LANG[output_language]

    masked_answers: dict[str, str] = {}
    pii_mapping: dict[str, str] = {}
    for key, raw_value in answers.items():
        cleaned = str(raw_value).strip()
        if not cleaned:
            continue
        masked = mask_pii(cleaned, existing_mapping=pii_mapping)
        pii_mapping = masked.mapping
        masked_answers[str(key).strip()] = masked.masked_text

    prompt = load_prompt("draft").format(
        template_title=template_meta["title"],
        output_language_name=_LANGUAGE_NAMES[output_language],
        disclaimer_text=disclaimer,
        masked_answers_json=json.dumps(masked_answers, ensure_ascii=False, indent=2),
    )

    llm_response = llm_provider.generate_text(prompt, expect_json=True, temperature=0.2)
    try:
        parsed = _DraftLLMOutput.model_validate(extract_json_payload(llm_response.text))
        title = restore_pii(parsed.title.strip(), pii_mapping) or template_meta["title"]
        draft_text = restore_pii(parsed.draft_text.strip(), pii_mapping)
    except (ValueError, ValidationError):
        title = template_meta["title"]
        draft_text = restore_pii(llm_response.text.strip(), pii_mapping)

    if disclaimer.lower() not in draft_text.lower():
        draft_text = f"{draft_text}\n\n---\n{disclaimer}".strip()

    return DraftResponse(
        template=template_id,
        language=output_language,
        title=title,
        draft_text=draft_text,
        disclaimer=disclaimer,
        needs_lawyer_review=True,
        model=llm_response.model,
    )
