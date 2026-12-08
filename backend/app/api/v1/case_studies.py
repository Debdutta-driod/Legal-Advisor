"""OFF-by-default Similar Case Studies search endpoint."""

import time
import uuid
from fastapi import APIRouter, Depends, status

from app.core.audit import ImmutableAuditLogger, get_audit_logger
from app.core.rate_limit import enforce_case_study_rate_limit
from app.core.rbac import require_advisor_only
from app.core.security import AuthenticatedPrincipal
from app.dependencies import ServiceContainer, get_container
from app.models.schemas import (
    LEGAL_DISCLAIMER,
    SimilarCaseStudiesResponse,
    SimilarCaseStudyItem,
    SimilarCaseStudyRequest,
)

router = APIRouter(prefix="/cases", tags=["Similar Case Studies (Opt-In)"])


@router.post(
    "/{case_id}/similar-cases",
    response_model=SimilarCaseStudiesResponse,
    dependencies=[Depends(enforce_case_study_rate_limit)],
)
async def find_similar_case_studies(
    case_id: uuid.UUID,
    payload: SimilarCaseStudyRequest,
    principal: AuthenticatedPrincipal = Depends(require_advisor_only),
    container: ServiceContainer = Depends(get_container),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> SimilarCaseStudiesResponse:
    t0 = time.perf_counter()
    client, _, case_context = container.history.get_case_for_advisor(principal, case_id)

    anonymized_query, matches = container.case_studies.search_top_5(
        opt_in=payload.opt_in,
        case_context=case_context,
        focus_query=payload.focus_query,
        source_filters=payload.source_filters,
    )

    audit.record(
        principal=principal,
        action="SEARCH_CASE_STUDIES",
        resource_type="case_study_corpus",
        client_id=client.client_id,
        resource_id=str(case_id),
        status_code=status.HTTP_200_OK,
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    return SimilarCaseStudiesResponse(
        source_case_id=case_id,
        results=[
            SimilarCaseStudyItem(
                case_study_id=rec.case_study_id,
                anonymized_title=rec.anonymized_title,
                summary=rec.anonymized_summary,
                jurisdiction=rec.jurisdiction,
                court=rec.court,
                year=rec.decision_year,
                outcome=rec.outcome,
                relevance_reason=reason,
                similarity_score=score,
                source_type=rec.source_type,
                neutral_citation=rec.neutral_citation,
                source_url=rec.source_url,
            )
            for rec, score, reason in matches
        ],
        anonymized_query_used=anonymized_query,
        disclaimer=LEGAL_DISCLAIMER,
        response_ms=elapsed_ms,
    )
