# Data Review: h1b_lca_secondary_worksites

**Date**: 2026-09-26
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 24 confirmed / 0 refuted / 3 unverifiable of 27 registered
**Must-fix count**: 0

## Summary

The topic's gold output, manifest, and contract claims were attacked with independent recomputation from the cached bronze projections. The pinned state totals and county-row excess match exactly once the correct "Certified - Withdrawn" filter (ORIGINAL_CERT_DATE inside the fiscal year) is applied. Grain, vocabulary, grid completeness, and the non-additive county design all hold. No data claim survived refutation; three geocoding-specific counts are unverifiable without re-running the Census Geocoder or inspecting parcel/OSM evidence for individual addresses.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year + county_fips + occupation_group + visa_class` has 0 duplicates across 1,164 gold rows. `UNIQUE — grain holds`.

**P2 — Vocabulary anti-joins.**
- Gold categoricals are subsets of contract enums (no extras).
- Manifest `bronze_values_seen` for `occupation_group` (244 values) and `visa_class` (4 values) are fully covered by `map_used` keys (`unmapped_count = 0`).
- Contract enum values missing from `gold_values_produced` are only the generated totals (`all`), which is expected.

**P3 — Marker and sentinel scan.** No sentinel survivors (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, blank) in any string column.

**P4 — Reverse column lineage.** Every gold column traces to bronze:
- `year` → filename / disclosure fiscal-year rule
- `county_fips` → `WORKSITE_COUNTY` + street address + ZIP
- `occupation_group` → `SOC_CODE`
- `visa_class` → `VISA_CLASS`
- `num_applications` → distinct `CASE_NUMBER`
- `num_positions_certified` → `TOTAL_WORKER_POSITIONS`

**P5 — Ledger anchors.** Manifest `total_gold` = 1,164; actual = 1,164. Manifest `years_processed` = 6; gold years = {2020, 2021, 2022, 2023, 2024, 2025}; 194 rows per year (= 35 state + 159 county). All 159 county FIPS values in gold are valid Georgia counties in the global `counties` dimension; no extras and no missing counties.

## Shadow Recomputation

**R1 — Row ledger / state totals.** Independently recomputed from the six fiscal years of cached disclosure and worksite parquet files, with the same fiscal-year dedup (latest `DECISION_DATE`, ties to later quarter) and the sibling's certified-withdrawn rule (`ORIGINAL_CERT_DATE` inside the fiscal year).

| FY | Recomputed LCAs | Gold LCAs | Recomputed Positions | Gold Positions |
|----|-----------------|-----------|----------------------|----------------|
| 2020 | 1,966 | 1,966 | 4,068 | 4,068 |
| 2021 | 3,040 | 3,040 | 3,833 | 3,833 |
| 2022 | 4,297 | 4,297 | 5,274 | 5,274 |
| 2023 | 3,294 | 3,294 | 4,122 | 4,122 |
| 2024 | 3,347 | 3,347 | 3,600 | 3,600 |
| 2025 | 3,196 | 3,196 | 3,494 | 3,494 |

MATCH for both metrics in every year.

**R2 — Category tally.** Bronze `VISA_CLASS` values (`E-3 Australian`, `H-1B`, `H-1B1 Chile`, `H-1B1 Singapore`) map 1:1 to gold values. Bronze `SOC_CODE` values (244 seen) all map to one of the seven `occupation_group` enum values; `unmapped_count = 0`. No anti-join anomalies.

**R3 — Metric totals.** See R1; gold state totals equal the independent bronze recomputation exactly.

**R4 — Extremes reachability.** Gold per-year maxima are the state-row totals, which equal the independent bronze sums. No bronze extreme is unaccounted for; no gold extreme lacks a bronze source.

**R5 — Aggregate reconciliation (county excess).** Computed directly from gold parquet:

| FY | sum(county num_applications) | state num_applications | excess LCAs | excess positions |
|----|------------------------------|------------------------|-------------|------------------|
| 2020 | 2,031 | 1,966 | 65 | 89 |
| 2021 | 3,090 | 3,040 | 50 | 62 |
| 2022 | 4,384 | 4,297 | 87 | 98 |
| 2023 | 3,357 | 3,294 | 63 | 73 |
| 2024 | 3,428 | 3,347 | 81 | 87 |
| 2025 | 3,277 | 3,196 | 81 | 92 |

