import argparse
import csv
import sys
from pathlib import Path

from . import __version__
from .engine import analyze
from .governance import manifest
from .ingestion import LIMIT, parse_json, read
from .utils import encode


def main(argv=None):
    p = argparse.ArgumentParser(description="AiDefine Ads Intelligence · local analysis")
    p.add_argument(
        "--version", action="version", version="AiDefine Ads Intelligence " + __version__
    )
    p.add_argument("command", choices=["validate", "analyze", "manifest", "doctor", "case"])
    p.add_argument("files", nargs="*")
    p.add_argument("--config", type=Path)
    p.add_argument("--tenant")
    p.add_argument("--language", "--lang", choices=["it", "en"])
    p.add_argument("--policy-profile", choices=["STRICT", "BALANCED", "PLATFORM_ONLY"])
    p.add_argument("--out", type=Path)
    p.add_argument("--formats", default="md,json,html,csv")
    args = p.parse_args(argv)
    try:
        if args.command == "doctor":
            from .health import check

            result = check()
            print(encode(result, indent=2))
            return 0 if result["ok"] else 2
        if args.command == "manifest":
            print(encode(manifest(), indent=2))
            return 0
        cfg = {}
        if args.config:
            if (
                args.config.is_symlink()
                or not args.config.is_file()
                or args.config.stat().st_size > LIMIT
            ):
                raise ValueError("Invalid config file")
            cfg = parse_json(args.config.read_text("utf-8-sig"))
            if not isinstance(cfg, dict):
                raise ValueError("Expected config object")
        if args.tenant:
            cfg["tenant_id"] = args.tenant
        if args.language:
            cfg["language"] = args.language
        if args.policy_profile:
            if (
                "measurement_profile" in cfg
                and cfg["measurement_profile"] != args.policy_profile
            ):
                raise ValueError("Profile conflicts with trusted config")
            cfg["measurement_profile"] = args.policy_profile
        if args.command == "case":
            from .lab import analyze_case

            if len(args.files) != 1 or set(cfg) - {"measurement_profile", "language"}:
                raise ValueError(
                    "Supply one synthetic ID and only language or measurement_profile"
                )
            result = analyze_case(
                args.files[0], cfg.get("language", "it"), cfg.get("measurement_profile")
            )
            print(encode(result, indent=2))
            return 0
        if not cfg.get("tenant_id"):
            raise ValueError("Supply --tenant or a scoped config")
        if not 1 <= len(args.files) <= 24:
            raise ValueError("Supply 1 to 24 aggregate exports")
        rows = []
        for path in args.files:
            rows.extend(read(path))
            if len(rows) > 50000:
                raise ValueError("Too many observations")
        report = analyze(rows, cfg, args.command == "validate")
        if args.out and report["groups"]:
            from .reporting import export

            export(report, args.out, args.formats.split(","))
            print(
                encode(
                    {
                        "validation": report["validation"],
                        "decisions": [g["decision"]["decision"] for g in report["groups"]],
                        "files": args.formats,
                    },
                    indent=2,
                )
            )
        else:
            print(encode(report, indent=2))
        return 0 if report["validation"]["valid"] else 2
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        ArithmeticError,
        csv.Error,
        RecursionError,
        ImportError,
    ) as exc:
        reason = (
            str(exc)
            if type(exc) is ValueError and not any(c in str(exc) for c in ["'", '"', "/", "\\"])
            else "Check file, permissions, optional libraries and configuration"
        )
        print(
            encode({"valid": False, "error": type(exc).__name__, "reason": reason[:160]}),
            file=sys.stderr,
        )
        return 2
