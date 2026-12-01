# Data Review: disability_status

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 454,720 gold rows and their 10 metric columns reconcile to the current bronze inputs; no transformation accuracy defects were found.

## Summary

- Review date: 2026-10-27 (America/New_York; artifact timestamps below are UTC).
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review.
- Artifact freshness: FRESH — all 240 JSON files match their profiled SHA-256 checksums and manifest entries. The current transform predates the manifest, and passing validation postdates it.
- Independently rebuilt the expected natural keys and metric values from raw JSON, without calling the topic transform or its calculation helpers: 454,720 rows, 4,547,200 metric-cell comparisons, zero mismatches. Counts compare exactly; floating results compare within absolute 1e-10 / relative 1e-12 tolerance.
- Inspected every file, every year and all four geography levels, including every batch and all special paths. The single schema era is consistent across 2020–2024.

## Files Reviewed

- Transform: `src/etl/census/acs/disability_status/transform.py` (lines 1–1562).
- Contract: `contracts/census/disability_status.odcs.yaml`.
- Bronze files: all 240 JSON files in `data/bronze/census/acs/disability_status/`: `acs5_{2020..2024}_{states,counties,districts,tracts}_b{1..3}.json` and `acs5subject_{2020..2024}_{states,counties,districts,tracts}_b{1..9}.json`.
- Bronze documentation: `data/bronze/census/acs/disability_status/bronze-data-structure.md` and the downloader's table/batch provenance declarations in `src/etl/census/acs/disability_status/download.py`.
- Gold files: all 20 Parquet files under `data/gold/census/disability_status/year={2020..2024}/`, each containing `states.parquet`, `counties.parquet`, `districts.parquet`, and `tracts.parquet`.
- Manifest: `data/gold/census/disability_status/_transform_manifest.json`.
- Validation report: `data/gold/census/disability_status/_validation.json`.
- Dimensions: `data/gold/education/_dimensions/districts.parquet` and `data/gold/_dimensions/{counties,tracts,demographics}.parquet`.
- Supporting instructions: `AGENTS.md` / `CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/census/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the cleaning standards/checklist and bronze/transform/review/fix/full-pipeline skill instructions.
- Supporting implementation: `src/etl/census/_readers.py`, `src/etl/census/acs/_acs.py`, and the relevant manifest, metadata, contract-emitter, contract-reader, validator and registry code.
- Census's current variable metadata was also checked against the pinned cell meanings: [B18101](https://api.census.gov/data/2024/acs/acs5/groups/B18101.html), [C18108](https://api.census.gov/data/2024/acs/acs5/groups/C18108.html), and [S1810](https://api.census.gov/data/2024/acs/acs5/subject/groups/S1810.html).

## Contract Verification

- Schema/parquet column match: PASS — all 20 files have the same 17 columns, in contract order. They are `year`, three geography FKs, `demographic`, `age_bracket`, `race_iteration`, and ten metrics.
- Column roles and grain: PASS — natural key is `(year, county_fips, district_code, tract_geoid, demographic, age_bracket, race_iteration)`. Exactly 454,720 distinct keys exist. State rows have no populated geography FK; each other level has exactly its own FK. Categoricals are non-null; geography nullability is intentional.
- Metric units and derived quality checks: PASS — `disability_rate` and `disability_rate_moe` use `proportion`; all count estimates/margins use `count`. Estimates and published count margins are Int64; the two aggregated C18108 margins are explicitly documented Float64 square roots. `disability_rate` is the sole key metric, with `num_with_disability` / `num_population` marked numerator / denominator. Bounds and non-negativity guards are present.
- Categorical enums: PASS — actual values, manifest outputs, and contract enums agree: demographic `{all,female,male}`; age `{all,under_5,5_17,18_34,35_64,65_74,75_plus}`; race iteration `{all,asian,black,hispanic,multiracial,native_american,other,pacific_islander,white}`.
- Detail levels and layout metadata: PASS — all four expected file types exist for each vintage, `default_detail=counties`, partition column `year`, path template `census/disability_status/year={year}/{detail}.parquet`, and 2020–2024 coverage agree with disk. No extra Parquet files or empty outputs exist.
- Foreign-key descriptors: PASS — county, tract and demographic references target global dimensions; district codes resolve to the education districts dimension through the shared dimension registry. All referenced keys resolve; no school/composite-school FK applies.
- Schema hash/version consistency: PASS — independently recomputed the contract schema hash, including ordered properties/types/roles/units/enums and grain: `647d06822af8af310d93337b586725600c6e638f369a704ae2c28b66bb89fd9b`. Version is `1.0.0`, appropriate for this new, unapproved topic. Authored declarations, emitted properties and actual schema agree.
- Served semantics: PASS — period estimates, overlapping vintages, civilian noninstitutionalized universe, age-specific disability questions, overlapping race iterations, published versus derived margins, zero-universe rates, total-only C18108 split, and district coverage restrictions are described. `non_additive` and dependent-filter declarations expose the race limitations to consumers.

## Validator Verification

- `_validation.json` fresh + passing: PASS — transform mtime `2026-10-28T02:36:16.400884+00:00`; manifest generation `2026-10-28T02:36:48.967752+00:00`; validation timestamp `2026-10-28T02:43:30.080120+00:00`; `passed=true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 26 checks pass, zero fail, zero warn. `contract_quality_sql` reports all 34 SQL checks passing, including 20 authored topic checks in addition to derived checks.
- Validator warnings explained: N/A — none were emitted.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover the rate/components identity and both completeness/null directions; numerator subset bounds; rate/MOE null and positivity conditions; published-margin presence/grid; derived-margin formula and mask eligibility; count-margin completeness; sex and age partition totals; C18108 split sum and total-only presence; race-row structural restrictions and subset bounds; complete 29-row sets; county/tract reconciliation to state; and geography-FK exclusivity. Source-only identities are additionally asserted before reshape.

