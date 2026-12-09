-- B2B2C partner roll-up, one row per partner organization.
-- Patients and app_events are aggregated separately, for the same fan-out reason as vw_provider_metrics.
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE VIEW analytics.vw_partner_metrics AS
WITH patient_stats AS (
    SELECT
        partner_id,
        COUNT(*) AS patients,
        COUNT(*) FILTER (WHERE last_active_at >= NOW() - INTERVAL '30 days') AS active_patients_30d,
        COUNT(*) FILTER (WHERE onboarding_completed) AS activated
    FROM public.patients
    WHERE partner_id IS NOT NULL
    GROUP BY partner_id
),

error_stats AS (
    SELECT
        partner_id,
        COUNT(*) AS app_errors_7d
    FROM public.app_events
    WHERE severity = 'ERROR' AND created_at >= NOW() - INTERVAL '7 days'
    GROUP BY partner_id
)

SELECT
    o.partner_id,
    o.partner_domain,
    o.partner_name,
    o.onboarding_status,
    CASE WHEN ps.patients >= 5 THEN ps.active_patients_30d END AS active_patients_30d,
    CASE
        WHEN ps.patients >= 5 THEN ROUND(100.0 * ps.activated / ps.patients, 1)
    END AS patient_activation_pct,
    COALESCE(es.app_errors_7d, 0) AS app_errors_7d
FROM public.organizations AS o
LEFT JOIN patient_stats AS ps ON o.partner_id = ps.partner_id
LEFT JOIN error_stats AS es ON o.partner_id = es.partner_id;
