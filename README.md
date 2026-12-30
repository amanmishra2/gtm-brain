# GTM Brain v2

A GTM knowledge-operations repository and single-service intelligence blueprint for a 10–15 person B2B2C healthcare team (Marketing, Sales, and CX)—designed on GCP, HubSpot, Freshdesk, Slack, and Gmail with **$0 in incremental SaaS** and strict HIPAA boundaries.

> **Production vs. Reference Blueprint:** In production, I proposed and built the governed GTM context repository that unified Marketing, Sales, and CX messaging and cut asset creation time by **30%**. This repo pairs that Context-as-Code pattern with a sanitized v2 GCP reference architecture (Cloud Run, BigQuery, Cloud DLP, Vertex AI) and runnable offline gate demo; all partner names, contracts, and outputs (*Harbor Care Clinics*, `harborcare.org`) are synthetic.

## Outcomes

- **30% faster asset creation (production):** Marketing, Sales, and CX draft from one PR-reviewed source of truth instead of reconciling scattered docs and Slack threads.
- **One cohesive brand & customer narrative:** Marketing messaging, Sales battlecards, and CX triage replies pull from the same version-controlled [`context/`](context/) files with named owners.
- **Zero-UI workflow automation (v2 blueprint):** Automated pre-call briefs, post-call HubSpot notes, staged Gmail follow-ups, and 1-click Closed-Won handoffs run inside existing tools without another dashboard to maintain.
- **$0 incremental SaaS:** Built on existing BAA-covered GCP infrastructure (Cloud Run, BigQuery, Cloud DLP, Vertex AI) rather than adding separate ELT or reverse-ETL vendors.

## Before vs. After

| Operational Bottleneck | Before | After (GTM Brain v2) |
| :--- | :--- | :--- |
| **Brand & claims alignment** | Separate Marketing, Sales, and CX Google Docs | One PR-reviewed [`context/`](context/) repo with named file owners |
| **Pre-call & post-call prep** | Manual CRM/ticket hunting + note-taking | Auto Slack + HubSpot brief; call notes & Gmail drafts staged automatically |
| **Sales outreach during incidents** | Blind outbound sequences landing during P1 support issues | Automatic `gtm_pause_outreach = TRUE` circuit breaker in HubSpot |
| **HIPAA & PHI risk** | Manual guesswork on what clinical text was safe for GTM | Fail-closed Cloud DLP (18 Safe Harbor IDs) + `>= 5` k-anonymity SQL views |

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

## The 5 Core Workflows

| Workflow | Trigger | Team Output | Human Gate |
| :--- | :--- | :--- | :--- |
| **1. Pre-Call Brief** | 15 min pre-meeting or `/brief` | Account signals, patient telemetry, support themes, discovery prompts (Slack + HubSpot) | Auto-posted (Tier 1) + `[👍/👎]` audit |
| **2. Post-Call Memory & Draft** | Google Voice / Twilio call ends | Scrubbed HubSpot call note + follow-up staged in rep's Gmail Drafts | Draft-only (Tier 2); human sends |
| **3. Closed-Won Handoff** | HubSpot deal → Closed-Won | 1-page launch dossier card in Slack → Freshdesk Company Notes | 1-click `[Approve & Push]` (Tier 2) |
| **4. Triage & Circuit Breaker** | Freshdesk ticket created | Yellow Private Note + auto-pause HubSpot outreach on P1 or ≥3 tickets/24h | Private-note-only (Tier 2); 1-click override |
| **5. Weekly VoC Pulse** | Monday 8:00 AM UTC | Top B2C friction, B2B objections, at-risk/advocacy accounts, copy-ready PR diffs | `#gtm-weekly`; PR gate for `/context/` edits |

## Try the Zero-Key Demo

Requires Python 3.10+. No cloud accounts, API keys, or external packages needed to run the demo (verified on every push by [`.github/workflows/ci.yml`](.github/workflows/ci.yml)):

