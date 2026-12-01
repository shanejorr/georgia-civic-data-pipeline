# Data Review: resident_population_by_age_sex_race

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction from all six source CSVs exactly matches all 1,896,960 gold rows; no missing, extra, misclassified, or numerically different observations were found.

## Summary

- Review date: 2026-11-13
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 12 profiled CSV/PDF checksums match; current transform and shared series constants predate the manifest; validation follows manifest and contract emission.
- Method: read the actual CSVs independently with DuckDB, reconstruct county and state cells using the publisher's layout definitions, aggregate with SQL `CUBE`, and compare both directions with `EXCEPT ALL`. Both difference counts are zero. Transform functions were additionally exercised in memory to inspect their reconciliation joins; no transform, validation, or export entry point was run.

## Files Reviewed

- Transform: `src/etl/census/pep/resident_population_by_age_sex_race/transform.py`
- Contract: `contracts/census/resident_population_by_age_sex_race.odcs.yaml`
- Bronze directory: `data/bronze/census/pep/resident_population_by_age_sex_race/`
- Bronze data: `co-est00int-alldata-13.csv`, `st-est00int-alldata.csv`, `cc-est2020int-alldata-13.csv`, `sc-est2020int-alldata6.csv`, `cc-est2025-alldata-13.csv`, `sc-est2025-alldata6.csv`.
- Bronze documentation: all six corresponding file-layout PDFs, inspected through text extraction; `bronze-data-structure.md` and provenance documentation. PDFs are reference material, not additional fact inputs.
- Gold: all 52 files, `data/gold/census/resident_population_by_age_sex_race/year={2000..2025}/{counties,states}.parquet`.
- Manifest: `data/gold/census/resident_population_by_age_sex_race/_transform_manifest.json`
- Validation report: `data/gold/census/resident_population_by_age_sex_race/_validation.json`
- Supporting code: `src/etl/census/pep/_population.py`, topic downloader declarations, shared readers, manifest and transformation utilities, contract emission and validation conventions.
- Supporting standards: root and Census ETL instructions, `docs/contract-creation.md`, `docs/codex-review-contract.md`, cleaning standards/checklist, and bronze/transform/review/fix/pipeline workflow instructions.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `data/gold/_dimensions/demographics.parquet`. Cross-topic totals: current `data/gold/census/resident_population/year=*/*.parquet`.
- Neither prior review report was read.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year, county_fips, demographic, age_bracket, sex, population`, in that order. Actual types are Int32, String, String, String, String, Int64.
- Column roles and grain: PASS — year; county FK; demographic FK; two categoricals; one count metric. Natural grain is `(year, county_fips, demographic, age_bracket, sex)`; NULL county identifies the state. No duplicate grain tuples.
- Metric units and derived quality checks: PASS — `population` is the sole key metric, `unit: count`, with non-negativity and no-null guards. No rate scaling or metric components are appropriate.
- Categorical enums: PASS — eight demographic values, 19 age values, and three sex values, including each axis's `all`, exactly match gold and the authored declaration. Manifest recodes cover the non-total values; totals have separate derived-row provenance.
- Detail levels and layout metadata: PASS — counties/states, default counties, year partitions, 2000–2025, and path template agree with the 52 current files.
- Foreign-key descriptors: PASS — county and demographic target the global dimensions on their natural keys. All 159 county codes and eight demographic keys resolve; dimension keys are unique (159/159 and 57/57).
- Schema hash/version consistency: PASS — independent recomputation reproduces `c4c95776512c5a9a5fb40a6df3ba3d4c5d3b32af4036a2ca737575c9e0bbb402`; version 1.0.0, active status, topic identity, and pep subtopic are coherent with this new topic.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-11-13T20:13:23.970076+00:00`; contract mtime `20:13:24.115280+00:00`; validation `20:13:24.133215+00:00`, `passed: true`. Transform mtime is `20:13:00.700485+00:00`; all gold files predate the manifest.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing checks, zero failures. Independently executed all 12 contract SQL checks: non-empty returns 1,896,960; every defect-count query returns zero.
- Validator warnings explained: N/A — zero warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — exact county-to-state reconciliation for every cell; demographic, age, and sex partitions; 456 combinations per geography/year; one state and 159 counties per year; and population non-nullness. Transform also verifies rebuilt figures against published county totals and state SEX/ORIGIN totals.

