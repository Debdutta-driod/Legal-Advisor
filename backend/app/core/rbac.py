"""Role-Based Access Control (RBAC) & Read-Only Least-Privilege Guards."""

from fastapi import Depends, HTTPException, Request, status

from app.core.security import AuthenticatedPrincipal, UserRole, get_current_principal


def require_advisor_read_only(
    request: Request,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> AuthenticatedPrincipal:
    """
    Allows ONLY Legal Advisors (and Phase-2 Clients on /self routes) in read-only mode.
    Admins are explicitly BLOCKED from reading decrypted client history.
    """
    if principal.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot access decrypted client records by default",
        )
    if principal.role not in {UserRole.ADVISOR, UserRole.CLIENT}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden role")

    # Enforce read-only semantics at API layer for client data endpoints
    if request.method in {"PUT", "PATCH", "DELETE"}:
        raise HTTPException(
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
            detail="Client history is strictly read-only",
        )
    return principal


def require_advisor_only(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> AuthenticatedPrincipal:
    if principal.role != UserRole.ADVISOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Endpoint restricted to assigned Legal Advisors",
        )
    return principal


def require_admin_only(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> AuthenticatedPrincipal:
    if principal.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required",
        )
    return principal
