# Data Review: employment

**Date**: 2026-09-05
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 22 confirmed / 0 refuted / 0 unverifiable of 22 registered
**Must-fix count**: 0

## Summary

All 22 falsifiable claims extracted from the transform docstring, manifest, contract, and bronze-data-structure.md survived independent recomputation. The shadow ledger reconciles exactly (bronze 15,690 rows → 15,680 gold rows, with the 10-row gap fully explained by the two documented Census-only SDUs dropped per year), the unemployment rate and its MOE recompute without discrepancy except for the two 2021 cells correctly masked as degenerate, and no suppression markers or geography-nulling violations survive in gold.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key `year + county_fips + district_code + tract_geoid` directly from gold Parquet: `DUPLICATES: 0` / `UNIQUE — grain holds` (15,680 rows).

**P2 — Vocabulary anti-joins.** This topic has no categorical/breakdown columns, so the only string columns are geography FKs. No gold FK value falls outside the implied domain, and `categorical_mappings` is empty in the manifest (no bronze values to map).

**P3 — Marker and sentinel scan.** Scanned all Utf8 columns for ACS annotation sentinels (`*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`) and the numeric sentinel family (`-222222222`, `-333333333`, `-555555555`, `-666666666`, `-888888888`, `-999999999`). Result: `scan complete`, zero marker survivors. Independent scan of raw bronze integers found zero negative or non-numeric count cells.

**P4 — Reverse column lineage.** Every gold column traces to a documented source:
- `year` → filename vintage
- `county_fips`/`district_code`/`tract_geoid` → assembled from bronze geography components
- `num_unemployed` / `num_unemployed_moe` → `B23025_005E` / `B23025_005M`
- `num_civilian_labor_force` / `num_civilian_labor_force_moe` → `B23025_003E` / `B23025_003M`
- `unemployment_rate` / `unemployment_rate_moe` → derived from the four count columns
- `NAME` and raw `state` are intentionally excluded (names live in dimensions; state is constant "13").
No fabricated or untraceable columns.

**P5 — Ledger anchors.**
- Manifest `total_gold` = 15,680; actual gold rows = 15,680 → MATCH.
- Manifest `years_processed` = 5; distinct gold years = 5 → MATCH.
- Per-year counts: manifest and actual both show 3,136 rows for 2020–2024 → MATCH.

## Shadow Recomputation

**R1 — Row ledger.** Independently counted raw JSON rows per bronze file and summed by vintage:
- 2020: 3,138; 2021: 3,138; 2022: 3,138; 2023: 3,138; 2024: 3,138 (all MATCH manifest `bronze` counts).
- Predicted gold = bronze − 2 SDU drops/year = 3,136 each year; actual gold = 3,136 each year → MATCH.

**R2 — Category tally.** Not applicable: bronze-data-structure.md states "None (no breakdown axis)" and the manifest's `categorical_mappings` is empty.

**R3 — Metric totals.** Summed raw bronze counts per year and compared to gold sums. All year-level gaps equal the counts of the two dropped SDUs (`00003` and `99999`) for that year; no other loss is present. Example 2024: bronze unemp = 1,128,816 vs gold = 1,128,370 (diff 446 = 185 + 261, the dropped SDU counts); bronze CLF = 21,984,244 vs gold = 21,980,321 (diff 3,923 = 1,665 + 2,258). Other years show the same pattern → MATCH with documented filtering.

**R4 — Extremes reachability.**
- Bronze `num_unemployed`: min 0, max 291,506 → gold matches exactly (min 0, max 291,506).
- Bronze `num_civilian_labor_force`: min 0, max 5,496,061 → gold matches exactly.
- Bronze-derived rate (excluding zero/NULL denominators): min 0.0, max 1.0 → gold rate matches.
- Gold `unemployment_rate_moe`: min ≈ 0.00066, max ≈ 0.609; the two recomputed values > 1.0 are accounted for by the manifest `masked_values` entry → MATCH.

