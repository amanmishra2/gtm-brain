# The five workflows

Each one is a function in [`app/workflows.py`](../app/workflows.py). Sample results are in [`outputs/`](../outputs/README.md).

| | Workflow | Starts when | Result | Person's part |
|---|---|---|---|---|
| W1 | Pre-call brief | HubSpot books a meeting, or `/brief` | Slack card and pinned HubSpot note | Reads it, clicks Helpful or Flag issue |
| W2 | Post-call notes | A call recording arrives, or `/draft` | HubSpot note and Gmail draft | Edits and sends the email |
| W3 | Closed-won handoff | A deal moves to closed-won | Slack card, then a Freshdesk note | The account owner approves |
| W4 | Ticket triage and outreach pause | A Freshdesk ticket arrives | Private note, and a pause if needed | CX checks the record, edits and replies |
| W5 | Weekly pulse | Monday 8 AM | Slack digest with up to two proposed edits | Marketing opens a pull request for edits worth making |

HubSpot's own workflow decides when "meeting booked" fires. Set it to 15 minutes before the start time.

## W4 in detail

This one has the most to get right, so here is the order it runs in.

```mermaid
sequenceDiagram
    participant FD as Freshdesk
    participant S as gtm-brain
    participant PG as Postgres
    participant DLP as Cloud DLP
    participant C as Claude
    participant HS as HubSpot
    participant SL as Slack

    FD->>S: new ticket
    S->>S: crisis check on the raw text
    alt crisis language
        S->>SL: page CX on-call (ticket ID only)
        S->>FD: set urgent, add a private note
    else no match
        S->>PG: keyed hash of the email or phone
        PG-->>S: account, state, specialty
        opt urgent, or 3 tickets in 24 hours, or CSAT 2.5 or less
            S->>HS: gtm_pause_outreach = true
            S->>SL: card with Keep paused and Override
        end
        S->>DLP: scrub subject and body
        S->>C: scrubbed text, account metrics, policy files
        C-->>S: JSON reply
        S->>DLP: check the reply for identifiers
        S->>S: claims, grounding and schema checks
        S->>FD: private note with a suggested reply
    end
```

The crisis check comes first and uses no outside service, so it works when DLP and Claude are down. The pause uses ticket counts and priority, never text, so it also works without them.

## The other paths

- W1 reads the account and the demand in the therapist's states, scrubs the CRM notes, and posts. If the account has an open support problem, the card says outreach is paused.
- W2 transcribes the recording with Speech-to-Text if no transcript came with it. Only a summary is stored. A CX call with a patient stops after that: no HubSpot note and no draft.
- W3 shows the dossier in Slack. Nothing reaches Freshdesk until the owner clicks Approve. The text pushed is the text on the card.
- W5 gets its counts from SQL. Claude picks what matters and suggests actions.
- A nightly job copies open urgent tickets, active patients and health to HubSpot. It can set a pause and never clears one.

## When a model reply is not usable

The service asks once more and tells Claude what was wrong. If the second reply also fails, it posts the same card with the account data and no AI text. A handoff in that state has no Approve button, and a call in that state gets no draft. The rep is told.
