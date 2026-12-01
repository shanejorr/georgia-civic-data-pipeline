# Data Review: traffic_fatalities

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: No confirmed bronze-to-gold accuracy defects. Independently recomputed all state and county metrics for five selected source years; all 4,000 current gold rows reconcile with the manifest. One cosmetic column-order deviation is recorded below.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, with source sampling as explicitly requested by the user.
- Artifact freshness: FRESH within the sampled checksum scope — transform modified 06:07:03 UTC; manifest generated 06:07:12 UTC; contract modified 06:07:12 UTC; passing validation timestamp 06:08:03 UTC. Gold files precede the manifest. All bronze archive mtimes precede the run, inventory matches, and five sampled archive SHA-256 values match the structure report.
- Direct bronze inspection: 2000, 2006, 2019, 2021 and 2024. Each archive was loaded once, hashed, and only its crash member decompressed into memory. Polars lazy CSV scans projected `STATE`, `ST_CASE`, `COUNTY`, `YEAR`, `FATALS`, with numeric `STATE == 13` pushed into the scan. Optimized plans showed `PROJECT 5/51 COLUMNS` for 2000 and `PROJECT 5/80 COLUMNS` for 2024, both with the state selection at the scan.
- Sampling limit: the other 20 bronze archives were inventoried but neither rehashed nor parsed. Their national/Georgia counts and source schemas below come from the manifest/profile; their current gold rows were inspected directly. This is not an independent full reread of all source years or all 13 complete-column-set eras. The five consumed source columns have a single stable signature across the documented eras.

## Files Reviewed

- Transform: `src/etl/health/injury/traffic_fatalities/transform.py`.
- Contract: `contracts/health/traffic_fatalities.odcs.yaml`.
- Bronze inventory: all 25 `data/bronze/health/injury/traffic_fatalities/FARS{YYYY}NationalCSV.zip` archives, 2000–2024, totaling 486,160,019 bytes; no unaccounted data files.
- Bronze members read: `FARS2000NationalCSV.zip:ACCIDENT.CSV`; `FARS2006NationalCSV.zip:FARS2006NationalCSV/ACCIDENT.CSV`; `FARS2019NationalCSV.zip:accident.CSV`; `FARS2021NationalCSV.zip:FARS2021NationalCSV/accident.csv`; `FARS2024NationalCSV.zip:FARS2024NationalCSV/accident.csv`.
- Gold files: all 50 `data/gold/health/traffic_fatalities/year={2000..2024}/{states,counties}.parquet` files, including footer schema/row counts and a combined lazy Parquet scan.
- Manifest: `data/gold/health/traffic_fatalities/_transform_manifest.json`.
- Validation report: `data/gold/health/traffic_fatalities/_validation.json`.
- Dimension: `data/gold/_dimensions/counties.parquet`; county/tract relationship declarations in the contract.
- Supporting context: bronze `bronze-data-structure.md` and `_provenance.md`; `src/etl/health/injury/download.py`; `docs/health-data-sources.md` F2; `docs/contract-creation.md`; `docs/codex-review-contract.md`; root, ETL and health instructions; cleaning standards/checklist and bronze/transform/review/fix/full-pipeline workflow skills; relevant reader, aggregation, export, county-dimension, metadata, contract-emitter and validator utilities.
- Independence: no previous Claude or Codex topic review was read.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year, county_fips, tract_geoid, num_deaths, num_fatal_crashes, file_status`, in the contract's order. Types are `Int32, String, String, Int64, Int64, String`.
- Column roles and grain: PASS — natural grain is `year, county_fips, tract_geoid`; `file_status` is a required categorical attribute outside the grain, matching `exclude_from_grain=True`. Only the county key is populated on county rows; state geography and all tract keys are NULL. There are no duplicate grain tuples.
- Metric units and derived quality checks: PASS — both metrics are nonnegative `count`; exactly one key metric, `num_deaths`; no inappropriate component tags, percentage scaling or rate calculations. Deaths and crash counts describe the same fatal-crash event family.
- Categorical enums: PASS — actual `file_status` values, authored enum and manifest are exactly `final` and `annual_report_file`. All 2024 rows have the latter; all earlier rows have the former, consistent with the local downloader/provenance. County FIPS are dimension keys, not enum categoricals.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition `year`, path `health/traffic_fatalities/year={year}/{detail}.parquet`, local/S3 servers, 2000–2024 year range, and all 25 available years agree. No unexpected partitions, empty files or tract outputs.
- Foreign-key descriptors: PASS — county and tract relationships target their global dimensions. Every populated county key resolves; no populated tract key needs resolution. No school/composite education keys apply.
- Schema hash/version consistency: PASS — independently recomputed `cc2e79e89f9decc59c534b64375bfb24574bb148b627f1d637d42c4e28d239b9` from the emitted property shapes and grain; version is `1.0.0`. Transform column declaration and actual schema agree.
- Null semantics: PASS — `suppressed_to_null: false`, `zero_is_real: true`; the publisher supplies unsuppressed crash records. Neither metric has any NULLs; explicit county zero rows are explained. Unknown-county crashes remain in the state total and are disclosed in limitations.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, timestamp `2026-10-28T06:08:03.442640+00:00`, later than manifest `2026-10-28T06:07:12.108856+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing checks, 0 failures, 0 warnings. All 50 schemas matched; all 159 county keys resolved.
- Validator warnings explained: N/A — none recorded. Both metrics have zero NULLs in every year.
- §15b quality-check coverage: PASS — nine authored checks cover deaths >= crashes, equivalent zero counts, the complete state/county grid, state-minus-counties equaling unknown-county crashes/deaths, non-NULL metrics, within-year file status, ARF ordering, always-NULL tract keys and the year floor. Four derived checks cover nonempty output, two nonnegative metrics and the enum. Independently executed all 13 contract SQL queries against current gold in an in-memory DuckDB connection: nonempty returned 4,000; every violation query returned 0. Existing validation output was not rewritten.

