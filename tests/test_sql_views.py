"""Applies sql/postgres/ to a real Postgres and checks the numbers.

Set TEST_PG_DSN to a throwaway server, for example postgresql://postgres:postgres@localhost:5432/postgres.
The tests create and drop their own database. Without the variable they are skipped, and CI always sets it.
"""

import os
import uuid

import psycopg
import pytest

from app.lookup import Attribution, IdentityLookup, keyed_hash
from tests.conftest import ROOT

DSN = os.environ.get("TEST_PG_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="TEST_PG_DSN is not set")

VIEWS = [
    "vw_provider_metrics",
    "vw_patient_cohort_metrics",
    "vw_partner_metrics",
    "resolve_account",
    "roles_and_grants",
]
KEY, OLD_KEY = "k" * 32, "o" * 32

SEED = """
INSERT INTO providers (provider_id, provider_email, email_hmac, license_type, licensed_states, specialties,
                       onboarding_status, weekly_open_slots)
VALUES ('p1', 'marcus.bell@example.org', %(marcus)s, 'PsyD', '{NY}', '{trauma,anxiety}', 'LIVE', 7),
       ('p2', 'new.therapist@example.org', NULL, 'LMFT', '{CA}', '{couples}', 'LIVE', 5),
       ('p3', 'small.panel@example.org', NULL, 'LCSW', '{TX}', '{adhd}', 'LIVE', 0);
INSERT INTO organizations VALUES ('o1', 'northgate.example', 'Northgate Robotics', 'LIVE'),
                                 ('o2', 'tiny.example', 'Tiny Co', 'LIVE');

-- p1: 20 completed sessions by 10 patients, 5 late cancels, 3 rematches and 10 errors, all inside the windows.
INSERT INTO sessions (provider_id, patient_id, status, scheduled_at)
SELECT 'p1', 'pt' || (i %% 10), 'COMPLETED', NOW() - INTERVAL '1 day' * (1 + i) FROM generate_series(0, 19) AS i;
INSERT INTO sessions (provider_id, patient_id, status, scheduled_at)
SELECT 'p1', 'pt' || i, 'PROVIDER_LATE_CANCEL', NOW() - INTERVAL '2 days' FROM generate_series(0, 4) AS i;
INSERT INTO rematches (previous_provider_id, created_at)
SELECT 'p1', NOW() - INTERVAL '5 days' FROM generate_series(1, 3);
INSERT INTO app_events (provider_id, severity, created_at)
SELECT 'p1', 'ERROR', NOW() - INTERVAL '1 day' FROM generate_series(1, 10);
-- Outside the windows, so none of these may count.
INSERT INTO sessions (provider_id, patient_id, status, scheduled_at)
VALUES ('p1', 'pt0', 'SCHEDULED', NOW() + INTERVAL '3 days'), ('p1', 'pt0', 'COMPLETED', NOW() - INTERVAL '40 days');
INSERT INTO app_events (provider_id, severity, created_at)
VALUES ('p1', 'ERROR', NOW() - INTERVAL '8 days'), ('p1', 'INFO', NOW());
-- p3 has 2 patients and no open slots.
INSERT INTO sessions (provider_id, patient_id, status, scheduled_at)
SELECT 'p3', 'q' || i, 'COMPLETED', NOW() - INTERVAL '1 day' FROM generate_series(1, 2) AS i;

-- o1 has 8 members, 6 activated. o2 has 3. Each has 4 errors.
INSERT INTO patients (patient_id, partner_id, last_active_at, onboarding_completed)
SELECT 'm' || i, 'o1', NOW(), i <= 6 FROM generate_series(1, 8) AS i;
INSERT INTO patients (patient_id, partner_id, last_active_at, onboarding_completed)
SELECT 't' || i, 'o2', NOW(), TRUE FROM generate_series(1, 3) AS i;
INSERT INTO app_events (partner_id, severity, created_at)
SELECT o, 'ERROR', NOW() FROM unnest(ARRAY['o1', 'o2']) AS o, generate_series(1, 4);

-- Two people share a phone. Alex sees p1, and Sam is a member at o2.
INSERT INTO patients (patient_id, partner_id, assigned_provider_id, email_hmac, phone_hmac, state_code,
                      primary_specialty)
VALUES ('alex', NULL, 'p1', %(alex)s, %(phone)s, 'NY', 'trauma'),
       ('sam', 'o2', NULL, %(sam_old_key)s, %(phone)s, 'TX', 'anxiety'),
       ('solo', NULL, NULL, %(solo)s, NULL, 'CA', NULL);

-- A cohort of 6 with 3 booked and 2 unmatched, and a cohort of 4 that must be hidden.
INSERT INTO patient_intakes (patient_id, state_code, primary_specialty, payment_type, first_session_booked,
                             hours_to_first_session, matched_provider_id, created_at)
SELECT 'c' || i, 'CA', 'couples', 'CASH_PAY', i <= 3, CASE WHEN i <= 3 THEN i * 20 END,
       CASE WHEN i <= 4 THEN 'p2' END, NOW() FROM generate_series(1, 6) AS i;
INSERT INTO patient_intakes (patient_id, state_code, primary_specialty, payment_type, first_session_booked, created_at)
SELECT 'd' || i, 'TX', 'adhd', 'CASH_PAY', TRUE, NOW() FROM generate_series(1, 4) AS i;
"""


@pytest.fixture(scope="module")
def db():
    name = f"gtm_test_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(DSN, autocommit=True) as admin:
        admin.execute(f"CREATE DATABASE {name}")
        dsn = psycopg.conninfo.make_conninfo(DSN, dbname=name)
        try:
            with psycopg.connect(dsn, autocommit=True) as conn:
                conn.execute((ROOT / "tests/fixtures/care_schema.sql").read_text())
                for _ in range(2):  # the files must be safe to run again
                    for view in VIEWS:
                        conn.execute((ROOT / f"sql/postgres/{view}.sql").read_text())
                hashes = {
                    "marcus": keyed_hash("marcus.bell@example.org", KEY),
                    "alex": keyed_hash("alex.rivera@example.com", KEY),
                    "phone": keyed_hash("+12125550177", KEY),
                    "sam_old_key": keyed_hash("sam@example.com", OLD_KEY),
                    "solo": keyed_hash("solo@example.com", KEY),
                }
                psycopg.ClientCursor(conn).execute(SEED, hashes)
                conn.row_factory = psycopg.rows.dict_row
                yield conn, dsn
        finally:
            admin.execute(f"DROP DATABASE {name} WITH (FORCE)")


def row(db, view: str, key: str, value: str) -> dict:
    return db[0].execute(f"SELECT * FROM analytics.{view} WHERE {key} = %s", (value,)).fetchone()


def test_sessions_rematches_and_errors_do_not_multiply_each_other(db):
    """The old view joined the three tables first and reported 20 x 3 x 10 = 600 sessions and 600 errors."""
    marcus = row(db, "vw_provider_metrics", "provider_id", "p1")
    assert marcus["completed_sessions_30d"] == 20
    assert marcus["app_errors_7d"] == 10
    assert float(marcus["calendar_fill_rate_pct_30d"]) == 66.7  # 20 of 7 slots x 30/7 weeks = 30
    assert float(marcus["provider_late_cancel_pct_30d"]) == 20.0  # 5 of 25
    assert float(marcus["patient_rematch_pct_90d"]) == 30.0  # 3 of 10 patients
    assert marcus["active_patients_30d"] == 10


def test_a_therapist_with_no_activity_keeps_a_row(db):
    new = row(db, "vw_provider_metrics", "provider_id", "p2")
    assert (new["completed_sessions_30d"], new["app_errors_7d"], new["active_patients_30d"]) == (0, 0, 0)
    assert new["provider_late_cancel_pct_30d"] is None


def test_small_patient_counts_are_hidden_and_zero_slots_do_not_crash(db):
    small = row(db, "vw_provider_metrics", "provider_id", "p3")
    assert small["active_patients_30d"] is None
    assert small["calendar_fill_rate_pct_30d"] is None


def test_partner_view_has_no_fan_out_and_hides_small_partners(db):
    big, small = (row(db, "vw_partner_metrics", "partner_id", p) for p in ("o1", "o2"))
    assert (big["active_patients_30d"], float(big["patient_activation_pct"]), big["app_errors_7d"]) == (8, 75.0, 4)
    assert (small["active_patients_30d"], small["patient_activation_pct"], small["app_errors_7d"]) == (None, None, 4)


def test_cohorts_under_five_return_null_not_zero(db):
    shown = row(db, "vw_patient_cohort_metrics", "state_code", "CA")
    assert (shown["intake_starts_7d"], shown["unmatched_patients_7d"]) == (6, 2)
    assert (float(shown["booked_conversion_pct_7d"]), shown["median_hours_to_first_session_7d"]) == (50.0, 40)
    hidden = row(db, "vw_patient_cohort_metrics", "state_code", "TX")
    assert [v for k, v in hidden.items() if k.endswith("_7d")] == [None] * 4


@pytest.mark.parametrize(
    ("email", "phone", "expected"),
    [
        ("Marcus.Bell@example.org", None, Attribution("marcus.bell@example.org", "THERAPIST_SUPPLY", "NY", "trauma")),
        ("alex.rivera@example.com", None, Attribution("marcus.bell@example.org", "THERAPIST_SUPPLY", "NY", "trauma")),
        (None, "(212) 555-0177", Attribution("marcus.bell@example.org", "THERAPIST_SUPPLY", "NY", "trauma")),
        # Sam's hash is still under the old key, and Sam's email must beat the phone shared with Alex.
        ("sam@example.com", "(212) 555-0177", Attribution("tiny.example", "B2B_PARTNER", "TX", "anxiety")),
        ("solo@example.com", None, Attribution("unmapped", "UNMAPPED", "CA", "UNKNOWN")),
        ("hr@northgate.example", None, Attribution("northgate.example", "B2B_PARTNER", "UNKNOWN", "UNKNOWN")),
        ("nobody@example.com", "(212) 555-0100", Attribution()),
        (None, None, Attribution()),
    ],
)
def test_identity_lookup(db, email, phone, expected):
    assert IdentityLookup(db[1], KEY, OLD_KEY).resolve(email, phone) == expected


def test_lookup_outage_is_unmapped_not_an_error():
    assert IdentityLookup("postgresql://localhost:1/none", KEY).resolve("a@example.com", None) == Attribution()


@pytest.mark.parametrize(
    ("role", "allowed", "denied"),
    [
        (
            "bq_gtm_readonly",
            ["SELECT * FROM analytics.vw_provider_metrics", "SELECT * FROM analytics.vw_patient_cohort_metrics"],
            ["SELECT * FROM public.patients", "SELECT * FROM analytics.resolve_account('{}', '{}', NULL)"],
        ),
        (
            "gtm_lookup",
            ["SELECT * FROM analytics.resolve_account('{}', '{}', NULL)"],
            ["SELECT * FROM public.patients", "SELECT * FROM analytics.vw_provider_metrics"],
        ),
    ],
)
def test_each_role_can_do_one_job(db, role, allowed, denied):
    conn = db[0]
    conn.execute(f"SET ROLE {role}")
    try:
        for sql in allowed:
            conn.execute(sql)
        for sql in denied:
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute(sql)
    finally:
        conn.execute("RESET ROLE")
