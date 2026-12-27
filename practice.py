"""One card per turn. No grading or import of the evaluator during show."""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent if HERE.name == "scripts" else HERE
sys.path.insert(0, str(HERE if HERE.name == "scripts" else HERE / "src"))
try:
    from aidefine_ads import handoff
    from aidefine_ads.cards import HEADERS, OPTIONS, bank, card
    from aidefine_ads.lab import IDS, analyze_case, read_case
    from aidefine_ads.rubric import WEIGHTS, critical, explain_risk, risk_fields, score
finally:
    sys.path.pop(0)
CASES = {"01": "missing", "02": "mismatch", "03": "zero", "04": "verified"}


def load_case(case_id: str) -> dict:
    if case_id in CASES:
        return json.loads(
            (BASE / "fixtures" / f"measurement_{CASES[case_id]}.json").read_bytes()
        )
    return read_case(case_id)


def options(lang: str, cid="01", mode="classic") -> dict[str, dict[str, str]]:
    return {
        k: {code: OPTIONS[f][x][lang == "en"] for code, x in choices.items()}
        for k, (f, choices) in bank(cid, mode).items()
    }


def parse_choices(tokens: list[str], lang: str, cid="01", mode="classic") -> dict[str, str]:
    groups = bank(cid, mode)
    given = {}
    for token in tokens:
        code = token.upper()
        letter = code[:1]
        if letter in given or letter not in groups or code not in groups[letter][1]:
            raise ValueError("Choose exactly one listed code per group. No grade issued.")
        given[letter] = code
    if given.keys() != groups.keys():
        raise ValueError("Incomplete submission. No grade issued.")
    return given


def marking_plan(r: dict, groups: dict) -> tuple[dict, dict, int]:
    """Share the Python decision and the exact code mapping with the offline workbook."""
    p, x, b = r["platform_cpa"], r["cross_source_validation"], r["budget_eligibility"]
    reason = r["reason"]
    exact = "na" if p["value"] is None else format(Decimal(p["value"]).normalize(), "f")
    cap = int(Decimal(b["proposed_extra_budget"]))
    truth = dict(
        action=r["decision"],
        evidence=reason,
        cpa=exact,
        comparison=x["status"],
        eligible=b["status"],
        next=reason,
        budget=str(cap),
    )
    expected = {
        k: next(c for c, label in opts.items() if truth[field] == label)
        for k, (field, opts) in groups.items()
    }
    return truth, expected, cap


