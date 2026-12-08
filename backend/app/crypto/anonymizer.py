"""Deterministic PII anonymizer & scrubber before AI inference or case-study ingestion."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class AnonymizationResult:
    sanitized_text: str
    redactions_applied: int


# Regex patterns covering emails, phones, national IDs (Aadhaar/PAN/SSN), addresses, exact dates
_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL_REDACTED]"),
    ("PAN_ID", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"), "[NATIONAL_ID_REDACTED]"),
    ("AADHAAR", re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "[NATIONAL_ID_REDACTED]"),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[NATIONAL_ID_REDACTED]"),
    ("PHONE", re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4}\b"), "[PHONE_REDACTED]"),
    # Exact calendar dates generalized to prevent re-identification
    ("ISO_DATE", re.compile(r"\b(\d{4})-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])\b"), r"[YEAR_\1]"),
    ("SLASH_DATE", re.compile(r"\b(?:0?[1-9]|[12]\d|3[01])/(?:0?[1-9]|1[0-2])/(\d{4})\b"), r"[YEAR_\1]"),
    (
        "ADDRESS",
        re.compile(
            r"\b\d{1,5}\s+[A-Za-z0-9.\s]{2,40}\s+(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Boulevard|Blvd|Nagar|Marg)\b",
            re.IGNORECASE,
        ),
        "[ADDRESS_REDACTED]",
    ),
]


def anonymize_text(
    text: str,
    known_names: list[str] | None = None,
    known_ids: list[str] | None = None,
    preserve_years_only: bool = True,
) -> AnonymizationResult:
    """
    Scrubs explicit client identifiers (names, national IDs) plus structured PII patterns
    so zero raw PII ever crosses to Vertex AI or appears in case studies.
    """
    sanitized = text
    count = 0

    for idx, name in enumerate(known_names or [], start=1):
        clean_name = name.strip()
        if len(clean_name) >= 2:
            pattern = re.compile(re.escape(clean_name), re.IGNORECASE)
            sanitized, n = pattern.subn(f"[PARTY_{idx}]", sanitized)
            count += n

    for ident in known_ids or []:
        clean_id = ident.strip()
        if len(clean_id) >= 3:
            pattern = re.compile(re.escape(clean_id), re.IGNORECASE)
            sanitized, n = pattern.subn("[ID_REDACTED]", sanitized)
            count += n

    for label, pattern, replacement in _PATTERNS:
        if not preserve_years_only and label in {"ISO_DATE", "SLASH_DATE"}:
            continue
        sanitized, n = pattern.subn(replacement, sanitized)
        count += n

    return AnonymizationResult(sanitized_text=sanitized, redactions_applied=count)


def contains_residual_pii(text: str) -> list[str]:
    """Verification gate for case studies before ingestion or UI display."""
    findings: list[str] = []
    for label, pattern, _ in _PATTERNS:
        if label in {"ISO_DATE", "SLASH_DATE"}:
            continue
        if pattern.search(text):
            findings.append(label)
    return findings


def mask_sensitive_value(value: str, visible_tail: int = 4) -> str:
    """UI-safe default masking for PII fields (revealed only on explicit audited action)."""
    cleaned = value.strip()
    if len(cleaned) <= visible_tail:
        return "*" * len(cleaned)
    return ("*" * max(4, len(cleaned) - visible_tail)) + cleaned[-visible_tail:]
