"""One observation per reporting day, entity, breakdown, scope and outcome definition."""

import re
import unicodedata
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

IDS = ["tenant_id", "account_id", "campaign_id", "ad_group_id", "ad_id", "creative_id"]
DIMS = [
    "source_platform",
    "account_id",
    "campaign_id",
    "ad_group_id",
    "ad_id",
    "creative_id",
    "objective",
    "country",
    "industry",
    "device",
    "placement",
    "audience",
    "funnel_stage",
    "date",
    "timezone",
    "currency",
    "attribution_window",
    "attribution_model",
    "conversion_definition",
    "conversion_origin",
    "data_source",
    "provenance",
]
SCOPE = [
    "currency",
    "timezone",
    "attribution_window",
    "attribution_model",
    "conversion_definition",
    "conversion_origin",
    "provenance",
]
MEASURES = [
    "spend",
    "impressions",
    "reach",
    "frequency",
    "clicks",
    "link_clicks",
    "landing_page_views",
    "sessions",
    "engaged_sessions",
    "leads",
    "qualified_leads",
    "registrations",
    "purchases",
    "conversions",
    "conversion_value",
    "revenue",
    "video_views",
    "video_starts",
    "video_completions",
    "video_completion_rate",
    "new_customers",
    "marketing_spend",
    "acquisition_spend",
    "ltv",
    "variable_costs",
    "budget",
    "elapsed_fraction",
    "crm_conversions",
    "duplicate_conversions",
]
TEXT = [
    "campaign_name",
    "collection_timestamp",
    "data_quality_status",
    "event_name",
    "utm_source",
    "utm_campaign",
    "reporting_status",
    "concept",
    "headline",
    "ad_copy",
    "cta",
    "creative_format",
    "offer",
    "hook",
    "audience_fit",
    "media_metadata",
    "description",
    "value_proposition",
    "clarity",
]
FLAGS = [
    "event_verified",
    "dedup_verified",
    "server_verified",
    "pixel_verified",
    "consent_gap",
    "ga4_event_verified",
]
FIELDS = set(IDS + DIMS + MEASURES + TEXT + FLAGS)
ORIGINS = {"platform", "crm", "analytics", "backend", "business"}
KINDS = {
    "observational",
    "public_benchmark",
    "anonymized_client",
    "synthetic",
    "model_generated",
    "unclassified",
}
MONEY = [
    "spend",
    "conversion_value",
    "revenue",
    "marketing_spend",
    "acquisition_spend",
    "ltv",
    "variable_costs",
    "budget",
]
NULL = {"", "-", "—", "–", "null", "n/a", "nd", "n.d.", "none", "nan", "(not set)"}


def key(s):
    v = unicodedata.normalize("NFKD", str(s).strip()).encode("ascii", "ignore").decode()
    return re.sub("[^a-z0-9]+", "_", v.lower()).strip("_")


