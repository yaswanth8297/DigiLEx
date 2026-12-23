"""Document analysis service: summary, fields, and clause risks (FR6, FR7, FR8, FR11)."""

import json
import re
from dataclasses import dataclass
from typing import Any, TypeVar

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import Analysis, Clause, Document, DocumentPage, DocumentPiiMap
from app.schemas.analysis import (
    DISCLAIMER_BY_LANG,
    ClauseRiskItem,
    ClauseRiskList,
    DocumentSummary,
    OutputLanguage,
    ReadingLevel,
    SectionStatus,
    StructuredFields,
)
from app.services.llm import LLMProvider
from app.services.pii import mask_pii, restore_pii
from app.services.prompts import load_prompt

ModelT = TypeVar("ModelT", bound=BaseModel)

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
_LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "te": "Telugu (తెలుగు)",
}
_RISK_ORDER: dict[str, int] = {"red": 0, "yellow": 1, "green": 2}


class CombinedDeadlineItem(BaseModel):
    """Deadline item extracted alongside combined analysis."""

    title: str = Field(min_length=1, max_length=255)
    due_date: str | None = None
    base_text: str = Field(min_length=1, max_length=500)
    relative_days: int | None = None


class _CombinedAnalysisOutput(BaseModel):
    summary: DocumentSummary
    fields: StructuredFields
    clauses: list[ClauseRiskItem] = Field(default_factory=list)
    deadlines: list[CombinedDeadlineItem] = Field(default_factory=list)


@dataclass(frozen=True)
class AnalysisBundle:
    """Validated (still PII-masked) analysis output for persistence."""

    summary: DocumentSummary
    fields: StructuredFields
    clause_risks: list[ClauseRiskItem]
    summary_status: SectionStatus
    fields_status: SectionStatus
    risks_status: SectionStatus
    model_used: str
    language: OutputLanguage
    deadlines: list[CombinedDeadlineItem] | None = None


def normalize_output_language(raw: str | None, fallback: str = "en") -> OutputLanguage:
    """Normalize arbitrary language code to supported analysis outputs ('en' or 'te')."""
    candidate = (raw or fallback or "en").strip().lower()
    if candidate.startswith("te"):
        return "te"
    return "en"


def extract_json_payload(raw_text: str) -> Any:
    """Parse JSON from LLM output, stripping optional Markdown code fences."""
    cleaned = _CODE_FENCE_RE.sub("", raw_text.strip()).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise


def _generate_validated_section(
    provider: LLMProvider,
    prompt: str,
    schema_cls: type[ModelT],
    fallback_instance: ModelT,
) -> tuple[ModelT, SectionStatus, str]:
    """Call LLM and validate JSON against schema; retry once on invalid JSON, else partial."""
    active_prompt = prompt
    last_model = provider.model_name

    for attempt in range(2):
        response = provider.generate_text(active_prompt, expect_json=True, temperature=0.1)
        last_model = response.model
        try:
            raw_obj = extract_json_payload(response.text)
            validated = schema_cls.model_validate(raw_obj)
            return validated, "ok", last_model
        except (ValueError, ValidationError):
            if attempt == 0:
                active_prompt = (
                    f"{prompt}\n\n"
                    "IMPORTANT: Your previous response was not valid JSON matching the schema. "
                    "Return ONLY a single valid JSON object with the exact required keys."
                )

    return fallback_instance, "partial", last_model


def restore_pii_in_value(value: Any, mapping: dict[str, str]) -> Any:
    """Recursively restore PII placeholders inside strings, lists, and dicts."""
    if not mapping:
        return value
    if isinstance(value, str):
        return restore_pii(value, mapping)
    if isinstance(value, list):
        return [restore_pii_in_value(item, mapping) for item in value]
    if isinstance(value, dict):
        return {k: restore_pii_in_value(v, mapping) for k, v in value.items()}
    return value


