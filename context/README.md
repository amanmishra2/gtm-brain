# Context: who we sell to and what we sell

Four files of company facts. The service loads them into every prompt that needs them, and Claude may quote a price or policy only if it is here.

The company is CareMatch, an anonymized two-sided mental health marketplace. It is the same sample company that [gtm-content-engine](https://github.com/amanmishra2/gtm-content-engine) uses. Patient prices and the matching story are shared with that repo. Payouts, SLAs, states, names and thresholds were written for this one and are synthetic.

| File | Owner | Loaded by | Review |
|---|---|---|---|
| [`icp_and_personas.md`](icp_and_personas.md) | Sales lead and growth marketer | Skill 01 | Quarterly, and before a state launch |
| [`positioning_and_value_prop.md`](positioning_and_value_prop.md) | Content marketer | Skill 02 | Quarterly |
| [`pricing_and_economics.md`](pricing_and_economics.md) | Sales lead and CX lead | Skills 01, 02, 04, 05 | The day a price or policy changes |
| [`product_and_matching.md`](product_and_matching.md) | CX lead | Skills 03, 04 | Every product release |

## When a fact is not decided

Write `[TBD — DO NOT GUESS]` in its place. The prompts tell Claude to answer `UNKNOWN — VERIFY BEFORE SENDING` when it meets that string. Never leave a template placeholder: `python -m app.validator` fails the build on one.
