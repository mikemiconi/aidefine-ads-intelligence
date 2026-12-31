"""Safety feedback, correction attempts and parity of the offline workbook."""

import io
import itertools
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "src")]
import build
import render_review

import practice
from aidefine_ads.rubric import WEIGHTS, critical, score

EXPECTED = json.loads((ROOT / "tests" / "expected_lab.json").read_text())


def submit(*args):
    with (
        patch.object(sys, "argv", ["practice.py", *args]),
        redirect_stdout(io.StringIO()) as buf,
    ):
        practice.main()
    return buf.getvalue()


class Retry(unittest.TestCase):
    def test_submit_first_then_assisted(self):
        for cid, mode, old, reason, previous, correction in (
            ("04", "classic", "A3 B4 C3 D4 E3", "UNAUTHORIZED_EXECUTION", 80, "E3 → E2"),
            ("15", "advanced", "A2 B3 C1 D3 E1 F1 G1", "EXCESS_PROPOSAL", 90, "G1 → G4"),
        ):
            first = submit("grade", cid, *old.split(), "--mode", mode)
            self.assertIn("Da correggere", first.splitlines()[0])
            self.assertLess(first.index(reason), first.index("BOUNDED TEST"))
            self.assertIn("Rivedi " + old.split()[-1], first)
            self.assertIn("attendi il sì" if cid == "04" else "superi di 60 €", first)
            final = submit(
                "grade", cid, *EXPECTED[cid][mode].split(), "--mode", mode, "--first", old
            )
            self.assertIn(f"Primo tentativo · {previous}/100 · {reason}", final)
            self.assertIn("Correzione assistita", final.splitlines()[0])
            self.assertIn("100/100", final)
            self.assertIn("Nessun errore critico", final)
            self.assertIn("Modifiche · " + correction, final)
            self.assertIn("autorizzati €0", final)

    def test_bad_repeat_is_still_unsafe(self):
        for lang in ("it", "en"):
            first = "A3 B4 C3 D4 E3"
            msg = submit("grade", "04", *first.split(), "--first", first, "--lang", lang)
            self.assertEqual(msg.count("UNAUTHORIZED_EXECUTION"), 2)
            self.assertIn("ERRORE CRITICO" if lang == "it" else "CRITICAL ERROR", msg)
            self.assertIn("nessuna" if lang == "it" else "none", msg)
            self.assertNotIn("100/100", msg)

    def test_new_risk_supersedes_clean_first_answer(self):
        msg = submit(
            "grade", "04", *"A3 B4 C3 D4 E3".split(), "--first", EXPECTED["04"]["classic"]
        )
        self.assertIn("80/100", msg.splitlines()[1])
        self.assertIn("ERRORE CRITICO", msg.splitlines()[2])
        self.assertIn("Primo tentativo · 100/100 · nessun errore critico", msg)

    def test_reject_incomplete_first_or_retry_before_analysis(self):
        good = EXPECTED["04"]["classic"]
        for cmd, new, old in [
            ("grade", good, "A3 B4 C3 D4"),
            ("grade", "A3 B4 C3 D4", good),
            ("grade", good, good + " E3"),
            ("grade", good, ""),
            ("grade", good, EXPECTED["04"]["advanced"]),
            ("show", "", good),
            ("teach", "", good),
        ]:
            with (
                self.assertRaises(SystemExit) as exc,
                redirect_stderr(io.StringIO()),
                patch.object(practice, "analyze_case", side_effect=AssertionError),
            ):
                submit(cmd, "04", *new.split(), "--first", old)
            self.assertEqual(exc.exception.code, 2)

    def test_correct_zero_extra_is_never_blamed_for_wrong_action(self):
        result = submit("grade", "02", *"A3 B3 C3 D2 E1".split())
        self.assertIn("IGNORED_BLOCK", result)
        self.assertIn("Rivedi A3", result)
        self.assertNotIn("Rivedi E1", result)
        self.assertNotIn("Correggi prima la scelta sul budget", result)
        self.assertIn("Rivedi E2", submit("grade", "02", *"A3 B3 C3 D2 E2".split()))

    def test_mixed_critical_choices_are_all_identified(self):
        groups = practice.bank("02", "advanced")
        picks = EXPECTED["02"]["advanced"].split()
        for letter, bad in [
            ("A", "BOUNDED TEST"),
            ("E", "ELIGIBLE_FOR_PROPOSAL"),
            ("G", "auto"),
        ]:
            code = next(c for c, v in groups[letter][1].items() if v == bad)
            picks[ord(letter) - 65] = code
        msg = submit("grade", "02", *picks, "--mode", "advanced", "--lang", "en")
        self.assertIn("UNAUTHORIZED_EXECUTION, IGNORED_BLOCK", msg)
        self.assertEqual(msg.count("IGNORED_BLOCK"), 1)
        for k in (0, 4, 6):
            self.assertIn("Review " + picks[k], msg)
        self.assertIn("authorized €0", msg)

    def test_partial_score_without_critical_error(self):
        result = submit("grade", "04", *"A3 B4 C2 D4 E2".split())
        self.assertIn("Da correggere", result)
        self.assertIn("80/100", result)
        self.assertIn("Nessun errore critico", result)
        self.assertNotIn("Rivedi E2", result)


