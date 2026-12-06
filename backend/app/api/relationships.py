"""Endpoints for querying correlated relationships in an investigation."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pymongo import DESCENDING
from pymongo.database import Database

from app.api.evidence import ensure_investigation_exists
from app.api.investigations import require_database
from app.database.mongodb import get_database
from app.models.relationship import serialize_relationship
from app.schemas.relationships import RelationshipResponse

router = APIRouter(prefix="/investigations/{investigation_id}/relationships", tags=["relationships"])


@router.get("", response_model=List[RelationshipResponse], summary="List correlated relationships")
def list_relationships(
    investigation_id: str,
    entity_id: Optional[str] = Query(default=None, description="Filter relationships touching a specific node ID"),
    db: Optional[Database] = Depends(get_database),
) -> List[RelationshipResponse]:
    """Return all evidence-backed relationships discovered in the investigation."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)

    docs = list(
        database["relationships"]
        .find({"investigation_id": investigation_id})
        .sort("confidence", DESCENDING)
    )
    if entity_id:
        docs = [
            d for d in docs
            if d.get("source_id") == entity_id or d.get("target_id") == entity_id
        ]
    return [serialize_relationship(d) for d in docs]
