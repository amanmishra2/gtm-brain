# Account and cohort cards

Synthetic examples of the two records the team keeps. The therapist is invented, and the numbers match `outputs/samples/warehouse.json`. No patient appears on either card.

## 1. Therapist account card

Built by hand from `brain_views.vw_provider_360`, HubSpot and `raw_clean.calls_clean`.

| Field | Value |
|---|---|
| Therapist | Marcus Bell, PsyD |
| States and specialties | NY. Trauma and EMDR, anxiety |
| Stage and owner | Live. Owned by sales rep Priya |
| Outreach | Clear until 2026-12-07, then paused by the breaker |
| Live since | 2026-06-15 |
| Open slots a week | 12 |
| Completed sessions (30 days) | 38 |
| Fill rate (30 days) | 73.9%, against a 70% target |
| Late cancels by the therapist (30 days) | 2.4% |
| Rematch rate (90 days) | 8.3% |
| Tickets (30 days) | 6, mostly video and scheduling |

Timeline:

- 2026-05-04: sourced from a Clay NPI list for NY trauma. Wants 10 clients a week.
- 2026-05-12: signed. Code `WON_REFERRAL_VELOCITY`. Keeps his own EHR.
- 2026-06-15: profile live. First booking 6 days later.
- 2026-12-01: check-in call. Happy with volume, asked for Outlook sync, which is not live.
- 2026-12-07: third ticket in 24 hours about video. Breaker paused outreach.
- Next: CX confirms the video fix, then the owner resumes outreach and calls him.

## 2. Patient cohort card

Read straight from `brain_views.vw_liquidity_pulse` for the 7 days to 2026-12-07.

| Field | Value |
|---|---|
| Cohort | CA, couples, cash pay |
| Intakes started | 31 |
| Booked a first session | 45.2% |
| Median wait for the first session | 61 hours |
| Unmatched | 12 |
| Status | Supply-starved, because the wait is over 48 hours and 12 patients are unmatched |
| Action | Clay sprint for CA couples therapists. Trim CA couples ad spend until the wait is under 48 hours. |
