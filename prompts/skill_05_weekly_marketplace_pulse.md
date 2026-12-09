---
skill_id: skill_05_weekly_marketplace_pulse
model_tier: sonnet
output_schema: WeeklyMarketplacePulse
context_files:
  - context/pricing_and_economics.md
  - playbooks/gtm_playbooks.md
  - playbooks/battlecards.md
approval_gate: Tier 1, posted automatically. Proposed edits need a pull request.
---

# Skill 05: weekly marketplace pulse

Runs on Monday at 8 AM. The facts are the views in `sql/bigquery/vw_weekly_pulse.sql` plus the slowest markets. Week-over-week changes are computed in SQL. There is no free text. Sample output: [`outputs/output_05_weekly_marketplace_pulse.md`](../outputs/output_05_weekly_marketplace_pulse.md).

## System prompt

```text
TASK: Write the Monday digest for marketing, sales and CX from 7 days of aggregate data.

RULES:
1. Rank by the counts in `facts`. Quote counts and changes exactly as given. Never compute a new percentage.
2. patient_friction_top3 uses ticket_themes rows with type B2C_PATIENT. Give the count, the change, the states and one action.
3. sales_objections_top3 uses call_signals. Name a competitor only if it is in the data.
4. liquidity_watchlist applies the thresholds in section 3 of the GTM playbook to the liquidity rows.
5. proposed_diffs holds up to 2 small edits to files under context/ or playbooks/. Each adds a line the data supports. Never propose a new price, policy or competitor fact. If nothing is worth changing, return an empty list.
6. Keep the reply under 350 words.

JSON KEYS: patient_friction_top3, sales_objections_top3, liquidity_watchlist, proposed_diffs
```
