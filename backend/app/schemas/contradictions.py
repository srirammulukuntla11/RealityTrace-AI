"""Pydantic schemas for potential contradictions and human review updates."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class ContradictionResponse(BaseModel):
    """Potential discrepancy flagged for investigator review."""

    id: str
    investigation_id: str
    contradiction_type: str
    description: str
    reason: str
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    supporting_filenames: List[str] = Field(default_factory=list)
    event_ids: List[str] = Field(default_factory=list)
    conflicting_values: List[str] = Field(default_factory=list)
    review_priority: Literal["high", "medium", "low"] = "medium"
    confidence: float
    status: Literal["unreviewed", "confirmed", "dismissed"] = "unreviewed"
    reviewer_note: Optional[str] = None
    created_at: datetime


class ContradictionReviewUpdate(BaseModel):
    """Human review decision for a potential contradiction."""

    status: Literal["unreviewed", "confirmed", "dismissed"]
    reviewer_note: Optional[str] = Field(default=None, max_length=1000)
