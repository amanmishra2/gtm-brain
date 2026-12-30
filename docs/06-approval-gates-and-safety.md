# 06: Approval Gates, Safety Controls & Failure Handling

## 6.1 The 3-Gate Validation Pipeline

Every brief, handoff dossier, triage note, and drafted email passes through three deterministic gates before reaching the team or downstream systems:

```mermaid
flowchart TD
    Trigger(["Trigger: Webhook / Slash / Cron"]) --> Gate1A{"Gate 1A (Inbound DLP)\n18 HIPAA Safe Harbor Identifiers\nDrop attachments + Hash Lookup"}

    Gate1A -- "PHI Detected" --> Scrub["Mask Identifiers via Surrogate Tokens"]
    Gate1A -- "Clean Payload" --> ContextLoad["Load GitHub /context & /prompts"]
    Gate1A -- "DLP API Error" --> FailClosed1["HARD STOP: Fail Closed & Log Error"]

    Scrub --> ContextLoad
    ContextLoad --> Inference["Claude 3.5 on Vertex AI\nBAA Active + Zero Data Retention"]

    Inference --> Gate1B{"Gate 1B (Outbound DLP)\nScan 100% of Output Text"}
    Gate1B -- "Any PHI Match" --> HardBlock["HARD BLOCK: Suppress Delivery & Alert #gtm-alerts"]
    Gate1B -- "Clear (Zero PHI)" --> Gate2{"Gate 2 (Automated Verification)\nJSON Schema, vw_partner_360 Grounding,\nrules_and_claims.md & Emergency Check"}

    Gate2 -- "Schema Error / Hallucinated Metric / Prohibited Claim" --> Retry{"Retry Count < 1?"}
    Retry -- "Yes" --> Inference
    Retry -- "No" --> Fallback["Fallback: Output Raw BigQuery Fact Card"]

    Gate2 -- "Grounded & Compliant" --> Gate3["Gate 3 (Human-in-the-Loop)\nRisk-Tiered Approval Router"]

    Gate3 -->|"Tier 1: Internal Read-Only"| AutoPublish["Auto-Publish to Slack / HubSpot\nEnable Inline Feedback Buttons"]
    Gate3 -->|"Tier 2: External / Operational"| StagedWorkflow{"Execution Target"}
    Gate3 -->|"Tier 3: Context / Prompts / Logic"| GitHubPR["Require GitHub PR + 1 Peer Approval + CI"]

    StagedWorkflow -->|"Email Follow-Up"| GmailDraft["Stage in Personal Gmail Drafts Folder"]
    StagedWorkflow -->|"Freshdesk Support"| FDPrivateNote["Post Internal Yellow Private Note"]
    StagedWorkflow -->|"Closed-Won Handoff"| SlackApprove["Post Card with 1-Click Approval Buttons"]
```

---

## 6.2 Approval Gate Matrix

