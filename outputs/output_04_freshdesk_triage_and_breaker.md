# Output 04: ticket triage and outreach pause

Synthetic example. One patient ticket produced both messages, because it was the third ticket in 24 hours on this therapist's account. The prompt is [`skill_04_ticket_concierge_triage.md`](../prompts/skill_04_ticket_concierge_triage.md).

## Freshdesk private note

```text
GTM BRAIN TRIAGE (private note, the requester cannot see this)
Account: Marcus Bell, PsyD | Stage: Live | Outreach: PAUSED, open support issue
Fill rate (30d): 73.9% | App errors (7d): 12 | Open P1 tickets: 0

Type: B2C_PATIENT | Theme: video_tech | Priority: HIGH

Platform status
12 app errors on this account in the last 7 days, so a platform fault is likely.

Suggested reply
Hi there,

I'm sorry your session froze. That is frustrating, especially in the middle of a conversation that matters.

When a session is lost to a fault on our side, you can choose a full refund or a free rebook. I'm checking your session record now and will confirm which applies. Refunds take 5 to 7 business days to reach your card.

If you would like to rebook, a current version of Chrome, Safari or Edge works best, with other video apps closed. If video fails again, your therapist can switch to phone audio.

Which would you prefer?

Before you send
* Confirm the session ended early and the charge went through.
* Confirm the fault was on our side before you promise the refund.
* Check the record in the internal app before you reply.

Checks: DLP in and out PASS | claims PASS | grounding PASS | prompts at a1b2c3d
```

## Slack alert

The pause is plain code and happens before the model runs. Slack tags the account owner and shows two buttons, Keep paused, and Override and resume. The card has the ticket number and nothing about the patient.

```text
OUTREACH PAUSE: Marcus Bell, PsyD
Trigger: 3 tickets in 24 hours

What happened
* HubSpot gtm_pause_outreach is now TRUE, so sequences that check it will stop.
* Freshdesk ticket: 30417

Recent themes: video_tech, scheduling
```
