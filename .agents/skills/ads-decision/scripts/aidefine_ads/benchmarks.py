"""Match comparable history first. Reference-only data never fills missing facts."""

from datetime import date
from decimal import Decimal as D

from .governance import identity

METRICS = ("ctr", "cpc", "cpm", "cpa", "cpl", "cvr", "roas", "frequency")
CONTEXT = [
    "source_platform",
    "industry",
    "country",
    "objective",
    "funnel_stage",
    "conversion_definition",
    "attribution_model",
    "attribution_window",
    "currency",
    "conversion_origin",
]


def match(row, references, as_of, min_sample=30, max_age=365):
    today = date.fromisoformat(as_of)
    if min_sample < 1 or max_age < 1:
        raise ValueError("Invalid benchmark policy")
    results: list[dict] = []
    history: list[dict] = []
    for item in references:
        if item.get("tenant_id") not in (None, row["tenant_id"]):
            continue
        origin = item.get("kind")
        if origin == "history" and item.get("tenant_id") != identity(row["tenant_id"]):
            continue
        if origin not in ("history", "public_benchmark"):
            continue
        if item.get("source_platform") != row.get("source_platform"):
            continue
        gaps = [k for k in CONTEXT if not item.get(k) or item[k] != row.get(k)]
        try:
            start, end, collection, expiry = [
                date.fromisoformat(item[k])
                for k in ("start", "end", "collected", "valid_until")
            ]
            period = row.get("period") or [row["date"]] * 2
            check = date.fromisoformat(period[0])
            if not (
                start <= end <= collection <= today <= expiry
                and end < check
                and (check - end).days <= max_age
            ):
                gaps.append("period")
        except (KeyError, ValueError, TypeError):
            gaps.append("period")
        if type(item.get("sample_size")) is not int or item["sample_size"] < min_sample:
            gaps.append("sample_size")
        if (
            not item.get("source")
            or not item.get("methodology")
            or item.get("verified") is not True
        ):
            gaps.append("source")
        if origin == "history" and (
            not row.get("account_id") or item.get("account_id") != row["account_id"]
        ):
            gaps.append("account_id")
        if origin == "public_benchmark" and row.get("provenance") not in (
            "observational",
            "anonymized_client",
        ):
            gaps.append("provenance")
        if origin == "history" and item.get("provenance") != row.get("provenance"):
            gaps.append("provenance")
        valid = {}
        for k, v in item.get("values", {}).items():
            if k in METRICS and v is not None:
                d = D(str(v))
                if d.is_finite() and d >= 0:
                    valid[k] = d
        if not valid:
            gaps.append("metrics")
        ref = {
            k: item.get(k)
            for k in (
                "kind",
                "source",
                "collected",
                "start",
                "end",
                "valid_until",
                "sample_size",
                "methodology",
                "limitations",
            )
        }
        ref.update(relevance=max(0, 100 - 8 * len(gaps)), gaps=gaps)
        if not gaps:
            ref.update(values=valid)
        (history if origin == "history" else results).append(ref)
    pool = sorted(history, key=lambda r: str(r.get("end")), reverse=True) + sorted(
        results, key=lambda r: str(r.get("end")), reverse=True
    )
    chosen = next((x for x in pool if not x["gaps"]), None)
    return {
        "status": "matched" if chosen else "insufficient benchmark evidence",
        "reference": chosen,
        "excluded": [x for x in pool if x["gaps"]][:5],
    }
