# What each team sees

The workflows were sized for a go-to-market team of 11: three in marketing, five in sales and three in CX. At that size every alert tags one person, because an alert to everyone gets read by no one.

| Team | Gets without asking | Does |
|---|---|---|
| Marketing | Monday digest with ticket themes, objections and slow markets | Opens pull requests on `context/` and `playbooks/`, shifts ad spend, starts Clay searches |
| Sales | A brief before each meeting, notes and a draft after each call, a ping when outreach pauses on their account | Edits and sends drafts, approves handoffs |
| CX | A private note on each new ticket, the approved handoff in Freshdesk, the crisis page | Checks the patient in the internal app, edits and sends replies, clears pauses |

## A normal Monday

| Time | What happens |
|---|---|
| 08:00 | The digest lands in `#gtm-weekly`. The team goes through it in a 15-minute standup. |
| 08:30 | Marketing opens one pull request if a proposed edit is worth making. |
| 09:45 | A rep's brief arrives 15 minutes before the 10:00 call. |
| 10:35 | The call note is in HubSpot and the draft is in Gmail. |
| 13:30 | A third ticket in a day pauses outreach to one therapist and pings the owner. |
| 15:30 | A deal closes. The owner approves the handoff and CX starts onboarding. |

## Slack

Two channels. `#gtm-alerts` is for things someone must act on. `#gtm-weekly` is for the digest.

| Command | What it does |
|---|---|
| `/brief dana@example.org` | Shows the brief to you only |
| `/draft dana@example.org thank them and send payout details` | Saves a draft in the account owner's Gmail |
| `/pause dana@example.org waiting on a refund` | Pauses outreach in HubSpot and posts who did it and why |
| `/resume dana@example.org` | Clears the pause and logs who did it |

A partner is looked up by domain instead of email.

| Buttons | On | Effect |
|---|---|---|
| Approve and push to Freshdesk, Reject | Handoff card | Only the account owner can use them. The card is replaced after one click. |
| Keep paused, Override and resume | Outreach pause card | Resume clears the flag and is logged |
| Helpful, Flag issue | Brief and digest | One row in `raw_clean.asset_audit_log` |

Resume is a decision about today. If the account still has an urgent ticket open that night, the sync pauses it again.

Not built: editing a handoff inside Slack. Reject it, fix the deal in HubSpot and send it through again.
