# Architecture

The project contains two isolated execution paths. `field_lab.py` still accepts the original fixture schema and computes in minor units. `src/aidefine_ads` implements the aggregate model with Python Decimal and major currency units. Both are copied into the skill at build time. No service is required for analysis.

| Boundary | Code | Contract |
|---|---|---|
| Entry | cli, engine, utils | Trusted config, pseudonymous tenant, validated report or explicit failure |
| Input | ingestion, schemas, normalization | Bounded readers, aliases, validation, deduplication, source and timestamps |
| Reporting services | connectors | Named request plans, injected scoped transport, conservative response adapters. Native chat tools handled by SKILL.md |
| Statistics | analytics, benchmarks, insights | Sufficient totals, scope checks, descriptive comparisons, temporal alerts, simulation and baseline forecasts |
| Judgment | decisions | Tracking audit, explicit policy, evidence, approval and stop conditions. No dispatcher |
| Output | reporting, pdf_report | Local summaries, exact JSON, escaped markup, no external scripts |
| Memory | storage | Optional SQLite or server-owned SQL connection. No storage by default |
| Control | governance | READ, PREPARE, disabled WRITE, host manifest |

`analyze(records, cfg, validation_only=True)` is the safe inspection boundary. Invalid batches return validation only. The caller must enforce data-use permissions before ingestion. The tenant argument is a routing identifier, not authentication. A secure host derives it from identity and enforces a dataset grant. Keep one client and one approved output directory per invocation. Use disposable isolated processes for untrusted files and OS memory/time limits. Input checks cannot prove the absence of personal data. Never process customer lists. Static export readers reject archive traversal, links, duplicate keys and formula-bearing spreadsheets. CSV neutralization reduces risk but spreadsheet importers may reinterpret text. Do not enable external content.

## Historical storage

The CLI never persists history across sessions. A host may opt into `History.local` on a private path. Store only necessary pseudonymous aggregate payloads. Types cover snapshot, metric, benchmark, analysis, decision, recommendation, approval, experiment and forecast_error. No approval changes execution privileges.

```python
from aidefine_ads.governance import Context
from aidefine_ads.storage import History
h = History.local(Context("demo"), ":memory:", retention_days=30)
try:
    h.put("decision", "run_001", {"outcome": "HOLD"})
    assert h.list("decision")[0]["ref"] == "run_001"
    h.delete("decision", "run_001")
    h.purge_expired()
finally:
    h.close()
```

Expiry is computed from the UTC creation day. Expired records disappear from reads. The host must call `purge_expired` and separately expire backups. Local SQLite uses secure_delete and tenant predicates. Protect files with OS controls and encryption where appropriate. SQL predicates do not protect clients with raw database access. For PostgreSQL or Supabase use [the reviewable migration](migrations/001_postgres.sql) and a trusted server-bound connection implementing execute, commit, rollback and close. Tenant binding must survive each commit. Never let a user set the tenant variable. Use isolated roles without bypass privileges, server-side authorization and RLS. No direct browser access. The SQL path has a mock binding test only. No database was provisioned.

## Hermes contract and future schedules

`python -m aidefine_ads manifest` describes local capabilities. A future host registers the analysis tool with Hermes Tool Registry, asks Governance Core for a read grant with account, source, date range and purpose, and routes only a permitted aggregate to the model for explanation. Approvals and audit records reside with the host. A job must use a tenant-scoped idempotency key and immutable policy version, check freshness and grant expiry on every run, and place a local proposal in a review queue. Never deliver automatically. There is no timer, approval callback or mutation transport here.

A future change proposal must be tied to the exact account, frozen amounts, policy, evidence digest, reviewer, expiry and stop rules. A separate reviewed deployment would have to recheck authorization, stale state, revocation and idempotency before applying anything. This release has no write permission or execution path. It does not duplicate Hermes policy management.

## Build and reproducibility

The build script verifies each path and digest in the release inventory, then copies package sources, original lab, references and selected demo resources into a standalone skill. It copies that same skill into the project archive under `.agents/skills`. Rebuild from source and compare contents. Relative docs and tests run after extraction. No dependence on original checkout or cloud services. Changing the generated copy alone is not a source change.
