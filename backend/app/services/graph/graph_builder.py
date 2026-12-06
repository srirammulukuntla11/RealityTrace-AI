"""Evidence relationship graph construction using NetworkX for React Flow rendering."""

import hashlib
from typing import Any, Dict, List

import networkx as nx

from app.schemas.timeline_graph import GraphEdge, GraphNode, GraphResponse

COLUMN_X = {
    "evidence": 80.0,
    "event": 430.0,
    "entity": 820.0,
    "location": 1160.0,
}


def _stable_entity_node_id(prefix: str, label: str) -> str:
    digest = hashlib.sha1(label.strip().lower().encode("utf-8")).hexdigest()[:10]
    return f"{prefix}:{digest}"


def build_investigation_graph(
    *,
    investigation_id: str,
    evidence_docs: List[Dict[str, Any]],
    event_docs: List[Dict[str, Any]],
    relationship_docs: List[Dict[str, Any]],
    contradiction_docs: List[Dict[str, Any]],
) -> GraphResponse:
    """Build a NetworkX graph of evidence, events, entities, and locations."""
    graph = nx.MultiDiGraph()

    # 1. Add Evidence nodes
    for ev_doc in evidence_docs:
        node_id = f"evidence:{ev_doc['_id']}"
        graph.add_node(
            node_id,
            node_type="evidence",
            label=ev_doc.get("original_filename", "Evidence"),
            data={
                "record_id": str(ev_doc["_id"]),
                "file_type": ev_doc.get("file_type"),
                "extraction_status": ev_doc.get("extraction_status"),
                "extraction_method": ev_doc.get("extraction_method"),
                "file_size": ev_doc.get("file_size"),
            },
        )

    # 2. Add Event nodes + Entity/Location nodes & provenance edges
    for event_doc in event_docs:
        event_id = str(event_doc["_id"])
        event_node_id = f"event:{event_id}"
        desc = str(event_doc.get("description", ""))
        short_label = desc[:56] + ("..." if len(desc) > 56 else "")
        graph.add_node(
            event_node_id,
            node_type="event",
            label=short_label or "Extracted Event",
            data={
                "record_id": event_id,
                "description": desc,
                "normalized_timestamp": event_doc.get("normalized_timestamp"),
                "original_timestamp": event_doc.get("original_timestamp"),
                "timestamp_precision": event_doc.get("timestamp_precision"),
                "confidence": event_doc.get("confidence"),
                "source_filenames": event_doc.get("source_filenames") or [],
                "uncertainty_notes": event_doc.get("uncertainty_notes") or [],
            },
        )

        for src_id in event_doc.get("source_evidence_ids") or []:
            src_node = f"evidence:{src_id}"
            if src_node in graph:
                graph.add_edge(
                    event_node_id,
                    src_node,
                    edge_type="extracted_from",
                    label="extracted from",
                    explanation="Event extracted directly from source evidence document.",
                    confidence=float(event_doc.get("confidence", 0.5)),
                )

        entities = event_doc.get("entities") or {}
        for category in ("people", "organizations", "identifiers"):
            for raw_label in entities.get(category) or []:
                ent_node_id = _stable_entity_node_id("entity", raw_label)
                if ent_node_id not in graph:
                    graph.add_node(
                        ent_node_id,
                        node_type="entity",
                        label=raw_label,
                        data={"entity_category": category, "name": raw_label},
                    )
                graph.add_edge(
                    event_node_id,
                    ent_node_id,
                    edge_type="mentions_entity",
                    label=category.rstrip("s"),
                    explanation=f"Entity '{raw_label}' identified in event.",
                )

        for loc_label in event_doc.get("locations") or []:
            loc_node_id = _stable_entity_node_id("location", loc_label)
            if loc_node_id not in graph:
                graph.add_node(
                    loc_node_id,
                    node_type="location",
                    label=loc_label,
                    data={"location": loc_label},
                )
            graph.add_edge(
                event_node_id,
                loc_node_id,
                edge_type="located_at",
                label="location",
                explanation=f"Location '{loc_label}' referenced in event.",
            )

    # 3. Add Correlated relationship edges
    for rel in relationship_docs:
        src_node = f"{rel.get('source_type', 'event')}:{rel.get('source_id')}"
        tgt_node = f"{rel.get('target_type', 'event')}:{rel.get('target_id')}"
        if src_node in graph and tgt_node in graph:
            graph.add_edge(
                src_node,
                tgt_node,
                edge_type="correlation",
                label=str(rel.get("relationship_type", "related")).replace("_", " "),
                explanation=rel.get("explanation", ""),
                confidence=float(rel.get("confidence", 0.5)),
            )

    # 4. Add Contradiction edges between conflicting events
    for con in contradiction_docs:
        ev_ids = list(con.get("event_ids") or [])
        if len(ev_ids) >= 2:
            n1 = f"event:{ev_ids[0]}"
            n2 = f"event:{ev_ids[1]}"
            if n1 in graph and n2 in graph:
                graph.add_edge(
                    n1,
                    n2,
                    edge_type="contradiction",
                    label=str(con.get("contradiction_type", "conflict")).replace("_", " "),
                    explanation=con.get("reason", ""),
                    confidence=float(con.get("confidence", 0.5)),
                )

    # 5. Assign clean deterministic column coordinates so nodes never overlap in React Flow
    buckets: Dict[str, List[str]] = {"evidence": [], "event": [], "entity": [], "location": []}
    for node_id, attrs in graph.nodes(data=True):
        ntype = attrs.get("node_type", "entity")
        buckets.setdefault(ntype, []).append(node_id)

    positions: Dict[str, Dict[str, float]] = {}
    for ntype, node_ids in buckets.items():
        base_x = COLUMN_X.get(ntype, 820.0)
        spacing_y = 120.0 if ntype == "event" else 105.0
        for idx, nid in enumerate(node_ids):
            positions[nid] = {
                "x": base_x + (30.0 if idx % 2 == 1 and ntype in {"entity", "location"} else 0.0),
                "y": 60.0 + idx * spacing_y,
            }

    nodes_out = [
        GraphNode(
            id=node_id,
            node_type=attrs.get("node_type", "entity"),
            label=attrs.get("label", node_id),
            position=positions.get(node_id, {"x": 0.0, "y": 0.0}),
            data=attrs.get("data", {}),
        )
        for node_id, attrs in graph.nodes(data=True)
    ]

    edges_out: List[GraphEdge] = []
    seen_edges: set[tuple[str, str, str]] = set()
    for idx, (u, v, attrs) in enumerate(graph.edges(data=True)):
        sig = (u, v, attrs.get("edge_type", "edge"))
        if sig in seen_edges:
            continue
        seen_edges.add(sig)
        edges_out.append(
            GraphEdge(
                id=f"edge-{idx}-{u}-{v}",
                source=u,
                target=v,
                edge_type=attrs.get("edge_type", "related"),
                label=attrs.get("label", ""),
                explanation=attrs.get("explanation", ""),
                confidence=attrs.get("confidence"),
            )
        )

    return GraphResponse(
        investigation_id=investigation_id,
        node_count=len(nodes_out),
        edge_count=len(edges_out),
        nodes=nodes_out,
        edges=edges_out,
    )
