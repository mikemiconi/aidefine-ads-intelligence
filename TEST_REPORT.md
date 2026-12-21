# Offline test report · AiDefine Ads Intelligence 0.2.0

21 December 2026 · synthetic exercises and local regression checks

| Test | Result |
|---|---|
| Baseline 0.1.1rc2 | 71 tests passed before changes |
| Python 3.12.16 with optional formats | 91 passed |
| Python 3.15.2 without optional libraries | 89 passed, 2 optional format tests skipped |
| Classic, Advanced, Italian, English | All 16 cases tested in 64 combinations, including complete, incomplete, ungraded and deliberately incorrect answers |
| Critical errors | 80/100 with unauthorized execution and 90/100 with an excessive proposal both flagged as unsafe |
| JSON Schema draft 7 | 96 outputs validated using local Ajv 8.20.0. A positive authorization was rejected |
| Ruff and Mypy | 38 files checked for format and lint, 33 for types |
| Coverage.py with branches | 89.82% overall. 100% in measurement, reconciliation and rubric, 98.08% in export_measurement. [Detailed log](docs/test-output.txt) |

The expected economic outcomes are specified independently of the evaluated engine. The bilingual scoring suite exercises every single-option substitution in the 64 combinations and all 3,840 complete combinations for the first four Classic cases. A separate import-failure test exercises blind presentation. The worked examples are ungraded. The test corpus is open and synthetic. Neither training effectiveness nor financial improvement has been measured. No live advertising endpoint was tested.

[Results by case](docs/validation-matrix.md) · [Migration](docs/migration-v0.2.0.md) · [Scoring and safety](skill/references/budget-eligibility.md)

From the complete project with Python 3.11 or newer and local timezone data, set PYTHONPATH to src and run the following commands. The optional report formats require the documented dependencies.

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -I -B scripts/verify_lab.py
python3 -I -B scripts/verify_lab.py --markdown
python3 -I -B .agents/skills/ads-decision/scripts/analyze.py doctor
python3 -B scripts/build.py release-check --site
```
