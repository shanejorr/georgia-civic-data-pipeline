# Data Review: hiv_new_diagnoses

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 960 gold rows and 1,920 metric cells reconcile to the six bronze PDFs, including documented suppression, rate harmonization and calculated state rates. No required transform fixes found.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all six bronze checksums match the structure report; the current transform and shared reader predate the manifest; validation follows the manifest and passes. All 12 expected Parquet files are present.
- Method: Independently extracted county rows, Table 1 totals and population totals from every PDF using `pdftotext -layout` and an audit parser separate from the transform's parser. Compared every resulting key and metric, including NULLs, against actual gold. Separately replayed the existing build and masking functions in memory without writing runtime artifacts.
- Scope follows `topic-status.yaml`: shared bronze `health/dph/hiv_surveillance`, diagnoses family only. PWH is the separate `people_living_with_hiv` family; other report tables have the dispositions recorded below.

## Files Reviewed

- Transform: `src/etl/health/dph/hiv_new_diagnoses/transform.py`
- Shared reader and logic: `src/etl/health/dph/_hiv.py`; source inventory in `src/etl/health/dph/download.py`; PDF extraction in `src/etl/immigration/_readers.py`.
- Contract: `contracts/health/hiv_new_diagnoses.odcs.yaml`
- Bronze directory: `data/bronze/health/dph/hiv_surveillance/`, resolved from the topic's `bronze:` field. All six PDFs were inspected, covering all three layout eras:
  - `HIV_EPI_2019_GA_HIV_Surveillance_Summary_12072023_fixed error.pdf`
  - `HIV_EPI_2020_GA_HIV_Surveillance_Summary_120723_Fixed error.pdf`
  - `HIV_EPI_2021_GA_HIV_Surveillance_Summary_20231207_fixed error.pdf`
  - `HIV_EPI_2022_HIV_Surveillance_Summary_20240318.pdf`
  - `HIV Surveillance Summary Report, Georgia, 2023_updated on 3.13.26_ally.pdf`
  - `HIV_EPI_2024_GA_HIV_Surveillance_Summary_202604.pdf`
- Bronze profiling: `data/bronze/health/dph/hiv_surveillance/bronze-data-structure.md`.
- Gold files: `data/gold/health/hiv_new_diagnoses/year={2019,2020,2021,2022,2023,2024}/{counties,states}.parquet`, all 12 files.
- Manifest: `data/gold/health/hiv_new_diagnoses/_transform_manifest.json`
- Validation report: `data/gold/health/hiv_new_diagnoses/_validation.json`
- Dimensions: `data/gold/_dimensions/counties.parquet`, with the county and tract FK definitions in `contracts/_dimensions/{counties,tracts}.odcs.yaml`.
- Supporting context: `CLAUDE.md` / `AGENTS.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` B4, the cleaning standards and code-review checklist, and the bronze/transform/review/fix/pipeline workflow skills. Relevant shared crosswalk, transformer, contract-emission/reading and validation code was inspected; sibling HIV component/unit declarations were compared.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year`, `county_fips`, `tract_geoid`, `num_hiv_diagnoses`, `hiv_diagnoses_per_100k`, in that order. Actual Polars types are Int32, String, String, Int64 and Float64, matching the declaration and contract physical types. Only year is required; metric NULLs and structural geography NULLs are valid.
- Column roles and grain: PASS — roles are `year`, `fk_county`, `fk_tract`, `metric`, `metric`; the natural grain is `(year, county_fips, tract_geoid)`. The 960 tuples are unique, treating NULL keys as equal. Exactly one state row has NULL county and tract keys in each year; the other 159 rows have distinct county keys and NULL tracts.
- Metric units and derived quality checks: PASS — count is `count`; headline rate is `rate_per_population`, preserving events per 100,000 rather than dividing by 100. Both have non-negative guards. Exactly one key metric is declared. The count is its numerator component; no county population is fabricated or tagged as a denominator, and rates have no unsupported pooled-rate declaration.
- Categorical enums: N/A — no topic categorical or demographic columns. County FIPS is an FK; its complete name-to-key recode is verified separately.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`; partition `year`; path `health/hiv_new_diagnoses/year={year}/{detail}.parquet`; local and S3 server paths agree with the current layout. Year range and available years are 2019–2024 with no gaps.
- Foreign-key descriptors: PASS — `county_fips -> counties.county_fips` and `tract_geoid -> tracts.tract_geoid`, both global and consistent with their dimension primary keys. All 159 populated county keys resolve. There are no populated tract keys or education composite keys.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the emitter's schema hash gives `d3775c93c7985052da8ba83e6f752e6f4aff514ad412756ab9039ce8891df142`, exactly the contract value. The ordered authored columns, units, key metric, component and null meanings match the emitted properties.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T11:45:06.374585+00:00`; validation timestamp `2026-10-28T11:46:36.999291+00:00`, `passed: true`, 22 passes, zero failures and zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass in the runtime report. Independently executed all 11 contract quality SQL queries against the current gold in an in-memory DuckDB connection: `non_empty` returns 960; every violation query returns 0.
- Validator warnings explained: N/A — none. The substantial metric NULL rates reconcile exactly to source censoring, source rate markers and the recorded masks, rather than cast or join loss.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce one state plus 159 counties per year, no published counts of 1–4, zero count iff zero rate, complete state metrics, county count sum no greater than state, year floor, always-NULL tracts, and a rate exactly where count is zero or at least 12. There is no proportion partition or available population denominator requiring another arithmetic reconciliation check.

