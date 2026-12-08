"""Grounded RAG summary, PII redaction before Vertex AI, and abstention tests."""

from tests.conftest import make_jwt


def test_rag_summary_structured_and_redacted(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN")

    resp = client.post(
        f"/api/v1/clients/{seeded_data['client_in_id']}/ai/summary",
        json={},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["pii_redacted_before_llm"] is True
    assert body["zero_data_retention"] is True
    assert body["vertex_region"] == "asia-south1"
    assert "AI output supports, but does not replace, professional legal judgment." == body["disclaimer"]
    assert "Aarav Mehta" not in body["summary"]
    assert "ABCDE1234F" not in body["summary"]
    assert len(body["sources_used"]) >= 1


def test_rag_abstains_when_not_in_records(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN")

    resp = client.post(
        f"/api/v1/clients/{seeded_data['client_in_id']}/ai/summary",
        json={"question": "Did the client ever file a maritime admiralty patent infringement appeal?"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"] == "Not found in the records."
    assert body["sources_used"] == []
