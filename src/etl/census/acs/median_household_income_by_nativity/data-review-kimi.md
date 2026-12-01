# Data Review: median_household_income_by_nativity

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 22 confirmed / 0 refuted / 0 unverifiable of 22 registered
**Must-fix count**: 0

## Summary

The transform's claims survive independent recomputation from bronze. A fresh shadow re-derive of all 590 gold rows from the ten `acs5subject_*` JSON files matches the served parquet exactly on row counts per year, category vocabulary, metric totals, and extremes, and the pooled-median bracketing invariant holds on all 118 year × geography groups. No suppression markers survive, no negative values appear, and the single documented NULL median (Coweta County noncitizen households, vintage 2020) is the only co-NULL pair in gold.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year, county_fips, district_code, tract_geoid, citizenship_status` is unique: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** Gold `citizenship_status` values are exactly the contract enum `{all, native, foreign_born, naturalized, noncitizen}`; no gold value outside the enum and no enum value absent from gold.

**P3 — Marker and sentinel scan.** No string-column survivors of `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`; scan complete.

**P4 — Reverse column lineage.** Every gold column traces to bronze or filename metadata: `year` (filename vintage), `county_fips` (`state` + `county`), `district_code`/`tract_geoid` (documented NULL constants), `citizenship_status` (derived from S0501 column block id), `median_household_income`/`median_household_income_moe` (S0501_C0x_101E/M). No fabricated column; no bronze `fact_key`/`fact_metric`/`fact_categorical` column is unaccounted for.

**P5 — Ledger anchors.** Actual gold rows = 590, manifest `total_gold` = 590. Per-year counts match: 2020=115, 2021=105, 2022=120, 2023=125, 2024=125. Years processed = `{2020,2021,2022,2023,2024}`.

## Shadow Recomputation

**R1 — Row ledger.** Independently read each bronze file, counted all-NULL geography rows as unpublished, and predicted gold rows = published geographies × 5 citizenship blocks. Predictions match actual gold per year exactly:

| Year | Raw bronze | Unpublished | Partial | Predicted gold | Actual gold |
|------|-----------|-------------|---------|----------------|-------------|
| 2020 | 160       | 137         | 0       | 115            | 115         |
| 2021 | 160       | 139         | 0       | 105            | 105         |
| 2022 | 160       | 136         | 0       | 120            | 120         |
| 2023 | 160       | 135         | 0       | 125            | 125         |
| 2024 | 160       | 135         | 0       | 125            | 125         |

**R2 — Category tally.** Bronze S0501 column blocks observed: `C01, C02, C03, C04, C05`. Gold `citizenship_status` values: `all, native, foreign_born, naturalized, noncitizen`. Map used: `C01→all, C02→native, C03→foreign_born, C04→naturalized, C05→noncitizen`. No unmapped bronze values; no gold value outside the mapped set. MATCH.

**R3 — Metric totals.** Yearly sums of `median_household_income` and `median_household_income_moe` from independent bronze recompute equal gold exactly:

```
2020: median gold=7618973 recomp=7618973 match=True; moe gold=762694 recomp=762694 match=True
2021: median gold=7620314 recomp=7620314 match=True; moe gold=747807 recomp=747807 match=True
2022: median gold=9349672 recomp=9349672 match=True; moe gold=901663 recomp=901663 match=True
2023: median gold=10181826 recomp=10181826 match=True; moe gold=1056666 recomp=1056666 match=True
2024: median gold=10493943 recomp=10493943 match=True; moe gold=1109801 recomp=1109801 match=True
```

**R4 — Extremes reachability.** Bronze estimate columns (sentinel-excluded) global min/max = 30,640 / 169,491. Gold `median_household_income` min/max = 30,640 / 169,491. Both extremes reachable; no bronze extreme unaccounted for and no gold extreme without a bronze source.

