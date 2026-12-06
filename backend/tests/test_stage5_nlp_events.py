"""Stage 5 tests for entity extraction, timestamp normalization, unknown timestamps, and event API."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings
from app.database.mongodb import get_database
from app.main import app
from app.services.nlp.entity_extractor import extract_entities
from app.services.timestamps.timestamp_parser import normalize_timestamp_expression
from tests.test_stage3_investigations_evidence import MemoryDatabase


@pytest.fixture()
def stage5_env(tmp_path: Path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 5)
    mem_db = MemoryDatabase()
    app.dependency_overrides[get_database] = lambda: mem_db
    try:
        yield mem_db
    finally:
        app.dependency_overrides.clear()


def test_timestamp_normalization_and_no_invented_dates() -> None:
    exact = normalize_timestamp_expression("2026-12-12T17:05:00Z")
    assert exact.normalized_timestamp == "2026-12-12T17:05:00"
    assert exact.precision == "exact"
    assert exact.timezone == "Z"

    approx = normalize_timestamp_expression("12 December 2026, around 5 PM")
    assert approx.normalized_timestamp == "2026-12-12T17:00:00"
    assert approx.precision == "approximate"
    assert approx.original_timestamp == "12 December 2026, around 5 PM"

    date_only = normalize_timestamp_expression("December 12, 2026")
    assert date_only.normalized_timestamp == "2026-12-12T00:00:00"
    assert date_only.precision == "date_only"

    time_only = normalize_timestamp_expression("around 5:15 PM")
    assert time_only.normalized_timestamp is None
    assert time_only.precision == "unknown"
    assert any("not invented" in note.lower() for note in time_only.uncertainty_notes)


def test_entity_extraction_identifies_people_orgs_locations_and_ids() -> None:
    text = (
        "Officer Maya Rao from Apex Security entered Server Room B with Badge #4412 "
        "on December 12, 2026."
    )
    entities = extract_entities(text)
    assert any("Maya Rao" in p for p in entities.people)
    assert any("Apex Security" in o for o in entities.organizations)
    assert any("Server Room B" in loc for loc in entities.locations)
    assert any("4412" in ident for ident in entities.identifiers)


def test_event_extraction_pipeline_and_manual_correction(stage5_env) -> None:
    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "Stage 5 Events Case"}).json()["id"]

        log_text = (
            "Page 1\n"
            "2026-12-12 17:05:00 Officer Maya Rao entered Server Room B using Badge #4412.\n"
            "12 December 2026, around 5:20 PM Guard Arjun Patel observed two laptops removed from Warehouse 3.\n"
            "An unlabeled USB drive was left on the desk near Terminal B.\n"
        ).encode("utf-8")

        up = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[("files", ("incident_notes.txt", log_text, "text/plain"))],
        )
        assert up.status_code == 201

        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200
        assert proc.json()["events_generated"] == 3

        events = client.get(f"/api/investigations/{inv_id}/events").json()
        assert len(events) == 3

        precisions = {e["timestamp_precision"] for e in events}
        assert "exact" in precisions
        assert "approximate" in precisions
        assert "unknown" in precisions

        unknown_ev = next(e for e in events if e["timestamp_precision"] == "unknown")
        assert unknown_ev["normalized_timestamp"] is None
        assert len(unknown_ev["uncertainty_notes"]) >= 1

        # Manual event correction (FR-13)
        patch_resp = client.patch(
            f"/api/investigations/{inv_id}/events/{unknown_ev['id']}",
            json={
                "description": "Verified unlabeled USB drive recovered near Terminal B.",
                "original_timestamp": "2026-12-12 18:10",
            },
        )
        assert patch_resp.status_code == 200
        patched = patch_resp.json()
        assert patched["manually_edited"] is True
        assert patched["normalized_timestamp"] == "2026-12-12T18:10:00"
        assert patched["timestamp_precision"] == "exact"

        # Re-running processing preserves manually edited event
        proc2 = client.post(f"/api/investigations/{inv_id}/process")
        assert proc2.status_code == 200
        after_events = client.get(f"/api/investigations/{inv_id}/events").json()
        edited = [e for e in after_events if e["id"] == unknown_ev["id"]]
        assert len(edited) == 1
        assert edited[0]["manually_edited"] is True
