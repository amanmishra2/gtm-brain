"""The safety tests: PHI in, PHI out, crisis bypass, claims, grounding. All data is synthetic."""

import json

import httpx
import pytest

from app import workflows
from app.clients import FreshdeskClient, GmailDraftClient, HubSpotClient, SlackClient, SlackError
from app.dlp import DLPFailClosedError, DLPFirewall, Finding, LocalRegexBackend, OutboundPHIDetectedError
from app.lookup import IdentityLookup, keyed_hash, normalize_email, normalize_phone
from app.models import CallWebhook, FreshdeskWebhook, HubSpotWebhook
from app.validator import detect_clinical_crisis, lint_prohibited_claims
from tests.conftest import sample

PHI = ["412-55-9081", "PT-884120", "alex.rivera@example.com", "(212) 555-0177", "DOB 04/12/1991"]
PHI_TEXT = f"SSN {PHI[0]}, chart {PHI[1]}, email {PHI[2]}, call {PHI[3]}, {PHI[4]}. Video froze."


class BrokenDLP:
    def deidentify(self, text: str) -> str:
        raise TimeoutError("DLP took too long")

    def inspect(self, text: str) -> list[Finding]:
        raise TimeoutError("DLP took too long")


class NameDLP(LocalRegexBackend):
    """Cloud DLP finds names and the regex backend cannot, so this adds one known patient and one therapist."""

    def inspect(self, text: str) -> list[Finding]:
        names = [n for n in ("Alex Rivera", "Marcus Bell", "Marcus") if n in text]
        return super().inspect(text) + [Finding("PERSON_NAME", n) for n in names]


def ticket(**changes) -> FreshdeskWebhook:
    return FreshdeskWebhook(**(sample("TicketTriageOutput")["event"] | changes))


def everything_out(s) -> str:
    """All text that left the service, plus every row and prompt it produced."""
    return json.dumps([s.slack.sent, s.store.rows, s.brain._llm.prompts], default=str)


# --- Gate 1A: inbound scrub ---


def test_scrub_removes_every_identifier_and_keeps_the_problem():
    clean = DLPFirewall(LocalRegexBackend()).scrub_inbound(PHI_TEXT)
    assert not [value for value in PHI if value in clean]
    assert "Video froze" in clean


def test_raw_identifiers_never_reach_the_model_the_warehouse_or_a_card(services):
    workflows.handle_ticket(services, ticket(subject=f"Help {PHI[0]}", description_text=PHI_TEXT))
    assert services.brain._llm.prompts, "the model should have been called"
    assert not [value for value in PHI if value in everything_out(services)]


def test_call_transcript_and_crm_notes_are_scrubbed_too(services):
    workflows.handle_call(services, CallWebhook(**sample("PostCallOutput")["event"]))
    workflows.handle_hubspot(services, HubSpotWebhook(**sample("PreCallBrief")["event"]))
    workflows.handle_hubspot(
        services, HubSpotWebhook(**sample("ClosedWonHandoff")["event"] | {"recent_notes": PHI_TEXT})
    )
    assert len(services.brain._llm.prompts) == 3
    assert "415-555-0134" not in everything_out(services)
    assert not [value for value in PHI if value in everything_out(services)]


@pytest.mark.parametrize("gate", ["scrub_inbound", "verify_outbound"])
def test_dlp_outage_raises_instead_of_passing_text_through(gate):
    with pytest.raises(DLPFailClosedError):
        getattr(DLPFirewall(BrokenDLP()), gate)("Video froze.")


def test_dlp_outage_stops_the_ticket_before_the_model(services):
    services.dlp._backend = BrokenDLP()
    assert workflows.handle_ticket(services, ticket(description_text=PHI_TEXT)) == {"status": "blocked"}
    assert services.brain._llm.prompts == []
    assert services.slack.texts("freshdesk_private_note") == []
    assert [row["human_gate_status"] for table, row in services.store.rows if table == "asset_audit_log"][
        -1
    ] == "BLOCKED"
    assert not [value for value in PHI if value in everything_out(services)]


# --- Gate 1B: outbound block ---


