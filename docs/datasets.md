# Data inventory and renewal

[Catalog](../data/catalog.json) · [Attribution and changes](../data/samples/NOTICE.md) · [Screening decisions](research/data-sources.md)

Two external datasets passed this limited-use review. Both are aggregate, openly attributed sources. Raw files stay outside this tree. The Google Ads extract is a benchmark, the UCI sample contains post observations. Neither provides a matched ChatGPT Ads comparison. Check raw bytes against the SHA-256 pin before any transformation. The scripts reject unexpected revisions. Recheck terms, dates, scope and sample, then update the pin and tests under review. Do not refresh silently.

```sh
python3 scripts/download_datasets.py /tmp/darts-source.csv
python3 scripts/prepare_datasets.py /tmp/darts-source.csv
python3 scripts/download_datasets.py /tmp/uci-facebook.zip --uci
python3 scripts/prepare_datasets.py /tmp/uci-facebook.zip --uci
python3 scripts/synthetic.py
```

Download destinations must be new. For offline verification add `--from-file PATH` to either download command. Preparation regenerates the curated samples only. The final script recreates 36 deterministic synthetic fixtures, two example policies, three demo cases and a 63-day series. All demo thresholds, account IDs, attribution and timing are fictional. They describe exercises, never platform defaults. The unchanged historical lab uses separate minor-unit fixtures.

Use provenance `observational`, `public_benchmark`, `anonymized_client`, `synthetic` or `model_generated`. No real client, user-event, model-generated or raw traffic datasets ship here. Unclassified files are descriptive only. User-supplied benchmark verification is a declaration requiring human review. `valid_until` is mandatory for matching. A reference with no expiry or exact cohort size remains ineligible.

The UCI example uses `campaign_name` solely as a post locator for a compatibility test. Source platform `facebook_page` is deliberately distinct from paid Meta campaigns. No date, advertiser, event or spend is invented.
