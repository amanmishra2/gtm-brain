"""Local stand-ins for every outside service, fed by the synthetic samples in outputs/samples/.

The tests, DRY_RUN=true and this demo all use them:

    python -m app.offline           run every workflow and print what the team would see
    python -m app.offline --write   refresh the cards shown in outputs/*.md
"""

import json
import re
import sys
from pathlib import Path
from typing import Any

from app import render, workflows
from app.brain import GTMBrain
from app.clients import GmailDraftClient
from app.config import Settings
from app.dlp import DLPFirewall, LocalRegexBackend
from app.lookup import Attribution
from app.models import CallWebhook, FreshdeskWebhook, HubSpotWebhook, SkillOutput
from app.workflows import Services


class SampleLLM:
    """Returns the saved reply for a schema. Tests can queue other replies first."""

    def __init__(self, samples: Path) -> None:
        self._samples = samples
        self.queue: list[str] = []
        self.prompts: list[str] = []

    def complete_json(self, *, system: str, user: str, model_id: str, schema: type[SkillOutput]) -> str:
        self.prompts.append(system + user)
        if self.queue:
            return self.queue.pop(0)
        sample = json.loads((self._samples / f"{schema.__name__}.json").read_text(encoding="utf-8"))
        return json.dumps(sample["reply"], ensure_ascii=False)


class MemoryStore:
    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data
        self.rows: list[tuple[str, dict[str, Any]]] = []

    def append(self, table: str, row: dict[str, Any]) -> None:
        self.rows.append((table, row))

    def append_account(self, account: dict[str, Any]) -> None:
        self.append("hubspot_accounts", account)

    def fetch_account(self, account_key: str) -> dict[str, Any] | None:
        return next((dict(a) for a in self._data["accounts"] if a["account_key"] == account_key.lower()), None)

    def fetch_accounts(self) -> list[dict[str, Any]]:
        return self._data["accounts"]

    def fetch_liquidity(self, states: list[str]) -> list[dict[str, Any]]:
        return [row for row in self._data["liquidity"] if row["state_code"] in states]

    def fetch_recent_calls(self, account_key: str) -> list[dict[str, Any]]:
        return [call for call in self._data["calls"] if call["account_key"] == account_key]

    def fetch_weekly_metrics(self) -> dict[str, Any]:
        return self._data["weekly_metrics"]


class SampleLookup:
    def __init__(self, requesters: dict[str, list[str]]) -> None:
        self._requesters = requesters

    def resolve(self, email: str | None, phone: str | None) -> Attribution:
        return Attribution(*self._requesters.get(email or phone or "", []))


class Outbox:
    """Records what would have left the service, in order, as (destination, text)."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []
        self.blocks: list[list[dict[str, Any]]] = []

    def texts(self, destination: str) -> list[str]:
        return [text for where, text in self.sent if where == destination]

    def update_properties(self, object_type: str, record_id: str, properties: dict[str, Any]) -> None:
        self.sent.append(("hubspot_properties", json.dumps({"type": object_type, "id": record_id, **properties})))

    def pin_note(self, object_type: str, record_id: str, text: str) -> None:
        self.sent.append(("hubspot_note", text))

    def post_private_note(self, ticket_id: str, text: str) -> None:
        self.sent.append(("freshdesk_private_note", text))

    def set_urgent(self, ticket_id: str) -> None:
        self.sent.append(("freshdesk_urgent", ticket_id))

    def append_company_note(self, company_id: str, text: str) -> None:
        self.sent.append(("freshdesk_company_note", text))

    def create_draft(self, rep_email: str, to_email: str, subject: str, body: str) -> None:
        self.sent.append(("gmail_draft", f"To: {to_email}\nSubject: {subject}\n\n{GmailDraftClient.BANNER}\n\n{body}"))

    def post(self, channel: str, text: str, blocks: list[dict[str, Any]] | None = None) -> None:
        self.blocks.append(blocks or [])
        self.sent.append((f"slack_{channel}", render.card_text(blocks or []) or text))

    def respond(self, response_url: str, text: str, *, replace: bool = False) -> None:
        self.sent.append(("slack_response", text))

    def transcribe(self, gcs_uri: str) -> str:
        raise RuntimeError("offline mode has no speech-to-text, send transcript_text instead")


def offline_services(settings: Settings) -> Services:
    samples = settings.repo_root / "outputs" / "samples"
    data = json.loads((samples / "warehouse.json").read_text(encoding="utf-8"))
    dlp, outbox = DLPFirewall(LocalRegexBackend()), Outbox()
    return Services(
        settings=settings.model_copy(update={"slack_alerts_channel": "alerts", "slack_weekly_channel": "weekly"}),
        dlp=dlp,
        brain=GTMBrain(settings, dlp, SampleLLM(samples)),
        lookup=SampleLookup(data["requesters"]),
        store=MemoryStore(data),
        hubspot=outbox,
        freshdesk=outbox,
        gmail=outbox,
        slack=outbox,
        transcriber=outbox,
    )


# Which captured messages each page in outputs/ shows.
PAGES = {
    "output_01_pre_call_brief.md": ["slack_alerts"],
    "output_02_post_call_summary_and_draft.md": ["hubspot_note", "gmail_draft"],
    "output_03_closed_won_handoff_dossier.md": ["slack_alerts"],
    "output_04_freshdesk_triage_and_breaker.md": ["freshdesk_private_note", "slack_alerts"],
    "output_05_weekly_marketplace_pulse.md": ["slack_weekly"],
}


def run_samples(root: Path) -> dict[str, list[str]]:
    """Sends each sample webhook through the real workflow code. Returns the text for each page."""
    settings = Settings(_env_file=None, dry_run=True, repo_root=root, git_commit_sha="a1b2c3d")

    def event(schema: str) -> dict[str, Any]:
        return json.loads((root / "outputs" / "samples" / f"{schema}.json").read_text(encoding="utf-8"))["event"]

    runs = {
        "output_01_pre_call_brief.md": lambda s: workflows.handle_hubspot(s, HubSpotWebhook(**event("PreCallBrief"))),
        "output_02_post_call_summary_and_draft.md": lambda s: workflows.handle_call(
            s, CallWebhook(**event("PostCallOutput"))
        ),
        "output_03_closed_won_handoff_dossier.md": lambda s: workflows.handle_hubspot(
            s, HubSpotWebhook(**event("ClosedWonHandoff"))
        ),
        "output_04_freshdesk_triage_and_breaker.md": lambda s: workflows.handle_ticket(
            s, FreshdeskWebhook(**event("TicketTriageOutput"))
        ),
        "output_05_weekly_marketplace_pulse.md": workflows.weekly_pulse,
    }
    pages = {}
    for page, run in runs.items():
        services = offline_services(settings)
        run(services)
        pages[page] = [services.slack.texts(destination)[0] for destination in PAGES[page]]
    return pages


def fill_page(markdown: str, texts: list[str]) -> str:
    """Puts each text into the page's next ```text block."""
    remaining = iter(texts)
    return re.sub(r"```text\n.*?```", lambda _: f"```text\n{next(remaining)}\n```", markdown, flags=re.S)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    for page, texts in run_samples(root).items():
        path = root / "outputs" / page
        if "--write" in sys.argv:
            path.write_text(fill_page(path.read_text(encoding="utf-8"), texts), encoding="utf-8")
            print(f"wrote {path.relative_to(root)}")
        else:
            print(f"\n===== {page} =====\n" + "\n\n----------\n\n".join(texts))


if __name__ == "__main__":
    main()
