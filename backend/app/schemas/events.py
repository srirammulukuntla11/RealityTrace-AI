"""Pydantic schemas for extracted event records and manual corrections."""

from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class EventEntities(BaseModel):
    """Named entities associated with an extracted event."""

    people: List[str] = Field(default_factory=list)
    organizations: List[str] = Field(default_factory=list)
    locations: List[str] = Field(default_factory=list)
    dates: List[str] = Field(default_factory=list)
    identifiers: List[str] = Field(default_factory=list)


class EventResponse(BaseModel):
    """Structured event record returned by the API."""

    id: str
    investigation_id: str
    description: str
    normalized_timestamp: Optional[str] = None
    original_timestamp: Optional[str] = None
    timestamp_precision: Literal["exact", "approximate", "date_only", "unknown"] = "unknown"
    timezone: Optional[str] = None
    source_evidence_ids: List[str] = Field(default_factory=list)
    source_filenames: List[str] = Field(default_factory=list)
    entities: EventEntities = Field(default_factory=EventEntities)
    locations: List[str] = Field(default_factory=list)
    numeric_claims: List[str] = Field(default_factory=list)
    extraction_method: str
    confidence: float
    uncertainty_notes: List[str] = Field(default_factory=list)
    source_excerpt: str = ""
    manually_edited: bool = False
    created_at: datetime


class EventUpdateRequest(BaseModel):
    """Manual event correction payload (FR-13)."""

    description: Optional[str] = Field(default=None, min_length=3, max_length=1000)
    original_timestamp: Optional[str] = Field(default=None, max_length=200)
    normalized_timestamp: Optional[str] = Field(default=None, max_length=64)
    timestamp_precision: Optional[Literal["exact", "approximate", "date_only", "unknown"]] = None
    uncertainty_notes: Optional[List[str]] = None

    @field_validator("description")
    @classmethod
    def clean_desc(cls, val: Optional[str]) -> Optional[str]:
        return val.strip() if val is not None else None
