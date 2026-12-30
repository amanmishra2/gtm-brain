# 05: Team UX & Slack Controls (Zero-UI Operating Rhythm)

## 5.1 Daily & Weekly Team Operating Rhythm (10–15 Person Team)

Sales, Marketing, and CX interact with GTM Brain exclusively inside tools they already keep open—no separate portal or dashboard:

```mermaid
flowchart TB
    subgraph Surfaces["Zero-UI Operational Surfaces & Interaction Touchpoints"]
        subgraph Sales["Sales"]
            S1["HubSpot Pinned Notes"]
            S2["Slack #gtm-alerts Cards"]
            S3["Staged Gmail Drafts"]
            S4["Google Voice Telephony"]
        end

        subgraph Marketing["Marketing"]
            M1["Slack #gtm-weekly Digest"]
            M2["HubSpot Suppression Filters"]
            M3["GitHub /context/*.md Edits"]
            M4["Clay B2B Enrichment Rules"]
        end

        subgraph CX["CX / Support"]
            X1["Freshdesk Private Notes"]
            X2["Internal Company App"]
            X3["Slack Outreach Controls"]
            X4["Twilio Telephony Rails"]
        end
    end
```

### Role Workflows

#### Sales (Prospecting, Pipeline, Closing)

| Trigger | What Sales Gets Automatically | Human Action |
| :--- | :--- | :--- |
| 15 min before meeting (or `/brief`) | Pre-Call Brief in `#gtm-alerts` + pinned HubSpot Company Note | Review brief; click `[👍 Helpful]` or `[👎 Flag Issue]` |
| Google Voice / Twilio call ends | Scrubbed HubSpot call note + follow-up staged in personal Gmail Drafts | Verify `[VERIFY]` brackets, remove AI banner, hit Send |
| Deal moves to Closed-Won | 1-page Handoff Dossier card in `#gtm-alerts` | Review terms and click `[✅ Approve & Push to Freshdesk]` |
| Ad-hoc follow-up needed | Staged email draft via `/draft [domain] [goal]` | Edit and send from Gmail |

#### Marketing (Positioning, Campaigns, Nurture, Messaging)

| Trigger | What Marketing Gets Automatically | Human Action |
| :--- | :--- | :--- |
| Monday 8:00 AM UTC | Weekly B2B2C VoC Pulse in `#gtm-weekly` with top friction, buyer objections, and copy-ready Markdown diffs | Open 2-minute PR updating `context/messaging_and_faq.md` or `context/competitors.md` |
| Partner hits P1 or ≥3 tickets/24h | `gtm_pause_outreach = TRUE` synced to HubSpot | Global Active List suppression (`gtm_pause_outreach != TRUE`) auto-halts nurture & sequences |
| Partner hits high activation + CSAT | Flagged as advocacy candidate in Monday digest | Outreach to partner sponsor for case study |

#### CX & Support (Implementation, Triage, Customer Care)

| Trigger | What CX Gets Automatically | Human Action |
| :--- | :--- | :--- |
| Inbound Freshdesk ticket | Yellow Private Note with partner attribution, health metrics, recent errors, and policy-checked draft reply | Verify patient in Internal App, edit draft, send reply |
| AE approves Closed-Won handoff | Launch dossier synced to Freshdesk Company Notes | Execute 14-day onboarding checklist |
| Incident resolved | Circuit-breaker card remains open in `#gtm-alerts` | Click `[Override & Resume Outreach]` or run `/resume [domain]` |

### A Day in the Life

