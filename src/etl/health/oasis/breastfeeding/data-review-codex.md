# Data Review: breastfeeding

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction from every raw response matches all 48,640 gold rows and all three metrics, including suppression, derived race residuals and the authorized quality masks. No required transformation fixes found.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review for `health/oasis/breastfeeding`.
- Artifact freshness: FRESH — all 271 bronze checksums match; all 130 responses are represented in the manifest; current transform and its five OASIS helpers predate the gold run. Manifest generated `2026-10-30T05:46:30.338121+00:00`; passing validation timestamp `2026-10-30T05:46:30.631338+00:00`.
- Method: decoded the raw JSON directly using each saved request's measure positions, independently of the transformation functions; reconstructed every gold natural key and metric under the documented source and owner rules; compared all resulting cells to Parquet. Also executed all 33 contract SQL checks in an in-memory DuckDB database.
- Independence: no previous Codex, Claude or Kimi review report was read. Only this report was written; no transform, contract, bronze, gold or validation artifact was changed.

## Files Reviewed

- Transform: `src/etl/health/oasis/breastfeeding/transform.py`.
- Contract: `contracts/health/breastfeeding.odcs.yaml`.
- Bronze files: shared directory `data/bronze/health/oasis/dtt_birth/`, as declared by `topic-status.yaml`; every `2000`–`2025` response `birth_{year}_{none,race-eth,mage,payer,ses}.json.gz` and its matching `.request.json` (130 response/request pairs), plus the saved configuration inventory (11 files).
- Bronze profile: `data/bronze/health/oasis/dtt_birth/bronze-data-structure.md`; provenance: `data/bronze/health/oasis/dtt_birth/_provenance.md` inventory context. Breastfeeding is one family in the shared source; unrelated birth measures are outside this review's gold scope.
- Gold files: all 26 `data/gold/health/breastfeeding/year={2013..2025}/{counties,states}.parquet` files; 48,336 county rows and 304 state rows.
- Manifest: `data/gold/health/breastfeeding/_transform_manifest.json`.
- Validation report: `data/gold/health/breastfeeding/_validation.json`.
- Transformation helpers: `src/etl/health/oasis/{_birth_pct,_births,_payer,_rate_topic,_dtt}.py`; shared manifest/export, geography nulling, demographics and contract-hash behavior were inspected where used.
- Dimension evidence: `data/gold/_dimensions/{counties,demographics}.parquet`; the contract's county, tract and demographic FK declarations.
- Supporting instructions: `AGENTS.md` / `CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md` (especially the breastfeeding and known-status decisions), `docs/health-data-sources.md` (OASIS rules), `docs/contract-creation.md`, `docs/codex-review-contract.md`, the cleaning standards and checklist, and the bronze-structure, transform-topic, data-review-claude, fix-from-reviews and full-pipeline skill workflow sections.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year`, `county_fips`, `tract_geoid`, `demographic`, `mother_age`, `payer`, `pct_of_births`, `num_births_breastfed`, `num_births`, in that order. Types are Int32, five String columns, Float64, Int64 and Int64.
- Column roles and grain: PASS — natural grain is `(year, county_fips, tract_geoid, demographic, mother_age, payer)`; primary-key positions and roles agree. There are zero duplicate gold keys. At most one breakdown differs from `all` on any row.
- Metric units and derived quality checks: PASS — headline `pct_of_births` is a proportion; both counts have unit `count`. Neither count is incorrectly tagged as a headline metric component: total births includes unknown breastfeeding status and is not the published percent's denominator. All percents are within [0,1], and counts are nonnegative.
- Categorical enums: PASS — actual sets equal the declared sets: 9 demographics, 10 mother-age values and 8 payer values. Era-specific payer availability is separately enforced.
- Detail levels and layout metadata: PASS — `counties` and `states`, default counties, year partitions 2013–2025, path template `health/breastfeeding/year={year}/{detail}.parquet`, local and S3 servers agree with the actual layout. No unexpected or empty Parquet files.
- Foreign-key descriptors: PASS — county -> counties, tract -> tracts and demographic -> demographics; all 159 populated county codes and all 9 demographic codes resolve. Tract GEOID is always NULL, as declared.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed schema hash equals `968260eb83636c4b87190069a66606fee14e62a0bbf72c33ae553f5fa59ac4a1`. The authored layout agrees with current Parquet and the emitted contract.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp is later than manifest generation, `passed: true`, 22 passing checks, zero failures and zero warnings. Current topic and OASIS helper code predates these artifacts.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — saved results include `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql`, `foreign_keys` and `canonical_vocabulary`; all 33 contract SQL queries were independently re-executed successfully in memory.
- Validator warnings explained: N/A — no saved warnings. Actual percent NULL rates are explained by the exhaustive accounting below; manifest statistics match Parquet for every metric/year.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover known-status denominators, suppression on 1–4 events, no percent without births, residual rows, count <= births, one-way breakdowns, group/county count reconciliation where all inputs are published, payer eras, full grids, geography structure, quality masks and allowed NULL counts. No missing material invariant identified.

## Manifest Verification

- Files processed coverage: PASS — 130 entries match the 130 current response basenames, with one file per year/breakdown. The 130 request sidecars define interpretation; 11 configuration files define lists/page behavior. All 271 analyzed files pass the checksum/no-unanalyzed-file gate.
- Categorical and recode coverage: PASS — every map was checked against raw distinct labels and the selected source cells. All three categorical mappings have `unmapped_count: 0`; no fallback category is used. Excluded race/ethnicity cells and summary labels have explicit dispositions.
- Row-count reconciliation: PASS — 305,578 decoded rows - 259,018 explicitly filtered rows + 2,080 derived `race_unknown` rows = 48,640 gold rows. The manifest's 256,938 `total_filtered` is the net bronze-minus-gold reduction; its larger explicit-filter count correctly excludes the derived additions.
- Metric stats sanity: PASS — independently recomputed all 39 metric/year summaries: non-NULL and NULL counts, NULL shares, minimum, maximum and mean all match. Percent range is 0–1. Total NULLs: 20,525 percents, 804 breastfed counts, zero birth counts.
- Read loss: PASS — no unacknowledged read-loss events. The custom JSON decoder checks rectangular response lengths and repeated blocks; independent reading found no duplicate source header keys or skipped response rows.

## Row and Join Accounting

Each year contains the same five request shapes. Counts below refer to the first numeric block; the second block is a display copy and creates no additional observations. The topic-relevant cells in every display copy agree with the first, allowing source-defined zero/suppression display encodings.

| Response in each year | Decoded rows | Summary rows removed in served years | Remaining disposition in served years |
| --- | ---: | ---: | --- |
| `birth_{year}_none.json.gz` | 161 | 1 | Preserve 160 place totals |
| `birth_{year}_race-eth.json.gz` | 7,245 | 2,125 | 5,120 cells: exclude 3,840 non-platform cells; remove 160 duplicate All/All rows; keep 1,120 known-race rows; derive 160 residual rows |
| `birth_{year}_mage.json.gz` | 1,771 | 171 | Remove 160 duplicate all-age totals; keep 1,440 age-group rows |
| `birth_{year}_payer.json.gz` | 1,449 | 169 | Remove 160 duplicate all-payer totals; keep 800–1,120 subgroup rows according to recorded payer eras |
| `birth_{year}_ses.json.gz` | 1,127 | 167 | Exclude 960 SES rows: no SES demographic category is served |
| Total | 11,753 | 2,633 | Preserve/derive 3,680–4,000 gold rows |

- Bronze file/year disposition: PASS — 2000–2012 contributes 152,789 decoded rows; both breastfeeding cells are `-4` in every row, including summary and SES rows. The explicit whole-year filter is justified. Years 2013–2025 contribute the remaining 152,789 source rows and all gold observations.
- Filter accounting: PASS — totals over the served years: 34,229 summary rows, 49,920 non-platform race/ethnicity cells, 4,160 duplicate race/age totals, 2,080 duplicate payer totals, 12,480 SES rows, and 3,360 structurally absent payer rows. The latter all have exactly zero births and breastfed counts in the raw data. No geographic observation is lost: all 160 requested places map to Georgia or its 159 counties.
- Join accounting: PASS — source headers have zero duplicate keys. The geography lookup is one-to-one for all 159 counties; every code names the same county in the dimension, and there are zero unmatched county names or codes. Redundant-total and payer sum-check joins compare one row per place on both sides; independent raw comparisons confirm matching coverage and values. Known-status totals are unique per year/place; bound tables are grouped to one row per year/place/breakdown, so their left joins cannot multiply rows. Missing-share residual-hit keys are explicitly unique. The only places without a positive raw total percent are Quitman 2014 (4 breastfed / 14 births, percent withheld) and Taliaferro 2017 (4 / 13, withheld); their unavailable bounds correctly produce no inferred denominator. All 48,640 expected keys survive mask joins unchanged.
- Deduplication accounting: PASS — `_births.finish_year` checks natural-key collisions before deterministic deduplication, with `num_births` as the tie-break. Independent construction has zero repeated natural keys before deduplication; gold also has zero. Repeated totals are checked and explicitly filtered, rather than silently resolved by deduplication.
- Aggregation/unpivot accounting: PASS — one measure family yields one output row per selected source row. There is no rate averaging or many-to-one source collapse. The sole generated observation family is 160 race residuals per served year, formed by subtracting seven disjoint groups from each total. Concrete subtraction and denominator/bound recomputations appear below.

| Year | Decoded bronze rows | Explicit filters | Added race residuals | Gold county rows | Gold state rows | Gold percent NULLs | Gold breastfed-count NULLs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Each of 2000–2012 | 11,753 | 11,753 | 0 | 0 | 0 | — | — |
| 2013 | 11,753 | 7,913 | 160 | 3,975 | 25 | 1,982 | 318 |
| 2014 | 11,753 | 7,913 | 160 | 3,975 | 25 | 1,944 | 231 |
| 2015 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,511 | 61 |
| 2016 | 11,753 | 8,073 | 160 | 3,816 | 24 | 1,657 | 34 |
| 2017 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,518 | 20 |
| 2018 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,509 | 10 |
| 2019 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,507 | 26 |
| 2020 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,525 | 2 |
| 2021 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,527 | 24 |
| 2022 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,478 | 18 |
| 2023 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,454 | 19 |
| 2024 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,447 | 19 |
| 2025 | 11,753 | 8,233 | 160 | 3,657 | 23 | 1,466 | 22 |

Independent additional source reconciliations passed: 949 County Summary/Georgia comparisons, 35,581 Selected Total relationships (SES selected totals compared with their five component counts), 8,320 race/ethnicity partition identities, and county-to-state reconciliation for both count metrics in all 13 served years. The positive percentages in all five nonsummary breakdowns yield whole known-status denominators within the group's count/birth bounds on 53,756 source rows.

NULL accounting is exact:

- Percent: 8,362 publisher-withheld values + 9,464 no-births masks + 2,080 residual rows without published percents + 163 provably no-known-status masks + 384 positive-percent missing-share masks + 72 bounded-zero masks = 20,525. The 269 bounded withheld rows already belong to the 8,362 source-withheld values.
- Breastfed count: 384 positive-percent masks + 341 bounded masks + 79 dependent residual masks = 804.
- The 163 no-known-status rows retain their published zero count under the existing owner decision; that behavior is explicitly documented in the health domain instructions. No new policy is imposed by this review.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate, source/manifest inventory, current-code timestamps and all 26 gold partitions agree.
- Contract freshness: PASS — current schema, units, enums, grain, hash, years and output paths agree with authored declarations; no `_metadata.json` dependency.
- Year coverage: PASS — 26 bronze years accounted for; 2013–2025 served; every earlier breastfeeding observation is withheld by OASIS.
- Row preservation: PASS — all 48,640 independently expected keys are present; zero extra keys and zero missing keys; all expected metric cells match within 1e-12 numeric tolerance, with exact count/NULL matching.
- Column coverage: PASS — request `Times` -> calendar year; source Geography -> county/state keys; crossed Race/Ethnicity -> demographic; Age -> mother_age; Payor -> payer; `Percent Births Breastfed` / 100 -> pct_of_births; `Births Breastfed` -> num_births_breastfed; `Births` -> num_births. Tract NULL and other breakdowns' `all` values are documented structural constants. Race residuals use only published count inputs and are NULLed where a contributing count is masked.
- Recode accuracy: PASS — all six non-Hispanic races plus Hispanic of any race are selected correctly; nine age intervals and seven payer labels map exactly. Source marginal race rows including Hispanic people are excluded, avoiding double-counting.
- Asian-family demographic recodes (§5b): PASS — raw files publish separate `Asian` and `Native Hawaiian or Other Pacific Islander` rows; gold correctly keeps separate `asian` and `pacific_islander`, with no combined rollup.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race plus six non-Hispanic groups and the unknown residual form a disjoint partition. The complete source count identities reconcile.
- Demographic collision aggregation before dedup (§5): N/A — selected source labels map one-to-one; there are no canonical collisions to aggregate.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified actual Parquet order in every file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — exactly the nine declared columns; county names stay in the dimension.
- Canonical column vocabulary (§16 — counts, proportions and topic categoricals): PASS — num_* count columns and pct_* proportion name; education-specific terms do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when applicable): N/A — neither grade_level nor subject exists. Shared demographic normalization and shared OASIS payer/age mappings are used.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one-way subgroup values are rows; each row belongs to one observed birth measure family.
- FK keys present in dimension tables (§13): PASS — all 159 county codes and all 9 demographic codes resolve to unique dimension keys; no school/district FKs; all tract keys NULL.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — declared totals, filter dimensions, payer-year coverage and county/demographic relationships match the stored rows. The known-status denominator warning is correctly stated, and count columns do not invite incorrect weighted pooling through metric-component tags.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — calendar years, strings/leading zeros, count/percent types, publisher suppression, geography nulling, explicit filtering, pre-export validation, post-mask statistics and one-family scope agree with applicable standards. Suspicious but possible county recording jumps are retained and caveated rather than silently corrected.

## Spot Checks

### Check 1: Latest statewide denominator and percent scale

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_none.json.gz`, Georgia: Births 125,143; Births Breastfed 99,598; Percent Births Breastfed 79.9322648732374.
- Transform path: `bp.build_gold` at `src/etl/health/oasis/breastfeeding/transform.py:1190`; `_birth_pct.to_long` divides only the percent by 100, and neither count is tagged a component in `column_specs`.
- Gold: `data/gold/health/breastfeeding/year=2025/states.parquet`, all/all/all: pct_of_births 0.799322648732374, num_births_breastfed 99,598, num_births 125,143; both geography keys NULL. The implied known-status denominator is 124,603, leaving 540 unknown. 99,598 / 125,143 would be a different measure and is correctly not substituted.
- Result: MATCH — preserved and scaled, with correct denominator semantics.

