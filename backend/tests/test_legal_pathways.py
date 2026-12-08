"""Tests for verified statutory filing pathways & PII scrubbing."""

from tests.conftest import make_jwt


def test_legal_pathways_returns_verified_statutes_and_scrubs_pii(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN")

    resp = client.post(
        f"/api/v1/clients/{seeded_data['client_in_id']}/ai/legal-pathways",
        json={
            "problem_description": "Aarav Mehta (PAN ABCDE1234F) paid for software SLA delivery and vendor breached milestone agreement.",
            "case_type_hint": "Contract Dispute",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["residency"] == "IN"
    assert body["pii_redacted"] is True
    assert "Aarav Mehta" not in body["sanitized_problem_summary"]
    assert "ABCDE1234F" not in body["sanitized_problem_summary"]
    assert len(body["recommended_pathways"]) >= 1
    first = body["recommended_pathways"][0]
    assert "Indian Contract Act" in first["act_name"] or "Commercial Courts" in first["act_name"]
    assert first["official_source_url"].startswith("https://")
    assert body["disclaimer"] == "AI output supports, but does not replace, professional legal judgment."
