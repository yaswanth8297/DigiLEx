"""Unicode script and language detection for English, Telugu, and Devanagari (FR5)."""

from dataclasses import dataclass

# Common markers distinguishing Hindi vs Sanskrit inside Devanagari script.
_SANSKRIT_MARKERS = (
    "अपि",
    "एव",
    "इति",
    "तथा",
    "यथा",
    "चैव",
    "भवेत्",
    "अस्ति",
    "सन्ति",
    "विधेयः",
)
_HINDI_MARKERS = (
    "है",
    "हैं",
    "के",
    "का",
    "की",
    "में",
    "से",
    "को",
    "नहीं",
    "और",
    "द्वारा",
    "किया",
    "जाता",
)


@dataclass(frozen=True)
class LanguageDetectionResult:
    """Detected primary language, script, and share of letters per script."""

    language: str
    script: str
    confidence: float
    script_shares: dict[str, float]
    tesseract_langs: str


def _count_scripts(text: str) -> dict[str, int]:
    counts = {"latin": 0, "telugu": 0, "devanagari": 0}
    for char in text:
        code = ord(char)
        if 0x0C00 <= code <= 0x0C7F:
            counts["telugu"] += 1
        elif 0x0900 <= code <= 0x097F:
            counts["devanagari"] += 1
        elif ("A" <= char <= "Z") or ("a" <= char <= "z"):
            counts["latin"] += 1
    return counts


def _classify_devanagari(text: str) -> tuple[str, float]:
    words = text.split()
    hindi_hits = sum(
        1 for word in words if any(m == word.strip("।.,;:!?()") for m in _HINDI_MARKERS)
    )
    sanskrit_hits = sum(
        1 for word in words if any(m == word.strip("।.,;:!?()") for m in _SANSKRIT_MARKERS)
    )
    if sanskrit_hits > hindi_hits and sanskrit_hits > 0:
        return "sa", 0.65
    if hindi_hits > 0:
        return "hi", 0.85
    # Best-effort default for Devanagari legal documents when lexical markers are absent.
    return "hi", 0.6


def detect_language_and_script(text: str) -> LanguageDetectionResult:
    """Detect English, Telugu, or Devanagari (Hindi/Sanskrit) from Unicode script counts."""
    counts = _count_scripts(text)
    total = sum(counts.values())
    if total == 0:
        return LanguageDetectionResult(
            language="en",
            script="latin",
            confidence=0.0,
            script_shares={"latin": 0.0, "telugu": 0.0, "devanagari": 0.0},
            tesseract_langs="eng",
        )

    shares = {script: round(count / total, 4) for script, count in counts.items()}
    dominant_script = max(counts, key=lambda key: counts[key])
    dominant_share = shares[dominant_script]

    if dominant_script == "telugu":
        tess = "tel+eng" if shares["latin"] >= 0.1 else "tel"
        return LanguageDetectionResult(
            language="te",
            script="telugu",
            confidence=dominant_share,
            script_shares=shares,
            tesseract_langs=tess,
        )

    if dominant_script == "devanagari":
        lang, marker_conf = _classify_devanagari(text)
        tess = "san+hin+eng" if lang == "sa" else "hin+san+eng"
        return LanguageDetectionResult(
            language=lang,
            script="devanagari",
            confidence=round(min(dominant_share, marker_conf), 4),
            script_shares=shares,
            tesseract_langs=tess,
        )

    if shares["telugu"] >= 0.15:
        tess = "eng+tel"
    elif shares["devanagari"] >= 0.15:
        tess = "eng+hin+san"
    else:
        tess = "eng"

    return LanguageDetectionResult(
        language="en",
        script="latin",
        confidence=dominant_share,
        script_shares=shares,
        tesseract_langs=tess,
    )


def tesseract_langs_for_hint(language_hint: str | None) -> str:
    """Map an optional user/document language hint to Tesseract -l language codes."""
    if not language_hint:
        return "eng+tel+hin+san"
    normalized = language_hint.strip().lower()
    mapping = {
        "en": "eng",
        "eng": "eng",
        "english": "eng",
        "te": "tel+eng",
        "tel": "tel+eng",
        "telugu": "tel+eng",
        "hi": "hin+eng",
        "hin": "hin+eng",
        "hindi": "hin+eng",
        "sa": "san+eng",
        "san": "san+eng",
        "sanskrit": "san+eng",
        "devanagari": "hin+san+eng",
    }
    return mapping.get(normalized, "eng+tel+hin+san")
