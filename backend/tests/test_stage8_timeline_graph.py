"""Stage 8 tests for chronological timeline reconstruction and NetworkX graph generation."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings
from app.database.mongodb import get_database
from app.main import app
from tests.test_stage3_investigations_evidence import MemoryDatabase


@pytest.fixture()
def stage8_env(tmp_path: Path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 5)
    mem_db = MemoryDatabase()
    app.dependency_overrides[get_database] = lambda: mem_db
    try:
        yield mem_db
    finally:
        app.dependency_overrides.clear()


def test_timeline_ordering_unknown_section_and_networkx_graph(stage8_env) -> None:
    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "Stage 8 Visuals"}).json()["id"]

        log_a = (
            b"2026-12-12 18:10:00 Officer Maya Rao exited Warehouse 3.\n"
            b"2026-12-12 09:05:00 Officer Maya Rao entered Server Room B with Badge #4412.\n"
            b"An unidentified visitor left a note near Reception.\n"
        )
        log_b = b"12 December 2026, around 9 AM Guard saw Officer Maya Rao at Server Room B."

        client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("log_a.txt", log_a, "text/plain")),
                ("files", ("log_b.txt", log_b, "text/plain")),
            ],
        )
        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200

        # Timeline checks
        tl = client.get(f"/api/investigations/{inv_id}/timeline").json()
        assert tl["ordered_count"] >= 3
        assert tl["unknown_count"] == 1
        timestamps = [e["normalized_timestamp"] for e in tl["ordered_events"]]
        assert timestamps == sorted(timestamps)
        assert tl["unknown_time_events"][0]["normalized_timestamp"] is None

        # Graph checks
        graph = client.get(f"/api/investigations/{inv_id}/graph").json()
        assert graph["node_count"] >= 6
        assert graph["edge_count"] >= 4
        node_types = {n["node_type"] for n in graph["nodes"]}
        assert {"evidence", "event", "entity", "location"}.issubset(node_types)
