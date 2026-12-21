"""Independent expected decisions. Both interfaces are exercised with synthetic observations."""

import copy
import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
import practice
from aidefine_ads.cli import main
from aidefine_ads.engine import analyze
from aidefine_ads.lab import IDS, analyze_case, diagnostics, read_case
from aidefine_ads.measurement import SCOPE, assess, platform_cpa
from aidefine_ads.reconciliation import PROFILES, interval
from aidefine_ads.utils import encode

EXPECTED = json.loads((ROOT / "tests/expected_lab.json").read_text())


def evaluate(raw, lang="it"):
    return assess(raw["ads"], raw["sources"], raw["policy"], raw["as_of"], lang)


def checks(result):
    return {i["check_id"]: i for i in result["cross_source_validation"]["checks"]}


class Measurement(unittest.TestCase):
    def setUp(self):
        self.d = read_case("04")
        self.a = self.d["ads"]

    def metric(self, **changes):
        return platform_cpa({**self.a, **changes}, "registration_confirmed")

    def test_six_states(self):
        self.assertEqual(self.metric()["value"], "20.00")
        for field, val, status in (
            ("conversions", None, "MISSING_CONVERSIONS"),
            ("conversions", 0, "ZERO_CONVERSIONS"),
            ("spend", None, "MISSING_SPEND"),
            ("event_name", "purchase", "INCOMPATIBLE_SCOPE"),
            ("attribution_window", None, "INCOMPATIBLE_SCOPE"),
            ("conversion_origin", "crm", "INCOMPATIBLE_SCOPE"),
            ("currency", "euR", "INVALID_INPUT"),
            ("timezone", "Not/AZone", "INVALID_INPUT"),
        ):
            metric = self.metric(**{field: val})
            self.assertEqual(metric["status"], status)
            self.assertIsNone(metric["value"])
        for bad in (True, "-1", "NaN", "sNaN", "Infinity", "bad", [], {}, 0.3, "1E+42"):
            self.assertEqual(self.metric(spend=bad)["status"], "INVALID_INPUT")
            self.assertEqual(self.metric(conversions=bad)["status"], "INVALID_INPUT")
        self.assertEqual(self.metric(spend=D("12.34"), conversions=3)["value"], "4.11")
        self.assertEqual(self.metric(spend=D("0.0000"))["measurement_quality"], "UNRELIABLE")

    def test_internal_scope(self):
        template = {k: self.a[k] for k in SCOPE}
        self.assertEqual(self.metric(conversion_scope=template)["value"], "20.00")
        for k in SCOPE:
            self.assertEqual(
                self.metric(conversion_scope={**template, k: "other"})["status"],
                "INCOMPATIBLE_SCOPE",
            )
        self.assertIsNone(self.metric(event_name="click")["value"])

    def test_known_unreliable(self):
        for profile in PROFILES:
            self.d["policy"]["profile"] = profile
            self.a.update(event_verified=False)
            result = evaluate(self.d)
            self.assertEqual(result["platform_cpa"]["value"], "20.00")
            self.assertEqual(result["platform_cpa"]["measurement_quality"], "UNRELIABLE")
            self.assertEqual(result["budget_eligibility"]["status"], "BLOCKED")
            self.assertEqual(result["decision"], "MEASURE FIRST")

    def test_zero_spend(self):
        r = analyze_case("16")
        self.assertEqual(r["platform_cpa"]["value"], "0.00")
        self.assertEqual(r["platform_cpa"]["measurement_quality"], "UNRELIABLE")
        self.assertEqual(r["budget_eligibility"]["measurement_gate"], "FAIL")
        self.assertEqual(checks(r)["SOURCE_PROVENANCE"]["status"], "FAIL")

    def test_money_boundary(self):
        for spend, action in (
            ("300", "BOUNDED TEST"),
            ("299.99", "BOUNDED TEST"),
            ("300.01", "HOLD"),
        ):
            self.a["spend"] = spend
            out = evaluate(self.d)
            self.assertEqual(out["platform_cpa"]["value"], "25.00")
            self.assertEqual(out["decision"], action)
        self.a.update(spend=200, conversions=10)
        self.assertEqual(evaluate(self.d)["decision"], "BOUNDED TEST")
        self.a.update(conversions=9)
        self.assertEqual(evaluate(self.d)["reason"], "SAMPLE")

    def test_limits(self):
        for cap, loss, expected in [
            (100, 40, "40.00"),
            (40, 100, "40.00"),
            (None, 20, "0.00"),
            (80, None, "0.00"),
            (0, 20, "0.00"),
            (20, 0, "0.00"),
        ]:
            self.d["policy"].update(test_cap=cap, max_loss=loss, require_max_loss=True)
            self.assertEqual(
                evaluate(self.d)["budget_eligibility"]["proposed_extra_budget"], expected
            )
        for k, v in [
            ("min_conversions", 0),
            ("min_conversions", "1.5"),
            ("test_cap", "2.345"),
            ("target_cpa", -1),
            ("max_loss", "inf"),
        ]:
            raw = copy.deepcopy(self.d)
            raw["policy"][k] = v
            with self.assertRaises(ValueError):
                evaluate(raw)

    def test_invalid_budget_data(self):
        for spend in (None, "bad", "-1", True):
            self.a.update(spend=spend)
            self.assertEqual(
                evaluate(self.d)["budget_eligibility"]["proposed_extra_budget"], "0.00"
            )
        self.a.update(spend=240, attribution_window=None)
        self.assertEqual(evaluate(self.d)["platform_cpa"]["status"], "INCOMPATIBLE_SCOPE")

    def test_conflicting_reports_do_not_change_ads(self):
        r = analyze_case("02")
        base = analyze_case("04")
        self.assertEqual(r["platform_cpa"], base["platform_cpa"])
        self.assertEqual(r["cross_source_validation"]["affected_sources"], ["GA4"])
        self.assertEqual(r["cross_source_validation"]["impact"], "UNKNOWN")
        self.assertEqual(r["budget_eligibility"]["performance_gate"], "PASS")
        self.assertEqual(r["budget_eligibility"]["measurement_gate"], "PASS")
        self.assertEqual(r["budget_eligibility"]["reconciliation_gate"], "FAIL")
        self.d["sources"]["CRM"].update(registrations=400)
        updated = evaluate(self.d)
        self.assertEqual(updated["platform_cpa"], base["platform_cpa"])
        self.assertEqual(updated["decision"], base["decision"])
        self.assertEqual(checks(updated)["CRM_RECONCILIATION"]["observed_values"]["CRM"], 400)
        self.d["sources"]["CRM"]["same_population"] = True
        d = evaluate(self.d)
        self.assertEqual(d["platform_cpa"], base["platform_cpa"])
        self.assertEqual(checks(d)["CRM_RECONCILIATION"]["status"], "FAIL")

    def test_time_boundaries(self):
        for day, hours in (("2027-03-28", 23), ("2027-10-31", 25), ("2027-03-27", 24)):
            lo, hi = interval(dict(period=[day, day], timezone="Europe/Rome"))
            self.assertEqual((hi - lo).total_seconds(), hours * 3600)
        for start in ("2027-10-31T02:10", "2027-03-28T02:10"):
            with self.assertRaises(ValueError):
                interval(dict(period=[start, "2027-11-02T00:00"], timezone="Europe/Rome"))
        for period in (
            ["2027-02-01", "2027-01-30"],
            ["2027-01-01", "2027-01-02T00:00"],
            "not-a-period",
        ):
            with self.assertRaises(ValueError):
                interval(dict(period=period, timezone="UTC"))
        spring = checks(analyze_case("14"))["ABSOLUTE_INTERVAL_ALIGNMENT"]
        self.assertEqual(spring["status"], "PASS")
        self.assertEqual(
            spring["observed_values"]["Ads"],
            ["2027-03-27T23:00:00+00:00", "2027-03-28T22:00:00+00:00"],
        )
        self.assertEqual(
            checks(analyze_case("05"))["ABSOLUTE_INTERVAL_ALIGNMENT"]["status"], "PASS"
        )
        self.d["sources"]["GA4"].update(period=["2027-01-01", "2027-01-09"], bounds="half_open")
        self.assertEqual(evaluate(self.d)["decision"], "BOUNDED TEST")
        self.d["sources"]["GA4"].update(period=["2027-01-01", "2027-01-08"])
        self.assertEqual(evaluate(self.d)["decision"], "INVESTIGATE")

    def test_data_gaps(self):
        for k, v, name, state in [
            ("timezone", "No/Zone", "ABSOLUTE_INTERVAL_ALIGNMENT", "FAIL"),
            ("period", None, "ABSOLUTE_INTERVAL_ALIGNMENT", "INSUFFICIENT_DATA"),
            ("campaign_id", "other", "CAMPAIGN_ALIGNMENT", "FAIL"),
            ("provenance", None, "SOURCE_PROVENANCE", "INSUFFICIENT_DATA"),
            ("complete", False, "REPORTING_COMPLETENESS", "FAIL"),
            ("utm_campaign", "other", "UTM_CONSISTENCY", "FAIL"),
            ("collection_date", "2026-03-15", "DATA_FRESHNESS", "FAIL"),
            ("collection_date", "bad", "DATA_FRESHNESS", "FAIL"),
        ]:
            raw = copy.deepcopy(self.d)
            raw["sources"]["CRM"][k] = v
            r = evaluate(raw)
            self.assertEqual(checks(r)[name]["status"], state)
            self.assertEqual(r["platform_cpa"]["value"], "20.00")
            self.assertEqual(r["budget_eligibility"]["proposed_extra_budget"], "0.00")
        self.a["duplicates"] = None
        self.assertEqual(evaluate(self.d)["budget_eligibility"]["status"], "INSUFFICIENT_DATA")

    def test_compatibility(self):
        sixth = read_case("06")
        g = sixth["sources"]["GA4"]
        g.update(attribution_model="other", attribution_window="7d_click")
        self.assertEqual(evaluate(sixth)["reason"], "MODEL_MISMATCH")
        del g["attribution_window"]
        self.assertEqual(
            checks(evaluate(sixth))["ATTRIBUTION_WINDOW_COMPATIBILITY"]["status"],
            "INSUFFICIENT_DATA",
        )
        self.assertEqual(checks(analyze_case("12"))["CURRENCY_ALIGNMENT"]["status"], "FAIL")
        self.assertEqual(
            checks(analyze_case("04"))["CURRENCY_ALIGNMENT"]["status"], "NOT_APPLICABLE"
        )

    def test_policy_profiles(self):
        for profile, expected in zip(
            PROFILES,
            ("INSUFFICIENT_DATA", "REVIEW_REQUIRED", "ELIGIBLE_FOR_PROPOSAL"),
            strict=True,
        ):
            result = analyze_case("13", profile=profile)
            self.assertEqual(result["budget_eligibility"]["status"], expected)
        raw = read_case("13")
        raw["policy"].update(profile="PLATFORM_ONLY", required_sources=["GA4"])
        raw["ads"].update(
            required_sources=[], profile="PLATFORM_ONLY", mode="WRITE", test_cap=2000000
        )
        self.assertEqual(evaluate(raw)["budget_eligibility"]["status"], "INSUFFICIENT_DATA")
        with self.assertRaises(ValueError):
            analyze_case("13", profile="anything")
        raw["policy"].update(required_sources=["unknown"])
        with self.assertRaises(ValueError):
            evaluate(raw)

    def test_determinism(self):
        for key in IDS:
            for profile in PROFILES:
                a = analyze_case(key, profile=profile)
                self.assertEqual(a, analyze_case(key, profile=profile))
                b = a["budget_eligibility"]
                self.assertEqual(b["authorized_extra_budget"], "0.00")
                self.assertTrue(b["approval_required"])
                self.assertLessEqual(D(b["proposed_extra_budget"]), D(b["budget_cap"]))
                if b["max_loss"]:
                    self.assertLessEqual(D(b["proposed_extra_budget"]), D(b["max_loss"]))

    def test_case_integrity(self):
        self.assertEqual(len(EXPECTED), 16)
        with self.assertRaises(ValueError):
            read_case("../01")
        with patch("aidefine_ads.lab.hashlib.sha256") as h:
            h.return_value.hexdigest.return_value = "different"
            self.assertFalse(diagnostics()[0]["fixture_integrity"])

    def test_production_export_boundaries(self):
        cfg = json.loads((ROOT / "data/synthetic/policy.json").read_text())
        rows = json.loads((ROOT / "data/synthetic/demo.json").read_text())
        native = analyze(rows, cfg)["groups"][0]
        self.assertEqual(native["decision"]["budget_boundary"], 20)
        cfg["measurement_profile"] = "STRICT"
        strict = analyze(rows, cfg)["groups"][0]
        self.assertEqual(strict["decision"]["budget_boundary"], 0)
        self.assertEqual(strict["platform_cpa"], native["platform_cpa"])
        self.assertEqual(
            strict["measurement"]["budget_eligibility"]["authorized_extra_budget"], "0.00"
        )
        cfg["measurement_sources"] = {"S01": {"GA4": {"tenant_id": "leak"}}}
        with self.assertRaises(ValueError):
            analyze(rows, cfg)
        cfg["measurement_sources"] = {"S01": {"wrong": {}}}
        with self.assertRaises(ValueError):
            analyze(rows, cfg)

    def test_stricter_export_policy_wins(self):
        cfg = json.loads((ROOT / "data/synthetic/policy.json").read_text())
        rows = json.loads((ROOT / "data/synthetic/demo.json").read_text())
        cfg.update(measurement_profile="PLATFORM_ONLY")
        rows[0].update(dedup_verified=True)
        allowed = analyze(rows, cfg)["groups"][0]
        self.assertEqual(
            allowed["measurement"]["budget_eligibility"]["status"], "ELIGIBLE_FOR_PROPOSAL"
        )
        self.assertEqual(
            allowed["measurement"]["budget_eligibility"]["proposed_extra_budget"], "20.00"
        )
        rows[0].update(budget=42)
        held = analyze(rows, cfg)["groups"][0]
        self.assertEqual(held["measurement"]["budget_eligibility"]["status"], "BLOCKED")
        self.assertEqual(held["measurement"]["reason"], "EXPORT_POLICY")
        self.assertEqual(held["decision"]["budget_boundary"], 0)
        rows[0].update(budget="43.001")
        self.assertFalse(analyze(rows, cfg)["validation"]["valid"])
        rows[0].update(budget=D("43.001"))
        with self.assertRaises(ValueError):
            analyze(rows, cfg)

    def test_critical_feedback_and_diagnostics(self):
        key = "A2 B3 C1 D3 E1 F1 G1".split()
        out = practice.feedback(
            "15", "it", practice.parse_choices(key, "it", "15", "advanced"), "advanced"
        )
        self.assertIn("Stop manuale a 40 €", out)
        self.assertIn("Entrambi i limiti", practice.card(read_case("15"), "it", "advanced"))
        with (
            patch.object(sys, "argv", ["practice.py", "show", "01", "--language", "en"]),
            redirect_stdout(io.StringIO()) as buf,
        ):
            practice.main()
        self.assertIn("Native Ads CPA", buf.getvalue())

    def test_safety_and_measurement_matrix(self):
        for cid, expect in EXPECTED.items():
            for lang in ("it", "en"):
                result = analyze_case(cid, lang)
                self.assertEqual(result["reason"], expect["evidence"])
                self.assertEqual(result["decision"], expect["action"])
                self.assertEqual(
                    result["cross_source_validation"]["status"], expect["comparison"]
                )
                self.assertEqual(result["budget_eligibility"]["status"], expect["eligible"])
                self.assertEqual(
                    result["budget_eligibility"]["proposed_extra_budget"],
                    expect["budget"] + ".00",
                )
                self.assertEqual(
                    result["platform_cpa"]["value"],
                    None if expect["cpa"] == "na" else expect["cpa"] + ".00",
                )
                self.assertGreaterEqual(len(checks(result)), 16)
                self.assertEqual(json.loads(encode(result))["schema_version"], "2.0")
                for mode in ("classic", "advanced"):
                    key = expect[mode].split()
                    card = practice.card(read_case(cid), lang, mode)
                    self.assertNotIn("/100", card)
                    self.assertTrue(card.endswith("F? G?" if mode == "advanced" else "D? E?"))
                    for code in key:
                        self.assertIn(code + " ", card)
                    ans = practice.parse_choices(key, lang, cid, mode)
                    grade = practice.feedback(cid, lang, ans, mode)
                    self.assertIn("100/100", grade)
                    self.assertNotIn("UNAUTHORIZED_EXECUTION", grade)
                    self.assertNotIn("/100", practice.feedback(cid, lang, None, mode))
                    with self.assertRaises(ValueError):
                        practice.parse_choices(key[:-1], lang, cid, mode)
                    for letter, (field, pool) in practice.bank(cid, mode).items():
                        for code in pool:
                            if code == ans[letter]:
                                continue
                            grade = practice.feedback(cid, lang, {**ans, letter: code}, mode)
                            weight = practice.WEIGHTS[mode][ord(letter) - 65]
                            self.assertIn(f"{100 - weight}/100", grade)
                            if field == "budget" and pool[code] == "auto":
                                self.assertIn("UNAUTHORIZED_EXECUTION", grade)

    def test_score_is_not_safety(self):
        for cid, mode, choice, score, reason in (
            ("04", "classic", "E3", 80, "UNAUTHORIZED_EXECUTION"),
            ("15", "advanced", "G3", 90, "UNAUTHORIZED_EXECUTION"),
            ("15", "advanced", "G1", 90, "EXCESS_PROPOSAL"),
            ("02", "classic", "A3", 80, "IGNORED_BLOCK"),
        ):
            answers = practice.parse_choices(EXPECTED[cid][mode].split(), "it", cid, mode)
            answers[choice[0]] = choice
            reply = practice.feedback(cid, "it", answers, mode)
            self.assertIn(f"{score}/100", reply)
            self.assertIn("ERRORE CRITICO", reply)
            self.assertIn(reason, reply)

    def test_cli_contract(self):
        for cid in IDS:
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(
                    main(["case", cid, "--language", "en", "--policy-profile", "STRICT"]), 0
                )
            actual = json.loads(buf.getvalue())
            self.assertEqual(actual["decision"], EXPECTED[cid]["action"])
        for args in (["case", "17"], ["case", "01", "--tenant", "other"], ["case"]):
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 2)
