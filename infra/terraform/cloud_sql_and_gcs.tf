# Regional Cloud SQL PostgreSQL 16 (TLS 1.3 / ENCRYPTED_ONLY) & CMEK GCS Buckets

resource "google_sql_database_instance" "regional_pg" {
  for_each            = var.residency_regions
  name                = "lexvault-pg-${each.key}"
  database_version    = "POSTGRES_16"
  region              = each.value
  deletion_protection = true

  settings {
    tier              = var.db_tier
    availability_type = "REGIONAL"
    disk_autoresize   = true

    ip_configuration {
      ipv4_enabled    = false
      ssl_mode        = "ENCRYPTED_ONLY"
      private_network = google_compute_network.vpc.id
    }

    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = true
      location                       = each.value
    }
  }
}

# Client Document Buckets (CMEK + Uniform Bucket-Level Access, Pinned to Region)
resource "google_storage_bucket" "client_docs" {
  for_each                    = var.residency_regions
  name                        = "${var.project_id}-docs-${each.value}"
  location                    = each.value
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  encryption {
    default_kms_key_name = google_kms_crypto_key.client_kek[each.key].id
  }

  versioning {
    enabled = true
  }
}

# Immutable WORM Audit Log Archive Buckets (7-year retention lock)
resource "google_storage_bucket" "audit_worm" {
  for_each                    = var.residency_regions
  name                        = "${var.project_id}-audit-worm-${each.value}"
  location                    = each.value
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  retention_policy {
    is_locked        = true
    retention_period = 220752000 # 7 years in seconds
  }
}
