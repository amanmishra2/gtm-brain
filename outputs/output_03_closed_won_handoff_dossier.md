# Output 03: closed-won handoff

Synthetic example. Slack tags the account owner and shows two buttons, Approve and push to Freshdesk, and Reject. Only the owner can use them. On approval the same text is added to the top of the Freshdesk company note. The prompt is [`skill_03_closed_won_handoff.md`](../prompts/skill_03_closed_won_handoff.md).

```text
CLOSED-WON HANDOFF: Dana Whitfield, LMFT
Type: THERAPIST_SUPPLY | States: CA | Deal: deal_5520
Signed: 2026-12-04 | Target go-live: 2026-12-14

Commercial snapshot
Standard therapist agreement. Cash-pay couples clients, evenings only. Keeps Headway for daytime insurance clients.

What we promised
* Profile set to evenings only (call_7f31)
* Onboarding steps sent by sales (call_7f31)

Setup
Google Calendar for the practice. EHR: [UNKNOWN — CONFIRM ON KICKOFF]. License and malpractice check: [UNKNOWN — CONFIRM ON KICKOFF].

People
* Dana Whitfield, LMFT: therapist and only contact

Watch-outs
* Wants 8 clients a week. That is a goal, not a promise. No volume was guaranteed.
* Uses Outlook at home. Outlook sync is not live, so connect the Google Calendar.

First 14 days
[ ] Day 0: send the welcome email and ask for license, NPI and malpractice documents
[ ] Business day 5: finish the license, NPI and malpractice checks
[ ] Day 10: calendar connected, test video call done, profile approved and live with evening slots only
[ ] 14 days after going live: first booking check-in

Sources: context/product_and_matching.md, playbooks/gtm_playbooks.md, deal_5520, call_7f31

Checks: DLP in and out PASS | claims PASS | grounding PASS | prompts at a1b2c3d
```
