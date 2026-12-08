# Regional Cloud KMS Key Rings & 90-Day Auto-Rotating Key Encryption Keys (KEKs)

resource "google_kms_key_ring" "regional" {
  for_each = var.residency_regions
  name     = "lexvault-keyring-${each.key}"
  location = each.value
}

resource "google_kms_crypto_key" "client_kek" {
  for_each        = var.residency_regions
  name            = "client-kek-${each.key}"
  key_ring        = google_kms_key_ring.regional[each.key].id
  rotation_period = "7776000s" # 90 days automatic rotation
  purpose         = "ENCRYPT_DECRYPT"

  version_template {
    algorithm        = "GOOGLE_SYMMETRIC_ENCRYPTION"
    protection_level = "HSM"
  }

  lifecycle {
    prevent_destroy = true
  }
}

# Advisor API SA may wrap/unwrap DEKs; Admin API SA has ZERO KMS decrypt permissions
resource "google_kms_crypto_key_iam_member" "advisor_kms_user" {
  for_each      = google_kms_crypto_key.client_kek
  crypto_key_id = each.value.id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = "serviceAccount:${google_service_account.advisor_api_sa.email}"
}
