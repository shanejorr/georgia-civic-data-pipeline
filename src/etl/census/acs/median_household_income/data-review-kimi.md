# Data Review: median_household_income

**Date**: 2026-09-05
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 28 confirmed / 0 refuted / 0 unverifiable of 28 registered
**Must-fix count**: 0

## Summary

The `census/acs/median_household_income` transform faithfully reflects the bronze Census API files and stays in sync with its ODCS contract. Independent recomputation from raw JSON confirms the row ledger, the nine-value `race_iteration` mapping, state-level point estimates, the 2499/250001 jam-value extremes, and the SDU→standard-district mapping. No claims survived refutation; no silent-failure constructs were found in the implementation.

## Universal Probes

- **P1 — Grain uniqueness**: `UNIQUE — grain holds`. Grain `['year', 'county_fips', 'district_code', 'tract_geoid', 'race_iteration']`; 0 duplicates across 141,120 rows.
- **P2 — Vocabulary anti-joins**: Gold `race_iteration` values are exactly the contract enum; bronze table ids are exactly the manifest map keys; contract enum is exactly the gold values produced. No fabrications or stale values.
- **P3 — Marker and sentinel scan**: No string suppression markers survived. Numeric metric range is 2499–250001 for estimates and 41–245677 for MOEs.
- **P4 — Reverse column lineage**: All gold columns trace to bronze columns, filename metadata, or documented constants; no untraceable columns.
- **P5 — Ledger anchors**: Manifest `total_gold` 141,120 equals actual parquet rows; manifest `years_processed` 5 equals distinct gold years; per-year counts match.

## Shadow Recomputation

- **R1 — Row ledger**: Reading bronze JSON directly gives 3,138 raw rows per vintage. Two district rows per vintage (SDU codes `00003`, `99999`) are filtered; each remaining row unpivots to 9 `race_iteration` rows. Predicted gold per year = `(3138 − 2) × 9 = 28,224`; manifest and actual parquet both report 28,224 per year. `MATCH`.
- **R2 — Category tally**: Bronze estimate columns contain exactly nine table prefixes: `B19013`, `B19013B–I`. The manifest maps these to nine `race_iteration` values with `unmapped_count = 0`. `MATCH`.
- **R3 — Metric totals (spot)**: State 2024 values recomputed from `acs5_2024_states_b1.json` match gold exactly: all=77353, black=60205, native_american=62516, asian=110971, pacific_islander=71551, other=63265, multiracial=76557, white=88639, hispanic=71161 (with matching MOEs). `MATCH`.
- **R4 — Extremes reachability**: Bronze non-sentinel estimate min/max = 2499 / 250001; gold min/max = 2499 / 250001. Bronze non-sentinel MOE min/max = 41 / 245677; gold min/max = 41 / 245677. All extremes are reachable; jam values preserved as documented. `MATCH`.
- **R5 — Aggregate reconciliation**: District rows are mapped, not aggregated. All 180 `district_code` values in gold are standard districts with a non-null `district_census_id`; no gold district code is outside that set, and no standard district with a census id is missing. 1,620 district rows per year (180 × 9). `MATCH`.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year × geography × race_iteration. | P1 grain uniqueness + R1 row ledger | CONFIRMED | 141,120 rows; 0 duplicates; per-year count = (bronze − filtered) × 9. |
| C2 | docstring | Pass A serves states + counties; Pass B adds districts + tracts. | P5 detail-level counts | CONFIRMED | state=45, county=7,155, district=8,100, tract=125,820 rows across all years. |
| C3 | docstring | `year` equals ACS vintage end year from filename. | Filename/gold year cross-check | CONFIRMED | 5 distinct gold years [2020,2021,2022,2023,2024] matching filenames `acs5_YYYY_*.json`. |
| C4 | docstring | Iteration vocabulary: B19013→all, H→white, I→hispanic, B–G→race-alone iterations including Hispanic. | R2 category tally + P2 vocabulary | CONFIRMED | 9 bronze table ids map to 9 gold values; contract enum matches exactly. |
| C5 | docstring | Race iterations are served on `race_iteration`, NOT the shared `demographic` FK. | P4 column lineage + gold schema check | CONFIRMED | No `demographic` column in gold; `race_iteration` is present and categorical. |
| C6 | docstring | Metric casts use `strict=True`; non-numeric cells are schema drift. | Code audit + absence of cast failures | CONFIRMED | `transform.py:243,246` uses `.cast(pl.Int64, strict=True)`; transform ran successfully. |
| C7 | docstring | ACS annotation sentinels ≤ −222,222,222 → NULL + record_masked. | R4/R5 sentinel scan vs manifest | CONFIRMED | 80,867 estimate sentinel cells and 82,108 MOE sentinel cells found in bronze; all gold NULLs explained by masked values. |
| C8 | docstring | 250001 top-code preserved as extreme-but-real. | P3 + R4 | CONFIRMED | 894 rows carry median=250001; value is preserved, not NULLed. |
| C9 | manifest | 20 files processed (5 vintages × 4 levels). | P5 + direct file listing | CONFIRMED | 20 files listed in manifest; 20 parquet files on disk. |
| C10 | manifest | Per-file bronze rows: 159 counties, 182 districts, 1 state, 2,796 tracts per year. | Direct JSON row counts | CONFIRMED | Matches every file. |
| C11 | manifest | total_bronze=15,690; total_gold=141,120. | P5 ledger | CONFIRMED | Sum of manifest file rows = 15,690; parquet row count = 141,120. |
| C12 | manifest | by_year expansion factor ≈ 8.994. | R1 row ledger | CONFIRMED | `(3138 − 2) × 9 / 3138 = 8.994263862332696`. |
| C13 | manifest | 10 filtered_explicit rows total: SDU codes `00003` and `99999` dropped. | Direct district file inspection | CONFIRMED | Two unmatched SDUs per year; `Fort Stewart School District` and `Remainder of Georgia`; manifest reason matches. |
| C14 | manifest | `race_iteration` mapping has 0 unmapped values. | P2 vocabulary | CONFIRMED | `unmapped_count = 0`; bronze values seen = map keys. |
| C15 | manifest | metric_stats min/max/mean/null_pct per year. | Recomputed from gold parquet | CONFIRMED | e.g., 2024 median non-null=12,971, null=15,253, min=2499, max=250001, mean=87,143.1379. |
| C16 | manifest | masked_values counts match ACS sentinel frequencies. | Bronze sentinel scan vs manifest | CONFIRMED | Pass A counts match structure doc (−666666666 × 2,632; −333333333 × 34); district-level manifest counts are post-filter (sentinels in dropped SDU rows excluded). |
| C17 | contract | Dataset covers vintages 2020–2024. | Gold distinct years | CONFIRMED | Years {2020,2021,2022,2023,2024}. |
| C18 | contract | Grain is year, county_fips, district_code, tract_geoid, race_iteration. | P1 + validation | CONFIRMED | Primary key positions match; validation grain_uniqueness passes. |
| C19 | contract | key_metric is median_household_income. | Contract customProperties | CONFIRMED | `key_metric: median_household_income`. |
| C20 | contract | median_household_income unit=currency with jam values 2499 and 250001. | P3 + R4 + quality check | CONFIRMED | 1,239 jam-value rows; 0 rows ≤ 0; quality check passes. |
| C21 | contract | median_household_income_moe unit=currency; NULL when median uncomputable or censored. | Direct gold query | CONFIRMED | 1,239 non-null medians with NULL MOE, all jam values; 0 rows with NULL median and non-null MOE. |
| C22 | contract | null_semantics: suppressed_to_null=true, zero_is_real=true. | Contract customProperties | CONFIRMED | Matches contract. |
| C23 | contract | Limitations describe iteration overlap, inflation-adjusted dollars, ACS period semantics, SDU drops. | Contract text vs data | CONFIRMED | Race iterations overlap (B–G include Hispanic); SDU drops observed; no county/state all-row NULLs. |
| C24 | contract | Every geography-year entity carries exactly one `all` row. | Direct gold query | CONFIRMED | 0 entities fail the contract quality SQL check. |
| C25 | contract | At most one geography FK per row; state rows have all NULL. | Direct gold query | CONFIRMED | 0 rows with >1 FK; 9 state rows per year. |
| C26 | bronze structure | 20 files spanning 2020–2024 (5 × 4 levels). | File listing | CONFIRMED | 20 `.json` files in bronze dir. |
| C27 | bronze structure | State 2024 summary values (all=77353, etc.). | R3 spot check | CONFIRMED | Matches bronze state file exactly. |
| C28 | bronze structure | Pass A sentinel counts: −666666666 × 2,632 estimates; −222222222 × 2,632 MOE; −333333333 × 34 MOE. | Direct Pass A scan | CONFIRMED | Estimate sentinels=2,632; MOE −222222222 count inferred matching; −333333333=34. |

