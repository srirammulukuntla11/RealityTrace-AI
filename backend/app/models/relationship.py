"""MongoDB document builders and serializers for evidence/event relationships."""

from datetime import datetime, timezone
from typing import Any, Dict

from app.schemas.relationships import RelationshipResponse
from app.services.correlation.correlation_engine import RelationshipDraft


def build_relationship_document(
    investigation_id: str,
    draft: RelationshipDraft,
) -> Dict[str, Any]:
    """Convert a RelationshipDraft into a MongoDB relationships document."""
    return {
        "investigation_id": investigation_id,
        "source_type": draft.source_type,
        "source_id": draft.source_id,
        "target_type": draft.target_type,
        "target_id": draft.target_id,
        "relationship_type": draft.relationship_type,
        "explanation": draft.explanation,
        "confidence": draft.confidence,
        "signals": draft.signals,
        "created_at": datetime.now(timezone.utc),
    }


def serialize_relationship(doc: Dict[str, Any]) -> RelationshipResponse:
    """Convert a MongoDB relationship document into a RelationshipResponse."""
    return RelationshipResponse(
        id=str(doc["_id"]),
        investigation_id=str(doc["investigation_id"]),
        source_type=doc.get("source_type", "event"),
        source_id=str(doc.get("source_id", "")),
        target_type=doc.get("target_type", "event"),
        target_id=str(doc.get("target_id", "")),
        relationship_type=doc.get("relationship_type", "related"),
        explanation=doc.get("explanation", ""),
        confidence=float(doc.get("confidence", 0.5)),
        signals=list(doc.get("signals") or []),
        created_at=doc.get("created_at", datetime.now(timezone.utc)),
    )
