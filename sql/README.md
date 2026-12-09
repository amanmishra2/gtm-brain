# SQL

Two databases and one boundary. Patient rows stay in Postgres (Cloud SQL). BigQuery sees only aggregates, read through three views, and text that has been through the DLP scrub.

| File | Creates |
|---|---|
| [`postgres/vw_provider_metrics.sql`](postgres/vw_provider_metrics.sql) | One row per therapist: sessions, fill rate, late cancels, rematches, app errors |
| [`postgres/vw_patient_cohort_metrics.sql`](postgres/vw_patient_cohort_metrics.sql) | Patient demand by state, specialty and payment type |
| [`postgres/vw_partner_metrics.sql`](postgres/vw_partner_metrics.sql) | One row per partner organization |
| [`postgres/resolve_account.sql`](postgres/resolve_account.sql) | The only way the service can ask who a requester belongs to |
| [`postgres/roles_and_grants.sql`](postgres/roles_and_grants.sql) | Two roles that each do one job |
| [`bigquery/raw_clean_ddl.sql`](bigquery/raw_clean_ddl.sql) | Five append-only tables, including the audit log |
| [`bigquery/vw_marketplace_360.sql`](bigquery/vw_marketplace_360.sql) | Accounts joined to tickets and live Postgres metrics |
| [`bigquery/vw_weekly_pulse.sql`](bigquery/vw_weekly_pulse.sql) | Counts and week-over-week changes for the Monday digest |

## The bug this replaced

The first version of `vw_provider_metrics` joined `sessions`, `rematches` and `app_events` to `providers` in one `SELECT` and then counted. Each join multiplies the rows. Run on Postgres with 20 sessions, 3 rematches and 10 errors, it returned 600 sessions and a fill rate of 1,500%.

Each table is now counted on its own, down to one row per therapist, before the join. [`tests/test_sql_views.py`](../tests/test_sql_views.py) loads those same row counts and expects 20 sessions, 3 rematches across 10 patients, and 10 errors. The partner view had the same bug and the same fix.

## What has been run

CI applies every Postgres file to a real Postgres 17 twice, then checks the values, the suppression of small groups, and what each role can and cannot read. The BigQuery files are linted with the BigQuery dialect of `sqlfluff`. They have not been run from this repo, because that needs a Google Cloud project.

## How a requester is matched to an account

A patient may write from a personal address. The service has to know which therapist or partner account that concerns, without learning who the patient is.

1. `app/lookup.py` normalizes the email or phone and computes HMAC-SHA256 with a secret key.
2. It passes the hash to `analytics.resolve_account()`, which returns an account key, an account type, a state and a specialty. The service's database role can run this function and cannot read a single table.
3. The raw email and phone are never written to a log, a row or a prompt.

An unkeyed hash would not protect anyone here. There are about 10 billion 10-digit phone numbers, so anyone holding a plain SHA-256 hash can try them all. An HMAC cannot be tested without the key.

Where the key lives and how it changes:

- It belongs in Secret Manager. Two identities need it: the `gtm-brain` service account, and the job on the care side that fills `email_hmac` and `phone_hmac`. Nobody who can query BigQuery should have it.
- To rotate, set `IDENTITY_HMAC_KEY` to the new key and `IDENTITY_HMAC_KEY_PREVIOUS` to the old one. The service then looks up both. Rehash the columns, then clear the previous key.

Scrubbed rows are not "de-identified" in the HIPAA Safe Harbor sense. A ticket ID still leads back to a patient for anyone with Freshdesk access. Treat `raw_clean` as pseudonymized data that stays under the Google Cloud BAA.

## Apply it

Postgres, in this order, as the database owner:

```bash
for f in vw_provider_metrics vw_patient_cohort_metrics vw_partner_metrics resolve_account roles_and_grants; do psql "$ADMIN_DSN" -v ON_ERROR_STOP=1 -f "sql/postgres/$f.sql"; done
```

BigQuery, after you create a [Cloud SQL connection](https://cloud.google.com/bigquery/docs/connect-to-sql) that logs in as `bq_gtm_readonly`. `PG_CONNECTION` looks like `my-project.us.postgres-gtm`.

```bash
for f in raw_clean_ddl vw_marketplace_360 vw_weekly_pulse; do envsubst '$PG_CONNECTION' < "sql/bigquery/$f.sql" | bq query --use_legacy_sql=false; done
```

Lint both dialects:

```bash
sqlfluff lint sql
```
