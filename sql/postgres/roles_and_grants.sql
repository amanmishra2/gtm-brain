-- Two least-privilege roles. Neither can read a table in the public schema. Run this file last.
--   bq_gtm_readonly : the BigQuery federated connection. Reads the three aggregate views.
--   gtm_lookup      : the Cloud Run service. Can only execute resolve_account().
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bq_gtm_readonly') THEN
        CREATE ROLE bq_gtm_readonly LOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gtm_lookup') THEN
        CREATE ROLE gtm_lookup LOGIN;
    END IF;
END
$$;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM bq_gtm_readonly, gtm_lookup;

GRANT USAGE ON SCHEMA analytics TO bq_gtm_readonly, gtm_lookup;

GRANT SELECT ON analytics.vw_provider_metrics TO bq_gtm_readonly;
GRANT SELECT ON analytics.vw_patient_cohort_metrics TO bq_gtm_readonly;
GRANT SELECT ON analytics.vw_partner_metrics TO bq_gtm_readonly;

-- Postgres lets every role execute a new function by default, so take that away first.
REVOKE ALL ON FUNCTION analytics.resolve_account(text[], text[], text) FROM public;
GRANT EXECUTE ON FUNCTION analytics.resolve_account(text[], text[], text) TO gtm_lookup;
