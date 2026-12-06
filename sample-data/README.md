# Synthetic Demonstration Dataset

This directory contains a realistic synthetic investigation scenario (**Server Room B Access & Hardware Audit**) designed to exercise every stage of the RealityTrace AI pipeline without external APIs or real personal data.

## Included Files (`sample-data/documents/`)

1. `badge_access_log.txt` — Exact ISO timestamps (`2026-12-04 21:05:00`, `21:15:00`, `21:28:00`), Officer Maya Rao, Badge #4412, Main Gate, Server Room B, Cabinet 4 (`locked`).
2. `guard_chat_log.txt` — Written approximate date/time (`4 December 2026, around 9:17 PM`), conflicting location (`Main Gate` vs `Server Room B`), conflicting count (`5 laptops` vs `2 laptops`), conflicting cabinet state (`unlocked` vs `locked`), and an **undated statement** (`unlabeled USB drive`).
3. `security_incident_report.pdf` — PDF report with ISO and written date-only formats (`December 4, 2026`), shared entities (`Officer Maya Rao`, `Arjun Patel`, `Apex Security`, `Badge #4412`), and `2 laptops`.
4. `it_audit_summary.pdf` — Follow-up audit on `2026-12-05` linking `Terminal B`, `Server Room B`, and `Warehouse 3`.
5. `visitor_pass_photo.png` — Synthetic gate pass image for OCR extraction.
6. `cctv_terminal_still.png` — Synthetic console snapshot image for OCR extraction.

## Expected Intelligence Outputs

- **Evidence Inventory:** 6 uploaded files across TXT, PDF, and PNG.
- **Timestamps:** Mix of `exact`, `approximate`, `date_only`, and `unknown` (the undated USB drive note remains in the Unknown-Timestamp section).
- **Correlations:** Shared entities (`Maya Rao`, `Arjun Patel`, `Badge #4412`), shared locations (`Server Room B`, `Main Gate`), and TF-IDF content links.
- **Potential Contradictions:**
  - Location discrepancy involving `Officer Maya Rao` (`Server Room B` at `21:15` vs `Main Gate` around `21:17`).
  - Numeric discrepancy (`2 laptops` vs `5 laptops`).
  - State/description discrepancy (`Server Cabinet 4 locked` vs `unlocked`).
- **Visualizations & Export:** Interactive timeline, NetworkX/React Flow graph, and ReportLab PDF report.
