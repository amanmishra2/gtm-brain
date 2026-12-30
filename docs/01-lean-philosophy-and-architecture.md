# Tab 1: Lean Philosophy & Single-Brain Architecture

## 1.1 Why Lean v2 — Built for a 10–15 Person B2B2C Team

### Root-Cause Failure of v1 and Enterprise Modern Data Stack Bloat

The original GTM Brain (v1) collapsed under two primary failure modes:

- **Under-specification of execution details:** It described high-level intelligence concepts but lacked concrete data contracts, explicit SQL views, deterministic identity-linking mechanisms, exact prompt files, and unambiguous operational playbooks.
- **Lack of strict B2B2C healthcare perimeter boundaries:** It failed to establish mechanical separation between commercial B2B partner pipelines and HIPAA-regulated B2C patient interactions, forcing operators to manually guess when protected health information (PHI) was safe to process.

Attempting to resolve these issues by deploying an "Enterprise Modern Data Stack" (MDS) introduces immediate operational paralysis for a 10–15 person team. Implementing dedicated data ingestion platforms (Fivetran, Airbyte), transformation engines (dbt Cloud, Snowflake/Databricks), event streaming meshes (Apache Kafka, GCP Pub/Sub topics, Cloud Tasks), reverse ETL synchronizers (Census, Hightouch), and custom embedded iframe applications inside CRM/Helpdesk interfaces creates catastrophic overhead:

- **Engineering Maintenance Deficit:** Managing 7 disconnected web dashboards, schema migrations, pipeline breaks, sync alerts, and authentication tokens requires a minimum of 2 full-time data engineers. A 10–15 person commercial team spends its entire working week troubleshooting synchronization failures instead of executing revenue-generating and patient-facing operations.
- **Financial Drag:** Software subscriptions for multi-tenant enterprise orchestration platforms cost between $3,500 and $9,000 per month in base platform fees before processing a single customer record or running an inference call.
- **Exploding HIPAA Attack Surface:** Every added intermediate vendor requires executing and monitoring an independent Business Associate Agreement (BAA), tracking third-party sub-processors, conducting annual vendor risk assessments, and configuring end-to-end audit logging.

### The Lean v2 Architectural Contract

Lean v2 enforces a strict, minimalist system design optimized for maximum leverage, deterministic execution, zero incremental software expense, and airtight regulatory posture:

1. **One Deployable Compute Service:** A single, lightweight Python FastAPI service (`gtm-brain`) hosted on Google Cloud Run. It scales to zero, compiles dependencies via Docker, deploys automatically on GitHub pull request merges, and exposes stateless webhook endpoints.
2. **Two Google BigQuery Datasets:** The data tier is constrained to exactly two datasets: `raw_clean` (containing Cloud DLP-sanitized inbound tickets, calls, and audit trails) and `brain_views` (containing analytical SQL views federating directly to operational PostgreSQL).
3. **Zero Proprietary/Custom User Interfaces:** The 10–15 person team never navigates to an administrative portal, dashboard, or proprietary UI. Intelligence is delivered directly into existing tools: Slack Block Kit cards, HubSpot Pinned Notes and Native Properties, Freshdesk Internal Private Notes, and Gmail Staged Drafts.
4. **Zero Unattended External Communications:** No automated engine, LLM agent, or webhook trigger is authorized to send an un-reviewed message to a prospective partner, client clinic, or end-patient. External communications are either rendered as drafts awaiting human review or gated behind interactive 1-click Slack authorization mechanisms.
5. **The B2B2C Roll-Up + Scrub Rule:** Raw B2C patient identifiers, longitudinal treatment histories, and clinical records remain strictly isolated within the HIPAA Care Perimeter (Cloud SQL PostgreSQL, Internal App, Twilio voice/SMS storage, Freshdesk, and Google Vault). The GTM Brain operates exclusively on de-identified, aggregate partner metrics and text scrubbed via Google Cloud Data Loss Prevention (Cloud DLP).

### What We Cut vs. What Replaced It

