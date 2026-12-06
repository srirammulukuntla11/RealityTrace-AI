import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  Check,
  Edit3,
  FileText,
  ListChecks,
  MapPin,
  Search,
  Tag,
  Users,
  X,
} from 'lucide-react'
import { EmptyState, StatusBadge } from './StateViews'
import { useToast } from './ToastProvider'
import { updateEvent } from '../services/api'
import type { EventItem } from '../types/investigation'

interface EventsTabPanelProps {
  investigationId: string
  events: EventItem[]
  onUpdated: () => Promise<void>
}

export function EventsTabPanel({ investigationId, events, onUpdated }: EventsTabPanelProps) {
  const { notify } = useToast()
  const [precisionFilter, setPrecisionFilter] = useState<string>('all')
  const [query, setQuery] = useState('')
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editDesc, setEditDesc] = useState('')
  const [editOrigTs, setEditOrigTs] = useState('')
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return events.filter((ev) => {
      const matchesPrecision =
        precisionFilter === 'all' || ev.timestamp_precision === precisionFilter
      if (!matchesPrecision) return false
      if (!q) return true
      const hay = [
        ev.description,
        ev.original_timestamp ?? '',
        ...ev.entities.people,
        ...ev.locations,
        ...ev.source_filenames,
      ]
        .join(' ')
        .toLowerCase()
      return hay.includes(q)
    })
  }, [events, precisionFilter, query])

  if (events.length === 0) {
    return (
      <EmptyState
        title="No structured events extracted"
        description="Upload evidence and click Run Analysis to extract timestamps, entities, and structured event records."
        icon={<ListChecks className="w-5 h-5" />}
      />
    )
  }

  const startEdit = (ev: EventItem) => {
    setEditingId(ev.id)
    setEditDesc(ev.description)
    setEditOrigTs(ev.original_timestamp ?? '')
    setSaveError(null)
  }

  const submitEdit = async (eventId: string) => {
    setSaving(true)
    setSaveError(null)
    try {
      await updateEvent(investigationId, eventId, {
        description: editDesc.trim(),
        original_timestamp: editOrigTs.trim() || undefined,
      })
      setEditingId(null)
      notify('Event record updated.', 'success')
      await onUpdated()
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : 'Unable to save event edit.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search events by keyword, person, location, or file..."
            className="w-full pl-8 pr-3 py-2 rounded-lg bg-white border border-slate-200 text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15"
          />
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {['all', 'exact', 'approximate', 'date_only', 'unknown'].map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => setPrecisionFilter(p)}
              className={`px-2.5 py-1.5 rounded-lg text-xs font-medium border capitalize cursor-pointer ${
                precisionFilter === p
                  ? 'bg-blue-50 text-blue-700 border-blue-200'
                  : 'bg-white text-slate-600 border-slate-200 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              {p.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>

      <p className="text-xs text-slate-500">
        Showing {filtered.length} of {events.length} extracted events
      </p>

      {filtered.length === 0 ? (
        <EmptyState
          title="No events match your filter"
          description="Try clearing the search query or switching the timestamp precision filter."
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((ev) => {
            const isEditing = editingId === ev.id
            const confPct = Math.round(ev.confidence * 100)
            return (
              <div
                key={ev.id}
                className="rounded-xl border border-slate-200 bg-white hover:border-slate-300 transition-colors p-5 space-y-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
              >
                <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-blue-700 bg-blue-50 border border-blue-200 px-2.5 py-0.5 rounded-md font-medium">
                      {ev.normalized_timestamp ?? 'Unknown Date/Time'}
                    </span>
                    <StatusBadge status={ev.timestamp_precision} />
                    {ev.original_timestamp && (
                      <span className="text-[11px] text-slate-500">
                        Original: &ldquo;{ev.original_timestamp}&rdquo;
                      </span>
                    )}
                    {ev.manually_edited && (
                      <span className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-violet-50 text-violet-700 border border-violet-200">
                        Edited
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    <div className="flex items-center gap-1.5">
                      <div className="w-16 h-1.5 rounded-full bg-slate-200 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-emerald-500"
                          style={{ width: `${confPct}%` }}
                        />
                      </div>
                      <span className="text-[11px] font-mono text-slate-600 tabular-nums">
                        {confPct}%
                      </span>
                    </div>
                    {!isEditing && (
                      <button
                        type="button"
                        onClick={() => startEdit(ev)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[11px] font-medium bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 cursor-pointer"
                      >
                        <Edit3 className="w-3 h-3" />
                        Correct
                      </button>
                    )}
                  </div>
                </div>

                {isEditing ? (
                  <div className="space-y-3 pt-1">
                    <textarea
                      rows={2}
                      value={editDesc}
                      onChange={(e) => setEditDesc(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg bg-white border border-slate-300 text-xs text-slate-900 focus:outline-none focus:border-blue-500"
                    />
                    <input
                      type="text"
                      value={editOrigTs}
                      onChange={(e) => setEditOrigTs(e.target.value)}
                      placeholder="Timestamp expression (e.g. 2026-12-01 14:30)"
                      className="w-full px-3 py-2 rounded-lg bg-white border border-slate-300 text-xs text-slate-900 focus:outline-none focus:border-blue-500"
                    />
                    {saveError && <p className="text-xs text-rose-600">{saveError}</p>}
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={saving}
                        onClick={() => void submitEdit(ev.id)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-xs font-medium text-white cursor-pointer"
                      >
                        <Check className="w-3.5 h-3.5" />
                        Save Correction
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingId(null)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs font-medium text-slate-700 cursor-pointer"
                      >
                        <X className="w-3.5 h-3.5" />
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-slate-800 leading-relaxed">{ev.description}</p>
                )}

                <div className="flex flex-wrap items-center gap-2 text-[11px]">
                  {ev.source_evidence_ids.map((evId, idx) => (
                    <Link
                      key={evId}
                      to={`/investigations/${investigationId}/evidence/${evId}`}
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-100 border border-slate-200 text-slate-700 hover:text-blue-600 font-medium"
                    >
                      <FileText className="w-3 h-3" />
                      {ev.source_filenames[idx] ?? 'Source Evidence'}
                    </Link>
                  ))}
                  {ev.entities.people.map((person) => (
                    <span
                      key={`p-${person}`}
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-violet-50 border border-violet-200 text-violet-700 font-medium"
                    >
                      <Users className="w-3 h-3" />
                      {person}
                    </span>
                  ))}
                  {ev.locations.map((loc) => (
                    <span
                      key={`l-${loc}`}
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-50 border border-emerald-200 text-emerald-700 font-medium"
                    >
                      <MapPin className="w-3 h-3" />
                      {loc}
                    </span>
                  ))}
                  {ev.entities.identifiers.map((ident) => (
                    <span
                      key={`i-${ident}`}
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-100 border border-slate-200 text-slate-700"
                    >
                      <Tag className="w-3 h-3" />
                      {ident}
                    </span>
                  ))}
                </div>

                {ev.uncertainty_notes.length > 0 && (
                  <div className="rounded-lg bg-amber-50 border border-amber-200 px-3 py-2 text-[11px] text-amber-800 flex items-start gap-2">
                    <AlertCircle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
                    <span>{ev.uncertainty_notes.join(' ')}</span>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
