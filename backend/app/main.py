"""FastAPI application entry point for RealityTrace AI."""

from contextlib import asynccontextmanager
import logging
from typing import Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.contradictions import router as contradictions_router
from app.api.dashboard import router as dashboard_router
from app.api.events import router as events_router
from app.api.evidence import router as evidence_router
from app.api.graph import router as graph_router
from app.api.health import router as health_router
from app.api.investigations import router as investigations_router
from app.api.processing import router as processing_router
from app.api.relationships import router as relationships_router
from app.api.reports import router as reports_router
from app.api.timeline import router as timeline_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.mongodb import mongo_manager

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Manage startup and shutdown tasks for storage and MongoDB."""
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    mongo_manager.connect()
    logger.info("%s API started in %s mode.", settings.APP_NAME, settings.APP_ENV)
    try:
        yield
    finally:
        mongo_manager.close()
        logger.info("%s API shutdown complete.", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Incident Reconstruction & Evidence Intelligence System",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(investigations_router, prefix="/api")
app.include_router(evidence_router, prefix="/api")
app.include_router(processing_router, prefix="/api")
app.include_router(events_router, prefix="/api")
app.include_router(relationships_router, prefix="/api")
app.include_router(contradictions_router, prefix="/api")
app.include_router(timeline_router, prefix="/api")
app.include_router(graph_router, prefix="/api")
app.include_router(reports_router, prefix="/api")


@app.get("/", tags=["root"])
def read_root() -> Dict[str, str]:
    """Provide basic API identification at the root endpoint."""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "health": "/api/health",
    }