## Manifest Verification

- Files processed coverage: PASS — precisely the 25 inventoried/profiled archives, one per year. Each file uses the required five-column `accident_file` signature. Person, vehicle and auxiliary members intentionally do not feed this county/year crash family; the two Markdown provenance/profile files are documentation.
- Categorical and recode coverage: PASS — all 161 county mapping entries satisfy the explicit padded FIPS rule or the documented unknown-code rule; all resulting non-NULL keys exist in the dimension. All 25 year-to-status entries match the downloader constants. Both mappings have `unmapped_count: 0`. Selected actual source values agree; the unsampled `999` case is supported by the profile/manifest rather than a fresh source parse.
- Row-count reconciliation: PASS — 881,056 national records minus 846,524 explicitly filtered non-Georgia records leaves 34,532 Georgia crashes, aggregated into 25 state and 3,975 county rows. State deaths total 37,609; county deaths total 37,603. Five crashes/six deaths have unknown counties.
- Metric stats sanity: PASS — recomputed every year's non-NULL count, NULL count, minimum, maximum and mean from gold; all match the manifest within its four-decimal rounding. Overall deaths range 0–1,809 and crashes 0–1,681. Stats are recorded after final deduplication.
- Read loss: PASS — no `read_loss` events. The transform records every read and rejects actual loss; the manifest omits this section when there are no loss events. National physical-record counts in each of the five inspected members match its file entry/per-year note.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one pinned archive per year; only Georgia crash records from the single case-insensitive `accident.csv` member feed gold. Unknown county codes do not discard deaths from the state aggregate.
- Filter accounting: PASS — the only scope filter is `STATE == 13` at transform lines 649–655. Explicit removals total 846,524. `row_counts.total_filtered=877056` is the shared tracker's derived national-minus-gold quantity, which includes aggregation contraction; it is not the number of source records excluded by the state filter. `filtered_explicit` and the per-year notes disambiguate it.
- Join accounting: PASS — the counties dimension contains exactly 159 distinct Georgia keys and no duplicates. The year × county cross join intentionally makes 25 × 159 = 3,975 unique grid keys. Known crash aggregation supplies 3,777 unique county/year groups; the left join leaves 198 unmatched grid cells, filled with real zeros. Every aggregate's key matches the grid; no source aggregate is lost and no key multiplies. Five selected years independently match all 159 county results each, including zeros. The reconciliation join groups unknown crashes to one row per year first: five matching years and 20 unmatched years interpreted as zero unknown crashes/deaths, preserving 25 yearly summary rows. The SQL check uses the same unique five-year relation.
- Deduplication accounting: PASS — sampled `ST_CASE` is unique within each of the five years, with no missing required cells. Source guards reject duplicates; aggregation constructs unique output keys before the collision guard/dedup. All current gold has 0 duplicate grain tuples. Expected pre/post shape is 160 rows per year, so the documented tie-break has no observation to discard.
- Aggregation/unpivot accounting: PASS — `_totals` (lines 785–790) computes `SUM(FATALS)` and count of crash records; state aggregation includes every Georgia record, county aggregation only known counties. County grid construction/fill is explicit at lines 801–815. No unpivot or person-file join is used. Formula-level recomputations below match.

