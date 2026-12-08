variable "project_id" {
  type        = string
  description = "GCP Project ID"
}

variable "residency_regions" {
  type = map(string)
  default = {
    in = "asia-south1"   # DPDP Act 2023 (India)
    eu = "europe-west3"  # GDPR (EU)
    us = "us-east4"      # US State Bar / HIPAA-aligned
  }
}

variable "db_tier" {
  type    = string
  default = "db-custom-2-8192"
}
