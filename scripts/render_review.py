"""Build the Italian practice companion from the same verified Python rules as the CLI."""

import argparse
import base64
import html
import importlib.util
import itertools
import json
from decimal import Decimal
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parents[1]
SESSIONS = (("04", "classic"), ("15", "advanced"), ("02", "classic"), ("06", "classic"))


def load_engine(items):
    path = ROOT / "practice.py"
    spec = importlib.util.spec_from_file_location("workbook_practice", path)
    if spec is None or spec.loader is None or path.read_bytes() != items["practice.py"]:
        raise ValueError("Unverified practice module")
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    return engine


def exercise(engine, cid, mode):
    raw = engine.read_case(cid)
    analysis = engine.analyze_case(cid, "it")
    groups = engine.bank(cid, mode)
    weights = engine.WEIGHTS[mode]
    _, expected, cap = engine.marking_plan(analysis, groups)
    choices = engine.options("it", cid, mode)
    # A lookup by correct/incorrect mask avoids copying Python scoring into JavaScript.
    totals = {}
    for mask in itertools.product("01", repeat=len(groups)):
        totals["".join(mask)] = engine.score(mask, "1" * len(mask), weights)[0]
    key = {f: opts[expected[k]] for k, (f, opts) in groups.items()}
    parts = []
    for (letter, (field, options)), weight in zip(groups.items(), weights, strict=True):
        warnings = {}
        for code, choice in options.items():
            issues = engine.risk_fields({**key, field: choice}, cap)
            if field in issues:
                warnings[code] = [
                    issues[field],
                    engine.explain_risk(field, choice, cap, "it"),
                ]
        parts.append(
            {
                "letter": letter,
                "title": engine.HEADERS[field][0],
                "options": choices[letter],
                "expected": expected[letter],
                "warnings": warnings,
                "weight": weight,
            }
        )
    # The unabridged text is available for checking timestamps, sources and thresholds.
    text = engine.card(raw, "it", mode).split("\n\n", 1)[0]
    ads, sources, policy = raw["ads"], raw["sources"], raw["policy"]
    ga = sources["GA4"]
    crm = sources["CRM"]
    limits = (
        f"Almeno {policy['min_conversions']} iscrizioni attribuite, CPA fino a "
        f"{policy['target_cpa']} € e tetto di {policy['test_cap']} € per il test."
    )
    if "max_loss" in policy:
        limits += f" Perdita massima di {policy['max_loss']} € sullo stesso extra."
    event = analysis["platform_cpa"]
    budget = analysis["budget_eligibility"]
    if budget["authorized_extra_budget"] != "0.00":
        raise ValueError("Unexpected authorization")
    if not (
        ads["period"] == ga["period"] == crm["period"] == ["2027-01-01", "2027-01-08"]
        and ads["event_verified"]
        and ads["event_name"] == "registration_confirmed"
        and ads["attribution_window"] == "7d_click"
        and ga.get("attribution_window") in (None, "1d_click")
        and all(row["timezone"] == "Europe/Rome" for row in (ads, crm))
        and ga["timezone"] in ("UTC", "Europe/Rome")
        and event["value"] is not None
        and ads["currency"] == "EUR"
    ):
        raise ValueError("Check workbook copy against the new fixture")
    periods = " · ".join(
        f"{name} 1–8 gennaio 2027 inclusi ({row['timezone']})"
        for name, row in (("Ads", ads), ("GA4", ga), ("CRM", crm))
    )
    windows = "Ads attribuisce all’ultimo clic entro 7 giorni."
    if ga.get("attribution_window"):
        windows += " GA4 considera l’ultimo clic entro 1 giorno."
    formula = (
        f"{ads['spend']} € / {ads['conversions']} iscrizioni attribuite = "
        f"{event['value'].removesuffix('.00')} € per iscrizione. "
        f"I {crm['registrations']} iscritti con tag nel CRM non provano l’attribuzione Ads."
    )
    if cap:
        action = (
            f"Ti propongo un test da {cap} €. Aspetto la tua approvazione. "
            "All’avvio verificherò che una conferma compaia una volta sola in Ads. "
            f"Controllerò il CPA. Fermerò il test manualmente a {cap} € "
            "o prima, se si interrompe la misurazione o cambiano le condizioni."
        )
    else:
        reason = {
            "TIMEZONE_MISMATCH": "Solo GA4 usa UTC. Chiedo un report con gli stessi orari di Ads e CRM.",
            "WINDOW_MISMATCH": "Ads considera 7 giorni dal clic e GA4 uno solo. Chiedo due report con la stessa finestra.",
        }[analysis["reason"]]
        action = f"Aspetterei ad aumentare il budget. {reason} Ti aggiorno dopo il confronto."
    if "max_loss" in policy:
        action += " Il limite di perdita è più basso del tetto del test."
    return {
        "id": cid,
        "mode": mode.capitalize(),
        "groups": parts,
        "totals": totals,
        "request": policy["test_cap"],
        "limits": limits,
        "periods": periods,
        "windows": windows,
        "raw": text,
        "formula": formula,
        "next": action,
        "cap": cap,
        "authorized": int(Decimal(budget["authorized_extra_budget"])),
        "metrics": [
            ["Spesa Ads", f"{ads['spend']} €"],
            ["Iscrizioni attribuite", str(ads["conversions"])],
            ["Iscritti con tag CRM", str(crm["registrations"])],
            ["Sessioni GA4", str(ga["sessions"])],
        ],
    }


def render(items, *, standalone=False):
    engine = load_engine(items)
    data = [exercise(engine, cid, mode) for cid, mode in SESSIONS]

    def asset(name, mime):
        if not standalone:
            return "assets/" + name
        encoded = base64.b64encode(items["website/assets/" + name]).decode("ascii")
        return f"data:{mime};base64,{encoded}"

    replacements = {
        "STYLE": items["workbook/review.css"].decode(),
        "SCRIPT": items["workbook/review.js"].decode(),
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
        "VERSION": build.VERSION,
        "LOGO": asset("aidefine.svg", "image/svg+xml"),
        "PLANET": asset("Growth_Systems.webp", "image/webp"),
        "FONT": asset("montserrat.woff2", "font/woff2"),
        "NOTICE": html.escape(items["website/assets/OFL.txt"].decode()),
    }
    out = items["workbook/review.html"].decode()
    for name, value in replacements.items():
        out = out.replace("@@" + name + "@@", value)
    if "@@" in out:
        raise ValueError("Incomplete workbook")
    return out.encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    target = parser.parse_args().destination
    doc = render(build.verified(), standalone=True)
    with target.open("xb") as file:
        file.write(doc)
