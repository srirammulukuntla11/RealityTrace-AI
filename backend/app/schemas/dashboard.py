"""Pydantic schemas for dashboard summary and investigation overview payloads."""

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class DashboardStats(BaseModel):
    """Aggregate counts derived directly from MongoDB collections."""

    total_investigations: int = 0
    total_evidence: int = 0
    total_events: int = 0
    total_contradictions: int = 0
    evidence_by_type: Dict[str, int] = Field(default_factory=dict)
    investigations_by_status: Dict[str, int] = Field(default_factory=dict)


class InvestigationSummary(BaseModel):
    """Summary representation of an investigation record."""

    id: str
    title: str
    description: str = ""
    status: str = "draft"
    evidence_count: int = 0
    event_count: int = 0
    contradiction_count: int = 0
    created_at: datetime
    updated_at: datetime


class ActivityItem(BaseModel):
    """Recent evidence or investigation processing activity item."""

    id: str
    investigation_id: str
    investigation_title: Optional[str] = None
    item_type: str
    label: str
    status: str
    timestamp: datetime


class DashboardResponse(BaseModel):
    """Full dashboard payload returned by GET /api/dashboard."""

    stats: DashboardStats = Field(default_factory=DashboardStats)
    recent_investigations: List[InvestigationSummary] = Field(default_factory=list)
    recent_activity: List[ActivityItem] = Field(default_factory=list)
