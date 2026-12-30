# Tab 7: Engineering Blueprint, Repo Layout, 2-Week Build Plan & Cost

## 7.1 Exact GitHub Repository Structure (`amanmishra2/gtm-brain`)

```text
gtm-brain/
├── .github/
│   └── workflows/
│       └── deploy.yml            # CI/CD: Scans PHI/secrets, runs pytest, deploys to Cloud Run
├── context/                      # Context-as-Code: Editable by team via GitHub PRs
│   ├── company_and_icp.md        # Corporate identity, ICP profiles, patient journey
│   ├── messaging_and_faq.md      # Approved value propositions, security/HIPAA answers
│   ├── rules_and_claims.md       # Prohibited claims, clinical safety rules, emergency triggers
│   └── competitors.md            # Competitive battlecards, trap questions, differentiation
├── prompts/                      # Task-specific system prompt templates
│   ├── 01_pre_call_brief.md      # Pre-call analysis prompt
│   ├── 02_post_call_followup.md  # Post-call extraction and email drafting prompt
│   ├── 03_closed_won_handoff.md  # Closed-Won handoff dossier synthesis prompt
│   ├── 04_ticket_triage.md       # Freshdesk support triage and draft generation prompt
│   └── 05_weekly_voc_pulse.md    # Monday morning VoC digest synthesis prompt
├── sql/                          # Version-controlled database migrations & views
│   ├── postgres_vw_partner_metrics.sql  # Cloud SQL partner roll-up view DDL
│   ├── bq_raw_clean_ddl.sql             # BigQuery raw_clean schema definitions
│   └── bq_vw_partner_360.sql            # Master analytical consolidated view DDL
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI service routes (webhooks, cron, Slack endpoints)
│   ├── dlp.py                    # Fail-closed Google Cloud DLP de-identification engine
│   ├── lookup.py                 # Care-perimeter patient-hash-to-partner lookup module
│   ├── brain.py                  # Vertex AI Claude client & Gate 2 verification engine
│   ├── clients.py                # Outbound REST clients (HubSpot, Freshdesk, Gmail, Slack)
│   └── tests/
│       ├── __init__.py
│       └── test_gates.py         # Pytest suite: PHI filtering, claims checking, schema validation
├── Dockerfile                    # Container specification: Python 3.12-slim
├── requirements.txt              # Application dependencies
└── README.md                     # System architecture guide and local development setup
```

### FastAPI Service Endpoints (`app/main.py`)

| HTTP Method & Route | Ingress Traffic Source | Operational Action & Triggered Workflow | Security & Gate Validation |
| :--- | :--- | :--- | :--- |
| `POST /webhooks/hubspot` | HubSpot Automation Webhook | Ingests deal updates and meeting events. Triggers Workflow 1 (Brief) or Workflow 3 (Handoff). | Validates HubSpot webhook signature; passes notes through Cloud DLP. |
| `POST /webhooks/freshdesk` | Freshdesk Dispatcher Webhook | Processes ticket events. Executes identity lookup, runs Workflow 4 triage, evaluates circuit breaker. | Verifies webhook authentication token; strips PII via `dlp.py`. |
| `POST /webhooks/calls` | Twilio / Google Voice Webhook | Ingests call events. Transcribes audio via Speech-to-Text, runs Workflow 2 summary & draft. | Validates Twilio request signature; de-identifies transcript via Cloud DLP. |
| `POST /slack/events` | Slack Bolt API Gateway | Manages interactive button interactions, feedback modals, and slash commands (`/brief`, etc.). | Verifies Slack request signing secret; enforces outbound DLP on responses. |
| `POST /cron/weekly-voc` | GCP Cloud Scheduler (Mon 8 AM) | Ingests trailing 7-day BigQuery analytical data and generates Workflow 5 VoC Digest. | Authenticates via Google Cloud IAM OIDC service account token. |
| `POST /cron/sync-hubspot` | GCP Cloud Scheduler (Nightly) | Synchronizes `vw_partner_360` metrics to HubSpot's 4 custom operational fields. | Authenticates via Google Cloud IAM OIDC service account token. |
| `GET /health` | Cloud Run Health Probe | Returns system operational status, database connectivity, and DLP health. | Public status probe; returns zero infrastructure metadata. |

---

## 7.2 10-Day Lean Build Sprint Plan (1 Technical Builder)

A structured 10-day implementation plan for a single technical founder or engineer:

```text
+======================================================================================+
|                   10-DAY LEAN GTM BRAIN IMPLEMENTATION SCHEDULE                      |
+======================================================================================+

  WEEK 1: DATA PERIMETER, FIREWALL & CORE ENGINE
  * Day 1: Cloud SQL analytics view + BigQuery raw_clean DDL + Federated Connection.
  * Day 2: Cloud DLP client (dlp.py) + Patient hash lookup (lookup.py) + Pytest gates.
  * Day 3: GitHub repository setup + /context/*.md initialization + Vertex AI client.
  * Day 4: Cloud Run service deployment (main.py) + CI/CD deploy pipeline.
  * Day 5: Workflow 4 (Freshdesk Triage) + Circuit Breaker sync to HubSpot properties.

  WEEK 2: WORKFLOWS, AUTOMATION & PRODUCTION HARDENING
  * Day 6: Workflow 3 (Closed-Won Handoff) + Slack interactive approval card.
  * Day 7: Workflow 1 (Pre-Call Partner Briefs) + HubSpot Pinned Notes integration.
  * Day 8: Workflow 2 (Post-Call Summaries) + Google Workspace Gmail Drafts API integration.
  * Day 9: Workflow 5 (Weekly VoC Pulse) + Cloud Scheduler cron automation.
  * Day 10: 10-case synthetic validation testing + 10–15 person team operational onboarding.
```

