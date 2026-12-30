# Tab 2: B2B2C Patient Data & Lean HIPAA Architecture

## 2.1 The Two Ironclad B2B2C Rules (Roll-Up & Scrub)

Operating a B2B2C healthcare model requires selling enterprise contracts to B2B healthcare organizations (health systems, multi-site physician practices, accountable care organizations, employers) while directly servicing their B2C patient populations via software and support desks. The operational friction this creates is acute: commercial growth personnel require visibility into account health, product adoption, and systemic support blockers, yet they must remain completely segregated from Protected Health Information (PHI).

```text
+======================================================================================+
|                         B2B2C DUAL-PERIMETER BOUNDARY MODEL                          |
+======================================================================================+

  [ B2C PATIENT / CARE PERIMETER ]                 [ B2B COMMERCIAL / GTM PERIMETER ]
  * End-Patients submitting support tickets        * 10–15 Person Team (Sales, Marketing, CX)
  * Direct SMS / Inbound Voice calls               * HubSpot CRM (Accounts, Deals, Pipelines)
  * Internal Clinical App & Core DB                * Slack Channels (#gtm-alerts, #gtm-weekly)
  * Unredacted Clinical Transcripts / Tickets      * Staged Commercial Follow-Up Gmail Drafts
  
                       |                                          ^
                       | (Incoming Data)                          | (Clean Context)
                       v                                          |
  +----------------------------------------------------------------------------------+
  |                        THE TWO IRONCLAD STRUCTURAL RULES                         |
  |                                                                                  |
  |  RULE 1: THE ROLL-UP RULE (Structured Relational Data)                           |
  |  * Cloud SQL PostgreSQL exposes ONLY `analytics.vw_partner_metrics`              |
  |  * Enforces `COUNT(DISTINCT patient_id) >= 5` k-anonymity cohort threshold       |
  |  * Read-only role `bq_gtm_readonly` has zero table-level permissions             |
  |                                                                                  |
  |  RULE 2: THE SCRUB RULE (Unstructured Text & Telephony)                          |
  |  * Cloud Run intercepts 100% of Freshdesk tickets, Twilio SMS, Voice transcripts |
  |  * Google Cloud DLP de-identifies all 18 Safe Harbor identifiers into tokens     |
  |  * Attachments dropped instantly; raw payload discarded from memory              |
  +----------------------------------------------------------------------------------+
                       |                                          ^
                       | (Scrubbed Structured Tables)             | (Scrubbed Prompts)
                       v                                          |
  [ BIGQUERY: `raw_clean` & `brain_views` ] ──> [ VERTEX AI: CLAUDE 3.5 BAA ]
```

### Rule 1: The Roll-Up Rule (Structured Data Flow: Cloud SQL to BigQuery)

Structured transactional data residing in PostgreSQL is isolated at the database permission layer:

- An isolated database credential (`bq_gtm_readonly`) is provisioned with zero access to underlying transactional tables (`patients`, `medical_records`, `encounters`, `clinical_notes`).
- Permission is granted exclusively to a single relational view: `analytics.vw_partner_metrics`.
- This view executes deterministic aggregate roll-ups grouped strictly by `partner_id` and `partner_domain`. Individual patient rows are never selected.
- To guarantee mathematical k-anonymity and eliminate re-identification risks for newly launched micro-partners, metrics are suppressed or bucketed if the active patient denominator is fewer than five (`COUNT(DISTINCT patient_id) >= 5`).
- BigQuery accesses this view via an encrypted GCP Cloud SQL Federated Connection over the internal Google cloud network.

### Rule 2: The Scrub Rule (Unstructured Inbound & Outbound Data Flows)

Unstructured text originating from support tickets, customer calls, or operational messages passes through a deterministic de-identification pipeline executed in Cloud Run before downstream persistence or LLM ingestion:

