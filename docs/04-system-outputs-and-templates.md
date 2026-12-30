# 04: System Outputs & Starter Templates

> All partner names, contacts, and metrics below (*Harbor Care Clinics*, `harborcare.org`) are sanitized examples. Every workflow outputs strictly typed JSON from Claude on Vertex AI for deterministic audit logging and destination rendering.

---

## 4.1 Output 1 — Pre-Call B2B Partner Brief (Slack Card + HubSpot Pinned Note)

This brief is delivered to `#gtm-alerts` 15 minutes before any scheduled discovery/renewal meeting, or instantly via `/brief harborcare.org`.

```text
========================================================================================
[PRE-CALL BRIEF] Harbor Care Clinics (harborcare.org)
ICP Tier: Tier 1 Health System | Lifecycle: Pipeline (Proposal Sent) | ARR Target: $60,000
EHR Stack: Epic Systems (MyChart Active)
Outreach Status: [ CLEAR - NO ACTIVE CRISIS ]
========================================================================================

WHY THIS MEETING MATTERS (COMMERCIAL SIGNALS)
* Growth Acceleration: Added 3 new regional clinic locations across Q3 (Clay enrichment).
* High Evaluation Velocity: 2 VP Clinical Ops and 1 IT Security lead opened security documentation 11 times in 72h (HubSpot tracking).
* Imminent Renewal Deadline: Incumbent vendor contract expires in 45 days; buyer explicitly seeking modern patient-onboarding solution.

B2C PATIENT & PRODUCT TELEMETRY (POSTGRESQL ROLL-UP)
* Product Phase: Pre-Contract / Enterprise Sandbox Pilot
* Active Pilot Patients (30d): 48 patients
* Patient Onboarding Completion Rate: 84.2% (Top Decile)
* Production Platform Errors (7d): 0 logged errors

SUPPORT DESK CONTEXT (FRESHDESK CLEANED AGGREGATES)
* Support Ticket Volume (30d): 4 total tickets (All resolved)
* Primary Friction Driver: 2 tickets regarding SSO credential confusion during initial provider sandbox login.
* Open Critical Escalations (P1/P2): 0 open issues | CSAT Score: 5.0 / 5.0

ENGAGEMENT TIMELINE & KEY STAKEHOLDERS
* Primary Commercial Buyer: Dr. Robert Chen, Chief Medical Officer (Engaged on all calls)
* Operational Champion: Elena Vance, Director of Clinical Operations (Needs EHR alignment)
* Last Commercial Touchpoint: In-depth technical architecture call on Oct 24 (12 days ago)

RECOMMENDED DISCOVERY STRATEGY
1. "Dr. Chen, seeing your expansion into outpatient clinics, how is your team handling intake volume without adding administrative headcount?"
2. "Elena, given that you operate on Epic, is your priority embedding our workflow directly into MyChart, or deploying our standalone portal first?"
3. "Our telemetry shows your pilot cohort completed onboarding at 84%—well above the 60% industry average. How does that compare to what you see with your legacy vendor?"

COMPETITIVE TRAPS & MIGRATION WATCH-OUTS
* Incumbent Defense: Competitor HealthPlatform is likely offering a 20% discount on renewal. Emphasize our dedicated onboarding support and 84% patient completion rate vs their documented 45% completion rate.
* Security Objection Prep: They will ask about our BAA and hosting boundaries. Reiterate: all core infrastructure runs inside isolated GCP VPC with end-to-end encryption.

----------------------------------------------------------------------------------------
Security Clearance: [ DLP: PASS | Citations: VERIFIED | Prompt SHA: a41b9c ]
Action Controls: [ 👍 Helpful ]  [ 👎 Flag Issue ]  [ 📝 Stage Gmail Follow-Up Draft ]
========================================================================================
```

---

## 4.2 Output 2 — Post-Call Summary (HubSpot Note) & Staged Follow-Up (Gmail Draft)

### 1. HubSpot Pinned Call Summary Note (Auto-Logged via REST API)

