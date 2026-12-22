"""Date/deadline detection (English & Telugu), relative offsets, and ICS export (FR12, FR13)."""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import dateparser
from pydantic import BaseModel, Field, ValidationError

from app.schemas.analysis import OutputLanguage
from app.services.analysis import extract_json_payload
from app.services.llm import LLMProvider
from app.services.prompts import load_prompt

_RELATIVE_EN_RE = re.compile(
    r"(?i)\b(?:"
    r"(?:within|in|before|not\s+later\s+than)\s+"
    r"(\d{1,3})\s*(days?|weeks?|months?)"
    r"(?:\s+(?:of|from|after)\s+[a-z0-9\s,\-]{3,40})?"
    r"|(?:with|give|upon)\s+(\d{1,3})\s*(days?|weeks?|months?)"
    r"\s+(?:prior\s+)?(?:written\s+)?notice"
    r")"
)
_RELATIVE_TE_RE = re.compile(
    r"(\d{1,3})\s*(రోజుల?|వారాల?|నెలల?)\s*(?:లోపు|లోగా|లో|తర్వాత)"
)
_ABSOLUTE_EN_RE = re.compile(
    r"\b(?:"
    r"\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}"
    r"|\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}(?:st|nd|rd|th)?\s+"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"(?:\s*,?\s*\d{4})?"
    r"|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s*\d{4})?"
    r")\b",
    re.IGNORECASE,
)

# Normalize common Telugu month names to English so dateparser resolves them reliably.
_TELUGU_MONTHS: dict[str, str] = {
    "జనవరి": "January",
    "ఫిబ్రవరి": "February",
    "మార్చి": "March",
    "ఏప్రిల్": "April",
    "మే": "May",
    "జూన్": "June",
    "జూలై": "July",
    "ఆగస్టు": "August",
    "సెప్టెంబర్": "September",
    "అక్టోబర్": "October",
    "నవంబర్": "November",
    "డిసెంబర్": "December",
}
_LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "te": "Telugu (తెలుగు)",
}


@dataclass(frozen=True)
class DetectedDeadline:
    """Normalized deadline candidate extracted from document text."""

    title: str
    due_date: date | None
    base_text: str
    relative_days: int | None = None

    @property
    def needs_base_date(self) -> bool:
        return self.due_date is None and self.relative_days is not None


