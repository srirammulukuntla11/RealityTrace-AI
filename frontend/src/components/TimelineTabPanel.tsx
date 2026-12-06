import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertCircle, AlertTriangle, Clock, FileText, HelpCircle, MapPin, Users } from 'lucide-react'
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { EmptyState, StatusBadge } from './StateViews'
import type { TimelineEventItem, TimelineResponse } from '../types/investigation'

interface TimelineTabPanelProps {
  investigationId: string
  timeline: TimelineResponse | null
  onJumpToContradictions: () => void
}

const CHART_COLORS: Record<string, string> = {
  Exact: '#0284c7',
  Approximate: '#d97706',
  'Date Only': '#4f46e5',
  Unknown: '#64748b',
}

function TimelineCard({
  investigationId,
  item,
  indexLabel,
  onJumpToContradictions,
}: {
  investigationId: string
  item: TimelineEventItem
  indexLabel?: string
  onJumpToContradictions: () => void
}) {
  return (
    <div
      className={`rounded-xl border p-4 space-y-2.5 bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)] ${
        item.has_conflict ? 'border-rose-300' : 'border-slate-200'
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          {indexLabel && (
            <span className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200">
              #{indexLabel}
            </span>
          )}
          <span className="font-mono text-xs text-blue-700 bg-blue-50 border border-blue-200 px-2.5 py-0.5 rounded-md font-medium">
            {item.normalized_timestamp ?? 'Unknown Timestamp'}
          </span>
          <StatusBadge status={item.timestamp_precision} />
          {item.original_timestamp && (
            <span className="text-[11px] text-slate-500">
              Source time: &ldquo;{item.original_timestamp}&rdquo;
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          {item.has_conflict && (
            <button
              type="button"
              onClick={onJumpToContradictions}
              className="inline-flex items-center gap-1 text-[11px] font-medium px-2.5 py-0.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200 hover:bg-rose-100 cursor-pointer"
            >
              <AlertTriangle className="w-3 h-3" />
              Potential Conflict
            </button>
          )}
          <span className="text-[11px] font-mono text-slate-500">
            {Math.round(item.confidence * 100)}% conf
          </span>
        </div>
      </div>

      <p className="text-sm text-slate-800 leading-relaxed">{item.description}</p>

      <div className="flex flex-wrap items-center gap-2 text-[11px]">
        {item.source_evidence_ids.map((evId, idx) => (
          <Link
            key={evId}
            to={`/investigations/${investigationId}/evidence/${evId}`}
            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-100 border border-slate-200 text-slate-700 hover:text-blue-600 font-medium"
          >
            <FileText className="w-3 h-3" />
            {item.source_filenames[idx] ?? 'Source Evidence'}
          </Link>
        ))}
        {item.entities.people.map((person) => (
          <span
            key={person}
            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-violet-50 border border-violet-200 text-violet-700 font-medium"
          >
            <Users className="w-3 h-3" />
            {person}
          </span>
        ))}
        {item.locations.map((loc) => (
          <span
            key={loc}
            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-50 border border-emerald-200 text-emerald-700 font-medium"
          >
            <MapPin className="w-3 h-3" />
            {loc}
          </span>
        ))}
      </div>

      {item.uncertainty_notes.length > 0 && (
        <div className="rounded-lg bg-amber-50 border border-amber-200 px-3 py-2 text-[11px] text-amber-800 flex items-start gap-2">
          <AlertCircle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
          <span>{item.uncertainty_notes.join(' ')}</span>
        </div>
      )}
    </div>
  )
}

export function TimelineTabPanel({
  investigationId,
  timeline,
  onJumpToContradictions,
}: TimelineTabPanelProps) {
  const [onlyConflicts, setOnlyConflicts] = useState(false)

  const chartData = useMemo(() => {
    if (!timeline) return []
    const all = [...timeline.ordered_events, ...timeline.unknown_time_events]
    const counts = { Exact: 0, Approximate: 0, 'Date Only': 0, Unknown: 0 }
    for (const e of all) {
      if (e.timestamp_precision === 'exact') counts.Exact += 1
      else if (e.timestamp_precision === 'approximate') counts.Approximate += 1
      else if (e.timestamp_precision === 'date_only') counts['Date Only'] += 1
      else counts.Unknown += 1
    }
    return Object.entries(counts).map(([name, count]) => ({ name, count }))
  }, [timeline])

  if (!timeline || timeline.total_events === 0) {
    return (
      <EmptyState
        title="Chronological timeline is empty"
        description="Run Analysis after uploading evidence to reconstruct chronological events and separate unknown-time statements."
        icon={<Clock className="w-5 h-5" />}
      />
    )
  }

  const ordered = onlyConflicts
    ? timeline.ordered_events.filter((e) => e.has_conflict)
    : timeline.ordered_events
  const unknown = onlyConflicts
    ? timeline.unknown_time_events.filter((e) => e.has_conflict)
    : timeline.unknown_time_events

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 rounded-xl border border-slate-200 bg-white p-5 flex flex-col justify-between gap-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Reconstructed Sequence</h2>
              <p className="text-xs text-slate-500 mt-0.5">
                {timeline.ordered_count} chronological events · {timeline.unknown_count} undated ·{' '}
                {timeline.conflict_event_count} conflict-linked
              </p>
            </div>
            <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={onlyConflicts}
                onChange={(e) => setOnlyConflicts(e.target.checked)}
                className="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
              />
              Conflict-linked only
            </label>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs pt-3 border-t border-slate-100">
            <div>
              <p className="text-slate-500">Earliest Normalized Event</p>
              <p className="font-mono text-slate-800 font-medium mt-0.5">
                {timeline.date_range_start ?? '—'}
              </p>
            </div>
            <div>
              <p className="text-slate-500">Latest Normalized Event</p>
              <p className="font-mono text-slate-800 font-medium mt-0.5">
                {timeline.date_range_end ?? '—'}
              </p>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <p className="text-xs font-semibold text-slate-600 mb-2">Timestamp Precision Breakdown</p>
          <div className="h-28">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 4, right: 8, left: -24, bottom: 0 }}>
                <XAxis dataKey="name" tick={{ fill: '#475569', fontSize: 10 }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#ffffff',
                    border: '1px solid #e2e8f0',
                    borderRadius: '8px',
                    fontSize: '11px',
                    color: '#0f172a',
                    boxShadow: '0 4px 12px rgba(15, 23, 42, 0.08)',
                  }}
                />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {chartData.map((entry) => (
                    <Cell key={entry.name} fill={CHART_COLORS[entry.name] ?? '#2563eb'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="space-y-3">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          Chronological Events ({ordered.length})
        </h3>
        {ordered.length === 0 ? (
          <EmptyState
            title="No dated events match the current filter"
            description="Adjust the filter or check the Unknown-Timestamp section below."
          />
        ) : (
          <div className="relative pl-6 space-y-4 before:absolute before:left-2.5 before:top-2 before:bottom-2 before:w-px before:bg-slate-200">
            {ordered.map((item, idx) => (
              <div key={item.id} className="relative">
                <span
                  className={`absolute -left-[19px] top-5 h-2.5 w-2.5 rounded-full border-2 border-[#f8fafc] ${
                    item.has_conflict ? 'bg-rose-500' : 'bg-blue-600'
                  }`}
                />
                <TimelineCard
                  investigationId={investigationId}
                  item={item}
                  indexLabel={String(idx + 1)}
                  onJumpToContradictions={onJumpToContradictions}
                />
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="space-y-3 pt-4 border-t border-slate-200">
        <div className="flex items-center gap-2">
          <HelpCircle className="w-4 h-4 text-amber-600" />
          <h3 className="text-xs font-semibold uppercase tracking-wider text-amber-800">
            Unknown-Timestamp Events ({unknown.length})
          </h3>
        </div>
        <p className="text-xs text-slate-500">
          These statements lacked an explicit calendar date and are kept separate rather than inventing timestamps.
        </p>
        {unknown.length === 0 ? (
          <p className="text-xs text-slate-400">All extracted events contain usable date references.</p>
        ) : (
          <div className="space-y-3">
            {unknown.map((item) => (
              <TimelineCard
                key={item.id}
                investigationId={investigationId}
                item={item}
                onJumpToContradictions={onJumpToContradictions}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
