"""Application configuration loaded strictly from environment / GCP Secret Manager."""

from enum import Enum
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class ResidencyRegion(str, Enum):
    """Supported data residency regions mapped to court filing jurisdictions."""

    IN = "IN"  # India -> asia-south1 (DPDP Act 2023)
    EU = "EU"  # European Union -> europe-west3 (GDPR)
    US = "US"  # United States -> us-east4 (State Bar & HIPAA-aligned)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "LexVault Legal Advisor API"
    app_env: Literal["production", "staging", "dev", "test"] = "dev"
    gcp_project_id: str = Field(default="lexvault-dev")

    # OIDC / MFA configuration (GCP Identity Platform / Keycloak / Auth0)
    oidc_issuer: str = Field(default="https://securetoken.google.com/lexvault-dev")
    oidc_audience: str = Field(default="lexvault-legal-api")
    oidc_jwks_url: str = Field(default="")
    jwt_public_key_pem: str = Field(default="")  # Used when injected via Secret Manager or tests
    require_mfa_amr: bool = True

    # Session & Anti-Scraping Controls
    session_idle_timeout_seconds: int = 900       # 15 minutes
    session_absolute_timeout_seconds: int = 28800 # 8 hours
    rate_limit_requests_per_minute: int = 60
    rate_limit_case_study_per_hour: int = 20

    # Feature Flags
    case_studies_default_enabled: bool = False  # MUST remain False (OFF by default)

    # Secrets (never hard-coded; injected via Secret Manager in prod)
    audit_hmac_secret: SecretStr = Field(default=SecretStr("dev-only-override-via-secret-manager"))
    email_lookup_hmac_secret: SecretStr = Field(default=SecretStr("dev-only-email-hmac-override"))

    # Regional Database URLs (using least-privilege app_advisor_ro for advisor reads)
    db_url_in: SecretStr = Field(default=SecretStr("sqlite+aiosqlite:///./dev_in.db"))
    db_url_eu: SecretStr = Field(default=SecretStr("sqlite+aiosqlite:///./dev_eu.db"))
    db_url_us: SecretStr = Field(default=SecretStr("sqlite+aiosqlite:///./dev_us.db"))

    # Regional KMS Key URIs
    kms_key_in: str = "projects/lexvault-dev/locations/asia-south1/keyRings/legal-in/cryptoKeys/client-kek"
    kms_key_eu: str = "projects/lexvault-dev/locations/europe-west3/keyRings/legal-eu/cryptoKeys/client-kek"
    kms_key_us: str = "projects/lexvault-dev/locations/us-east4/keyRings/legal-us/cryptoKeys/client-kek"

    # Regional GCS Document Buckets
    gcs_bucket_in: str = "lexvault-docs-asia-south1"
    gcs_bucket_eu: str = "lexvault-docs-europe-west3"
    gcs_bucket_us: str = "lexvault-docs-us-east4"

    # Vertex AI Regional Endpoints (Zero Data Retention + Signed DPA)
    vertex_model_name: str = "gemini-2.0-flash"
    vertex_embedding_model: str = "text-embedding-005"
    vertex_zero_data_retention: bool = True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    if settings.app_env == "production":
        for secret_name, val in [
            ("audit_hmac_secret", settings.audit_hmac_secret.get_secret_value()),
            ("email_lookup_hmac_secret", settings.email_lookup_hmac_secret.get_secret_value()),
        ]:
            if val.startswith("dev-only"):
                raise RuntimeError(f"Insecure default secret detected in production for {secret_name}")
    return settings
