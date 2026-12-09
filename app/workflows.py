"""The five workflows, the crisis path, the outreach breaker and the Slack controls."""

import datetime as dt
import html
import json
import logging
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any

import httpx

from app import render
from app.brain import GTMBrain, SkillRun
from app.config import Settings
from app.dlp import DLPFailClosedError, DLPFirewall, OutboundPHIDetectedError
from app.models import CallWebhook, FreshdeskWebhook, HubSpotWebhook
from app.validator import detect_clinical_crisis

logger = logging.getLogger(__name__)

Account = dict[str, Any]
Result = dict[str, Any]
CLOSED = {"resolved", "closed"}
HANDOFF_BUTTONS = {"handoff_approve": "Approve and push to Freshdesk", "handoff_reject": "Reject"}
FEEDBACK = {"feedback_helpful": "Helpful", "feedback_flag": "Flag issue"}


class CrisisPagingError(RuntimeError):
    """Nobody was paged. The route returns an error so the sender tries again."""


@dataclass
class Services:
    """Everything the workflows touch. app/offline.py builds the same object with local stand-ins."""

    settings: Settings
    dlp: DLPFirewall
    brain: GTMBrain
    lookup: Any
    store: Any
    hubspot: Any
    freshdesk: Any
    gmail: Any
    slack: Any
    transcriber: Any

    def alert(self, text: str, *, title: str, **blocks: Any) -> None:
        self.slack.post(self.settings.slack_alerts_channel, title, render.slack_blocks(text, **blocks))

    def audit(self, workflow: str, account_key: str, tier: str, status: str, **fields: Any) -> None:
        row = {
            "asset_id": str(uuid.uuid4()),
            "workflow_name": workflow,
            "account_key": account_key,
            "risk_tier": tier,
            "prompt_git_sha": self.settings.git_commit_sha,
            "human_gate_status": status,
            "created_at": _now(),
        }
        self.store.append("asset_audit_log", row | fields)

    def audit_run(self, run: SkillRun, workflow: str, account_key: str, tier: str, status: str) -> None:
        self.audit(
            workflow,
            account_key,
            tier,
            status,
            asset_id=run.asset_id,
            model_id=run.model_id,
            inbound_dlp_pass=True,
            outbound_dlp_pass=True,
            grounding_pass=run.grounding_pass,
            claims_lint_pass=run.claims_lint_pass,
        )


def _now() -> str:
    return dt.datetime.now(dt.UTC).isoformat()


def _mention(account: Account) -> str:
    return f"<@{account['owner_slack_id']}>" if account.get("owner_slack_id") else ""


def _object_type(account: Account) -> str:
    return "companies" if account["account_type"] == "B2B_PARTNER" else "contacts"


def _allowed(account: Account | None) -> tuple[str, ...]:
    """The only names and emails model output may contain: the account's own and its owner's."""
    return tuple(account.get(k) or "" for k in ("display_name", "account_key", "owner_email")) if account else ()


def guarded(s: Services, workflow: str, account_key: str, work: Callable[[], Result]) -> Result:
    """Runs a workflow. If either DLP gate stops it, record that, tell the team, and post nothing else."""
    try:
        return work()
    except (DLPFailClosedError, OutboundPHIDetectedError) as exc:
        outbound = isinstance(exc, OutboundPHIDetectedError) or exc.gate == "outbound"
        s.audit(
            workflow,
            account_key,
            "GATE_1",
            "BLOCKED",
            inbound_dlp_pass=outbound,
            outbound_dlp_pass=False if outbound else None,
        )
        s.alert(f"{workflow} was stopped and nothing was posted. Reason: {exc}.", title=f"{workflow} stopped")
        return {"status": "blocked"}


# --- Crisis path ---


def escalate_crisis(s: Services, channel: str, reference: str, *, ticket_id: str = "") -> Result:
    """Tier 0. No DLP, no model. Every step is tried even if another one fails, and a person must be paged."""
    oncall = f"<!subteam^{s.settings.slack_cx_oncall_group}>" if s.settings.slack_cx_oncall_group else "<!channel>"
    text = (
        f"CLINICAL CRISIS SIGNAL. {channel} {reference}. Open it now.\n"
        "No AI draft was made. Follow section 4 of playbooks/outbound_and_compliance_rules.md."
    )
    steps: dict[str, Callable[[], None]] = {
        "slack": lambda: s.alert(text, title=f"Clinical crisis signal: {channel} {reference}", mention=oncall)
    }
    if ticket_id:
        steps["priority"] = lambda: s.freshdesk.set_urgent(ticket_id)
        steps["note"] = lambda: s.freshdesk.post_private_note(ticket_id, text)
    steps["audit"] = lambda: s.audit("crisis_bypass", "unmapped", "TIER_0", "CRISIS_BYPASS")
    failed = []
    for name, step in steps.items():
        try:
            step()
        except Exception as exc:
            logger.error("crisis step %s failed: %s", name, type(exc).__name__)
            failed.append(name)
    if "slack" in failed:
        raise CrisisPagingError(reference)
    return {"status": "crisis_escalated", "failed_steps": failed}


