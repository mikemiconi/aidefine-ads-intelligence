"""Local, bilingual reports. No remote fonts, scripts, formulas or network actions."""

import csv
import html
import io
import re
from decimal import Decimal as D
from pathlib import Path

from .engine import PROFILES
from .utils import encode

TITLES = [
    "Executive summary|Business objective|Data coverage|KPI overview|Key findings|Anomalies|Benchmark comparison|Financial implications|Recommendations|Prioritized action plan|Assumptions and limitations|Data sources",
    "Sintesi|Obiettivo|Copertura dei dati|Indicatori|Risultati principali|Anomalie|Confronto di riferimento|Impatto economico|Raccomandazioni|Azioni in ordine di priorità|Ipotesi e limiti|Fonti",
]
NAMES = [
    "Executive review|Technical audit|Campaign comparison|Performance overview|Budget review|Tracking audit|Weekly review|Monthly review|Creative review|Performance forecast",
    "Sintesi direzionale|Verifica tecnica|Confronto campagne|Andamento|Budget|Misurazione|Report settimanale|Report mensile|Analisi creativa|Previsione",
]
IT = {
    "NON_CAMPAIGN_SAMPLE": "Osservazione priva di dati pubblicitari",
    "UNKNOWN_FRESHNESS": "Data di estrazione assente",
    "DUPLICATE_CONVERSIONS": "Doppioni dichiarati nel conteggio delle conversioni",
    "TRACKING_GAP": "Evento o attribuzione da verificare",
    "CLICK_SESSION_GAP": "Clic e sessioni differiscono",
    "CRM_GAP": "CRM e piattaforma contano esiti diversi",
    "DUPLICATE_ROWS": "Righe ripetute escluse",
    "MISSING_DAYS": "Serie incompleta",
    "EVENT_DROP": "Calo degli eventi",
    "OVER_BUDGET": "Spesa sopra il budget",
    "UTM_NOT_IN_EXPORT": "Parametri UTM assenti nel file",
    "REPORTING_DELAY": "Periodo ancora da confermare",
    "CHECK_RATIO": "Rapporto da controllare",
    "CHECK_FRESHNESS": "Controllare la data di estrazione",
    "DEDUP_VERIFIED": "Deduplicazione da verificare",
    "campaign_name_changed": "Nome campagna cambiato",
}


def provenance(t, it):
    name = t.get("provenance", "unclassified")
    return (
        {
            "synthetic": "Dati sintetici",
            "anonymized_client": "Cliente anonimizzato",
            "observational": "Dati osservati",
            "public_benchmark": "Riferimento pubblico",
            "model_generated": "Dati generati",
            "unclassified": "Origine da verificare",
        }.get(name, name)
        if it
        else name.replace("_", " ").capitalize()
    )


def fmt(n, it):
    if n is None:
        return "n.d." if it else "n/a"
    if isinstance(n, (D, float)):
        s = f"{n:,.2f}"
        return s.translate(str.maketrans(",.", ".,")) if it else s
    return str(n).replace("\n", " ").replace("\r", " ")


def name(report):
    return NAMES[report["language"] == "it"].split("|")[PROFILES.index(report["profile"])]


