"""Pytest fixtures: ephemeral RSA OIDC keys, encrypted clients, and anonymized case studies."""

from datetime import date, datetime, timedelta, timezone
import json
import uuid

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
import jwt
import pytest

from app.core.config import ResidencyRegion, get_settings
from app.core.residency import resolve_residency
from app.dependencies import get_container
from app.main import create_app
from app.services.history_service import StoredCase, StoredClient, StoredConsultation, StoredDocument


def _generate_rsa_keypair() -> tuple[bytes, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv_pem, pub_pem


@pytest.fixture(scope="session")
def oidc_keys():
    return _generate_rsa_keypair()


@pytest.fixture()
def app_env(monkeypatch, oidc_keys):
    _, pub_pem = oidc_keys
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("JWT_PUBLIC_KEY_PEM", pub_pem)
    get_settings.cache_clear()
    get_container.cache_clear()
    app = create_app()
    container = get_container()
    return app, container


@pytest.fixture()
def seeded_data(app_env):
    app, container = app_env
    settings = container.settings

    advisor_in_id = uuid.uuid4()
    other_advisor_in_id = uuid.uuid4()
    admin_in_id = uuid.uuid4()
    client_in_id = uuid.uuid4()
    client_eu_id = uuid.uuid4()

    # Seed IN client with envelope encryption
    res_in = resolve_residency(ResidencyRegion.IN, settings)
    key_in = container.envelope.create_client_key(client_in_id, ResidencyRegion.IN, res_in.kms_key_uri)
    container.repo.keys[client_in_id] = key_in
    container.repo.clients[client_in_id] = StoredClient(
        client_id=client_in_id,
        client_code="CL-IN-00101",
        residency=ResidencyRegion.IN,
        filing_court="High Court of Delhi",
        full_name_enc=container.envelope.encrypt_field(key_in, "full_name", "Aarav Mehta"),
        contact_enc=container.envelope.encrypt_field(
            key_in,
            "contact",
            json.dumps({"email": "aarav.mehta@example.in", "phone": "+91-9810012345"}),
        ),
        national_id_enc=container.envelope.encrypt_field(key_in, "national_id", "ABCDE1234F"),
        retention_until=datetime.now(timezone.utc) + timedelta(days=3650),
        legal_hold=False,
        consent_active=True,
    )

    case_in_id = uuid.uuid4()
    container.repo.cases[case_in_id] = StoredCase(
        case_id=case_in_id,
        client_id=client_in_id,
        residency=ResidencyRegion.IN,
        case_number_mask="CS-2023-***42",
        case_type="Contract Dispute",
        court_name="High Court of Delhi",
        jurisdiction="Delhi, India",
        filed_date=date(2023, 4, 12),
        closed_date=date(2024, 1, 18),
        status="settled",
        outcome_category="Settled",
        case_title_enc=container.envelope.encrypt_field(
            key_in, "case_title", "Aarav Mehta software vendor breach of SLA"
        ),
        case_notes_enc=container.envelope.encrypt_field(
            key_in,
            "case_notes",
            "Client Aarav Mehta (PAN ABCDE1234F) claimed milestone delay and liquidated damages under Section 74.",
        ),
        outcome_detail_enc=container.envelope.encrypt_field(
            key_in, "outcome_detail", "Mediated settlement with 60% fee refund."
        ),
    )

    cons_id = uuid.uuid4()
    container.repo.consultations[cons_id] = StoredConsultation(
        consultation_id=cons_id,
        client_id=client_in_id,
        case_id=case_in_id,
        advisor_id=advisor_in_id,
        consulted_at=datetime(2023, 5, 2, 10, 0, tzinfo=timezone.utc),
        duration_minutes=45,
        notes_enc=container.envelope.encrypt_field(
            key_in, "consultation_notes", "Reviewed MSA termination clause and notice period."
        ),
        advice_given_enc=container.envelope.encrypt_field(
            key_in, "advice_given", "Issue formal 30-day cure notice prior to arbitration."
        ),
    )

    doc_id = uuid.uuid4()
    bucket, obj_path, sha = container.storage.store_encrypted_document(
        key_in, doc_id, b"%PDF-1.4\nConfidential Settlement Agreement for Aarav Mehta"
    )
    container.repo.documents[doc_id] = StoredDocument(
        document_id=doc_id,
        client_id=client_in_id,
        case_id=case_in_id,
        residency=ResidencyRegion.IN,
        doc_type="Settlement",
        title_enc=container.envelope.encrypt_field(key_in, "doc_title", "Mediated Settlement Deed"),
        gcs_bucket=bucket,
        gcs_object_path=obj_path,
        sha256_plaintext=sha,
        mime_type="application/pdf",
        size_bytes=56,
        uploaded_at=datetime(2024, 1, 20, 12, 0, tzinfo=timezone.utc),
    )

    container.repo.create_assignment(advisor_in_id, client_in_id, admin_in_id)

    # Seed EU client (different residency)
    res_eu = resolve_residency(ResidencyRegion.EU, settings)
    key_eu = container.envelope.create_client_key(client_eu_id, ResidencyRegion.EU, res_eu.kms_key_uri)
    container.repo.keys[client_eu_id] = key_eu
    container.repo.clients[client_eu_id] = StoredClient(
        client_id=client_eu_id,
        client_code="CL-EU-00202",
        residency=ResidencyRegion.EU,
        filing_court="Landgericht Frankfurt",
        full_name_enc=container.envelope.encrypt_field(key_eu, "full_name", "Lukas Weber"),
        contact_enc=container.envelope.encrypt_field(
            key_eu, "contact", json.dumps({"email": "lukas@example.de", "phone": "+49-1511234567"})
        ),
        national_id_enc=container.envelope.encrypt_field(key_eu, "national_id", "DE-99887766"),
        retention_until=datetime.now(timezone.utc) + timedelta(days=3650),
        legal_hold=True,
        consent_active=True,
    )

    # Seed anonymized case studies across all 3 allowed corpus types
    for idx, src in enumerate(["public_judgment", "licensed_db", "anonymized_internal"], start=1):
        container.case_studies.ingest_case_study(
            source_type=src,  # type: ignore[arg-type]
            jurisdiction="Delhi, India",
            court="High Court of Delhi",
            decision_year=2022 + idx,
            case_type="Contract Dispute",
            neutral_citation=f"202{idx} DHC {1000 + idx}",
            source_url=f"https://legal-corpus.example.org/judgments/202{idx}-dhc-{1000+idx}",
            raw_title=f"Enterprise Client v. Software Vendor {idx}",
            raw_summary="Software vendor breached SLA delivery milestones; court evaluated liquidated damages under Section 74.",
            key_issues=["SLA breach", "liquidated damages", "cure notice"],
            outcome="Partial refund awarded following mediation.",
        )

    return {
        "app": app,
        "client": TestClient(app),
        "container": container,
        "advisor_in_id": advisor_in_id,
        "other_advisor_in_id": other_advisor_in_id,
        "admin_in_id": admin_in_id,
        "client_in_id": client_in_id,
        "client_eu_id": client_eu_id,
        "case_in_id": case_in_id,
        "doc_id": doc_id,
    }


def make_jwt(
    priv_pem: bytes,
    user_id: uuid.UUID,
    role: str,
    residency: str,
    email: str = "user@lexvault.example",
    mfa: bool = True,
) -> str:
    now = int(datetime.now(timezone.utc).timestamp())
    payload = {
        "sub": f"oidc|{user_id}",
        "uid": str(user_id),
        "email": email,
        "role": role,
        "residency": residency,
        "amr": ["pwd", "totp"] if mfa else ["pwd"],
        "sid": str(uuid.uuid4()),
        "iss": "https://securetoken.google.com/lexvault-dev",
        "aud": "lexvault-legal-api",
        "iat": now,
        "exp": now + 1800,
    }
    return jwt.encode(payload, priv_pem, algorithm="RS256")