ALIAS = {key(x): x for x in FIELDS}
for dest, names in {
    "campaign_id": "id campagna|id della campagna|campaignid|campaign id",
    "campaign_name": "campagna|nome campagna|nome della campagna|campaign|campaignname",
    "account_id": "id account|id account pubblicitario|customer id|advertiser id",
    "source_platform": "piattaforma|platform|channel|canale|sorgente",
    "ad_id": "id inserzione|id annuncio|adid",
    "creative_id": "id creativita|creativita",
    "ad_group_id": "id gruppo di inserzioni|adgroup id|ad set id|id gruppo di annunci",
    "spend": "spesa|costo|costi|importo speso|importo speso eur|amount spent eur|cost|amount spent|ad spend|spesa eur|spend eur|cost eur|spend usd|amount spent usd",
    "impressions": "impression|visualizzazioni annunci|impressioni|impr",
    "reach": "copertura",
    "frequency": "frequenza",
    "clicks": "clic|click|clic tutti|clicks all|clic totali",
    "link_clicks": "clic sul link|clic sui link",
    "landing_page_views": "visualizzazioni pagina di destinazione",
    "sessions": "sessioni",
    "engaged_sessions": "sessioni con coinvolgimento",
    "conversions": "conversioni|conv|conversioni attribuite|attributed conversions",
    "leads": "contatti|lead",
    "qualified_leads": "lead qualificati|contatti qualificati",
    "registrations": "iscrizioni|registrazioni",
    "purchases": "acquisti",
    "conversion_value": "valore conversioni|valore di conversione|conversion value|conv value",
    "revenue": "ricavi|fatturato|entrate|vendite totali",
    "video_views": "visualizzazioni video",
    "video_completion_rate": "tasso completamento video",
    "date": "data|day|giorno|stat time day|reporting date",
    "timezone": "fuso orario|time zone|tz",
    "currency": "valuta|codice valuta|currency code|account currency",
    "event_verified": "evento verificato|tracking verified",
    "event_name": "nome evento|evento",
    "conversion_definition": "definizione conversione|tipo conversione|conversion action",
    "conversion_origin": "origine conversioni|origine conversione",
    "attribution_model": "modello di attribuzione|modello attribuzione",
    "attribution_window": "finestra di attribuzione|finestra attribuzione|attribution setting",
    "device": "dispositivo",
    "industry": "settore",
    "funnel_stage": "fase funnel",
    "placement": "posizionamento",
    "audience": "pubblico",
    "country": "paese|nazione",
    "objective": "obiettivo",
    "data_source": "fonte dati",
    "collection_timestamp": "data estrazione",
    "provenance": "provenienza",
    "concept": "concetto creativo",
    "headline": "titolo",
    "ad_copy": "testo annuncio",
    "budget": "budget pianificato",
    "crm_conversions": "conversioni crm",
    "new_customers": "nuovi clienti",
    "variable_costs": "costi variabili",
    "marketing_spend": "spesa marketing",
    "acquisition_spend": "costo acquisizione totale",
}.items():
    for alias in names.split("|"):
        ALIAS[key(alias)] = dest


def missing(v):
    return v is None or str(v).strip().lower() in NULL


def number(v, locale="auto"):
    if isinstance(v, bool):
        raise ValueError("Boolean is not a number")
    if isinstance(v, Decimal) and (
        not v.is_finite() or abs(v.adjusted()) > 35 or len(v.as_tuple().digits) > 35
    ):
        raise ValueError("Invalid precision")
    s = (
        (format(v, "f") if isinstance(v, Decimal) else str(v))
        .strip()
        .replace("\u00a0", "")
        .replace("\u202f", "")
        .replace(" ", "")
    )
    s = re.sub(r"(?i)^(EUR|USD|GBP|€|£|\$)|(EUR|USD|GBP|€|£|\$)$", "", s)
    if not re.fullmatch(r"[+]?\d+(?:[.,]\d+)*", s) or len(s) > 35:
        raise ValueError("Invalid nonnegative number")
    if isinstance(v, str) and ("," in s or "." in s):
        if "," in s and "." in s:
            decimal = "," if s.rfind(",") > s.rfind(".") else "."
        elif locale in ("it", "en"):
            decimal = "," if locale == "it" else "."
        else:
            sep = "," if "," in s else "."
            if s.count(sep) == 1 and len(s.split(sep)[1]) == 3 and s.split(sep)[0] != "0":
                raise ValueError("Ambiguous thousands separator, supply locale it or en")
            decimal = ("," if sep == "." else ".") if s.count(sep) > 1 else sep
        group = "." if decimal == "," else ","
        parts = s.split(decimal)
        if len(parts) > 2 or (len(parts) > 1 and group in parts[1]):
            raise ValueError("Bad separators")
        if group in parts[0] and not re.fullmatch(r"[+]?\d{1,3}([.,]\d{3})+", parts[0]):
            raise ValueError("Bad grouping")
        s = s.replace(group, "").replace(decimal, ".")
    try:
        n = Decimal(s)
    except InvalidOperation as e:
        raise ValueError("Invalid number") from e
    if not n.is_finite() or n < 0 or n > Decimal("1e16"):
        raise ValueError("Number out of range")
    return n


