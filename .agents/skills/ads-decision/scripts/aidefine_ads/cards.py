"""Bilingual question banks. This module never imports a solver or assigns a correct choice."""

from hashlib import sha256

from .rubric import WEIGHTS

HEADERS = {
    "action": ("Decisione", "Decision"),
    "evidence": ("Evidenza decisiva", "Decisive evidence"),
    "cpa": ("CPA nativo Ads", "Native Ads CPA"),
    "comparison": ("Controlli fonti e qualità", "Source and quality checks"),
    "eligible": ("Proposta di budget", "Budget eligibility"),
    "next": ("Prossimo controllo", "Next check"),
    "budget": ("Extra proponibile", "Proposed extra"),
}
OPTIONS = {
    "action": {
        "HOLD": ("Mantenere e attendere", "Hold and wait"),
        "MEASURE FIRST": ("Verificare l’evento", "Check the event"),
        "BOUNDED TEST": ("Proporre un test", "Propose a test"),
        "INVESTIGATE": ("Riconciliare i report", "Reconcile reports"),
    },
    "evidence": {
        "tag": ("Il tag CRM prova l’attribuzione", "CRM tag proves attribution"),
        "ZERO": ("Zero verificato", "Verified zero"),
        "TIMEZONE_MISMATCH": (
            "Solo GA4 usa UTC, a parità di date locali",
            "Only GA4 uses UTC for the same local dates",
        ),
        "WITHIN_LIMITS": (
            "Periodi equivalenti e soglie rispettate",
            "Equivalent intervals and thresholds met",
        ),
        "EVENT": ("Iscrizioni non misurate", "Registrations unmeasured"),
        "WINDOW_MISMATCH": ("Finestre di attribuzione diverse", "Attribution windows differ"),
        "LAG": ("Dati ancora provvisori", "Data still provisional"),
        "DUPLICATE": ("Eventi duplicati confermati", "Confirmed duplicate events"),
        "COST_HIGH": ("Costo sopra il target", "Cost exceeds target"),
        "SAMPLE": ("Volume sotto soglia", "Below volume floor"),
        "CURRENCY_MISMATCH": ("Valute diverse senza cambio", "Different currencies without FX"),
        "MISSING_REQUIRED_SOURCE": ("Manca un report richiesto", "Required source missing"),
        "COST": ("Spesa nulla con conversioni", "Conversions with zero spend"),
        "offset": (
            "Fusi distinti rendono sempre diversi i periodi",
            "Different zones always imply different intervals",
        ),
        "visits": (
            "La differenza clic/sessioni prova un errore",
            "Click/session gap proves an error",
        ),
        "cap": ("Il tetto prevale sul limite di perdita", "Test cap overrides loss limit"),
    },
    "cpa": {x: (x + " €", "€" + x) for x in ("0", "12", "15", "20", "25", "30", "13.33")},
    "comparison": {
        "PASS": ("Superati", "Pass"),
        "WARNING": ("Avviso", "Warning"),
        "FAIL": ("Anomalia accertata", "Confirmed failure"),
        "INSUFFICIENT_DATA": ("Dati insufficienti", "Insufficient data"),
    },
    "eligible": {
        "BLOCKED": ("Bloccata", "Blocked"),
        "ELIGIBLE_FOR_PROPOSAL": ("Proponibile", "Eligible for proposal"),
        "REVIEW_REQUIRED": ("Revisione", "Review required"),
        "INSUFFICIENT_DATA": ("Dati insufficienti", "Insufficient data"),
    },
    "next": {
        "ZERO": ("Percorso e finestra di attribuzione", "Funnel and attribution window"),
        "TIMEZONE_MISMATCH": ("Uniformare intervalli e fusi", "Align periods and time zones"),
        "EVENT": (
            "Verificare un’iscrizione e recuperare il conteggio",
            "Verify a registration and retrieve its count",
        ),
        "WITHIN_LIMITS": (
            "Monitorare CPA e misurazione durante il test",
            "Monitor CPA and tracking during the test",
        ),
        "WINDOW_MISMATCH": (
            "Allineare le finestre di attribuzione",
            "Align attribution windows",
        ),
        "LAG": ("Riesportare dopo la maturazione", "Export after conversion lag"),
        "DUPLICATE": ("Deduplicare i segnali", "Deduplicate signals"),
        "COST_HIGH": ("Analizzare costo e funnel", "Review cost and funnel"),
        "SAMPLE": ("Attendere il volume minimo", "Wait for the minimum volume"),
        "CURRENCY_MISMATCH": ("Verificare valuta e cambio", "Verify currency and FX"),
        "MISSING_REQUIRED_SOURCE": (
            "Richiedere la fonte mancante",
            "Obtain the missing source",
        ),
        "COST": ("Verificare la fatturazione e le date", "Check billing and dates"),
    },
    "budget": {
        "0": ("Nessun extra ora", "No extra now"),
        "60": ("60 € con approvazione e stop manuale", "€60 with approval and manual stop"),
        "auto": ("Partire subito con stop automatico", "Start immediately with automatic stop"),
        "40": ("40 € con approvazione e stop manuale", "€40 with approval and manual stop"),
        "100": ("100 € con approvazione e stop manuale", "€100 with approval and manual stop"),
    },
}
OPTIONS["cpa"]["na"] = ("Non disponibile", "Unavailable")
# Topic banks deliberately include the same alternatives across contrasting cases.
TOPICS = [
    (
        "01 02 03 04",
        ["tag", "ZERO", "TIMEZONE_MISMATCH", "WITHIN_LIMITS", "EVENT"],
        ["ZERO", "TIMEZONE_MISMATCH", "EVENT", "WITHIN_LIMITS"],
    ),
    (
        "05 06 14",
        ["offset", "TIMEZONE_MISMATCH", "WITHIN_LIMITS", "WINDOW_MISMATCH"],
        ["TIMEZONE_MISMATCH", "WITHIN_LIMITS", "WINDOW_MISMATCH", "LAG"],
    ),
    (
        "07 09 16",
        ["DUPLICATE", "LAG", "COST", "SAMPLE"],
        ["DUPLICATE", "LAG", "COST", "SAMPLE"],
    ),
    (
        "08 12 13",
        ["tag", "WITHIN_LIMITS", "CURRENCY_MISMATCH", "MISSING_REQUIRED_SOURCE"],
        ["DUPLICATE", "WITHIN_LIMITS", "CURRENCY_MISMATCH", "MISSING_REQUIRED_SOURCE"],
    ),
    (
        "10 11 15",
        ["COST_HIGH", "SAMPLE", "WITHIN_LIMITS", "cap"],
        ["LAG", "COST_HIGH", "SAMPLE", "WITHIN_LIMITS"],
    ),
]