**R5 — Aggregate reconciliation.** Not applicable: there are no derived aggregate rows (state is a source row, not re-aggregated; counties/districts/tracts are source geographies).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | `year` equals the ACS vintage END year from the filename. | Filename parse + gold `year` comparison | CONFIRMED | All 20 files named `acs5_{vintage}_{level}_b1.json`; gold contains vintages 2020–2024 only, one per file batch. |
| C2 | docstring | `unemployment_rate` = `num_unemployed / num_civilian_labor_force` on 0–1 scale; NULL when denominator is 0 or NULL. | Independent recompute across all gold rows | CONFIRMED | Max `|gold_rate − recomputed_rate|` = 0.0; 0 rows with diff > 1e-15. All 70 NULL-rate rows have `num_civilian_labor_force = 0`; 0 rows have CLF=0 with unemp>0. |
| C3 | docstring | `unemployment_rate_moe` uses Census ratio formula with negative-radicand fallback; values > 1.0 are NULLed and recorded. | Independent Python recompute of MOE ratio formula + manifest compare | CONFIRMED | 2 rows in 2021 recomputed > 1.0 and are NULL in gold; manifest `masked_values` records exactly 2 rows in 2021 for that reason. No other MOE diffs. |
| C4 | docstring | Count casts use `strict=True` because the source is all-numeric. | Parse every bronze count cell as integer | CONFIRMED | 0 non-numeric cells across all 20 bronze files; all `B23025_003E/M` and `B23025_005E/M` values parse as integers. |
| C5 | docstring | ACS annotation sentinels become NULL and are recorded on the manifest. | Sentinel scan of bronze + manifest `masked_values` audit | CONFIRMED | 0 negative sentinel values in bronze counts; manifest records no sentinel masking for this topic (defensive call produced zero events). |
| C6 | manifest | 20 files processed with listed bronze_rows and bronze_columns. | Independent JSON row count + column inspection | CONFIRMED | All 20 files match manifest row counts (159 counties, 182 districts, 1 state, 2,796 tracts per vintage) and column lists. |
| C7 | manifest | total_bronze=15,690; total_gold=15,680; total_filtered=10; years_processed=5. | Sum bronze rows; count gold rows; compare | CONFIRMED | Bronze sums to 15,690; gold has 15,680 rows; filtered total = 10 across 5 years. |
| C8 | manifest | Each year 2020–2024 has bronze=3,138 and gold=3,136. | Per-year bronze/gold counts | CONFIRMED | All five years: bronze 3,138, gold 3,136. |
| C9 | manifest | 2 rows filtered per year for SDU codes `00003` and `99999` having no GCD standard district. | Map bronze SDUs to standard-district dimension | CONFIRMED | Each year: 182 bronze SDUs, 180 map to `district_type='standard'`, dropped = `['00003', '99999']`; 180 distinct `district_code`s in gold per year. |
| C10 | manifest | `unemployment_rate_moe` had 2 rows masked in 2021 for exceeding 1.0. | Recompute MOE and count >1.0 values by year | CONFIRMED | Recomputed 2 rows > 1.0, both in 2021; gold has NULL for those cells. |
| C11 | manifest | Metric stats (min/max/mean/null_pct) per metric per year. | Recompute summary statistics from gold | CONFIRMED | Independently computed min/max/mean/null counts match manifest values (e.g., 2024 state CLF max = 5,496,061; state unemp max = 282,204). |
| C12 | contract | Purpose/description correctly identifies ACS B23025, vintages 2020–2024, state/county/district/tract geographies. | Compare contract prose to bronze source and gold coverage | CONFIRMED | Bronze source is B23025; gold covers the four levels and five vintages claimed. |
| C13 | contract | Limitations accurately state universe (16+), civilian labor force denominator, ACS≠BLS, 5-year pooling/COVID, MOE derivation >1 NULL, SDU drops, geography nulling. | Cross-check each clause against transform behavior and bronze | CONFIRMED | All clauses match: armed forces excluded by B23025_003 definition; state rows all-NULL FKs; 2 SDUs drop yearly; 2 MOEs NULLed >1 in 2021. |
| C14 | contract | Grain is `year + county_fips + district_code + tract_geoid`. | Recompute grain uniqueness | CONFIRMED | Natural-key duplicate count = 0. |
| C15 | contract | `unemployment_rate` is the key metric with `unit: proportion`. | Contract inspection + rate range check | CONFIRMED | Contract sets `key_metric: true` and `unit: proportion`; all non-NULL rates are in [0, 1]. |
| C16 | contract | `num_unemployed` is `metric_component: numerator`; `num_civilian_labor_force` is `metric_component: denominator`. | Contract inspection + subset invariant check | CONFIRMED | Contract markers match; 0 rows violate `num_unemployed ≤ num_civilian_labor_force`. |
| C17 | contract | State rows have NULL `county_fips`, `district_code`, `tract_geoid`; county/district/tract rows carry only their own FK. | Inspect geography null patterns in gold | CONFIRMED | 5 state rows (all FKs NULL); 795 county rows (only county_fips non-NULL); 900 district rows (only district_code non-NULL); 13,980 tract rows (only tract_geoid non-NULL). |
| C18 | contract | `year_range` is 2020–2024 with no gaps. | Inspect distinct gold years and contract `available_years` | CONFIRMED | Gold years = {2020, 2021, 2022, 2023, 2024}; contract `year_gaps` = []. |
| C19 | structure | No categorical/breakdown columns exist in this topic. | Inspect bronze columns and gold schema | CONFIRMED | Bronze contains only geography components and B23025 counts; gold has no categorical column besides implicit detail-level FKs. |
| C20 | structure | Bronze carries counts only; transform derives `unemployment_rate` on the 0–1 scale. | Compare bronze column types to gold metric units | CONFIRMED | Bronze has `B23025_*E/M` count columns only; gold rate is Float64 in [0, 1]. |
| C21 | structure | Measure-family assessment is single topic. | Check that all metrics support the same unemployment-rate event | CONFIRMED | One key metric + numerator/denominator counts + same-event MOEs; no second event present. |
| C22 | structure | No suppression markers observed in any bronze file. | Scan all bronze count cells for sentinel/negative/non-numeric values | CONFIRMED | 0 negative values, 0 non-numeric cells, 0 sentinels across all 20 files. |

