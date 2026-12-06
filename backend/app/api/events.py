"""Events listing and manual event correction endpoints."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import ASCENDING
from pymongo.database import Database

from app.api.evidence import ensure_investigation_exists
from app.api.investigations import parse_object_id, require_database
from app.database.mongodb import get_database
from app.models.event import serialize_event
from app.schemas.events import EventResponse, EventUpdateRequest
from app.services.timestamps.timestamp_parser import normalize_timestamp_expression

router = APIRouter(prefix="/investigations/{investigation_id}/events", tags=["events"])


@router.get("", response_model=List[EventResponse], summary="List extracted events")
def list_events(
    investigation_id: str,
    evidence_id: Optional[str] = Query(default=None, description="Filter by source evidence ID"),
    db: Optional[Database] = Depends(get_database),
) -> List[EventResponse]:
    """Return structured events extracted for an investigation."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)

    docs = list(
        database["events"]
        .find({"investigation_id": investigation_id})
        .sort("created_at", ASCENDING)
    )
    if evidence_id:
        docs = [d for d in docs if evidence_id in (d.get("source_evidence_ids") or [])]

    return [serialize_event(doc) for doc in docs]


@router.patch(
    "/{event_id}",
    response_model=EventResponse,
    summary="Manually correct an extracted event record (FR-13)",
)
def update_event(
    investigation_id: str,
    event_id: str,
    payload: EventUpdateRequest,
    db: Optional[Database] = Depends(get_database),
) -> EventResponse:
    """Allow an investigator to correct event description, timestamp, or uncertainty notes."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)
    ev_oid = parse_object_id(event_id, "event")

    existing = database["events"].find_one({"_id": ev_oid, "investigation_id": investigation_id})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    updates: Dict[str, Any] = {"manually_edited": True}
    if payload.description is not None:
        updates["description"] = payload.description
    if payload.original_timestamp is not None:
        updates["original_timestamp"] = payload.original_timestamp
        if payload.normalized_timestamp is None:
            parsed = normalize_timestamp_expression(payload.original_timestamp)
            updates["normalized_timestamp"] = parsed.normalized_timestamp
            updates["timestamp_precision"] = payload.timestamp_precision or parsed.precision
            updates["timezone"] = parsed.timezone
    if payload.normalized_timestamp is not None:
        updates["normalized_timestamp"] = payload.normalized_timestamp or None
    if payload.timestamp_precision is not None:
        updates["timestamp_precision"] = payload.timestamp_precision
    if payload.uncertainty_notes is not None:
        updates["uncertainty_notes"] = payload.uncertainty_notes

    database["events"].update_one({"_id": ev_oid}, {"$set": updates})
    database["investigations"].update_one(
        {"_id": parse_object_id(investigation_id, "investigation")},
        {"$set": {"updated_at": datetime.now(timezone.utc)}},
    )

    updated = database["events"].find_one({"_id": ev_oid})
    return serialize_event(updated or existing)