## Manifest Verification

- Files processed coverage: PASS — all six current PDFs occur once, with the correct data years and eras; extraction shapes are 177 county-table rows in 2019–2022 and 178 in 2023–2024. `_provenance.md` and the structure report are documentation, not additional data inputs. No unexpected bronze data files or gold partitions exist.
- Categorical and recode coverage: PASS — all 159 observed county names exactly match `bronze_values_seen`; every `map_used` entry agrees with the actual counties dimension and independently reconstructed keys; all 159 `gold_values_produced` appear in gold; `unmapped_count` is 0. Suffix and footnote removal preserve identities, including Stewart and Macon County.
- Row-count reconciliation: PASS — 1,064 county-table rows plus six Table 1 total rows = 1,070 accounted source rows. Remove 108 district rows and two duplicate state representations = 960 gold rows, exactly the manifest. No read-loss events are recorded; complete county inventories and independent extraction support the zero-loss result rather than relying only on candidate-line accounting.
- Metric stats sanity: PASS — independently recalculated each year/metric's non-NULL count, NULL count, minimum, maximum and rounded mean; all agree with the manifest's final-output stats. Counts range from 0 to 2,575 including state rows; rates from 0.0 to 112.6 per 100,000. All 87 extra rate NULLs are separately explained and reproduced.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one PDF for each calendar year; issue dates embedded in filenames do not become data years. All three source eras and their special paths were inspected. District/MSA tables have no supported health geography key; state subgroup tables are explicitly outside these two county-rate topics in the bronze classification. PWH fields feed the sibling topic. No diagnoses-family county observation is omitted.
- Filter accounting: PASS — each year removes 18 district rows from gold after using them for checks. In 2023–2024 the county-table state row equals Table 1 and is represented once. The manifest records all 110 removals by reason. Metric masking removes no rows: 86 rates on counts 5–11 and one rate on a censored count become NULL.
- Join accounting: PASS — the counties lookup has 159 unique normalized names and 159 unique FIPS codes. The initial distinct-name lookup is 159 -> 159 with zero unmatched names or unused Georgia county keys; joining back is 954 -> 954 with zero NULL FIPS. For district checks in every year, 18 unique district keys join to 18 unique county-group keys, producing 18 rows, zero unmatched keys and no multiplication. Neither join filters observations.
- Deduplication accounting: PASS — before dedup there are 960 rows and zero duplicate natural-key groups; after dedup there are 960. The explicit count tie-break is unused. Each source county occurs once per report, and report years do not overlap. State-copy removal is explicit and separately counted, not an accidental dedup loss.
- Aggregation/unpivot accounting: PASS — the county table is already long and undergoes no unpivot or gold subgroup aggregation. State counts come from Table 1, never a sum of counties. The only new metric values are the documented 2019–2022 state rates. District aggregation is for checking only; an uncensored recomputation is included in Check 10. Geography nulling preserves 960 rows.

