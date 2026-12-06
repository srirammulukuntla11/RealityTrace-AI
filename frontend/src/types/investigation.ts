export interface DashboardStats {
  total_investigations: number;
  total_evidence: number;
  total_events: number;
  total_contradictions: number;
  evidence_by_type: Record<string, number>;
  investigations_by_status: Record<string, number>;
}

export interface InvestigationSummary {
  id: string;
  title: string;
  description: string;
  status: string;
  evidence_count: number;
  event_count: number;
  contradiction_count: number;
  created_at: string;
  updated_at: string;
}

export interface ActivityItem {
  id: string;
  investigation_id: string;
  investigation_title: string | null;
  item_type: string;
  label: string;
  status: string;
  timestamp: string;
}

export interface DashboardResponse {
  stats: DashboardStats;
  recent_investigations: InvestigationSummary[];
  recent_activity: ActivityItem[];
}

export interface StagedEvidenceFile {
  id: string;
  file: File;
  extension: string;
  valid: boolean;
  error?: string;
}

export interface EvidenceItem {
  id: string;
  investigation_id: string;
  original_filename: string;
  file_type: string;
  mime_type: string;
  file_size: number;
  sha256: string;
  extracted_text: string | null;
  extraction_method: string | null;
  extraction_status: string;
  extraction_error: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface EvidenceUploadError {
  filename: string;
  detail: string;
}

export interface EvidenceUploadResponse {
  uploaded: EvidenceItem[];
  errors: EvidenceUploadError[];
}

export interface DeleteResponse {
  deleted: boolean;
  id: string;
  detail: string;
}

export interface EvidenceProcessOutcome {
  evidence_id: string;
  filename: string;
  status: string;
  extraction_method: string | null;
  char_count: number;
  error: string | null;
}

export interface ProcessResponse {
  investigation_id: string;
  status: string;
  total_evidence: number;
  processed_count: number;
  skipped_count: number;
  failed_count: number;
  events_generated: number;
  relationships_generated: number;
  contradictions_detected: number;
  results: EvidenceProcessOutcome[];
  message: string;
}

export interface ExtractedTimestampMeta {
  original_timestamp: string;
  normalized_timestamp: string | null;
  precision: 'exact' | 'approximate' | 'date_only' | 'unknown';
  timezone: string | null;
  uncertainty_notes: string[];
}

export interface EventEntities {
  people: string[];
  organizations: string[];
  locations: string[];
  dates: string[];
  identifiers: string[];
}

export interface EventItem {
  id: string;
  investigation_id: string;
  description: string;
  normalized_timestamp: string | null;
  original_timestamp: string | null;
  timestamp_precision: 'exact' | 'approximate' | 'date_only' | 'unknown';
  timezone: string | null;
  source_evidence_ids: string[];
  source_filenames: string[];
  entities: EventEntities;
  locations: string[];
  numeric_claims: string[];
  extraction_method: string;
  confidence: number;
  uncertainty_notes: string[];
  source_excerpt: string;
  manually_edited: boolean;
  created_at: string;
}

export interface RelationshipItem {
  id: string;
  investigation_id: string;
  source_type: string;
  source_id: string;
  target_type: string;
  target_id: string;
  relationship_type: string;
  explanation: string;
  confidence: number;
  signals: string[];
  created_at: string;
}

export interface ContradictionItem {
  id: string;
  investigation_id: string;
  contradiction_type: string;
  description: string;
  reason: string;
  supporting_evidence_ids: string[];
  supporting_filenames: string[];
  event_ids: string[];
  conflicting_values: string[];
  review_priority: 'high' | 'medium' | 'low';
  confidence: number;
  status: 'unreviewed' | 'confirmed' | 'dismissed';
  reviewer_note: string | null;
  created_at: string;
}

export interface TimelineEventItem {
  id: string;
  description: string;
  normalized_timestamp: string | null;
  original_timestamp: string | null;
  timestamp_precision: 'exact' | 'approximate' | 'date_only' | 'unknown';
  timezone: string | null;
  source_evidence_ids: string[];
  source_filenames: string[];
  entities: EventEntities;
  locations: string[];
  extraction_method: string;
  confidence: number;
  uncertainty_notes: string[];
  has_conflict: boolean;
  conflict_ids: string[];
}

export interface TimelineResponse {
  investigation_id: string;
  total_events: number;
  ordered_count: number;
  unknown_count: number;
  conflict_event_count: number;
  date_range_start: string | null;
  date_range_end: string | null;
  ordered_events: TimelineEventItem[];
  unknown_time_events: TimelineEventItem[];
}

export interface GraphNodePayload {
  id: string;
  node_type: 'evidence' | 'event' | 'entity' | 'location';
  label: string;
  position: { x: number; y: number };
  data: Record<string, unknown>;
}

export interface GraphEdgePayload {
  id: string;
  source: string;
  target: string;
  edge_type: string;
  label: string;
  explanation: string;
  confidence: number | null;
}

export interface GraphResponse {
  investigation_id: string;
  node_count: number;
  edge_count: number;
  nodes: GraphNodePayload[];
  edges: GraphEdgePayload[];
}
