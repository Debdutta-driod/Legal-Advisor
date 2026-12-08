"""Grounded RAG Summary & Q&A service using in-region Vertex AI (ZDR + DPA + PII Redaction)."""

import re
import time
from typing import Protocol

from app.core.config import ResidencyRegion, Settings
from app.core.residency import resolve_residency
from app.crypto.anonymizer import anonymize_text
from app.models.schemas import CitedSource, LEGAL_DISCLAIMER, StructuredAiResponse
from app.services.history_service import DecryptedClientHistory


class LLMClient(Protocol):
    def generate_grounded_answer(
        self,
        vertex_location: str,
        model_name: str,
        system_prompt: str,
        redacted_context: str,
        question: str | None,
    ) -> dict: ...


class VertexAIProvider:
    """Production Google Cloud Vertex AI client pinned to the client's residency region."""

    def __init__(self, project_id: str) -> None:
        self._project_id = project_id

    def generate_grounded_answer(
        self,
        vertex_location: str,
        model_name: str,
        system_prompt: str,
        redacted_context: str,
        question: str | None,
    ) -> dict:
        import vertexai
        from vertexai.generative_models import GenerativeModel, GenerationConfig
        import json

        vertexai.init(project=self._project_id, location=vertex_location)
        model = GenerativeModel(model_name, system_instruction=system_prompt)
        prompt = f"CONTEXT:\n{redacted_context}\n\nQUESTION:\n{question or 'Provide a complete history summary.'}"
        resp = model.generate_content(
            prompt,
            generation_config=GenerationConfig(
                temperature=0.0,
                response_mime_type="application/json",
            ),
        )
        return json.loads(resp.text)


class DeterministicGroundedRAGProvider:
    """
    Local deterministic grounded synthesizer for dev/test environments.
    Strictly extracts ONLY facts present in `redacted_context`; returns
    'Not found in the records.' if a question's terms are absent.
    """

    def generate_grounded_answer(
        self,
        vertex_location: str,
        model_name: str,
        system_prompt: str,
        redacted_context: str,
        question: str | None,
    ) -> dict:
        lines = [ln.strip() for ln in redacted_context.splitlines() if ln.strip()]
        if not lines:
            return {
                "summary": "Not found in the records.",
                "key_facts": [],
                "timeline": [],
                "outcome": "Not found in the records.",
                "relevance": "No client history records were available.",
                "confidence_note": "Low confidence — zero matching records retrieved.",
            }

        if question:
            keywords = {
                w.lower()
                for w in re.findall(r"[a-zA-Z]{4,}", question)
                if w.lower() not in {"what", "when", "where", "which", "about", "client", "history", "does", "have", "there", "this", "that", "with"}
            }
            matched = [ln for ln in lines if any(kw in ln.lower() for kw in keywords)]
            if not matched:
                return {
                    "summary": "Not found in the records.",
                    "key_facts": [],
                    "timeline": [],
                    "outcome": "Not found in the records.",
                    "relevance": "The asked topic does not appear in retrieved client records.",
                    "confidence_note": "High grounding confidence — abstained because requested facts are absent from retrieved records.",
                }
            selected = matched[:6]
        else:
            selected = lines[:8]

        case_lines = [ln for ln in selected if ln.startswith("[CASE")]
        timeline_lines = [ln for ln in lines if ln.startswith("[CASE") or ln.startswith("[CONSULTATION")]
        outcomes = [ln for ln in lines if "Outcome:" in ln]

        return {
            "summary": " ".join(selected[:3]),
            "key_facts": selected[:5],
            "timeline": timeline_lines[:6],
            "outcome": outcomes[0] if outcomes else "Not found in the records.",
            "relevance": "Directly grounded in retrieved client case, consultation, and document records.",
            "confidence_note": f"Grounded in {len(lines)} retrieved record entries with zero external extrapolation.",
        }


