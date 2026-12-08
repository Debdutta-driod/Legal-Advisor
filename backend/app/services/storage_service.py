"""Encrypted Cloud Storage (GCS) service with single-document view-only streaming."""

import hashlib
from typing import Protocol
import uuid

from app.core.config import ResidencyRegion, Settings
from app.core.residency import resolve_residency
from app.crypto.envelope import ClientKeyRecord, EnvelopeEncryptionService


class ObjectStoreBackend(Protocol):
    def put_object(self, bucket: str, path: str, data: bytes) -> None: ...
    def get_object(self, bucket: str, path: str) -> bytes: ...


class InMemoryObjectStore:
    """Dev/test object store simulating regional GCS buckets."""

    def __init__(self) -> None:
        self._buckets: dict[tuple[str, str], bytes] = {}

    def put_object(self, bucket: str, path: str, data: bytes) -> None:
        self._buckets[(bucket, path)] = data

    def get_object(self, bucket: str, path: str) -> bytes:
        key = (bucket, path)
        if key not in self._buckets:
            raise FileNotFoundError(f"Object {path} not found in {bucket}")
        return self._buckets[key]


class GCSObjectStore:
    """Production Google Cloud Storage backend pinned to regional CMEK bucket."""

    def __init__(self) -> None:
        from google.cloud import storage

        self._client = storage.Client()

    def put_object(self, bucket: str, path: str, data: bytes) -> None:
        blob = self._client.bucket(bucket).blob(path)
        blob.upload_from_string(data, content_type="application/octet-stream")

    def get_object(self, bucket: str, path: str) -> bytes:
        blob = self._client.bucket(bucket).blob(path)
        return blob.download_as_bytes()


class EncryptedDocumentStorageService:
    """
    Stores and streams client legal documents using:
    1. Regional GCS bucket (CMEK at infrastructure layer)
    2. Per-client AES-256-GCM envelope encryption (application layer)
    3. Strictly single-document inline streaming (bulk export blocked)
    """

    def __init__(self, envelope: EnvelopeEncryptionService, backend: ObjectStoreBackend, settings: Settings) -> None:
        self._envelope = envelope
        self._backend = backend
        self._settings = settings

    def store_encrypted_document(
        self,
        key_record: ClientKeyRecord,
        document_id: uuid.UUID,
        plaintext_bytes: bytes,
    ) -> tuple[str, str, str]:
        res = resolve_residency(key_record.residency, self._settings)
        object_path = f"clients/{key_record.client_id}/docs/{document_id}.enc"
        sha256_plain = hashlib.sha256(plaintext_bytes).hexdigest()
        encrypted_blob = self._envelope.encrypt_bytes(key_record, object_path, plaintext_bytes)
        self._backend.put_object(res.gcs_bucket, object_path, encrypted_blob)
        return res.gcs_bucket, object_path, sha256_plain

    def stream_single_document_decrypted(
        self,
        key_record: ClientKeyRecord,
        bucket: str,
        object_path: str,
        expected_residency: ResidencyRegion,
    ) -> bytes:
        res = resolve_residency(expected_residency, self._settings)
        if bucket != res.gcs_bucket:
            raise PermissionError("Cross-region document access denied by residency policy")
        encrypted_blob = self._backend.get_object(bucket, object_path)
        return self._envelope.decrypt_bytes(key_record, object_path, encrypted_blob)
