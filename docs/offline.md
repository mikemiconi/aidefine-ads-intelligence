# ChatGPT Ads · Check the measurement

[Home](../README.md) · [Italiano](offline.it.md) · [Eight workbook cases](../workbook/cases.en.md)

## Four reports, one question

Would you put another €60 into this fictional campaign? Each report shows €240 spent, 146 ad clicks, 88 GA4 sessions and 18 confirmed registrations carrying a campaign tag. Clicks and sessions count different things. A campaign tag tells you how the backend labelled a registration. You still need evidence of ad attribution.

The fictional client requires at least **10 attributed confirmed registrations** and **at most €25 per attributed registration**. A follow-up test requires human approval and has a **€60 ceiling**. The JSON files store euros in cents. Look at [A](../fixtures/measurement_missing.json), [B](../fixtures/measurement_zero.json), [C](../fixtures/measurement_verified.json) and [D](../fixtures/measurement_mismatch.json) before checking the results.

## Run locally

From the extracted project directory, use Python 3.9+ with its standard library. Run one command at a time. No account, network access, package installation or API key is needed for Python.

```sh
python3 field_lab.py fixtures/measurement_missing.json
python3 field_lab.py fixtures/measurement_zero.json
python3 field_lab.py fixtures/measurement_verified.json
python3 field_lab.py fixtures/measurement_mismatch.json
```

<details>
<summary>Compare your reasoning with the four results</summary>

| Report | Python result | Evidence and next step |
|---|---|---|
| A | MEASURE FIRST | Only `page_view` is configured. The attributed count is `null`. Confirm that one completed test registration produces exactly one `registration_confirmed` event, then retrieve the attributed count. No increase. |
| B | HOLD | The right event is verified with **0** attributed registrations. There is no denominator for CPA. Hold the increase and inspect the path from the landing page to confirmation. |
| C | BOUNDED TEST | **12** attributed registrations. €240 ÷ 12 = **€20**. Both limits pass. Seek human approval for up to €60 extra. Check event receipt at launch. Stop at the cap or if measurement fails. |
| D | INVESTIGATE | The raw count is 12, but GA4 uses UTC and the other reports use Europe/Rome. Align the reporting windows and request the reports again before comparing them. The program withholds CPA. |

</details>

## Check the program

```sh
python3 -m unittest discover -s tests -v
```

The [tests](../tests/test_field_lab.py) check the Python rules. The [program](../field_lab.py) compares campaign, dates, time zone and event. Its inputs are synthetic summaries. It cannot verify click windows or duplicate codes for individual registrations. Use the workbook for those. Attribution alone cannot establish incremental impact.

## Optional Codex exercise

Open the extracted folder as a project. If the [local skill](installation.md) is available, try the following request.

> $ads-decision Use only fixtures/measurement_missing.json. Run the local Python program. Give the decision, the evidence with the relevant fields, and the next action. Use only the CPA printed by the program, if available. Do not change files or use accounts, external tools or advertising services.

If the skill is unavailable, you can still run the commands above. Python applies the rules. Codex can help explain the result. The unit tests do not check skill activation or the quality of an AI explanation. The workbook and the four local checks work without Codex.
