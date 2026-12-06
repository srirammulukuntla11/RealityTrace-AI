"""Health-check API endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.config import get_settings
from app.database.mongodb import mongo_manager
from app.schemas.health import DatabaseHealth, HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Check API and database health")
def get_health() -> HealthResponse:
    """Return service metadata and MongoDB Atlas connectivity status."""
    settings = get_settings()
    db_status = mongo_manager.health_check()
    overall_status = "ok" if db_status["connected"] else "degraded"

    return HealthResponse(
        status=overall_status,
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        timestamp=datetime.now(timezone.utc),
        database=DatabaseHealth(**db_status),
    )
