"""Read-only Client History, Single-Document View, and Audited PII Reveal endpoints."""

from datetime import date, datetime, timezone
import json
import time
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.core.audit import ImmutableAuditLogger, get_audit_logger
from app.core.rate_limit import enforce_standard_rate_limit
from app.core.rbac import require_advisor_read_only
from app.core.security import AuthenticatedPrincipal
from app.crypto.anonymizer import mask_sensitive_value
from app.dependencies import ServiceContainer, get_container
from app.models.schemas import (
    ClientHistoryResponse,
    ClientProfileMasked,
    ConsultationItem,
    DocumentListItem,
    PiiRevealResponse,
    TimelineCaseItem,
)

router = APIRouter(prefix="/clients", tags=["Client History (Read-Only)"])


def _build_watermark(principal: AuthenticatedPrincipal) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"CONFIDENTIAL READ-ONLY | {principal.email} | SID:{principal.session_id[:8]} | {ts}"


@router.get(
    "/{client_id}/history",
    response_model=ClientHistoryResponse,
    dependencies=[Depends(enforce_standard_rate_limit)],
)
async def get_client_history(
    client_id: uuid.UUID,
    q: str | None = Query(default=None, max_length=200),
    case_type: str | None = Query(default=None),
    outcome: str | None = Query(default=None),
    case_status: str | None = Query(default=None, alias="status"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    principal: AuthenticatedPrincipal = Depends(require_advisor_read_only),
    container: ServiceContainer = Depends(get_container),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> ClientHistoryResponse:
    t0 = time.perf_counter()
    try:
        decrypted = container.history.get_decrypted_history(
            principal=principal,
            client_id=client_id,
            q=q,
            case_type=case_type,
            outcome=outcome,
            case_status=case_status,
            date_from=date_from,
            date_to=date_to,
        )
    except HTTPException as exc:
        audit.record(
            principal=principal,
            action="VIEW_HISTORY_DENIED",
            resource_type="client_history",
            client_id=client_id,
            status_code=exc.status_code,
        )
        raise

    audit.record(
        principal=principal,
        action="VIEW_HISTORY",
        resource_type="client_history",
        client_id=client_id,
        status_code=status.HTTP_200_OK,
    )

    contact_masked = mask_sensitive_value(decrypted.contact_json.get("phone", ""), 4)
    profile = ClientProfileMasked(
        client_id=decrypted.client.client_id,
        client_code=decrypted.client.client_code,
        residency=decrypted.client.residency,
        filing_court=decrypted.client.filing_court,
        full_name_masked=mask_sensitive_value(decrypted.full_name, 3),
        contact_masked=contact_masked,
        national_id_masked=mask_sensitive_value(decrypted.national_id, 4),
        retention_until=decrypted.client.retention_until,
        legal_hold=decrypted.client.legal_hold,
        consent_active=decrypted.client.consent_active,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    return ClientHistoryResponse(
        client=profile,
        cases=[TimelineCaseItem(**c) for c in decrypted.cases],
        consultations=[ConsultationItem(**c) for c in decrypted.consultations],
        documents=[
            DocumentListItem(
                document_id=d["document_id"],
                case_id=d["case_id"],
                doc_type=d["doc_type"],
                title=d["title"],
                mime_type=d["mime_type"],
                size_bytes=d["size_bytes"],
                uploaded_at=d["uploaded_at"],
                view_only_url=d["view_only_url"],
            )
            for d in decrypted.documents
        ],
        watermark_text=_build_watermark(principal),
        read_only=True,
        response_ms=elapsed_ms,
    )


@router.get(
    "/{client_id}/reveal",
    response_model=PiiRevealResponse,
    dependencies=[Depends(enforce_standard_rate_limit)],
)
async def reveal_client_pii_field(
    client_id: uuid.UUID,
    field: Literal["full_name", "contact", "national_id"],
    principal: AuthenticatedPrincipal = Depends(require_advisor_read_only),
    container: ServiceContainer = Depends(get_container),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> PiiRevealResponse:
    value = container.history.reveal_single_pii_field(principal, client_id, field)
    if field == "contact":
        parsed = json.loads(value)
        value = f"{parsed.get('email', '')} | {parsed.get('phone', '')}"

    audit.record(
        principal=principal,
        action="REVEAL_PII",
        resource_type=f"client.{field}",
        client_id=client_id,
        resource_id=field,
        status_code=status.HTTP_200_OK,
    )
    return PiiRevealResponse(
        client_id=client_id,
        field_name=field,
        revealed_value=value,
        audited=True,
        watermark_text=_build_watermark(principal),
    )


@router.get(
    "/{client_id}/documents/{document_id}/view",
    dependencies=[Depends(enforce_standard_rate_limit)],
)
async def view_single_document(
    client_id: uuid.UUID,
    document_id: uuid.UUID,
    principal: AuthenticatedPrincipal = Depends(require_advisor_read_only),
    container: ServiceContainer = Depends(get_container),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> Response:
    history = container.history.get_decrypted_history(principal, client_id)
    target = next((d for d in history.documents if d["document_id"] == document_id), None)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    key_rec = container.repo.keys[client_id]
    raw_bytes = container.storage.stream_single_document_decrypted(
        key_record=key_rec,
        bucket=target["gcs_bucket"],
        object_path=target["gcs_object_path"],
        expected_residency=history.client.residency,
    )
    audit.record(
        principal=principal,
        action="VIEW_DOCUMENT",
        resource_type="client_document",
        client_id=client_id,
        resource_id=str(document_id),
        status_code=status.HTTP_200_OK,
    )
    return Response(
        content=raw_bytes,
        media_type=target["mime_type"],
        headers={
            "Content-Disposition": "inline",
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "X-Content-Type-Options": "nosniff",
            "X-Read-Only-Watermark": _build_watermark(principal),
        },
    )


@router.get("/{client_id}/export")
@router.post("/{client_id}/export")
async def block_bulk_export(
    client_id: uuid.UUID,
    principal: AuthenticatedPrincipal = Depends(require_advisor_read_only),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> None:
    audit.record(
        principal=principal,
        action="BULK_EXPORT_DENIED",
        resource_type="client_export",
        client_id=client_id,
        status_code=status.HTTP_403_FORBIDDEN,
    )
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Bulk download and export of client records are strictly prohibited",
    )