class RagHistoryService:
    SYSTEM_PROMPT = (
        "You are a legal history summarization assistant. "
        "ONLY state facts directly present in CONTEXT. "
        "If the requested information is not in CONTEXT, respond with 'Not found in the records.' "
        "NEVER invent case names, citations, statutes, or outcomes. "
        "Respond in plain professional language."
    )

    def __init__(self, settings: Settings, llm_client: LLMClient | None = None) -> None:
        self._settings = settings
        if llm_client is not None:
            self._llm = llm_client
        elif settings.app_env in {"production", "staging"}:
            self._llm = VertexAIProvider(settings.gcp_project_id)
        else:
            self._llm = DeterministicGroundedRAGProvider()

    def answer_from_history(
        self,
        history: DecryptedClientHistory,
        region: ResidencyRegion,
        question: str | None = None,
        case_id_filter: str | None = None,
    ) -> StructuredAiResponse:
        t0 = time.perf_counter()
        if not self._settings.vertex_zero_data_retention:
            raise RuntimeError("Vertex AI Zero Data Retention must be enabled before sending data")

        res = resolve_residency(region, self._settings)
        known_names = [history.full_name]
        known_ids = [history.national_id]

        chunks: list[str] = []
        sources: list[CitedSource] = []

        for c in history.cases:
            if case_id_filter and str(c["case_id"]) != str(case_id_filter):
                continue
            raw_chunk = (
                f"[CASE {c['case_number_mask']}] Filed: {c['filed_date']} | "
                f"Type: {c['case_type']} | Court: {c['court_name']} ({c['jurisdiction']}) | "
                f"Title: {c['case_title']} | Notes: {c['case_notes']} | "
                f"Outcome: {c['outcome_category']} - {c['outcome_detail']} (Status: {c['status']})"
            )
            redacted = anonymize_text(raw_chunk, known_names=known_names, known_ids=known_ids, preserve_years_only=False)
            chunks.append(redacted.sanitized_text)
            sources.append(
                CitedSource(
                    record_id=str(c["case_id"]),
                    record_type="case",
                    label=f"{c['case_number_mask']} ({c['case_type']})",
                )
            )

        for cons in history.consultations:
            if case_id_filter and cons["case_id"] and str(cons["case_id"]) != str(case_id_filter):
                continue
            raw_chunk = (
                f"[CONSULTATION {cons['consulted_at'].date()}] "
                f"Notes: {cons['notes']} | Advice: {cons['advice_given']}"
            )
            redacted = anonymize_text(raw_chunk, known_names=known_names, known_ids=known_ids, preserve_years_only=False)
            chunks.append(redacted.sanitized_text)
            sources.append(
                CitedSource(
                    record_id=str(cons["consultation_id"]),
                    record_type="consultation",
                    label=f"Consultation {cons['consulted_at'].date()}",
                )
            )

        for doc in history.documents:
            if case_id_filter and str(doc["case_id"]) != str(case_id_filter):
                continue
            raw_chunk = f"[DOCUMENT] Type: {doc['doc_type']} | Title: {doc['title']} | Uploaded: {doc['uploaded_at'].date()}"
            redacted = anonymize_text(raw_chunk, known_names=known_names, known_ids=known_ids, preserve_years_only=False)
            chunks.append(redacted.sanitized_text)
            sources.append(
                CitedSource(
                    record_id=str(doc["document_id"]),
                    record_type="document_metadata",
                    label=f"{doc['doc_type']}: {doc['title']}",
                )
            )

        redacted_context = "\n".join(chunks)
        redacted_question = (
            anonymize_text(question, known_names=known_names, known_ids=known_ids).sanitized_text
            if question
            else None
        )

        result = self._llm.generate_grounded_answer(
            vertex_location=res.vertex_location,
            model_name=self._settings.vertex_model_name,
            system_prompt=self.SYSTEM_PROMPT,
            redacted_context=redacted_context,
            question=redacted_question,
        )

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return StructuredAiResponse(
            summary=result["summary"],
            key_facts=result["key_facts"],
            timeline=result["timeline"],
            outcome=result["outcome"],
            relevance=result["relevance"],
            confidence_note=result["confidence_note"],
            sources_used=sources if result["summary"] != "Not found in the records." else [],
            disclaimer=LEGAL_DISCLAIMER,
            pii_redacted_before_llm=True,
            vertex_region=res.vertex_location,
            zero_data_retention=True,
            response_ms=elapsed_ms,
        )
