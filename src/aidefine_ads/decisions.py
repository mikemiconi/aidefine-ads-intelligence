from dataclasses import dataclass, fields
from datetime import date, timedelta
from decimal import Decimal as D

from .analytics import values
from .measurement import cap_for, performance


@dataclass(frozen=True)
class Policy:
    target_cpa: D | None = None
    target_roas: D | None = None
    min_conversions: D | None = None
    test_cap: D | None = None
    max_loss: D | None = None
    action: str = "bounded"
    review_days: int = 7
    expected_event: str | None = None

    def __post_init__(self):
        if self.action not in (
            "bounded",
            "gradual",
            "reduce",
            "pause",
            "creative",
            "audience",
            "reallocate",
        ):
            raise ValueError("Invalid policy action")
        if type(self.review_days) is not int or not 1 <= self.review_days <= 365:
            raise ValueError("Invalid review delay")
        for f in fields(self):
            if f.name in ("review_days", "action", "expected_event"):
                continue
            val = getattr(self, f.name)
            if val is not None:
                if isinstance(val, bool):
                    raise ValueError("Invalid policy")
                try:
                    val = D(str(val))
                except Exception:
                    raise ValueError("Invalid threshold") from None
                if not val.is_finite() or val <= 0:
                    raise ValueError("Thresholds must be positive")
                object.__setattr__(self, f.name, val)


def audit(rows, total, validation):
    findings = []

    def alert(severity, code, evidence, possible, check, action):
        findings.append(
            dict(
                severity=severity,
                code=code,
                evidence=evidence,
                possible=possible,
                verify=check,
                action=action,
            )
        )

    for k in validation.get("warnings", []):
        alert(
            "HIGH" if k.startswith("split:") else "LOW",
            k,
            "multiple values",
            "scope difference",
            "export filters and dates",
            "separate groups or realign reports",
        )
    if validation.get("duplicate_rows_removed"):
        alert(
            "MEDIUM",
            "DUPLICATE_ROWS",
            validation["duplicate_rows_removed"],
            "repeat import",
            "compare source grain and IDs",
            "count each row once",
        )
    if (
        total.get("spend") is None
        and not total.get("event_name")
        and not total.get("objective")
    ):
        alert(
            "INFORMATIONAL",
            "NON_CAMPAIGN_SAMPLE",
            "no spend, objective or event",
            "observational summary",
            "confirm data type",
            "request a campaign export",
        )
        return findings
    if (
        total.get("event_verified") is not True
        or total.get("conversions") is None
        or not total.get("event_name")
        or total.get("event_name") != total.get("conversion_definition")
    ):
        alert(
            "HIGH",
            "TRACKING_GAP",
            {
                k: total.get(k)
                for k in (
                    "event_verified",
                    "event_name",
                    "conversion_definition",
                    "conversions",
                    "spend",
                )
            },
            "missing extract or event",
            "send one confirmed test event, check receipt once",
            "retrieve attributed count before spending",
        )
    if total.get("reporting_status") not in ("final", "complete", "finalized"):
        alert(
            "HIGH",
            "REPORTING_DELAY",
            total.get("reporting_status"),
            "late conversions",
            "check maturity window",
            "wait for finalized export",
        )
    for k in (
        "pixel_verified",
        "server_verified",
        "dedup_verified",
        "ga4_event_verified",
        "consent_gap",
    ):
        bad = next((x for x in rows if x.get(k) is (k == "consent_gap")), None)
        if bad:
            alert(
                "HIGH",
                k.upper(),
                {k: bad[k], "date": bad.get("date")},
                "declared failure",
                "confirm supplied QA evidence and deduplication",
                "request tracking audit before optimization",
            )
    if total.get("duplicate_conversions"):
        alert(
            "HIGH",
            "DUPLICATE_CONVERSIONS",
            total["duplicate_conversions"],
            "duplicate events reported by source",
            "check deduplication keys in approved QA system",
            "reconcile counts before optimizing",
        )
    for a, b, tag in [
        ("clicks", "sessions", "CLICK_SESSION_GAP"),
        ("crm_conversions", "conversions", "CRM_GAP"),
    ]:
        if all(total.get(k) is not None for k in (a, b)) and total[a] != total[b]:
            alert(
                "INFORMATIONAL",
                tag,
                {a: total[a], b: total[b]},
                "different populations, consent or latency",
                "reconcile attribution scope",
                "retain separate totals",
            )
    if any(not x.get("utm_campaign") or not x.get("utm_source") for x in rows):
        alert(
            "LOW",
            "UTM_NOT_IN_EXPORT",
            "utm_source or utm_campaign absent",
            "export omits tags",
            "inspect final URL if authorized",
            "request tagging fields",
        )
    for a, b in [
        ("link_clicks", "clicks"),
        ("video_completions", "video_starts"),
        ("conversions", "clicks"),
        ("qualified_leads", "leads"),
    ]:
        if all(total.get(k) is not None for k in (a, b)) and total[a] > total[b]:
            alert(
                "MEDIUM",
                "CHECK_RATIO",
                {a: total[a], b: total[b]},
                "multiple outcomes, view-through, or duplication",
                "check counting definition and event IDs",
                "verify before increasing",
            )
    if (
        total.get("budget") is not None
        and total.get("spend") is not None
        and total["spend"] > total["budget"]
    ):
        alert(
            "CRITICAL",
            "OVER_BUDGET",
            {"spend": total["spend"], "budget": total["budget"]},
            "scope or actual overrun",
            "verify committed spend",
            "request human review",
        )
    return findings