def sort_clauses_by_risk(clauses: list[Any]) -> list[Any]:
    """Sort clauses so red risks appear first, then yellow, then green."""
    return sorted(
        clauses,
        key=lambda c: (
            _RISK_ORDER.get(getattr(c, "risk_level", None) or "green", 3),
            getattr(c, "page_no", 0),
            str(getattr(c, "clause_no", "")),
        ),
    )


def analyze_masked_document(
    *,
    masked_text: str,
    masked_clauses: list[dict[str, str | int]],
    output_language: OutputLanguage,
    provider: LLMProvider,
    reading_level: ReadingLevel = "simple",
) -> AnalysisBundle:
    """Run summary, structured field, and clause risk analysis on masked text only."""
    lang_name = _LANGUAGE_NAMES[output_language]
    disclaimer = DISCLAIMER_BY_LANG[output_language]

    summary_prompt = load_prompt("summary").format(
        output_language_name=lang_name,
        reading_level=reading_level,
        disclaimer_text=disclaimer,
        masked_document_text=masked_text,
    )
    summary_fallback = DocumentSummary(
        overview="",
        purpose="",
        confidence_note="Partial result: model returned invalid JSON.",
        disclaimer=disclaimer,
    )
    summary, summary_status, model_used = _generate_validated_section(
        provider=provider,
        prompt=summary_prompt,
        schema_cls=DocumentSummary,
        fallback_instance=summary_fallback,
    )
    summary = summary.model_copy(update={"disclaimer": disclaimer})

    fields_prompt = load_prompt("fields").format(
        output_language_name=lang_name,
        masked_document_text=masked_text,
    )
    fields, fields_status, _ = _generate_validated_section(
        provider=provider,
        prompt=fields_prompt,
        schema_cls=StructuredFields,
        fallback_instance=StructuredFields(),
    )

    if masked_clauses:
        risks_prompt = load_prompt("risks").format(
            output_language_name=lang_name,
            masked_clauses_json=json.dumps(masked_clauses, ensure_ascii=False),
        )
        risk_list, risks_status, _ = _generate_validated_section(
            provider=provider,
            prompt=risks_prompt,
            schema_cls=ClauseRiskList,
            fallback_instance=ClauseRiskList(),
        )
        clause_risks = risk_list.clauses
    else:
        clause_risks = []
        risks_status = "ok"

    return AnalysisBundle(
        summary=summary,
        fields=fields,
        clause_risks=clause_risks,
        summary_status=summary_status,
        fields_status=fields_status,
        risks_status=risks_status,
        model_used=model_used,
        language=output_language,
    )


def analyze_masked_document_combined(
    *,
    masked_text: str,
    masked_clauses: list[dict[str, str | int]],
    output_language: OutputLanguage,
    provider: LLMProvider,
    reading_level: ReadingLevel = "simple",
) -> AnalysisBundle | None:
    """Run summary, fields, clause risks, and deadlines in ONE LLM call for speed.

    Returns None when the response does not validate cleanly so callers can fall
    back to the per-section prompts without failing the job.
    """
    lang_name = _LANGUAGE_NAMES[output_language]
    disclaimer = DISCLAIMER_BY_LANG[output_language]
    prompt = load_prompt("combined_analysis").format(
        output_language_name=lang_name,
        reading_level=reading_level,
        disclaimer_text=disclaimer,
        masked_document_text=masked_text,
        masked_clauses_json=json.dumps(masked_clauses, ensure_ascii=False),
    )
    response = provider.generate_text(prompt, expect_json=True, temperature=0.1)
    try:
        raw_obj = extract_json_payload(response.text)
        validated = _CombinedAnalysisOutput.model_validate(raw_obj)
    except (ValueError, ValidationError):
        return None

    summary = validated.summary.model_copy(update={"disclaimer": disclaimer})
    return AnalysisBundle(
        summary=summary,
        fields=validated.fields,
        clause_risks=validated.clauses,
        summary_status="ok",
        fields_status="ok",
        risks_status="ok",
        model_used=response.model,
        language=output_language,
        deadlines=validated.deadlines,
    )