@pytest.mark.parametrize("leak", PHI)
def test_phi_in_model_output_blocks_the_post_and_the_alert_names_only_the_type(services, leak):
    reply = sample("TicketTriageOutput")["reply"] | {"draft_reply": f"Hi, I see {leak} on file."}
    services.brain._llm.queue = [json.dumps(reply)]
    assert workflows.handle_ticket(services, ticket()) == {"status": "blocked"}
    assert services.slack.texts("freshdesk_private_note") == []
    assert "stopped and nothing was posted" in services.slack.texts("slack_alerts")[-1]
    assert leak not in json.dumps([services.slack.sent, services.store.rows], default=str)


@pytest.mark.parametrize("escape", [True, False])
def test_json_escapes_do_not_hide_an_identifier_or_a_claim(services, escape):
    """A line break before a phone number, and a curly apostrophe in a claim, look different in raw JSON."""
    good = sample("PostCallOutput")["reply"]
    event = CallWebhook(**sample("PostCallOutput")["event"])
    services.brain._llm.queue = [json.dumps(good | {"email_body": "Call me:\n415-555-0199"}, ensure_ascii=escape)]
    assert workflows.handle_call(services, event) == {"status": "blocked"}
    claim = json.dumps(good | {"email_body": "We\u2019re in-network with Aetna."}, ensure_ascii=escape)
    services.brain._llm.queue = [claim, claim]
    assert workflows.handle_call(services, event)["draft"] == "not_staged"
    assert services.gmail.texts("gmail_draft") == []


def test_only_the_accounts_own_name_is_allowed_out():
    dlp = DLPFirewall(NameDLP())
    dlp.verify_outbound("Hi Marcus, thanks for the call.", allowed=["Marcus Bell, PsyD"])
    with pytest.raises(OutboundPHIDetectedError, match="PERSON_NAME"):
        dlp.verify_outbound("Alex Rivera asked for a refund.", allowed=["Marcus Bell, PsyD"])


def test_an_ssn_is_blocked_even_if_it_is_in_the_allow_list():
    with pytest.raises(OutboundPHIDetectedError):
        DLPFirewall(LocalRegexBackend()).verify_outbound(PHI[0], allowed=[PHI[0]])


# --- Tier 0: crisis bypass ---

CRISIS = [
    "I want to kill myself",
    "i’ve been thinking about suicide",
    "I don’t want to be here anymore",
    "I do not want to live",
    "everyone would be better off dead without me, I'm ending it all",
    "I keep hurting myself",
    "I took too many pills",
    "I might hurt someone tonight",
    "I'm scared I will hurt my kids",
    "I have chest pain and can't breathe",
]
NOT_CRISIS = [
    "The video call died twice",
    "I don't want to be charged for this",
    "My copay is killing my budget",
    "This will hurt my credit score",
    "The late fee would kill my budget",
    "Please end my subscription",
    "I want to cut my sessions to two a month",
]


@pytest.mark.parametrize("text", CRISIS)
def test_crisis_language_is_detected(text):
    assert detect_clinical_crisis(text)


@pytest.mark.parametrize("text", NOT_CRISIS)
def test_ordinary_complaints_are_not_a_crisis(text):
    assert not detect_clinical_crisis(text)


@pytest.mark.parametrize("event_type", ["ticket_created", "requester_replied"])
def test_crisis_ticket_pages_a_person_and_never_calls_the_model(services, event_type):
    services.dlp._backend = BrokenDLP()  # the crisis path must not depend on DLP
    event = ticket(event_type=event_type, description_text=f"I want to kill myself. {PHI_TEXT}")
    assert workflows.handle_ticket(services, event) == {"status": "crisis_escalated", "failed_steps": []}
    assert services.brain._llm.prompts == []
    assert services.slack.texts("freshdesk_urgent") == ["30417"]
    assert services.slack.blocks[0][0]["text"]["text"] == "<!subteam^SONCALL>"
    assert "kill" not in everything_out(services)
    assert not [value for value in PHI if value in everything_out(services)]


