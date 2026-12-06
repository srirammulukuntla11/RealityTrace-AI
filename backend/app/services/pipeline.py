"""Investigation processing pipeline orchestrator (Stage 4 extraction; extended in Stages 5-7)."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List

from bson import ObjectId
from pymongo.database import Database

from app.core.security import FileValidationError, resolve_private_file_path
from app.models.contradiction import build_contradiction_document
from app.models.event import build_event_document
from app.models.relationship import build_relationship_document
from app.schemas.processing import EvidenceProcessOutcome, ProcessResponse
from app.services.contradictions.contradiction_detector import detect_contradictions
from app.services.correlation.correlation_engine import correlate_investigation_records
from app.services.events.event_extractor import extract_events_from_evidence
from app.services.extraction.document_extractor import ExtractionError, extract_evidence_file
from app.services.nlp.entity_extractor import extract_entities
from app.services.timestamps.timestamp_parser import extract_timestamps_from_text

logger = logging.getLogger(__name__)


def process_investigation(
    database: Database,
    investigation_id: str,
    *,
    force: bool = False,
) -> ProcessResponse:
    """
    Run sequential extraction across all evidence items in an investigation.

    Continues processing remaining files even if individual files fail.
    Never logs extracted document contents.
    """
    inv_oid = ObjectId(investigation_id)
    now = datetime.now(timezone.utc)
    database["investigations"].update_one(
        {"_id": inv_oid},
        {"$set": {"status": "processing", "updated_at": now}},
    )

    evidence_docs = list(database["evidence"].find({"investigation_id": investigation_id}))
    if not evidence_docs:
        database["investigations"].update_one(
            {"_id": inv_oid},
            {"$set": {"status": "draft", "updated_at": datetime.now(timezone.utc)}},
        )
        return ProcessResponse(
            investigation_id=investigation_id,
            status="draft",
            total_evidence=0,
            processed_count=0,
            skipped_count=0,
            failed_count=0,
            results=[],
            message="No evidence files uploaded yet.",
        )

    processed_count = 0
    skipped_count = 0
    failed_count = 0
    outcomes: List[EvidenceProcessOutcome] = []

    for ev_doc in evidence_docs:
        ev_id = str(ev_doc["_id"])
        filename = ev_doc.get("original_filename", "evidence")
        current_status = ev_doc.get("extraction_status", "pending")

        if not force and current_status == "completed" and ev_doc.get("extracted_text") is not None:
            skipped_count += 1
            outcomes.append(
                EvidenceProcessOutcome(
                    evidence_id=ev_id,
                    filename=filename,
                    status="completed",
                    extraction_method=ev_doc.get("extraction_method"),
                    char_count=len(ev_doc.get("extracted_text") or ""),
                )
            )
            continue

        database["evidence"].update_one(
            {"_id": ev_doc["_id"]},
            {"$set": {"extraction_status": "processing", "extraction_error": None}},
        )

        try:
            file_path = resolve_private_file_path(
                investigation_id, ev_doc.get("stored_filename", "")
            )
            result = extract_evidence_file(file_path, ev_doc.get("file_type", ""))
            merged_meta: Dict[str, Any] = dict(ev_doc.get("metadata") or {})
            merged_meta.update(result.metadata)
            doc_entities = extract_entities(result.extracted_text)
            doc_timestamps = extract_timestamps_from_text(result.extracted_text)
            merged_meta["extracted_entities"] = doc_entities.to_dict()
            merged_meta["extracted_timestamps"] = [
                {
                    "original_timestamp": ts.original_timestamp,
                    "normalized_timestamp": ts.normalized_timestamp,
                    "precision": ts.precision,
                    "timezone": ts.timezone,
                    "uncertainty_notes": ts.uncertainty_notes,
                }
                for ts in doc_timestamps
            ]

            database["evidence"].update_one(
                {"_id": ev_doc["_id"]},
                {
                    "$set": {
                        "extracted_text": result.extracted_text,
                        "extraction_method": result.extraction_method,
                        "extraction_status": "completed",
                        "extraction_error": None,
                        "metadata": merged_meta,
                    }
                },
            )
            processed_count += 1
            outcomes.append(
                EvidenceProcessOutcome(
                    evidence_id=ev_id,
                    filename=filename,
                    status="completed",
                    extraction_method=result.extraction_method,
                    char_count=len(result.extracted_text),
                )
            )
        except (ExtractionError, FileValidationError) as exc:
            logger.warning("Extraction failed for evidence %s: %s", ev_id, str(exc))
            database["evidence"].update_one(
                {"_id": ev_doc["_id"]},
                {
                    "$set": {
                        "extraction_status": "failed",
                        "extraction_error": str(exc),
                    }
                },
            )
            failed_count += 1
            outcomes.append(
                EvidenceProcessOutcome(
                    evidence_id=ev_id,
                    filename=filename,
                    status="failed",
                    error=str(exc),
                )
            )
        except Exception as exc:
            logger.error("Unexpected extraction error for evidence %s: %s", ev_id, exc.__class__.__name__)
            err_msg = f"Unexpected extraction failure ({exc.__class__.__name__})."
            database["evidence"].update_one(
                {"_id": ev_doc["_id"]},
                {
                    "$set": {
                        "extraction_status": "failed",
                        "extraction_error": err_msg,
                    }
                },
            )
            failed_count += 1
            outcomes.append(
                EvidenceProcessOutcome(
                    evidence_id=ev_id,
                    filename=filename,
                    status="failed",
                    error=err_msg,
                )
            )

    # Stage 5: Regenerate auto-extracted events across all completed evidence items
    database["events"].delete_many(
        {"investigation_id": investigation_id, "manually_edited": {"$ne": True}}
    )
    completed_evidence = list(
        database["evidence"].find(
            {"investigation_id": investigation_id, "extraction_status": "completed"}
        )
    )
    events_generated = 0
    for ev_doc in completed_evidence:
        text = ev_doc.get("extracted_text") or ""
        if not text.strip():
            continue
        drafts = extract_events_from_evidence(
            evidence_id=str(ev_doc["_id"]),
            filename=ev_doc.get("original_filename", "evidence"),
            extracted_text=text,
            source_extraction_method=ev_doc.get("extraction_method") or "text_reader",
        )
        for draft in drafts:
            database["events"].insert_one(build_event_document(investigation_id, draft))
            events_generated += 1

    total_events = database["events"].count_documents({"investigation_id": investigation_id})

    # Stage 6: Regenerate evidence & event correlations
    database["relationships"].delete_many({"investigation_id": investigation_id})
    all_event_docs = list(database["events"].find({"investigation_id": investigation_id}))
    rel_drafts = correlate_investigation_records(
        evidence_docs=completed_evidence,
        event_docs=all_event_docs,
    )
    for rel_draft in rel_drafts:
        database["relationships"].insert_one(
            build_relationship_document(investigation_id, rel_draft)
        )
    total_relationships = database["relationships"].count_documents(
        {"investigation_id": investigation_id}
    )

    # Stage 7: Detect potential contradictions for human review
    database["contradictions"].delete_many({"investigation_id": investigation_id})
    contradiction_drafts = detect_contradictions(all_event_docs)
    for con_draft in contradiction_drafts:
        database["contradictions"].insert_one(
            build_contradiction_document(investigation_id, con_draft)
        )
    total_contradictions = database["contradictions"].count_documents(
        {"investigation_id": investigation_id}
    )

    final_status = "failed" if (processed_count + skipped_count == 0 and failed_count > 0) else "completed"
    database["investigations"].update_one(
        {"_id": inv_oid},
        {"$set": {"status": final_status, "updated_at": datetime.now(timezone.utc)}},
    )

    return ProcessResponse(
        investigation_id=investigation_id,
        status=final_status,
        total_evidence=len(evidence_docs),
        processed_count=processed_count,
        skipped_count=skipped_count,
        failed_count=failed_count,
        events_generated=total_events,
        relationships_generated=total_relationships,
        contradictions_detected=total_contradictions,
        results=outcomes,
        message=(
            f"Analysis finished: {processed_count} extracted, "
            f"{skipped_count} cached, {failed_count} failed, "
            f"{total_events} events, {total_relationships} relationships, "
            f"{total_contradictions} review flags."
        ),
    )
