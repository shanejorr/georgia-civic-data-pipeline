# Data Review: heart_disease_mortality

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

All 18 falsifiable claims survived independent probes. Shadow recomputation from the seven bronze CSVs reproduced the manifest's row counts, category maps, suppression counts, metric sums, and extremes exactly; the grain is unique; vocabulary is fully mapped; and the race-era boundary (bridged-race through 2020, single-race from 2021) is clean. No silent-failure construct in the shared atlas reader was triggered by this bronze.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed on `year + county_fips + tract_geoid + demographic + sex`.
- Result: `DUPLICATES: 0` → grain holds.

**P2 — Vocabulary anti-joins.**
- `demographic` gold outside enum: none; `sex` gold outside enum: none.
- `demographic` enum not in gold: none; `sex` enum not in gold: none.
- `demographic` bronze values outside `map_used`: none; `sex` bronze values outside `map_used`: none.

**P3 — Marker and sentinel scan.** Scanned all string columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', '~', 'Insufficient Data']`.
- Result: no survivors in gold string columns.

**P4 — Reverse column lineage.**
- Gold columns: `age_adjusted_death_rate_per_100k`, `county_fips`, `demographic`, `sex`, `tract_geoid`, `year`.
- All trace to bronze (`data_value`, `locationid`, `stratification1`, `stratification2`, `year`) plus the constant-null `tract_geoid` and mapped names.
- No fabricated columns.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 23,040; actual gold rows: 23,040.
- Distinct gold years: `[2017, 2018, 2019, 2020, 2021, 2023, 2024]`; manifest `years_processed`: 7.

## Shadow Recomputation

**R1 — Row ledger.**
- Every file's raw row count matches manifest bronze rows (2,880 for the four bridged-race windows, 3,840 for the three single-race windows).
- Predicted gold rows = 160 locations × 3 sexes × n_races match actual gold per year: 2,880 / 2,880 and 3,840 / 3,840.
- Verdict: MATCH for all seven windows.

**R2 — Category tally.**
- Bronze sex labels: `Female`, `Male`, `Overall` in every file.
- Bronze race labels: era 1 has `American Indian and Alaskan Native`, `Asian and Pacific Islander`, `Black`, `Hispanic`, `Overall`, `White`; era 2 has `American Indian or Alaska Native`, `Asian`, `Black`, `Hispanic`, `More than one race`, `Native Hawaiian or Other Pacific Islander`, `Overall`, `White`.
- Every bronze label appears in the manifest's `map_used`; `unmapped_count = 0` for both categoricals.
- Verdict: MATCH.

**R3 — Metric totals.**
- Sum of `data_value` per bronze file equals sum of `age_adjusted_death_rate_per_100k` per gold year to 4 decimals for all seven windows (e.g., 2015-2017: 617,677.8000; 2022-2024: 670,402.3000).
- Verdict: MATCH.

**R4 — Extremes reachability.**
- Bronze min/max per file exactly equal gold min/max per year: e.g., 2022-2024 bronze `[3.3, 1551.3]` = gold `[3.3, 1551.3]`.
- Verdict: MATCH.

