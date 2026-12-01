# Data Review: deaths

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 800 gold observations and 1,600 metric cells match the shared bronze exactly; file coverage, geography, estimate-year attribution, crude-rate scale, contract and validation reconcile without a required transform fix.

## Summary

- Review date: 2026-10-27 (America/New_York; artifact timestamps below are UTC).
- Review mode: Contract-and-manifest-first, independent of prior review reports.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review for `census/pep/deaths` only.
- Artifact freshness: FRESH — both bronze checksums match the structure report; the current transform predates the manifest; validation follows the manifest and passes every check.
- Coverage: one Vintage 2025 source/schema era, estimate years 2021–2025, five state rows and 795 county rows in ten Parquet files. Partial-period 2020 is intentionally excluded.
- Method: independently parse the entire CSV with Python's `csv.DictReader` and Latin-1 decoding; construct every expected key and metric pair without invoking transform logic; compare against every actual Parquet row. Separately replay the transform's read/reshape/dedup steps in memory and reconstruct its contract properties without writing outputs.

## Files Reviewed

- Transform: `src/etl/census/pep/deaths/transform.py`.
- Contract: `contracts/census/deaths.odcs.yaml`.
- Shared bronze directory, resolved from `topic-status.yaml`: `data/bronze/census/pep/net_international_migration/`.
- Bronze data: `data/bronze/census/pep/net_international_migration/co-est2025-alldata.csv` — 2,071,735 bytes, 3,195 records and 99 columns; inspected in full.
- Bronze documentation: `data/bronze/census/pep/net_international_migration/CO-EST2025-ALLDATA.pdf` — four-page publisher layout, read directly with `pdftotext`; plus the directory's `_provenance.md` and `bronze-data-structure.md`, including its births/deaths addendum.
- Gold: `data/gold/census/deaths/year={2021,2022,2023,2024,2025}/{states,counties}.parquet` — all ten files inspected directly.
- Manifest: `data/gold/census/deaths/_transform_manifest.json`.
- Validation report: `data/gold/census/deaths/_validation.json`.
- Source pin: `src/etl/census/pep/net_international_migration/download.py`.
- Dimension evidence: `data/gold/_dimensions/counties.parquet` and `contracts/_dimensions/counties.odcs.yaml`.
- Supporting context: `AGENTS.md` (symlink to `CLAUDE.md`), `src/etl/CLAUDE.md`, `src/etl/census/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`; the prescribed cleaning standards/checklist and bronze, transform, review, fix and pipeline workflow skills; relevant reader, transformer, metadata, contract emitter/reader, vocabulary and validator implementations in `src/utils/`.
- External primary-source check: the Census Bureau's [Vintage 2025 methodology, Vital Statistics section, pp. 5–6](https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2025/methods-statement-v2025.pdf), retrieved read-only through Tavily to verify the served vital-records-lag explanation. No external file was saved.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year`, `county_fips`, `district_code`, `tract_geoid`, `num_deaths`, `death_rate_per_1k`, in that order. Actual types are Int32, String, String, String, Int64 and Float64. The in-memory emitter projection of `COLUMNS`, including descriptions, units, roles, examples and primary-key markers, equals the contract's properties exactly.
- Column roles and grain: PASS — `year`; `fk_county`, `fk_district`, `fk_tract`; two metrics. Grain is `[year, county_fips, district_code, tract_geoid]`. Its 800 tuples are unique; geography keys are nullable for higher-level rows. State rows have all three geography keys NULL; county rows populate only `county_fips`.
- Metric units and derived quality checks: PASS — `num_deaths` is `count` and the numerator; `death_rate_per_1k` is the sole key metric, with `rate_per_population`. Both have non-negative SQL guards. The rate remains deaths per 1,000, with no percentage rescaling or inappropriate upper bound.
- Categorical enums: N/A — neither the source's in-scope measures nor gold have demographic or topic-categorical axes. Geography identifiers are FKs, not enums.
- Detail levels and layout metadata: PASS — `counties` and `states` only; default `counties`; partition `[year]`; path template `census/deaths/year={year}/{detail}.parquet`; local and S3 server paths target this topic. `year_range` and `available_years` both identify 2021–2025, with no gaps.
- Foreign-key descriptors: PASS — populated county keys target the global counties natural key. District and tract descriptors agree with the standard Census key shape and have no populated values. No school key or composite school join applies.
- Schema hash/version consistency: PASS — independently reconstructing the properties and grain reproduces `4eff596e705a4ec0cdaf4d162faa5e2874814c9374b25adf6f8fd9ea0a9acc3a`; version is `1.0.0`, appropriate for this new topic.
- Served semantics: PASS — the publisher layout confirms estimate year Y means July 1, Y−1 through June 30, Y; 2020 is a partial April–June interval; rates use the mean of the two July 1 populations and a 1,000 multiplier. The methodology supports the contract's 2023 final-detail cutoff, use of provisional data and projections, and county allocation of 2024–2025 totals using earlier distributions. The contract explains that these are PEP estimates, are crude rather than age-adjusted, and differ from calendar-year death statistics.
- Component declaration: PASS — the denominator is a build-time mean of two published population columns, rather than a published denominator field. Numerator-only designation is documented; the helper is excluded, and the contract explicitly disallows averaging county rates or claiming an exact combined rate from the served columns.