## Manifest Verification

- Files processed coverage: PASS — exactly 240 current files, each once, with matching year, row count and ordered header. All JSON row widths are valid. No unacknowledged read-loss events exist.
- Categorical and recode coverage: PASS — each categorical records the same 29 source-cell-pair identifiers, all present in the bronze headers. All 87 source-pair-to-category assignments were reviewed; each `unmapped_count` is zero. These are pinned variable mappings, the Census-domain exception to label-based demographic normalization.
- Row-count reconciliation: PASS — 15,690 distinct source geography/year observations become 15,680 retained observations after ten documented SDU exclusions; `15,680 × 29 = 454,720`. Manifest counts equal disk counts for every year.
- Metric stats sanity: PASS — all ten metrics' per-year non-null/null counts, null fractions, minima, maxima and means agree with actual Parquet, allowing the manifest's four-decimal rounding. Stats are computed after the collision guard and deduplication.
- Mask accounting: PASS — independently counted all 36,011 raw served S1810 margin sentinels and all 2,162 derived rate margins above 1.0; grouped counts match the manifest by column and year. The latter counts are 405 / 419 / 462 / 450 / 426 for 2020–2024. Rows and valid component counts are retained.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all files are read. Each year has 48 files: 12 per level. Across all years there are 188,280 physical JSON data rows: 47,070 detailed-table rows plus 141,210 subject-table rows. These repeat geography keys across column batches and therefore represent 15,690 geography/year observations, not 188,280 independent observations.
- Filter accounting: PASS — only the two unmatched SDUs, `00003` (Fort Stewart) and `99999` (state remainder), are removed per year, before unpivoting: ten geography records, equivalent to 290 potential long rows. No metric-null, zero-population, age, sex or race rows are filtered. The shared helper logs and records these exclusions.
- Join accounting: PASS — independently keyed all twelve batches per group by the exact geography components. Every batch has unique keys, identical key sets and matching `NAME`; left and right unmatched counts are zero. The 2 detailed-family joins, 8 subject-family joins and 1 family-to-family join per group preserve row counts: 220 inner joins across 20 groups, with no multiplication. Each district mapping has 180 unique standard SDUs and 180 unique district codes; each 182-row left join stays 182 rows, with two unmatched left keys and no unmatched standard-district right keys, then the documented filter retains 180.
- Deduplication accounting: PASS — raw geography keys are unique within every file; the independently reconstructed pre-dedup long keys are unique. Gold has zero duplicate natural keys. Deduplication therefore removes zero rows; `sort_col=num_population` cannot choose among conflicting observations in this snapshot.
- Aggregation/unpivot accounting: PASS — each retained geography expands to 29 rows: 12 published B18101 sex-by-age cells, 9 S1810 aggregate cells and 8 S1810 race-iteration cells. C18108's three age bands collapse into two count estimates and their margins on the total row only. Their incompatible age bands are not introduced as overlapping categories. Concrete recomputations appear below.

