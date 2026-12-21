# Test execution · 21 December 2026

## Release candidate 0.1.1-rc.1

Two separate temporary read-only Codex CLI 0.147.0 sessions used a clean installation of the standalone package. The first-install request ran doctor, validation and analysis. The engine found a capped proposal of €20 for Atlante, a tracking check for Salice and a hold for Vela. Authorized extra spend was €0 throughout. A second session using just `$ads-decision start` read the project's SKILL.md and its lab instructions, ran doctor and offered both lesson modes. No real ad account was involved.

The static preview was checked in Chromium at 320, 375, 390, 430, 768, 920, 1100, 1360 and 1440 pixels in each language. Checks included keyboard answers, incorrect feedback, restarting, local-only asset requests and both ZIP downloads. The downloaded files matched their build counterparts byte for byte. A fresh local Python installation using the optional packages produced all six formats. No claim is made for native Safari or an upload in ChatGPT.

## Results

| Check | Observed outcome |
|---|---|
| Original and prepared Field Lab before changes | 10/10 passed in each. Four CLI outcomes per tree. All 23 prepared-file digests matched |
| New complete suite, Python 3.12.16 | 62 passed, 0 failed, 0 skipped. Includes 10 unchanged legacy tests |
| Standard-library environment, Python 3.15.2 | 60 passed, 0 failed, 2 optional tests skipped out of 62 |
| Branch-aware Coverage.py 7.18.0 | 1,488 of 1,663 executable statements and 684 of 832 branches. Combined 87.05%. Includes field_lab.py and src/aidefine_ads, excludes build tools and tests |
| Static validation | Ruff format and check on 27 new files. Mypy on 23 source and utility files with untyped function bodies checked |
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
ruff format --check src scripts skill/scripts tests/test_intelligence.py tests/test_connectors.py tests/test_release.py
ruff check src scripts skill/scripts tests/test_intelligence.py tests/test_connectors.py tests/test_release.py
mypy src scripts
python -m coverage run --branch --source=src/aidefine_ads,field_lab -m unittest discover -s tests -v
python -m coverage report -m
for fixture in fixtures/*.json; do python -B field_lab.py "$fixture" | head -n 1; done
```

Local developer logs are excluded from the distributable project. See [coverage and case names](test-output.txt).