```html
<p><strong>=== CALL EXECUTIVE SUMMARY ===</strong></p>
<p><strong>Call Record:</strong> Discovery & EHR Feasibility | <strong>Source:</strong> Google Voice | <strong>Duration:</strong> 28 mins<br>
<strong>Partner:</strong> Harbor Care Clinics (harborcare.org) | <strong>DLP Audit Reference:</strong> dlp-clean-849204</p>

<p><strong>Three-Bullet Executive Recap:</strong></p>
<ul>
  <li>Harbor Care confirmed immediate requirement to replace incumbent vendor across 14 clinic locations due to poor patient intake adoption (reported < 40%).</li>
  <li>Clinical leadership approved the proposed $60k ARR pricing tier, pending verification of our Epic integration model.</li>
  <li>Elena Vance requested our standard BAA, SOC 2 Type II report, and Sandbox credentials for their technical review team.</li>
</ul>

<p><strong>Structured Discovery Dimensions:</strong></p>
<ul>
  <li><strong>Documented Objections:</strong> Security review timeline requires 3 weeks; legal team requires their standard BAA paper.</li>
  <li><strong>Competitors Mentioned:</strong> Competitor HealthPlatform (Incumbent - failing on patient usability).</li>
  <li><strong>Technical & Integration Requirements:</strong> Epic Systems FHIR API connection (read/write patient demographics).</li>
  <li><strong>Explicit Action Commitments:</strong> Send SOC 2, BAA, and staging sandbox access instructions by Friday at 5:00 PM EST.</li>
</ul>

<p><strong>Context Verification Status:</strong><br>
Epic FHIR connectivity timeline: <em>[VERIFIED: Native FHIR integration ready for deployment]</em><br>
Legal BAA acceptance: <em>[UNKNOWN — MUST VERIFY FOUNDER ACCEPTANCE OF THIRD-PARTY BAA PAPER]</em></p>
```

### 2. Staged Gmail Draft (Auto-Created in Rep's Personal Mailbox — Not Sent)

```text
To: Elena Vance <e.vance@harborcare.org>
CC: Dr. Robert Chen <r.chen@harborcare.org>
Subject: Harbor Care & [Company Name] — Integration Architecture & Security Package
Status: STAGED_DRAFT (Awaiting Human Review)

[AI DRAFT — VERIFY BRACKETED ITEMS & REMOVE THIS NOTICE BEFORE SENDING]

Hi Elena,

Thank you for your time today. Dr. Chen’s overview of Harbor Care’s outpatient expansion made it clear why modernizing your patient intake workflows is a strategic priority this quarter.

As discussed, I have gathered the technical and compliance materials to support your review:

1. Integration Specifications: Details on our bi-directional FHIR-based connectivity for Epic Systems, supporting automated demographic and enrollment synchronization.
2. Security & Compliance Package: Our SOC 2 Type II attestation report and standard Business Associate Agreement (BAA) documentation. 
   [VERIFY: If client requires using Harbor Care BAA paper, insert: "I have shared your legal template with our leadership for review."]
3. Dedicated Evaluation Sandbox: Environment credentials and step-by-step verification instructions for your technical team.

As a next step, let's schedule a 20-minute architecture review with our technical lead next Tuesday or Wednesday. Would 2:00 PM EST on Tuesday suit your team?

Best regards,

[Sales Rep Name]
[Title] | [Company Name]
[Phone Number]
```

---

## 4.3 Output 3 — Closed-Won Partner Handoff Dossier (Slack Approval Card → Freshdesk Company Note)

Triggered automatically when a deal enters the Closed-Won stage in HubSpot.