The following ledger reconciles manifest source/filter counts with directly inspected current gold. **Only starred years have independently re-parsed bronze counts.** Every year has 1 state row plus 159 county rows. Unknown-county differences are 1 crash/1 death in 2001, 2002, 2004 and 2005, and 1 crash/2 deaths in 2006.

| Year | National records | Non-GA filter | GA crashes / state crash count | State deaths | County crashes | County deaths | Zero counties |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2000* | 37,526 | 36,146 | 1,380 | 1,541 | 1,380 | 1,541 | 9 |
| 2001 | 37,862 | 36,391 | 1,471 | 1,647 | 1,470 | 1,646 | 11 |
| 2002 | 38,491 | 37,129 | 1,362 | 1,524 | 1,361 | 1,523 | 11 |
| 2003 | 38,477 | 37,014 | 1,463 | 1,603 | 1,463 | 1,603 | 4 |
| 2004 | 38,444 | 36,981 | 1,463 | 1,634 | 1,462 | 1,633 | 7 |
| 2005 | 39,252 | 37,670 | 1,582 | 1,729 | 1,581 | 1,728 | 4 |
| 2006* | 38,648 | 37,091 | 1,557 | 1,693 | 1,556 | 1,691 | 6 |
| 2007 | 37,435 | 35,943 | 1,492 | 1,641 | 1,492 | 1,641 | 4 |
| 2008 | 34,172 | 32,802 | 1,370 | 1,495 | 1,370 | 1,495 | 5 |
| 2009 | 30,862 | 29,682 | 1,180 | 1,292 | 1,180 | 1,292 | 11 |
| 2010 | 30,296 | 29,146 | 1,150 | 1,247 | 1,150 | 1,247 | 10 |
| 2011 | 29,867 | 28,748 | 1,119 | 1,226 | 1,119 | 1,226 | 9 |
| 2012 | 31,006 | 29,880 | 1,126 | 1,192 | 1,126 | 1,192 | 8 |
| 2013 | 30,202 | 29,117 | 1,085 | 1,180 | 1,085 | 1,180 | 12 |
| 2014 | 30,056 | 28,976 | 1,080 | 1,164 | 1,080 | 1,164 | 12 |
| 2015 | 32,538 | 31,209 | 1,329 | 1,432 | 1,329 | 1,432 | 8 |
| 2016 | 34,748 | 33,324 | 1,424 | 1,556 | 1,424 | 1,556 | 4 |
| 2017 | 34,560 | 33,120 | 1,440 | 1,540 | 1,440 | 1,540 | 13 |
| 2018 | 33,919 | 32,511 | 1,408 | 1,505 | 1,408 | 1,505 | 8 |
| 2019* | 33,487 | 32,109 | 1,378 | 1,492 | 1,378 | 1,492 | 5 |
| 2020 | 35,935 | 34,418 | 1,517 | 1,658 | 1,517 | 1,658 | 4 |
| 2021* | 39,785 | 38,104 | 1,681 | 1,809 | 1,681 | 1,809 | 8 |
| 2022 | 39,422 | 37,745 | 1,677 | 1,796 | 1,677 | 1,796 | 7 |
| 2023 | 37,769 | 36,283 | 1,486 | 1,610 | 1,486 | 1,610 | 10 |
| 2024* | 36,297 | 34,985 | 1,312 | 1,403 | 1,312 | 1,403 | 8 |

## Reconciliation Checks