Every physical file's count and header was checked against its own manifest entry. The following ledger groups those file checks by year and level; batch joins preserve the merged count shown, and deduplication removes zero rows throughout.

| Vintage | Source files | Merged state/county/district/tract geographies | Filtered SDUs | Gold state | Gold county | Gold district | Gold tract | Gold total |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2020 | 48 | 1 / 159 / 182 / 2,796 | 2 | 29 | 4,611 | 5,220 | 81,084 | 90,944 |
| 2021 | 48 | 1 / 159 / 182 / 2,796 | 2 | 29 | 4,611 | 5,220 | 81,084 | 90,944 |
| 2022 | 48 | 1 / 159 / 182 / 2,796 | 2 | 29 | 4,611 | 5,220 | 81,084 | 90,944 |
| 2023 | 48 | 1 / 159 / 182 / 2,796 | 2 | 29 | 4,611 | 5,220 | 81,084 | 90,944 |
| 2024 | 48 | 1 / 159 / 182 / 2,796 | 2 | 29 | 4,611 | 5,220 | 81,084 | 90,944 |
| Total | 240 | 15,690 observations before exclusions | 10 | 145 | 23,055 | 26,100 | 405,420 | 454,720 |

Manifest `total_filtered=0` is its shared `max(bronze-gold,0)` field, which is zero for this expanding transform. Actual exclusions are correctly recorded in `total_filtered_explicit=10`; the row ledger uses that explicit count. The per-year expansion is `90,944 / 3,138 = 28.9815168897`, exactly `29 × (3,138-2) / 3,138`.

Per year, the categorical dispositions are 3,136 rows for each of the 21 sex-by-age combinations at race `all`, plus 3,136 rows for each of eight race iterations at sex/age `all`. Thus demographic `all` has 47,040 rows, each sex has 21,952; age `all` has 34,496 rows, each specific age has 9,408; race `all` has 65,856 rows, and each specific race has 3,136. The independently reconstructed key sets match every actual partition exactly.

### Field-level lineage and exclusions

| Gold field(s) | Bronze source and transformation | Disposition |
| --- | --- | --- |
| `year` | Vintage parsed from each batch filename | Preserved as Int32; end year, not an annual point estimate |
| `county_fips` | `state + county`, county rows only | Five-character string; other levels NULL |
| `district_code` | Unified SDU joined to standard districts' `district_census_id` | 180 mapped codes; two documented exclusions |
| `tract_geoid` | `state + county + tract`, tract rows only | Eleven-character string; county FK is NULL on tract rows |
| `demographic`, `age_bracket` | B18101 cell positions and S1810 sex/age rows | Exact canonical sex keys and six mutually exclusive age bands plus totals |
| `race_iteration` | S1810 rows 005–012 | Eight iterations; `white` uses non-Hispanic White row 011, `hispanic` uses any-race row 012 |
| `num_population`, `num_population_moe` | B18101 group E/M on 12 sex/age cells; S1810 C01 E/M on 17 aggregate/race cells | Published counts and margins retained exactly |
| `num_with_disability`, `num_with_disability_moe` | Corresponding B18101 with-disability E/M or S1810 C02 E/M | Published counts and margins retained exactly |
| `disability_rate` | With-disability estimate divided by population estimate | Unrounded fraction; NULL only for zero universe in this snapshot |
| `disability_rate_moe` | S1810 C03 M / 100 for 17 published cells; Census proportion/boundary calculation from B18101 E/M for 12 sex/age cells | Published scale conversion or independent formula verified; invalid derived margins NULLed |
| `num_one_disability`, `num_two_plus_disabilities` | C18108 E cells 003+007+011 and 004+008+012 | Three disjoint age bands summed; total row only |
| C18108 split `_moe` siblings | Corresponding C18108 M cells | Square root of summed squared margins; only the largest margin among zero-estimate cells enters |
| `NAME`, raw geography components/SDU | Join verification / FK assembly inputs | Dimension attributes and redundant identifiers excluded from facts |
| B18101/C18108 no-disability estimates and cells | Complements of served with-disability counts | Deliberately not served; 188,280 B18101 and 47,070 C18108 with/without identities independently pass |
| S1810 C03 E | Published rounded percentages | Used to verify row pairing; unrounded rate derived from served counts |
| S1810 row 004 | White race-alone count including Hispanic members | Deliberately unserved under the shared race-iteration vocabulary; read and used in race-partition assertions |
| S1810 rows 019–069 | Disability-type family | Read and batch-checked; out of scope for this topic, assigned to `disability_by_type` |

