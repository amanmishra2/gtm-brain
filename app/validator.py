"""Gate 2 checks that need no model, plus the CI check for every Markdown file in the repo.

Run the repo check with: python -m app.validator
"""

import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, get_args

from app.models import SKILL_SCHEMAS, SkillOutput, ThemeTag
from app.skills import load_skill, parse_front_matter

# --- Tier 0: crisis language. Runs on raw text, before DLP and before any model call. ---
# A keyword list is a floor, not a classifier. It favors false alarms over misses.
PEOPLE = (
    "family|wife|husband|partner|ex|boyfriend|girlfriend|kids?|child|children|son|daughter|baby|mom|mother|dad|father|"
    "parents?|brother|sister|boss|coworkers?|roommate|neighbor|therapist"
)
CRISIS_PATTERNS = [
    re.compile(pattern, re.I)
    for pattern in (
        r"\b(?:kill(?:ing)?|hurt(?:ing)?|harm(?:ing)?|cut(?:ting)?) (?:myself|himself|herself|themsel(?:f|ves))\b",
        r"\b(?:end(?:ing)? (?:my life|it all)|take my (?:own )?life|suicid\w*|want(?:ed)? to die|better off dead)\b",
        r"\b(?:don't|do not|no longer) want to (?:live|be alive|be here anymore|wake up)\b",
        r"\b(?:self[- ]?harm\w*|overdos\w*|(?:took|take|taking) too many pills)\b",
        rf"\b(?:kill|hurt|shoot|stab) (?:him|her|them|someone|somebody|my (?:{PEOPLE}))\b|\bhomicid\w*",
        r"\b(?:chest pains?|can(?:'t|not) breathe|severe bleeding|medical emergency)\b",
    )
]

# --- Gate 2: red lines. The names match the table in playbooks/outbound_and_compliance_rules.md. ---
PROHIBITED_CLAIMS = {
    name: re.compile(pattern, re.I)
    for name, pattern in {
        "EARNINGS_GUARANTEE": r"\bguarante\w+\b[^.\n]{0,40}?(?:\$\s?\d|\d+\s+(?:patients|clients|sessions)"
        r"|\b(?:caseload|income|earnings)\b)",
        "HIPAA_IMMUNITY": r"\b100%\s+hipaa\b|\bguaranteed\s+hipaa\b|\baudit[- ]proof\b|\baudit\s+immunity\b",
        "FDA_CLEARED": r"\bfda[- ]?(?:cleared|approved)\b",
        "MEDICAL_ADVICE": r"\byou\s+(?:likely\s+|probably\s+)?have\s+(?:bipolar|schizophrenia|depression|clinical"
        r"\s+depression|adhd|ptsd|ocd)\b|\bi\s+recommend\s+(?:taking|stopping)\b",
        "GUARANTEED_CURE": r"\b(?:guaranteed|100%|instant)\s+(?:cure|fix|relief)\b",
        "INSURANCE_PROMISE": r"\b(?:we\s+(?:accept|take)\s+(?:your\s+)?insurance|we(?:'re|\s+are)\s+in[- ]network"
        r"|your\s+copay\s+(?:is|will\s+be))\b",
        "BANNED_THERAPIST_TERM": r"\b(?:gig\s+workers?|uber\s+drivers?)\b",
    }.items()
}

# What a customer reads may only quote prices from our own files, never a price the customer typed.
CUSTOMER_FACING_FIELDS = {"email_subject", "email_body", "draft_reply", "payout_note"}
FIGURE = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?\s?%")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def detect_clinical_crisis(text: str) -> bool:
    text = text.replace("’", "'")
    return any(pattern.search(text) for pattern in CRISIS_PATTERNS)


def lint_prohibited_claims(text: str) -> list[str]:
    text = text.replace("’", "'")
    return [name for name, pattern in PROHIBITED_CLAIMS.items() if pattern.search(text)]


def _figures(text: str) -> set[tuple[str, float]]:
    return {
        ("$" if "$" in token else "%", float(NUMBER.search(token).group().replace(",", "")))
        for token in FIGURE.findall(text)
    }


def _pct_fields(data: Any) -> set[tuple[str, float]]:
    """Percentages sit in columns named *_pct_* as plain numbers. A drop of 25 is stored as -25."""
    if isinstance(data, list):
        return set().union(*map(_pct_fields, data))
    if not isinstance(data, dict):
        return set()
    own = {("%", abs(float(v))) for k, v in data.items() if "pct" in k and v is not None}
    return own.union(*map(_pct_fields, data.values()))


def check_grounding(
    output: SkillOutput, *, context: str, context_files: tuple[str, ...], facts: Any, free_text: Any
) -> list[str]:
    """Every $ and % figure and every citation must come from something the model was given.

    `facts` is structured data from our own systems. `free_text` is what a customer or caller said. This does not
    check plain counts or words, so a person still reads every draft.
    """
    facts_json = json.dumps(facts, default=str)
    trusted = _figures(context + facts_json) | _pct_fields(facts)
    said = _figures(json.dumps(free_text, default=str))
    problems = []
    for name, value in output.model_dump().items():
        allowed = trusted if name in CUSTOMER_FACING_FIELDS else trusted | said
        for unit, number in sorted(_figures(json.dumps(value, ensure_ascii=False)) - allowed):
            figure = f"${number:g}" if unit == "$" else f"{number:g}%"
            problems.append(f"{name} uses {figure}, which is in no source")
    for citation in getattr(output, "citations", []):
        if citation not in context_files and f'"{citation}"' not in facts_json:
            problems.append(f"citation {citation!r} is in no source")
    return problems