- Artifact freshness: PASS — timestamp ordering, exact inventory and sampled checksums agree; unsampled archive contents are outside the user-requested reread scope.
- Contract freshness: PASS — emitted after gold/manifest from the current authored declaration; all 50 files match. No legacy metadata artifact was used.
- Year coverage: PASS — exactly 2000–2024, with no gaps, missing outputs or unbacked gold years.
- Row preservation: PASS — five source years reconcile independently; all 25 years reconcile through manifest/gold accounting. Known and unknown-county records have separate, explicit destinations.
- Column coverage: PASS — `YEAR -> year`; `COUNTY -> county_fips`; `FATALS -> SUM -> num_deaths`; unique crash `ST_CASE` rows -> `COUNT(*) -> num_fatal_crashes`; `STATE` is the scope filter. `tract_geoid` is the documented NULL domain key; `file_status` derives from the downloader's `ARF_YEARS`. Names, coordinates, circumstances, person/vehicle counts and subannual date parts are explicitly outside this annual measure family.
- Recode accuracy: PASS — zero-padded county keys and year/status mapping agree with actual sampled sources, dimension keys and all gold. Unknown codes map to NULL only for county attribution, never to a fabricated county.
- Asian-family demographic recodes (§5b): N/A — no demographic data is consumed or emitted.
- Demographic mutual exclusivity (§5a): N/A — no demographic column or synthetic subgroup rows.
- Demographic collision aggregation before dedup (§5): N/A — no demographic aliases or collisions.
- Fact-table column order (§1): FAIL, cosmetic only — actual order places `file_status` after the metrics; §1 puts topic categoricals before metrics. Transform declaration, contract and every Parquet file agree with each other, and all keys/values/consumer roles are correct. See follow-up; not an accuracy must-fix.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, name/contact/crosswalk attributes or crash identifiers in the fact output. `_source` was an in-memory audit column only.
- Canonical column vocabulary (§16): PASS — both counts use `num_*`; standard health geography keys and `file_status` are descriptive snake_case. Education-only vocabulary is inapplicable.
- Shared categorical utilities (§10a): N/A — no grade, subject or demographic normalization required.
- Tidy long format (§9): PASS — one annual place observation per row; no years or categorical levels encoded as metric columns.
- FK keys present in dimensions (§13): PASS — all 159 populated county keys resolve; tract keys are all NULL; no district/school/demographic FKs.
- Contract-driven API semantics: PASS — county/state geography, natural grain, filterable release status, headline count and FK descriptors are coherent. Release status does not force a categorical breakdown or duplicate observations. Contract warns against adding state and county totals and distinguishes crash location from residence. This was an artifact review, not a live API test.
- Standards compliance: PASS for remaining applicable correctness requirements — natural string FIPS, calendar-year `Int32`, count `Int64`, shared geography nulling/export, no suppression strings or metric NULLs, exact documented source filters, post-dedup manifest stats, strict recodes and final generic validation. Strict numeric source casts have no suppression to erase in inspected records. No impossible metric values were observed; source guards fail if one appears instead of silently dropping it.

## Spot Checks

### Check 1: Earliest source and collapsed county formula

- Bronze: `FARS2000NationalCSV.zip:ACCIDENT.CSV`, Georgia `COUNTY=1`: six unique crash records, five with `FATALS=1` and one with `FATALS=2`. Examples: `ST_CASE=130172` (1 death), `130193` (2 deaths).
- Transform path: numeric source projection at lines 670–676; county assignment at lines 729–742; `_totals` at lines 785–790 and county aggregate join at lines 807–815.
- Gold: `year=2000/counties.parquet`, `county_fips=13001`: `num_deaths=7`, `num_fatal_crashes=6`, `file_status=final`.
- Result: MATCH — records aggregated, `5 × 1 + 1 × 2 = 7`, six crashes; leading zeros preserved in the 5-digit key.

### Check 2: Unknown county retained in the state only

- Bronze: `FARS2006NationalCSV.zip:FARS2006NationalCSV/ACCIDENT.CSV`, `STATE=13`, `ST_CASE=130917`, `COUNTY=0`, `YEAR=2006`, `FATALS=2`.
- Transform path: unknown-code assignment/recording at lines 729–780; state includes all crashes at lines 797–800, county input excludes NULL county keys at line 807.
- Gold: `year=2006/states.parquet` has 1,693 deaths/1,557 crashes; the 159 county rows sum to 1,691 deaths/1,556 crashes. No `13000` county row. The source record's two deaths and one crash explain the exact gap.
- Result: MATCH — aggregated into Georgia, intentionally excluded from county attribution.

### Check 3: Label-rich, non-UTF-8 source era