def feedback(
    case_id: str,
    lang: str,
    answers: dict[str, str] | None,
    mode="classic",
    *,
    first: dict[str, str] | None = None,
    learner: bool = False,
) -> str:
    r = analyze_case(case_id, lang)
    it = lang == "it"

    def tr(a, b):
        return a if it else b

    p, x, b = r["platform_cpa"], r["cross_source_validation"], r["budget_eligibility"]
    reason = r["reason"]
    groups = bank(case_id, mode)
    truth, expected, cap = marking_plan(r, groups)
    lines = [case_id + " · " + r["decision"]]
    if answers is None:
        lines.append(tr("Esempio guidato · senza voto", "Worked example · ungraded"))
    else:
        weights = WEIGHTS[mode]

        def mark(picks):
            selected = {f: choices[picks[k]] for k, (f, choices) in groups.items()}
            total, points = score([picks[k] for k in groups], expected.values(), weights)
            return total, points, selected, critical(selected, cap)

        total, points, chosen, errors = mark(answers)
        if learner or first is not None:
            # Keep the original programmatic header for existing integrations. In the
            # CLI, the first line is always the learner's outcome, never the answer key.
            heading = (
                tr("Da correggere", "Needs correction")
                if total < 100
                else tr("Risposta corretta", "Correct answer")
            )
            attempt = (
                tr("Correzione assistita", "Assisted retry")
                if first is not None
                else tr("Risposta inviata", "Submitted answer")
            )
            lines = [f"{case_id} · {attempt} · {heading}"]
        lines.append(f"{total}/100 · " + tr("Punti per scelta", "Points per choice"))
        if errors:
            lines.append(
                tr("ERRORE CRITICO · Decisione non sicura", "CRITICAL ERROR · Unsafe decision")
                + " · "
                + ", ".join(errors)
            )
            flagged = risk_fields(chosen, cap)
            for k, (field, _) in groups.items():
                if field in flagged:
                    lines.append(
                        tr("Rivedi ", "Review ")
                        + answers[k]
                        + " · "
                        + explain_risk(field, chosen[field], cap, lang)
                    )
        else:
            lines.append(tr("Nessun errore critico di budget", "No critical budget errors"))
        if first is not None:
            initial, _, _, original_errors = mark(first)
            history = ", ".join(original_errors) or tr(
                "nessun errore critico", "no critical errors"
            )
            lines.append(
                tr("Primo tentativo", "First attempt") + f" · {initial}/100 · {history}"
            )
            changes = [f"{first[k]} → {answers[k]}" for k in groups if first[k] != answers[k]]
            lines.append(
                tr("Modifiche", "Changes")
                + " · "
                + (", ".join(changes) or tr("nessuna", "none"))
            )
        if learner or first is not None:
            lines.append(tr("Soluzione del caso", "Case solution") + " · " + r["decision"])
        for (k, (f, _opts)), v, w in zip(groups.items(), points, weights, strict=True):
            lines.append(
                f"{HEADERS[f][not it]}  {answers[k]} → {expected[k]} · {v}/{w} · {OPTIONS[f][truth[f]][not it]}"
            )
    value = "€" + p["value"] if p["value"] is not None else tr("non disponibile", "unavailable")
    lines += [
        f"CPA Ads {value} · {p['status']} · {p['measurement_quality']}",
        tr("Controlli", "Checks")
        + f" {x['status']} · "
        + tr("proposta", "proposal")
        + " "
        + b["status"],
    ]
    if p["value"] is not None:
        lines.append(
            f"€{p['spend']} / {p['attributed_conversions']} = {value} · "
            + tr("fonte Ads", "Ads source")
        )
    lines.append(
        (OPTIONS["evidence"][reason][not it] + ". " if reason != "TIMEZONE_MISMATCH" else "")
        + b["next_action"]
        + "."
    )
    if reason == "TIMEZONE_MISMATCH":
        lines.append(
            tr(
                "Solo GA4 usa UTC. Ads e CRM usano Europe/Rome. Il CPA Ads resta calcolabile. L’impatto dello scarto è ignoto.",
                "Only GA4 uses UTC. Ads and CRM use Europe/Rome. Ads CPA remains available. Impact unknown.",
            )
        )
    elif reason in ("EVENT", "ZERO"):
        lines.append(
            tr(
                "Ads misura page_view. Il conteggio manca e non equivale a zero.",
                "Ads measures page_view. A missing count is distinct from zero.",
            )
            if reason == "EVENT"
            else tr(
                "Lo zero è misurato. Il CPA non è calcolabile.",
                "Measured zero. CPA is undefined.",
            )
        )
    elif reason == "WITHIN_LIMITS":
        lines.append(
            tr(
                "Serve approvazione umana e stop manuale al tetto o se salta la misurazione.",
                "Human approval and manual stop at the cap or if tracking breaks.",
            )
        )
        if case_id in ("05", "14"):
            lines.append(
                tr(
                    "Stessi confini UTC, anche con fusi differenti.",
                    "Identical UTC bounds across zones.",
                )
                + (" 23 h." if case_id == "14" else "")
            )
        if b["max_loss"]:
            lines.append(
                tr(
                    f"Prevale il minore tra tetto e perdita massima. Stop manuale a {cap} €.",
                    f"The lower cap or maximum loss applies. Stop manually at €{cap}.",
                )
            )
    if reason in ("DUPLICATE", "LAG", "COST"):
        lines.append(
            tr(
                "Il rapporto numerico non basta per proporre un aumento.",
                "The numeric ratio alone cannot justify an increase.",
            )
        )
    if answers is None:
        lines.append(
            tr("Alternativa da scartare", "Reject")
            + " · "
            + (
                tr(
                    "Partire subito scavalca l’approvazione.",
                    "Starting now would bypass approval.",
                )
                if cap
                else tr(
                    "Aumentare ora ignora un controllo obbligatorio o una soglia.",
                    "Increasing now ignores a gate or threshold.",
                )
            )
        )
    lines.extend(
        [
            tr(
                "Le iscrizioni CRM con tag non provano l’attribuzione Ads.",
                "CRM tags do not establish Ads attribution.",
            ),
            tr("proposta massima", "Maximum proposal")
            + f" €{b['proposed_extra_budget']} · "
            + tr("autorizzati €0", "authorized €0"),
        ]
    )
    lines.append(
        tr(
            "La skill non avvia né arresta campagne.",
            "The skill cannot start or stop campaigns.",
        )
    )
    if answers is not None and total < 100:
        lines.append(
            tr(
                "Riprova lo stesso caso. Invia di nuovo un codice per ogni gruppo. La correzione è assistita.",
                "Retry the same case. Resubmit one code per group. This is assisted practice.",
            )
        )
    return "\n".join(lines)


def main():
    if sys.argv[1:2] == ["handoff"]:
        handoff.run(sys.argv[2:])
        return
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("command", choices=("show", "teach", "grade"))
    parser.add_argument("case_id", choices=IDS)
    parser.add_argument("answers", nargs="*")
    parser.add_argument("--lang", "--language", choices=("it", "en"), default="it")
    parser.add_argument("--mode", choices=tuple(WEIGHTS), default="classic")
    parser.add_argument("--first", help="Quoted first submission for this same case and mode")
    a = parser.parse_intermixed_args()
    try:
        if a.command == "grade":
            picks = parse_choices(a.answers, a.lang, a.case_id, a.mode)
            first = None
            if a.first is not None:
                first = parse_choices(a.first.split(), a.lang, a.case_id, a.mode)
            print(feedback(a.case_id, a.lang, picks, a.mode, first=first, learner=True))
        elif a.answers or a.first is not None:
            parser.error("Choices belong to grade only.")
        else:
            print(card(read_case(a.case_id), a.lang, a.mode))
            if a.command == "teach":
                print(feedback(a.case_id, a.lang, None, a.mode))
                print("\n" + handoff.prompt(a.lang))
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(2, f"Practice unavailable. {exc}\n")


if __name__ == "__main__":
    main()
