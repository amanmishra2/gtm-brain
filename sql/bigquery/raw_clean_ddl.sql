-- raw_clean: scrubbed signals, account mirror and the audit log.
-- Tables use IF NOT EXISTS, never CREATE OR REPLACE, so a redeploy cannot wipe the audit log.
-- The service only appends. A changed account, ticket or approval is a new row, and readers take the latest one.
CREATE SCHEMA IF NOT EXISTS raw_clean OPTIONS (location = 'us');

-- 1. HubSpot account mirror: therapists and partners.
CREATE TABLE IF NOT EXISTS raw_clean.hubspot_accounts (
    account_key STRING OPTIONS (description = 'provider_email or partner_domain, lower case'),
    account_type STRING OPTIONS (description = 'THERAPIST_SUPPLY or B2B_PARTNER'),
    hubspot_record_id STRING,
    display_name STRING,
    owner_email STRING,
    owner_slack_id STRING,
    lifecycle_stage STRING,
    icp_tier STRING,
    competitor STRING,
    freshdesk_company_id STRING,
    pause_outreach BOOL,
    updated_at TIMESTAMP
)
PARTITION BY DATE(updated_at)
CLUSTER BY account_type, account_key;

-- 2. Freshdesk tickets after the inbound DLP scrub.
CREATE TABLE IF NOT EXISTS raw_clean.freshdesk_tickets_clean (
    ticket_id STRING,
    account_key STRING OPTIONS (description = 'From the keyed-hash lookup, or unmapped'),
    ticket_type STRING OPTIONS (description = 'B2C_PATIENT, THERAPIST_SUPPLY or B2B_PARTNER'),
    state_code STRING,
    priority STRING,
    status STRING,
    dlp_scrubbed_subject STRING,
    dlp_scrubbed_body STRING,
    theme_tag STRING,
    csat_score INT64,
    has_attachment BOOL,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
)
PARTITION BY DATE(created_at)
CLUSTER BY ticket_type, account_key, priority;

-- 3. Calls after the inbound DLP scrub. Summaries only, never transcripts.
CREATE TABLE IF NOT EXISTS raw_clean.calls_clean (
    call_id STRING,
    source STRING OPTIONS (description = 'GOOGLE_VOICE or TWILIO'),
    account_key STRING,
    call_type STRING OPTIONS (description = 'THERAPIST_RECRUITING, ONBOARDING, RETENTION, PARTNER_SALES or CX'),
    owner_email STRING,
    dlp_scrubbed_summary STRING,
    objections_array ARRAY<STRING>,
    competitors_array ARRAY<STRING>,
    feature_requests_array ARRAY<STRING>,
    promised_items_array ARRAY<STRING>,
    called_at TIMESTAMP
)
PARTITION BY DATE(called_at)
CLUSTER BY call_type, account_key;

-- 4. Win, loss and churn reasons. Loaded from the HubSpot and Freshdesk dropdowns, not written by the service.
CREATE TABLE IF NOT EXISTS raw_clean.win_loss_churn_log (
    event_id STRING,
    side STRING OPTIONS (description = 'SUPPLY_THERAPIST or DEMAND_PATIENT_COHORT'),
    account_key STRING OPTIONS (description = 'provider_email for supply, state_specialty for demand'),
    outcome_type STRING OPTIONS (description = 'WON, CLOSED_LOST, CHURNED, DROP_OFF or REMATCH'),
    reason_code STRING OPTIONS (description = 'A code from market_memory/win_loss_and_churn_taxonomy.md'),
    competitor_name STRING,
    recorded_at TIMESTAMP
)
PARTITION BY DATE(recorded_at)
CLUSTER BY side, outcome_type, reason_code;

-- 5. One audit row per generated asset, block, approval or feedback click.
CREATE TABLE IF NOT EXISTS raw_clean.asset_audit_log (
    asset_id STRING,
    workflow_name STRING,
    account_key STRING,
    risk_tier STRING,
    prompt_git_sha STRING,
    model_id STRING,
    inbound_dlp_pass BOOL,
    outbound_dlp_pass BOOL,
    grounding_pass BOOL,
    claims_lint_pass BOOL,
    human_gate_status STRING OPTIONS (
        description = 'AUTO_PUBLISHED, DRAFT_STAGED, PENDING, APPROVED, REJECTED, BLOCKED or CRISIS_BYPASS'
    ),
    approved_by STRING,
    feedback_vote STRING OPTIONS (description = 'HELPFUL, FLAG_ISSUE or NULL'),
    created_at TIMESTAMP
)
PARTITION BY DATE(created_at)
CLUSTER BY workflow_name, human_gate_status;