def blocks(report, index):
    it = report["language"] == "it"

    def localize(en, italian):
        return italian if it else en

    def f(n):
        return fmt(n, it)

    def units(n, unit):
        return f(n) + (unit if n is not None else "")

    def term(n):
        return (
            {
                "registration": "Iscrizione",
                "platform": "Attribuzione della piattaforma",
                "artificial_fixture": "Esercizio AiDefine",
                "CURRENT": "Estrazione recente",
                "STALE": "Estrazione datata",
                "FUTURE": "Data futura",
                "UNKNOWN": "Data sconosciuta",
                "conversions": "conversioni",
                "roas": "ROAS",
                "event_verification": "verifica dell’evento",
                "event_name": "nome evento",
                "test_cap": "tetto di spesa",
                "target_cpa_or_roas": "obiettivo CPA o ROAS",
                "min_conversions": "numero minimo di conversioni",
            }.get(n, f(n))
            if it
            else {
                "artificial_fixture": "AiDefine exercise",
                "CURRENT": "Recent extract",
                "target_cpa_or_roas": "CPA or ROAS target",
                "min_conversions": "minimum events",
                "test_cap": "spend cap",
            }.get(n, f(n))
        )

    def count(n):
        return str(int(n)) if n is not None and n == int(n) else f(n)

    g = report["groups"][index]
    t = g["totals"]
    d = g["decision"]
    v = report["validation"]
    cur = t.get("currency") or "?"
    first, last = t["period"]
    k = g["kpis"]
    e = d["evidence"]
    lead = " · ".join(
        [
            {
                "chatgpt": "ChatGPT Ads",
                "google_ads": "Google Ads",
                "tiktok": "TikTok Ads",
                "meta": "Meta Ads",
                "linkedin": "LinkedIn Ads",
                "spotify": "Spotify Ads",
            }.get(t.get("source_platform"), str(t.get("source_platform") or "?")),
            str(t.get("campaign_name") or t.get("campaign_id")),
            str(t.get("campaign_id") or ""),
        ]
    )
    badges = [
        (localize("Spend", "Spesa"), units(t.get("spend"), " " + cur)),
        (localize("Events", "Eventi"), count(t.get("conversions"))),
        ("CPA", units(e["cpa"], " " + cur)),
        ("ROAS", f(e["roas"])),
    ]
    metrics = [
        "CTR " + units(k["ctr"]["value"], "%"),
        "CPC " + units(k["cpc"]["value"], " " + cur),
        "CPM " + units(k["cpm"]["value"], " " + cur),
        "CVR " + units(k["cvr"]["value"], "%"),
    ]
    facts = [
        IT.get(x["code"], x["code"].replace("_", " "))
        if it
        else x["code"].replace("_", " ").lower()
        for x in g["findings"]
    ]
    if e.get("target_cpa") is not None:
        metrics.append(
            localize("Target CPA ", "Obiettivo CPA ") + f(e["target_cpa"]) + " " + cur
        )
    if e.get("min_conversions") is not None:
        metrics.append(localize("Min. events ", "Eventi min. ") + count(e["min_conversions"]))
    if d["decision"] == "FIX_TRACKING" and t.get("event_name"):
        facts.insert(0, localize("Recorded event ", "Evento indicato ") + str(t["event_name"]))
    if t.get("conversions") is None:
        facts.insert(
            0,
            localize(
                "Count missing. Zero cannot be inferred.",
                "Conteggio assente. Non si può dedurre uno zero.",
            ),
        )
    elif t.get("conversions") == 0 and t.get("event_verified") is True:
        facts.insert(
            0,
            localize(
                "Zero attributed events. CPA is undefined.",
                "Zero eventi attribuiti. CPA non calcolabile.",
            ),
        )
    if report["profile"] in ("technical", "tracking"):
        facts += [
            localize("Event", "Evento")
            + " "
            + f(t.get("event_name"))
            + " · "
            + f(t.get("attribution_window"))
            + " · "
            + f(t.get("attribution_model"))
        ]
    if g.get("creative"):
        c = g["creative"]
        facts.append(
            localize("Creative", "Creatività")
            + " "
            + f(t.get("concept") or t.get("creative_id"))
        )
        if c["interpretation"] == "possible fatigue":
            facts.append(
                localize(
                    "Possible fatigue, verify experimentally",
                    "Possibile saturazione da verificare",
                )
            )
    if "forecast" in g:
        proj = g["forecast"]
        if proj["status"] == "baseline":
            p = proj["metrics"].get("spend")
            if p:
                facts.insert(
                    0,
                    localize("Baseline spend through ", "Stima di base fino al ")
                    + proj["through"]
                    + " · "
                    + f(p["estimate"])
                    + " "
                    + cur
                    + " ("
                    + " – ".join(map(f, p["empirical_range"]))
                    + ") · MAE "
                    + f(p["mae"]),
                )
        else:
            facts.append(localize("Forecast unavailable", "Previsione non disponibile"))
    comp = g.get("period_comparison") or (
        report.get("comparisons", [])[index - 1] if index else None
    )
    if comp:
        if comp["comparable"]:
            facts.append(
                localize("Change in CPA ", "Variazione CPA ")
                + units(comp["delta"]["cpa"], " " + cur)
                + " · Δ CTR "
                + f(comp["delta"]["ctr"])
                + " pp"
            )
        else:
            facts.append(
                localize("Comparison blocked", "Confronto escluso")
                + " · "
                + ", ".join(map(term, comp["mismatches"]))
            )
    b = g["benchmark"]["reference"]
    bench = localize(
        "Insufficient benchmark evidence.",
        "Dati insufficienti per un confronto affidabile.",
    )
    if b:
        bench = (
            f(b["source"])
            + " · "
            + str(b["start"])
            + " – "
            + str(b["end"])
            + " · n="
            + str(b["sample_size"])
            + " · "
            + " / ".join(a.upper() + " " + f(n) for a, n in b["values"].items())
        )
    anomalies = g["anomalies"]
    obs = [
        a["signal"].rsplit("_", 1)[0].upper()
        + " "
        + f(a["observed"])
        + localize(" vs median ", " rispetto alla mediana ")
        + f(a["median"])
        for a in anomalies["alerts"]
    ]
    empty = (
        localize(
            "Insufficient mature daily history.",
            "Storico giornaliero consolidato insufficiente.",
        )
        if anomalies["status"] == "insufficient_complete_history"
        else localize(
            "No signal beyond configured limits.",
            "Nessun segnale oltre le soglie configurate.",
        )
    )
    financial = (
        localize("Proposed extra ceiling ", "Tetto extra proposto ")
        + f(d["budget_boundary"])
        + " "
        + cur
        + localize(" · Authorized 0", " · Autorizzato 0")
    )
    sim = report.get("simulation")
    if sim:
        financial += (
            localize(". Separate hypothetical plan ", ". Piano ipotetico separato ")
            + f(sim["total"])
            + " "
            + sim["currency"]
            + localize(" · At risk ", " · A rischio ")
            + f(sim["increment_at_risk"])
        )
    check = (
        localize(
            "1 Verify a test event once.",
            "1 Verifica che un evento di prova arrivi una volta sola.",
        )
        if d["decision"] == "FIX_TRACKING"
        else localize("1 Confirm scope and thresholds.", "1 Conferma perimetro e soglie.")
    )
    limit = localize(
        "Attribution does not establish lift. No automatic changes.",
        "L’attribuzione non dimostra causalità. Nessuna modifica automatica.",
    )
    if d["missing"]:
        limit += localize(" Missing inputs ", " Mancano ") + ", ".join(map(term, d["missing"]))
    sections = [
        d["recommended_action"],
        term(t.get("objective"))
        + (
            " · " + term(t.get("conversion_definition"))
            if t.get("objective") != t.get("conversion_definition")
            else ""
        )
        + " · "
        + term(t.get("conversion_origin")),
        f(first)
        + " – "
        + f(last)
        + " · "
        + f(t.get("timezone"))
        + " · "
        + str(t["observed_days"])
        + (
            localize(" day", " giorno")
            if t["observed_days"] == 1
            else localize(" days", " giorni")
        )
        + " · "
        + str(v["duplicate_rows_removed"])
        + localize(" excluded repeats", " duplicati esclusi"),
        "   /   ".join(metrics),
        " · ".join(facts)
        or localize("No reported discrepancy.", "Nessuna discrepanza segnalata."),
        " · ".join(obs) or empty,
        bench,
        financial,
        localize(
            "Stop at the cap or if tracking breaks. Approval required.",
            "Fermati al limite o se la misurazione si interrompe. Serve approvazione.",
        )
        if d["decision"] in ("SCALE_GRADUALLY", "BOUNDED_TEST")
        else (
            localize(
                "Check one confirmed event from form to report.",
                "Segui un evento confermato dal modulo al report.",
            )
            if d["decision"] == "FIX_TRACKING"
            else localize(
                "Review each funnel step before committing more.",
                "Verifica ogni passaggio prima di impegnare altra spesa.",
            )
        ),
        check
        + localize(
            "  2 Ask the budget owner before spending. Review by ",
            "  2 Chiedi il via libera al responsabile. Riesame entro il ",
        )
        + d["review_date"],
        limit,
        term(t.get("data_source"))
        + " · "
        + provenance(t, it)
        + " · "
        + ", ".join(map(term, g["freshness"])),
    ]
    return lead, badges, list(zip(TITLES[it].split("|"), sections, strict=True))