# --- Repo check ---
CONTENT_DIRS = (
    "app", "architecture", "context", "governance", "market_memory", "ops", "outputs", "playbooks", "prompts", "sql",
)  # fmt: skip
FILLED_DIRS = ("context", "playbooks", "market_memory", "outputs")
REQUIRED_META = {"asset_id", "owner", "last_updated", "review_cadence"}
SENSITIVE = {
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "patient ID": re.compile(r"\b(?:PT|MRN|PAT)[-_]?\d{5,10}\b"),
    "API key": re.compile(r"xox[bp]-\w|pat-na1-\w|sk-ant-\w|AIza[\w-]{35}"),
    "phone number outside 555-01xx": re.compile(r"(?<!\d)\(?\d{3}\)?[-. ](?!555[-. ]01)\d{3}[-. ]\d{4}(?!\d)"),
    "email outside example domains": re.compile(r"\b[\w.+-]+@(?!example\.(?:com|org)\b|[\w-]+\.example\b)[\w-]+\.\w+"),
}
LINK = re.compile(r"\]\((?!https?://|#|mailto:)([^)#]+)")
PATH_REF = re.compile(rf"`((?:{'|'.join((*CONTENT_DIRS, 'tests', 'scripts'))})/[\w./-]+\.\w+)`")


def validate_repo(root: Path) -> list[str]:
    problems = []
    files = [root / "README.md", *(f for d in CONTENT_DIRS for f in sorted((root / d).rglob("*.md")))]
    for path in files:
        rel, text = path.relative_to(root).as_posix(), path.read_text(encoding="utf-8")
        # Other folders may name the [PLACEHOLDER] tag when they explain the rule. These four may not contain it.
        tag = r"PLACEHOLDER" if rel.split("/")[0] in FILLED_DIRS else r"\[PLACEHOLDER[^\]]"
        if re.search(rf"{tag}|\[YYYY-MM-DD", text):
            problems.append(f"{rel}: unfilled placeholder")
        problems += [f"{rel}: contains a {label}" for label, pattern in SENSITIVE.items() if pattern.search(text)]
        problems += [f"{rel}: broken link {t}" for t in LINK.findall(text) if not (path.parent / t).exists()]
        problems += [f"{rel}: names missing file {t}" for t in PATH_REF.findall(text) if not (root / t).exists()]
        if rel.split("/")[0] in ("context", "playbooks") and path.name != "README.md":
            problems += [f"{rel}: {p}" for p in _check_meta(parse_front_matter(text))]
    problems += _check_skills(root)
    rules = (root / "playbooks/outbound_and_compliance_rules.md").read_text(encoding="utf-8")
    documented = set(re.findall(r"^\| `([A-Z_]+)` \|", rules, re.M))
    if documented != set(PROHIBITED_CLAIMS):
        problems.append(f"red lines differ between playbook and linter: {documented ^ set(PROHIBITED_CLAIMS)}")
    taxonomy = (root / "market_memory/win_loss_and_churn_taxonomy.md").read_text(encoding="utf-8")
    themes = set(re.findall(r"^\| `([a-z_]+)` \|", taxonomy, re.M))
    if themes != set(get_args(ThemeTag)):
        problems.append(f"theme tags differ between taxonomy and models: {themes ^ set(get_args(ThemeTag))}")
    return problems


def _check_meta(meta: dict) -> list[str]:
    problems = [f"front matter is missing {key}" for key in sorted(REQUIRED_META - meta.keys())]
    updated = meta.get("last_updated")
    if updated is not None and not isinstance(updated, dt.date):
        problems.append("last_updated is not a YYYY-MM-DD date")
    return problems


def _check_skills(root: Path) -> list[str]:
    problems = []
    for path in sorted((root / "prompts").glob("skill_*.md")):
        try:
            skill = load_skill(root, path.stem)
        except (KeyError, ValueError, OSError) as exc:
            problems.append(f"prompts/{path.name}: {type(exc).__name__}: {exc}")
            continue
        if skill.model_tier not in ("sonnet", "haiku"):
            problems.append(f"prompts/{path.name}: unknown model_tier {skill.model_tier}")
        keys = re.search(r"^JSON KEYS: (.+)$", skill.system_prompt, re.M)
        listed = set(re.findall(r"\w+", keys.group(1))) if keys else set()
        if listed != set(skill.schema.model_fields):
            problems.append(f"prompts/{path.name}: JSON KEYS do not match {skill.schema.__name__}")
    if len(list((root / "prompts").glob("skill_*.md"))) != len(SKILL_SCHEMAS):
        problems.append("prompts/: expected one prompt per output schema")
    return problems


def main() -> int:
    problems = validate_repo(Path(__file__).resolve().parent.parent)
    print("\n".join(problems) if problems else "Repo check passed.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
