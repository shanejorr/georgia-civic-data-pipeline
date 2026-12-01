# Data Review: births

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 800 gold rows and 2,400 metric values reconcile exactly to the pinned Vintage 2025 bronze file; no transformation accuracy defects were found.

## Summary

- Review date: 2026-10-27 (America/New_York).
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review for `census/pep/births` only.
- Artifact freshness: FRESH — both bronze checksums match the profiling inventory; the current transform predates the manifest, and passing validation follows contract emission and every gold write.
- Independently parsed the entire CSV with Python's Latin-1 `csv.DictReader`, reconstructed every expected key and metric without calling transform helpers, and compared them with all ten actual Parquet files: zero missing keys, extra keys, duplicate keys, or unequal metric values.
- Separately exercised the actual read, reshape, harmonization, collision guard, deduplication, and geography-nulling functions in memory. Their final frame equals gold, and the reconstructed manifest equals the saved manifest except for its generation timestamp.
- Saved validation: 22 passes, zero failures, zero warnings. Independently executed all 11 contract quality queries against current gold in an in-memory DuckDB connection; every assertion passed.

## Files Reviewed

- Transform: `src/etl/census/pep/births/transform.py`.
- Contract: `contracts/census/births.odcs.yaml`.
- Shared bronze directory, resolved from `topic-status.yaml`: `data/bronze/census/pep/net_international_migration/`.
- Bronze data: `data/bronze/census/pep/net_international_migration/co-est2025-alldata.csv` — 2,071,735 bytes, 99 columns, 3,195 data records, one schema era.
- Bronze documentation: `data/bronze/census/pep/net_international_migration/CO-EST2025-ALLDATA.pdf`, `bronze-data-structure.md` (including the births/deaths addendum), and `_provenance.md` in that same directory. The actual four-page layout PDF was read with `pdftotext` to stdout.
- Gold files: `data/gold/census/births/year={2021,2022,2023,2024,2025}/{counties,states}.parquet` — all ten files read directly.
- Manifest: `data/gold/census/births/_transform_manifest.json`.
- Validation report: `data/gold/census/births/_validation.json`.
- Supporting code: `src/etl/census/pep/net_international_migration/download.py`, `src/etl/census/_readers.py`'s required-column interface as used by the transform, and relevant reader, transformer, metadata, contract-emitter, contract-reader, and validator utilities in `src/utils/`.
- Dimension evidence: `data/gold/_dimensions/counties.parquet`; `contracts/_dimensions/counties.odcs.yaml`, `contracts/_dimensions/tracts.odcs.yaml`, and `contracts/education/_dimensions/districts.odcs.yaml`.
- Workflow references: `AGENTS.md` / `CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/census/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the data-cleaning-standards/checklist, bronze-data-structure, transform-topic, data-review-claude, fix-from-reviews, and full-pipeline skill instructions.
- External semantic cross-check: the Census Bureau's [Vintage 2025 methodology statement](https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2025/methods-statement-v2025.pdf) and [annual methodology update](https://www.census.gov/newsroom/blogs/random-samplings/2026/01/updates-data-methodology-population-estimates.html), retrieved read-only through Tavily. These confirm residence-based births, the estimate-year convention, and recent provisional data; they do not replace bronze as the numerical audit source.

## Contract Verification

- Schema/parquet column match: PASS — all ten files have exactly `year, county_fips, district_code, tract_geoid, num_births, avg_population, birth_rate_per_1k`, in that order, matching `COLUMNS`, `STANDARD_COLUMNS` minus `detail_level`, and contract properties.
- Column roles and grain: PASS — roles are `year`, `fk_county`, `fk_district`, `fk_tract`, and three metrics. The logical primary key is `(year, county_fips, district_code, tract_geoid)`; nullable geography keys encode the published state row correctly. There are 800 unique key tuples.
- Metric units and derived quality checks: PASS — `num_births` is Int64/count/numerator; `avg_population` is Float64/count/denominator; `birth_rate_per_1k` is Float64/rate_per_population and the sole key metric. The derived population exposure legitimately contains half-person averages, is explicitly documented, and is preserved without integer rounding. The published rate stays per 1,000, not divided by 100 or 1,000. All three non-negative guards are emitted.
- Categorical enums: N/A — no demographic or topic categorical column. Geography identifiers are FKs, not categorical enums.
- Detail levels and layout metadata: PASS — `counties` and `states` only; default `counties`; partition column `year`; path `census/births/year={year}/{detail}.parquet`; local and S3 server definitions agree with actual layout. Available years are exactly 2021–2025, with no gaps.
- Foreign-key descriptors: PASS — the three target key descriptors agree with their dimension contracts. County keys resolve to the global counties dimension; district and tract FKs are entirely NULL as documented.
- Schema hash/version consistency: PASS — `census.births`, subtopic `pep`, version `1.0.0`, status `active`, year range `2021-2025`. Recomputed schema hash is `96b6d091efcc8c7355d007db3a4c34721e2a3f2bd3e9dccecf7565d0c845c041`, exactly matching the contract. This is a new, unapproved topic, with no previous approved schema requiring a version bump.

## Validator Verification

- `_validation.json` fresh + passing: PASS — transform mtime `2026-10-28T03:17:54.569196+00:00`; manifest generated `2026-10-28T03:17:55.204377+00:00`; contract mtime `2026-10-28T03:17:55.270837+00:00`; validation timestamp `2026-10-28T03:21:30.098074+00:00`, `passed: true`. UTC dates fall on October 28; the local review date is October 27.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 recorded check entries pass, including `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql`, `foreign_keys`, and `canonical_vocabulary`, plus geography checks for both detail levels.
- Validator warnings explained: N/A — zero warnings; no metric NULLs, suppression markers, or null-rate spikes.
- §15b quality-check coverage (cross-column invariants authored): PASS — seven authored checks cover county-to-state births and denominator partitions, exactly one state plus 159 county rows per year, rate/component agreement, complete metrics, and always-NULL district/tract keys. They match the current `QUALITY_CHECKS` declaration. Together with non-empty and three derived range checks, all 11 SQL assertions pass against actual gold: `non_empty` returns 800; every violation query returns 0.

## Manifest Verification

- Files processed coverage: PASS — exactly the pinned CSV, era `vintage_2025`, 3,195 bronze records, and the exact 99-column source header. The PDF is definitions rather than observations; the two Markdown files are provenance/profiling documentation. There are no additional unprocessed data files or unexplained gold files.
- Categorical and recode coverage: PASS — `categorical_mappings: {}` is appropriate because no categorical survives into facts. The only source-level routing is exhaustively verified: Georgia `STATE='13'`, `SUMLEV='040'` (one state), `SUMLEV='050'` (159 counties); county FIPS concatenation and state NULLing match every output key. No fallback category or unmapped value exists.
- Row-count reconciliation: PASS — `total_bronze=800`, `total_gold=800`, `total_filtered=0`; each served year records 160 input geography rows and 160 output rows. These are year-expanded Georgia observations, not the national CSV's physical row count. The separately recorded national filter accounts for all 3,035 excluded rows.
- Metric stats sanity: PASS — recomputed all 15 metric/year summaries, including min, max, rounded mean, non-null count, NULL count, and NULL proportion. They match the manifest; all 2,400 gold metric cells are finite and non-null. Births span 12–126,446 including state totals (county maximum 12,501), population exposure 1,563.5–11,253,478, and rates 4.46188804–21.88011053 per 1,000.
- Read loss/masks/reclassification: PASS — no events in the saved manifest; the independent parser also reads exactly 3,195 complete, 99-field records. No masked or default-filled metrics occur.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the single CSV is fully read; all 160 Georgia geography records contribute to all five served years. Both bronze file checksums pass `scripts/check_bronze_freshness.py census pep births` with no unanalyzed files.
- Filter accounting: PASS — 3,195 national rows -> 160 Georgia rows, excluding 3,035 rows across the other 50 state/DC jurisdictions. No Georgia geography is filtered. The 160 partial-period `BIRTHS2020` observations are deliberately omitted under the Census domain rule; `RBIRTH2020` does not exist, and `POPESTIMATE2020` is retained as 2021's denominator input. Both decisions are logged and recorded in manifest notes.
- Join accounting: N/A for transformation — no data merge or lookup join supplies a key or metric. For downstream county joins, the dimension has exactly 159 rows and 159 distinct keys; all 159 fact county keys match, with zero unused dimension keys. A left lookup preserves all 795 county observations plus five NULL-key state rows: 800 rows before and after, with no multiplication.
- Deduplication accounting: PASS — zero duplicate geography keys in the 160 source rows; zero duplicate natural keys before or after `deduplicate_by_levels`. Its explicit `num_births` tie-break removes zero rows. Both source summary levels are covered by `DEDUP_KEYS`, so no unknown level disappears.
- Aggregation/unpivot accounting: PASS — 160 wide Georgia rows x five full estimate years = 800 rows. Actual function counts are 160 after source filtering/geography assignment, 800 after unpivot, 800 after harmonization, 800 after deduplication, and 800 after geography nulling. The published state row is preserved, not synthesized. There is no collapsed-row aggregation case; the derived denominator is arithmetic on two source fields within the same geography record.

Each year below has exactly `counties.parquet` (159 rows) and `states.parquet` (one row) under `data/gold/census/births/year=YYYY/`. County and state sums were checked independently for every year.

| Estimate year | Source geography rows | County gold rows | State gold rows | County births sum = state births | County population exposure sum = state exposure | State published rate per 1,000 | Maximum absolute component-rate error |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 160 | 159 | 1 | 121,375 | 10,762,816.5 | 11.27725257 | 5.4405e-9 |
| 2022 | 160 | 159 | 1 | 125,747 | 10,861,515.0 | 11.57729838 | 5.4136e-9 |
| 2023 | 160 | 159 | 1 | 126,265 | 10,996,830.5 | 11.48194473 | 5.3983e-9 |
| 2024 | 160 | 159 | 1 | 125,708 | 11,133,938.5 | 11.29052401 | 5.3222e-9 |
| 2025 | 160 | 159 | 1 | 126,446 | 11,253,478.0 | 11.23617072 | 5.1332e-9 |

## Reconciliation Checks

- Artifact freshness: PASS — both checksummed source files match the structure report and provenance; manifest inventory matches actual source data; all gold writes precede the manifest and validation. No stale partition exists.
- Contract freshness: PASS — emitted immediately after this transform's manifest; authored column order/types/units and all seven authored SQL checks match current code and gold. No `_metadata.json` dependency.
- Year coverage: PASS — suffix years 2021–2025 all present; 2020 partial period absent; no observations inferred from filename vintage alone. One schema era covers the entire source.
- Row preservation: PASS — the independent expected/gold comparison checks all 800 keys and 2,400 metric values exactly, with zero losses, additions, duplicates, or unequal values.
- Column coverage: PASS — every in-scope key and metric has forward and reverse lineage below; the other source families are excluded under the shared-bronze scope, not silently discarded from births.
- Recode accuracy: PASS — all `STATE`, `COUNTY`, and `SUMLEV` combinations produce the expected geography keys/detail level. No demographic or topic categorical recoding occurs.
- Asian-family demographic recodes (§5b): N/A — neither the source family nor gold has demographic breakdowns.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographic labels or collisions.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — actual seven-column order matches the contract and census key prefix in every file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the domain's allowed natural geography FKs and metrics survive; no source names, region/division codes, or crosswalk attributes are stored.
- Canonical column vocabulary (§16): PASS — saved validator passes; count uses `num_births`, derived average uses `avg_population`, and the rate name carries its per-1,000 scale. No forbidden variants.
- Shared categorical utilities applied (§10a): N/A — no `demographic`, `grade_level`, or `subject` column.
- Tidy long format (§9): PASS — year suffixes become rows; no year- or demographic-specific output columns.
- FK keys present in dimension tables (§13): PASS — all 159 `county_fips` values match the unique global county key set. District/tract keys have no populated values; no school or demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — natural-key grain, county dimension relationships, population-rate unit, headline metric, numerator/denominator markers, period meaning, and NULL semantics are coherent. No filterable fact categorical exists. This checks the data/contract interface; the unapproved topic was not activated or exercised through a live API.
- Standards compliance (catch-all for §1–§16): PASS — year Int32; FKs Utf8; births Int64; rate and documented fractional exposure Float64. No suppressed/negative/nonfinite source values need masking. Strict casts preserve every present numeric value. Geography nulling uses the shared census rules; pre-export validation and null-rate checks run before export; final statistics follow deduplication; only populated detail files are present. Birth count, its rate, and its population denominator form one measure family.

### Field-level lineage and source-column disposition

| Gold field | Bronze input or explicit constant | Transform path | Verification |
|---|---|---|---|
| `year` | `BIRTHS{Y}` / `RBIRTH{Y}` suffix; full years 2021–2025 | `SERVED_YEARS`, lines 122–127; `unpivot_years`, lines 530–536 | All five suffix years expand for all 160 geographies; no 2020 output. |
| `county_fips` | `STATE + COUNTY` for `SUMLEV='050'`; NULL for `040` | `read_vintage`, lines 502–517 | All 159 zero-padded five-character keys match bronze and the county dimension. |
| `district_code` | Explicit typed NULL: source has no district geography | `read_vintage`, lines 506–513; shared geography nulling, lines 712–716 | NULL in all 800 rows. |
| `tract_geoid` | Explicit typed NULL: source has no tract geography | Same path | NULL in all 800 rows. |
| `num_births` | `BIRTHS2021`–`BIRTHS2025` | `unpivot_years`, line 540 | All 800 integer cells equal source. |
| `avg_population` | `(POPESTIMATE{Y-1} + POPESTIMATE{Y}) / 2` | `unpivot_years`, lines 541–549 | All 800 derived exposures equal independent recomputation exactly, including `.5`. |
| `birth_rate_per_1k` | `RBIRTH2021`–`RBIRTH2025` | `unpivot_years`, lines 550–552 | All 800 float values equal parsed source rates exactly; count/exposure formula agrees within source rounding. |

The complete 99-column source inventory is accounted for as follows:

| Source group | Columns | Disposition for births |
|---|---:|---|
| `SUMLEV`, `STATE`, `COUNTY` | 3 | Geography routing and FK assembly. |
| `POPESTIMATE2020`–`2025` | 6 | Inputs to the rate denominator. |
| `BIRTHS2021`–`2025`, `RBIRTH2021`–`2025` | 10 | In-scope numerator and published rate. |
| `BIRTHS2020` | 1 | Explicitly excluded partial period, documented by `note_partial_period`, lines 606–632. |
| `REGION`, `DIVISION` | 2 | Constant Georgia classifications, not fact grain. |
| `STNAME`, `CTYNAME` | 2 | Descriptive geography names, omitted from facts; `STNAME` is also used in filter logging. |
| `ESTIMATESBASE2020` | 1 | April 1 population base, not the July 1 rate denominator. |
| `NPOPCHG*`, `DEATHS*`, `NATURALCHG*`, `INTERNATIONALMIG*`, `DOMESTICMIG*`, `NETMIG*`, `RESIDUAL*` (2020–2025) | 42 | Other events/measure families, outside this shared-bronze topic. |
| `GQESTIMATESBASE2020`, `GQESTIMATES2020`–`2025` | 7 | Group-quarters population family, outside births. |
| `RDEATH*`, `RNATURALCHG*`, `RINTERNATIONALMIG*`, `RDOMESTICMIG*`, `RNETMIG*` (2021–2025) | 25 | Rates for other events, outside births. |
| **Total** | **99** | **No unexplained source field.** |

## Spot Checks

All CSV line numbers below are one-based physical lines including the header. They identify rows in `data/bronze/census/pep/net_international_migration/co-est2025-alldata.csv`. The independent CSV parser found no multiline-record ambiguity.

### Check 1: Earliest full year, published state row, and fractional denominator

- Bronze: line 401, `SUMLEV='040', STATE='13', COUNTY='000'`; `BIRTHS2021=121375`, `POPESTIMATE2020=10732595`, `POPESTIMATE2021=10793038`, `RBIRTH2021=11.27725257`.
- Transform path: `read_vintage`, lines 502–517, NULLs county geography; `unpivot_years`, lines 530–552, selects 2021 and derives `(10732595 + 10793038) / 2 = 10762816.5`. Independently, `121375 * 1000 / 10762816.5 = 11.277252566742172`.
- Gold: `data/gold/census/births/year=2021/states.parquet`, all three geography keys NULL; `num_births=121375`, `avg_population=10762816.5`, `birth_rate_per_1k=11.27725257`.
- Result: MATCH — preserved published aggregate, reshaped year, and correctly derived denominator; not a synthesized state total.

### Check 2: Latest year and largest county birth count

- Bronze: line 461, Fulton County, `STATE='13', COUNTY='121', SUMLEV='050'`; `BIRTHS2025=12501`, populations `1090468` and `1098791`, `RBIRTH2025=11.42030249`.
- Transform path: lines 508–511 assemble `13121`; lines 540–552 derive `(1090468 + 1098791) / 2 = 1094629.5` and preserve the rate. Recomputed rate is `11.420302485909616`.
- Gold: `data/gold/census/births/year=2025/counties.parquet`, county `13121`; `(num_births, avg_population, birth_rate_per_1k) = (12501, 1094629.5, 11.42030249)`.
- Result: MATCH — source count/rate preserved and half-integer exposure retained.

### Check 3: Interior year and zero-padded county component

- Bronze: line 402, Appling County, `STATE='13', COUNTY='001'`; `BIRTHS2023=206`, populations `18466` and `18532`, `RBIRTH2023=11.13573707`.
- Transform path: lines 508–511 produce `13001` without losing the county component's leading zeros; lines 530–552 produce year 2023 and exposure `18499.0`.
- Gold: `data/gold/census/births/year=2023/counties.parquet`, county `13001`; `(206, 18499.0, 11.13573707)` for the three metrics.
- Result: MATCH — preserved and reshaped.

### Check 4: Extreme counts, exposure, and rates remain source-backed

- Bronze: line 532, Taliaferro County (`13265`), 2022 births `12`, populations `1569` and `1602`, rate `7.56859035`; its 2021 populations are `1558` and `1569`, births `16`, rate `10.23345059`. Line 440, Crawford County (`13079`), 2021 births `54`, populations `12093` and `12112`, rate `4.46188804`. Line 427, Chattahoochee County (`13053`), 2022 births `194`, populations `9015` and `8718`, rate `21.88011053`.
- Transform path: `unpivot_years`, lines 530–552, direct numeric casts plus two-population mean; no imputation, clipping, or mask.
- Gold: matching county/year rows carry respectively `(12, 1585.5, 7.56859035)`, `(16, 1563.5, 10.23345059)`, `(54, 12102.5, 4.46188804)`, and `(194, 8866.5, 21.88011053)`. The lowest birth count, smallest exposure, and both global rate extrema are valid source values.
- Result: MATCH — extreme-but-possible values preserved correctly.

### Check 5: Latest state maximum and complete county rollup

- Bronze: line 401, Georgia, `BIRTHS2025=126446`, `POPESTIMATE2024=11204208`, `POPESTIMATE2025=11302748`, `RBIRTH2025=11.23617072`. Independently summing the 159 county rows gives births `126446` and mean-population exposure `11253478.0`.
- Transform path: lines 540–552 preserve the state source record and compute its exposure; `record_partition_cross_check`, lines 559–603, records rather than creates the aggregate.
- Gold: `data/gold/census/births/year=2025/states.parquet` contains `(126446, 11253478.0, 11.23617072)`; all 159 county rows sum exactly to the first two values. Recomputed pooled rate is `126446 * 1000 / 11253478 = 11.236170719843233`.
- Result: MATCH — published aggregate and formula reconcile; all five years also pass the partition table above. No collapsed-row gold aggregation exists to trace.

### Check 6: Deliberate partial-period exclusion

- Bronze: line 401 has `BIRTHS2020=29838`, covering April–June 2020 per the actual layout PDF; the 159 county partial-period values also sum to `29838`. There is no `RBIRTH2020` source column.
- Transform path: `SERVED_YEARS`, lines 122–127, excludes 2020; `note_partial_period`, lines 606–632, records the value and reason; `POPESTIMATE2020` still enters 2021's exposure.
- Gold: no `year=2020` partition or row; the 2021 denominator in Check 1 includes `POPESTIMATE2020` correctly.
- Result: MATCH — intentional, standards-backed period exclusion; no lost full-year observation.

### Check 7: Deliberate non-Georgia exclusion

- Bronze: line 3, Autauga County, Alabama, `STATE='01', COUNTY='001', BIRTHS2025=730`.
- Transform path: `read_vintage`, lines 473–494, keeps only `STATE='13'` and records all 3,035 excluded national rows.
- Gold: zero `county_fips='01001'` rows in any year; all 159 populated county keys start with `13`.
- Result: MATCH — out-of-scope geography filtered explicitly; every Georgia county remains.

## Notes

- Independence: no existing Claude, Codex, or Kimi topic review was read. Only this report was created; the transform, contracts, bronze, gold, and saved validation were not rewritten. Transform helper calls and DuckDB quality queries ran in memory; no transform export or validator report-writing entry point was invoked.
- Bronze SHA-256: CSV `4f5a499d851e2cb48fd7a5405e5a9235453a8a66933657aacd10df0e264f35d5`; layout PDF `e4505092c49ce54a3b73867f446b341655c8cc137e3d61ed7cce6b4423e6fb90`.
- Reviewed transform SHA-256: `2f98cf890aa8d60deea04fd7bf08d23218bb7d2fcb3f891b56b63db872e2664e`; contract SHA-256: `c7819e3c15a964e453600550ffa7c1bcccd08b32679da6cbfb23d2c37a21ffd0`.
- Served prose correctly distinguishes estimate years from calendar years and point estimates from sampling margins. The [official Vintage 2025 methodology](https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2025/methods-statement-v2025.pdf) confirms full-detail vital records through calendar 2023, provisional state totals for 2024 through June 2025, and geographic distributions carried forward from the last final year. The contract discloses the uncertainty of recent estimates and vintage revisions.
- This verdict establishes fidelity to the pinned local source and contract. `topic-status.yaml` still has `approved: false`; approval, publication, and auditing other measure families were outside this review.
