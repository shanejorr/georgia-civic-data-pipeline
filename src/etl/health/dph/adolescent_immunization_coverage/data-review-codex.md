# Data Review: adolescent_immunization_coverage

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction from all 56 embedded widgets matches all 13,104 gold rows: no missing or extra keys, duplicate keys, metric differences, or county-flag differences. No accuracy fix is required in `transform.py`.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all eight bronze checksums match their profile; the transform and shared reader predate the manifest, and passing validation postdates it.
- Method: inline Python extracted the application/json htmlwidgets from the eight HTML files without printing the HTML or embedded image assets. An independent reconstruction identified tables by their actual headers, used explicit source-label maps and the counties dimension, and compared every gold key, both metrics, and the county flag. The transform's output functions were not used to construct the expected rows.

## Files Reviewed

- Transform: `src/etl/health/dph/adolescent_immunization_coverage/transform.py`
- Shared widget reader: `src/etl/health/dph/_immunization.py`
- Contract: `contracts/health/adolescent_immunization_coverage.odcs.yaml`
- Bronze files: all eight `data/bronze/health/dph/adolescent_immunization_coverage/Adolescent Immunization Report {YYYY}.html`, YYYY = 2018 through 2025; 15,616,998–15,695,203 bytes each. Each contains six DT tables and one Georgia Totals chart.
- Bronze profile: `data/bronze/health/dph/adolescent_immunization_coverage/bronze-data-structure.md`
- Gold files: all 16 `data/gold/health/adolescent_immunization_coverage/year={YYYY}/{counties,states}.parquet`, YYYY = 2018 through 2025.
- Manifest: `data/gold/health/adolescent_immunization_coverage/_transform_manifest.json`
- Validation report: `data/gold/health/adolescent_immunization_coverage/_validation.json`
- Dimension: `data/gold/_dimensions/counties.parquet`; county and tract FK descriptors in the contract.
- Supporting code: relevant county crosswalk, deduplication, geography-nulling, manifest, contract-emission, and generic validation utilities in `src/utils/`.
- Supporting guidance: `CLAUDE.md` / its `AGENTS.md` symlink, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` B5, and the cleaning standards/checklist and bronze/transform/review/fix/pipeline skill instructions.
- Independence: no prior Claude or Codex review was read before forming these findings.

## Contract Verification

- Schema/parquet column match: PASS — all 16 files have exactly the 11 declared columns, in contract order. The current transform's `contract_columns()` and `STANDARD_COLUMNS` agree with that order.
- Column roles and grain: PASS — natural key is `(year, county_fips, tract_geoid, race, ethnicity, birth_year, insurance_type, vaccine)`. The boolean flag is excluded from grain; no surrogate key or fabricated cross-breakdown rows appear.
- Metric units and derived quality checks: PASS — `pct_up_to_date` is the sole key metric, `unit: proportion`; `num_adolescents` is `Int64`, `unit: count`, and the denominator component. DPH does not publish a numerator; none is fabricated. The [0,1] and nonnegative checks are present and pass.
- Categorical enums: PASS — observed values exactly match the emitted race, ethnicity, birth-year, insurance, and vaccine enums, including the deliberately supplied `all` constants. Boolean and county FK values are appropriately represented without string categorical enums.
- Detail levels and layout metadata: PASS — `states` and `counties`, default `counties`, year partitioning, local/S3 paths, path template, available years 2018–2025, and empty year-gap list match disk.
- Foreign-key descriptors: PASS — `county_fips` points to global counties and `tract_geoid` to global tracts; all 159 populated county keys resolve. Tract is always NULL, as required for this source.
- Schema hash/version consistency: PASS — version `1.0.0`; independently recomputed schema hash is `376cb774a2324d764d4cd2a5b1e77365e440a5de610d581508581eef09cb1311`, matching the contract. All 14 authored quality checks match their emitted SQL entries after normal emitter whitespace/percent escaping and addition of `type: sql`.
- User-visible semantics: county coverage excludes records without an assignable county; statewide counts include them. Race includes Hispanic people within their reported race, while ethnicity is a separate, uncrossed breakdown. The contract explains those distinctions and declares insurance overlap and repeated vaccine denominators non-additive.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T05:27:16.760234+00:00`; validation timestamp `2026-10-28T05:27:59.788926+00:00`, `passed: true`. Transform mtime `05:24:33 UTC`, shared reader `05:19:11 UTC`, and contract mtime `05:27:16 UTC` are coherent with that run.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 validator results pass, zero failures or warnings. Independently executing every contract SQL check against actual gold also passes: 13,104 rows for `non_empty`, zero violations for each of the other 21 SQL checks.
- Validator warnings explained: N/A — no warnings and no metric NULLs.
- §15b quality-check coverage: PASS — checks cover statewide count partitions, count-weighted shares, insurance bounds, county/state coverage difference, nine vaccines and one denominator per group, one-way breakdown structure, birth-year cohorts, county completeness, series bounds, flag placement/constancy, metric completeness, the year floor, and always-NULL tracts. Source-only district/UNKNOWN reconciliation is additionally enforced before export.

