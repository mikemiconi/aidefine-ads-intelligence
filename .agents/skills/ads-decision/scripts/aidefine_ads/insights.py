"""Conservative exploratory time-series methods and what-if arithmetic."""

from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal as D
from statistics import median

from .analytics import groups, values


def daily(rows):
    if (
        not rows
        or len(groups(rows)) != 1
        or any(
            not r.get("date")
            or r.get("reporting_status") not in ("complete", "final", "finalized")
            for r in rows
        )
    ):
        return []
    items = sorted(rows, key=lambda r: r["date"])
    if any(
        (date.fromisoformat(b["date"]) - date.fromisoformat(a["date"])).days != 1
        for a, b in zip(items, items[1:], strict=False)
    ):
        return []
    return items


def alerts(rows, min_days=14, threshold=3.5, min_clicks=30, min_events=5):
    days = daily(rows)
    if min_days < 7 or D(str(threshold)) <= 0 or min_clicks < 1 or min_events < 1:
        raise ValueError("Invalid alert policy")
    if len(days) <= min_days:
        return {"status": "insufficient_complete_history", "alerts": []}

    def point(r):
        return {**r, **values(r)}

    target = point(days[-1])
    seasonal = len(days) >= 57
    base = [point(r) for r in (days[-8::-7][:12] if seasonal else days[-29:-1])]
    output = []
    for k in (
        "spend",
        "impressions",
        "clicks",
        "conversions",
        "cpa",
        "ctr",
        "cpc",
        "frequency",
        "roas",
    ):
        data = [r.get(k) for r in base]
        x = target.get(k)
        if x is None or None in data:
            continue
        if k in ("ctr", "cpc", "cpa", "conversions", "roas") and any(
            (r.get("clicks") or 0) < min_clicks for r in [*base, target]
        ):
            continue
        if k in ("conversions", "cpa", "roas") and (
            any(r.get("event_verified") is not True for r in [*base, target])
            or median([r.get("conversions") or 0 for r in base]) < min_events
        ):
            continue
        mid = median(data)
        mad = median([abs(v - mid) for v in data])
        if mid <= 0:
            continue
        # A flat reference is not infinite statistical confidence.
        floor = (
            max(mid / D(10), mid.sqrt())
            if k in ("conversions", "clicks", "impressions")
            else mid / D(10)
        )
        scale = max(mad * D("1.4826"), floor)
        z = (x - mid) / scale
        if abs(z) < D(str(threshold)):
            continue
        signal = k + ("_up" if z > 0 else "_down")
        ideas = {
            "ctr_down": "creative fatigue or a change in audience mix",
            "frequency_up": "audience saturation",
            "cpa_up": "placement mix or rising costs",
            "conversions_down": "tracking interruption or lower demand",
            "cpc_up": "auction pressure",
            "clicks_up": "traffic composition",
            "spend_up": "budget pacing",
            "roas_up": "attribution or improved response",
        }
        output.append(
            dict(
                signal=signal,
                observed=x,
                median=mid,
                mad=mad,
                robust_score=z,
                n=len(base),
                date=target["date"],
                hypothesis=ideas.get(signal, "mix, delivery or measurement change"),
                check="compare like-for-like breakdowns and event logs",
                causal=False,
            )
        )
    return {"status": "weekday" if seasonal else "rolling", "alerts": output}


