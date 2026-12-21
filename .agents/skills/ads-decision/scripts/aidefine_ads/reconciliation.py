"""Source-level checks for local aggregate observations. No event reconstruction."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PROFILES = ("STRICT", "BALANCED", "PLATFORM_ONLY")
ZONES = (ValueError, TypeError, ZoneInfoNotFoundError, OverflowError)


def instant(value, zone):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is not None:
        return dt.astimezone(UTC)
    choices = {dt.replace(tzinfo=zone, fold=fold).astimezone(UTC) for fold in (0, 1)}
    valid = [v for v in choices if v.astimezone(zone).replace(tzinfo=None) == dt]
    if len(valid) != 1:
        raise ValueError("Ambiguous or nonexistent wall time. Supply a UTC offset.")
    return valid[0]


def interval(row):
    """UTC [start,end). Date-only inputs are inclusive unless explicitly half-open."""
    z = ZoneInfo(row["timezone"])
    if not isinstance(row["period"], (list, tuple)):
        raise ValueError("Invalid reporting period")
    a, b = row["period"]
    daily = len(a) == 10 and len(b) == 10
    kind = row.get("bounds", "inclusive" if daily else "half_open")
    if daily and kind in ("inclusive", "half_open"):
        start = instant(datetime.combine(date.fromisoformat(a), time()).isoformat(), z)
        end = instant(
            datetime.combine(
                date.fromisoformat(b) + timedelta(days=int(kind == "inclusive")), time()
            ).isoformat(),
            z,
        )
    elif kind == "half_open" and len(a) > 10 and len(b) > 10:
        start, end = instant(a, z), instant(b, z)
    else:
        raise ValueError("Use ISO dates or two half-open timestamps")
    if start >= end:
        raise ValueError("Invalid reporting interval")
    return start, end


def reconcile(ads, external, policy, as_of, lang="it"):
    """Only trusted configuration chooses the required sources and blocking checks."""
    profile = policy.get("profile", "STRICT")
    if profile not in PROFILES or lang not in ("it", "en"):
        raise ValueError("Unknown reconciliation profile or language")
    required = set(policy.get("required_sources", []))
    if not required <= {"GA4", "CRM"}:
        raise ValueError("Unknown mandatory source")
    if profile == "STRICT":
        required.update(("GA4", "CRM"))
    active = required if profile == "PLATFORM_ONLY" else {"GA4", "CRM"}
    expected = policy.get("expected_event")
    today = date.fromisoformat(as_of)
    results = []

    def add(check, observed, affected, code, it, en, status="FAIL", block=True):
        if not affected:
            status = "PASS"
        if status == "NOT_APPLICABLE":
            affected = []
        severity = {
            "PASS": "INFO",
            "NOT_APPLICABLE": "INFO",
            "WARNING": "LOW",
            "FAIL": "HIGH",
            "INSUFFICIENT_DATA": "UNKNOWN",
        }[status]
        ok = status == "PASS"
        na = status == "NOT_APPLICABLE"
        explanation = (
            (
                ("Controllo superato" if ok else "Non pertinente")
                if lang == "it"
                else ("Check passed" if ok else "Not applicable")
            )
            if ok or na
            else (it if lang == "it" else en)
        )
        results.append(
            dict(
                check_id=check,
                status=status,
                severity=severity,
                observed_values=observed,
                affected_sources=affected,
                reason_code=status if ok or na else code,
                explanation=explanation,
                recommended_action=None if ok or na else explanation,
                blocking_for_budget=bool(block and status in ("FAIL", "INSUFFICIENT_DATA")),
            )
        )

    absent = sorted(k for k in active if not external.get(k))
    hard = sorted(required.intersection(absent))
    add(
        "MISSING_REQUIRED_SOURCE",
        sorted(required),
        hard or absent or ([] if active else ["-"]),
        "MISSING_REQUIRED_SOURCE" if hard else "MISSING_OPTIONAL_SOURCE",
        "Recupera la fonte mancante",
        "Retrieve the missing source",
        "INSUFFICIENT_DATA" if hard else "WARNING" if active else "NOT_APPLICABLE",
    )
    others = {k: external[k] for k in sorted(active) if external.get(k)}
    rows = {"Ads": ads, **others}

    def observed(field, group=rows):
        return {k: v.get(field) for k, v in group.items()}

    def compare(field, check, code, it, en, group=rows, soft=False):
        vals = observed(field, group)
        diff = [k for k, v in vals.items() if v and vals.get("Ads") and v != vals["Ads"]]
        unknown = [k for k, v in vals.items() if not v]
        status = (
            "NOT_APPLICABLE"
            if len(vals) < 2
            else ("WARNING" if soft else "FAIL")
            if diff
            else "INSUFFICIENT_DATA"
        )
        add(
            check,
            vals,
            ["-"] if len(vals) < 2 else diff or unknown,
            code if diff else "UNKNOWN_" + field.upper(),
            it,
            en,
            status,
            not soft,
        )

    compare(
        "campaign_id",
        "CAMPAIGN_ALIGNMENT",
        "CAMPAIGN_MISMATCH",
        "Verifica la campagna",
        "Check campaign identity",
    )
    intervals = {}
    invalid = []
    missing = []
    for k, row in rows.items():
        if not row.get("timezone") or not row.get("period"):
            missing.append(k)
            continue
        try:
            intervals[k] = [dt.isoformat() for dt in interval(row)]
        except ZONES:
            invalid.append(k)
    nonaligned = [
        k for k in intervals if "Ads" in intervals and intervals[k] != intervals["Ads"]
    ]
    mismatch = invalid or nonaligned or missing
    tz = [k for k in others if rows[k].get("timezone") != ads.get("timezone")]
    dates = [k for k in others if rows[k].get("period") != ads.get("period")]
    for cid, field, delta, reason in (
        ("TIMEZONE_ALIGNMENT", "timezone", tz, "TIMEZONE_MISMATCH"),
        ("DATE_RANGE_ALIGNMENT", "period", dates, "DATE_RANGE_MISMATCH"),
    ):
        affected = invalid or missing or delta
        state = (
            "FAIL"
            if invalid
            else "INSUFFICIENT_DATA"
            if missing
            else "FAIL"
            if nonaligned
            else "PASS"
        )
        if state == "PASS":
            affected = []
        if not others and not affected:
            state, affected = "NOT_APPLICABLE", ["-"]
        add(
            cid,
            observed(field),
            affected,
            "INVALID_INTERVAL" if invalid else "MISSING_INTERVAL" if missing else reason,
            "Controlla i confini UTC prima del confronto"
            if mismatch
            else "Confini UTC equivalenti, conserva i fusi originali",
            "Check UTC boundaries before comparison"
            if mismatch
            else "Same UTC bounds, retain source labels",
            state,
        )
    state = (
        "FAIL"
        if invalid or nonaligned
        else "INSUFFICIENT_DATA"
        if missing
        else "NOT_APPLICABLE"
    )
    add(
        "ABSOLUTE_INTERVAL_ALIGNMENT",
        intervals,
        mismatch or ([] if others else ["-"]),
        "INVALID_INTERVAL"
        if invalid
        else "UNKNOWN_INTERVAL"
        if missing
        else "INTERVAL_MISMATCH",
        "Riesporta lo stesso intervallo. Impatto ignoto",
        "Re-export matching time intervals. Impact unknown",
        state,
    )
    # A CRM tag or session count is not an attributed outcome.
    comparable = {k: v for k, v in rows.items() if k == "Ads" or v.get("attributed") is True}
    compare(
        "attribution_window",
        "ATTRIBUTION_WINDOW_COMPATIBILITY",
        "WINDOW_MISMATCH",
        "Uniforma le finestre di attribuzione",
        "Align attribution windows",
        comparable,
    )
    compare(
        "attribution_model",
        "ATTRIBUTION_MODEL_COMPATIBILITY",
        "MODEL_MISMATCH",
        "Uniforma i modelli di attribuzione",
        "Align attribution models",
        comparable,
    )
    events = {
        k: v
        for k, v in rows.items()
        if k != "GA4" or v.get("attributed") is True or v.get("event_name")
    }
    flags = observed("event_name", events)
    wrong = [k for k, v in flags.items() if v and expected and v != expected]
    add(
        "EVENT_DEFINITION_ALIGNMENT",
        flags,
        wrong or [k for k, v in flags.items() if not v or not expected],
        "EVENT_MISMATCH" if wrong else "MISSING_DEFINITION",
        "Verifica la definizione dell’obiettivo",
        "Check the goal definition",
        "FAIL" if wrong else "INSUFFICIENT_DATA",
    )
    for field, check, desired, reason, it, en in [
        (
            "event_verified",
            "EVENT_VERIFICATION",
            True,
            "UNVERIFIED",
            "Verifica l’evento Ads",
            "Verify the Ads event",
        ),
        (
            "duplicates",
            "DUPLICATE_CONVERSIONS",
            False,
            "DUPLICATE_EVENTS",
            "Controlla gli ID e deduplica",
            "Check IDs and deduplicate",
        ),
        (
            "mature",
            "CONVERSION_LAG",
            True,
            "CONVERSION_LAG",
            "Attendi la maturazione",
            "Wait for mature conversions",
        ),
    ]:
        values = observed(field, comparable)
        failures = [k for k, v in values.items() if type(v) is bool and v is not desired]
        gaps = [k for k, v in values.items() if type(v) is not bool]
        add(
            check,
            values,
            failures or gaps,
            reason if failures else "UNKNOWN_" + field.upper(),
            it,
            en,
            "FAIL" if failures else "INSUFFICIENT_DATA",
        )
    money = {
        k: r
        for k, r in rows.items()
        if k == "Ads" or r.get("currency") or r.get("spend") is not None
    }
    compare(
        "currency",
        "CURRENCY_ALIGNMENT",
        "CURRENCY_MISMATCH",
        "Separa le valute o verifica il cambio",
        "Separate currencies or verify the FX rate",
        money,
    )
    for field, check, reason, it, en in [
        (
            "collection_date",
            "DATA_FRESHNESS",
            "STALE_DATA",
            "Controlla data e aggiornamento",
            "Check collection date and refresh",
        ),
        (
            "complete",
            "REPORTING_COMPLETENESS",
            "INCOMPLETE_REPORT",
            "Attendi un report completo",
            "Wait for a complete report",
        ),
        (
            "provenance",
            "SOURCE_PROVENANCE",
            "UNRELIABLE_SOURCE",
            "Verifica provenienza e costo",
            "Check provenance and cost",
        ),
    ]:
        values = observed(field)
        bad = []
        unknown = [k for k, v in values.items() if v in (None, "")]
        for k, v in values.items():
            if k in unknown:
                continue
            if field == "collection_date":
                try:
                    valid = (
                        0
                        <= (today - date.fromisoformat(v)).days
                        <= policy.get("max_age_days", 30)
                    )
                    if k in intervals:
                        valid = valid and date.fromisoformat(v) >= date.fromisoformat(
                            intervals[k][1][:10]
                        ) - timedelta(days=1)
                except (ValueError, TypeError):
                    valid = False
            elif field == "complete":
                valid = v is True
            else:
                valid = v in ("synthetic", "observational", "anonymized_client")
                if (
                    k == "Ads"
                    and str(ads.get("spend")).strip("0.") == ""
                    and ads.get("conversions")
                ):
                    valid = False
            if not valid:
                bad.append(k)
        add(
            check,
            values,
            bad or unknown,
            reason if bad else "UNKNOWN_" + field.upper(),
            it,
            en,
            "FAIL" if bad else "INSUFFICIENT_DATA",
        )
    tags = {
        k: r
        for k, r in rows.items()
        if k == "Ads" or r.get("tagged") is True or r.get("utm_campaign")
    }
    compare(
        "utm_campaign",
        "UTM_CONSISTENCY",
        "UTM_MISMATCH",
        "Verifica la codifica UTM",
        "Check UTM tags",
        tags,
        soft=profile == "BALANCED",
    )
    crm = others.get("CRM")
    raw = {"Ads": ads.get("conversions"), "CRM": crm.get("registrations") if crm else None}
    comparable_counts = bool(crm and crm.get("same_population") is True)
    gap = comparable_counts and raw["CRM"] != raw["Ads"]
    unavailable = any(x is None for x in raw.values())
    add(
        "CRM_RECONCILIATION",
        raw,
        ["CRM"] if not comparable_counts or gap or unavailable else [],
        "UNKNOWN_COUNTS" if unavailable else "COUNT_MISMATCH",
        "Verifica perimetro e deduplica",
        "Check cohort and deduplication",
        "NOT_APPLICABLE"
        if not comparable_counts
        else "INSUFFICIENT_DATA"
        if unavailable
        else "FAIL",
    )
    statuses = {r["status"] for r in results}
    overall = next(
        (x for x in ("FAIL", "INSUFFICIENT_DATA", "WARNING", "PASS") if x in statuses),
        "NOT_APPLICABLE",
    )
    if not active and overall == "PASS":
        overall = "NOT_APPLICABLE"
    issues = [r for r in results if r["status"] not in ("PASS", "NOT_APPLICABLE")]
    return dict(
        status=overall,
        checks=results,
        reason_codes=list(dict.fromkeys(r["reason_code"] for r in issues)),
        affected_sources=sorted({s for r in issues for s in r["affected_sources"]}),
        impact="UNKNOWN" if issues else "NOT_APPLICABLE",
        requires_reconciliation=any(r["blocking_for_budget"] for r in results),
        external_coverage="SKIPPED"
        if not active
        else "PARTIAL"
        if absent or len(active) < 2
        else "COMPARED",
    )