# --- Outreach breaker ---


def breaker_reason(settings: Settings, account: Account, event: FreshdeskWebhook) -> str | None:
    """Uses ticket metadata only, so it still works when DLP or the model is down."""
    if event.priority == "URGENT" and event.status.lower() not in CLOSED:
        return "urgent ticket open"
    count = account["tickets_24h"] + 1  # the view does not include the ticket that just arrived
    if event.event_type == "ticket_created" and count >= settings.breaker_tickets_24h:
        return f"{count} tickets in 24 hours"
    csat = account.get("avg_csat_30d")
    return f"30-day CSAT is {csat}" if csat is not None and csat <= settings.breaker_csat_floor else None


def set_pause(s: Services, account: Account, paused: bool) -> bool:
    """Returns False if HubSpot was not updated, so no card claims a pause that did not happen."""
    if not account.get("hubspot_record_id"):
        return False
    try:
        properties = {"gtm_pause_outreach": str(paused).lower()}
        s.hubspot.update_properties(_object_type(account), account["hubspot_record_id"], properties)
    except httpx.HTTPError as exc:
        logger.error("pause update failed: %s", type(exc).__name__)
        return False
    s.store.append_account({**account, "pause_outreach": paused})
    return True


def run_breaker(s: Services, account: Account, event: FreshdeskWebhook) -> bool:
    reason = breaker_reason(s.settings, account, event)
    if not reason or account.get("pause_outreach"):
        return False
    updated = set_pause(s, account, True)
    s.alert(
        render.breaker_card(account, reason, event.ticket_id, updated),
        title="Outreach pause",
        mention=_mention(account),
        buttons={"breaker_keep": "Keep paused", "breaker_resume": "Override and resume"},
        value={"account_key": account["account_key"]},
    )
    s.audit("outreach_breaker", account["account_key"], "TIER_1B", "AUTO_PUBLISHED" if updated else "BLOCKED")
    return updated


# --- W1 pre-call brief ---


def build_brief(s: Services, account: Account, notes: str = "") -> tuple[SkillRun, str]:
    states = [state for state in (account.get("licensed_states") or "").split(",") if state]
    liquidity = s.store.fetch_liquidity(states) if states else []
    run = s.brain.run_skill(
        "skill_01_pre_call_brief",
        facts={"account": account, "liquidity": liquidity},
        free_text={"crm_notes": s.dlp.scrub_inbound(notes)},
        allowed=_allowed(account),
    )
    return run, render.pre_call_brief(account, liquidity, run, s.settings)


def pre_call_brief(s: Services, account: Account, notes: str) -> Result:
    run, text = build_brief(s, account, notes)
    s.alert(
        text,
        title="Pre-call brief",
        mention=_mention(account),
        buttons=FEEDBACK,
        value={"asset_id": run.asset_id, "account_key": account["account_key"], "workflow": "pre_call_brief"},
    )
    if account.get("hubspot_record_id"):
        s.hubspot.pin_note(_object_type(account), account["hubspot_record_id"], text)
    s.audit_run(run, "pre_call_brief", account["account_key"], "TIER_1", "AUTO_PUBLISHED")
    return {"status": "posted", "asset_id": run.asset_id}


# --- W2 post-call note and draft ---


def handle_call(s: Services, event: CallWebhook) -> Result:
    transcript = event.transcript_text or s.transcriber.transcribe(event.audio_gcs_uri)
    # Only CX calls are checked for crisis language. Therapists on a recruiting call say "suicidality" and
    # "self-harm" when they list what they treat, and paging on that would teach people to ignore the page.
    if event.call_type == "CX" and detect_clinical_crisis(transcript):
        return escalate_crisis(s, "Call", event.call_id)
    return guarded(s, "post_call", event.account_key, lambda: post_call(s, event, transcript))


