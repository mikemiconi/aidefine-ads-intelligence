"""Render a static exercise from the original Python decision rules. No external requests."""

import html
import importlib.util
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from build import sums
from render_review import render as render_review

ROOT = Path(__file__).resolve().parents[1]


def evaluator(items):
    spec = importlib.util.spec_from_file_location("field_lab", ROOT / "field_lab.py")
    if (
        spec is None
        or spec.loader is None
        or (ROOT / "field_lab.py").read_bytes() != items["field_lab.py"]
    ):
        raise ValueError("Unverified lab")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.evaluate


CASES = ("missing", "zero", "mismatch", "verified")
ACTIONS = ("bounded_test", "hold", "measure_first", "investigate")


def exercise(items, lang):
    evaluate = evaluator(items)

    def tr(it, en):
        return it if lang == "it" else en

    def euro(minor):
        v = format(Decimal(minor) / 100, ".2f").removesuffix(".00")
        return v.replace(".", ",") + " €" if lang == "it" else "€" + v

    def esc(s):
        return html.escape(str(s), quote=True)

    titles = tr(
        [
            "Proporre un test limitato",
            "Rinviare e verificare il percorso",
            "Verificare prima l’evento",
            "Allineare i periodi dei report",
        ],
        [
            "Propose a capped test",
            "Hold and check the funnel",
            "Verify the event first",
            "Align the reporting periods",
        ],
    )
    out = []
    for i, case in enumerate(CASES):
        raw = json.loads(items["fixtures/measurement_" + case + ".json"])
        verdict = evaluate(raw)
        ads = raw["ads"]
        ga = raw["ga4"]
        back = raw["backend"]
        if raw["currency"] != "EUR" or not all(
            t["scope"]["start"] == ads["scope"]["start"]
            and t["scope"]["end"] == ads["scope"]["end"]
            for t in (ga, back)
        ):
            raise ValueError("Review demo scope and translations")
        if (
            raw["target_cpa_minor"] != 2500
            or raw["test_cap_minor"] != 6000
            or raw["min_attributed"] != 10
        ):
            raise ValueError("Review public exercise policy")
        fmt = tr("%d/%m/%Y", "%Y-%m-%d")
        period = " – ".join(
            date.fromisoformat(ads["scope"][k]).strftime(fmt) for k in ("start", "end")
        )
        n = ads["attributed_registrations"]
        outcome = verdict["action"]
        answer = tr(
            {
                "measure_first": "Il gestionale conta le iscrizioni con il tag. Ads misura solo le visualizzazioni. Il trattino indica un dato assente. Verifica che un’iscrizione confermata arrivi una volta sola e recupera il conteggio attribuito prima di aumentare la spesa.",
                "hold": "Qui lo zero è misurato. Il costo per iscrizione attribuita non è calcolabile. Mantieni il budget e verifica dove si interrompe il percorso fra clic e conferma.",
                "investigate": "Il CPA di Ads è 20 € (240 € / 12). GA4 usa UTC, mentre gli altri report usano l’ora di Roma. Riesporta lo stesso intervallo con un unico fuso e verifica di nuovo il conteggio. Il laboratorio sospende la decisione finché i periodi differiscono.",
                "bounded_test": "Il costo per iscrizione attribuita è {} e il volume supera la soglia richiesta. Proponi un test fino a {}, con approvazione umana. Fermati al limite o se si interrompe la misurazione.",
            },
            {
                "measure_first": "Tagged registrations in the CRM are not attributed results. Ads only measures page views. The dash is a missing count. Verify one confirmed registration arrives exactly once and retrieve the attributed count before increasing spend.",
                "hold": "This is a measured zero. Cost per attributed registration is undefined. Hold the budget and check where visitors drop out between click and confirmation.",
                "investigate": "Ads CPA is €20 (€240 / 12). GA4 uses UTC while the other reports use Rome time. Export one common interval and check the attributed count again. The lab defers the decision while scopes differ.",
                "bounded_test": "Cost per attributed registration is {} and volume exceeds the required threshold. Propose a test up to {} with human approval. Stop at the cap or if tracking breaks.",
            },
        )[outcome]
        if outcome == "bounded_test":
            answer = answer.format(euro(verdict["cpa_minor"]), euro(verdict["test_cap_minor"]))
        measurements = [
            (tr("Spesa in ChatGPT Ads", "ChatGPT Ads spend"), euro(ads["spend_minor"])),
            (tr("Clic sugli annunci", "Ad clicks"), ads["clicks"]),
            (tr("Sessioni GA4", "GA4 sessions"), ga["sessions"]),
            (
                tr("Iscritti con il tag nel CRM", "Tagged CRM registrations"),
                back["registrations"],
            ),
            (
                tr("Evento verificato", "Verified event")
                if ads["event_verified"]
                else tr("Evento configurato", "Configured event"),
                tr("Iscrizione confermata", "Confirmed registration")
                if ads["event_name"] == "registration_confirmed"
                else tr("Solo pagina vista", "Page view only"),
            ),
            (tr("Iscrizioni attribuite", "Attributed registrations"), "—" if n is None else n),
            (tr("Periodo Ads e CRM incluso", "Ads and CRM dates inclusive"), period),
            (tr("Periodo GA4 incluso", "GA4 dates inclusive"), period),
            (
                tr("Fusi orari", "Time zones"),
                tr("Roma per tutti", "Rome for all")
                if len({s["scope"]["timezone"] for s in (ads, ga, back)}) == 1
                else tr("Roma · GA4 in UTC", "Rome · GA4 in UTC"),
            ),
        ]
        facts = "".join(
            f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in measurements
        )
        options = "".join(
            f'<button type="button" class="answer" data-option="{j}" aria-pressed="false"><span>{chr(65 + j)}</span>{esc(title)}</button>'
            for j, title in enumerate(titles)
        )
        nextlabel = (
            tr("Caso successivo", "Next case") if i < 3 else tr("Ricomincia", "Start over")
        )
        label = tr("Caso", "Case") + " " + str(i + 1) + " / 4"
        title = tr("Che cosa proponi al cliente?", "What would you recommend?")
        workbook = (
            '<p><a class="next" href="quaderno.html">Prova il caso 04 completo</a></p>'
            if case == "verified" and lang == "it"
            else ""
        )
        closing = ""
        if i == len(CASES) - 1:
            closing = (
                '<div class="save-lab"><p>{{star}}</p>'
                '<a class="textlink" href="https://github.com/mikemiconi/aidefine-ads-intelligence" '
                'target="_blank" rel="noopener noreferrer">{{repository}} '
                '<span aria-hidden="true">↗</span></a></div>'
            )
        out.append(f"""<article class="case" data-solution="{ACTIONS.index(outcome)}" aria-label="{label}" {"hidden" if i else ""}>
        <div><h3 tabindex="-1">{label}</h3><dl>{facts}</dl></div>
        <div class="decision"><h3>{title}</h3><div class="choices">{options}</div>
        <div class="feedback" aria-live="polite" aria-atomic="true"></div>
        <template><div class="response"><strong></strong><p>{esc(answer)}</p>{workbook}<button class="next" type="button">{nextlabel} <span aria-hidden="true">→</span></button>{closing}</div></template>
        </div></article>""")
    return "".join(out)


