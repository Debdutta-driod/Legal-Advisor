export type ResidencyRegion = 'IN' | 'EU' | 'US';

export interface ClientProfileMasked {
  client_id: string;
  client_code: string;
  residency: ResidencyRegion;
  filing_court: string;
  full_name_masked: string;
  contact_masked: string;
  national_id_masked: string;
  retention_until: string;
  legal_hold: boolean;
  consent_active: boolean;
}

export interface TimelineCaseItem {
  case_id: string;
  case_number_mask: string;
  case_title: string;
  case_type: string;
  court_name: string;
  jurisdiction: string;
  filed_date: string;
  closed_date: string | null;
  status: string;
  outcome_category: string;
  case_notes: string;
  outcome_detail: string;
}

export interface ConsultationItem {
  consultation_id: string;
  case_id: string | null;
  consulted_at: string;
  duration_minutes: number;
  notes: string;
  advice_given: string;
}

export interface DocumentListItem {
  document_id: string;
  case_id: string;
  doc_type: string;
  title: string;
  mime_type: string;
  size_bytes: number;
  uploaded_at: string;
  view_only_url: string;
}

export interface ClientHistoryResponse {
  client: ClientProfileMasked;
  cases: TimelineCaseItem[];
  consultations: ConsultationItem[];
  documents: DocumentListItem[];
  watermark_text: string;
  read_only: boolean;
  response_ms: number;
}

export interface CitedSource {
  record_id: string;
  record_type: 'case' | 'consultation' | 'document_metadata';
  label: string;
}

export interface StructuredAiResponse {
  summary: string;
  key_facts: string[];
  timeline: string[];
  outcome: string;
  relevance: string;
  confidence_note: string;
  sources_used: CitedSource[];
  disclaimer: string;
  pii_redacted_before_llm: boolean;
  vertex_region: string;
  zero_data_retention: boolean;
  response_ms: number;
}

export interface SimilarCaseStudyItem {
  case_study_id: string;
  anonymized_title: string;
  summary: string;
  jurisdiction: string;
  court: string;
  year: number;
  outcome: string;
  relevance_reason: string;
  similarity_score: number;
  source_type: 'public_judgment' | 'licensed_db' | 'anonymized_internal';
  neutral_citation: string;
  source_url: string;
}

export interface SimilarCaseStudiesResponse {
  source_case_id: string;
  results: SimilarCaseStudyItem[];
  anonymized_query_used: string;
  disclaimer: string;
  response_ms: number;
}

export interface StatutePathwayItem {
  provision_id: string;
  problem_category: string;
  act_name: string;
  sections: string;
  filing_forum: string;
  limitation_period: string;
  why_it_applies: string;
  pre_filing_steps: string[];
  relevance_score: number;
  official_source_url: string;
}

export interface LegalPathwaysResponse {
  residency: ResidencyRegion;
  sanitized_problem_summary: string;
  recommended_pathways: StatutePathwayItem[];
  disclaimer: string;
  pii_redacted: boolean;
  response_ms: number;
}
