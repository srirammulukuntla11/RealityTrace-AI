"""Stage 2 tests for dashboard metrics and read-only investigation endpoints."""

from datetime import datetime, timezone
from typing import Any, Dict, List

from bson import ObjectId
from fastapi.testclient import TestClient

from app.database.mongodb import get_database
from app.main import app


class FakeCursor:
    """Minimal cursor mock supporting sort and limit."""

    def __init__(self, docs: List[Dict[str, Any]]) -> None:
        self._docs = list(docs)

    def sort(self, field: str, direction: int) -> "FakeCursor":
        reverse = direction < 0
        self._docs.sort(key=lambda d: d.get(field, ""), reverse=reverse)
        return self

    def limit(self, count: int) -> "FakeCursor":
        self._docs = self._docs[:count]
        return self

    def __iter__(self):
        return iter(self._docs)


class FakeCollection:
    """Minimal in-memory MongoDB collection stand-in for unit tests."""

    def __init__(self, docs: List[Dict[str, Any]]) -> None:
        self._docs = docs

    def count_documents(self, query: Dict[str, Any]) -> int:
        if not query:
            return len(self._docs)
        return sum(1 for doc in self._docs if all(doc.get(k) == v for k, v in query.items()))

    def find(self, query: Dict[str, Any]) -> FakeCursor:
        if not query:
            return FakeCursor(self._docs)
        matched = [doc for doc in self._docs if all(doc.get(k) == v for k, v in query.items())]
        return FakeCursor(matched)

    def find_one(self, query: Dict[str, Any]) -> Dict[str, Any] | None:
        for doc in self._docs:
            if all(doc.get(k) == v for k, v in query.items()):
                return doc
        return None


class FakeDatabase:
    """In-memory stand-in for PyMongo Database."""

    def __init__(self, collections: Dict[str, List[Dict[str, Any]]]) -> None:
        self._collections = collections

    def __getitem__(self, name: str) -> FakeCollection:
        return FakeCollection(self._collections.get(name, []))


def test_dashboard_empty_database() -> None:
    """Dashboard returns zeroed counts and empty lists when no records exist."""
    fake_db = FakeDatabase(
        {"investigations": [], "evidence": [], "events": [], "contradictions": []}
    )
    app.dependency_overrides[get_database] = lambda: fake_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/dashboard")
        assert response.status_code == 200
        data = response.json()
        assert data["stats"] == {
            "total_investigations": 0,
            "total_evidence": 0,
            "total_events": 0,
            "total_contradictions": 0,
            "evidence_by_type": {},
            "investigations_by_status": {},
        }
        assert data["recent_investigations"] == []
        assert data["recent_activity"] == []
    finally:
        app.dependency_overrides.clear()


def test_dashboard_and_investigations_with_records() -> None:
    """Dashboard and investigation endpoints reflect real database documents."""
    inv_id = ObjectId()
    now = datetime.now(timezone.utc)
    fake_db = FakeDatabase(
        {
            "investigations": [
                {
                    "_id": inv_id,
                    "title": "Warehouse Access Audit",
                    "description": "Review after-hours badge logs and CCTV stills.",
                    "status": "draft",
                    "created_at": now,
                    "updated_at": now,
                }
            ],
            "evidence": [
                {
                    "_id": ObjectId(),
                    "investigation_id": str(inv_id),
                    "original_filename": "badge_log.txt",
                    "extraction_status": "completed",
                    "created_at": now,
                }
            ],
            "events": [{"_id": ObjectId(), "investigation_id": str(inv_id)}],
            "contradictions": [],
        }
    )
    app.dependency_overrides[get_database] = lambda: fake_db
    try:
        with TestClient(app) as client:
            dash = client.get("/api/dashboard")
            assert dash.status_code == 200
            dash_json = dash.json()
            assert dash_json["stats"]["total_investigations"] == 1
            assert dash_json["stats"]["total_evidence"] == 1
            assert dash_json["stats"]["total_events"] == 1
            assert dash_json["recent_investigations"][0]["title"] == "Warehouse Access Audit"
            assert dash_json["recent_activity"][0]["label"] == "badge_log.txt"

            inv_list = client.get("/api/investigations")
            assert inv_list.status_code == 200
            assert len(inv_list.json()) == 1

            inv_detail = client.get(f"/api/investigations/{inv_id}")
            assert inv_detail.status_code == 200
            assert inv_detail.json()["evidence_count"] == 1

            missing = client.get(f"/api/investigations/{ObjectId()}")
            assert missing.status_code == 404

            invalid = client.get("/api/investigations/not-an-object-id")
            assert invalid.status_code == 400
    finally:
        app.dependency_overrides.clear()


def test_dashboard_returns_503_when_db_unavailable() -> None:
    """Dashboard returns 503 when MongoDB connection is unavailable."""
    app.dependency_overrides[get_database] = lambda: None
    try:
        with TestClient(app) as client:
            response = client.get("/api/dashboard")
        assert response.status_code == 503
    finally:
        app.dependency_overrides.clear()
