# Private VPC, TLS 1.3 SSL Policy, Cloud Armor Anti-Scraping WAF, & Secret Manager

resource "google_compute_network" "vpc" {
  name                    = "lexvault-private-vpc"
  auto_create_subnetworks = false
}

resource "google_compute_ssl_policy" "tls13_only" {
  name            = "lexvault-tls13-restricted"
  profile         = "RESTRICTED"
  min_tls_version = "TLS_1_3"
}

resource "google_compute_security_policy" "cloud_armor_waf" {
  name = "lexvault-anti-scraping-waf"

  rule {
    action   = "rate_based_ban"
    priority = 1000
    match {
      versioned_expr = "SRC_IPS_V1"
      config {
        src_ip_ranges = ["*"]
      }
    }
    rate_limit_options {
      conform_action = "allow"
      exceed_action  = "deny(429)"
      rate_limit_threshold {
        count        = 120
        interval_sec = 60
      }
      ban_duration_sec = 600
    }
  }

  rule {
    action   = "allow"
    priority = 2147483647
    match {
      versioned_expr = "SRC_IPS_V1"
      config {
        src_ip_ranges = ["*"]
      }
    }
  }
}

resource "google_secret_manager_secret" "audit_hmac" {
  secret_id = "lexvault-audit-hmac-secret"
  replication {
    auto {}
  }
}
