# 01: Single-Brain Architecture

## 1.1 Architectural Contract

- **One Deployable Compute Service:** A stateless Python FastAPI microservice (`gtm-brain`) on Google Cloud Run—scales to zero, deploys on GitHub merge to `main`, and handles all webhooks, Slack events, and cron jobs.
- **Two BigQuery Datasets:** `raw_clean` (Cloud DLP-scrubbed tickets, calls, HubSpot mirror, and audit log) and `brain_views` (analytical SQL views federating directly to Cloud SQL PostgreSQL).
- **Zero Custom UIs:** The 10–15 person team works exclusively inside Slack, HubSpot, Freshdesk, and Gmail.
- **Zero Unattended External Communications:** Every external message is either staged as a Gmail Draft, posted as an internal Freshdesk Private Note, or gated behind a 1-click Slack approval card.
- **B2B2C Roll-Up + Scrub Rule:** Raw patient records stay inside the HIPAA Care Perimeter; GTM Brain only consumes k-anonymized partner aggregates and Cloud DLP-scrubbed text.

---

## 1.2 End-to-End Architecture Diagram

```mermaid
flowchart TB
    subgraph B2B_Commercial["B2B Commercial Tools"]
        Clay["Clay B2B Enrichment"] -->|Firmographics| HS["HubSpot CRM"]
        Gmail["Google Workspace Gmail"] <-->|Native 2-Way Sync| HS
        GVoice["Google Voice Inbound/Outbound"] -->|Call Event Webhook| CR
    end

    subgraph B2C_Care["B2C Care Perimeter (PHI Allowed)"]
        App["Internal Company App"] <-->|Transactional Operations| PG[("GCP Cloud SQL PostgreSQL")]
        FD["Freshdesk Support Desk"]
        Twilio["Twilio SMS & Voice"]
        Vault["Google Vault Archive (Silent 6-Yr Archive)"]
    end

    subgraph GCP_Core["Single Orchestration Layer — Google Cloud Platform"]
        CR["Cloud Run Service: gtm-brain\nPython FastAPI Stateless\nWebhook/Cron Router + Context Loader + Gate Enforcer"]
        DLP["Google Cloud DLP API\n18 HIPAA Identifiers + Custom Regex"]
        Vertex["Claude 3.5 on GCP Vertex AI\nBAA Active + Zero Data Retention"]

        CR <-->|De-Identify Inbound / Scan Outbound| DLP
        CR <-->|Inference Context + Prompts| Vertex

        subgraph BigQuery_Storage["Google BigQuery (2 Datasets)"]
            BQ_Raw[("Dataset: raw_clean\nScrubbed Tickets, Calls, Audit Logs")]
            BQ_Views[("Dataset: brain_views\nvw_partner_360 Consolidated View")]
        end

        PG -.->|Native Federated External Query| BQ_Views
        CR -->|Write Clean Logs| BQ_Raw
        CR <-->|Query Master Context| BQ_Views
    end

    subgraph Team_Touchpoints["10–15 Person Team Interaction Surfaces (Zero Custom UI)"]
        Slack["Slack: #gtm-alerts & #gtm-weekly"]
        HSPinned["HubSpot: Pinned Notes + 4 Status Fields"]
        FDPrivate["Freshdesk: Auto-Posted Private Notes"]
        GmailDrafts["Gmail: Staged Follow-Up Drafts"]
        GitHub["GitHub: Context-as-Code Repo (amanmishra2/gtm-brain)"]
    end

    HS -->|Webhook: Deal/Meeting| CR
    FD -->|Webhook: Ticket Event| CR
    Twilio -->|Webhook: Call/SMS Event| CR
    GitHub -->|Git Push CI/CD| CR

    CR -->|Approval Cards & Briefs| Slack
    CR -->|Update 4 Properties + Notes| HSPinned
    CR -->|Post Triage Guidance| FDPrivate
    CR -->|Stage Drafts| GmailDrafts
    Slack -->|Interactive Button Payloads| CR
```

---

## 1.3 HubSpot & Clay CRM Operations Schema

### Four Custom HubSpot Company Properties

Synced by Cloud Run (real-time on circuit-breaker events and nightly via `POST /cron/sync-hubspot`) and keyed on `partner_domain`:

| HubSpot Property | Field Type | Written By | Downstream CRM / MOps Consumption |
| :--- | :--- | :--- | :--- |
| `gtm_pause_outreach` | Checkbox (Boolean) | Workflow 4 (Circuit Breaker), `/pause`, `/resume` | Global suppression filter (`gtm_pause_outreach != TRUE`) on all HubSpot Marketing Active Lists, nurture workflows, and Sales sequences. |
| `gtm_pause_reason` | Single-line Text | Workflow 4, `/pause` | Displayed on Company record banner and Slack alert cards so reps see *why* outreach is halted before calling. |
| `gtm_health_status` | Dropdown (`Healthy`, `Watch`, `At-Risk`) | Nightly sync from `vw_partner_360` | Drives renewal risk views, CX escalation queues, and Marketing advocacy/case-study eligibility lists. |
| `gtm_last_brief_at` | Date/Time | Workflow 1 (Pre-Call Brief) | Tracks rep prep coverage and prevents duplicate brief generation within a 4-hour window. |

### Clay Enrichment & Routing Rules

- **Primary Key & Deduplication:** All B2B accounts normalize on root corporate domain (`partner_domain`) before syncing to HubSpot.
- **Enrichment Waterfall (Public B2B Only — Zero PHI):**
  1. **Firmographics:** Clinic location count, specialty mix, regional footprint, and recent M&A/expansion signals.
  2. **Technographics:** Primary EHR stack (`Epic`, `Oracle Cerner`, `athenahealth`, `eClinicalWorks`, `NextGen`) and patient portal vendor.
  3. **Buying Committee:** Verified titles and emails for CMO, VP Clinical Operations, VP Patient Access, and CIO/IT Security leads.
