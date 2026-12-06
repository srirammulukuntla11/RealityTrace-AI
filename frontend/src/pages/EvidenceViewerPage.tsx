import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, ExternalLink, FileText, Image as ImageIcon, ShieldCheck } from 'lucide-react'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/StateViews'
import {
  getEvidenceContentUrl,
  getEvidenceDetail,
  listEvents,
  listRelationships,
} from '../services/api'
import type {
  EventItem,
  EvidenceItem,
  ExtractedTimestampMeta,
  RelationshipItem,
} from '../types/investigation'
import { formatBytes, formatDateTime } from '../utils/format'

export function EvidenceViewerPage() {
  const { id, evidenceId } = useParams<{ id: string; evidenceId: string }>()
  const [item, setItem] = useState<EvidenceItem | null>(null)
  const [events, setEvents] = useState<EventItem[]>([])
  const [relationships, setRelationships] = useState<RelationshipItem[]>([])
  const [rawTextPreview, setRawTextPreview] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadEvidence = useCallback(async () => {
    if (!id || !evidenceId) {
      setError('Invalid evidence route.')
      setLoading(false)
      return
    }
    setLoading(true)
    setError(null)
    try {
      const [detail, associatedEvents, related] = await Promise.all([
        getEvidenceDetail(id, evidenceId),
        listEvents(id, evidenceId),
        listRelationships(id, evidenceId),
      ])
      setItem(detail)
      setEvents(associatedEvents)
      setRelationships(related)
      document.title = `${detail.original_filename} · RealityTrace AI`

      if (detail.file_type === 'txt') {
        const resp = await fetch(getEvidenceContentUrl(id, evidenceId))
        if (resp.ok) {
          setRawTextPreview(await resp.text())
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load evidence details.')
    } finally {
      setLoading(false)
    }
  }, [id, evidenceId])

  useEffect(() => {
    void loadEvidence()
  }, [loadEvidence])

  if (loading) {
    return <LoadingState label="Loading evidence record..." />
  }

  if (error || !item || !id || !evidenceId) {
    return (
      <div className="space-y-4">
        <Link
          to={id ? `/investigations/${id}` : '/investigations'}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-800"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Investigation
        </Link>
        <ErrorState
          title="Evidence Item Unavailable"
          message={error ?? 'Evidence record not found.'}
          onRetry={() => void loadEvidence()}
        />
      </div>
    )
  }

  const contentUrl = getEvidenceContentUrl(id, evidenceId)
  const isImage = ['jpg', 'jpeg', 'png'].includes(item.file_type)
  const isPdf = item.file_type === 'pdf'
  const extractedTimestamps = Array.isArray(item.metadata?.extracted_timestamps)
    ? (item.metadata.extracted_timestamps as ExtractedTimestampMeta[])
    : []
  const extractedEntities = (item.metadata?.extracted_entities ?? {}) as {
    people?: string[]
    organizations?: string[]
    locations?: string[]
    identifiers?: string[]
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="space-y-2">
          <Link
            to={`/investigations/${id}`}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-800"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Investigation Workspace
          </Link>
          <div className="flex flex-wrap items-center gap-3">
            {isImage ? (
              <ImageIcon className="w-5 h-5 text-violet-600" />
            ) : (
              <FileText className="w-5 h-5 text-blue-600" />
            )}
            <h1 className="text-2xl font-bold text-slate-900">{item.original_filename}</h1>
            <StatusBadge status={item.extraction_status} />
          </div>
        </div>

        <a
          href={contentUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-medium bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 transition-colors self-start shadow-sm"
        >
          <ExternalLink className="w-3.5 h-3.5" />
          Open Original Source
        </a>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Evidence Metadata
            </h2>
            <dl className="space-y-2.5 text-xs">
              <div className="flex justify-between gap-2 py-1.5 border-b border-slate-100">
                <dt className="text-slate-500">File Type</dt>
                <dd className="uppercase font-mono text-slate-800 font-medium">{item.file_type}</dd>
              </div>
              <div className="flex justify-between gap-2 py-1.5 border-b border-slate-100">
                <dt className="text-slate-500">MIME Type</dt>
                <dd className="font-mono text-slate-700">{item.mime_type}</dd>
              </div>
              <div className="flex justify-between gap-2 py-1.5 border-b border-slate-100">
                <dt className="text-slate-500">Size</dt>
                <dd className="text-slate-700 font-medium">{formatBytes(item.file_size)}</dd>
              </div>
              <div className="flex justify-between gap-2 py-1.5 border-b border-slate-100">
                <dt className="text-slate-500">Extraction Method</dt>
                <dd className="text-slate-700">{item.extraction_method ?? 'Pending'}</dd>
              </div>
              <div className="flex justify-between gap-2 py-1.5 border-b border-slate-100">
                <dt className="text-slate-500">Uploaded</dt>
                <dd className="text-slate-700">{formatDateTime(item.created_at)}</dd>
              </div>
              <div className="pt-1">
                <dt className="text-slate-500 mb-1">SHA-256 Digest</dt>
                <dd className="font-mono text-[11px] text-slate-600 break-all bg-slate-50 p-2 rounded-lg border border-slate-200">
                  {item.sha256}
                </dd>
              </div>
            </dl>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Extracted Entities
            </h2>
            {(['people', 'organizations', 'locations', 'identifiers'] as const).every(
              (k) => !(extractedEntities[k]?.length),
            ) ? (
              <p className="text-xs text-slate-400">No named entities extracted yet.</p>
            ) : (
              <div className="space-y-2.5 text-xs">
                {(['people', 'organizations', 'locations', 'identifiers'] as const).map((cat) => {
                  const vals = extractedEntities[cat] ?? []
                  if (vals.length === 0) return null
                  return (
                    <div key={cat}>
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
                        {cat}
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {vals.map((v) => (
                          <span
                            key={v}
                            className="px-2 py-0.5 rounded-md bg-slate-100 border border-slate-200 text-slate-700 font-medium"
                          >
                            {v}
                          </span>
                        ))}
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 flex items-start gap-2.5 text-xs text-emerald-800">
            <ShieldCheck className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
            <span>
              Served through backend-controlled streaming with{' '}
              <code className="font-mono text-emerald-900">nosniff</code> headers. No public file URLs are exposed.
            </span>
          </div>
        </div>

        <div className="lg:col-span-2 space-y-6">
          <div className="rounded-xl border border-slate-200 bg-white overflow-hidden shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <div className="px-5 py-3 border-b border-slate-200 bg-slate-50/70">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-600">
                Original Source Preview
              </h2>
            </div>
            <div className="p-4 bg-slate-50">
              {isImage && (
                <img
                  src={contentUrl}
                  alt={item.original_filename}
                  className="max-h-[460px] mx-auto rounded-lg border border-slate-200 bg-white object-contain"
                />
              )}
              {isPdf && (
                <iframe
                  src={contentUrl}
                  title={item.original_filename}
                  className="w-full h-[460px] rounded-lg border border-slate-200 bg-white"
                />
              )}
              {item.file_type === 'txt' && (
                <pre className="text-xs font-mono text-slate-800 whitespace-pre-wrap max-h-[460px] overflow-y-auto p-4 rounded-lg bg-white border border-slate-200">
                  {rawTextPreview ?? 'Unable to load text preview.'}
                </pre>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Extracted Text &amp; Intelligence
            </h2>
            {item.extraction_error && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {item.extraction_error}
              </div>
            )}
            {item.extracted_text ? (
              <pre className="text-xs text-slate-800 whitespace-pre-wrap font-mono bg-slate-50 p-4 rounded-lg border border-slate-200 max-h-80 overflow-y-auto">
                {item.extracted_text}
              </pre>
            ) : (
              <EmptyState
                title="Extraction not run yet"
                description="Run Analysis from the investigation workspace to extract text, timestamps, entities, and structured events."
              />
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Extracted Timestamps ({extractedTimestamps.length})
              </h2>
              {extractedTimestamps.length === 0 ? (
                <p className="text-xs text-slate-400">No timestamps detected in this file.</p>
              ) : (
                <ul className="space-y-2 text-xs">
                  {extractedTimestamps.map((ts, idx) => (
                    <li
                      key={`${ts.original_timestamp}-${idx}`}
                      className="rounded-lg bg-slate-50 border border-slate-200 p-2.5 space-y-1"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-800">{ts.original_timestamp}</span>
                        <StatusBadge status={ts.precision} />
                      </div>
                      <p className="font-mono text-[11px] text-slate-500">
                        Normalized: {ts.normalized_timestamp ?? 'Not invented (unknown date)'}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Associated Events ({events.length})
              </h2>
              {events.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No structured events extracted from this file yet.
                </p>
              ) : (
                <ul className="space-y-2 text-xs">
                  {events.map((ev) => (
                    <li
                      key={ev.id}
                      className="rounded-lg bg-slate-50 border border-slate-200 p-2.5 space-y-1"
                    >
                      <p className="text-slate-800 font-medium">{ev.description}</p>
                      <div className="flex items-center justify-between text-[11px] text-slate-500">
                        <span className="font-mono">
                          {ev.normalized_timestamp ?? ev.original_timestamp ?? 'Unknown time'}
                        </span>
                        <span>{Math.round(ev.confidence * 100)}% conf</span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Correlated Evidence ({relationships.length})
            </h2>
            {relationships.length === 0 ? (
              <p className="text-xs text-slate-400">
                No correlated documents detected for this evidence item yet.
              </p>
            ) : (
              <ul className="space-y-2 text-xs">
                {relationships.map((rel) => {
                  const otherId = rel.source_id === evidenceId ? rel.target_id : rel.source_id
                  return (
                    <li
                      key={rel.id}
                      className="rounded-lg bg-slate-50 border border-slate-200 p-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2"
                    >
                      <div className="space-y-1">
                        <p className="text-slate-800">{rel.explanation}</p>
                        <p className="text-[11px] text-slate-500">
                          Confidence: {Math.round(rel.confidence * 100)}%
                        </p>
                      </div>
                      <Link
                        to={`/investigations/${id}/evidence/${otherId}`}
                        className="text-xs font-semibold text-blue-600 hover:text-blue-700 shrink-0"
                      >
                        Inspect Related →
                      </Link>
                    </li>
                  )
                })}
              </ul>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
