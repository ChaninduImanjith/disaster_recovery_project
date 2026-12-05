"""Localization and text normalization helpers for Sri Lankan disaster queries."""

import difflib
import re
from typing import Iterable

from .config import FUZZY_AREA_CUTOFF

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
    "kalutara": "kalutara",
    "kaluthara": "kalutara",
    "කළුතර": "kalutara",
    "களுத்துறை": "kalutara",
    "galle": "galle",
    "gaalla": "galle",
    "ගාල්ල": "galle",
    "காலி": "galle",
    "matara": "matara",
    "mathara": "matara",
    "මාතර": "matara",
    "மாத்தறை": "matara",
    "kandy": "kandy",
    "mahanuwara": "kandy",
    "මහනුවර": "kandy",
    "கண்டி": "kandy",
    "nuwara eliya": "nuwara_eliya",
    "nuwara_eliya": "nuwara_eliya",
    "නුවරඑළිය": "nuwara_eliya",
    "நுவரெலியா": "nuwara_eliya",
    "badulla": "badulla",
    "බදුල්ල": "badulla",
    "பதுளை": "badulla",
}

LOCALIZED_TERM_MAP: dict[str, str] = {
    # Sinhala & Singlish disaster & relief terms
    "ගංවතුර": "flood",
    "වතුර": "flood",
    "ganwatura": "flood",
    "wathura": "flood",
    "vathura": "flood",
    "නායයෑම": "landslide",
    "නායයාම": "landslide",
    "nayayama": "landslide",
    "පාර වැහිලා": "blocked route",
    "පාර අවහිර": "blocked route",
    "paara wahila": "blocked route",
    "para wahila": "blocked route",
    "සහන මධ්‍යස්ථාන": "relief shelter",
    "සහන": "relief",
    "sahana": "relief",
    "නවාතැන්": "temporary shelter",
    "ආරක්ෂිත ස්ථාන": "temporary shelter",
    "හදිසි": "immediate danger",
    "hadisi": "immediate danger",
    # Tamil & Tanglish disaster & relief terms
    "வெள்ளம்": "flood",
    "vellam": "flood",
    "நிலச்சரிவு": "landslide",
    "nilachcharivu": "landslide",
    "சாலை மூடப்பட்டது": "blocked route",
    "நிவாரண மையம்": "relief shelter",
    "தற்காலிக முகாம்": "temporary shelter",
    "அவசர": "immediate danger",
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


def suggest_closest_area(area: str, known_areas: Iterable[str]) -> str | None:
    """Return the closest matching known area for a typo, or None."""
    normalized_input = normalize_area(area)
    area_map = {normalize_area(item): item for item in known_areas}
    matches = difflib.get_close_matches(
        normalized_input,
        list(area_map.keys()),
        n=1,
        cutoff=FUZZY_AREA_CUTOFF,
    )
    if not matches:
        return None
    return area_map[matches[0]]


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
