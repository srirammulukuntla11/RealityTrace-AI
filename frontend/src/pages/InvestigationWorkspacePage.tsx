import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowLeft,
  Clock,
  Eye,
  FileSearch,
  FileSpreadsheet,
  FileText,
  GitBranch,
  Image as ImageIcon,
  Layers,
  ListChecks,
  Loader2,
  Play,
  RotateCcw,
  Trash2,
} from 'lucide-react'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { ContradictionsTabPanel } from '../components/ContradictionsTabPanel'
import { EvidenceUploadZone } from '../components/EvidenceUploadZone'
import { EventsTabPanel } from '../components/EventsTabPanel'
import { ReportTabPanel } from '../components/ReportTabPanel'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/StateViews'
import { useToast } from '../components/ToastProvider'
import {
  deleteEvidenceItem,
  deleteInvestigation,
  getGraph,
  getInvestigation,
  getTimeline,
  listContradictions,
  listEvents,
  listEvidence,
  listRelationships,
  processInvestigation,
  uploadEvidence,
} from '../services/api'
import type {
  ContradictionItem,
  EventItem,
  EvidenceItem,
  EvidenceUploadError,
  GraphResponse,
  InvestigationSummary,
  ProcessResponse,
  RelationshipItem,
  TimelineResponse,
} from '../types/investigation'
import { formatBytes, formatDateTime } from '../utils/format'

const TimelineTabPanel = lazy(() =>
  import('../components/TimelineTabPanel').then((m) => ({ default: m.TimelineTabPanel })),
)
const GraphTabPanel = lazy(() =>
  import('../components/GraphTabPanel').then((m) => ({ default: m.GraphTabPanel })),
)

type WorkspaceTab =
  | 'overview'
  | 'evidence'
  | 'events'
  | 'timeline'
  | 'graph'
  | 'contradictions'
  | 'report'

const TABS: Array<{ id: WorkspaceTab; label: string; icon: typeof Layers }> = [
  { id: 'overview', label: 'Overview', icon: Layers },
  { id: 'evidence', label: 'Evidence', icon: FileSearch },
  { id: 'events', label: 'Events', icon: ListChecks },
  { id: 'timeline', label: 'Timeline', icon: Clock },
  { id: 'graph', label: 'Graph', icon: GitBranch },
  { id: 'contradictions', label: 'Contradictions', icon: AlertTriangle },
  { id: 'report', label: 'Report', icon: FileSpreadsheet },
]

