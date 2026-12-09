# Output 05: weekly marketplace pulse

Synthetic example, posted on Monday at 8 AM. Every count and percentage is computed in [`vw_weekly_pulse.sql`](../sql/bigquery/vw_weekly_pulse.sql). A proposed edit goes live only through a pull request. The prompt is [`skill_05_weekly_marketplace_pulse.md`](../prompts/skill_05_weekly_marketplace_pulse.md).

```text
WEEKLY MARKETPLACE PULSE: 2026-11-30 to 2026-12-07

Patient friction
* Video problems: 18 tickets, up 64%, in NY and CA. Engineering to review the error logs today.
* Insurance questions: 14 tickets, up 8%, in TX and CA. Put the cash-pay and superbill note on the price screen.
* Rematch requests: 9 tickets, down 25%, in CA. No action.

Therapist and partner objections
* Wants insurance clients: 9 calls. Use the approved answer and offer to fill only their cash-pay slots.
* Headway came up on 7 calls. Check which states have its directory fee before you quote it.
* Who keeps the client: 5 calls. Lead with the rule that clients can continue at no charge.

Liquidity watchlist
* Supply-starved: CA couples, 61 hours median wait, 12 unmatched. Start a Clay sprint and trim ad spend.
* Supply-starved: NY trauma and EMDR, 52 hours median wait, 7 unmatched.

Proposed edit to playbooks/battlecards.md
+ - "Who keeps my clients if I leave?" Answer: "They can continue with you at no charge to either side. We ask for 30 days' notice."

Brain health, last 7 days
Assets: 212 | Blocked before posting: 1 | Flagged by the team: 4 | Handoffs approved: 6, rejected: 1

Checks: DLP in and out PASS | claims PASS | grounding PASS | prompts at a1b2c3d
```
