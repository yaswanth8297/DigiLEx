"""Clause segmentation service keeping original page numbers (PRD section 5 step 4)."""

import re
from dataclasses import dataclass

_CLAUSE_START_RE = re.compile(
    r"^(?:"
    r"(?:clause|section|article|schedule|annexure)\s+[0-9A-Za-z.\-]+"
    r"|(?:धारा|खंड)\s+[0-9]+"
    r"|(?:నిబంధన|షరతు)\s+[0-9]+"
    r"|\d+(?:\.\d+)*[\).:]\s+"
    r"|\([a-zA-Z0-9ivxIVX]+\)\s+"
    r"|[a-zA-Z]\)\s+"
    r")",
    re.IGNORECASE,
)

_NUMBER_EXTRACT_RE = re.compile(
    r"^(?:(?:clause|section|article|धारा|खंड|నిబంధన|షరతు)\s+)?([0-9]+(?:\.[0-9]+)*|[a-zA-Z])",
    re.IGNORECASE,
)

_HEADING_RE = re.compile(
    r"^(?:[A-Z][A-Z0-9\s\-&/]{3,60}|TERMS AND CONDITIONS|నిబంధనలు|షరతులు|शर्तें)$"
)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?।])\s+")
_MAX_UNNUMBERED_CHUNK_CHARS = 650


@dataclass(frozen=True)
class ClauseSegment:
    """Single segmented clause anchored to its source page."""

    page_no: int
    clause_no: str
    text: str


def _extract_clause_no(line: str, fallback_index: int) -> str:
    stripped = line.strip()
    paren_match = re.match(r"^\(([a-zA-Z0-9ivxIVX]+)\)", stripped)
    if paren_match:
        return paren_match.group(1)
    num_match = _NUMBER_EXTRACT_RE.match(stripped)
    if num_match:
        return num_match.group(1)
    return str(fallback_index)


def _split_long_block(block: str, max_chars: int = _MAX_UNNUMBERED_CHUNK_CHARS) -> list[str]:
    if len(block) <= max_chars:
        return [block]

    sentences = _SENTENCE_SPLIT_RE.split(block)
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        extra = len(sentence) + (1 if current else 0)
        if current and current_len + extra > max_chars:
            chunks.append(" ".join(current))
            current = [sentence]
            current_len = len(sentence)
        else:
            current.append(sentence)
            current_len += extra

    if current:
        chunks.append(" ".join(current))
    return chunks


def segment_page_into_clauses(page_no: int, text: str) -> list[ClauseSegment]:
    """Split a single page's text into numbered clauses using headings, numbering, and rules."""
    cleaned_lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not cleaned_lines:
        return []

    raw_blocks: list[tuple[str | None, list[str]]] = []
    current_no: str | None = None
    current_lines: list[str] = []
    seq_counter = 1

    def flush() -> None:
        nonlocal current_no, current_lines
        if current_lines:
            raw_blocks.append((current_no, current_lines))
        current_no = None
        current_lines = []

    for line in cleaned_lines:
        if _CLAUSE_START_RE.match(line):
            flush()
            current_no = _extract_clause_no(line, seq_counter)
            seq_counter += 1
            current_lines.append(line)
        elif _HEADING_RE.match(line) and not current_lines:
            current_lines.append(line)
        elif _HEADING_RE.match(line) and current_lines:
            flush()
            current_lines.append(line)
        else:
            current_lines.append(line)
    flush()

    segments: list[ClauseSegment] = []
    auto_no = 1
    for explicit_no, lines in raw_blocks:
        combined = " ".join(lines).strip()
        if not combined:
            continue
        chunks = _split_long_block(combined)
        for chunk_idx, chunk in enumerate(chunks):
            if explicit_no is not None:
                clause_no = explicit_no if chunk_idx == 0 else f"{explicit_no}.{chunk_idx}"
            else:
                clause_no = str(auto_no)
            auto_no += 1
            segments.append(ClauseSegment(page_no=page_no, clause_no=clause_no, text=chunk))

    return segments


def segment_clauses(pages: list[tuple[int, str]]) -> list[ClauseSegment]:
    """Segment all (page_no, text) pairs into ordered ClauseSegment records."""
    all_segments: list[ClauseSegment] = []
    for page_no, page_text in pages:
        all_segments.extend(segment_page_into_clauses(page_no=page_no, text=page_text))
    return all_segments


_SECTION_REF_RE = re.compile(
    r"(?:"
    r"(?:Section|Sec\.?|u/s|Article|Art\.?|Clause|Rule|Order)\s+"
    r"[0-9IVX]+(?:\([0-9a-zA-Z]+\))*(?:\s+Rule\s+[0-9]+[A-Za-z]*)?"
    r"|\b(?:IPC|BNS|BNSS|BSA|CrPC|CPC|TPA|NI\s+Act|RTI\s+Act|ICA|CPA)\b"
    r")",
    re.IGNORECASE,
)


def extract_section_references(text: str) -> list[str]:
    """Extract unique statutory section, article, order/rule, and Act references from a clause."""
    seen: set[str] = set()
    refs: list[str] = []
    for match in _SECTION_REF_RE.findall(text or ""):
        cleaned = re.sub(r"\s+", " ", match).strip(" .,;:")
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            refs.append(cleaned)
    return refs


def format_clause_wording(
    *,
    text: str,
    summary: str | None,
    risk_level: str | None,
    risk_reason: str | None,
    mode: str,
) -> str:
    """Return formal legal wording for professional mode or citizen wording for plain mode."""
    if mode == "professional":
        refs = extract_section_references(text)
        ref_note = f" Referenced provisions: {', '.join(refs)}." if refs else ""
        risk_note = (
            f" Risk classification: {risk_level.upper()} — {risk_reason}."
            if risk_level and risk_reason
            else ""
        )
        return f"{text.strip()}{ref_note}{risk_note}".strip()
    return (summary or risk_reason or text).strip()
