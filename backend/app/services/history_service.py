"""Read-only client history service enforcing assignment, residency, and field decryption."""

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import json
import uuid

from fastapi import HTTPException, status

from app.core.config import ResidencyRegion, Settings
from app.core.residency import resolve_residency
from app.core.security import AuthenticatedPrincipal, UserRole
from app.crypto.anonymizer import mask_sensitive_value
from app.crypto.envelope import ClientKeyRecord, EnvelopeEncryptionService


@dataclass
class StoredClient:
    client_id: uuid.UUID
    client_code: str
    residency: ResidencyRegion
    filing_court: str
    full_name_enc: bytes
    contact_enc: bytes
    national_id_enc: bytes
    retention_until: datetime
    legal_hold: bool
    consent_active: bool


@dataclass
class StoredCase:
    case_id: uuid.UUID
    client_id: uuid.UUID
    residency: ResidencyRegion
    case_number_mask: str
    case_type: str
    court_name: str
    jurisdiction: str
    filed_date: date
    closed_date: date | None
    status: str
    outcome_category: str
    case_title_enc: bytes
    case_notes_enc: bytes
    outcome_detail_enc: bytes


@dataclass
class StoredConsultation:
    consultation_id: uuid.UUID
    client_id: uuid.UUID
    case_id: uuid.UUID | None
    advisor_id: uuid.UUID
    consulted_at: datetime
    duration_minutes: int
    notes_enc: bytes
    advice_given_enc: bytes


@dataclass
class StoredDocument:
    document_id: uuid.UUID
    client_id: uuid.UUID
    case_id: uuid.UUID
    residency: ResidencyRegion
    doc_type: str
    title_enc: bytes
    gcs_bucket: str
    gcs_object_path: str
    sha256_plaintext: str
    mime_type: str
    size_bytes: int
    uploaded_at: datetime


@dataclass
class AssignmentRecord:
    assignment_id: uuid.UUID
    advisor_id: uuid.UUID
    client_id: uuid.UUID
    assigned_by: uuid.UUID
    assigned_at: datetime
    expires_at: datetime | None = None
    is_active: bool = True


@dataclass
class DecryptedClientHistory:
    client: StoredClient
    full_name: str
    contact_json: dict
    national_id: str
    cases: list[dict]
    consultations: list[dict]
    documents: list[dict]


class LegalDataRepository:
    """
    In-memory regional store mirroring PostgreSQL tables & RLS predicates for local dev/testing.
    In production, queries run through `RegionalDatabaseRouter.advisor_read_only_session`
    where PostgreSQL `app_advisor_ro` + RLS enforce identical constraints at the DB layer.
    """

    def __init__(self) -> None:
        self.keys: dict[uuid.UUID, ClientKeyRecord] = {}
        self.clients: dict[uuid.UUID, StoredClient] = {}
        self.cases: dict[uuid.UUID, StoredCase] = {}
        self.consultations: dict[uuid.UUID, StoredConsultation] = {}
        self.documents: dict[uuid.UUID, StoredDocument] = {}
        self.assignments: list[AssignmentRecord] = []

    def is_assigned(self, principal: AuthenticatedPrincipal, client_id: uuid.UUID) -> bool:
        if principal.role == UserRole.CLIENT:
            return principal.user_id == client_id
        if principal.role != UserRole.ADVISOR:
            return False
        now = datetime.now(timezone.utc)
        return any(
            a.advisor_id == principal.user_id
            and a.client_id == client_id
            and a.is_active
            and (a.expires_at is None or a.expires_at > now)
            for a in self.assignments
        )

    def create_assignment(
        self,
        advisor_id: uuid.UUID,
        client_id: uuid.UUID,
        admin_id: uuid.UUID,
        expires_at: datetime | None = None,
    ) -> AssignmentRecord:
        if client_id not in self.clients:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
        for existing in self.assignments:
            if existing.advisor_id == advisor_id and existing.client_id == client_id:
                existing.is_active = True
                existing.expires_at = expires_at
                return existing
        rec = AssignmentRecord(
            assignment_id=uuid.uuid4(),
            advisor_id=advisor_id,
            client_id=client_id,
            assigned_by=admin_id,
            assigned_at=datetime.now(timezone.utc),
            expires_at=expires_at,
            is_active=True,
        )
        self.assignments.append(rec)
        return rec


