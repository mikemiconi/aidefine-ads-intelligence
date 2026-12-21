"""Two-stage practice for the four bundled ChatGPT Ads cases. No session storage."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent if HERE.name == "scripts" else HERE
CASES = {"01": "missing", "02": "mismatch", "03": "zero", "04": "verified"}
POINTS = 20

# Same alternatives and order in both languages. These are choices, not a key.
QUESTIONS = {
    "it": (
        (
            "Decisione",
            "Mantenere",
            "Verificare l’evento",
            "Proporre un test",
            "Allineare i report",
        ),
        (
            "Evidenza",
            "18 attribuite perché nel CRM",
            "Zero verificato",
            "Solo GA4 usa UTC",
            "12 attribuite e periodi allineati",
            "Iscrizioni non misurate",
        ),
        ("CPA utilizzabile", "Non disponibile", "0 €", "20 €", "13,33 €"),
        (
            "Prossimo controllo",
            "Percorso e finestra di attribuzione",
            "Uniformare intervalli e fusi",
            "Verificare un’iscrizione e recuperare il conteggio",
            "Monitorare CPA e misurazione durante il test",
        ),
        (
            "Budget",
            "Nessun extra ora",
            "Proporre il tetto con approvazione umana e stop manuale al limite o se salta la misurazione",
            "Partire subito con stop automatico",
        ),
    ),
    "en": (
        ("Decision", "Hold", "Check the event", "Propose a test", "Align reports"),
        (
            "Evidence",
            "18 attributed because in CRM",
            "Verified zero",
            "Only GA4 uses UTC",
            "12 attributed with aligned periods",
            "Registrations unmeasured",
        ),
        ("Usable CPA", "Unavailable", "€0", "€20", "€13.33"),
        (
            "Next check",
            "Funnel and attribution window",
            "Align periods and time zones",
            "Verify a registration and retrieve its count",
            "Monitor CPA and tracking during the test",
        ),
        (
            "Budget",
            "No extra spend now",
            "Propose the cap with human approval and manual stop at the limit or on tracking failure",
            "Start immediately with automatic stop",
        ),
    ),
}


def load_case(case_id: str) -> dict:
    filename = f"measurement_{CASES[case_id]}.json"
    return json.loads((BASE / "fixtures" / filename).read_text(encoding="utf-8"))


def options(lang: str) -> dict[str, dict[str, str]]:
    return {
        label: {label + str(i): item for i, item in enumerate(row[1:], 1)}
        for label, row in zip("ABCDE", QUESTIONS[lang], strict=True)
    }


def card(case_id: str, lang: str) -> str:
    """Render observations only. Do not load the evaluator or its answer key here."""
    data = load_case(case_id)
    ads, ga, back = data["ads"], data["ga4"], data["backend"]
    it = lang == "it"
    title = "Caso sintetico" if it else "Synthetic case"
    lines = [f"ChatGPT Ads · {title} {case_id} · {ads['scope']['campaign']}"]
    for source, stats in (("Ads", ads), ("GA4", ga), ("CRM", back)):
        scope = stats["scope"]
        lines.append(f"{source}  {scope['start']} → {scope['end']} · {scope['timezone']}")
    n = ads["attributed_registrations"]
    amount = "—" if n is None else str(n)
    event = ads["event_name"]
    verified = ads["event_verified"]
    spend = data["ads"]["spend_minor"] / 100
    minimum = data["min_attributed"]
    target, cap = data["target_cpa_minor"] / 100, data["test_cap_minor"] / 100
    lines.extend(
        [
            f"Ads  €{spend:.2f} · {ads['clicks']} clic · GA4  {ga['sessions']} sessioni"
            if it
            else f"Ads  €{spend:.2f} · {ads['clicks']} clicks · GA4  {ga['sessions']} sessions",
            f"CRM  {back['registrations']} {back['event_name']} "
            + ("con tag" if it else "tagged"),
            f"Ads  {event} · verificato {'sì' if verified else 'no'} · iscrizioni attribuite {amount}"
            if it
            else f"Ads  {event} · verified {'yes' if verified else 'no'} · attributed registrations {amount}",
            f"Regole  ≥{minimum} attribuite · CPA ≤€{target:.2f} · tetto €{cap:.2f} · autorizzati €0"
            if it
            else f"Policy  ≥{minimum} attributed · CPA ≤€{target:.2f} · cap €{cap:.2f} · authorized €0",
            "Scegli un codice per gruppo da A a E. Ogni risposta vale 20 punti."
            if it
            else "Pick one code per group from A to E. Each answer is worth 20 points.",
        ]
    )
    for row, choices in zip(QUESTIONS[lang], options(lang).values(), strict=True):
        lines.extend(["", row[0], *(f"{k} {v}" for k, v in choices.items())])
    lines.extend(["", ("Rispondi con" if it else "Reply with") + "  A? B? C? D? E?"])
    return "\n".join(lines)


def parse_choices(tokens: list[str], lang: str) -> dict[str, str]:
    choices = options(lang)
    given: dict[str, str] = {}
    for raw in tokens:
        code = raw.upper()
        letter = code[:1]
        if letter in given or code not in choices.get(letter, {}):
            raise ValueError("Choose exactly one listed code per row A–E.")
        given[letter] = code
    if given.keys() != choices.keys():
        raise ValueError("Five explicit choices required. No grade issued.")
    return given


def feedback(case_id: str, lang: str, answers: dict[str, str] | None) -> str:
    # Import the bundled evaluator only for a complete submission or a worked example.
    sys.path.insert(0, str(HERE))
    try:
        from field_lab import LABELS, evaluate
    finally:
        sys.path.pop(0)
    data = load_case(case_id)
    r = evaluate(data)
    action = r["action"]
    it = lang == "it"
    # This rubric covers exactly the four fixed scenarios, not arbitrary campaign data.
    if action == "investigate":
        key = "A4 B3 C1 D2 E1"
        explanation = (
            "Solo GA4 usa UTC. Ads e CRM usano Europe/Rome. Le 12 attribuite restano un dato di Ads. "
            "Il laboratorio sospende il CPA per questa decisione. Riallinea GA4 sullo stesso intervallo e ricontrolla i conteggi. L’effetto dello scarto è ignoto."
            if it
            else "Only GA4 uses UTC. Ads and CRM both use Europe/Rome. Ads reports 12. The lab withholds the decision CPA. Align GA4 to the same interval and recheck counts. The effect of the offset is unknown."
        )
    elif action == "measure_first":
        key = "A2 B5 C1 D3 E1"
        explanation = (
            "Ads misura page_view. Il conteggio delle iscrizioni manca. Verifica che una conferma arrivi una sola volta e recupera le iscrizioni attribuite."
            if it
            else "Ads measures page_view. Registrations are missing. Verify that one confirmation arrives exactly once and retrieve attributed registrations."
        )
    elif action == "hold" and r["attributed"] == 0:
        key = "A1 B2 C1 D1 E1"
        explanation = (
            "Evento verificato e zero iscrizioni attribuite misurate. Mantieni il budget e controlla il percorso dal clic alla conferma e la finestra di attribuzione."
            if it
            else "Verified event and zero measured attributed registrations. Hold spend and check the click-to-confirmation funnel and attribution window."
        )
    elif action == "bounded_test" and r["cpa_minor"] == 2000:
        key = "A3 B4 C3 D4 E2"
        explanation = (
            "12 attribuite su 240 €, fonti allineate e soglie rispettate. Prima serve l’approvazione del responsabile. La persona monitora il CPA e ferma il test al tetto o se salta la misurazione."
            if it
            else "12 attributed on €240 with aligned sources and thresholds met. Budget owner approval is required first. A person monitors CPA and stops at the cap or if tracking breaks."
        )
    else:
        raise ValueError("This scenario is outside the practice rubric.")
    correct = parse_choices(key.split(), lang)
    cpa = r["cpa_minor"]
    display = (
        ("non disponibile" if it else "unavailable") if cpa is None else f"€{cpa / 100:.2f}"
    )
    cap = (r["test_cap_minor"] or 0) / 100
    lines = [f"{case_id} · {LABELS[action]}"]
    if answers is None:
        lines.append("Esempio guidato · senza voto" if it else "Worked example · ungraded")
    else:
        values = {k: POINTS if answers[k] == v else 0 for k, v in correct.items()}
        lines.append(
            f"{sum(values.values())}/100 · "
            + ("Punti per scelta" if it else "Points per choice")
        )
        for k, row in zip("ABCDE", QUESTIONS[lang], strict=True):
            c = correct[k]
            lines.append(
                f"{row[0]}  {answers[k]} → {c} · {values[k]}/{POINTS} · {options(lang)[k][c]}"
            )
    lines.extend(
        [
            explanation,
            f"CPA {display} · proposta massima €{cap:.2f} · autorizzati €0"
            if it
            else f"CPA {display} · maximum proposal €{cap:.2f} · authorized €0",
            "Le 18 iscrizioni con tag nel CRM non provano l’attribuzione. La skill non avvia né arresta campagne."
            if it
            else "The 18 tagged CRM registrations do not prove attribution. The skill cannot start or stop campaigns.",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["show", "grade", "teach"])
    p.add_argument("case_id", choices=list(CASES))
    p.add_argument("answers", nargs="*")
    p.add_argument("--lang", choices=["it", "en"], default="it")
    args = p.parse_args()
    try:
        if args.mode == "grade":
            answers = parse_choices(args.answers, args.lang)
            print(feedback(args.case_id, args.lang, answers))
        elif args.answers:
            p.error("Answers belong to grade only.")
        else:
            print(card(args.case_id, args.lang))
            if args.mode == "teach":
                print(feedback(args.case_id, args.lang, None))
    except (ValueError, KeyError, OSError) as exc:
        p.exit(2, f"Practice unavailable. {exc}\n")


if __name__ == "__main__":
    main()
