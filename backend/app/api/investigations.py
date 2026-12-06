"""Investigation CRUD endpoints with cascading deletion of records and private files."""

import hashlib
import logging
from pathlib import Path
import shutil
from typing import List, Optional
import uuid

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import DESCENDING
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.api.dashboard import serialize_investigation_summary
from app.core.config import get_settings
from app.core.security import CANONICAL_MIME_TYPES, resolve_private_file_path
from app.database.mongodb import get_database
from app.models.investigation import build_evidence_document, build_investigation_document
from app.schemas.dashboard import InvestigationSummary
from app.schemas.investigation import DeleteResponse, InvestigationCreate
from app.services.pipeline import process_investigation

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/investigations", tags=["investigations"])


def parse_object_id(raw_id: str, label: str = "investigation") -> ObjectId:
    """Validate and convert a string ID into a BSON ObjectId."""
    try:
        return ObjectId(raw_id)
    except InvalidId as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label} ID format.",
        ) from exc


def require_database(db: Optional[Database]) -> Database:
    """Ensure a live MongoDB database handle is available."""
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is not available.",
        )
    return db


@router.post(
    "",
    response_model=InvestigationSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new investigation",
)
def create_investigation(
    payload: InvestigationCreate,
    db: Optional[Database] = Depends(get_database),
) -> InvestigationSummary:
    """Create and persist a new investigation workspace."""
    database = require_database(db)
    doc = build_investigation_document(payload.title, payload.description)

    try:
        result = database["investigations"].insert_one(doc)
        created = database["investigations"].find_one({"_id": result.inserted_id})
        if created is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Investigation could not be retrieved after creation.",
            )
        return serialize_investigation_summary(created, database)
    except PyMongoError as exc:
        logger.error("Failed to create investigation: %s", exc.__class__.__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to create investigation ({exc.__class__.__name__}).",
        ) from exc


@router.post(
    "/demo",
    response_model=InvestigationSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Create and process the synthetic sample investigation",
)
def load_sample_demo_investigation(
    db: Optional[Database] = Depends(get_database),
) -> InvestigationSummary:
    """Copy synthetic files from sample-data/documents into private storage and run the real pipeline."""
    database = require_database(db)
    sample_dir = Path(__file__).resolve().parents[3] / "sample-data" / "documents"
    if not sample_dir.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Synthetic sample-data/documents folder not found on server.",
        )

    sample_files = sorted(
        p for p in sample_dir.iterdir()
        if p.is_file() and p.suffix.lstrip(".").lower() in CANONICAL_MIME_TYPES
    )
    if not sample_files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No sample evidence files found in sample-data/documents.",
        )

    doc = build_investigation_document(
        "Server Room B Access & Hardware Audit (Demo)",
        "Synthetic multi-format case combining badge logs, guard chats, PDF reports, and PNG snapshots.",
    )
    result = database["investigations"].insert_one(doc)
    inv_id = str(result.inserted_id)

    for src in sample_files:
        ext = src.suffix.lstrip(".").lower()
        raw = src.read_bytes()
        sha256_hex = hashlib.sha256(raw).hexdigest()
        stored_filename = f"{uuid.uuid4().hex}.{ext}"
        target_path = resolve_private_file_path(inv_id, stored_filename)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(raw)

        ev_doc = build_evidence_document(
            investigation_id=inv_id,
            original_filename=src.name,
            stored_filename=stored_filename,
            file_type=ext,
            mime_type=CANONICAL_MIME_TYPES[ext],
            file_size=len(raw),
            sha256=sha256_hex,
            metadata={"source": "sample-data"},
        )
        database["evidence"].insert_one(ev_doc)

    process_investigation(database, inv_id, force=True)
    created = database["investigations"].find_one({"_id": result.inserted_id})
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Demo investigation could not be retrieved.",
        )
    return serialize_investigation_summary(created, database)


@router.get("", response_model=List[InvestigationSummary], summary="List investigations")
def list_investigations(
    db: Optional[Database] = Depends(get_database),
) -> List[InvestigationSummary]:
    """Return all investigations ordered by most recently updated."""
    database = require_database(db)
    try:
        docs = list(database["investigations"].find({}).sort("updated_at", DESCENDING))
        return [serialize_investigation_summary(doc, database) for doc in docs]
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to fetch investigations ({exc.__class__.__name__}).",
        ) from exc


@router.get(
    "/{investigation_id}",
    response_model=InvestigationSummary,
    summary="Get investigation details",
)
def get_investigation(
    investigation_id: str,
    db: Optional[Database] = Depends(get_database),
) -> InvestigationSummary:
    """Return a single investigation by ID."""
    database = require_database(db)
    object_id = parse_object_id(investigation_id, "investigation")

    try:
        doc = database["investigations"].find_one({"_id": object_id})
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to query investigation ({exc.__class__.__name__}).",
        ) from exc

    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation not found.",
        )

    return serialize_investigation_summary(doc, database)


@router.delete(
    "/{investigation_id}",
    response_model=DeleteResponse,
    summary="Delete investigation and all associated data",
)
def delete_investigation(
    investigation_id: str,
    db: Optional[Database] = Depends(get_database),
) -> DeleteResponse:
    """Cascade-delete an investigation, its database records, and its private stored files."""
    database = require_database(db)
    object_id = parse_object_id(investigation_id, "investigation")

    try:
        existing = database["investigations"].find_one({"_id": object_id})
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigation not found.",
            )

        for collection_name in ("evidence", "events", "relationships", "contradictions"):
            database[collection_name].delete_many({"investigation_id": investigation_id})

        database["investigations"].delete_one({"_id": object_id})
    except PyMongoError as exc:
        logger.error("Failed to delete investigation %s: %s", investigation_id, exc.__class__.__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to delete investigation ({exc.__class__.__name__}).",
        ) from exc

    upload_root = get_settings().upload_path.resolve()
    inv_dir = (upload_root / investigation_id).resolve()
    if inv_dir.is_relative_to(upload_root) and inv_dir.exists():
        shutil.rmtree(inv_dir, ignore_errors=True)

    return DeleteResponse(
        deleted=True,
        id=investigation_id,
        detail="Investigation, associated records, and stored evidence files deleted.",
    )
