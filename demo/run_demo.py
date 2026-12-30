"""Zero-key CLI demo exercising GTM Brain v2 workflows with synthetic Harbor Care data.

Run with:
    python3 -m demo.run_demo
"""

from __future__ import annotations

import json
from pathlib import Path

from demo.gates import (
    evaluate_circuit_breaker,
    hash_identifier,
    run_inbound_gates,
    run_outbound_gates,
)

ROOT = Path(__file__).resolve().parent.parent


def _load_json(rel_path: str) -> dict:
    return json.loads((ROOT / rel_path).read_text(encoding="utf-8"))


def main() -> None:
    partner = _load_json("examples/partner_360_record.json")
    brief = _load_json("examples/pre_call_brief_output.json")
    webhook = _load_json("examples/freshdesk_webhook.json")

    print("=" * 78)
    print("GTM BRAIN v2 — ZERO-KEY SYNTHETIC DEMO (Harbor Care Clinics)")
    print("=" * 78)

    # 1. Pre-Call Brief (Workflow 1)
    print("\n[1] WORKFLOW 1: PRE-CALL PARTNER BRIEF (Tier 1 -> Slack + HubSpot)")
    print(f"    Partner:   {brief['partner_name']} ({brief['partner_domain']})")
    print(f"    ARR / EHR: ${partner['arr']:,} | {partner['ehr_stack']} | Status: {brief['outreach_status']}")
    print(f"    Telemetry: {brief['patient_telemetry_summary']}")
    print(f"    Top Q:     {brief['discovery_questions'][0]}")

    # 2. Inbound Freshdesk Ticket + Hash Lookup + Circuit Breaker (Workflow 4)
    print("\n[2] WORKFLOW 4: FRESHDESK TICKET SCRUB + OUTREACH CIRCUIT BREAKER")
    email_hash = hash_identifier(webhook["requester_email"])
    inbound = run_inbound_gates(webhook["description"])
    print(f"    Hash Lookup:   SHA-256({webhook['requester_email']}) -> {email_hash[:16]}... -> harborcare.org")
    print(f"    Scrubbed Body: {inbound.scrubbed_text}")

    spiked_partner = {**partner, "tickets_24h": 4, "app_errors_7d": 21}
    should_pause, reasons = evaluate_circuit_breaker(spiked_partner)
    print(f"    Circuit Breaker: gtm_pause_outreach={should_pause} | Triggers: {', '.join(reasons)}")

    # 3. Gate 2 Claims Linter Blocking an Unsafe Outbound Draft
    print("\n[3] GATE 2: PROHIBITED CLAIMS LINTER (Blocking Unsafe Draft)")
    unsafe_draft = "Our FDA-cleared portal guarantees 100% HIPAA audit-proof compliance!"
    outbound = run_outbound_gates(unsafe_draft)
    print(f"    Draft Passed: {outbound.passed} | Violations Blocked: {', '.join(outbound.violations)}")

    # 4. Tier 0 Clinical Emergency Bypass
    print("\n[4] TIER 0: CLINICAL EMERGENCY BYPASS (No LLM Call)")
    crisis_ticket = "I am having severe chest pain and shortness of breath after my visit."
    crisis_result = run_inbound_gates(crisis_ticket)
    print(
        f"    Emergency Bypass: {crisis_result.emergency_bypass} | "
        f"Action: Route directly to clinical care team + alert #gtm-alerts"
    )
    print("\n" + "=" * 78)


if __name__ == "__main__":
    main()