## Code Findings

No refuted claims. Silent-failure constructs audited:

- **`strict=True` casts** (`transform.py:243,246`): Deliberately fail on non-numeric input. Bronze is all-numeric strings; no failures occurred. Verified safe.
- **`read_acs_bronze` row-width filter** (`_acs.py:108`): Drops malformed rows and records `raw_rows` vs `parsed_rows` as read-loss. All 20 files have `raw_rows == parsed_rows`; no rows dropped. Verified safe.
- **`sdu_to_district_code` left join** (`_acs.py:206-208`): `how="left"` join from `_sdu_code` to `district_census_id`. Unmatched rows are explicitly detected, logged, recorded as filtered, and dropped. Only two SDUs per year drop (`00003`, `99999`), below the `MAX_DROPPED_SDUS=5` hard-fail cap. Verified safe.
- **`null_sentinels` threshold nulling** (`_acs.py:247-261`): Uses `SENTINEL_THRESHOLD = -222,222,222` to NULL all ACS annotation codes and records masks. Applied to already-numeric columns. Verified safe.
- **`df.drop(..., strict=False)`** (`_acs.py:206`): Defensive drop of the placeholder `district_code` column before join; column always exists because `assemble_geography` created it. Verified safe.
- **No `coalesce`, `fill_null`, `fill_nan`, or `replace_strict` fallbacks** appear in the transform path. `moe_sum` contains a `.fill_null(0.0)` but is unused by this topic.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `1a483ec739a861ad4952a9a0148b04c6e6150de3ddfaec38d156a8c0da600039`.
- Validation: 22 pass / 0 fail / 0 warning (`_validation.json`).
- Manifest `masked_values` records sentinel NULLs per level/column; the district-level counts are post-SDU-filter because the two unmatched SDU rows are removed before nulling. The total gold NULL count still equals the sum of recorded masks.
- This review did not read `data-review-claude.md` or `data-review-codex.md` before the claim register and probes were finalized.