## Manifest Verification

- Files processed coverage: PASS — all six CSVs, with exact actual row counts and column inventories; 50-column early county layout and 80-column later county layouts correctly distinguished. All six PDFs have an explicit reference-only disposition.
- Categorical and recode coverage: PASS for actual transformations — all three recorded categoricals have `unmapped_count: 0`; every source prefix, state race/origin combination, sex code, and age code was checked against layouts and independently rebuilt values. The merged age mapping has a provenance limitation described under Needs Follow-up.
- Row-count reconciliation: PASS — actual total 1,896,960 equals manifest total. Every year has 72,960 rows: 72,504 county and 456 state. Each year has 40,320 elementary cells plus 32,640 derived total rows.
- Metric stats sanity: PASS — 72,960 non-null populations per year, no negative values, minimum zero in every year; annual maximum is the corresponding statewide total, increasing from 8,227,303 (2000) to 11,302,748 (2025), matching manifest statistics.
- Read-loss accounting: PASS — no read-loss events; independent CSV reads reproduce all six recorded raw row counts.

## Row and Join Accounting

### County file ledger

| Source file | Years served | Raw rows | Date rows excluded | Selected rows | Total-age rows reserved for checking | Age rows × 14 race/sex columns | Elementary cells after age aggregation |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| co-est00int-alldata-13.csv | 2000–2009 | 41,340 | 9,540 | 31,800 | 1,590 | 422,940 | 400,680 |
| cc-est2020int-alldata-13.csv | 2010–2019 | 36,252 | 6,042 | 30,210 | 1,590 | 400,680 | 400,680 |
| cc-est2025-alldata-13.csv | 2020–2025 | 21,147 | 3,021 | 18,126 | 954 | 240,408 | 240,408 |

The early file's age 0 plus ages 1–4 become under_5: 422,940 -> 400,680 is an intentional sum, not deduplication. Each served year ends with 40,068 county cells (159 × 18 × 7 × 2). Total-age source rows are redundant published checks, rebuilt into gold rather than added twice.

### State file ledger

| Source file | Raw national rows | Georgia rows | Source cell rows per estimate year | Served years | Elementary cells after grouping |
| --- | ---: | ---: | ---: | ---: | ---: |
| st-est00int-alldata.csv | 62,244 | 1,197 | 432 | 10 | 2,520 |
| sc-est2020int-alldata6.csv | 236,844 | 4,644 | 2,064 | 10 | 2,520 |
| sc-est2025-alldata6.csv | 236,844 | 4,644 | 2,064 | 6 | 1,512 |

The early Georgia rows first exclude 63 total-age rows, then 162 remaining all-races rows: 1,197 -> 1,134 -> 972. Unpivoting ten estimate columns gives 9,720 rows. Restricting to SEX 1/2 and ORIGIN 1/2 gives 4,320 source cell rows; grouping the six Hispanic race cells gives 2,520 cells.

Later Georgia files have 86 single ages × 3 sexes × 3 origins × 6 races = 4,644 rows. Each estimate column contributes 2,064 elementary source rows after removing aggregate sex/origin lanes. Unpivoting gives 20,640 and 12,384 source cell rows respectively; grouping single ages into 18 bands and Hispanic races into one group gives 2,520 and 1,512 cells. Every served year has 252 state cells.

- Bronze file/year disposition: PASS — county YEAR 2–11 maps to 2000–2009 and 2010–2019; YEAR 2–7 maps to 2020–2025. State years come directly from the matching POPESTIMATE column names. The layout PDFs confirm every date code.
- Filter accounting: PASS — early county codes 1/12/13 remove 3,180 rows each; 2010s codes 1/12 remove 3,021 each; latest code 1 removes 3,021. April census/base dates are outside the July 1 series; early July 2010 is superseded by the next series. State non-Georgia rows, aggregate lanes, April base/census columns, and early POPESTIMATE2010 are deliberately excluded or used for checks.
- Join accounting: PASS — fact construction has no enrichment joins. County check joins have 1,590, 1,590, and 954 unique year/county keys, each checked against 17 reconstructed measures. State sex-total joins have 1,260/1,260/756 unique keys; origin-total joins 360/360/216. Full joins find no unmatched keys, nulls, or differing values. Unique keys on both sides prevent multiplication. Dimension anti-joins find zero unresolved populated FKs.
- Deduplication accounting: PASS — all raw county `(STATE, COUNTY, YEAR, AGEGRP)` and state `(STATE, SEX, ORIGIN, RACE, age)` keys are unique. Series years do not overlap. Final grain duplicate count is zero and the independent expected table has identical multiplicity; the deterministic population-sorted dedup removes nothing.
- Aggregation/unpivot accounting: PASS — county column expansion, early under_5 collapse, state year expansion, single-age grouping, Hispanic race grouping, and seven combinations of total axes are completely accounted for. State elementary cells equal the sum of county cells in every year/race/age/sex group, with zero discrepancies in every era.

