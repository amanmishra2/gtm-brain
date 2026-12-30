---
owner: Compliance & CX Lead
last_updated: 2026-12-29
review_cadence: monthly
---

# Prohibited Claims, Clinical Guardrails & Compliance Safety Rules

## 1. Absolute Clinical Safety Prohibitions (Zero Exceptions)

- **NEVER Provide Medical Advice:** Never evaluate, diagnose, triage, or recommend treatment for any clinical symptom or medical condition.
- **NEVER Interpret Clinical Data:** Never interpret lab results, imaging reports, vital signs, or prescription instructions.
- **Tier-0 Emergency Routing Protocol:** If inbound text contains emergency indicators (`chest pain`, `shortness of breath`, `suicide`, `overdose`, `severe bleeding`), bypass all AI workflows, flag as Tier-0 Emergency, alert `#gtm-alerts`, and display: *"If you are experiencing a medical emergency, please call 911 or visit the nearest emergency room immediately."*

## 2. Regulatory & Legal Representation Rules

- **No FDA Clearance Claims (`FDA_CLEARED`):** Never describe the software as an "FDA-cleared medical device" or as possessing clinical decision support (CDS) authorization.
- **No Legal Immunity Guarantees (`HIPAA_IMMUNITY`):** Never claim our software guarantees regulatory compliance or audit immunity under HIPAA, HITECH, or state privacy laws.
- **Metric Attribution (`UNATTRIBUTED_ACTIVATION`):** Never quote patient activation rates above 85% without attributing the metric to a specific approved partner case study.

## 3. Commercial & Competitive Ethics

- **No Direct Disparagement:** Never make unverified derogatory claims about competitors; frame comparisons around architectural models (SMS-first workflows vs. legacy portals).
- **Honest Technical Boundaries:** Never claim turnkey integration with an EHR platform without verifying its status in internal technical documentation.
