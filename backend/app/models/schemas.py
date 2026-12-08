"""Pydantic v2 API request and response contracts."""

from datetime import date, datetime
from typing import Literal
import uuid
from pydantic import BaseModel, Field

from app.core.config import ResidencyRegion


LEGAL_DISCLAIMER = "AI output supports, but does not replace, professional legal judgment."


class DeviceSessionInfo(BaseModel):
    user_id: uuid.UUID
    role: str
    residency: ResidencyRegion
    mfa_verified: bool
    session_id: str
    device_fp_hash: str
    compliance_framework: str


class TimelineCaseItem(BaseModel):
    case_id: uuid.UUID
    case_number_mask: str
    case_title: str
    case_type: str
    court_name: str
    jurisdiction: str
    filed_date: date
    closed_date: date | None
    status: str
    outcome_category: str
    case_notes: str
    outcome_detail: str


class ConsultationItem(BaseModel):
    consultation_id: uuid.UUID
    case_id: uuid.UUID | None
    consulted_at: datetime
    duration_minutes: int
    notes: str
    advice_given: str


class DocumentListItem(BaseModel):
    document_id: uuid.UUID
    case_id: uuid.UUID
    doc_type: str
    title: str
    mime_type: str
    size_bytes: int
    uploaded_at: datetime
    view_only_url: str


class ClientProfileMasked(BaseModel):
    client_id: uuid.UUID
    client_code: str
    residency: ResidencyRegion
    filing_court: str
    full_name_masked: str
    contact_masked: str
    national_id_masked: str
    retention_until: datetime
    legal_hold: bool
    consent_active: bool


class ClientHistoryResponse(BaseModel):
    client: ClientProfileMasked
    cases: list[TimelineCaseItem]
    consultations: list[ConsultationItem]
    documents: list[DocumentListItem]
    watermark_text: str
    read_only: bool = True
    response_ms: float


class PiiRevealResponse(BaseModel):
    client_id: uuid.UUID
    field_name: Literal["full_name", "contact", "national_id"]
    revealed_value: str
    audited: bool = True
    watermark_text: str


class SimilarCaseStudyRequest(BaseModel):
    opt_in: bool = Field(
        default=False,
        description="Case-study module is OFF by default; must be explicitly True.",
    )
    focus_query: str | None = Field(default=None, max_length=500)
    source_filters: list[Literal["public_judgment", "licensed_db", "anonymized_internal"]] | None = None


class SimilarCaseStudyItem(BaseModel):
    case_study_id: uuid.UUID
    anonymized_title: str
    summary: str
    jurisdiction: str
    court: str
    year: int
    outcome: str
    relevance_reason: str
    similarity_score: float
    source_type: Literal["public_judgment", "licensed_db", "anonymized_internal"]
    neutral_citation: str
    source_url: str


class SimilarCaseStudiesResponse(BaseModel):
    source_case_id: uuid.UUID
    results: list[SimilarCaseStudyItem]
    anonymized_query_used: str
    disclaimer: str = LEGAL_DISCLAIMER
    response_ms: float


class AiAssistantRequest(BaseModel):
    question: str | None = Field(
        default=None,
        max_length=1000,
        description="Optional specific question; omit for full client history summary.",
    )
    case_id_filter: uuid.UUID | None = None


class CitedSource(BaseModel):
    record_id: str
    record_type: Literal["case", "consultation", "document_metadata"]
    label: str


class StructuredAiResponse(BaseModel):
    summary: str
    key_facts: list[str]
    timeline: list[str]
    outcome: str
    relevance: str
    confidence_note: str
    sources_used: list[CitedSource]
    disclaimer: str = LEGAL_DISCLAIMER
    pii_redacted_before_llm: bool = True
    vertex_region: str
    zero_data_retention: bool = True
    response_ms: float


class AdvisorAssignmentRequest(BaseModel):
    advisor_id: uuid.UUID
    client_id: uuid.UUID
    expires_at: datetime | None = None


class AdvisorAssignmentResponse(BaseModel):
    assignment_id: uuid.UUID
    advisor_id: uuid.UUID
    client_id: uuid.UUID
    is_active: bool
    assigned_at: datetime


class LegalPathwaysRequest(BaseModel):
    problem_description: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="Customer problem description (scrubbed before analysis).",
    )
    case_type_hint: str | None = Field(default=None, max_length=120)


class StatutePathwayItem(BaseModel):
    provision_id: str
    problem_category: str
    act_name: str
    sections: str
    filing_forum: str
    limitation_period: str
    why_it_applies: str
    pre_filing_steps: list[str]
    relevance_score: float
    official_source_url: str


class LegalPathwaysResponse(BaseModel):
    residency: ResidencyRegion
    sanitized_problem_summary: str
    recommended_pathways: list[StatutePathwayItem]
    disclaimer: str = LEGAL_DISCLAIMER
    pii_redacted: bool = True
    response_ms: float
