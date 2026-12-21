import csv
import io
import json
import sys
from decimal import Decimal
from pathlib import Path

from download_datasets import check


def prepare(source, dest):
    buf = check(source.read_bytes()).decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(buf)))
    assert len(rows) == 139
    selected = [
        r
        for r in rows
        if r["table"] == "1. By campaign type"
        and r["segment"] == "All campaigns"
        and r["unit"] in ("%", "x", "USD")
    ]
    mapping = {
        "Click-through rate": "ctr",
        "Conversion rate (purchases per click)": "cvr",
        "ROAS (Google-reported purchase value per $1 of spend)": "roas",
        "Cost per click": "cpc",
        "Cost per purchase": "cpa",
    }
    selected = [r for r in selected if r["metric"] in mapping]
    if len(selected) != 5:
        raise ValueError("Unexpected public schema")
    with (dest / "samples/google_aggregates.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=selected[0].keys())
        writer.writeheader()
        writer.writerows(selected)
    result = {
        "source": "https://huggingface.co/datasets/DigitalDarts/ecommerce-google-ads-benchmarks",
        "credit": "Digital Darts, ecommerce-google-ads-benchmarks. CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ . Selected all-campaign medians, renamed metrics, USD subset.",
        "kind": "public_benchmark",
        "industry": "retail",
        "source_platform": "google_ads",
        "currency": "USD",
        "conversion_origin": "platform",
        "conversion_definition": "purchase",
        "sample_size": None,
        "start": "2025-11-01",
        "end": "2026-10-31",
        "collected": "2026-12-21",
        "valid_until": None,
        "verified": False,
        "methodology": "Store-weighted medians of managed Shopify stores",
        "limitations": "Unknown country, attribution settings, precise cell size and validity. Reference only.",
        "values": {mapping[r["metric"]]: str(Decimal(r["median"])) for r in selected},
    }
    (dest / "benchmarks/google.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(len(rows), result["values"])


def uci(source, dest):
    import zipfile

    from download_datasets import UCI_SHA

    with zipfile.ZipFile(io.BytesIO(check(source.read_bytes(), UCI_SHA))) as z:
        table = list(
            csv.DictReader(
                io.StringIO(z.read("dataset_Facebook.csv").decode("utf-8-sig")), delimiter=";"
            )
        )
    if len(table) != 500:
        raise ValueError("Unexpected post count")
    items = []
    for i, r in enumerate(table[:5], 1):
        items.append(
            {
                "campaign_name": "UCI post row " + str(i),
                "source_platform": "facebook_page",
                "data_source": "UCI 368 / Moro, Rita and Vala (2016)",
                "provenance": "observational",
                "impressions": int(r["Lifetime Post Total Impressions"]),
                "reach": int(r["Lifetime Post Total Reach"]),
                "creative_format": r["Type"],
                "x_scope": "lifetime_post",
                "x_paid_flag": r["Paid"],
            }
        )
    (dest / "samples/facebook_posts.json").write_text(
        json.dumps(items, indent=2) + "\n", encoding="utf-8"
    )
    print(len(table), len(items), items[0]["impressions"], items[0]["reach"])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[2] == "--uci":
        uci(Path(sys.argv[1]), Path(__file__).resolve().parents[1] / "data")
    else:
        prepare(Path(sys.argv[1]), Path(__file__).resolve().parents[1] / "data")
