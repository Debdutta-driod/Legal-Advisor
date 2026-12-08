"""OFF-by-default Similar Case Studies search over strictly anonymized corpora."""

from dataclasses import dataclass
import hashlib
import math
import re
from typing import Literal
import uuid

from fastapi import HTTPException, status

from app.crypto.anonymizer import anonymize_text, contains_residual_pii


@dataclass
class CaseStudyRecord:
    case_study_id: uuid.UUID
    source_type: Literal["public_judgment", "licensed_db", "anonymized_internal"]
    jurisdiction: str
    court: str
    decision_year: int
    case_type: str
    neutral_citation: str
    source_url: str
    anonymized_title: str
    anonymized_summary: str
    key_issues: list[str]
    outcome: str
    pii_verified_clean: bool
    embedding: list[float]


def compute_deterministic_embedding(text: str, dims: int = 64) -> list[float]:
    """
    Lightweight semantic token-projection embedding used in dev/test;
    production uses Vertex AI `text-embedding-005` (768-dim) + pgvector HNSW.
    """
    vec = [0.0] * dims
    tokens = re.findall(r"[a-z]{3,}", text.lower())
    if not tokens:
        return vec
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:2], "big") % dims
        sign = 1.0 if (digest[2] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class CaseStudyCorpusService:
    """
    Manages the Similar Case Studies corpus (Public Judgments, Licensed DBs,
    Anonymized Internal Archive). Rejects any record containing residual PII.
    """

    def __init__(self) -> None:
        self._records: list[CaseStudyRecord] = []

    def ingest_case_study(
        self,
        source_type: Literal["public_judgment", "licensed_db", "anonymized_internal"],
        jurisdiction: str,
        court: str,
        decision_year: int,
        case_type: str,
        neutral_citation: str,
        source_url: str,
        raw_title: str,
        raw_summary: str,
        key_issues: list[str],
        outcome: str,
        party_names_to_strip: list[str] | None = None,
    ) -> CaseStudyRecord:
        if not neutral_citation.strip() or not source_url.strip():
            raise ValueError("Every case study must have a verifiable neutral citation and source URL")

        clean_title = anonymize_text(raw_title, known_names=party_names_to_strip).sanitized_text
        clean_summary = anonymize_text(raw_summary, known_names=party_names_to_strip).sanitized_text
        clean_outcome = anonymize_text(outcome, known_names=party_names_to_strip).sanitized_text

        residual = contains_residual_pii(f"{clean_title} {clean_summary} {clean_outcome}")
        if residual:
            raise ValueError(f"Case study rejected due to residual PII: {residual}")

        embed_text = f"{case_type} {jurisdiction} {court} {' '.join(key_issues)} {clean_summary}"
        record = CaseStudyRecord(
            case_study_id=uuid.uuid4(),
            source_type=source_type,
            jurisdiction=jurisdiction,
            court=court,
            decision_year=decision_year,
            case_type=case_type,
            neutral_citation=neutral_citation,
            source_url=source_url,
            anonymized_title=clean_title,
            anonymized_summary=clean_summary,
            key_issues=key_issues,
            outcome=clean_outcome,
            pii_verified_clean=True,
            embedding=compute_deterministic_embedding(embed_text),
        )
        self._records.append(record)
        return record

    def search_top_5(
        self,
        opt_in: bool,
        case_context: dict,
        focus_query: str | None = None,
        source_filters: list[str] | None = None,
    ) -> tuple[str, list[tuple[CaseStudyRecord, float, str]]]:
        if not opt_in:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Similar Case Studies module is OFF by default; explicit advisor opt_in=true is required",
            )

        # Strip ALL client-identifying info before building similarity search vector
        raw_query = (
            f"{case_context['case_type']} {case_context['jurisdiction']} "
            f"{case_context['case_title']} {case_context['case_notes']} "
            f"{focus_query or ''}"
        )
        scrubbed = anonymize_text(
            raw_query,
            known_names=[case_context["client_full_name"]],
            known_ids=[case_context["client_national_id"]],
        )
        query_vec = compute_deterministic_embedding(scrubbed.sanitized_text)

        scored: list[tuple[CaseStudyRecord, float, str]] = []
        for rec in self._records:
            if not rec.pii_verified_clean:
                continue
            if source_filters and rec.source_type not in source_filters:
                continue
            # Double-check at read time that no residual PII leaks to UI
            if contains_residual_pii(f"{rec.anonymized_title} {rec.anonymized_summary}"):
                continue

            sim = cosine_similarity(query_vec, rec.embedding)
            # Slight jurisdiction & case_type relevance boost
            if rec.case_type.lower() == case_context["case_type"].lower():
                sim += 0.15
            if rec.jurisdiction.lower() == case_context["jurisdiction"].lower():
                sim += 0.10

            reason_parts = [f"Matched legal domain ({rec.case_type})"]
            if rec.jurisdiction.lower() == case_context["jurisdiction"].lower():
                reason_parts.append(f"same jurisdiction ({rec.jurisdiction})")
            if rec.key_issues:
                reason_parts.append(f"shared issues: {', '.join(rec.key_issues[:2])}")
            scored.append((rec, round(min(sim, 0.99), 4), "; ".join(reason_parts)))

        scored.sort(key=lambda item: item[1], reverse=True)
        return scrubbed.sanitized_text, scored[:5]
