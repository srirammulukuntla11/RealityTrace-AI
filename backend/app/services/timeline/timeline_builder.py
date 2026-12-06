"""Timeline reconstruction service ordering timestamped events and isolating unknown-time events."""

from datetime import datetime
from typing import Any, Dict, List, Tuple

from app.schemas.events import EventEntities
from app.schemas.timeline_graph import TimelineEventItem, TimelineResponse

PRECISION_RANK = {
    "exact": 0,
    "approximate": 1,
    "date_only": 2,
    "unknown": 3,
}


def _sort_key(event_doc: Dict[str, Any]) -> Tuple[datetime, int, str]:
    ts = event_doc.get("normalized_timestamp") or ""
    try:
        dt = datetime.fromisoformat(ts)
    except ValueError:
        dt = datetime.max
    prec = PRECISION_RANK.get(event_doc.get("timestamp_precision", "unknown"), 3)
    return (dt, prec, str(event_doc.get("_id", "")))


def build_timeline(
    *,
    investigation_id: str,
    event_docs: List[Dict[str, Any]],
    contradiction_docs: List[Dict[str, Any]],
) -> TimelineResponse:
    """Order events chronologically and isolate events lacking a valid date/timestamp."""
    conflict_map: Dict[str, List[str]] = {}
    for con in contradiction_docs:
        con_id = str(con.get("_id", ""))
        for ev_id in con.get("event_ids") or []:
            conflict_map.setdefault(str(ev_id), []).append(con_id)

    ordered_docs: List[Dict[str, Any]] = []
    unknown_docs: List[Dict[str, Any]] = []

    for doc in event_docs:
        norm_ts = doc.get("normalized_timestamp")
        precision = doc.get("timestamp_precision", "unknown")
        if norm_ts and precision != "unknown":
            ordered_docs.append(doc)
        else:
            unknown_docs.append(doc)

    ordered_docs.sort(key=_sort_key)

    def to_item(doc: Dict[str, Any]) -> TimelineEventItem:
        ev_id = str(doc["_id"])
        raw_entities = doc.get("entities") or {}
        c_ids = conflict_map.get(ev_id, [])
        return TimelineEventItem(
            id=ev_id,
            description=doc.get("description", ""),
            normalized_timestamp=doc.get("normalized_timestamp"),
            original_timestamp=doc.get("original_timestamp"),
            timestamp_precision=doc.get("timestamp_precision", "unknown"),
            timezone=doc.get("timezone"),
            source_evidence_ids=list(doc.get("source_evidence_ids") or []),
            source_filenames=list(doc.get("source_filenames") or []),
            entities=EventEntities(
                people=list(raw_entities.get("people") or []),
                organizations=list(raw_entities.get("organizations") or []),
                locations=list(raw_entities.get("locations") or []),
                dates=list(raw_entities.get("dates") or []),
                identifiers=list(raw_entities.get("identifiers") or []),
            ),
            locations=list(doc.get("locations") or []),
            extraction_method=doc.get("extraction_method", "nlp+rules"),
            confidence=float(doc.get("confidence", 0.5)),
            uncertainty_notes=list(doc.get("uncertainty_notes") or []),
            has_conflict=len(c_ids) > 0,
            conflict_ids=c_ids,
        )

    ordered_items = [to_item(d) for d in ordered_docs]
    unknown_items = [to_item(d) for d in unknown_docs]
    conflict_event_count = sum(1 for item in (ordered_items + unknown_items) if item.has_conflict)

    return TimelineResponse(
        investigation_id=investigation_id,
        total_events=len(ordered_items) + len(unknown_items),
        ordered_count=len(ordered_items),
        unknown_count=len(unknown_items),
        conflict_event_count=conflict_event_count,
        date_range_start=ordered_items[0].normalized_timestamp if ordered_items else None,
        date_range_end=ordered_items[-1].normalized_timestamp if ordered_items else None,
        ordered_events=ordered_items,
        unknown_time_events=unknown_items,
    )
