import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from aidefine_ads.cli import main
from aidefine_ads.connectors import Connector, ConnectorError, Grant, aggregate_export
from aidefine_ads.engine import analyze
from aidefine_ads.governance import Context
from aidefine_ads.ingestion import read
from aidefine_ads.storage import History

CTX = Context("local")
DAY = "2026-03-01"
ARGS = ("123", DAY, DAY, "Europe/Rome")


def create(provider, *pages):
    fn = Mock(side_effect=pages)
    sleep = Mock()
    return Connector(CTX, Grant("local", provider, ("123",), True), fn, sleep)


def ok(data):
    return (200, {}, data)


def chat(code, more=False):
    return ok(
        {
            "has_more": more,
            "last_id": "after_" + code,
            "data": [
                dict(
                    campaign_id=code,
                    readable_time=DAY,
                    spend=12.34,
                    clicks=10,
                    impressions=500,
                )
            ],
        }
    )


class Providers(unittest.TestCase):
    def test_denial(self):
        c = Connector(CTX, Grant("local", "meta", ("123",)))
        self.assertEqual(c.accounts(), [])
        with self.assertRaises(PermissionError):
            c.performance(*ARGS)
        with self.assertRaises(PermissionError):
            Connector(CTX, Grant("b", "chatgpt", ("123",)))
        with self.assertRaises(ValueError):
            Connector(CTX, Grant("local", "unknown", ()))
        c = create("chatgpt", chat("a"))
        with self.assertRaises(ValueError):
            c.performance("123", DAY, "2025-01-01", "UTC")
        with self.assertRaises(PermissionError):
            c.performance("345", DAY, DAY, "UTC")
        with self.assertRaises(ValueError):
            c.creative_performance(*ARGS)
        c.transport.assert_not_called()

    def test_openai_pages(self):
        c = create("chatgpt", chat("a", True), chat("b"))
        self.assertEqual(c.campaigns(*ARGS), ["a", "b"])
        req = c.transport.call_args.args[-1]
        self.assertTrue(req.url.endswith("/v1/ad_account/insights"))
        self.assertEqual(req.params["after"], "after_a")
        self.assertIn("readable_time", req.params["fields[]"])
        self.assertFalse(c.capabilities()["write"])

    def test_reported_zero(self):
        item = chat("a")
        item[2]["data"][0]["conversions"] = 0
        c = create("chatgpt", item)
        _, rows = c.performance(*ARGS, currency="EUR")
        self.assertIn("conversions", c.transport.call_args.args[-1].params["fields[]"])
        self.assertEqual(rows[0]["conversions"], 0)
        self.assertIsNone(rows[0].get("event_verified"))
        self.assertEqual(rows[0]["conversion_origin"], "platform")

    def test_openai_spend(self):
        c = create("chatgpt", chat("a"))
        _, rows = c.performance(*ARGS, currency="EUR", origin="synthetic")
        self.assertEqual(str(rows[0]["spend"]), "12.34")
        self.assertIsNone(rows[0].get("conversions"))
        self.assertEqual(
            analyze(rows, {"tenant_id": "local"})["groups"][0]["decision"]["decision"],
            "FIX_TRACKING",
        )

    def test_failures(self):
        for response in [(401, {}, {}), (403, {}, {})]:
            with self.assertRaises(PermissionError):
                create("meta", response).performance(*ARGS)
        for replies in [
            [chat("a", True), chat("a", True)],
            [(400, {}, None)],
            [(429, {"Retry-After": "60"}, None)],
            [ok({})],
            [ok({"has_more": False, "data": []})],
            [ok({"error": "discard"})],
            [RuntimeError("sensitive")],
            [(503, {}, None)] * 3,
            [
                ok(
                    {
                        "data": [
                            {
                                "readable_time": "2025-01-01",
                                "campaign_id": "a",
                                "spend": 5,
                            }
                        ],
                        "has_more": False,
                    }
                )
            ],
        ]:
            with self.assertRaises(ConnectorError) as err:
                create("chatgpt", *replies).performance(*ARGS)
            self.assertNotIn("sensitive", str(err.exception))

    def test_retry(self):
        c = create("chatgpt", (429, {"Retry-After": "3"}, {}), chat("a"))
        c.performance(*ARGS)
        c.sleep.assert_called_once_with(3)

    def test_google_cost_micros(self):
        def row(n):
            return {
                "campaign": {"id": str(n)},
                "segments": {"date": DAY},
                "metrics": {
                    "costMicros": "12340000",
                    "clicks": "45",
                    "conversions": 2.5,
                },
            }

        c = create(
            "google_ads",
            ok({"results": [row(1)], "nextPageToken": "abc"}),
            ok({"results": [row(2)]}),
        )
        v, rows = c.performance(*ARGS, currency="EUR")
        self.assertEqual(v["accepted"], 2)
        self.assertEqual(str(rows[0]["spend"]), "12.34")
        request = c.transport.call_args.args[-1]
        self.assertEqual(request.body["pageToken"], "abc")
        self.assertIn("metrics.cost_micros", request.body["query"])
        self.assertEqual(request.method, "POST")

    def test_ga4(self):
        def page(campaign):
            def values(*vals):
                return [{"value": v} for v in vals]

            return ok(
                {
                    "rowCount": 2,
                    "dimensionHeaders": [
                        {"name": k}
                        for k in ("date", "sessionCampaignId", "sessionCampaignName")
                    ],
                    "metricHeaders": [
                        {"name": k} for k in ("sessions", "engagedSessions", "keyEvents")
                    ],
                    "rows": [
                        {
                            "dimensionValues": values("20260301", campaign, "name"),
                            "metricValues": values("80", "55", "13"),
                        }
                    ],
                }
            )

        c = create("ga4", page("A"), page("B"))
        _, rows = c.performance(*ARGS)
        self.assertEqual(c.transport.call_args.args[-1].body["offset"], "1")
        self.assertEqual(rows[1]["sessions"], 80)
        self.assertEqual(rows[0]["conversion_origin"], "analytics")

    def test_tiktok(self):
        c = create(
            "tiktok",
            ok(
                {
                    "code": 0,
                    "data": {
                        "page_info": {"page": 1, "total_page": 1},
                        "list": [
                            {
                                "dimensions": {
                                    "ad_id": "a",
                                    "stat_time_day": DAY + " 00:00:00",
                                },
                                "metrics": {
                                    "campaign_id": "1",
                                    "spend": "145.12",
                                    "clicks": "10",
                                },
                            }
                        ],
                    },
                }
            ),
        )
        _, rows = c.creative_performance(*ARGS)
        self.assertEqual(rows[0]["ad_id"], "a")
        self.assertEqual(c.transport.call_args.args[-1].params["data_level"], "AUCTION_AD")

    def test_meta(self):
        def ad(n):
            return {
                "campaign_id": "5",
                "ad_id": n,
                "spend": "12.00",
                "date_start": DAY,
                "impressions": "45",
            }

        c = create(
            "meta",
            ok(
                {
                    "paging": {
                        "next": "https://example.invalid",
                        "cursors": {"after": "next"},
                    },
                    "data": [ad("1")],
                }
            ),
            ok({"data": [ad("2")]}),
        )
        _, rows = c.creative_performance(*ARGS)
        self.assertEqual(rows[1]["ad_id"], "2")
        req = c.transport.call_args.args[-1]
        self.assertTrue(req.url.startswith("https://graph.facebook.com/"))
        self.assertEqual(req.params["after"], "next")

    def test_sheets_and_drive(self):
        c = create(
            "sheets",
            ok(
                {
                    "values": [
                        ["campaign_id", "date", "clicks", "conversions"],
                        ["1", DAY, "12"],
                    ]
                }
            ),
        )
        _, rows = c.performance(*ARGS, cell_range="Ads!A1:D2")
        self.assertEqual(rows[0]["clicks"], 12)
        self.assertIsNone(rows[0].get("conversions"))
        c = create("drive", ok(b"campaign_id,date,clicks\n1,2026-03-01,12\n"))
        self.assertEqual(c.campaigns(*ARGS), ["1"])

    def test_fallbacks(self):
        for source in (
            "hubspot",
            "shopify",
            "supabase",
            "native",
            "spotify",
            "linkedin",
        ):
            valid, rows = aggregate_export(
                source, [{"campaign_id": "fake", "conversions": 14}], CTX
            )
            self.assertTrue(valid["valid"])
            self.assertIn(source, rows[0]["data_source"])
        with self.assertRaises(ValueError):
            aggregate_export(
                "hubspot",
                [
                    {
                        "campaign_id": "fake",
                        "conversions": 14,
                        "conversion_origin": "platform",
                    }
                ],
                CTX,
            )

    def test_pg_query(self):
        db = Mock()
        db.execute.return_value.description = None
        h = History(CTX, db, backend="postgres")
        h.put("decision", "x", {"outcome": "HOLD"})
        sql, params = db.execute.call_args.args
        self.assertEqual(sql.count("%s"), 6)
        self.assertEqual(params[0], "local")
        self.assertNotIn("HOLD", sql)

    def test_command(self):
        sample = str(ROOT / "data/synthetic/demo.json")
        with tempfile.TemporaryDirectory() as d:
            for args, expected in [
                (["manifest"], 0),
                (["analyze", sample], 2),
                (["validate", sample, "--tenant", "x"], 0),
                (["analyze", sample, "--tenant", "x", "--out", d + "/reports"], 0),
                (["analyze", sample, "--tenant", "x", "--out", d + "/reports"], 2),
            ]:
                with (
                    redirect_stdout(io.StringIO()) as o,
                    redirect_stderr(io.StringIO()) as e,
                ):
                    self.assertEqual(main(args), expected)
                    json.loads((e if expected else o).getvalue())
        self.assertEqual(len(read(sample)), 3)
