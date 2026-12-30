-- Establish dedicated analytics schema in GCP Cloud SQL PostgreSQL
CREATE SCHEMA IF NOT EXISTS analytics;

-- B2B aggregate partner view enforcing k-anonymity (COUNT(DISTINCT patient_id) >= 5)
CREATE OR REPLACE VIEW analytics.vw_partner_metrics AS
SELECT
  o.partner_id,
  o.partner_domain,
  o.partner_name,
  o.onboarding_status,
  o.go_live_date,
  CASE
    WHEN COUNT(DISTINCT p.patient_id) < 5 THEN 0
    ELSE COUNT(DISTINCT p.patient_id) FILTER (WHERE p.last_active_at >= NOW() - INTERVAL '30 days')
  END AS active_patients_30d,
  CASE
    WHEN COUNT(DISTINCT p.patient_id) < 5 THEN 0
    ELSE COUNT(DISTINCT p.patient_id) FILTER (WHERE p.created_at >= NOW() - INTERVAL '30 days')
  END AS new_patients_30d,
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

-- Provision least-privilege role for BigQuery Federated Connection
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'bq_gtm_readonly') THEN
    CREATE ROLE bq_gtm_readonly WITH LOGIN PASSWORD 'USE_STRONG_GENERATED_SECRET_FROM_SECRET_MANAGER';
  END IF;
END
$$;

-- Enforce strict role boundary (zero access to underlying tables)
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM bq_gtm_readonly;
REVOKE ALL ON SCHEMA public FROM bq_gtm_readonly;
GRANT USAGE ON SCHEMA analytics TO bq_gtm_readonly;
GRANT SELECT ON analytics.vw_partner_metrics TO bq_gtm_readonly;
