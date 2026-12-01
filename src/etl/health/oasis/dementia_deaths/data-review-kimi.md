# Data Review: dementia_deaths

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS_JUDGMENT
**Claims**: 23 confirmed / 0 refuted / 1 unverifiable of 24 registered
**Must-fix count**: 0

## Summary

The dementia_deaths topic was built fresh today (manifest generated_at 2026-10-28T17:42:30, validation passed at 17:42:36). Independent recomputation from the shared bronze directories (`dtt_mortalityadrd` and `dtt_population`) confirms the gold row ledger, every pinned value, the race/sex/cause additive structure, crude-rate reproduction, suppression masking, and the cross-topic equality with `deaths_by_cause_detailed`. The only unverifiable claim is the ICD-10 code glosses in the contract's `cause` description, which the contract itself acknowledges are the project's reading because OASIS publishes no code list for this module.

## Universal Probes

- **P1 — Grain uniqueness**: `DUPLICATES: 0` for grain `(year, county_fips, tract_geoid, demographic, cause)`.
- **P2 — Vocabulary anti-joins**: `demographic gold⊄enum: []`, `cause gold⊄enum: []`, `demographic enum⊄gold: []`, `cause enum⊄gold: []`. The 9 unused causes appear in the manifest's `gold_values_produced` but not in gold rows and not in the contract enum.
- **P3 — Marker and sentinel scan**: No negative values in any metric column; no string markers survive in gold string columns.
- **P4 — Reverse column lineage**: Gold columns `['year', 'county_fips', 'tract_geoid', 'demographic', 'cause', 'age_adjusted_death_rate_per_100k', 'death_rate_per_100k', 'num_deaths', 'num_population']` all trace to bronze filename/request metadata (`year`), bronze row dimensions (`Geography`, `Race`, `Ethnicity`, `Sex`, `Cause`), bronze measures (`Deaths`, `Death Rate`, `Age-Adjusted Death Rate`), or the population module (`Population`). SES rows stay in bronze.
- **P5 — Ledger anchors**: Actual gold rows = `732160`; manifest `total_gold` = `732160`. Gold years = `[2000, ..., 2025]` (26 years); every year has exactly `28160` rows (`160 places × 11 demographics × 16 causes`).

## Shadow Recomputation

- **R1 — Row ledger**: Manifest per-year bronze `223790` = `4186 (none) + 86940 + 86940 + 28980 (race-eth batches) + 16744 (sex)`. Gold per year `28160` = `160 × 11 × 16`. Expansion factor `0.12583225345189686` matches.
- **R2 — Category tally**: No bronze `cause` or `demographic` value is unmapped. The 9 unused causes are read, mapped, and dropped after proving zero deaths everywhere.
- **R3 — Metric totals / pinned values**:
  - Georgia 2024 `all`/`all`: bronze `num_deaths=10815`, `death_rate_per_100k=96.526234`, `age_adjusted_death_rate_per_100k=89.421262`; gold identical.
  - Georgia 2000 `all`/`all`: bronze/gold `num_deaths=2537`, `death_rate_per_100k=30.836351`, `age_adjusted_death_rate_per_100k=43.146766`.
  - Fulton 2024 `all`/`all`: gold `num_deaths=871`, `age_adjusted_death_rate_per_100k=83.257657` (rounds to pin `83.3`).
  - Cobb 2024 `all`/`all`: gold `num_deaths=644`.
  - Crude-rate reproduction: `0` mismatches across all rows where population > 0.
