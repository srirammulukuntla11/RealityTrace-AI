"""Pydantic schemas for correlated relationships between evidence and events."""

from datetime import datetime
from typing import List

from pydantic import BaseModel, Field


class RelationshipResponse(BaseModel):
    """Explainable correlation edge stored in MongoDB."""

    id: str
    investigation_id: str
    source_type: str
    source_id: str
    target_type: str
    target_id: str
    relationship_type: str
    explanation: str
    confidence: float
    signals: List[str] = Field(default_factory=list)
    created_at: datetime