The source row ledger is exact; “Table 1” counts the additional statewide total consumed from that report. Every gold count is 159 counties plus one state.

| Year / PDF | County-table rows | Table 1 | Districts excluded | Duplicate state excluded | Gold |
|---|---:|---:|---:|---:|---:|
| 2019 | 177 | 1 | 18 | 0 | 160 |
| 2020 | 177 | 1 | 18 | 0 | 160 |
| 2021 | 177 | 1 | 18 | 0 | 160 |
| 2022 | 177 | 1 | 18 | 0 | 160 |
| 2023 | 178 | 1 | 18 | 1 | 160 |
| 2024 | 178 | 1 | 18 | 1 | 160 |
| Total | 1,064 | 6 | 108 | 2 | 960 |

County metrics reconcile by year as follows. Sums exclude source-censored counts and are never substituted for Georgia's total. Rate columns count non-NULL county rates, including real zeros.

| Year | Published county count sum | Count NULLs | Real zero counties | Source rates | Extra rate masks | Gold rates | State count / rate |
|---|---:|---:|---:|---:|---:|---:|---|
| 2019 | 2,351 | 67 | 33 | 92 | 32 | 60 | 2,504 / 23.6 |
| 2020 | 1,877 | 70 | 40 | 90 | 24 | 66 | 2,016 / 18.8 |
| 2021 | 2,212 | 81 | 23 | 78 | 31 | 47 | 2,412 / 22.3 |
| 2022 | 2,403 | 79 | 21 | 52 | 0 | 52 | 2,575 / 23.6 |
| 2023 | 2,280 | 69 | 29 | 61 | 0 | 61 | 2,442 / 22.1 |
| 2024 | 2,335 | 67 | 32 | 62 | 0 | 62 | 2,485 / 22.2 |

The 2020 masks are 23 rates on counts 5–11 plus Upson's rate on `<5`. All 433 censored county counts remain NULL. Gold rate NULL counts, including the complete state rows, are respectively 99, 93, 112, 107, 98 and 97, matching the manifest.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksum/inventory gate passes; manifest, validation and actual partitions agree; audited inputs and runtime outputs were checked for changes during the review.
- Contract freshness: PASS — current authored column properties agree with the contract and all Parquet schemas; no `_metadata.json` dependency.
- Year coverage: PASS — exactly 2019–2024 in bronze, manifest, contract and gold. Three eras: county labels `County` in 2019–2021, `Co.` in 2022, then Table 35 with a state row in 2023–2024. Titles identify the data year despite later publication dates.
- Row preservation: PASS — every county observation survives; all source-row count changes have explicit dispositions; all 960 independently reconstructed rows equal gold.
- Column coverage: PASS — filename/title -> `year`; county label -> `county_fips`; domain structural constant -> NULL `tract_geoid`; diagnoses N -> `num_hiv_diagnoses`; diagnoses rate -> `hiv_diagnoses_per_100k`, subject to the documented masks. State count comes from Table 1; 2019–2022 state rate also consumes the report's population total. PWH metrics, district identities and Stewart's footnote are deliberately excluded from this family's fact columns; the footnote informs limitations.
- Recode accuracy: PASS — every county recode is verified; `<5` becomes NULL count; `-`, `--` and `---` become NULL rates. No unknown/other fallback, default-zero metric or untraceable observation is introduced.
- Asian-family demographic recodes (§5b): N/A — this topic has no demographic rows or columns. The reader's race maps are not applied to these gold rows; the source's combined/split Asian buckets are not relabeled or synthesized here.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — only all-person county/state observations are served.
- Demographic collision aggregation before dedup (§5): N/A — no demographic mapping or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — year, county, tract, count, rate, consistently in all files and the contract.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no name, extraction-provenance or district-label column leaks into facts. The required geography FK `tract_geoid` is intentionally present and always NULL.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — `num_hiv_diagnoses` uses the count prefix, and the rate name states its per-100k scale. Education-specific names do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject columns. County normalization uses the shared county crosswalk.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one row per geography/year, one diagnoses family; no wide demographic or year measures.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — the applicable county FK resolves for all 159 keys. No school, district or demographic FK; tract FK is entirely NULL.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — the contract correctly exposes state/county geography, the rate headline, count numerator, NULL meanings, original units and lack of county-population weights. Limitations distinguish diagnosis from infection, warn about testing disruption and correctional facilities, and disclose calculated state rates and historical rate masks. There is no topic categorical filter to misinterpret.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — proper key/metric types, one measure family, real zeros preserved, publisher suppression protected, shared geography rules applied, non-negative extreme rate retained, masks recorded before final stats/export, and validation called after contract emission. PDF-specific strict token parsing handles suppression explicitly before casting; it does not silently cast valid data away.

