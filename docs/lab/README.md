# AiDefine Ads Field Lab

**Practice your first ChatGPT Ads budget decision.** A free lab for media buyers by AiDefine, developed in Italy. All campaigns are fictional. You can finish the first exercise here without an account, a download or a book purchase.

[Italiano](README.it.md) · [Eight practice cases](../../workbook/cases.en.md) · [Printable workbook](../../workbook/chatgpt-ads.en.pdf) · [Book companion](#the-book)

## Would you approve another €60?

A client spent **€240** promoting an event. The campaign tag appears on 18 confirmed registrations. The client asks for another €60 today.

| What you can see | Report |
|---|---:|
| Ad clicks | 146 |
| GA4 sessions | 88 |
| Confirmed registrations with the campaign tag | 18 |
| Event configured in the ads report | Page view only |
| Registrations attributed to the ads | — |

Take a minute. Write three lines for the client. **How much extra would you approve? Which fact decides it? What would you check first?**

<details>
<summary><strong>Reveal the decision and the evidence</strong></summary>

**€0 extra today. Verify measurement first.** The ads report measures page views. The dash leaves the attributed registration count unknown. The 18 registrations in the backend cannot supply that count. Dividing €240 by 18 would answer a different question.

Before revisiting the budget, ask the measurement owner to follow one test registration from form confirmation to event receipt. Check that it appears once and that the report is counting confirmed registrations for the right campaign and dates. Then retrieve the attributed total.

**What if the report showed 0?** With the right event verified throughout the period and aligned reports, that would be a measured zero. Hold the increase and inspect the registration journey. Neither case gives a usable cost per attributed registration.

[Inspect the synthetic input](../../fixtures/measurement_missing.json) · [Compare all four measurement cases](../../docs/offline.md)

</details>

## Try one change at a time

**Five minutes with Olmo** · [Open the guided exercise](../../workbook/cases.en.md#olmo) or use pages 1–2 of the workbook. Spend one minute reading, two deciding, one checking the answer and one rewriting your reply to the client.

Then try the four pairs. Before opening the answers, ask **“If this check went as well as possible, could I approve the test?”**

| Pair | Only one detail changes |
|---|---|
| Salice | The maximum cost per eligible registration falls by €1. |
| Indaco | The last registration code repeats. |
| Vela | One click moves back by one minute. |
| Quarzo | The minimum number of eligible registrations drops by one. |

- **On paper** · [English PDF](../../workbook/chatgpt-ads.en.pdf) or [PDF in italiano](../../workbook/chatgpt-ads.it.pdf). The solutions start on page 5.
- **On GitHub** · [Read the cases and open each answer](../../workbook/cases.en.md). No software setup.
- **With GPT, optionally** · Make your own decision first. Copy [the full Salice 1A example](../../prompts/salice.en.txt) into a fresh conversation, or fill in the two sections of the [reusable prompt](../../prompts/template.en.txt). Use only invented data. Check the reply against the answer key.
- **With Python or Codex, optionally** · [Run four separate measurement examples](../../docs/offline.md). The offline Python checker uses aggregate counts. The eight workbook decisions use individual evidence and have their own answer key.

## The book

This is a practice companion to Michele Miconi’s Italian book [*ChatGPT Ads — Dalle conversazioni ai clienti*](https://www.amazon.it/dp/B0HKJSNCQY). Pair Indaco and Quarzo with chapter 15 on measurement, Salice with chapter 16 on KPIs, and Vela with chapter 17 on reviewing a test. Use the final worksheet to write the next check, its owner and the time you will revisit the decision.

## Scope

AiDefine created these synthetic data for the December 2026 collection. The attribution windows, client rules and spending caps are fictional. They do not describe platform defaults or real advertiser results. Attribution alone cannot establish how many additional registrations the ads caused.

The workbook and the Python examples work offline. The English prompts are translations. We have not measured learning outcomes with human media buyers. Optional AI services have their own access requirements. This lab has no connection to an ad account and cannot change spend. AiDefine created it independently, without affiliation with or endorsement by OpenAI.

[Suggest a fictional case](../../CONTRIBUTING.md) · [Dependencies and credits](../../docs/licences.md)