class _LLMDeadlineItem(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    due_date: str | None = None
    base_text: str = Field(min_length=1, max_length=500)
    relative_days: int | None = None


class _LLMDeadlineList(BaseModel):
    deadlines: list[_LLMDeadlineItem] = Field(default_factory=list)


def _normalize_telugu_months(text: str) -> str:
    normalized = text
    for te_month, en_month in _TELUGU_MONTHS.items():
        normalized = normalized.replace(te_month, en_month)
    return normalized


def _unit_to_days(amount: int, unit: str) -> int:
    lowered = unit.lower()
    if lowered.startswith(("week", "వార")):
        return amount * 7
    if lowered.startswith(("month", "నెల")):
        return amount * 30
    return amount


def parse_relative_days(base_text: str) -> int | None:
    """Extract day offset from an English or Telugu relative deadline phrase."""
    en_match = _RELATIVE_EN_RE.search(base_text)
    if en_match:
        amount_str = en_match.group(1) or en_match.group(3)
        unit_str = en_match.group(2) or en_match.group(4)
        return _unit_to_days(int(amount_str), unit_str)
    te_match = _RELATIVE_TE_RE.search(base_text)
    if te_match:
        return _unit_to_days(int(te_match.group(1)), te_match.group(2))
    return None


def parse_absolute_date(raw_date: str, default_year: int | None = None) -> date | None:
    """Parse an English or Telugu absolute date string using dateparser."""
    normalized = _normalize_telugu_months(raw_date.strip())
    settings: dict[str, object] = {
        "DATE_ORDER": "DMY",
        "PREFER_DATES_FROM": "future",
    }
    if default_year is not None:
        settings["RELATIVE_BASE"] = datetime(default_year, 1, 1)
    parsed = dateparser.parse(normalized, languages=["en", "te", "hi"], settings=settings)
    if parsed is None:
        return None
    return parsed.date()


def compute_due_date_from_base(base_date: date, base_text: str) -> date | None:
    """Resolve a relative deadline text to a concrete due date given base_date."""
    offset = parse_relative_days(base_text)
    if offset is None:
        return None
    return base_date + timedelta(days=offset)


def _sentence_for_span(text: str, start: int, end: int) -> str:
    line_start = max(text.rfind("\n", 0, start) + 1, 0)
    line_end = text.find("\n", end)
    if line_end == -1:
        line_end = len(text)
    snippet = text[line_start:line_end].strip()
    if len(snippet) > 220:
        clip_start = max(line_start, start - 60)
        clip_end = min(line_end, end + 120)
        snippet = text[clip_start:clip_end].strip()
    return snippet


def _short_title_from_context(context: str, relative_days: int | None) -> str:
    lowered = context.lower()
    if "reply" in lowered or "సమాధానం" in context:
        return "Reply deadline" if "సమాధానం" not in context else "సమాధానం గడువు"
    if "notice" in lowered or "నోటీసు" in context:
        return "Notice deadline" if "నోటీసు" not in context else "నోటీసు గడువు"
    if "rent" in lowered or "అద్దె" in context:
        return "Rent payment deadline" if "అద్దె" not in context else "అద్దె చెల్లింపు గడువు"
    if "terminate" in lowered or "రద్దు" in context:
        return "Termination notice period" if "రద్దు" not in context else "రద్దు నోటీసు గడువు"
    if relative_days is not None:
        return f"Action within {relative_days} days"
    return "Document date / deadline"


def _extract_regex_deadlines(
    text: str,
    base_date: date | None = None,
) -> list[DetectedDeadline]:
    found: list[DetectedDeadline] = []
    seen_keys: set[tuple[date | None, int | None, str]] = set()
    normalized_text = _normalize_telugu_months(text)

    for pattern in (_RELATIVE_EN_RE, _RELATIVE_TE_RE):
        for match in pattern.finditer(text):
            if pattern is _RELATIVE_EN_RE:
                amount_str = match.group(1) or match.group(3)
                unit_str = match.group(2) or match.group(4)
            else:
                amount_str = match.group(1)
                unit_str = match.group(2)
            days = _unit_to_days(int(amount_str), unit_str)
            context = _sentence_for_span(text, match.start(), match.end())
            due = (base_date + timedelta(days=days)) if base_date is not None else None
            key = (due, days, context.lower()[:80])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            found.append(
                DetectedDeadline(
                    title=_short_title_from_context(context, days),
                    due_date=due,
                    base_text=context,
                    relative_days=days,
                )
            )

    for match in _ABSOLUTE_EN_RE.finditer(normalized_text):
        raw_match = match.group(0)
        parsed_date = parse_absolute_date(raw_match)
        if parsed_date is None:
            continue
        context = _sentence_for_span(normalized_text, match.start(), match.end())
        key = (parsed_date, None, context.lower()[:80])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        found.append(
            DetectedDeadline(
                title=_short_title_from_context(context, None),
                due_date=parsed_date,
                base_text=context,
                relative_days=None,
            )
        )

    return found


def _extract_llm_deadlines(
    masked_text: str,
    output_language: OutputLanguage,
    llm_provider: LLMProvider,
    base_date: date | None = None,
) -> list[DetectedDeadline]:
    prompt = load_prompt("dates").format(
        output_language_name=_LANGUAGE_NAMES[output_language],
        masked_document_text=masked_text,
    )
    response = llm_provider.generate_text(prompt, expect_json=True, temperature=0.0)
    try:
        parsed = _LLMDeadlineList.model_validate(extract_json_payload(response.text))
    except (ValueError, ValidationError):
        return []

    results: list[DetectedDeadline] = []
    for item in parsed.deadlines:
        parsed_due = parse_absolute_date(item.due_date) if item.due_date else None
        rel_days = item.relative_days or parse_relative_days(item.base_text)
        if parsed_due is None and rel_days is not None and base_date is not None:
            parsed_due = base_date + timedelta(days=rel_days)
        results.append(
            DetectedDeadline(
                title=item.title.strip()[:255],
                due_date=parsed_due,
                base_text=item.base_text.strip()[:500],
                relative_days=rel_days,
            )
        )
    return results


def detect_deadlines(
    masked_text: str,
    *,
    output_language: OutputLanguage = "en",
    base_date: date | None = None,
    llm_provider: LLMProvider | None = None,
) -> list[DetectedDeadline]:
    """Detect absolute dates and relative deadlines using regex + dateparser + optional LLM."""
    combined = _extract_regex_deadlines(masked_text, base_date=base_date)

    if llm_provider is not None and llm_provider.is_enabled and masked_text.strip():
        llm_items = _extract_llm_deadlines(
            masked_text=masked_text,
            output_language=output_language,
            llm_provider=llm_provider,
            base_date=base_date,
        )
        seen = {(d.due_date, d.relative_days, d.base_text.lower()[:60]) for d in combined}
        for item in llm_items:
            key = (item.due_date, item.relative_days, item.base_text.lower()[:60])
            if key not in seen:
                seen.add(key)
                combined.append(item)

    return combined


def _escape_ics_text(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def build_ics_calendar(
    *,
    deadline_id: str,
    title: str,
    due_date: date,
    description: str,
) -> str:
    """Generate a valid RFC 5545 .ics calendar file with 7-day, 1-day, and same-day alarms."""
    dtstamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    dtstart = due_date.strftime("%Y%m%d")
    dtend = (due_date + timedelta(days=1)).strftime("%Y%m%d")
    summary = _escape_ics_text(title)
    desc = _escape_ics_text(
        f"{description}\n\nReminder from DigiLEx (information, not legal advice)."
    )

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//DigiLEx//Legal Deadline Reminders//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{deadline_id}@digilex.app",
        f"DTSTAMP:{dtstamp}",
        f"DTSTART;VALUE=DATE:{dtstart}",
        f"DTEND;VALUE=DATE:{dtend}",
        f"SUMMARY:{summary}",
        f"DESCRIPTION:{desc}",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:7 days left: {summary}",
        "TRIGGER:-P7D",
        "END:VALARM",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:1 day left: {summary}",
        "TRIGGER:-P1D",
        "END:VALARM",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:Due today: {summary}",
        "TRIGGER:PT9H",
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
        "",
    ]
    return "\r\n".join(lines)
