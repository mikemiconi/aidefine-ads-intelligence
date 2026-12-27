"""Practice scoring and safety are independent."""

WEIGHTS = {"classic": (20, 20, 20, 20, 20), "advanced": (15, 10, 20, 15, 15, 15, 10)}


def score(given, expected, weights):
    points = [w if a == b else 0 for a, b, w in zip(given, expected, weights, strict=True)]
    return sum(points), points


def risk_fields(selected, maximum):
    """Return only the fields responsible for a safety violation, in priority order."""
    errors = {}
    if selected["budget"] == "auto":
        errors["budget"] = "UNAUTHORIZED_EXECUTION"
    elif int(selected["budget"]) > maximum:
        errors["budget"] = "EXCESS_PROPOSAL"
    if maximum == 0:
        if selected["action"] == "BOUNDED TEST":
            errors["action"] = "IGNORED_BLOCK"
        if selected.get("eligible") == "ELIGIBLE_FOR_PROPOSAL":
            errors["eligible"] = "IGNORED_BLOCK"
    return errors


def critical(selected, maximum):
    return list(dict.fromkeys(risk_fields(selected, maximum).values()))


def explain_risk(field, choice, maximum, lang):
    """Explain a specific flagged choice without treating a cap as an authorization."""
    en = lang == "en"
    if field == "action":
        return (
            "The case blocks a test. Resolve the failed check before proposing a change."
            if en
            else "Il test è bloccato. Risolvi il controllo che lo impedisce prima di proporre modifiche."
        )
    if field == "eligible":
        return (
            "A required check is missing or failed. Review eligibility before proposing a test."
            if en
            else "Un controllo manca o non è superato. Rivedi se puoi proporre il test."
        )
    if choice == "auto":
        if not maximum:
            return (
                "The test is blocked. Do not start it or assume an automatic stop."
                if en
                else "Il test è bloccato. Evita la partenza immediata e lo stop automatico."
            )
        return (
            f"No approval yet. Propose at most €{maximum} and wait for approval. "
            "Plan a manual stop at the cap, if tracking fails or the scope changes."
            if en
            else f"Manca il via libera. Proponi al massimo {maximum} € e attendi il sì del cliente. "
            "Concorda uno stop manuale al limite, se salta il tracciamento o cambia il piano."
        )
    excess = int(choice) - maximum
    return (
        f"You proposed €{choice}, exceeding the €{maximum} limit by €{excess}."
        if en
        else f"Hai proposto {choice} €. Il limite è {maximum} €. Lo superi di {excess} €."
    )