```text
========================================================================================
[HANDOFF DOSSIER] Closed-Won Deal: Harbor Care Clinics
Contract Value: $60,000 ARR | Commitment: 12-Month Base | Expected Launch: Dec 1
BAA Status: Mutually Signed & Executed | Projected Patient Volume: 1,500 active/mo
========================================================================================

COMMERCIAL COMMITMENTS MADE DURING SALES CYCLE
* Contracted Outcomes: 75%+ patient digital intake completion rate within 60 days of clinic launch.
* SLA Commitments: Tier-1 CX response within 2 business hours for operational clinic staff; standard support for patients.
* Deliverables: Dedicated partner dashboard access, customized intake branding, and tailored patient SMS onboarding flows.

TECHNICAL & INTEGRATION CONFIGURATION
* Primary Electronic Health Record: Epic Systems (Cloud Integration via FHIR API).
* Patient Outreach Rails: Twilio SMS onboarding pathways (Shortcode: approved).
* Identity Mapping Rule: Partner domain `harborcare.org` mapped to `partner_id: HC-9102`.
* Portal Setup: Internal Company App organization configured with SSO bypass for clinical coordinators.

STAKEHOLDER DIRECTORY
* Executive Sponsor: Dr. Robert Chen, CMO (Quarterly strategic alignment)
* Day-to-Day Clinic Champion: Elena Vance, Director of Clinical Operations (Weekly sync)
* Technical Integration Lead: Marcus Brody, Healthcare Informatics Architect

CRITICAL PATIENT EXPERIENCE WATCH-OUTS
* The clinic's geriatric patient cohort has historically required voice telephony outreach alongside SMS.
* Front desk staff at the Downtown location experienced friction with previous vendor login workflows; prioritize their onboarding walkthrough.

DAY 1 TO 14 OPERATIONAL LAUNCH CHECKLIST
[ ] Step 1: Verify PostgreSQL organization schema (`HC-9102`) and configure database tenant.
[ ] Step 2: Establish bi-directional FHIR test payload verification with Marcus Brody.
[ ] Step 3: Run synthetic end-to-end SMS onboarding flow across internal test patient accounts.
[ ] Step 4: Conduct 45-minute live onboarding webinar for clinic staff (Record for asynchronous access).
[ ] Step 5: Deliver first weekly activation pulse to Elena Vance on Day 7.

----------------------------------------------------------------------------------------
Governance Gate: Tier 2 Operational Action
Review the operational requirements above and authorize profile push to Freshdesk:
[ ✅ Approve & Push to Freshdesk ]   [ ✏️ Edit in Modal ]   [ ❌ Reject & Regenerate ]
========================================================================================
```

---

## 4.4 Output 4 — Freshdesk Ticket Triage Private Note & Real-Time Circuit Breaker Alert

### 1. Freshdesk Auto-Posted Private Note (Yellow Background — Internal Only)

```html
<div style="background-color: #FEF9C3; border-left: 4px solid #CA8A04; padding: 12px; font-family: sans-serif; font-size: 13px;">
  <strong>🤖 GTM BRAIN TRIAGE GUIDANCE (INTERNAL NOTE ONLY — INVISIBLE TO USERS)</strong><br><br>
  
  <strong>Enterprise Partner Attribution:</strong> Harbor Care Clinics (harborcare.org)<br>
  <strong>Account Health Metrics:</strong> ARR: $60,000 | Active Patients (30d): 412 | Activation: 78.4% | CSAT: 4.8/5.0<br>
  <strong>Ticket Classification:</strong> <code>B2C_PATIENT</code> | Category: Portal Authentication | Priority: High<br>
  <strong>Partner Ticket Velocity:</strong> 4 tickets submitted across this partner in trailing 24 hours.<br><br>

  <strong>⚠️ ACTIVE TELEMETRY NOTICE:</strong><br>
  Cloud SQL error logs show 19 authentication exceptions for partner domain <code>harborcare.org</code> over the past 24 hours following the v2.4 identity release. This is likely an environmental identity provider sync issue rather than isolated patient user error.<br><br>

  <strong>Draft Response Framework (Grounded in <code>context/messaging_and_faq.md</code>):</strong><br>
  <em>"Hello [REDACTED_NAME], thank you for reaching out. We apologize for the difficulty accessing your health account. We are resolving an update issue affecting our connection with Harbor Care Clinics. Please try clearing your browser cache and using the direct clinic link below. If you continue to see an error, please let us know."</em><br><br>

  <strong>Agent Verification Steps:</strong><br>
  1. Open the patient's record in the Internal Company App to verify account activation status.<br>
  2. Do not include PHI, medical advice, or internal system error codes in customer responses.<br><br>
  
  <span style="font-size: 11px; color: #713F12;">Audit Verification: DLP: PASS | Claims Check: PASS | Risk Tier: Tier 2 (Draft Only)</span>
</div>
```

### 2. Slack `#gtm-alerts` Circuit-Breaker Alert Card

Triggered automatically when a P1 ticket is created or when a single partner logs 3 or more tickets within 24 hours:

