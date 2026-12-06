"""Stage 1 tests for FastAPI application and /api/health endpoint."""

from fastapi.testclient import TestClient

from app.database.mongodb import mongo_manager
from app.main import app


def test_root_endpoint() -> None:
    """Root endpoint should identify the service and health URL."""
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "RealityTrace AI"
    assert payload["health"] == "/api/health"


def test_health_endpoint_when_db_unconfigured(monkeypatch) -> None:
    """Health endpoint should report degraded status clearly when DB is not configured."""
    monkeypatch.setattr(
        mongo_manager,
        "health_check",
        lambda: {
            "configured": False,
            "connected": False,
            "database": "realitytrace_ai",
            "latency_ms": None,
            "detail": "MONGODB_URI is not configured in backend/.env.",
        },
    )
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["database"]["configured"] is False
    assert payload["database"]["connected"] is False


def test_health_endpoint_when_db_connected(monkeypatch) -> None:
    """Health endpoint should report ok when MongoDB ping succeeds."""
    monkeypatch.setattr(
        mongo_manager,
        "health_check",
        lambda: {
            "configured": True,
            "connected": True,
            "database": "realitytrace_ai",
            "latency_ms": 18.4,
            "detail": "Connected to MongoDB Atlas.",
        },
    )
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"]["connected"] is True
    assert payload["database"]["latency_ms"] == 18.4
