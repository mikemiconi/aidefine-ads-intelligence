"""Bridge from validated export groups. Existing business constraints can only tighten v2."""

from .decisions import ACTIONS
from .measurement import assess, money, platform_cpa


def measurement_for(batch, totals, cfg, business, decision, as_of, lang):
    row = dict(totals)
    final = row.get("reporting_status") in ("complete", "final", "finalized")
    dates = [r.get("collection_timestamp") for r in batch]
    row["collection_date"] = min(dates)[:10] if all(dates) else None
    row["complete"] = row["mature"] = final
    dup = row.get("duplicate_conversions")
    row["duplicates"] = (
        bool(dup)
        if dup is not None
        else False
        if all(r.get("dedup_verified") is True for r in batch)
        else None
    )
    expected = business.expected_event or row.get("conversion_definition")
    if not any(
        k in cfg for k in ("measurement_profile", "measurement_sources", "required_sources")
    ):
        return {"platform_cpa": platform_cpa(row, expected)}
    profile = cfg.get("measurement_profile", "STRICT")
    sources = cfg.get("measurement_sources", {}).get(row.get("campaign_id"), {})
    if not isinstance(sources, dict) or not set(sources).issubset({"GA4", "CRM"}):
        raise ValueError("Invalid source bundle")
    for source in sources.values():
        if (
            not isinstance(source, dict)
            or source.get("tenant_id") != cfg["tenant_id"]
            or source.get("account_id") != row.get("account_id")
        ):
            raise ValueError("Source outside tenant or account")
    policy = dict(
        profile=profile,
        required_sources=cfg.get("required_sources", []),
        expected_event=expected,
        target_cpa=business.target_cpa,
        min_conversions=business.min_conversions,
        test_cap=business.test_cap,
        max_loss=business.max_loss,
        review_days=business.review_days,
        max_age_days=cfg.get("max_age_days", 30),
    )
    result = assess(row, sources, policy, as_of, lang)
    gate = result["budget_eligibility"]
    finance = decision["financial_implications"]
    if decision["budget_boundary"] and gate["status"] != "ELIGIBLE_FOR_PROPOSAL":
        name = {"MEASURE FIRST": "FIX_TRACKING", "HOLD": "HOLD"}.get(
            result["decision"], "INVESTIGATE"
        )
        decision.update(
            decision=name,
            recommended_action=ACTIONS[name][lang == "it"],
            budget_boundary=0,
            confidence="limited",
        )
        finance["max_extra_proposed"] = 0
        decision["data_quality"].extend(gate["blocking_reasons"])
    if gate["status"] == "ELIGIBLE_FOR_PROPOSAL" and not decision["budget_boundary"]:
        gate["blocking_reasons"].append("EXPORT_POLICY")
        result["reason"] = "EXPORT_POLICY"
        gate.update(
            status="BLOCKED",
            eligibility_status="BLOCKED",
            policy_gate="FAIL",
            next_action=decision["recommended_action"],
        )
    if decision["budget_boundary"] and decision["budget_boundary"] * 100 != int(
        decision["budget_boundary"] * 100
    ):
        raise ValueError("Budget limit has sub-cent precision")
    gate["proposed_extra_budget"] = money(decision["budget_boundary"])
    result["decision"] = decision["decision"]
    return {"platform_cpa": result["platform_cpa"], "measurement": result}
