"""Application-wide singleton container and FastAPI dependency providers."""

from functools import lru_cache

from app.core.config import Settings, get_settings
from app.crypto.envelope import EnvelopeEncryptionService
from app.crypto.kms import get_kms_provider
from app.services.case_study_service import CaseStudyCorpusService
from app.services.history_service import ClientHistoryService, LegalDataRepository
from app.services.legal_guidance_service import LegalPathwaysService
from app.services.rag_service import RagHistoryService
from app.services.storage_service import EncryptedDocumentStorageService, GCSObjectStore, InMemoryObjectStore


class ServiceContainer:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.kms = get_kms_provider(settings)
        self.envelope = EnvelopeEncryptionService(self.kms)
        self.repo = LegalDataRepository()
        self.object_store = (
            GCSObjectStore() if settings.app_env in {"production", "staging"} else InMemoryObjectStore()
        )
        self.storage = EncryptedDocumentStorageService(self.envelope, self.object_store, settings)
        self.history = ClientHistoryService(self.repo, self.envelope, settings)
        self.case_studies = CaseStudyCorpusService()
        self.rag = RagHistoryService(settings)
        self.legal_guidance = LegalPathwaysService()


@lru_cache(maxsize=1)
def get_container() -> ServiceContainer:
    return ServiceContainer(get_settings())
