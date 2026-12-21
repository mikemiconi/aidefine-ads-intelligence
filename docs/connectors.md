# Connector setup and validation

[Platform matrix](research/platform-capabilities.md) · [Request contracts](research/api-comparison.md) · [Mock tests](../tests/test_connectors.py)

## Without credentials

Run `PYTHONPATH=src python3 -B -m unittest discover -s tests -p test_connectors.py -v`. Tests construct local response objects and a callback recording requests. They never invoke external accounts. Read the report through `analyze` after checking `validation.valid`. A Python callback is a trust boundary. Do not pass an arbitrary URL, authentication header, token, approved account or executable module from an uploaded file.

```python
from aidefine_ads.connectors import Connector, Grant
from aidefine_ads.governance import Context
def fixture(grant, account, request):
    assert request.method == "GET"
    return 200, {}, {"has_more": False, "data": [
        {"campaign_id":"demo1", "readable_time":"2026-03-01",
         "impressions":6000, "clicks":146, "spend":"210"}
    ]}
provider = Connector(Context("demo"), Grant("demo", "chatgpt", ("test",), True), fixture)
check, rows = provider.performance("test", "2026-03-01", "2026-03-01",
                                   "Europe/Rome", currency="EUR", origin="synthetic")
assert check["valid"] and rows[0].get("conversions") is None
```

The flag in this example is for the local fixture. It never authenticates an account. `status()` identifies a host grant only. `accounts()` lists its allowlist and `campaigns()` discovers only campaigns observed within the requested range. `capabilities()` documents the subset of fields. Meta and TikTok expose ad-level `creative_performance`. Ad IDs do not prove which creative version was shown. ChatGPT Ads collects provider goal totals when supplied, without inferring which event was verified. The connector deliberately leaves unverified CPA unavailable.

## Future authorized host

1. Confirm the owner, account, permitted dates, locale, purpose, provider eligibility, rate limits and data-use terms. Choose read-only resources. If any capability is missing use an owner-provided aggregate export. Never send secrets in a prompt, an environment example, a fixture or a report.
2. Implement a host-owned callback taking grant, account and Request. Bind the verified account to a provider credential outside this software. Validate tenant, approved scope, issuer, HTTPS hostname, path and operation each time. Reject redirects. Apply bounded response sizes and timeouts. Encode repeated query parameters as repeated names. Only Google Ads search and GA4 runReport use read-only POST bodies. Return HTTP status, safe headers and decoded JSON or Drive CSV bytes. Do not log bodies or credentials.
3. For Sheets specify a finite authorized A1 range, locale and currency. For Drive an allowed file ID selects the export. For GA4 pass the authorized property ID. For Meta, Google Ads and TikTok use the numeric scoped account identifier. For ChatGPT Ads the host must bind the key to the account, because the endpoint is account-relative. Confirm timezone and daily date representation. Do not invent missing fields, including omitted zero-metric dates.
4. Adapters cap pagination at 100 pages and three attempts per page, reject stalled cursors, fail closed on 401/403 and stop on long retry requests. They do not follow a provider-supplied next URL. Provider dimensions, quotas and version changes still need account-level contract tests. Manually reconcile date, spend, count, scope, latency and totals to an export. Check authorization revocation before live promotion.
5. Native tools are separate. See [orchestration](../skill/references/connectors.md). Spotify, LinkedIn, HubSpot, Shopify and Supabase use `aggregate_export` with prepared canonical rows. It is an import helper only. Never feed personal CRM or transaction logs into the skill. No OAuth enrollment, vault, remote scheduler or production API access is bundled.