### Exhaustive source reconciliations

Independent raw-JSON checks produced zero failures for: 15,690 B18101 male/female totals; 31,380 within-sex age partitions; 188,280 with/without identities; 15,690 C18108/B18101 totals; 15,690 C18108 age partitions; 47,070 C18108/B18101 age-total matches; 47,070 one-plus-two-or-more/with-disability matches; 47,070 C18108 within-band partitions; 282,420 S1810 aggregate/B18101 sum matches; and 31,380 S1810 race-alone partitions. All 230,719 rateable S1810 cells are within 0.15 percentage point of the corresponding count ratio. All 36,011 zero-universe published cells have the expected percent and margin annotation codes.

County sums and tract sums separately match the state for every one of the 145 year × sex × age × race groups and each applicable count estimate. District sums are intentionally not required to match the state because the two Census-only SDUs are excluded.

## Reconciliation Checks

- Artifact freshness: PASS — all profiled checksums, inventories, schemas and years agree; transform mtime precedes generation and validation follows it.
- Contract freshness: PASS — emitted contract agrees with current authored declarations and Parquet; no legacy metadata dependency was used.
- Year coverage: PASS — exactly 2020–2024 at every level, with identical per-batch header signatures across vintages.
- Row preservation: PASS — all source observations are accounted for as retained, reshaped, aggregated or explicitly excluded; no unexplained loss/multiplication.
- Column coverage: PASS — every served key, categorical, count, rate and margin has explicit source lineage; exclusions are explained above.
- Recode accuracy: PASS — all 29 source-pair mappings for each categorical agree with the actual cells and Census labels; no fallback or fabricated category exists.
- Asian-family demographic recodes (§5b): PASS — S1810 provides Asian-only row 007 and separate NHPI row 008; gold keeps `asian` and `pacific_islander` on `race_iteration` and creates no combined rollup.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — the demographic FK contains only mutually exclusive male/female plus `all`. Overlapping race iterations use a separate categorical with explicit non-additivity, not the demographics FK.
- Demographic collision aggregation before dedup (§5): N/A — one pinned observation per sex/age/race key; no raw-label collisions occur.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order follows this sequence in all files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no raw SDU/crosswalk IDs or names survive; the permitted tract GEOID is the geography FK.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — relevant count and rate names follow the shared vocabulary; education-only concepts are absent.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or academic-subject axis. Census variable-to-demographic mapping follows the documented domain exception.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — sex, age and race are row values; metrics form one disability-status family. The total-only disability-number split is a documented subset partition.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 180 districts, 159 counties, 2,796 tracts and 3 demographic keys resolve; no school key applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — correct grain, rate components, total values, value coverage, dependent filters and race non-additivity are exposed.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — string IDs preserve zeros; Int32 year / Int64 counts / Float64 rates and derived margins match declarations; sentinels become NULL without row loss; geography nulling uses shared rules; masking is logged, counted and documented; pre-export validation and null-rate checks precede export; generic validation is the last transform step. Strict numeric parsing is intentional and valid for these completely numeric raw cells.

## Spot Checks

### Check 1: Earliest vintage, published state total

- Bronze: `data/bronze/census/acs/disability_status/acs5subject_2020_states_b1.json` has S1810 C01 row 001 `10,321,846 ±1,943`; `acs5subject_2020_states_b3.json` has C02 row 001 `1,286,329 ±10,450`; `acs5subject_2020_states_b6.json` has C03 row 001 margin `0.1` percentage point.
- Transform path: aggregate row map at lines 262–267; `to_long`, lines 1085–1112.
- Gold: `data/gold/census/disability_status/year=2020/states.parquet`, sex/age/race all `all`: rate `0.1246219910663267`, rate MOE `0.001`, exact published count estimates and margins.
- Result: MATCH — published cells preserved; margin scale converted; rate equals `1,286,329 / 10,321,846`.

