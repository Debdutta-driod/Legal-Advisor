"""AES-256-GCM per-client envelope encryption, field-level crypto, and crypto-shredding."""

from dataclasses import dataclass
from datetime import datetime, timezone
import os
import uuid

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import ResidencyRegion
from app.crypto.kms import KMSProvider


@dataclass
class ClientKeyRecord:
    client_id: uuid.UUID
    residency: ResidencyRegion
    kms_key_uri: str
    wrapped_dek: bytes | None
    key_version: int
    shredded_at: datetime | None = None


class EnvelopeEncryptionService:
    """
    Implements per-client AES-256-GCM envelope encryption:
    - Each client gets a unique 256-bit DEK.
    - The DEK is wrapped by the regional Cloud KMS KEK with AAD binding (client_id + residency).
    - Each encrypted database field / document blob uses a unique 96-bit nonce and field-level AAD.
    """

    def __init__(self, kms: KMSProvider) -> None:
        self._kms = kms

    @staticmethod
    def _key_aad(client_id: uuid.UUID, residency: ResidencyRegion) -> bytes:
        return f"client:{client_id}|region:{residency.value}".encode("utf-8")

    @staticmethod
    def _field_aad(client_id: uuid.UUID, field_name: str, key_version: int) -> bytes:
        return f"client:{client_id}|field:{field_name}|v:{key_version}".encode("utf-8")

    def create_client_key(
        self,
        client_id: uuid.UUID,
        residency: ResidencyRegion,
        kms_key_uri: str,
    ) -> ClientKeyRecord:
        dek = AESGCM.generate_key(bit_length=256)
        wrapped = self._kms.wrap_dek(
            kms_key_uri=kms_key_uri,
            plaintext_dek=dek,
            aad=self._key_aad(client_id, residency),
        )
        return ClientKeyRecord(
            client_id=client_id,
            residency=residency,
            kms_key_uri=kms_key_uri,
            wrapped_dek=wrapped,
            key_version=1,
        )

    def unwrap_client_dek(self, key_record: ClientKeyRecord) -> bytearray:
        if key_record.shredded_at is not None or key_record.wrapped_dek is None:
            raise PermissionError("Client encryption key has been crypto-shredded")
        raw = self._kms.unwrap_dek(
            kms_key_uri=key_record.kms_key_uri,
            wrapped_dek=key_record.wrapped_dek,
            aad=self._key_aad(key_record.client_id, key_record.residency),
        )
        return bytearray(raw)

    def encrypt_field(
        self,
        key_record: ClientKeyRecord,
        field_name: str,
        plaintext: str,
    ) -> bytes:
        dek_buf = self.unwrap_client_dek(key_record)
        try:
            nonce = os.urandom(12)
            aad = self._field_aad(key_record.client_id, field_name, key_record.key_version)
            ct = AESGCM(bytes(dek_buf)).encrypt(nonce, plaintext.encode("utf-8"), aad)
            return nonce + ct
        finally:
            for i in range(len(dek_buf)):
                dek_buf[i] = 0

    def decrypt_field(
        self,
        key_record: ClientKeyRecord,
        field_name: str,
        ciphertext_blob: bytes,
    ) -> str:
        dek_buf = self.unwrap_client_dek(key_record)
        try:
            nonce, ct = ciphertext_blob[:12], ciphertext_blob[12:]
            aad = self._field_aad(key_record.client_id, field_name, key_record.key_version)
            pt = AESGCM(bytes(dek_buf)).decrypt(nonce, ct, aad)
            return pt.decode("utf-8")
        finally:
            for i in range(len(dek_buf)):
                dek_buf[i] = 0

    def encrypt_bytes(
        self,
        key_record: ClientKeyRecord,
        object_name: str,
        payload: bytes,
    ) -> bytes:
        dek_buf = self.unwrap_client_dek(key_record)
        try:
            nonce = os.urandom(12)
            aad = self._field_aad(key_record.client_id, f"doc:{object_name}", key_record.key_version)
            return nonce + AESGCM(bytes(dek_buf)).encrypt(nonce, payload, aad)
        finally:
            for i in range(len(dek_buf)):
                dek_buf[i] = 0

    def decrypt_bytes(
        self,
        key_record: ClientKeyRecord,
        object_name: str,
        encrypted_blob: bytes,
    ) -> bytes:
        dek_buf = self.unwrap_client_dek(key_record)
        try:
            nonce, ct = encrypted_blob[:12], encrypted_blob[12:]
            aad = self._field_aad(key_record.client_id, f"doc:{object_name}", key_record.key_version)
            return AESGCM(bytes(dek_buf)).decrypt(nonce, ct, aad)
        finally:
            for i in range(len(dek_buf)):
                dek_buf[i] = 0

    def rotate_wrapped_dek(self, key_record: ClientKeyRecord, new_kms_key_uri: str) -> ClientKeyRecord:
        """Re-wraps existing DEK under a rotated Cloud KMS KEK version without re-encrypting all blobs."""
        dek_buf = self.unwrap_client_dek(key_record)
        try:
            new_wrapped = self._kms.wrap_dek(
                kms_key_uri=new_kms_key_uri,
                plaintext_dek=bytes(dek_buf),
                aad=self._key_aad(key_record.client_id, key_record.residency),
            )
            return ClientKeyRecord(
                client_id=key_record.client_id,
                residency=key_record.residency,
                kms_key_uri=new_kms_key_uri,
                wrapped_dek=new_wrapped,
                key_version=key_record.key_version,
                shredded_at=None,
            )
        finally:
            for i in range(len(dek_buf)):
                dek_buf[i] = 0

    @staticmethod
    def crypto_shred(key_record: ClientKeyRecord) -> ClientKeyRecord:
        """Irreversibly destroys the wrapped DEK for DPDP Act 2023 / GDPR erasure."""
        return ClientKeyRecord(
            client_id=key_record.client_id,
            residency=key_record.residency,
            kms_key_uri=key_record.kms_key_uri,
            wrapped_dek=None,
            key_version=key_record.key_version,
            shredded_at=datetime.now(timezone.utc),
        )
