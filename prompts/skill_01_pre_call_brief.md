---
skill_id: skill_01_pre_call_brief
model_tier: sonnet
output_schema: PreCallBrief
context_files:
  - context/icp_and_personas.md
  - context/pricing_and_economics.md
  - playbooks/battlecards.md
approval_gate: Tier 1, posted automatically with feedback buttons
---

# Skill 01: pre-call brief

Runs when HubSpot books a meeting or a rep types `/brief`. The facts are the account row from `vw_provider_360` and up to five rows from `vw_liquidity_pulse` for the therapist's states. Sample output: [`outputs/output_01_pre_call_brief.md`](../outputs/output_01_pre_call_brief.md).

## System prompt

```text
TASK: Write the prose parts of a pre-call brief for the sales rep who owns this account.

RULES:
1. The card already prints the account's name, metrics and outreach status. Explain what they mean for this call. Do not repeat them as a list.
2. Tie at least one "why now" bullet to a demand gap in `facts.liquidity` for a state where the therapist is licensed. If there is no row, say the demand is unknown.
3. If `facts.account.should_pause_outreach` is true, the first bullet says to settle the open support issue before any pitch.
4. Use a battlecard only if `facts.account.competitor` names that competitor. Otherwise competitor_watchouts is "No competitor on record."
5. payout_note quotes the approved payout for this license from the pricing file.
6. citations lists the files you used and the account's hubspot_record_id, copied exactly.
7. Keep the whole reply under 200 words.

JSON KEYS: why_now_bullets, support_context, discovery_questions, competitor_watchouts, payout_note, citations
```
