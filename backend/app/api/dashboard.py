"""Dashboard read endpoints backed by real MongoDB collection counts."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import DESCENDING
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.database.mongodb import get_database
from app.schemas.dashboard import (
    ActivityItem,
    DashboardResponse,
    DashboardStats,
    InvestigationSummary,
)

router = APIRouter(tags=["dashboard"])


def serialize_investigation_summary(doc: Dict[str, Any], db: Database) -> InvestigationSummary:
    """Convert a MongoDB investigation document into an InvestigationSummary."""
    inv_id = str(doc["_id"])
    now = datetime.now(timezone.utc)
    return InvestigationSummary(
        id=inv_id,
        title=doc.get("title", "Untitled Investigation"),
        description=doc.get("description", ""),
        status=doc.get("status", "draft"),
        evidence_count=db["evidence"].count_documents({"investigation_id": inv_id}),
        event_count=db["events"].count_documents({"investigation_id": inv_id}),
        contradiction_count=db["contradictions"].count_documents({"investigation_id": inv_id}),
        created_at=doc.get("created_at", now),
        updated_at=doc.get("updated_at", doc.get("created_at", now)),
    )


@router.get("/dashboard", response_model=DashboardResponse, summary="Get live dashboard metrics")
def get_dashboard(db: Optional[Database] = Depends(get_database)) -> DashboardResponse:
    """Return real database counts, recent investigations, and recent processing activity."""
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is not available.",
        )

    try:
        all_invs = list(db["investigations"].find({}))
        all_evidence = list(db["evidence"].find({}))

        status_counts: Dict[str, int] = {}
        for inv in all_invs:
            st = str(inv.get("status", "draft")).lower()
            status_counts[st] = status_counts.get(st, 0) + 1

        type_counts: Dict[str, int] = {}
        for ev in all_evidence:
            ft = str(ev.get("file_type", "unknown")).lower()
            type_counts[ft] = type_counts.get(ft, 0) + 1

        stats = DashboardStats(
            total_investigations=len(all_invs),
            total_evidence=len(all_evidence),
            total_events=db["events"].count_documents({}),
            total_contradictions=db["contradictions"].count_documents({}),
            evidence_by_type=type_counts,
            investigations_by_status=status_counts,
        )

        recent_docs = sorted(
            all_invs,
            key=lambda d: d.get("updated_at") or d.get("created_at") or datetime.min.replace(tzinfo=timezone.utc),
            reverse=True,
        )[:5]
        recent_investigations = [
            serialize_investigation_summary(doc, db) for doc in recent_docs
        ]

        title_map = {str(doc["_id"]): doc.get("title", "Investigation") for doc in all_invs}
        recent_evidence = sorted(
            all_evidence,
            key=lambda d: d.get("created_at") or datetime.min.replace(tzinfo=timezone.utc),
            reverse=True,
        )[:8]
        recent_activity: List[ActivityItem] = []
        now = datetime.now(timezone.utc)
        for ev in recent_evidence:
            inv_id = str(ev.get("investigation_id", ""))
            recent_activity.append(
                ActivityItem(
                    id=str(ev["_id"]),
                    investigation_id=inv_id,
                    investigation_title=title_map.get(inv_id),
                    item_type="evidence",
                    label=ev.get("original_filename", "Evidence item"),
                    status=ev.get("extraction_status", "pending"),
                    timestamp=ev.get("created_at", now),
                )
            )

        return DashboardResponse(
            stats=stats,
            recent_investigations=recent_investigations,
            recent_activity=recent_activity,
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to query dashboard metrics ({exc.__class__.__name__}).",
        ) from exc