### Check 2: Latest vintage and collapsed C18108 counts/margins

- Bronze: `data/bronze/census/acs/disability_status/acs5_2024_states_b3.json`: one-type estimates/margins `(95,032, 3,211)`, `(413,496, 5,141)`, `(255,724, 3,655)`; two-or-more `(33,253, 1,948)`, `(319,869, 5,879)`, `(292,517, 4,645)`.
- Transform path: C18108 band map, lines 300–304; split aggregation and total-only assignment, lines 1060–1068 and 1090–1116.
- Gold: `data/gold/census/disability_status/year=2024/states.parquet`, total row: one-type `764,252 ±7,078.094870796802`; two-or-more `645,639 ±7,741.664549694723`; with-disability `1,409,891` of `10,746,448`, rate `0.1311960007622984`.
- Result: MATCH — `95,032+413,496+255,724=764,252`; `sqrt(3211²+5141²+3655²)=7,078.094870796802`; corresponding two-or-more calculation matches; `764,252+645,639=1,409,891`. All four split metrics are NULL on non-total rows.

### Check 3: Sex-by-age derived rate and interior margin

- Bronze: `data/bronze/census/acs/disability_status/acs5_2024_counties_b1.json`, Appling County (`state=13`, `county=001`), B18101 male under 5: population `501 ±93`, with-disability `24 ±38`.
- Transform path: pinned B18101 cells, lines 233–245; derived rate/MOE, lines 1073–1084 and 1102–1112.
- Gold: `data/gold/census/disability_status/year=2024/counties.parquet`, `(county_fips=13001, demographic=male, age_bracket=under_5, race_iteration=all)`: rate `0.04790419161676647`, margin `0.07532523110779407`.
- Result: MATCH — `24/501`; `sqrt(38²-(24/501)²×93²)/501`. Counts and their margins are unchanged.

### Check 4: Published sentinel and zero universe

- Bronze: `data/bronze/census/acs/disability_status/acs5subject_2020_counties_b1.json`, Appling County, S1810 C01 row 007 population `0 ±22`; corresponding C02 in `acs5subject_2020_counties_b4.json` is `0 ±22`; C03 in `acs5subject_2020_counties_b7.json` has margin `-222222222.0`.
- Transform path: raw sentinel masking, lines 1141–1145; zero-denominator rate logic, lines 1102–1107; published margin conversion, line 1089.
- Gold: `data/gold/census/disability_status/year=2020/counties.parquet`, county `13001`, sex/age `all`, race `asian`: both counts `0`, both count margins `22`, rate and rate margin NULL.
- Result: MATCH — row retained; annotation removed; zero estimates preserved without inventing a rate.

### Check 5: Boundary model margin above 1.0

- Bronze: `data/bronze/census/acs/disability_status/acs5_2020_counties_b1.json`, Stewart County (`13259`), male under 5: population `4 ±16`, with-disability `0 ±20`.
- Transform path: `moe_ratio` call, lines 1078–1084; derived-margin masking, lines 1129–1132.
- Gold: `data/gold/census/disability_status/year=2020/counties.parquet`, male/under_5/race `all`: rate `0.0`, margin NULL; estimates `0` and `4`, margins `20` and `16` retained.
- Result: MATCH — vintage weight 18 gives `R=0.5`, model margin `1.645×sqrt(0.5×0.5×18/4)=1.7447859825778058`; only this invalid derived margin is NULLed and counted.

### Check 6: Addition-form fallback

- Bronze: `data/bronze/census/acs/disability_status/acs5_2020_tracts_b2.json`, Clarke tract `13059140400`, female 75+: B18101 population `32 ±30`, with-disability `17 ±15`.
- Transform path: sex/age cell construction and shared ratio helper, lines 1075–1084.
- Gold: `data/gold/census/disability_status/year=2020/tracts.parquet`: rate `0.53125`, margin `0.6839424333942629`.
- Result: MATCH — `15×32 <= 17×30` selects the addition form; `sqrt(15²+(17/32)²×30²)/32` reproduces gold.