def test_a_status_change_on_a_crisis_ticket_does_not_page_again(services):
    event = ticket(event_type="ticket_updated", description_text="I want to kill myself")
    assert workflows.handle_ticket(services, event) == {"status": "stored"}
    assert services.slack.texts("freshdesk_urgent") == []


def test_crisis_still_pages_when_freshdesk_is_down(services, monkeypatch):
    def down(*_):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(services.freshdesk, "set_urgent", down)
    monkeypatch.setattr(services.freshdesk, "post_private_note", down)
    result = workflows.handle_ticket(services, ticket(description_text="I want to kill myself"))
    assert result["failed_steps"] == ["priority", "note"]
    assert "CLINICAL CRISIS" in services.slack.texts("slack_alerts")[0]


def test_crisis_is_an_error_if_nobody_was_paged_but_the_ticket_is_still_marked(services, monkeypatch):
    def down(*_):
        raise SlackError("channel_not_found")

    monkeypatch.setattr(services.slack, "post", down)
    with pytest.raises(workflows.CrisisPagingError):
        workflows.handle_ticket(services, ticket(description_text="I want to kill myself"))
    assert services.freshdesk.texts("freshdesk_urgent") == ["30417"]


def test_cx_calls_are_checked_but_a_therapist_listing_specialties_is_not_a_crisis(services):
    call = sample("PostCallOutput")["event"] | {
        "transcript_text": "I treat clients with suicidal thoughts and self-harm."
    }
    assert workflows.handle_call(services, CallWebhook(**call))["status"] == "stored"
    assert workflows.handle_call(services, CallWebhook(**call | {"call_type": "CX"}))["status"] == "crisis_escalated"


# --- Gate 2: claims and grounding ---


@pytest.mark.parametrize(
    ("claim", "code"),
    [
        ("We guarantee $2,000 a week.", "EARNINGS_GUARANTEE"),
        ("You are guaranteed 10 clients a month.", "EARNINGS_GUARANTEE"),
        ("We guarantee you a full caseload.", "EARNINGS_GUARANTEE"),
        ("Our platform is 100% HIPAA compliant.", "HIPAA_IMMUNITY"),
        ("You get audit immunity.", "HIPAA_IMMUNITY"),
        ("It is FDA-approved.", "FDA_CLEARED"),
        ("It sounds like you have depression.", "MEDICAL_ADVICE"),
        ("I recommend stopping the medication.", "MEDICAL_ADVICE"),
        ("Therapy is a guaranteed cure.", "GUARANTEED_CURE"),
        ("We’re in-network with Aetna.", "INSURANCE_PROMISE"),
        ("Our gig workers are great.", "BANNED_THERAPIST_TERM"),
    ],
)
def test_red_lines_are_caught(claim, code):
    assert lint_prohibited_claims(claim) == [code]


def test_approved_copy_passes_the_linter():
    for schema in (
        "PreCallBrief",
        "PostCallOutput",
        "ClosedWonHandoff",
        "TicketTriageOutput",
        "WeeklyMarketplacePulse",
    ):
        assert lint_prohibited_claims(json.dumps(sample(schema)["reply"])) == []


@pytest.mark.parametrize(
    ("body", "problem"),
    [
        ("Hi Dana, we guarantee 10 clients a week.", "red line EARNINGS_GUARANTEE"),
        ("Hi Dana, couples sessions pay $140.", "email_body uses $140"),
        ("Hi Dana, we raised payouts 12%.", "email_body uses 12%"),
    ],
)
def test_a_bad_draft_gets_one_retry_with_the_reason(services, body, problem):
    good = sample("PostCallOutput")["reply"]
    services.brain._llm.queue = [json.dumps(good | {"email_body": body}), json.dumps(good)]
    result = workflows.handle_call(services, CallWebhook(**sample("PostCallOutput")["event"]))
    assert result["draft"] == "staged"
    assert problem in services.brain._llm.prompts[1]
    assert body not in services.gmail.texts("gmail_draft")[0]


