# Win, loss, churn and ticket codes

Fixed picklist codes, so nobody has to read free text to count reasons. The sales lead owns the therapist codes and the CX lead owns the patient codes. Sections 1 and 2 feed `raw_clean.win_loss_churn_log` from HubSpot and Freshdesk dropdowns. Thresholds are synthetic.

## 1. Therapist outcomes (HubSpot)

| Outcome | Code | Use it when | Then |
|---|---|---|---|
| Won | `WON_PAYOUT_ECONOMICS` | They signed for the payout and the $0 fee | Standard onboarding |
| Won | `WON_REFERRAL_VELOCITY` | They signed to fill open slots | Priority in matching for 14 days |
| Won | `WON_ADMIN_RELIEF` | They signed to hand off intake and payments | Send the payments guide |
| Lost | `LOST_PAYOUT_TOO_LOW` | They want more than $130 per individual session | Log the rate they asked for |
| Lost | `LOST_WANTS_INSURANCE` | They only want insurance clients | Revisit if we add insurance |
| Lost | `LOST_VERIFICATION_DELAY` | Verification ran past 10 business days | Review the verification queue |
| Lost | `LOST_COMPETITOR_CHOSEN` | They picked Headway, Alma, Grow Therapy or another platform | Update `playbooks/battlecards.md` |
| Churned | `CHURN_LOW_FILL_RATE` | Under 3 sessions a week for 60 days | Review local demand and the bio |
| Churned | `CHURN_TOOL_FRICTION` | They left over calendar or video problems | Add to the product backlog |
| Churned | `CHURN_PAYOUT_ISSUES` | They left over a late or wrong payout | Finance and CX review together |

## 2. Patient outcomes (Freshdesk)

| Stage | Code | Use it when | Then |
|---|---|---|---|
| Drop-off | `DROP_PRICE_SHOCK` | They left at the price screen | Test clearer price copy |
| Drop-off | `DROP_INSURANCE_NOT_ACCEPTED` | They wanted to use insurance | Count by insurer |
| Drop-off | `DROP_WAIT_TIME_TOO_LONG` | The next slot was over 72 hours away | Flag the market as supply-starved |
| Drop-off | `DROP_NO_SPECIALTY_MATCH` | No therapist fit the state and specialty | Add it to the Clay list |
| Rematch | `REMATCH_THERAPIST_FIT` | The style or fit was wrong | Credit and 3 new matches in 24 hours |
| Rematch | `REMATCH_SCHEDULING_CONFLICT` | The therapist's hours changed | Check their calendar sync |
| Churn | `CHURN_TECH_VIDEO_ISSUE` | They left after a video or audio failure | Engineering alert |
| Churn | `CHURN_FINISHED_CARE` | They met their goals | Close the loop, ask for nothing |
| Exclusion | `EXCLUDED_HIGHER_LEVEL_OF_CARE` | They need care we do not offer | Follow the care referral steps |

## 3. Ticket theme tags

Skill 04 picks exactly one per ticket. The list is fixed in `app/models.py`, and CI fails if this table differs.

| Tag | Covers |
|---|---|
| `billing_refund` | Charges, refunds, credits, superbills |
| `payout` | Therapist payouts |
| `pricing` | What something costs |
| `insurance_question` | Whether we take insurance |
| `scheduling` | Booking, moving or canceling a session |
| `calendar_sync` | Google Calendar problems |
| `rematch` | Asking for a different therapist |
| `video_tech` | Video or audio failures |
| `login_access` | Accounts and passwords |
| `credentialing` | License and malpractice checks |
| `other` | Anything else |
