# AiDefine Ads Intelligence

**Teach me** now ends with a required start and stop rehearsal. Write the operator instructions yourself, complete any correction and request **Test me** on an unseen case. A fresh chat can start directly with Test me. [Guide and review criteria](docs/lab/handoff.md).

**ChatGPT Ads · Free practice for media buyers · Codex, ChatGPT and Claude.ai**

**Version 0.2.1 · Public beta** · Open the [interactive workbook in Italian](https://mikemiconi.github.io/aidefine-ads-intelligence/quaderno.html) or create a local copy with `python3 -B scripts/render_review.py Quaderno-interattivo.html`. The workbook keeps the first result visible during assisted retries and identifies the choices behind each critical warning.

[Try four decisions](https://mikemiconi.github.io/aidefine-ads-intelligence/en.html) · [Download ads-decision.zip](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/ads-decision.zip) · [Full project](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/aidefine-ads-intelligence.zip) · [Release and checksums](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/tag/v0.2.1)

A client spent €240 and sees 18 registrations tagged in the CRM. Ads reports page views only. Would you authorize another €60? Try the case before opening the solution.

<details>
<summary>Check the decision</summary>

Hold the additional €60. The CRM tag is not an attributed registration. A missing count cannot establish a zero or a CPA. Confirm one registration reaches the correct event exactly once, then retrieve the attributed total for the same reporting period.

</details>

[Italiano](README.it.md) · [Installation](docs/installation.md) · [Capabilities](docs/capabilities.md) · [Test evidence](docs/test-execution.md)

Practice with the free [Ads Field Lab](docs/lab/README.md) and [workbook](workbook/chatgpt-ads.en.pdf), or review an authorized aggregate export. Python validates observations, calculates KPIs and applies explicit decision rules. The `ads-decision` skill explains the evidence, what could change the decision and what a person needs to approve. The exercises accompany Michele Miconi’s [Italian book on ChatGPT Ads](https://www.amazon.it/dp/B0HKJSNCQY).

## Choose how to start

1. **Browser.** The [interactive lesson](https://mikemiconi.github.io/aidefine-ads-intelligence/en.html) uses the four original Python verdicts. No ad account, uploads or sign-up.
2. **Codex.** Download [the skill ZIP](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/ads-decision.zip), extract the folder into `.agents/skills/` in a new project and open that project root. Type `$ads-decision start`. Choose **Teach me** or **Test me**.
3. **ChatGPT.** In a [workspace with skills enabled](docs/installation.md#chatgpt), open a regular chat, choose **+**, search for AiDefine and select **AiDefine Ads Intelligence**. Ask to start the lab and confirm the installed version with `doctor`.
4. **[Claude.ai in a browser](docs/installation.md#claudeai-in-a-browser).** Upload [ads-decision.zip](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/ads-decision.zip) under **Plugins → Add → Upload plugin**. In a new chat, send “Start the ads-decision skill in English.” Choose `Teach me 01` for guided practice.
5. **Python.** [Run the same decision rules locally](#run-locally).

The installed skill includes **16 synthetic cases**. Classic grades five choices worth 20 points each. Advanced grades seven dimensions. C asks for native Ads CPA. A critical budget error remains visible even with a high numeric score. Free text alone receives no grade. Teach me provides an ungraded demonstration.

[Migration guide](docs/migration-v0.2.0.md) · [Test report](TEST_REPORT.md) · [Matrix with solutions](docs/validation-matrix.md)

## Install with skills.sh for Codex

From a new project with Node.js, Git and Python 3.11+ available, run

```sh
npx skills add mikemiconi/aidefine-ads-intelligence --skill ads-decision -a codex
python3 -I -B .agents/skills/ads-decision/scripts/analyze.py doctor
```

Choose project scope. Open that folder in a fresh Codex session, select `$ads-decision` and ask for `Test me 04 Classic`. The offline check verifies the bundled engine. Getting a graded exercise in Codex checks the full path.

The [skills CLI](https://skills.sh/docs/faq) can report aggregate installation counts. Set `DISABLE_TELEMETRY=1` for the install command to opt out. The lab does not send exercise results.

## Run locally

Open the extracted project root in Codex and ask `$ads-decision start`. The development archive includes a built skill there. From source, generate it with [the builder](docs/installation.md). For direct use on macOS or Linux, start in this directory with Python 3.11+.

```sh
python3 -B field_lab.py fixtures/measurement_verified.json
export PYTHONPATH=src
python3 -B -m aidefine_ads doctor
python3 -B -m aidefine_ads validate data/synthetic/demo.json --config data/synthetic/policy.json
python3 -B -m aidefine_ads analyze data/synthetic/history.json --config data/synthetic/plan.json --out reports/first-run
python3 -B -m unittest discover -s tests -v
```

Open `reports/first-run/report.html`. See the [synthetic example](examples/en/report.html) and the [Italian decision examples](examples/it/report.pdf). For real files, use a separate tenant ID, verified policy and aggregate-only inputs outside this checkout. Never reuse demo settings with a real export. [Fields and analysis](docs/usage.md) · [Data catalog](data/catalog.json).

## Release boundary

Release 0.2.1 of Intelligence preserves Field Lab v0.3. File analysis and reports work locally. Provider request adapters have mock evidence only. No account is connected. READ is the default. PREPARE creates local proposals. WRITE, scheduled jobs and delivery are disabled. Attribution is not a measure of incremental impact. No evidence of human learning or profitability is claimed.

[Architecture](docs/architecture.md) · [Migration](docs/migration.md) · [Connectors](docs/connectors.md) · [Research](docs/research/research-log.md) · [Data](docs/datasets.md) · [Licenses](docs/licences.md) · [Roadmap](docs/roadmap.md) · [Changes](CHANGELOG.md). Independent AiDefine project. No endorsement by OpenAI or other platforms.

## License and feedback

The code and skill instructions use the [MIT License](LICENSE), including commercial reuse. [Scope and other rights](NOTICE.md) · [Security](SECURITY.md) · [Contribute a fictional case](CONTRIBUTING.md). Please keep private exports out of issues. See [the release process](docs/release.md) to reproduce the downloads.
