# Architecture

One Python service on Cloud Run, two BigQuery datasets, and the tools the team already had open. Nobody got a new app to log in to.

```mermaid
flowchart LR
    subgraph care["Care side (patient data)"]
        PG[(Cloud SQL Postgres)]
        FD[Freshdesk]
        TW[Twilio calls]
    end
    subgraph sales["Commercial side (no patient data)"]
        HS[HubSpot]
        GV[Google Voice calls]
    end
    subgraph svc["gtm-brain on Cloud Run"]
        C{Crisis check} --> D1[DLP scrub] --> M[Claude on Vertex AI] --> D2[DLP block, claims and grounding checks] --> R[Route by risk]
    end
    FD --> C
    TW --> C
    GV --> D1
    HS --> D1
    C -- "match" --> P[Page a person, no AI]
    PG -- "aggregate views" --> BQ[(BigQuery)]
    svc <--> BQ
    MD["context, playbooks and prompts in this repo"] --> M
    R --> S[Slack cards]
    R --> N[HubSpot pinned notes]
    R --> F[Freshdesk private notes]
    R --> G[Gmail drafts]
```

- [`workflows_and_interactions.md`](workflows_and_interactions.md): the five workflows step by step
- [`team_ux_and_slack_controls.md`](team_ux_and_slack_controls.md): what each team sees, and the Slack commands and buttons
- [`../governance/README.md`](../governance/README.md): the gates in detail

## Why it is this small

| Usual choice | What this uses | Reason |
|---|---|---|
| Fivetran or Airbyte | A BigQuery federated query to Cloud SQL, plus webhooks | One source database, and the aggregates must be live |
| Census or Hightouch | REST calls from the service | It writes four HubSpot properties and some notes |
| dbt and Composer | Eight `.sql` files | There is no job graph to schedule |
| A custom dashboard | Slack, HubSpot, Freshdesk and Gmail | People read a card where they already work |

## Two rules for patient data

1. Structured data crosses as aggregates. The BigQuery connection logs in to Postgres as `bq_gtm_readonly`, which can read three views and no tables. Any group of 1 to 4 patients comes back as NULL.
2. Text crosses after a scrub. Every ticket, transcript and CRM note goes through Google Cloud DLP before it reaches Claude or BigQuery. Attachments are never read. Claude's reply goes through DLP again before anyone sees it.

If DLP is down, the workflow stops. There is no fallback to unscrubbed text.

## What each tool does and never does

| Tool | Does | Never does |
|---|---|---|
| Cloud SQL Postgres | Holds care data, exposes three aggregate views and one lookup function | Gives BigQuery or the service a patient row |
| BigQuery | Holds scrubbed tickets, call summaries, the account mirror and the audit log | Holds transcripts or raw text |
| Claude on Vertex AI | Writes the prose parts of five cards | Sees raw identifiers, or sends anything |
| HubSpot | Therapist and partner records, pinned notes, four properties | Holds a patient |
| Freshdesk | Tickets, private notes, company notes | Gets a public reply from the service |
| Gmail | Holds drafts in the rep's mailbox | Gets a send call from the service |
| Slack | Cards, approvals, commands | Shows patient text. Crisis pages carry an ID only. |
| Clay | Finds therapists and partners, writes to HubSpot | Touches Freshdesk, Twilio or patient data |
| Google Voice and Twilio | Record calls for transcription | Connect to HubSpot directly |

Gmail has no draft-only permission. The `gmail.compose` scope could also send, so the limit is in the code: `GmailDraftClient` calls one endpoint, `/drafts`, and a test checks that no send method exists.
