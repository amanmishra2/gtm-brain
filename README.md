# GTM Brain

One reviewed source of go-to-market facts for marketing, sales and CX, and a service that turns those facts into briefs, drafts and alerts. I built it at a two-sided mental health marketplace, where asset creation time fell 30%.

Patient data is the hard part. Every ticket, call and CRM note is scrubbed before Claude sees it, every reply is checked before a person sees it, and nothing goes to a customer unless a person sends it.

This repo is a runnable reference version with a sample company, CareMatch. [What is real and what is sample](#what-is-real-and-what-is-sample) says which is which.

## Summary

- One reviewed source of go-to-market facts for marketing, sales and CX, and a service that turns those facts
  into briefs, drafts and alerts.
- Built at a two-sided mental health marketplace, where asset creation time fell 30%.
- Patient data is scrubbed before Claude sees it, every reply is checked before a person sees it, and nothing goes
  to a customer unless a person sends it.
- This repo is a runnable reference version with a sample company, CareMatch.

```mermaid
flowchart LR
    T[Freshdesk tickets and CX calls] --> C{Crisis language?}
    C -- yes --> P[Page a person, no AI]
    C -- no --> A[Scrub identifiers]
    H[HubSpot events and sales calls] --> A
    A --> M[Claude on Vertex AI]
    F[context, playbooks, prompts] --> M
    B[(BigQuery: aggregates and scrubbed text)] --> M
    M --> G{Identifiers, banned claims, unsourced numbers?}
    G -- found --> X[Block, or retry once, then show data only]
    G -- none --> O[Slack card, HubSpot note, Freshdesk private note, Gmail draft]
    O --> U[A person edits, approves and sends]
```

## Try it

Needs Python 3.12 or newer. No accounts, keys or cloud project.

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"
```

Send one synthetic event through each workflow and print what the team would see:

```bash
python -m app.offline
```

Run the tests, including PHI leaks, crisis messages and banned claims:

```bash
pytest
```

Check every context file, playbook, prompt and link, the same way CI does:

```bash
python -m app.validator
```

The SQL tests need a throwaway Postgres. Set `TEST_PG_DSN` to run them, or let CI do it.

## What it does

| Workflow | Starts when | The person gets | Sample |
|---|---|---|---|
| Pre-call brief | A meeting is booked | Why now, local demand, questions to ask, approved payout | [Brief](outputs/output_01_pre_call_brief.md) |
| Post-call notes | A call ends | A HubSpot note and a Gmail draft | [Note and draft](outputs/output_02_post_call_summary_and_draft.md) |
| Closed-won handoff | A deal closes | A one-page handoff to approve in Slack | [Handoff](outputs/output_03_closed_won_handoff_dossier.md) |
| Ticket triage | A ticket arrives | A suggested reply in a private note, and a pause on sales outreach if the account is in trouble | [Triage](outputs/output_04_freshdesk_triage_and_breaker.md) |
| Weekly pulse | Monday 8 AM | Top complaints, objections, slow markets and proposed edits | [Digest](outputs/output_05_weekly_marketplace_pulse.md) |

## Production results and lessons learned

### What shipped

The service ran on Google Cloud inside the company: Cloud Run, BigQuery, Cloud DLP and Claude on Vertex AI, with Slack, HubSpot, Freshdesk and Gmail as the places people saw it. The facts lived in a GitHub repository. Marketing and CX reviewed all of it, sales reviewed the claims, proof points and objections, and leadership signed off on the customer profile and pain points.

I piloted it with one sales rep and one CX rep and assessed the marketing assets myself. One round of feedback was enough, mostly about layout and which facts each output showed. Use was voluntary, and the teams took it up because it was the easiest way to get the information.

### How the 30% was measured

| | |
|---|---|
| What was timed | From a brief to the first draft of an asset |
| Before | Each team kept its own Google Doc. Getting to one version of a claim took meetings and Slack threads. |
| After | Each team, and its AI tools, drafted from the same reviewed facts |
| Time per asset | 45 minutes before, 30 minutes after, across all asset types |
| Adoption | All 11 people on the go-to-market team used it actively |
| Who reported it | Each team reported its own savings |
| When | Within a month of release |

That is 15 minutes saved per asset, a 33% drop. The 30% figure rounds it down.

The measurement has two limits. The times were self-reported, not logged by a system. The teams also started from AI drafts, and I cannot separate what the shared facts saved from what the AI tools saved. The two were used together.

### What I would change

- Record which claims each asset used. When a claim changed, we had no list of the assets to update.
- Name one lead reviewer per file. Marketing and CX both reviewed everything, so it was not clear who answered for a given part. Each file here has an `owner`.
- Run the SQL against known numbers from the start. The first version of the therapist metrics view in this repo multiplied its counts, and 20 sessions came out as 600. [The fix and its test](sql/README.md#the-bug-this-replaced) are here.

## What is real and what is sample

| Part | Status |
|---|---|
| Architecture, the five workflows, the gates and who approves what | Based on what I shipped |
| Code in `app/`, `sql/` and `tests/` | A clean reference version written for this repo. It is not the company's code. |
| CareMatch prices, payouts, people, metrics and policies | Synthetic. Patient prices match [gtm-content-engine](https://github.com/amanmishra2/gtm-content-engine), which uses the same sample company. |
| Competitor facts in the battlecards and changelog | Real, public and linked, checked 2026-12-08 |
| Model replies in `outputs/samples/` | Written by hand to show the format |

CI runs the routes, gates, workflows and Postgres SQL. It does not call Vertex AI, Cloud DLP, BigQuery, HubSpot, Freshdesk, Slack or Gmail. Those clients follow the vendors' documentation and have not been run from this repo. Offline mode finds formatted identifiers such as phone numbers and patient IDs. It cannot find names, which is why production uses Cloud DLP and stops if DLP is down.

This is an engineering reference. It is not legal or compliance advice.

## Where things are

| Folder | What is in it |
|---|---|
| [`app/`](app/) | The FastAPI service. Start with `workflows.py`, then `dlp.py` and `validator.py`. |
| [`tests/`](tests/) | Start with `test_phi_gates.py` |
| [`sql/`](sql/README.md) | Postgres views and roles, BigQuery tables and views |
| [`context/`](context/README.md) | Customers, positioning, prices, product |
| [`playbooks/`](playbooks/README.md) | Plays, red lines, crisis protocol, battlecards |
| [`market_memory/`](market_memory/README.md) | Win and loss codes, competitor log, sample account cards |
| [`prompts/`](prompts/README.md) | The five prompts |
| [`outputs/`](outputs/README.md) | What each prompt produces |
| [`governance/`](governance/README.md) | The three gates and the approval matrix |
| [`architecture/`](architecture/README.md) | System design, workflows, Slack controls |
| [`ops/`](ops/README.md) | Routes, settings, deploy, cost, checklists |
