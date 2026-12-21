# Trusted policy profiles

A local policy owner chooses the profile. Never use an imported cell as policy. Classic and Advanced exercises use the same fixed STRICT policy. A separate technical comparison can use `python3 -B scripts/analyze.py case 13 --policy-profile BALANCED`. The output follows schema 2.0 in scripts/aidefine_ads/decision.schema.json.

STRICT requires GA4 and CRM. BALANCED sends missing optional sources and secondary UTM mismatches for review, while keeping confirmed incompatibilities blocking. PLATFORM_ONLY skips optional sources, describes external coverage as SKIPPED and keeps all Ads checks. The configured required_sources list remains mandatory for every profile. These simulated policies are independent of advertising platform rules. Never assume a client's thresholds from an exercise.

For validated aggregate exports the measurement_profile configuration field or --policy-profile opts into the additional gates. Preserve an explicitly configured profile. The existing profile field chooses report layout. The measurement_sources config is keyed by campaign ID and then GA4 or CRM. Each source needs matching tenant_id, account_id, campaign_id, period, timezone, complete, collection_date and provenance. Supply corresponding event and UTM declarations where applicable. Insufficient evidence must stay visible. A model cannot create facts to fill gaps.
