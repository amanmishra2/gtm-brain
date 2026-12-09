"""Small REST wrappers. What each one cannot do matters as much as what it can:

- HubSpotClient writes notes, the note pin and four custom properties. Any other property raises.
- FreshdeskClient writes private notes. It has no method that replies to a requester.
- GmailDraftClient creates drafts. It has no method that sends.
"""

import base64
import html
import time
from email.message import EmailMessage
from typing import Any

import httpx

from app.config import Settings

TIMEOUT = 10.0


class SlackError(RuntimeError):
    """Slack answers most failures with HTTP 200 and ok=false, so the body has to be checked."""


def to_html(text: str) -> str:
    """Escapes model and customer text before it goes into a note that renders HTML."""
    return f"<div>{html.escape(text)}</div>".replace("\n", "<br>")


class HubSpotClient:
    BRAIN_PROPERTIES = frozenset(
        {"gtm_pause_outreach", "gtm_open_p1_count", "gtm_partner_health", "gtm_active_patients_30d"}
    )
    # HubSpot's own association type IDs for note-to-contact and note-to-company.
    NOTE_ASSOCIATION = {"contacts": 202, "companies": 190}

    def __init__(self, token: str) -> None:
        self._http = httpx.Client(
            base_url="https://api.hubapi.com", headers={"Authorization": f"Bearer {token}"}, timeout=TIMEOUT
        )

    def _patch(self, object_type: str, record_id: str, properties: dict[str, Any]) -> None:
        path = f"/crm/v3/objects/{object_type}/{record_id}"
        self._http.patch(path, json={"properties": properties}).raise_for_status()

    def update_properties(self, object_type: str, record_id: str, properties: dict[str, Any]) -> None:
        if extra := properties.keys() - self.BRAIN_PROPERTIES:
            raise ValueError(f"not a GTM Brain property: {sorted(extra)}")
        self._patch(object_type, record_id, properties)

    def pin_note(self, object_type: str, record_id: str, text: str) -> None:
        association = {
            "associationCategory": "HUBSPOT_DEFINED",
            "associationTypeId": self.NOTE_ASSOCIATION[object_type],
        }
        payload = {
            "properties": {"hs_note_body": to_html(text), "hs_timestamp": int(time.time() * 1000)},
            "associations": [{"to": {"id": record_id}, "types": [association]}],
        }
        reply = self._http.post("/crm/v3/objects/notes", json=payload).raise_for_status()
        self._patch(object_type, record_id, {"hs_pinned_engagement_id": reply.json()["id"]})


class FreshdeskClient:
    URGENT = 4

    def __init__(self, domain: str, api_key: str) -> None:
        self._http = httpx.Client(base_url=f"https://{domain}/api/v2", auth=(api_key, "X"), timeout=TIMEOUT)

    def post_private_note(self, ticket_id: str, text: str) -> None:
        payload = {"body": to_html(text), "private": True}
        self._http.post(f"/tickets/{ticket_id}/notes", json=payload).raise_for_status()

    def set_urgent(self, ticket_id: str) -> None:
        self._http.put(f"/tickets/{ticket_id}", json={"priority": self.URGENT}).raise_for_status()

    def append_company_note(self, company_id: str, text: str) -> None:
        """A PUT replaces the whole note, so read it first and add to it."""
        current = self._http.get(f"/companies/{company_id}").raise_for_status().json().get("note") or ""
        note = f"{text}\n\n{current}".strip()
        self._http.put(f"/companies/{company_id}", json={"note": note}).raise_for_status()


class GmailDraftClient:
    """Acts as one sales rep through domain-wide delegation, signed by IAM so no key file exists.

    Gmail has no draft-only permission: the gmail.compose scope can also send. What keeps this draft-only is
    that the code calls a single endpoint, /drafts.
    """

    SCOPE = "https://www.googleapis.com/auth/gmail.compose"
    BANNER = "[AI DRAFT — VERIFY BRACKETED ITEMS & REMOVE THIS LINE BEFORE SENDING]"

    def __init__(self, service_account: str) -> None:
        self._service_account = service_account

    @classmethod
    def build_raw(cls, to_email: str, subject: str, body: str) -> str:
        message = EmailMessage()
        message["To"], message["Subject"] = to_email, " ".join(subject.split())
        message.set_content(f"{cls.BANNER}\n\n{body}")
        return base64.urlsafe_b64encode(message.as_bytes()).decode()

    def create_draft(self, rep_email: str, to_email: str, subject: str, body: str) -> None:
        import google.auth
        from google.auth import iam
        from google.auth.transport.requests import Request
        from google.oauth2 import service_account

        request = Request()
        source, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        creds = service_account.Credentials(
            signer=iam.Signer(request, source, self._service_account),
            service_account_email=self._service_account,
            token_uri="https://oauth2.googleapis.com/token",
            scopes=[self.SCOPE],
            subject=rep_email,
        )
        creds.refresh(request)
        httpx.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/drafts",
            headers={"Authorization": f"Bearer {creds.token}"},
            json={"message": {"raw": self.build_raw(to_email, subject, body)}},
            timeout=TIMEOUT,
        ).raise_for_status()


class SlackClient:
    def __init__(self, token: str) -> None:
        self._http = httpx.Client(headers={"Authorization": f"Bearer {token}"}, timeout=TIMEOUT)

    def post(self, channel: str, text: str, blocks: list[dict] | None = None) -> None:
        payload = {"channel": channel, "text": text, **({"blocks": blocks} if blocks else {})}
        reply = self._http.post("https://slack.com/api/chat.postMessage", json=payload).raise_for_status().json()
        if not reply.get("ok"):
            raise SlackError(reply.get("error", "unknown"))

    def respond(self, response_url: str, text: str, *, replace: bool = False) -> None:
        """Answers a command or button. Only the person who clicked sees it, unless it replaces the card."""
        kind = {"replace_original": True} if replace else {"response_type": "ephemeral", "replace_original": False}
        httpx.post(response_url, json={"text": text, **kind}, timeout=TIMEOUT).raise_for_status()


class Transcriber:
    """Speech-to-Text v2. Chirp 2 runs in regional endpoints, and calls over a minute need the batch method."""

    def __init__(self, settings: Settings) -> None:
        self._region, self._project = settings.speech_region, settings.gcp_project_id

    def transcribe(self, gcs_uri: str) -> str:
        from google.cloud.speech_v2 import SpeechClient
        from google.cloud.speech_v2.types import cloud_speech as speech

        client = SpeechClient(client_options={"api_endpoint": f"{self._region}-speech.googleapis.com"})
        request = speech.BatchRecognizeRequest(
            recognizer=f"projects/{self._project}/locations/{self._region}/recognizers/_",
            config=speech.RecognitionConfig(
                auto_decoding_config=speech.AutoDetectDecodingConfig(), language_codes=["en-US"], model="chirp_2"
            ),
            files=[speech.BatchRecognizeFileMetadata(uri=gcs_uri)],
            recognition_output_config=speech.RecognitionOutputConfig(
                inline_response_config=speech.InlineOutputConfig()
            ),
        )
        result = client.batch_recognize(request=request).result(timeout=600).results[gcs_uri]
        if result.error.code:
            raise RuntimeError(f"transcription failed with code {result.error.code}")
        parts = result.inline_result.transcript.results
        return " ".join(part.alternatives[0].transcript for part in parts if part.alternatives)
