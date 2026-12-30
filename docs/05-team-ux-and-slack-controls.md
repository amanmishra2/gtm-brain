# Tab 5: How the 10–15 Person GTM Team Interacts With It (Zero-UI UX)

## 5.1 Daily & Weekly Team Operating Rhythm (Sales, Marketing & CX)

On a 10–15 person commercial healthcare team, team members operate across overlapping sales, marketing, and customer operations responsibilities. The GTM Brain operates natively within their existing communications toolset:

```text
+======================================================================================+
|                  ZERO-UI OPERATIONAL SURFACES & INTERACTION TOUCHPOINTS              |
+======================================================================================+

  SALES OPERATOR               MARKETING OPERATOR            CX / SUPPORT OPERATOR
  * HubSpot Pinned Notes       * Slack #gtm-weekly Digest    * Freshdesk Private Notes
  * Slack #gtm-alerts Cards    * HubSpot Suppression Filters * Internal Company App
  * Staged Gmail Drafts        * GitHub /context/*.md Edits  * Slack Outreach Controls
  * Google Voice Telephony     * Clay B2B Enrichment Rules   * Twilio Telephony Rails
```

### Functional Team Operational Profiles

#### 1. The Sales Operator (Prospecting, Pipeline Execution, Closing)

- **Primary Workspaces:** HubSpot CRM, Slack `#gtm-alerts`, Google Workspace Gmail, Google Voice.
- **Passive Intelligence Ingestion:** Receives an automated Pre-Call Brief in `#gtm-alerts` 15 minutes prior to every scheduled discovery or renewal call; reviews auto-pinned call recaps and tags on HubSpot Company records; discovers polished follow-up correspondence staged in their personal Gmail Drafts folder 5 minutes after concluding a call; receives instant notifications if an assigned account experiences an operational issue (`gtm_pause_outreach = TRUE`).
- **Active Execution:** Executes `/brief [partner_domain]` in Slack prior to impromptu discussions; runs `/draft [partner_domain] [objective]` to stage custom follow-up emails; reviews Closed-Won handoff cards in Slack and clicks `[✅ Approve & Push to Freshdesk]` to launch partner onboarding; clicks `[👍 Helpful]` or `[👎 Flag Issue]` on briefs to refine model performance.

#### 2. The Marketing Operator (Positioning, Campaigns, Nurture, Messaging)

- **Primary Workspaces:** Slack `#gtm-weekly`, HubSpot Marketing Hub, Clay, GitHub repository.
- **Passive Intelligence Ingestion:** Reviews the Voice-of-Customer Digest in `#gtm-weekly` every Monday at 8:00 AM to monitor real-world patient friction points, buyer objections, and competitive mentions without having to listen to dozens of call recordings; relies on HubSpot's global `gtm_pause_outreach != TRUE` suppression filter to ensure outbound campaigns automatically avoid clinics experiencing operational escalations.
- **Active Execution:** Reviews copy-ready playbook suggestions in the Monday digest, copies the proposed diffs, and submits pull requests to update `context/messaging_and_faq.md` or `context/competitors.md`; identifies high-performing partner clinics from weekly telemetry data to develop data-driven case studies.

#### 3. The CX & Support Operator (Implementation, Triage, Customer Care)

- **Primary Workspaces:** Freshdesk, Internal Company App, Slack `#gtm-alerts`, Twilio Console.
- **Passive Intelligence Ingestion:** Opens inbound support tickets in Freshdesk to find an internal yellow Private Note detailing the user's partner clinic affiliation, activation rates, known product errors, and a policy-checked draft response; receives approved Closed-Won Handoff Dossiers directly in Freshdesk Company Notes to begin implementation onboarding.
- **Active Execution:** Verifies patient account records inside the Internal Company App before sending ticket replies; resolves patient support requests; adjusts automated outreach pauses via `[Override & Resume Outreach]` buttons in Slack or via `/resume [partner_domain]` once operational issues are resolved; logs recurring patient questions into `context/messaging_and_faq.md`.

### A Day in the Life: Operational Timeline Table