## Reconciliation Checks

- Artifact freshness: PASS — 12/12 hashes match, six CSVs match manifest schemas/counts, all partitions explained, and runtime timestamps are ordered correctly.
- Contract freshness: PASS — current authored schema matches parquet and contract; independently verified hash; no legacy metadata dependency.
- Year coverage: PASS — every integer year 2000–2025 appears exactly once per natural key; no additional years.
- Row preservation: PASS — independent expected and actual tables each contain 1,896,960 rows; expected-minus-gold and gold-minus-expected both contain zero rows, using multiset comparisons.
- Column coverage: PASS — year comes from county YEAR maps/state estimate column names; county_fips from STATE + COUNTY, NULL for state; demographic from seven county prefixes/state ORIGIN+RACE; age_bracket from era-specific AGEGRP or single AGE; sex from suffix/SEX; population from the selected integer cells and explicit sums. Names and redundant geography descriptors are dimension attributes. Redundant totals, any-origin races, race-alone-or-in-combination measures, and Hispanic subraces are deliberately excluded in favor of the documented disjoint seven-group partition.
- Recode accuracy: PASS — checked all source categories and every resulting key/value, including era-specific ages and year codes; no fallback-generated unknown/other rows.
- Asian-family demographic recodes (§5b): PASS — all three county layouts explicitly distinguish NHAA (non-Hispanic Asian alone) from NHNA (non-Hispanic Native Hawaiian/Other Pacific Islander alone); state RACE 4/5 are likewise distinct. Both separate groups survive; no combined Asian/Pacific Islander rows exist.
- Demographic mutual exclusivity (§5a): PASS — six non-Hispanic races plus Hispanic of any race sum exactly to all in every group. No overlapping race-alone-or-in-combination columns enter gold.
- Demographic collision aggregation before dedup (§5): PASS — Hispanic race cells are summed in `state_cells` before final dedup; early colliding under_5 age codes are also summed before dedup. Counts are preserved.
- Fact-table column order (§1): PASS — year -> county geography -> demographic -> age_bracket/sex -> population in every file.
- Forbidden columns absent (§11/§12): PASS — no topic/detail_level, names, source geography descriptors, or redundant crosswalk columns.
- Canonical column vocabulary (§16): PASS — current vocabulary validation passes; education-specific names do not apply.
- Shared categorical utilities applied (§10a): N/A — no grades or subjects. Source-specific numeric/prefix demographic maps emit verified canonical dimension values directly; this implementation choice causes no value or join defect.
- Tidy long format (§9): PASS — age, sex, race, and years are row keys, not metric column names.
- FK keys present in dimension tables (§13): PASS — unique county and demographic dimensions, zero unmatched populated keys; no school/district keys.
- Contract-driven API semantics: PASS — headline count, natural grain, categorical totals, default county level, FK relationships, non-Hispanic race definitions, July 1 dates, estimate vintage, and instructions against summing totals with parts agree with the data. All 4,160 state/county all/all/all figures also match current sibling resident_population totals exactly.
- Standards compliance: PASS for accuracy and usability — one measure family, proper integer/string types, preserved real zeros, no suppression or impossible counts, appropriate geographic nulling, pre-export checks, and contract-driven validation. Omission of always-NULL district/tract columns is explicit and consistent across authored schema, contract, actual output, and current validator.

## Spot Checks

### Check 1: Early under_5 aggregation

