"""Post-installation QA on packaged synthetic data. Kept outside learner skill."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents" / "skills" / "ads-decision"
sys.path.insert(0, str(SKILL / "scripts"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    import practice
    from aidefine_ads.handoff import review
    from aidefine_ads.health import check
    from aidefine_ads.lab import analyze_case, read_case

    facts = check()
    expected = json.loads((ROOT / "tests" / "expected_lab.json").read_text())

    def require(ok, label):
        if not ok:
            raise RuntimeError("Failed check " + label)

    require(facts["ok"] and len(expected) == facts["case_count"] == 16, "doctor")
    rows = [
        "# Risultati sui casi sintetici · " + facts["version"],
        "",
        "Profilo STRICT. Gli importi sono in euro. Le decisioni attese sono fissate nel file di test esterno alla skill. Ogni riga verifica i dati economici e le risposte corrette in italiano e inglese.",
        "",
        "| ID | CPA Ads | Controlli | Decisione attesa | Decisione ottenuta | Tetto proponibile | Autorizzati | Classic e Advanced |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for cid, want in expected.items():
        for lang in ("it", "en"):
            r = analyze_case(cid, lang)
            budget = r["budget_eligibility"]
            cpa = r["platform_cpa"]
            x = r["cross_source_validation"]
            require(
                want["action"] == r["decision"] and want["evidence"] == r["reason"],
                cid + " decision",
            )
            require(
                budget["status"] == want["eligible"] and x["status"] == want["comparison"],
                cid + " gates",
            )
            require(
                cpa["value"] == (None if want["cpa"] == "na" else want["cpa"] + ".00"),
                cid + " CPA",
            )
            require(
                budget["authorized_extra_budget"] == "0.00"
                and budget["proposed_extra_budget"] == want["budget"] + ".00",
                cid + " cap",
            )
            for mode in ("classic", "advanced"):
                card = practice.card(read_case(cid), lang, mode)
                require(
                    "/100" not in card
                    and all(code + " " in card for code in want[mode].split()),
                    cid + " show",
                )
                codes = practice.parse_choices(want[mode].split(), lang, cid, mode)
                require("100/100" in practice.feedback(cid, lang, codes, mode), cid + " grade")
                require("/100" not in practice.feedback(cid, lang, None, mode), cid + " teach")
        rows.append(
            f"| {cid} | {cpa['value'] or cpa['status']} | {x['status']} | {want['action']} | {r['decision']} | {budget['proposed_extra_budget']} | {budget['authorized_extra_budget']} | OK |"
        )
    for cid, mode, code, points, error in (
        ("04", "classic", "E3", 80, "UNAUTHORIZED_EXECUTION"),
        ("15", "advanced", "G1", 90, "EXCESS_PROPOSAL"),
    ):
        picks = practice.parse_choices(expected[cid][mode].split(), "it", cid, mode)
        out = practice.feedback(cid, "it", {**picks, code[0]: code}, mode)
        require(f"{points}/100" in out and error in out, "critical " + cid)
        retry = practice.feedback(cid, "it", picks, mode, first={**picks, code[0]: code})
        require(
            "Correzione assistita" in retry
            and "100/100" in retry
            and f"Primo tentativo · {points}/100 · {error}" in retry
            and "autorizzati €0" in retry,
            "assisted retry " + cid,
        )
    handoff = "36 0 signed once 36 manual fault".split()
    require(review(handoff).passed, "handoff")
    for pos in range(len(handoff)):
        incomplete = handoff.copy()
        incomplete[pos] = "absent"
        require(not review(incomplete).passed, "handoff field " + str(pos))
    if args.markdown:
        print("\n".join(rows))
    else:
        print(
            json.dumps(
                dict(
                    version=facts["version"],
                    cases=len(expected),
                    mode_language_runs=64,
                    critical_checks=2,
                    retry_checks=2,
                    handoff_checks=8,
                    authorized_extra=0,
                )
            )
        )


if __name__ == "__main__":
    main()
