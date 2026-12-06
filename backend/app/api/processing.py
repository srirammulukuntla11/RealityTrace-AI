"""Investigation analysis processing endpoint."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.api.evidence import ensure_investigation_exists
from app.api.investigations import require_database
from app.database.mongodb import get_database
from app.schemas.processing import ProcessResponse
from app.services.pipeline import process_investigation

router = APIRouter(prefix="/investigations/{investigation_id}", tags=["processing"])


@router.post(
    "/process",
    response_model=ProcessResponse,
    summary="Run extraction and intelligence pipeline for an investigation",
)
def run_investigation_processing(
    investigation_id: str,
    force: bool = Query(default=False, description="Re-extract already completed evidence"),
    db: Optional[Database] = Depends(get_database),
) -> ProcessResponse:
    """Trigger extraction and analysis for all evidence in an investigation."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)
    return process_investigation(database, investigation_id, force=force)