### Check 7: Asian and Pacific Islander separation

- Bronze: `data/bronze/census/acs/disability_status/acs5subject_2024_states_b1.json` and `acs5subject_2024_states_b4.json`: S1810 row 007 population `493,374`, with-disability `33,843`; row 008 population `7,284`, with-disability `874`. Row 011, used for `white`, is explicitly non-Hispanic White in Census metadata.
- Transform path: race map, lines 270–279, and race-only row construction, lines 340–342.
- Gold: `data/gold/census/disability_status/year=2024/states.parquet`, all sexes/ages: `asian` rate `0.06859502122122366`; `pacific_islander` rate `0.11998901702361339`; component counts match their respective source cells.
- Result: MATCH — separate source buckets remain separate; no combined Asian/Pacific Islander row exists. Race iterations never enter the demographic FK.

### Check 8: School-district lookup

- Bronze: `data/bronze/census/acs/disability_status/acs5subject_2024_districts_b1.json` and `acs5subject_2024_districts_b3.json`, Troup SDU `00001`: population `68,990 ±664`, with-disability `11,523 ±970`.
- Transform path: geography assembly and `_acs.sdu_to_district_code`, lines 1146–1148; standard-only dimension lookup in `src/etl/census/acs/_acs.py`.
- Gold: `data/gold/census/disability_status/year=2024/districts.parquet`, district `741`, total row: matching counts/margins, rate `0.1670242064067256`, published rate margin `0.014`; county and tract FKs NULL.
- Result: MATCH — the unique standard-district mapping preserves the observation and creates no charter copies.

### Check 9: Explicitly excluded Census-only districts

- Bronze: `data/bronze/census/acs/disability_status/acs5_2024_districts_b1.json`: Fort Stewart SDU `00003`, population `6,079 ±612`; state remainder SDU `99999`, population `7,399 ±637`.
- Transform path: district-only filtering at line 1148 through the shared standard-district lookup.
- Gold: `data/gold/census/disability_status/year=2024/districts.parquet` has exactly 180 mapped districts and 5,220 rows; neither unmatched SDU is assigned a district key. Both remain part of the separately published state population, as expected.
- Result: MATCH — valid, documented exclusion; exactly two source geography records removed, not silently relabeled or duplicated.

### Check 10: Zero-estimate rule in an aggregated margin

- Bronze: `data/bronze/census/acs/disability_status/acs5_2020_tracts_b3.json`, Clarke County tract 301.01 (`13059030101`), C18108 two-or-more cells 004/008/012: estimates `[0,0,0]`, margins `[14,14,14]`.
- Transform path: `moe_sum(..., estimates=...)`, line 1067, assigned only to the total row.
- Gold: `data/gold/census/disability_status/year=2020/tracts.parquet`, total row: `num_two_plus_disabilities=0`, margin `14.0`.
- Result: MATCH — only the largest zero-cell margin enters, preserving the published zero-cell uncertainty rather than inflating it to `sqrt(3×14²)`.

## Notes

- The review was independent: no prior Claude or Codex report was read. Only this report was written; the transform, contract, bronze, gold, manifest, validation report and approval tracker were left unchanged.
- The saved validation output was inspected rather than regenerated, preserving the audit's read-only scope. Independent recomputations and source accounting ran in memory.
- The explicit exclusion of S1810 White-alone-including-Hispanic row 004 is consistent with this topic's documented choice of the shared nine-value race-iteration vocabulary; its optional raw category is still checked in source reconciliation. C18108's age-specific split is intentionally collapsed to total-only companion metrics, as permitted by the bronze structure report. Neither choice creates unsupported sex/age/race crosses.
- Snapshot SHA-256: transform `e30028278d1843db3059576061b49b382c7e105c2603df0619b7dea90c2d86c5`; contract file `30262b49e1056b5c9996be1550911cedfa07b2f720b8b5e460a9700c85828246`; manifest `2ab5a44e40d7b387eeda045feb707081ee6917b4cf3f74ee02d7b6fd84fdf6ae`; validation `b7122f90c831c9bf97669f4a833b8baf0a9e31216146b89d0556940f69d665eb`.
