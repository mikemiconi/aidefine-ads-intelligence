import csv
import io
import json
import stat
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from aidefine_ads.analytics import compare, groups, kpis, period_pair, totals, values
from aidefine_ads.benchmarks import match
from aidefine_ads.decisions import ACTIONS, Policy
from aidefine_ads.engine import analyze
from aidefine_ads.governance import Context, manifest
from aidefine_ads.ingestion import archive, read, unpack
from aidefine_ads.insights import alerts, forecast, scenarios
from aidefine_ads.normalization import convert_currency, fresh, normalize
from aidefine_ads.reporting import export, markdown, safe, webpage
from aidefine_ads.schemas import day, field, mapping, number
from aidefine_ads.storage import History


def load(n):
    return json.loads((ROOT / "data/synthetic" / f"{n}.json").read_text())


A = load("demo")[0]
# Unit-level thresholds independent of demo-only admission. The immutable example policies
# and mixed inputs are exercised directly in test_release.py.
CFG = {k: v for k, v in load("policy").items() if k != "synthetic_only"}
CTX = Context("demo")


def one(**kw):
    return analyze([{**A, **kw}], CFG)["groups"][0]


def decision(**kw):
    return one(**kw)["decision"]["decision"]


def pack(name, buf):
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w") as z:
        z.writestr(name, buf)
    return bio.getvalue()


