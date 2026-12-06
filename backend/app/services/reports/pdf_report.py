"""ReportLab PDF investigation report generator and CSV inventory exporter."""

import csv
from datetime import datetime, timezone
from io import BytesIO, StringIO
from typing import Any, Dict, List
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.timeline_graph import TimelineResponse


def _safe(text: Any) -> str:
    """Escape XML special characters for ReportLab Paragraph rendering."""
    return escape(str(text or ""))


def _format_dt(val: Any) -> str:
    if isinstance(val, datetime):
        return val.strftime("%Y-%m-%d %H:%M UTC")
    return str(val or "—")


def generate_investigation_pdf(
    *,
    investigation: Dict[str, Any],
    evidence_docs: List[Dict[str, Any]],
    timeline: TimelineResponse,
    relationship_docs: List[Dict[str, Any]],
    contradiction_docs: List[Dict[str, Any]],
) -> bytes:
    """Render a structured investigation intelligence PDF report using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"RealityTrace AI Report - {investigation.get('title', 'Investigation')}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "RTTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "RTSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "RTH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "RTBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1e293b"),
    )
    small_style = ParagraphStyle(
        "RTSmall",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#475569"),
    )

    elements: List[Any] = []
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Header
    elements.append(Paragraph("RealityTrace AI — Investigation Intelligence Report", title_style))
    elements.append(
        Paragraph(
            f"Case: <b>{_safe(investigation.get('title'))}</b> &nbsp;|&nbsp; "
            f"ID: {_safe(investigation.get('_id'))} &nbsp;|&nbsp; "
            f"Generated: {generated_at}",
            subtitle_style,
        )
    )
    elements.append(
        Paragraph(
            "<i>Notice: RealityTrace AI is an investigation-support platform, not an automated judge. "
            "Extracted facts, inferred relationships, and potential contradictions require human verification.</i>",
            small_style,
        )
    )
    elements.append(Spacer(1, 8))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1")))

    # 1. Summary & Missing Info
    elements.append(Paragraph("1. Investigation Summary", h2_style))
    desc = investigation.get("description") or "No description provided."
    elements.append(Paragraph(_safe(desc), body_style))
    elements.append(Spacer(1, 6))

    summary_rows = [
        ["Status", _safe(investigation.get("status", "draft")).upper(), "Evidence Files", str(len(evidence_docs))],
        ["Chronological Events", str(timeline.ordered_count), "Undated Events", str(timeline.unknown_count)],
        ["Correlations", str(len(relationship_docs)), "Potential Contradictions", str(len(contradiction_docs))],
        ["Created", _format_dt(investigation.get("created_at")), "Updated", _format_dt(investigation.get("updated_at"))],
    ]
    summary_table = Table(summary_rows, colWidths=[1.35 * inch, 2.0 * inch, 1.55 * inch, 2.0 * inch])
    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )
    elements.append(summary_table)

    # 2. Evidence Inventory
    elements.append(Paragraph("2. Uploaded Evidence Inventory", h2_style))
    if not evidence_docs:
        elements.append(Paragraph("No evidence documents uploaded.", body_style))
    else:
        ev_rows = [["Filename", "Type", "Size (B)", "Method", "Status", "SHA-256 (prefix)"]]
        for ev in evidence_docs:
            ev_rows.append([
                Paragraph(_safe(ev.get("original_filename")), small_style),
                _safe(ev.get("file_type", "")).upper(),
                str(ev.get("file_size", 0)),
                _safe(ev.get("extraction_method") or "pending"),
                _safe(ev.get("extraction_status") or "pending"),
                _safe(str(ev.get("sha256", ""))[:12]),
            ])
        ev_table = Table(
            ev_rows,
            colWidths=[2.1 * inch, 0.55 * inch, 0.75 * inch, 1.3 * inch, 0.9 * inch, 1.3 * inch],
            repeatRows=1,
        )
        ev_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ])
        )
        elements.append(ev_table)

    # 3. Reconstructed Timeline
    elements.append(Paragraph("3. Reconstructed Chronological Timeline", h2_style))
    if not timeline.ordered_events:
        elements.append(Paragraph("No chronologically dated events available.", body_style))
    else:
        tl_rows = [["Timestamp", "Precision", "Event & Sources", "Conf."]]
        for item in timeline.ordered_events:
            src = ", ".join(item.source_filenames) or "Unknown source"
            conflict_tag = " [CONFLICT FLAGGED]" if item.has_conflict else ""
            details = f"<b>{_safe(item.description)}</b><br/><i>Source: {_safe(src)}{_safe(conflict_tag)}</i>"
            if item.uncertainty_notes:
                details += f"<br/><font color='#b45309'>Uncertainty: {_safe('; '.join(item.uncertainty_notes))}</font>"
            tl_rows.append([
                Paragraph(_safe(item.normalized_timestamp or "—"), small_style),
                _safe(item.timestamp_precision),
                Paragraph(details, small_style),
                f"{int(round(item.confidence * 100))}%",
            ])
        tl_table = Table(
            tl_rows,
            colWidths=[1.35 * inch, 0.85 * inch, 4.1 * inch, 0.6 * inch],
            repeatRows=1,
        )
        tl_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ])
        )
        elements.append(tl_table)

    # 4. Unknown-Timestamp Events
    elements.append(Paragraph("4. Unknown-Timestamp Events (Undated Statements)", h2_style))
    if not timeline.unknown_time_events:
        elements.append(Paragraph("All extracted events contained usable calendar date references.", body_style))
    else:
        for idx, item in enumerate(timeline.unknown_time_events, start=1):
            src = ", ".join(item.source_filenames) or "Unknown source"
            notes = "; ".join(item.uncertainty_notes) if item.uncertainty_notes else "No calendar date present."
            elements.append(
                Paragraph(
                    f"{idx}. <b>{_safe(item.description)}</b> "
                    f"(Source: {_safe(src)} · Note: {_safe(notes)})",
                    body_style,
                )
            )
            elements.append(Spacer(1, 3))

    # 5. Potential Contradictions
    elements.append(Paragraph("5. Potential Contradictions (For Human Review)", h2_style))
    if not contradiction_docs:
        elements.append(Paragraph("No potential contradictions flagged across analyzed events.", body_style))
    else:
        for idx, con in enumerate(contradiction_docs, start=1):
            vals = " | ".join(con.get("conflicting_values") or [])
            srcs = ", ".join(con.get("supporting_filenames") or [])
            elements.append(
                Paragraph(
                    f"{idx}. <b>[{_safe(con.get('contradiction_type', '').upper())}]</b> "
                    f"Priority: {_safe(con.get('review_priority', 'medium')).upper()} | "
                    f"Status: {_safe(con.get('status', 'unreviewed')).upper()}<br/>"
                    f"{_safe(con.get('description'))} — {_safe(con.get('reason'))}<br/>"
                    f"<i>Conflicting values:</i> {_safe(vals)}<br/>"
                    f"<i>Supporting evidence:</i> {_safe(srcs)}",
                    body_style,
                )
            )
            elements.append(Spacer(1, 5))

    # 6. Evidence & Event Relationships
    elements.append(Paragraph("6. Correlated Relationships", h2_style))
    if not relationship_docs:
        elements.append(Paragraph("No cross-source relationships recorded.", body_style))
    else:
        for idx, rel in enumerate(relationship_docs[:25], start=1):
            conf_pct = int(round(float(rel.get("confidence", 0.5)) * 100))
            elements.append(
                Paragraph(
                    f"{idx}. <b>{_safe(str(rel.get('relationship_type', '')).replace('_', ' ').title())}</b> "
                    f"({conf_pct}%): {_safe(rel.get('explanation'))}",
                    body_style,
                )
            )
            elements.append(Spacer(1, 2))

    # 7. Missing Information, Uncertainty & Limitations
    elements.append(Paragraph("7. Missing Information, Uncertainty &amp; Limitations", h2_style))
    failed_files = [e.get("original_filename") for e in evidence_docs if e.get("extraction_status") == "failed"]
    missing_points: List[str] = [
        f"Undated statements without calendar dates: {timeline.unknown_count} (dates were intentionally not invented).",
        f"Unreviewed potential contradictions remaining: {sum(1 for c in contradiction_docs if c.get('status') == 'unreviewed')}.",
        f"Files with failed extraction/OCR: {len(failed_files)} ({', '.join(str(f) for f in failed_files) if failed_files else 'None'}).",
        "Automated OCR, entity extraction, and timestamp normalization may contain errors and must be verified against original source files.",
    ]
    for point in missing_points:
        elements.append(Paragraph(f"• {_safe(point)}", body_style))

    doc.build(elements)
    return buffer.getvalue()


def generate_evidence_inventory_csv(evidence_docs: List[Dict[str, Any]]) -> str:
    """Export investigation evidence inventory as CSV (FR-12)."""
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id",
            "original_filename",
            "file_type",
            "mime_type",
            "file_size_bytes",
            "sha256",
            "extraction_status",
            "extraction_method",
            "created_at",
        ]
    )
    for ev in evidence_docs:
        writer.writerow(
            [
                str(ev.get("_id", "")),
                ev.get("original_filename", ""),
                ev.get("file_type", ""),
                ev.get("mime_type", ""),
                ev.get("file_size", 0),
                ev.get("sha256", ""),
                ev.get("extraction_status", ""),
                ev.get("extraction_method", "") or "",
                _format_dt(ev.get("created_at")),
            ]
        )
    return output.getvalue()
