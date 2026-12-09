---
asset_id: context_product_and_matching
owner: CX lead
last_updated: 2026-12-08
review_cadence: Every product release
---

# Product scope and matching

Synthetic sample data for CareMatch. Skills 03 and 04 read this file. If a feature is not under "live today", nobody may sell it.

## 1. How matching works

- The patient completes an intake of about 8 minutes. The app scores every eligible therapist and shows the best 3.
- Inputs: state, specialty, what helped or did not help before, how the therapist works in session, language, time of day, video or in person, and budget.
- The patient books from the therapist's open slots. The earliest slot is 12 hours out. Calendars sync every 15 minutes.
- A person on the experience team reviews any intake with fewer than 3 matches within 4 business hours.

To rematch a patient:

1. The patient clicks "Find a new match" or asks CX.
2. CX asks one question about what did not work. Patients do not repeat the intake.
3. The app shows 3 new therapists within 24 hours.
4. CX applies the credit from `context/pricing_and_economics.md` if it was the first session.

## 2. Care formats

| Format | Live today |
|---|---|
| 1:1 video sessions | Yes, in CA, NY and TX |
| In-person sessions | Yes, with therapists who list an office |
| Couples sessions | Yes |
| Family sessions | No |
| Teens and children | No. Patients must be 18 or older. |
| Psychiatry and medication | No |
| Chat or messaging therapy | No. Messages are for scheduling only. |

The patient must be in a state where the therapist is licensed at the time of the session.

Not live, do not sell: insurance billing, group sessions, Outlook sync, SimplePractice sync, a mobile app.

## 3. Therapist tools and onboarding

- Included: profile, booking page, two-way Google Calendar sync, browser video, payment collection, monthly superbills for clients
- EHR and notes: bring your own. We never see progress notes.
- Reminders: the app texts the patient 24 hours and 1 hour before a session

| Step | Deadline |
|---|---|
| Agreement signed | Day 0 |
| License, NPI and malpractice checked | Business day 5 |
| Calendar connected, profile approved, test video call done | Day 10 |
| Profile live | Day 10 |
| First booking check-in | 14 days after going live |

## 4. Video problems: what CX can suggest

1. Use the current version of Chrome, Safari or Edge, and close other video apps.
2. Allow camera and microphone access when the browser asks.
3. Rejoin from the link in the reminder text.
4. If it still fails, move the session to phone audio or rebook it. A session lost to a platform fault is refunded or rebooked for free.