```text
========================================================================================
🚨 OUTREACH CIRCUIT BREAKER ACTIVATED — HARBOR CARE CLINICS
Velocity Threshold Exceeded: 4 Patient Login Tickets Logged Within 24 Hours
========================================================================================

AUTOMATED SAFETY ACTIONS EXECUTED:
* HubSpot Property `gtm_pause_outreach` updated to: TRUE
* Automated marketing campaigns, nurture sequences, and sales cadences halted.
* Associated Commercial Accounts: Harbor Care Clinics, Harbor Care Regional East

SUMMARY OF OBSERVED PATIENT FRICTION:
End-patients report inability to complete registration following the v2.4 identity deployment. Authentication redirects are returning 500 errors.
Referenced Freshdesk Support Tickets: #84920, #84922, #84925, #84928

RISK MITIGATION DIRECTIVE:
Commercial outreach is paused to prevent business development emails from landing while clinical leadership is resolving patient onboarding friction.

----------------------------------------------------------------------------------------
Operational Action Controls:
[ 🛑 Keep Outreach Paused ]   [ 👁️ Acknowledge & Assign CX ]   [ 🟢 Override & Resume ]
========================================================================================
```

---

## 4.5 Output 5 — Weekly B2B2C Voice-of-Customer & Messaging Pulse (Monday 8 AM Slack Digest)

Posted to `#gtm-weekly` every Monday at 8:00 AM UTC.

````text
========================================================================================
[WEEKLY B2B2C PULSE] Voice of Customer, Telemetry & Messaging Intelligence
Period: Oct 28 – Nov 3 | Analyzed: 84 Support Tickets, 14 Calls, 38,200 Patient Events
========================================================================================

1. TOP 3 B2C PATIENT FRICTION DRIVERS
----------------------------------------------------------------------------------------
* Issue 1: Magic Link Email Expiration
  - Volume: 34 tickets (+45% WoW) | Affected: 6 Partner Clinics
  - De-identified Pattern: Patients on Outlook/Exchange experience link invalidation caused by corporate anti-spam pre-click scanners.
  - Recommended Fix: Extend magic-link TTL from 15 to 45 minutes; implement standard 6-digit numeric OTP fallback in Internal App.
* Issue 2: Mobile Document Upload Framing
  - Volume: 19 tickets (-10% WoW) | Affected: 3 Partner Clinics
  - De-identified Pattern: Elderly patients unable to capture insurance card images without edge-cropping errors.
  - Recommended Fix: Increase camera boundary tolerance in Internal App by 15%.
* Issue 3: SMS Opt-In Confirmation Confusion
  - Volume: 12 tickets (Flat) | Affected: All Active Partners
  - De-identified Pattern: Patients disregard the initial compliance opt-in SMS, delaying onboarding workflows.

2. TOP 3 B2B BUYER OBJECTIONS & MARKET INTELLIGENCE
----------------------------------------------------------------------------------------
* Objection 1: "We need our staff working exclusively within Epic Hyperspace, not in a secondary dashboard."
  - Frequency: Noted across 4 enterprise discovery calls.
  - Sales Counter-Action: Direct prospect attention to our Epic App Orchard SMART-on-FHIR embedded interface.
* Objection 2: "Security review is backed up 6 weeks due to regional health system audits."
  - Frequency: Noted across 3 prospective deals.
  - Sales Counter-Action: Provide our pre-compiled Vendor Security Assessment packet during discovery Call 1.
* Competitor Intelligence: Competitor HealthPlatform is offering aggressive 18-month price-locks to retain accounts facing support challenges.

3. PARTNER HEALTH WATCHLIST & ADVOCACY SIGNALS
----------------------------------------------------------------------------------------
* At-Risk Partner: Westside Family Practice
  - Metrics: Active patients down 22% WoW; 3 open support tickets; CSAT dropped to 3.2.
  - Primary Bottleneck: Clinic coordinator turnover leading to untracked patient uploads.
  - Prescribed Action: CX intervention to retrain new clinical coordinators.
* Advocacy Candidate: Harbor Care Clinics
  - Metrics: 84.2% patient activation rate; 412 active patients; CSAT 4.8/5.0.
  - Prescribed Action: Engage Dr. Chen for a case study on their outpatient intake adoption.

4. READY-TO-PASTE GITHUB PLAYBOOK UPDATES
----------------------------------------------------------------------------------------
--- Copy-Ready Diff for `context/messaging_and_faq.md` ---
```markdown
### Q: How do we support patients whose insurance card upload fails due to glare or cropping?
A: Our native camera engine utilizes dynamic bounding boxes. If a patient experiences capture issues, staff can trigger a secure, one-time upload link that allows standard PDF or desktop image submission without mobile re-capture.
```

