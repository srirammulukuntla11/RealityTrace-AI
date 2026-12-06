"""Timestamp intelligence: extraction, normalization, precision grading, and uncertainty tracking."""

from dataclasses import dataclass, field
from datetime import datetime
import re
from typing import List, Optional

import dateparser

MONTH_NAMES = (
    "January|February|March|April|May|June|July|August|September|October|November|December|"
    "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
)

APPROX_PATTERN = re.compile(
    r"\b(?:around|approx\.?|approximately|about|roughly|nearly|circa|morning|afternoon|evening|night|late|early)\b|~",
    re.IGNORECASE,
)

TIMEZONE_PATTERN = re.compile(
    r"\b(UTC|GMT|IST|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\b|([+-]\d{2}:?\d{2})|(Z)\b"
)

TIME_PART_PATTERN = re.compile(
    r"(?:(?<!\d)\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:AM|PM|am|pm))?(?!\d)|(?<!\d)\d{1,2}\s*(?:AM|PM|am|pm)\b)"
)

# Ordered candidate date/time patterns from most specific to broader expressions
TIMESTAMP_PATTERNS = [
    # ISO 8601 full date-time with optional timezone
    re.compile(
        r"\b\d{4}-\d{2}-\d{2}[T\s]\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:Z|[+-]\d{2}:?\d{2}|UTC|GMT|IST|EST|PST))?\b"
    ),
    # Month-first or day-first written dates with optional approximate/time phrase
    re.compile(
        rf"(?:\b(?:around|approx\.?|approximately|about|roughly)\s+)?\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{MONTH_NAMES})\.?,?\s+\d{{4}}(?:[,\s]+(?:at|around|approx\.?|about)?\s*\d{{1,2}}(?::\d{{2}})?(?::\d{{2}})?\s*(?:AM|PM|am|pm)?)?(?:\s*(?:UTC|GMT|IST|EST|PST))?\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?:{MONTH_NAMES})\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}(?:[,\s]+(?:at|around|approx\.?|about)?\s*\d{{1,2}}(?::\d{{2}})?(?::\d{{2}})?\s*(?:AM|PM|am|pm)?)?(?:\s*(?:UTC|GMT|IST|EST|PST))?\b",
        re.IGNORECASE,
    ),
    # Slash or dash numeric date with optional time (e.g., 12/01/2026 14:30 or 01-12-2026 at 5 PM)
    re.compile(
        r"\b\d{1,4}[/-]\d{1,2}[/-]\d{2,4}(?:[,\s]+(?:at|around|approx\.?|about)?\s*\d{1,2}(?::\d{2})?(?::\d{2})?\s*(?:AM|PM|am|pm)?)?\b",
        re.IGNORECASE,
    ),
    # ISO date-only (2026-12-01)
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    # Time-only expression (captured to preserve original text and mark uncertainty without inventing date)
    re.compile(
        r"(?:\b(?:around|approx\.?|approximately|about|at)\s+)?\b(?:\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM|am|pm)?|\d{1,2}\s*(?:AM|PM|am|pm))\b",
        re.IGNORECASE,
    ),
]


@dataclass
class ParsedTimestamp:
    """Normalized timestamp result preserving original text and precision metadata."""

    original_timestamp: str
    normalized_timestamp: Optional[str]
    precision: str  # "exact" | "approximate" | "date_only" | "unknown"
    timezone: Optional[str] = None
    uncertainty_notes: List[str] = field(default_factory=list)


def _extract_timezone(raw: str) -> Optional[str]:
    match = TIMEZONE_PATTERN.search(raw)
    if not match:
        return None
    for group in match.groups():
        if group:
            return group.upper()
    return None


def _has_calendar_date(raw: str) -> bool:
    """Return True if the candidate expression contains an explicit calendar date (not time-only)."""
    if re.search(r"(?<!\d)\d{4}-\d{1,2}-\d{1,2}(?!\d)", raw):
        return True
    if re.search(r"(?<!\d)\d{1,4}[/-]\d{1,2}[/-]\d{2,4}(?!\d)", raw):
        return True
    if re.search(rf"\b(?:{MONTH_NAMES})\b", raw, re.IGNORECASE):
        return True
    return False


def normalize_timestamp_expression(raw: str) -> ParsedTimestamp:
    """
    Normalize a raw date/time expression without ever inventing missing calendar dates.
    """
    cleaned = " ".join(raw.strip().split())
    if not cleaned:
        return ParsedTimestamp(
            original_timestamp="",
            normalized_timestamp=None,
            precision="unknown",
            timezone=None,
            uncertainty_notes=["No timestamp expression provided."],
        )

    tz = _extract_timezone(cleaned)
    has_date = _has_calendar_date(cleaned)
    has_time = bool(TIME_PART_PATTERN.search(cleaned))
    is_approx = bool(APPROX_PATTERN.search(cleaned))
    notes: List[str] = []

    if not has_date:
        notes.append(
            "Time-only expression without an explicit calendar date; calendar date was not invented."
        )
        return ParsedTimestamp(
            original_timestamp=cleaned,
            normalized_timestamp=None,
            precision="unknown",
            timezone=tz,
            uncertainty_notes=notes,
        )

    # Strip approximate qualifiers and timezone tokens before parsing date/time cleanly
    parse_input = re.sub(
        r"\b(?:around|approx\.?|approximately|about|roughly|nearly|circa|at|UTC|GMT|IST|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\b|~",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    parse_input = re.sub(r"Z\b|[+-]\d{2}:?\d{2}$", "", parse_input).strip()
    parse_input = re.sub(r"\s+", " ", parse_input).strip(" ,.")

    parsed = None
    try:
        parsed = datetime.fromisoformat(parse_input)
    except ValueError:
        parsed = dateparser.parse(
            parse_input,
            settings={
                "RETURN_AS_TIMEZONE_AWARE": False,
                "PREFER_DAY_OF_MONTH": "first",
            },
        )

    if parsed is None:
        notes.append("Timestamp expression could not be reliably normalized.")
        return ParsedTimestamp(
            original_timestamp=cleaned,
            normalized_timestamp=None,
            precision="unknown",
            timezone=tz,
            uncertainty_notes=notes,
        )

    if is_approx:
        precision = "approximate"
        notes.append("Timestamp contains approximate wording.")
    elif not has_time:
        precision = "date_only"
        parsed = parsed.replace(hour=0, minute=0, second=0, microsecond=0)
        notes.append("Only a calendar date was provided; exact time of day is unknown.")
    else:
        precision = "exact"

    if tz is None:
        notes.append("No explicit timezone specified in source text.")

    return ParsedTimestamp(
        original_timestamp=cleaned,
        normalized_timestamp=parsed.strftime("%Y-%m-%dT%H:%M:%S"),
        precision=precision,
        timezone=tz,
        uncertainty_notes=notes,
    )


def extract_timestamps_from_text(text: str) -> List[ParsedTimestamp]:
    """Find and normalize all non-overlapping timestamp expressions in text."""
    spans: List[tuple[int, int, str]] = []

    for pattern in TIMESTAMP_PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(not (end <= s or start >= e) for s, e, _ in spans):
                continue
            spans.append((start, end, match.group(0)))

    spans.sort(key=lambda item: item[0])
    results: List[ParsedTimestamp] = []
    seen_raw: set[str] = set()
    for _, _, raw in spans:
        key = raw.strip().lower()
        if key in seen_raw:
            continue
        seen_raw.add(key)
        results.append(normalize_timestamp_expression(raw))
    return results