## Validator Verification

- `_validation.json` fresh + passing: PASS — transform mtime `2026-10-28T03:24:07.713157+00:00`; manifest `generated_at` `2026-10-28T03:24:38.044926+00:00`; validation timestamp `2026-10-28T03:25:15.988499+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 recorded checks pass, with zero failures and zero warnings. This includes `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql`, `foreign_keys`, `canonical_vocabulary` and both detail levels' geography-nulling checks.
- Validator warnings explained: N/A — none. Both metrics are non-NULL in all five years. District/tract keys are intentionally NULL on every row, not failed enrichment.
- §15b quality-check coverage (cross-column invariants authored): PASS — seven authored checks enforce county-count/state reconciliation, one state plus 159 counties per year, implied-population partition coherence, zero-rate/count correspondence, complete metrics and always-NULL district/tract keys. The emitter adds non-emptiness and two metric bounds. All ten SQL checks were also executed read-only against the actual unioned gold: non-empty count 800; each violation count 0.
- The validator report was read without rewriting it; the transform's write/export/emit/main entry points were not executed.

## Manifest Verification

- Files processed coverage: PASS — the manifest names the only data CSV, `co-est2025-alldata.csv`, `vintage_2025`, national row count 3,195 and all 99 columns in actual source order. The PDF is layout documentation; both Markdown files document provenance/profiling and are not data inputs. No additional bronze source or gold Parquet file is unexplained.
- Categorical and recode coverage: PASS — `categorical_mappings: {}` is appropriate because there are no gold categoricals/demographics. Directly checked the geography decisions for all 160 Georgia rows: `STATE='13'`; `SUMLEV='040'` on the one `COUNTY='000'` state row; `SUMLEV='050'` on 159 counties. No unknown/fallback category is introduced and no unmapped event exists.
- Row-count reconciliation: PASS — 800 manifest gold rows equal 800 actual rows. Each year records 160 eligible bronze geography rows and 160 gold rows, with zero filtered rows and factor 1.0. Those bronze counts represent five year-slices of the same 160 wide source records; physical national rows are separately recorded as 3,195, and the overall wide-to-long expansion of retained records is 5×.
- Metric stats sanity: PASS — independently recomputed each metric's min, max, non-null/null counts and four-decimal mean for all five years; all match the manifest's final-output statistics. Counts are positive, rates finite and positive; no suppression tokens, impossible values or metric nulls occur in the Georgia data.
- Read loss and masks: PASS — the CSV has exactly 3,195 physical data lines and 3,195 parsed records under both independent and transform readers. There are no recorded or observed read-loss events, masks or reclassifications. The one non-ASCII source byte is outside Georgia; no Georgia cell contains a decoding replacement character.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one pinned CSV supplies all years; source layout pages 1–2 define each `DEATHS{Y}`/`RDEATH{Y}` period. The entire Georgia death family is retained for the five full years. Births, natural change and migration are different measure families and correctly excluded under §2a.
- Filter accounting: PASS — the only row filter keeps `STATE == '13'`: 3,195 national records minus 3,035 records in 50 other state/DC geographies leaves 160. No Georgia row is removed. Excluding `DEATHS2020` omits 160 partial-period observations, not any full-year observation; its state value is 24,705. Filter totals and the partial-period reason are present in manifest notes and code logging.
- Join accounting: PASS — the transform performs no enrichment, lookup or row-combining join on the observed input; the collision guard finds no duplicate groups and takes no join branch. For downstream FK safety, independently joined all 795 populated county fact rows to the dimension with `validate='m:1'`: right side has 159 unique keys, unmatched left rows 0, unused dimension keys 0, result rows 795. All 159 source county names agree with their dimension names after removing the source's ` County` suffix. No multiplication or unmatched-key loss occurs.
- Deduplication accounting: PASS — raw Georgia source keys `(SUMLEV, STATE, COUNTY)` have zero duplicates. Both before and after dedup, all 800 long natural keys are unique. State dedup key is `[year]`, county key `[year, county_fips]`, explicit tie-break `num_deaths`; it removes zero rows and changes no retained observation.
- Aggregation/unpivot accounting: PASS — each retained source record produces exactly one count/rate pair for each of five served years: 160 × 5 = 800. No source rows collapse into derived observations; the state observations come from the source, not a county aggregation. Consequently no collapsed-row formula case exists. Rate recomputation was nevertheless verified for all 800 observations, including concrete examples below.

| Observed processing step | Rows | Disposition |
|---|---:|---|
| National CSV read | 3,195 | All records and all 99 columns parsed |
| Georgia filter | 160 | 3,035 non-Georgia records excluded |
| Geography assembly | 160 | 1 state, 159 counties; no join |
| Five full-year projections/concatenation | 800 | 2021–2025; 2020 not projected |
| Rate verification/helper removal | 800 | No row removal or published-metric change |
| Harmonize/concat | 800 | Types/order align; no missing-column fill used |
| Collision guard and dedup | 800 | 0 duplicate keys, 0 removals |
| Shared geography nulling | 800 | Already-correct keys unchanged |
| Final export, ten files | 800 | 5 states + 795 counties; only detail-level/helper columns excluded |

| Estimate year | Eligible bronze rows | Gold state rows | Gold county rows | County deaths sum = source/gold state deaths | Max rate recomputation error |
|---|---:|---:|---:|---:|---:|
| 2021 | 160 | 1 | 159 | 109,407 | 5.469943e-9 |
| 2022 | 160 | 1 | 159 | 110,519 | 5.486092e-9 |
| 2023 | 160 | 1 | 159 | 98,375 | 5.431309e-9 |
| 2024 | 160 | 1 | 159 | 97,476 | 5.451371e-9 |
| 2025 | 160 | 1 | 159 | 97,815 | 5.273909e-9 |

All years have zero missing keys, extra keys, duplicate keys and metric differences. Independently reproducing the pipeline in memory yields a final DataFrame exactly equal to current gold after sorting. The county-minus-state implied-population gap has absolute maximum 0.004074 people, consistent with published-rate rounding and below the authored 1-person tolerance.

## Reconciliation Checks

- Artifact freshness: PASS — both checksummed source files match; the freshness gate reports no unanalyzed files. Source inventory, transform, contract, manifest and gold agree.
- Contract freshness: PASS — current `COLUMNS` projects identically to the emitted contract, whose schema hash is reproduced; no `_metadata.json` dependency.
- Year coverage: PASS — exactly 2021–2025, from source column suffixes rather than the filename's vintage. No 2020 or fabricated later-year partition.
- Row preservation: PASS — all 800 expected keys occur once and only once; all 1,600 expected metric cells match exactly after the declared integer/float casts.
- Column coverage: PASS — every key and death-family metric has forward and reverse lineage; all 99 source columns have a disposition in the table below.
- Recode accuracy: PASS — `040 -> state` with NULL county key; `050 -> county` with `STATE + COUNTY`; all codes retain their source widths. No demographic or other category normalization is required.
- Asian-family demographic recodes (§5b): N/A — no race fields or demographic rows in this source family.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographics.
- Demographic collision aggregation before dedup (§5): N/A — no demographic labels or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order matches the Census prefix and the authored/emitted schema.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — six allowed fact columns only. The domain-required `county_fips` and `tract_geoid` are legitimate geography FKs; redundant crosswalk identifiers are absent.
- Canonical column vocabulary (§16): PASS — `num_deaths` follows the count convention, and `death_rate_per_1k` names its actual population scale without a redundant `_pct`. Education-specific names do not apply.
- Shared categorical utilities applied (§10a): N/A — no `grade_level`, `subject` or demographics.
- Tidy long format (§9): PASS — years are rows; no year-suffixed, demographic or component columns remain.
- FK keys present in dimension tables (§13): PASS — all 159 county keys resolve one-to-one; no district, tract, school or demographic values require matching.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — state/county grain, county default and FK/metric metadata agree with the actual files; no categorical filters are implied. This audit does not change approval or serving state.
- Standards compliance (remaining §1–§16 items): PASS — one death measure family; natural keys; correct types and geographic NULLs; no suppression or impossible-value case requiring masking; logged/explained exclusions; final-data manifest stats; pre-export sanity/null-spike checks and contract-driven final validation are present. Strict numeric casts are documented and preserve all current numeric source cells.

### Field-level lineage and all-column disposition

| Bronze field(s) | Number of source columns | Gold/disposition | Code/evidence |
|---|---:|---|---|
| `SUMLEV`, `STATE`, `COUNTY` | 3 | Geography selection, detail routing and county key | `read_vintage`, lines 473–515; all 160 Georgia geography decisions checked |
| Column suffixes of served death fields | — | `year` Int32, 2021–2025 | `SERVED_YEARS` and `unpivot_years`, lines 527–540; periods independently checked in publisher PDF |
| `DEATHS2021`–`DEATHS2025` | 5 | `num_deaths` Int64 | Line 537; all 800 cells equal source integers |
| `RDEATH2021`–`RDEATH2025` | 5 | `death_rate_per_1k` Float64 | Lines 538–540; all 800 cells equal source decimals cast to Float64 |
| No corresponding source field | — | `district_code`, `tract_geoid`: typed NULL | Lines 503–510; source has no sub-county geography; all 800 rows NULL |
| `POPESTIMATE2020`–`POPESTIMATE2025` | 6 | Build-time rate-denominator checks only | Lines 542–548 and 554–602; helper removed before export |
| `DEATHS2020` | 1 | Excluded partial April–June 2020 period | Lines 657–673; source PDF confirms period; no 2020 rate exists |
| `STNAME`, `CTYNAME` | 2 | Excluded name attributes; `STNAME` also supports filter diagnostics | Names belong in dimensions; every county name independently agrees |
| `REGION`, `DIVISION` | 2 | Excluded constants for Georgia (`3`, `5`) | Both actual distinct sets verified |
| `ESTIMATESBASE2020`; `NPOPCHG*`, `BIRTHS*`, `NATURALCHG*`, `INTERNATIONALMIG*`, `DOMESTICMIG*`, `NETMIG*`, `RESIDUAL*`; `GQESTIMATESBASE2020`, `GQESTIMATES*`; `RBIRTH*`, `RNATURALCHG*`, `RINTERNATIONALMIG*`, `RDOMESTICMIG*`, `RNETMIG*` | 75 | Other measure families, deliberately not served by deaths | Shared structure report/addendum and transform §2a scope; exact source inventory checked |
| **Total actual bronze columns** | **99** | **All accounted for** | No unexplained source field or generated metric |

## Spot Checks

CSV line numbers below are one-based physical lines including the header. The independent parser confirmed there are no multiline-record count discrepancies. Every retained trace also belongs to the exhaustive 800-row comparison.

### Check 1: Earliest full-year state row and rate formula

- Bronze: `data/bronze/census/pep/net_international_migration/co-est2025-alldata.csv:401`, Georgia, `SUMLEV='040'`, `STATE='13'`, `COUNTY='000'`; `DEATHS2021=109407`, `RDEATH2021=10.16527598`, `POPESTIMATE2020=10732595`, `POPESTIMATE2021=10793038`.
- Transform path: `read_vintage`, lines 499–515, maps the state key to NULL; `unpivot_years`, lines 527–548, reshapes the year suffix; `check_rate_reproduces`, lines 564–602, checks the rate and drops the helper.
- Gold: `data/gold/census/deaths/year=2021/states.parquet`: `(2021, NULL, NULL, NULL, 109407, 10.16527598)`. Independently, `109407 * 1000 / ((10732595 + 10793038) / 2) = 10.16527597585632`.
- Disposition: preserved/reshaped, with correct aggregate geography and per-1,000 scale.
- Result: MATCH.

### Check 2: Latest full-year ordinary county

- Bronze: the same CSV, line 461, Fulton County, `SUMLEV='050'`, `STATE='13'`, `COUNTY='121'`; `DEATHS2025=7698`, `RDEATH2025=7.032516482`; population endpoints 1,090,468 and 1,098,791.
- Transform path: lines 502–514 concatenate the FIPS parts; lines 527–548 select the two 2025 death columns without rate rescaling.
- Gold: `data/gold/census/deaths/year=2025/counties.parquet`, key `(2025, '13121', NULL, NULL)`: `num_deaths=7698`, `death_rate_per_1k=7.032516482`. Recomputed rate `7.032516481604049` agrees to source rounding.
- Disposition: preserved/reshaped, exactly one output observation.
- Result: MATCH.

### Check 3: Minimum observed death count

- Bronze: the same CSV, line 553, Webster County, `STATE='13'`, `COUNTY='307'`; `DEATHS2024=21`, `RDEATH2024=8.957133717`; population endpoints 2,358 and 2,331.
- Transform path: `read_vintage` and `unpivot_years`, lines 502–548; dedup at line 682 has no duplicate to remove.
- Gold: `data/gold/census/deaths/year=2024/counties.parquet`, key `(2024, '13307', NULL, NULL)`: `21`, `8.957133717`. Formula gives `21 * 1000 / 2344.5 = 8.957133717210493`.
- Disposition: preserved; the small published count is neither suppressed nor replaced.
- Result: MATCH.

### Check 4: Maximum observed death count

- Bronze: the same CSV, line 401, Georgia; `DEATHS2022=110519`, `RDEATH2022=10.17528402`; population endpoints 10,793,038 and 10,929,992.
- Transform path: lines 499–548 retain the published state row and assign year 2022.
- Gold: `data/gold/census/deaths/year=2022/states.parquet`: `num_deaths=110519`, `death_rate_per_1k=10.17528402`, all geography keys NULL. Independently summing all 159 bronze county `DEATHS2022` values yields 110,519 as well.
- Disposition: preserved published aggregate, not synthesized by the transform.
- Result: MATCH.

### Check 5: Minimum and maximum observed crude rates

- Bronze: the same CSV, line 427, Chattahoochee County, `COUNTY='053'`, `DEATHS2021=33`, `RDEATH2021=3.570848888`, population endpoints 9,468 and 9,015; line 532, Taliaferro County, `COUNTY='265'`, `DEATHS2022=39`, `RDEATH2022=24.59791864`, population endpoints 1,569 and 1,602.
- Transform path: lines 527–548 preserve the published rate scale and correct year pairing; lines 564–602 verify the population-based formula.
- Gold: `year=2021/counties.parquet`, key `'13053'`: `33`, `3.570848888`; `year=2022/counties.parquet`, key `'13265'`: `39`, `24.59791864`, under `data/gold/census/deaths/`.
- Disposition: preserved/reshaped. Independent rates are `3.570848888167505` and `24.597918637653738`; both agree to rounding. A rate above 1 is valid for events per 1,000 and is not a defective proportion.
- Result: MATCH.

### Check 6: Intentionally excluded non-Georgia source row

- Bronze: the same CSV, line 2, Alabama state row, `STATE='01'`, `COUNTY='000'`, `DEATHS2025=59868`.
- Transform path: `read_vintage`, line 473, retains only `STATE == '13'`; lines 478–490 log and record the 3,035 excluded records.
- Gold: no additional state row or Alabama county key; all five state counts instead equal the Georgia source row, and the complete gold key set equals the Georgia-only expectation.
- Disposition: correctly filtered as outside the platform's Georgia scope.
- Result: MATCH.

### Check 7: Intentionally excluded partial-period death observation

- Bronze: the same CSV, line 401, Georgia, `DEATHS2020=24705`; the publisher layout defines this field as April 1–June 30, 2020 and publishes no `RDEATH2020` field.
- Transform path: `SERVED_YEARS` excludes 2020; lines 657–673 document the omitted partial-period column while retaining `POPESTIMATE2020` for the 2021 rate check.
- Gold: zero year-2020 rows or partitions; all 160 Georgia geographies occur in every full year 2021–2025.
- Disposition: correctly excluded under the explicit PEP domain rule; no full-year death observations are lost.
- Result: MATCH.

## Notes

- No required transform changes or unresolved accuracy follow-ups were identified. There are no collapsed-row, overlapping-vintage, demographic, suppression or alternate-schema cases in the current source family to defer.
- The audit establishes faithful transformation of the pinned Vintage 2025 input. It does not independently certify the Census Bureau's underlying modeled deaths or establish that a later vintage has not been published.
- Actual gold count ranges across all rows/years are 21–110,519; crude-rate range is 3.570848888–24.59791864 per 1,000. State rows and their constituent counties should not be summed together; county rates should not be averaged. The served contract explains the population-estimate and crude-rate limitations.
- Only this review report was written. Bronze, gold, transform, contract, manifest, validation output and approval state were not modified; no prior review report was read.
