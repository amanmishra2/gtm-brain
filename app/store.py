"""BigQuery reads and appends. Rows are only ever added, and the views in sql/bigquery/ pick the latest one."""

import datetime as dt
from typing import Any

from app.config import Settings

ACCOUNT_COLUMNS = (
    "account_key", "account_type", "hubspot_record_id", "display_name", "owner_email", "owner_slack_id",
    "lifecycle_stage", "icp_tier", "competitor", "freshdesk_company_id", "pause_outreach",
)  # fmt: skip


class BigQueryStore:
    def __init__(self, settings: Settings) -> None:
        from google.cloud import bigquery

        self._bq = bigquery
        self._client = bigquery.Client(project=settings.gcp_project_id)
        self._raw = f"{settings.gcp_project_id}.{settings.bq_raw_dataset}"
        self._views = f"{settings.gcp_project_id}.{settings.bq_views_dataset}"

    def _query(self, sql: str, **params: str | list[str]) -> list[dict[str, Any]]:
        config = self._bq.QueryJobConfig(
            query_parameters=[
                self._bq.ArrayQueryParameter(name, "STRING", value)
                if isinstance(value, list)
                else self._bq.ScalarQueryParameter(name, "STRING", value)
                for name, value in params.items()
            ]
        )
        return [dict(row) for row in self._client.query_and_wait(sql, job_config=config)]

    def append(self, table: str, row: dict[str, Any]) -> None:
        if self._client.insert_rows_json(f"{self._raw}.{table}", [row]):
            # The error detail repeats the row, so only the table name is reported.
            raise RuntimeError(f"BigQuery rejected a row for {table}")

    def append_account(self, account: dict[str, Any]) -> None:
        row = {column: account.get(column) for column in ACCOUNT_COLUMNS}
        self.append("hubspot_accounts", {**row, "updated_at": dt.datetime.now(dt.UTC).isoformat()})

    def fetch_account(self, account_key: str) -> dict[str, Any] | None:
        """Therapists come back with their utilization columns, partners without."""
        for view in ("vw_provider_360", "vw_marketplace_360"):
            sql = f"SELECT * FROM `{self._views}.{view}` WHERE LOWER(account_key) = LOWER(@key)"
            if rows := self._query(sql, key=account_key):
                return rows[0]
        return None

    def fetch_accounts(self) -> list[dict[str, Any]]:
        return self._query(f"SELECT * FROM `{self._views}.vw_marketplace_360`")

    def fetch_liquidity(self, states: list[str]) -> list[dict[str, Any]]:
        sql = (
            f"SELECT * FROM `{self._views}.vw_liquidity_pulse` WHERE state_code IN UNNEST(@states)"
            " AND intake_starts_7d IS NOT NULL ORDER BY unmatched_patients_7d DESC LIMIT 5"
        )
        return self._query(sql, states=states)

    def fetch_recent_calls(self, account_key: str) -> list[dict[str, Any]]:
        sql = (
            "SELECT call_id, called_at, dlp_scrubbed_summary, objections_array, promised_items_array"
            f" FROM `{self._raw}.calls_clean` WHERE LOWER(account_key) = LOWER(@key) ORDER BY called_at DESC LIMIT 5"
        )
        return self._query(sql, key=account_key)

    def fetch_weekly_metrics(self) -> dict[str, Any]:
        def view(name: str, tail: str = "") -> list[dict[str, Any]]:
            return self._query(f"SELECT * FROM `{self._views}.{name}` {tail}")

        today = dt.datetime.now(dt.UTC).date()
        return {
            "period_start": (today - dt.timedelta(days=7)).isoformat(),
            "period_end": today.isoformat(),
            "ticket_themes": view("vw_weekly_ticket_themes", "ORDER BY tickets_7d DESC LIMIT 10"),
            "call_signals": view("vw_weekly_call_signals", "ORDER BY calls_7d DESC LIMIT 10"),
            "liquidity": view(
                "vw_liquidity_pulse",
                "WHERE intake_starts_7d IS NOT NULL ORDER BY median_hours_to_first_session_7d DESC LIMIT 10",
            ),
            "health": view("vw_weekly_brain_health")[0],
        }
