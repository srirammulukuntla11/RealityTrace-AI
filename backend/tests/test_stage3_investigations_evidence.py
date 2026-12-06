"""Stage 3 tests for investigation CRUD, secure evidence upload, validation, and cascading deletion."""

from pathlib import Path
from typing import Any, Dict, List

from bson import ObjectId
from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings
from app.core.security import FileValidationError, resolve_private_file_path
from app.database.mongodb import get_database
from app.main import app


class InsertResult:
    def __init__(self, inserted_id: ObjectId) -> None:
        self.inserted_id = inserted_id


class FakeCursor:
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


class MemoryCollection:
    def __init__(self, docs: List[Dict[str, Any]] | None = None) -> None:
        self.docs: List[Dict[str, Any]] = docs if docs is not None else []

    @staticmethod
    def _matches(doc: Dict[str, Any], query: Dict[str, Any]) -> bool:
        for k, v in query.items():
            if isinstance(v, dict):
                if "$ne" in v and doc.get(k) == v["$ne"]:
                    return False
                if "$in" in v and doc.get(k) not in v["$in"]:
                    return False
            elif doc.get(k) != v:
                return False
        return True

    def insert_one(self, doc: Dict[str, Any]) -> InsertResult:
        stored = dict(doc)
        if "_id" not in stored:
            stored["_id"] = ObjectId()
        self.docs.append(stored)
        return InsertResult(stored["_id"])

    def count_documents(self, query: Dict[str, Any]) -> int:
        if not query:
            return len(self.docs)
        return sum(1 for doc in self.docs if self._matches(doc, query))

    def find(self, query: Dict[str, Any]) -> FakeCursor:
        if not query:
            return FakeCursor(self.docs)
        return FakeCursor([doc for doc in self.docs if self._matches(doc, query)])

    def find_one(self, query: Dict[str, Any]) -> Dict[str, Any] | None:
        for doc in self.docs:
            if self._matches(doc, query):
                return doc
        return None

    def update_one(self, query: Dict[str, Any], update: Dict[str, Any]) -> None:
        doc = self.find_one(query)
        if doc is not None and "$set" in update:
            doc.update(update["$set"])

    def delete_one(self, query: Dict[str, Any]) -> None:
        for idx, doc in enumerate(self.docs):
            if self._matches(doc, query):
                self.docs.pop(idx)
                return

    def delete_many(self, query: Dict[str, Any]) -> None:
        self.docs = [doc for doc in self.docs if not self._matches(doc, query)]


class MemoryDatabase:
    def __init__(self) -> None:
        self.collections: Dict[str, MemoryCollection] = {
            "investigations": MemoryCollection(),
            "evidence": MemoryCollection(),
            "events": MemoryCollection(),
            "relationships": MemoryCollection(),
            "contradictions": MemoryCollection(),
        }

    def __getitem__(self, name: str) -> MemoryCollection:
        if name not in self.collections:
            self.collections[name] = MemoryCollection()
        return self.collections[name]


@pytest.fixture()
def isolated_env(tmp_path: Path, monkeypatch):
    """Provide an isolated upload directory and in-memory DB per test."""
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 1)
    mem_db = MemoryDatabase()
    app.dependency_overrides[get_database] = lambda: mem_db
    try:
        yield mem_db, tmp_path / "uploads"
    finally:
        app.dependency_overrides.clear()


def test_create_list_get_and_cascade_delete_investigation(isolated_env) -> None:
    mem_db, upload_dir = isolated_env
    with TestClient(app) as client:
        # Invalid short title rejected
        bad = client.post("/api/investigations", json={"title": "ab", "description": ""})
        assert bad.status_code == 422

        # Create investigation
        created = client.post(
            "/api/investigations",
            json={"title": "Incident Alpha", "description": "Check server access logs"},
        )
        assert created.status_code == 201
        inv_id = created.json()["id"]

        # Upload a valid TXT evidence file
        up = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[("files", ("log.txt", b"2026-12-01 09:00 Door unlocked.", "text/plain"))],
        )
        assert up.status_code == 201
        assert len(up.json()["uploaded"]) == 1

        # Seed linked child records to verify cascade deletion
        mem_db["events"].insert_one({"investigation_id": inv_id, "description": "Door unlocked"})
        mem_db["relationships"].insert_one({"investigation_id": inv_id})
        mem_db["contradictions"].insert_one({"investigation_id": inv_id})

        inv_folder = upload_dir / inv_id
        assert inv_folder.exists()
        assert len(list(inv_folder.iterdir())) == 1

        # Cascade delete investigation
        deleted = client.delete(f"/api/investigations/{inv_id}")
        assert deleted.status_code == 200
        assert deleted.json()["deleted"] is True

        assert mem_db["investigations"].count_documents({}) == 0
        assert mem_db["evidence"].count_documents({}) == 0
        assert mem_db["events"].count_documents({}) == 0
        assert mem_db["relationships"].count_documents({}) == 0
        assert mem_db["contradictions"].count_documents({}) == 0
        assert not inv_folder.exists()