def post_call(s: Services, event: CallWebhook, transcript: str) -> Result:
    account = s.store.fetch_account(event.account_key)
    run = s.brain.run_skill(
        "skill_02_post_call_followup",
        facts={"account": account, "call": event.model_dump(include={"call_id", "call_type", "called_at"})},
        free_text={"transcript": s.dlp.scrub_inbound(transcript)},
        allowed=_allowed(account),
    )
    out = run.output
    s.store.append(
        "calls_clean",
        {
            "call_id": event.call_id,
            "source": event.source,
            "account_key": event.account_key,
            "call_type": event.call_type,
            "owner_email": event.owner_email,
            "dlp_scrubbed_summary": "\n".join(out.recap_bullets) if out else None,
            "objections_array": out.objections if out else [],
            "competitors_array": out.competitors if out else [],
            "feature_requests_array": out.feature_requests if out else [],
            "promised_items_array": out.commitments_made if out else [],
            "called_at": event.called_at or _now(),
        },
    )
    # Patient calls stop here. HubSpot never holds a patient, and nobody is drafted a sales email about one.
    draft = "not_applicable"
    if account and event.call_type != "CX":
        if account.get("hubspot_record_id"):
            note = render.call_note(event, account, run, s.settings)
            s.hubspot.pin_note(_object_type(account), account["hubspot_record_id"], note)
        draft = stage_draft(s, account, run, event.owner_email, event.recipient_email)
    s.audit_run(
        run, "post_call", event.account_key, "TIER_2", "DRAFT_STAGED" if draft == "staged" else "AUTO_PUBLISHED"
    )
    return {"status": "stored", "draft": draft, "asset_id": run.asset_id}


def stage_draft(s: Services, account: Account, run: SkillRun, rep_email: str, recipient: str | None) -> str:
    """Puts the email in the rep's Gmail drafts. A failure is reported to the rep, never counted as staged."""
    to_email = recipient or (account["account_key"] if account["account_type"] == "THERAPIST_SUPPLY" else "")
    if run.output is None or not to_email or not rep_email:
        reason = "no checked text" if run.output is None else "no recipient or no account owner"
    else:
        try:
            s.gmail.create_draft(rep_email, to_email, run.output.email_subject, run.output.email_body)
            return "staged"
        except Exception as exc:
            logger.error("gmail draft failed: %s", type(exc).__name__)
            reason = "Gmail returned an error"
    text = f"No follow-up draft was saved for {account['display_name']}: {reason}. Write this one by hand."
    s.alert(text, title="Follow-up draft not saved", mention=_mention(account))
    return "not_staged"


# --- W3 closed-won handoff ---


def closed_won_handoff(s: Services, event: HubSpotWebhook, account: Account) -> Result:
    calls = s.store.fetch_recent_calls(account["account_key"])
    run = s.brain.run_skill(
        "skill_03_closed_won_handoff",
        facts={
            "account": account,
            "deal": event.model_dump(include={"deal_id", "agreement_signed", "target_go_live"}),
            "call_ids": [call["call_id"] for call in calls],
        },
        free_text={
            "deal_notes": s.dlp.scrub_inbound(event.recent_notes),
            "calls": json.dumps(calls, default=str),  # these rows were scrubbed before they were stored
        },
        allowed=_allowed(account),
    )
    s.alert(
        render.handoff(event, account, run, s.settings),
        title="Closed-won handoff",
        mention=_mention(account),
        # Without a checked dossier there is nothing to approve, so the owner writes this one.
        buttons=HANDOFF_BUTTONS if run.output else None,
        value={"asset_id": run.asset_id, "account_key": account["account_key"]},
    )
    status = "PENDING" if run.output else "BLOCKED"
    s.audit_run(run, "closed_won_handoff", account["account_key"], "TIER_2", status)
    return {"status": status.lower(), "asset_id": run.asset_id}


def handle_hubspot(s: Services, event: HubSpotWebhook) -> Result:
    fields = event.model_dump(exclude={"event_type", "deal_id", "agreement_signed", "target_go_live", "recent_notes"})
    if event.event_type == "account_updated":
        s.store.append_account(fields)
        return {"status": "stored"}
    # A brand new account may not be in the view yet, so fall back to what HubSpot just sent.
    blank = {"open_p1_count": 0, "tickets_30d": 0, "tickets_24h": 0, "app_errors_7d": 0}
    account = s.store.fetch_account(event.account_key) or blank | fields
    if event.event_type == "meeting_booked":
        work = lambda: pre_call_brief(s, account, event.recent_notes)  # noqa: E731
        return guarded(s, "pre_call_brief", event.account_key, work)
    return guarded(s, "closed_won_handoff", event.account_key, lambda: closed_won_handoff(s, event, account))


# --- W4 ticket triage ---