export function InvestigationWorkspacePage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { notify } = useToast()

  const [investigation, setInvestigation] = useState<InvestigationSummary | null>(null)
  const [evidence, setEvidence] = useState<EvidenceItem[]>([])
  const [events, setEvents] = useState<EventItem[]>([])
  const [contradictions, setContradictions] = useState<ContradictionItem[]>([])
  const [relationships, setRelationships] = useState<RelationshipItem[]>([])
  const [timeline, setTimeline] = useState<TimelineResponse | null>(null)
  const [graph, setGraph] = useState<GraphResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [evidenceLoading, setEvidenceLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadNotice, setUploadNotice] = useState<string | null>(null)
  const [batchErrors, setBatchErrors] = useState<EvidenceUploadError[]>([])
  const [deletingInv, setDeletingInv] = useState(false)
  const [showDeleteCaseModal, setShowDeleteCaseModal] = useState(false)
  const [deleteEvidenceTarget, setDeleteEvidenceTarget] = useState<EvidenceItem | null>(null)
  const [deletingEvidence, setDeletingEvidence] = useState(false)
  const [processing, setProcessing] = useState(false)
  const [processSummary, setProcessSummary] = useState<ProcessResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<WorkspaceTab>('overview')

  const loadWorkspace = useCallback(async () => {
    if (!id) {
      setError('Missing investigation ID.')
      setLoading(false)
      return
    }
    setLoading(true)
    setError(null)
    try {
      const [invData, evData, eventData, conData, relData, tlData, graphData] = await Promise.all([
        getInvestigation(id),
        listEvidence(id),
        listEvents(id),
        listContradictions(id),
        listRelationships(id),
        getTimeline(id),
        getGraph(id),
      ])
      setInvestigation(invData)
      setEvidence(evData)
      setEvents(eventData)
      setContradictions(conData)
      setRelationships(relData)
      setTimeline(tlData)
      setGraph(graphData)
      document.title = `${invData.title} · RealityTrace AI`
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load investigation.')
    } finally {
      setLoading(false)
    }
  }, [id])

  const refreshEvidence = useCallback(async () => {
    if (!id) return
    setEvidenceLoading(true)
    try {
      const [invData, evData, eventData, conData, relData, tlData, graphData] = await Promise.all([
        getInvestigation(id),
        listEvidence(id),
        listEvents(id),
        listContradictions(id),
        listRelationships(id),
        getTimeline(id),
        getGraph(id),
      ])
      setInvestigation(invData)
      setEvidence(evData)
      setEvents(eventData)
      setContradictions(conData)
      setRelationships(relData)
      setTimeline(tlData)
      setGraph(graphData)
    } finally {
      setEvidenceLoading(false)
    }
  }, [id])

  useEffect(() => {
    void loadWorkspace()
  }, [loadWorkspace])

  const handleUploadFiles = async (files: File[]) => {
    if (!id) return
    setUploading(true)
    setUploadNotice(null)
    setBatchErrors([])
    try {
      const result = await uploadEvidence(id, files)
      if (result.uploaded.length > 0) {
        const msg = `Uploaded ${result.uploaded.length} evidence file${result.uploaded.length === 1 ? '' : 's'} into private storage.`
        setUploadNotice(msg)
        notify(msg, 'success')
      }
      if (result.errors.length > 0) {
        setBatchErrors(result.errors)
        notify(`${result.errors.length} file(s) failed validation.`, 'error')
      }
      await refreshEvidence()
    } finally {
      setUploading(false)
    }
  }

  const handleDeleteEvidence = async () => {
    if (!id || !deleteEvidenceTarget) return
    setDeletingEvidence(true)
    try {
      await deleteEvidenceItem(id, deleteEvidenceTarget.id)
      notify(`Deleted "${deleteEvidenceTarget.original_filename}".`, 'info')
      setDeleteEvidenceTarget(null)
      await refreshEvidence()
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Unable to delete evidence file.', 'error')
    } finally {
      setDeletingEvidence(false)
    }
  }

  const handleDeleteInvestigation = async () => {
    if (!id) return
    setDeletingInv(true)
    try {
      await deleteInvestigation(id)
      notify('Investigation deleted.', 'info')
      navigate('/investigations')
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Unable to delete investigation.', 'error')
      setDeletingInv(false)
      setShowDeleteCaseModal(false)
    }
  }

  const handleRunAnalysis = async (force = false) => {
    if (!id) return
    setProcessing(true)
    setProcessSummary(null)
    try {
      const summary = await processInvestigation(id, force)
      setProcessSummary(summary)
      notify(summary.message, summary.failed_count > 0 ? 'info' : 'success')
      await refreshEvidence()
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Processing pipeline failed.'
      setError(msg)
      notify(msg, 'error')
    } finally {
      setProcessing(false)
    }
  }

  if (loading) {
    return <LoadingState label="Loading investigation workspace..." />
  }

  if (error || !investigation) {
    return (
      <div className="space-y-4">
        <Link
          to="/investigations"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-800"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Investigations
        </Link>
        <ErrorState
          title="Investigation Workspace Unavailable"
          message={error ?? 'Investigation record could not be found.'}
          onRetry={() => void loadWorkspace()}
        />
      </div>
    )
  }

  const hasCompletedEvidence = evidence.some((e) => e.extraction_status === 'completed')

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-5 sm:p-6 shadow-[0_1px_2px_rgba(15,23,42,0.04)] flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div className="space-y-2">
          <Link
            to="/investigations"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-800"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            All Investigations
          </Link>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-900">{investigation.title}</h1>
            <StatusBadge status={investigation.status} />
          </div>
          <p className="text-sm text-slate-500 max-w-3xl">
            {investigation.description || 'No case description recorded.'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 shrink-0">
          <button
            type="button"
            onClick={() => setShowDeleteCaseModal(true)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-white hover:bg-rose-50 border border-slate-200 hover:border-rose-200 text-slate-700 hover:text-rose-700 transition-colors cursor-pointer"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Delete Case
          </button>

          {hasCompletedEvidence && (
            <button
              type="button"
              disabled={processing}
              onClick={() => void handleRunAnalysis(true)}
              title="Force re-extraction and re-analysis of all files"
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 disabled:opacity-40 transition-colors cursor-pointer"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Re-run All
            </button>
          )}

          <button
            type="button"
            disabled={processing || evidence.length === 0}
            onClick={() => void handleRunAnalysis(false)}
            title={
              evidence.length === 0
                ? 'Upload at least one evidence file first'
                : 'Extract text and analyze evidence'
            }
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white shadow-sm disabled:opacity-40 disabled:cursor-not-allowed transition-all cursor-pointer"
          >
            {processing ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Play className="w-3.5 h-3.5" />
            )}
            {processing ? 'Processing...' : 'Run Analysis'}
          </button>
        </div>
      </div>

      {processSummary && (
        <div
          className={`rounded-xl border px-4 py-3 text-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 ${
            processSummary.failed_count > 0
              ? 'border-amber-200 bg-amber-50 text-amber-900'
              : 'border-emerald-200 bg-emerald-50 text-emerald-900'
          }`}
        >
          <span className="font-medium">{processSummary.message}</span>
          <span className="font-mono text-[11px] opacity-85">
            Total: {processSummary.total_evidence} · Extracted: {processSummary.processed_count} ·
            Cached: {processSummary.skipped_count} · Failed: {processSummary.failed_count}
          </span>
        </div>
      )}

      <div className="border-b border-slate-200 flex items-center gap-1 overflow-x-auto">
        {TABS.map(({ id: tabId, label, icon: Icon }) => {
          const active = activeTab === tabId
          return (
            <button
              key={tabId}
              type="button"
              onClick={() => setActiveTab(tabId)}
              className={`inline-flex items-center gap-2 px-3.5 py-2.5 text-xs font-semibold border-b-2 transition-colors whitespace-nowrap cursor-pointer ${
                active
                  ? 'border-blue-600 text-blue-600'
                  : 'border-transparent text-slate-500 hover:text-slate-900'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {label}
              {tabId === 'evidence' && (
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200">
                  {evidence.length}
                </span>
              )}
              {tabId === 'events' && (
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200">
                  {events.length}
                </span>
              )}
              {tabId === 'contradictions' && (
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200">
                  {contradictions.length}
                </span>
              )}
            </button>
          )
        })}
      </div>

      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-1 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <p className="text-xs font-medium text-slate-500">Uploaded Evidence</p>
            <p className="font-display text-2xl font-bold text-slate-900 tabular-nums">
              {investigation.evidence_count}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-1 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <p className="text-xs font-medium text-slate-500">Extracted Events</p>
            <p className="font-display text-2xl font-bold text-slate-900 tabular-nums">
              {investigation.event_count}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-1 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <p className="text-xs font-medium text-slate-500">Correlations</p>
            <p className="font-display text-2xl font-bold text-slate-900 tabular-nums">
              {relationships.length}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-1 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <p className="text-xs font-medium text-slate-500">Potential Contradictions</p>
            <p className="font-display text-2xl font-bold text-slate-900 tabular-nums">
              {investigation.contradiction_count}
            </p>
          </div>

          <div className="md:col-span-4 rounded-xl border border-slate-200 bg-white p-5 grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <div>
              <p className="text-slate-500">Investigation ID</p>
              <p className="font-mono text-slate-800 mt-1 break-all">{investigation.id}</p>
            </div>
            <div>
              <p className="text-slate-500">Created</p>
              <p className="text-slate-800 font-medium mt-1">
                {formatDateTime(investigation.created_at)}
              </p>
            </div>
            <div>
              <p className="text-slate-500">Last Updated</p>
              <p className="text-slate-800 font-medium mt-1">
                {formatDateTime(investigation.updated_at)}
              </p>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'evidence' && (
        <div className="space-y-6">
          <EvidenceUploadZone onUploadFiles={handleUploadFiles} uploading={uploading} />

          {uploadNotice && (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
              {uploadNotice}
            </div>
          )}

          {batchErrors.length > 0 && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900 space-y-1">
              <p className="font-semibold">Some files were rejected:</p>
              <ul className="list-disc list-inside space-y-0.5 text-amber-800">
                {batchErrors.map((err, idx) => (
                  <li key={`${err.filename}-${idx}`}>
                    <span className="font-semibold">{err.filename}:</span> {err.detail}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {evidenceLoading ? (
            <LoadingState label="Refreshing evidence inventory..." />
          ) : evidence.length === 0 ? (
            <EmptyState
              title="No evidence files uploaded yet"
              description="Upload PDFs, TXT logs, or JPG/PNG images above to build your evidence inventory."
              icon={<FileSearch className="w-5 h-5" />}
            />
          ) : (
            <div className="rounded-xl border border-slate-200 bg-white overflow-hidden shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
              <div className="px-5 py-3.5 border-b border-slate-200 bg-slate-50/70 flex items-center justify-between">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-600">
                  Evidence Inventory ({evidence.length})
                </h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-50/40 text-slate-500">
                      <th className="py-3 px-5 font-semibold">File</th>
                      <th className="py-3 px-4 font-semibold">Type</th>
                      <th className="py-3 px-4 font-semibold">Size</th>
                      <th className="py-3 px-4 font-semibold">SHA-256</th>
                      <th className="py-3 px-4 font-semibold">Extraction</th>
                      <th className="py-3 px-4 font-semibold">Uploaded</th>
                      <th className="py-3 px-5 font-semibold text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {evidence.map((item) => {
                      const isImage = ['jpg', 'jpeg', 'png'].includes(item.file_type)
                      return (
                        <tr key={item.id} className="hover:bg-slate-50/80 transition-colors">
                          <td className="py-3 px-5">
                            <Link
                              to={`/investigations/${investigation.id}/evidence/${item.id}`}
                              className="inline-flex items-center gap-2 font-semibold text-slate-900 hover:text-blue-600"
                            >
                              {isImage ? (
                                <ImageIcon className="w-4 h-4 text-violet-600 shrink-0" />
                              ) : (
                                <FileText className="w-4 h-4 text-blue-600 shrink-0" />
                              )}
                              <span className="truncate max-w-[240px]">
                                {item.original_filename}
                              </span>
                            </Link>
                          </td>
                          <td className="py-3 px-4 uppercase font-mono text-slate-700">
                            {item.file_type}
                          </td>
                          <td className="py-3 px-4 text-slate-600 tabular-nums">
                            {formatBytes(item.file_size)}
                          </td>
                          <td className="py-3 px-4 font-mono text-slate-400">
                            {item.sha256.slice(0, 12)}…
                          </td>
                          <td className="py-3 px-4">
                            <div className="flex flex-col gap-1">
                              <StatusBadge status={item.extraction_status} />
                              {item.extraction_error && (
                                <span
                                  className="text-[11px] text-rose-600 max-w-[200px] truncate"
                                  title={item.extraction_error}
                                >
                                  {item.extraction_error}
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="py-3 px-4 text-slate-500 whitespace-nowrap">
                            {formatDateTime(item.created_at)}
                          </td>
                          <td className="py-3 px-5 text-right whitespace-nowrap">
                            <div className="inline-flex items-center gap-2">
                              <Link
                                to={`/investigations/${investigation.id}/evidence/${item.id}`}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 font-medium"
                              >
                                <Eye className="w-3 h-3" />
                                Inspect
                              </Link>
                              <button
                                type="button"
                                onClick={() => setDeleteEvidenceTarget(item)}
                                className="p-1.5 rounded text-slate-400 hover:text-rose-600 hover:bg-rose-50 cursor-pointer"
                                aria-label={`Delete ${item.original_filename}`}
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'events' && (
        <EventsTabPanel
          investigationId={investigation.id}
          events={events}
          onUpdated={refreshEvidence}
        />
      )}

      {activeTab === 'timeline' && (
        <Suspense fallback={<LoadingState label="Loading interactive timeline..." />}>
          <TimelineTabPanel
            investigationId={investigation.id}
            timeline={timeline}
            onJumpToContradictions={() => setActiveTab('contradictions')}
          />
        </Suspense>
      )}

      {activeTab === 'graph' && (
        <Suspense fallback={<LoadingState label="Loading relationship graph..." />}>
          <GraphTabPanel investigationId={investigation.id} graph={graph} />
        </Suspense>
      )}

      {activeTab === 'contradictions' && (
        <ContradictionsTabPanel
          investigationId={investigation.id}
          contradictions={contradictions}
          onUpdated={refreshEvidence}
        />
      )}

      {activeTab === 'report' && (
        <ReportTabPanel
          investigation={investigation}
          evidence={evidence}
          timeline={timeline}
          contradictions={contradictions}
          relationships={relationships}
        />
      )}

      <ConfirmDialog
        open={showDeleteCaseModal}
        title="Delete Investigation Case?"
        description={`This permanently deletes "${investigation.title}", all extracted events, relationships, contradictions, and private uploaded files.`}
        loading={deletingInv}
        onConfirm={() => void handleDeleteInvestigation()}
        onCancel={() => setShowDeleteCaseModal(false)}
      />

      <ConfirmDialog
        open={Boolean(deleteEvidenceTarget)}
        title="Delete Evidence File?"
        description={
          deleteEvidenceTarget
            ? `Remove "${deleteEvidenceTarget.original_filename}" from this investigation and delete its stored copy? Re-run Analysis afterward to refresh extracted results.`
            : ''
        }
        confirmLabel="Delete File"
        loading={deletingEvidence}
        onConfirm={() => void handleDeleteEvidence()}
        onCancel={() => setDeleteEvidenceTarget(null)}
      />
    </div>
  )
}
