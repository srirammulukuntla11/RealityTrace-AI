"""Stage 4 tests for TXT, PDF, scanned PDF, image OCR, and corrupted file handling."""

from io import BytesIO
from pathlib import Path

import fitz
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
import pytest

from app.core.config import get_settings
from app.database.mongodb import get_database
from app.main import app
from app.services.ocr.ocr_service import resolve_tesseract_cmd
from tests.test_stage3_investigations_evidence import MemoryDatabase


@pytest.fixture()
def stage4_env(tmp_path: Path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 5)
    mem_db = MemoryDatabase()
    app.dependency_overrides[get_database] = lambda: mem_db
    try:
        yield mem_db
    finally:
        app.dependency_overrides.clear()


def make_text_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=12)
    data = doc.tobytes()
    doc.close()
    return data


def make_image_with_text(text: str) -> bytes:
    img = Image.new("RGB", (600, 140), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=26)
    draw.text((24, 48), text, fill=(0, 0, 0), font=font)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def make_scanned_pdf_bytes(text: str) -> bytes:
    img_bytes = make_image_with_text(text)
    doc = fitz.open()
    page = doc.new_page(width=620, height=200)
    page.insert_image(fitz.Rect(10, 20, 610, 160), stream=img_bytes)
    data = doc.tobytes()
    doc.close()
    return data


def test_txt_and_pdf_extraction_and_caching(stage4_env) -> None:
    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "Stage 4 Extraction"}).json()["id"]

        pdf_bytes = make_text_pdf_bytes(
            "2026-12-01 14:30 Witness Maya Rao observed server cabinet 4 opened."
        )
        txt_bytes = b"2026-12-01 14:35 Alert triggered on Terminal B."

        up = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("witness_report.pdf", pdf_bytes, "application/pdf")),
                ("files", ("alert_log.txt", txt_bytes, "text/plain")),
            ],
        )
        assert up.status_code == 201

        proc1 = client.post(f"/api/investigations/{inv_id}/process")
        assert proc1.status_code == 200
        p1 = proc1.json()
        assert p1["status"] == "completed"
        assert p1["processed_count"] == 2
        assert p1["failed_count"] == 0

        # Second call skips cached completed extractions unless force=true
        proc2 = client.post(f"/api/investigations/{inv_id}/process")
        assert proc2.status_code == 200
        assert proc2.json()["skipped_count"] == 2
        assert proc2.json()["processed_count"] == 0

        ev_items = client.get(f"/api/investigations/{inv_id}/evidence").json()
        by_name = {item["original_filename"]: item for item in ev_items}
        assert "Maya Rao" in by_name["witness_report.pdf"]["extracted_text"]
        assert by_name["witness_report.pdf"]["extraction_method"] == "pymupdf"
        assert "Terminal B" in by_name["alert_log.txt"]["extracted_text"]
        assert by_name["alert_log.txt"]["extraction_method"] == "text_reader"


def test_corrupted_pdf_fails_gracefully_without_blocking_valid_files(stage4_env) -> None:
    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "Corrupted File Test"}).json()["id"]

        # Starts with %PDF- magic bytes to pass upload check, but corrupted body
        corrupted_pdf = b"%PDF-1.4\n%%%CORRUPTED_BINARY_GARBAGE_NO_XREF%%%"
        valid_txt = b"Valid log entry at 10:15 AM."

        up = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("broken.pdf", corrupted_pdf, "application/pdf")),
                ("files", ("good.txt", valid_txt, "text/plain")),
            ],
        )
        assert up.status_code == 201

        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200
        data = proc.json()
        assert data["processed_count"] == 1
        assert data["failed_count"] == 1
        assert data["status"] == "completed"

        ev_items = client.get(f"/api/investigations/{inv_id}/evidence").json()
        by_name = {item["original_filename"]: item for item in ev_items}
        assert by_name["good.txt"]["extraction_status"] == "completed"
        assert by_name["broken.pdf"]["extraction_status"] == "failed"
        assert by_name["broken.pdf"]["extraction_error"] is not None


def test_image_and_scanned_pdf_ocr(stage4_env) -> None:
    if not resolve_tesseract_cmd():
        pytest.skip("Tesseract binary not installed on this machine")

    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "OCR Test"}).json()["id"]

        img_bytes = make_image_with_text("GATE PASS 4092")
        scanned_pdf = make_scanned_pdf_bytes("SCANNED LOG 2026")

        up = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("gate_pass.png", img_bytes, "image/png")),
                ("files", ("scan.pdf", scanned_pdf, "application/pdf")),
            ],
        )
        assert up.status_code == 201

        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200
        data = proc.json()
        assert data["processed_count"] == 2
        assert data["failed_count"] == 0

        ev_items = client.get(f"/api/investigations/{inv_id}/evidence").json()
        by_name = {item["original_filename"]: item for item in ev_items}
        assert by_name["gate_pass.png"]["extraction_method"] == "tesseract_ocr"
        assert "4092" in (by_name["gate_pass.png"]["extracted_text"] or "")
        assert by_name["scan.pdf"]["extraction_method"] == "pymupdf+tesseract_ocr"
        assert "2026" in (by_name["scan.pdf"]["extracted_text"] or "")


def test_ocr_pipeline_and_corrupted_image_handling(stage4_env, monkeypatch) -> None:
    """Verify Pillow image preprocessing, scanned PDF pixmap OCR path, and corrupted PNG handling."""
    monkeypatch.setattr("app.services.ocr.ocr_service.resolve_tesseract_cmd", lambda: "tesseract")
    monkeypatch.setattr(
        "app.services.ocr.ocr_service.pytesseract.image_to_string",
        lambda img: f"OCR_EXTRACTED_{img.width}x{img.height}",
    )

    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "OCR Pipeline Unit"}).json()["id"]

        img_bytes = make_image_with_text("GATE PASS 4092")
        scanned_pdf = make_scanned_pdf_bytes("SCANNED LOG 2026")
        corrupted_png = b"\x89PNG\r\n\x1a\nCORRUPTED_DATA"

        up = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("gate_pass.png", img_bytes, "image/png")),
                ("files", ("scan.pdf", scanned_pdf, "application/pdf")),
                ("files", ("bad.png", corrupted_png, "image/png")),
            ],
        )
        assert up.status_code == 201

        proc = client.post(f"/api/investigations/{inv_id}/process")
        assert proc.status_code == 200
        data = proc.json()
        assert data["processed_count"] == 2
        assert data["failed_count"] == 1

        ev_items = client.get(f"/api/investigations/{inv_id}/evidence").json()
        by_name = {item["original_filename"]: item for item in ev_items}
        assert by_name["gate_pass.png"]["extraction_method"] == "tesseract_ocr"
        assert "OCR_EXTRACTED_1200x280" in (by_name["gate_pass.png"]["extracted_text"] or "")
        assert by_name["scan.pdf"]["extraction_method"] == "pymupdf+tesseract_ocr"
        assert "[Page 1]" in (by_name["scan.pdf"]["extracted_text"] or "")
        assert by_name["bad.png"]["extraction_status"] == "failed"
