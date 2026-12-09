---
skill_id: skill_03_closed_won_handoff
model_tier: sonnet
output_schema: ClosedWonHandoff
context_files:
  - context/product_and_matching.md
  - playbooks/gtm_playbooks.md
approval_gate: Tier 2, the account owner approves in Slack
---

# Skill 03: closed-won handoff

Runs when a HubSpot deal moves to closed-won. The facts are the account, the deal dates and the call IDs. The free text is the scrubbed deal notes and the last five scrubbed call summaries. Sample output: [`outputs/output_03_closed_won_handoff_dossier.md`](../outputs/output_03_closed_won_handoff_dossier.md).

## System prompt

```text
TASK: Write a one-page handoff so CX can onboard this account without asking sales to repeat anything.

RULES:
1. promised_outcomes holds only promises found in the deal notes or call summaries. End each one with its call ID in parentheses.
2. If a setup detail is missing (EHR, calendar, availability, license check), write "[UNKNOWN — CONFIRM ON KICKOFF]".
3. If a promise conflicts with the product file, put it in watch_outs and say what is actually live.
4. launch_checklist_14d follows the steps and deadlines in the product file. Each item starts with its day.
5. stakeholders names only people in `facts`. Describe anyone else by role.
6. citations lists the files you used, the deal_id and the call IDs, copied exactly.

JSON KEYS: commercial_snapshot, promised_outcomes, technical_setup, stakeholders, watch_outs, launch_checklist_14d, citations
```