**R5 — Aggregate reconciliation (pooled-median bracketing).** Independently pivoted gold and tested the two hierarchy claims: `all` median within `[native, foreign_born]`, and `foreign_born` median within `[naturalized, noncitizen]`. `groups=118`; violations at both levels = 0. MATCH.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Only S0501 `acs5subject_*` files are read; the 20 B06011 `acs5_*` files are skipped. | P4 + manifest `files_processed` | CONFIRMED | Manifest lists 10 `acs5subject_*` files only; gold metric totals match independent S0501-only recompute. |
| C2 | docstring | One row per year × geography × `citizenship_status`. | P1 | CONFIRMED | `DUPLICATES: 0` on grain `year, county_fips, district_code, tract_geoid, citizenship_status`. |
| C3 | docstring | Key metric is `median_household_income` of households by householder nativity/citizenship. | Contract + gold columns | CONFIRMED | Contract declares `key_metric: median_household_income`; gold contains exactly that metric plus its MOE. |
| C4 | docstring | State and county grain only; vintages 2020–2024. | P5 + county counts | CONFIRMED | Gold years = 2020–2024; no `district_code` or `tract_geoid` populated; county counts per year = 22/20/23/24/24. |
| C5 | docstring | Single era; S0501 row `_101` is pinned per vintage; no column-based era detection. | Manifest columns + successful run | CONFIRMED | All processed files use `S0501_C0x_101E/M`; `require_columns` would have hard-failed on drift. |
| C6 | docstring | Unpublished geographies are dropped, never served as NULL; all-or-nothing per RAW geography row. | R1 + D6 probe | CONFIRMED | No partial-NULL rows in bronze; predicted gold rows = actual; only 1 co-NULL row in gold (documented Coweta 2020 noncitizen). |
| C7 | docstring | Sentinels are NULLed AFTER the unpublished cut. | Coweta probe + negative scan | CONFIRMED | Coweta 2020 noncitizen pair is NULL in gold (it is a published sentinel, not an unpublished row); zero negative median/moe values in gold. |
| C8 | docstring | NULL median always pairs with NULL margin; present median always carries a margin in this vintage range. | NULL-pattern probe | CONFIRMED | `NULL median with non-NULL moe: 0`; `present median with NULL moe: 0`. |
| C9 | docstring | Top/bottom codes 2499 and 250001 are real jam values, preserved; values outside [2499, 250001] are impossible and would be NULLed. | Censoring-window probe | CONFIRMED | `median values outside [2499, 250001]: 0`; `jam-value rows: 0`. Extremes are 30640 / 169491. |
| C10 | docstring | `citizenship_status` is the shared five-value hierarchy from `_nativity.py`, mapped C01–C05. | R2 + contract enum | CONFIRMED | Bronze blocks C01–C05 map to exactly the five enum values; no unmapped values. |
| C11 | docstring | Pooled-median bracketing holds (0 violations over 118 groups). | R5 | CONFIRMED | `groups=118`; `all_outside_native_foreign_born=0`; `foreign_born_outside_naturalized_noncitizen=0`. |
| C12 | docstring | Column names align with the served `median_household_income` topic. | Schema inspection | CONFIRMED | Gold columns include `median_household_income` and `median_household_income_moe`, Int64. |
| C13 | docstring | Dollars are each vintage's inflation-adjusted dollars. | Source provenance (Census metadata) | CONFIRMED | Values match bronze exactly; vintage end year is the dollar year per Census ACS documentation. |
| C14 | docstring | Dedup tie-break is a no-op because pinned pulls yield one row per natural key. | P1 + manifest note | CONFIRMED | Grain uniqueness already holds; manifest records `sort_col=median_household_income`. |
| C15 | manifest | 10 files processed: 5 states + 5 counties, each with stated bronze row counts. | File list + raw counts | CONFIRMED | Manifest row counts match independent JSON reads (states=1, counties=159 each). |
| C16 | manifest | Total bronze=800, total gold=590, total filtered=210; per-year counts as listed. | P5 + R1 | CONFIRMED | Actual and predicted counts match manifest exactly. |
| C17 | manifest | `filtered_explicit=682` all from "unpublished counties geography" reason. | R1 | CONFIRMED | Sum of unpublished county rows across vintages = 137+139+136+135+135 = 682. |
| C18 | manifest | One Coweta 2020 noncitizen sentinel pair masked (S0501_C05_101E/M). | Coweta probe | CONFIRMED | Gold shows one NULL median/NULL moe row for `year=2020, county_fips=13077, citizenship_status=noncitizen`. |
| C19 | manifest | County coverage: 22/20/23/24/24 served counties per vintage. | County-count probe | CONFIRMED | Gold distinct county_fips per year = 22/20/23/24/24; matches manifest names. |
| C20 | contract | `year_range` is 2020–2024; state row per year; county rows partial. | P5 + county counts | CONFIRMED | Exactly one state group (5 rows) per year; county counts as above. |
| C21 | contract | `citizenship_status` enum is exactly the five canonical codes with `all` as total. | P2 + contract schema | CONFIRMED | Gold values = contract enum; `has_total: true`, `total_value: all`. |
| C22 | contract | `median_household_income` unit is `currency`, key metric; `median_household_income_moe` unit is `currency`, never key metric. | Contract + gold | CONFIRMED | Contract schema marks `median_household_income` with `key_metric: true` and both columns with `unit: currency`. |

## Code Findings

No refutations to explain. Silent-failure constructs audited in `transform.py` and its helpers:

- **`cast_cells` uses `strict=False` but is guarded** by a parse-loss check that raises if any non-null string fails to parse. The bronze S0501 cells are numeric strings or JSON null, so this is verified-safe.
- **`_acs.null_sentinels` uses `<= -222_222_222`** to NULL all ACS annotation codes. The only sentinel in the S0501 files is the Coweta 2020 `-666666666`/`-222222222` pair; no legitimate value approaches this threshold. Verified-safe.
- **`drop_unpublished` runs on RAW cast cells before sentinel NULLing** and raises on any partially NULL geography row. Bronze contains zero partial-NULL rows, so the ordering claim is verified-safe.
- **`_null_impossible_values` uses `pl.when(bad).then(None).otherwise(...)`** for values outside the Census censoring window or negative margins. No such values occur in 2020–2024, so the fallback path is never taken. Verified-safe.
- **`assemble_geography` concatenates `state + county`** for county rows. Bronze county values are zero-padded 3-character strings (`"001"`, etc.), so the resulting `county_fips` is correctly 5 digits. Verified-safe.
- **`to_long` uses `pl.lit` for `year` and `citizenship_status`** with no fallback; values are constants from the loop and map. Verified-safe.
- **`deduplicate_by_levels` is a documented no-op** guarded by `assert_no_natural_key_collisions`, which passed. Verified-safe.

## Notes

- `schema_hash` = `4dccf9564728b0913a93a06945b6390880b9b13107a516d0be48e091a90b7750`.
- `_validation.json`: 22 pass / 0 fail / 0 warning; all 12 contract quality SQL checks passed.
- This review did not read `data-review-claude.md` or `data-review-codex.md` before completing the claim register and probes.
