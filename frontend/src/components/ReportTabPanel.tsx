import { Download, FileSpreadsheet, FileText, Info } from 'lucide-react'
import { getInventoryCsvUrl, getReportPdfUrl } from '../services/api'
import type {
  ContradictionItem,
  EvidenceItem,
  InvestigationSummary,
  RelationshipItem,
  TimelineResponse,
} from '../types/investigation'

interface ReportTabPanelProps {
  investigation: InvestigationSummary
  evidence: EvidenceItem[]
  timeline: TimelineResponse | null
  contradictions: ContradictionItem[]
  relationships: RelationshipItem[]
}

export function ReportTabPanel({
  investigation,
  evidence,
  timeline,
  contradictions,
  relationships,
}: ReportTabPanelProps) {
  const pdfUrl = getReportPdfUrl(investigation.id)
  const csvUrl = getInventoryCsvUrl(investigation.id)

  const failedCount = evidence.filter((e) => e.extraction_status === 'failed').length
  const unreviewedCount = contradictions.filter((c) => c.status === 'unreviewed').length

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
        <div className="space-y-1">
          <h2 className="text-base font-bold text-slate-900">
            Investigation Intelligence Report
          </h2>
          <p className="text-xs text-slate-500">
            Generates a structured ReportLab PDF containing metadata, evidence inventory,
            reconstructed timeline, potential contradictions, correlations, and uncertainty notes.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 shrink-0">
          <a
            href={csvUrl}
            download
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-medium bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 transition-colors"
          >
            <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-600" />
            Export Inventory (CSV)
          </a>
          <a
            href={pdfUrl}
            download
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white shadow-sm transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            Download PDF Report
          </a>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-blue-600" />
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-600">
              Report Preview Summary
            </span>
          </div>
          <span className="text-[11px] font-mono text-slate-400">{investigation.id}</span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3.5">
            <p className="text-slate-500">Evidence Files</p>
            <p className="font-display text-lg font-bold text-slate-900 mt-1">{evidence.length}</p>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3.5">
            <p className="text-slate-500">Timeline Events</p>
            <p className="font-display text-lg font-bold text-slate-900 mt-1">
              {timeline?.ordered_count ?? 0}
            </p>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3.5">
            <p className="text-slate-500">Correlations</p>
            <p className="font-display text-lg font-bold text-slate-900 mt-1">
              {relationships.length}
            </p>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3.5">
            <p className="text-slate-500">Review Flags</p>
            <p className="font-display text-lg font-bold text-slate-900 mt-1">
              {contradictions.length}
            </p>
          </div>
        </div>

        <div className="space-y-2 text-xs text-slate-600">
          <p className="font-semibold text-slate-900">
            Included Uncertainty &amp; Missing Information Notes
          </p>
          <ul className="list-disc list-inside space-y-1 text-slate-600">
            <li>
              Undated statements without calendar dates: {timeline?.unknown_count ?? 0} (kept separate, dates not invented).
            </li>
            <li>Unreviewed potential contradictions remaining: {unreviewedCount}.</li>
            <li>Evidence items with failed extraction/OCR: {failedCount}.</li>
          </ul>
        </div>

        <div className="rounded-lg bg-amber-50 border border-amber-200 px-4 py-3 text-xs text-amber-900 flex items-start gap-2.5">
          <Info className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
          <span>
            Disclaimer included in PDF: RealityTrace AI is an investigation-support system, not an automated judge. Human review of all source evidence is required.
          </span>
        </div>
      </div>
    </div>
  )
}