- Bronze: `FARS2019NationalCSV.zip:accident.CSV`, Georgia `COUNTY=121`: 136 crashes, 128 with one death and eight with two; examples `ST_CASE=130001` and `130008`, each with `FATALS=1`.
- Transform path: lossy decoding at lines 621–627 and Georgia-byte guard at lines 657–668; padded county key and `_totals` at lines 729–742 and 785–815.
- Gold: `year=2019/counties.parquet`, `county_fips=13121`: 144 deaths/136 crashes, `final`. Every county result independently matches the five-column source scan.
- Result: MATCH — `128 × 1 + 8 × 2 = 144`; excluded label/road-name encodings do not alter the selected numeric inputs. The manifest records 23 national rows with undecodable bytes; this audit did not project all unused labels to recheck that diagnostic.

### Check 4: BOM and latest full-column-set era

- Bronze: `FARS2021NationalCSV.zip:FARS2021NationalCSV/accident.csv`, UTF-8 BOM header accepted as `STATE`; Georgia `COUNTY=121`: 149 unique crashes, 145 with one death and four with two. First examples `ST_CASE=130007`, `130014`, each one death.
- Transform path: reader/header handling and required-column guard at lines 621–645, aggregation at lines 785–815, status mapping at lines 823–837.
- Gold: `year=2021/counties.parquet`, `county_fips=13121`: 153 deaths/149 crashes, `final`. State row: 1,809 deaths/1,681 crashes.
- Result: MATCH — `145 + 4 × 2 = 153`; all county metrics match independently.

### Check 5: Latest preliminary year and aggregate formula

- Bronze: `FARS2024NationalCSV.zip:FARS2024NationalCSV/accident.csv`, Georgia `COUNTY=121`: 91 crashes comprising 88 single-death, two double-death and one triple-death crash. Georgia overall: 1,312 crash records, sum `FATALS=1,403`.
- Transform path: `_totals`/aggregate at lines 785–820; year-to-status strict mapping at lines 823–837, with `ARF_YEARS=(2024,)` from the downloader.
- Gold: `year=2024/counties.parquet`, `county_fips=13121`: 95 deaths/91 crashes; state row 1,403 deaths/1,312 crashes. Every row carries `annual_report_file`.
- Result: MATCH — `88 + 2 × 2 + 1 × 3 = 95`; correct preliminary status and complete statewide totals.

### Check 6: Explicit zero county

- Bronze: no `STATE=13, COUNTY=37` crash record in the complete 2024 Georgia selection; the county `13037` exists exactly once in the counties dimension.
- Transform path: complete grid and aggregate left join at lines 801–815; only unmatched count fields are filled with 0.
- Gold: `year=2024/counties.parquet`, `county_fips=13037`: both metrics 0, `annual_report_file`. There are exactly eight zero-crash counties that year.
- Result: MATCH — explicitly generated census zero; not a numeric-cast failure or an unmatched source geography. The 2000 grid independently has nine zeros, including `13037`.

### Check 7: Non-Georgia negative disposition

- Bronze: first record in the 2024 crash member is `STATE=1, ST_CASE=10001, COUNTY=125, YEAR=2024, FATALS=1`.
- Transform path: `STATE == 13` filter at lines 649–655; manifest reason `state_not_georgia`.
- Gold: Georgia's state row equals exactly the sum/count of the 1,312 filtered Georgia records (1,403 deaths); all county keys start with `13`. The inspected Alabama crash contributes neither a county row nor an extra death/crash to Georgia.
- Result: MATCH — intentionally filtered; 36,297 national records minus 34,985 non-Georgia records leaves exactly 1,312 Georgia records.

## Needs Follow-up

- Cosmetic ordering: `file_status` follows the metrics in both `STANDARD_COLUMNS` (lines 194–201) and `columns()` (lines 475–578), despite §1's categorical-before-metric convention. This does not change values, keys, joins, filtering or current contract/Parquet alignment. It is not included as a required transformation fix; any future reorder must keep the declaration and output synchronized and account for the schema-hash change.

## Notes

- Source-year sample and checksum limits are stated in Summary. Unsampled eras were assessed through the code's stable required-column signature, profile and manifest, not fresh source-value verification. In particular, the 2020 encoding case and 2002 `COUNTY=999` record were not independently reread.
- No confirmed accuracy issue justified a Required Fixes section. No transform, contract, gold, bronze, validation output, shared code or prior review was changed. Only this report was written; no scratch files were created.
- No source was downloaded or current online release status inferred. File status is assessed against the on-disk snapshot's downloader and retrieval provenance.
- Data/documentation license: CC BY 4.0; credit Georgia Civic Data (georgiacivicdata.org) and the original source, NHTSA FARS. Source data remains subject to its publisher's terms.