def handle_ticket(s: Services, event: FreshdeskWebhook) -> Result:
    # A status change repeats old text, and escalating again would itself change the ticket and loop.
    new_text = event.event_type != "ticket_updated"
    if new_text and detect_clinical_crisis(f"{event.subject}\n{event.description_text}"):
        return escalate_crisis(s, "Freshdesk ticket", event.ticket_id, ticket_id=event.ticket_id)
    if event.event_type == "requester_replied":
        return {"status": "checked"}
    who = s.lookup.resolve(event.requester_email, event.requester_phone)
    account = s.store.fetch_account(who.account_key) if who.mapped else None
    if account and run_breaker(s, account, event):
        account = account | {"pause_outreach": True, "should_pause_outreach": True}
    return guarded(s, "ticket_triage", who.account_key, lambda: triage_ticket(s, event, asdict(who), account))


def triage_ticket(s: Services, event: FreshdeskWebhook, who: dict[str, str], account: Account | None) -> Result:
    subject, body = s.dlp.scrub_inbound(event.subject), s.dlp.scrub_inbound(event.description_text)
    row = {
        "ticket_id": event.ticket_id,
        "account_key": who["account_key"],
        "state_code": who["state_code"],
        "priority": event.priority,
        "status": event.status,
        "dlp_scrubbed_subject": subject,
        "dlp_scrubbed_body": body,
        "csat_score": event.csat_score,
        "has_attachment": event.has_attachment,
        "created_at": event.created_at or _now(),
    }
    # Stored before the model runs, so a model failure cannot lose the ticket from the counts.
    s.store.append("freshdesk_tickets_clean", {**row, "updated_at": _now()})
    if event.event_type == "ticket_updated":
        return {"status": "stored"}
    run = s.brain.run_skill(
        "skill_04_ticket_concierge_triage",
        facts={"ticket": event.model_dump(include={"ticket_id", "priority"}), "requester": who, "account": account},
        free_text={"subject": subject, "body": body},
        allowed=_allowed(account),
    )
    s.freshdesk.post_private_note(event.ticket_id, render.triage_note(event, account, run, s.settings))
    if run.output:
        labels = {"theme_tag": run.output.theme_tag, "ticket_type": run.output.ticket_type}
        s.store.append("freshdesk_tickets_clean", {**row, **labels, "updated_at": _now()})
    s.audit_run(run, "ticket_triage", who["account_key"], "TIER_2", "DRAFT_STAGED")
    return {"status": "triaged", "asset_id": run.asset_id}


# --- W5 weekly pulse and nightly sync ---


def weekly_pulse(s: Services) -> Result:
    metrics = s.store.fetch_weekly_metrics()

    def work() -> Result:
        run = s.brain.run_skill("skill_05_weekly_marketplace_pulse", facts=metrics, free_text={})
        value = {"asset_id": run.asset_id, "account_key": "all", "workflow": "weekly_pulse"}
        blocks = render.slack_blocks(render.weekly_pulse(metrics, run, s.settings), buttons=FEEDBACK, value=value)
        s.slack.post(s.settings.slack_weekly_channel, "Weekly marketplace pulse", blocks)
        s.audit_run(run, "weekly_pulse", "all", "TIER_1", "AUTO_PUBLISHED")
        return {"status": "posted", "asset_id": run.asset_id}

    return guarded(s, "weekly_pulse", "all", work)


def sync_hubspot(s: Services) -> Result:
    """Writes the four HubSpot properties. It can set a pause but never clears one: only a person does that."""
    updated = failed = 0
    for account in s.store.fetch_accounts():
        if not account.get("hubspot_record_id"):
            continue
        at_risk, patients = account["should_pause_outreach"], account["active_patients_30d"]
        properties = {
            "gtm_open_p1_count": account["open_p1_count"],
            "gtm_active_patients_30d": "" if patients is None else patients,
            "gtm_partner_health": "AT_RISK" if at_risk else "HEALTHY",
        }
        if at_risk:
            properties["gtm_pause_outreach"] = "true"
        try:
            s.hubspot.update_properties(_object_type(account), account["hubspot_record_id"], properties)
            updated += 1
        except httpx.HTTPError as exc:
            logger.error("nightly sync failed for one account: %s", type(exc).__name__)
            failed += 1
    return {"status": "synced", "updated": updated, "failed": failed}


# --- Slack commands and buttons ---


def handle_slack(s: Services, form: dict[str, str]) -> None:
    """Runs after Slack has its 200. Every path answers the person who clicked or typed."""
    payload = json.loads(form["payload"]) if "payload" in form else None
    response_url = payload["response_url"] if payload else form["response_url"]
    try:
        reply, replace = _button(s, payload) if payload else (_command(s, form), False)
    except (DLPFailClosedError, OutboundPHIDetectedError) as exc:
        reply, replace = f"Stopped, and nothing was posted. Reason: {exc}.", False
    except Exception as exc:
        logger.error("slack action failed: %s", type(exc).__name__)
        reply, replace = "That did not work. Check HubSpot, Freshdesk and Gmail before you try again.", False
    s.slack.respond(response_url, reply, replace=replace)