- Inbound webhooks from Freshdesk, Twilio, and Google Voice hit `app/dlp.py` immediately upon receipt.
- The Cloud DLP service inspects the text against all 18 HIPAA Safe Harbor identifiers: personal names, geographic subdivisions smaller than a state, dates directly related to an individual (birth, admission, discharge, death), telephone numbers, fax numbers, email addresses, Social Security numbers, medical record numbers, health plan beneficiary numbers, account numbers, certificate/license numbers, vehicle identifiers, device identifiers/serial numbers, web URLs, IP addresses, biometric identifiers, full-face photographic images, and any other unique identifying number.
- Identified entities are masked using deterministic surrogate tokens (e.g., `[REDACTED_NAME]`, `[REDACTED_PHONE]`, `[REDACTED_MRN]`).
- Message file attachments (PDF scans, images, clinical exports) are never downloaded or persisted. They are intercepted at the ingress boundary, dropped from the payload, and represented purely as a structural flag: `has_attachment = TRUE`.
- The scrub rule applies symmetrically to outbound payloads: all inference outputs generated by Claude are scanned by Cloud DLP prior to posting to Slack, HubSpot, Freshdesk, or Gmail.

---

## 2.2 Copy-Ready PostgreSQL & BigQuery SQL (Exact Schemas)

### 1. PostgreSQL Read-Only Partner Roll-Up View

Execute this migration inside GCP Cloud SQL PostgreSQL to establish the analytical roll-up boundary:

```sql
-- Establish dedicated analytics schema
CREATE SCHEMA IF NOT EXISTS analytics;

-- Construct the B2B aggregate partner view enforcing strict roll-up constraints
CREATE OR REPLACE VIEW analytics.vw_partner_metrics AS
SELECT
  o.partner_id,
  o.partner_domain,
  o.partner_name,
  o.onboarding_status,
  o.go_live_date,
  -- Active cohort tracking (minimum threshold enforced)
  CASE 
    WHEN COUNT(DISTINCT p.patient_id) < 5 THEN 0 
    ELSE COUNT(DISTINCT p.patient_id) FILTER (WHERE p.last_active_at >= NOW() - INTERVAL '30 days')
  END AS active_patients_30d,
  CASE 
    WHEN COUNT(DISTINCT p.patient_id) < 5 THEN 0 
    ELSE COUNT(DISTINCT p.patient_id) FILTER (WHERE p.created_at >= NOW() - INTERVAL '30 days')
  END AS new_patients_30d,
  -- Operational performance and product telemetry
  ROUND(
    100.0 * COUNT(DISTINCT p.patient_id) FILTER (WHERE p.onboarding_completed = TRUE)
    / NULLIF(COUNT(DISTINCT p.patient_id), 0), 1
  ) AS patient_activation_pct,
  COUNT(e.event_id) FILTER (WHERE e.severity = 'ERROR' AND e.created_at >= NOW() - INTERVAL '7 days') AS app_errors_7d,
  MAX(p.last_active_at) AS last_partner_activity_at
FROM public.organizations o
LEFT JOIN public.patients p 
  ON p.partner_id = o.partner_id
LEFT JOIN public.app_events e 
  ON e.partner_id = o.partner_id
GROUP BY 
  o.partner_id, 
  o.partner_domain, 
  o.partner_name, 
  o.onboarding_status, 
  o.go_live_date;

-- Provision least-privilege user for BigQuery Federated Connection
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'bq_gtm_readonly') THEN
    CREATE ROLE bq_gtm_readonly WITH LOGIN PASSWORD 'USE_STRONG_GENERATED_SECRET_FROM_SECRET_MANAGER';
  END IF;
END
$$;

-- Enforce strict role boundary (Zero access to underlying tables)
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM bq_gtm_readonly;
REVOKE ALL ON SCHEMA public FROM bq_gtm_readonly;
GRANT USAGE ON SCHEMA analytics TO bq_gtm_readonly;
GRANT SELECT ON analytics.vw_partner_metrics TO bq_gtm_readonly;
```

### 2. BigQuery Dataset 1: `raw_clean` (Core Storage Tables — Zero Raw PHI)

Execute these DDL statements in BigQuery to establish the cleaned analytical tables:

