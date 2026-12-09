# Operations

## Routes

All in [`app/main.py`](../app/main.py). Cloud Run accepts public traffic because HubSpot, Freshdesk and Slack cannot send a Google token, so each route checks its caller in [`app/auth.py`](../app/auth.py). A missing secret rejects every request.

| Route | Caller | Check |
|---|---|---|
| `POST /webhooks/hubspot` | HubSpot workflow: meeting booked, deal closed-won, account updated | HubSpot signature, v2 or v3 |
| `POST /webhooks/freshdesk` | Freshdesk rules: ticket created, requester replied, ticket updated | Token in `X-Webhook-Token` |
| `POST /webhooks/calls` | Whatever collects recordings from Google Voice and Twilio | HMAC-SHA256 over timestamp and body, 5-minute window |
| `POST /slack/events` | Slack commands and buttons | Slack signature, 5-minute window |
| `POST /cron/weekly-voc` | Cloud Scheduler, Monday 8 AM | Google OIDC token from one service account |
| `POST /cron/sync-hubspot` | Cloud Scheduler, nightly | Same |
| `GET /health` | Cloud Run | None. Returns `{"status": "ok"}`. |

HubSpot signs workflow webhooks with v2, which has no timestamp, so a captured request could be replayed. The worst case is a duplicate card.

## Settings

[`app/config.py`](../app/config.py) lists every setting and its default. Each one is an environment variable with the same name in capitals. In production the service refuses to start if a required one is empty.

| Group | Variables |
|---|---|
| Google Cloud | `GCP_PROJECT_ID`, `GCP_VERTEX_REGION`, `SPEECH_REGION`, `CRON_SERVICE_ACCOUNT`, `GMAIL_SERVICE_ACCOUNT`, `PUBLIC_BASE_URL` |
| Models | `CLAUDE_SONNET_MODEL`, `CLAUDE_HAIKU_MODEL` |
| Identity lookup | `PG_LOOKUP_DSN`, `IDENTITY_HMAC_KEY`, `IDENTITY_HMAC_KEY_PREVIOUS` (only while rotating) |
| HubSpot | `HUBSPOT_ACCESS_TOKEN`, `HUBSPOT_WEBHOOK_SECRET` |
| Freshdesk | `FRESHDESK_DOMAIN`, `FRESHDESK_API_KEY`, `FRESHDESK_WEBHOOK_TOKEN` |
| Calls | `CALLS_WEBHOOK_SECRET` |
| Slack | `SLACK_BOT_TOKEN`, `SLACK_SIGNING_SECRET`, `SLACK_ALERTS_CHANNEL`, `SLACK_WEEKLY_CHANNEL`, `SLACK_CX_ONCALL_GROUP` |
| Local | `DRY_RUN=true` swaps every outside service for the stand-ins in `app/offline.py` |

Without `SLACK_CX_ONCALL_GROUP`, a crisis page goes to the whole channel.

## Deploy

[`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml) is a manual workflow. It runs the same checks as CI, then deploys. It has not been run from this public repo, which has no Google Cloud project behind it.

Before the first run:

1. Apply the files in [`sql/`](../sql/README.md).
2. Create one secret per secret variable in Secret Manager.
3. Set up Workload Identity Federation for GitHub, and the repository variables named at the top of the workflow.
4. Give the runtime service account access to Vertex AI, DLP, BigQuery, Speech-to-Text, Cloud SQL and those secrets. Allow it to sign as the Gmail service account, which needs domain-wide delegation for `gmail.compose` only.
5. Create the two Cloud Scheduler jobs with an OIDC token from `CRON_SERVICE_ACCOUNT`, and set `--oidc-token-audience` to `PUBLIC_BASE_URL`. The default audience is the full job URL, which the service rejects.
6. Confirm that the Google Cloud BAA covers each of those services.

The workflow deploys with `--no-cpu-throttling`. Slack must get an answer in 3 seconds, so commands finish after the response, and Cloud Run would otherwise take the CPU away.

## Known limits

- A sender that times out and retries can cause a duplicate card. Nothing removes duplicates by event ID.
- If a background Slack action dies with its instance, nobody is told. The person sees "Working on it" and no answer.
- Cloud DLP can read a company name such as Alma as a person's name and block the card. That errs on the safe side, and the alert says which type was found.
- The HubSpot sync updates one record at a time. That is fine for hundreds of accounts and slow for tens of thousands.

## Build order

Planned as 10 working days for one person. The safety pieces come first so that nothing later can skip them.

| Days | Work |
|---|---|
| 1 to 2 | Postgres views and roles, BigQuery tables, DLP gates, identity lookup, PHI tests |
| 3 to 4 | Context and playbooks filled in and reviewed, prompt loader, Gate 2, first deploy |
| 5 to 6 | Ticket triage with the outreach pause, then the closed-won handoff |
| 7 to 8 | Pre-call briefs, then call notes and drafts |
| 9 to 10 | Weekly pulse, and a live session with the whole team |

## Cost

A planning estimate for a team of this size. It is not a bill, and prices change.

| Item | Monthly volume | Estimate |
|---|---|---|
| Cloud Run | 15,000 to 25,000 requests | $0 to $15 |
| BigQuery | Under 150 GB queried | $5 to $20 |
| Cloud DLP | 6,000 to 10,000 texts | $10 to $35 |
| Speech-to-Text | 2,500 to 4,500 minutes | $40 to $75 |
| Claude on Vertex AI | 250 briefs, 800 triages, 200 call notes | $25 to $80 |
| Total | | $80 to $225 |

## Keeping the content right

- [`context_refresh_workshop.md`](context_refresh_workshop.md): a 60-minute session that updates every context and playbook file
- [`pre_merge_quality_checklist.md`](pre_merge_quality_checklist.md): what CI checks before a merge, and what a reviewer checks
