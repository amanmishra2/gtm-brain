# Tab 1: Single-Brain Architecture

## 1.1 Architectural Contract

GTM Brain v2 is a single-service B2B2C healthcare intelligence architecture built for a 10–15 person commercial and care team operating under existing Business Associate Agreements (BAAs) with zero incremental SaaS vendors:

1. **One Deployable Compute Service:** A single, lightweight Python FastAPI service (`gtm-brain`) hosted on Google Cloud Run. It scales to zero, compiles dependencies via Docker, deploys automatically on GitHub pull request merges, and exposes stateless webhook endpoints.
2. **Two Google BigQuery Datasets:** The data tier is constrained to exactly two datasets: `raw_clean` (containing Cloud DLP-sanitized inbound tickets, calls, and audit trails) and `brain_views` (containing analytical SQL views federating directly to operational PostgreSQL).
3. **Zero Proprietary/Custom User Interfaces:** The 10–15 person team never navigates to an administrative portal, dashboard, or proprietary UI. Intelligence is delivered directly into existing tools: Slack Block Kit cards, HubSpot Pinned Notes and Native Properties, Freshdesk Internal Private Notes, and Gmail Staged Drafts.
4. **Zero Unattended External Communications:** No automated engine, LLM agent, or webhook trigger is authorized to send an un-reviewed message to a prospective partner, client clinic, or end-patient. External communications are either rendered as drafts awaiting human review or gated behind interactive 1-click Slack authorization mechanisms.
5. **The B2B2C Roll-Up + Scrub Rule:** Raw B2C patient identifiers, longitudinal treatment histories, and clinical records remain strictly isolated within the HIPAA Care Perimeter (Cloud SQL PostgreSQL, Internal App, Twilio voice/SMS storage, Freshdesk, and Google Vault). The GTM Brain operates exclusively on de-identified, aggregate partner metrics and text scrubbed via Google Cloud Data Loss Prevention (Cloud DLP).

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

## 1.3 Role of All 14 Existing Tools (Zero New Vendors)

Every tool operates strictly within its designated architectural boundary. No supplemental tools are introduced.

| Tool Name | B2B2C Architectural Zone | Exact v2 Responsibility | Strict Boundary Enforcement (What It Does NOT Do) |
| :--- | :--- | :--- | :--- |
| Google Cloud Platform (GCP) | Core Backbone (BAA Active) | Secure virtual private cloud (VPC) hosting Cloud Run, Cloud SQL, BigQuery, Cloud DLP, Cloud Scheduler, and Secret Manager. | Does not run high-maintenance orchestration clusters (no Kubernetes, Cloud Composer, or Pub/Sub meshes). |
| PostgreSQL on GCP Cloud SQL | Care Perimeter (PHI Allowed) | System of record for production application data; executes clinical transactions; exposes aggregate view `vw_partner_metrics`. | Never permits arbitrary external access; strictly bars BigQuery read access to raw patient rows, names, or MRNs. |
| Internal Company App | Care Perimeter (PHI Allowed) | Patient onboarding, care plan administration, clinical messaging, and operational workflows utilized by internal staff and patients. | Does not expose direct database connections to CRM tools; does not render internal GTM metrics or analytical reporting. |
| Google BigQuery | Unified Memory (No Raw PHI) | Houses `raw_clean` and `brain_views` datasets; processes analytics via federated connection to Cloud SQL; logs all system generations. | Never ingests raw unstructured patient text, unredacted call recordings, or unscrubbed external ticket streams. |
| Claude on GCP Vertex AI | Synthesis & Drafting Engine (BAA Active) | Generates structured pre-call briefs, post-call summaries, handoff dossiers, triage recommendations, and VoC roll-ups. | Never invoked via unauthenticated or non-BAA consumer APIs; never granted direct network authorization to send external comms. |
| HubSpot | B2B Commercial System of Record | Tracks B2B prospective accounts, contact records, sales stages, pipelines, notes, and 4 dedicated operational properties. | Never holds B2C patient profiles, patient identity mapping tables, or clinical health documentation. |
| Clay | B2B Partner Enrichment (Zero PHI) | Ingests corporate domains to enrich clinic group structures, specialty areas, EHR configurations, and key commercial stakeholders. | Complete physical isolation from support, voice, and patient channels; zero customer or patient data ever traverses Clay. |
| Freshdesk | B2C & B2B Support Desk (BAA Active) | Central ticketing engine for inbound partner operational questions and B2C patient onboarding support requests. | Never directly executes automated public outbound replies from LLM inference; restricted strictly to Private Notes. |
| Twilio | B2C Patient & Partner Communications (BAA Active) | Telephony transport for patient and partner interactive SMS notifications and voice telephony. | Does not retain plain-text operational logs outside HIPAA compliance storage; recordings are never exposed to Slack. |
| Google Voice | Commercial & CX Telephony (BAA Active) | Commercial telephony system utilized by sales and partner operations for inbound and outbound calling. | Call transcripts are never pushed directly to unredacted destinations; must traverse Cloud DLP before HubSpot logging. |
| Google Workspace Gmail | 1:1 Commercial Messaging (BAA Active) | Corporate email system connected natively to HubSpot; target destination for automated staging of commercial follow-up drafts. | Cloud Run utilizes the Gmail API strictly to create drafts; automated message transmission (`messages.send`) is disabled. |
| Google Vault | Compliance Archive (BAA Active) | Passive, immutable legal retention repository preserving emails, chat logs, and voice recordings across a 6-year HIPAA audit window. | Pure background compliance process; never participates in operational routing or application data workflows. |
| Slack | Team Operational UI (BAA Active, Kept PHI-Free) | Human interaction surface comprising `#gtm-alerts`, `#gtm-weekly`, interactive Block Kit cards, and operational slash commands. | Never receives unredacted patient identifiers; Cloud DLP outbound gate sanitizes all payloads prior to delivery. |
| GitHub (`amanmishra2/gtm-brain`) | Context-as-Code & Application Repo | Version-controlled source code repository hosting application logic, SQL migrations, prompt files, and operational markdown playbooks. | Completely free of customer, partner, and patient data; requires PR review to mutate production prompting behavior. |

---

[Back to README](../README.md) | [Next: Tab 2 — B2B2C Patient Data & HIPAA Architecture](02-b2b2c-patient-data-and-hipaa.md)
