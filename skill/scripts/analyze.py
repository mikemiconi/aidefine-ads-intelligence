"""Run from an extracted skill with bundled modules, including in Python isolated mode."""

import sys
from pathlib import Path

if sys.version_info < (3, 11):  # noqa: UP036 - users may launch this script with an older Python
    raise SystemExit("AiDefine Ads Intelligence requires Python 3.11 or newer.")
base = Path(__file__).resolve().parent
if not (base / "aidefine_ads" / "cli.py").is_file():
    raise SystemExit("Missing runtime. Extract the complete ads-decision.zip before running.")
sys.path.insert(0, str(base))
from aidefine_ads.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