def safe(s):
    if isinstance(s, (int, D, float)):
        return s
    val = str(s)
    return (
        "'" + val
        if re.match(r"^[\s\x00-\x1f\ufeff]*[=+@\-＝＋＠－]", val)
        or val.startswith(("\t", "\r", "\n"))
        else val
    )


def table(r):
    it = r["language"] == "it"
    rows = [
        ["Campagna", "Provenienza", "Sezione", "Contenuto"]
        if it
        else ["Campaign", "Provenance", "Section", "Content"]
    ]
    for i, g in enumerate(r["groups"]):
        label, badges, sections = blocks(r, i)
        for key, value in badges + [("Decision", g["decision"]["decision"])] + sections:
            rows.append([safe(v) for v in [label, g["totals"]["provenance"], key, value]])
    return rows


def markdown(r):
    def plain(v):
        return (
            re.sub(r"([\\`*_{}\[\]()#+.!|~-])", r"\\\1", html.escape(str(v)))
            .replace("\n", " ")
            .replace("\r", " ")
        )

    lines = ["# AiDefine  /  " + name(r) + " · " + r["as_of"]]
    for i, g in enumerate(r["groups"]):
        label, badges, sections = blocks(r, i)
        lines += [
            "",
            "## "
            + plain(label)
            + " · "
            + plain(provenance(g["totals"], r["language"] == "it")),
            "",
            plain(g["decision"]["decision"]),
            "",
            " · ".join("**" + a + "** " + plain(b) for a, b in badges),
        ]
        for a, b in sections:
            lines += ["", "### " + a, "", plain(b)]
    return "\n".join(lines) + "\n"


