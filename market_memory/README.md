# Market memory: what happened

What the team learned from accounts, deals and competitors, in a form that can be counted.

- Therapists and partners are tracked one by one, through HubSpot and `brain_views.vw_provider_360`.
- Patients are tracked only as groups by state, specialty and payment type, through `brain_views.vw_liquidity_pulse`. A group under 5 patients shows no numbers.

| File | What it is | Data |
|---|---|---|
| [`account_and_cohort_history.md`](account_and_cohort_history.md) | One filled-in therapist card and one patient cohort card | Synthetic |
| [`win_loss_and_churn_taxonomy.md`](win_loss_and_churn_taxonomy.md) | The picklist codes for wins, losses, churn and ticket themes | Synthetic thresholds |
| [`competitor_changelog.md`](competitor_changelog.md) | Dated competitor changes | Real and sourced |