class Readers(unittest.TestCase):
    def test_italian(self):
        raw = "ID campagna;Spesa;Clic;Data;Conversioni;Evento verificato;Fuso orario\n007;1.345,25 €;1.230;02/03/2026;—;Sì;Europe/Rome\n".encode()
        v, r = normalize(unpack(raw, ".csv"), CTX, locale="it")
        self.assertTrue(v["valid"])
        self.assertEqual(r[0]["spend"], D("1345.25"))
        self.assertEqual(r[0]["currency"], "EUR")
        self.assertEqual(r[0]["clicks"], 1230)
        self.assertEqual(r[0]["campaign_id"], "007")
        self.assertEqual(r[0]["date"], "2026-03-02")
        self.assertIsNone(r[0].get("conversions"))
        self.assertTrue(r[0]["event_verified"])

    def test_tsv_and_nested(self):
        raw = "campaign_id\tclicks\nC1\t31".encode("utf-16")
        self.assertEqual(
            unpack(pack("folder/test.tsv", raw), ".zip"),
            [{"campaign_id": "C1", "clicks": "31"}],
        )
        self.assertEqual(unpack(b'{"rows":[{"spend":0.1}]}', ".json")[0]["spend"], D("0.1"))

    def test_missing_and_zero(self):
        self.assertEqual(decision(conversions=None), "FIX_TRACKING")
        self.assertIsNone(one(conversions=0)["kpis"]["cpa"]["value"])
        self.assertEqual(decision(conversions=0), "HOLD")
        self.assertEqual(decision(event_verified=False), "FIX_TRACKING")
        self.assertEqual(decision(conversions=0, event_name="page_view"), "FIX_TRACKING")
        self.assertEqual(decision(spend=None), "INSUFFICIENT_DATA")

    def test_invalid_inputs(self):
        for buf, typ in [
            (b'{"x":true,"x":1}', ".json"),
            (b'{"x":NaN}', ".json"),
            (b"1,1\n2,3", ".csv"),
            (b"a,b\n1,2,3", ".csv"),
            (b"42", ".json"),
            (b"fake", ".xlsx"),
            (b"bad", ".zip"),
            (b"\x00", ".tsv"),
            (b"\xff", ".csv"),
            (b"a", ".exe"),
        ]:
            with self.subTest(ext=typ), self.assertRaises(ValueError):
                unpack(buf, typ)
        with self.assertRaises(ValueError):
            read(ROOT / "fixtures/measurement_zero.json")

    def test_zip_attack(self):
        for n in (
            "../outside.csv",
            "/tmp/test.csv",
            "C:\\bad.csv",
            "file.xlsm",
            "nested.zip",
            ".ssh/key",
        ):
            with self.assertRaises(ValueError):
                archive(pack(n, b"bad"))
        info = zipfile.ZipInfo("link.csv")
        info.external_attr = stat.S_IFLNK << 16
        with self.assertRaises(ValueError):
            archive(pack(info, b"a"))
        with self.assertRaises(ValueError):
            archive(pack("xl/a.xml", b"<!DOCTYPE x>"), True)
        with self.assertRaises(ValueError):
            archive(pack("xl/externalLinks/link.xml", b"a"), True)
        with self.assertRaises(ValueError):
            archive(pack("xl/a.xml", b"<f>1</f>"), True)

    def test_exotic_inputs(self):
        for x in ("1.250", True, "NaN", "-100", "12,22,10", "0E+200000", D("1e1000")):
            with self.assertRaises(ValueError):
                number(x)
        self.assertEqual(number("1,250.45", "en"), D("1250.45"))
        self.assertEqual(day("2026-05-01T22:30:00Z", "auto", "Europe/Rome"), "2026-05-02")
        self.assertEqual(day("12/25/2026", "en"), "2026-12-25")
        with self.assertRaises(ValueError):
            day("05/04/2026")
        self.assertEqual(field("video_completion_rate", "80%"), D("0.8"))
        with self.assertRaises(ValueError):
            field("event_verified", "sometimes")
        with self.assertRaises(ValueError):
            field("timezone", "../etc/passwd")
        with self.assertRaises(ValueError):
            mapping(["spend", "spesa"])

    def test_quarantine(self):
        for bad in [
            {"campaign_id": "x"},
            {"spend": 31},
            {**A, "currency": "EU"},
            {**A, "email": "x"},
            {**A, "spend": "$4", "currency": None},
            {**A, "currency": "USD", "spend": "€3"},
            {**A, "account_id": "test@example.invalid"},
        ]:
            out = analyze([A, bad], CFG)
            self.assertFalse(out["validation"]["valid"])
            self.assertFalse(out["groups"])
        with self.assertRaises(ValueError):
            normalize([A], CTX, {"event_verified": True})
        with self.assertRaises(PermissionError):
            normalize([{**A, "tenant_id": "other"}], CTX)

    def test_duplicates(self):
        r = analyze([A, A], CFG)
        self.assertEqual(r["validation"]["duplicate_rows_removed"], 1)
        self.assertEqual(r["groups"][0]["totals"]["spend"], 42)
        self.assertFalse(analyze([A, {**A, "spend": 2}], CFG)["validation"]["valid"])

    def test_fx(self):
        rate = dict(
            verified=True,
            date=A["date"],
            url="https://example.invalid/synthetic",
            to="USD",
            rate=1.1,
            **{"from": "EUR"},
        )
        self.assertEqual(convert_currency(A, "USD", [rate])["spend"], D("46.2"))
        with self.assertRaises(ValueError):
            convert_currency(A, "USD", [{**rate, "verified": False}])
        self.assertEqual(fresh(None, "2026-05-01", 15), "UNKNOWN")
        self.assertEqual(fresh("2025-01-01", "2026-01-01", 2), "STALE")

    def test_excel(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("Optional Excel library")
        wb = Workbook()
        ws = wb.active
        ws.append(["campagna", "data", "clic", "spesa", "conversioni"])
        ws.append(["A", date(2026, 1, 1), 2, 3.55, None])
        b = io.BytesIO()
        wb.save(b)
        v, r = normalize(unpack(b.getvalue(), ".xlsx"), CTX)
        self.assertTrue(v["valid"])
        self.assertEqual(r[0]["date"], "2026-01-01")
        ws.append(["A", date(2026, 1, 2), 1, "=2+2", 0])
        b = io.BytesIO()
        wb.save(b)
        wb.close()
        with self.assertRaises(ValueError):
            unpack(b.getvalue(), ".xlsx")


class Metrics(unittest.TestCase):
    def test_math(self):
        result = values(
            {
                **A,
                "spend": D(100),
                "impressions": 5000,
                "clicks": 200,
                "reach": 2500,
                "link_clicks": 150,
                "conversions": 10,
                "leads": 25,
                "qualified_leads": 4,
                "new_customers": 5,
                "acquisition_spend": 200,
                "ltv": 80,
                "conversion_value": 350,
                "marketing_spend": 150,
                "revenue": 600,
                "variable_costs": 300,
                "purchases": 5,
                "budget": 400,
                "elapsed_fraction": D("0.25"),
                "video_starts": 100,
                "video_completions": 25,
                "registrations": 10,
                "engaged_sessions": 40,
                "landing_page_views": 50,
            }
        )
        expected = dict(
            cpm=20,
            cpc=0.5,
            ctr=4,
            link_ctr=3,
            cpa=10,
            cpl=4,
            cvr=5,
            roas=3.5,
            mer=4,
            cac=40,
            ltv_cac=2,
            frequency=2,
            cost_lpv=2,
            cost_engaged_session=2.5,
            cost_qualified_lead=25,
            video_completion_rate=25,
            contribution_margin=50,
            break_even_roas=2,
            break_even_cpa=60,
            revenue_per_click=3,
            budget_utilization=25,
            budget_pacing=100,
            cost_registration=10,
        )
        for k, v in expected.items():
            self.assertEqual(result[k], v, k)
        self.assertIsNone(values({"spend": 10, "clicks": 5})["cpc"])
        self.assertEqual(
            kpis({"conversions": 0, "spend": 12})["cpa"]["reason"],
            "nonpositive denominator",
        )

    def test_mixed_coverage(self):
        result = analyze(
            [A, {**A, "date": "2026-10-30", "conversions": None, "event_verified": False}], CFG
        )
        self.assertIn("split:campaign_coverage", result["validation"]["warnings"])
        self.assertTrue(all(g["decision"]["budget_boundary"] == 0 for g in result["groups"]))

    def test_weighted(self):
        _, rows = normalize(
            [
                {**A, "spend": 10, "clicks": 2, "reach": 100},
                {**A, "spend": 90, "clicks": 90, "date": "2026-10-30", "reach": 200},
            ],
            CTX,
        )
        t = totals(rows)
        self.assertEqual(values(t)["cpc"], D(100) / 92)
        self.assertIsNone(t["reach"])
        self.assertIsNone(values(t)["frequency"])

    def test_split(self):
        for k, value in [
            ("currency", "USD"),
            ("timezone", "UTC"),
            ("attribution_window", "28d"),
            ("conversion_origin", "crm"),
            ("conversion_definition", "purchase"),
            ("provenance", "observational"),
        ]:
            res = analyze([A, {**A, k: value}], CFG)
            self.assertEqual(len(res["groups"]), 2)
            self.assertFalse(res["comparisons"][0]["comparable"])
            self.assertEqual(res["groups"][0]["decision"]["decision"], "INVESTIGATE")
            with self.assertRaises(ValueError):
                totals([A, {**A, k: value}])

    def test_breakdowns(self):
        _, r = normalize([{**A, "device": "mobile"}, {**A, "device": "desktop"}], CTX)
        self.assertEqual(len(groups(r)), 2)
        self.assertEqual(len(groups(r, combine=True)), 1)
        self.assertEqual(len(groups(r, ["device"], True)), 2)

    def test_compare(self):
        _, rows = normalize(
            [
                {**A, "date": "2026-10-30"},
                {**A, "spend": 62, "conversions": 12, "conversion_value": 460},
            ],
            CTX,
        )
        delta = period_pair(rows, A["date"], "day")
        self.assertEqual(delta["marginal_cpa"], 10)
        self.assertEqual(delta["marginal_roas"], 4)
        self.assertFalse(period_pair(rows, A["date"], "week")["comparable"])
        for period in ("month", "year"):
            self.assertFalse(period_pair(rows, A["date"], period)["comparable"])
        dates = ["2026-10-30"] * 2 + ["2026-10-31"] * 2
        self.assertEqual(
            period_pair(rows, A["date"], "custom", dates)["delta"]["cpa"],
            D(62) / 12 - D(42) / 10,
        )
        with self.assertRaises(PermissionError):
            compare(A, {**A, "tenant_id": "other"})

    def test_decision_space(self):
        out = set()
        for strategy in (
            "bounded",
            "gradual",
            "pause",
            "creative",
            "audience",
            "reduce",
            "reallocate",
        ):
            cfg = {**CFG, "policy": {**CFG["policy"], "action": strategy}}
            for change in (
                {},
                {"dedup_verified": False},
                {"spend": 500},
                {"conversions": 0},
                {"conversions": None},
                {"conversions": 1},
                {"objective": None},
            ):
                r = {**A, **change}
                out.add(
                    analyze([r, {**r, "date": "2026-10-30"}], cfg)["groups"][0]["decision"][
                        "decision"
                    ]
                )
        self.assertEqual(out, set(ACTIONS))
        self.assertEqual(one()["decision"]["budget_boundary"], 20)
        self.assertEqual(one(budget=50)["decision"]["budget_boundary"], 8)
        self.assertEqual(decision(budget=42), "HOLD")
        self.assertEqual(decision(budget=40), "INVESTIGATE")
        for x in (0, -1, "nan", True):
            with self.assertRaises(ValueError):
                Policy(test_cap=x)

    def test_36_campaigns(self):
        scenarios_data = load("scenarios")
        self.assertEqual(len(scenarios_data), 36)
        for i, r in enumerate(scenarios_data):
            p = {
                **CFG["policy"],
                "expected_event": r["event_name"] if i % 6 != 1 else r["objective"],
                "target_cpa": 15,
            }
            g = analyze([r], {**CFG, "policy": p})["groups"][0]
            self.assertEqual(
                g["decision"]["decision"],
                [
                    "BOUNDED_TEST",
                    "FIX_TRACKING",
                    "HOLD",
                    "MONITOR",
                    "INVESTIGATE",
                    "HOLD",
                ][i % 6],
            )
            if i % 6 == 5:
                self.assertFalse(g["creative"]["causation_established"])

    def test_reporting_scope(self):
        for kw in [
            dict(consent_gap=True),
            dict(pixel_verified=False),
            dict(dedup_verified=False),
            dict(server_verified=False),
            dict(ga4_event_verified=False),
            dict(clicks=1),
        ]:
            self.assertEqual(decision(**kw), "INVESTIGATE")
        self.assertEqual(decision(reporting_status="pending"), "MONITOR")
        self.assertEqual(decision(provenance="model_generated"), "INSUFFICIENT_DATA")
        self.assertEqual(decision(provenance="unclassified"), "INSUFFICIENT_DATA")
        self.assertEqual(decision(collection_timestamp=None), "INVESTIGATE")


class Advanced(unittest.TestCase):
    def test_observations(self):
        rows = read(ROOT / "data/samples/facebook_posts.json")
        data = analyze(rows, {"tenant_id": "public_demo"})
        self.assertEqual(len(data["groups"]), 5)
        self.assertEqual(data["groups"][0]["kpis"]["frequency"]["value"], D(5091) / 2752)
        for group in data["groups"]:
            self.assertEqual(group["decision"]["decision"], "INSUFFICIENT_DATA")
            self.assertEqual(group["decision"]["budget_boundary"], 0)
            self.assertIsNone(group["kpis"]["cpa"]["value"])
        self.assertEqual(decision(duplicate_conversions=1), "INVESTIGATE")

    def test_public_evidence(self):
        bench = json.loads((ROOT / "data/benchmarks/google.json").read_text())
        with (ROOT / "data/samples/google_aggregates.csv").open() as f:
            real = list(csv.DictReader(f))
        self.assertEqual(len(real), 5)
        self.assertEqual(D(real[0]["median"]), D(bench["values"]["ctr"]))
        self.assertEqual(bench["values"]["cpc"], "0.77")
        self.assertFalse(match({**A, "tenant_id": "demo"}, [bench], CFG["as_of"])["excluded"])
        r = match(
            {
                **A,
                "tenant_id": "demo",
                "source_platform": "google_ads",
                "provenance": "observational",
            },
            [bench],
            CFG["as_of"],
        )
        self.assertIsNone(r["reference"])
        self.assertIn("sample_size", r["excluded"][0]["gaps"])

    def test_history_priority(self):
        row = {**A, "tenant_id": "demo", "provenance": "observational"}
        item = {
            **row,
            "kind": "public_benchmark",
            "sample_size": 100,
            "values": {"cpa": 10},
            "source": "fictional reference",
            "verified": True,
            "start": "2026-07-01",
            "end": "2026-09-30",
            "collected": "2026-10-15",
            "valid_until": "2026-12-31",
            "methodology": "fictional",
        }
        prior = {**item, "kind": "history", "source": "historical example"}
        self.assertEqual(
            match(row, [item, prior], CFG["as_of"])["reference"]["kind"], "history"
        )
        self.assertIsNone(
            match(row, [{**prior, "tenant_id": "other"}], CFG["as_of"])["reference"]
        )
        self.assertIsNone(match(row, [{**item, "country": "gb"}], CFG["as_of"])["reference"])

    def test_anomalies_backtest(self):
        _, days = normalize(load("history"), CTX)
        self.assertIn("conversions_down", [a["signal"] for a in alerts(days)["alerts"]])
        self.assertEqual(alerts(days)["status"], "weekday")
        self.assertFalse(alerts(days[:-1])["alerts"])
        self.assertFalse(alerts(days[:5])["alerts"])
        self.assertEqual(
            forecast(days, 7)["metrics"]["spend"]["estimate"],
            sum(r["spend"] for r in days[-7:]),
        )
        self.assertTrue(forecast(days, 7)["metrics"]["conversions"]["folds"] > 10)
        self.assertEqual(forecast(days[:-1], "month_end")["days"], 1)
        self.assertIn("insufficient", forecast(days[:12])["status"])
        self.assertIn("insufficient", forecast(days[:28] + days[29:])["status"])
        res = analyze(load("history"), load("plan"))["groups"][0]
        self.assertEqual(res["decision"]["decision"], "INVESTIGATE")
        self.assertFalse(res["proposal"]["dispatchable"])

    def test_period_profiles(self):
        for profile, n in [("weekly", 7), ("monthly", 31)]:
            g = analyze(load("history"), {**CFG, "profile": profile})["groups"][0]
            self.assertEqual(g["totals"]["observed_days"], n)
            self.assertEqual(g["totals"]["period"][1], "2026-10-31")
        _, days = normalize(load("history"), CTX)
        self.assertIn("benchmark_model", forecast(days)["metrics"]["spend"])
        self.assertEqual(forecast(days, "next_month")["through"], "2026-11-30")
        self.assertEqual(forecast(days[:-1], "next_month")["status"], "require_closed_month")

    def test_scenario(self):
        s = load("plan")["simulation"]
        r = scenarios(**s)
        self.assertEqual(r["total"], 500)
        self.assertFalse(r["authorized"])
        for c in r["channels"]:
            low, mid, high = c["outcomes"].values()
            self.assertLessEqual(low["conversions"], mid["conversions"])
            self.assertLessEqual(mid["conversions"], high["conversions"])
        for change in (
            {"fixed_total": 400},
            {"max_loss": 20},
            {"elasticities": [1.2, 1, 1]},
            {"channels": [{**s["channels"][0], "max": 230}]},
        ):
            with self.assertRaises(ValueError):
                scenarios(**{**s, **change})
        with self.assertRaises(PermissionError):
            analyze([A], {**CFG, "simulation": s})

    def test_scope_and_retention(self):
        import sqlite3

        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "db"
            a = History.local(CTX, path, 1)
            b = History.local(Context("b"), path, 30)
            a.put("snapshot", "a", A)
            b.put("snapshot", "a", {"spend": 1})
            self.assertEqual(a.list("snapshot")[0]["payload"]["spend"], 42)
            self.assertEqual(b.list("snapshot")[0]["payload"]["spend"], 1)
            with self.assertRaises(PermissionError):
                a.put("approval", "bad", {"tenant_id": "b"})
            with self.assertRaises(ValueError):
                a.put("approval", "bad", {"email": "x"})
            with self.assertRaises(sqlite3.IntegrityError):
                a.put("snapshot", "a", A)
            a.db.execute("UPDATE ads_memory SET expires='2000-01-01' WHERE tenant='demo'")
            self.assertFalse(a.list("snapshot"))
            self.assertEqual(a.purge_expired(), 1)
            self.assertEqual(b.delete("snapshot", "a"), 1)
            a.close()
            b.close()

    def test_read_only(self):
        with self.assertRaises(PermissionError):
            Context("demo", "WRITE")
        with self.assertRaises(PermissionError):
            CTX.prepare({})
        with self.assertRaises(PermissionError):
            Context("demo", "PREPARE").execute({"approved": True})
        with self.assertRaises(ValueError):
            Context("../demo")
        self.assertFalse(manifest()["mutations"])

    def test_injection(self):
        r = analyze(
            [
                {
                    **A,
                    "campaign_name": "<img onerror=abc> [evil](javascript:x)",
                    "objective": " =2+2",
                }
            ],
            CFG,
        )
        self.assertNotIn("<img", webpage(r))
        self.assertNotIn("[evil](", markdown(r))
        self.assertIn("default-src", webpage(r))
        for s in ["=A1", "+1", "-2", "@SUM", " =cmd", "\t42", "＝A"]:
            self.assertTrue(safe(s).startswith("'"))
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out"
            export(r, out, ["html", "md", "csv", "json"])
            self.assertIn("' =2+2".strip().replace("' ", "'"), (out / "report.csv").read_text())
            with self.assertRaises(ValueError):
                export(r, out, ["html"])

    def test_extras(self):
        try:
            import reportlab
            from openpyxl import load_workbook
        except ImportError:
            self.skipTest("Optional libraries missing")
        self.assertTrue(reportlab.Version)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out"
            export(analyze([{**A, "objective": "=SUM(1,2)"}], CFG), out, ["xlsx", "pdf"])
            self.assertTrue((out / "report.pdf").read_bytes().startswith(b"%PDF"))
            wb = load_workbook(out / "report.xlsx", read_only=True)
            self.assertFalse(any(c.data_type == "f" for row in wb.active for c in row))
            wb.close()

    def test_profiles(self):
        from aidefine_ads.engine import PROFILES

        for profile in PROFILES:
            for lang in ("it", "en"):
                r = analyze([A], {**CFG, "profile": profile, "language": lang})
                self.assertEqual(markdown(r).count("### "), 12)
                self.assertIn("Sintesi" if lang == "it" else "Executive summary", webpage(r))
