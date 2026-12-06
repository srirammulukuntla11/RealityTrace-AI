"""Explainable contradiction detection across extracted investigation events."""

from dataclasses import dataclass, field
from datetime import datetime
import re
from typing import Any, Dict, List, Optional, Tuple

from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

NEGATION_PATTERN = re.compile(
    r"\b(?:never|not|no|did not|didn't|was not|wasn't|were not|weren't|without|denied|absent|missing)\b",
    re.IGNORECASE,
)

OPPOSITE_PAIRS: List[Tuple[str, str]] = [
    ("locked", "unlocked"),
    ("opened", "closed"),
    ("enabled", "disabled"),
    ("authorized", "unauthorized"),
    ("present", "absent"),
    ("online", "offline"),
    ("arrived", "departed"),
    ("entered", "never entered"),
    ("working", "malfunctioning"),
]

UNIT_GROUP_MAP = {
    "minute": "duration_min", "minutes": "duration_min", "min": "duration_min", "mins": "duration_min",
    "hour": "duration_hr", "hours": "duration_hr", "hr": "duration_hr", "hrs": "duration_hr",
    "file": "files", "files": "files",
    "drive": "drives", "drives": "drives", "usb": "drives",
    "laptop": "laptops", "laptops": "laptops",
    "person": "people", "persons": "people", "people": "people",
    "guard": "guards", "guards": "guards",
    "dollar": "currency", "dollars": "currency", "$": "currency", "usd": "currency",
    "inr": "currency_inr",
}


@dataclass
class ContradictionDraft:
    """In-memory potential contradiction flagged for human review."""

    contradiction_type: str
    description: str
    reason: str
    supporting_evidence_ids: List[str]
    supporting_filenames: List[str]
    event_ids: List[str]
    conflicting_values: List[str]
    review_priority: str  # "high" | "medium" | "low"
    confidence: float


