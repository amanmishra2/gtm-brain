"""Loads a prompt file: its front matter picks the model tier, output schema and context files."""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from app.models import SKILL_SCHEMAS, SkillOutput

FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)
PROMPT_BLOCK = re.compile(r"## System prompt\n+```text\n(.*?)```", re.S)


def parse_front_matter(text: str) -> dict:
    match = FRONT_MATTER.match(text)
    return yaml.safe_load(match.group(1)) if match else {}


@dataclass(frozen=True)
class Skill:
    skill_id: str
    model_tier: str
    schema: type[SkillOutput]
    context_files: tuple[str, ...]
    system_prompt: str
    context: str


def load_skill(root: Path, skill_id: str) -> Skill:
    """Raises if the prompt, its schema or any context file is missing, so a bad deploy fails loudly."""
    text = (root / "prompts" / f"{skill_id}.md").read_text(encoding="utf-8")
    meta = parse_front_matter(text)
    prompt = PROMPT_BLOCK.search(text)
    if not prompt:
        raise ValueError(f"{skill_id} has no '## System prompt' text block")
    files = tuple(meta["context_files"])
    context = "\n\n".join(f'<file path="{f}">\n{(root / f).read_text(encoding="utf-8")}\n</file>' for f in files)
    return Skill(skill_id, meta["model_tier"], SKILL_SCHEMAS[meta["output_schema"]], files, prompt.group(1), context)
