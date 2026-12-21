"""Offline educational ChatGPT Ads evaluation with synthetic, normalized fixtures."""
from __future__ import annotations

import argparse
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

BASE = Path(__file__).resolve().parent
SCOPE_FIELDS = ("start", "end", "timezone", "campaign")
GOAL = "registration_confirmed"
LABELS = {
    "measure_first": "MEASURE FIRST",
    "investigate": "INVESTIGATE",
    "hold": "HOLD",
    "bounded_test": "BOUNDED TEST",
}


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("Counts and spend in minor units must be nonnegative integers.")
    return value


def scope_valid(scope):
    if not isinstance(scope, dict) or not all(isinstance(scope.get(k), str) and scope[k].strip() for k in SCOPE_FIELDS):
        raise ValueError("Each source needs start, end, timezone and campaign.")
    if date.fromisoformat(scope["start"]) > date.fromisoformat(scope["end"]):
        raise ValueError("Scope start must not follow end.")
    return tuple(scope[k] for k in SCOPE_FIELDS)


def evaluate(case):
    ads, ga, back = (case[k] for k in ("ads", "ga4", "backend"))
    scopes = [scope_valid(source["scope"]) for source in (ads, ga, back)]
    clicks, sessions, registrations, spend = (count(n) for n in (
        ads["clicks"], ga["sessions"], back["registrations"], ads["spend_minor"]))
    cap, target, min_count = (count(case[k]) for k in (
        "test_cap_minor", "target_cpa_minor", "min_attributed"))
    if not cap or not target or not min_count:
        raise ValueError("Decision-policy thresholds must be strictly positive.")
    currency = case["currency"]
    if not isinstance(currency, str) or len(currency) != 3 or not currency.isascii() or not currency.isupper() or not currency.isalpha():
        raise ValueError("Supply a 3-letter uppercase currency with two decimal places.")
    value = ads["attributed_registrations"]
    if value is not None:
        count(value)

    mismatch = [
        f"{source}.{field}"
        for source, scope in zip(("GA4", "backend"), scopes[1:])
        for field, a, b in zip(SCOPE_FIELDS, scopes[0], scope) if a != b
    ]
    event_aligned = back["event_name"] == GOAL and ads["event_name"] == GOAL
    verified = ads["event_verified"] is True
    attributed = value if not mismatch and event_aligned and verified else None
    cpa = Decimal(spend) / attributed if attributed else None

    if mismatch:
        action = "investigate"
        reason = "Align reporting scopes before comparing outcomes: " + ", ".join(mismatch) + "."
    elif not event_aligned or not verified or value is None:
        action = "measure_first"
        reason = "Validate a confirmed-registration event end to end and retrieve its attributed count. No budget increase."
    elif attributed == 0:
        action = "hold"
        reason = "Verified measurement returned zero attributed registrations. Check the funnel; do not increase budget."
    elif attributed < min_count:
        action = "hold"
        reason = f"Only {attributed} attributed registrations; the demo policy requires at least {min_count}. Do not increase budget."
    elif cpa > target:
        action = "hold"
        reason = "Attributed CPA is above the demo target. Review the budget and conversion funnel."
    else:
        action = "bounded_test"
        reason = "Attributed CPA meets the demo target and volume floor. Consider a human-approved follow-up test, not a rollout."
    return {
        "action": action, "reason": reason, "clicks": clicks, "sessions": sessions,
        "backend_registrations": registrations, "attributed": attributed,
        "cpa_minor": cpa, "currency": currency, "spend_minor": spend,
        "test_cap_minor": cap if action == "bounded_test" else None,
    }


def render(result):
    def money(minor):
        return f'{result["currency"]} {Decimal(minor) / 100:,.2f}'
    attributed = result["attributed"]
    paid_cpa = result["cpa_minor"]
    budget_cap = result["test_cap_minor"]
    return "\n".join([
        f'# Decision: {LABELS[result["action"]]}',
        result["reason"],
        "",
        f'- Ad spend: {money(result["spend_minor"])}',
        f'- Ads Manager clicks: {result["clicks"]}',
        f'- GA4 sessions: {result["sessions"]}',
        f'- Backend campaign-tagged registrations (not ad-attributed): {result["backend_registrations"]}',
        f'- Ads Manager attributed registrations: {attributed if attributed is not None else "not measured or not comparable"}',
        f'- Attributed CPA: {money(paid_cpa) if paid_cpa is not None else "not available"}',
        *([f'- Suggested follow-up test ceiling: {money(budget_cap)} (fictional policy; not applied)'] if budget_cap is not None else []),
        "",
        "Clicks are not sessions. Consent, source filters and reporting timing can differ; this report cannot diagnose the cause.",
        "Platform attribution is not incremental lift. Use a valid control or experiment for a causal claim.",
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, help="Local synthetic case JSON")
    args = parser.parse_args()
    try:
        result = evaluate(json.loads(args.fixture.read_text(encoding="utf-8")))
    except (OSError, KeyError, TypeError, ValueError, ArithmeticError) as exc:
        parser.exit(2, f"Invalid fixture: {exc}\n")
    print(render(result))


if __name__ == "__main__":
    main()
