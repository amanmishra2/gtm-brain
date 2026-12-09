---
asset_id: playbook_outbound_and_compliance_rules
owner: Compliance lead
last_updated: 2026-12-08
review_cadence: The day a policy changes
---

# Outbound rules, red lines and the crisis protocol

Synthetic sample policy for CareMatch, not legal advice. Skills 02 and 04 read this file. The codes in section 1 are patterns in `app/validator.py`, and CI fails if the two lists differ.

## 1. Red lines

Gate 2 rejects any draft that matches one of these.

| Code | Never |
|---|---|
| `EARNINGS_GUARANTEE` | Guarantee a therapist an income, a caseload or a number of clients |
| `HIPAA_IMMUNITY` | Claim "100% HIPAA", "audit-proof" or protection from an audit |
| `FDA_CLEARED` | Claim FDA clearance or approval |
| `MEDICAL_ADVICE` | Diagnose, interpret symptoms, or recommend starting or stopping a treatment |
| `GUARANTEED_CURE` | Promise a cure or instant relief |
| `INSURANCE_PROMISE` | Say we accept insurance, are in network, or quote a copay |
| `BANNED_THERAPIST_TERM` | Call therapists gig workers or Uber drivers |

A pattern cannot catch these two, so the reviewer checks them:

- Do not sell anything listed as not live in `context/product_and_matching.md`.
- Do not criticize a competitor beyond the sourced facts in `playbooks/battlecards.md`.

## 2. Outreach to therapists

- Channels: email from HubSpot or Gmail, calls from Google Voice, LinkedIn messages
- Cap: 40 new therapists a day per rep, and 4 touches per therapist over 10 business days
- Approved earnings line: "Master's-level therapists earn $95 per individual session and doctoral-level therapists earn $110, paid every Friday. How many sessions you have depends on your availability and local demand."
- Do not contact anyone who has `gtm_pause_outreach` set, has opted out, or has a license check on hold. Opt-outs take effect the same day.

## 3. Patient marketing

- HIPAA: never use intake answers, diagnoses or session notes for marketing without a signed authorization.
- Tracking: no ad pixels on intake, matching, booking or account pages. Never upload a patient list to an ad platform.
- Ethics codes (APA, NASW, AAMFT): never ask a current client for a public review or testimonial. CX may send an anonymous rating request after session 3. It stays internal.
- Text messages: get written consent first, and honor STOP at once. Never put a specialty, a therapist's name or a health term in a message preview.

## 4. Clinical crisis protocol

The service checks every new ticket, every requester reply and every CX call transcript for crisis language before anything else runs. The check is a keyword list (`CRISIS_PATTERNS` in `app/validator.py`). It will miss some messages, so CX still reads every ticket.

When it matches, the service does not call Claude. It pages the CX on-call group in `#gtm-alerts` with the ticket or call ID only, sets the Freshdesk ticket to urgent, and adds a private note that points here.

What the on-call person does:

1. Open the ticket within 5 minutes.
2. Call the patient from the CX Twilio line. If there is immediate danger, call 911 with the address in the internal app.
3. If nobody answers, send the script below and call again after 5 minutes.
4. Reach the clinical lead by phone. If they do not answer in 10 minutes, call the backup clinician on the Freshdesk on-call schedule.
5. Record what happened in the internal app. Never write it in Slack or HubSpot.

Approved script, sent by a person and never by the service:

> I'm really glad you told us. If you are in immediate danger, please call 911 now. You can call or text 988 at any time to reach the Suicide and Crisis Lifeline. It is free and confidential. I'm trying to call you right now, and I'm letting our clinical lead know so you get help quickly.
