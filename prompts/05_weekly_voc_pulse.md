---
workflow: weekly_voc_pulse
model_tier: sonnet
risk_tier: tier_1_internal
context_files:
  - context/messaging_and_faq.md
  - context/competitors.md
  - context/rules_and_claims.md
---

# Prompt 05: Weekly B2B2C Voice-of-Customer Pulse

## System Role

Synthesize trailing 7-day BigQuery aggregates (scrubbed ticket themes, call objections, partner health trends) into a Monday 8:00 AM Slack digest for `#gtm-weekly`, including copy-ready Markdown diffs for `/context/*.md`.

## Hard Rules

1. Every volume, WoW delta, CSAT score, and activation rate must come directly from the BigQuery input JSON—never estimate or extrapolate.
2. Never include patient identifiers; report only de-identified patterns across partners.
3. Return strictly valid JSON matching the schema below.

## Required JSON Output Schema

```json
{
  "period_label": "string",
  "top_b2c_friction": [{"issue": "string", "volume": "number", "pattern": "string", "recommended_fix": "string"}],
  "top_b2b_objections": [{"objection": "string", "frequency": "number", "counter_action": "string"}],
  "at_risk_partners": [{"partner_name": "string", "metrics": "string", "prescribed_action": "string"}],
  "advocacy_candidates": [{"partner_name": "string", "metrics": "string", "prescribed_action": "string"}],
  "playbook_diffs": [{"target_file": "string", "markdown_addition": "string"}],
  "citations": ["string"]
}
```
