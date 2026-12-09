-- The Monday digest reads these three views. Every count and change is computed here, never by the model.
CREATE OR REPLACE VIEW brain_views.vw_weekly_ticket_themes AS
SELECT
    ticket_type,
    theme_tag,
    COUNTIF(created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)) AS tickets_7d,
    COUNTIF(created_at < TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)) AS tickets_prior_7d,
    ROUND(
        100 * SAFE_DIVIDE(
            COUNTIF(created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY))
            - COUNTIF(created_at < TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)),
            COUNTIF(created_at < TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY))
        )
    ) AS change_pct,
    ARRAY_AGG(DISTINCT state_code IGNORE NULLS LIMIT 5) AS states
FROM brain_views.vw_tickets_latest
WHERE created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 14 DAY) AND theme_tag IS NOT NULL
GROUP BY ticket_type, theme_tag
-- The same floor of 5 as the patient cohorts, so one person's ticket never becomes a theme.
HAVING COUNTIF(created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)) >= 5;

CREATE OR REPLACE VIEW brain_views.vw_weekly_call_signals AS
WITH recent_calls AS (
    SELECT
        call_id,
        objections_array,
        competitors_array
    FROM raw_clean.calls_clean
    WHERE called_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY) AND call_type != 'CX'
)

SELECT
    'OBJECTION' AS signal_type,
    LOWER(objection) AS signal,
    COUNT(DISTINCT call_id) AS calls_7d
FROM recent_calls, UNNEST(objections_array) AS objection
GROUP BY signal
UNION ALL
SELECT
    'COMPETITOR' AS signal_type,
    LOWER(competitor) AS signal,
    COUNT(DISTINCT call_id) AS calls_7d
FROM recent_calls, UNNEST(competitors_array) AS competitor
GROUP BY signal;

-- The audit log has one row per event, so take the latest status of each asset before counting.
CREATE OR REPLACE VIEW brain_views.vw_weekly_brain_health AS
WITH assets AS (
    SELECT
        asset_id,
        ARRAY_AGG(human_gate_status ORDER BY created_at DESC LIMIT 1)[OFFSET(0)] AS latest_status,
        LOGICAL_OR(NOT outbound_dlp_pass) AS outbound_blocked,
        LOGICAL_OR(feedback_vote = 'FLAG_ISSUE') AS flagged
    FROM raw_clean.asset_audit_log
    WHERE created_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
    GROUP BY asset_id
)

SELECT
    COUNT(*) AS assets_7d,
    COUNTIF(outbound_blocked) AS outbound_blocks_7d,
    COUNTIF(flagged) AS flagged_7d,
    COUNTIF(latest_status = 'APPROVED') AS approved_7d,
    COUNTIF(latest_status = 'REJECTED') AS rejected_7d
FROM assets;
