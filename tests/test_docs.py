"""The documents are inputs to the service, so they are tested like code."""

import re
import shutil

import pytest

from app.config import Settings
from app.models import SKILL_SCHEMAS
from app.offline import fill_page, run_samples
from app.validator import validate_repo
from tests.conftest import ROOT


def test_the_repo_passes_its_own_checklist():
    assert validate_repo(ROOT) == []


@pytest.mark.parametrize("page", sorted((ROOT / "outputs").glob("output_*.md")), ids=lambda p: p.stem)
def test_output_pages_show_what_the_code_prints(page):
    text = page.read_text(encoding="utf-8")
    assert fill_page(text, run_samples(ROOT)[page.name]) == text, "run: python -m app.offline --write"


@pytest.mark.parametrize(
    ("file", "old", "new", "problem"),
    [
        ("context/pricing_and_economics.md", "$580 a month", "[PLACEHOLDER: price]", "unfilled placeholder"),
        ("playbooks/battlecards.md", "last_updated: 2026-12-08", "last_updated: soon", "not a YYYY-MM-DD date"),
        ("playbooks/battlecards.md", "owner: Sales lead and content marketer\n", "", "missing owner"),
        ("context/icp_and_personas.md", "CA, NY, TX", "call 212-867-5309", "phone number"),
        ("context/icp_and_personas.md", "CA, NY, TX", "write to pat@gmail.com", "email outside example domains"),
        ("context/README.md", "](icp_and_personas.md)", "](gone.md)", "broken link gone.md"),
        ("prompts/skill_01_pre_call_brief.md", "support_context, ", "", "JSON KEYS do not match PreCallBrief"),
        (
            "prompts/skill_01_pre_call_brief.md",
            "- playbooks/battlecards.md",
            "- playbooks/gone.md",
            "FileNotFoundError",
        ),
        ("playbooks/outbound_and_compliance_rules.md", "`FDA_CLEARED`", "`FDA`", "red lines differ"),
        ("market_memory/win_loss_and_churn_taxonomy.md", "`video_tech`", "`video`", "theme tags differ"),
    ],
)
def test_the_validator_catches_a_broken_file(tmp_path, file, old, new, problem):
    skip = shutil.ignore_patterns(".git", "*.zip", "recruiter-review-gtm-brain", "__pycache__", ".venv")
    root = shutil.copytree(ROOT, tmp_path / "repo", ignore=skip)
    text = (root / file).read_text(encoding="utf-8")
    assert old in text
    (root / file).write_text(text.replace(old, new), encoding="utf-8")
    assert any(problem in found for found in validate_repo(root)), validate_repo(root)


def test_breaker_thresholds_match_the_sql():
    sql = (ROOT / "sql/bigquery/vw_marketplace_360.sql").read_text(encoding="utf-8")
    settings = Settings(_env_file=None)
    assert int(re.search(r"tickets_24h, 0\) >= (\d+)", sql)[1]) == settings.breaker_tickets_24h
    assert float(re.search(r"avg_csat_30d, 5\.0\) <= ([\d.]+)", sql)[1]) == settings.breaker_csat_floor


@pytest.mark.parametrize("schema", SKILL_SCHEMAS.values(), ids=lambda s: s.__name__)
def test_every_schema_converts_to_the_structured_output_format(schema):
    import anthropic

    converted = anthropic.transform_schema(schema)
    assert converted["additionalProperties"] is False
    assert set(converted["required"]) == set(schema.model_fields)