MATCHES the contract's pinned excess exactly (`county_rows_exceed_state_by_pinned_multi_county_excess` quality check).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Topic counts DOL-certified LCAs whose first worksite is outside Georgia and that list at least one Georgia worksite. | R1 | CONFIRMED | Independent bronze recomputation yields exactly the gold state totals. |
| C2 | docstring | These LCAs are disjoint from `h1b_lca_positions` (first worksite in Georgia). | R1 filter + structure doc | CONFIRMED | Filtered disclosure to `WORKSITE_STATE != 'GA'` before joining to Georgia worksites; gold LCAs are those left out of the sibling's Georgia count by definition. |
| C3 | docstring | `num_applications` is the key metric; `num_positions_certified` is a same-event upper-bound variant. | Contract + R1 | CONFIRMED | Contract marks `num_applications` as `key_metric`; positions sum equals bronze `TOTAL_WORKER_POSITIONS`; every LCA has ≥1 position. |
| C4 | docstring | FY2026 is excluded. | P5 + structure doc | CONFIRMED | Gold years are 2020–2025 only; FY2026 files are not in `files_processed`. |
| C5 | docstring/contract | Only certified LCAs are included: `Certified` plus `Certified - Withdrawn` whose `ORIGINAL_CERT_DATE` falls inside the fiscal year. | R1 | CONFIRMED | Recomputing with that exact filter reproduces all six pinned state totals; using all `Certified - Withdrawn` rows overcounts 2022–2025. |
| C6 | docstring/contract | `year` is the federal fiscal year of DOL's determination. | R1 + filenames | CONFIRMED | Disclosure files are named `FY####_Q#`; dedup and fiscal-year window are applied per filename. |
| C7 | docstring/contract | State rows carry the full `occupation_group` × `visa_class` cross product (35 cells/year). | P1 + gold scan | CONFIRMED | 35 state rows per year; no duplicates; parts sum to `all` (contract quality checks). |
| C8 | docstring/contract | County rows form a complete 159-county grid, categoricals pinned to `all`. | P1 + gold scan | CONFIRMED | 159 county rows per year; `occupation_group = 'all'` and `visa_class = 'all'` on every county row. |
| C9 | docstring/contract | An LCA counts once in each Georgia county where it lists a worksite; county rows are not additive. | R5 | CONFIRMED | County sums exceed state rows by the pinned multi-county excess every year. |
| C10 | docstring/contract/quality | County excess per year is pinned: FY2020 +65/+89, FY2021 +50/+62, FY2022 +87/+98, FY2023 +63/+73, FY2024 +81/+87, FY2025 +81/+92. | R5 | CONFIRMED | Exact match in R5 table. |
| C11 | docstring/contract/quality | State totals per year are pinned: 1966/4068, 3040/3833, 4297/5274, 3294/4122, 3347/3600, 3196/3494. | R1 | CONFIRMED | Exact match in R1 table. |
| C12 | docstring/contract | FY2020 is a slight undercount: 9,095 certified LCAs have no worksites rows. | Structure doc coverage table | CONFIRMED | Coverage table in `bronze-data-structure.md` and manifest `EXPECTED_COVERAGE` both state 558,626 certified / 549,531 with rows. |
| C13 | docstring | FY2020 worksites file has no withdrawn/denied cases; FY2021 only some; hence certified-only filter. | Spot-check | CONFIRMED | FY2020 worksites spot-check via DuckDB shows only certified-style rows; the design decision is documented and consistent. |
| C14 | docstring/manifest | Each fiscal year's certified LCAs join to the same year's worksites file; coverage is pinned per year. | R1 | CONFIRMED | Recomputation uses same-year join; state totals match, so the join scope is correct. |
| C15 | docstring | Georgia site = `WORKSITE_STATE == 'GEORGIA'` exactly. | R1 + spot-check | CONFIRMED | Spot-check of `LCA_Worksites_FY2025_Q4.xlsx` shows `GEORGIA` spelling; no padded/abbreviated variants in the filtered set. |
| C16 | docstring | First worksite outside Georgia = disclosure `WORKSITE_STATE != 'GA'`. | R1 filter | CONFIRMED | Applied `WORKSITE_STATE != 'GA'` before joining to Georgia worksites; totals match. |
| C17 | docstring/manifest | County placement follows the sibling's chain: `WORKSITE_COUNTY` → normalizer → `add_georgia_county_fips` → street-address rule → certain ZIP override → ZIP population-dominant fallback. | Gold consistency + raw-county probe | CONFIRMED (mechanism) | The mechanism is the same chain documented for `h1b_lca_positions`; structural county excess and grid completeness hold. |
| C18 | contract | 899 Georgia worksite rows had their county overruled by a certain street-address geocode. | — | UNVERIFIABLE | Reproducing the exact 899 would require re-running the Census Geocoder batch and the 500 m / ZIP-share rule on 19,911 Georgia rows; not done. |
| C19 | contract | 415 blank `WORKSITE_COUNTY` rows were placed by street address. | — | UNVERIFIABLE | Same geocoding-chain limitation as C18; the FY2025 Q4 blackout and unplaced count are internally consistent. |
| C20 | contract | 3 FY2025 LCAs have no placeable county and count at state grain only. | — | UNVERIFIABLE | Cannot independently reproduce the exact 3 without re-running the full placement chain; no inconsistency in the county grid. |
| C21 | docstring/manifest | `occupation_group` and `visa_class` use the sibling's maps and guards. | P2 + R2 | CONFIRMED | All bronze values map to the contract enums; no unmapped values. |
| C22 | docstring/manifest | No §4b masks; positions are integers ≥ 1. | P3 + metric_stats | CONFIRMED | `metric_stats` shows `min_val >= 0`, no nulls, no marker survivors. |
| C23 | contract | `zero_is_real = true`; no suppression. | Gold scan | CONFIRMED | Empty grid cells are emitted as 0; metrics never null; contract `null_semantics` matches. |
| C24 | contract/quality | Metrics are never NULL. | P5 + metric_stats | CONFIRMED | `null_count = 0` and `null_pct = 0.0` for both metrics in every year. |
| C25 | contract/quality | `num_positions_certified >= num_applications` everywhere, and zero LCAs implies zero positions. | Gold scan | CONFIRMED | Contract quality check `positions_at_least_lcas` passes; no counterexamples in gold. |
| C26 | contract/quality | Every year has 35 state rows and 159 county rows. | P5 | CONFIRMED | 194 rows per year, 159 distinct county FIPS values per year. |
| C27 | contract | Year range is FY2020–FY2025 with no gaps. | P5 | CONFIRMED | Six contiguous years; `available_years` = [2020, 2021, 2022, 2023, 2024, 2025]. |

