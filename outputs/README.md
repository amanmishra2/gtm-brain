# Outputs

What the team sees in Slack, HubSpot, Freshdesk and Gmail. The cards on these pages are printed by the real workflow code from synthetic inputs in [`samples/`](samples/), and a test fails if a page and the code disagree.

The model replies in `samples/` were written by hand to the output schemas. They show the format and exercise the gates. They are not a measure of how well Claude writes.

| Page | Goes to | Who acts |
|---|---|---|
| [`output_01_pre_call_brief.md`](output_01_pre_call_brief.md) | Slack `#gtm-alerts` and a pinned HubSpot note | The sales rep reads it before the call |
| [`output_02_post_call_summary_and_draft.md`](output_02_post_call_summary_and_draft.md) | HubSpot note and the rep's Gmail drafts | The rep edits and sends |
| [`output_03_closed_won_handoff_dossier.md`](output_03_closed_won_handoff_dossier.md) | Slack, then a Freshdesk company note | The account owner approves or rejects |
| [`output_04_freshdesk_triage_and_breaker.md`](output_04_freshdesk_triage_and_breaker.md) | Freshdesk private note, and Slack if outreach pauses | CX edits and sends |
| [`output_05_weekly_marketplace_pulse.md`](output_05_weekly_marketplace_pulse.md) | Slack `#gtm-weekly` | The Monday standup |

To refresh the pages after changing a renderer or a sample:

```bash
python -m app.offline --write
```
