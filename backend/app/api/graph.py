"""Relationship graph API endpoint."""

from typing import Optional

from fastapi import APIRouter, Depends
from pymongo.database import Database

from app.api.evidence import ensure_investigation_exists
from app.api.investigations import require_database
from app.database.mongodb import get_database
from app.schemas.timeline_graph import GraphResponse
from app.services.graph.graph_builder import build_investigation_graph

router = APIRouter(prefix="/investigations/{investigation_id}/graph", tags=["graph"])


@router.get("", response_model=GraphResponse, summary="Get NetworkX evidence relationship graph")
def get_graph(
    investigation_id: str,
    db: Optional[Database] = Depends(get_database),
) -> GraphResponse:
    """Return structured nodes and edges for React Flow visualization."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)

    evidence_docs = list(database["evidence"].find({"investigation_id": investigation_id}))
    event_docs = list(database["events"].find({"investigation_id": investigation_id}))
    rel_docs = list(database["relationships"].find({"investigation_id": investigation_id}))
    con_docs = list(database["contradictions"].find({"investigation_id": investigation_id}))

    return build_investigation_graph(
        investigation_id=investigation_id,
        evidence_docs=evidence_docs,
        event_docs=event_docs,
        relationship_docs=rel_docs,
        contradiction_docs=con_docs,
    )
