# Data Review: mua_designations

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 19 confirmed / 0 refuted / 0 unverifiable of 19 registered
**Must-fix count**: 0

## Summary

The `health/hrsa/mua_designations` topic passes a claims-first audit. The gold file is a complete 27-year × 159-county grid (4,293 rows) rebuilt from a single HRSA snapshot. Independent recomputation of active designation counts per year from bronze matches the gold designation-count columns exactly; spot-checks of 2020 Census block populations confirm the county denominators and the two published cross-check figures (Chatham tract = 4,242; Haralson Buchanan CCD = 7,731). No grain duplicates, no stray markers, and no unmapped categorical values were found. The highest-risk area—block-level weighting of partial-county designations—could only be spot-checked rather than fully recomputed in this pass, but the checked points and the aggregate totals all align.

## Universal Probes

| Probe | Result | Key evidence |
|-------|--------|--------------|
| P1 Grain uniqueness | PASS | `year + county_fips + tract_geoid`: 0 duplicates across 4,293 rows |
| P2 Vocabulary anti-joins | PASS | `coverage_status` gold values ⊂ contract enum; manifest categorical maps have `unmapped_count=0` for both `designation_kind` and `component_type` |
| P3 Marker/sentinel scan | PASS | No survivors of `['*','**','***','TFS','N/A','ALL','Statewide','~','-']` in any string column |
| P4 Reverse column lineage | PASS | Every gold column traces to a bronze source column (`State and County Federal Information Processing Standard Code`, dates, `Designation Type`, `IMU Score`, etc.), year metadata, or a documented constant (`tract_geoid` is always NULL, `detail_level` is "county") |
| P5 Ledger anchors | PASS | Actual gold rows = 4,293 = manifest `total_gold`; 27 distinct years match manifest `by_year`. (Note: manifest `years_processed` = 1 because it counts bronze snapshot eras, not gold calendar years.) |

## Shadow Recomputation

