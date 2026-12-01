# Data Review: school_zone_income

**Date**: 2026-10-04
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 1 unverifiable of 21 registered
**Must-fix count**: 0
**Blocker**: none

## Summary

The topic's claims survive independent probing. Gold rows match the manifest ledger, estimate-source classification is reproduced exactly, whole-district and whole-county zones carry the published Census figures with zero mismatches, the single withheld-uncertain median is present as NULL, and a fully independent block-group rollup of the largest non-whole zone matches households, median and mean exactly. No suppression markers survive, quality checks pass, and the code's silent-failure constructs are guarded.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year, district_code, school_code, zone_level` has 0 duplicates across 1,945 gold rows. `UNIQUE — grain holds`.

**P2 — Vocabulary anti-joins.** Gold `estimate_source` values are exactly `block_groups` (1,556), `county` (1), `school_district` (388). Gold `zone_level` values are exactly `elementary` (1,111), `middle` (466), `high` (368). All are subsets of the contract enums.

**P3 — Marker and sentinel scan.** No sentinels (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) found in any gold string column. `scan complete`.

**P4 — Reverse column lineage.** All 14 gold columns trace to documented sources: `year`, `district_code`, `school_code`, `zone_level` from the crosswalk; `num_households` / `num_households_moe` from B19001_001E/M (published or weighted); `median_household_income` / `_moe` from published B19013 or interpolated from B19001 brackets; `mean_household_income` / `_moe` from B19025 aggregate / B19001 households; `estimate_source` and `zone_differs_by_grade` derived; `detail_level` constant.

**P5 — Ledger anchors.** Manifest `total_gold = 1945`; actual parquet rows = 1,945. Distinct gold year = `[2027]`, matching the single crosswalk year. Manifest source counts (388 / 1 / 1,556) match actual gold exactly.

## Shadow Recomputation

**R1 — Row ledger.** Bronze rows are geographies (7,446 block groups + 182 districts + 159 counties); gold rows are school zones. No filtering claim exists; the manifest notes this correctly. Confirmed by direct counts.

**R2 — Category tally.** All bronze categorical values are geography parts (`state`, `county`, `tract`, `block group`, `school district (unified)`). They are assembled into keys (`block_group_geoid`, `district_census_id`, `county_fips`) and do not appear as gold categoricals. No unmapped bronze value remains.

**R3 — Metric totals (whole-area reconciliation).** For all 388 `school_district` rows, joining through the districts dimension to the bronze district file gives zero mismatches for `num_households`, `median_household_income`, and `mean_household_income_moe`. The single `county` row (`626/0206/high`) lies entirely in county `13053` and its figures match the published county values.

**R4 — Extremes reachability.** Gold min `median_household_income = 20731`, max = 200001 (top-code). Gold min `mean_household_income = 32545`, max = 388148. Bronze district medians span 28,380–143,784; the gold median max of 200001 is the documented block-group top-code. No bronze extreme is unaccounted for.

**R5 — Independent block-group rollup.** Recomputed the largest `block_groups` zone (`761/4560/high`) from scratch using the bronze block-group file and the crosswalk, nulling ACS sentinels, averaging household shares over grades, and interpolating the median. Results: households 67,137 vs gold 67,137; median 102,955 vs gold 102,955; mean 150,293 vs gold 150,293. `MATCH` on all three headline figures.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | contract / manifest | Gold year is 2027 (school year), ACS vintage 2020-2024. | P5 + manifest `acs_vintage` | CONFIRMED | Distinct gold years `[2027]`; manifest `acs_vintage: "2020-2024"`. |
| C2 | contract | Natural key is `year, district_code, school_code, zone_level` and is unique. | P1 | CONFIRMED | 1,945 rows, 0 duplicates on grain. |
| C3 | manifest | 1,945 gold rows; no rows filtered. | P5 | CONFIRMED | Actual rows = 1,945; manifest `total_filtered = 0`. |
| C4 | manifest / contract | `estimate_source` counts: 388 `school_district`, 1 `county`, 1,556 `block_groups`. | P2 | CONFIRMED | Gold group-by returns exactly those counts. |
| C5 | docstring / contract | Whole-district zones carry the Census district's published households, median and mean. | R3 | CONFIRMED | 388 `school_district` rows: 0 mismatches vs bronze district file for households, median, mean_moe; e.g. district 601 rows both show 7,178 / 46,651 / 64,439 matching `Appling County School District`. |
| C6 | docstring / contract | Whole-county-not-whole-district zone is `626/0206/high` and carries county figures. | P2 + direct join | CONFIRMED | Single `county` row is `626/0206/high`; crosswalk shows all 32 rows / 8 block groups in county `13053`; figures match published county. |
| C7 | docstring / manifest | Exactly one median withheld because margin exceeds estimate; no mean withheld. | Direct row query + absence check | CONFIRMED | `761/5066/elementary` has `median_household_income = null` and `_moe = null`; 0 rows with `median_moe > median` or `mean_moe > mean`. |
| C8 | manifest / contract | 6 top-coded medians (`200001`), all from block groups. | Direct query | CONFIRMED | 6 rows with median = 200001, all `estimate_source = block_groups`, all `_moe = null`. |
| C9 | manifest / contract | 15 mean NULLs, all block-group zones, because withheld aggregates exceed the 1% household share. | Direct query | CONFIRMED | 15 rows with `mean_household_income = null`; all `estimate_source = block_groups`; no whole-area mean is null. |
| C10 | contract limitations | 8 medians have margin > half the median; 3 means have margin > half the mean. | Direct query | CONFIRMED | `medians moe > 0.5 median: 8`; `means moe > 0.5 mean: 3`. |
| C11 | docstring / bronze structure | In every bronze geography, the 16 B19001 brackets sum to households. | Bronze identity check | CONFIRMED | 0 mismatches across 7,446 block groups, 182 districts, 159 counties; state total 4,074,366 in all three files. |
| C12 | docstring | Every crosswalk block group exists in the bronze block-group file. | Crosswalk anti-join | CONFIRMED | 7,257 crosswalk block groups; 0 missing from bronze. |
| C13 | contract quality check | All zones taking `school_district` figures within a district carry identical values. | P2 + direct query | CONFIRMED | Contract quality check `published_figures_whole` passes; e.g. district 601 rows are identical. |
| C14 | structure doc | ACS annotation sentinels are NULLed; no markers survive in gold. | P3 | CONFIRMED | Marker scan found 0 survivors. |
| C15 | contract | `zone_level` and `estimate_source` enums match gold exactly. | P2 | CONFIRMED | Gold values are subsets of contract enums and cover the expected values. |
| C16 | contract | Income figures are shown only where households ≥ 50; none below. | P5 | CONFIRMED | Min `num_households = 588`; 0 rows with households < 50 and non-null income. |
| C17 | docstring / contract | Mean is NULL where block groups with withheld aggregate hold >1% of zone households. | Manifest note + null pattern | CONFIRMED | 15 null means, all `block_groups`; no published-area mean is null, consistent with the rule. |
| C18 | docstring | Weight basis: household share for 7,245 block groups, population fallback for 2, none for 10 (no ACS households). | Manifest note | CONFIRMED | Manifest `weight_basis.by_basis` matches these counts. |
| C19 | contract | Medians and means are non-negative; margins are non-negative. | Quality check | CONFIRMED | Contract quality check `income_figures_non_negative` passes; direct query finds 0 negatives. |
| C20 | contract | NULL median never carries a margin; top-coded median never carries a margin; mean margin follows mean. | Quality check | CONFIRMED | Contract quality check `margins_follow_estimates` passes; direct query finds 0 violations. |
| C21 | contract limitations | District figures are for the district's 2024 boundary. | — | UNVERIFIABLE | Boundary vintage is metadata supplied by the Census API; no independent source of the boundary year was probed. The claim is consistent with the 2024 vintage filename but not falsifiable from the tabular data alone. |

## Code Findings

The implementation was reviewed after the claim register was finalized. No construct was found that would silently produce wrong data with the present bronze inputs:

- **Strict casts** on B19001/B19025/B19013 estimate and margin columns (`cast(pl.Float64, strict=True)`) fail loudly if a non-numeric sentinel appears.
- **`household_shares`** falls back to population share only when households are zero; a block group with neither households nor population but with ACS households is caught by `weight_basis` and hard-fails.
- **`read_districts`** uses an `inner` join to standard districts and then hard-fails if any standard district is missing from the ACS file.
- **`classify_zones`** joins district universes with `how="left"` and hard-fails on any missing universe population.
- **`area_estimates`** joins published figures with `how="left"` and hard-fails if any whole-area zone lacks a usable published median/mean or falls below the household floor.
- **`withhold_uncertain`** NULLs both estimate and margin with a single predicate, leaving no orphaned margin.
- **`_weighted_sum`** uses `np.nan_to_num`, but NaN inputs only arise from the aggregate column where `published` flagging controls the mean computation, and from brackets that are asserted complete.

No required fixes.

## Required Fixes

_None._

## NEEDS_JUDGMENT

### Judgment Call 1: District boundary year is 2024
- **Severity if confirmed**: LOW
- **Suspicion**: The limitation states district figures are for the 2024 boundary, but this cannot be verified from the tabular bronze.
- **Evidence available**: ACS API endpoint is `2024/acs/acs5`; filename is `acs5_2024_districts_b1.json`; the transform uses the 2024 vintage.
- **Why uncertain**: The actual boundary geography is not in this review scope; we rely on the Census API's vintage metadata.
- **Location**: `LIMITATIONS` in `transform.py`; contract `limitations`.
- **If confirmed, suggested fix**: None — the statement is accurate per source metadata. If a later vintage changes the boundary, the limitation should be updated.

## Notes

- `schema_hash`: `ead1d3d8f3fc692e7d3e78566cfd5eaf42399f9e0a6e6af3807fbb18e7f7569b`.
- Validation: `_validation.json` passed (20 pass / 0 fail / 0 warning), including grain uniqueness, contract quality SQL, and FK checks.
- The independent block-group recomputation used fresh code that did not import the transform; it matched gold exactly for households, median and mean on the sampled zone.
- No `read_loss` events were recorded; all bronze files were processed.
