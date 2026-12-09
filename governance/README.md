# Governance: three gates

Every AI-written message passes the same checks, and every check that can stop a message fails closed. [`approval_gate_matrix.md`](approval_gate_matrix.md) lists what needs whose approval.

```mermaid
flowchart TD
    T[Ticket or CX call] --> C{Tier 0: crisis language?}
    E[Sales call or CRM event] --> A
    C -- yes --> H[Page CX on-call. No AI.]
    C -- no --> A{Gate 1A: DLP scrub}
    A -- error or timeout --> X1[Stop. Alert the team.]
    A -- clean text --> M[Claude on Vertex AI]
    M --> B{Gate 1B: DLP check of the reply}
    B -- any identifier, or DLP down --> X2[Block. Alert names the type only.]
    B -- clean --> G{Gate 2: claims, grounding, schema}
    G -- fails twice --> F[Post the data with no AI text]
    G -- passes --> R{Gate 3: who decides?}
    R -- internal card --> P[Post it, with feedback buttons]
    R -- goes to a customer --> D[Draft or private note. A person sends it.]
    R -- changes another team's work --> S[Slack approval by the owner]
    R -- changes a rule or prompt --> PR[Pull request and CI]
```

## What each check does

| Check | Code | Catches | Misses |
|---|---|---|---|
| Crisis | `detect_clinical_crisis` | A list of phrases about self-harm, harm to others, overdose and medical emergencies | Anything phrased another way. CX still reads every ticket. |
| Gate 1A | `DLPFirewall.scrub_inbound` | 16 Cloud DLP types plus patient IDs, dates, ages, places and links | What DLP misses. It is a classifier, not a proof. |
| Gate 1B | `DLPFirewall.verify_outbound` | Any identifier in the reply except the account's own name and email and its owner's email | Same |
| Claims | `lint_prohibited_claims` | Seven kinds of banned claim, listed in [`outbound_and_compliance_rules.md`](../playbooks/outbound_and_compliance_rules.md) | A banned claim in new words |
| Grounding | `check_grounding` | A dollar or percent figure, or a citation, that is in no source. In a customer email, a price the customer said does not count as a source. | A wrong count or a wrong sentence |
| Schema | Pydantic classes in `app/models.py` | Missing, extra or wrongly typed fields | |

The gaps in the last column are why a person sends every message to a customer.

## When something breaks

- DLP is down or takes over 2 seconds: the workflow stops, writes a `BLOCKED` audit row and tells `#gtm-alerts`. The ticket is still in Freshdesk for CX.
- Claude is down, refuses or fails Gate 2 twice: the card is posted with data only.
- HubSpot is down during a pause: the card says the pause failed and asks for it by hand.
- Slack is down during a crisis: the ticket is still set to urgent, and the webhook returns an error so Freshdesk can retry.
- Postgres is down: the ticket is triaged with no account.

## Audit log

`raw_clean.asset_audit_log` gets one row for each card, block, approval and feedback click. A row has the workflow, the account, the prompt's Git commit, the model, the result of each gate and who approved it. Rows are only added. The service never stores the text of a card there.