| Output / Action | Risk Tier | Gate 1 (DLP In/Out) | Gate 2 (Grounding & Claims) | Gate 3 (Human Approval) | On Timeout / Non-Response | Rollback / Undo |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Pre-Call Brief** (Slack + HubSpot) | Tier 1 (Internal Read-Only) | Inbound + Outbound scan | JSON schema + BigQuery metric check | Auto-published + `[👍/👎]` audit | N/A (instant) | Edit/delete HubSpot note; log feedback |
| **Post-Call Summary** (HubSpot) | Tier 1 (Internal Read-Only) | Inbound + Outbound scan | Transcript citations; unverified items marked `[UNKNOWN]` | Auto-published; rep edits inline | N/A (instant) | Edit/delete note in HubSpot |
| **Weekly VoC Digest** (`#gtm-weekly`) | Tier 1 (Internal Read-Only) | Inbound + Outbound scan | Trailing 7d BigQuery aggregation check | Auto-published Mon 8:00 AM | N/A (scheduled) | N/A (internal digest) |
| **Outreach Circuit Breaker** (`gtm_pause_outreach`) | Tier 1B (Safety Breaker) | Inbound ticket scan | Deterministic: P1 open OR `>= 3` tickets/24h | Auto-executed; 1-click Slack override | Stays paused until resolved or overridden | `[Override & Resume]` button or `/resume` |
| **Gmail Follow-Up Draft** | Tier 2 (External Comms) | Inbound + Outbound scan | `rules_and_claims.md` + approved links | **Draft-Only:** saved to rep's Drafts | Never auto-sends | Delete draft in Gmail |
| **Freshdesk Triage Note** | Tier 2 (Care-Adjacent) | Inbound + Outbound scan | Clinical claims + emergency keyword check | **Private-Note-Only:** yellow internal note | Never auto-sends | Delete Private Note in Freshdesk |
| **Closed-Won Handoff** | Tier 2 (Cross-Team Ops) | Inbound + Outbound scan | Deal ARR, dates, and milestone check | **1-Click Slack Gate:** `[Approve & Push]` | Reminder ping after 4 business hours; never pushes unapproved | Edit/delete Freshdesk Company Note |
| **Clinical Emergency Signal** | Tier 0 (Emergency Bypass) | Inbound intercept | Deterministic emergency keyword regex | **AI Bypassed:** immediate `#gtm-alerts` escalation | Pages on-call clinical lead | Clinical team follows emergency protocol |
| **Updates to `/context/*.md`** | Tier 3 (System Truth) | CI secret & PHI scan | Markdown lint + link check | **GitHub PR:** 1 peer approval | Production unchanged | `git revert` (deploys < 2 min) |
| **Updates to Code, SQL, Prompts** | Tier 3 (Runtime) | CI secret scan + tests | `pytest app/tests/` | **GitHub PR:** passing CI + 1 peer review | Merge & deploy blocked | Revert commit or roll back Cloud Run revision |

---

## 6.3 Failure Modes, Fallbacks & Audit Trail

### 1. Cloud DLP Outage — Fail-Closed

- If Cloud DLP returns 5xx, times out (`> 2000ms`), or errors, execution halts immediately—no unredacted text ever reaches Claude, BigQuery, or Slack.
- Error logs to Cloud Logging and alerts `#gtm-alerts`: *"Cloud DLP verification unavailable — Workflow execution suspended for safety."*

### 2. Inference or Grounding Failures — Raw Fact Fallback

- On rate limits, JSON schema errors, or Gate 2 grounding failures, Cloud Run retries once with stricter constraints.
- If the retry fails, it skips AI prose and posts a deterministic fact card directly from `brain_views.vw_partner_360`:

```text
========================================================================================
[FALLBACK REPORT] Harbor Care Clinics (harborcare.org)
Notice: Natural language synthesis unavailable. Providing verified analytical records.
========================================================================================
* Commercial Stage: Proposal Sent | ARR Target: $60,000 | EHR: Epic Systems
* Active Patients (30d): 48 | Activation: 84.2% | Platform Errors (7d): 0
* Support Desk Velocity (30d): 4 tickets (0 open P1/P2 tickets) | CSAT: 5.0
* Contact Information: Dr. Robert Chen (CMO) | Elena Vance (Clinical Ops)
========================================================================================
```

### 3. Clinical Emergency Bypass (Tier 0)

- Deterministic regex scans inbound text for crisis terms (*"suicide"*, *"chest pain"*, *"overdose"*, *"shortness of breath"*, *"bleeding"*).
- Any match bypasses LLM generation entirely, tags the Freshdesk ticket `Urgent` for the clinical team, and alerts `#gtm-alerts`.

### 4. Immutable Audit Log (`raw_clean.asset_audit_log`)

- Logs every generation's `asset_id`, `partner_domain`, timestamp, inbound/outbound DLP status, model ID, and prompt Git SHA.
- Captures human gate decisions (`AUTO_PUBLISHED`, `APPROVED`, `EDITED`, `REJECTED`, `BLOCKED`) plus Slack `[👍/👎]` feedback for weekly prompt QA and SOC 2 / HIPAA audits.

---

[Previous: 05 — Team UX & Slack Controls](05-team-ux-and-slack-controls.md) | [Back to README](../README.md) | [Next: 07 — Engineering Blueprint, Trade-Offs & Cost](07-engineering-blueprint-plan-and-cost.md)