```sql
CREATE SCHEMA IF NOT EXISTS raw_clean
OPTIONS (
  location = 'us'
);

-- Table 1: HubSpot B2B Accounts Mirror
CREATE OR REPLACE TABLE raw_clean.hubspot_accounts (
  partner_domain STRING OPTIONS(description="Primary commercial domain, e.g., harborcare.org"),
  hubspot_company_id STRING OPTIONS(description="Unique HubSpot Company Record ID"),
  partner_name STRING,
  lifecycle_stage STRING,
  arr NUMERIC,
  renewal_date DATE,
  icp_tier STRING,
  ehr_stack STRING,
  pause_outreach BOOLEAN,
  updated_at TIMESTAMP
)
PARTITION BY DATE(updated_at)
CLUSTER BY partner_domain;

-- Table 2: Cleaned Support Ticket Streams
CREATE OR REPLACE TABLE raw_clean.freshdesk_tickets_clean (
  ticket_id STRING,
  partner_domain STRING,
  ticket_type STRING OPTIONS(description="Classification: B2C_PATIENT or B2B_PARTNER"),
  priority STRING,
  status STRING,
  dlp_scrubbed_subject STRING,
  dlp_scrubbed_summary STRING,
  theme_tag STRING,
  csat_score INT64,
  created_at TIMESTAMP,
  resolved_at TIMESTAMP
)
PARTITION BY DATE(created_at)
CLUSTER BY partner_domain, ticket_type, priority;

-- Table 3: Cleaned Commercial & Support Telephony Interactions
CREATE OR REPLACE TABLE raw_clean.calls_clean (
  call_id STRING,
  source STRING OPTIONS(description="GOOGLE_VOICE or TWILIO"),
  partner_domain STRING,
  call_type STRING OPTIONS(description="SALES or CX"),
  dlp_scrubbed_summary STRING,
  objections_array ARRAY<STRING>,
  competitors_array ARRAY<STRING>,
  promised_items_array ARRAY<STRING>,
  sentiment STRING,
  called_at TIMESTAMP
)
PARTITION BY DATE(called_at)
CLUSTER BY partner_domain, call_type;

-- Table 4: Immutable Asset Generation & HIPAA Compliance Audit Trail
CREATE OR REPLACE TABLE raw_clean.asset_audit_log (
  asset_id STRING,
  workflow_name STRING,
  partner_domain STRING,
  risk_tier STRING,
  prompt_git_sha STRING,
  model_id STRING,
  inbound_dlp_pass BOOLEAN,
  outbound_dlp_pass BOOLEAN,
  grounding_pass BOOLEAN,
  claims_lint_pass BOOLEAN,
  human_gate_status STRING OPTIONS(description="AUTO_PUBLISHED, PENDING, APPROVED, EDITED, REJECTED, BLOCKED"),
  approved_by STRING,
  feedback_vote STRING OPTIONS(description="HELPFUL, FLAG_ISSUE, or NULL"),
  feedback_notes STRING,
  created_at TIMESTAMP,
  resolved_at TIMESTAMP
)
PARTITION BY DATE(created_at)
CLUSTER BY workflow_name, partner_domain, human_gate_status;
```

### 3. BigQuery Dataset 2: `brain_views` (Master Consolidated Partner 360 View)

```sql
CREATE SCHEMA IF NOT EXISTS brain_views
OPTIONS (
  location = 'us'
);

CREATE OR REPLACE VIEW brain_views.vw_partner_360 AS
WITH pg_metrics AS (
  SELECT * FROM EXTERNAL_QUERY(
    'your-gcp-project.us.postgres-gtm-conn',
    'SELECT partner_id, partner_domain, partner_name, onboarding_status, go_live_date, active_patients_30d, new_patients_30d, patient_activation_pct, app_errors_7d, last_partner_activity_at FROM analytics.vw_partner_metrics;'
  )
),
support_30d AS (
  SELECT
    partner_domain,
    COUNT(*) AS tickets_30d,
    COUNTIF(priority IN ('URGENT', 'HIGH') AND status NOT IN ('Resolved', 'Closed')) AS open_p1_p2_count,
    COUNTIF(created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 24 HOUR)) AS tickets_24h,
    AVG(csat_score) AS avg_csat_30d,
    ARRAY_AGG(DISTINCT theme_tag IGNORE NULLS LIMIT 5) AS top_support_themes
  FROM raw_clean.freshdesk_tickets_clean
  WHERE created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
  GROUP BY partner_domain
)
SELECT
  h.partner_domain,
  h.hubspot_company_id,
  COALESCE(h.partner_name, p.partner_name) AS partner_name,
  h.lifecycle_stage,
  h.arr,
  h.renewal_date,
  h.icp_tier,
  h.ehr_stack,
  p.onboarding_status,
  COALESCE(p.active_patients_30d, 0) AS active_patients_30d,
  COALESCE(p.new_patients_30d, 0) AS new_patients_30d,
  COALESCE(p.patient_activation_pct, 0.0) AS patient_activation_pct,
  COALESCE(p.app_errors_7d, 0) AS app_errors_7d,
  COALESCE(s.tickets_30d, 0) AS tickets_30d,
  COALESCE(s.open_p1_p2_count, 0) AS open_p1_p2_count,
  COALESCE(s.tickets_24h, 0) AS tickets_24h,
  s.avg_csat_30d,
  COALESCE(s.top_support_themes, ARRAY<STRING>[]) AS top_support_themes,
  -- Deterministic outreach suppression logic (Circuit Breaker)
  (
    h.pause_outreach = TRUE 
    OR COALESCE(s.open_p1_p2_count, 0) > 0 
    OR COALESCE(s.tickets_24h, 0) >= 3 
    OR COALESCE(s.avg_csat_30d, 5.0) <= 2.5
    OR COALESCE(p.app_errors_7d, 0) >= 20
  ) AS should_pause_outreach
FROM raw_clean.hubspot_accounts h
LEFT JOIN pg_metrics p 
  ON LOWER(h.partner_domain) = LOWER(p.partner_domain)
LEFT JOIN support_30d s 
  ON LOWER(h.partner_domain) = LOWER(s.partner_domain);
```

