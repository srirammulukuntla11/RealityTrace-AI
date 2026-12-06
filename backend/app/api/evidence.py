"""Evidence upload, inventory listing, and secure backend-controlled inspection endpoints."""

from datetime import datetime, timezone
import logging
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pymongo import DESCENDING
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.api.investigations import parse_object_id, require_database
from app.core.security import (
    FileValidationError,
    resolve_private_file_path,
    validate_and_store_upload,
)
from app.database.mongodb import get_database
from app.models.investigation import build_evidence_document, serialize_evidence
from app.schemas.investigation import (
    DeleteResponse,
    EvidenceItemResponse,
    EvidenceUploadError,
    EvidenceUploadResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/investigations/{investigation_id}/evidence", tags=["evidence"])


def ensure_investigation_exists(database: Database, investigation_id: str) -> None:
    """Verify the target investigation exists before operating on its evidence."""
    object_id = parse_object_id(investigation_id, "investigation")
    if database["investigations"].find_one({"_id": object_id}) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation not found.",
        )


@router.post(
    "",
    response_model=EvidenceUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload one or more evidence files",
)
async def upload_evidence(
    investigation_id: str,
    files: List[UploadFile] = File(...),
    db: Optional[Database] = Depends(get_database),
) -> EvidenceUploadResponse:
    """Validate, securely store privately, and register uploaded evidence files."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)

    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files were provided for upload.",
        )

    uploaded_items: List[EvidenceItemResponse] = []
    errors: List[EvidenceUploadError] = []

    for upload in files:
        display_name = Path(upload.filename or "evidence").name
        stored_filename: Optional[str] = None
        try:
            (
                safe_original_name,
                stored_filename,
                canonical_mime,
                file_size,
                sha256_hex,
            ) = await validate_and_store_upload(upload, investigation_id)

            duplicate = database["evidence"].find_one(
                {"investigation_id": investigation_id, "sha256": sha256_hex}
            )
            if duplicate is not None:
                dup_path = resolve_private_file_path(investigation_id, stored_filename)
                dup_path.unlink(missing_ok=True)
                errors.append(
                    EvidenceUploadError(
                        filename=safe_original_name,
                        detail=f"Duplicate file already uploaded as '{duplicate.get('original_filename', 'existing file')}'.",
                    )
                )
                continue

            ext = Path(stored_filename).suffix.lstrip(".").lower()
            doc = build_evidence_document(
                investigation_id=investigation_id,
                original_filename=safe_original_name,
                stored_filename=stored_filename,
                file_type=ext,
                mime_type=canonical_mime,
                file_size=file_size,
                sha256=sha256_hex,
                metadata={"uploaded_mime": upload.content_type or ""},
            )
            result = database["evidence"].insert_one(doc)
            created = database["evidence"].find_one({"_id": result.inserted_id})
            if created is not None:
                uploaded_items.append(serialize_evidence(created))
        except FileValidationError as exc:
            errors.append(EvidenceUploadError(filename=display_name, detail=str(exc)))
        except PyMongoError as exc:
            if stored_filename:
                try:
                    resolve_private_file_path(investigation_id, stored_filename).unlink(
                        missing_ok=True
                    )
                except FileValidationError:
                    pass
            logger.error("Database error storing evidence: %s", exc.__class__.__name__)
            errors.append(
                EvidenceUploadError(
                    filename=display_name,
                    detail="Database error while recording uploaded evidence.",
                )
            )

    if uploaded_items:
        inv_oid = parse_object_id(investigation_id, "investigation")
        database["investigations"].update_one(
            {"_id": inv_oid},
            {"$set": {"updated_at": datetime.now(timezone.utc)}},
        )
    elif errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=errors[0].detail if len(errors) == 1 else "; ".join(e.detail for e in errors),
        )

    return EvidenceUploadResponse(uploaded=uploaded_items, errors=errors)


@router.get(
    "",
    response_model=List[EvidenceItemResponse],
    summary="List evidence items in an investigation",
)
def list_evidence(
    investigation_id: str,
    db: Optional[Database] = Depends(get_database),
) -> List[EvidenceItemResponse]:
    """Return all evidence metadata records belonging to the investigation."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)

    try:
        docs = list(
            database["evidence"]
            .find({"investigation_id": investigation_id})
            .sort("created_at", DESCENDING)
        )
        return [serialize_evidence(doc) for doc in docs]
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to fetch evidence inventory ({exc.__class__.__name__}).",
        ) from exc


@router.get(
    "/{evidence_id}",
    response_model=EvidenceItemResponse,
    summary="Get details for a single evidence item",
)
def get_evidence_detail(
    investigation_id: str,
    evidence_id: str,
    db: Optional[Database] = Depends(get_database),
) -> EvidenceItemResponse:
    """Return metadata and extraction results for one evidence item."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)
    ev_oid = parse_object_id(evidence_id, "evidence")

    doc = database["evidence"].find_one({"_id": ev_oid, "investigation_id": investigation_id})
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence item not found.",
        )
    return serialize_evidence(doc)


@router.get(
    "/{evidence_id}/content",
    summary="Securely stream original evidence file for authorized inspection",
)
def get_evidence_content(
    investigation_id: str,
    evidence_id: str,
    db: Optional[Database] = Depends(get_database),
):
    """Serve the original private evidence file through backend-controlled headers."""
    database = require_database(db)
    ensure_investigation_exists(database, investigation_id)
    ev_oid = parse_object_id(evidence_id, "evidence")

    doc = database["evidence"].find_one({"_id": ev_oid, "investigation_id": investigation_id})
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence item not found.",
        )

    try:
        file_path = resolve_private_file_path(investigation_id, doc.get("stored_filename", ""))
    except FileValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored evidence file is missing on server.",
        )

    safe_name = doc.get("original_filename", "evidence").replace('"', "_")
    return FileResponse(
        path=file_path,
        media_type=doc.get("mime_type", "application/octet-stream"),
        headers={
            "Content-Disposition": f'inline; filename="{safe_name}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.delete(
    "/{evidence_id}",
    response_model=DeleteResponse,
    summary="Delete an evidence item and its stored file",
)
def delete_evidence_item(
    investigation_id: str,
    evidence_id: str,
    db: Optional[Database] = Depends(get_database),
) -> DeleteResponse:
    """Remove an evidence item from MongoDB and delete its private stored file."""
    database = require_database(db)
    inv_oid = parse_object_id(investigation_id, "investigation")
    ensure_investigation_exists(database, investigation_id)
    ev_oid = parse_object_id(evidence_id, "evidence")

    doc = database["evidence"].find_one({"_id": ev_oid, "investigation_id": investigation_id})
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence item not found.",
        )

    stored_filename = doc.get("stored_filename", "")
    database["evidence"].delete_one({"_id": ev_oid})
    database["investigations"].update_one(
        {"_id": inv_oid},
        {"$set": {"updated_at": datetime.now(timezone.utc)}},
    )

    if stored_filename:
        try:
            file_path = resolve_private_file_path(investigation_id, stored_filename)
            file_path.unlink(missing_ok=True)
        except FileValidationError:
            pass

    return DeleteResponse(
        deleted=True,
        id=evidence_id,
        detail="Evidence item and stored file deleted.",
    )
