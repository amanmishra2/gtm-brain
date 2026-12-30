# 02: B2B2C Patient Data & HIPAA Architecture

## 2.1 The Two Ironclad B2B2C Rules (Roll-Up & Scrub)

In a B2B2C healthcare model, commercial teams need account health, adoption, and support-friction visibility without ever touching Protected Health Information (PHI). Two mechanical boundaries enforce this split:

```mermaid
flowchart TB
    subgraph Care["B2C Patient / Care Perimeter (PHI Allowed)"]
        C1["End-Patients submitting support tickets"]
        C2["Direct SMS & Inbound Voice calls"]
        C3["Internal Clinical App & Core Cloud SQL DB"]
        C4["Unredacted Clinical Transcripts & Tickets"]
    end

    subgraph Rules["The Two Ironclad Structural Rules"]
        R1["RULE 1: THE ROLL-UP RULE (Structured Data)\n• Cloud SQL exposes ONLY analytics.vw_partner_metrics\n• Enforces COUNT(DISTINCT patient_id) >= 5 k-anonymity\n• Read-only role bq_gtm_readonly has zero table access"]
        R2["RULE 2: THE SCRUB RULE (Unstructured Text & Telephony)\n• Cloud Run intercepts 100% of Freshdesk, Twilio & Voice payloads\n• Google Cloud DLP masks all 18 HIPAA Safe Harbor identifiers\n• Attachments dropped instantly; raw payload discarded from memory"]
    end

    subgraph Core["De-Identified Analytics & Inference"]
        BQ[("BigQuery: raw_clean & brain_views")]
        Vertex["Vertex AI: Claude 3.5 (BAA + ZDR)"]
        BQ --> Vertex
    end

    subgraph Commercial["B2B Commercial / GTM Perimeter (Zero Raw PHI)"]
        G1["10–15 Person Team (Sales, Marketing, CX)"]
        G2["HubSpot CRM (Accounts, Deals, Pipelines)"]
        G3["Slack Channels (#gtm-alerts, #gtm-weekly)"]
        G4["Staged Commercial Follow-Up Gmail Drafts"]
    end

    Care -->|Incoming Structured & Unstructured Data| Rules
    Rules -->|Scrubbed Tables & Aggregate Views| Core
    Core -->|Clean Outbound Context| Commercial
```

### Rule 1: The Roll-Up Rule (Cloud SQL → BigQuery)

- **Role-level isolation:** `bq_gtm_readonly` has `REVOKE ALL` on `public.*` and `SELECT` exclusively on `analytics.vw_partner_metrics`.
- **Partner-level aggregation only:** Rows group strictly by `partner_id` and `partner_domain`; individual patient rows never leave PostgreSQL.
- **k-anonymity floor:** Cohorts with `< 5` distinct patients return `0` to prevent re-identification on newly launched micro-partners.
- **Internal VPC transit:** BigQuery queries the view via an encrypted GCP Cloud SQL Federated Connection.

### Rule 2: The Scrub Rule (Inbound & Outbound Text)

- **Ingress interception:** All Freshdesk, Twilio, and Google Voice webhooks route through `app/dlp.py` before persistence or LLM inference.
- **Safe Harbor masking:** Google Cloud DLP scans for all 18 HIPAA Safe Harbor identifiers (names, contact info, dates, SSNs, MRNs, account/device IDs, IPs, URLs, etc.) and replaces matches with surrogate tokens (`[REDACTED_NAME]`, `[REDACTED_PHONE]`, `[REDACTED_MRN]`).
- **Attachment drop:** File attachments (PDFs, images, clinical exports) are never downloaded or stored—only logged as `has_attachment = TRUE`.
- **Symmetric egress check:** Every Claude output passes Cloud DLP again before reaching Slack, HubSpot, Freshdesk, or Gmail.

---

## 2.2 Copy-Ready PostgreSQL & BigQuery SQL

Standalone SQL files are maintained in [`sql/`](../sql/):

- [`sql/postgres_vw_partner_metrics.sql`](../sql/postgres_vw_partner_metrics.sql) — Cloud SQL partner roll-up view with `>= 5` k-anonymity floor and `bq_gtm_readonly` grants.
- [`sql/bq_raw_clean_ddl.sql`](../sql/bq_raw_clean_ddl.sql) — BigQuery `raw_clean` schema (`hubspot_accounts`, `freshdesk_tickets_clean`, `calls_clean`, `asset_audit_log`).
- [`sql/bq_vw_partner_360.sql`](../sql/bq_vw_partner_360.sql) — BigQuery `brain_views.vw_partner_360` joining HubSpot, 30-day support aggregates, live PostgreSQL federated metrics, and deterministic `should_pause_outreach` circuit-breaker logic.

---

## 2.3 B2B2C Identity Joining (SHA-256 Hash Lookup)

When a patient submits a ticket from a personal email (`sarah.jenkins@gmail.com`) or texts Twilio from a personal phone, Cloud Run attributes the interaction to the right partner clinic without persisting PHI:

```mermaid
flowchart TD
    Inbound["Inbound B2C Interaction (Ticket / Call / SMS)\nContains requester personal email or phone"]
    Step1["Step 1: Cloud Run Memory Ingestion\n• Extract raw email/phone into transient memory (never written to disk)\n• Compute SHA-256 hash of lowercase email or E.164 phone"]
    Step2["Step 2: Care Perimeter Lookup Query\n• Run read-only SQL lookup in GCP Cloud SQL\n• Match email_hash or phone_hash against public.patients\n• Returns ONLY partner_domain (e.g., harborcare.org)"]
    Step3["Step 3: Volatile Memory Purge & Inbound DLP\n• Attach partner_domain to payload record\n• Immediately discard raw email, phone, and patient hash\n• Pass body through Google Cloud DLP (app/dlp.py) to mask 18 Safe Harbor IDs\n• Set ticket_type = B2C_PATIENT"]
    Step4["Step 4: BigQuery Persistence & GTM Surfacing\n• Persist de-identified record into raw_clean.freshdesk_tickets_clean\n• GTM team sees Harbor Care authentication friction without patient identity or medical history"]

    Inbound --> Step1 --> Step2 --> Step3 --> Step4
```

### Care-Perimeter Hash Lookup Query (Step 2)

```sql
SELECT o.partner_domain, o.partner_id
FROM public.patients p
JOIN public.organizations o ON o.partner_id = p.partner_id
WHERE p.email_hash = digest(LOWER($1), 'sha256')
   OR p.phone_hash = digest($2, 'sha256')
LIMIT 1;
```

### De-Identified BigQuery Record (Step 4)

```json
{
  "ticket_id": "84920",
  "partner_domain": "harborcare.org",
  "ticket_type": "B2C_PATIENT",
  "dlp_scrubbed_summary": "Patient cannot reset password on portal..."
}
```

---

[Previous: 01 — Single-Brain Architecture](01-architecture.md) | [Back to README](../README.md) | [Next: 03 — Core Workflows & System Interactions](03-core-workflows-and-interactions.md)
