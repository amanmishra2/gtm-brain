"""Routes, request checks, the outreach breaker and the Slack controls."""

import base64
import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import httpx
import pytest
from fastapi.testclient import TestClient

from app import workflows
from app.config import Settings, get_settings
from app.main import app, build_services, get_services
from app.models import FreshdeskWebhook, HubSpotWebhook
from tests.conftest import sample

SECRET = "test-secret"
URL = "https://gtm-brain.example"


@pytest.fixture
def client(services, monkeypatch):
    settings = services.settings.model_copy(
        update={
            "public_base_url": URL,
            "hubspot_webhook_secret": SECRET,
            "freshdesk_webhook_token": SECRET,
            "calls_webhook_secret": SECRET,
            "slack_signing_secret": SECRET,
            "cron_service_account": "cron@project.example",
        }
    )
    app.dependency_overrides = {get_settings: lambda: settings, get_services: lambda: services}
    yield TestClient(app)
    app.dependency_overrides = {}


def signed(body: bytes, prefix: str, age: int = 0) -> dict[str, str]:
    stamp = str(int(time.time()) - age)
    digest = hmac.new(SECRET.encode(), f"v0:{stamp}:".encode() + body, hashlib.sha256).hexdigest()
    names = {
        "slack": ("x-slack-request-timestamp", "x-slack-signature"),
        "call": ("x-call-timestamp", "x-call-signature"),
    }
    return dict(zip(names[prefix], (stamp, f"v0={digest}"), strict=True))


def hubspot_v2(body: bytes, path: str = "/webhooks/hubspot") -> dict[str, str]:
    digest = hashlib.sha256(SECRET.encode() + b"POST" + (URL + path).encode() + body).hexdigest()
    return {"x-hubspot-signature-version": "v2", "x-hubspot-signature": digest}


def hubspot_v3(body: bytes, age: int = 0) -> dict[str, str]:
    stamp = str(int((time.time() - age) * 1000))
    raw = b"POST" + f"{URL}/webhooks/hubspot".encode() + body + stamp.encode()
    digest = base64.b64encode(hmac.new(SECRET.encode(), raw, hashlib.sha256).digest()).decode()
    return {"x-hubspot-signature-v3": digest, "x-hubspot-request-timestamp": stamp}


def body_of(schema: str) -> bytes:
    return json.dumps(sample(schema)["event"]).encode()


# --- Request checks ---


