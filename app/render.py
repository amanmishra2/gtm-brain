"""Turns data and model output into the cards people read.

Names, metrics and statuses are printed from the data. Only the prose fields come from the model. When a skill
has no output, the same card is posted with the data alone.
"""

import json
from typing import Any

from app.brain import SkillRun
from app.config import Settings
from app.models import CallWebhook, FreshdeskWebhook, HubSpotWebhook

Account = dict[str, Any]
CLINICAL_ROUTE = "[CLINICAL QUESTION — ROUTE TO CARE TEAM; DO NOT USE AI DRAFT]"
SLACK_BLOCK_LIMIT = 3000


def _show(value: Any, suffix: str = "") -> str:
    return "n/a" if value in (None, "", []) else f"{value}{suffix}"


def _bullets(items: list[str]) -> str:
    return "\n".join(f"* {item}" for item in items) if items else "* None"


def _section(title: str, body: str) -> str:
    return f"{title}\n{body}"


def _checks(run: SkillRun, settings: Settings) -> str:
    if run.output is None:
        return f"No AI text on this card ({'; '.join(run.problems)}). Everything above comes straight from the data."
    return f"Checks: DLP in and out PASS | claims PASS | grounding PASS | prompts at {settings.git_commit_sha}"


def _outreach(account: Account) -> str:
    return "PAUSED, open support issue" if account.get("should_pause_outreach") else "CLEAR"


def _demand(liquidity: list[dict[str, Any]]) -> str:
    return _bullets(
        [
            f"{row['state_code']}, {row['primary_specialty']}, {row['payment_type'].lower().replace('_', ' ')}: "
            f"{row['intake_starts_7d']} intakes, {row['unmatched_patients_7d']} unmatched, "
            f"{_show(row['median_hours_to_first_session_7d'], ' h')} median wait"
            for row in liquidity
        ]
    )


def pre_call_brief(account: Account, liquidity: list[dict[str, Any]], run: SkillRun, settings: Settings) -> str:
    out = run.output
    parts = [
        f"PRE-CALL BRIEF: {account['display_name']}\n"
        f"License: {_show(account.get('license_type'))} | States: {_show(account.get('licensed_states'))} | "
        f"{_show(account.get('icp_tier'))} | Stage: {_show(account.get('lifecycle_stage'))}\n"
        f"Outreach: {_outreach(account)}"
    ]
    if out:
        parts.append(_section("Why now", _bullets(out.why_now_bullets)))
    parts.append(_section("Local demand, last 7 days", _demand(liquidity)))
    metrics = [
        f"Fill rate (30d): {_show(account.get('calendar_fill_rate_pct_30d'), '%')} | "
        f"Sessions (30d): {_show(account.get('completed_sessions_30d'))} | "
        f"Rematch (90d): {_show(account.get('patient_rematch_pct_90d'), '%')}",
        f"Open P1 tickets: {account['open_p1_count']} | Tickets (30d): {account['tickets_30d']} | "
        f"CSAT (30d): {_show(account.get('avg_csat_30d'))}",
    ]
    parts.append(_section("Marketplace and support", _bullets([*metrics, *([out.support_context] if out else [])])))
    if out:
        questions = "\n".join(f"{i}. {q}" for i, q in enumerate(out.discovery_questions, 1))
        parts += [
            _section("Discovery questions", questions),
            _section("Watch-outs", _bullets([out.competitor_watchouts, out.payout_note])),
            f"Sources: {', '.join(out.citations)}",
        ]
    return "\n\n".join([*parts, _checks(run, settings)])


def call_note(event: CallWebhook, account: Account, run: SkillRun, settings: Settings) -> str:
    out = run.output
    head = (
        f"CALL TAKEAWAYS: {account['display_name']}\n"
        f"Date: {_show(event.called_at and event.called_at[:10])} | Source: {event.source} | "
        f"Type: {event.call_type} | {event.duration_minutes} min | Call ID: {event.call_id}"
    )
    if out is None:
        return f"{head}\n\n{_checks(run, settings)}"
    signals = [
        f"{label}: {', '.join(items) or 'none'}"
        for label, items in (
            ("Objections", out.objections),
            ("Competitors", out.competitors),
            ("Feature requests", out.feature_requests),
            ("Commitments made", out.commitments_made),
            ("To verify", out.unknown_flags),
        )
    ]
    parts = [head, _section("Recap", _bullets(out.recap_bullets)), _section("Signals", _bullets(signals))]
    return "\n\n".join([*parts, _checks(run, settings)])


def handoff(event: HubSpotWebhook, account: Account, run: SkillRun, settings: Settings) -> str:
    out = run.output
    head = (
        f"CLOSED-WON HANDOFF: {account['display_name']}\n"
        f"Type: {account['account_type']} | States: {_show(account.get('licensed_states'))} | "
        f"Deal: {_show(event.deal_id)}\n"
        f"Signed: {_show(event.agreement_signed)} | Target go-live: {_show(event.target_go_live)}"
    )
    if out is None:
        return f"{head}\n\n{_checks(run, settings)}"
    parts = [
        head,
        _section("Commercial snapshot", out.commercial_snapshot),
        _section("What we promised", _bullets(out.promised_outcomes)),
        _section("Setup", out.technical_setup),
        _section("People", _bullets(out.stakeholders)),
        _section("Watch-outs", _bullets(out.watch_outs)),
        _section("First 14 days", "\n".join(f"[ ] {item}" for item in out.launch_checklist_14d)),
        f"Sources: {', '.join(out.citations)}",
    ]
    return "\n\n".join([*parts, _checks(run, settings)])


