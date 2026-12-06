"""Pydantic response schemas for health and system status endpoints."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class DatabaseHealth(BaseModel):
    """MongoDB Atlas connectivity summary."""

    configured: bool
    connected: bool
    database: str
    latency_ms: Optional[float] = None
    detail: str


class HealthResponse(BaseModel):
    """API health-check payload."""

    status: Literal["ok", "degraded"]
    app_name: str
    version: str
    environment: str
    timestamp: datetime
    database: DatabaseHealth
