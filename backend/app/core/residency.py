"""Court-jurisdiction residency pinning for GCP regional isolation."""

from dataclasses import dataclass
from app.core.config import ResidencyRegion, Settings


@dataclass(frozen=True)
class RegionalResources:
    region: ResidencyRegion
    gcp_location: str
    compliance_framework: str
    kms_key_uri: str
    gcs_bucket: str
    db_url: str
    vertex_location: str


def resolve_residency(region: ResidencyRegion, settings: Settings) -> RegionalResources:
    """Resolve all cloud resources strictly within the client's court-filing region."""
    mapping = {
        ResidencyRegion.IN: RegionalResources(
            region=ResidencyRegion.IN,
            gcp_location="asia-south1",
            compliance_framework="DPDP Act 2023 (India) & Bar Council Confidentiality",
            kms_key_uri=settings.kms_key_in,
            gcs_bucket=settings.gcs_bucket_in,
            db_url=settings.db_url_in.get_secret_value(),
            vertex_location="asia-south1",
        ),
        ResidencyRegion.EU: RegionalResources(
            region=ResidencyRegion.EU,
            gcp_location="europe-west3",
            compliance_framework="GDPR (EU) & Strict EU Data Residency",
            kms_key_uri=settings.kms_key_eu,
            gcs_bucket=settings.gcs_bucket_eu,
            db_url=settings.db_url_eu.get_secret_value(),
            vertex_location="europe-west3",
        ),
        ResidencyRegion.US: RegionalResources(
            region=ResidencyRegion.US,
            gcp_location="us-east4",
            compliance_framework="ABA Confidentiality, SOC 2 & HIPAA-aligned Controls",
            kms_key_uri=settings.kms_key_us,
            gcs_bucket=settings.gcs_bucket_us,
            db_url=settings.db_url_us.get_secret_value(),
            vertex_location="us-east4",
        ),
    }
    return mapping[region]
