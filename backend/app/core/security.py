"""OIDC JWT validation, mandatory MFA enforcement, session timeout, and device fingerprinting."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from typing import Any, Protocol
import uuid

from fastapi import Depends, Header, HTTPException, Request, status
import jwt

from app.core.config import ResidencyRegion, Settings, get_settings


class UserRole(str):
    ADVISOR = "advisor"
    ADMIN = "admin"
    CLIENT = "client"


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    user_id: uuid.UUID
    oidc_subject: str
    email: str
    role: str
    residency: ResidencyRegion
    mfa_verified: bool
    session_id: str
    device_fp_hash: str
    ip_address: str
    user_agent: str
    issued_at: int


class SessionStore(Protocol):
    async def is_revoked(self, session_id: str) -> bool: ...
    async def check_and_touch_idle(self, session_id: str, idle_seconds: int) -> bool: ...
    async def revoke(self, session_id: str) -> None: ...


class InMemorySessionStore:
    """Thread-safe / single-process session store for dev/test; swap for Redis in prod."""

    def __init__(self) -> None:
        self._last_seen: dict[str, float] = {}
        self._revoked: set[str] = set()

    async def is_revoked(self, session_id: str) -> bool:
        return session_id in self._revoked

    async def check_and_touch_idle(self, session_id: str, idle_seconds: int) -> bool:
        now = datetime.now(timezone.utc).timestamp()
        last = self._last_seen.get(session_id)
        if last is not None and (now - last) > idle_seconds:
            self._revoked.add(session_id)
            return False
        self._last_seen[session_id] = now
        return True

    async def revoke(self, session_id: str) -> None:
        self._revoked.add(session_id)


_default_session_store = InMemorySessionStore()


def get_session_store() -> SessionStore:
    return _default_session_store


def compute_device_fingerprint_hash(
    device_id: str | None,
    user_agent: str,
    ip_address: str,
) -> str:
    raw = f"{device_id or 'unknown'}|{user_agent}|{ip_address.rsplit('.', 1)[0]}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _decode_oidc_token(token: str, settings: Settings) -> dict[str, Any]:
    if not settings.jwt_public_key_pem:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OIDC verification key is not configured",
        )
    try:
        return jwt.decode(
            token,
            settings.jwt_public_key_pem,
            algorithms=["RS256", "EdDSA"],
            audience=settings.oidc_audience,
            issuer=settings.oidc_issuer,
            options={"require": ["exp", "iat", "sub", "sid"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session token expired",
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        ) from exc


async def get_current_principal(
    request: Request,
    authorization: str | None = Header(default=None),
    x_device_id: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    session_store: SessionStore = Depends(get_session_store),
) -> AuthenticatedPrincipal:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )

    token = authorization.removeprefix("Bearer ").strip()
    claims = _decode_oidc_token(token, settings)

    # 1. Enforce MFA authentication method reference (AMR)
    amr = claims.get("amr", [])
    has_mfa = any(method in {"mfa", "otp", "totp", "hwk", "webauthn"} for method in amr)
    if settings.require_mfa_amr and not has_mfa:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Multi-factor authentication (MFA) is required",
        )

    # 2. Enforce absolute session timeout & revocation + idle timeout
    session_id = str(claims["sid"])
    now_ts = int(datetime.now(timezone.utc).timestamp())
    iat = int(claims["iat"])
    if (now_ts - iat) > settings.session_absolute_timeout_seconds:
        await session_store.revoke(session_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Absolute session lifetime exceeded; please re-authenticate",
        )

    if await session_store.is_revoked(session_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been revoked",
        )

    still_active = await session_store.check_and_touch_idle(
        session_id, settings.session_idle_timeout_seconds
    )
    if not still_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session timed out due to inactivity",
        )

    role = str(claims.get("role", ""))
    if role not in {UserRole.ADVISOR, UserRole.ADMIN, UserRole.CLIENT}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid role claim")

    try:
        residency = ResidencyRegion(claims["residency"])
        user_id = uuid.UUID(str(claims["uid"]))
    except (KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed user residency or identity claims",
        ) from exc

    ip_address = request.client.host if request.client else "0.0.0.0"
    user_agent = request.headers.get("user-agent", "unknown")

    return AuthenticatedPrincipal(
        user_id=user_id,
        oidc_subject=str(claims["sub"]),
        email=str(claims.get("email", "")),
        role=role,
        residency=residency,
        mfa_verified=has_mfa,
        session_id=session_id,
        device_fp_hash=compute_device_fingerprint_hash(x_device_id, user_agent, ip_address),
        ip_address=ip_address,
        user_agent=user_agent,
        issued_at=iat,
    )
