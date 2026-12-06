import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  Clock,
  FileSearch,
  FolderKanban,
  GitBranch,
  Loader2,
  Plus,
  RefreshCw,
  Sparkles,
} from 'lucide-react'
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/StateViews'
import { useToast } from '../components/ToastProvider'
import { getDashboard, loadSampleDemoInvestigation } from '../services/api'
import type { DashboardResponse } from '../types/investigation'
import { formatDateTime } from '../utils/format'

const TYPE_COLORS: Record<string, string> = {
  PDF: '#2563eb',
  TXT: '#059669',
  PNG: '#7c3aed',
  JPG: '#d97706',
  JPEG: '#d97706',
}

const STATUS_COLORS: Record<string, string> = {
  Completed: '#059669',
  Processing: '#2563eb',
  Draft: '#64748b',
  Failed: '#e11d48',
}

export function DashboardPage() {
  const navigate = useNavigate()
  const { notify } = useToast()
  const [data, setData] = useState<DashboardResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadingDemo, setLoadingDemo] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchDashboard = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await getDashboard()
      setData(response)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load dashboard metrics.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    document.title = 'Dashboard · RealityTrace AI'
    void fetchDashboard()
  }, [fetchDashboard])

  const handleLoadDemo = async () => {
    setLoadingDemo(true)
    try {
      const created = await loadSampleDemoInvestigation()
      notify('Sample demo investigation loaded and analyzed.', 'success')
      navigate(`/investigations/${created.id}`)
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Failed to load sample demo.', 'error')
    } finally {
      setLoadingDemo(false)
    }
  }

  const stats = data?.stats

  const fileTypeData = useMemo(() => {
    const raw = stats?.evidence_by_type ?? {}
    return Object.entries(raw).map(([key, count]) => ({
      name: key.toUpperCase(),
      count,
    }))
  }, [stats])

  const statusData = useMemo(() => {
    const raw = stats?.investigations_by_status ?? {}
    return Object.entries(raw).map(([key, count]) => ({
      name: key.charAt(0).toUpperCase() + key.slice(1),
      count,
    }))
  }, [stats])

  const kpiCards = [
    {
      label: 'Total Investigations',
      value: stats?.total_investigations ?? 0,
      icon: FolderKanban,
      accent: 'text-blue-600 bg-blue-50 border-blue-200/80',
    },
    {
      label: 'Evidence Items',
      value: stats?.total_evidence ?? 0,
      icon: FileSearch,
      accent: 'text-violet-600 bg-violet-50 border-violet-200/80',
    },
    {
      label: 'Extracted Events',
      value: stats?.total_events ?? 0,
      icon: Clock,
      accent: 'text-emerald-600 bg-emerald-50 border-emerald-200/80',
    },
    {
      label: 'Potential Contradictions',
      value: stats?.total_contradictions ?? 0,
      icon: AlertTriangle,
      accent: 'text-rose-600 bg-rose-50 border-rose-200/80',
    },
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Investigation Dashboard</h1>
          <p className="text-sm text-slate-500 mt-1">
            Live overview of active cases, processed evidence, and human-review discrepancy flags.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => void fetchDashboard()}
            disabled={loading}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 transition-colors disabled:opacity-50 cursor-pointer shadow-[0_1px_2px_rgba(15,23,42,0.03)]"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            type="button"
            disabled={loadingDemo}
            onClick={() => void handleLoadDemo()}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-medium bg-violet-50 hover:bg-violet-100/80 border border-violet-200 text-violet-700 transition-colors disabled:opacity-50 cursor-pointer"
          >
            {loadingDemo ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Sparkles className="w-3.5 h-3.5 text-violet-600" />
            )}
            {loadingDemo ? 'Running Demo Pipeline...' : 'Load Sample Demo'}
          </button>
          <Link
            to="/investigations/new"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white shadow-sm transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            New Investigation
          </Link>
        </div>
      </div>

      {error && (
        <ErrorState
          title="Dashboard Data Unavailable"
          message={error}
          onRetry={() => void fetchDashboard()}
        />
      )}

      {loading && !data ? (
        <LoadingState label="Querying MongoDB Atlas for live investigation statistics..." />
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {kpiCards.map(({ label, value, icon: Icon, accent }) => (
              <div
                key={label}
                className="rounded-xl border border-slate-200 bg-white hover:border-slate-300 transition-all p-5 flex items-start justify-between shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
              >
                <div>
                  <p className="text-xs font-medium text-slate-500">{label}</p>
                  <p className="font-display text-2xl font-bold text-slate-900 mt-2 tabular-nums">
                    {value}
                  </p>
                </div>
                <div className={`h-9 w-9 rounded-lg border flex items-center justify-center ${accent}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-7 space-y-6">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-slate-800">Recent Investigations</h2>
                  <Link
                    to="/investigations"
                    className="text-xs font-medium text-blue-600 hover:text-blue-700 inline-flex items-center gap-1"
                  >
                    View all
                    <ArrowRight className="w-3 h-3" />
                  </Link>
                </div>

                {data && data.recent_investigations.length > 0 ? (
                  <div className="rounded-xl border border-slate-200 bg-white divide-y divide-slate-200 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
                    {data.recent_investigations.map((inv) => (
                      <Link
                        key={inv.id}
                        to={`/investigations/${inv.id}`}
                        className="block px-5 py-4 hover:bg-slate-50/90 transition-colors"
                      >
                        <div className="flex items-start justify-between gap-4">
                          <div className="min-w-0">
                            <div className="flex items-center gap-2.5">
                              <p className="text-sm font-semibold text-slate-900 truncate">
                                {inv.title}
                              </p>
                              <StatusBadge status={inv.status} />
                            </div>
                            {inv.description && (
                              <p className="text-xs text-slate-500 mt-1 line-clamp-1">
                                {inv.description}
                              </p>
                            )}
                          </div>
                          <span className="text-[11px] text-slate-400 shrink-0">
                            {formatDateTime(inv.updated_at)}
                          </span>
                        </div>
                        <div className="flex items-center gap-4 mt-3 text-[11px] text-slate-500 font-medium">
                          <span>{inv.evidence_count} evidence</span>
                          <span>{inv.event_count} events</span>
                          <span>{inv.contradiction_count} flags</span>
                        </div>
                      </Link>
                    ))}
                  </div>
                ) : (
                  <EmptyState
                    title="No investigations yet"
                    description="Create your own investigation workspace or load the 6-file synthetic demo case to explore extraction, timeline, graph, and contradiction detection."
                    icon={<FolderKanban className="w-5 h-5" />}
                    action={
                      <div className="flex flex-wrap items-center justify-center gap-2.5">
                        <button
                          type="button"
                          disabled={loadingDemo}
                          onClick={() => void handleLoadDemo()}
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-medium bg-violet-50 hover:bg-violet-100 border border-violet-200 text-violet-700 transition-colors cursor-pointer"
                        >
                          <Sparkles className="w-3.5 h-3.5" />
                          Load 6-File Sample Demo
                        </button>
                        <Link
                          to="/investigations/new"
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white transition-colors"
                        >
                          <Plus className="w-3.5 h-3.5" />
                          Create Investigation
                        </Link>
                      </div>
                    }
                  />
                )}
              </div>

              {(fileTypeData.length > 0 || statusData.length > 0) && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">
                      Evidence by File Format
                    </p>
                    {fileTypeData.length === 0 ? (
                      <p className="text-xs text-slate-400 py-8 text-center">
                        No evidence uploaded yet.
                      </p>
                    ) : (
                      <div className="h-36">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={fileTypeData} margin={{ top: 4, right: 8, left: -24, bottom: 0 }}>
                            <XAxis
                              dataKey="name"
                              tick={{ fill: '#475569', fontSize: 11 }}
                              axisLine={false}
                              tickLine={false}
                            />
                            <YAxis
                              allowDecimals={false}
                              tick={{ fill: '#64748b', fontSize: 11 }}
                              axisLine={false}
                              tickLine={false}
                            />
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
                              {fileTypeData.map((entry) => (
                                <Cell key={entry.name} fill={TYPE_COLORS[entry.name] ?? '#2563eb'} />
                              ))}
                            </Bar>
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    )}
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">
                      Investigations by Status
                    </p>
                    {statusData.length === 0 ? (
                      <p className="text-xs text-slate-400 py-8 text-center">
                        No investigations yet.
                      </p>
                    ) : (
                      <div className="h-36">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={statusData} margin={{ top: 4, right: 8, left: -24, bottom: 0 }}>
                            <XAxis
                              dataKey="name"
                              tick={{ fill: '#475569', fontSize: 11 }}
                              axisLine={false}
                              tickLine={false}
                            />
                            <YAxis
                              allowDecimals={false}
                              tick={{ fill: '#64748b', fontSize: 11 }}
                              axisLine={false}
                              tickLine={false}
                            />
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
                              {statusData.map((entry) => (
                                <Cell key={entry.name} fill={STATUS_COLORS[entry.name] ?? '#64748b'} />
                              ))}
                            </Bar>
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="lg:col-span-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-800">Recent Processing Activity</h2>
                {data && data.recent_activity.length > 0 && (
                  <span className="text-[11px] font-mono text-slate-400">
                    Latest {Math.min(6, data.recent_activity.length)} files
                  </span>
                )}
              </div>
              {data && data.recent_activity.length > 0 ? (
                <div className="rounded-xl border border-slate-200 bg-white divide-y divide-slate-200 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
                  {data.recent_activity.slice(0, 6).map((act) => (
                    <Link
                      key={act.id}
                      to={`/investigations/${act.investigation_id}/evidence/${act.id}`}
                      className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-slate-50/90 transition-colors"
                    >
                      <div className="min-w-0">
                        <p className="text-xs font-semibold text-slate-800 truncate">{act.label}</p>
                        <p className="text-[11px] text-slate-500 truncate mt-0.5">
                          {act.investigation_title ?? 'Investigation'} · {formatDateTime(act.timestamp)}
                        </p>
                      </div>
                      <StatusBadge status={act.status} />
                    </Link>
                  ))}
                </div>
              ) : (
                <EmptyState
                  title="No processing activity"
                  description="Evidence uploads and extraction jobs will appear here once an investigation is processed."
                  icon={<GitBranch className="w-5 h-5" />}
                />
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
