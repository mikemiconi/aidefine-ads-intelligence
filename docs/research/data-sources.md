# Candidate screening · 2026-12-21

[Machine-readable catalog](../../data/catalog.json) includes direct file URLs for the two downloaded datasets, authors, methodology, dates, permissions, sample restrictions, metric coverage and gaps. Unknown values remain null. Sample size denotes observed entities, not the number of published cells.

| Candidate | Class | Decision |
|---|---|---|
| [Google Ads ecommerce benchmarks](https://huggingface.co/datasets/DigitalDarts/ecommerce-google-ads-benchmarks) | public_benchmark | Reference and parser checks only. Five selected medians. No automatic eligibility. |
| [Facebook Metrics](https://doi.org/10.24432/C5QK55) | observational | Check frequency on individual lifetime post observations. Never a paid performance benchmark. |
| [GA4 obfuscated ecommerce sample](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset) | observational | Schema reference only. Event-level rows excluded. |
| [BigQuery Public Datasets](https://docs.cloud.google.com/bigquery/public-data) | directory | Discovery only |
| [Attribution modeling and bidding](https://ailab.criteo.com/criteo-attribution-modeling-bidding-dataset/) | observational | Methods only. Excluded user-level logs. |
| [Avazu CTR prediction](https://www.kaggle.com/competitions/avazu-ctr-prediction/rules) | observational | Excluded. Competition rules and device identifiers. |
| [Internet Advertisements](https://www.archive.ics.uci.edu/dataset/51/internet%2Badvertisements) | observational | No use for CPA or ROAS |
| [Meridian national example](https://github.com/google/meridian/blob/main/meridian/data/simulated_data/csv/national_all_channels.csv) | synthetic | Schema inspiration only |
| [Robyn examples](https://facebookexperimental.github.io/Robyn/docs/features/) | example | Method review only |
| [Search benchmarks 2026](https://www.wordstream.com/blog/2026-google-ads-benchmarks) | public_benchmark | Context only. No copied numeric table. |
| [Digital Ads Benchmark Q4 2025](https://tinuiti.com/research-insights/research/digital-ads-benchmark-report-q4-2025/) | public_benchmark | Historical context only |
| [Home services benchmarks](https://www.wordstream.com/wp-content/uploads/2025/06/ws-guide-home-services-benchmarks-2025.pdf) | public_benchmark | Context only |
| [ChatGPT Ads customer stories](https://ads.openai.com/customers/stream) | case_study | Qualitative reading, no platform target |
| [Synthetic regression campaigns](../../data/synthetic/scenarios.json) | synthetic | Regression tests only |

## Methods

[Google Research on geo experiments](https://research.google/pubs/estimating-ad-effectiveness-using-geo-experiments-in-a-time-based-regression-framework/) informs the distinction between observational attribution and incremental effects. The local scenario simulator does not implement a causal model. [Meridian license](https://github.com/google/meridian/blob/main/LICENSE) and [Robyn code license](https://github.com/facebookexperimental/Robyn/blob/main/LICENSE) do not by themselves establish reuse rights for arbitrary datasets. [ECB exchange rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) are one possible reference for a human-supplied daily quotation, subject to date, direction and permitted use. No automatic FX lookup is performed. [OpenAI measurement guidance](https://help.openai.com/en/articles/20001214-measuring-campaign-performance-in-ads-manager) provides product context, not a universal target.

**Review outcome.** No licensed, matched public ChatGPT Ads cohort was established in this search. That is a limit of the evidence reviewed. Client-managed eligible history is the preferred comparator.
