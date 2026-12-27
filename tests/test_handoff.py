"""Practice before transfer, without leaking any operator reminders into fresh cards."""

import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
import practice
from aidefine_ads import handoff
from aidefine_ads.lab import IDS, read_case

OK = "36 0 signed once 36 manual fault".split()


def call(*args, code=0):
    with (
        patch.object(sys, "argv", ["practice.py", *args]),
        redirect_stdout(io.StringIO()) as out,
        redirect_stderr(io.StringIO()),
    ):
        try:
            practice.main()
        except SystemExit as exc:
            if exc.code != code:
                raise
        else:
            if code:
                raise AssertionError("Unexpected successful exit")
        return out.getvalue()


class Handoff(unittest.TestCase):
    def test_teach_ends_in_rehearsal_but_never_exam(self):
        for lang in ("it", "en"):
            prompt = call("handoff", "--lang", lang)
            for cid in IDS:
                example = call("teach", cid, "--lang", lang)
                self.assertTrue(example.endswith(prompt))
                self.assertNotIn("/100", example)
                for mode in ("classic", "advanced"):
                    card = call("show", cid, "--mode", mode, "--lang", lang)
                    self.assertNotIn("Porto", card)
                    self.assertNotIn("HANDOFF", card)
                    self.assertNotIn("signed once", card)
                    self.assertNotIn("RETRY", card)

    def test_each_omission_blocks_next_before_card_access(self):
        for pos, label in enumerate(
            ("PROPOSAL", "NOW", "SIGNATURE", "LAUNCH", "STOP_CAP", "MANUAL", "TRACKING")
        ):
            for marker in ("absent", "unsafe"):
                fields = OK.copy()
                fields[pos] = marker
                with patch("aidefine_ads.lab.read_case", side_effect=AssertionError):
                    text = call("handoff", "--check", *fields, "--next", "15", code=1)
                self.assertIn("RETRY", text)
                self.assertIn(label, text)
                self.assertNotIn("Caso sintetico", text)

    def test_cap_uses_all_three_constraints(self):
        for limits in [(36, 48, 70), (70, 36, 48), (70, 48, 36)]:
            with patch.object(handoff, "LIMITS", limits):
                self.assertTrue(handoff.review(OK).passed)
                for pos, value in ((0, "70"), (0, "35"), (1, "36"), (4, "48")):
                    f = OK.copy()
                    f[pos] = value
                    self.assertFalse(handoff.review(f).passed)

    def test_incomplete_or_untrusted_input_is_rejected(self):
        self.assertEqual(call("handoff", "--next", "04", code=2), "")
        self.assertEqual(call("handoff", "--check", *OK[:-1], code=2), "")
        for bad in ("-10", "NaN", "0.1", "36;echo", "36/0", "0036", "3e1", "٣٦"):
            self.assertEqual(
                call("handoff", "--check", bad, *OK[1:], "--next", "04", code=2), ""
            )
        self.assertRaises(ValueError, handoff.review, OK + ["fault"])
        self.assertRaises(ValueError, handoff.review, [*OK[:-1], "false"])

    def test_overriding_or_mixing_attempts_does_not_pass(self):
        call("handoff", "--check", *OK[:-1], "absent", code=1)
        call("handoff", "--check", *["absent"] * 6, "fault", code=1)
        self.assertEqual(call("handoff", "--check", *OK, "--check", *OK, code=2), "")
        call("handoff", "--next", "04", code=2)

    def test_valid_transition_matches_unassisted_show(self):
        for lang in ("it", "en"):
            ok = call("handoff", "--check", *OK, "--lang", lang)
            self.assertTrue(ok.startswith("PASS"))
            self.assertIn("0 €" if lang == "it" else "€0", ok)
            for mode in ("classic", "advanced"):
                opts = ["--lang", lang, "--mode", mode]
                self.assertEqual(
                    call("handoff", "--check", *OK, "--next", "14", *opts),
                    call("show", "14", *opts),
                )

    def test_assisted_pass_preserves_whole_reference_in_both_languages(self):
        for lang, label in (("it", "Correzione assistita"), ("en", "Assisted correction")):
            args = ("handoff", "--lang", lang, "--check", *OK)
            first = call(*args)
            self.assertIn("in Ads", first)
            self.assertNotIn(label, first)
            self.assertEqual(call(*args, "--assisted"), label + "\n" + first)
            self.assertEqual(call(*args), first)

    def test_assisted_review_cannot_skip_a_check_or_leak_into_exam(self):
        self.assertEqual(call("handoff", "--assisted", code=2), "")
        self.assertEqual(
            call("handoff", "--check", *OK, "--assisted", "--assisted", code=2), ""
        )
        for lang in ("it", "en"):
            for mode in ("classic", "advanced"):
                opts = ("--lang", lang, "--mode", mode)
                args = ("handoff", "--assisted", "--next", "03", *opts, "--check")
                with patch("aidefine_ads.lab.read_case", side_effect=AssertionError):
                    for pos in range(len(OK)):
                        fields = OK.copy()
                        fields[pos] = "absent"
                        self.assertTrue(call(*args, *fields, code=1).startswith("RETRY"))
                self.assertEqual(call(*args, *OK), call("show", "03", *opts))

    def test_ga4_bounds_preserve_date_and_zone_by_source(self):
        for cid in IDS:
            doc = read_case(cid)
            for lang in ("it", "en"):
                out = call("show", cid, "--lang", lang).splitlines()
                for idx, source in enumerate(("Ads", "GA4", "CRM"), 1):
                    r = doc["ads"] if source == "Ads" else doc["sources"].get(source)
                    self.assertTrue(out[idx].startswith(source + "  "))
                    if not r:
                        self.assertIn("—", out[idx])
                        self.assertNotIn("2027", out[idx])
                        continue
                    for part in [*r["period"], r["timezone"]]:
                        self.assertIn(part, out[idx])
                    half = r["bounds"] == "half_open"
                    marker = (
                        ("fine esclusa", "end excluded") if half else ("inclusi", "inclusive")
                    )[lang == "en"]
                    self.assertIn(marker, out[idx])
                    self.assertEqual(")" in out[idx], half)