def forecast(rows, horizon=7):
    days = daily(rows)
    if len(days) < 28:
        return {"status": "insufficient_complete_history"}
    last = date.fromisoformat(days[-1]["date"])
    if horizon == "next_month":
        if last.day != monthrange(last.year, last.month)[1]:
            return {"status": "require_closed_month"}
        next_day = last + timedelta(days=1)
        horizon = monthrange(next_day.year, next_day.month)[1]
    if horizon == "month_end":
        horizon = monthrange(last.year, last.month)[1] - last.day
    if type(horizon) is not int or not 1 <= horizon <= 31:
        return {"status": "no_valid_horizon"}
    if len(days) < 21 + horizon:
        return {"status": "insufficient_backtest"}
    series = {}
    for metric in (
        "spend",
        "impressions",
        "clicks",
        "conversions",
        "conversion_value",
        "revenue",
    ):
        if metric in ("conversions", "conversion_value") and any(
            r.get("event_verified") is not True
            or r.get("conversion_definition") != r.get("event_name")
            or not r.get("event_name")
            for r in days
        ):
            continue
        vals = [r.get(metric) for r in days]
        if None in vals:
            continue

        def predict(i, vals=vals):
            return sum(vals[i - 7 : i], D(0)) * horizon / 7

        errors = [
            abs(sum(vals[i : i + horizon], D(0)) - predict(i))
            for i in range(max(7, len(vals) - horizon - 59), len(vals) - horizon + 1)
        ]
        radius = sorted(errors)[(len(errors) * 9 + 9) // 10 - 1]
        est = predict(len(vals))
        series[metric] = {
            "estimate": est,
            "empirical_range": [max(D(0), est - radius), est + radius],
            "mae": sum(errors) / len(errors),
            "folds": len(errors),
        }
        if len(vals) >= 56 + horizon:
            # Challenger evaluated on exactly the same origins with no automatic model selection.
            challenger = []
            shadow = []
            for i in range(max(28, len(vals) - horizon - 59), len(vals) - horizon + 1):
                actual = sum(vals[i : i + horizon], D(0))
                seasonal = sum(
                    (
                        sum(vals[i - 7 * j + offset % 7] for j in range(1, 5)) / D(4)
                        for offset in range(horizon)
                    ),
                    D(0),
                )
                challenger.append(abs(actual - seasonal))
                shadow.append(abs(actual - predict(i)))
            series[metric]["benchmark_model"] = {
                "model": "four matching weekdays",
                "mae": sum(challenger) / len(challenger),
                "same_origins_baseline_mae": sum(shadow) / len(shadow),
                "folds": len(shadow),
                "selected": False,
            }
    for metric, a, b in [
        ("cpa", "spend", "conversions"),
        ("roas", "conversion_value", "spend"),
    ]:
        if a in series and b in series and series[b]["estimate"] > 0:
            den = series[b]
            num = series[a]
            series[metric] = {
                "estimate": num["estimate"] / den["estimate"],
                "empirical_range": [
                    num["empirical_range"][0] / den["empirical_range"][1],
                    num["empirical_range"][1] / den["empirical_range"][0]
                    if den["empirical_range"][0] > 0
                    else None,
                ],
            }
    return {
        "status": "baseline" if series else "insufficient_metrics",
        "method": "trailing 7-day mean, overlapping rolling origins. Empirical p90 absolute errors, ratio bounds propagated. No guaranteed coverage.",
        "from": str(last + timedelta(days=1)),
        "through": str(last + timedelta(days=horizon)),
        "days": horizon,
        "metrics": series,
    }


def scenarios(
    channels,
    elasticities,
    fixed_total=None,
    max_loss=None,
    target_cpa=None,
    target_roas=None,
):
    """Inputs are explicit hypotheses for one horizon. Worst case is full loss of incremental spend."""

    def num(x):
        d = D(str(x))
        if not d.is_finite() or d < 0 or d > D("1e16"):
            raise ValueError("Invalid assumption")
        return d

    if (
        not channels
        or len({c.get("currency") for c in channels}) != 1
        or not channels[0].get("currency")
    ):
        raise ValueError("One currency required")
    if len({c["name"] for c in channels}) != len(channels):
        raise ValueError("Duplicate channel")
    exps = list(map(num, elasticities))
    if len(exps) != 3 or min(exps) <= 0 or max(exps) > 1:
        raise ValueError("Supply three elasticities in (0,1]")
    items = []
    increment = D(0)
    for c in channels:
        old, new, low, high, conv, val = [
            num(c[k])
            for k in (
                "current",
                "proposed",
                "min",
                "max",
                "conversions",
                "conversion_value",
            )
        ]
        if not old or not low <= new <= high:
            raise ValueError("Budget outside boundaries or zero baseline")
        increment += max(D(0), new - old)
        by_case = {}
        for label, (factor, power) in zip(
            ("conservative", "central", "optimistic"),
            sorted(((new / old) ** e, e) for e in exps),
            strict=True,
        ):
            n = conv * factor
            v = val * factor
            by_case[label] = {
                "elasticity": power,
                "conversions": n,
                "conversion_value": v,
                "cpa": new / n if n else None,
                "roas": v / new if new else None,
                "meets_cpa": bool(n and new <= num(target_cpa) * n)
                if target_cpa is not None
                else None,
                "meets_roas": bool(new and v >= num(target_roas) * new)
                if target_roas is not None
                else None,
            }
        items.append({"name": c["name"], "current": old, "proposed": new, "outcomes": by_case})
    total = sum(x["proposed"] for x in items)
    if fixed_total is not None and total != num(fixed_total):
        raise ValueError("Fixed total exceeded or unallocated")
    if max_loss is not None and increment > num(max_loss):
        raise ValueError("Loss boundary exceeded")
    return {
        "type": "simulation_only",
        "assumption": "outcome ratio = (new/current)^elasticity, 1 means linear. Constant value per event, no cross-channel attribution sum.",
        "currency": channels[0]["currency"],
        "total": total,
        "increment_at_risk": increment,
        "channels": items,
        "authorized": False,
    }


def creative(row, anomalies):
    if not row.get("creative_id") and not row.get("concept"):
        return None
    attrs = {
        k: row.get(k)
        for k in [
            "creative_id",
            "concept",
            "headline",
            "ad_copy",
            "description",
            "cta",
            "creative_format",
            "offer",
            "hook",
            "audience_fit",
            "media_metadata",
            "value_proposition",
            "clarity",
            "funnel_stage",
            "audience",
        ]
    }
    signals = {a["signal"] for a in anomalies["alerts"]}
    return {
        "attributes_as_supplied": attrs,
        "missing_attributes": [k for k, v in attrs.items() if v is None],
        "copy_checks": {
            "headline_words": len(attrs["headline"].split()) if attrs["headline"] else None,
            "offer_and_cta_supplied": bool(attrs["offer"] and attrs["cta"]),
            "audience_context_supplied": bool(attrs["audience"] and attrs["audience_fit"]),
            "semantic_fit": "human review required",
        },
        "experiment_design": {
            "variable": "cta" if attrs["cta"] else "offer",
            "hold_fixed": ["placement", "audience", "budget", "period"],
            "primary_metric": "cpa" if row.get("event_verified") else "ctr",
            "guardrail": "event quality",
            "requires_approval": True,
        },
        "observed": {k: values(row)[k] for k in ["ctr", "cpa", "roas"]},
        "interpretation": "possible fatigue"
        if {"ctr_down", "frequency_up"} <= signals
        else "undetermined",
        "hypothesis": "A more specific call to action may change click quality."
        if attrs["cta"]
        else "Explicit offer wording may change qualified response.",
        "experiment": "Random split, one copy change, same audience and budget. Predefine primary metric, guardrail, sample and end date.",
        "media_inspected": False,
        "causation_established": False,
    }
