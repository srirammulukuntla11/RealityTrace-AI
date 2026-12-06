"""Evidence and event correlation engine using RapidFuzz, TF-IDF cosine similarity, and temporal proximity."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class RelationshipDraft:
    """In-memory relationship record with explicit human-readable explanation."""

    source_type: str
    source_id: str
    target_type: str
    target_id: str
    relationship_type: str
    explanation: str
    confidence: float
    signals: List[str] = field(default_factory=list)


def _fuzzy_overlap(left: List[str], right: List[str], threshold: int = 86) -> List[str]:
    """Return matching entity/location labels between two lists using RapidFuzz."""
    matches: List[str] = []
    seen: set[str] = set()
    for a in left:
        a_clean = a.strip()
        if not a_clean:
            continue
        for b in right:
            b_clean = b.strip()
            if not b_clean:
                continue
            if a_clean.lower() == b_clean.lower() or fuzz.token_set_ratio(a_clean, b_clean) >= threshold:
                label = a_clean if len(a_clean) >= len(b_clean) else b_clean
                key = label.lower()
                if key not in seen:
                    seen.add(key)
                    matches.append(label)
    return matches


def _parse_iso(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


def _compute_tfidf_matrix(texts: List[str]):
    """Compute pairwise cosine similarity matrix cleanly even for small corpora."""
    if len(texts) < 2 or all(not t.strip() for t in texts):
        return None
    try:
        vectorizer = TfidfVectorizer(stop_words="english", min_df=1)
        tfidf = vectorizer.fit_transform(texts)
        return cosine_similarity(tfidf)
    except ValueError:
        return None


def _collect_event_entities(ev_doc: Dict[str, Any]) -> List[str]:
    ent = ev_doc.get("entities") or {}
    combined: List[str] = []
    for key in ("people", "organizations", "identifiers"):
        combined.extend(ent.get(key) or [])
    return combined


def correlate_investigation_records(
    *,
    evidence_docs: List[Dict[str, Any]],
    event_docs: List[Dict[str, Any]],
) -> List[RelationshipDraft]:
    """
    Correlate events across evidence sources and correlate evidence documents directly.

    Generates relationships only when supported by concrete signals and always includes
    an explainable rationale.
    """
    drafts: List[RelationshipDraft] = []

    # 1. Event-to-Event correlations across different statements / evidence
    if len(event_docs) >= 2:
        event_texts = [str(e.get("description", "")) for e in event_docs]
        sim_matrix = _compute_tfidf_matrix(event_texts)

        for i in range(len(event_docs)):
            for j in range(i + 1, len(event_docs)):
                e1 = event_docs[i]
                e2 = event_docs[j]
                id1 = str(e1["_id"])
                id2 = str(e2["_id"])

                src1 = set(e1.get("source_evidence_ids") or [])
                src2 = set(e2.get("source_evidence_ids") or [])
                same_source = bool(src1 & src2)

                shared_entities = _fuzzy_overlap(
                    _collect_event_entities(e1),
                    _collect_event_entities(e2),
                )
                shared_locations = _fuzzy_overlap(
                    list(e1.get("locations") or []),
                    list(e2.get("locations") or []),
                )

                t1 = _parse_iso(e1.get("normalized_timestamp"))
                t2 = _parse_iso(e2.get("normalized_timestamp"))
                delta_minutes: Optional[float] = None
                if t1 is not None and t2 is not None:
                    delta_minutes = abs((t1 - t2).total_seconds()) / 60.0

                text_sim = float(sim_matrix[i][j]) if sim_matrix is not None else 0.0

                signals: List[str] = []
                reasons: List[str] = []
                score = 0.0

                if shared_entities:
                    signals.append("shared_entity")
                    reasons.append(f"Shared entities: {', '.join(shared_entities[:4])}")
                    score += min(0.45, 0.25 + 0.1 * len(shared_entities))

                if shared_locations:
                    signals.append("matching_location")
                    reasons.append(f"Matching location: {', '.join(shared_locations[:3])}")
                    score += 0.25

                if text_sim >= 0.22:
                    signals.append("text_similarity")
                    reasons.append(f"Similar event description (TF-IDF cosine {text_sim:.2f})")
                    score += min(0.30, text_sim * 0.6)

                if delta_minutes is not None and delta_minutes <= 120:
                    signals.append("temporal_proximity")
                    if delta_minutes < 1:
                        reasons.append("Occurred at virtually the same timestamp")
                    else:
                        reasons.append(f"Occurred within {int(round(delta_minutes))} minutes")
                    score += 0.22 if delta_minutes <= 30 else 0.14

                # Avoid linking two unrelated events in the same doc merely for temporal proximity
                if same_source and not shared_entities and not shared_locations and text_sim < 0.28:
                    continue

                # Cross-source correlation or strong multi-signal link required
                if not signals or score < 0.35:
                    continue

                if "shared_entity" in signals and "matching_location" in signals:
                    rel_type = "corroborating_context"
                elif "shared_entity" in signals:
                    rel_type = "shared_entity"
                elif "matching_location" in signals:
                    rel_type = "shared_location"
                elif "text_similarity" in signals:
                    rel_type = "similar_event"
                else:
                    rel_type = "temporal_proximity"

                drafts.append(
                    RelationshipDraft(
                        source_type="event",
                        source_id=id1,
                        target_type="event",
                        target_id=id2,
                        relationship_type=rel_type,
                        explanation="; ".join(reasons) + ".",
                        confidence=round(min(0.96, score), 2),
                        signals=signals,
                    )
                )

    # 2. Evidence-to-Evidence correlations across completed documents
    completed_docs = [
        d for d in evidence_docs
        if d.get("extraction_status") == "completed" and (d.get("extracted_text") or "").strip()
    ]
    if len(completed_docs) >= 2:
        doc_texts = [str(d.get("extracted_text", "")) for d in completed_docs]
        doc_sim_matrix = _compute_tfidf_matrix(doc_texts)

        for i in range(len(completed_docs)):
            for j in range(i + 1, len(completed_docs)):
                d1 = completed_docs[i]
                d2 = completed_docs[j]
                id1 = str(d1["_id"])
                id2 = str(d2["_id"])

                meta1 = (d1.get("metadata") or {}).get("extracted_entities") or {}
                meta2 = (d2.get("metadata") or {}).get("extracted_entities") or {}

                ents1 = (
                    list(meta1.get("people") or [])
                    + list(meta1.get("organizations") or [])
                    + list(meta1.get("identifiers") or [])
                )
                ents2 = (
                    list(meta2.get("people") or [])
                    + list(meta2.get("organizations") or [])
                    + list(meta2.get("identifiers") or [])
                )
                shared_ents = _fuzzy_overlap(ents1, ents2)
                shared_locs = _fuzzy_overlap(
                    list(meta1.get("locations") or []),
                    list(meta2.get("locations") or []),
                )
                doc_sim = float(doc_sim_matrix[i][j]) if doc_sim_matrix is not None else 0.0

                signals = []
                reasons = []
                score = 0.0

                if shared_ents:
                    signals.append("shared_entity")
                    reasons.append(f"Shared entities: {', '.join(shared_ents[:5])}")
                    score += min(0.50, 0.25 + 0.1 * len(shared_ents))

                if shared_locs:
                    signals.append("matching_location")
                    reasons.append(f"Shared locations: {', '.join(shared_locs[:3])}")
                    score += 0.25

                if doc_sim >= 0.18:
                    signals.append("content_similarity")
                    reasons.append(f"Document content similarity (TF-IDF {doc_sim:.2f})")
                    score += min(0.35, doc_sim * 0.7)

                if not signals or score < 0.30:
                    continue

                drafts.append(
                    RelationshipDraft(
                        source_type="evidence",
                        source_id=id1,
                        target_type="evidence",
                        target_id=id2,
                        relationship_type="related_evidence",
                        explanation="; ".join(reasons) + ".",
                        confidence=round(min(0.95, score), 2),
                        signals=signals,
                    )
                )

    return drafts
