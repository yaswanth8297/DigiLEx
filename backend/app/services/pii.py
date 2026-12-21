"""PII masking and reversible restoration using Presidio (optional) + regex (FR15)."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

# Deterministic regex rules for Indian and general PII (always active).
_AADHAAR_RE = re.compile(r"(?<!\d)(?:[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4})(?!\d)")
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?|91[\s-]|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
_LABELED_NAME_RE = re.compile(
    r"(?i)\b(?:tenant|landlord|lessor|lessee|party\s*[ab12]|complainant|respondent|"
    r"accused|borrower|lender|applicant|owner|name|s/o|d/o|w/o)"
    r"\s*[:\-]\s*"
    r"(?:mr\.?|mrs\.?|ms\.?|dr\.?|sri\.?|smt\.?)?\s*"
    r"((?-i:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,3}))"
)
_HONORIFIC_NAME_RE = re.compile(
    r"\b(?:Mr\.?|Mrs\.?|Ms\.?|Dr\.?|Sri\.?|Smt\.?)\s+"
    r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})"
)
_PLACEHOLDER_RE = re.compile(r"\[(?:AADHAAR|PAN|EMAIL|PHONE|PERSON)_\d+\]")

_PATTERN_SPECS: tuple[tuple[str, re.Pattern[str], int], ...] = (
    ("EMAIL", _EMAIL_RE, 0),
    ("PAN", _PAN_RE, 0),
    ("AADHAAR", _AADHAAR_RE, 0),
    ("PHONE", _PHONE_RE, 0),
    ("PERSON", _LABELED_NAME_RE, 1),
    ("PERSON", _HONORIFIC_NAME_RE, 1),
)


@dataclass(frozen=True)
class PiiSpan:
    """Character span matched as personally identifiable information."""

    start: int
    end: int
    label: str
    value: str


@dataclass(frozen=True)
class MaskResult:
    """Masked text paired with its reversible placeholder -> original mapping."""

    masked_text: str
    mapping: dict[str, str]


@lru_cache(maxsize=1)
def _load_presidio_analyzer() -> Any | None:
    """Load Microsoft Presidio AnalyzerEngine when installed in the environment."""
    try:
        from presidio_analyzer import AnalyzerEngine

        return AnalyzerEngine()
    except Exception:
        return None


def _collect_presidio_spans(text: str) -> list[PiiSpan]:
    analyzer = _load_presidio_analyzer()
    if analyzer is None:
        return []

    entity_map = {
        "PERSON": "PERSON",
        "EMAIL_ADDRESS": "EMAIL",
        "PHONE_NUMBER": "PHONE",
        "IN_AADHAAR": "AADHAAR",
        "IN_PAN": "PAN",
    }
    try:
        results = analyzer.analyze(
            text=text,
            language="en",
            entities=list(entity_map.keys()),
        )
    except Exception:
        return []

    spans: list[PiiSpan] = []
    for item in results:
        label = entity_map.get(item.entity_type)
        if not label:
            continue
        value = text[item.start : item.end]
        if value.strip():
            spans.append(PiiSpan(start=item.start, end=item.end, label=label, value=value))
    return spans


def _collect_regex_spans(text: str) -> list[PiiSpan]:
    spans: list[PiiSpan] = []
    for label, pattern, group_idx in _PATTERN_SPECS:
        for match in pattern.finditer(text):
            start, end = match.span(group_idx)
            value = match.group(group_idx).strip()
            if not value or _PLACEHOLDER_RE.fullmatch(value):
                continue
            spans.append(PiiSpan(start=start, end=end, label=label, value=value))
    return spans


def _merge_non_overlapping(spans: list[PiiSpan]) -> list[PiiSpan]:
    """Keep the longest/highest-priority spans without overlaps."""
    priority = {"EMAIL": 0, "PAN": 1, "AADHAAR": 2, "PHONE": 3, "PERSON": 4}
    ordered = sorted(
        spans,
        key=lambda s: (s.start, -(s.end - s.start), priority.get(s.label, 9)),
    )
    accepted: list[PiiSpan] = []
    for span in ordered:
        if any(not (span.end <= cur.start or span.start >= cur.end) for cur in accepted):
            continue
        accepted.append(span)
    return sorted(accepted, key=lambda s: s.start)


def mask_pii(
    text: str,
    existing_mapping: dict[str, str] | None = None,
) -> MaskResult:
    """Mask PII values in text using deterministic placeholders.

    Reuses `existing_mapping` (placeholder -> original) so repeated values across
    pages receive the same placeholder.
    """
    mapping: dict[str, str] = dict(existing_mapping or {})
    reverse_lookup: dict[tuple[str, str], str] = {}
    counters: dict[str, int] = {}

    for placeholder, original in mapping.items():
        match = re.fullmatch(r"\[([A-Z]+)_(\d+)\]", placeholder)
        if match:
            label, idx_str = match.group(1), match.group(2)
            idx = int(idx_str)
            counters[label] = max(counters.get(label, 0), idx)
            reverse_lookup[(label, original)] = placeholder

    raw_spans = _collect_regex_spans(text) + _collect_presidio_spans(text)
    spans = _merge_non_overlapping(raw_spans)
    if not spans:
        return MaskResult(masked_text=text, mapping=mapping)

    parts: list[str] = []
    cursor = 0
    for span in spans:
        parts.append(text[cursor : span.start])
        key = (span.label, span.value)
        placeholder = reverse_lookup.get(key)
        if placeholder is None:
            next_idx = counters.get(span.label, 0) + 1
            counters[span.label] = next_idx
            placeholder = f"[{span.label}_{next_idx}]"
            mapping[placeholder] = span.value
            reverse_lookup[key] = placeholder
        parts.append(placeholder)
        cursor = span.end
    parts.append(text[cursor:])

    return MaskResult(masked_text="".join(parts), mapping=mapping)


def mask_pages(texts: Iterable[str]) -> tuple[list[str], dict[str, str]]:
    """Mask a sequence of page texts while sharing one reversible PII map."""
    shared_mapping: dict[str, str] = {}
    masked_pages: list[str] = []
    for text in texts:
        result = mask_pii(text, existing_mapping=shared_mapping)
        masked_pages.append(result.masked_text)
        shared_mapping = result.mapping
    return masked_pages, shared_mapping


def restore_pii(text: str, mapping: dict[str, str]) -> str:
    """Restore masked placeholders back to their original PII values for display."""
    restored = text
    for placeholder, original in mapping.items():
        restored = restored.replace(placeholder, original)
    return restored
