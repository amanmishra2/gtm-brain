-- BigQuery Dataset 1: raw_clean (zero raw PHI)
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
