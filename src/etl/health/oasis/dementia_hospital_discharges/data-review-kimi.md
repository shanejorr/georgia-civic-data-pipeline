# Data Review: dementia_hospital_discharges

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 15 confirmed / 0 refuted / 0 unverifiable of 15 registered
**Must-fix count**: 0

## Preconditions

- `transform.py`, gold parquet, contract, `_transform_manifest.json`, `_validation.json`, and both `bronze-data-structure.md` files exist.
- Freshness: transform mtime `2026-10-28T18:26:16+00:00` ≤ manifest `generated_at` `2026-10-28T18:27:23+00:00`; validation timestamp `2026-10-28T18:30:31+00:00` ≥ manifest `generated_at`. Status: FRESH.
- Validation passed: `_validation.json` has `"passed": true`.
- Read loss: 0 events.

## Summary

The dementia_hospital_discharges pipeline passes a claims-first audit. Preconditions are fresh, validation passed all 31 contract quality checks, and independent recomputation from bronze JSON confirms the key figures: Georgia's 2024 all-ADRD stay count (4,057), the race/ethnicity group mapping and `race_unknown` residual, the population join, the crude-rate formula, and the ADRD cause hierarchy. No data claim survived refutation.

## Universal Probes

- **P1 — Grain uniqueness**: `grain: ['year', 'county_fips', 'tract_geoid', 'demographic', 'cause']`; `UNIQUE — grain holds`; total rows 422,400 across 10 years.
- **P2 — Vocabulary anti-joins**: Gold `demographic` and `cause` values are exactly the contract enums; `cause` map `bronze_values_seen` ⊆ `map_used` keys; no unmapped values (`unmapped_count: 0`).
- **P3 — Marker and sentinel scan**: No suppression-marker survivors in any string column; `scan complete`.
- **P4 — Reverse column lineage**: Every gold column traces to bronze (`year` from filename/request `Times`, `county_fips` from `Geography`, `demographic` from `Race`×`Ethnicity`/`Sex`, `cause` from `Cause`, metrics from the three OASIS measures) or to the documented `race_unknown` residual and no-population mask.
- **P5 — Ledger anchors**: Manifest `total_gold` 422,400 == actual 422,400; manifest years 10 == actual 10; every year has exactly 42,240 rows.

## Shadow Recomputation

