# Tab 3: The 5 Core Closed-Loop Workflows & System Interactions

## 3.1 14-Tool Interaction Map (12 Essential Flows Only)

Every interaction across the system maps to one of twelve explicit, authenticated data pathways:

| # | Ingress / Egress Points | Integration Method | Exact Transmitted Payload | PHI Boundary & Regulation Enforcement | Execution Frequency |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Clay → HubSpot | Native App Integration | B2B firmographics: facility count, EHR infrastructure, operational titles. | Public B2B data only. Zero clinical or patient context handled. | Real-time enrichment on domain create. |
| 2 | Gmail ↔ HubSpot | Native Two-Way Workspace Sync | Bi-directional commercial email metadata and correspondence text. | Restricted strictly to B2B commercial mailboxes. Archived by Vault. | Continuous automated background sync. |
| 3 | Cloud SQL → BigQuery | GCP Federated Query | Partner-level aggregated metrics (`vw_partner_metrics`). | Zero patient-level records; minimum cohort count (`>= 5`) enforced. | Invoked dynamically on view evaluation. |
| 4 | HubSpot → Cloud Run → BigQuery | HubSpot Webhooks | Webhook events: `deal.closedwon`, `meeting.created`, `company.propertyChange`. | Free-text notes and descriptions scanned via Cloud DLP before storage. | Real-time event push upon trigger. |
| 5 | Freshdesk → Cloud Run → BigQuery | Freshdesk Automation Webhook | Ticket identifier, priority, mapped partner domain, ticket body text. | Inbound text sanitized via Cloud DLP; attachments dropped at ingress. | Real-time on ticket creation / update. |
| 6 | Twilio & Google Voice → Cloud Run → BigQuery | Post-Call Webhook + Speech-to-Text | Telephony metadata + audio stream processed via Cloud Speech-to-Text. | Audio transcripts stripped of 18 HIPAA identifiers prior to BigQuery write. | Real-time batch triggered at call end. |
| 7 | GitHub → Cloud Run | Git Automation / Deploy Hook | Playbook markdown files, prompt templates, Python microservice code. | Strictly zero production customer data; PR approval required to deploy. | Automated on merge to main branch. |
| 8 | Cloud Run + BigQuery → Claude (Vertex AI) | Vertex AI Python SDK | Sanitized JSON context (`vw_partner_360`) + GitHub prompt template. | Zero Data Retention (ZDR) active under GCP VPC Business Associate Agreement. | Synchronous inference per workflow. |
| 9 | Cloud Run → Slack | Slack Bolt SDK (Block Kit) | Structured interactive cards: Pre-call briefs, handoffs, P1 alarms. | Outbound Cloud DLP gate enforced; payloads contain zero unmasked PHI. | Real-time on triggers; Mon 8:00 AM. |
| 10 | Cloud Run → HubSpot | HubSpot REST API | Updates 4 properties (`gtm_pause_outreach`, etc.) + writes Pinned Notes. | Outbound Cloud DLP verification enforced; updates B2B records only. | Real-time on event; scheduled sync. |
| 11 | Cloud Run → Freshdesk | Freshdesk REST API | Injects internal Private Note containing partner context & reply draft. | Strictly creates Private Notes (Yellow); never sends external replies. | Real-time upon ticket webhook processing. |
| 12 | Cloud Run → Gmail | Gmail REST API | Injects fully drafted follow-up email into the sales rep's Drafts folder. | Output is saved strictly to Drafts; automated sending is disallowed. | Post-call sequence; on `/draft` trigger. |

---

## 3.2 End-to-End Flow Diagrams for All 5 Workflows

### Workflow Overview Map

```mermaid
flowchart LR
    subgraph W1["Workflow 1: Pre-Call Brief"]
        W1A["HubSpot / Slack /brief"] --> W1B["Cloud Run"] --> W1C["Read vw_partner_360"] --> W1D["Claude on Vertex AI"] --> W1E["Slack Card & HubSpot Note"]
    end

    subgraph W2["Workflow 2: Post-Call Memory"]
        W2A["Voice / Twilio Call"] --> W2B["Speech-to-Text"] --> W2C["Cloud DLP"] --> W2D["Claude Summary"] --> W2E["HubSpot Note & Gmail Draft"]
    end

    subgraph W3["Workflow 3: Closed-Won Handoff"]
        W3A["HubSpot Deal Won"] --> W3B["Cloud Run"] --> W3C["Assemble Dossier"] --> W3D["Slack Approval Card"] --> W3E["AE Clicks Approve"] --> W3F["Freshdesk Note"]
    end

    subgraph W4["Workflow 4: Support Circuit Breaker"]
        W4A["Freshdesk Ticket"] --> W4B["Cloud DLP"] --> W4C["Triage Analysis"] --> W4D["P1 / Spike Detected"] --> W4E["Set HubSpot Pause = TRUE"]
    end

    subgraph W5["Workflow 5: Weekly VoC Pulse"]
        W5A["Cloud Scheduler"] --> W5B["Cloud Run"] --> W5C["Aggregate 7d BigQuery"] --> W5D["Claude Synthesis"] --> W5E["Post Slack Monday 8 AM"]
    end
```

