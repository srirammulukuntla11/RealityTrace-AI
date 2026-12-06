"""Stage 10 end-to-end tests on the synthetic sample dataset and edge-case/security checks."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings
from app.database.mongodb import get_database
from app.main import app
from app.services.ocr.ocr_service import resolve_tesseract_cmd
from tests.test_stage3_investigations_evidence import MemoryDatabase

SAMPLE_DOCS_DIR = Path(__file__).resolve().parents[2] / "sample-data" / "documents"


@pytest.fixture()
def stage10_env(tmp_path: Path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 10)
    mem_db = MemoryDatabase()
    app.dependency_overrides[get_database] = lambda: mem_db
    try:
        yield mem_db
    finally:
        app.dependency_overrides.clear()


def test_empty_investigation_endpoints_handle_zero_records_cleanly(stage10_env) -> None:
    """Empty investigations must return clean empty payloads and a valid PDF report without 500s."""
    with TestClient(app) as client:
        inv = client.post("/api/investigations", json={"title": "Empty Case Check"}).json()
        inv_id = inv["id"]

        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200
        assert proc.json()["status"] == "draft"
        assert proc.json()["total_evidence"] == 0

        assert client.get(f"/api/investigations/{inv_id}/evidence").json() == []
        assert client.get(f"/api/investigations/{inv_id}/events").json() == []
        assert client.get(f"/api/investigations/{inv_id}/relationships").json() == []
        assert client.get(f"/api/investigations/{inv_id}/contradictions").json() == []

        tl = client.get(f"/api/investigations/{inv_id}/timeline").json()
        assert tl["total_events"] == 0

        graph = client.get(f"/api/investigations/{inv_id}/graph").json()
        assert graph["node_count"] == 0

        pdf = client.get(f"/api/investigations/{inv_id}/report")
        assert pdf.status_code == 200
        assert pdf.content.startswith(b"%PDF-")


def test_full_synthetic_demo_dataset_end_to_end(stage10_env, monkeypatch) -> None:
    """Run all 6 synthetic sample-data files through upload, extraction, NLP, correlation, contradiction, timeline, graph, and PDF."""
    if not resolve_tesseract_cmd():
        monkeypatch.setattr("app.services.ocr.ocr_service.resolve_tesseract_cmd", lambda: "tesseract")
        monkeypatch.setattr(
            "app.services.ocr.ocr_service.pytesseract.image_to_string",
            lambda img: "2026-12-04 21:05 Officer Maya Rao Badge #4412 Server Room B",
        )

    files_to_upload = [
        ("badge_access_log.txt", "text/plain"),
        ("guard_chat_log.txt", "text/plain"),
        ("security_incident_report.pdf", "application/pdf"),
        ("it_audit_summary.pdf", "application/pdf"),
        ("visitor_pass_photo.png", "image/png"),
        ("cctv_terminal_still.png", "image/png"),
    ]

    with TestClient(app) as client:
        inv_id = client.post(
            "/api/investigations",
            json={
                "title": "Demo: Server Room B Access & Hardware Audit",
                "description": "Synthetic multi-format investigation.",
            },
        ).json()["id"]

        multipart_payload = []
        for fname, mime in files_to_upload:
            fpath = SAMPLE_DOCS_DIR / fname
            assert fpath.exists(), f"Missing synthetic sample file: {fpath}"
            multipart_payload.append(("files", (fname, fpath.read_bytes(), mime)))

        up = client.post(f"/api/investigations/{inv_id}/evidence", files=multipart_payload)
        assert up.status_code == 201
        assert len(up.json()["uploaded"]) == 6

        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200
        proc_data = proc.json()
        assert proc_data["processed_count"] == 6
        assert proc_data["failed_count"] == 0
        assert proc_data["events_generated"] >= 7
        assert proc_data["relationships_generated"] >= 3
        assert proc_data["contradictions_detected"] >= 2

        tl = client.get(f"/api/investigations/{inv_id}/timeline").json()
        assert tl["ordered_count"] >= 6
        assert tl["unknown_count"] >= 1
        assert tl["conflict_event_count"] >= 2

        cons = client.get(f"/api/investigations/{inv_id}/contradictions").json()
        con_types = {c["contradiction_type"] for c in cons}
        assert "location_conflict" in con_types
        assert "numeric_conflict" in con_types

        graph = client.get(f"/api/investigations/{inv_id}/graph").json()
        assert graph["node_count"] >= 10
        assert graph["edge_count"] >= 10

        pdf = client.get(f"/api/investigations/{inv_id}/report")
        assert pdf.status_code == 200
        assert pdf.content.startswith(b"%PDF-")

        deleted = client.delete(f"/api/investigations/{inv_id}")
        assert deleted.status_code == 200
        assert deleted.json()["deleted"] is True


def test_one_click_demo_loader_endpoint(stage10_env) -> None:
    """POST /api/investigations/demo runs the real pipeline on sample-data/documents."""
    with TestClient(app) as client:
        demo = client.post("/api/investigations/demo")
        assert demo.status_code == 201
        payload = demo.json()
        assert payload["evidence_count"] == 6
        assert payload["event_count"] >= 7
        assert payload["contradiction_count"] >= 2
