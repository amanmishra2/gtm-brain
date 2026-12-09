"""Webhook payloads and the JSON shapes Claude must return.

Facts that code already knows (names, metrics, outreach status, system health) are left out of the output
shapes on purpose. app/render.py prints them from the data, so the model cannot get them wrong.
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


class SkillOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")


# The same tags are listed in market_memory/win_loss_and_churn_taxonomy.md, and CI compares the two.
ThemeTag = Literal[
    "billing_refund", "payout", "pricing", "insurance_question", "scheduling", "calendar_sync", "rematch",
    "video_tech", "login_access", "credentialing", "other",
]  # fmt: skip

Top3 = Annotated[list[str], Field(min_length=1, max_length=3)]


class PreCallBrief(SkillOutput):
    why_now_bullets: Top3
    support_context: str
    discovery_questions: Top3
    competitor_watchouts: str
    payout_note: str
    citations: list[str]


class PostCallOutput(SkillOutput):
    recap_bullets: Top3
    objections: list[str]
    competitors: list[str]
    feature_requests: list[str]
    commitments_made: list[str]
    unknown_flags: list[str]
    email_subject: str
    email_body: str


class ClosedWonHandoff(SkillOutput):
    commercial_snapshot: str
    promised_outcomes: list[str]
    technical_setup: str
    stakeholders: list[str]
    watch_outs: list[str]
    launch_checklist_14d: Annotated[list[str], Field(min_length=1, max_length=8)]
    citations: list[str]


class TicketTriageOutput(SkillOutput):
    ticket_type: Literal["B2C_PATIENT", "THERAPIST_SUPPLY", "B2B_PARTNER"]
    theme_tag: ThemeTag
    clinical_route_required: bool
    telemetry_alert: str
    draft_reply: str
    agent_checklist: list[str]


class ProposedDiff(SkillOutput):
    target_file: Annotated[str, Field(pattern=r"^(context|playbooks)/\w+\.md$")]
    diff_markdown: str


class WeeklyMarketplacePulse(SkillOutput):
    patient_friction_top3: Top3
    sales_objections_top3: Top3
    liquidity_watchlist: list[str]
    proposed_diffs: Annotated[list[ProposedDiff], Field(max_length=2)]


SKILL_SCHEMAS: dict[str, type[SkillOutput]] = {
    cls.__name__: cls
    for cls in (PreCallBrief, PostCallOutput, ClosedWonHandoff, TicketTriageOutput, WeeklyMarketplacePulse)
}


class Webhook(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def blank_means_missing(cls, data: Any) -> Any:
        """Helpdesk and CRM templates fill empty fields with "", which must not fail an int or enum field."""
        return {k: v for k, v in data.items() if v != ""} if isinstance(data, dict) else data


Upper = BeforeValidator(lambda value: value.upper() if isinstance(value, str) else value)


class HubSpotWebhook(Webhook):
    """Body of a HubSpot workflow webhook with a custom payload. owner_slack_id is a Slack member ID.

    account_updated must map every account field, because it becomes the new mirror row.
    """

    event_type: Literal["meeting_booked", "deal_closed_won", "account_updated"]
    account_key: str
    account_type: Literal["THERAPIST_SUPPLY", "B2B_PARTNER"] = "THERAPIST_SUPPLY"
    hubspot_record_id: str = ""
    display_name: str = ""
    owner_email: str = ""
    owner_slack_id: str = ""
    lifecycle_stage: str = ""
    icp_tier: str = ""
    competitor: str = ""
    freshdesk_company_id: str = ""
    pause_outreach: bool = False
    deal_id: str = ""
    agreement_signed: str = ""
    target_go_live: str = ""
    recent_notes: str = ""


class FreshdeskWebhook(Webhook):
    """For requester_replied, description_text holds the new reply."""

    event_type: Literal["ticket_created", "requester_replied", "ticket_updated"] = "ticket_created"
    ticket_id: str
    subject: str = ""
    description_text: str = ""
    priority: Annotated[Literal["LOW", "MEDIUM", "HIGH", "URGENT"], Upper] = "MEDIUM"
    status: str = "Open"
    requester_email: str | None = None
    requester_phone: str | None = None
    csat_score: int | None = None
    has_attachment: bool = False
    created_at: str | None = None


class CallWebhook(Webhook):
    call_id: str
    source: Literal["GOOGLE_VOICE", "TWILIO"]
    call_type: Literal["THERAPIST_RECRUITING", "ONBOARDING", "RETENTION", "PARTNER_SALES", "CX"]
    account_key: str
    owner_email: str
    recipient_email: str | None = None
    transcript_text: str = ""
    audio_gcs_uri: str = ""
    called_at: str | None = None
    duration_minutes: int = 0
