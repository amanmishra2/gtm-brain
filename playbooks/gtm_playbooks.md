---
asset_id: playbook_gtm_execution
owner: Sales, marketing and CX leads
last_updated: 2026-12-08
review_cadence: Monthly
---

# Two-sided GTM playbooks

Synthetic sample data for CareMatch. Skill 03 reads this file to build the launch checklist. Every stage has one owner and one number.

## 1. Therapists: recruit, activate, keep

| Stage | Starts when | Owner | Steps | Target |
|---|---|---|---|---|
| 1. Sourcing | A state and specialty goes supply-starved (section 3) | Supply marketer | Filter NPI and directory data in Clay, then assign owners in HubSpot by state | 60 enriched therapists a week |
| 2. Outreach and screening | A Tier 1 therapist is enriched | Assigned sales rep | 3 emails and 1 call over 10 business days, then a 15-minute screening call | Reply within 24 hours, 8 screens a week per rep |
| 3. Verification and setup | Agreement signed | CX onboarding | Check license, NPI and malpractice, connect the calendar, review the profile | Live by day 10 |
| 4. First bookings | Profile live | CX onboarding | Priority in matching for 14 days, check-in call on day 14 | First booking within 14 days of going live |
| 5. Low fill save | Fill rate under 40% for 14 days | Assigned sales rep with CX | Review the bio, open two evening slots, boost the profile in matching | Contact within 48 hours |

## 2. Patients: intake, book, keep

| Stage | Starts when | Owner | Steps | Target |
|---|---|---|---|---|
| 1. Intake recovery | Intake left unfinished for 2 hours | Lifecycle marketer | One email at 2 hours and one at 24 hours, only with consent and with no health terms in the subject or preview | 15% come back |
| 2. No-show prevention | Session 1 booked | CX concierge | Text reminders 24 hours and 1 hour before, with a video test link | No-shows under 8% |
| 3. Rematch | Patient reports a bad fit | CX concierge | Apply the credit, show 3 new therapists | New matches within 24 hours |
| 4. Second session | No session 2 booked 10 days after session 1 | CX concierge | One check-in message that offers help or a rematch | 60% rebook |

## 3. Balancing supply and demand

The service reads `brain_views.vw_liquidity_pulse` and lists these markets in the Monday digest.

- Supply-starved: the median wait is over 48 hours, or 10 or more patients went unmatched in 7 days. The supply marketer starts a Clay sprint for that state and specialty. The demand marketer cuts ad spend there until the wait is under 48 hours.
- Idle supply: more than 30% of live therapists in a state have been under 30% fill for 14 days. The demand marketer moves spend to that state. CX asks those therapists to open evening and weekend slots.
