"""Event extraction engine converting extracted text into structured, explainable event records."""

from dataclasses import dataclass, field
import re
from typing import Any, Dict, List, Optional

from app.services.nlp.entity_extractor import extract_entities
from app.services.timestamps.timestamp_parser import (
    ParsedTimestamp,
    extract_timestamps_from_text,
)

BOILERPLATE_LINE_PATTERN = re.compile(
    r"^(?:\[Page\s+\d+\]|Page\s+\d+(?:\s+of\s+\d+)?|CONFIDENTIAL|INTERNAL USE ONLY|DRAFT|REPORT|EVIDENCE LOG|---+|===+)$",
    re.IGNORECASE,
)

ACTION_CUE_PATTERN = re.compile(
    r"\b(?:entered|exited|left|arrived|accessed|unlocked|locked|opened|closed|triggered|disabled|enabled|"
    r"reported|observed|saw|heard|sent|received|called|met|transferred|copied|deleted|removed|logged|"
    r"swiped|scanned|parked|departed|returned|stated|claimed|recorded|detected|occurred|happened|was|were|had)\b",
    re.IGNORECASE,
)

NUMERIC_CLAIM_PATTERN = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*(minutes?|mins?|hours?|hrs?|files?|drives?|USB|laptops?|people|persons?|guards?|dollars|\$|USD|INR)\b",
    re.IGNORECASE,
)


@dataclass
class ExtractedEventDraft:
    """In-memory structured event produced before MongoDB persistence."""

    description: str
    normalized_timestamp: Optional[str]
    original_timestamp: Optional[str]
    timestamp_precision: str
    timezone: Optional[str]
    source_evidence_ids: List[str]
    source_filenames: List[str]
    entities: Dict[str, List[str]]
    locations: List[str]
    numeric_claims: List[str]
    extraction_method: str
    confidence: float
    uncertainty_notes: List[str] = field(default_factory=list)
    source_excerpt: str = ""


def _split_candidate_segments(text: str) -> List[str]:
    """Split document text into clean sentence/log-line event candidates."""
    segments: List[str] = []
    for raw_line in text.splitlines():
        line = " ".join(raw_line.strip().lstrip("-*•").split())
        if not line or BOILERPLATE_LINE_PATTERN.match(line):
            continue

        # If a single paragraph has multiple sentences, split conservatively on sentence boundaries
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\[])", line)
        for part in parts:
            cleaned = part.strip()
            if cleaned:
                segments.append(cleaned)
    return segments


def _is_meaningful_event(segment: str, timestamps: List[ParsedTimestamp], entities_dict: Dict[str, List[str]]) -> bool:
    """Avoid creating events from headers, labels, or noise without meaningful event info."""
    words = re.findall(r"[A-Za-z0-9]+", segment)
    if len(words) < 4:
        return False
    if segment.endswith(":") and len(words) < 8:
        return False

    has_action = bool(ACTION_CUE_PATTERN.search(segment))
    has_ts = len(timestamps) > 0
    has_entities = any(len(v) > 0 for k, v in entities_dict.items() if k != "dates")
    return has_action or (has_ts and (has_entities or len(words) >= 6))


def _strip_leading_log_timestamp(segment: str, original_ts: Optional[str]) -> str:
    """Produce a concise readable event description while preserving meaning."""
    desc = segment.strip()
    if original_ts and desc.startswith(f"[{original_ts}]"):
        desc = desc[len(original_ts) + 2 :].strip(" :-—")
    return desc if len(desc) >= 12 else segment.strip()


def _compute_confidence(
    *,
    precision: str,
    entities: Dict[str, List[str]],
    source_method: str,
) -> float:
    score = 0.55
    if precision == "exact":
        score += 0.25
    elif precision == "date_only":
        score += 0.15
    elif precision == "approximate":
        score += 0.10
    else:
        score -= 0.05

    entity_count = sum(len(v) for k, v in entities.items() if k != "dates")
    if entity_count >= 2:
        score += 0.12
    elif entity_count == 1:
        score += 0.06

    if "ocr" in source_method.lower():
        score -= 0.08

    return round(max(0.15, min(0.98, score)), 2)


def extract_events_from_evidence(
    *,
    evidence_id: str,
    filename: str,
    extracted_text: str,
    source_extraction_method: str,
) -> List[ExtractedEventDraft]:
    """Convert extracted evidence text into structured, uncertainty-aware event drafts."""
    if not extracted_text or not extracted_text.strip():
        return []

    segments = _split_candidate_segments(extracted_text)
    drafts: List[ExtractedEventDraft] = []
    seen_descriptions: set[str] = set()

    for segment in segments:
        timestamps = extract_timestamps_from_text(segment)
        entities_obj = extract_entities(segment)
        entities_dict = entities_obj.to_dict()

        if not _is_meaningful_event(segment, timestamps, entities_dict):
            continue

        primary_ts: Optional[ParsedTimestamp] = timestamps[0] if timestamps else None
        if primary_ts is not None:
            norm_ts = primary_ts.normalized_timestamp
            orig_ts = primary_ts.original_timestamp
            precision = primary_ts.precision
            tz = primary_ts.timezone
            uncertainty_notes = list(primary_ts.uncertainty_notes)
        else:
            norm_ts = None
            orig_ts = None
            precision = "unknown"
            tz = None
            uncertainty_notes = ["No explicit timestamp found in this statement."]

        if "ocr" in source_extraction_method.lower():
            uncertainty_notes.append("Extracted from OCR output; verify text accuracy against original image.")

        if len(timestamps) > 1:
            extra = ", ".join(t.original_timestamp for t in timestamps[1:])
            uncertainty_notes.append(f"Additional time expression(s) detected in sentence: {extra}.")

        description = _strip_leading_log_timestamp(segment, orig_ts)
        dedupe_key = f"{description.lower()}|{norm_ts or 'none'}"
        if dedupe_key in seen_descriptions:
            continue
        seen_descriptions.add(dedupe_key)

        numeric_claims = [
            f"{m.group(1)} {m.group(2).lower()}" for m in NUMERIC_CLAIM_PATTERN.finditer(segment)
        ]

        method_tag = (
            f"{source_extraction_method}+{entities_obj.extraction_method}"
            if source_extraction_method
            else entities_obj.extraction_method
        )

        confidence = _compute_confidence(
            precision=precision,
            entities=entities_dict,
            source_method=source_extraction_method,
        )

        drafts.append(
            ExtractedEventDraft(
                description=description,
                normalized_timestamp=norm_ts,
                original_timestamp=orig_ts,
                timestamp_precision=precision,
                timezone=tz,
                source_evidence_ids=[evidence_id],
                source_filenames=[filename],
                entities=entities_dict,
                locations=list(entities_dict["locations"]),
                numeric_claims=numeric_claims,
                extraction_method=method_tag,
                confidence=confidence,
                uncertainty_notes=uncertainty_notes,
                source_excerpt=segment[:400],
            )
        )

    return drafts
