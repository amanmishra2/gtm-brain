"""Request checks. Cloud Run accepts public traffic, so every route except /health must pass one of these.

Each check fails closed: a missing secret rejects the request instead of skipping the check.
"""

import base64
import hashlib
import hmac
import time
from collections.abc import Mapping
from typing import Annotated
from urllib.parse import parse_qsl

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings
from app.models import CallWebhook, FreshdeskWebhook, HubSpotWebhook

MAX_AGE_SECONDS = 300


def _same(expected: str, given: str) -> bool:
    return hmac.compare_digest(expected.encode(), given.encode())


def _fresh(timestamp: str, per_second: int = 1) -> bool:
    return timestamp.isdigit() and abs(time.time() - int(timestamp) / per_second) <= MAX_AGE_SECONDS


def hubspot_ok(secret: str, method: str, url: str, body: bytes, headers: Mapping[str, str]) -> bool:
    """Workflow webhook actions send the v2 signature. App webhooks send v3, which also has a timestamp."""
    if not secret:
        return False
    if signature := headers.get("x-hubspot-signature-v3", ""):
        stamp = headers.get("x-hubspot-request-timestamp", "")
        digest = hmac.new(secret.encode(), method.encode() + url.encode() + body + stamp.encode(), hashlib.sha256)
        return _fresh(stamp, per_second=1000) and _same(base64.b64encode(digest.digest()).decode(), signature)
    if headers.get("x-hubspot-signature-version") != "v2":
        return False
    expected = hashlib.sha256(secret.encode() + method.encode() + url.encode() + body).hexdigest()
    return _same(expected, headers.get("x-hubspot-signature", ""))


def signed_body_ok(secret: str, body: bytes, stamp: str, signature: str) -> bool:
    """Slack's scheme: HMAC-SHA256 over "v0:timestamp:body". The call recorder signs its posts the same way."""
    expected = hmac.new(secret.encode(), f"v0:{stamp}:".encode() + body, hashlib.sha256).hexdigest()
    return bool(secret) and _fresh(stamp) and _same(f"v0={expected}", signature)


def _parse[T: BaseModel](model: type[T], body: bytes) -> T:
    try:
        return model.model_validate_json(body)
    except ValidationError as exc:
        # Pydantic's own message repeats the input, which can hold patient text.
        raise HTTPException(422, [{"loc": e["loc"], "type": e["type"]} for e in exc.errors()]) from None


def _require(passed: bool) -> None:
    if not passed:
        raise HTTPException(401, "request could not be verified")


SettingsDep = Annotated[Settings, Depends(get_settings)]


async def hubspot_event(request: Request, settings: SettingsDep) -> HubSpotWebhook:
    body, url = await request.body(), settings.public_base_url.rstrip("/") + request.url.path
    _require(hubspot_ok(settings.hubspot_webhook_secret, request.method, url, body, request.headers))
    return _parse(HubSpotWebhook, body)


async def freshdesk_event(request: Request, settings: SettingsDep) -> FreshdeskWebhook:
    token = settings.freshdesk_webhook_token
    _require(bool(token) and _same(token, request.headers.get("x-webhook-token", "")))
    return _parse(FreshdeskWebhook, await request.body())


async def call_event(request: Request, settings: SettingsDep) -> CallWebhook:
    body, headers = await request.body(), request.headers
    stamp, signature = headers.get("x-call-timestamp", ""), headers.get("x-call-signature", "")
    _require(signed_body_ok(settings.calls_webhook_secret, body, stamp, signature))
    return _parse(CallWebhook, body)


async def slack_form(request: Request, settings: SettingsDep) -> dict[str, str]:
    body, headers = await request.body(), request.headers
    stamp, signature = headers.get("x-slack-request-timestamp", ""), headers.get("x-slack-signature", "")
    _require(signed_body_ok(settings.slack_signing_secret, body, stamp, signature))
    return dict(parse_qsl(body.decode()))


def cron_caller(request: Request, settings: SettingsDep) -> None:
    """Cloud Scheduler sends a Google-signed OIDC token. Check who it is for and who sent it."""
    from google.auth import exceptions
    from google.auth.transport.requests import Request as GoogleRequest
    from google.oauth2 import id_token

    token = request.headers.get("authorization", "").removeprefix("Bearer ")
    _require(bool(token and settings.cron_service_account))
    try:
        claims = id_token.verify_oauth2_token(token, GoogleRequest(), audience=settings.public_base_url)
    except (ValueError, exceptions.GoogleAuthError):
        claims = {}
    _require(claims.get("email") == settings.cron_service_account and claims.get("email_verified") is True)
