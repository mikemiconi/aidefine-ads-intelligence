"""Exercise the same card and deterministic rubric in source and release layouts."""

import io
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import build

import field_lab
import practice

KEYS = {
    "01": ("MEASURE FIRST", "A2 B5 C1 D3 E1"),
    "02": ("INVESTIGATE", "A4 B3 C3 D2 E1"),
    "03": ("HOLD", "A1 B2 C1 D1 E1"),
    "04": ("BOUNDED TEST", "A3 B4 C3 D4 E2"),
}


class Practice(unittest.TestCase):
    def invoke(self, *args):
        buf = io.StringIO()
        with patch.object(sys, "argv", ["practice.py", *args]), redirect_stdout(buf):
            practice.main()
        return buf.getvalue()

    def test_blind_card_cannot_evaluate(self):
        for cid in KEYS:
            with (
                patch.object(practice, "feedback", side_effect=AssertionError),
                patch.object(practice, "analyze_case", side_effect=AssertionError),
                patch.object(practice, "read_case", wraps=practice.read_case) as reader,
            ):
                out = self.invoke("show", cid)
                reader.assert_called_once_with(cid)
                self.assertIn(f"Caso sintetico {cid}", out)
                self.assertTrue(out.rstrip().endswith("A? B? C? D? E?"))
                for token in (
                    "measurement_",
                    "fixtures/",
                    "→ A",
                    "/100",
                    "Punti per scelta",
                    *field_lab.LABELS.values(),
                ):
                    self.assertNotIn(token, out)
                for fact in (
                    "€240.00",
                    "146",
                    "88",
                    "18",
                    "≥10",
                    "€25.00",
                    "€60.00",
                    "autorizzati €0",
                ):
                    self.assertIn(fact, out)
                for row in practice.options("it").values():
                    for code in row:
                        self.assertEqual(out.split().count(code), 1)

    def test_unknown_and_zero_are_distinct(self):
        missing, zero = (self.invoke("show", k) for k in ("01", "03"))
        self.assertIn("iscrizioni attribuite —", missing)
        self.assertIn("iscrizioni attribuite 0", zero)
        for cid, other in [("01", "03"), ("03", "01")]:
            out = self.invoke("grade", cid, *KEYS[other][1].split())
            self.assertIn(KEYS[cid][0], out)
            self.assertIn("40/100", out)
            self.assertIn("CPA Ads non disponibile", out)
            self.assertIn("proposta massima €0.00", out)

    def test_twin_fact_and_budget_difference(self):
        a, b = (self.invoke("show", cid) for cid in ("02", "04"))
        self.assertEqual(
            a.replace("Caso sintetico 02", "Caso sintetico 04").replace(
                "UTC\n", "Europe/Rome\n", 1
            ),
            b,
        )
        ans = "A3 B3 C3 D4 E2".split()
        bad = self.invoke("grade", "02", *ans)
        self.assertIn("40/100", bad)
        self.assertIn("Solo GA4 usa UTC. Ads e CRM usano Europe/Rome.", bad)
        self.assertIn("CPA Ads €20.00", bad)
        self.assertIn("BLOCKED", bad)
        self.assertIn("proposta massima €0.00", bad)
        self.assertNotIn("BOUNDED TEST", bad)
        aligned = self.invoke("grade", "04", *ans)
        self.assertIn("80/100", aligned)
        self.assertIn("CPA Ads €20.00", aligned)
        self.assertIn("proposta massima €60.00", aligned)
        self.assertIn("autorizzati €0", aligned)
        self.assertIn("approvazione", aligned)
        self.assertIn("manuale", aligned)
        self.assertIn("non avvia né arresta", aligned)

    def test_incomplete_or_untrusted_input_stops_before_solving(self):
        for s in (
            "",
            "A4 B3 C1 D2",
            "A4 A3 C1 D2 E1",
            "A4 B3 C3 D2 E1 E2",
            "A0 B3 C1 D2 E1",
            "A4 B3 C3 D2 E1;exit",
            "A4 B3 C1 D2 E4",
            "I think the CPA is 20",
        ):
            err = io.StringIO()
            with (
                patch.object(practice, "feedback", side_effect=AssertionError),
                patch.object(practice, "analyze_case", side_effect=AssertionError),
                redirect_stderr(err),
                self.assertRaises(SystemExit) as exc,
            ):
                self.invoke("grade", "02", *s.split())
            self.assertEqual(exc.exception.code, 2)
            self.assertNotIn("INVESTIGATE", err.getvalue())
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.invoke("show", "../01")

    def test_all_choice_combinations(self):
        for cid, (verdict, key) in KEYS.items():
            correct = key.split()
            for codes in itertools.product(*practice.options("it").values()):
                ans = practice.parse_choices(list(codes), "it")
                out = practice.feedback(cid, "it", ans)
                total = 20 * sum(x == y for x, y in zip(codes, correct, strict=True))
                self.assertEqual(out.splitlines()[0], f"{cid} · {verdict}")
                self.assertEqual(out.splitlines()[1].split("/")[0], str(total))
                self.assertEqual(out.count("20/20"), total // 20)

    def test_guided_has_no_grade_or_second_case(self):
        for cid, (verdict, _) in KEYS.items():
            with patch.object(practice, "analyze_case", wraps=practice.analyze_case) as ev:
                out = self.invoke("teach", cid)
                ev.assert_called_once()
                self.assertIn(verdict, out)
                self.assertIn("senza voto", out)
                self.assertNotIn("/100", out)
                self.assertEqual(out.count("Caso sintetico"), 1)

    def test_same_score_in_both_languages_and_any_order(self):
        for cid, (verdict, key) in KEYS.items():
            for lang in ("it", "en"):
                a = self.invoke("grade", cid, *key.split(), "--lang", lang)
                b = self.invoke("grade", cid, *reversed(key.lower().split()), "--lang", lang)
                self.assertEqual(a, b)
                self.assertIn(verdict, a)
                self.assertIn("100/100", a)
                self.assertEqual(a.count("20/20"), 5)

    def test_bundle_in_isolated_python_without_solution_import(self):
        tree = build.skill_tree(build.verified())
        with tempfile.TemporaryDirectory() as d:
            with zipfile.ZipFile(io.BytesIO(build.archive("ads-decision", tree))) as archive:
                archive.extractall(d)
            script = Path(d) / "ads-decision/scripts/practice.py"

            def invoke(*args):
                return subprocess.run(
                    [sys.executable, "-I", "-B", str(script), *args],
                    cwd=d,
                    capture_output=True,
                    check=True,
                    text=True,
                    timeout=10,
                ).stdout

            for cid, (_, key) in KEYS.items():
                self.assertEqual(
                    invoke("grade", cid, *key.split()), self.invoke("grade", cid, *key.split())
                )
            (script.parent / "aidefine_ads" / "measurement.py").write_text(
                "raise RuntimeError('No early evaluation')\n"
            )
            for cid in KEYS:
                self.assertEqual(invoke("show", cid), self.invoke("show", cid))

    def test_fixed_rubric_is_tied_to_reviewed_data(self):
        for cid, (verdict, _) in KEYS.items():
            data = practice.load_case(cid)
            res = field_lab.evaluate(data)
            self.assertEqual(field_lab.LABELS[res["action"]], verdict)
            self.assertEqual(
                (
                    res["spend_minor"],
                    res["backend_registrations"],
                    data["min_attributed"],
                    data["target_cpa_minor"],
                    data["test_cap_minor"],
                ),
                (24000, 18, 10, 2500, 6000),
            )
            self.assertEqual(data["currency"], "EUR")
            self.assertEqual(
                data["ads"]["attributed_registrations"],
                {"01": None, "02": 12, "03": 0, "04": 12}[cid],
            )
            self.assertEqual(data["ads"]["scope"], data["backend"]["scope"])
            self.assertEqual(data["ads"]["scope"]["timezone"], "Europe/Rome")
            self.assertEqual(
                data["ga4"]["scope"]["timezone"], "UTC" if cid == "02" else "Europe/Rome"
            )
            self.assertEqual(
                data,
                json.loads(
                    (
                        ROOT / "fixtures" / ("measurement_" + practice.CASES[cid] + ".json")
                    ).read_text()
                ),
            )