def get_pii_mapping(db: Session, document_id: str) -> dict[str, str]:
    """Load the reversible PII placeholder map for a document."""
    pii_row = db.get(DocumentPiiMap, document_id)
    if pii_row is None or not isinstance(pii_row.mapping_json, dict):
        return {}
    return {str(k): str(v) for k, v in pii_row.mapping_json.items()}


def run_and_persist_analysis(
    db: Session,
    document: Document,
    output_language: OutputLanguage,
    provider: LLMProvider,
    reading_level: ReadingLevel = "simple",
    include_combined_deadlines: bool = False,
) -> Analysis | tuple[Analysis, list[CombinedDeadlineItem] | None]:
    """Execute LLM analysis on masked DB pages/clauses and save an Analysis row."""
    pages = list(
        db.scalars(
            select(DocumentPage)
            .where(DocumentPage.document_id == document.id)
            .order_by(DocumentPage.page_no)
        ).all()
    )
    clauses = list(
        db.scalars(
            select(Clause)
            .where(Clause.document_id == document.id)
            .order_by(Clause.page_no, Clause.id)
        ).all()
    )

    pii_mapping = get_pii_mapping(db, document.id)
    masked_doc_text = "\n\n".join(
        f"[Page {page.page_no}]\n{page.masked_text}" for page in pages if page.masked_text
    )

    # Mask clause texts using the shared map so no raw PII ever leaves the server.
    masked_clause_inputs: list[dict[str, str | int]] = []
    for clause in clauses:
        masked_clause = mask_pii(clause.text, existing_mapping=pii_mapping)
        pii_mapping = masked_clause.mapping
        masked_clause_inputs.append(
            {
                "page_no": clause.page_no,
                "clause_no": clause.clause_no,
                "text": masked_clause.masked_text,
            }
        )

    # Prefer the single combined LLM call (4x fewer RPM slots & ~3x fewer tokens);
    # fall back cleanly to the per-section calls if combined JSON fails validation.
    bundle = analyze_masked_document_combined(
        masked_text=masked_doc_text,
        masked_clauses=masked_clause_inputs,
        output_language=output_language,
        provider=provider,
        reading_level=reading_level,
    )
    if bundle is None:
        bundle = analyze_masked_document(
            masked_text=masked_doc_text,
            masked_clauses=masked_clause_inputs,
            output_language=output_language,
            provider=provider,
            reading_level=reading_level,
        )

    risk_by_clause = {item.clause_no: item for item in bundle.clause_risks}
    for clause in clauses:
        matched = risk_by_clause.get(clause.clause_no)
        if matched is not None:
            clause.risk_level = matched.risk_level
            clause.risk_reason = matched.risk_reason
            clause.summary = matched.summary

    fields_payload = bundle.fields.model_dump()
    fields_payload["_meta"] = {
        "summary_status": bundle.summary_status,
        "fields_status": bundle.fields_status,
        "risks_status": bundle.risks_status,
        "clause_risks": [item.model_dump() for item in bundle.clause_risks],
    }

    analysis = Analysis(
        document_id=document.id,
        summary_json=bundle.summary.model_dump(),
        fields_json=fields_payload,
        language=bundle.language,
        model=bundle.model_used,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    if include_combined_deadlines:
        return analysis, bundle.deadlines
    return analysis


def get_latest_analysis(
    db: Session,
    document_id: str,
    language: OutputLanguage,
) -> Analysis | None:
    """Return the most recent saved Analysis for a document and language."""
    return db.scalar(
        select(Analysis)
        .where(Analysis.document_id == document_id, Analysis.language == language)
        .order_by(desc(Analysis.created_at))
        .limit(1)
    )
