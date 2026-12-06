"""Pydantic schemas for investigation processing pipeline endpoints."""

from typing import List, Optional

from pydantic import BaseModel, Field


class EvidenceProcessOutcome(BaseModel):
    """Per-evidence extraction status summary."""

    evidence_id: str
    filename: str
    status: str
    extraction_method: Optional[str] = None
    char_count: int = 0
    error: Optional[str] = None


class ProcessResponse(BaseModel):
    """Response payload for POST /api/investigations/{id}/process."""

    investigation_id: str
    status: str
    total_evidence: int
    processed_count: int
    skipped_count: int
    failed_count: int
    events_generated: int = 0
    relationships_generated: int = 0
    contradictions_detected: int = 0
    results: List[EvidenceProcessOutcome] = Field(default_factory=list)
    message: str
