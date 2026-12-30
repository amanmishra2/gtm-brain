# 03: The 5 Core Closed-Loop Workflows & System Interactions

## 3.1 14-Tool Interaction Map (12 Essential Flows)

| # | Ingress / Egress Points | Integration Method | Transmitted Payload | PHI Boundary & Enforcement | Frequency |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Clay → HubSpot | Native App Integration | B2B firmographics: facility count, EHR stack, buyer titles. | Public B2B data only; zero clinical or patient context. | Real-time on domain create |
| 2 | Gmail ↔ HubSpot | Native Two-Way Sync | Commercial email metadata and correspondence text. | B2B commercial mailboxes only; archived by Vault. | Continuous background sync |
| 3 | Cloud SQL → BigQuery | GCP Federated Query | Partner-level aggregates (`vw_partner_metrics`). | Zero patient rows; k-anonymity floor (`>= 5`) enforced. | Dynamic on view query |
| 4 | HubSpot → Cloud Run → BigQuery | HubSpot Webhooks | `deal.closedwon`, `meeting.created`, `company.propertyChange`. | Free-text notes scanned via Cloud DLP before storage. | Real-time on event |
| 5 | Freshdesk → Cloud Run → BigQuery | Freshdesk Webhook | Ticket ID, priority, mapped `partner_domain`, ticket body. | Inbound text scrubbed via Cloud DLP; attachments dropped. | Real-time on ticket event |
| 6 | Twilio & Google Voice → Cloud Run → BigQuery | Post-Call Webhook + STT | Telephony metadata + Cloud Speech-to-Text transcript. | Transcripts stripped of 18 HIPAA IDs before BigQuery write. | Real-time at call end |
| 7 | GitHub → Cloud Run | GitHub Actions CI/CD | `/context/*.md` playbooks, prompts, FastAPI service code. | Zero customer/patient data; PR approval required. | On merge to `main` |
| 8 | Cloud Run + BigQuery → Claude (Vertex AI) | Vertex AI Python SDK | Sanitized `vw_partner_360` JSON + GitHub prompt template. | Zero Data Retention (ZDR) under GCP VPC BAA. | Synchronous per workflow |
| 9 | Cloud Run → Slack | Slack Bolt SDK (Block Kit) | Pre-call briefs, handoff approval cards, P1/circuit-breaker alerts. | Outbound Cloud DLP gate; zero unmasked PHI. | Real-time; Mon 8:00 AM |
| 10 | Cloud Run → HubSpot | HubSpot REST API | Updates 4 custom properties + writes Pinned Notes. | Outbound Cloud DLP check; B2B records only. | Real-time + nightly sync |
| 11 | Cloud Run → Freshdesk | Freshdesk REST API | Yellow internal Private Note (partner context + draft reply). | Strictly Private Notes; never sends public replies. | Real-time on ticket event |
| 12 | Cloud Run → Gmail | Gmail REST API | Staged follow-up email injected into rep's Drafts folder. | Drafts only; `messages.send` disabled in service. | Post-call; on `/draft` |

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

[Previous: 02 — B2B2C Patient Data & HIPAA Architecture](02-b2b2c-patient-data-and-hipaa.md) | [Back to README](../README.md) | [Next: 04 — System Outputs & Templates](04-system-outputs-and-templates.md)
