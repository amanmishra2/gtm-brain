---
asset_id: context_pricing_and_economics
owner: Sales lead and CX lead
last_updated: 2026-12-08
review_cadence: The day a price or policy changes
---

# Pricing, payment and marketplace economics

Synthetic sample data for CareMatch. Patient prices match gtm-content-engine. This is the only place a price or policy may come from. Gate 2 rejects any dollar or percent figure in a customer-facing draft that is not in the prompt's own files or account data.

## 1. Payment model

- CareMatch is cash pay. It is not in network with any insurer.
- HSA and FSA cards are accepted.
- Patients can download an itemized superbill each month and send it to their insurer. Whether the insurer pays anything back is between the two of them. Never estimate an amount.

## 2. What patients pay

| Item | Price or rule |
|---|---|
| Individual session, first month | $120 for 50 minutes |
| Individual session, after the first month | $145 for 50 minutes |
| Monthly plan | $580 a month for 4 sessions |
| Couples session | $180 for 50 minutes |
| Psychiatry | Not offered |
| Sliding scale | `[TBD — DO NOT GUESS]` |
| Free cancellation | Up to 24 hours before the session |
| Late cancel or no-show | $75. The first one is waived. |
| Bad fit after the first session | We rematch the patient and credit the full price of that session to the next one. One credit per patient. |
| Session lost to a platform fault | Full refund or a free rebook, whichever the patient picks |
| How long a refund takes | 5 to 7 business days to the original card |

Our rates are up to 50% below typical self-pay rates in the cities we serve. Use that line only with the words "up to".

## 3. What therapists earn

| Item | Rate or rule |
|---|---|
| Master's level (LCSW, LMFT, LPC, LPCC) | $95 per individual session |
| Doctoral level (PhD, PsyD) | $110 per individual session |
| Couples session, any license | $125 |
| Platform or membership fee | $0 |
| Payout schedule | Every Friday by ACH, for sessions completed through the Sunday before |
| Late cancel or no-show by the patient | $50 |
| Platform fault | Full session payout |
| Clawbacks | None. We do not bill insurance, so no payer can take money back. |
| If the therapist leaves | Clients may continue with them at no charge to either side. Give 30 days' notice. |
| Verification cost | $0. License, NPI and malpractice checks take up to 5 business days. |
| Higher rate for senior therapists | `[TBD — DO NOT GUESS]` |

The payout is the same in the patient's first month, when the patient pays less.