```bash
python3 -m demo.run_demo                     # Runs Harbor Care brief, PHI scrub, circuit breaker, claims block & crisis bypass
python3 -m unittest discover -s tests -v     # Verifies all safety gates, SQL threshold parity, JSON contracts & repo links
```

## Deep Dive by Role

- **Marketing Ops & Sales Ops:** [HubSpot 4-Property & Clay Schema](docs/01-architecture.md#13-hubspot--clay-crm-operations-schema) · [Data & CRM ER Diagram](docs/01-architecture.md#data--crm-lineage-map) · [Role Workflows & Slack Controls](docs/05-team-ux-and-slack-controls.md) · [`context/` Playbooks](context/)
- **GTM Engineers:** [`sql/` Views & DDL](sql/) · [`prompts/` JSON Schemas](prompts/) · [`examples/` Payloads](examples/) · [`demo/` Gate & Breaker Code](demo/gates.py) · [Trade-Offs & Cost Model](docs/07-engineering-blueprint-plan-and-cost.md)
- **Security & Leadership:** [HIPAA Roll-Up & Scrub Rules](docs/02-b2b2c-patient-data-and-hipaa.md) · [3-Gate Pipeline & Approval Matrix](docs/06-approval-gates-and-safety.md) · [Full Output Templates](docs/04-system-outputs-and-templates.md)

## Repository Map

| Path | Contents |
| :--- | :--- |
| [`docs/01-architecture.md`](docs/01-architecture.md) | Architectural contract, HubSpot/Clay schema, ER lineage diagram, 14-tool boundaries |
| [`docs/02-b2b2c-patient-data-and-hipaa.md`](docs/02-b2b2c-patient-data-and-hipaa.md) | Roll-Up & Scrub rules, k-anonymity floor, SHA-256 B2B2C identity joining |
| [`docs/03-core-workflows-and-interactions.md`](docs/03-core-workflows-and-interactions.md) | 12 authenticated data flows, workflow map, and full sequence diagram |
| [`docs/04-system-outputs-and-templates.md`](docs/04-system-outputs-and-templates.md) | Full-fidelity Slack, HubSpot, Freshdesk, Gmail, and VoC Pulse examples |
| [`docs/05-team-ux-and-slack-controls.md`](docs/05-team-ux-and-slack-controls.md) | Sales, Marketing, and CX workflows, day-in-the-life timeline, Slack controls |
| [`docs/06-approval-gates-and-safety.md`](docs/06-approval-gates-and-safety.md) | 3-Gate validation pipeline, approval gate matrix, fail-closed DLP, audit log |
| [`docs/07-engineering-blueprint-plan-and-cost.md`](docs/07-engineering-blueprint-plan-and-cost.md) | FastAPI endpoints, architecture trade-offs & lessons learned, monthly GCP cost |
| [`context/`](context/) | 4 PR-governed Context-as-Code files (`company_and_icp`, `messaging_and_faq`, `rules_and_claims`, `competitors`) |
| [`prompts/`](prompts/) | 5 structured prompt files with strict JSON output contracts |
| [`sql/`](sql/) | Copy-ready PostgreSQL roll-up view (`vw_partner_metrics`) and BigQuery DDL/views |
| [`examples/`](examples/) | Concrete JSON payloads (Partner 360, Pre-Call Brief, Freshdesk webhook, Slack Block Kit) |
| [`demo/`](demo/) & [`tests/`](tests/) | Zero-key runnable demo and `unittest` / `pytest` suite verified by GitHub Actions CI |

## Related

- [GTM Content Engine](https://github.com/amanmishra2/gtm-content-engine): downstream research and governed newsletter pipeline that can consume exported GTM Brain context.
- [Lead scoring and routing](https://github.com/amanmishra2/lead-scoring-and-routing): CRM migration, statistical lead scoring, routing, and SLA escalation with patient-data boundaries.
- [Affiliate profile agent](https://github.com/amanmishra2/affiliate-profile-agent): weekly human-gated experiment loop for 120 therapist directory profiles.
