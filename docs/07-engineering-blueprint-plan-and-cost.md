# 07: Engineering Blueprint, Trade-Offs & Operating Cost

## 7.1 Reference Repository Structure (`amanmishra2/gtm-brain`)

```text
gtm-brain/
├── .github/
│   └── workflows/
│       └── deploy.yml            # CI/CD: Scans PHI/secrets, runs pytest, deploys to Cloud Run
├── context/                      # Context-as-Code: Editable by team via GitHub PRs
│   ├── company_and_icp.md        # Corporate identity, ICP profiles, patient journey
│   ├── messaging_and_faq.md      # Approved value propositions, security/HIPAA answers
│   ├── rules_and_claims.md       # Prohibited claims, clinical safety rules, emergency triggers
│   └── competitors.md            # Competitive battlecards, trap questions, differentiation
├── prompts/                      # Task-specific system prompt templates
│   ├── 01_pre_call_brief.md      # Pre-call analysis prompt
│   ├── 02_post_call_followup.md  # Post-call extraction and email drafting prompt
│   ├── 03_closed_won_handoff.md  # Closed-Won handoff dossier synthesis prompt
│   ├── 04_ticket_triage.md       # Freshdesk support triage and draft generation prompt
│   └── 05_weekly_voc_pulse.md    # Monday morning VoC digest synthesis prompt
├── sql/                          # Version-controlled database migrations & views
│   ├── postgres_vw_partner_metrics.sql  # Cloud SQL partner roll-up view DDL
│   ├── bq_raw_clean_ddl.sql             # BigQuery raw_clean schema definitions
│   └── bq_vw_partner_360.sql            # Master analytical consolidated view DDL
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI service routes (webhooks, cron, Slack endpoints)
│   ├── dlp.py                    # Fail-closed Google Cloud DLP de-identification engine
│   ├── lookup.py                 # Care-perimeter patient-hash-to-partner lookup module
│   ├── brain.py                  # Vertex AI Claude client & Gate 2 verification engine
│   ├── clients.py                # Outbound REST clients (HubSpot, Freshdesk, Gmail, Slack)
│   └── tests/
│       ├── __init__.py
│       └── test_gates.py         # Pytest suite: PHI filtering, claims checking, schema validation
├── Dockerfile                    # Container specification: Python 3.12-slim
├── requirements.txt              # Application dependencies
└── README.md                     # System architecture guide and local development setup
```

### FastAPI Service Endpoints (`app/main.py`)

| Route | Traffic Source | Action & Workflow | Security & Gate |
| :--- | :--- | :--- | :--- |
| `POST /webhooks/hubspot` | HubSpot Automation | Triggers Workflow 1 (Brief) or Workflow 3 (Handoff). | HubSpot signature check + Cloud DLP |
| `POST /webhooks/freshdesk` | Freshdesk Dispatcher | Runs hash lookup, Workflow 4 triage, and circuit breaker. | Webhook token + `dlp.py` scrub |
| `POST /webhooks/calls` | Twilio / Google Voice | Transcribes via STT; runs Workflow 2 summary + Gmail draft. | Twilio signature + Cloud DLP scrub |
| `POST /slack/events` | Slack Bolt Gateway | Handles interactive buttons, modals, and slash commands. | Slack signing secret + outbound DLP |
| `POST /cron/weekly-voc` | Cloud Scheduler (Mon 8 AM) | Aggregates 7d BigQuery data; posts Workflow 5 VoC Digest. | GCP IAM OIDC token |
| `POST /cron/sync-hubspot` | Cloud Scheduler (Nightly) | Syncs `vw_partner_360` metrics to 4 HubSpot custom properties. | GCP IAM OIDC token |
| `GET /health` | Cloud Run Probe | Reports service, DB, and DLP health. | Public probe; zero infra metadata |

---

## 7.2 Architecture Trade-Offs & Lessons Learned

### Key Trade-Offs Made

- **BigQuery Federated Queries over Fivetran/Airbyte:** Eliminates sync lag, connector breakage, and $1,200–$3,000/mo in ELT spend. Trade-off: federated queries read live from Cloud SQL, so `vw_partner_metrics` must stay indexed and aggregated at the partner level.
- **Direct Cloud Run REST write-backs over Census/Hightouch:** Writing 4 HubSpot properties and 2 note targets doesn't justify a $1,500/mo reverse-ETL tool or another BAA.
- **Zero Custom UIs over embedded CRM iframes:** Adoption came from meeting reps inside Slack, HubSpot, Freshdesk, and Gmail rather than asking them to learn another dashboard.
- **Fail-closed Cloud DLP over regex-only scrubbing:** Regex catches formatted IDs (phones, SSNs, MRNs) but misses free-text patient names—so production depends on Cloud DLP and halts rather than falling back to unscrubbed text.

### What I'd Improve Next

- **Claim-to-asset lineage tracking:** Log which `/context/*.md` claims each generated asset cites so when pricing, SLAs, or messaging changes, you immediately know which live decks, emails, or playbooks need updating.
- **Single named owner per context file:** Shared ownership between Marketing and CX slows PR reviews; assigning one lead owner per `/context/*.md` file keeps turnaround under a day.
- **Fixture-based SQL regression tests:** Run `vw_partner_metrics` and `vw_partner_360` against known synthetic row counts in CI to catch join-fanout bugs before they distort rep briefs.

---

## 7.3 Monthly Operating Cost & Maintenance Budget (10–15 Person Team)

Because GTM Brain v2 runs entirely on existing BAA-covered infrastructure and serverless GCP services, incremental SaaS spend is **$0**:

| Component | Pricing Basis | Anticipated 10–15 Person Workload | Projected Monthly Cost |
| :--- | :--- | :--- | :--- |
| **Incremental SaaS** | Fivetran, Census, dbt Cloud, etc. | Replaced with native GCP + REST integrations | **$0.00** |
| **Cloud Run** (`gtm-brain`) | $0.000024 / vCPU-sec | Scales to zero; ~15,000–25,000 requests/mo | $5.00 – $18.00 |
| **BigQuery** | $0.02/GB storage; $6.25/TB queried | 2 datasets; < 150 GB/mo scanned | $5.00 – $20.00 |
| **Cloud DLP** | $1.00 / GB inspected | ~6,000–8,000 payloads/mo (< 200 MB total) | $10.00 – $25.00 |
| **Cloud Speech-to-Text** | Chirp 2: $0.016 / min | ~3,500–4,500 sales & CX call mins/mo | $55.00 – $75.00 |
| **Claude on Vertex AI** | Sonnet 3.5 ($3/M in, $15/M out) + Haiku | ~200–250 briefs, ~600–800 triage runs, ~150–200 call notes | $45.00 – $120.00 |
| **Total Incremental Cost** | | Full HIPAA-compliant GTM intelligence stack | **~$120 – $258 / month** |

### Ongoing Maintenance Commitment

- **Engineering (~1 hr/week):** Review `[👎 Flag Issue]` rows in `asset_audit_log` and monitor Cloud Run error logs.
- **GTM Ops (~30 min/week):** Review Monday VoC digest diffs and merge PRs updating `/context/*.md`.
- **Infrastructure overhead:** Zero database clusters, sync connectors, reverse-ETL pipelines, or custom UIs to maintain.

---

[Previous: 06 — Approval Gates & Safety Controls](06-approval-gates-and-safety.md) | [Back to README](../README.md)
