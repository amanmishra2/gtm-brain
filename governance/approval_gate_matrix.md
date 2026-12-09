# Approval matrix

What each output needs before it reaches anyone. The compliance lead owns this table.

| | Output or action | Tier | Automatic checks | Who approves | If nobody acts | Undo |
|---|---|---|---|---|---|---|
| 1 | Pre-call brief | 1, internal | DLP in and out, claims, grounding, schema | Nobody. Feedback buttons after posting. | Nothing | Delete the HubSpot note |
| 2 | Call note in HubSpot | 1, internal | Same | Nobody. The rep can edit it. | Nothing | Edit or delete the note |
| 3 | Weekly pulse | 1, internal | Same, with counts computed in SQL | Nobody | Nothing | Read-only |
| 4 | Outreach pause | 1B, safety | Plain code: urgent ticket, 3 tickets in 24 hours, or 30-day CSAT of 2.5 or less | Nobody. It applies at once. | Stays paused | Override button or `/resume` |
| 5 | Follow-up email | 2, external | Same as row 1 | The rep, by sending it from Gmail | Stays in drafts | Delete the draft |
| 6 | Ticket reply | 2, external | Same as row 1, after the crisis check | The CX agent, by copying it into a reply | Stays a private note | Delete the note |
| 7 | Closed-won handoff | 2, operational | Same as row 1 | The account owner, in Slack | Never reaches Freshdesk | Edit the company note |
| 8 | Crisis signal | 0, emergency | Keyword check on raw text | No AI is involved. CX on-call takes over. | The on-call schedule escalates | See section 4 of the compliance playbook |
| 9 | Edit to `context/` or `playbooks/` | 3, source of truth | CI runs `python -m app.validator` and the tests | One reviewer from another team | Nothing changes | `git revert` |
| 10 | Edit to `prompts/`, `sql/` or `app/` | 3, code | CI runs the validator, tests, `ruff` and `sqlfluff` | One reviewer | Nothing deploys | Roll back the Cloud Run revision |

Rows 9 and 10 need branch protection on `main` to be binding. Turn on "require a pull request" and "require status checks" in the GitHub settings.
