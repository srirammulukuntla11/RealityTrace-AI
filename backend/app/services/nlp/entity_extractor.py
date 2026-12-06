"""Entity extraction engine using spaCy with lightweight rule-based fallback."""

from dataclasses import dataclass, field
from functools import lru_cache
import logging
import re
from typing import Dict, List, Optional, Tuple

import spacy

logger = logging.getLogger(__name__)

HONORIFIC_PERSON_PATTERN = re.compile(
    r"\b(?:Mr\.?|Ms\.?|Mrs\.?|Dr\.?|Officer|Guard|Inspector|Sgt\.?|Det\.?|Engineer|Admin)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\b"
)

LOCATION_CUE_PATTERN = re.compile(
    r"\b(?:(?:[A-Z][A-Za-z0-9_-]*\s+){0,2}(?:Server\s+Room|Control\s+Room|Main\s+Gate|Parking\s+Lot|Loading\s+Dock|Room|Gate|Hall|Building|Floor|Lobby|Lab|Office|Warehouse|Dock|Corridor|Wing|Vault|Station|Sector|Entrance|Exit)(?:\s+[A-Z0-9-]+)?)\b"
)

ORG_SUFFIX_PATTERN = re.compile(
    r"\b([A-Z][A-Za-z0-9&.-]*(?:\s+[A-Z][A-Za-z0-9&.-]*){0,3}\s+(?:Inc\.?|Corp\.?|Corporation|Ltd\.?|LLC|Security|Systems|Technologies|Solutions|Department|Division|Unit|Services|Labs))\b"
)

IDENTIFIER_PATTERN = re.compile(
    r"\b(?:Badge\s*#?\s*[A-Z0-9-]+|Terminal\s+[A-Z0-9-]+|Cabinet\s+#?\s*[A-Z0-9-]+|Camera\s+#?\s*[A-Z0-9-]+|Gate\s+#?\s*[A-Z0-9-]+|ID\s*[:#]?\s*[A-Z0-9-]+|Unit\s+[A-Z0-9-]+)\b",
    re.IGNORECASE,
)

# Common capitalized non-person tokens to suppress false positives in rule mode
STOP_CAPITALIZED = {
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December", "Page", "Note", "Alert",
    "Log", "Report", "Summary", "Incident", "Witness", "System", "Access",
}


@dataclass
class ExtractedEntities:
    """Structured named entities extracted from a text snippet or document."""

    people: List[str] = field(default_factory=list)
    organizations: List[str] = field(default_factory=list)
    locations: List[str] = field(default_factory=list)
    dates: List[str] = field(default_factory=list)
    identifiers: List[str] = field(default_factory=list)
    extraction_method: str = "spacy+rules"

    def to_dict(self) -> Dict[str, List[str]]:
        return {
            "people": self.people,
            "organizations": self.organizations,
            "locations": self.locations,
            "dates": self.dates,
            "identifiers": self.identifiers,
        }


@lru_cache(maxsize=1)
def _load_spacy_nlp() -> Tuple[Optional[spacy.language.Language], bool]:
    """Load en_core_web_sm if installed; otherwise fall back cleanly to rule-based extraction."""
    try:
        nlp = spacy.load("en_core_web_sm")
        return nlp, True
    except Exception:
        logger.info("spaCy model 'en_core_web_sm' not found; using rule-based entity extraction fallback.")
        return spacy.blank("en"), False


def _dedupe_preserve_order(values: List[str]) -> List[str]:
    seen: set[str] = set()
    result: List[str] = []
    for val in values:
        cleaned = " ".join(val.strip(" ,.;:()[]").split())
        if len(cleaned) < 2:
            continue
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            result.append(cleaned)
    return result


def extract_entities(text: str) -> ExtractedEntities:
    """Extract people, organizations, locations, dates, and identifiers from text."""
    if not text or not text.strip():
        return ExtractedEntities(extraction_method="none")

    nlp, has_model = _load_spacy_nlp()
    people: List[str] = []
    organizations: List[str] = []
    locations: List[str] = []
    dates: List[str] = []
    identifiers: List[str] = []

    if nlp is not None and has_model:
        doc = nlp(text[:100_000])
        for ent in doc.ents:
            val = ent.text.strip()
            if not val:
                continue
            if ent.label_ == "PERSON":
                if val not in STOP_CAPITALIZED:
                    people.append(val)
            elif ent.label_ == "ORG":
                organizations.append(val)
            elif ent.label_ in {"GPE", "LOC", "FAC"}:
                locations.append(val)
            elif ent.label_ in {"DATE", "TIME"}:
                dates.append(val)

    # Lightweight deterministic rules complement spaCy (and provide full fallback if model absent)
    for match in HONORIFIC_PERSON_PATTERN.finditer(text):
        people.append(match.group(1))

    for match in LOCATION_CUE_PATTERN.finditer(text):
        locations.append(match.group(0))

    for match in ORG_SUFFIX_PATTERN.finditer(text):
        organizations.append(match.group(1))

    for match in IDENTIFIER_PATTERN.finditer(text):
        identifiers.append(match.group(0))

    return ExtractedEntities(
        people=_dedupe_preserve_order(people),
        organizations=_dedupe_preserve_order(organizations),
        locations=_dedupe_preserve_order(locations),
        dates=_dedupe_preserve_order(dates),
        identifiers=_dedupe_preserve_order(identifiers),
        extraction_method="spacy+rules" if has_model else "rules_fallback",
    )
