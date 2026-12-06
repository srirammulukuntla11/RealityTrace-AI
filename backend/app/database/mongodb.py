"""MongoDB Atlas connection lifecycle, indexing, and health checks."""

import logging
import time
from typing import Any, Dict, Optional

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class MongoManager:
    """Manages a singleton PyMongo client for the application lifecycle."""

    def __init__(self) -> None:
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None

    def connect(self) -> bool:
        """Initialize MongoClient and verify connectivity if MONGODB_URI is set."""
        settings = get_settings()
        uri = settings.MONGODB_URI.strip()
        if not uri:
            logger.warning("MONGODB_URI is not configured; database connection skipped.")
            self.client = None
            self.db = None
            return False

        try:
            self.client = MongoClient(
                uri,
                serverSelectionTimeoutMS=settings.MONGODB_SERVER_SELECTION_TIMEOUT_MS,
            )
            self.client.admin.command("ping")
            self.db = self.client[settings.MONGODB_DB_NAME]
            self.ensure_indexes()
            logger.info("Connected to MongoDB database '%s'.", settings.MONGODB_DB_NAME)
            return True
        except PyMongoError as exc:
            logger.error("MongoDB connection failed: %s", exc.__class__.__name__)
            self.close()
            return False

    def close(self) -> None:
        """Close active MongoClient cleanly."""
        if self.client is not None:
            self.client.close()
        self.client = None
        self.db = None

    def ensure_indexes(self) -> None:
        """Create indexes required for investigation-scoped queries."""
        if self.db is None:
            return

        self.db["investigations"].create_index([("created_at", DESCENDING)])
        self.db["evidence"].create_index([("investigation_id", ASCENDING), ("created_at", DESCENDING)])
        self.db["events"].create_index([("investigation_id", ASCENDING), ("normalized_timestamp", ASCENDING)])
        self.db["relationships"].create_index([("investigation_id", ASCENDING)])
        self.db["contradictions"].create_index([("investigation_id", ASCENDING), ("status", ASCENDING)])

    def health_check(self) -> Dict[str, Any]:
        """Return structured database connectivity status without leaking credentials."""
        settings = get_settings()
        uri = settings.MONGODB_URI.strip()
        if not uri:
            return {
                "configured": False,
                "connected": False,
                "database": settings.MONGODB_DB_NAME,
                "latency_ms": None,
                "detail": "MONGODB_URI is not configured in backend/.env.",
            }

        start = time.perf_counter()
        try:
            if self.client is None:
                self.connect()
            if self.client is None:
                raise PyMongoError("Client initialization failed")
            self.client.admin.command("ping")
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return {
                "configured": True,
                "connected": True,
                "database": settings.MONGODB_DB_NAME,
                "latency_ms": latency_ms,
                "detail": "Connected to MongoDB Atlas.",
            }
        except PyMongoError as exc:
            return {
                "configured": True,
                "connected": False,
                "database": settings.MONGODB_DB_NAME,
                "latency_ms": None,
                "detail": f"MongoDB connection error ({exc.__class__.__name__}).",
            }


mongo_manager = MongoManager()


def get_database() -> Optional[Database]:
    """FastAPI dependency returning the active PyMongo database instance."""
    return mongo_manager.db
