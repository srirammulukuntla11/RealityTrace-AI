"""Pydantic schemas for Timeline Reconstruction and Relationship Graph APIs."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.events import EventEntities


class TimelineEventItem(BaseModel):
    """Event entry enriched with timeline order and conflict flags."""

    id: str
    description: str
    normalized_timestamp: Optional[str] = None
    original_timestamp: Optional[str] = None
    timestamp_precision: str
    timezone: Optional[str] = None
    source_evidence_ids: List[str] = Field(default_factory=list)
    source_filenames: List[str] = Field(default_factory=list)
    entities: EventEntities = Field(default_factory=EventEntities)
    locations: List[str] = Field(default_factory=list)
    extraction_method: str
    confidence: float
    uncertainty_notes: List[str] = Field(default_factory=list)
    has_conflict: bool = False
    conflict_ids: List[str] = Field(default_factory=list)


class TimelineResponse(BaseModel):
    """Chronologically ordered events separated from unknown-timestamp events."""

    investigation_id: str
    total_events: int
    ordered_count: int
    unknown_count: int
    conflict_event_count: int
    date_range_start: Optional[str] = None
    date_range_end: Optional[str] = None
    ordered_events: List[TimelineEventItem] = Field(default_factory=list)
    unknown_time_events: List[TimelineEventItem] = Field(default_factory=list)


class GraphNode(BaseModel):
    """React Flow compatible graph node."""

    id: str
    node_type: str  # "evidence" | "event" | "entity" | "location"
    label: str
    position: Dict[str, float]
    data: Dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    """React Flow compatible graph edge."""

    id: str
    source: str
    target: str
    edge_type: str
    label: str
    explanation: str = ""
    confidence: Optional[float] = None


class GraphResponse(BaseModel):
    """Complete relationship graph payload generated via NetworkX."""

    investigation_id: str
    node_count: int
    edge_count: int
    nodes: List[GraphNode] = Field(default_factory=list)
    edges: List[GraphEdge] = Field(default_factory=list)
