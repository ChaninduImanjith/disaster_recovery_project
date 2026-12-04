"""Localization and text normalization helpers for Sri Lankan disaster queries."""

import re

AREA_ALIASES: dict[str, str] = {
    "colombo": "colombo",
    "kolamba": "colombo",
    "කොළඹ": "colombo",
    "கொழும்பு": "colombo",
    "ratnapura": "ratnapura",
    "rathnapura": "ratnapura",
    "රත්නපුර": "ratnapura",
    "රත්නපුරය": "ratnapura",
    "ரத்தினபுரி": "ratnapura",
    "kegalle": "kegalle",
    "kaegalla": "kegalle",
    "කෑගල්ල": "kegalle",
    "கேகாலை": "kegalle",
}

LOCALIZED_TERM_MAP: dict[str, str] = {
    # Sinhala disaster & relief terms
    "ගංවතුර": "flood",
    "වතුර": "flood",
    "ganwatura": "flood",
    "wathura": "flood",
    "නායයෑම": "landslide",
    "නායයාම": "landslide",
    "nayayama": "landslide",
    "පාර වැහිලා": "blocked route",
    "පාර අවහිර": "blocked route",
    "සහන මධ්‍යස්ථාන": "relief shelter",
    "නවාතැන්": "temporary shelter",
    "ආරක්ෂිත ස්ථාන": "temporary shelter",
    "හදිසි": "immediate danger",
    # Tamil disaster & relief terms
    "வெள்ளம்": "flood",
    "நிலச்சரிவு": "landslide",
    "சாலை மூடப்பட்டது": "blocked route",
    "நிவாரண மையம்": "relief shelter",
    "தற்காலிக முகாம்": "temporary shelter",
}

NEGATION_PATTERNS: tuple[str, ...] = (
    r"\bno\s+{term}\b",
    r"\bnot\s+{term}\b",
    r"\bwithout\s+{term}\b",
    r"\bnot\s+a\s+{term}\b",
)


def normalize_token(value: str) -> str:
    """Normalize identifiers and user values to snake_case lowercase."""
    return value.strip().lower().replace("-", "_").replace(" ", "_")


def normalize_area(area: str) -> str:
    """Resolve English, transliterated, Sinhala, or Tamil area names."""
    cleaned = area.strip().lower()
    if cleaned in AREA_ALIASES:
        return AREA_ALIASES[cleaned]
    return normalize_token(area)


def expand_localized_terms(text: str) -> str:
    """Append canonical English equivalents when localized terms appear."""
    lowered = text.lower()
    expansions = [
        english
        for localized, english in LOCALIZED_TERM_MAP.items()
        if localized in lowered
    ]
    if not expansions:
        return lowered
    return f"{lowered} {' '.join(expansions)}"


def contains_term(text: str, term: str) -> bool:
    """Check if term appears as a whole word/phrase and is not negated."""
    escaped = re.escape(term.lower())
    pattern = rf"(?<!\w){escaped}(?!\w)"
    if not re.search(pattern, text):
        return False

    for neg_template in NEGATION_PATTERNS:
        neg_pattern = neg_template.format(term=escaped)
        if re.search(neg_pattern, text):
            return False
    return True