### Detailed Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant Rep as GTM Rep (Sales/Marketing/CX)
    participant Slack as Slack (#gtm-alerts / #gtm-weekly)
    participant CR as Cloud Run (gtm-brain)
    participant DLP as Google Cloud DLP
    participant BQ as BigQuery (vw_partner_360)
    participant Claude as Claude 3.5 (Vertex AI)
    participant HS as HubSpot CRM
    participant FD as Freshdesk
    participant Gmail as Gmail Drafts

    %% WORKFLOW 1
    rect rgb(240, 245, 255)
    Note over Rep, Claude: WORKFLOW 1: Pre-Call Partner Brief
    HS->>CR: Webhook: Meeting Booked (15m Prior or /brief)
    CR->>BQ: Pull vw_partner_360 by partner_domain
    BQ-->>CR: Return Account, Patient Aggregates, Support Themes
    CR->>Claude: Render Prompt + Account Context
    Claude-->>CR: Structured Brief JSON
    CR->>DLP: Gate 1B: Outbound PHI Scan
    DLP-->>CR: Verified Clear
    CR->>Slack: Post Interactive Brief Block Kit Card
    CR->>HS: Post Pinned Company Note
    end

    %% WORKFLOW 2
    rect rgb(245, 245, 245)
    Note over Rep, Gmail: WORKFLOW 2: Post-Call Memory & Staged Follow-Up
    Rep->>CR: Call Completed (Google Voice / Twilio Webhook)
    CR->>DLP: Gate 1A: Inbound Audio Transcript Scan
    DLP-->>CR: De-Identified Text
    CR->>Claude: Extract Objections, Competitors & Follow-up
    Claude-->>CR: Structured Summary JSON + Staged Email Draft
    CR->>DLP: Gate 1B: Outbound PHI Scan
    DLP-->>CR: Verified Clear
    CR->>HS: Log Engagement Note + Update Tags
    CR->>Gmail: Create Draft in Rep's Personal Mailbox
    CR->>Slack: Notify Rep: "Draft ready in Gmail"
    end

    %% WORKFLOW 3
    rect rgb(240, 255, 245)
    Note over Rep, FD: WORKFLOW 3: Closed-Won Partner Handoff
    HS->>CR: Webhook: Deal Moved to Closed-Won
    CR->>BQ: Compile Contract Terms, Call Notes, Tech Requirements
    CR->>Claude: Synthesize 1-Page Customer Dossier
    Claude-->>CR: Structured Dossier JSON
    CR->>Slack: Post Handoff Card with [Approve & Push] Button
    Rep->>Slack: Clicks [Approve & Push to Freshdesk]
    Slack->>CR: Interactive Payload: Action Approved
    CR->>FD: Create Company Note via API
    CR->>Slack: Update Card: "Pushed to Freshdesk by Rep"
    end

    %% WORKFLOW 4
    rect rgb(255, 245, 245)
    Note over FD, HS: WORKFLOW 4: Ticket Triage & Outreach Circuit Breaker
    FD->>CR: Webhook: Ticket Created (Patient or Partner)
    CR->>DLP: Gate 1A: Mask Inbound PII / PHI
    DLP-->>CR: Clean Scrubbed Ticket Body
    CR->>BQ: Fetch Partner Metrics via Hash Mapping
    CR->>Claude: Classify Issue & Draft Policy Reply
    Claude-->>CR: Triage JSON + Draft Private Note
    CR->>FD: Post Internal Yellow Private Note
    opt Condition: Priority = Urgent OR Spike >= 3 Tickets/24h
        CR->>HS: Update Property: gtm_pause_outreach = TRUE
        CR->>Slack: Post Urgent Alert: "Outreach Auto-Paused"
    end
    end

    %% WORKFLOW 5
    rect rgb(255, 255, 240)
    Note over CR, Slack: WORKFLOW 5: Weekly B2B2C Voice-of-Customer Pulse
    CR->>CR: Cron Trigger: Monday 08:00 AM UTC
    CR->>BQ: Aggregate 7-Day Ticket Themes, Call Objections, Product Metrics
    BQ-->>CR: 7-Day Trend Dataset
    CR->>Claude: Synthesize Strategic Trends & Markdown Diffs
    Claude-->>CR: Markdown VoC Report + Playbook Suggestions
    CR->>DLP: Gate 1B: Outbound PHI Scan
    DLP-->>CR: Verified Clear
    CR->>Slack: Post Executive Summary to #gtm-weekly
    end
```

---

[Previous: Tab 2 — B2B2C Patient Data & HIPAA Architecture](02-b2b2c-patient-data-and-hipaa.md) | [Back to README](../README.md) | [Next: Tab 4 — Exact System Outputs (Full-Fidelity Templates & Examples)](04-system-outputs-and-templates.md)
