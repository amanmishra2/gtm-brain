# Tab 6: All Approval Gates, Safety Controls & Failure Handling

## 6.1 The 3-Gate Lean Validation Pipeline Diagram (ASCII + Mermaid)

Every automated insight, brief, handoff dossier, and drafted communication flows through three deterministic validation gates before reaching a team member or storage layer:

```text
[ Trigger Event: HubSpot / Freshdesk / Twilio / Voice / Slack / Cron ]
                                 |
                                 v
+----------------------------------------------------------------------+
| GATE 1A (AUTOMATED — INBOUND): CLOUD DLP PHI SCRUBBER                |
| * Strips 18 HIPAA Safe Harbor identifiers from tickets/calls/notes   |
| * Ignores attachments; maps B2C patient -> partner_domain via hash   |
| * FAIL (DLP API error or unparseable) -> HARD STOP + Log Error       |
+--------------------------------+-------------------------------------+
                                 | PASS (Clean Input)
                                 v
        [ Claude on Vertex AI (GCP BAA + ZDR) + GitHub /context ]
                                 |
                                 v
+----------------------------------------------------------------------+
| GATE 1B (AUTOMATED — OUTBOUND): CLOUD DLP OUTPUT FIREWALL            |
| * Scans 100% of Claude output for any leaked PHI / PII / secrets     |
| * FAIL (Any PHI match) -> HARD BLOCK (Do NOT post) + Alert #gtm-alerts|
+--------------------------------+-------------------------------------+
                                 | PASS (Zero PHI)
                                 v
+----------------------------------------------------------------------+
| GATE 2 (AUTOMATED): GROUNDING, CITATION & CLINICAL CLAIMS CHECK      |
| * JSON Schema valid? Numbers match vw_partner_360? Citations real?   |
| * Scans against GitHub context/rules_and_claims.md ("Never Say" list)|
| * Checks for clinical emergency keywords (suicide, chest pain, etc.) |
| * FAIL -> Auto-Retry once with stricter prompt -> Else Raw Fallback  |
+--------------------------------+-------------------------------------+
                                 | PASS (Grounded & Compliant)
                                 v
+----------------------------------------------------------------------+
| GATE 3 (HUMAN-IN-THE-LOOP): RISK-TIERED APPROVAL ROUTER              |
| * TIER 1 (Internal Read-Only)  -> Auto-Post + Slack [👍/👎] Audit    |
| * TIER 2 (External / Handoff)  -> Draft-Only OR 1-Click Slack Approve|
| * TIER 3 (System Truth/Code)   -> GitHub PR (1 Peer Approval + CI)   |
+----------------------------------------------------------------------+
```

```mermaid
flowchart TD
    Trigger([Trigger: Webhook / Slash / Cron]) --> Gate1A{Gate 1A: Inbound DLP\n18 HIPAA Identifiers}
    
    Gate1A -- PHI Detected --> Scrub[Mask Identifiers via Surrogate Tokens]
    Gate1A -- Clean Payload --> ContextLoad[Load GitHub Context & Prompts]
    Gate1A -- DLP API Error --> FailClosed1[HARD STOP: Fail Closed & Log Error]
    
    Scrub --> ContextLoad
    ContextLoad --> Inference[Claude 3.5 on Vertex AI\nBAA Active + Zero Data Retention]
    
    Inference --> Gate1B{Gate 1B: Outbound DLP\nScan Output Text}
    Gate1B -- Any PHI Match --> HardBlock[HARD BLOCK: Suppress Delivery & Alert Admin]
    Gate1B -- Clear --> Gate2{Gate 2: Verification Engine\nGrounding & Claims Check}
    
    Gate2 -- Schema Error / Hallucinated Metric / Prohibited Claim --> Retry{Retry Count < 1?}
    Retry -- Yes --> Inference
    Retry -- No --> Fallback[Fallback: Output Raw BigQuery Fact Card]
    
    Gate2 -- Grounding & Claims Verified --> Gate3[Gate 3: Risk-Tiered Approval Router]
    
    Gate3 -->|Tier 1: Internal Intelligence| AutoPublish[Auto-Publish to Slack / HubSpot\nEnable Inline Feedback Buttons]
    Gate3 -->|Tier 2: External / Operational| StagedWorkflow{Execution Target}
    Gate3 -->|Tier 3: Context / Prompts / Logic| GitHubPR[Require GitHub PR + 1 Peer Approval]
    
    StagedWorkflow -->|Email Follow-Up| GmailDraft[Stage in Personal Gmail Drafts Folder]
    StagedWorkflow -->|Freshdesk Support| FDPrivateNote[Post Internal Yellow Private Note]
    StagedWorkflow -->|Closed-Won Handoff| SlackApprove[Post Card with 1-Click Approval Buttons]
```

