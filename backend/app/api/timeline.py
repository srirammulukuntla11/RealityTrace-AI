"""Timeline reconstruction endpoint."""

from typing import Optional

from fastapi import APIRouter, Depends
from pymongo.database import Database

from app.api.evidence import ensure_investigation_exists
from app.api.investigations import require_database
from app.database.mongodb import get_database
from app.schemas.timeline_graph import TimelineResponse
from app.services.timeline.timeline_builder import build_timeline

router = APIRouter(prefix="/investigations/{investigation_id}/timeline", tags=["timeline"])


@router.get("", response_model=TimelineResponse, summary="Get reconstructed chronological timeline")
def get_timeline(
    investigation_id: str,
    db: Optional[Database] = Depends(get_database),
) -> TimelineResponse:
    """Return chronologically ordered events and separated unknown-timestamp events."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)

    event_docs = list(database["events"].find({"investigation_id": investigation_id}))
    contradiction_docs = list(
        database["contradictions"].find({"investigation_id": investigation_id})
    )
    return build_timeline(
        investigation_id=investigation_id,
        event_docs=event_docs,
        contradiction_docs=contradiction_docs,
    )
