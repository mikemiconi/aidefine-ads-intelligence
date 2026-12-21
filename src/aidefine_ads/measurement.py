"""Measurement v2. Decisions are proposals only. Threshold tests use unrounded operands."""

import re
from datetime import date, timedelta
from decimal import Decimal as D
from decimal import InvalidOperation

from .reconciliation import ZONES, interval, reconcile

SCOPE = (
    "source_platform",
    "account_id",
    "campaign_id",
    "currency",
    "period",
    "timezone",
    "event_name",
    "attribution_model",
    "attribution_window",
)
SCHEMA_VERSION = "2.0"


def number(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (D, int, str)):
        raise ValueError("Invalid numeric type")
    try:
        v = D(value)
    except InvalidOperation as exc:
        raise ValueError("Invalid number") from exc
    if not v.is_finite() or v < 0 or v > 10**18 or v.as_tuple().exponent not in range(-9, 19):
        raise ValueError("Invalid amount")
    return v


def money(value):
    return None if value is None else format(value, ".2f")


def native_ratio(spend, conversions):
    return spend / conversions if spend is not None and conversions else None


def platform_cpa(row, expected):
    """Use one normalized platform observation. A separate count scope must also match."""
    data = {name: row.get(name) for name in SCOPE}
    val = None
    warnings = []
    status = "AVAILABLE"
    quality = "VERIFIED"
    spend = count = None
    try:
        spend = number(row.get("spend"))
        count = number(row.get("conversions"))
        if not isinstance(data["currency"], str) or not re.fullmatch(
            r"[A-Z]{3}", data["currency"]
        ):
            raise ValueError("Invalid currency")
        if count is None:
            status = "MISSING_CONVERSIONS"
        elif spend is None:
            status = "MISSING_SPEND"
        elif (
            not all(data.values())
            or not expected
            or data["event_name"] != expected
            or row.get("conversion_origin") != "platform"
            or row.get("conversion_definition", expected) != expected
            or (row.get("conversion_scope") is not None and row["conversion_scope"] != data)
        ):
            status = "INCOMPATIBLE_SCOPE"
        else:
            interval(row)
            if count == 0:
                status = "ZERO_CONVERSIONS"
            else:
                val = native_ratio(spend, count)
    except ZONES:
        status = "INVALID_INPUT"
    if status == "INVALID_INPUT":
        val = None
    if row.get("event_verified") is not True:
        warnings.append("UNVERIFIED")
    if row.get("event_name") != expected:
        warnings.append("WRONG_EVENT")
    if row.get("duplicates") is True:
        warnings.append("DUPLICATE_EVENTS")
    if spend == 0 and count:
        warnings.append("ZERO_SPEND")
    if warnings:
        quality = "UNRELIABLE"
    elif status not in ("AVAILABLE", "ZERO_CONVERSIONS"):
        quality = "UNKNOWN"
    elif row.get("mature") is False or row.get("complete") is False:
        quality = "PROVISIONAL"
        warnings.append("PROVISIONAL")
    elif (
        row.get("duplicates") is None
        or row.get("mature") is None
        or row.get("complete") is None
    ):
        quality = "UNKNOWN"
        warnings.append("UNCONFIRMED_QUALITY")
    return {
        **data,
        "value": money(val),
        "status": status,
        "source": "ads",
        "metric_name": "platform_cpa",
        "spend": money(spend),
        "attributed_conversions": int(count)
        if count is not None and count == int(count)
        else count,
        "event_verified": row.get("event_verified") is True,
        "expected_event": expected,
        "measurement_quality": quality,
        "reporting_period": data["period"],
        "warnings": warnings,
    }


def cap_for(test_cap, max_loss, remaining=None):
    if not test_cap:
        return D(0)
    return min(x for x in (test_cap, max_loss, remaining) if x is not None)


def performance(spend, count, minimum, target):
    if count == 0:
        return "FAIL"
    if None in (spend, count, minimum, target):
        return "INSUFFICIENT_DATA"
    if count < minimum or spend > target * count:
        return "FAIL"
    return "PASS"


