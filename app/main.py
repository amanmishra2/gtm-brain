"""FastAPI routes. Each one verifies the sender, then hands a typed event to app/workflows.py.

Handlers are plain `def`, so FastAPI runs them in worker threads and the blocking clients never stall the loop.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Annotated, Any

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Response

from app import auth, workflows
from app.brain import GTMBrain, VertexClaudeBackend
from app.clients import FreshdeskClient, GmailDraftClient, HubSpotClient, SlackClient, Transcriber
from app.config import Settings, get_settings
from app.dlp import DLPFirewall, GoogleCloudDLPBackend
from app.lookup import IdentityLookup
from app.models import CallWebhook, FreshdeskWebhook, HubSpotWebhook
from app.store import BigQueryStore
from app.workflows import CrisisPagingError, Services


def build_services(settings: Settings) -> Services:
    if settings.dry_run:
        from app.offline import offline_services

        return offline_services(settings)
    settings.require_production_values()
    dlp = DLPFirewall(GoogleCloudDLPBackend(settings.gcp_project_id, settings.dlp_timeout_seconds))
    claude = VertexClaudeBackend(settings.gcp_project_id, settings.gcp_vertex_region)
    return Services(
        settings=settings,
        dlp=dlp,
        brain=GTMBrain(settings, dlp, claude),
        lookup=IdentityLookup(settings.pg_lookup_dsn, settings.identity_hmac_key, settings.identity_hmac_key_previous),
        store=BigQueryStore(settings),
        hubspot=HubSpotClient(settings.hubspot_access_token),
        freshdesk=FreshdeskClient(settings.freshdesk_domain, settings.freshdesk_api_key),
        gmail=GmailDraftClient(settings.gmail_service_account),
        slack=SlackClient(settings.slack_bot_token),
        transcriber=Transcriber(settings),
    )


@lru_cache(maxsize=1)
def get_services() -> Services:
    return build_services(get_settings())


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    get_services()  # a missing secret stops the new revision here, before it takes traffic
    yield


app = FastAPI(title="gtm-brain", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
ServicesDep = Annotated[Services, Depends(get_services)]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/webhooks/hubspot")
def hubspot(event: Annotated[HubSpotWebhook, Depends(auth.hubspot_event)], s: ServicesDep) -> dict[str, Any]:
    return workflows.handle_hubspot(s, event)


@app.post("/webhooks/freshdesk")
def freshdesk(event: Annotated[FreshdeskWebhook, Depends(auth.freshdesk_event)], s: ServicesDep) -> dict[str, Any]:
    return _page_or_fail(lambda: workflows.handle_ticket(s, event))


@app.post("/webhooks/calls")
def calls(event: Annotated[CallWebhook, Depends(auth.call_event)], s: ServicesDep) -> dict[str, Any]:
    return _page_or_fail(lambda: workflows.handle_call(s, event))


@app.post("/slack/events")
def slack(form: Annotated[dict, Depends(auth.slack_form)], s: ServicesDep, background: BackgroundTasks) -> Response:
    """Slack waits three seconds, and a brief takes longer. Answer now and reply through response_url."""
    background.add_task(workflows.handle_slack, s, form)
    return Response("Working on it." if "command" in form else "", media_type="text/plain")


@app.post("/cron/weekly-voc", dependencies=[Depends(auth.cron_caller)])
def weekly_voc(s: ServicesDep) -> dict[str, Any]:
    return workflows.weekly_pulse(s)


@app.post("/cron/sync-hubspot", dependencies=[Depends(auth.cron_caller)])
def sync_hubspot(s: ServicesDep) -> dict[str, Any]:
    result = workflows.sync_hubspot(s)
    if result["failed"]:
        raise HTTPException(500, result)  # Cloud Scheduler shows the failure and can retry
    return result


def _page_or_fail(work: Any) -> dict[str, Any]:
    try:
        return work()
    except CrisisPagingError:
        raise HTTPException(502, "crisis signal found but nobody could be paged, retry") from None