def _command(s: Services, form: dict[str, str]) -> str:
    command, user = form["command"], form["user_id"]
    account_key, _, rest = form.get("text", "").strip().partition(" ")
    account = s.store.fetch_account(account_key) if account_key else None
    if account is None:
        return f"No account found. Usage: {command} therapist-email-or-partner-domain"
    if command == "/brief":
        run, text = build_brief(s, account)
        s.audit_run(run, "pre_call_brief", account["account_key"], "TIER_1", "AUTO_PUBLISHED")
        return html.escape(text, quote=False)
    if command == "/draft":
        return _draft_command(s, account, rest)
    if command in ("/pause", "/resume"):
        paused = command == "/pause"
        if not set_pause(s, account, paused):
            return "HubSpot was not updated. Change gtm_pause_outreach on the record by hand."
        s.audit("outreach_" + command[1:], account["account_key"], "TIER_1B", "APPROVED", approved_by=user)
        reason = f" Reason: {s.dlp.scrub_inbound(rest)}" if rest else ""
        state = "paused" if paused else "resumed"
        text = f"Outreach {state} for {account['display_name']}.{reason}"
        s.alert(text, title=f"Outreach {state}", mention=f"By <@{user}> {_mention(account)}")
        return f"Outreach {state}."
    return f"Unknown command {command}"


def _draft_command(s: Services, account: Account, goal: str) -> str:
    calls = s.store.fetch_recent_calls(account["account_key"])
    run = s.brain.run_skill(
        "skill_02_post_call_followup",
        facts={"account": account},
        free_text={"goal": s.dlp.scrub_inbound(goal), "calls": json.dumps(calls, default=str)},
        allowed=_allowed(account),
    )
    draft = stage_draft(s, account, run, account.get("owner_email") or "", None)
    s.audit_run(
        run, "draft_command", account["account_key"], "TIER_2", "DRAFT_STAGED" if draft == "staged" else "BLOCKED"
    )
    return "The draft is in the account owner's Gmail drafts." if draft == "staged" else "No draft was saved."


def _button(s: Services, payload: dict[str, Any]) -> tuple[str, bool]:
    """Returns the reply, and whether it replaces the card so the buttons cannot be used twice."""
    action, user = payload["actions"][0], payload["user"]["id"]
    name, value = action["action_id"], json.loads(action["value"])
    asset_id, account_key = value.get("asset_id"), value["account_key"]
    if name in FEEDBACK:
        vote = "HELPFUL" if name == "feedback_helpful" else "FLAG_ISSUE"
        fields = {"asset_id": asset_id, "approved_by": user, "feedback_vote": vote}
        s.audit(value["workflow"], account_key, "TIER_1", "AUTO_PUBLISHED", **fields)
        return "Thanks, logged.", False

    account = s.store.fetch_account(account_key)
    if account is None:
        return "That account is no longer in the warehouse.", False
    if name == "breaker_keep":
        return f"{account['display_name']} stays paused. Acknowledged by <@{user}>.", True
    if name == "breaker_resume":
        if not set_pause(s, account, False):
            return "HubSpot was not updated. Clear gtm_pause_outreach on the record by hand.", False
        s.audit("outreach_resume", account_key, "TIER_1B", "APPROVED", approved_by=user)
        return f"Outreach resumed for {account['display_name']} by <@{user}>.", True

    if account.get("owner_slack_id") != user:
        return "Only the account owner can approve or reject this handoff.", False
    if name == "handoff_reject":
        s.audit("closed_won_handoff", account_key, "TIER_2", "REJECTED", asset_id=asset_id, approved_by=user)
        return f"Handoff for {account['display_name']} rejected by <@{user}>. Nothing went to Freshdesk.", True
    if name == "handoff_approve":
        if not account.get("freshdesk_company_id"):
            return "This account has no Freshdesk company ID in HubSpot, so nothing was pushed.", False
        dossier = html.unescape(render.card_text(payload["message"]["blocks"]))
        s.freshdesk.append_company_note(account["freshdesk_company_id"], dossier)
        s.audit("closed_won_handoff", account_key, "TIER_2", "APPROVED", asset_id=asset_id, approved_by=user)
        return f"Handoff for {account['display_name']} approved by <@{user}> and added to Freshdesk.", True
    return "Unknown action.", False