## Manifest Verification

- Files processed coverage: PASS — 56 logical entries = eight files × seven sections. Each actual table's headers and row count match its manifest entry; the chart is correctly accounted as one statewide group with nine vaccine values. One schema era, 2018–2025.
- Categorical and recode coverage: PASS — all seven recorded categorical maps have `unmapped_count: 0`. Actual source distinct sets and every map entry were checked: 18 chart/table vaccine labels -> 9 vaccines; 7 race labels; 3 ethnicity labels; 12 birth years across reports; 7 insurance labels; 159 county names; and the two flag values (`*`, empty). Manifest produced values agree with gold; the `all` constants are additional documented totals, not unmapped source labels.
- Row-count reconciliation: PASS — 1,616 source groups, 160 explicitly excluded groups, and 13,104 gold rows. Each year `(202 - 20) × 9 = 1,638`. `total_filtered: 0` is the shared tracker's nonnegative bronze-minus-gold statistic after expansion; the actual exclusions are correctly recorded separately as `total_filtered_explicit: 160` and by reason. Nothing is silently lost.
- Metric stats sanity: PASS — per-year minima, maxima, NULL counts, and rounded means match actual gold. Overall `pct_up_to_date` spans 0.041–1.000 and `num_adolescents` 44–1,133,110; both have zero NULLs. No impossible source values need masking on these inputs.
- Read loss: PASS — every DT column array has the expected, equal length; raw and parsed values agree with the shared reader. No ragged tables or read-loss events exist. The omitted `read_loss` section means zero events.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all eight HTML files are processed. Each has race 7, ethnicity 3, birth year 5, insurance 7, district 19, county 160, plus one statewide chart group. No other bronze data file or unexpected gold parquet exists.
- Filter accounting: PASS — per year, 19 health-district rows are excluded because health district is not a supported fact geography, and exactly one UNKNOWN county row is excluded because it has no county FK. Its people remain included in the published statewide data. Total exclusions: 152 district groups + 8 UNKNOWN county groups.
- Join accounting: PASS — both county mapping stages are many-to-one with unique lookup keys. The counties dimension has 159 distinct normalized names and 159 distinct FIPS codes. Mapping 159 unique source names returns 159 rows; joining the 1,272 county/year groups returns exactly 1,272, with zero unmatched left keys, unused Georgia dimension keys, or multiplied rows. Unpivoting produces 11,448 county/vaccine rows. The reconciliation joins pair nine unique aggregate vaccine rows with nine unique statewide chart vaccines; all six source partitions cover all nine vaccines each year, so there are no unmatched or multiplied reconciliation keys.
- Deduplication accounting: PASS — independently reconstructed pre-dedup grain has 13,104 unique keys and actual gold has the same 13,104 unique keys. No conflicting or identical duplicate source keys are collapsed; the documented descending-denominator tie-break is unused.
- Aggregation/unpivot accounting: PASS — 23 statewide groups × 9 = 207 rows/year; 159 county groups × 9 = 1,431 rows/year. All nine source percentage cells survive for every retained group, with the same denominator repeated. There is no aggregation or row collapse used to create gold; the statewide total is taken directly from the chart. Weighted calculations below are reconciliation checks, not replacement gold observations.

### Ledger by report year

All rows in this table refer to source groups before expansion, except the final two columns.