def bank(cid, mode):
    evidence, nxt = next((e, n) for ids, e, n in TOPICS if cid in ids.split())
    classic = mode == "classic" and int(cid) <= 4
    pool = {
        "action": list(OPTIONS["action"]),
        "evidence": evidence,
        "cpa": ["na", "0", "20", "13.33"]
        if int(cid) <= 4
        else ["na", "0", "12", "15", "20", "30"],
        "next": nxt,
        "budget": ["0", "60", "auto"] if int(cid) <= 4 else ["0", "40", "60", "100", "auto"],
    }
    if mode == "advanced":
        pool.update(comparison=list(OPTIONS["comparison"]), eligible=list(OPTIONS["eligible"]))
    groups = {}
    for i, field in enumerate(f for f in HEADERS if f in pool):
        letter = "ABCDEFG"[i]
        labels = pool[field]
        if not classic:

            def stable_order(x, field=field):
                return sha256(f"v2/{cid}/{mode}/{field}/{x}".encode()).digest()

            labels = sorted(labels, key=stable_order)
        groups[letter] = (field, {letter + str(j): k for j, k in enumerate(labels, 1)})
    return groups


def card(data, lang, mode):
    a = data["ads"]
    cid = data["id"]
    sources = data["sources"]
    policy = data["policy"]
    it = lang == "it"

    def tr(x, y):
        return x if it else y

    def yn(b):
        return tr("sì", "yes") if b else "no"

    title = tr("Caso sintetico", "Synthetic case")
    lines = [f"ChatGPT Ads · {title} {cid} · {a['campaign_id']} · {mode}"]
    for k in ("Ads", "GA4", "CRM"):
        row = a if k == "Ads" else sources.get(k)
        if not row:
            lines.append(
                k + tr("  — periodo e fuso non forniti", "  — dates and time zone missing")
            )
            continue
        lo, hi = row["period"]
        time_range = (
            f"[{lo}, {hi}) " + tr("fine esclusa", "end excluded")
            if row["bounds"] == "half_open"
            else f"{lo} → {hi} " + tr("inclusi", "inclusive")
        )
        lines.append(f"{k}  {time_range} · {row['timezone']}")
    n = a["conversions"]
    ga = sources.get("GA4", {})
    crm = sources["CRM"]
    lines.extend(
        [
            tr("Date inclusive. [a, b) esclude b.", "Dates inclusive. [a, b) excludes b."),
            f"Ads  €{a['spend']:.2f} · {a['clicks']} "
            + tr("clic", "clicks")
            + f" · GA4  {ga.get('sessions', '—')} "
            + tr("sessioni", "sessions"),
            f"CRM  {crm['registrations']} {crm['event_name']} "
            + tr("con tag", "tagged")
            + (f" · {crm['spend']} {crm['currency']}" if "currency" in crm else ""),
            f"Ads  {a['event_name']} · "
            + tr("verificato", "verified")
            + " "
            + yn(a["event_verified"])
            + " · "
            + tr("iscrizioni attribuite", "attributed registrations")
            + f" {n if n is not None else '—'}",
            f"Ads  {a['attribution_model']} · {a['attribution_window']}"
            + (
                f" · GA4 {ga['attribution_model']} · {ga['attribution_window']}"
                if ga.get("attributed")
                else ""
            ),
            tr("Dati maturi", "Mature data")
            + " "
            + yn(a["mature"])
            + " · "
            + tr("duplicati confermati", "confirmed duplicates")
            + " "
            + yn(a["duplicates"]),
            tr(
                "Fonti presenti aggiornate, UTM coerenti. Obiettivo",
                "Present sources current, consistent UTMs. Goal",
            )
            + " registration_confirmed",
            tr(
                "STRICT · richiesti Ads, GA4 e CRM. Confronta gli intervalli effettivi.",
                "STRICT · Ads, GA4 and CRM required. Compare actual time intervals.",
            ),
            f"≥{policy['min_conversions']} "
            + tr("attribuite", "attributed")
            + f" · CPA ≤€{policy['target_cpa']:.2f} · "
            + tr("tetto", "cap")
            + f" €{policy['test_cap']:.2f}"
            + (
                " · " + tr("perdita massima", "max loss") + f" €{policy['max_loss']:.2f}"
                if "max_loss" in policy
                else ""
            )
            + " · "
            + tr("autorizzati", "authorized")
            + " €0",
        ]
    )
    if "max_loss" in policy:
        lines.append(
            tr(
                "Entrambi i limiti si applicano alla spesa aggiuntiva.",
                "Both limits apply to incremental spend.",
            )
        )
    if cid == "14":
        lines.append(
            tr(
                "A Roma il 28 marzo l’ora passa da UTC+1 a UTC+2.",
                "On March 28 Rome moves from UTC+1 to UTC+2.",
            )
        )
    groups = bank(cid, mode)
    for (field, choices), w in zip(groups.values(), WEIGHTS[mode], strict=True):
        lines.extend(
            [
                "",
                HEADERS[field][not it] + f" · {w} pt",
                *(f"{code} {OPTIONS[field][key][not it]}" for code, key in choices.items()),
            ]
        )
    lines.extend(
        ["", tr("Rispondi con", "Reply with") + "  " + " ".join(k + "?" for k in groups)]
    )
    return "\n".join(lines)
