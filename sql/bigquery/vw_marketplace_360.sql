-- brain_views: joins the HubSpot mirror, scrubbed tickets and the live Cloud SQL aggregates.
-- ${PG_CONNECTION} is the BigQuery connection to Cloud SQL, for example my-project.us.postgres-gtm.
-- Render it with envsubst before running (see sql/README.md).
CREATE SCHEMA IF NOT EXISTS brain_views OPTIONS (location = 'us');

-- Latest row per account and per ticket, because the service only appends.
CREATE OR REPLACE VIEW brain_views.vw_accounts_latest AS
SELECT *
FROM raw_clean.hubspot_accounts
WHERE TRUE
QUALIFY ROW_NUMBER() OVER (PARTITION BY LOWER(account_key) ORDER BY updated_at DESC) = 1;

-- A status update carries no theme, type or rating, so those three columns keep their last known value.
-- The earliest created_at wins, so an update without a date cannot make an old ticket look new.
CREATE OR REPLACE VIEW brain_views.vw_tickets_latest AS
SELECT
    * REPLACE (
        LAST_VALUE(ticket_type IGNORE NULLS) OVER ticket_history AS ticket_type,
        LAST_VALUE(theme_tag IGNORE NULLS) OVER ticket_history AS theme_tag,
        LAST_VALUE(csat_score IGNORE NULLS) OVER ticket_history AS csat_score,
        MIN(created_at) OVER ticket_history AS created_at
    )
FROM raw_clean.freshdesk_tickets_clean
WHERE TRUE
QUALIFY ROW_NUMBER() OVER (PARTITION BY ticket_id ORDER BY updated_at DESC) = 1
WINDOW ticket_history AS (
    PARTITION BY ticket_id ORDER BY updated_at
    ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
);

CREATE OR REPLACE VIEW brain_views.vw_support_30d AS
SELECT
    LOWER(account_key) AS account_key,
    COUNT(*) AS tickets_30d,
    COUNTIF(priority = 'URGENT' AND status NOT IN ('Resolved', 'Closed')) AS open_p1_count,
    COUNTIF(created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 24 HOUR)) AS tickets_24h,
    ROUND(AVG(csat_score), 1) AS avg_csat_30d,
    ARRAY_AGG(DISTINCT theme_tag IGNORE NULLS LIMIT 5) AS top_support_themes
FROM brain_views.vw_tickets_latest
WHERE created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
GROUP BY LOWER(account_key);

-- One row per account of either type. The circuit breaker and the nightly HubSpot sync read this view.
CREATE OR REPLACE VIEW brain_views.vw_marketplace_360 AS
WITH pg_metrics AS (
    SELECT
        LOWER(provider_email) AS account_key,
        active_patients_30d,
        app_errors_7d
    FROM
        EXTERNAL_QUERY(
            '${PG_CONNECTION}',
            'SELECT provider_email, active_patients_30d, app_errors_7d FROM analytics.vw_provider_metrics'
        )
    UNION ALL
    SELECT
        LOWER(partner_domain) AS account_key,
        active_patients_30d,
        app_errors_7d
    FROM EXTERNAL_QUERY(
        '${PG_CONNECTION}',
        'SELECT partner_domain, active_patients_30d, app_errors_7d FROM analytics.vw_partner_metrics'
    )
)

SELECT
    a.account_key,
    a.account_type,
    a.hubspot_record_id,
    a.freshdesk_company_id,
    a.display_name,
    a.owner_email,
    a.owner_slack_id,
    a.lifecycle_stage,
    a.icp_tier,
    a.competitor,
    COALESCE(a.pause_outreach, FALSE) AS pause_outreach,
    m.active_patients_30d,
    s.avg_csat_30d,
    COALESCE(m.app_errors_7d, 0) AS app_errors_7d,
    COALESCE(s.tickets_30d, 0) AS tickets_30d,
    COALESCE(s.tickets_24h, 0) AS tickets_24h,
    COALESCE(s.open_p1_count, 0) AS open_p1_count,
    COALESCE(s.top_support_themes, ARRAY<STRING>[]) AS top_support_themes,
    -- Same thresholds as app/workflows.py. COALESCE keeps a NULL flag from making the whole test NULL.
    (
        COALESCE(a.pause_outreach, FALSE)
        OR COALESCE(s.open_p1_count, 0) > 0
        OR COALESCE(s.tickets_24h, 0) >= 3
        OR COALESCE(s.avg_csat_30d, 5.0) <= 2.5
    ) AS should_pause_outreach
FROM brain_views.vw_accounts_latest AS a
LEFT JOIN pg_metrics AS m ON LOWER(a.account_key) = m.account_key
LEFT JOIN brain_views.vw_support_30d AS s ON LOWER(a.account_key) = s.account_key;

-- Therapist accounts with their utilization columns. Pre-call briefs and ticket triage read this view.
CREATE OR REPLACE VIEW brain_views.vw_provider_360 AS
SELECT
    m.*,
    p.license_type,
    p.licensed_states,
    p.specialties,
    p.onboarding_status,
    p.go_live_date,
    p.weekly_open_slots,
    p.completed_sessions_30d,
    p.calendar_fill_rate_pct_30d,
    p.provider_late_cancel_pct_30d,
    p.patient_rematch_pct_90d
FROM brain_views.vw_marketplace_360 AS m
LEFT JOIN EXTERNAL_QUERY(
    '${PG_CONNECTION}',
    'SELECT * FROM analytics.vw_provider_metrics'
) AS p ON LOWER(m.account_key) = LOWER(p.provider_email)
WHERE m.account_type = 'THERAPIST_SUPPLY';

-- Supply and demand by state and specialty. Cohorts under 5 patients arrive as NULL.
CREATE OR REPLACE VIEW brain_views.vw_liquidity_pulse AS
SELECT *
FROM EXTERNAL_QUERY(
    '${PG_CONNECTION}',
    'SELECT * FROM analytics.vw_patient_cohort_metrics'
);