| Report | Source groups | District groups excluded | UNKNOWN group excluded | Retained state groups | Retained county groups | Gold state rows | Gold county rows |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2018 | 202 | 19 | 1 | 23 | 159 | 207 | 1,431 |
| 2019 | 202 | 19 | 1 | 23 | 159 | 207 | 1,431 |
| 2020 | 202 | 19 | 1 | 23 | 159 | 207 | 1,431 |
| 2021 | 202 | 19 | 1 | 23 | 159 | 207 | 1,431 |
| 2022 | 202 | 19 | 1 | 23 | 159 | 207 | 1,431 |
| 2023 | 202 | 19 | 1 | 23 | 159 | 207 | 1,431 |
| 2024 | 202 | 19 | 1 | 23 | 159 | 207 | 1,431 |
| 2025 | 202 | 19 | 1 | 23 | 159 | 207 | 1,431 |

Per-year retained statewide rows by source: chart 9; race 63; ethnicity 27; birth year 45; insurance 63. No birth-year, category, or detail-level slice disappears.

| Report | State cohort N | County-assigned cohort | Excluded UNKNOWN cohort | Flagged counties |
|---|---:|---:|---:|---:|
| 2018 | 1,094,882 | 535,366 | 559,516 | 82 |
| 2019 | 1,111,064 | 558,149 | 552,915 | 75 |
| 2020 | 1,127,763 | 563,920 | 563,843 | 75 |
| 2021 | 1,133,110 | 557,472 | 575,638 | 82 |
| 2022 | 1,129,763 | 543,555 | 586,208 | 93 |
| 2023 | 1,121,935 | 522,820 | 599,115 | 105 |
| 2024 | 1,109,996 | 464,056 | 645,940 | 130 |
| 2025 | 1,014,890 | 455,902 | 558,988 | 135 |

For every year and vaccine, each of the six source partitions (race, ethnicity, birth year, insurance excluding Any Public, districts, counties including UNKNOWN) sums to the chart's N. Their 432 count-weighted share comparisons differ from the published chart shares by at most 0.000797838731, below the 0.001 rounding tolerance.

### Field-level lineage

| Gold field | Bronze / rule | Disposition and verification |
|---|---|---|
| `year` | Report filename, caption and methods birth-date interval | Same report year, `Int32`; all eight years checked. |
| `county_fips` | County table `County` -> counties dimension | All 159 names mapped exactly; NULL on statewide rows; UNKNOWN excluded explicitly. |
| `tract_geoid` | Health domain key shape | Documented always-NULL string; no fabricated tract geography. |
| `race` | Race table `Race` | Seven explicit recodes, `all` elsewhere; no shared demographic FK with different ethnicity semantics. |
| `ethnicity` | Ethnicity table `Ethnicity` | Three explicit recodes, `all` elsewhere. |
| `birth_year` | Birth-year table `Birth Year` | Identity conversion to four-digit string, five source years per report; `all` elsewhere. |
| `insurance_type` | Insurance table `Insurance Type` | Seven explicit recodes; overlapping Any Public retained with non-additivity declared. |
| `vaccine` | Nine percentage headers / nine chart labels | Exhaustively checked maps; one row per vaccine. |
| `pct_up_to_date` | Percentage cell / chart display text | Percent removed, divided by 100, float noise rounded; every value matches independently parsed source to 1e-12. Chart numeric values also agree with displayed text. |
| `num_adolescents` | `Total by ...`; chart title N for state total | Commas removed, exact integer preserved and repeated per vaccine; no numerator invented. |
| `is_population_mismatch` | County table `Flag` | `*` -> true, empty -> false; NULL on statewide rows; all flags match. |

The remaining source fields are accounted for: District labels/totals/flags belong to the excluded health-district geography; County/District names are not stored as fact labels; widget captions and methods are provenance and semantic guards. The bronze profile's proposed shared `demographic` mapping is correctly superseded by separate race and ethnicity categoricals because these source groups do not match the shared dimension's race/ethnicity convention.

## Reconciliation Checks

