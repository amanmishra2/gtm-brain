# GTM Brain v2

A single-service GTM intelligence system for a 10–15 person B2B2C healthcare team (Marketing, Sales, and CX)—built on GCP, HubSpot, Freshdesk, Slack, and Gmail with **$0 in incremental SaaS** and strict HIPAA boundaries.

> **Note:** All partner names, contacts, and sample outputs in this repository (e.g., *Harbor Care Clinics*) are sanitized examples illustrating the production architecture.

## Outcomes

- **30% faster asset creation:** Marketing, Sales, and CX draft from one version-controlled source of truth instead of reconciling scattered docs and Slack threads.
- **3–5 hours saved per rep per week:** Automated pre-call briefs, post-call HubSpot notes, staged Gmail follow-ups, and 1-click Closed-Won handoffs eliminate manual CRM and prep busywork.
- **One unified brand & customer narrative:** Marketing messaging, Sales battlecards, and CX triage replies all pull from the same PR-reviewed `/context/*.md` files.
- **$0 incremental SaaS:** Runs on existing BAA-covered infrastructure (Cloud Run, BigQuery, Cloud DLP, Vertex AI) with zero custom UIs to maintain.

## System Architecture

```mermaid
flowchart TB
    subgraph B2B_Commercial["B2B Commercial Tools"]
        Clay["Clay Enrichment"] -->|Firmographics| HS["HubSpot CRM"]
        Gmail["Gmail"] <-->|Native 2-Way Sync| HS
        GVoice["Google Voice"] -->|Call Webhook| CR
    end

    subgraph B2C_Care["B2C Care Perimeter (PHI Allowed)"]
        App["Internal App"] <--> PG[("Cloud SQL PostgreSQL")]
        FD["Freshdesk"]
        Twilio["Twilio SMS & Voice"]
        Vault["Google Vault (6-Yr Archive)"]
    end

    subgraph GCP_Core["Google Cloud Platform (Active BAA)"]
        CR["Cloud Run: gtm-brain\nFastAPI Stateless Service"]
        DLP["Cloud DLP API\n18 HIPAA IDs (Fail-Closed)"]
        Vertex["Claude 3.5 on Vertex AI\nZero Data Retention"]

        CR <-->|Inbound Scrub / Outbound Block| DLP
        CR <-->|Grounded Prompts| Vertex

        subgraph BigQuery["BigQuery (2 Datasets)"]
            BQ_Raw[("raw_clean\nScrubbed Logs & Audit")]
            BQ_Views[("brain_views\nvw_partner_360")]
        end

        PG -.->|Federated Aggregate Query| BQ_Views
        CR -->|Append Clean Logs| BQ_Raw
        CR <-->|Query Partner 360| BQ_Views
    end

    subgraph Team["10–15 Person Team Surfaces (Zero Custom UI)"]
        Slack["Slack (#gtm-alerts, #gtm-weekly)"]
        HSOut["HubSpot (Pinned Notes + 4 Fields)"]
        FDOut["Freshdesk (Yellow Private Notes)"]
        GmailOut["Gmail (Staged Drafts Only)"]
        GitHub["GitHub (Context-as-Code)"]
    end

    HS -->|Deal / Meeting Webhooks| CR
    FD -->|Ticket Webhooks| CR
    Twilio -->|Call / SMS Webhooks| CR
    GitHub -->|CI/CD on Merge| CR

    CR --> Slack
    CR --> HSOut
    CR --> FDOut
    CR --> GmailOut
    Slack -->|Interactive Approvals & /commands| CR
```

## Core Workflows

| Workflow | Trigger | What the Team Gets | Human Gate |
| :--- | :--- | :--- | :--- |
| **1. Pre-Call Partner Brief** | 15 min before meeting or `/brief` | Account signals, patient telemetry, support themes, discovery prompts in Slack + HubSpot Pinned Note | Auto-posted (Tier 1) with `[👍/👎]` audit |
| **2. Post-Call Memory & Draft** | Google Voice / Twilio call ends | Scrubbed HubSpot call note + follow-up email staged in rep's Gmail Drafts | Draft-only (Tier 2); human edits & sends |
| **3. Closed-Won Handoff** | HubSpot deal → Closed-Won | 1-page launch dossier card in Slack; pushes to Freshdesk Company Notes on approval | 1-click `[Approve & Push]` in Slack (Tier 2) |
| **4. Triage & Outreach Circuit Breaker** | Freshdesk ticket created | Yellow Private Note with partner context + draft reply; auto-pauses HubSpot outreach on P1 or ≥3 tickets/24h | Private-note-only (Tier 2); 1-click override |
| **5. Weekly VoC Pulse** | Monday 8:00 AM UTC | Top B2C friction, B2B objections, at-risk/advocacy accounts, and copy-ready `/context/*.md` PR diffs | Auto-posted to `#gtm-weekly`; PR gate for edits |

## Documentation & Reference Files

| Section | File | What's Inside |
| :--- | :--- | :--- |
| **01 Architecture** | [docs/01-architecture.md](docs/01-architecture.md) | Architectural contract, 14-tool boundary matrix, and HubSpot + Clay CRM operations schema. |
| **02 Data & HIPAA** | [docs/02-b2b2c-patient-data-and-hipaa.md](docs/02-b2b2c-patient-data-and-hipaa.md) | Roll-Up & Scrub rules, k-anonymity enforcement, and SHA-256 B2B2C identity joining. |
| **03 Workflows** | [docs/03-core-workflows-and-interactions.md](docs/03-core-workflows-and-interactions.md) | 12 authenticated data flows, workflow overview map, and end-to-end sequence diagram. |
| **04 Outputs** | [docs/04-system-outputs-and-templates.md](docs/04-system-outputs-and-templates.md) | Full-fidelity examples for all 5 outputs plus `/context/*.md` starter templates. |
| **05 Team UX** | [docs/05-team-ux-and-slack-controls.md](docs/05-team-ux-and-slack-controls.md) | Role workflows (Sales, Marketing, CX), day-in-the-life timeline, and Slack controls. |
| **06 Safety & Gates** | [docs/06-approval-gates-and-safety.md](docs/06-approval-gates-and-safety.md) | 3-Gate validation pipeline, approval matrix, fail-closed DLP, emergency bypass, and audit log. |
| **07 Blueprint & Cost** | [docs/07-engineering-blueprint-plan-and-cost.md](docs/07-engineering-blueprint-plan-and-cost.md) | Service layout, FastAPI routes, trade-offs & lessons learned, and 10–15 person GCP cost model. |
| **SQL Schemas** | [sql/](sql/) | Copy-ready PostgreSQL roll-up view (`vw_partner_metrics`) and BigQuery DDL/views (`raw_clean`, `vw_partner_360`). |