def test_valid_uploads_content_streaming_and_duplicate_rejection(isolated_env) -> None:
    _, upload_dir = isolated_env
    with TestClient(app) as client:
        inv = client.post("/api/investigations", json={"title": "Batch Evidence Case"}).json()
        inv_id = inv["id"]

        pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n"
        png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
        jpg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF"

        resp = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("report.pdf", pdf_bytes, "application/pdf")),
                ("files", ("photo.png", png_bytes, "image/png")),
                ("files", ("still.jpg", jpg_bytes, "image/jpeg")),
            ],
        )
        assert resp.status_code == 201
        payload = resp.json()
        assert len(payload["uploaded"]) == 3
        assert payload["errors"] == []

        # List evidence inventory
        inv_list = client.get(f"/api/investigations/{inv_id}/evidence")
        assert inv_list.status_code == 200
        assert len(inv_list.json()) == 3

        # Inspect single evidence detail & secure content streaming
        ev_id = payload["uploaded"][0]["id"]
        detail = client.get(f"/api/investigations/{inv_id}/evidence/{ev_id}")
        assert detail.status_code == 200
        assert detail.json()["original_filename"] == "report.pdf"

        content_resp = client.get(f"/api/investigations/{inv_id}/evidence/{ev_id}/content")
        assert content_resp.status_code == 200
        assert content_resp.headers["x-content-type-options"] == "nosniff"
        assert content_resp.content == pdf_bytes

        # Duplicate upload rejected cleanly
        dup = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[("files", ("report_copy.pdf", pdf_bytes, "application/pdf"))],
        )
        assert dup.status_code == 400
        assert "Duplicate file" in dup.json()["detail"]

        # Delete single evidence removes file from disk
        del_ev = client.delete(f"/api/investigations/{inv_id}/evidence/{ev_id}")
        assert del_ev.status_code == 200
        assert len(list((upload_dir / inv_id).iterdir())) == 2


def test_security_rejects_invalid_spoofed_empty_and_oversized_files(isolated_env) -> None:
    _, upload_dir = isolated_env
    with TestClient(app) as client:
        inv_id = client.post("/api/investigations", json={"title": "Security Test Case"}).json()["id"]

        # Disallowed extension
        bad_ext = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[("files", ("malware.exe", b"MZ\x90\x00", "application/octet-stream"))],
        )
        assert bad_ext.status_code == 400

        # Spoofed PDF (plain text renamed to .pdf)
        spoof_pdf = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[("files", ("fake.pdf", b"Not actually a PDF file", "application/pdf"))],
        )
        assert spoof_pdf.status_code == 400
        assert "PDF header" in spoof_pdf.json()["detail"]

        # Empty file
        empty = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[("files", ("empty.txt", b"", "text/plain"))],
        )
        assert empty.status_code == 400

        # Oversized file (> 1 MB test cap)
        oversized = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[("files", ("huge.txt", b"A" * (1024 * 1024 + 50), "text/plain"))],
        )
        assert oversized.status_code == 400

        # Mixed batch: 1 valid + 1 invalid keeps valid and reports error
        mixed = client.post(
            f"/api/investigations/{inv_id}/evidence",
            files=[
                ("files", ("valid.txt", b"Valid witness note.", "text/plain")),
                ("files", ("bad.sh", b"#!/bin/sh\nrm -rf /", "text/plain")),
            ],
        )
        assert mixed.status_code == 201
        assert len(mixed.json()["uploaded"]) == 1
        assert len(mixed.json()["errors"]) == 1
        assert len(list((upload_dir / inv_id).iterdir())) == 1


def test_path_traversal_prevention() -> None:
    with pytest.raises(FileValidationError):
        resolve_private_file_path("../etc", "abcdef0123456789abcdef0123456789.txt")
    with pytest.raises(FileValidationError):
        resolve_private_file_path("656565656565656565656565", "../../secret.txt")
