"""Run with python3 -m unittest discover -s tests -v."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from field_lab import evaluate, render

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return json.loads((ROOT / "fixtures" / f"measurement_{name}.json").read_text())


class LabTest(unittest.TestCase):
    def test_missing_is_not_zero(self):
        r = evaluate(fixture("missing"))
        self.assertEqual(r["action"], "measure_first")
        self.assertIsNone(r["attributed"])
        self.assertIsNone(r["cpa_minor"])
        self.assertIn("not measured or not comparable", render(r))

    def test_verified_cpa_and_bounded_decision(self):
        r = evaluate(fixture("verified"))
        self.assertEqual(r["action"], "bounded_test")
        self.assertEqual(r["cpa_minor"], 2000)
        self.assertEqual(r["test_cap_minor"], 6000)
        self.assertIn("not incremental lift", render(r))

    def test_measured_zero(self):
        r = evaluate(fixture("zero"))
        self.assertEqual(r["action"], "hold")
        self.assertIsNone(r["cpa_minor"])
        self.assertIn("attributed registrations: 0", render(r))

    def test_scope_mismatch(self):
        for key in ("timezone", "end", "campaign"):
            with self.subTest(key=key):
                f = fixture("verified")
                f["ga4"]["scope"][key] = {
                    "timezone": "UTC",
                    "end": "2027-01-09",
                    "campaign": "another-campaign",
                }[key]
                r = evaluate(f)
                self.assertEqual(r["action"], "investigate")
                self.assertIsNone(r["cpa_minor"])

    def test_wrong_event_with_numeric_count(self):
        f = fixture("verified")
        f["ads"]["event_name"] = "page_view"
        r = evaluate(f)
        self.assertEqual(r["action"], "measure_first")
        self.assertIsNone(r["cpa_minor"])

    def test_small_sample_is_not_scale(self):
        f = fixture("verified")
        f["ads"]["attributed_registrations"] = 4
        self.assertEqual(evaluate(f)["action"], "hold")

    def test_above_target_is_hold_despite_volume(self):
        f = fixture("verified")
        f["ads"]["spend_minor"] = 48000
        self.assertEqual(evaluate(f)["action"], "hold")

    def test_bad_numeric_rejected(self):
        f = fixture("verified")
        f["ads"]["clicks"] = -1
        with self.assertRaises(ValueError):
            evaluate(f)

    def test_cli_examples_exit_and_no_causality_claim(self):
        for name, action in (
            ("missing", "MEASURE FIRST"),
            ("verified", "BOUNDED TEST"),
            ("zero", "HOLD"),
            ("mismatch", "INVESTIGATE"),
        ):
            with self.subTest(name=name):
                run = subprocess.run(
                    [sys.executable, "field_lab.py", f"fixtures/measurement_{name}.json"],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertIn(f"Decision: {action}", run.stdout)
                self.assertIn("Platform attribution is not incremental lift", run.stdout)

    def test_cli_bad_input(self):
        run = subprocess.run(
            [sys.executable, "field_lab.py", "fixtures/nonexistent.json"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(run.returncode, 2)
        self.assertIn("Invalid fixture:", run.stderr)