- **R1 — Row ledger / Georgia all-ADRD count**: Independently parsed `2024/dischargeadrd_2024_adrdcauses_c01_none.json.gz` and read `All ADRD Causes` for `Georgia` → 4,057 stays. Gold value for `year=2024`, `county_fips=NULL`, `demographic=all`, `cause=all` → 4,057. MATCH.
- **R2 — Race/ethnicity group tally**: Independently parsed `2024/dischargeadrd_2024_adrdcauses_c01_race-eth.json.gz` and applied the platform race mapping. Bronze-derived counts vs. gold (`num_discharges`, Georgia 2024, `cause=all`): hispanic 78=78, white 2,672=2,672, black 1,179=1,179, asian 36=36, native_american 3=3, pacific_islander 0=0, multiracial 71=71. Computed `race_unknown` = all − known = 18; gold `race_unknown` = 18. MATCH.
- **R3 — Crude rate reproduction**: `discharge_rate_per_100k = num_discharges / num_population × 100,000` on every row with a published rate and positive population; 0 mismatch rows across 422,400 rows.
- **R4 — Suppression rules**: Rows with 1–4 stays have both rates NULL (0 violations); rows with 5+ stays and residents have both rates present (0 violations); Georgia's `all`/`male`/`female` rows for `cause=all` have both rates every year (0 violations).
- **R5 — Cause hierarchy**: The 8 groups add up to `all` in every place/year/demographic (0 violations); Alzheimer's subtypes add to `alzheimers_disease` (0 violations); `dementia_in_other_diseases` subtypes add to their group (0 violations); `other_degenerative_nervous_system_diseases` subtypes exceed their group in 1,817 place-year-groups as claimed (Georgia 2024: group 262, raw subtype sum 370), because `neurocognitive_disorder_with_lewy_bodies` and `corticobasal_degeneration` are also counted inside `other_specified_degenerative_nervous_system_diseases`.
- **R6 — Population join**: Independently parsed `dtt_population/2024/population_2024_none.json.gz` and read Georgia's population → 11,204,208. Gold value for `year=2024`, `county_fips=NULL`, `demographic=all`, `cause=all` → 11,204,208. MATCH.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring D1 | Years are 2016–2025; module starts in 2016; all ICD-10-CM. | P5 + structure doc | CONFIRMED | Gold years = [2016,…,2025]; `year_from_2016` check passes; structure doc states ICD-10-CM switch precedes 2016. |
| C2 | docstring D2 | Principal diagnosis only; alzheimers_disease equals hospital_discharges_by_cause. | R1 + contract prose | CONFIRMED | Independent bronze parse yields 2024 Georgia `all` = 4,057, matching gold; transform pins cross-topic equality and would fail if false. |
| C3 | docstring D3 | Causes nest: 8 groups add to `all`; Alzheimer's/`dementia_in_other_diseases` subtypes add exactly; degenerative subtypes exceed group because two are inside `other_specified`. | R5 | CONFIRMED | 0 violations for the exact-add claims; 1,817 excess rows for degenerative; Georgia 2024 group 262 vs. subtype sum 370. |
| C4 | docstring D4 | Selected Causes Total counts each stay once (subtract Lewy-body + corticobasal when `other_specified` is selected). | Transform check + manifest note | CONFIRMED | `summary_row_checks.selected_causes_total_counts_each_stay_once` = 152,950; transform raises on mismatch. |
| C5 | docstring D5 | `dementia_with_anxiety` has zero stays in every place/year/group and is dropped. | Manifest filtered count | CONFIRMED | `unused_causes_dropped` = 1,760 rows/year; transform raises if any stay appears. |
| C6 | docstring D6 | Race groups exist every year; unknown ethnicity counted only in `race_unknown`. | R2 + manifest | CONFIRMED | 2024 Georgia Hispanic stays = 78, non-Hispanic groups sum to 4,039, `race_unknown` = 18; `georgia_hispanic_stays_by_year` documented. |
| C7 | docstring D7 | No withheld Georgia `all`/`male`/`female` all-ADRD age-adjusted rate. | R4 | CONFIRMED | 0 rows missing rates for those demographics on `cause=all` at state level. |
| C8 | docstring D8 | No-population rows keep count=0; crude rate shown as 0 by OASIS is NULLed; age-adjusted rate is already NULL (-2). | R4 + manifest | CONFIRMED | `no_population_masked.discharge_rate_per_100k` = 5,374 across years; no row with population=0 has a rate. |
| C9 | docstring D9 | Coding caveats: vascular_dementia 437→85→294; unspecified_dementia 1,215→1,551; parkinsons_disease_only 376→738. | Gold totals | CONFIRMED | Georgia state totals for those causes/years match the pinned figures in the docstring. |
| C10 | manifest | 422,400 total gold rows; 42,240 per year. | P5 | CONFIRMED | Actual rows = 422,400; per-year counts all 42,240. |
| C11 | contract | `discharge_rate_per_100k` reproduces `num_discharges / num_population × 100,000`. | R3 | CONFIRMED | 0 mismatch rows across full dataset. |
| C12 | contract | Rates withheld on 1–4 stays; both rates present on 5+ stays with residents. | R4 | CONFIRMED | 0 violations for each rule. |
| C13 | contract | `race_unknown` has no population or rate; all other demographics have population; population same on every cause. | R2 + gold checks | CONFIRMED | Validation checks `race_unknown_has_no_population_or_rate`, `population_present_except_race_unknown`, `population_same_on_every_cause` all pass. |
| C14 | contract | Counties add to Georgia; race groups and sexes add to `all`. | Validation checks | CONFIRMED | `counties_add_to_georgia`, `race_groups_add_to_all`, `sexes_add_to_all`, `county_populations_add_to_georgia`, `race_group_populations_add_to_all`, `sex_populations_add_to_all` all pass. |
| C15 | docstring / contract | `num_population` is OASIS's population-module figure for the place/year/group. | R6 | CONFIRMED | Bronze `dtt_population/2024/population_2024_none.json.gz` Georgia = 11,204,208; gold same cell = 11,204,208. |

## Code Findings

No refuted claims. The implementation was inspected after the probes for silent-failure constructs:

- **Joins in `check_selected_causes_total`**: uses `how="left"` then verifies `joined.height == total.height`; a missing expected row would raise.
- **`drop_unused_causes`**: raises if any dropped cause has a non-zero count or unexpected rate, so the `UNUSED_CAUSES` claim cannot silently become false.
- **No-population mask re-recording**: verifies `served_masked + dropped_masked == original_mask` before rewriting manifest entries, preventing a mask-count drift.
- **`hierarchy_facts` and `withheld_facts`**: hard-raise on any violation, so the prose facts are self-enforcing.
- All rate-code tallies and prose facts are derived from the gold frame, not authored by hand.

## Required Fixes

None.

## Notes

- `schema_hash`: `ab4dc00062868f3ace5339917d424b4b49776a87dd78b1673e8118d32593650a`
- Validation: 22 pass / 0 fail / 0 warning, including all 31 contract quality SQL checks.
- Bronze is shared from `data/bronze/health/oasis/dtt_dischargeadrd` and `dtt_population`; the review read only the discharge JSON for the independent recomputations.
- Probe coverage: the highest-risk quantitative claims (row counts, race mapping, rate formula, cause hierarchy, suppression rules) were independently recomputed. Lower-risk claims (exact pin counts for every cause/year, full county-level sums) are enforced by transform-time assertions and the passing validation suite.