### Check 2: Split Asian and Pacific Islander source convention

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_race-eth.json.gz`, Georgia: Asian / Not Hispanic = 6,044 births, 5,289 breastfed, 87.68236074270557%; Native Hawaiian or Other Pacific Islander / Not Hispanic = 135, 106, 79.1044776119403%.
- Transform path: `bp.build_gold` -> `_births.build_one_way_year` -> `_rate_topic.race_eth_rows` -> shared demographic normalization; `to_long` scales the percent.
- Gold: `year=2025/states.parquet`: asian = (0.8768236074270557, 5,289, 6,044), pacific_islander = (0.7910447761194029, 106, 135), both with mother_age=payer=all. No asian_pacific_islander row.
- Result: MATCH — two source groups preserved separately and mutually exclusively.

### Check 3: Generated race residual recomputed

- Bronze: same 2025 race/ethnicity file. Seven selected groups have breastfed counts 18,952 + 43,912 + 28,168 + 5,289 + 74 + 106 + 2,506 = 99,007, and births 23,224 + 53,971 + 37,688 + 6,044 + 93 + 135 + 3,224 = 124,379. Totals are 99,598 and 125,143.
- Transform path: `_births.add_race_unknown`, reached by `bp.build_gold` at `transform.py:1190`; later mask propagation at `transform.py:1202`.
- Gold: `year=2025/states.parquet`, race_unknown/all/all: num_births_breastfed = 99,598 - 99,007 = 591; num_births = 125,143 - 124,379 = 764; pct_of_births NULL because no residual percent is published.
- Result: MATCH — valid derived count row; no fabricated percentage.

### Check 4: Positive percent with mostly unknown status

- Bronze: `data/bronze/health/oasis/dtt_birth/2013/birth_2013_none.json.gz`, Glynn: 980 births, 30 breastfed, 63.829787234042556%. Implied known-status births = 47; 933 / 980 = 95.2041% are unknown.
- Transform path: `bp.mask_missing_share` at `src/etl/health/oasis/breastfeeding/transform.py:1202`, applying the documented per-row 20% threshold after checking source pins.
- Gold: `year=2013/counties.parquet`, county_fips=13127, all/all/all: num_births 980, breastfed count NULL, percent NULL.
- Result: MATCH — row and births preserved, both affected metrics masked under the owner rule.

### Check 5: Zero denominator proved by a partition bound

- Bronze: `data/bronze/health/oasis/dtt_birth/2013/birth_2013_payer.json.gz`, Brantley unknown payer: 24 births, zero breastfed, zero percent. Brantley's total known-status births are 57 / 0.6129032258064516 = 93. Medicaid uses 62, private insurance 27, self-pay at least 2 and other at least 2: lower bounds sum to 93, leaving zero known-status births for unknown payer.
- Transform path: `bp.mask_no_known_status` at `src/etl/health/oasis/breastfeeding/transform.py:1194`; its bound is computed before later quality masks.
- Gold: `year=2013/counties.parquet`, county_fips=13025, all/all/unknown: percent NULL, breastfed count 0, births 24.
- Result: MATCH — undefined 0/0 percent masked; published zero count retained under the documented decision.

### Check 6: Zero percent whose bound proves over 20% missing

- Bronze: same year's payer response, Glynn unknown payer: 171 births, zero breastfed, zero percent. Total known births = 47; Medicaid's 24 known, private insurance's 15 known and self-pay's at least 3 known leave at most 5 for the zero-percent payers. Thus at least 166 / 171 = 97.0760% of unknown-payer births have unknown breastfeeding status.
- Transform path: `bp.mask_missing_share` at `transform.py:1202`, through `bounded_unknown_births`.
- Gold: `year=2013/counties.parquet`, county_fips=13127, all/all/unknown: num_births 171; both percent and breastfed count NULL.
- Result: MATCH — bounded quality mask applied without reconstructing a withheld source percent.

### Check 7: Publisher suppression preserves the count

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_mage.json.gz`, Appling, mother's age 15–17: births 5, breastfed 3, percent code -5.
- Transform path: `_dtt.decode_cell` -> `_birth_pct.build_gold`, invoked at `transform.py:1190`; -5 becomes NULL, and the published count is retained where no quality mask applies.
- Gold: `year=2025/counties.parquet`, county_fips=13001, demographic=all, mother_age=15_17, payer=all: (pct_of_births=NULL, num_births_breastfed=3, num_births=5).
- Result: MATCH — withheld percent is not recomputed as 3/5.

