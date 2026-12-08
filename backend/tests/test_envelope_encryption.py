"""Envelope encryption, KEK rotation, AAD binding, and crypto-shredding tests."""

from cryptography.exceptions import InvalidTag
import pytest

from tests.conftest import make_jwt


def test_dek_rotation_and_aad_isolation(seeded_data):
    container = seeded_data["container"]
    client_in = seeded_data["client_in_id"]
    key_rec = container.repo.keys[client_in]
    stored_client = container.repo.clients[client_in]

    # Wrong field AAD fails authentication tag verification
    with pytest.raises(InvalidTag):
        container.envelope.decrypt_field(key_rec, "wrong_field_name", stored_client.full_name_enc)

    # Rotating KEK keeps existing ciphertext decryptable
    rotated = container.envelope.rotate_wrapped_dek(
        key_rec,
        "projects/lexvault-dev/locations/asia-south1/keyRings/legal-in/cryptoKeys/client-kek/v2",
    )
    assert container.envelope.decrypt_field(rotated, "full_name", stored_client.full_name_enc) == "Aarav Mehta"


def test_crypto_shredding_and_legal_hold(seeded_data, oidc_keys):
    priv_pem, _ = oidc_keys
    client = seeded_data["client"]
    admin_token = make_jwt(priv_pem, seeded_data["admin_in_id"], "admin", "IN")
    eu_admin_token = make_jwt(priv_pem, seeded_data["admin_in_id"], "admin", "EU")

    # EU client has legal_hold=True -> erasure blocked with 409
    hold_resp = client.post(
        f"/api/v1/admin/clients/{seeded_data['client_eu_id']}/crypto-shred",
        headers={"Authorization": f"Bearer {eu_admin_token}"},
    )
    assert hold_resp.status_code == 409

    # IN client has legal_hold=False -> crypto-shred succeeds and makes history unreadable (410)
    shred_resp = client.post(
        f"/api/v1/admin/clients/{seeded_data['client_in_id']}/crypto-shred",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert shred_resp.status_code == 200

    adv_token = make_jwt(priv_pem, seeded_data["advisor_in_id"], "advisor", "IN")
    history_resp = client.get(
        f"/api/v1/clients/{seeded_data['client_in_id']}/history",
        headers={"Authorization": f"Bearer {adv_token}"},
    )
    assert history_resp.status_code == 410