ACTIONS = {
    "FIX_TRACKING": (
        "Verify the event and recover its attributed count.",
        "Verifica l’evento e recupera il conteggio attribuito.",
    ),
    "INVESTIGATE": (
        "Reconcile scope, measurement and spend.",
        "Riconcilia perimetro, misurazione e spesa.",
    ),
    "HOLD": (
        "Hold the increase and inspect the conversion path.",
        "Rinvia l’aumento e verifica il percorso di conversione.",
    ),
    "MONITOR": (
        "Wait for a complete reporting window.",
        "Attendi un periodo di misurazione completo.",
    ),
    "INSUFFICIENT_DATA": (
        "Request missing inputs and client thresholds.",
        "Richiedi i dati mancanti e le soglie del cliente.",
    ),
    "BOUNDED_TEST": (
        "Propose a capped test for approval.",
        "Proponi un test con tetto di spesa da approvare.",
    ),
    "SCALE_GRADUALLY": (
        "Propose one capped increment then review.",
        "Proponi un solo incremento limitato e rivaluta.",
    ),
    "REDUCE_BUDGET": (
        "Review a reduction with the budget owner.",
        "Valuta una riduzione con il responsabile del budget.",
    ),
    "PAUSE_RECOMMENDED": (
        "Ask the owner to consider pausing.",
        "Chiedi al responsabile di valutare una pausa.",
    ),
    "TEST_CREATIVE": (
        "Test one creative change at constant spend.",
        "Prova una sola modifica creativa a spesa invariata.",
    ),
    "TEST_AUDIENCE": (
        "Plan a controlled audience experiment.",
        "Prepara un test controllato sul pubblico.",
    ),
    "REALLOCATE_BUDGET": (
        "Review a fixed-budget redistribution.",
        "Valuta una redistribuzione a budget invariato.",
    ),
}


