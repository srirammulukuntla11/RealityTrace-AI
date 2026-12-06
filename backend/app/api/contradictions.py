"""Contradiction listing and human review endpoints."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.api.evidence import ensure_investigation_exists
from app.api.investigations import parse_object_id, require_database
from app.database.mongodb import get_database
from app.models.contradiction import serialize_contradiction
from app.schemas.contradictions import ContradictionResponse, ContradictionReviewUpdate

router = APIRouter(prefix="/investigations/{investigation_id}/contradictions", tags=["contradictions"])


@router.get("", response_model=List[ContradictionResponse], summary="List potential contradictions")
def list_contradictions(
    investigation_id: str,
    db: Optional[Database] = Depends(get_database),
) -> List[ContradictionResponse]:
    """Return potential inconsistencies flagged for human review."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)

    docs = list(
        database["contradictions"]
        .find({"investigation_id": investigation_id})
        .sort("confidence", DESCENDING)
    )
    return [serialize_contradiction(d) for d in docs]


@router.patch(
    "/{contradiction_id}",
    response_model=ContradictionResponse,
    summary="Update human review status of a potential contradiction",
)
def review_contradiction(
    investigation_id: str,
    contradiction_id: str,
    payload: ContradictionReviewUpdate,
    db: Optional[Database] = Depends(get_database),
) -> ContradictionResponse:
    """Record investigator review status (unreviewed, confirmed, dismissed)."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)
    con_oid = parse_object_id(contradiction_id, "contradiction")

    existing = database["contradictions"].find_one(
        {"_id": con_oid, "investigation_id": investigation_id}
    )
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contradiction not found.")

    updates: Dict[str, Any] = {"status": payload.status}
    if payload.reviewer_note is not None:
        updates["reviewer_note"] = payload.reviewer_note.strip() or None

    database["contradictions"].update_one({"_id": con_oid}, {"$set": updates})
    database["investigations"].update_one(
        {"_id": parse_object_id(investigation_id, "investigation")},
        {"$set": {"updated_at": datetime.now(timezone.utc)}},
    )

    updated = database["contradictions"].find_one({"_id": con_oid})
    return serialize_contradiction(updated or existing)