- **ICP Tiering & Routing:**
  - `Tier 1` (10+ locations or Epic/Cerner health system) → Enterprise AE queue + required technical pre-call brief.
  - `Tier 2` (4–9 multi-site specialty locations) → Mid-market AE queue.
  - `< 4 locations` → Automated Marketing nurture (subject to `gtm_pause_outreach != TRUE`).

### Data & CRM Lineage Map

Every commercial, telemetry, and support record joins deterministically on `partner_domain` inside `brain_views.vw_partner_360`:

```mermaid
erDiagram
    CLAY_ENRICHMENT ||--|| HUBSPOT_ACCOUNTS : "enriches via partner_domain"
    HUBSPOT_ACCOUNTS ||--o{ FRESHDESK_TICKETS_CLEAN : "partner_domain"
    HUBSPOT_ACCOUNTS ||--o{ CALLS_CLEAN : "partner_domain"
    HUBSPOT_ACCOUNTS ||--o| PG_VW_PARTNER_METRICS : "federated join on partner_domain"
    HUBSPOT_ACCOUNTS ||--o{ ASSET_AUDIT_LOG : "partner_domain"

    CLAY_ENRICHMENT {
        string partner_domain PK
        int location_count
        string ehr_stack
        string icp_tier
    }

    HUBSPOT_ACCOUNTS {
        string partner_domain PK
        string hubspot_company_id UK
        string lifecycle_stage
        numeric arr
        boolean gtm_pause_outreach
        string gtm_health_status
    }

    PG_VW_PARTNER_METRICS {
        string partner_domain PK
        int active_patients_30d "k >= 5 floor"
        float patient_activation_pct
        int app_errors_7d
    }

    FRESHDESK_TICKETS_CLEAN {
        string ticket_id PK
        string partner_domain FK
        string ticket_type "B2C_PATIENT | B2B_PARTNER"
        string priority
        int csat_score
    }

    CALLS_CLEAN {
        string call_id PK
        string partner_domain FK
        string source "GOOGLE_VOICE | TWILIO"
        string call_type "SALES | CX"
    }

    ASSET_AUDIT_LOG {
        string asset_id PK
        string partner_domain FK
        string workflow_name
        boolean outbound_dlp_pass
        string human_gate_status
    }
```

---

## 1.4 Role of All 14 Existing Tools

| Tool Name | Architectural Zone | Exact Responsibility | Strict Boundary (What It Does NOT Do) |
| :--- | :--- | :--- | :--- |
| Google Cloud Platform (GCP) | Core Backbone (BAA Active) | VPC hosting Cloud Run, Cloud SQL, BigQuery, Cloud DLP, Cloud Scheduler, and Secret Manager. | No Kubernetes, Cloud Composer, or Pub/Sub meshes. |
| PostgreSQL on Cloud SQL | Care Perimeter (PHI Allowed) | Production clinical database; exposes aggregate view `vw_partner_metrics`. | Bars BigQuery from reading raw patient rows, names, or MRNs. |
| Internal Company App | Care Perimeter (PHI Allowed) | Patient onboarding, care plan administration, and internal clinical workflows. | No direct DB links to CRM; does not render GTM analytics. |
| Google BigQuery | Unified Memory (No Raw PHI) | Stores `raw_clean` and `brain_views`; federates to Cloud SQL; logs all generations. | Never ingests unredacted patient text, call audio, or raw tickets. |
| Claude on Vertex AI | Synthesis & Drafting (BAA Active) | Generates briefs, call notes, handoff dossiers, triage drafts, and VoC digests. | Never called via consumer APIs; cannot send external messages. |
| HubSpot | B2B System of Record | Tracks B2B accounts, deals, notes, suppression lists, and 4 custom properties. | Never stores B2C patient profiles or clinical records. |
| Clay | B2B Enrichment (Zero PHI) | Enriches corporate domains with clinic count, EHR stack, and buyer titles. | Physically isolated from Freshdesk, Twilio, and patient data. |
| Freshdesk | B2C & B2B Support (BAA Active) | Central ticketing for partner ops and patient onboarding support. | Never sends automated public LLM replies; Private Notes only. |
| Twilio | Patient & Partner Comms (BAA Active) | SMS notifications and voice telephony for patients and partners. | Recordings and raw logs never exposed to Slack. |
| Google Voice | Commercial Telephony (BAA Active) | Inbound/outbound calling for Sales and partner ops. | Transcripts must pass Cloud DLP before HubSpot logging. |
| Google Workspace Gmail | 1:1 Commercial Email (BAA Active) | Native 2-way HubSpot sync; destination for staged follow-up drafts. | `messages.send` disabled in service; Drafts API only. |
| Google Vault | Compliance Archive (BAA Active) | Immutable 6-year HIPAA archive for email, chat, and voice. | Passive background archive; excluded from operational routing. |
| Slack | Team UI (BAA Active, PHI-Free) | `#gtm-alerts`, `#gtm-weekly`, Block Kit approval cards, and slash commands. | Outbound Cloud DLP gate strips all PHI before delivery. |
| GitHub (`amanmishra2/gtm-brain`) | Context-as-Code & Repo | Hosts service code, SQL, prompts, and PR-reviewed `/context/*.md` playbooks. | Zero customer or patient data; PR approval required to deploy. |

---

[Back to README](../README.md) | [Next: 02 — B2B2C Patient Data & HIPAA Architecture](02-b2b2c-patient-data-and-hipaa.md)
