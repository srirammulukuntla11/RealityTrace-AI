import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, FolderKanban, Loader2, Plus, Search, Sparkles, Trash2 } from 'lucide-react'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/StateViews'
import { useToast } from '../components/ToastProvider'
import {
  deleteInvestigation,
  listInvestigations,
  loadSampleDemoInvestigation,
} from '../services/api'
import type { InvestigationSummary } from '../types/investigation'
import { formatDateTime } from '../utils/format'

const STATUS_FILTERS = ['all', 'draft', 'processing', 'completed', 'failed'] as const

export function InvestigationsPage() {
  const navigate = useNavigate()
  const { notify } = useToast()
  const [items, setItems] = useState<InvestigationSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [loadingDemo, setLoadingDemo] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState<InvestigationSummary | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<(typeof STATUS_FILTERS)[number]>('all')

  const loadInvestigations = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await listInvestigations()
      setItems(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to fetch investigations.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    document.title = 'Investigations · RealityTrace AI'
    void loadInvestigations()
  }, [loadInvestigations])

  const handleLoadDemo = async () => {
    setLoadingDemo(true)
    try {
      const created = await loadSampleDemoInvestigation()
      notify('Sample demo case created and processed.', 'success')
      navigate(`/investigations/${created.id}`)
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Unable to load sample demo.', 'error')
    } finally {
      setLoadingDemo(false)
    }
  }

  const confirmDelete = async () => {
    if (!deleteTarget) return
    setDeleting(true)
    try {
      await deleteInvestigation(deleteTarget.id)
      notify(`Deleted "${deleteTarget.title}".`, 'info')
      setDeleteTarget(null)
      await loadInvestigations()
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Delete failed.', 'error')
    } finally {
      setDeleting(false)
    }
  }

  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase()
    return items.filter((item) => {
      const matchesStatus =
        statusFilter === 'all' || item.status.toLowerCase() === statusFilter
      const matchesQuery =
        !query ||
        item.title.toLowerCase().includes(query) ||
        item.description.toLowerCase().includes(query)
      return matchesStatus && matchesQuery
    })
  }, [items, search, statusFilter])

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Investigations</h1>
          <p className="text-sm text-slate-500 mt-1">
            Browse case workspaces, inspect uploaded evidence, and review timelines.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 self-start sm:self-auto">
          <button
            type="button"
            disabled={loadingDemo}
            onClick={() => void handleLoadDemo()}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-medium bg-violet-50 hover:bg-violet-100 border border-violet-200 text-violet-700 transition-colors cursor-pointer disabled:opacity-50"
          >
            {loadingDemo ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Sparkles className="w-3.5 h-3.5 text-violet-600" />
            )}
            {loadingDemo ? 'Loading Demo...' : 'Load Sample Demo'}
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

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter investigations by title or description..."
            className="w-full pl-9 pr-3 py-2 rounded-lg bg-white border border-slate-200 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15"
          />
        </div>

        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 sm:pb-0">
          {STATUS_FILTERS.map((status) => (
            <button
              key={status}
              type="button"
              onClick={() => setStatusFilter(status)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium capitalize border transition-colors cursor-pointer ${
                statusFilter === status
                  ? 'bg-blue-50 text-blue-700 border-blue-200'
                  : 'bg-white text-slate-600 border-slate-200 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              {status}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <ErrorState
          title="Failed to Load Investigations"
          message={error}
          onRetry={() => void loadInvestigations()}
        />
      )}

      {loading ? (
        <LoadingState label="Loading investigations from MongoDB..." />
      ) : filtered.length === 0 ? (
        <EmptyState
          title={items.length === 0 ? 'No investigations created yet' : 'No matching investigations'}
          description={
            items.length === 0
              ? 'Create an investigation workspace or load the synthetic demo case to test the pipeline.'
              : 'Try adjusting your search filter or status selection.'
          }
          icon={<FolderKanban className="w-5 h-5" />}
          action={
            items.length === 0 ? (
              <Link
                to="/investigations/new"
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
                Create Investigation
              </Link>
            ) : undefined
          }
        />
      ) : (
        <div className="rounded-xl border border-slate-200 bg-white overflow-hidden divide-y divide-slate-200 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          {filtered.map((inv) => (
            <div
              key={inv.id}
              className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 px-5 py-4 hover:bg-slate-50/90 transition-colors"
            >
              <Link to={`/investigations/${inv.id}`} className="min-w-0 flex-1 space-y-1">
                <div className="flex items-center gap-2.5">
                  <span className="text-sm font-semibold text-slate-900 hover:text-blue-600 truncate">
                    {inv.title}
                  </span>
                  <StatusBadge status={inv.status} />
                </div>
                <p className="text-xs text-slate-500 line-clamp-1">
                  {inv.description || 'No description provided.'}
                </p>
              </Link>

              <div className="flex items-center gap-4 shrink-0 text-xs text-slate-500">
                <div className="flex items-center gap-4 tabular-nums font-medium">
                  <span>{inv.evidence_count} files</span>
                  <span>{inv.event_count} events</span>
                  <span>{inv.contradiction_count} flags</span>
                </div>
                <span className="text-[11px] text-slate-400 hidden md:inline">
                  {formatDateTime(inv.updated_at)}
                </span>
                <button
                  type="button"
                  onClick={() => setDeleteTarget(inv)}
                  className="p-1.5 rounded text-slate-400 hover:text-rose-600 hover:bg-rose-50 cursor-pointer"
                  aria-label={`Delete ${inv.title}`}
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
                <Link
                  to={`/investigations/${inv.id}`}
                  className="p-1.5 rounded text-slate-400 hover:text-slate-900"
                  aria-label={`Open ${inv.title}`}
                >
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Investigation Case?"
        description={
          deleteTarget
            ? `This permanently deletes "${deleteTarget.title}", all extracted events, relationships, contradictions, and private uploaded files.`
            : ''
        }
        loading={deleting}
        onConfirm={() => void confirmDelete()}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  )
}
