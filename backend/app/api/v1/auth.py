"""Auth session inspection, device logging, and explicit logout revocation."""

from fastapi import APIRouter, Depends, status

from app.core.audit import ImmutableAuditLogger, get_audit_logger
from app.core.config import Settings, get_settings
from app.core.residency import resolve_residency
from app.core.security import (
    AuthenticatedPrincipal,
    SessionStore,
    get_current_principal,
    get_session_store,
)
from app.models.schemas import DeviceSessionInfo

router = APIRouter(prefix="/auth", tags=["Authentication & Device Sessions"])


@router.get("/session", response_model=DeviceSessionInfo)
async def get_session_info(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    settings: Settings = Depends(get_settings),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> DeviceSessionInfo:
    res = resolve_residency(principal.residency, settings)
    audit.record(
        principal=principal,
        action="AUTH_SESSION_CHECK",
        resource_type="session",
        resource_id=principal.session_id,
        status_code=status.HTTP_200_OK,
    )
    return DeviceSessionInfo(
        user_id=principal.user_id,
        role=principal.role,
        residency=principal.residency,
        mfa_verified=principal.mfa_verified,
        session_id=principal.session_id,
        device_fp_hash=principal.device_fp_hash,
        compliance_framework=res.compliance_framework,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout_session(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    session_store: SessionStore = Depends(get_session_store),
    audit: ImmutableAuditLogger = Depends(get_audit_logger),
) -> None:
    await session_store.revoke(principal.session_id)
    audit.record(
        principal=principal,
        action="AUTH_LOGOUT",
        resource_type="session",
        resource_id=principal.session_id,
        status_code=status.HTTP_204_NO_CONTENT,
    )