def day(v, locale="auto", zone=None):
    if isinstance(v, date) and not isinstance(v, datetime):
        return v.isoformat()
    raw = str(v).strip()
    if "T" in raw or " " in raw:
        t = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if not t.tzinfo or not zone:
            raise ValueError("Timestamp requires offset and destination timezone")
        return t.astimezone(ZoneInfo(zone)).date().isoformat()
    if re.match(r"\d{4}[-/]", raw) or re.fullmatch(r"\d{8}", raw):
        return (
            datetime.strptime(
                raw.replace("/", "-"),
                "%Y-%m-%d" if "-" in raw or "/" in raw else "%Y%m%d",
            )
            .date()
            .isoformat()
        )
    a, b, y = map(int, re.split(r"[./-]", raw))
    if locale == "auto" and a <= 12 and b <= 12 and a != b:
        raise ValueError("Ambiguous date, choose locale")
    if locale == "en" or (locale == "auto" and b > 12):
        a, b = b, a
    if y < 1000:
        raise ValueError("Use a four digit year")
    return date(y, b, a).isoformat()


def field(k, v, locale="auto", zone=None):
    if missing(v):
        return None
    if isinstance(v, (list, dict)) or len(str(v)) > 2000:
        raise ValueError("Expected bounded scalar")
    t = str(v).strip()
    if k in MEASURES:
        pct = t.endswith("%")
        if pct and k not in ("elapsed_fraction", "video_completion_rate"):
            raise ValueError("Unexpected percentage")
        n = number(t[:-1] if pct else v, locale)
        if pct:
            n /= 100
        if k in ("elapsed_fraction", "video_completion_rate") and n > 1:
            raise ValueError("Ratio exceeds 1")
        return n
    if k in FLAGS:
        if key(v) in ("true", "yes", "si", "vero", "1"):
            return True
        if key(v) in ("false", "no", "falso", "0"):
            return False
        raise ValueError("Invalid verification flag")
    if k == "date":
        return day(t, locale, zone)
    if k == "timezone":
        try:
            ZoneInfo(t)
        except (ValueError, ZoneInfoNotFoundError):
            raise ValueError("Expected IANA timezone") from None
    if k == "collection_timestamp":
        dt = datetime.fromisoformat(t.replace("Z", "+00:00"))
        if not dt.tzinfo:
            raise ValueError("Collection timestamp requires an offset")
        return dt.astimezone(UTC).isoformat()
    if k == "currency":
        if not re.fullmatch("[A-Za-z]{3}", t):
            raise ValueError("Invalid currency code")
        return t.upper()
    if k in (
        "source_platform",
        "conversion_origin",
        "provenance",
        "country",
        "reporting_status",
    ):
        t = key(t)
        if not t:
            raise ValueError("Empty identifier")
        if k == "conversion_origin" and t not in ORIGINS:
            raise ValueError("Invalid conversion origin")
        if k == "provenance" and t not in KINDS:
            raise ValueError("Invalid provenance")
        if k == "source_platform":
            t = {
                "facebook": "meta",
                "meta_ads": "meta",
                "tiktok_ads": "tiktok",
                "chatgpt_ads": "chatgpt",
                "google": "google_ads",
            }.get(t, t)
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]|[^\s@]+@[^\s@]+\.[^\s@]+", t):
        raise ValueError("Sensitive or malformed text")
    return t


def mapping(headers, custom=None):
    m: dict = {}
    unmapped = []
    for h in headers:
        raw = str(h)
        col = key(h)
        if col in {
            "email",
            "e_mail",
            "phone",
            "telefono",
            "nome_cognome",
            "full_name",
            "customer_email",
            "ip_address",
            "user_id",
            "client_id",
            "gclid",
            "fbclid",
            "password",
            "access_token",
            "api_key",
        }:
            raise ValueError("Remove personal identifiers and secrets before import")
        dest = (custom or {}).get(raw, ALIAS.get(col))
        if col.startswith("x_"):
            dest = col
        if not dest:
            unmapped.append(raw)
            continue
        if dest not in FIELDS and not dest.startswith("x_"):
            raise ValueError("Invalid mapping target")
        if dest in m.values():
            raise ValueError("Duplicate column mapping: " + dest)
        m[raw] = dest
    return m, unmapped