---

## 6.2 Exhaustive Approval Gate Matrix (Every Asset & Action)

| Output / System Action | Risk Tier | Gate 1 (DLP In/Out) | Gate 2 (Grounding & Claims) | Gate 3 (Human Approval Requirement) | What Happens on Timeout / Non-Response | Rollback / Undo Mechanism |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Pre-Call Partner Brief** (Slack & HubSpot) | Tier 1 (Internal Read-Only) | Mandatory Inbound & Outbound scan. | Strict JSON schema match; cross-checks BigQuery aggregates. | Auto-published. Post-publish feedback audit (`[👍/👎]`). | N/A (Instant execution). | Delete or overwrite note in HubSpot; log audit table to tune prompt. |
| **Post-Call Summary Note** (HubSpot Company) | Tier 1 (Internal Read-Only) | Mandatory Inbound & Outbound scan. | Requires transcript citations; unverified claims marked `[UNKNOWN]`. | Auto-published as HubSpot note. Rep can edit inline. | N/A (Instant execution). | Operator directly edits or deletes note inside HubSpot CRM. |
| **Weekly VoC Digest** (Slack `#gtm-weekly`) | Tier 1 (Internal Read-Only) | Mandatory Inbound & Outbound scan. | Metric aggregation checks against trailing 7d data. | Auto-published Monday 08:00 AM; team reviews live in standup. | N/A (Scheduled run). | N/A (Internal analytical distribution). |
| **Outreach Circuit Breaker** (`gtm_pause_outreach`) | Tier 1B (Safety Breaker) | Mandatory Inbound scan on ticket text. | Deterministic trigger: P1 open OR `>= 3` tickets/24h. | Automated execution. Operator can override via Slack card. | Remains paused until tickets resolve or manual override. | 1-click `[Override & Resume]` button in Slack or `/resume` slash command. |
| **Gmail Follow-Up Draft** (Commercial Lead) | Tier 2 (External Communications) | Mandatory Inbound & Outbound scan. | Scanned against `rules_and_claims.md` and approved links. | **Draft-Only Gate:** Saved to user's Gmail Drafts. Human must review & send. | Never auto-sends; remains as draft in Gmail. | Delete staged draft from Gmail folder. |
| **Freshdesk Reply Triage** (Patient / Partner) | Tier 2 (Care-Adjacent Support) | Mandatory Inbound & Outbound scan. | Scanned against clinical claims and emergency trigger rules. | **Private-Note-Only Gate:** Injected as yellow note. Agent reviews & sends. | Never auto-sends; ticket sits in standard support queue. | Delete Private Note from ticket activity log. |
| **Closed-Won Handoff** (Freshdesk Company) | Tier 2 (Cross-Team Operational) | Mandatory Inbound & Outbound scan. | Verifies deal ARR, contract dates, and confirmed milestones. | **1-Click Slack Gate:** Requires operator click on `[Approve & Push]`. | Automated reminder ping after 4 business hours; never pushes unapproved. | Edit or delete generated Company Note in Freshdesk. |
| **Clinical Emergency Signal** (Self-harm / Crisis) | Tier 0 (Emergency Bypass) | Inbound scan intercepts text. | Deterministic regex / emergency keyword detection. | **AI Generation Bypassed:** System displays emergency protocol in `#gtm-alerts`. | Immediate notification to on-call clinical escalation lead. | Clinical operations team executes standard emergency protocol. |
| **Updates to `/context/*.md`** (System Truth) | Tier 3 (Governance / Logic) | GitHub Action scans for secrets & PHI. | Automated Markdown linting and link verification. | **GitHub PR Gate:** Requires 1 peer approval before merge to main. | PR remains open; production system configuration unchanged. | Run `git revert` on GitHub (deploys in under 2 minutes). |
| **Updates to Code, SQL, Prompts** | Tier 3 (Code / Runtime) | GitHub Action scans for secrets & runs tests. | Unit test suite execution (`pytest app/tests/`). | **GitHub PR Gate:** Requires passing tests + 1 peer review to deploy. | Merge blocked; deployment to Cloud Run halted. | Revert commit or roll back Cloud Run revision in GCP Console. |