| Time (EST) | Role | Trigger | System Action & Outcome |
| :--- | :--- | :--- | :--- |
| **08:00 AM** | All Hands | Monday weekly cron fires | Team reviews B2B2C VoC Pulse in `#gtm-weekly` during 15-min standup. |
| **08:45 AM** | Marketing | New competitor objection spotted in digest | Submits 2-min GitHub PR updating `context/competitors.md`. |
| **09:45 AM** | Sales | Discovery call scheduled in 15 min | Pre-Call Brief for Harbor Care Clinics posts to `#gtm-alerts` and pins to HubSpot. |
| **10:00 AM** | Sales | Discovery call on Google Voice | Rep runs call using battlecard prompts from brief. |
| **10:35 AM** | Sales | Call ends; transcript scrubbed | Summary logs to HubSpot; follow-up email stages in rep's Gmail Drafts. |
| **10:42 AM** | Sales | Rep opens Gmail Drafts | Verifies integration timeline, deletes warning banner, clicks Send. |
| **11:15 AM** | CX | Patient ticket arrives in Freshdesk | Hash lookup + DLP scrub runs; yellow Private Note posts with triage draft. |
| **11:20 AM** | CX | Private Note flags 19 recent auth errors | Agent checks Internal App, resolves ticket, flags bug to engineering. |
| **01:30 PM** | CX | 4th login ticket in 24h arrives | Circuit breaker sets `gtm_pause_outreach = TRUE` in HubSpot and alerts `#gtm-alerts`. |
| **02:15 PM** | Sales / CX | Fix deployed; ticket velocity normalizes | CX clicks `[Override & Resume Outreach]` in Slack to lift hold. |
| **03:30 PM** | Sales | Deal marked Closed-Won | Handoff Dossier card posts to Slack; AE clicks `[Approve & Push]`. |
| **03:32 PM** | CX | Freshdesk Company Note updated | CX opens dossier and starts 14-day launch checklist. |

---

## 5.2 Slack Slash Commands & Interactive Controls

All Slack traffic is scoped to two channels—`#gtm-alerts` (real-time operational cards) and `#gtm-weekly` (Monday VoC digest)—to prevent channel noise:

```mermaid
flowchart LR
    subgraph Slash["Slash Commands (Pull Interaction)"]
        C1["/brief partner_domain"] --> A1["Triggers instantaneous Pre-Call Partner Brief"]
        C2["/draft domain instructions"] --> A2["Injects staged email draft into user's Gmail"]
        C3["/pause partner_domain reason"] --> A3["Manually halts commercial outreach in HubSpot"]
        C4["/resume partner_domain"] --> A4["Clears outreach hold and logs audit entry"]
    end

    subgraph Buttons["Interactive Button Controls (Push Interaction)"]
        B1["Approve & Push to Freshdesk"] --> R1["Promotes Closed-Won Dossier to Support System"]
        B2["Edit in Slack Modal"] --> R2["Opens modal to adjust dossier before syncing"]
        B3["Reject & Regenerate"] --> R3["Discards dossier and triggers model rerun"]
        B4["Keep Outreach Paused"] --> R4["Maintains commercial outreach suppression"]
        B5["Override & Resume Outreach"] --> R5["Clears outreach hold directly from alert card"]
        B6["Helpful / Flag Issue"] --> R6["Logs binary audit rating to BigQuery table"]
    end
```

### Slash Command Examples

```bash
# Instant partner briefing in #gtm-alerts
/brief harborcare.org

# Stage a policy-checked follow-up draft in personal Gmail
/draft harborcare.org Follow up on Dr. Chen's inquiry regarding Epic FHIR APIs and attach our security credentials

# Manually pause HubSpot outreach
/pause harborcare.org Client experiencing front-desk operational disruption during clinic renovation

# Resume HubSpot outreach and log audit entry
/resume harborcare.org Renovation complete; clinic operations normalized
```

### Interactive Button Flows

- **`[Approve & Push to Freshdesk]`:** Verifies Slack user ID, writes dossier to Freshdesk Company Notes, flips card status to green (*"Approved & Synced"*), and logs to `raw_clean.asset_audit_log`.
- **`[Edit in Slack Modal]`:** Opens a pre-filled Slack modal so the rep can adjust implementation details before pushing to Freshdesk.
- **`[👎 Flag Issue]`:** Opens a 1-field feedback modal and appends notes to `raw_clean.asset_audit_log` for prompt tuning.

---

[Previous: 04 — System Outputs & Templates](04-system-outputs-and-templates.md) | [Back to README](../README.md) | [Next: 06 — Approval Gates & Safety Controls](06-approval-gates-and-safety.md)
