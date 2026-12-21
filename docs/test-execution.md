# AiDefine Ads Intelligence · v0.2.0

See the [current test report](../TEST_REPORT.md), [results for 16 cases](validation-matrix.md) and [migration guide](migration-v0.2.0.md). The following record describes the earlier release only.

# Test execution · 21 December 2026

## Release candidate 0.1.1-rc.2

The lab runs on four fixed synthetic cases. The original CLI still computes the decision. Practice separates showing a card from grading five choices. Each correct group earns 20 points. A perfect score means agreement with those five answers on that case. No cutoff or human proficiency claim is implied.

### Automated checks

| Check | Observed outcome |
|---|---|
| Baseline | 62 existing tests passed before the changes |
| Complete suite, Python 3.12.16 | 71 passed with optional libraries, including 10 unchanged legacy tests |
| Standard library, Python 3.15.2 | 69 passed and 2 optional tests skipped out of 71 |
| Branch-aware Coverage.py | 1,588 of 1,766 statements and 711 of 862 branches. Combined 87.48%. Includes practice.py, field_lab.py and src/aidefine_ads |
| Static validation | Ruff format and check on 29 files. Mypy on 25 files |
| Rubric | All 3,840 possible complete submissions across four cases. Each response checked against an independent answer key. Duplicate, incomplete, unlisted and malformed input rejected before grading |
| Question phase | Isolated ZIP with the evaluator replaced by an import error still rendered all four cards. A mock also verifies that the question phase neither grades nor evaluates. The assisted example returns no score |
| Export | The three-campaign and 63-row synthetic demos ran in the optional environment. All six report formats generated. Reopened Excel sheets had no formulas. PDF reports had three pages and one page respectively |

### Interactive verification

The installed package was exercised with synthetic responses in read-only Codex sessions and a regular ChatGPT chat on one account. The installed skill was selected explicitly through **+** in ChatGPT. A temporary chat without a file did not have native access. Running the program from an attachment is a separate workflow. Host-specific optional libraries may differ. The chat UI exposes messages rather than a complete process log. Only the local script and observed Codex command traces establish when evaluation ran.

The intentionally wrong submission on the time-zone case earned 20/100. Only the source observation was correct. The lab kept the decision CPA unavailable and approved zero extra spend. The other cases distinguished an absent count, a measured zero and a proposal capped at €60 with human approval and manual stop conditions. Three synthetic analysis campaigns produced one proposal up to €20, a tracking check and a hold. The exercise ceiling and analysis ceiling belong to different policies.

For a reproducible check, start a clean session and ask for Test me 02. Verify that only the card is returned, with all five groups and a blank reply format. An ambiguous sentence should not be graded. Compare the subsequent five-choice submission with the CLI from the same package. Mark assisted examples and repeats separately. The source and solution CLI remain open for inspection, so this is a practice tool rather than a secure exam.

### Prior release checks retained for context

The original site, workbooks, legacy CLI and connector evidence below were checked for rc.1. They do not establish additional account access for rc.2.

| Check | Observed outcome |
|---|---|
| Scenario corpus | 36 synthetic campaigns over six channels and six sectors. Separate 63-day series. All 12 decision codes exercised |
| Public-data checks | 139 benchmark rows verified, five medians curated. 500 UCI post summaries verified, first five used. First frequency 5091 / 2752. All five are ineligible for a budget decision |
| Skill | Frontmatter validator passed. Extracted in a clean directory, no PYTHONPATH. Legacy CLI and all six new report formats executed. Codex app-server skills/list found one enabled ads-decision at the temporary project root and none in an empty control |
| Reports | Italian three-page PDF and English one-page PDF rendered and inspected. Excel reopened without formulas. JSON, HTML, Markdown and CSV generated |
| Legacy preservation | Byte comparisons of the CLI, fixture files and original tests passed after implementation. Prepared source checksums all matched again |

The executable entry stub is run by separate subprocess smoke tests and is outside the in-process coverage run. Remaining uncovered regions include unusual malformed files, optional backend failures, report overflow and fallback paths. Coverage is not a security guarantee.

## Failures discovered and resolved

During development a syntax issue in a currency check, a public sample serialization error, and a missing provider reporting-status key stopped early checks. Fixes were retested. Public post aggregates initially prompted a tracking repair despite lacking any ad campaign context. A regression now requires insufficient data in that situation. Static checks also flagged typing, closure capture, None comparisons, import order and style issues. The final lint, types and suite runs pass. The English PDF was reformatted to avoid an isolated final section.

## Behavioral evidence and scope

An independent isolated run used a previously unseen synthetic CSV with 210 EUR spent, 146 clicks, 88 sessions and 18 CRM outcomes. The goal was registration and the supplied event was page_view. The evaluator was given the user question and local skill, without an answer key. It ran validation and analysis, returned FIX_TRACKING, recommended no extra money and proposed a controlled test event. This was an instructed execution. Codex discovery was verified separately. Neither proves automatic skill selection, a full model A/B, a real media buyer improvement or a successful ChatGPT installation. A nested directory without a Git boundary did not discover the skill in the probe. Open the project root.

Seven reporting plans were tested on local synthetic responses. No OAuth, remote data store, active ad account, external action, spend, publication or video processing. The optional campaign-tracking-qa dependency was unavailable. No PostgreSQL migration was applied.

## Reproduction from the project root

Use [optional setup](installation.md) for all formats, then run in that environment.

```sh
export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1
python -m unittest discover -s tests -v
ruff format --check practice.py tests/test_practice.py src scripts skill/scripts tests/test_intelligence.py tests/test_connectors.py tests/test_release.py
ruff check practice.py tests/test_practice.py src scripts skill/scripts tests/test_intelligence.py tests/test_connectors.py tests/test_release.py
mypy src scripts practice.py skill/scripts/analyze.py
python -m coverage run --branch --source=src/aidefine_ads,field_lab,practice -m unittest discover -s tests -v
python -m coverage report -m
for fixture in fixtures/*.json; do python -B field_lab.py "$fixture" | head -n 1; done
```

Local developer logs are excluded from the distributable project. See [coverage and case names](test-output.txt).
