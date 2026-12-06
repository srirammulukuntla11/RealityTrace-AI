"""MongoDB document builders and serializers for investigations and evidence."""

from datetime import datetime, timezone
from typing import Any, Dict

from app.schemas.investigation import EvidenceItemResponse


def build_investigation_document(title: str, description: str) -> Dict[str, Any]:
    """Create a new MongoDB document for the investigations collection."""
    now = datetime.now(timezone.utc)
    return {
        "title": title,
        "description": description,
        "status": "draft",
        "created_at": now,
        "updated_at": now,
    }


def build_evidence_document(
    *,
    investigation_id: str,
    original_filename: str,
    stored_filename: str,
    file_type: str,
    mime_type: str,
    file_size: int,
    sha256: str,
    metadata: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Create a new MongoDB document for the evidence collection."""
    return {
        "investigation_id": investigation_id,
        "original_filename": original_filename,
        "stored_filename": stored_filename,
        "file_type": file_type,
        "mime_type": mime_type,
        "file_size": file_size,
        "sha256": sha256,
        "extracted_text": None,
        "extraction_method": None,
        "extraction_status": "pending",
        "extraction_error": None,
        "metadata": metadata or {},
        "created_at": datetime.now(timezone.utc),
    }


def serialize_evidence(doc: Dict[str, Any]) -> EvidenceItemResponse:
    """Convert a MongoDB evidence document into an API response schema."""
    return EvidenceItemResponse(
        id=str(doc["_id"]),
        investigation_id=str(doc["investigation_id"]),
        original_filename=doc.get("original_filename", "unknown"),
        file_type=doc.get("file_type", "unknown"),
        mime_type=doc.get("mime_type", "application/octet-stream"),
        file_size=int(doc.get("file_size", 0)),
        sha256=doc.get("sha256", ""),
        extracted_text=doc.get("extracted_text"),
        extraction_method=doc.get("extraction_method"),
        extraction_status=doc.get("extraction_status", "pending"),
        extraction_error=doc.get("extraction_error"),
        metadata=doc.get("metadata") or {},
        created_at=doc.get("created_at", datetime.now(timezone.utc)),
    )