---

## 6.3 Failure Modes, Fallbacks & Audit Trail

### 1. Cloud DLP Service Interruption: Fail-Closed Protection

Cloud DLP operates on a strict fail-closed security architecture. If the Cloud DLP API returns a 5xx error, times out (`> 2000ms`), or encounters network interruptions:

- Execution halts immediately. The payload is not forwarded to Claude, BigQuery, or Slack.
- An error event is logged to Google Cloud Logging.
- An alert notification posts to `#gtm-alerts`: *"Cloud DLP verification unavailable — Workflow execution suspended for safety."*
- Transient operational errors never cause the system to default to an unredacted pass-through mode.

### 2. Inference Failures, Schema Violations, and Fallback Cards

When Claude on Vertex AI encounters rate limits, schema validation errors, or fails Gate 2 grounding verifications:

- The service automatically retries the inference request once with an increased temperature penalty and stricter formatting constraints.
- If the validation check fails a second time, the system avoids generating unverified natural language text.
- The system executes an automated fallback, rendering a deterministic fact card extracted directly from `brain_views.vw_partner_360` (providing raw metrics without AI interpretation).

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

### 3. Clinical Safety and Emergency Detection

The system enforces strict clinical communication boundaries:

- Deterministic string matching scans inbound text for high-risk clinical keywords (e.g., *"suicide"*, *"chest pain"*, *"overdose"*, *"shortness of breath"*, *"bleeding"*).
- If a high-risk term is identified, LLM text generation is bypassed entirely.
- A high-priority operational alert posts to `#gtm-alerts`: *"URGENT: Clinical emergency keyword detected in Ticket #84920. Automated workflows bypassed for clinical protocol."*
- The ticket is assigned directly to the human clinical care team in Freshdesk with an urgent priority tag.

### 4. Consolidated BigQuery Audit Architecture (`raw_clean.asset_audit_log`)

Every system action, inference output, DLP result, and user approval is recorded in a centralized audit table (`raw_clean.asset_audit_log`):

- Tracks the complete lifecycle of every generation: asset ID, target partner domain, execution timestamp, inbound/outbound DLP status, model identifier, and prompt Git commit SHA.
- Records user review actions: auto-published, approved, edited, rejected, or blocked.
- Captures operator feedback votes (`HELPFUL`, `FLAG_ISSUE`) and optional text explanations directly from Slack interactions.
- Serves as an immutable compliance record for SOC 2 Type II and HIPAA security reviews, while providing a clear weekly query to evaluate model accuracy and prompt stability.

---

[Previous: Tab 5 — How the 10–15 Person GTM Team Interacts With It (Zero-UI UX)](05-team-ux-and-slack-controls.md) | [Back to README](../README.md) | [Next: Tab 7 — Engineering Blueprint, Repo Layout, 2-Week Build Plan & Cost](07-engineering-blueprint-plan-and-cost.md)