- **R4 — Extremes reachability**: Georgia 2024 all ADRD `num_deaths=10815` matches the bronze maximum. Highest `age_adjusted_death_rate_per_100k=546.1581706` (county 13125, male, all, 2012, 5 deaths) is preserved as published.
- **R5 — Aggregate reconciliation**:
  - 7 cause groups sum to `all` exactly: `Groups != all: 0`.
  - Alzheimer's subtypes sum to `alzheimers_disease` outside 2009-2014: `0` mismatches; no subtype exceeds the group inside 2009-2014.
  - Race groups + `race_unknown` sum to `all` (Georgia 2024 all: `10815 = 10810 known + 5 race_unknown`).
  - Sexes add to `all` (male 4008 + female 6807 = 10815).
  - Counties add to Georgia (2024 all: state 10815 = counties sum 10815).
  - Cross-topic equality: `alzheimers_disease` rows match `deaths_by_cause_detailed` across all 45,760 place-year-demographic rows.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring / manifest | Years 2000-2025 are present and complete. | P5 | CONFIRMED | 26 years, 28,160 rows/year, no `year < 2000`. |
| C2 | docstring | Underlying-cause-only Alzheimer's matches the Mortality module. | R3/R5 cross-topic | CONFIRMED | `dementia_deaths` `alzheimers_disease` = `deaths_by_cause_detailed` `alzheimers_disease` on all 45,760 rows. |
| C3 | docstring / contract | 7 cause groups never overlap and sum to `all` exactly. | R5 | CONFIRMED | `Groups != all: 0`. |
| C4 | docstring | `Selected Causes Total` exists and equals the sum of selected listed causes. | manifest `summary_row_checks.selected_causes_total_equals_sum_of_listed_causes = 586040` | CONFIRMED | Count matches; helper check passed. |
| C5 | docstring / manifest | 9 unused causes have zero deaths in every place, year, group. | R4 bronze sample + gold check | CONFIRMED | Unused causes sum to 0 in decoded bronze; `0` unused rows in gold. |
| C6 | docstring / contract | Race × ethnicity maps to platform race groups + `race_unknown`; sexes map to `male`/`female`. | R3 race mapping | CONFIRMED | Gold `white`=8352 matches bronze `White/Not Hispanic`=8352; gold `hispanic`=211 matches bronze `All Races/Hispanic`=211; etc. |
| C7 | docstring / contract | Cell codes (`-5`, `-2`, etc.) become NULL in gold. | P3 + R3 suppression check | CONFIRMED | No negative values in gold; `1-4 deaths with non-null rate: 0`. |
| C8 | docstring / contract | Rates are NULL where population is 0. | R3 no-population check | CONFIRMED | `zero population rows with rate: 0`. |
| C9 | docstring | Dementia coding shift 2014-2016: `alzheimers_disease` rose, `unspecified_dementia` fell, `all` steady. | R3 | CONFIRMED | 2013: Alzheimer 2,042 / unspecified 4,225 / all 7,356 / aa 90.7; 2016: Alzheimer 4,017 / unspecified 2,354 / all 8,093 / aa 90.9. |
| C10 | docstring | `vascular_dementia` erratic before 2008. | R3 | CONFIRMED | Georgia counts: 2001=7, 2002-2004=0, 2005=48, 2006=207, 2007=73. |
| C11 | docstring | Alzheimer's subtypes: late_onset 44→806, unspecified 3,557→3,043 (2015→2025). | R3 | CONFIRMED | `alzheimers_disease_late_onset 2015=44, 2025=806`; `alzheimers_disease_unspecified 2015=3,557, 2025=3,043`. |
| C12 | manifest | Per-year bronze rows = 223,790; gold rows = 28,160. | P5/R1 | CONFIRMED | Actual gold rows 732,160 = 26 × 28,160; manifest totals match. |
| C13 | manifest | Filtered reasons account for all dropped bronze rows. | P5/R1 | CONFIRMED | Explicit filtered total 5,190,380 matches manifest; reasons documented. |
| C14 | manifest | `cause` and `demographic` categorical mappings have `unmapped_count = 0`. | P2/R2 | CONFIRMED | `bronze_values_seen ⊂ map_used.keys()` for both columns. |
| C15 | manifest | `num_deaths` is never NULL; `num_population` NULL only on `race_unknown`. | R3 | CONFIRMED | Gold `num_deaths` null count 0; `race_unknown with population or rate: 0`. |
| C16 | manifest / contract | `age_adjusted_death_rate_per_100k` is the key metric with no `metric_component`; `death_rate_per_100k` has `pooled_rates`. | contract properties | CONFIRMED | Contract `key_metric: age_adjusted_death_rate_per_100k`; `pooled_rates` declares `death_rate_per_100k = num_deaths / num_population`. |
| C17 | manifest / contract | `cause` is `non_additive`. | contract + R5 | CONFIRMED | Groups sum to all; subtypes do not exceed groups; never additive across causes. |
| C18 | contract | `zero_is_real: true`; suppressed rates become NULL. | P3/R3 | CONFIRMED | Counts of 0 preserved; rates NULL on 1-4 deaths and zero population. |
| C19 | contract | Georgia and county populations match the population module. | R3 population check | CONFIRMED | Bronze `population_2024_none` Georgia = 11,204,208; gold identical. |
| C20 | contract | County deaths/populations sum to Georgia; race/sex groups sum to `all`. | R5 | CONFIRMED | All partition checks pass with zero mismatches. |
| C21 | contract / bronze structure | `tract_geoid` is always NULL; only state and county rows. | P5 | CONFIRMED | Validation `tract_geoid -> tracts: no populated keys`; no non-null tract_geoid in gold. |
| C22 | contract / bronze structure | SES rows stay in bronze; no SES count topic. | P4 | CONFIRMED | Gold has no `ses_vulnerability` column; SES files exist in bronze. |
| C23 | docstring / contract | OASIS marks no year provisional. | data scan | CONFIRMED (with caveat) | No provisional flags or code values appear in the decoded data or gold; footnote status cannot be checked from bronze alone. |
| C24 | contract | ICD-10 code glosses for each cause value. | bronze has no code list | UNVERIFIABLE | OASIS publishes no code list; `_adrd.ICD10` explicitly states these are the project's reading, and the contract repeats that caveat. |

