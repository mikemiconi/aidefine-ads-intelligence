from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal as D

from .measurement import native_ratio
from .schemas import DIMS, MEASURES, MONEY, SCOPE

# A ratio is rebuilt from sufficient statistics, never from row-level percentages.
RATIOS = {
    "cpm": ("spend", "impressions", 1000, "money"),
    "cpc": ("spend", "clicks", 1, "money"),
    "ctr": ("clicks", "impressions", 100, "%"),
    "link_ctr": ("link_clicks", "impressions", 100, "%"),
    "cpa": ("spend", "conversions", 1, "money"),
    "cpl": ("spend", "leads", 1, "money"),
    "cost_qualified_lead": ("spend", "qualified_leads", 1, "money"),
    "cost_registration": ("spend", "registrations", 1, "money"),
    "cvr": ("conversions", "clicks", 100, "%"),
    "roas": ("conversion_value", "spend", 1, "x"),
    "mer": ("revenue", "marketing_spend", 1, "x"),
    "cac": ("acquisition_spend", "new_customers", 1, "money"),
    "ltv_cac": ("lifetime_value_total", "acquisition_spend", 1, "x"),
    "frequency": ("impressions", "reach", 1, "x"),
    "cost_lpv": ("spend", "landing_page_views", 1, "money"),
    "cost_engaged_session": ("spend", "engaged_sessions", 1, "money"),
    "video_completion_rate": ("video_completions", "video_starts", 100, "%"),
    "click_to_view": ("landing_page_views", "link_clicks", 100, "%"),
    "lead_to_qualified": ("qualified_leads", "leads", 100, "%"),
    "session_to_lead": ("leads", "sessions", 100, "%"),
    "session_to_purchase": ("purchases", "sessions", 100, "%"),
    "budget_utilization": ("spend", "budget", 100, "%"),
    "budget_pacing": ("spend", "expected_spend", 100, "%"),
    "contribution_margin": ("pre_ad_margin", "revenue", 100, "%"),
    "break_even_roas": ("revenue", "pre_ad_margin", 1, "x"),
    "break_even_cpa": ("pre_ad_margin", "purchases", 1, "money"),
    "revenue_per_click": ("revenue", "clicks", 1, "money"),
}
NONADDITIVE = {
    "reach",
    "frequency",
    "video_completion_rate",
    "budget",
    "elapsed_fraction",
    "ltv",
}


def totals(rows):
    if not rows:
        raise ValueError("Empty group")
    if len(groups(rows, combine=True)) != 1:
        raise ValueError("Incompatible or underspecified scope")
    r = dict(rows[0])
    for k in set(
        DIMS
        + [
            "tenant_id",
            "campaign_name",
            "event_verified",
            "event_name",
            "reporting_status",
            "concept",
            "ad_copy",
            "headline",
            "hook",
            "offer",
            "audience_fit",
            "value_proposition",
            "description",
            "clarity",
            "creative_format",
            "media_metadata",
            "cta",
            "budget",
            "ltv",
            "elapsed_fraction",
        ]
    ):
        if any(x.get(k) != r.get(k) for x in rows):
            r[k] = None
    for k in MEASURES:
        vals = [x.get(k) for x in rows]
        if k in NONADDITIVE:
            if len(rows) > 1 and k not in ("ltv", "budget", "elapsed_fraction"):
                r[k] = None
        else:
            r[k] = sum(vals, D(0)) if None not in vals else None
    if len(rows) > 1:
        if len({x.get("campaign_id") for x in rows}) > 1 or not r.get("campaign_id"):
            r["budget"] = None
    r["n_rows"] = len(rows)
    ds = sorted({x["date"] for x in rows if x.get("date")})
    r["period"] = [ds[0], ds[-1]] if len(ds) > 0 else [None, None]
    r["observed_days"] = len(ds)
    return r


def groups(rows, by=(), combine=False):
    if not set(by).issubset(DIMS + ["campaign_name", "concept"]):
        raise ValueError("Invalid group dimension")
    keys = [
        "tenant_id",
        "source_platform",
        "account_id",
        "data_source",
        "event_name",
        "event_verified",
        "objective",
        "reporting_status",
        *SCOPE,
    ]
    if not combine:
        keys += [
            "campaign_id",
            "ad_group_id",
            "ad_id",
            "creative_id",
            "country",
            "industry",
            "placement",
            "device",
            "audience",
            "concept",
            "funnel_stage",
        ]
    keys = list(dict.fromkeys(keys + list(by)))
    result = defaultdict(list)
    for j, r in enumerate(rows):
        k = tuple(r.get(d) for d in keys) + (
            r.get("campaign_id") is None and r.get("campaign_name"),
        )
        grain = tuple(
            bool(r.get(d))
            for d in (
                "ad_group_id",
                "ad_id",
                "creative_id",
                "device",
                "placement",
                "country",
                "audience",
            )
        )
        # Partial context can be useful for inspection but cannot support pooled observations.
        isolated = any(
            not r.get(d)
            for d in ["source_platform", "date", "timezone", "account_id", "currency"]
        )
        if r.get("conversions") is not None and any(not r.get(d) for d in SCOPE):
            isolated = True
        result[k + grain + (j if isolated else None,)].append(r)
    return list(result.values())


