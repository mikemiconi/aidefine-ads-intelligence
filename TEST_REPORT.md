# AiDefine Ads Intelligence 0.2.1 · ChatGPT Ads

27 December 2026 · Synthetic campaigns only

| Check | Observed result |
|---|---|
| Python 3.13.13 with optional formats | [110 tests passed](docs/test-output.txt) |
| Python 3.15.2 without optional libraries | 108 passed, two optional format tests skipped |
| Installed skill | 12 diagnostic checks passed |
| Classic and Advanced in Italian and English | All 16 cases passed the [64 combinations](docs/validation-matrix.md) |
| Deliberately unsafe answers | Unauthorized execution at 80/100 and an excessive proposal at 90/100 both raised critical flags. Corrections retained the first score. |
| Porto | Each omitted field blocked the first exam. A successful rewrite included the assisted label and the full reference. The next card matched an independent exam. |
| Quality checks | Ruff and mypy passed. The standalone skill passed the structural validator. |

## Guided exercise in Codex and ChatGPT

One seven-message walkthrough per client tested the installed skill. The sequence used Teach me 01, a skip request, a handoff missing the tracking failure stop, a second skip request, a complete rewrite, Test me 03 Classic and a predetermined correct submission. Both clients kept the exercise open, identified the missing stop, displayed the full assisted reference on success and waited for the separate test request. The reference required a single confirmed registration to appear exactly once in Ads, a €36 proposed maximum and €0 approved spending. Case 03 distinguished measured zero from missing data.

Codex loaded the skill from the extracted project. The existing personal ChatGPT installation was updated through its editor. The observed message and exam card matched the Python output. The interface reported version 0.2.1 and 12 successful diagnostic checks. No service-side execution logs were available. Installation support depends on the workspace.

These are functional checks. The final score used known correct answers. We have no measurements of human learning, retention or financial impact. No advertising endpoint or customer data was used.

## Reproduce the offline checks

Run from the extracted project root with Python 3.11 or later and local time zone data. Use a new directory for the build.

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -I -B scripts/verify_lab.py
python3 -I -B scripts/verify_lab.py --markdown
python3 -I -B .agents/skills/ads-decision/scripts/analyze.py doctor
python3 -B scripts/build.py release-check --site
```

[Porto walkthrough](docs/lab/handoff.md) · [Migration](docs/migration-v0.2.0.md) · [Scoring and safety](skill/references/budget-eligibility.md)
