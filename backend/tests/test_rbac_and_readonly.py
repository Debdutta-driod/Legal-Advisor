"""Access-control, MFA, residency isolation, and read-only enforcement tests."""

from tests.conftest import make_jwt


def test_assigned_advisor_can_read_history_in_readonly_mode(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN", "adv1@lexvault.example")

    resp = client.get(
        f"/api/v1/clients/{seeded_data['client_in_id']}/history",
        headers={"Authorization": f"Bearer {token}", "X-Device-Id": "laptop-01"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["read_only"] is True
    assert body["client"]["full_name_masked"].startswith("*")
    assert len(body["cases"]) == 1
    assert "CONFIDENTIAL READ-ONLY" in body["watermark_text"]


def test_unassigned_advisor_is_blocked(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["other_advisor_in_id"], "advisor", "IN", "adv2@lexvault.example")

    resp = client.get(
        f"/api/v1/clients/{seeded_data['client_in_id']}/history",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


def test_admin_cannot_read_decrypted_client_data(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["admin_in_id"], "admin", "IN", "admin@lexvault.example")

    resp = client.get(
        f"/api/v1/clients/{seeded_data['client_in_id']}/history",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403

    reveal = client.get(
        f"/api/v1/clients/{seeded_data['client_in_id']}/reveal?field=national_id",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert reveal.status_code == 403


def test_mfa_is_mandatory(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token_no_mfa = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN", mfa=False)

    resp = client.get(
        f"/api/v1/clients/{seeded_data['client_in_id']}/history",
        headers={"Authorization": f"Bearer {token_no_mfa}"},
    )
    assert resp.status_code == 403
    assert "MFA" in resp.json()["detail"]


def test_cross_region_access_blocked(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN")

    resp = client.get(
        f"/api/v1/clients/{seeded_data['client_eu_id']}/history",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


def test_bulk_export_and_mutations_blocked(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN")

    export_resp = client.get(
        f"/api/v1/clients/{seeded_data['client_in_id']}/export",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert export_resp.status_code == 403

    delete_resp = client.delete(
        f"/api/v1/clients/{seeded_data['client_in_id']}/history",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert delete_resp.status_code == 405
