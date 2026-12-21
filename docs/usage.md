# Input, policy and analysis

[Italian quick start](../README.it.md) · [Examples](../data/synthetic) · [Metric logic](../src/aidefine_ads/analytics.py)

## Export contract

Supply one aggregate row per date, account, campaign, optional breakdown, source, attribution scope and event. Ensure mutually exclusive rows of the same grain. Exclude subtotals, totals, personal identifiers, free-text records about people and secrets. Split overlapping exports. Reject inputs if the origin or counting rule is uncertain. File scanning is a backstop, not a PII certification.

- CLI commands are `validate`, `analyze` and `manifest`. Put one or more files before switches. Exit 2 means invalid input, blocked mode or unavailable output. In Python, `analyze(list_of_dicts, config)` also accepts manually structured data. Neither path treats missing values as zero. Check `validation.valid` before using normalized rows outside the engine.
- Files use UTF-8 or BOM-marked UTF-16. CSV may use comma, semicolon or tab. JSON accepts one object, an array or `{"rows":[...]}`. Use static XLSX values without formulas or external links. ZIP permits only supported exports and is read in memory. Up to 16 MiB per file or inflated archive, 24 members for ordinary ZIP, 50,000 rows per run and 160 columns per table. Large reports should be partitioned outside the skill. No macro, legacy XLS or encrypted workbook support.
- Column aliases cover Italian and English. `mapping` maps exact header names to canonical fields. Unknown columns are counted and dropped. `x_` fields allow bounded scalar extensions. £ and € identify specific currencies. Supply an explicit currency for $. Use `locale` it or en for ambiguous thousands or dates. ISO dates and numeric JSON fields are preferred.
- Preserve a daily report's own IANA timezone. Offset timestamps can be rebucketed to a declared zone. Daily aggregates are never shifted into another zone. Use the same date grain throughout. Currency is major units except the four original minor-unit fixtures and explicit API transforms. To convert, supply `convert_to` and `rates` entries containing `date`, `from`, `to`, positive `rate` in target per source unit, `verified: true` and source `url` starting with HTTPS. This records a human attestation. The engine does not verify a website or combine previously incompatible observations.
- A working batch needs campaign_id or campaign_name and at least one observation. Incomplete descriptive data can pass validation without qualifying for a budget decision. Exact repeats are removed. A conflicting row at the same grain quarantines the batch. Scope splits and tracking gaps block increases. Cross-file deduplication requires consistent identifiers and dimensions.

### Common fields

| Category | Canonical keys |
|---|---|
| Identity | tenant_id, source_platform, account_id, campaign_id, campaign_name, ad_group_id, ad_id, creative_id |
| Context | objective, industry, country, funnel_stage, device, placement, audience, date, timezone, currency |
| Delivery | spend, impressions, clicks, link_clicks, reach, frequency, landing_page_views, sessions, engaged_sessions |
| Outcomes | leads, qualified_leads, registrations, purchases, conversions, conversion_value, revenue, crm_conversions, duplicate_conversions |
| Economics | variable_costs, acquisition_spend, marketing_spend, new_customers, ltv, budget, elapsed_fraction |
| Creative | concept, headline, ad_copy, description, offer, hook, cta, clarity, audience_fit, value_proposition, creative_format, media_metadata, video_views, video_starts, video_completions, video_completion_rate |
| Measurement | event_name, event_verified, conversion_definition, conversion_origin, attribution_window, attribution_model, utm_source, utm_campaign, pixel_verified, server_verified, dedup_verified, consent_gap, ga4_event_verified |
| Provenance | data_source, provenance, collection_timestamp with offset, reporting_status, computed data_quality_status |

## Configurazione italiana

Crea il JSON localmente da informazioni confermate. Il file dati e il file delle regole hanno ruoli distinti. `defaults` è ammesso per il contesto, mai per conteggi o flag di verifica. Esempio sintattico senza obiettivi economici.

```json
{
  "tenant_id": "cliente_A",
  "language": "it",
  "locale": "it",
  "mode": "READ",
  "profile": "tracking",
  "mapping": {"Spesa netta": "spend"},
  "defaults": {"currency": "EUR", "timezone": "Europe/Rome"}
}
```

```sh
PYTHONPATH=src python3 -m aidefine_ads validate /percorso/campagne.csv --config /percorso/policy.json
PYTHONPATH=src python3 -m aidefine_ads analyze /percorso/campagne.csv --config /percorso/policy.json --out reports/cliente_A --formats md,json,csv,html,xlsx,pdf
```

