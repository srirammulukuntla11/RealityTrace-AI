import type {
  ContradictionItem,
  DashboardResponse,
  DeleteResponse,
  EventItem,
  EvidenceItem,
  EvidenceUploadResponse,
  GraphResponse,
  InvestigationSummary,
  ProcessResponse,
  RelationshipItem,
  TimelineResponse,
} from '../types/investigation'

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '') || 'http://localhost:8000'

export class ApiError extends Error {
  status?: number

  constructor(message: string, status?: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`
  const response = await fetch(url, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init?.headers ?? {}),
    },
  })

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`
    try {
      const errBody = (await response.json()) as { detail?: string }
      if (errBody?.detail) {
        detail = errBody.detail
      }
    } catch {
      // Ignore non-JSON error bodies
    }
    throw new ApiError(detail, response.status)
  }

  return (await response.json()) as T
}

export function getDashboard(): Promise<DashboardResponse> {
  return apiFetch<DashboardResponse>('/api/dashboard')
}

export function listInvestigations(): Promise<InvestigationSummary[]> {
  return apiFetch<InvestigationSummary[]>('/api/investigations')
}

export function getInvestigation(id: string): Promise<InvestigationSummary> {
  return apiFetch<InvestigationSummary>(`/api/investigations/${encodeURIComponent(id)}`)
}

export function createInvestigation(payload: {
  title: string
  description: string
}): Promise<InvestigationSummary> {
  return apiFetch<InvestigationSummary>('/api/investigations', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function loadSampleDemoInvestigation(): Promise<InvestigationSummary> {
  return apiFetch<InvestigationSummary>('/api/investigations/demo', {
    method: 'POST',
  })
}

export function deleteInvestigation(id: string): Promise<DeleteResponse> {
  return apiFetch<DeleteResponse>(`/api/investigations/${encodeURIComponent(id)}`, {
    method: 'DELETE',
  })
}

export function listEvidence(investigationId: string): Promise<EvidenceItem[]> {
  return apiFetch<EvidenceItem[]>(
    `/api/investigations/${encodeURIComponent(investigationId)}/evidence`,
  )
}

export function uploadEvidence(
  investigationId: string,
  files: File[],
): Promise<EvidenceUploadResponse> {
  const formData = new FormData()
  for (const file of files) {
    formData.append('files', file)
  }
  return apiFetch<EvidenceUploadResponse>(
    `/api/investigations/${encodeURIComponent(investigationId)}/evidence`,
    {
      method: 'POST',
      body: formData,
    },
  )
}

export function getEvidenceDetail(
  investigationId: string,
  evidenceId: string,
): Promise<EvidenceItem> {
  return apiFetch<EvidenceItem>(
    `/api/investigations/${encodeURIComponent(investigationId)}/evidence/${encodeURIComponent(evidenceId)}`,
  )
}

export function deleteEvidenceItem(
  investigationId: string,
  evidenceId: string,
): Promise<DeleteResponse> {
  return apiFetch<DeleteResponse>(
    `/api/investigations/${encodeURIComponent(investigationId)}/evidence/${encodeURIComponent(evidenceId)}`,
    { method: 'DELETE' },
  )
}

export function getEvidenceContentUrl(investigationId: string, evidenceId: string): string {
  return `${API_BASE_URL}/api/investigations/${encodeURIComponent(investigationId)}/evidence/${encodeURIComponent(evidenceId)}/content`
}

export function processInvestigation(
  investigationId: string,
  force = false,
): Promise<ProcessResponse> {
  return apiFetch<ProcessResponse>(
    `/api/investigations/${encodeURIComponent(investigationId)}/process?force=${force ? 'true' : 'false'}`,
    { method: 'POST' },
  )
}

export function listEvents(investigationId: string, evidenceId?: string): Promise<EventItem[]> {
  const qs = evidenceId ? `?evidence_id=${encodeURIComponent(evidenceId)}` : ''
  return apiFetch<EventItem[]>(
    `/api/investigations/${encodeURIComponent(investigationId)}/events${qs}`,
  )
}

export function updateEvent(
  investigationId: string,
  eventId: string,
  payload: {
    description?: string
    original_timestamp?: string
    timestamp_precision?: 'exact' | 'approximate' | 'date_only' | 'unknown'
    uncertainty_notes?: string[]
  },
): Promise<EventItem> {
  return apiFetch<EventItem>(
    `/api/investigations/${encodeURIComponent(investigationId)}/events/${encodeURIComponent(eventId)}`,
    {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    },
  )
}

export function listRelationships(
  investigationId: string,
  entityId?: string,
): Promise<RelationshipItem[]> {
  const qs = entityId ? `?entity_id=${encodeURIComponent(entityId)}` : ''
  return apiFetch<RelationshipItem[]>(
    `/api/investigations/${encodeURIComponent(investigationId)}/relationships${qs}`,
  )
}

export function listContradictions(investigationId: string): Promise<ContradictionItem[]> {
  return apiFetch<ContradictionItem[]>(
    `/api/investigations/${encodeURIComponent(investigationId)}/contradictions`,
  )
}

export function reviewContradiction(
  investigationId: string,
  contradictionId: string,
  payload: {
    status: 'unreviewed' | 'confirmed' | 'dismissed'
    reviewer_note?: string
  },
): Promise<ContradictionItem> {
  return apiFetch<ContradictionItem>(
    `/api/investigations/${encodeURIComponent(investigationId)}/contradictions/${encodeURIComponent(contradictionId)}`,
    {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    },
  )
}

export function getTimeline(investigationId: string): Promise<TimelineResponse> {
  return apiFetch<TimelineResponse>(
    `/api/investigations/${encodeURIComponent(investigationId)}/timeline`,
  )
}

export function getGraph(investigationId: string): Promise<GraphResponse> {
  return apiFetch<GraphResponse>(
    `/api/investigations/${encodeURIComponent(investigationId)}/graph`,
  )
}

export function getReportPdfUrl(investigationId: string): string {
  return `${API_BASE_URL}/api/investigations/${encodeURIComponent(investigationId)}/report`
}

export function getInventoryCsvUrl(investigationId: string): string {
  return `${API_BASE_URL}/api/investigations/${encodeURIComponent(investigationId)}/report/inventory.csv`
}

export { API_BASE_URL }
