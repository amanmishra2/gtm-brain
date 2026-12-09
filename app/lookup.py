"""Keyed-hash identity lookup inside the care perimeter.

A plain SHA-256 of a US phone number can be reversed by hashing every possible number. HMAC-SHA256 with a
secret key cannot, as long as the key stays in Secret Manager and out of BigQuery.
"""

import hashlib
import hmac
import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)

MIN_KEY_BYTES = 32


@dataclass(frozen=True)
class Attribution:
    account_key: str = "unmapped"
    account_type: str = "UNMAPPED"
    state_code: str = "UNKNOWN"
    specialty: str = "UNKNOWN"

    @property
    def mapped(self) -> bool:
        return self.account_type != "UNMAPPED"


def normalize_email(email: str) -> str:
    return email.strip().lower()


def normalize_phone(phone: str) -> str:
    """Returns E.164. Ten digits are assumed to be a US number."""
    digits = re.sub(r"\D", "", phone)
    return f"+1{digits}" if len(digits) == 10 else f"+{digits}"


def keyed_hash(value: str, key: str) -> str:
    if len(key.encode()) < MIN_KEY_BYTES:
        raise ValueError(f"IDENTITY_HMAC_KEY must be at least {MIN_KEY_BYTES} bytes")
    return hmac.new(key.encode(), value.encode(), hashlib.sha256).hexdigest()


class IdentityLookup:
    def __init__(self, dsn: str, key: str, previous_key: str = "") -> None:
        self._dsn = dsn
        self._keys = [k for k in (key, previous_key) if k]
        if not self._keys:
            raise ValueError("IDENTITY_HMAC_KEY is not set")

    def resolve(self, email: str | None, phone: str | None) -> Attribution:
        """Returns routing fields only. If the database is down the ticket is still triaged, as unmapped."""
        email_hmacs = [keyed_hash(normalize_email(email), k) for k in self._keys] if email else []
        phone_hmacs = [keyed_hash(normalize_phone(phone), k) for k in self._keys] if phone else []
        if not email_hmacs and not phone_hmacs:
            return Attribution()

        import psycopg

        try:
            with psycopg.connect(self._dsn, connect_timeout=3) as conn:
                row = conn.execute(
                    "SELECT account_key, account_type, state_code, specialty"
                    " FROM analytics.resolve_account(%s::text[], %s::text[], %s)",
                    (email_hmacs, phone_hmacs, normalize_email(email).rpartition("@")[2] if email else None),
                ).fetchone()
        except psycopg.Error as exc:
            logger.error("identity lookup failed: %s", type(exc).__name__)
            return Attribution()
        return Attribution(*row) if row else Attribution()
