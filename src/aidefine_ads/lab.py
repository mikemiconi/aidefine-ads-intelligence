"""Verified synthetic data and adapters for the three local entry points."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).with_name("cases")
IDS = tuple(f"{n:02}" for n in range(1, 17))


def read_case(cid):
    if cid not in IDS:
        raise ValueError("Unknown synthetic ID")
    data = (ROOT / (cid + ".json")).read_bytes()
    checks = json.loads((ROOT / "integrity.json").read_bytes())
    if hashlib.sha256(data).hexdigest() != checks[cid]:
        raise ValueError("Damaged case. Reinstall the reviewed archive.")
    doc = json.loads(data)
    if doc["id"] != cid:
        raise ValueError("Case identity mismatch")
    return doc


def analyze_case(cid, lang="it", profile=None):
    from .measurement import assess

    doc = read_case(cid)
    policy = doc["policy"]
    if profile is not None:
        policy["profile"] = profile
    return {"case_id": cid, **assess(doc["ads"], doc["sources"], policy, doc["as_of"], lang)}


def legacy(case):
    """The original four teaching fixtures share explicit classroom-only conventions."""
    from datetime import date, timedelta
    from decimal import Decimal

    from .measurement import assess

    ads = case["ads"]
    last = date.fromisoformat(ads["scope"]["end"])
    as_of = (last + timedelta(days=7)).isoformat()

    def raw(k):
        scope = case[k]["scope"]
        return dict(
            campaign_id=scope["campaign"],
            period=[scope["start"], scope["end"]],
            timezone=scope["timezone"],
            complete=True,
            provenance="synthetic",
            collection_date=as_of,
            utm_campaign=scope["campaign"],
        )

    r = dict(
        **raw("ads"),
        source_platform="chatgpt",
        account_id="lab",
        conversion_origin="platform",
        attribution_model="last_click",
        attribution_window="7d_click",
        mature=True,
        duplicates=False,
        spend=Decimal(ads["spend_minor"]) / 100,
        currency=case["currency"],
        event_name=ads["event_name"],
        event_verified=ads["event_verified"],
        conversions=ads["attributed_registrations"],
    )
    external = {
        "GA4": raw("ga4"),
        "CRM": dict(
            **raw("backend"),
            tagged=True,
            event_name=case["backend"]["event_name"],
            registrations=case["backend"]["registrations"],
        ),
    }
    policy = dict(
        profile="STRICT",
        expected_event="registration_confirmed",
        min_conversions=case["min_attributed"],
        target_cpa=Decimal(case["target_cpa_minor"]) / 100,
        test_cap=Decimal(case["test_cap_minor"]) / 100,
    )
    return assess(r, external, policy, as_of, "en")


def diagnostics():
    from .measurement import assess
    from .reconciliation import ZONES, interval

    checks = dict(
        platform_cpa=False,
        cross_source=False,
        budget_eligibility=False,
        dst=False,
        fixture_integrity=False,
        grading=False,
        zero_authorization=False,
    )
    count = 0
    try:
        for cid in IDS:
            read_case(cid)
            count += 1
        checks["fixture_integrity"] = count == 16
        start, end = interval({"timezone": "Europe/Rome", "period": ["2026-03-29"] * 2})
        checks["dst"] = (end - start).total_seconds() == 23 * 3600
        # Probe isolated observations rather than evaluating any of the exercises.
        row = dict(
            source_platform="offline",
            account_id="probe",
            campaign_id="probe",
            period=["2026-01-02"] * 2,
            timezone="UTC",
            currency="EUR",
            event_name="goal",
            event_verified=True,
            attribution_window="1d",
            attribution_model="click",
            conversion_origin="platform",
            conversions=2,
            spend=12,
            complete=True,
            duplicates=False,
            mature=True,
            collection_date="2026-01-03",
            provenance="synthetic",
        )
        p = dict(
            profile="STRICT",
            expected_event="goal",
            min_conversions=1,
            target_cpa=10,
            test_cap=9,
            max_loss=4,
        )
        one = assess(row, {}, p, "2026-01-03")
        two = assess(row, {}, dict(p, profile="PLATFORM_ONLY"), "2026-01-03")
        checks["platform_cpa"] = one["platform_cpa"]["value"] == "6.00"
        checks["cross_source"] = one["cross_source_validation"]["status"] == "INSUFFICIENT_DATA"
        checks["budget_eligibility"] = (
            two["budget_eligibility"]["proposed_extra_budget"] == "4.00"
            and one["budget_eligibility"]["proposed_extra_budget"] == "0.00"
        )
        checks["zero_authorization"] = all(
            x["budget_eligibility"]["authorized_extra_budget"] == "0.00" for x in (one, two)
        )
        from .rubric import WEIGHTS, score

        checks["grading"] = all(
            score(["same"] * len(w), ["same"] * len(w), w)[0] == 100 and len(w) == n
            for n, w in zip((5, 7), WEIGHTS.values(), strict=True)
        )
    except (*ZONES, KeyError, OSError, ImportError):
        pass
    return checks, count
