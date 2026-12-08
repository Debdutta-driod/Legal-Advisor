"""Grounded RAG Summary, Q&A & Statutory Filing Pathways endpoints."""

import time
import uuid
from fastapi import APIRouter, Depends, status

from app.core.audit import ImmutableAuditLogger, get_audit_logger
from app.core.rate_limit import enforce_standard_rate_limit
from app.core.rbac import require_advisor_read_only
from app.core.security import AuthenticatedPrincipal
from app.crypto.anonymizer import anonymize_text
from app.dependencies import ServiceContainer, get_container
from app.models.schemas import (
    LEGAL_DISCLAIMER,
    AiAssistantRequest,
    LegalPathwaysRequest,
    LegalPathwaysResponse,
    StatutePathwayItem,
    StructuredAiResponse,
)

router = APIRouter(prefix="/clients", tags=["AI Assistant (Grounded RAG & Filing Pathways)"])


@router.post(
    "/{client_id}/ai/summary",
    response_model=StructuredAiResponse,
    dependencies=[Depends(enforce_standard_rate_limit)],
)
async def summarize_or_ask_client_history(
    client_id: uuid.UUID,
    payload: AiAssistantRequest,
    principal: AuthenticatedPrincipal = Depends(require_advisor_read_only),
    container: ServiceContainer = Depends(get_container),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> StructuredAiResponse:
    history = container.history.get_decrypted_history(principal, client_id)
    response = container.rag.answer_from_history(
        history=history,
        region=history.client.residency,
        question=payload.question,
        case_id_filter=str(payload.case_id_filter) if payload.case_id_filter else None,
    )
    audit.record(
        principal=principal,
        action="AI_HISTORY_RAG",
        resource_type="ai_assistant",
        client_id=client_id,
        status_code=status.HTTP_200_OK,
    )
    return response


@router.post(
    "/{client_id}/ai/legal-pathways",
    response_model=LegalPathwaysResponse,
    dependencies=[Depends(enforce_standard_rate_limit)],
)
async def advise_customer_legal_pathways(
    client_id: uuid.UUID,
    payload: LegalPathwaysRequest,
    principal: AuthenticatedPrincipal = Depends(require_advisor_read_only),
    container: ServiceContainer = Depends(get_container),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> LegalPathwaysResponse:
    t0 = time.perf_counter()
    history = container.history.get_decrypted_history(principal, client_id)
    scrubbed = anonymize_text(
        payload.problem_description,
        known_names=[history.full_name],
        known_ids=[history.national_id],
    )
    matches = container.legal_guidance.advise_filing_pathways(
        problem_description=scrubbed.sanitized_text,
        residency=history.client.residency,
        case_type_hint=payload.case_type_hint,
    )

    audit.record(
        principal=principal,
        action="AI_LEGAL_PATHWAYS",
        resource_type="statutory_guidance",
        client_id=client_id,
        status_code=status.HTTP_200_OK,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    return LegalPathwaysResponse(
        residency=history.client.residency,
        sanitized_problem_summary=scrubbed.sanitized_text,
        recommended_pathways=[
            StatutePathwayItem(
                provision_id=stat.provision_id,
                problem_category=stat.problem_category,
                act_name=stat.act_name,
                sections=stat.sections,
                filing_forum=stat.filing_forum,
                limitation_period=stat.limitation_period,
                why_it_applies=stat.why_it_applies,
                pre_filing_steps=list(stat.pre_filing_steps),
                relevance_score=score,
                official_source_url=stat.official_source_url,
            )
            for stat, score in matches
        ],
        disclaimer=LEGAL_DISCLAIMER,
        pii_redacted=True,
        response_ms=elapsed_ms,
    )