| Enterprise Legacy Architecture | Lean v2 Replacement | Operational & Capital Advantage |
| :--- | :--- | :--- |
| Fivetran / Airbyte / GCP Datastream CDC | Native BigQuery Cloud SQL Federated Queries + Direct Inbound Webhooks to Cloud Run | Eliminates $1,200–$3,000/mo in ELT vendor fees; zero sync pipeline breaks; runs within GCP VPC. |
| Census / Hightouch Reverse ETL | Direct REST API write-backs from Cloud Run to HubSpot and Freshdesk | Eliminates $1,500/mo reverse ETL tooling; updates exactly 4 custom HubSpot properties and 2 note targets. |
| 4-Tier Data Lake + dbt Cloud + Cloud Composer | 2 BigQuery Datasets (`raw_clean` + `brain_views`) + BigQuery Scheduled Queries | Zero orchestration overhead; SQL logic managed as version-controlled code in GitHub repo. |
| Custom React/TypeScript CRM Sidebar IFrames | Native HubSpot Pinned Notes + Freshdesk Internal Private Notes + Gmail Drafts | Zero UI maintenance; zero iframe authentication management; frictionless user adoption. |
| Standalone Gmail Scraping & Parsing Engine | Native HubSpot-to-Gmail Two-Way Sync | B2B commercial emails log natively into HubSpot; zero bespoke email ingestion cron jobs. |
| Multi-Stage Compliance Board & Eval SaaS | 1 Google Cloud DLP API Call + Local Claims Linter + Slack 1-Click Interactive Gate | Automated 18-identifier HIPAA Safe Harbor de-identification running sub-100ms inside existing GCP BAA. |

---

## 1.2 End-to-End Lean Architecture Diagram (ASCII + Mermaid)

```text
+======================================================================================+
|                   THE 10–15 PERSON B2B2C LEAN GTM BRAIN (ALL IN GCP)                 |
+======================================================================================+

  [ B2B COMMERCIAL TOOLS ]                      [ B2C PATIENT / CARE PERIMETER ]
  * Clay ──(B2B enrich)──> HubSpot              * Internal App <──> PostgreSQL (GCP)
  * Gmail <──(native sync)─> HubSpot            * Freshdesk (Patient & Partner Tickets)
  * Google Voice ──(calls)─> HubSpot/Cloud Run  * Twilio (Patient SMS & Voice Calls)
                                                * Google Vault (Silent 6-Yr Archive)
               |                                          |
               | (Webhooks + Native HubSpot API)          | (Webhooks + Federated SQL)
               v                                          v
+--------------------------------------------------------------------------------------+
|             ONE PYTHON FASTAPI SERVICE ON GOOGLE CLOUD RUN ("gtm-brain")             |
|  1. Webhook & Cron Router  : Receives HubSpot, Freshdesk, Twilio, Voice, Slack calls |
|  2. Cloud DLP Scrubber     : 1 API call strips 18 HIPAA IDs (Inbound & Outbound)     |
|  3. Context Loader         : Reads /context/*.md & /prompts/*.md from GitHub         |
|  4. Claude on Vertex AI    : Runs inside GCP BAA + Zero Data Retention (ZDR)         |
|  5. Gate Enforcer          : DLP Check -> Citation/Claims Check -> Risk-Tier Router  |
+-----------------------------------------+--------------------------------------------+
                                          |
                   (Reads & Writes)       v
+--------------------------------------------------------------------------------------+
|                       GOOGLE BIGQUERY (JUST 2 DATASETS)                              |
|  1. raw_clean   : DLP-scrubbed Freshdesk tickets, Twilio/Voice calls, HubSpot events |
|                   + asset_audit_log (every generation, DLP status, approval click)   |
|  2. brain_views : SQL views joining HubSpot B2B Accounts + Freshdesk roll-ups +      |
|                   PostgreSQL vw_partner_metrics (via Native GCP Federated Query)     |
+-----------------------------------------+--------------------------------------------+
                                          |
                   (Native Write-Backs)   v
+--------------------------------------------------------------------------------------+
|              WHERE YOUR 10–15 PERSON TEAM INTERACTS DAILY (ZERO NEW UI)              |
|  * Slack (#gtm-alerts & #gtm-weekly) : Briefs, P1 alerts, [Approve]/[Edit]/[Ignore]  |
|  * HubSpot                           : Pinned Notes + 4 custom properties            |
|  * Freshdesk                         : Auto-posted Private Note on every ticket      |
|  * Gmail                             : Staged Follow-Up Drafts (Human hits Send)     |
|  * GitHub (amanmishra2/gtm-brain)    : Editable Markdown playbooks, rules & prompts  |
+======================================================================================+
```

