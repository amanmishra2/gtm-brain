-- Patient demand by state, specialty and payment type over the last 7 days.
-- Cohorts under 5 patients return NULL, not 0: a suppressed cohort is unknown demand, not zero demand.
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE VIEW analytics.vw_patient_cohort_metrics AS
WITH cohorts AS (
    SELECT
        state_code,
        primary_specialty,
        payment_type, -- 'CASH_PAY' or 'OUT_OF_NETWORK' (patient plans to claim a superbill)
        COUNT(DISTINCT patient_id) AS patients,
        COUNT(DISTINCT patient_id) FILTER (WHERE first_session_booked) AS booked,
        COUNT(DISTINCT patient_id) FILTER (WHERE matched_provider_id IS NULL) AS unmatched,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY hours_to_first_session) AS median_hours
    FROM public.patient_intakes
    WHERE created_at >= NOW() - INTERVAL '7 days'
    GROUP BY state_code, primary_specialty, payment_type
)

SELECT
    state_code,
    primary_specialty,
    payment_type,
    CASE WHEN patients >= 5 THEN patients END AS intake_starts_7d,
    CASE WHEN patients >= 5 THEN ROUND(100.0 * booked / patients, 1) END AS booked_conversion_pct_7d,
    CASE WHEN patients >= 5 THEN median_hours END AS median_hours_to_first_session_7d,
    CASE WHEN patients >= 5 THEN unmatched END AS unmatched_patients_7d
FROM cohorts;