## Code Findings

The implementation in `src/etl/census/acs/employment/transform.py` was opened after the claim register and probes were finalized. No data inaccuracies or silent-failure constructs were found:

- **Count casts** at lines 202–209 use `cast(..., strict=True)`. This is safe because the independent bronze scan found zero non-numeric cells (C4).
- **`pl.when(...).then(None).otherwise(num / den)`** for the rate derivation correctly guards against zero/NULL denominators; the probe confirmed all 70 NULL-rate rows have `num_civilian_labor_force = 0` and no unguarded division path exists.
- **`_acs.moe_ratio`** is called with the four count/MOE expressions; the independent recomputation matched gold except for the two 2021 cells the transform correctly NULLs for exceeding 1.0.
- **`sdu_to_district_code()`** performs a left join and filters unmatched rows. The probe confirmed the only unmatched SDUs are `00003` and `99999` each year, and the cap (`MAX_DROPPED_SDUS = 5`) is never triggered.
- **No `fill_null`, `fill_nan`, `coalesce`, or `replace_strict(..., default=...)` fallbacks** appear in the topic transform that could silently paper over bad data.
- **`assert_no_natural_key_collisions`** and **`deduplicate_by_levels`** are present; the grain-uniqueness probe found zero duplicates, so the dedup tie-break is moot as the docstring notes.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash` (contract): `610c57ed3696dfed469817863de3074db050460914acc58a89261b949b64b7c1`
- Validation summary: 22 checks passed, 0 failed, 0 warnings (`_validation.json`).
- This review did not read `data-review-claude.md`, `data-review-codex.md`, or the prior `data-review-kimi.md` before finalizing the claim register and probes.
- All probes used fresh polars/raw-JSON code against bronze and gold; no transform functions were imported or executed as evidence.