def _parse_iso(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


def _strip_timestamps_for_topic_similarity(text: str) -> str:
    cleaned = re.sub(r"\b\d{4}-\d{2}-\d{2}(?:[T\s]\d{1,2}:\d{2}(?::\d{2})?)?\b", " ", text)
    cleaned = re.sub(r"\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM|am|pm)?\b", " ", cleaned)
    return " ".join(cleaned.split())


def _shared_items(left: List[str], right: List[str], threshold: int = 86) -> List[str]:
    matches: List[str] = []
    seen: set[str] = set()
    for a in left:
        for b in right:
            if a.lower() == b.lower() or fuzz.token_set_ratio(a, b) >= threshold:
                key = a.lower()
                if key not in seen:
                    seen.add(key)
                    matches.append(a)
    return matches


def _parse_numeric_claims(claims: List[str]) -> Dict[str, List[Tuple[float, str]]]:
    grouped: Dict[str, List[Tuple[float, str]]] = {}
    for raw in claims:
        parts = raw.strip().split(maxsplit=1)
        if len(parts) != 2:
            continue
        try:
            num = float(parts[0])
        except ValueError:
            continue
        unit_key = UNIT_GROUP_MAP.get(parts[1].lower())
        if unit_key:
            grouped.setdefault(unit_key, []).append((num, raw))
    return grouped


def _distinct_locations(locs1: List[str], locs2: List[str]) -> Optional[Tuple[str, str]]:
    if not locs1 or not locs2:
        return None
    for l1 in locs1:
        for l2 in locs2:
            if fuzz.token_set_ratio(l1, l2) < 70:
                return l1, l2
    return None


def _check_polarity_conflict(desc1: str, desc2: str) -> Optional[str]:
    low1 = desc1.lower()
    low2 = desc2.lower()
    for pos, neg in OPPOSITE_PAIRS:
        if (re.search(rf"\b{re.escape(pos)}\b", low1) and re.search(rf"\b{re.escape(neg)}\b", low2)) or (
            re.search(rf"\b{re.escape(neg)}\b", low1) and re.search(rf"\b{re.escape(pos)}\b", low2)
        ):
            return f"Opposing states reported ('{pos}' vs '{neg}')"

    neg1 = bool(NEGATION_PATTERN.search(low1))
    neg2 = bool(NEGATION_PATTERN.search(low2))
    if neg1 != neg2:
        return "One statement contains explicit negation while the other makes an affirmative claim"
    return None


def detect_contradictions(event_docs: List[Dict[str, Any]]) -> List[ContradictionDraft]:
    """
    Compare structured events to identify potential discrepancies for human review.

    Avoids flagging harmless name variations or consistent approximate vs exact timestamps.
    """
    if len(event_docs) < 2:
        return []

    topic_texts = [_strip_timestamps_for_topic_similarity(str(e.get("description", ""))) for e in event_docs]
    sim_matrix = None
    try:
        vec = TfidfVectorizer(stop_words="english", min_df=1)
        tfidf = vec.fit_transform(topic_texts)
        sim_matrix = cosine_similarity(tfidf)
    except ValueError:
        sim_matrix = None

    drafts: List[ContradictionDraft] = []
    seen_keys: set[str] = set()

    for i in range(len(event_docs)):
        for j in range(i + 1, len(event_docs)):
            e1 = event_docs[i]
            e2 = event_docs[j]

            id1 = str(e1["_id"])
            id2 = str(e2["_id"])
            src1 = list(e1.get("source_evidence_ids") or [])
            src2 = list(e2.get("source_evidence_ids") or [])
            fn1 = list(e1.get("source_filenames") or [])
            fn2 = list(e2.get("source_filenames") or [])

            # Prefer cross-source or distinct-statement comparisons
            supporting_ids = list(dict.fromkeys(src1 + src2))
            supporting_names = list(dict.fromkeys(fn1 + fn2))
            if not supporting_ids:
                continue

            ent1 = e1.get("entities") or {}
            ent2 = e2.get("entities") or {}
            people1 = list(ent1.get("people") or [])
            people2 = list(ent2.get("people") or [])
            shared_people = _shared_items(people1, people2)
            shared_ids = _shared_items(
                list(ent1.get("identifiers") or []),
                list(ent2.get("identifiers") or []),
            )
            shared_locs = _shared_items(
                list(e1.get("locations") or []),
                list(e2.get("locations") or []),
            )
            topic_sim = float(sim_matrix[i][j]) if sim_matrix is not None else 0.0

            t1 = _parse_iso(e1.get("normalized_timestamp"))
            t2 = _parse_iso(e2.get("normalized_timestamp"))
            p1 = e1.get("timestamp_precision", "unknown")
            p2 = e2.get("timestamp_precision", "unknown")

            same_subject = bool(shared_people or shared_ids)
            topically_aligned = topic_sim >= 0.28 or (same_subject and topic_sim >= 0.16)

            # 1. Conflicting Dates / Times for topically aligned events
            if t1 is not None and t2 is not None and topically_aligned and (same_subject or shared_locs or topic_sim >= 0.38):
                # Do not flag date_only vs exact/approximate on the same calendar day
                same_date = t1.date() == t2.date()
                diff_minutes = abs((t1 - t2).total_seconds()) / 60.0

                is_date_conflict = not same_date
                is_time_conflict = False
                if same_date and "date_only" not in (p1, p2):
                    if p1 == "exact" and p2 == "exact" and diff_minutes > 30:
                        is_time_conflict = True
                    elif ("approximate" in (p1, p2)) and diff_minutes > 120:
                        is_time_conflict = True

                if is_date_conflict or is_time_conflict:
                    v1 = f"{fn1[0] if fn1 else 'Source A'}: {e1.get('original_timestamp') or e1.get('normalized_timestamp')}"
                    v2 = f"{fn2[0] if fn2 else 'Source B'}: {e2.get('original_timestamp') or e2.get('normalized_timestamp')}"
                    key = f"ts|{min(id1, id2)}|{max(id1, id2)}"
                    if key not in seen_keys:
                        seen_keys.add(key)
                        drafts.append(
                            ContradictionDraft(
                                contradiction_type="timestamp_conflict",
                                description="Potential date or time discrepancy across aligned event statements.",
                                reason=(
                                    f"Events describe similar subject/action (topic similarity {topic_sim:.2f}) "
                                    f"but report different {'calendar dates' if is_date_conflict else f'times ({int(round(diff_minutes))} min apart)'}."
                                ),
                                supporting_evidence_ids=supporting_ids,
                                supporting_filenames=supporting_names,
                                event_ids=[id1, id2],
                                conflicting_values=[v1, v2],
                                review_priority="high" if is_date_conflict else "medium",
                                confidence=round(min(0.92, 0.58 + topic_sim * 0.5), 2),
                            )
                        )

            # 2. Conflicting Locations for the same person at overlapping/aligned time
            loc_pair = _distinct_locations(list(e1.get("locations") or []), list(e2.get("locations") or []))
            if loc_pair and (shared_people or shared_ids):
                close_in_time = (
                    t1 is not None
                    and t2 is not None
                    and "date_only" not in (p1, p2)
                    and abs((t1 - t2).total_seconds()) <= 900
                )
                if close_in_time or topic_sim >= 0.35:
                    subject = (shared_people + shared_ids)[0]
                    v1 = f"{fn1[0] if fn1 else 'Source A'}: {loc_pair[0]}"
                    v2 = f"{fn2[0] if fn2 else 'Source B'}: {loc_pair[1]}"
                    key = f"loc|{min(id1, id2)}|{max(id1, id2)}"
                    if key not in seen_keys:
                        seen_keys.add(key)
                        drafts.append(
                            ContradictionDraft(
                                contradiction_type="location_conflict",
                                description=f"Potential location discrepancy involving {subject}.",
                                reason=(
                                    f"Statements referencing '{subject}' at an overlapping time or context "
                                    f"report distinct locations ('{loc_pair[0]}' vs '{loc_pair[1]}')."
                                ),
                                supporting_evidence_ids=supporting_ids,
                                supporting_filenames=supporting_names,
                                event_ids=[id1, id2],
                                conflicting_values=[v1, v2],
                                review_priority="high" if close_in_time else "medium",
                                confidence=0.76 if close_in_time else 0.62,
                            )
                        )

            # 3. Incompatible Numeric Claims in aligned statements
            if topically_aligned or shared_locs or shared_people:
                nums1 = _parse_numeric_claims(list(e1.get("numeric_claims") or []))
                nums2 = _parse_numeric_claims(list(e2.get("numeric_claims") or []))
                for unit_key in set(nums1) & set(nums2):
                    val1, raw1 = nums1[unit_key][0]
                    val2, raw2 = nums2[unit_key][0]
                    if val1 != val2:
                        v1 = f"{fn1[0] if fn1 else 'Source A'}: {raw1}"
                        v2 = f"{fn2[0] if fn2 else 'Source B'}: {raw2}"
                        key = f"num|{unit_key}|{min(id1, id2)}|{max(id1, id2)}"
                        if key not in seen_keys:
                            seen_keys.add(key)
                            drafts.append(
                                ContradictionDraft(
                                    contradiction_type="numeric_conflict",
                                    description=f"Potential numeric discrepancy ({raw1} vs {raw2}).",
                                    reason=(
                                        f"Related statements report incompatible numeric values "
                                        f"('{raw1}' vs '{raw2}')."
                                    ),
                                    supporting_evidence_ids=supporting_ids,
                                    supporting_filenames=supporting_names,
                                    event_ids=[id1, id2],
                                    conflicting_values=[v1, v2],
                                    review_priority="medium",
                                    confidence=0.72,
                                )
                            )

            # 4. Conflicting Event Descriptions / Polarity (only when sharing entity/location & close context)
            if (same_subject or shared_locs) and topic_sim >= 0.24:
                polarity_reason = _check_polarity_conflict(
                    str(e1.get("description", "")),
                    str(e2.get("description", "")),
                )
                if polarity_reason:
                    v1 = f"{fn1[0] if fn1 else 'Source A'}: {str(e1.get('description', ''))[:140]}"
                    v2 = f"{fn2[0] if fn2 else 'Source B'}: {str(e2.get('description', ''))[:140]}"
                    key = f"desc|{min(id1, id2)}|{max(id1, id2)}"
                    if key not in seen_keys:
                        seen_keys.add(key)
                        drafts.append(
                            ContradictionDraft(
                                contradiction_type="description_conflict",
                                description="Potential conflicting statement or state claim across sources.",
                                reason=f"{polarity_reason} while referencing overlapping entities or location.",
                                supporting_evidence_ids=supporting_ids,
                                supporting_filenames=supporting_names,
                                event_ids=[id1, id2],
                                conflicting_values=[v1, v2],
                                review_priority="high",
                                confidence=0.74,
                            )
                        )

    return drafts
