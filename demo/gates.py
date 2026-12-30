"""Local reference implementation of GTM Brain v2 gates and circuit-breaker logic.

Note: Production uses Google Cloud DLP (18 HIPAA Safe Harbor identifiers) with
fail-closed error handling. This module uses stdlib regex stand-ins for local
zero-key demonstration and unit testing.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any


class DLPUnavailableError(RuntimeError):
    """Raised when Cloud DLP cannot be reached (fail-closed behavior)."""


# Tier 0: Clinical emergency keywords (bypass LLM completely)
EMERGENCY_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bchest\s+pains?\b",
        r"\bshortness\s+of\s+breath\b",
        r"\bcan(?:'t|not)\s+breathe\b",
        r"\bsuicid\w*\b",
        r"\boverdos\w*\b",
        r"\bsevere\s+bleeding\b",
        r"\bhurt(?:ing)?\s+myself\b",
    )
]

# Gate 1 (Local stand-in): Formatted PHI/PII tokens
IDENTIFIER_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("[REDACTED_SSN]", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("[REDACTED_MRN]", re.compile(r"\b(?:MRN|PT|PAT)[-_]?\d{5,10}\b", re.IGNORECASE)),
    ("[REDACTED_EMAIL]", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("[REDACTED_PHONE]", re.compile(r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")),
]

# Gate 2: Prohibited claims aligned with context/rules_and_claims.md
PROHIBITED_CLAIMS: dict[str, re.Pattern[str]] = {
    "FDA_CLEARED": re.compile(r"\bfda[- ]?(?:cleared|approved)\b", re.IGNORECASE),
    "HIPAA_IMMUNITY": re.compile(
        r"\b(?:guaranteed\s+hipaa|100%\s+hipaa|audit[- ]proof|audit\s+immunity)\b",
        re.IGNORECASE,
    ),
    "MEDICAL_ADVICE": re.compile(
        r"\b(?:you\s+(?:likely\s+|probably\s+)?have\s+(?:diabetes|hypertension|depression|anxiety|cancer)|"
        r"i\s+recommend\s+(?:taking|stopping)\s+\w+)\b",
        re.IGNORECASE,
    ),
}

# Circuit-breaker thresholds matching sql/bq_vw_partner_360.sql
BREAKER_TICKETS_24H = 3
BREAKER_CSAT_FLOOR = 2.5
BREAKER_APP_ERRORS_7D = 20


@dataclass(frozen=True)
class GateResult:
    passed: bool
    scrubbed_text: str
    violations: list[str]
    emergency_bypass: bool = False


def detect_clinical_emergency(text: str) -> bool:
    """Tier 0 check: runs on raw text before DLP or LLM inference."""
    return any(p.search(text) for p in EMERGENCY_PATTERNS)


def hash_identifier(value: str) -> str:
    """SHA-256 hash used for care-perimeter patient-to-partner lookup."""
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()


def scrub_identifiers(text: str, *, dlp_available: bool = True) -> str:
    """Gate 1 stand-in: fails closed if DLP is unavailable."""
    if not dlp_available:
        raise DLPUnavailableError(
            "Cloud DLP verification unavailable — workflow execution suspended for safety."
        )
    cleaned = text
    for token, pattern in IDENTIFIER_PATTERNS:
        cleaned = pattern.sub(token, cleaned)
    return cleaned


def lint_prohibited_claims(text: str) -> list[str]:
    """Gate 2 claims check against context/rules_and_claims.md."""
    return [name for name, pattern in PROHIBITED_CLAIMS.items() if pattern.search(text)]


def evaluate_circuit_breaker(partner: dict[str, Any]) -> tuple[bool, list[str]]:
    """Deterministic outreach suppression check mirroring brain_views.vw_partner_360."""
    reasons: list[str] = []
    if partner.get("pause_outreach"):
        reasons.append("manual_pause_outreach=TRUE")
    if (partner.get("open_p1_p2_count") or 0) > 0:
        reasons.append(f"open_p1_p2_count={partner['open_p1_p2_count']}")
    if (partner.get("tickets_24h") or 0) >= BREAKER_TICKETS_24H:
        reasons.append(f"tickets_24h={partner['tickets_24h']} (>={BREAKER_TICKETS_24H})")
    avg_csat = partner.get("avg_csat_30d")
    if avg_csat is not None and avg_csat <= BREAKER_CSAT_FLOOR:
        reasons.append(f"avg_csat_30d={avg_csat} (<={BREAKER_CSAT_FLOOR})")
    if (partner.get("app_errors_7d") or 0) >= BREAKER_APP_ERRORS_7D:
        reasons.append(f"app_errors_7d={partner['app_errors_7d']} (>={BREAKER_APP_ERRORS_7D})")
    return (len(reasons) > 0, reasons)


def run_inbound_gates(raw_text: str, *, dlp_available: bool = True) -> GateResult:
    """Runs Tier-0 emergency check followed by Gate 1A scrubbing."""
    if detect_clinical_emergency(raw_text):
        return GateResult(
            passed=False,
            scrubbed_text="",
            violations=["TIER_0_CLINICAL_EMERGENCY"],
            emergency_bypass=True,
        )
    scrubbed = scrub_identifiers(raw_text, dlp_available=dlp_available)
    return GateResult(passed=True, scrubbed_text=scrubbed, violations=[])


def run_outbound_gates(draft_text: str, *, dlp_available: bool = True) -> GateResult:
    """Runs Gate 1B outbound PHI check and Gate 2 prohibited-claims linter."""
    scrubbed = scrub_identifiers(draft_text, dlp_available=dlp_available)
    violations: list[str] = []
    if scrubbed != draft_text:
        violations.append("OUTBOUND_PHI_DETECTED")
    violations.extend(lint_prohibited_claims(draft_text))
    return GateResult(passed=len(violations) == 0, scrubbed_text=scrubbed, violations=violations)
