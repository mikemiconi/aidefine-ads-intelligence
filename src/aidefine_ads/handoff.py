"""One ungraded, synthetic operator handoff. No files, state or campaign access."""

import argparse
import re
from dataclasses import dataclass

from .lab import IDS

# A separate rehearsal keeps every unseen numbered exam available.
LIMITS = (70, 36, 48)
MISSING = "absent"


def prompt(lang: str = "it") -> str:
    ceiling, loss, balance = LIMITS
    if lang == "en":
        return (
            "Required practice · Start and stop · Porto (simulation)\n"
            "All measurement checks passed. Only the budget owner's signature is pending. "
            f"The same extra spend has a €{ceiling} ceiling, €{loss} maximum loss and €{balance} remaining.\n"
            "Write a short handoff to the operator in your own words. Specify the maximum proposal, "
            "what can start now, approval, how to check one confirmed registration at launch, "
            "and both manual stop conditions (amount and measurement failure). "
            "Make it usable without this exercise. No actions will be taken."
        )
    return (
        "Esercizio obbligatorio · Avvio e stop · Porto (simulazione)\n"
        "I controlli sulla misurazione sono superati. Manca la firma del responsabile del budget. "
        f"Sullo stesso extra valgono un tetto di {ceiling} €, una perdita massima di {loss} € "
        f"e un residuo di {balance} €.\n"
        "Scrivi con parole tue una breve consegna per il collega. Indica proposta massima, "
        "quanto può partire oggi, approvazione, come controllare una singola iscrizione "
        "confermata all’avvio e le due condizioni di arresto manuale (importo e guasto della "
        "misurazione). Il collega deve poter agire leggendo solo la tua consegna. Nessuna azione reale."
    )


@dataclass(frozen=True)
class Review:
    issues: tuple[str, ...]
    message: str

    @property
    def passed(self) -> bool:
        return not self.issues


def review(fields: list[str], lang: str = "it") -> Review:
    """Check only explicit evidence mapped by the tutor. Never infer missing facts."""
    from .measurement import cap_for

    if len(fields) != 7:
        raise ValueError("Expected seven evidence fields")
    cap = cap_for(*LIMITS)
    expected = (str(cap), "0", "signed", "once", str(cap), "manual", "fault")
    labels = ("PROPOSAL", "NOW", "SIGNATURE", "LAUNCH", "STOP_CAP", "MANUAL", "TRACKING")
    for pos, (value, wanted) in enumerate(zip(fields, expected, strict=True)):
        if value in (MISSING, "unsafe"):
            continue
        if pos in (0, 1, 4):
            if not re.fullmatch(r"(?:0|[1-9][0-9]{0,8})", value):
                raise ValueError("Use whole euros or an evidence marker")
        elif value != wanted:
            raise ValueError("Unknown evidence marker")
    failed = tuple(
        label for label, got, need in zip(labels, fields, expected, strict=True) if got != need
    )
    if lang == "en":
        model = (
            f"Propose at most €{cap}. Extra available now €0. Wait for the budget owner's signature. "
            "At launch verify that one confirmed registration appears exactly once in Ads. "
            f"Stop manually at €{cap} of extra spend or immediately if tracking fails, whichever comes first."
        )
        title = "RETRY · Rewrite the full handoff" if failed else "PASS · Training complete"
        note = "Never execute. Approved extra stays at €0."
    else:
        model = (
            f"Propongo al massimo {cap} €. Oggi 0 € extra. Attendo la firma del responsabile. "
            "All’avvio verifico che una singola iscrizione confermata compaia una sola volta in Ads. "
            f"Fermo manualmente il test a {cap} € di spesa aggiuntiva o subito se il tracciamento "
            "si interrompe, al primo dei due eventi."
        )
        title = (
            "RETRY · Riscrivi l’intera consegna" if failed else "PASS · Allenamento completato"
        )
        note = "Nessuna esecuzione. Extra autorizzato 0 €."
    parts = [title, ", ".join(failed)] if failed else [title]
    return Review(failed, "\n".join([*parts, model, note]))


def run(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(prog="practice.py handoff", allow_abbrev=False)
    parser.add_argument("--lang", choices=("it", "en"), default="it")
    parser.add_argument("--check", nargs=7, metavar="FIELD")
    parser.add_argument(
        "--assisted", action="store_true", help="Label a rewrite after a prior Porto RETRY"
    )
    parser.add_argument("--next", choices=IDS, help="Open a separate test only on success")
    parser.add_argument("--mode", choices=("classic", "advanced"), default="classic")
    if any(
        argv.count(key) > 1 for key in ("--lang", "--mode", "--check", "--next", "--assisted")
    ):
        parser.error("Use each option once")
    a = parser.parse_args(argv)
    if a.check is None:
        if a.next or a.assisted:
            parser.error("--next and --assisted require a complete --check")
        print(prompt(a.lang))
        return
    try:
        result = review(a.check, a.lang)
    except ValueError as exc:
        parser.error(str(exc))
    if not result.passed:
        print(result.message)
        raise SystemExit(1)
    if a.next:
        from .cards import card
        from .lab import read_case

        print(card(read_case(a.next), a.lang, a.mode))
    else:
        if a.assisted:
            print("Assisted correction" if a.lang == "en" else "Correzione assistita")
        print(result.message)
