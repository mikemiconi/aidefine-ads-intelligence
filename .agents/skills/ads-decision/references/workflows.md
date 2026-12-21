# Inputs and reports

Use Python 3.11+. CSV, TSV, JSON arrays or objects and ZIP of exports work offline. For XLSX use openpyxl with defusedxml or request a plain CSV. Supply one row per day, entity, breakdown and attribution scope. Do not mix totals, subtotals and detailed rows. Use UTF-8, ISO dates, IANA zones and major currency units. Italian `Data`, `Spesa`, `Clic` and `Conversioni` are recognized. Supply `locale` for ambiguous dates and thousands.

Minimal trusted config
```json
{"tenant_id":"client_A","language":"it","locale":"it","profile":"tracking","defaults":{"source_platform":"meta","currency":"EUR","timezone":"Europe/Rome"},"mapping":{"Costo netto":"spend"}}
```
Replace example facts with verified facts, omit all unknown ones. Use `demo/demo.json` for field names and `demo/policy.json` for policy syntax only. Include campaign_id, account_id, date, spend, currency, timezone, objective, source_platform, provenance, conversion_origin, event_name, event_verified, conversion_definition, attribution_model, attribution_window, conversions, reporting_status and collection_timestamp for a decision. Provide flags in observed rows only. Do not claim finality or verification without evidence. Accepted provenance includes observational, anonymized_client, synthetic, public_benchmark and model_generated.

Set `profile` to executive, technical, comparison, dashboard, budget, tracking, weekly, monthly, creative or forecast. Optional `period` day/week/month/year/custom and `custom_dates` of four ISO dates. Use `forecast_days` 1–31, month_end or next_month after a closed month. See `demo/plan.json` for PREPARE and `demo/history.json` for a fictional series. Scenario elasticities are assumptions. Choose `--formats md,json,html,csv` or add xlsx and pdf with the optional libraries. Use a new local folder. See JSON for all computed detail. Never use a plan as permission to act.

For v0.2.0 see [policy profiles](policy-profiles.md).
