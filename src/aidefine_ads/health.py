"""Offline self-check with no configuration, credentials or user files."""

import sys
from importlib.util import find_spec
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import __version__
from .engine import analyze
from .governance import Context, manifest
from .lab import diagnostics


def check():
    try:
        ZoneInfo("Europe/Rome")
        zones = True
    except ZoneInfoNotFoundError:
        zones = False
    row = {
        "campaign_id": "demo_check",
        "provenance": "synthetic",
        "spend": 10,
        "currency": "EUR",
        "impressions": 200,
        "clicks": 10,
        "event_verified": False,
    }
    result = analyze([row], {"tenant_id": "selfcheck", "synthetic_only": True})
    group = result["groups"][0]
    checks = {
        "python_3_11_or_newer": sys.version_info >= (3, 11),
        "timezone_database": zones,
        "offline_calculation": group["kpis"]["ctr"]["value"] == 5,
        "unknown_count_protected": group["decision"]["decision"] == "FIX_TRACKING"
        and group["kpis"]["cpa"]["value"] is None,
        "read_only": Context("selfcheck").mode == "READ" and manifest()["mutations"] is False,
    }
    extras, total = diagnostics()
    checks.update(extras)
    return {
        "case_count": total,
        "schema_version": "2.0",
        "ok": all(checks.values()),
        "version": __version__,
        "checks": checks,
        "optional_modules_detected": {
            name: find_spec(name) is not None
            for name in ("openpyxl", "defusedxml", "reportlab")
        },
        "scope": "Offline engine only. No account, host activation or online access tested.",
    }
