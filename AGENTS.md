# AGENTS.md — gtm-brain

One reviewed source of go-to-market facts for marketing, sales and CX, and a service that turns those facts into
briefs, drafts and alerts. This repo is a runnable reference version with a sample company, CareMatch. Read
`README.md` first (what is real and what is sample); `MAP.md` indexes the files.

## Verify

```bash
pytest                          # tests, including PHI leaks, crisis messages and banned claims
python -m app.validator         # context files, playbooks, prompts and links
python -m app.offline           # send one synthetic event through each workflow
```

The SQL tests need a throwaway Postgres: set `TEST_PG_DSN` to run them, or let CI do it.

## Rules

- **The user approves every word that goes public, and every push.** Do not commit or push without explicit user
  approval. Public text needs the user's sign-off first.
- **Never read or print secrets or personal data.** No `.env`, `.env.*`, credentials, tokens or keys. Never add
  real patient, customer or employee data; CareMatch prices, payouts, people, metrics and policies are synthetic.
- **Every number in public text needs a source.** Use only numbers already stated and sourced in `README.md`.
- **No personal or employer details in public text:** the employer stays "a two-sided mental health marketplace".
- Offline mode finds formatted identifiers but not names; production uses Cloud DLP and stops if DLP is down.
- Keep changes scoped to this repo. Move obsolete files to a backup; never permanently delete. Dates are
  YYYY-MM-DD.

## Layout

See the "Where things are" table in `README.md` for `app/`, `tests/`, `sql/`, `context/`, `playbooks/`,
`market_memory/`, `prompts/`, `outputs/`, `governance/`, `architecture/` and `ops/`.
