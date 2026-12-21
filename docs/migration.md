# Audit and migration record

## Starting point

On 21 December 2026 both the original working lab and the prepared publication copy were inspected. The latter also included bilingual prompts, eight workbook exercises and print files, contribution instructions, dependency notes and the project skill. The workbook contains eight exercises arranged as four pairs. Both trees passed ten baseline tests and the four fixture commands before any implementation. All 23 checksums for the prepared package were checked. No Git root was detected, so the development boundary is a separate directory. No repository was initialized. No file in either starting tree was edited.

The historical script validates counts, two-decimal currency policy and scope alignment for Ads, GA4 and backend summaries. It distinguishes missing measurement from zero attributed registrations, uses a target CPA and volume floor and limits an eligible proposal to the fictional cap. Clicks, sessions and tagged backend counts remain separate. The original CLI has no direct upload, provider or persistent state dependency.

The old policy assumes one registration goal, one currency in minor units, one supplied reporting scope and a nested three-source fixture. It cannot safely infer attribution, per-ad changes or causal lift from arbitrary tabular exports. The workbook tests row-level reasoning and has its own answer key. Neither the workbook nor a successful CLI execution demonstrates learning by a human.

## Migration

1. Preserve the baseline files, original evaluation and tests byte for byte. The previous skill text is archived in [the lab documentation](lab/skill-v0.3.md). Lab READMEs were moved here and links adjusted in this copy.
2. Keep `field_lab.py` and the new package on different paths. Never reinterpret minor units as major units. Unknown nested lab data is rejected by the general importer. The skill routes the four packaged inputs explicitly.
3. Build the new skill with dependencies inside its own directory. Keep only one version of `ads-decision` in scope per project. The installed skill needs file access and Python to compute. In a restricted ChatGPT environment, use the local command instead.
4. Validate an authorized export before configuring a tenant policy. Run in READ and reconcile to an owner-provided report. Move to PREPARE only for a requested proposal. No campaign modification exists. A host must separately authorize optional storage and any future connected read.
5. Roll back by opening the original project in a clean session. No shared production data, credentials, migrations or system installation changed.

## Preserved fixtures

| Input | Legacy CLI verdict |
|---|---|
| measurement_mismatch | INVESTIGATE |
| measurement_missing | MEASURE FIRST |
| measurement_verified | BOUNDED TEST |
| measurement_zero | HOLD |

The new engine uses FIX_TRACKING for equivalent measurement gaps. It requires more context before supporting a budget increase. There is no automatic conversion from a workbook answer to an account action.