def assess(row, sources, policy, as_of, lang="it"):
    """No policy fields are ever read from the observation or its sources."""
    target, minimum, cap, loss = [
        number(policy.get(k)) for k in ("target_cpa", "min_conversions", "test_cap", "max_loss")
    ]
    for amount in (cap, loss):
        if amount is not None and amount != amount.quantize(D("0.01")):
            raise ValueError("Specify budget limits in whole minor units")
    if 0 in (target, minimum) or minimum is not None and not minimum == int(minimum):
        raise ValueError("Invalid sample or target")
    p = platform_cpa(row, policy.get("expected_event"))
    x = reconcile(row, sources, policy, as_of, lang)
    reasons = [r["reason_code"] for r in x["checks"] if r["blocking_for_budget"]]
    issues = [r["reason_code"] for r in x["checks"] if r["status"] == "WARNING"]
    n = p["attributed_conversions"]
    cost = (
        number(row.get("spend"))
        if p["status"] not in ("INVALID_INPUT", "INCOMPATIBLE_SCOPE")
        else None
    )
    perf = performance(cost, n, minimum, target)
    measure = "PASS" if p["measurement_quality"] == "VERIFIED" else "FAIL"
    cross = "FAIL" if reasons else "WARNING" if issues else "PASS"
    cfg = (
        "PASS"
        if target
        and minimum
        and cap is not None
        and (not policy.get("require_max_loss") or loss is not None)
        else "INSUFFICIENT_DATA"
    )
    status = "BLOCKED"
    decision = "INVESTIGATE"
    reason = "SCOPE"
    if measure == "FAIL" and (
        not row.get("event_verified")
        or "WRONG_EVENT" in p["warnings"]
        or p["status"] == "MISSING_CONVERSIONS"
    ):
        decision, reason = "MEASURE FIRST", "EVENT"
    elif p["status"] in ("INVALID_INPUT", "INCOMPATIBLE_SCOPE", "MISSING_SPEND"):
        reason = p["status"]
        if reason == "MISSING_SPEND":
            status = "INSUFFICIENT_DATA"
    elif "DUPLICATE_EVENTS" in p["warnings"]:
        decision, reason = "MEASURE FIRST", "DUPLICATE"
    elif "ZERO_SPEND" in p["warnings"]:
        reason = "COST"
    elif p["measurement_quality"] == "PROVISIONAL":
        decision, reason = "HOLD", "LAG"
    elif reasons or measure == "FAIL":
        reason = next(
            (
                k
                for k in (
                    "MISSING_REQUIRED_SOURCE",
                    "WINDOW_MISMATCH",
                    "MODEL_MISMATCH",
                    "CURRENCY_MISMATCH",
                    "TIMEZONE_MISMATCH",
                    "INTERVAL_MISMATCH",
                    "COUNT_MISMATCH",
                )
                if k in reasons
            ),
            "SCOPE",
        )
        if x["status"] == "INSUFFICIENT_DATA":
            status = "INSUFFICIENT_DATA"
    elif n == 0:
        decision, reason = "HOLD", "ZERO"
    elif cfg != "PASS":
        decision, reason, status = "HOLD", "POLICY", "INSUFFICIENT_DATA"
    elif perf != "PASS":
        decision, reason = "HOLD", "SAMPLE" if n < minimum else "COST_HIGH"
    elif any(r in issues for r in ("MISSING_OPTIONAL_SOURCE", "UTM_MISMATCH")):
        status, reason = "REVIEW_REQUIRED", "REVIEW"
    elif not cap_for(cap, loss):
        decision, reason = "HOLD", "CAP"
    else:
        status, decision, reason = "ELIGIBLE_FOR_PROPOSAL", "BOUNDED TEST", "WITHIN_LIMITS"
    proposed = cap_for(cap, loss) if status == "ELIGIBLE_FOR_PROPOSAL" else D(0)
    if not proposed:
        reasons = list(dict.fromkeys([*reasons, reason]))
    action = NEXT.get(reason, NEXT["SCOPE"])[lang == "en"]
    b = dict(
        status=status,
        eligibility_status=status,
        performance_gate=perf,
        measurement_gate=measure,
        reconciliation_gate=cross,
        policy_gate=cfg,
        approval_required=True,
        blocking_reasons=reasons,
        non_blocking_warnings=issues,
        proposed_extra_budget=money(proposed),
        authorized_extra_budget="0.00",
        budget_cap=money(cap),
        max_loss=money(loss),
        stop_conditions=["cap_reached", "tracking_failure", "scope_changed"],
        review_date=(
            date.fromisoformat(as_of) + timedelta(days=policy.get("review_days", 7))
        ).isoformat(),
        next_action=action,
        responsible_role="human_budget_owner",
    )
    return dict(
        schema_version=SCHEMA_VERSION,
        profile=policy.get("profile", "STRICT"),
        as_of=as_of,
        platform_cpa=p,
        cross_source_validation=x,
        budget_eligibility=b,
        decision=decision,
        reason=reason,
    )


NEXT = {
    "EVENT": (
        "Verifica una conferma e recupera le iscrizioni attribuite",
        "Verify one confirmation and retrieve attributed registrations",
    ),
    "ZERO": (
        "Verifica il percorso dal clic alla conferma e la finestra di attribuzione",
        "Check the funnel and attribution window",
    ),
    "TIMEZONE_MISMATCH": (
        "Uniforma intervalli e fusi, poi ripeti il confronto",
        "Align date ranges and time zones and compare again",
    ),
    "WINDOW_MISMATCH": (
        "Riesporta con la stessa finestra di attribuzione",
        "Export with a common attribution window",
    ),
    "MODEL_MISMATCH": (
        "Confronta lo stesso modello di attribuzione",
        "Match attribution models",
    ),
    "LAG": (
        "Attendi la maturazione e riesporta i dati",
        "Wait for mature conversions and export again",
    ),
    "DUPLICATE": (
        "Deduplica gli eventi e ripeti il conteggio",
        "Deduplicate events and count again",
    ),
    "COST_HIGH": (
        "Verifica il costo rispetto al target e analizza il funnel",
        "Review cost against target and inspect the funnel",
    ),
    "SAMPLE": (
        "Attendi il volume minimo di conversioni",
        "Wait for the minimum conversion count",
    ),
    "CURRENCY_MISMATCH": (
        "Separa le valute o verifica il cambio prima di aggregare",
        "Separate currencies or verify FX before pooling",
    ),
    "MISSING_REQUIRED_SOURCE": (
        "Richiedi l’estrazione della fonte obbligatoria",
        "Obtain the required source export",
    ),
    "WITHIN_LIMITS": (
        "Chiedi approvazione e monitora CPA e misurazione",
        "Request approval and monitor CPA and tracking",
    ),
    "COST": (
        "Verifica la provenienza del costo e l’intervallo di fatturazione",
        "Verify cost provenance and billing period",
    ),
    "POLICY": ("Richiedi i limiti mancanti al responsabile", "Request missing policy limits"),
    "CAP": (
        "Controlla i limiti prima di proporre altro budget",
        "Check spending limits before proposing extra spend",
    ),
    "SCOPE": (
        "Verifica perimetro e completezza dei report",
        "Verify scope and reporting completeness",
    ),
    "REVIEW": ("Richiedi una revisione delle fonti facoltative", "Review optional sources"),
}