CSS = """*{box-sizing:border-box}body{margin:0;background:#050914;color:#f5f8ff;font:16px/1.53 system-ui,sans-serif}
article{max-width:1080px;padding:4vw;margin:auto}header,footer{display:flex;justify-content:space-between;align-items:center;color:#a8beda;gap:12px;flex-wrap:wrap}
b{color:#65acff}strong{font-size:21px}h1{font-size:clamp(26px,4vw,47px);line-height:1.13;letter-spacing:-.04em;margin:28px 0 12px}
h2{font-size:15px;letter-spacing:.02em;color:#9eb9e1;margin:0 0 7px}aside,section{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:21px 0}
section{grid-template-columns:repeat(2,1fr)}div{border:1px solid #203354;background:#0d182d;border-radius:17px;padding:18px;overflow-wrap:anywhere;min-width:0}
section div:first-child{grid-column:1/-1;background:#1047d1;font-size:21px;font-weight:600}section div:first-child h2{color:#fff}
section div:last-child{grid-column:1/-1}small{color:#bad3ff}meter{display:block;width:100%;height:14px;accent-color:#297dff}
@media(max-width:680px){section,aside{grid-template-columns:1fr 1fr}section div{grid-column:1/-1}div{padding:12px}strong{font-size:17px}}
@media print{article{break-after:page;padding:0}div{break-inside:avoid}body{font-size:11px;print-color-adjust:exact}}"""


