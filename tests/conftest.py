import json
from pathlib import Path

import pytest

from app.config import Settings
from app.offline import offline_services
from app.workflows import Services

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def settings() -> Settings:
    """Ignores any local .env, so the tests never see real credentials."""
    return Settings(_env_file=None, dry_run=True, slack_cx_oncall_group="SONCALL")


@pytest.fixture
def services(settings: Settings) -> Services:
    return offline_services(settings)


def sample(schema: str) -> dict:
    return json.loads((ROOT / "outputs" / "samples" / f"{schema}.json").read_text(encoding="utf-8"))
