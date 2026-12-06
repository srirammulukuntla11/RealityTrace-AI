"""Stage 6 tests for evidence and event correlation engine."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings
from app.database.mongodb import get_database
from app.main import app
from tests.test_stage3_investigations_evidence import MemoryDatabase


@pytest.fixture()
def stage6_env(tmp_path: Path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 5)
    mem_db = MemoryDatabase()
    app.dependency_overrides[get_database] = lambda: mem_db
    try:
        yield mem_db
    finally:
        app.dependency_overrides.clear()


def test_correlates_related_evidence_and_events_and_skips_unrelated(stage6_env) -> None:
    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "Stage 6 Correlation"}).json()["id"]

        doc1 = b"2026-12-10 21:15 Officer Maya Rao entered Server Room B using Badge #4412."
        doc2 = b"2026-12-10 21:20 Guard noticed Maya Rao exiting Server Room B near Terminal B."
        unrelated = b"2026-01-03 08:00 Routine annual fire extinguisher inspection completed in Cafeteria."

        up = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("badge_log.txt", doc1, "text/plain")),
                ("files", ("witness_note.txt", doc2, "text/plain")),
                ("files", ("cafeteria.txt", unrelated, "text/plain")),
            ],
        )
        assert up.status_code == 201

        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200
        assert proc.json()["relationships_generated"] >= 2

        rels = client.get(f"/api/investigations/{inv_id}/relationships").json()
        assert len(rels) >= 2
        for rel in rels:
            assert rel["explanation"]
            assert rel["confidence"] >= 0.30

        # Check that badge_log and witness_note are correlated, while cafeteria is not
        ev_items = {e["original_filename"]: e["id"] for e in client.get(f"/api/investigations/{inv_id}/evidence").json()}
        ev_rels = [r for r in rels if r["source_type"] == "evidence" and r["target_type"] == "evidence"]
        paired_ids = {frozenset([r["source_id"], r["target_id"]]) for r in ev_rels}
        assert frozenset([ev_items["badge_log.txt"], ev_items["witness_note.txt"]]) in paired_ids
        assert frozenset([ev_items["badge_log.txt"], ev_items["cafeteria.txt"]]) not in paired_ids