def render(items, outputs, version):
    files = {n[8:]: b for n, b in items.items() if n.startswith("website/assets/")}
    files[".nojekyll"] = b""
    files["quaderno.html"] = render_review(items)
    files["LICENSE.txt"] = items["LICENSE"]
    files["NOTICE.txt"] = items["NOTICE.md"]
    for key in ("ads-decision.zip", "aidefine-ads-intelligence.zip"):
        files["downloads/" + key] = outputs[key]
    files["downloads/SHA256SUMS"] = sums(outputs)
    files["downloads/bitstream-vera-license.txt"] = items["docs/bitstream-vera-license.txt"]
    for lang in ("it", "en"):
        files["downloads/report-" + lang + ".pdf"] = items["examples/" + lang + "/report.pdf"]
        files["downloads/workbook-" + lang + ".pdf"] = items[
            "workbook/chatgpt-ads." + lang + ".pdf"
        ]
        index = items["website/page.html"].decode()
        words = json.loads(items["website/" + lang + ".json"])
        index = index.replace("{{exercises}}", exercise(items, lang))
        for key, text in words.items():
            index = index.replace("{{" + key + "}}", html.escape(text))
        index = index.replace("{{version}}", version)
        if "{{" in index:
            raise ValueError("Missing translation")
        files["index.html" if lang == "it" else "en.html"] = index.encode()
    return files
