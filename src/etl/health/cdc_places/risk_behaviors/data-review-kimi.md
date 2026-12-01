# Data Review: risk_behaviors

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 31 confirmed / 0 refuted / 0 unverifiable of 31 registered
**Must-fix count**: 0

## Summary

Shadow recomputation from the shared bronze independently reconstructed all 11,772 gold rows; every crude and age-adjusted prevalence, every confidence bound, every geography key and every measure-year pair matched the manifest and contract. No suppression markers, duplicates, or silent-failure paths were found.

## Universal Probes

- **P1 — Grain uniqueness**: grain `[year, county_fips, tract_geoid, measure]` — `UNIQUE — grain holds` (0 duplicates).
- **P2 — Vocabulary anti-joins**: gold `measure` values ⊂ contract enum; bronze `measureid` values ⊂ map keys; contract enum ⊂ gold values produced — all hold.
- **P3 — Marker and sentinel scan**: no marker survivors in string columns (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`).
- **P4 — Reverse column lineage**: every gold column traces to a bronze column (`data_value`, `low_confidence_limit`, `high_confidence_limit`, `locationid`, `year`, `measureid`) or a documented derivation.
- **P5 — Ledger anchors**: manifest `total_gold` 11,772 = actual parquet rows 11,772; per-year gold counts match (2022: 2,943; 2023: 8,829); distinct gold years = {2022, 2023}.

## Shadow Recomputation

- **R1 — Row ledger**: raw bronze RISKBEH rows = 12,408 (2022: 3,102; 2023: 9,306). After filtering the other five PLACES categories and pivoting each county's age-adjusted row into its crude row, gold = 11,772 (2022: 2,943; 2023: 8,829). MATCH.
- **R2 — Category tally**: bronze `measureid` values `{BINGE, CSMOKING, LPA, SLEEP}` map 1:1 to gold `measure` enum values; `unmapped_count` = 0. MATCH.
- **R3 — Metric totals**: not applicable — these are modeled prevalence estimates, not additive counts.
- **R4 — Extremes reachability**: every bronze RISKBEH crude and age-adjusted global min/max is present in gold after dividing by 100. MATCH for all four measures.
- **R5 — Aggregate reconciliation**: not applicable — no sums, averages or derived aggregates are produced.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Topic reads CDC PLACES 2025 release, category `RISKBEH`. | Bronze inspection | CONFIRMED | `categoryid == 'RISKBEH'` for 12,408 rows; release filenames `places_*_2025_release_*.csv`. |
| C2 | docstring / contract | Four measures: binge_drinking (BINGE), current_cigarette_smoking (CSMOKING), no_leisure_time_physical_activity (LPA), short_sleep_duration (SLEEP). | R2 category tally | CONFIRMED | Bronze measure ids exactly `{BINGE, CSMOKING, LPA, SLEEP}`; gold enum matches. |
| C3 | docstring | Every measure covers adults 18 and older. | Contract/Manifest | CONFIRMED | `_places.MEASURES` population = "adults 18 and older" for all four; contract measure descriptions state this. |
| C4 | docstring | Bronze is the shared `data/bronze/health/cdc_places/places/` directory. | Path inspection | CONFIRMED | `src.utils.bronze_dirs` resolves to `data/bronze/health/cdc_places/places`. |
| C5 | docstring / contract | Key metric is `pct_adults`, crude prevalence as a proportion. | Contract + R4 | CONFIRMED | Contract `key_metric: pct_adults`, `unit: proportion`; values match bronze `data_value / 100`. |
| C6 | docstring / contract | 95% CI bounds `pct_adults_ci_lower` / `pct_adults_ci_upper` accompany the crude estimate. | Shadow recompute | CONFIRMED | All 11,772 crude rows have bounds; values match bronze CI / 100. |
| C7 | docstring / contract | `pct_adults_age_adjusted` and bounds exist on county rows only; NULL on tract rows. | Targeted probe | CONFIRMED | 636 county rows have all three age-adjusted columns; 11,136 tract rows have all three NULL. |
| C8 | docstring / contract | No `metric_component` or `pooled_rates` (modeled estimates, no published counts). | Contract | CONFIRMED | Contract contains neither `metric_component` nor `pooled_rates`. |
| C9 | docstring / contract | No state row. | Targeted probe | CONFIRMED | 0 bronze RISKBEH rows with `locationid = '13'`; 0 gold rows with both geographies NULL. |
| C10 | docstring / contract | `year` is the BRFSS survey year (2023 for three measures, 2022 for short_sleep_duration). | Targeted probe | CONFIRMED | Gold `group_by(measure, year)`: binge/smoking/inactivity = 2023; sleep = 2022. |
| C11 | docstring / contract | Measures are non-additive (one adult can have several behaviors). | Contract + logic | CONFIRMED | Contract declares `non_additive: [{column: measure, ...}]`. |
| C12 | docstring | Other five PLACES categories are filtered and recorded as `other_places_category`. | Manifest | CONFIRMED | `filtered_explicit_by_reason.other_places_category` = 111,671. |
| C13 | docstring | County age-adjusted rows are pivoted into the crude row and recorded as `age_adjusted_row_pivoted_into_crude_row`. | Manifest + recompute | CONFIRMED | Filter reason count = 636; equals 159 counties × 4 measures total age-adjusted rows. |
| C14 | docstring | No §4b masks; every estimate and bound is in [0,100] percent. | P3 + targeted probe | CONFIRMED | No out-of-range values; 0 rows outside crude/age-adjusted CI. |
| C15 | docstring | No duplicates at geography × measure × value type in bronze. | Targeted probe | CONFIRMED | `duplicate geography×measure×type` = 0. |
| C16 | manifest | `files_processed` lists the two release CSVs with correct row counts. | Manifest vs bronze | CONFIRMED | Tract file 111,359 rows; county file 12,720 rows. |
| C17 | manifest | `total_bronze` = 124,079; `total_gold` = 11,772; `total_filtered` = 112,307. | P5 | CONFIRMED | Totals match actual bronze and gold row counts. |
| C18 | manifest | Per-year bronze/gold/filtered counts: 2022 15,509/2,943/12,566; 2023 108,570/8,829/99,741. | R1 + P5 | CONFIRMED | Recomputed RISKBEH bronze + total bronze per year match; gold counts match. |
| C19 | manifest | `measure` map has zero unmapped values. | P2 | CONFIRMED | `unmapped_count` = 0; bronze ids exactly match map keys. |
| C20 | manifest | Coverage: 159 counties, 2,784 tracts with estimates, 12 special-use/water tracts without. | Targeted probe | CONFIRMED | Gold has 159 distinct counties, 2,784 distinct tracts; missing list matches manifest. |
| C21 | manifest | Per-measure ranges recorded in `risk_behavior_measure_ranges`. | R4 | CONFIRMED | Gold min/max for each measure equal bronze-derived min/max. |
| C22 | manifest | `age_adjustment_direction` recorded for county rows. | Targeted probe | CONFIRMED | Manifest lists median adjusted-minus-crude and county counts above/below crude. |
| C23 | contract | All prevalence metrics are `unit: proportion` bounded [0,1]. | Contract + validation | CONFIRMED | Quality checks `*_within_unit_interval` all `mustBe: 0`; validation passed. |
| C24 | contract | Quality checks enforce CI rules, geography rules, measure-year rules, coverage rules. | Validation + probes | CONFIRMED | `_validation.json` passed; targeted probes confirm 0 violations. |
| C25 | contract | `year_meaning` explains BRFSS-year-per-measure and warns against year-filtering. | Contract text | CONFIRMED | Contract contains the stated `year_meaning` text. |
| C26 | contract | Foreign keys to `counties` and `tracts` dimensions. | Contract + validation | CONFIRMED | Contract declares FKs; validation FK integrity passed. |
| C27 | contract | `limitations` accurately describe coverage, model basis, non-comparability, and age-adjustment. | Cross-check prose | CONFIRMED | Coverage numbers and 31 counties-outside-tract-range match manifest; prose aligns with bronze structure doc. |
| C28 | bronze structure | Percent scale 0–100; divide by 100 for gold. | R4 + shadow recompute | CONFIRMED | Gold values equal bronze / 100 to 3 decimal places. |
| C29 | bronze structure | Tract rows crude only; county rows crude + age-adjusted. | Targeted probe | CONFIRMED | Tract file `datavaluetypeid` = only `CrdPrv`; county file = `CrdPrv` + `AgeAdjPrv`. |
| C30 | bronze structure | No suppression markers/footnotes in Georgia rows. | P3 + targeted probe | CONFIRMED | 0 non-null footnote symbols/text in RISKBEH bronze. |
| C31 | bronze structure | 12 documented special-use/water tracts have no estimates. | Targeted probe | CONFIRMED | Exactly those 12 GEOIDs are absent from gold tract rows. |

## Code Findings

No silent-failure construct produced wrong data for this bronze:

- `_cast_values` uses `cast(..., strict=False)` but immediately raises `_fail` on any NULL or off-scale value, so non-numeric input is caught, not silently dropped.
- `_check_geography` uses `fill_null("")` on `locationid` before a regex match; an empty/NULL ID fails the pattern and triggers `_fail`.
- `to_gold` uses `replace_strict(mapping)` with no `default`, so an unexpected `measureid` would raise.
- The crude/age-adjusted join is preceded by anti-join checks that raise on any unpaired county row.
- Conditional geography columns in `to_gold` are safe because `level` is only ever `county` or `tract` (guarded by `_check_geography`).

## Required Fixes

None.

## Notes

- `schema_hash`: `39cacbc1bc865d42a472e127378901e655a05a65677de41aa94715e2a2e022e5`
- `_validation.json`: passed (`"passed": true`).
- No `read_loss` events.
- The manifest `files_processed[].year` is 2023 for both files because the helper records `max(year)` per file; the per-data-year counts are captured in `row_counts.by_year`.
