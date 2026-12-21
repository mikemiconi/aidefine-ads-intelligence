from collections import defaultdict
from datetime import date
from decimal import Decimal

from .governance import now
from .schemas import DIMS, FLAGS, MEASURES, MONEY, SCOPE, field, key, mapping, missing


def normalize(records, ctx, defaults=None, columns=None, locale="auto"):
    """Validate all records before producing a batch. Errors quarantine the batch."""
    if locale not in ("it", "en", "auto"):
        raise ValueError("Invalid locale")
    defaults = defaults or {}
    validated = []
    errors = []
    ignored = set()
    seen: dict = {}
    duplicates = 0
    batch_time = now()
    if not records:
        raise ValueError("No observations")
    if len(records) > 50000:
        raise ValueError("Too many observations")
    default_map, unknown = mapping(defaults.keys())
    if set(default_map.values()).intersection(MEASURES + FLAGS):
        raise ValueError("Observation values and QA flags must come from each record")
    if unknown:
        raise ValueError("Unknown default")
    for idx, raw in enumerate(records, 1):
        try:
            if not isinstance(raw, dict):
                raise ValueError("Expected object")
            m, unused = mapping(raw.keys(), columns)
            ignored.update(unused)
            if not set(m.values()).intersection(MEASURES):
                raise ValueError("No supported measurement columns")
            row = {default_map[h]: v for h, v in defaults.items()}
            row.update({name: raw[h] for h, name in m.items() if not missing(raw[h])})
            if "tenant_id" in row:
                ctx.check(row["tenant_id"])
            row["tenant_id"] = ctx.tenant
            for src, dst in m.items():
                if dst in MONEY:
                    label = key(src).split("_")[-1]
                    marks = {
                        s
                        for s in ("EUR", "USD", "GBP")
                        if s in str(raw[src]).upper() or label == s.lower()
                    }
                    if "€" in str(raw[src]):
                        marks.add("EUR")
                    if "$" in str(raw[src]) and not row.get("currency") and not marks:
                        raise ValueError("Specify currency for dollar symbol")
                    if "£" in str(raw[src]):
                        marks.add("GBP")
                    if len(marks) > 1:
                        raise ValueError("Conflicting currency symbols")
                    if marks:
                        curr = marks.pop()
                        if row.get("currency") and row["currency"].upper() != curr:
                            raise ValueError("Currency conflict")
                        row["currency"] = curr
            clean = {k: field(k, v, locale, row.get("timezone")) for k, v in row.items()}
            clean.setdefault("provenance", "unclassified")
            clean.setdefault("data_source", "manual_export")
            clean.setdefault("collection_timestamp", None)
            if not (clean.get("campaign_id") or clean.get("campaign_name")):
                raise ValueError("Campaign identifier required")
            if not any(clean.get(k) is not None for k in MEASURES):
                raise ValueError("No observed values")
            if clean.get("country") and not clean["country"].isascii():
                raise ValueError("Invalid country")
            grain = tuple(clean.get(f) for f in DIMS + ["event_name"]) + (
                clean.get("campaign_id") or clean.get("campaign_name"),
            )
            if grain in seen:
                if seen[grain] == clean:
                    duplicates += 1
                    continue
                raise ValueError(
                    "Conflicting observations at one grain. Provide identifiers or breakdowns."
                )
            seen[grain] = clean
            validated.append(clean)
        except (ValueError, TypeError, AttributeError, OverflowError) as e:
            errors.append(
                {
                    "record": idx,
                    "issue": str(e)[:160]
                    if isinstance(e, ValueError) and not any(ch in str(e) for ch in ['"', "'"])
                    else "Invalid field, format or identifier",
                }
            )
    warnings = []
    missing_fields = {
        k: sum(r.get(k) is None for r in validated)
        for k in [
            "campaign_id",
            "source_platform",
            "account_id",
            "date",
            "spend",
            "event_verified",
            "conversions",
            "collection_timestamp",
            *SCOPE,
        ]
    }
    for k in SCOPE + ["source_platform", "data_source"]:
        if len({r.get(k) for r in validated}) > 1:
            warnings.append("split:" + k)
    # A verified interval cannot authorize extra spend on the same campaign
    # when another slice has a gap, changed grain, or a different goal.
    tracking = defaultdict(set)
    for r in validated:
        scope = (
            r.get("source_platform"),
            r.get("account_id"),
            r.get("campaign_id") or r.get("campaign_name"),
        )
        breakdown = tuple(
            bool(r.get(k))
            for k in (
                "ad_group_id",
                "ad_id",
                "creative_id",
                "placement",
                "country",
                "device",
                "audience",
            )
        )
        tracking[scope].add(
            (
                r.get("event_verified"),
                r.get("event_name"),
                r.get("reporting_status"),
                r.get("conversions") is None,
                breakdown,
            )
        )
    if any(len(x) > 1 for x in tracking.values()):
        warnings.append("split:campaign_coverage")
    names = defaultdict(set)
    for r in validated:
        names[
            (
                r.get("source_platform"),
                r.get("account_id"),
                r.get("campaign_id") or r.get("campaign_name"),
            )
        ].add(r.get("campaign_name"))
        r["data_quality_status"] = (
            "partial" if any(r.get(k) is None for k in missing_fields) else "checked"
        )
    if any(len(x) > 1 for x in names.values()):
        warnings.append("campaign_name_changed")
    return {
        "tenant_id": ctx.tenant,
        "checked_at": batch_time,
        "received": len(records),
        "accepted": len(validated),
        "duplicate_rows_removed": duplicates,
        "missing_fields": missing_fields,
        "warnings": warnings,
        "ignored_columns": len(ignored),
        "errors": errors,
        "valid": bool(validated) and not errors,
    }, validated


def convert_currency(row, target, verified_rates):
    """Only operator-verified same-day quotations in target units per source unit."""
    target = field("currency", target)
    if row.get("currency") == target:
        return dict(row)
    for rate in verified_rates:
        if (
            rate.get("verified") is True
            and rate.get("date") == row.get("date")
            and row.get("date")
            and row.get("currency")
            and rate.get("from") == row["currency"]
            and rate.get("to") == target
            and str(rate.get("url", "")).startswith("https://")
        ):
            n = Decimal(str(rate["rate"]))
            if not n.is_finite() or n <= 0:
                raise ValueError("Invalid exchange rate")
            return {
                **row,
                **{k: row[k] * n for k in MONEY if row.get(k) is not None},
                "currency": target,
                "x_fx_source": rate["url"],
                "x_fx_rate": str(n),
                "x_fx_original": row["currency"],
            }
    raise ValueError("No verified same-day exchange rate")


def fresh(stamp, as_of, max_days):
    if not stamp:
        return "UNKNOWN"
    age = (date.fromisoformat(as_of) - date.fromisoformat(stamp[:10])).days
    return "FUTURE" if age < 0 else "STALE" if age > max_days else "CURRENT"