def test_health_is_open_and_the_api_docs_are_not(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/docs").status_code == client.get("/openapi.json").status_code == 404


@pytest.mark.parametrize(
    "path",
    [
        "/webhooks/hubspot",
        "/webhooks/freshdesk",
        "/webhooks/calls",
        "/slack/events",
        "/cron/weekly-voc",
        "/cron/sync-hubspot",
    ],
)
def test_unsigned_requests_are_rejected_with_or_without_a_secret(client, services, path):
    assert client.post(path, content=b"{}").status_code == 401
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    empty = {"x-webhook-token": "", "x-slack-signature": "", "x-call-signature": "", "x-hubspot-signature": ""}
    assert client.post(path, content=b"{}", headers=empty).status_code == 401
    assert services.slack.sent == []


def test_signed_webhooks_are_accepted(client):
    body = body_of("PreCallBrief")
    assert client.post("/webhooks/hubspot", content=body, headers=hubspot_v2(body)).json()["status"] == "posted"
    assert client.post("/webhooks/hubspot", content=body, headers=hubspot_v3(body)).json()["status"] == "posted"
    body = body_of("PostCallOutput")
    assert client.post("/webhooks/calls", content=body, headers=signed(body, "call")).json()["draft"] == "staged"
    body = body_of("TicketTriageOutput")
    reply = client.post("/webhooks/freshdesk", content=body, headers={"x-webhook-token": SECRET})
    assert reply.json()["status"] == "triaged"


def test_old_or_changed_requests_are_rejected(client):
    body = body_of("PreCallBrief")
    assert client.post("/webhooks/hubspot", content=body, headers=hubspot_v3(body, age=600)).status_code == 401
    assert client.post("/webhooks/hubspot", content=body + b" ", headers=hubspot_v2(body)).status_code == 401
    assert client.post("/webhooks/calls", content=body, headers=signed(body, "call", age=600)).status_code == 401


def test_a_bad_payload_error_does_not_repeat_the_payload(client):
    body = json.dumps({"ticket_id": "1", "priority": "SSN 412-55-9081"}).encode()
    reply = client.post("/webhooks/freshdesk", content=body, headers={"x-webhook-token": SECRET})
    assert reply.status_code == 422
    assert "412-55-9081" not in reply.text


def test_cron_needs_the_right_google_account(client, monkeypatch):
    claims = {"email": "someone@else.example", "email_verified": True}
    monkeypatch.setattr("google.oauth2.id_token.verify_oauth2_token", lambda *_, **__: claims)
    headers = {"authorization": "Bearer token"}
    assert client.post("/cron/weekly-voc", headers=headers).status_code == 401
    claims["email"] = "cron@project.example"
    assert client.post("/cron/weekly-voc", headers=headers).json()["status"] == "posted"


def test_a_crisis_nobody_was_paged_for_returns_502_so_it_is_retried(client, services, monkeypatch):
    def down(*_):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(services.slack, "post", down)
    body = json.dumps({"ticket_id": "1", "description_text": "I want to kill myself"}).encode()
    reply = client.post("/webhooks/freshdesk", content=body, headers={"x-webhook-token": SECRET})
    assert reply.status_code == 502


def test_production_refuses_to_start_without_its_secrets():
    with pytest.raises(RuntimeError, match="identity_hmac_key"):
        build_services(Settings(_env_file=None))


# --- Outreach breaker ---


def new_ticket(**changes) -> FreshdeskWebhook:
    return FreshdeskWebhook(**({"ticket_id": "7", "requester_email": "alex.rivera@example.com"} | changes))


@pytest.mark.parametrize(
    ("account", "event", "reason"),
    [
        ({"tickets_24h": 0}, {"priority": "Urgent"}, "urgent ticket open"),
        ({"tickets_24h": 0}, {"priority": "Urgent", "status": "Closed"}, None),
        ({"tickets_24h": 2}, {}, "3 tickets in 24 hours"),
        ({"tickets_24h": 1}, {}, None),
        ({"tickets_24h": 2}, {"event_type": "ticket_updated"}, None),
        ({"tickets_24h": 0, "avg_csat_30d": 2.5}, {}, "30-day CSAT is 2.5"),
        ({"tickets_24h": 0, "avg_csat_30d": None}, {}, None),
    ],
)
def test_breaker_rules(settings, account, event, reason):
    assert workflows.breaker_reason(settings, account, new_ticket(**event)) == reason


def test_breaker_pauses_hubspot_even_when_the_model_reply_is_unusable(services):
    services.brain._llm.queue = ["junk", "junk"]
    workflows.handle_ticket(services, new_ticket())
    assert '"gtm_pause_outreach": "true"' in services.hubspot.texts("hubspot_properties")[0]


def test_breaker_never_claims_a_pause_that_failed(services, monkeypatch):
    def down(*_):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(services.hubspot, "update_properties", down)
    workflows.handle_ticket(services, new_ticket())
    assert "could NOT be updated" in services.slack.texts("slack_alerts")[0]
    assert "Outreach: CLEAR" in services.freshdesk.texts("freshdesk_private_note")[0]


def test_an_unknown_requester_is_still_triaged(services):
    workflows.handle_ticket(services, new_ticket(requester_email="nobody@example.com"))
    assert "Account: no match" in services.freshdesk.texts("freshdesk_private_note")[0]


def test_nightly_sync_can_set_a_pause_but_never_clears_one(services):
    assert workflows.sync_hubspot(services) == {"status": "synced", "updated": 3, "failed": 0}
    sent = {p["id"]: p for p in map(json.loads, services.hubspot.texts("hubspot_properties"))}
    assert "gtm_pause_outreach" not in sent["90210001"]
    assert sent["90210003"]["gtm_pause_outreach"] == "true"
    assert sent["90210003"]["type"] == "companies"


def test_account_update_writes_the_mirror_and_nothing_else(services):
    event = sample("PreCallBrief")["event"] | {"event_type": "account_updated", "pause_outreach": True}
    assert workflows.handle_hubspot(services, HubSpotWebhook(**event)) == {"status": "stored"}
    assert [table for table, _ in services.store.rows] == ["hubspot_accounts"]
    assert services.slack.sent == []


# --- Slack controls ---


def send_slack(client, **form) -> httpx.Response:
    body = urlencode(form).encode()
    return client.post("/slack/events", content=body, headers=signed(body, "slack"))


def command(client, name: str, text: str) -> httpx.Response:
    return send_slack(client, command=name, text=text, user_id="U0PRIYA", response_url="https://hooks.slack.example/1")


def click(client, blocks: list[dict], action_id: str, user: str) -> None:
    button = next(e for e in blocks[-1]["elements"] if e["action_id"] == action_id)
    payload = {
        "user": {"id": user},
        "actions": [button],
        "message": {"blocks": blocks},
        "response_url": "https://hooks.slack.example/1",
    }
    assert send_slack(client, payload=json.dumps(payload)).status_code == 200


def test_slash_commands(client, services):
    command(client, "/brief", "dana.whitfield@example.org")
    assert "PRE-CALL BRIEF: Dana Whitfield" in services.slack.texts("slack_response")[-1]
    command(client, "/draft", "dana.whitfield@example.org send the payout details")
    assert len(services.gmail.texts("gmail_draft")) == 1
    command(client, "/pause", "dana.whitfield@example.org waiting on a call to 415-555-0134")
    assert "415-555-0134" not in services.slack.texts("slack_alerts")[-1]
    command(client, "/resume", "dana.whitfield@example.org")
    values = [json.loads(p)["gtm_pause_outreach"] for p in services.hubspot.texts("hubspot_properties")]
    assert values == ["true", "false"]
    command(client, "/brief", "nobody@example.com")
    assert "No account found" in services.slack.texts("slack_response")[-1]


def test_only_the_owner_can_approve_a_handoff(client, services):
    workflows.handle_hubspot(services, HubSpotWebhook(**sample("ClosedWonHandoff")["event"]))
    card, blocks = services.slack.texts("slack_alerts")[0], services.slack.blocks[0]
    click(client, blocks, "handoff_approve", "U0LUIS")
    assert services.freshdesk.texts("freshdesk_company_note") == []
    click(client, blocks, "handoff_approve", "U0PRIYA")
    assert services.freshdesk.texts("freshdesk_company_note") == [card]
    statuses = [row["human_gate_status"] for table, row in services.store.rows if table == "asset_audit_log"]
    assert statuses == ["PENDING", "APPROVED"]


def test_a_rejected_handoff_never_reaches_freshdesk(client, services):
    workflows.handle_hubspot(services, HubSpotWebhook(**sample("ClosedWonHandoff")["event"]))
    click(client, services.slack.blocks[0], "handoff_reject", "U0PRIYA")
    assert services.freshdesk.texts("freshdesk_company_note") == []


def test_a_handoff_without_checked_text_has_no_approve_button(services):
    services.brain._llm.queue = ["junk", "junk"]
    workflows.handle_hubspot(services, HubSpotWebhook(**sample("ClosedWonHandoff")["event"]))
    assert all(block["type"] != "actions" for block in services.slack.blocks[0])


def test_feedback_and_breaker_buttons(client, services):
    workflows.handle_hubspot(services, HubSpotWebhook(**sample("PreCallBrief")["event"]))
    click(client, services.slack.blocks[0], "feedback_flag", "U0PRIYA")
    assert services.store.rows[-1][1]["feedback_vote"] == "FLAG_ISSUE"
    workflows.handle_ticket(services, new_ticket())
    click(client, services.slack.blocks[1], "breaker_resume", "U0PRIYA")
    assert json.loads(services.hubspot.texts("hubspot_properties")[-1])["gtm_pause_outreach"] == "false"


def test_customer_text_cannot_ping_a_slack_channel(services):
    reply = sample("PreCallBrief")["reply"] | {"support_context": "<!channel> <https://evil.example|click>"}
    services.brain._llm.queue = [json.dumps(reply)]
    workflows.handle_hubspot(services, HubSpotWebhook(**sample("PreCallBrief")["event"]))
    kinds = {
        b["text"]["type"] for b in services.slack.blocks[0] if b["type"] == "section" and "evil" in b["text"]["text"]
    }
    assert kinds == {"plain_text"}