### Daily Sprint Milestones

#### Days 1–2: Database Perimeters & The PHI De-Identification Engine

- Deploy `analytics.vw_partner_metrics` inside GCP Cloud SQL PostgreSQL; provision the `bq_gtm_readonly` database user.
- Initialize BigQuery datasets `raw_clean` and `brain_views`; configure the Cloud SQL Federated Connection over GCP's internal network.
- Construct `app/dlp.py` wrapping the Google Cloud DLP API with fail-closed exception handling.
- Construct `app/lookup.py` to map patient emails/phone numbers to `partner_domain` via SHA-256 hashes without logging PII.
- Write unit tests (`test_gates.py`) validating that synthetic patient names, MRNs, phone numbers, and Social Security numbers are completely masked.

#### Days 3–4: Core Service Infrastructure & Context-as-Code Setup

- Initialize the GitHub repository (`amanmishra2/gtm-brain`) with the complete directory tree.
- Populate the four `/context/*.md` markdown files with baseline company, messaging, and guardrail documentation.
- Build `app/brain.py` using the Vertex AI SDK to orchestrate Claude inference runs with Zero Data Retention (ZDR).
- Build the base container image (`Dockerfile`) and configure the GitHub Actions workflow to run pytest checks and deploy to Cloud Run on merge.

#### Days 5–6: High-Value Operational Workflows (Workflow 4 & Workflow 3)

- Connect Freshdesk ticket webhooks to `POST /webhooks/freshdesk`.
- Implement Workflow 4: strip incoming ticket PII, look up partner domain, post internal yellow Private Notes, and trigger HubSpot outreach pauses if ticket velocity exceeds thresholds.
- Connect HubSpot deal stage webhooks to `POST /webhooks/hubspot`.
- Implement Workflow 3: assemble Closed-Won dossiers, post approval cards to `#gtm-alerts`, and wire the `[Approve & Push]` button to update Freshdesk Company Notes.

#### Days 7–8: Commercial Sales Acceleration (Workflow 1 & Workflow 2)

- Wire HubSpot calendar meeting webhooks and the `/brief` slash command to Workflow 1.
- Format and deploy the Pre-Call Brief Slack Block Kit card and HubSpot Pinned Note writer.
- Wire Google Voice and Twilio call completion webhooks to `POST /webhooks/calls`.
- Transcribe call audio via Google Cloud Speech-to-Text, process transcripts through `dlp.py`, and implement Workflow 2 (logging call summaries to HubSpot and staging follow-up emails in Gmail Drafts).

#### Days 9–10: Strategic Feedback Loops, System Hardening & Launch

- Implement Workflow 5: configure Google Cloud Scheduler to trigger `POST /cron/weekly-voc` every Monday at 8:00 AM UTC.
- Construct the VoC synthesis prompt in `prompts/05_weekly_voc_pulse.md` to output Markdown diff suggestions.
- Execute 10 synthetic validation tests through the entire pipeline (evaluating PHI detection, claims filtering, circuit-breaker triggers, and emergency routing).
- Conduct a 30-minute operational walkthrough with the 10–15 person commercial team, verifying Slack interactions and Gmail draft workflows.

---

## 7.3 Realistic Monthly Operating Cost & Maintenance Budget

Because Lean v2 relies entirely on the team's existing software stack and serverless Google Cloud services, incremental software expenditures are eliminated:

### Monthly Infrastructure & Operational Run-Rate

| Infrastructure / Service Component | Monthly Cost Basis | Anticipated 10–15 Person Team Workload | Projected Monthly Cost |
| :--- | :--- | :--- | :--- |
| **Incremental SaaS Subscriptions** | Fivetran, Census, dbt Cloud, etc. | All replaced with native platform integrations. | **$0.00** |
| **Google Cloud Run** (`gtm-brain`) | $0.00002400 / vCPU-second | Container scales to zero; executes ~5,000 requests/month. | $0.00 – $8.00 (Within free tier) |
| **Google BigQuery** | Storage: $0.02/GB; Queries: $6.25/TB | Two operational datasets; analytical queries process < 50 GB/month. | $2.00 – $10.00 |
| **Google Cloud DLP** | $1.00 per GB of inspected data | Inspects ~2,000 text payloads/month (< 50 MB total volume). | $5.00 – $15.00 |
| **Google Cloud Speech-to-Text** | Chirp 2 model: $0.016 / minute | Transcribes ~1,200 commercial and support call minutes/month. | $15.00 – $30.00 |
| **Claude on GCP Vertex AI** | Sonnet 3.5: $3/M in, $15/M out; Haiku | ~60 comprehensive briefs, ~200 triage runs, ~40 call notes. | $15.00 – $45.00 |
| **Total Incremental Operating Cost** | | Fully managed, HIPAA-compliant intelligence system. | **~$37.00 – $108.00 / month** |

### Ongoing Team Maintenance Commitment

- **Weekly Engineering Overhead:** ~1 hour per week. Reviewing `asset_audit_log` issue flags (`[👎 Flag Issue]`) in BigQuery and monitoring Cloud Run logs.
- **Weekly Operational Overhead:** ~30 minutes per week. Reviewing suggested Markdown diffs from the Monday VoC Digest and approving PRs to update files in `/context/*.md`.
- **Zero Infrastructure Management:** No database clusters to patch, no sync connector breaks to debug, no reverse-ETL sync failures to manage, and no proprietary user interface code to maintain.

---

[Previous: Tab 6 — All Approval Gates, Safety Controls & Failure Handling](06-approval-gates-and-safety.md) | [Back to README](../README.md)
