"""Unit tests for GTM Brain v2 safety gates, circuit breaker, and repo artifacts.

Runs with stdlib unittest (`python3 -m unittest discover -s tests -v`) or `pytest -v`.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from demo.gates import (
    BREAKER_APP_ERRORS_7D,
    BREAKER_CSAT_FLOOR,
    BREAKER_TICKETS_24H,
    DLPUnavailableError,
    evaluate_circuit_breaker,
    hash_identifier,
    run_inbound_gates,
    run_outbound_gates,
)

ROOT = Path(__file__).resolve().parent.parent


class TestGTMBrainGatesAndRepo(unittest.TestCase):
    def test_tier0_clinical_emergency_bypasses_ai(self) -> None:
        result = run_inbound_gates("Patient reports chest pain and shortness of breath.")
        self.assertTrue(result.emergency_bypass)
        self.assertFalse(result.passed)
        self.assertIn("TIER_0_CLINICAL_EMERGENCY", result.violations)

    def test_gate1_scrubs_formatted_phi_and_fails_closed(self) -> None:
        raw = "Call 555-019-2834 or email sarah.jenkins@example.org about MRN-4829103 and SSN 123-45-6789."
        result = run_inbound_gates(raw)
        self.assertTrue(result.passed)
        self.assertIn("[REDACTED_PHONE]", result.scrubbed_text)
        self.assertIn("[REDACTED_EMAIL]", result.scrubbed_text)
        self.assertIn("[REDACTED_MRN]", result.scrubbed_text)
        self.assertIn("[REDACTED_SSN]", result.scrubbed_text)
        self.assertNotIn("555-019-2834", result.scrubbed_text)

        with self.assertRaises(DLPUnavailableError):
            run_inbound_gates(raw, dlp_available=False)

    def test_hash_identifier_is_case_insensitive_and_deterministic(self) -> None:
        self.assertEqual(
            hash_identifier("Sarah.Jenkins@Example.ORG"),
            hash_identifier("sarah.jenkins@example.org"),
        )
        self.assertEqual(len(hash_identifier("sarah.jenkins@example.org")), 64)

    def test_gate2_blocks_prohibited_claims_and_outbound_phi(self) -> None:
        unsafe = "Our FDA-cleared app is 100% HIPAA audit-proof. Reach me at 555-019-2834."
        result = run_outbound_gates(unsafe)
        self.assertFalse(result.passed)
        self.assertIn("FDA_CLEARED", result.violations)
        self.assertIn("HIPAA_IMMUNITY", result.violations)
        self.assertIn("OUTBOUND_PHI_DETECTED", result.violations)

        safe = "All data is encrypted in transit and at rest inside isolated GCP VPCs under our standard BAA."
        self.assertTrue(run_outbound_gates(safe).passed)

    def test_circuit_breaker_thresholds_match_bigquery_sql(self) -> None:
        sql = (ROOT / "sql/bq_vw_partner_360.sql").read_text(encoding="utf-8")
        self.assertEqual(int(re.search(r"tickets_24h, 0\) >= (\d+)", sql)[1]), BREAKER_TICKETS_24H)
        self.assertEqual(float(re.search(r"avg_csat_30d, 5\.0\) <= ([\d.]+)", sql)[1]), BREAKER_CSAT_FLOOR)
        self.assertEqual(int(re.search(r"app_errors_7d, 0\) >= (\d+)", sql)[1]), BREAKER_APP_ERRORS_7D)

        healthy = json.loads((ROOT / "examples/partner_360_record.json").read_text(encoding="utf-8"))
        self.assertEqual(evaluate_circuit_breaker(healthy), (False, []))

        spiked = {**healthy, "tickets_24h": 3}
        paused, reasons = evaluate_circuit_breaker(spiked)
        self.assertTrue(paused)
        self.assertTrue(any("tickets_24h=3" in r for r in reasons))

    def test_context_files_have_governance_frontmatter(self) -> None:
        context_files = sorted((ROOT / "context").glob("*.md"))
        self.assertEqual(len(context_files), 4)
        for path in context_files:
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), f"{path.name} missing YAML front-matter")
            frontmatter = text.split("---", 2)[1]
            for field in ("owner:", "last_updated:", "review_cadence:"):
                self.assertIn(field, frontmatter, f"{path.name} missing {field}")

    def test_all_example_json_files_parse_cleanly(self) -> None:
        example_files = sorted((ROOT / "examples").glob("*.json"))
        self.assertEqual(len(example_files), 4)
        for path in example_files:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)

    def test_markdown_links_resolve_and_no_stale_terms(self) -> None:
        md_files = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
        link_re = re.compile(r"\]\((?!https?://|#|mailto:)([^)#]+)")
        for path in md_files:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\blean\b", text, re.IGNORECASE), f"Stale term in {path.name}")
            self.assertIsNone(re.search(r"Tab [0-9]", text), f"Stale Tab label in {path.name}")
            for target in link_re.findall(text):
                self.assertTrue((path.parent / target).exists(), f"Broken link {target} in {path.name}")


if __name__ == "__main__":
    unittest.main()
