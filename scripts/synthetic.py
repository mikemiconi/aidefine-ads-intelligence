"""Deterministic, explicitly fictional regression corpus."""

import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data" / "synthetic"


def make():
    records = []
    for j, (platform, industry, outcome, currency) in enumerate(
        [
            ("chatgpt", "training", "registration", "EUR"),
            ("meta", "travel", "booking", "GBP"),
            ("google_ads", "retail", "purchase", "USD"),
            ("tiktok", "wellness", "trial", "EUR"),
            ("linkedin", "software", "qualified_lead", "USD"),
            ("spotify", "entertainment", "subscription", "EUR"),
        ]
    ):
        for i in range(6):
            n = 10 + j * 3
            cost = (j + 1) * 42 + i * 14
            r = dict(
                account_id="acct" + str(j),
                campaign_id=f"S{j * 6 + i + 1:02}",
                campaign_name=(
                    ["Atlante", "Salice", "Vela", "Olmo", "Indaco", "Quarzo"][i]
                    if j == 0
                    else industry + " " + str(i + 1)
                ),
                source_platform=platform,
                industry=industry,
                objective=outcome,
                conversion_definition=outcome,
                event_name=outcome,
                attribution_model="last_click",
                attribution_window="7d_click",
                timezone="Europe/Rome",
                currency=currency,
                date="2026-10-31",
                collection_timestamp="2026-11-12T08:00:00Z",
                data_source="artificial_fixture",
                provenance="synthetic",
                country=["it", "gb", "us", "it", "us", "it"][j],
                funnel_stage="lower",
                conversion_origin="platform",
                reporting_status="final",
                event_verified=True,
                spend=cost,
                impressions=6000 + j * 300,
                clicks=160 + j * 10,
                sessions=110,
                conversions=n,
                crm_conversions=n + 3,
                conversion_value=n * 38,
                utm_source=platform,
                utm_campaign=industry,
            )
            changes: list[dict] = [
                {},
                dict(
                    event_verified=False,
                    conversions=None,
                    conversion_value=None,
                    event_name="page_view",
                ),
                dict(conversions=0, conversion_value=0),
                dict(reporting_status="pending"),
                dict(dedup_verified=False),
                dict(
                    creative_id="conceptB",
                    concept="demo",
                    headline="Prova oggi",
                    cta="Scopri",
                    spend=cost * 8,
                ),
            ]
            records.append({**r, **changes[i]})
    return records


def save(name, data):
    (ROOT / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    records = make()
    save("scenarios.json", records)
    save("demo.json", records[:3])
    save(
        "policy.json",
        {
            "tenant_id": "demo",
            "synthetic_only": True,
            "language": "it",
            "as_of": "2026-11-12",
            "policy": {
                "expected_event": "registration",
                "target_cpa": 12,
                "min_conversions": 8,
                "test_cap": 30,
                "max_loss": 20,
            },
        },
    )
    history = []
    for i in range(63):
        d = date(2026, 8, 30) + timedelta(days=i)
        n = 16 + i % 6 if i != 62 else 0
        history.append(
            {
                **records[0],
                "date": str(d),
                "spend": 80 + i % 5,
                "clicks": 150 + i % 8,
                "conversions": n,
                "conversion_value": n * 30,
                "revenue": n * 32,
            }
        )
    save("history.json", history)
    save(
        "plan.json",
        {
            "tenant_id": "demo",
            "synthetic_only": True,
            "mode": "PREPARE",
            "profile": "forecast",
            "language": "en",
            "as_of": "2026-11-12",
            "period": "week",
            "simulation": {
                "fixed_total": 500,
                "max_loss": 50,
                "target_cpa": 15,
                "target_roas": 2,
                "elasticities": [0.5, 0.8, 1],
                "channels": [
                    {
                        "name": "A",
                        "current": 200,
                        "proposed": 250,
                        "min": 150,
                        "max": 260,
                        "conversions": 12,
                        "conversion_value": 620,
                        "currency": "EUR",
                    },
                    {
                        "name": "B",
                        "current": 300,
                        "proposed": 250,
                        "min": 200,
                        "max": 320,
                        "conversions": 18,
                        "conversion_value": 910,
                        "currency": "EUR",
                    },
                ],
            },
        },
    )
