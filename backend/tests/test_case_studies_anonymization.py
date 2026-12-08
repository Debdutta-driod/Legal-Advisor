"""Case-study OFF-by-default, top-5 ranking, citation & PII anonymization tests."""

import pytest
from tests.conftest import make_jwt


def test_case_studies_off_by_default(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN")

    resp = client.post(
        f"/api/v1/cases/{seeded_data['case_in_id']}/similar-cases",
        json={"opt_in": False},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 400
    assert "OFF by default" in resp.json()["detail"]


def test_case_studies_top_5_anonymized_and_cited(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN")

    resp = client.post(
        f"/api/v1/cases/{seeded_data['case_in_id']}/similar-cases",
        json={"opt_in": True, "focus_query": "liquidated damages SLA breach"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert 1 <= len(body["results"]) <= 5
    # Ensure client name & PAN were scrubbed before similarity search
    assert "Aarav Mehta" not in body["anonymized_query_used"]
    assert "ABCDE1234F" not in body["anonymized_query_used"]

    for item in body["results"]:
        assert item["neutral_citation"]
        assert item["source_url"].startswith("https://")
        assert item["source_type"] in {"public_judgment", "licensed_db", "anonymized_internal"}


def test_corpus_rejects_unredacted_pii(seeded_data):
    corpus = seeded_data["container"].case_studies
    # Even if party_names_to_strip is omitted, regex scrubber catches emails/PANs,
    # and if something bypasses or is injected, contains_residual_pii blocks it.
    rec = corpus.ingest_case_study(
        source_type="anonymized_internal",
        jurisdiction="Delhi, India",
        court="High Court of Delhi",
        decision_year=2024,
        case_type="Contract Dispute",
        neutral_citation="2024 INT 009",
        source_url="https://internal.lexvault.example/archive/009",
        raw_title="Rohan Sharma v. CloudCo",
        raw_summary="Email rohan@example.com with PAN ABCDE9999K disputed invoice.",
        key_issues=["invoice"],
        outcome="Dismissed",
        party_names_to_strip=["Rohan Sharma"],
    )
    assert "Rohan Sharma" not in rec.anonymized_title
    assert "rohan@example.com" not in rec.anonymized_summary
    assert "ABCDE9999K" not in rec.anonymized_summary
