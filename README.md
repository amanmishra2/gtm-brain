# Lean GTM Brain v2 — 10–15 Person B2B2C Healthcare Architecture, Outputs, Team UX & Approval Gates

Practical Engineering Blueprint & Operational System Specification for a 10–15 Person Commercial & Care Team Operating Under Existing Business Associate Agreements (BAAs) with $0 Incremental SaaS Vendors.

## Overview

Lean GTM Brain v2 is a minimalist, HIPAA-compliant B2B2C go-to-market intelligence system built entirely inside Google Cloud Platform (GCP) using a team's existing 14-tool stack—zero new SaaS vendors, zero custom UIs, and zero unattended external communications.

- **One Deployable Compute Service:** A single stateless Python FastAPI microservice (`gtm-brain`) on Google Cloud Run.
- **Two Google BigQuery Datasets:** `raw_clean` (Cloud DLP-scrubbed inbound tickets, calls, and audit logs) and `brain_views` (analytical SQL views federating directly to operational Cloud SQL PostgreSQL).
- **Zero Custom UIs:** Intelligence is delivered natively inside Slack (`#gtm-alerts`, `#gtm-weekly`), HubSpot Pinned Notes & custom properties, Freshdesk Private Notes, and staged Gmail Drafts.
- **Strict B2B2C HIPAA Perimeter:** Enforced via the **Roll-Up Rule** (k-anonymity aggregate views in PostgreSQL with `COUNT(DISTINCT patient_id) >= 5`) and the **Scrub Rule** (fail-closed Google Cloud DLP de-identification of all 18 HIPAA Safe Harbor identifiers on both ingress and egress).
- **Three-Gate Validation Pipeline:** Automated inbound/outbound Cloud DLP scanning, automated grounding and clinical claims verification, and risk-tiered human-in-the-loop approval gates.

## Write-Up Contents

| Section | Document | Topics Covered |
| :--- | :--- | :--- |
| **Tab 1** | [Lean Philosophy & Single-Brain Architecture](docs/01-lean-philosophy-and-architecture.md) | Why Lean v2 for a 10–15 person B2B2C team, what we cut vs. replaced, ASCII & Mermaid architecture diagrams, and exact roles of all 14 existing tools. |
| **Tab 2** | [B2B2C Patient Data & Lean HIPAA Architecture](docs/02-b2b2c-patient-data-and-hipaa.md) | The Roll-Up & Scrub rules, copy-ready PostgreSQL and BigQuery SQL schemas (`vw_partner_metrics`, `raw_clean`, `vw_partner_360`), and B2B2C hash-based identity joining. |
| **Tab 3** | [The 5 Core Closed-Loop Workflows & System Interactions](docs/03-core-workflows-and-interactions.md) | The 12 essential data flows across 14 tools and end-to-end sequence diagrams for all 5 workflows. |
| **Tab 4** | [Exact System Outputs (Full-Fidelity Templates & Examples)](docs/04-system-outputs-and-templates.md) | Full-fidelity examples for Pre-Call Briefs, Post-Call Summaries & Gmail Drafts, Closed-Won Handoffs, Freshdesk Triage & Circuit Breakers, Weekly VoC Pulse, and `/context/*.md` starter templates. |
| **Tab 5** | [How the 10–15 Person GTM Team Interacts With It (Zero-UI UX)](docs/05-team-ux-and-slack-controls.md) | Daily & weekly operating rhythm across Sales, Marketing, and CX, a day-in-the-life timeline, and complete Slack slash commands & interactive button controls. |
| **Tab 6** | [All Approval Gates, Safety Controls & Failure Handling](docs/06-approval-gates-and-safety.md) | The 3-Gate Lean Validation Pipeline (ASCII + Mermaid), exhaustive approval gate matrix, fail-closed DLP handling, fallback cards, clinical emergency bypass, and BigQuery audit logging. |
| **Tab 7** | [Engineering Blueprint, Repo Layout, 2-Week Build Plan & Cost](docs/07-engineering-blueprint-plan-and-cost.md) | Reference repository structure, FastAPI endpoints, 10-day implementation sprint plan, realistic monthly GCP cost (~$37–$108/mo), and ongoing maintenance budget. |
