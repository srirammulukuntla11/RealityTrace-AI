"""Stage 9 tests for ReportLab PDF report generation and CSV inventory export."""

from pathlib import Path

import fitz
from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings
from app.database.mongodb import get_database
from app.main import app
from tests.test_stage3_investigations_evidence import MemoryDatabase


@pytest.fixture()
def stage9_env(tmp_path: Path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 5)
    mem_db = MemoryDatabase()
    app.dependency_overrides[get_database] = lambda: mem_db
    try:
        yield mem_db
    finally:
        app.dependency_overrides.clear()


def test_pdf_report_and_csv_inventory_generation(stage9_env) -> None:
    with TestClient(app) as client:
        inv_id = client.post(
            "/api/investigations",
            json={
                "title": "R&D Lab Access Review <2026>",
                "description": "Audit badge & guard logs with special chars like A & B.",
            },
        ).json()["id"]

        report_a = b"2026-12-10 21:15 Officer Maya Rao entered Server Room B with 2 drives.\n"
        report_b = b"2026-12-10 21:17 Guard saw Officer Maya Rao at Main Gate with 4 drives.\nAn undated sticky note was left."

        client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("badge&access.txt", report_a, "text/plain")),
                ("files", ("guard_log.txt", report_b, "text/plain")),
            ],
        )
        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200

        # Download PDF report
        pdf_resp = client.get(f"/api/investigations/{inv_id}/report")
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"].startswith("application/pdf")
        assert pdf_resp.content.startswith(b"%PDF-")

        # Parse generated PDF via PyMuPDF to verify real sections rendered
        pdf_doc = fitz.open(stream=pdf_resp.content, filetype="pdf")
        full_pdf_text = "\n".join(page.get_text("text") for page in pdf_doc)
        pdf_doc.close()

        assert "RealityTrace AI" in full_pdf_text
        assert "Uploaded Evidence Inventory" in full_pdf_text
        assert "Reconstructed Chronological Timeline" in full_pdf_text
        assert "Potential Contradictions" in full_pdf_text
        assert "Missing Information" in full_pdf_text
        assert "badge&access.txt" in full_pdf_text

        # Export CSV inventory
        csv_resp = client.get(f"/api/investigations/{inv_id}/report/inventory.csv")
        assert csv_resp.status_code == 200
        assert "original_filename" in csv_resp.text
        assert "badge&access.txt" in csv_resp.text
