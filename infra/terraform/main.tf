terraform {
  required_version = ">= 1.8.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
}

# Dedicated runtime service accounts (Zero-Trust separation of duties)
resource "google_service_account" "advisor_api_sa" {
  account_id   = "lexvault-advisor-api"
  display_name = "LexVault Advisor API (Read-Only + KMS Unwrap)"
}

resource "google_service_account" "admin_api_sa" {
  account_id   = "lexvault-admin-api"
  display_name = "LexVault Admin API (No KMS Decrypt Permission)"
}