```mermaid
flowchart TB
    subgraph B2B_Commercial [B2B Commercial Tools]
        Clay[Clay B2B Enrichment] -->|Firmographics| HS[HubSpot CRM]
        Gmail[Google Workspace Gmail] <-->|Native 2-Way Sync| HS
        GVoice[Google Voice Inbound/Outbound] -->|Call Event Webhook| CR
    end

    subgraph B2C_Care [B2C Care Perimeter - PHI Allowed]
        App[Internal Company App] <-->|Transactional Operations| PG[(GCP Cloud SQL PostgreSQL)]
        FD[Freshdesk Support Desk]
        Twilio[Twilio SMS & Voice]
        Vault[Google Vault Archive]
    end

    subgraph GCP_Core [Single Orchestration Layer - Google Cloud Platform]
        CR[Cloud Run Service: gtm-brain\nPython FastAPI Stateless]
        DLP[Google Cloud DLP API\n18 HIPAA Identifiers + Custom Regex]
        Vertex[Claude 3.5 on GCP Vertex AI\nBAA Active + Zero Data Retention]
        
        CR <-->|De-Identify Inbound / Scan Outbound| DLP
        CR <-->|Inference Context + Prompts| Vertex
        
        subgraph BigQuery_Storage [Google BigQuery]
            BQ_Raw[(Dataset: raw_clean\nScrubbed Tickets, Calls, Audit Logs)]
            BQ_Views[(Dataset: brain_views\nvw_partner_360 Consolidated View)]
        end
        
        PG -.->|Native Federated External Query| BQ_Views
        CR -->|Write Clean Logs| BQ_Raw
        CR <-->|Query Master Context| BQ_Views
    end

    subgraph Team_Touchpoints [Team Interaction Surfaces - Zero Custom UI]
        Slack[Slack: #gtm-alerts & #gtm-weekly]
        HSPinned[HubSpot: Pinned Notes + 4 Status Fields]
        FDPrivate[Freshdesk: Auto-Posted Private Notes]
        GmailDrafts[Gmail: Staged Follow-Up Drafts]
        GitHub[GitHub: Context-as-Code Repo]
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

## 1.3 Lean Role of All 14 Existing Tools (Zero New Vendors)

Every tool operates strictly within its designated architectural boundary. No supplemental tools are introduced.

| Tool Name | B2B2C Architectural Zone | Exact Lean v2 Responsibility | Strict Boundary Enforcement (What It Does NOT Do) |
| :--- | :--- | :--- | :--- |
| Google Cloud Platform (GCP) | Core Backbone (BAA Active) | Secure virtual private cloud (VPC) hosting Cloud Run, Cloud SQL, BigQuery, Cloud DLP, Cloud Scheduler, and Secret Manager. | Does not run high-maintenance orchestration clusters (no Kubernetes, Cloud Composer, or Pub/Sub meshes). |
| PostgreSQL on GCP Cloud SQL | Care Perimeter (PHI Allowed) | System of record for production application data; executes clinical transactions; exposes aggregate view `vw_partner_metrics`. | Never permits arbitrary external access; strictly bars BigQuery read access to raw patient rows, names, or MRNs. |
| Internal Company App | Care Perimeter (PHI Allowed) | Patient onboarding, care plan administration, clinical messaging, and operational workflows utilized by internal staff and patients. | Does not expose direct database connections to CRM tools; does not render internal GTM metrics or analytical reporting. |
| Google BigQuery | Unified Lean Memory (No Raw PHI) | Houses `raw_clean` and `brain_views` datasets; processes analytics via federated connection to Cloud SQL; logs all system generations. | Never ingests raw unstructured patient text, unredacted call recordings, or unscrubbed external ticket streams. |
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

[Back to README](../README.md) | [Next: Tab 2 — B2B2C Patient Data & Lean HIPAA Architecture](02-b2b2c-patient-data-and-hipaa.md)
