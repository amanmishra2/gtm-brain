"""Settings read from the environment. In Cloud Run, every secret is mounted from Secret Manager."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

Secret = Annotated[str, Field(repr=False)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # True runs offline: regex DLP, sample model replies, and no outside writes. Webhook checks stay on.
    dry_run: bool = False
    public_base_url: str = "http://localhost:8080"
    repo_root: Path = Path(__file__).resolve().parent.parent
    git_commit_sha: str = "dev-local"

    # Google Cloud. Prompts name a tier, and this is the only place a tier maps to a model ID.
    gcp_project_id: str = ""
    gcp_vertex_region: str = "us"
    claude_sonnet_model: str = "claude-sonnet-5-5"
    claude_haiku_model: str = "claude-haiku-5-5"
    bq_raw_dataset: str = "raw_clean"
    bq_views_dataset: str = "brain_views"
    dlp_timeout_seconds: float = 2.0
    speech_region: str = "us-central1"
    cron_service_account: str = ""

    # Keyed identity lookup. Set the previous key only while a rotation is in progress.
    pg_lookup_dsn: Secret = ""
    identity_hmac_key: Secret = ""
    identity_hmac_key_previous: Secret = ""

    hubspot_access_token: Secret = ""
    hubspot_webhook_secret: Secret = ""
    freshdesk_domain: str = ""
    freshdesk_api_key: Secret = ""
    freshdesk_webhook_token: Secret = ""
    calls_webhook_secret: Secret = ""
    slack_bot_token: Secret = ""
    slack_signing_secret: Secret = ""
    slack_alerts_channel: str = ""
    slack_weekly_channel: str = ""
    slack_cx_oncall_group: str = ""
    gmail_service_account: str = ""

    # Outreach circuit breaker. sql/bigquery/vw_marketplace_360.sql uses the same numbers.
    breaker_tickets_24h: int = 3
    breaker_csat_floor: float = 2.5

    def model_id(self, tier: Literal["sonnet", "haiku"]) -> str:
        return {"sonnet": self.claude_sonnet_model, "haiku": self.claude_haiku_model}[tier]

    def require_production_values(self) -> None:
        optional = {"identity_hmac_key_previous", "slack_cx_oncall_group"}
        empty = [name for name, value in self.model_dump().items() if value == "" and name not in optional]
        if self.public_base_url.startswith("http://"):
            empty.append("public_base_url (https)")
        if empty:
            raise RuntimeError(f"missing settings: {', '.join(sorted(empty))}")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
