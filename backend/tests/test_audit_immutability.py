"""Immutable hash-chained audit trail verification tests."""

from app.core.audit import get_audit_logger
from tests.conftest import make_jwt


def test_audit_hash_chain_records_actions(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    audit = get_audit_logger()

    adv_token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN", "adv1@lexvault.example")
    admin_token = make_jwt(priv_pem, seeded_data["admin_in_id"], "admin", "IN", "admin@lexvault.example")

    client.get(
        f"/api/v1/clients/{seeded_data['client_in_id']}/history",
        headers={"Authorization": f"Bearer {adv_token}"},
    )
    client.get(
        f"/api/v1/clients/{seeded_data['client_in_id']}/reveal?field=national_id",
        headers={"Authorization": f"Bearer {adv_token}"},
    )

    resp = client.get(
        "/api/v1/admin/audit-logs",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["hash_chain_valid"] is True
    assert audit.verify_chain() is True
    actions = {entry["action"] for entry in body["entries"]}
    assert {"VIEW_HISTORY", "REVEAL_PII"}.issubset(actions)