Per la decisione servono origine `platform`, evento verificato, obiettivo, definizione, finestra, modello, data, spesa, valuta, data di raccolta, conteggio, perimetro omogeneo e stato `final`, `finalized` o `complete`. `policy` accetta `target_cpa` o `target_roas`, `min_conversions`, `test_cap`, `max_loss`, `expected_event`, `review_days` e `action`. Se specifichi entrambi i target, devono essere rispettati entrambi. Le soglie in denaro si riferiscono alla valuta dell’analisi. Se esiste già un budget del periodo, il margine residuo limita la proposta. Nessun aumento viene eseguito.

Le strategie `bounded` e `gradual` consentono solo una proposta limitata. `gradual` richiede più giornate, oltre ai vincoli economici. Le strategie `reduce`, `pause`, `creative`, `audience` e `reallocate` selezionano una possibile azione in caso di prestazione insufficiente. La scelta è una regola esplicita, senza pretesa di trovare l’allocazione ottimale. Un aumento proposto si ferma al tetto, se cambia il perimetro o se la misura si interrompe. Le politiche della demo sono inventate.

## Reporting and comparisons

`language` defaults to it and may be en. Profiles are executive, technical, comparison, dashboard, budget, tracking, weekly, monthly, creative and forecast. They share one validated decision object and twelve-section presentation. Weekly selects the last seven days. Monthly selects month-to-date. Missing active days trigger a warning. A full history is retained for comparison. Other profiles are views of the supplied range, with extra details where available. The JSON is authoritative for machine-readable formulas, assumptions, warnings and all group records. Exact decimal scalars serialize as strings. Summary formats round display values. Long PDF fields may be shortened. Use the JSON for any decision.

`period` accepts day, week, month, year or custom. `period_end` is ISO. Month and year compare like elapsed periods. `custom_dates` lists two nonoverlapping ranges as start, end, start, end. Comparison refuses mixed scope, absent verification or incomplete date coverage. Default grouping preserves platform, source, account, event, attribution, campaign and breakdown dimensions. `combine: true` permits pooling compatible homogeneous slices with optional `group_by` dimensions only after independent verification of non-overlap. Cross-channel comparisons are pairwise against the first group. They never add unique reach or claim deduplication. Use the original totals for blended business measures.

## Statistical and financial limits

- Reported CPA and ROAS require usable denominators and consistent verified events. CTR and CVR use percentage points. Account conversions may include views. A conversions/clicks ratio is descriptive and is not necessarily a post-click probability. Lifetime value, acquisition spending and customers must share a cohort. `budget` is one period total, never a repeated daily allowance. `elapsed_fraction` is in [0,1]. Contribution margin is (revenue − variable costs) / revenue before ad costs. Break-even CPA uses attributable purchases associated with that margin. Marginal ratios use changes for comparable consecutive observations, without causal identification.
- `benchmarks` is a list of records. See [eligibility](../src/aidefine_ads/benchmarks.py) and [example](../data/benchmarks/google.json). Historical evidence requires `kind=history` with matching tenant, account and provenance. `benchmark_policy` defaults to minimum 30 observations and maximum 365 days between reference end and analysis period start. These are configurable screening choices. Age, validity, source, verified method and all context keys must pass. Relevance starts at 100 and loses eight per recorded mismatch. No failed match is used for optimization.
- `max_age_days` defaults to 30. `alerts` accepts `min_days` (14), `min_clicks` (30), `min_events` (5) and `threshold` (3.5). These are screening parameters, independent of economic targets. Rolling trends use up to 28 previous days or up to 12 matching weekdays with 57+ contiguous final days. The robust scale is the greater of 1.4826 × MAD and a noise floor of 10% of the median, also at least the square root of the median for counts. Alerts are descriptive. A sudden loss of events triggers a separate measurement review. Segmentation and reporting delay can produce false signals.
- `forecast_days` accepts 1–31, month_end for remaining days or next_month immediately after month close. The baseline uses the previous seven complete days. Require at least 28 days and at least horizon + 21 observations. Backtests use up to 60 historical origins and no future information in fitting. Absolute-error p90 yields a descriptive range, propagated for ratios. Overlapping folds and changes in delivery limit coverage. With sufficient history the engine evaluates four previous matching weekdays on the same validation dates, without automatically selecting that model.
- `simulation` requires PREPARE. See [an explicit plan](../data/synthetic/plan.json). Three elasticities model a response factor (proposed/current)^elasticity, with 1 meaning linear. Inputs are supplied assumptions. The result uses constant value per event and sorts outcomes by channel. The fixed total and channel bounds must agree. `max_loss` conservatively limits total gross increases, without credit for cuts elsewhere. This is a feasibility check, not a fitted response curve, causal recommendation or profit forecast.
- Creative summaries bind copy and declared metadata to measured groups. Hypotheses must be tested with a single changed factor, controlled audience, end date and success rule. No image, video or individual audience is examined.