class ClientHistoryService:
    def __init__(
        self,
        repo: LegalDataRepository,
        envelope: EnvelopeEncryptionService,
        settings: Settings,
    ) -> None:
        self._repo = repo
        self._envelope = envelope
        self._settings = settings

    def _authorize_and_get_key(
        self,
        principal: AuthenticatedPrincipal,
        client_id: uuid.UUID,
    ) -> tuple[StoredClient, ClientKeyRecord]:
        if principal.role == UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admins cannot read decrypted client data",
            )

        client = self._repo.clients.get(client_id)
        if not client:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")

        if client.residency != principal.residency:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-region access prohibited by court data residency policy",
            )

        if not self._repo.is_assigned(principal, client_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: client is not assigned to this advisor",
            )

        key_rec = self._repo.keys.get(client_id)
        if not key_rec or key_rec.shredded_at is not None or key_rec.wrapped_dek is None:
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="Client records have been crypto-shredded per retention/erasure policy",
            )
        return client, key_rec

    def get_decrypted_history(
        self,
        principal: AuthenticatedPrincipal,
        client_id: uuid.UUID,
        q: str | None = None,
        case_type: str | None = None,
        outcome: str | None = None,
        case_status: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> DecryptedClientHistory:
        client, key_rec = self._authorize_and_get_key(principal, client_id)

        full_name = self._envelope.decrypt_field(key_rec, "full_name", client.full_name_enc)
        contact_raw = self._envelope.decrypt_field(key_rec, "contact", client.contact_enc)
        national_id = self._envelope.decrypt_field(key_rec, "national_id", client.national_id_enc)
        contact_json = json.loads(contact_raw)

        decrypted_cases: list[dict] = []
        for c in self._repo.cases.values():
            if c.client_id != client_id:
                continue
            if case_type and c.case_type.lower() != case_type.lower():
                continue
            if outcome and c.outcome_category.lower() != outcome.lower():
                continue
            if case_status and c.status.lower() != case_status.lower():
                continue
            if date_from and c.filed_date < date_from:
                continue
            if date_to and c.filed_date > date_to:
                continue

            title = self._envelope.decrypt_field(key_rec, "case_title", c.case_title_enc)
            notes = self._envelope.decrypt_field(key_rec, "case_notes", c.case_notes_enc)
            outcome_detail = self._envelope.decrypt_field(
                key_rec, "outcome_detail", c.outcome_detail_enc
            )

            if q:
                needle = q.lower()
                haystack = f"{title} {notes} {outcome_detail} {c.case_type} {c.court_name}".lower()
                if needle not in haystack:
                    continue

            decrypted_cases.append(
                {
                    "case_id": c.case_id,
                    "case_number_mask": c.case_number_mask,
                    "case_title": title,
                    "case_type": c.case_type,
                    "court_name": c.court_name,
                    "jurisdiction": c.jurisdiction,
                    "filed_date": c.filed_date,
                    "closed_date": c.closed_date,
                    "status": c.status,
                    "outcome_category": c.outcome_category,
                    "case_notes": notes,
                    "outcome_detail": outcome_detail,
                }
            )

        decrypted_cases.sort(key=lambda item: item["filed_date"], reverse=True)
        matched_case_ids = {item["case_id"] for item in decrypted_cases}

        decrypted_consultations: list[dict] = []
        for cons in self._repo.consultations.values():
            if cons.client_id != client_id:
                continue
            if q and cons.case_id and cons.case_id not in matched_case_ids:
                continue
            notes = self._envelope.decrypt_field(key_rec, "consultation_notes", cons.notes_enc)
            advice = self._envelope.decrypt_field(key_rec, "advice_given", cons.advice_given_enc)
            decrypted_consultations.append(
                {
                    "consultation_id": cons.consultation_id,
                    "case_id": cons.case_id,
                    "consulted_at": cons.consulted_at,
                    "duration_minutes": cons.duration_minutes,
                    "notes": notes,
                    "advice_given": advice,
                }
            )
        decrypted_consultations.sort(key=lambda item: item["consulted_at"], reverse=True)

        decrypted_docs: list[dict] = []
        for doc in self._repo.documents.values():
            if doc.client_id != client_id:
                continue
            title = self._envelope.decrypt_field(key_rec, "doc_title", doc.title_enc)
            decrypted_docs.append(
                {
                    "document_id": doc.document_id,
                    "case_id": doc.case_id,
                    "doc_type": doc.doc_type,
                    "title": title,
                    "mime_type": doc.mime_type,
                    "size_bytes": doc.size_bytes,
                    "uploaded_at": doc.uploaded_at,
                    "view_only_url": f"/api/v1/clients/{client_id}/documents/{doc.document_id}/view",
                    "gcs_bucket": doc.gcs_bucket,
                    "gcs_object_path": doc.gcs_object_path,
                }
            )
        decrypted_docs.sort(key=lambda item: item["uploaded_at"], reverse=True)

        return DecryptedClientHistory(
            client=client,
            full_name=full_name,
            contact_json=contact_json,
            national_id=national_id,
            cases=decrypted_cases,
            consultations=decrypted_consultations,
            documents=decrypted_docs,
        )

    def reveal_single_pii_field(
        self,
        principal: AuthenticatedPrincipal,
        client_id: uuid.UUID,
        field_name: str,
    ) -> str:
        client, key_rec = self._authorize_and_get_key(principal, client_id)
        if field_name == "full_name":
            return self._envelope.decrypt_field(key_rec, "full_name", client.full_name_enc)
        if field_name == "national_id":
            return self._envelope.decrypt_field(key_rec, "national_id", client.national_id_enc)
        if field_name == "contact":
            return self._envelope.decrypt_field(key_rec, "contact", client.contact_enc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported PII field")

    def get_case_for_advisor(
        self,
        principal: AuthenticatedPrincipal,
        case_id: uuid.UUID,
    ) -> tuple[StoredClient, ClientKeyRecord, dict]:
        case = self._repo.cases.get(case_id)
        if not case:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
        client, key_rec = self._authorize_and_get_key(principal, case.client_id)
        full_name = self._envelope.decrypt_field(key_rec, "full_name", client.full_name_enc)
        national_id = self._envelope.decrypt_field(key_rec, "national_id", client.national_id_enc)
        title = self._envelope.decrypt_field(key_rec, "case_title", case.case_title_enc)
        notes = self._envelope.decrypt_field(key_rec, "case_notes", case.case_notes_enc)
        outcome_detail = self._envelope.decrypt_field(key_rec, "outcome_detail", case.outcome_detail_enc)
        return client, key_rec, {
            "case_id": case.case_id,
            "client_full_name": full_name,
            "client_national_id": national_id,
            "case_type": case.case_type,
            "court_name": case.court_name,
            "jurisdiction": case.jurisdiction,
            "case_title": title,
            "case_notes": notes,
            "outcome_detail": outcome_detail,
            "status": case.status,
        }