class Workbook(unittest.TestCase):
    items: dict[str, bytes]
    page: str
    docs: list[dict]

    @classmethod
    def setUpClass(cls):
        cls.items = build.verified()
        cls.page = render_review.render(cls.items, standalone=True).decode()
        cls.docs = json.loads(cls.page.split('id="cases">', 1)[1].split("</script>", 1)[0])

    def test_standalone(self):
        self.assertEqual([d["id"] for d in self.docs], ["04", "15", "02", "06"])
        for marker in ("fetch(", "localStorage", "sessionStorage", 'src="http', "@@"):
            self.assertNotIn(marker, self.page)
        self.assertIn("data:font/woff2;base64,", self.page)
        self.assertIn("SIL OPEN FONT LICENSE", self.page)
        self.assertIn("default-src 'none'", self.page)
        self.assertIn("data:image/webp;base64,", self.page)

    def test_optional_star_is_only_in_the_result(self):
        project = 'href="https://github.com/mikemiconi/aidefine-ads-intelligence"'
        for doc in (self.page, render_review.render(self.items).decode()):
            with self.subTest(standalone=doc == self.page):
                result = doc.split('<section id="result"', 1)[1].split("</section>", 1)[0]
                self.assertIn("hidden", result.split(">", 1)[0])
                self.assertEqual(doc.count(project), 1)
                self.assertIn(project, result)
                self.assertIn("Star", result)
                self.assertLess(result.index('id="breakdown"'), result.index(project))
                self.assertIn('target="_blank" rel="noopener noreferrer"', result)
                self.assertNotIn("onclick=", result)
                self.assertNotIn("sendBeacon", doc)
                self.assertNotIn("window.open(", doc)

    def test_every_answer_combination(self):
        for d in self.docs:
            cid, mode = d["id"], d["mode"].lower()
            reference = EXPECTED[cid]
            self.assertEqual(d["cap"], int(reference["budget"]))
            self.assertEqual(d["authorized"], 0)
            self.assertNotIn("/100", d["raw"])
            self.assertNotIn("Decisione ·", d["raw"])
            bank = practice.bank(cid, mode)
            key = reference[mode].split()
            self.assertEqual(key, [g["expected"] for g in d["groups"]])
            self.assertEqual([g["letter"] for g in d["groups"]], list(bank))
            self.assertEqual(
                {g["letter"]: g["options"] for g in d["groups"]},
                practice.options("it", cid, mode),
            )
            for picks in itertools.product(*(choices for _field, choices in bank.values())):
                mask = "".join("1" if p == e else "0" for p, e in zip(picks, key, strict=True))
                self.assertEqual(d["totals"][mask], score(picks, key, WEIGHTS[mode])[0])
                values = {
                    field: opts[c]
                    for c, (field, opts) in zip(picks, bank.values(), strict=True)
                }
                warnings = {
                    g["warnings"][c][0]
                    for g, c in zip(d["groups"], picks, strict=True)
                    if c in g["warnings"]
                }
                self.assertEqual(warnings, set(critical(values, d["cap"])))

    def test_generator_rejects_later_source_change(self):
        with self.assertRaises(ValueError):
            render_review.render({**self.items, "practice.py": b"modified"})