- Bronze: `data/bronze/census/pep/resident_population_by_age_sex_race/co-est00int-alldata-13.csv`, STATE 13, COUNTY 001, YEAR 2: NHWA_MALE is 75 at AGEGRP 0 and 373 at AGEGRP 1.
- Transform path: `transform.py:458-488` maps year/geography/age; `499-539` expands columns and sums age collisions.
- Gold: `year=2000/counties.parquet`, county_fips 13001, white, under_5, male: population 448 = 75 + 373.
- Result: MATCH — aggregated; both source rows preserved in the sum.

### Check 2: 2010s era and separate Asian/Pacific Islander values

- Bronze: `data/bronze/census/pep/resident_population_by_age_sex_race/cc-est2020int-alldata-13.csv`, COUNTY 001, YEAR 2, AGEGRP 1: NHWA_MALE 358, NHAA_FEMALE 1, NHNA_FEMALE 0.
- Transform path: `transform.py:177-179`, `458-539`; YEAR 2 -> 2010, AGEGRP 1 -> under_5, explicit race/sex prefix maps.
- Gold: `year=2010/counties.parquet`, county 13001, under_5: white/male 358, asian/female 1, pacific_islander/female 0.
- Result: MATCH — reshaped; a real published zero and separate Asian-family groups survive.

### Check 3: Latest county cells

- Bronze: `data/bronze/census/pep/resident_population_by_age_sex_race/cc-est2025-alldata-13.csv`, COUNTY 001, YEAR 7, AGEGRP 1: NHWA_MALE 263, NHAA_FEMALE 2, NHNA_FEMALE 0.
- Transform path: `transform.py:183-185`, `458-539`; YEAR 7 -> 2025, no count scaling.
- Gold: `year=2025/counties.parquet`, county 13001, under_5: white/male 263, asian/female 2, pacific_islander/female 0.
- Result: MATCH — reshaped.

### Check 4: State single-age and Hispanic race aggregation

- Bronze: `data/bronze/census/pep/resident_population_by_age_sex_race/sc-est2025-alldata6.csv`, STATE 13, SEX 2, ORIGIN 2, POPESTIMATE2025; the six race counts sum to 3,674 at age 65, 3,304 at 66, 3,145 at 67, 3,005 at 68, and 2,818 at 69.
- Transform path: `transform.py:562-575`, `609-635`, `643-649` maps five-year ages and Hispanic of any race, then sums.
- Gold: `year=2025/states.parquet`, county_fips NULL, hispanic, 65_69, female: 15,946 = 3,674 + 3,304 + 3,145 + 3,005 + 2,818.
- Result: MATCH — aggregated from 30 published integer cells.

### Check 5: Filtered source dates and rebuilt totals

- Bronze: early county YEAR 1 has 3,180 April 2000 base rows, YEAR 12 has 3,180 April 2010 census rows, and YEAR 13 has 3,180 July 2010 rows. COUNTY 001, YEAR 2, AGEGRP 99 publishes TOT_POP 17,396.
- Transform path: `transform.py:166-185`, `458-483` excludes dates outside the pinned series; `653-691` reconstructs and verifies totals.
- Gold: no April-date observations or duplicate 2010 grain keys; 2010 is independently reconstructed from the 2010s files. County 13001's 2000 all/all/all population equals 17,396. Every era's published county total measures pass full-join reconciliation.
- Result: MATCH — valid filtering and rebuilding, with no lost July 1 year.

## Needs Follow-up

- Manifest age-map context is lossy, although gold is correct. Repeated `record_categorical('age_bracket', ...)` calls merge map dictionaries with last-write-wins semantics. Consequently `map_used['2']` ends as under_5 (single-year AGE 2), whereas county AGEGRP 2 correctly becomes 5_9. The independent all-row comparison proves this is a provenance ambiguity, not an output recode defect. Source/era-qualified mapping evidence would make future audits clearer. Similarly, the manifest's `total_bronze` of 82,554 mixes county age rows with already-aggregated state cells, so its 22.29/23.43 expansion factors are not raw-file expansion ratios; use the explicit ledgers above. Neither limitation creates a must-fix gold accuracy finding.

## Notes

- This is an audit of the local held source inventory and current gold, not a check for newer upstream releases or a validation of Census modeling accuracy. No network fetches were needed.
- All reconstruction and verification ran in memory. Only this report was written; existing worktree edits, source data, gold, contracts, and runtime artifacts were left untouched.
