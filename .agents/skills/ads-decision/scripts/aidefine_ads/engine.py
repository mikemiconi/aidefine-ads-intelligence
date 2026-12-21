"""Orchestration. Batch validation precedes any calculation, including pooled analysis."""

from datetime import date, timedelta

from .analytics import compare, groups, kpis, period_pair, totals
from .benchmarks import match
from .decisions import Policy, audit, decide
from .export_measurement import measurement_for
from .governance import Context, now
from .insights import alerts, creative, forecast, scenarios
from .normalization import convert_currency, fresh, normalize

PROFILES = [
    "executive",
    "technical",
    "comparison",
    "dashboard",
    "budget",
    "tracking",
    "weekly",
    "monthly",
    "creative",
    "forecast",
]


def validate(records, cfg):
    ctx = Context(cfg["tenant_id"], cfg.get("mode", "READ"))
    if cfg.get("synthetic_only") is True and cfg.get("defaults"):
        raise ValueError("Demo mode requires explicit observations without defaults")
    v, rows = normalize(
        records, ctx, cfg.get("defaults"), cfg.get("mapping"), cfg.get("locale", "auto")
    )
    if (
        v["valid"]
        and cfg.get("synthetic_only") is True
        and any(r.get("provenance") != "synthetic" for r in rows)
    ):
        v["valid"] = False
        v["errors"].append(
            {
                "issue": "Demo configuration requires explicitly synthetic rows. Supply a separate authorized policy."
            }
        )
        return ctx, v, []
    if v["valid"] and cfg.get("convert_to"):
        rows = [convert_currency(r, cfg["convert_to"], cfg.get("rates", [])) for r in rows]
        v["fx"] = [
            {
                "date": r["date"],
                "from": r["x_fx_original"],
                "to": r["currency"],
                "rate": r["x_fx_rate"],
                "source": r["x_fx_source"],
            }
            for r in rows
            if "x_fx_rate" in r
        ]
    return ctx, v, rows


def analyze(records, cfg, validation_only=False):
    ctx, validation, rows = validate(records, cfg)
    result = {"validation": validation, "mode": ctx.mode, "groups": []}
    if not validation["valid"] or validation_only:
        return result
    lang = cfg.get("language", "it")
    profile = cfg.get("profile", "executive")
    if lang not in ("it", "en") or profile not in PROFILES:
        raise ValueError("Unsupported report")
    as_of = date.fromisoformat(cfg.get("as_of", now()[:10])).isoformat()
    result.update(as_of=as_of, language=lang, profile=profile, tenant_id=ctx.tenant)
    policy = Policy(**cfg.get("policy", {}))
    refs = cfg.get("benchmarks", [])
    default_horizon = 7 if profile == "forecast" else None
    h = cfg.get("forecast_days", default_horizon)
    period = cfg.get("period", {"weekly": "week", "monthly": "month"}.get(profile))
    for batch in groups(rows, cfg.get("group_by", []), cfg.get("combine", False)):
        history = batch
        report_end = cfg.get("period_end") or max(
            (r["date"] for r in batch if r.get("date")), default=as_of
        )
        truncated = False
        if profile in ("weekly", "monthly"):
            end = date.fromisoformat(report_end)
            start = end - timedelta(days=6) if profile == "weekly" else end.replace(day=1)
            history = [r for r in batch if r.get("date") and r["date"] <= report_end]
            batch = [r for r in history if r["date"] >= start.isoformat()]
            if not batch:
                raise ValueError("No observations in requested period")
            truncated = len({r["date"] for r in batch}) != (end - start).days + 1
        t = totals(batch)
        findings = audit(batch, t, validation)

        def risk(code, evidence, check, findings=findings):
            findings.append(
                dict(
                    code=code,
                    severity="HIGH",
                    evidence=evidence,
                    possible="scope, delay or reporting gap",
                    verify=check,
                    action="review before increasing",
                )
            )

        if (
            t["period"][0]
            and t["observed_days"]
            != (date.fromisoformat(t["period"][1]) - date.fromisoformat(t["period"][0])).days
            + 1
        ):
            risk("MISSING_DAYS", t["period"], "confirm inactive days with source")
        if t["period"][1] and t["period"][1] > as_of:
            risk("FUTURE_REPORT", t["period"], "verify reporting date")
        age = sorted(
            {
                fresh(r.get("collection_timestamp"), as_of, cfg.get("max_age_days", 30))
                for r in batch
            }
        )
        if "UNKNOWN" in age:
            risk("UNKNOWN_FRESHNESS", age, "verify collection date before spending")
        if any(s in age for s in ("STALE", "FUTURE")):
            risk("CHECK_FRESHNESS", age, "request current extract")
        if any(
            r.get("date")
            and r.get("collection_timestamp")
            and r["date"] > r["collection_timestamp"][:10]
            for r in batch
        ):
            risk("DATE_ORDER", t["period"], "check local date and UTC collection time")
        if truncated:
            risk("INCOMPLETE_PERIOD", t["period"], "request all reporting days")
        anomal = alerts(history, **cfg.get("alerts", {}))
        for a in anomal["alerts"]:
            if a["signal"] == "conversions_down":
                risk("EVENT_DROP", a, "check receipt of attributed events and latency")
        decision = decide(t, findings, policy, as_of, lang)
        public = {
            k: v
            for k, v in t.items()
            if k
            in (
                "tenant_id",
                "campaign_id",
                "campaign_name",
                "account_id",
                "source_platform",
                "ad_id",
                "ad_group_id",
                "creative_id",
                "concept",
                "country",
                "device",
                "audience",
                "placement",
                "industry",
                "objective",
                "data_source",
                "provenance",
                "timezone",
                "currency",
                "event_name",
                "event_verified",
                "period",
                "n_rows",
                "observed_days",
                "conversion_definition",
                "conversion_origin",
                "attribution_window",
                "attribution_model",
                "reporting_status",
                "spend",
                "impressions",
                "clicks",
                "sessions",
                "conversions",
                "crm_conversions",
                "conversion_value",
                "revenue",
                "budget",
                "reach",
                "funnel_stage",
            )
        }
        item = dict(
            totals=public,
            kpis=kpis(t),
            findings=findings,
            anomalies=anomal,
            decision=decision,
            benchmark=match(t, refs, as_of, **cfg.get("benchmark_policy", {})),
            freshness=age,
            collections=sorted(
                {r["collection_timestamp"] for r in batch if r.get("collection_timestamp")}
            ),
        )
        item.update(measurement_for(batch, t, cfg, policy, decision, as_of, lang))
        if ctx.mode == "PREPARE":
            item["proposal"] = ctx.prepare(decision)
        if h is not None:
            item["forecast"] = forecast(history, h)
        if period:
            item["period_comparison"] = period_pair(
                history,
                report_end,
                period,
                cfg.get("custom_dates"),
            )
        if t.get("creative_id") or t.get("concept"):
            item["creative"] = creative(t, anomal)
        result["groups"].append(item)
    if len(result["groups"]) > 1:
        first = result["groups"][0]["totals"]
        result["comparisons"] = [
            {"reference_index": 0, "index": i, **compare(first, item["totals"])}
            for i, item in enumerate(result["groups"][1:], 1)
        ]
    if cfg.get("simulation"):
        if ctx.mode != "PREPARE":
            raise PermissionError("Simulation requires PREPARE")
        result["simulation"] = scenarios(**cfg["simulation"])
    return result
