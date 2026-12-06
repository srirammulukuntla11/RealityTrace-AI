"""MongoDB document builders and serializers for extracted events."""

from datetime import datetime, timezone
from typing import Any, Dict

from app.schemas.events import EventEntities, EventResponse
from app.services.events.event_extractor import ExtractedEventDraft


def build_event_document(investigation_id: str, draft: ExtractedEventDraft) -> Dict[str, Any]:
    """Convert an ExtractedEventDraft into a MongoDB events document."""
    return {
        "investigation_id": investigation_id,
        "description": draft.description,
        "normalized_timestamp": draft.normalized_timestamp,
        "original_timestamp": draft.original_timestamp,
        "timestamp_precision": draft.timestamp_precision,
        "timezone": draft.timezone,
        "source_evidence_ids": draft.source_evidence_ids,
        "source_filenames": draft.source_filenames,
        "entities": draft.entities,
        "locations": draft.locations,
        "numeric_claims": draft.numeric_claims,
        "extraction_method": draft.extraction_method,
        "confidence": draft.confidence,
        "uncertainty_notes": draft.uncertainty_notes,
        "source_excerpt": draft.source_excerpt,
        "manually_edited": False,
        "created_at": datetime.now(timezone.utc),
    }


def serialize_event(doc: Dict[str, Any]) -> EventResponse:
    """Convert a MongoDB event document into an EventResponse schema."""
    raw_entities = doc.get("entities") or {}
    return EventResponse(
        id=str(doc["_id"]),
        investigation_id=str(doc["investigation_id"]),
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
        numeric_claims=list(doc.get("numeric_claims") or []),
        extraction_method=doc.get("extraction_method", "nlp+rules"),
        confidence=float(doc.get("confidence", 0.5)),
        uncertainty_notes=list(doc.get("uncertainty_notes") or []),
        source_excerpt=doc.get("source_excerpt", ""),
        manually_edited=bool(doc.get("manually_edited", False)),
        created_at=doc.get("created_at", datetime.now(timezone.utc)),
    )
