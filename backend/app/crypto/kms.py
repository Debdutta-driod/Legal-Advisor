"""Cloud KMS abstraction with regional GCP Cloud KMS and strict dev/test local provider."""

import os
from typing import Protocol
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import Settings


class KMSProvider(Protocol):
    def wrap_dek(self, kms_key_uri: str, plaintext_dek: bytes, aad: bytes) -> bytes: ...
    def unwrap_dek(self, kms_key_uri: str, wrapped_dek: bytes, aad: bytes) -> bytes: ...


class GCPCloudKMSProvider:
    """Production envelope key wrapper backed by regional Google Cloud KMS."""

    def __init__(self) -> None:
        from google.cloud import kms  # lazy import so dev/test runs without network

        self._client = kms.KeyManagementServiceClient()

    def wrap_dek(self, kms_key_uri: str, plaintext_dek: bytes, aad: bytes) -> bytes:
        response = self._client.encrypt(
            request={
                "name": kms_key_uri,
                "plaintext": plaintext_dek,
                "additional_authenticated_data": aad,
            }
        )
        return bytes(response.ciphertext)

    def unwrap_dek(self, kms_key_uri: str, wrapped_dek: bytes, aad: bytes) -> bytes:
        response = self._client.decrypt(
            request={
                "name": kms_key_uri,
                "ciphertext": wrapped_dek,
                "additional_authenticated_data": aad,
            }
        )
        return bytes(response.plaintext)


class LocalDevKMSProvider:
    """
    In-memory KMS emulator strictly for dev/test environments.
    Simulates distinct regional KEKs and AAD verification.
    """

    def __init__(self, app_env: str) -> None:
        if app_env == "production":
            raise RuntimeError("LocalDevKMSProvider is strictly forbidden in production")
        self._regional_keks: dict[str, bytes] = {}

    def _get_kek(self, kms_key_uri: str) -> bytes:
        if kms_key_uri not in self._regional_keks:
            self._regional_keks[kms_key_uri] = AESGCM.generate_key(bit_length=256)
        return self._regional_keks[kms_key_uri]

    def wrap_dek(self, kms_key_uri: str, plaintext_dek: bytes, aad: bytes) -> bytes:
        kek = self._get_kek(kms_key_uri)
        nonce = os.urandom(12)
        ct = AESGCM(kek).encrypt(nonce, plaintext_dek, aad)
        return nonce + ct

    def unwrap_dek(self, kms_key_uri: str, wrapped_dek: bytes, aad: bytes) -> bytes:
        kek = self._get_kek(kms_key_uri)
        nonce, ct = wrapped_dek[:12], wrapped_dek[12:]
        return AESGCM(kek).decrypt(nonce, ct, aad)


_local_dev_kms: LocalDevKMSProvider | None = None


def get_kms_provider(settings: Settings) -> KMSProvider:
    global _local_dev_kms
    if settings.app_env in {"production", "staging"}:
        return GCPCloudKMSProvider()
    if _local_dev_kms is None:
        _local_dev_kms = LocalDevKMSProvider(settings.app_env)
    return _local_dev_kms
