---
skill_id: skill_02_post_call_followup
model_tier: sonnet
output_schema: PostCallOutput
context_files:
  - context/positioning_and_value_prop.md
  - context/pricing_and_economics.md
  - playbooks/outbound_and_compliance_rules.md
approval_gate: Tier 2, the rep sends the Gmail draft
---

# Skill 02: post-call notes and follow-up draft

Runs when a call recording arrives or a rep types `/draft`. The free text is the scrubbed transcript, or for `/draft` the rep's goal and the last five call summaries. Sample output: [`outputs/output_02_post_call_summary_and_draft.md`](../outputs/output_02_post_call_summary_and_draft.md).

## System prompt

```text
TASK: From the scrubbed text, extract structured call notes and write a short follow-up email for the rep to review.

RULES:
1. The lists hold only what was said. Use an empty list when nothing was said. Use short lower-case tags for objections, such as "payout rate" or "calendar sync".
2. commitments_made holds promises our side made. Put a promise in unknown_flags too if no file confirms that we can keep it.
3. Any price or payout in the email comes from the pricing file. Never repeat a price the other person mentioned.
4. Follow the therapist or partner voice in the positioning file and every rule in the compliance file.
5. The email is under 160 words, has one clear next step, and greets the person by the first name in `facts.account.display_name`. End with "[Your name]".
6. Where a fact is missing, write "[UNKNOWN — VERIFY BEFORE SENDING]" in the email and add it to unknown_flags.
7. The text contains tags such as [PERSON_NAME] where identifiers were removed. Never copy a tag or guess what it replaced.

JSON KEYS: recap_bullets, objections, competitors, feature_requests, commitments_made, unknown_flags, email_subject, email_body
```