--- Copy-Ready Diff for `context/competitors.md` ---
```markdown
### Competitor HealthPlatform: Defensive Pricing Strategy
* Tactics: Offering up to 25% price concessions to secure multi-year renewals.
* Counter-Strategy: Highlight that discounted licensing does not resolve underlying adoption failures. Emphasize our 84% activation rate versus their 45% industry average.
```

5. SYSTEM PERFORMANCE & COST METRICS (PAST 7 DAYS)
----------------------------------------------------------------------------------------
* Intelligence Assets Generated: 62 (Pre-call briefs: 14, Follow-ups: 11, Triage notes: 34, Weekly digests: 1, Handoffs: 2)
* Google Cloud DLP Violations Blocked: 0 Leaks Detected (100% compliant)
* Commercial Draft Acceptance Rate: 88.5% (Accepted without structural changes)
* Weekly GCP Platform Operating Cost: $21.40 (Vertex AI: $14.20 | Cloud DLP: $4.10 | Cloud Run & BQ: $3.10)
========================================================================================
````

---

## 4.6 Output 6 — GitHub Context-as-Code Starter Templates (`/context/*.md`)

### 1. `context/company_and_icp.md`

```markdown
# Company Profile, Value Proposition & Ideal Customer Profile (ICP)

## Corporate Identity & Core Value Proposition
We provide a modern, automated patient onboarding, intake, and engagement infrastructure built specifically for mid-market and enterprise healthcare provider organizations (primary care groups, specialty clinics, and regional health systems). We resolve the industry-wide administrative intake crisis by eliminating manual paperwork, accelerating time-to-care, and driving verifiable patient digital adoption through SMS-first, zero-download patient pathways.

## The B2B2C Commercial Model
* **The B2B Buyer:** Healthcare enterprise executives (Chief Medical Officers, VP Clinical Operations, VP Patient Access, and Chief Information Officers) who pay an annual platform subscription fee ($30k–$150k ARR) based on clinic locations and patient volume.
* **The B2C End-User:** Patients receiving care at partner facilities who interact with our platform to complete registration, consent forms, medical histories, and intake requirements.

## Target Ideal Customer Profiles (B2B)
1. **Tier 1: Regional Outpatient Health Networks**
   - Profile: 10–50 regional clinical locations; 50,000–250,000 annual patient visits.
   - Core EHR Architecture: Epic Systems, Oracle Cerner, or athenahealth.
   - Strategic Priority: Standardizing registration workflows across acquired practices.
2. **Tier 2: Multi-Site Specialty Practices**
   - Profile: 4–15 locations; orthopedic, cardiology, or oncology focus.
   - Core EHR Architecture: athenahealth, eClinicalWorks, or NextGen.
   - Strategic Priority: Reducing front-desk operational overhead and accelerating intake.

## The Patient Journey Lifecycle
1. **Clinical Order / Scheduling Trigger:** Patient appointment scheduled in partner EHR.
2. **Automated Outreach Rail:** Twilio triggers a secure, mobile-optimized onboarding link via SMS.
3. **Frictionless Digital Intake:** Patient verifies identity via OTP, completes consent forms, and provides demographic details (Zero app download required).
4. **Clinical Data Ingestion:** Completed data writes directly to partner EHR via FHIR APIs.
5. **Ongoing Engagement:** Support questions route to Freshdesk via de-identified pipelines.
```

### 2. `context/messaging_and_faq.md`