## Code Findings

The transform file contains no silent-failure constructs of concern: no `strict=False`, `coalesce`, `fill_null`, `fill_nan`, `replace_strict(..., default=...)`, or `pl.lit(None)` fallbacks. Its nine `.join(` calls are all Python string joins in prose text, not Polars joins. All data reshaping is delegated to the shared `_rate_topic` helper, whose effects were independently verified above.

The one data-altering step local to this file is `drop_unused_causes`, which raises unless the set of zero-death causes exactly equals `UNUSED_CAUSES`; this is a safe guard, not a silent-loss path.

## Required Fixes

None.

## NEEDS_JUDGMENT

### Judgment Call 1: ICD-10 code glosses in the cause description
- **Severity if confirmed**: LOW
- **Suspicion**: The contract's `cause` column description assigns ICD-10 codes (e.g., `vascular_dementia` = F01, `alzheimers_disease` = G30) to OASIS labels. These cannot be checked against bronze because OASIS does not publish a code list for the ADRD modules.
- **Evidence available**: `_adrd.ICD10` documents the mapping as "our reading" and the contract prose states "ICD-10 codes are our reading of OASIS's labels (it publishes no code list for this module)."
- **Why uncertain**: No bronze source contains the ICD-10 codes, so the mapping rests on external medical-coding knowledge rather than source data.
- **Location**: `src/etl/health/oasis/_adrd.py:ICD10`, propagated into `contracts/health/dementia_deaths.odcs.yaml` via `cause_description()`.
- **If confirmed, suggested fix**: No data change needed. Optionally add a stronger caveat or remove the ICD-10 codes from the contract if the project prefers not to publish unverifiable mappings; otherwise leave the documented reading in place.

## Notes

- **schema_hash**: `0eab1999ccab0d6863218ac058cdaf8c9427f2386bba9387c2440470253562a1`
- **Validation**: 22 pass / 0 fail / 0 warning.
- **Memory note**: All probes used lazy parquet scans (`pl.scan_parquet`) and decoded bronze one response at a time; peak memory stayed well under the 3 GB budget.
- The 9 unused causes are correctly absent from the served gold rows and from the contract `enum`, even though the manifest's `gold_values_produced` lists them because they were mapped before filtering.
