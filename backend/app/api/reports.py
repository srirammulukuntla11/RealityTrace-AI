"""Investigation PDF report and CSV inventory export endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from pymongo import DESCENDING
from pymongo.database import Database

from app.api.investigations import parse_object_id, require_database
from app.database.mongodb import get_database
from app.services.reports.pdf_report import (
    generate_evidence_inventory_csv,
    generate_investigation_pdf,
)
from app.services.timeline.timeline_builder import build_timeline

router = APIRouter(prefix="/investigations/{investigation_id}/report", tags=["reports"])


@router.get("", summary="Download investigation PDF report")
def download_investigation_pdf(
    investigation_id: str,
    db: Optional[Database] = Depends(get_database),
) -> Response:
    """Generate and return an explainable PDF report for the investigation."""
    database = require_database(db)
    inv_oid = parse_object_id(investigation_id, "investigation")
    investigation = database["investigations"].find_one({"_id": inv_oid})
    if investigation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")

    evidence_docs = list(
        database["evidence"].find({"investigation_id": investigation_id}).sort("created_at", DESCENDING)
    )
    event_docs = list(database["events"].find({"investigation_id": investigation_id}))
    rel_docs = list(
        database["relationships"].find({"investigation_id": investigation_id}).sort("confidence", DESCENDING)
    )
    con_docs = list(
        database["contradictions"].find({"investigation_id": investigation_id}).sort("confidence", DESCENDING)
    )
    timeline = build_timeline(
        investigation_id=investigation_id,
        event_docs=event_docs,
        contradiction_docs=con_docs,
    )

    pdf_bytes = generate_investigation_pdf(
        investigation=investigation,
        evidence_docs=evidence_docs,
        timeline=timeline,
        relationship_docs=rel_docs,
        contradiction_docs=con_docs,
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="realitytrace_report_{investigation_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.get("/inventory.csv", summary="Export evidence inventory as CSV (FR-12)")
def export_evidence_inventory_csv(
    investigation_id: str,
    db: Optional[Database] = Depends(get_database),
) -> Response:
    """Export uploaded evidence inventory metadata as CSV."""
    database = require_database(db)
    inv_oid = parse_object_id(investigation_id, "investigation")
    if database["investigations"].find_one({"_id": inv_oid}) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")

    evidence_docs = list(
        database["evidence"].find({"investigation_id": investigation_id}).sort("created_at", DESCENDING)
    )
    csv_text = generate_evidence_inventory_csv(evidence_docs)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="evidence_inventory_{investigation_id}.csv"',
            "X-Content-Type-Options": "nosniff",
        },
    )