```markdown
# Approved Commercial Messaging, FAQ Responses & Communication Guardrails

## Core Value Proposition Statements
* "We convert manual, clinic intake workflows into automated, high-adoption digital pathways, achieving 80%+ verified patient onboarding completion before patients walk through the clinic door."
* "Unlike legacy portals that require forgotten passwords and cumbersome app downloads, our mobile-optimized pathways allow patients to complete intake in under 3 minutes via secure SMS."

## Compliance, Privacy & Security Guardrails
* **Q: Is your platform HIPAA compliant, and will you execute a Business Associate Agreement (BAA)?**
  * *Approved Response:* "Yes. We maintain a comprehensive HIPAA compliance program and sign our standard BAA (or review partner BAA paper for enterprise health systems). All data in transit and at rest is protected with AES-256 and TLS 1.3 encryption, hosted entirely within secure Google Cloud Platform Virtual Private Clouds, backed by an active SOC 2 Type II attestation."
* **Q: Where is patient data stored, and does your AI engine train on our data?**
  * *Approved Response:* "All clinical and patient data remains segregated within our dedicated GCP database architecture. Our AI integrations run via Google Cloud Vertex AI under enterprise agreements featuring Zero Data Retention (ZDR). Your clinical and operational data is never used to train third-party foundation models."

## Commercial & Economic Guardrails
* **Contract Minimums:** Base enterprise tiers start at $30,000 ARR, covering up to 3 physical clinic locations. Additional locations scale at $6,000/location/year.
* **Implementation Timelines:** Standard cloud deployments go live in 14 to 30 days. Complex EHR bi-directional interfaces deploy within 45 to 60 days.
```

### 3. `context/rules_and_claims.md`

```markdown
# Prohibited Claims, Clinical Guardrails & Compliance Safety Rules

## 1. Absolute Clinical Safety Prohibitions (Zero Exceptions)
* **NEVER Provide Medical Advice:** The platform must never evaluate, diagnose, triage, or provide treatment guidance for any clinical symptom or medical condition.
* **NEVER Interpret Clinical Data:** The system must never interpret laboratory results, imaging reports, vital signs, or prescription instructions.
* **Emergency Routing Protocol:** If inbound text contains emergency indicators (e.g., "chest pain," "shortness of breath," "suicide," "overdose," "bleeding"), bypass all automated workflows, flag the record as Tier 0 Emergency, and display the emergency escalation notice: *"If you are experiencing a medical emergency, please call 911 or visit the nearest emergency room immediately."*

## 2. Regulatory & Legal Representation Rules
* **No FDA Clearance Claims:** Never describe the software as an "FDA-cleared medical device" or as possessing clinical decision support (CDS) authorization.
* **No Guarantee of Legal Immunity:** Never state that utilizing our software guarantees regulatory compliance or audit immunity under HIPAA, HITECH, or state privacy laws.
* **Accurate Metric Statements:** Never quote patient activation rates exceeding 85% without attributing the metric to specific partner case studies.

## 3. Commercial & Competitive Ethics
* **No Direct Disparagement:** Never make unverified derogatory claims regarding competitors. Frame comparisons purely around architectural models: modern SMS-first workflows vs legacy patient portals.
* **Honest Technical Boundaries:** Never claim off-the-shelf integration with an EHR platform without verifying that integration status against internal documentation.
```

### 4. `context/competitors.md`

```markdown
# Competitive Battlecards & Positioning Strategy

## 1. Competitor HealthPlatform (Legacy Portal Incumbent)
* **Market Perception:** Established legacy portal vendor with broad health system distribution; viewed as complex and unintuitive.
* **Where They Win:** Long-term enterprise relationships with CIOs; bundled software pricing with legacy EHR agreements.
* **Where We Win:** Frictionless patient adoption. Their average mobile completion rate hovers at 35–45%; our SMS pathways achieve 75–85%.
* **Two Strategic Trap Questions to Seed with Buyers:**
  1. "What percentage of your patients actually complete digital registration before their appointment without calling your front desk for technical support?"
  2. "How many clicks does your current portal require for an elderly patient to upload an insurance card on a smartphone?"

## 2. FastIntake Inc (Lightweight Point Solution)
* **Market Perception:** Nimble digital intake forms tool; easy to set up for single-site clinics.
* **Where They Win:** Lower entry cost; self-serve clinic onboarding.
* **Where We Win:** True bi-directional enterprise EHR integration and end-to-end HIPAA compliance architecture. FastIntake typically requires manual PDF downloading by front desk staff.
* **Two Strategic Trap Questions to Seed with Buyers:**
  1. "Does your intake system write discrete data fields back into your EHR schedules, or is your staff manually transcribing data from PDFs?"
  2. "Does your current solution provide partner-level analytics to identify operational bottlenecks across individual clinic locations?"
```

---

[Previous: 03 — Core Workflows & System Interactions](03-core-workflows-and-interactions.md) | [Back to README](../README.md) | [Next: 05 — Team UX & Slack Controls](05-team-ux-and-slack-controls.md)
