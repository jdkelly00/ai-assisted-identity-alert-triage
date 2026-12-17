import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evaluate import compare, load_tickets
from triage import ROOT, baseline_ticket, load_cases, utc_timestamp


class LabTests(unittest.TestCase):
    def test_baseline_matches_all_six_evaluation_cases(self):
        cases = load_cases(ROOT / "data/evaluation")
        expected = load_tickets(ROOT / "data/evaluation/expected.json")
        actual = {case["case_id"]: baseline_ticket(case) for case in cases}
        results, extras = compare(expected, actual)
        self.assertEqual(len(results), 6)
        self.assertEqual(extras, [])
        self.assertTrue(all(row["disposition_correct"] for row in results))
        self.assertTrue(all(row["evidence_exact"] for row in results))

    def test_at_cutoff_escalates_without_using_future_snapshot(self):
        cases = {case["case_id"]: case for case in load_cases(ROOT / "data/evaluation")}
        case = cases["E-S05"]
        self.assertEqual(case["sign_in"]["timestamp"], case["offboarding_cutoff"]["timestamp"])
        self.assertIsNone(case["access_snapshot"])
        self.assertEqual(baseline_ticket(case)["disposition"], "escalate")

    def test_timezone_is_required(self):
        with self.assertRaisesRegex(ValueError, "with timezone"):
            utc_timestamp("2026-12-11T12:00:00", "TEST-01")

    def test_scoring_reports_missing_and_extra_evidence(self):
        expected = {"TEST": {"disposition": "review", "evidence_ids": ["T-S01"]}}
        submitted = {"TEST": {"disposition": "escalate", "evidence_ids": ["T-S99"]}}
        results, _ = compare(expected, submitted)
        self.assertFalse(results[0]["disposition_correct"])
        self.assertFalse(results[0]["evidence_exact"])
        self.assertEqual(results[0]["missing_ids"], ["T-S01"])
        self.assertEqual(results[0]["unexpected_ids"], ["T-S99"])

    def test_command_line_emits_three_development_cases(self):
        with tempfile.TemporaryDirectory() as output_dir:
            subprocess.run(
                [sys.executable, str(ROOT / "triage.py"), "--output-dir", output_dir],
                check=True,
                capture_output=True,
                text=True,
            )
            output = Path(output_dir)
            self.assertEqual(len(json.loads((output / "evidence.json").read_text())), 3)
            self.assertTrue((output / "baseline.json").is_file())
            self.assertIn("D-S01", (output / "ai_input.md").read_text())


if __name__ == "__main__":
    unittest.main()
