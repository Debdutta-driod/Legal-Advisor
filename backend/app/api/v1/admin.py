"""Admin endpoints: Advisor assignments, crypto-shredding, and immutable audit log inspection.
Admins CANNOT read decrypted client data or unwrap DEKs."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.audit import AuditEntry, ImmutableAuditLogger, get_audit_logger
from app.core.rbac import require_admin_only
from app.core.security import AuthenticatedPrincipal
from app.crypto.envelope import EnvelopeEncryptionService
from app.dependencies import ServiceContainer, get_container
from app.models.schemas import AdvisorAssignmentRequest, AdvisorAssignmentResponse

router = APIRouter(prefix="/admin", tags=["Administration & Audit (No Client PII)"])


@router.post("/assignments", response_model=AdvisorAssignmentResponse, status_code=status.HTTP_201_CREATED)
async def assign_advisor_to_client(
    payload: AdvisorAssignmentRequest,
    principal: AuthenticatedPrincipal = Depends(require_admin_only),
    container: ServiceContainer = Depends(get_container),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> AdvisorAssignmentResponse:
    client = container.repo.clients.get(payload.client_id)
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
    if client.residency != principal.residency:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-region assignment prohibited by data residency",
        )
    rec = container.repo.create_assignment(
        advisor_id=payload.advisor_id,
        client_id=payload.client_id,
        admin_id=principal.user_id,
        expires_at=payload.expires_at,
    )
    audit.record(
        principal=principal,
        action="ASSIGN_ADVISOR",
        resource_type="advisor_client_assignment",
        client_id=payload.client_id,
        resource_id=str(rec.assignment_id),
        status_code=status.HTTP_201_CREATED,
    )
    return AdvisorAssignmentResponse(
        assignment_id=rec.assignment_id,
        advisor_id=rec.advisor_id,
        client_id=rec.client_id,
        is_active=rec.is_active,
        assigned_at=rec.assigned_at,
    )


@router.post("/clients/{client_id}/crypto-shred", status_code=status.HTTP_200_OK)
async def crypto_shred_client_data(
    client_id: uuid.UUID,
    principal: AuthenticatedPrincipal = Depends(require_admin_only),
    container: ServiceContainer = Depends(get_container),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> dict:
    client = container.repo.clients.get(client_id)
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
    if client.legal_hold:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot erase client data while legal_hold is active",
        )
    key_rec = container.repo.keys.get(client_id)
    if not key_rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client key not found")

    container.repo.keys[client_id] = EnvelopeEncryptionService.crypto_shred(key_rec)
    audit.record(
        principal=principal,
        action="CRYPTO_SHRED_CLIENT",
        resource_type="client_encryption_key",
        client_id=client_id,
        status_code=status.HTTP_200_OK,
    )
    return {"client_id": str(client_id), "status": "crypto_shredded"}


@router.get("/audit-logs")
async def list_regional_audit_logs(
    principal: AuthenticatedPrincipal = Depends(require_admin_only),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> dict:
    entries: list[AuditEntry] = audit.list_entries(residency=principal.residency)
    return {
        "residency": principal.residency.value,
        "hash_chain_valid": audit.verify_chain(),
        "count": len(entries),
        "entries": [e.__dict__ for e in entries],
    }