**R5 — Aggregate reconciliation.**
- State rows: 144 total (18 per bridged-race year, 24 per single-race year), matching 1 state × 3 sexes × n_races.
- State `all`-rate for 2024 is 346.4; county mean for the same cell is 407.4, confirming the state row is not an average of counties.
- Verdict: MATCH (state rows are CDC's own, not recomputed from counties).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Gold `year` is the window's END year, not CDC's center year. | R1 + year-convention probe | CONFIRMED | CDC center years 2016-2023 map to gold years 2017-2024; every file `expected end year == True`. |
| C2 | docstring | Seven windows are served: 2015-2017 through 2022-2024, with no 2020-2022 window. | P5 + R1 | CONFIRMED | Gold years are `[2017, 2018, 2019, 2020, 2021, 2023, 2024]`; 2022 is absent. |
| C3 | docstring | Each window contains Georgia + all 159 counties, fully crossed with sex and the era's race groups. | R1 + R5 | CONFIRMED | Each year has 160 × 3 × n_races rows; county rows = 2,862 or 3,816. |
| C4 | docstring | Bridged-race era (2017-2020) uses `asian_pacific_islander`; single-race era (2021+) uses `asian`, `pacific_islander`, `multiracial`; never both in one year. | Demographic mutual-exclusivity probe | CONFIRMED | 2017-2020 demos: `all, asian_pacific_islander, black, hispanic, native_american, white`; 2021+ demos include `asian, pacific_islander, multiracial` and no `asian_pacific_islander`. |
| C5 | docstring | `sex` is its own column with `all`/`male`/`female`. | R2 + P2 | CONFIRMED | Bronze `Overall/Male/Female` → gold `all/male/female`; no unmapped values. |
| C6 | manifest | `total_bronze` = 23,040 and `total_gold` = 23,040. | P5 | CONFIRMED | `total_gold` 23,040 equals actual gold rows 23,040. |
| C7 | manifest | Per-year `bronze`/`gold`/`filtered` counts match. | R1 | CONFIRMED | All seven years: bronze = gold, filtered = 0, expansion_factor = 1.0. |
| C8 | manifest | `categorical_mappings.demographic.unmapped_count` = 0. | P2 + R2 | CONFIRMED | All 10 bronze race labels map to canonical keys; no unmapped values. |
| C9 | manifest | `categorical_mappings.sex.unmapped_count` = 0. | P2 + R2 | CONFIRMED | All 3 bronze sex labels map to canonical keys; no unmapped values. |
| C10 | manifest | `bronze_suppressed_cells` counts match actual suppression. | Suppression-count probe | CONFIRMED | Bronze `~` rows, manifest counts, and gold nulls all match per year (e.g., 2024: 2,095). |
| C11 | contract | `demographic` and `sex` values are exactly the contract enums. | P2 | CONFIRMED | No gold value outside enum; no enum value missing from gold. |
| C12 | contract | `age_adjusted_death_rate_per_100k` is non-negative. | P2/validation | CONFIRMED | Validator `age_adjusted_death_rate_per_100k_non_negative` passed; min value is 3.3. |
| C13 | contract | The all-race, both-sexes rate is published everywhere. | Targeted probe | CONFIRMED | Missing `all`/`all` rates: 0. |
| C14 | contract | A race group's rate is published only where the all-race rate is. | Targeted probe | CONFIRMED | Violations: 0. |
| C15 | contract | A male/female rate is published only where the both-sexes rate is. | Targeted probe | CONFIRMED | Violations: 0. |
| C16 | contract | Rates are published to 0.1. | Targeted probe | CONFIRMED | Rates not to 0.1: 0. |
| C17 | contract | `tract_geoid` is always NULL. | P1/P2/validation | CONFIRMED | Validator `tract_geoid_always_null` passed; no non-null tract_geoid values. |
| C18 | contract | State rate is not an average of county rates. | R5 | CONFIRMED | 2024 state all-rate 346.4 vs. county mean 407.4; values differ. |

## Code Findings

Targeted Phase 5 audit of silent-failure constructs in `src/etl/health/cdc_atlas/_atlas.py` and `transform.py`:

- `replace_strict` for sex and race maps (`_atlas.py:777-778`): an unknown bronze label would raise. The bronze files contain exactly the expected labels and `unmapped_count = 0`, so this is verified-safe.
- `cast(pl.Float64, strict=True)` on `data_value` (`_atlas.py:631`): any non-numeric suppressed marker or typo would raise. No such input exists; all suppressed cells are empty and all published values parse as floats.
- `replace_strict` for `VALUE_TYPES` and `DETAIL_LEVELS` (`_atlas.py:571-572`, `702`): pinned method labels and level names match every bronze file; a mismatch would raise.
- Left join in `_check_geography` (`_atlas.py:723-730`) is followed by an explicit FIPS/name mismatch filter and a row-count check, so a failed join cannot silently pass.
- `harmonize_columns` + `null_aggregate_geography` in `to_gold` are standard health-domain utilities; the validation report confirms geography nulling is correct for both `counties` and `states` detail levels.
- `pl.lit(None, dtype=pl.Utf8).alias("tract_geoid")` correctly produces all-NULL tract keys for this county/state-only source.

No refuted claims and no triggered silent-failure paths.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `_validation.json`: 22 pass / 0 fail / 0 warning, including all 12 contract quality SQL checks.
- `schema_hash`: `062c7ddac7ac4ea43dc3bd32cb435f4fc128677f7985bf436a1e35224ae72d9e`.
- All probes used fresh polars reads of the bronze CSVs; no transform functions were imported or executed as evidence.
- This topic is built to be withheld from serving until Data Talk's pooled-window handling is fixed (noted in the transform docstring and `src/etl/health/CLAUDE.md`); the data itself is ready.