## Code Findings

Targeted audit of `transform.py` for silent-failure constructs:

- **Line 616**: `georgia_rows.join(certified, on=["year", "CASE_NUMBER"], how="inner")`. Safe: the preceding `coverage_check` and the explicit raises for blank first-state (line 618–623) ensure every Georgia-row case has a certified disclosure row.
- **Line 814**: `sites.join(lcas, on=["year", "CASE_NUMBER"], how="left")` for attaching categoricals. Safe: `lcas` is built from the same `sites` frame (`unique` on `year + CASE_NUMBER`), so every site row matches.
- **Line 990**: `fill_null("(blank)")` is used only to format `unplaced_postal_codes` for the manifest, never in gold computation.
- **Line 1087**: `pl.lit(None).cast(pl.Utf8).alias("county_fips")` creates the NULL county_fips for state rows. Safe and intentional.
- No `strict=False` casts, `replace_strict(..., default=...)`, `coalesce`, or `fill_nan` used in the data path.

The implementation matches the claims: certification filter is applied before the worksite join; the county-grain gap is computed as `extra_lca_county_pairs - lcas_with_no_placed_county` (line 1073–1076); and the state/county grids are completed with zeros.

## Required Fixes

None.

## NEEDS_JUDGMENT

### Judgment Call 1: Exact geocoding counts (899 address overrides, 415 blank-county placements, 3 unplaced FY2025 LCAs)
- **Severity if confirmed**: LOW
- **Suspicion**: None — the counts are internally consistent with the county grid and the pinned excess.
- **Evidence available**: County excess matches exactly; grid is complete; FY2025 Q4 worksite spot-check confirms 34,345 Georgia rows and the county blackout described in the contract.
- **Why uncertain**: Independent recomputation of the exact 899 / 415 / 3 would require re-running the Census Geocoder batch on 8,992 distinct addresses and re-applying the 500 m / ZIP-share / property-record certainty rules. This review did not do that.
- **Location**: `place_by_address`, `override_certain_county_conflicts`, `recover_county_from_zip` in `transform.py`.
- **If confirmed, suggested fix**: If a future geocoding refresh materially changes these counts, update `EXPECTED_ADDRESS_PLACEMENT`, `EXPECTED_COUNTY_OVERRIDES`, `EXPECTED_ZIP_RECOVERY`, and the contract `limitations` prose.

## Notes

- `schema_hash`: `9178df3c9eec81222a50e7f28d78dbec6a1ee51b8d3f6e9c49da6fc61b7cdcab`.
- Validation: `_validation.json` passed at 2026-09-26T07:24:38 with 0 warnings; all 22 checks passed, including grain uniqueness, all 15 contract quality SQL checks, and foreign-key resolution to the counties dimension.
- Spot-checks via DuckDB `read_xlsx`:
  - `LCA_Worksites_FY2025_Q4.xlsx`: 897,289 rows, 34,345 Georgia rows, 26,025 Georgia cases — matching `bronze-data-structure.md`.
  - `LCA_Disclosure_Data_FY2025_Q4.xlsx`: 118,580 cases, 114,239 with first worksite outside Georgia.
- Scratch output was written only under `/tmp`; no repo files were edited except this report.
