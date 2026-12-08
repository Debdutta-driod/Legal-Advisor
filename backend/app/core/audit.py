"""Tamper-evident, hash-chained immutable audit logger."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import uuid

from app.core.config import ResidencyRegion
from app.core.security import AuthenticatedPrincipal


@dataclass(frozen=True)
class AuditEntry:
    seq_id: int
    event_id: str
    occurred_at: str
    actor_user_id: str
    actor_role: str
    residency: str
    action: str
    client_id: str | None
    resource_type: str
    resource_id: str | None
    ip_address: str
    device_fp_hash: str
    user_agent: str
    request_id: str
    status_code: int
    prev_hash: str
    entry_hash: str


class ImmutableAuditLogger:
    """
    Maintains a SHA-256 hash chain over audit records.
    In production, persists to PostgreSQL `audit_logs` via `app_audit_writer`
    and streams asynchronously to a WORM-locked GCS bucket.
    """

    GENESIS_HASH = "0" * 64

    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    def _compute_entry_hash(self, prev_hash: str, payload: dict) -> str:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(f"{prev_hash}|{canonical}".encode("utf-8")).hexdigest()

    def record(
        self,
        principal: AuthenticatedPrincipal,
        action: str,
        resource_type: str,
        status_code: int,
        client_id: uuid.UUID | None = None,
        resource_id: str | None = None,
        request_id: str | None = None,
        residency_override: ResidencyRegion | None = None,
    ) -> AuditEntry:
        seq_id = len(self._entries) + 1
        event_id = str(uuid.uuid4())
        occurred_at = datetime.now(timezone.utc).isoformat()
        prev_hash = self._entries[-1].entry_hash if self._entries else self.GENESIS_HASH
        residency = (residency_override or principal.residency).value

        payload = {
            "seq_id": seq_id,
            "event_id": event_id,
            "occurred_at": occurred_at,
            "actor_user_id": str(principal.user_id),
            "actor_role": principal.role,
            "residency": residency,
            "action": action,
            "client_id": str(client_id) if client_id else None,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "ip_address": principal.ip_address,
            "device_fp_hash": principal.device_fp_hash,
            "request_id": request_id or event_id,
            "status_code": status_code,
        }
        entry_hash = self._compute_entry_hash(prev_hash, payload)

        entry = AuditEntry(
            seq_id=seq_id,
            event_id=event_id,
            occurred_at=occurred_at,
            actor_user_id=str(principal.user_id),
            actor_role=principal.role,
            residency=residency,
            action=action,
            client_id=str(client_id) if client_id else None,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=principal.ip_address,
            device_fp_hash=principal.device_fp_hash,
            user_agent=principal.user_agent,
            request_id=payload["request_id"],
            status_code=status_code,
            prev_hash=prev_hash,
            entry_hash=entry_hash,
        )
        self._entries.append(entry)
        return entry

    def verify_chain(self) -> bool:
        prev = self.GENESIS_HASH
        for entry in self._entries:
            payload = {
                "seq_id": entry.seq_id,
                "event_id": entry.event_id,
                "occurred_at": entry.occurred_at,
                "actor_user_id": entry.actor_user_id,
                "actor_role": entry.actor_role,
                "residency": entry.residency,
                "action": entry.action,
                "client_id": entry.client_id,
                "resource_type": entry.resource_type,
                "resource_id": entry.resource_id,
                "ip_address": entry.ip_address,
                "device_fp_hash": entry.device_fp_hash,
                "request_id": entry.request_id,
                "status_code": entry.status_code,
            }
            if entry.prev_hash != prev:
                return False
            if self._compute_entry_hash(prev, payload) != entry.entry_hash:
                return False
            prev = entry.entry_hash
        return True

    def list_entries(self, residency: ResidencyRegion | None = None) -> list[AuditEntry]:
        if residency is None:
            return list(self._entries)
        return [e for e in self._entries if e.residency == residency.value]


_audit_logger = ImmutableAuditLogger()


def get_audit_logger() -> ImmutableAuditLogger:
    return _audit_logger