## Spot Checks

PDF page numbers below are one-based physical pages. All PDF paths are under `data/bronze/health/dph/hiv_surveillance/`; each year refers to the exact filename listed in Files Reviewed. Gold paths below are under `data/gold/health/hiv_new_diagnoses/`.

### Check 1: Earliest-era published rate preserved

- Bronze: 2019 PDF, p. 39, Table 29: `Paulding County 15 8.9 337 199.8`.
- Transform path: `_county_table` / `read_report`, `transform.py:379–404,483–544`; shared county lookup at `transform.py:556–558`. The rate mask at `transform.py:581–611` leaves count 15 unchanged.
- Gold: `year=2019/counties.parquet`, `county_fips=13223`: diagnoses 15, rate 8.9, tract NULL.
- Result: MATCH — preserved; PWH values are excluded from this family.

### Check 2: Historical small-count rate harmonized explicitly

- Bronze: 2019 PDF, p. 39, Table 29: `Bartow County 7 6.5 213 197.7`. The report's methods p. 8 and county-table footnote say rates under 12 are unreliable/not calculated, despite this printed value.
- Transform path: `transform.py:581–611`, `_hiv.null_rates_under_rule`; this observation is one of the pinned 32 masks in 2019.
- Gold: `year=2019/counties.parquet`, `county_fips=13015`: diagnoses 7, rate NULL.
- Result: MATCH — documented harmonization, not an unexplained cast loss. The bronze structure report explicitly permits this handling; both the contract and manifest disclose it.

### Check 3: Rate exposing a censored count removed

- Bronze: 2020 PDF, p. 40, Table 29: `Upson County <5 3.8 68 256.3`.
- Transform path: strict count parser maps `<5` to NULL; `transform.py:585–611` identifies the censored count and pins `(2020,13293)` as the one such rate mask.
- Gold: `year=2020/counties.parquet`, `county_fips=13293`: both diagnoses and rate NULL; row retained.
- Result: MATCH — the published rate cannot undo the publisher's count suppression.

### Check 4: Minimum-rate-count boundary preserved

- Bronze: 2021 PDF, p. 39, Table 29: `Bartow County 12 10.8 241 217.4`.
- Transform path: `read_report` selects diagnoses; `transform.py:592–610` masks 1–11, not 12.
- Gold: `year=2021/counties.parquet`, `county_fips=13015`: diagnoses 12, rate 10.8.
- Result: MATCH — correct threshold and no off-by-one suppression.

### Check 5: Renamed county-label era and highest rate

- Bronze: 2022 PDF, p. 40, Table 29: `Butts Co. 30 112.6 192 720.5`.
- Transform path: shared parser strips `Co.`; `transform.py:556–558` resolves Butts to `13035`; `check_documented_values`, `transform.py:614–642`, pins the maximum.
- Gold: `year=2022/counties.parquet`, `county_fips=13035`: diagnoses 30, rate 112.6.
- Result: MATCH — extreme but possible rate preserved on its original per-100k scale.

### Check 6: Latest-era source suppression preserved