### Check 8: Year and payer exclusions across the special paths

- Bronze: all five `birth_2000_*.json.gz` responses, like every year through 2012, have -4 for both breastfeeding cells on every row. Georgia Medicare in `2014/birth_2014_payer.json.gz` has 4 births and 2 breastfed with percent -5; Georgia PeachCare in `2016/birth_2016_payer.json.gz` has 615 births, 574 breastfed and 93.48534201954396%. In 2015 both Medicare and PeachCare have zero births and zero breastfed in every place.
- Transform path: `check_withheld_years`, `transform.py:351`, called at `transform.py:1187`, accounts for pre-2013 exclusions; `bp.build_gold` -> `_payer_rows` applies the authorized recording-year filters.
- Gold: no 2000–2012 partitions; Medicare retained in 2014 with its withheld percent; PeachCare retained in 2016 with proportion 0.9348534201954396; neither payer has a 2015 row. All corresponding retained/absent keys and metrics were included in the full comparison.
- Result: MATCH — missing years/rows have explicit source-backed dispositions; valid exceptional payer years survive.

## Notes

- This is a completed transformation-accuracy audit, not topic approval or a verification of individual birth certificates. Hospital recording artifacts and unknown-status uncertainty remain the source limitations already documented by the transform and contract.
- Existing owner decisions in `src/etl/health/CLAUDE.md` govern the 20%-missing masks and the distinct treatment of provably 0/0 rows. Their faithful application is verified here.
- Checks ran headlessly with Python/Polars and in-memory DuckDB. The transform and artifact-writing validator entry points were not run, preserving the read-only audit boundary.
