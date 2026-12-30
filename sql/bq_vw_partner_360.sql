-- BigQuery Dataset 2: brain_views (Master Consolidated Partner 360 View)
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