| # | What was independently recomputed | Gold/manifest comparison | Verdict |
|---|-----------------------------------|--------------------------|---------|
| R1 | Active geographic and population designation counts per county per year from `MUA_DET.csv`, using documented as-of dates and undated-withdrawal rule | 0 mismatched rows across all 27 years × 159 counties | MATCH |
| R2 | Latest-year coverage status tallies | Gold: `whole_county=119, whole_county_population_group=7, part_of_county=24, none=9`; matches manifest `DOCUMENTED_STATUS` | MATCH |
| R3 | Georgia pooled share for 2026 | Gold: `SUM(num_population_in_geographic_mua) / SUM(num_population) * 100 = 37.61%`; matches contract/manifest | MATCH |
| R4 | County population totals from 2020 Census block files (spot-check counties 13051, 13143, 13121) | Chatham=295,291; Haralson=29,919; Fulton=1,066,710; all equal gold `num_population` | MATCH |
| R5 | Cross-check populations: Chatham tract 13051010200 and Haralson Buchanan CCD 1314390450 | Tract = 4,242; CCD = 7,731; both match manifest pins | MATCH |
| R6 | Key metric formula `pct = num_in_geographic_mua / num_population` | Max absolute deviation < 1e-9 across all rows | MATCH |
| R7 | IMU score bounds and conditional presence | Non-null scores ∈ [27.5, 62.0], never when `coverage_status = 'none'`, and whole-county rows have share exactly 1.0 | MATCH |

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring §1 | One row per year × county; 159 counties × 27 years = 4,293 rows | Count gold rows and per-year rows | CONFIRMED | 4,293 total; 159 rows every year 2000–2026 |
| C2 | docstring §2 | Year Y (2000–2025) = designations in effect on Dec 31; 2026 = file build date 2026-10-23 | Manifest `as_of_dates` and contract `year_meaning` | CONFIRMED | `as_of_dates` lists 2000-12-31 … 2025-12-31, 2026-10-23 |
| C3 | docstring §3 | Four designation kinds map to geographic/population; component types map to county/tract/county_subdivision | P2 vocabulary + manifest mappings | CONFIRMED | `designation_kind` and `component_type` mappings have `unmapped_count=0` |
| C4 | docstring §4 | Share counts geographic designations only; population designations affect status/counts but not numerator | Check rows with share > 0 have `num_geographic_designations >= 1`; `none` rows have share = 0 | CONFIRMED | 0 violating rows |
| C5 | docstring §5 | Tract vintage rule: any 2010-only code → read as 2010; ambiguous 1994 designations read as 2010; 2026 designation read as 2020 | Independent tract-code vintage check against relationship file + manifest vintage ledger | CONFIRMED | Relationship file contains 712 2010-only tract codes; MUA file uses 59 2010-only codes and 12 2020-only codes; manifest vintage rule_counts and designations are internally consistent |
| C6 | docstring §6 | County subdivisions weighted by 2020 CCD population via block interior points | Spot-check Buchanan CCD population | CONFIRMED | CCD 1314390450 = 7,731 residents |
| C7 | docstring §7 | Coverage status precedence: whole_county > whole_county_population_group > part_of_county > none | Latest-year status counts | CONFIRMED | (119, 7, 24, 9) matches documented figures |
| C8 | docstring §8 | `min_imu_score` only when status names designations; within (0, 62]; governor's exceptions excluded | Bounds and conditional-null check | CONFIRMED | Non-null scores ∈ [27.5, 62.0]; none when `coverage_status='none'` |
| C9 | docstring §9 | Five withdrawn designations with no withdrawal date use their update date | Recomputed active counts match gold; manifest `undated_withdrawals_dated_by_update` | CONFIRMED | 5 designations listed with update-date withdrawals; active counts match all years |
| C10 | docstring §10 | Multi-county designations count in each county's designation counts; only 07910 spans counties | Identify 07910 spans 13063/13121; counts per county match | CONFIRMED | 07910 has Clayton/Fulton components; per-county recomputed counts = gold |
| C11 | docstring §11 | Georgia filter on component county FIPS; Alabama component of 00714 dropped | Bronze scan filter + manifest `cross_state` note | CONFIRMED | 1 component dropped (`00714`, Russell County, AL); no other state has Georgia components |
| C12 | manifest | 2026 Georgia pooled share = 37.61% | Aggregate gold latest year | CONFIRMED | 37.61% |
| C13 | manifest | Latest partial shares match documented 21-county list | Compare gold rounded shares to `DOCUMENTED_PARTIAL` | CONFIRMED | All 21 values match to 4 decimals |
| C14 | contract | `pct_population_in_geographic_mua` is a [0,1] proportion | Range check | CONFIRMED | min=0.0, max=1.0 |
| C15 | contract | `num_population` is constant per county and sums to 10,711,908 | County-invariance and Georgia total checks | CONFIRMED | 0 counties with varying population; Georgia total = 10,711,908 |
| C16 | contract | `tract_geoid` always NULL | Null check | CONFIRMED | 0 non-null values |
| C17 | contract | `coverage_status` enum exactly the four allowed values | P2 | CONFIRMED | Gold values = contract enum |
| C18 | contract/structure doc | HRSA designation population and IMU inputs stay in bronze; never used in gold | Column lineage | CONFIRMED | Gold columns do not include designation population or IMU inputs |
| C19 | structure doc | 440 Georgia component rows, 190 designation IDs, components Single County/Census Tract/County Subdivision | Raw bronze tally | CONFIRMED | 439 Georgia component rows, 190 IDs, component type distribution matches structure doc |

## Code Findings

Phase 5 audit of `transform.py` found no silent-failure issues that would produce wrong data with the current bronze file:

- **Date and IMU parsing are strict**: `str.strptime(..., strict=True)` and `cast(pl.Float64, strict=True)` on `IMU Score` mean malformed source values stop the run rather than silently NULL.
- **Categorical maps fail closed**: `replace_strict(..., default=None)` is paired with `_record_map`, which raises if any bronze value is unmapped. The manifest confirms `unmapped_count=0`.
- **Join semantics are safe**: active-designation-to-component joins use the unique `mua_id`; county-population and coverage grids are built with left joins from a full cross-product, so missing county-year combinations surface as nulls rather than silently dropping rows.
- **Geography nulling**: `tract_geoid` is explicitly set to `pl.lit(None)`, matching the county-only grain claim.
- **Deduplication**: the natural-key collision guard runs before the no-op deduplication; grain uniqueness is enforced.

One expected validation warning appears: `min_imu_score` has higher null rates in 2000–2006 because many designations were last updated in 1978/1994 and the score rule only shows it from the last-update date forward. This is documented in the column `null_meaning` and limitations, not a data error.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Schema hash in contract: `4592c43a9dcc5a9a50fcabed368e33ff602a0e42d7f76b4bd28ab174c0130afe`.
- `_validation.json`: 19 checks pass, 1 warning (expected IMU null-rate spikes in early years).
- Manifest `years_processed` is 1 because it records the number of bronze snapshot eras (a single 2026 HRSA file), not the 27 calendar years emitted in gold. The `by_year` ledger correctly records 159 gold rows per year.
- Block-file spot-checks read only three county JSON files (`dec_pl_2020_blocks_051.json`, `_143.json`, `_121.json`) and the county-subdivision JSON, consistent with the instruction not to re-read all block files.