def decide(row, findings, policy, as_of, lang="it"):
    p = policy
    v = values(row)
    cost = row.get("spend")
    n = row.get("conversions")
    required = [
        "source_platform",
        "account_id",
        "campaign_id",
        "date",
        "timezone",
        "currency",
        "objective",
        "event_name",
        "event_verified",
        "attribution_window",
        "attribution_model",
        "conversion_origin",
        "conversion_definition",
        "conversions",
        "spend",
    ]
    missing = [
        k
        for k in required
        if row.get(k) is None and not (k == "date" and row.get("observed_days"))
    ]
    if not p.min_conversions:
        missing.append("min_conversions")
    if not (p.target_cpa or p.target_roas):
        missing.append("target_cpa_or_roas")
    if p.target_roas and v["roas"] is None:
        missing.append("roas")
    if p.action in ("bounded", "gradual") and not p.test_cap:
        missing.append("test_cap")
    risks = {x["code"] for x in findings if x["severity"] in ("HIGH", "CRITICAL")}
    if row.get("reporting_status") not in ("final", "complete", "finalized"):
        missing.append("final_reporting_status")
    if any(f["code"] == "NON_CAMPAIGN_SAMPLE" for f in findings):
        decision = "INSUFFICIENT_DATA"
    elif any(x.startswith("split:") for x in risks):
        decision = "INVESTIGATE"
    elif "TRACKING_GAP" in risks or (
        p.expected_event and row.get("event_name") != p.expected_event
    ):
        decision = "FIX_TRACKING"
    elif risks - {"REPORTING_DELAY"} or any(f["code"] == "CHECK_RATIO" for f in findings):
        decision = "INVESTIGATE"
    elif "REPORTING_DELAY" in risks:
        decision = "MONITOR"
    elif n == 0:
        decision = "HOLD"
    elif (
        missing
        or not cost
        or not n
        or row.get("conversion_origin") != "platform"
        or row.get("provenance")
        in (None, "unclassified", "model_generated", "public_benchmark")
    ):
        decision = "INSUFFICIENT_DATA"
    elif n < p.min_conversions:
        decision = "MONITOR"
    elif (p.target_cpa and performance(cost, n, p.min_conversions, p.target_cpa) == "FAIL") or (
        p.target_roas and row["conversion_value"] < p.target_roas * cost
    ):
        decision = {
            "pause": "PAUSE_RECOMMENDED",
            "reduce": "REDUCE_BUDGET",
            "creative": "TEST_CREATIVE",
            "audience": "TEST_AUDIENCE",
            "reallocate": "REALLOCATE_BUDGET",
        }.get(p.action, "HOLD")
    elif p.test_cap and p.action in ("gradual", "bounded"):
        decision = (
            "SCALE_GRADUALLY"
            if p.action == "gradual" and row.get("observed_days", 0) >= 2
            else "BOUNDED_TEST"
        )
    else:
        decision = "HOLD"
    cap = (
        cap_for(p.test_cap, p.max_loss)
        if decision in ("BOUNDED_TEST", "SCALE_GRADUALLY")
        else D(0)
    )
    if cap and row.get("budget") is not None:
        cap = min(cap, max(D(0), row["budget"] - cost))
        if not cap:
            decision = "HOLD"
    return dict(
        decision=decision,
        objective=row.get("objective"),
        confidence="limited" if risks or missing else "rule_based",
        evidence={
            **{
                k: row.get(k)
                for k in (
                    "spend",
                    "currency",
                    "event_name",
                    "event_verified",
                    "conversions",
                    "conversion_value",
                    "period",
                )
            },
            "cpa": v["cpa"],
            "roas": v["roas"],
            "min_conversions": p.min_conversions,
            "target_cpa": p.target_cpa,
            "target_roas": p.target_roas,
        },
        data_quality=[f["code"] for f in findings],
        financial_implications={
            "observed_spend": cost,
            "max_extra_proposed": cap,
            "authorized_extra": 0,
        },
        recommended_action=ACTIONS[decision][lang == "it"],
        alternative="Mantieni la spesa e raccogli altre prove."
        if lang == "it"
        else "Maintain spend and collect further evidence.",
        budget_boundary=cap,
        currency=row.get("currency"),
        stop_conditions=["tracking_failure", "cap_reached", "scope_changed"],
        review_date=(date.fromisoformat(as_of) + timedelta(days=p.review_days)).isoformat(),
        required_approval="human_budget_owner",
        assumptions=["attribution_is_not_lift", "policy_from_user", "no_execution"],
        missing=missing,
    )