def webpage(r):
    def esc(x):
        return html.escape(str(x), quote=True)

    s = [
        '<!doctype html><html lang="'
        + r["language"]
        + '"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>AiDefine · '
        + name(r)
        + "</title><style>"
        + CSS
        + "</style><body>"
    ]
    for i, g in enumerate(r["groups"]):
        label, badges, sections = blocks(r, i)
        s += [
            "<article><header><strong>Ai<b>Define</b></strong><span>ADS INTELLIGENCE　/　"
            + r["as_of"]
            + "</span></header><h1>"
            + esc(label)
            + "</h1><small>"
            + name(r)
            + " · "
            + esc(provenance(g["totals"], r["language"] == "it"))
            + " · "
            + r["mode"]
            + "</small><aside>"
        ]
        s += [
            "<div><h2>" + esc(a) + "</h2><strong>" + esc(b) + "</strong></div>"
            for a, b in badges
        ]
        s += ["</aside>"]
        s += ["<b>" + esc(g["decision"]["decision"]) + "</b>"]
        t = g["totals"]
        counts = [t.get(x) for x in ["impressions", "clicks", "conversions"]]
        if all(x is not None for x in counts) and max(counts) > 0:
            s += ["<div>"]
            for title, n in zip(
                ["Impression", "Clic", "Conversioni"]
                if r["language"] == "it"
                else ["Impressions", "Clicks", "Conversions"],
                counts,
                strict=True,
            ):
                s += [
                    "<small>"
                    + title
                    + " · "
                    + esc(n)
                    + '</small><meter aria-label="'
                    + title
                    + '" max="'
                    + str(max(counts))
                    + '" value="'
                    + str(n)
                    + '"></meter>'
                ]
            s += ["</div>"]
        s += (
            ["<section>"]
            + [
                "<div><h2>" + str(j).zfill(2) + "　" + esc(a) + "</h2>" + esc(b) + "</div>"
                for j, (a, b) in enumerate(sections, 1)
            ]
            + [
                "</section><footer>AiDefine Ads Intelligence <b>"
                + str(i + 1)
                + " / "
                + str(len(r["groups"]))
                + "</b></footer></article>"
            ]
        )
    return "".join(s) + "</body></html>"


def spreadsheet(r):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = Workbook()
    ws = book.active
    ws.title = "AiDefine"
    for row in table(r):
        ws.append(row)
    for row in ws:
        ws.row_dimensions[row[0].row].height = 52
        for c in row:
            c.data_type = "s"
            c.font = Font(color="FFFFFF", bold=c.row == 1)
            c.fill = PatternFill(
                "solid",
                fgColor="175BFF" if c.row == 1 else ("0D182D" if c.row % 2 else "101F38"),
            )
            c.alignment = Alignment(wrap_text=True, vertical="center")
    for j, w in enumerate((35, 22, 32, 90), 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "C2"
    buf = io.BytesIO()
    book.save(buf)
    book.close()
    return buf.getvalue()


def pdf(r):
    from .pdf_report import render

    return render(r)


def export(r, out, formats):
    out = Path(out)
    if out.exists() or out.is_symlink():
        raise ValueError("Choose a new report directory")
    if not r.get("groups") or not r["validation"]["valid"]:
        raise ValueError("Validate first")

    def sheet():
        buf = io.StringIO(newline="")
        csv.writer(buf).writerows(table(r))
        return buf.getvalue().encode("utf-8-sig")

    emit = {
        "json": lambda: encode(r, indent=2).encode(),
        "md": lambda: markdown(r).encode(),
        "csv": sheet,
        "html": lambda: webpage(r).encode(),
        "xlsx": lambda: spreadsheet(r),
        "pdf": lambda: pdf(r),
    }
    if not formats or set(formats) - set(emit):
        raise ValueError("Unsupported report format")
    payload = {ext: emit[ext]() for ext in formats}
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for ext, raw in payload.items():
        with (out / ("report." + ext)).open("xb") as f:
            f.write(raw)
