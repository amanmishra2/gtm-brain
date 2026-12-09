"""Gate 1: fail-closed PHI scrubbing on the way in, and a PHI block on the way out.

Google Cloud DLP does the work in production. LocalRegexBackend is for tests and DRY_RUN only. It cannot
detect names, so it is never used as a runtime fallback: if Cloud DLP is down, the workflow stops.
"""

import logging
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Protocol

logger = logging.getLogger(__name__)

# Safe Harbor identifiers that can appear in free text. Photos, biometrics and scans only arrive as
# attachments, and the webhook handlers never read attachments.
OUTBOUND_INFO_TYPES = [
    "PERSON_NAME", "DATE_OF_BIRTH", "PHONE_NUMBER", "EMAIL_ADDRESS", "STREET_ADDRESS",
    "US_SOCIAL_SECURITY_NUMBER", "MEDICAL_RECORD_NUMBER", "US_HEALTHCARE_NPI",
    "US_MEDICARE_BENEFICIARY_ID_NUMBER", "US_DRIVERS_LICENSE_NUMBER", "PASSPORT", "CREDIT_CARD_NUMBER",
    "FINANCIAL_ACCOUNT_NUMBER", "VEHICLE_IDENTIFICATION_NUMBER", "IP_ADDRESS", "MAC_ADDRESS",
]  # fmt: skip
# States, dates and links are normal in a brief, so they are only scrubbed from inbound text.
INBOUND_INFO_TYPES = [*OUTBOUND_INFO_TYPES, "LOCATION", "DATE", "AGE", "URL"]

PATIENT_ID_PATTERN = r"\b(?:PT|MRN|PAT)[-_]?[0-9]{5,10}\b"

# Only a name or work email can be allowed through, and only if it belongs to the account being written about.
ALLOWLISTABLE = {"PERSON_NAME", "EMAIL_ADDRESS"}


class DLPFailClosedError(RuntimeError):
    """The scrubber errored or timed out. The workflow must stop."""

    def __init__(self, gate: str, cause: Exception) -> None:
        super().__init__(f"DLP unavailable at the {gate} gate ({type(cause).__name__})")
        self.gate = gate


class OutboundPHIDetectedError(RuntimeError):
    """Model output still contains an identifier. Nothing may be posted."""


@dataclass(frozen=True)
class Finding:
    info_type: str
    quote: str = field(repr=False)


class DLPBackend(Protocol):
    def deidentify(self, text: str) -> str: ...
    def inspect(self, text: str) -> list[Finding]: ...


class GoogleCloudDLPBackend:
    def __init__(self, project_id: str, timeout: float) -> None:
        from google.cloud import dlp_v2

        self._client = dlp_v2.DlpServiceClient()
        self._parent = f"projects/{project_id}/locations/us"
        self._timeout = timeout

    @staticmethod
    def _inspect_config(info_types: list[str], include_quote: bool = False) -> dict:
        return {
            "info_types": [{"name": name} for name in info_types],
            "custom_info_types": [
                {"info_type": {"name": "PATIENT_ID"}, "regex": {"pattern": PATIENT_ID_PATTERN}, "likelihood": "LIKELY"}
            ],
            "min_likelihood": "POSSIBLE",
            "include_quote": include_quote,
        }

    def deidentify(self, text: str) -> str:
        replace = {"primitive_transformation": {"replace_with_info_type_config": {}}}
        response = self._client.deidentify_content(
            request={
                "parent": self._parent,
                "inspect_config": self._inspect_config(INBOUND_INFO_TYPES),
                "deidentify_config": {"info_type_transformations": {"transformations": [replace]}},
                "item": {"value": text},
            },
            timeout=self._timeout,
            retry=None,  # the library's default retries a timeout for up to 5 minutes
        )
        return response.item.value

    def inspect(self, text: str) -> list[Finding]:
        response = self._client.inspect_content(
            request={
                "parent": self._parent,
                "inspect_config": self._inspect_config(OUTBOUND_INFO_TYPES, include_quote=True),
                "item": {"value": text},
            },
            timeout=self._timeout,
            retry=None,  # the library's default retries a timeout for up to 5 minutes
        )
        if response.result.findings_truncated:
            raise RuntimeError("too many findings to check")
        return [Finding(f.info_type.name, f.quote) for f in response.result.findings]


class LocalRegexBackend:
    """Offline stand-in for tests and DRY_RUN. Catches formatted identifiers, not names or addresses."""

    _PATTERNS = [
        ("US_SOCIAL_SECURITY_NUMBER", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
        ("PATIENT_ID", re.compile(PATIENT_ID_PATTERN)),
        ("EMAIL_ADDRESS", re.compile(r"\b[\w.%+-]+@[\w-]+(?:\.[\w-]+)+\b")),
        ("PHONE_NUMBER", re.compile(r"(?<!\w)(?:\+?1[-.\s]?)?(?:\(\d{3}\)\s?|\d{3}[-.\s]?)\d{3}[-.\s]?\d{4}\b")),
        ("DATE_OF_BIRTH", re.compile(r"\b(?:DOB|date of birth)[:\s]*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b", re.I)),
    ]

    def deidentify(self, text: str) -> str:
        for info_type, pattern in self._PATTERNS:
            text = pattern.sub(f"[{info_type}]", text)
        return text

    def inspect(self, text: str) -> list[Finding]:
        return [Finding(name, match.group()) for name, pattern in self._PATTERNS for match in pattern.finditer(text)]


class DLPFirewall:
    def __init__(self, backend: DLPBackend) -> None:
        self._backend = backend

    def scrub_inbound(self, text: str) -> str:
        """Gate 1A. Returns scrubbed text, or raises. Never returns the original on failure."""
        if not text.strip():
            return ""
        try:
            return self._backend.deidentify(text)
        except Exception as exc:
            logger.error("DLP scrub failed closed: %s", type(exc).__name__)
            raise DLPFailClosedError("inbound", exc) from exc

    def verify_outbound(self, text: str, allowed: Iterable[str] = ()) -> None:
        """Gate 1B. Raises if the text holds any identifier other than the allowed account names and emails."""
        try:
            findings = self._backend.inspect(text)
        except Exception as exc:
            logger.error("DLP inspect failed closed: %s", type(exc).__name__)
            raise DLPFailClosedError("outbound", exc) from exc
        allowed_text = [value.lower() for value in allowed if value]
        blocked = {
            f.info_type
            for f in findings
            if f.info_type not in ALLOWLISTABLE
            or not any(re.search(rf"(?<!\w){re.escape(f.quote.lower())}(?!\w)", value) for value in allowed_text)
        }
        if blocked:
            # Name the types only. The matched text must not reach logs or Slack.
            raise OutboundPHIDetectedError(f"outbound text contained {', '.join(sorted(blocked))}")
