import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, CheckCircle2, FileText, Info, Search, XCircle } from 'lucide-react'
import { EmptyState, StatusBadge } from './StateViews'
import { useToast } from './ToastProvider'
import { reviewContradiction } from '../services/api'
import type { ContradictionItem } from '../types/investigation'

interface ContradictionsTabPanelProps {
  investigationId: string
  contradictions: ContradictionItem[]
  onUpdated: () => Promise<void>
}

export function ContradictionsTabPanel({
  investigationId,
  contradictions,
  onUpdated,
}: ContradictionsTabPanelProps) {
  const { notify } = useToast()
  const [updatingId, setUpdatingId] = useState<string | null>(null)
  const [statusFilter, setStatusFilter] = useState<'all' | 'unreviewed' | 'confirmed' | 'dismissed'>('all')
  const [query, setQuery] = useState('')
  const [notes, setNotes] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return contradictions.filter((item) => {
      if (statusFilter !== 'all' && item.status !== statusFilter) return false
      if (!q) return true
      return (
        item.description.toLowerCase().includes(q) ||
        item.reason.toLowerCase().includes(q) ||
        item.conflicting_values.some((v) => v.toLowerCase().includes(q)) ||
        item.supporting_filenames.some((f) => f.toLowerCase().includes(q))
      )
    })
  }, [contradictions, statusFilter, query])

  if (contradictions.length === 0) {
    return (
      <EmptyState
        title="No potential contradictions flagged"
        description="No conflicting dates, locations, numeric values, or opposing descriptions were detected across the currently processed evidence."
        icon={<AlertTriangle className="w-5 h-5" />}
      />
    )
  }

  const submitReview = async (
    item: ContradictionItem,
    status: 'unreviewed' | 'confirmed' | 'dismissed',
  ) => {
    setUpdatingId(item.id)
    setError(null)
    try {
      await reviewContradiction(investigationId, item.id, {
        status,
        reviewer_note: notes[item.id] ?? item.reviewer_note ?? undefined,
      })
      notify(
        status === 'confirmed'
          ? 'Discrepancy confirmed for report.'
          : status === 'dismissed'
            ? 'Flag dismissed.'
            : 'Review reset.',
        'success',
      )
      await onUpdated()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to update review status.')
    } finally {
      setUpdatingId(null)
    }
  }

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900 flex items-start gap-2.5">
        <Info className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
        <span>
          Flagged items represent potential discrepancies across evidence sources for human review—not proven errors, fabrication, or guilt.
        </span>
      </div>

      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search flags by claim, evidence file, or reason..."
            className="w-full pl-8 pr-3 py-2 rounded-lg bg-white border border-slate-200 text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15"
          />
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {(['all', 'unreviewed', 'confirmed', 'dismissed'] as const).map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setStatusFilter(st)}
              className={`px-2.5 py-1.5 rounded-lg text-xs font-medium border capitalize cursor-pointer ${
                statusFilter === st
                  ? 'bg-blue-50 text-blue-700 border-blue-200'
                  : 'bg-white text-slate-600 border-slate-200 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
          {error}
        </div>
      )}

      {filtered.length === 0 ? (
        <EmptyState
          title="No flags match your filter"
          description="Adjust the status pill or search query to inspect other review items."
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((item) => (
            <div
              key={item.id}
              className="rounded-xl border border-slate-200 bg-white hover:border-slate-300 transition-colors p-5 space-y-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
            >
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-mono font-medium px-2.5 py-0.5 rounded-md bg-rose-50 text-rose-700 border border-rose-200 capitalize">
                    {item.contradiction_type.replace('_', ' ')}
                  </span>
                  <span className="text-[11px] text-slate-500">
                    Review Priority: <StatusBadge status={item.review_priority} />
                  </span>
                  <span className="text-[11px] text-slate-500">
                    Status: <StatusBadge status={item.status} />
                  </span>
                </div>
                <span className="text-xs font-mono text-slate-500">
                  Signal score: {Math.round(item.confidence * 100)}%
                </span>
              </div>

              <div className="space-y-1">
                <h3 className="text-sm font-semibold text-slate-900">{item.description}</h3>
                <p className="text-xs text-slate-600">{item.reason}</p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {item.conflicting_values.map((val, idx) => (
                  <div
                    key={`${item.id}-val-${idx}`}
                    className="rounded-lg bg-slate-50 border border-slate-200 px-3.5 py-2.5 text-xs text-slate-800"
                  >
                    <span className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                      Claim {idx + 1}
                    </span>
                    {val}
                  </div>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-2 text-[11px]">
                <span className="text-slate-500">Supporting evidence:</span>
                {item.supporting_evidence_ids.map((evId, idx) => (
                  <Link
                    key={evId}
                    to={`/investigations/${investigationId}/evidence/${evId}`}
                    className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-100 border border-slate-200 text-slate-700 hover:text-blue-600 font-medium"
                  >
                    <FileText className="w-3 h-3" />
                    {item.supporting_filenames[idx] ?? evId}
                  </Link>
                ))}
              </div>

              <div className="pt-3 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center gap-3">
                <input
                  type="text"
                  value={notes[item.id] ?? item.reviewer_note ?? ''}
                  onChange={(e) => setNotes((prev) => ({ ...prev, [item.id]: e.target.value }))}
                  placeholder="Optional investigator review note..."
                  className="flex-1 px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15"
                />
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    disabled={updatingId === item.id}
                    onClick={() => void submitReview(item, 'confirmed')}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white cursor-pointer transition-colors"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Confirm
                  </button>
                  <button
                    type="button"
                    disabled={updatingId === item.id}
                    onClick={() => void submitReview(item, 'dismissed')}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 cursor-pointer transition-colors"
                  >
                    <XCircle className="w-3.5 h-3.5" />
                    Dismiss
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