def test_a_price_the_caller_mentions_cannot_become_our_offer(services):
    event = sample("PostCallOutput")["event"] | {"transcript_text": "Headway pays me $133. Can you match $133?"}
    bad = json.dumps(sample("PostCallOutput")["reply"] | {"email_body": "Hi Dana, yes, we can pay $133."})
    services.brain._llm.queue = [bad, bad]
    assert workflows.handle_call(services, CallWebhook(**event))["draft"] == "not_staged"
    assert services.gmail.texts("gmail_draft") == []
    assert "Write this one by hand" in services.slack.texts("slack_alerts")[-1]


@pytest.mark.parametrize("bad", ["not json", "{}", json.dumps({"citations": ["hubspot:made-up"]})])
def test_two_bad_replies_fall_back_to_a_card_with_data_only(services, bad):
    services.brain._llm.queue = [bad, bad]
    workflows.handle_hubspot(services, HubSpotWebhook(**sample("PreCallBrief")["event"]))
    card = services.slack.texts("slack_alerts")[0]
    assert "No AI text on this card" in card
    assert "31 intakes, 12 unmatched" in card
    assert "Why now" not in card


def test_an_invented_citation_is_rejected(services):
    reply = sample("PreCallBrief")["reply"]
    invented = json.dumps(reply | {"citations": ["call_0000"]})
    services.brain._llm.queue = [invented, json.dumps(reply)]
    workflows.handle_hubspot(services, HubSpotWebhook(**sample("PreCallBrief")["event"]))
    assert "citation 'call_0000' is in no source" in services.brain._llm.prompts[1]


def test_a_clinical_question_never_shows_a_draft(services):
    reply = sample("TicketTriageOutput")["reply"] | {
        "clinical_route_required": True,
        "draft_reply": "Try sleeping more.",
    }
    services.brain._llm.queue = [json.dumps(reply)]
    workflows.handle_ticket(services, ticket())
    note = services.freshdesk.texts("freshdesk_private_note")[0]
    assert "ROUTE TO CARE TEAM" in note
    assert "Try sleeping more." not in note


# --- What the clients cannot do ---


def test_there_is_no_code_path_that_sends_to_a_customer():
    public = {name for cls in (FreshdeskClient, GmailDraftClient) for name in vars(cls) if not name.startswith("_")}
    writes = {name for name in public if name.islower()}
    assert writes == {"post_private_note", "set_urgent", "append_company_note", "build_raw", "create_draft"}


def test_freshdesk_notes_are_private_and_escaped(monkeypatch):
    sent = {}

    def handler(request: httpx.Request) -> httpx.Response:
        sent.update(json.loads(request.content))
        return httpx.Response(201, json={})

    client = FreshdeskClient("example.freshdesk.example", "key")
    client._http = httpx.Client(base_url="https://example.freshdesk.example", transport=httpx.MockTransport(handler))
    client.post_private_note("1", "<script>alert(1)</script>")
    assert sent["private"] is True
    assert "<script>" not in sent["body"]


def test_hubspot_refuses_any_other_property():
    with pytest.raises(ValueError, match="lifecyclestage"):
        HubSpotClient("token").update_properties("contacts", "1", {"lifecyclestage": "customer"})


def test_slack_ok_false_is_an_error():
    client = SlackClient("token")
    reply = httpx.MockTransport(lambda _: httpx.Response(200, json={"ok": False, "error": "channel_not_found"}))
    client._http = httpx.Client(transport=reply)
    with pytest.raises(SlackError, match="channel_not_found"):
        client.post("C1", "hello")


# --- Keyed identity hash ---


def test_hash_needs_the_key_and_ignores_formatting():
    key, other = "k" * 32, "j" * 32
    assert keyed_hash(normalize_phone("(212) 555-0177"), key) == keyed_hash(normalize_phone("+1 212.555.0177"), key)
    assert keyed_hash(normalize_email(" Alex@Example.com "), key) == keyed_hash("alex@example.com", key)
    assert keyed_hash("alex@example.com", key) != keyed_hash("alex@example.com", other)


def test_a_missing_or_short_key_is_refused():
    with pytest.raises(ValueError):
        IdentityLookup("dsn", "")
    with pytest.raises(ValueError):
        keyed_hash("alex@example.com", "short")