def triage_note(event: FreshdeskWebhook, account: Account | None, run: SkillRun, settings: Settings) -> str:
    out = run.output
    head = "GTM BRAIN TRIAGE (private note, the requester cannot see this)\n"
    if account:
        head += (
            f"Account: {account['display_name']} | Stage: {_show(account.get('lifecycle_stage'))} | "
            f"Outreach: {_outreach(account)}\n"
            f"Fill rate (30d): {_show(account.get('calendar_fill_rate_pct_30d'), '%')} | "
            f"App errors (7d): {account['app_errors_7d']} | Open P1 tickets: {account['open_p1_count']}"
        )
    else:
        head += "Account: no match. Look the requester up in the internal app."
    parts = [head]
    if out:
        reply = CLINICAL_ROUTE if out.clinical_route_required else out.draft_reply
        parts += [
            f"Type: {out.ticket_type} | Theme: {out.theme_tag} | Priority: {event.priority}",
            _section("Platform status", out.telemetry_alert),
            _section("Suggested reply", reply),
        ]
    checklist = [*(out.agent_checklist if out else []), "Check the record in the internal app before you reply."]
    parts.append(_section("Before you send", _bullets(checklist)))
    return "\n\n".join([*parts, _checks(run, settings)])


def breaker_card(account: Account, reason: str, ticket_id: str, hubspot_updated: bool) -> str:
    action = (
        "HubSpot gtm_pause_outreach is now TRUE, so sequences that check it will stop."
        if hubspot_updated
        else "HubSpot could NOT be updated. Pause this account by hand now."
    )
    return "\n\n".join(
        [
            f"OUTREACH PAUSE: {account['display_name']}\nTrigger: {reason}",
            _section("What happened", _bullets([action, f"Freshdesk ticket: {ticket_id}"])),
            f"Recent themes: {_show(', '.join(account.get('top_support_themes') or []))}",
        ]
    )


def weekly_pulse(metrics: dict[str, Any], run: SkillRun, settings: Settings) -> str:
    out, health = run.output, metrics["health"]
    parts = [f"WEEKLY MARKETPLACE PULSE: {metrics['period_start']} to {metrics['period_end']}"]
    if out:
        parts += [
            _section("Patient friction", _bullets(out.patient_friction_top3)),
            _section("Therapist and partner objections", _bullets(out.sales_objections_top3)),
            _section("Liquidity watchlist", _bullets(out.liquidity_watchlist)),
        ]
        parts += [_section(f"Proposed edit to {d.target_file}", d.diff_markdown) for d in out.proposed_diffs]
    else:
        themes = [f"{t['theme_tag']} ({t['ticket_type']}): {t['tickets_7d']} tickets" for t in metrics["ticket_themes"]]
        signals = [f"{c['signal']}: {c['calls_7d']} calls" for c in metrics["call_signals"]]
        parts += [
            _section("Ticket themes", _bullets(themes)),
            _section("Call signals", _bullets(signals)),
            _section("Slowest markets", _demand(metrics["liquidity"])),
        ]
    parts.append(
        _section(
            "Brain health, last 7 days",
            f"Assets: {health['assets_7d']} | Blocked before posting: {health['outbound_blocks_7d']} | "
            f"Flagged by the team: {health['flagged_7d']} | "
            f"Handoffs approved: {health['approved_7d']}, rejected: {health['rejected_7d']}",
        )
    )
    return "\n\n".join([*parts, _checks(run, settings)])


# --- Slack blocks ---


def slack_blocks(text: str, *, mention: str = "", buttons: dict[str, str] | None = None, value: Any = None) -> list:
    """Cards are plain_text, which Slack never parses, so customer text cannot ping a channel or fake a link."""
    chunks = [text[i : i + SLACK_BLOCK_LIMIT] for i in range(0, len(text), SLACK_BLOCK_LIMIT)]
    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": mention}}] if mention else []
    blocks += [{"type": "section", "text": {"type": "plain_text", "text": c, "emoji": False}} for c in chunks]
    if buttons:
        payload = json.dumps(value)
        blocks.append(
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "action_id": action_id,
                        "text": {"type": "plain_text", "text": label},
                        "value": payload,
                    }
                    for action_id, label in buttons.items()
                ],
            }
        )
    return blocks


def card_text(blocks: list[dict[str, Any]]) -> str:
    """The inverse of slack_blocks: the card text as the approver saw it."""
    sections = [block["text"] for block in blocks if block["type"] == "section"]
    return "".join(text["text"] for text in sections if text["type"] == "plain_text")
