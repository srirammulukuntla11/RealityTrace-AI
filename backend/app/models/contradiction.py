"""MongoDB document builders and serializers for potential contradictions."""

from datetime import datetime, timezone
from typing import Any, Dict

from app.schemas.contradictions import ContradictionResponse
from app.services.contradictions.contradiction_detector import ContradictionDraft


def build_contradiction_document(
    investigation_id: str,
    draft: ContradictionDraft,
) -> Dict[str, Any]:
    """Convert a ContradictionDraft into a MongoDB contradictions document."""
    return {
        "investigation_id": investigation_id,
        "contradiction_type": draft.contradiction_type,
        "description": draft.description,
        "reason": draft.reason,
        "supporting_evidence_ids": draft.supporting_evidence_ids,
        "supporting_filenames": draft.supporting_filenames,
        "event_ids": draft.event_ids,
        "conflicting_values": draft.conflicting_values,
        "review_priority": draft.review_priority,
        "confidence": draft.confidence,
        "status": "unreviewed",
        "reviewer_note": None,
        "created_at": datetime.now(timezone.utc),
    }


def serialize_contradiction(doc: Dict[str, Any]) -> ContradictionResponse:
    """Convert a MongoDB contradiction document into a ContradictionResponse."""
    return ContradictionResponse(
        id=str(doc["_id"]),
        investigation_id=str(doc["investigation_id"]),
        contradiction_type=doc.get("contradiction_type", "discrepancy"),
        description=doc.get("description", ""),
        reason=doc.get("reason", ""),
        supporting_evidence_ids=list(doc.get("supporting_evidence_ids") or []),
        supporting_filenames=list(doc.get("supporting_filenames") or []),
        event_ids=list(doc.get("event_ids") or []),
        conflicting_values=list(doc.get("conflicting_values") or []),
        review_priority=doc.get("review_priority", "medium"),
        confidence=float(doc.get("confidence", 0.5)),
        status=doc.get("status", "unreviewed"),
        reviewer_note=doc.get("reviewer_note"),
        created_at=doc.get("created_at", datetime.now(timezone.utc)),
    )
