"""Grounded RAG Summary & Q&A endpoints over the shown client history."""

import uuid
from fastapi import APIRouter, Depends, status

from app.core.audit import ImmutableAuditLogger, get_audit_logger
from app.core.rate_limit import enforce_standard_rate_limit
from app.core.rbac import require_advisor_read_only
from app.core.security import AuthenticatedPrincipal
from app.dependencies import ServiceContainer, get_container
from app.models.schemas import AiAssistantRequest, StructuredAiResponse

router = APIRouter(prefix="/clients", tags=["AI Assistant (Grounded RAG)"])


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