| Time (EST) | Functional Role | Operational Trigger & Context | System Interaction & Action Executed |
| :--- | :--- | :--- | :--- |
| **08:00 AM** | All Hands | Cloud Scheduler fires Monday weekly cadence. | Team reviews the B2B2C VoC Pulse in `#gtm-weekly` during their 15-minute standup. |
| **08:45 AM** | Marketing | Monday digest identifies new competitor objection trend. | Operator submits a 2-minute GitHub PR updating `context/competitors.md`. |
| **09:45 AM** | Sales | Google Calendar triggers upcoming discovery meeting. | Brain posts Pre-Call Brief for Harbor Care Clinics to `#gtm-alerts` and pins note to HubSpot. |
| **10:00 AM** | Sales | Discovery call conducted via Google Voice. | Sales rep conducts conversation using battlecard points and discovery prompts from the brief. |
| **10:35 AM** | Sales | Google Voice call terminates; transcript scrubbed. | Brain logs summary to HubSpot and injects staged follow-up into rep's Gmail Drafts. |
| **10:42 AM** | Sales | Rep reviews staged email draft in Gmail. | Rep verifies integration timeline, removes top warning banner, and clicks Send. |
| **11:15 AM** | CX / Support | Inbound patient ticket arrives in Freshdesk. | Brain runs hash lookup, strips PII via DLP, and posts yellow Private Note with triage advice. |
| **11:20 AM** | CX / Support | Freshdesk triage notes suggest active login errors. | Operator cross-checks Internal App, resolves patient issue, and flags bug to engineering. |
| **01:30 PM** | CX / Support | Spike of 4 tickets triggers circuit breaker. | Brain sets HubSpot `gtm_pause_outreach = TRUE` and alerts `#gtm-alerts`. |
| **02:15 PM** | Sales / CX | Technical fix deployed; support ticket velocity normalizes. | CX operator clicks `[Override & Resume Outreach]` in Slack, clearing the outreach hold. |
| **03:30 PM** | Sales | Harbor Care contract signed; deal marked Closed-Won. | Brain generates Handoff Dossier card in Slack; AE reviews and clicks `[Approve & Push]`. |
| **03:32 PM** | CX / Support | Freshdesk Company record updated with dossier. | CX operator opens the new Company Note in Freshdesk and initiates the 14-day launch checklist. |

---

## 5.2 Complete Slack Slash Commands & Interactive Controls Reference

To prevent communication fatigue, team collaboration is concentrated in two dedicated Slack channels:

- `#gtm-alerts`: Real-time operational cards requiring attention or providing scheduled context (pre-call briefs, handoffs, outreach alerts, validation failures).
- `#gtm-weekly`: Scheduled analytical distributions (the Monday 8:00 AM VoC Digest and system health audits).

```text
+======================================================================================+
|                            SLACK CONTROL & COMMAND MATRIX                            |
+======================================================================================+

  SLASH COMMANDS (Pull Interaction)
  * /brief [partner_domain]           ──> Triggers instantaneous Pre-Call Partner Brief
  * /draft [domain] [instructions]    ──> Injects staged email draft into user's Gmail
  * /pause [partner_domain] [reason]  ──> Manually halts commercial outreach in HubSpot
  * /resume [partner_domain]          ──> Clears outreach hold and logs audit entry

  INTERACTIVE BUTTON CONTROLS (Push Interaction)
  * [ Approve & Push to Freshdesk ]   ──> Promotes Closed-Won Dossier to Support System
  * [ Edit in Slack Modal ]           ──> Opens modal to adjust dossier before syncing
  * [ Reject & Regenerate ]           ──> Discards dossier and triggers model rerun
  * [ Keep Outreach Paused ]          ──> Maintains commercial outreach suppression
  * [ Override & Resume Outreach ]    ──> Clears outreach hold directly from alert card
  * [ 👍 Helpful ] / [ 👎 Flag Issue ] ──> Logs binary audit rating to BigQuery table
```

### Slash Command Execution Contracts

```bash
# 1. Generate an instantaneous partner briefing
/brief harborcare.org
# Returns: Interactive Block Kit card in #gtm-alerts with commercial metrics, patient telemetry, and discovery questions.

# 2. Stage a policy-checked email draft in personal Gmail
/draft harborcare.org Follow up on Dr. Chen's inquiry regarding Epic FHIR APIs and attach our security credentials
# Returns: "Draft successfully created in your Gmail account (Subject: Harbor Care & [Company] — Epic Integration & Security)."

# 3. Manually halt commercial outreach for an account
/pause harborcare.org Client experiencing front-desk operational disruption during clinic renovation
# Returns: "gtm_pause_outreach set to TRUE for Harbor Care. HubSpot workflows and sequences suppressed."

# 4. Resume commercial outreach for an account
/resume harborcare.org Renovation complete; clinic operations normalized
# Returns: "gtm_pause_outreach cleared (FALSE). Outreach sequences re-enabled. Action logged to audit trail."
```

### Interactive Button Behavior & Modal Flows

- `[Approve & Push to Freshdesk]`: Authenticates the user's Slack ID, writes the dossier into the Freshdesk Company Notes via REST API, updates the Slack card status to green (*"Approved & Synced"*), and records the action in `raw_clean.asset_audit_log`.
- `[Edit in Slack Modal]`: Opens an interactive Slack modal containing the pre-filled dossier fields, allowing the operator to adjust implementation details before confirming synchronization.
- `[👎 Flag Issue]`: Opens an interactive single-input modal: *"What was incorrect or unhelpful about this generation?"* The submitted feedback is appended to the asset's row in `raw_clean.asset_audit_log`, providing immediate data for prompt refinement.

---

[Previous: Tab 4 — Exact System Outputs (Full-Fidelity Templates & Examples)](04-system-outputs-and-templates.md) | [Back to README](../README.md) | [Next: Tab 6 — All Approval Gates, Safety Controls & Failure Handling](06-approval-gates-and-safety.md)
