-- Therapist performance roll-up, one row per provider.
-- Each fact table is aggregated to one row per provider before the join. Joining sessions, rematches and
-- app_events directly multiplies the rows: 20 sessions x 3 rematches x 10 errors would count as 600 sessions.
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE VIEW analytics.vw_provider_metrics AS
WITH session_stats AS (
    SELECT
        provider_id,
        COUNT(*) FILTER (
            WHERE status = 'COMPLETED' AND scheduled_at >= NOW() - INTERVAL '30 days'
        ) AS completed_sessions_30d,
        COUNT(*) FILTER (
            WHERE status = 'PROVIDER_LATE_CANCEL' AND scheduled_at >= NOW() - INTERVAL '30 days'
        ) AS late_cancels_30d,
        COUNT(*) FILTER (
            WHERE scheduled_at >= NOW() - INTERVAL '30 days'
        ) AS total_sessions_30d,
        COUNT(DISTINCT patient_id) FILTER (
            WHERE status = 'COMPLETED' AND scheduled_at >= NOW() - INTERVAL '30 days'
        ) AS active_patients_30d,
        COUNT(DISTINCT patient_id) AS active_patients_90d
    FROM public.sessions
    -- The upper bound keeps sessions booked for next week out of the trailing windows.
    WHERE scheduled_at >= NOW() - INTERVAL '90 days' AND scheduled_at < NOW()
    GROUP BY provider_id
),

rematch_stats AS (
    SELECT
        previous_provider_id AS provider_id,
        COUNT(*) AS rematches_90d
    FROM public.rematches
    WHERE created_at >= NOW() - INTERVAL '90 days'
    GROUP BY previous_provider_id
),

error_stats AS (
    SELECT
        provider_id,
        COUNT(*) AS app_errors_7d
    FROM public.app_events
    WHERE severity = 'ERROR' AND created_at >= NOW() - INTERVAL '7 days'
    GROUP BY provider_id
)

SELECT
    pr.provider_id,
    pr.provider_email,
    pr.license_type,
    -- BigQuery federated queries fail on types they cannot map, so arrays cross the boundary as text.
    ARRAY_TO_STRING(pr.licensed_states, ',') AS licensed_states,
    ARRAY_TO_STRING(pr.specialties, ',') AS specialties,
    pr.onboarding_status,
    pr.go_live_date,
    pr.weekly_open_slots,
    COALESCE(ss.completed_sessions_30d, 0) AS completed_sessions_30d,
    -- 30 days is 30/7 weeks. Using 4 weeks would push a full calendar to 107%.
    ROUND(
        100.0 * COALESCE(ss.completed_sessions_30d, 0)
        / NULLIF(pr.weekly_open_slots * 30 / 7.0, 0), 1
    ) AS calendar_fill_rate_pct_30d,
    ROUND(
        100.0 * ss.late_cancels_30d / NULLIF(ss.total_sessions_30d, 0), 1
    ) AS provider_late_cancel_pct_30d,
    ROUND(
        100.0 * COALESCE(rs.rematches_90d, 0) / NULLIF(ss.active_patients_90d, 0), 1
    ) AS patient_rematch_pct_90d,
    -- Counts of 1 to 4 patients are suppressed as NULL. Zero stays zero.
    CASE
        WHEN COALESCE(ss.active_patients_30d, 0) BETWEEN 1 AND 4 THEN NULL
        ELSE COALESCE(ss.active_patients_30d, 0)
    END AS active_patients_30d,
    COALESCE(es.app_errors_7d, 0) AS app_errors_7d
FROM public.providers AS pr
LEFT JOIN session_stats AS ss ON pr.provider_id = ss.provider_id
LEFT JOIN rematch_stats AS rs ON pr.provider_id = rs.provider_id
LEFT JOIN error_stats AS es ON pr.provider_id = es.provider_id;
