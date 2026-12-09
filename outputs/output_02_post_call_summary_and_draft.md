# Output 02: call note and follow-up draft

Synthetic example. The prompt is [`skill_02_post_call_followup.md`](../prompts/skill_02_post_call_followup.md). The therapist's phone number was in the transcript and is in neither output.

## Pinned HubSpot note

```text
CALL TAKEAWAYS: Dana Whitfield, LMFT
Date: 2026-12-02 | Source: GOOGLE_VOICE | Type: THERAPIST_RECRUITING | 22 min | Call ID: call_7f31

Recap
* Wants 8 couples clients a week, evenings only, on top of a daytime Headway caseload.
* Likes the Friday payout and asked who keeps the client if they leave.
* Next step is the onboarding steps and a kickoff time.

Signals
* Objections: who keeps the client
* Competitors: Headway
* Feature requests: Outlook calendar sync
* Commitments made: Send the onboarding steps, Set the profile to evenings only
* To verify: Date when Outlook sync might be available

Checks: DLP in and out PASS | claims PASS | grounding PASS | prompts at a1b2c3d
```

## Gmail draft in the rep's mailbox

Outlook sync has no release date on file, so the draft marks it as unknown instead of promising one. The rep fills that in, removes the banner and sends.

```text
To: dana.whitfield@example.org
Subject: Next steps for your evening couples slots

[AI DRAFT — VERIFY BRACKETED ITEMS & REMOVE THIS LINE BEFORE SENDING]

Hi Dana,

Thanks for walking me through your week. Here is what we covered:

1. Couples sessions pay $125 each, every Friday by ACH, with a $0 platform fee.
2. If you ever leave, your clients can continue with you at no charge to either side.
3. Once you sign, we check your license, NPI and malpractice within 5 business days. The goal is a live profile by day 10.

Calendar sync works with Google Calendar today. Outlook timing: [UNKNOWN — VERIFY BEFORE SENDING].

How many clients you see will depend on your open evenings and local demand, and CA couples is busy right now.

Could you do a 15-minute kickoff this week? Send me two evenings that work.

Best,
[Your name]
```