- Artifact freshness: PASS — independent SHA-256 checks and `scripts/check_bronze_freshness.py health dph adolescent_immunization_coverage` both confirm all eight current files, with no unanalyzed files.
- Contract freshness: PASS — current authored columns and quality declarations match contract and actual parquet; no `_metadata.json` dependency.
- Year coverage: PASS — source, manifest, contract and gold all cover exactly 2018–2025, one structure throughout.
- Row preservation: PASS — exact set reconciliation of all 13,104 expected and actual grain tuples; zero missing, extra or duplicate tuples.
- Column coverage: PASS — every source fact field and every gold field has a verified disposition above.
- Recode accuracy: PASS — all source distinct values and map entries checked; no fallback-generated category or accidental NULL.
- Asian-family demographic recodes (§5b): PASS — every report separately publishes Asian and Native Hawaiian or Other Pacific Islander. Gold keeps `asian` and `pacific_islander`, with no combined rollup.
- Demographic mutual exclusivity (§5a): PASS — race and ethnicity remain separate one-way axes; each partition sums exactly to N. Insurance overlap is explicit, preserved from source, and declared non-additive.
- Demographic collision aggregation before dedup (§5): N/A — no shared `demographic` FK and no label collisions or row collapse.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): FAIL, cosmetic only — the nongrain boolean `is_population_mismatch` follows the two metrics. The geography prefix, grain categorical order, and contract/parquet alignment are correct; this does not change keys, values or joins. See Needs Follow-up.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, source names, or dimension-only crosswalk attributes. County FIPS and tract GEOID are the required health geography FKs.
- Canonical column vocabulary (§16): PASS — descriptive snake_case names, `num_` count prefix and `pct_` proportion; education-specific terminology does not apply.
- Shared categorical utilities (§10a): N/A — no grade or academic subject; county mapping uses the shared crosswalk. Source-specific race/ethnicity semantics justify topic-local categorical maps.
- Tidy long format (§9): PASS — nine source vaccine columns become one vaccine axis and one coverage metric.
- FK keys present in dimension tables (§13): PASS — all 159 county FIPS keys resolve; tracts have no populated key; no school, district or demographic FK.
- Contract-driven API semantics: PASS — declared natural grain, enums, totals, key metric, denominator, county joins and non-additive declarations represent the actual data. No intersection of uncrossed breakdowns is fabricated.
- Standards compliance: PASS for material accuracy — correct types, geography nulling, scale, source suppression handling, field coverage, manifest provenance, pre-export checks and generic post-contract validation. Strict numeric parsing is safe on these actual inputs, which have no suppression or nonnumeric metric cells. Cosmetic order exception and unresolved source wording are separated below.

## Spot Checks

### Check 1: Earliest report, Asian and Pacific Islander remain distinct

- Bronze: `Adolescent Immunization Report 2018.html`, Data by Race: Asian N `34,626`, series `61.8%`; Native Hawaiian or Other Pacific Islander N `1,141`, series `73.3%`.
- Transform path: race maps at `transform.py:233`; `read_breakdown` at line 733 and `_long` at line 668.
- Gold: `year=2018/states.parquet`, `race=asian` -> `(num_adolescents=34626, pct_up_to_date=0.618)`; `race=pacific_islander` -> `(1141, 0.733)`, with vaccine `adolescent_series`, remaining breakdowns `all`, both geography keys NULL.
- Disposition: preserved and reshaped; no combined bucket added.
- Result: MATCH.

### Check 2: Latest report, youngest birth cohort and HPV scale

- Bronze: `Adolescent Immunization Report 2025.html`, Data by Birth Year, `2012`: N `189,877`, series `63.0%`, HPV `28.8%`.
- Transform path: `read_breakdown` at `transform.py:733`, identity birth-year map and `_long` at line 668.
- Gold: `year=2025/states.parquet`, `birth_year='2012'`, other breakdowns `all`: N `189877` on all nine vaccine rows; series `0.630`, HPV `0.288`.
- Disposition: preserved, typed and unpivoted; correct report-year/cohort relationship.
- Result: MATCH.

### Check 3: County lookup and star flag

- Bronze: `Adolescent Immunization Report 2025.html`, Data by County, FULTON: N `35,848`, series `58.9%`, Flag `*`.
- Transform path: `read_county` at `transform.py:769`, flag map at line 257, `resolve_county_fips` at line 945.
- Gold: `year=2025/counties.parquet`, `county_fips='13121'`, vaccine `adolescent_series`: `(num_adolescents=35848, pct_up_to_date=0.589, is_population_mismatch=true)`; all four breakdowns `all`, tract NULL.
- Disposition: preserved, county name replaced by its dimension FK and percentage scaled.
- Result: MATCH.