- Bronze: 2023 PDF, p. 47, Table 35: `Catoosa Co. <5 --- 80 116.1`.
- Transform path: `_hiv` token conversion and `read_report` diagnoses selection, `transform.py:528–534`.
- Gold: `year=2023/counties.parquet`, `county_fips=13047`: diagnoses NULL, rate NULL, row retained.
- Result: MATCH — suppression markers do not become zeros or strings.

### Check 7: Latest-year numeric values and family separation

- Bronze: 2024 PDF, p. 47, Table 35: `Fulton Co. 481 44.1 17,441 1599.6`.
- Transform path: `transform.py:528–534` selects the first count/rate pair; county FIPS resolves to `13121`; the documented-values check pins 481 and 44.1.
- Gold: `year=2024/counties.parquet`, `county_fips=13121`: diagnoses 481, rate 44.1.
- Result: MATCH — no confusion with the much larger prevalence pair.

### Check 8: Real zero survives beside suppressed sibling-family data

- Bronze: 2024 PDF, p. 49, Table 35: `Webster Co. 0 0.0 <5 ---`.
- Transform path: diagnoses-only projection and rate rule; source `0`/`0.0` are numerical zeros. PWH censoring is irrelevant to these metrics.
- Gold: `year=2024/counties.parquet`, `county_fips=13307`: diagnoses 0, rate 0.0.
- Result: MATCH — no cross-family or blanket suppression.

### Check 9: State-rate formulas and duplicate state disposition

- Bronze: Table 1 totals and general-population tables give `(diagnoses,population)` of `(2504,10617423)`, `(2016,10710017)`, `(2412,10799566)`, `(2575,10912876)`, `(2442,11029227)`, `(2485,11180878)` for 2019–2024 respectively. Population tables are 30,30,30,31,37,37. The last two county tables also print state pairs 2,442/22.1 and 2,485/22.2.
- Transform path: `_state_row`, `transform.py:407–444`, computes `round(count * 100000 / population, 1)` for 2019–2022 and checks the same calculation against printed state rates in 2023–2024. `transform.py:524–527` counts removal of the duplicate state representation.
- Gold: each `year=YYYY/states.parquet` has one NULL-geography row with the state count/rate in the reconciliation table. For example, `round(2504 * 100000 / 10617423, 1) = 23.6`; the other five results are 18.8, 22.3, 23.6, 22.1 and 22.2.
- Result: MATCH — all six formulas recomputed; state counts are not derived by collapsing counties. The two already-printed state rows are checked and represented once.

### Check 10: District filter and uncensored aggregate recomputation

- Bronze: 2024 Table 35: district `3-1 Cobb-Douglas` diagnoses 195, followed by Cobb 157 and Douglas 38. Neither county count is censored.
- Transform path: `_cross_checks`, `transform.py:447–479`, invokes the shared district grouping and one-to-one join; `transform.py:519–523` records exclusion of the district row from gold.
- Gold: `year=2024/counties.parquet` retains Cobb `13067=157` and Douglas `13097=38`. No district-keyed or duplicate state row is introduced.
- Result: MATCH — `157 + 38 = 195`; the district is a valid intentionally filtered observation at an unsupported geography. Across all years, all 108 district checks pass: uncensored groups exactly, others within the 1–4-per-censored-county bounds. No suppressed-cell residual is exported.

## Notes

- This is a complete comparison of the current topic's county/state rows, not merely the ten illustrative traces. Independent reconstruction matches all 954 county rows plus six state rows, with every metric cell compared including NULLs.
- There is no collapsed-row gold aggregation. District sums are checks only; state rates are calculations from published state counts/populations; duplicate state representations in 2023–2024 agree exactly before one is removed.
- The 86 small-count rate masks are intentional harmonization permitted by the bronze profiling guidance and explicitly documented. They are not source-published missing values; consumers must retain that distinction when interpreting older county coverage.
- No prior Claude or Codex review was read. Only this report was written; transform, shared helpers, contract, bronze, gold, validation and manifest were left unchanged. The review does not approve or publish the topic.