def kpis(r):
    t = dict(r)

    def pair(a, b, f):
        return f(t[a], t[b]) if t.get(a) is not None and t.get(b) is not None else None

    t["expected_spend"] = pair("budget", "elapsed_fraction", lambda a, b: a * b)
    t["pre_ad_margin"] = pair("revenue", "variable_costs", lambda a, b: a - b)
    t["lifetime_value_total"] = pair("ltv", "new_customers", lambda a, b: a * b)
    out = {}
    for name, (a, b, m, u) in RATIOS.items():
        n, d = t.get(a), t.get(b)
        why = None
        monetary = any(
            k in MONEY + ["pre_ad_margin", "expected_spend", "lifetime_value_total"]
            for k in (a, b)
        )
        if n is None or d is None:
            why = "missing " + ", ".join(k for k in [a, b] if t.get(k) is None)
        elif d <= 0:
            why = "nonpositive denominator"
        elif monetary and not r.get("currency"):
            why = "missing currency"
        elif name in ("cpa", "roas", "cvr") and (
            t.get("event_verified") is not True
            or not t.get("event_name")
            or t.get("event_name") != t.get("conversion_definition")
            or not t.get("conversion_origin")
        ):
            why = "unverified or different event"
        elif name == "ltv_cac" and t.get("new_customers") == 0:
            why = "no new customers"
        elif name.startswith("break_even") and t["pre_ad_margin"] <= 0:
            why = "no positive pre-ad margin"
        value = (
            (native_ratio(n, d) if name == "cpa" else n * m / d)
            if why is None and n is not None and d is not None
            else None
        )
        formula = f"{a} * {m} / {b}"
        if (
            name in ("frequency", "video_completion_rate")
            and value is None
            and t.get(name) is not None
            and (d is None or n is None)
        ):
            n = t[name]
            d = D(1)
            value = n * m
            formula = "reported " + name
            why = None
        out[name] = {
            "value": value,
            "numerator": n,
            "denominator": d,
            "definition": name.replace("_", " ") + " (" + formula + ")",
            "factor": m,
            "formula": formula,
            "unit": t.get("currency") if u == "money" else u,
            "source": t.get("data_source"),
            "confidence": "unavailable"
            if why
            else "observed"
            if t.get("event_verified") is True
            else "descriptive",
            "reason": why,
        }
    return out


def values(r):
    return {k: m["value"] for k, m in kpis(r).items()}


def compare(a, b):
    if a.get("tenant_id") != b.get("tenant_id"):
        raise PermissionError("Tenant mismatch")
    incompatible = [
        k for k in [*SCOPE, "objective", "event_name"] if not a.get(k) or a.get(k) != b.get(k)
    ]
    if a.get("event_verified") is not True or b.get("event_verified") is not True:
        incompatible.append("event_verification")
    if a.get("observed_days") != b.get("observed_days"):
        incompatible.append("coverage")
    if incompatible:
        return {"comparable": False, "mismatches": incompatible}
    av, bv = values(a), values(b)
    delta = {
        k: bv[k] - v if v is not None and bv[k] is not None else None for k, v in av.items()
    }
    out: dict = {
        "comparable": True,
        "delta": delta,
        "marginal_cpa": None,
        "marginal_roas": None,
        "basis": "descriptive difference, no causal estimate",
    }
    if (
        a.get("campaign_id")
        and all(
            a.get(k) == b.get(k)
            for k in (
                "campaign_id",
                "account_id",
                "source_platform",
                "data_source",
                "observed_days",
            )
        )
        and a.get("observed_days")
        and a.get("period", [None, None])[1]
        and b.get("period", [None, None])[0]
        and a["period"][1] < b["period"][0]
        and all(
            a.get(k) == b.get(k)
            for k in (
                "ad_id",
                "creative_id",
                "placement",
                "device",
                "audience",
                "country",
            )
        )
        and a.get("spend") is not None
        and b.get("spend") is not None
        and b["spend"] > a["spend"]
        and all(r.get("event_verified") is True for r in (a, b))
    ):
        ds = b["spend"] - a["spend"]
        for k in ("conversions", "conversion_value"):
            if a.get(k) is not None and b.get(k) is not None:
                diff = b[k] - a[k]
                if k == "conversion_value":
                    out["marginal_roas"] = diff / ds
                elif diff > 0:
                    out["marginal_cpa"] = ds / diff
    return out


def period_pair(rows, end, kind, custom=None):
    e = date.fromisoformat(end)
    if kind == "custom":
        if not custom or len(custom) != 4:
            raise ValueError("Four ISO dates required")
        start0, end0, start1, end1 = map(date.fromisoformat, custom)
    elif kind in ("day", "week"):
        length = timedelta(days=7 if kind == "week" else 1)
        end1 = e
        start1 = e - length + timedelta(days=1)
        end0 = e - length
        start0 = start1 - length
    elif kind in ("month", "year"):
        start1 = e.replace(day=1) if kind == "month" else e.replace(month=1, day=1)
        end1 = e
        prev = start1 - timedelta(days=1)
        start0 = prev.replace(day=1) if kind == "month" else prev.replace(month=1, day=1)
        end0 = prev.replace(
            month=prev.month if kind == "month" else e.month,
            day=min(
                e.day,
                monthrange(prev.year, prev.month if kind == "month" else e.month)[1],
            ),
        )
    else:
        raise ValueError("Invalid period")
    if not start0 <= end0 < start1 <= end1:
        raise ValueError("Intervals overlap or reversed")
    slices = [
        [r for r in rows if r.get("date") and a.isoformat() <= r["date"] <= b.isoformat()]
        for a, b in [(start0, end0), (start1, end1)]
    ]
    if any(len(groups(g)) != 1 for g in slices):
        return {"comparable": False, "mismatches": ["missing or mixed groups"]}
    totals2 = [totals(g) for g in slices]
    if any(
        t["observed_days"] != (b - a).days + 1
        for t, (a, b) in zip(totals2, [(start0, end0), (start1, end1)], strict=True)
    ):
        return {"comparable": False, "mismatches": ["incomplete coverage"]}
    return {**compare(*totals2), "periods": [x["period"] for x in totals2]}