### Check 4: Small published cohort and a changing flag are retained

- Bronze: TALIAFERRO in the 2018 county table has N `60`, series `78.3%`, empty Flag; in 2025 it has N `44`, series `70.5%`, Flag `*`.
- Transform path: `read_county` at `transform.py:769`, strict count/percentage parsing in `_immunization.py`, county mapping at line 945.
- Gold: county `13265`, series rows: 2018 `(60, 0.783, false)` and 2025 `(44, 0.705, true)`.
- Disposition: preserved; a small published denominator is neither suppressed nor dropped, and the flag is taken independently for each year.
- Result: MATCH.

### Check 5: Published statewide total, no reconstructed numerator

- Bronze: `Adolescent Immunization Report 2025.html`, Georgia Totals chart: N `1,014,890`; Adolescent Series `65.0%`; HPV `38.2%`.
- Transform path: `read_state_total` at `transform.py:687`, chart label map at line 212.
- Gold: statewide all/all/all/all rows: N `1014890`, series `0.650`, HPV `0.382`, both geography keys and county flag NULL.
- Disposition: direct chart observation reshaped into nine rows; no vaccination count manufactured from rounded percentages.
- Result: MATCH.

### Check 6: Negative/disposition trace for excluded geographies

- Bronze: 2025 UNKNOWN county: N `558,988`, series `67.7%`; 19 district table rows are also present.
- Transform path: `read_county` at `transform.py:769` excludes exactly UNKNOWN; `read_district` at line 808 reads and records all district rows as filtered. Both enter the source reconciliation at line 893.
- Gold: 159 actual county keys, no UNKNOWN key or disguised state observation; county cohort sum `455902`, while statewide all row N is `1014890`. `455902 + 558988 = 1014890`. No district-grain files or duplicate district-derived state rows exist.
- Disposition: explicit, domain-backed exclusion of 20 source groups; statewide published observations retained.
- Result: MATCH.

### Check 7: Concrete formula-level reconciliation

- Bronze: 2025 race table, series shares/counts: Native American `3546 × 0.683`; Asian `40808 × 0.673`; Black `314210 × 0.701`; Pacific Islander `993 × 0.681`; Other `117704 × 0.734`; Unknown `104778 × 0.164`; White `432851 × 0.705`.
- Transform path: `reconcile` at `transform.py:837` sums counts and compares count-weighted shares with the published state chart; the same invariant is authored in contract quality checks.
- Recalculation: count sum `1,014,890`; weighted series share `0.6498846456266196`, differing from published `0.650` by `0.0001153543733804`, within `0.001` for separately rounded source percentages.
- Gold: all seven race rows retain those counts and shares; statewide all series row retains the chart's `0.650`, not the recomputed weighted value.
- Disposition: source observations preserved; the computation verifies reconciliation without replacing published data. No collapsed-row formula is applicable because the transform creates no gold aggregate from merged source rows.
- Result: MATCH.

## Needs Follow-up

- Source ambiguity, not a proven transformation defect: DPH's methods/chart define the adolescent series with two HepB doses while the table abbreviation notes say three. County/district flag footnotes also refer to children aged 19–35 months despite the adolescent cohort. The transform carries DPH's values and flags exactly and discloses both wording inconsistencies. This audit does not independently establish the unpublished flag population calculation or which HepB rule DPH actually applied; those require publisher clarification. The claimed ACS comparison in the transform's commentary is not treated as independently verified evidence here.
- Cosmetic §1 order deviation at `transform.py:294`: the nongrain boolean flag is last, after metrics. A future unapproved-schema cleanup can place it with the categorical fields and update contract declaration order together. This does not justify an accuracy Required Fix for the current data.

## Notes

- All audit calculations were performed in memory with inline scripts; only this report was created or updated. No transform, shared utility, contract, validation report, bronze file or gold parquet was changed.
- The existing validator output was read, and contract SQL was independently executed in memory. The transform and report-writing validator entry point were not rerun.
- This verdict establishes faithful transformation of the current bronze reports. It does not establish the completeness of GRITS, the accuracy of registry addresses, or resolution of DPH's inconsistent source prose.
