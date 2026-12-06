"""Stage 7 tests for explainable contradiction detection and human review updates."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings
from app.database.mongodb import get_database
from app.main import app
from tests.test_stage3_investigations_evidence import MemoryDatabase


@pytest.fixture()
def stage7_env(tmp_path: Path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 5)
    mem_db = MemoryDatabase()
    app.dependency_overrides[get_database] = lambda: mem_db
    try:
        yield mem_db
    finally:
        app.dependency_overrides.clear()


def test_detects_location_date_and_numeric_contradictions_and_review_flow(stage7_env) -> None:
    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "Stage 7 Contradictions"}).json()["id"]

        report_a = (
            b"2026-12-10 21:15 Officer Maya Rao entered Server Room B and removed 2 laptops.\n"
            b"2026-12-10 21:30 The server cabinet door was locked after inspection.\n"
        )
        report_b = (
            b"2026-12-10 21:18 Guard saw Officer Maya Rao at Main Gate with 5 laptops.\n"
            b"2026-12-11 21:30 The server cabinet door was unlocked during inspection.\n"
        )

        up = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("report_a.txt", report_a, "text/plain")),
                ("files", ("report_b.txt", report_b, "text/plain")),
            ],
        )
        assert up.status_code == 201

        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200
        assert proc.json()["contradictions_detected"] >= 2

        cons = client.get(f"/api/investigations/{inv_id}/contradictions").json()
        types = {c["contradiction_type"] for c in cons}
        assert "location_conflict" in types
        assert "numeric_conflict" in types
        assert all(len(c["supporting_evidence_ids"]) >= 1 for c in cons)
        assert all(c["status"] == "unreviewed" for c in cons)

        # Update human review status
        first_id = cons[0]["id"]
        reviewed = client.patch(
            f"/api/investigations/{inv_id}/contradictions/{first_id}",
            json={"status": "confirmed", "reviewer_note": "Verified badge log vs guard statement."},
        )
        assert reviewed.status_code == 200
        assert reviewed.json()["status"] == "confirmed"
        assert "Verified" in reviewed.json()["reviewer_note"]


def test_avoids_false_positive_on_consistent_approximate_and_exact_times(stage7_env) -> None:
    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "Stage 7 Consistency"}).json()["id"]

        note1 = b"2026-12-12 17:10 Officer Maya Rao entered Server Room B."
        note2 = b"12 December 2026, around 5 PM Maya Rao entered Server Room B."

        client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("badge.txt", note1, "text/plain")),
                ("files", ("witness.txt", note2, "text/plain")),
            ],
        )
        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200
        assert proc.json()["contradictions_detected"] == 0