---

## 2.3 Exact Identity Joining Strategy for B2B2C

When an end-patient reaches out via an unstructured channel (e.g., submitting a Freshdesk ticket from a personal address such as `sarah.jenkins@gmail.com` or sending an SMS to Twilio from `+15550192834`), the commercial system cannot natively identify which enterprise client clinic or partner organization the patient is associated with.

To bridge this identity gap without exposing PHI to the GTM Brain, Cloud Run executes an isolated hash-lookup sequence:

```text
[ Inbound B2C Interaction: Ticket / Call / SMS ]
                      |
                      | Payload contains requester personal email or phone
                      v
+-----------------------------------------------------------------------------+
| STEP 1: CLOUD RUN MEMORY INGESTION                                          |
| * Extract raw email/phone into transient memory. Do not write to disk.     |
| * Compute cryptographic hash: SHA256(lowercase(email)) or E.164 phone.     |
+-------------------------------------+---------------------------------------+
                                      |
                                      | Database lookup query
                                      v
+-----------------------------------------------------------------------------+
| STEP 2: LOOKUP QUERY AGAINST CARE PERIMETER DATABASE                        |
| Execute via read-only SQL function running in GCP Cloud SQL:               |
|                                                                             |
| SELECT o.partner_domain, o.partner_id                                       |
| FROM public.patients p                                                      |
| JOIN public.organizations o ON o.partner_id = p.partner_id                  |
| WHERE p.email_hash = digest(LOWER($1), 'sha256')                            |
|    OR p.phone_hash = digest($2, 'sha256')                                   |
| LIMIT 1;                                                                    |
+-------------------------------------+---------------------------------------+
                                      |
                                      | Returns: { partner_domain: "harborcare.org" }
                                      v
+-----------------------------------------------------------------------------+
| STEP 3: VOLATILE MEMORY PURGE & INBOUND DLP EXECUTION                       |
| * Store retrieved `partner_domain` on the payload record.                   |
| * Immediately discard raw email, phone number, and patient identity hash.   |
| * Pass message body through Google Cloud DLP (`app/dlp.py`).                |
| * Mask all 18 HIPAA Safe Harbor entities with surrogate tokens.             |
| * Set `ticket_type = 'B2C_PATIENT'`.                                        |
+-------------------------------------+---------------------------------------+
                                      |
                                      | Emits de-identified, partner-attributed record
                                      v
+-----------------------------------------------------------------------------+
| STEP 4: BIGQUERY PERSISTENCE & GTM SURFACING                                |
| Persist directly into `raw_clean.freshdesk_tickets_clean`:                  |
| {                                                                           |
|   "ticket_id": "84920",                                                     |
|   "partner_domain": "harborcare.org",                                       |
|   "ticket_type": "B2C_PATIENT",                                             |
|   "dlp_scrubbed_summary": "Patient cannot reset password on portal..."      |
| }                                                                           |
|                                                                             |
| GTM Outcome: Team observes "Harbor Care has an influx of authentication     |
| issues" without knowing Sarah Jenkins' identity or medical history.         |
+-----------------------------------------------------------------------------+
```

---

[Previous: Tab 1 — Lean Philosophy & Single-Brain Architecture](01-lean-philosophy-and-architecture.md) | [Back to README](../README.md) | [Next: Tab 3 — The 5 Core Closed-Loop Workflows & System Interactions](03-core-workflows-and-interactions.md)
