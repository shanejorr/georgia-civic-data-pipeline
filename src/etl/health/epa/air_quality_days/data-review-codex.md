# Data Review: air_quality_days

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 822 Georgia county-year observations and all 13,974 metric cells reconcile exactly to the 26 bronze files; county joins preserve cardinality, the current contract reproduces in memory, and no transformation accuracy defect was found.

## Summary

- Review date: 2026-10-28.
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review for `health / epa / air_quality_days`.
- Artifact freshness: FRESH — all 26 profiled ZIP checksums match; current inventory equals the manifest; transform mtime precedes manifest generation; validation is newer and passing. Contract and the in-memory transformation reproduce the current artifacts.
- Audit coverage: every national source record inspected with Python's CSV parser; all 822 retained Georgia records compared with all 20 gold columns. The 15 published metrics account for 12,330 exact comparisons; the numerator and proportion add 1,644 exact comparisons. Independently checked all 442 metric/year manifest summaries.
- Source coverage: 36 distinct Georgia counties, 26–35 per year, 2000–2025. The contract explains the changing monitor coverage and the monitored-days denominator. Missing counties remain absent; no statewide or tract observations are fabricated.
- Independence: no prior Claude or Codex topic review was read. Only this report was written; no transform, contract, bronze, gold, or validation output was changed.

## Files Reviewed

- Transform: `src/etl/health/epa/air_quality_days/transform.py`, including read, filter, join, derivation, deduplication, export, and contract declarations.
- Contract: `contracts/health/air_quality_days.odcs.yaml` (ODCS v3.2.0, version 1.0.0).
- Bronze files: all 26 `data/bronze/health/epa/air_quality_days/annual_aqi_by_county_{YYYY}.zip`, YYYY = 2000–2025 inclusive. Each archive contains exactly one matching CSV; all CRC checks pass. Also read `_provenance.md` and `bronze-data-structure.md` in that directory.
- Gold files: all 26 `data/gold/health/air_quality_days/year={YYYY}/counties.parquet`, YYYY = 2000–2025 inclusive; no other Parquet files exist.
- Manifest: `data/gold/health/air_quality_days/_transform_manifest.json`.
- Validation report: `data/gold/health/air_quality_days/_validation.json`.
- Join reference: `data/gold/_dimensions/counties.parquet` and `contracts/_dimensions/counties.odcs.yaml`; the tract FK is entirely NULL.
- Supporting docs: `AGENTS.md` / `CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` §G1, the required workflow skills and cleaning checklist, `src/etl/health/epa/download.py`, and relevant reader, crosswalk, transformer, metadata, contract-emitter, contract-reader, and generic-validator code.
- Source semantics: EPA's [AirData report definitions](https://www.epa.gov/outdoor-air-quality-data/about-airdata-reports) and [AQI breakpoint explanation](https://www.epa.gov/outdoor-air-quality-data/do-all-aqi-plots-use-most-current-aqi-breakpoints-regardless-which-year), accessed 2026-10-28.

## Contract Verification

- Schema/parquet column match: PASS — all 26 files contain exactly the contract's 20 columns, in declared order. Each file's physical types match both the contract-derived type specification and the transform's schema.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_tract`, then 17 metrics; logical grain `year × county_fips × tract_geoid`. County-only `tract_geoid` is NULL on all 822 rows, so the effective key is `year × county_fips`; every key is unique.
- Metric units and derived quality checks: PASS — one `proportion`, 13 `count` metrics, and three `score` statistics. Exactly one key metric and the correct numerator/denominator components are declared. The 90th-percentile AQI is an index-value quantile (`score`), not a percentile rank. AQI scores carry a zero lower bound and no fabricated upper cap; authored ordering SQL enforces non-negativity.
- Categorical enums: N/A — no fact categorical or demographic columns. The manifest's county-name recode describes an FK lookup, not a categorical enum; all 36 outputs match the counties dimension.
- Detail levels and layout metadata: PASS — `detail_levels=[counties]`, `default_detail=counties`, `partition_columns=[year]`, and `health/air_quality_days/year={year}/{detail}.parquet` match the actual files and both local/R2 server patterns. Available years are exactly 2000–2025, without gaps.
- Foreign-key descriptors: PASS — county and tract descriptors target the global dimensions on their natural keys. All 36 populated county keys resolve; no tract key is populated.
- Schema hash/version consistency: PASS — recomputed `schema_hash=a9ef0d9b29841d3d7561e0631a582c68b6cd0a71d53f5461a31879182619c177`; initial version 1.0.0 is appropriate. Captured the current transform's contract arguments and called the pure `build_contract()` projection in memory: its entire parsed document equals the on-disk contract, including descriptions, quality SQL, layout, and year coverage.
- Served prose fidelity: PASS — sparse monitoring, calendar-year meaning, real zeros, the derived share, and absence of a statewide row match the data and transform. The profiling document left historical breakpoint treatment unverified; EPA explicitly confirms that its historical AirData summaries use current breakpoints. The transform's limitation resolves that uncertainty correctly. [EPA explanation](https://www.epa.gov/outdoor-air-quality-data/do-all-aqi-plots-use-most-current-aqi-breakpoints-regardless-which-year).

## Validator Verification

- `_validation.json` fresh + passing: PASS — transform mtime `2026-10-28T04:35:48.708350+00:00`; manifest `generated_at=2026-10-28T04:36:00.826725+00:00`; validation `timestamp=2026-10-28T04:36:40.981856+00:00`, `passed=true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 20 recorded checks pass, with zero failures and zero warnings. Specifically includes `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql`, `foreign_keys`, and `canonical_vocabulary`.
- Validator warnings explained: N/A — none recorded; independently found no metric NULLs or era-dependent NULL patterns.
- §15b quality-check coverage (cross-column invariants authored): PASS — the 10 authored checks enforce both day partitions, the unhealthy-or-above numerator, the share formula, calendar-year length, AQI statistic ordering, maximum/category agreement, metric completeness, the 2000 floor, and county-only geography. The remaining 15 SQL checks enforce nonempty data, proportion bounds, and count non-negativity.
- Executed all 25 literal contract SQL queries against current gold through an in-memory DuckDB connection: nonempty returned 822; every violation query returned 0. The recorded validator report was left unchanged.

## Manifest Verification

- Files processed coverage: PASS — exact equality between current ZIP inventory and all 26 manifest file entries; correct filename year, `era_1`, row count, and 18-column header for every file. No input is omitted or processed twice. The two Markdown files are documentation, explicitly excluded from ingestion.
- Categorical and recode coverage: PASS — all 36 actual Georgia names equal `bronze_values_seen`; all 36 map entries match the dimension's name/FIPS pairs; actual gold keys equal `gold_values_produced`; `unmapped_count=0`. No default or fallback generated a county.
- Row-count reconciliation: PASS — 27,464 national rows − 26,642 explicitly filtered non-Georgia rows = 822 gold rows. Every per-year count and expansion factor matches direct CSV/Parquet counts.
- Metric stats sanity: PASS — independently recomputed all 17 metrics × 26 years = 442 summaries, matching non-null/null counts, NULL percentages, minima, maxima, and rounded means exactly.
- Read-loss and masks: PASS — no `read_loss`, masking, or reclassification events. Direct CSV record counts also equal physical data-line counts in all 26 files; no empty source cells, suppression tokens, or malformed numeric metrics occur in the national inputs.

## Row and Join Accounting

- Bronze file/year disposition: PASS — each national ZIP contributes exactly its Georgia rows to one county Parquet partition. `Year` equals the filename year on every national record. All 26 files share the same ordered header; there is one schema era.
- Filter accounting: PASS — the only observation filter is `State == "Georgia"` at transform lines 704–714. It removes exactly 26,642 out-of-scope rows, with per-year `state_not_georgia` manifest accounting and logged samples. No Georgia record is removed.
- Join accounting: PASS — two left joins: the shared normalized-name lookup and attachment of its resolved names to the facts. Their cardinalities and unmatched counts are below.
- Deduplication accounting: PASS — zero duplicate national `State × County × Year` keys and zero duplicate Georgia `year × county_fips` keys before deduplication; zero after. The explicit `num_days_with_aqi` tie-break at line 943 removes no rows.
- Aggregation/unpivot accounting: N/A — no source observations collapse or expand; no cross-row aggregation, synthesized parent rows, or unpivot. The numerator sums four cells within each preserved row, and the share divides that sum by the published monitored-day count. Concrete formula recomputations appear in Spot Checks.
- Main path: 26 CSV reads → 27,464 national records → 822 Georgia records → concatenate 822 → county attachment 822 → within-row derivations 822 → select/harmonize 822 → collision guard/dedup 822 → geography handling 822 → export 822. All records have `detail_level=county` before export; the filename encodes it afterward.

### File/year ledger

For each year below, the input is `annual_aqi_by_county_{year}.zip` and the output is `year={year}/counties.parquet`. Every output is county detail. The final two columns are monitored **county-days**, not unique days statewide; their values reconcile to source sums.

| Year | National read | Non-Georgia filtered | Georgia retained | Gold rows | Days with AQI | AQI > 100 days |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2000 | 1,104 | 1,071 | 33 | 33 | 6,771 | 882 |
| 2001 | 1,121 | 1,088 | 33 | 33 | 6,842 | 497 |
| 2002 | 1,129 | 1,095 | 34 | 34 | 7,107 | 588 |
| 2003 | 1,136 | 1,103 | 33 | 33 | 7,145 | 314 |
| 2004 | 1,121 | 1,088 | 33 | 33 | 7,764 | 279 |
| 2005 | 1,114 | 1,079 | 35 | 35 | 8,355 | 510 |
| 2006 | 1,091 | 1,056 | 35 | 35 | 8,445 | 527 |
| 2007 | 1,082 | 1,047 | 35 | 35 | 8,658 | 598 |
| 2008 | 1,077 | 1,042 | 35 | 35 | 9,856 | 263 |
| 2009 | 1,077 | 1,045 | 32 | 32 | 9,341 | 76 |
| 2010 | 1,076 | 1,044 | 32 | 32 | 9,430 | 135 |
| 2011 | 1,071 | 1,039 | 32 | 32 | 9,366 | 263 |
| 2012 | 1,050 | 1,018 | 32 | 32 | 9,399 | 123 |
| 2013 | 1,044 | 1,012 | 32 | 32 | 9,511 | 28 |
| 2014 | 1,036 | 1,004 | 32 | 32 | 9,389 | 44 |
| 2015 | 1,042 | 1,010 | 32 | 32 | 9,422 | 36 |
| 2016 | 1,030 | 998 | 32 | 32 | 9,129 | 107 |
| 2017 | 1,029 | 998 | 31 | 31 | 8,515 | 19 |
| 2018 | 1,021 | 992 | 29 | 29 | 8,275 | 22 |
| 2019 | 1,023 | 994 | 29 | 29 | 8,511 | 45 |
| 2020 | 1,006 | 977 | 29 | 29 | 8,457 | 15 |
| 2021 | 1,005 | 976 | 29 | 29 | 8,670 | 38 |
| 2022 | 1,004 | 975 | 29 | 29 | 8,827 | 24 |
| 2023 | 993 | 964 | 29 | 29 | 8,971 | 91 |
| 2024 | 997 | 968 | 29 | 29 | 9,244 | 50 |
| 2025 | 985 | 959 | 26 | 26 | 8,222 | 21 |
| **Total** | **27,464** | **26,642** | **822** | **822** | **223,622** | **5,595** |

### Join cardinality and unmatched keys

| Join / lookup | Left input | Right input / uniqueness | Output | Left unmatched | Right unmatched / unused |
| --- | ---: | --- | ---: | ---: | --- |
| `add_county_fips` inside `resolve_county_fips`, lines 748–755; shared utility `src/utils/crosswalks.py:470` | 36 distinct source names | 159 counties; all 159 normalized names and FIPS keys unique | 36 | 0 | 123 dimension counties have no source name; expected unmonitored coverage |
| Fact attachment, transform line 757 | 822 county-year records | 36 resolved names, unique by source name | 822 | 0 | 0 resolved names unused |

The first lookup normalizes names as strings; all actual source names already match the dimension directly, including `DeKalb`. No consolidated-government override fires for these inputs. Verified the second join with `validate="m:1"`, zero NULL FIPS, and unchanged row count. The contract-driven county join also resolves all 822 facts without duplication.

### Exhaustive county recode review

Every entry below was compared with the actual source distinct values, the manifest, the actual dimension row, and actual gold keys.

| Source county | Gold FIPS | Result |
| --- | --- | --- |
| Bibb | `13021` | MATCH |
| Charlton | `13049` | MATCH |
| Chatham | `13051` | MATCH |
| Chattooga | `13055` | MATCH |
| Cherokee | `13057` | MATCH |
| Clarke | `13059` | MATCH |
| Clayton | `13063` | MATCH |
| Cobb | `13067` | MATCH |
| Coffee | `13069` | MATCH |
| Columbia | `13073` | MATCH |
| Coweta | `13077` | MATCH |
| Dawson | `13085` | MATCH |
| DeKalb | `13089` | MATCH |
| Dougherty | `13095` | MATCH |
| Douglas | `13097` | MATCH |
| Fayette | `13113` | MATCH |
| Floyd | `13115` | MATCH |
| Fulton | `13121` | MATCH |
| Glynn | `13127` | MATCH |
| Gwinnett | `13135` | MATCH |
| Hall | `13139` | MATCH |
| Henry | `13151` | MATCH |
| Houston | `13153` | MATCH |
| Lowndes | `13185` | MATCH |
| Murray | `13213` | MATCH |
| Muscogee | `13215` | MATCH |
| Paulding | `13223` | MATCH |
| Pike | `13231` | MATCH |
| Richmond | `13245` | MATCH |
| Rockdale | `13247` | MATCH |
| Spalding | `13255` | MATCH |
| Sumter | `13261` | MATCH |
| Walker | `13295` | MATCH |
| Walton | `13297` | MATCH |
| Washington | `13303` | MATCH |
| Wilkinson | `13319` | MATCH |

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate reports `PASS: all 26 bronze file checksums match; no unanalyzed files`; required artifact hashes were unchanged between preflight and completion.
- Contract freshness: PASS — full in-memory re-projection equals the current contract; no `_metadata.json` dependency. Gold does not require a README: current `write_data_dictionary()` retires that output and emits the contract directly.
- Year coverage: PASS — every year 2000–2025 exists once as a source file and once as a gold partition. No 2026 partial-year file is in this topic's inventory. County entry/exit years match bronze; no county has an unexplained hole inside its observed span.
- Row preservation: PASS — exact equality of all 822 source-derived county-year keys with gold; no missing or extra keys. Every row's 17 metric values match exactly.
- Column coverage: PASS — all source `fact_key` and `fact_metric` fields are accounted for below. State is an explicit scope filter; names become the county FK; only the required NULL tract key and two disclosed arithmetic metrics are added.
- Recode accuracy: PASS — all 36 names resolve correctly; identity years remain unchanged; metric renames preserve their meanings. No meaningful categorical fallback exists.
- Asian-family demographic recodes (§5b): N/A — no demographics in the source or gold.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows or rollups.
- Demographic collision aggregation before dedup (§5): N/A — no demographics or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year, county_fips, tract_geoid`, followed by the 17 declared metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — source State and County names are absent; no labels, crosswalk attributes, or structural bookkeeping leak into Parquet. `county_fips` and `tract_geoid` are the required domain FKs.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — counts use `num_`, the share uses `pct_`, and cumulative threshold names use `_or_above`. Education-specific clauses are inapplicable; recorded vocabulary validation passes.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject; county matching uses the appropriate shared crosswalk.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one county-year observation per row. The six AQI bands and five defining-pollutant counts are companion metrics over that same county-day family, consistent with §2a's band-partition precedent and this topic's explicit bronze classification allowing wide counts. They are two marginal partitions, not a published category-by-pollutant cross; the transform does not fabricate that cross.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — analogous applicable check is `county_fips`: all 36 keys exist; no other populated FK.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — coherent county grain and county dimension join; no categorical filters are invented. The key metric is a proportion with its correct count components. Pooling uses a ratio of summed components, yielding a share of monitored county-days.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — required Int32/String/Int64/Float64 types, geography nulling through the shared health rules, finite metrics, genuine zeros, one measure family, correct percentage/index scales, final manifest stats, pre-export sanity/null-spike checks, year-partitioned nonempty files, and generic final validation. Strict source casts do not lose suppression data: exhaustive source inspection finds none, and unexpected NULLs/nonnumeric values halt this transform.

### Field-level lineage

Unless otherwise noted, the source cells pass through `read_year()` at lines 718–734 with explicit types; all values were verified in all rows.

| Source field / constant | Gold field | Disposition and code |
| --- | --- | --- |
| `Year` | `year` | Preserved as Int32; asserted equal to filename year |
| `County` | `county_fips` | Name → exact global dimension key, lines 742–765; name then excluded |
| `State` | — | Explicit Georgia scope filter, lines 704–714 |
| Health county geography constant | `tract_geoid` | Typed NULL, lines 926–928; not an observation invented from a tract |
| `Days with AQI` | `num_days_with_aqi` | Preserved Int64; key-metric denominator |
| `Good Days` | `num_days_good` | Preserved Int64, AQI 0–50 |
| `Moderate Days` | `num_days_moderate` | Preserved Int64, AQI 51–100 |
| `Unhealthy for Sensitive Groups Days` | `num_days_unhealthy_for_sensitive_groups` | Preserved Int64, AQI 101–150 |
| `Unhealthy Days` | `num_days_unhealthy` | Preserved Int64, AQI 151–200 |
| `Very Unhealthy Days` | `num_days_very_unhealthy` | Preserved Int64, AQI 201–300 |
| `Hazardous Days` | `num_days_hazardous` | Preserved Int64, AQI > 300 |
| Above four category counts | `num_days_unhealthy_for_sensitive_groups_or_above` | Within-row integer sum; lines 768–779 |
| That sum / `Days with AQI` | `pct_days_unhealthy_for_sensitive_groups_or_above` | Within-row Float64 division, no ×100; lines 768–779 |
| `Max AQI` | `max_aqi` | Preserved index points as Float64 |
| `90th Percentile AQI` | `aqi_90th_percentile` | Preserved index-point quantile as Float64 |
| `Median AQI` | `median_aqi` | Preserved index points as Float64 |
| `Days CO` | `num_days_main_pollutant_co` | Preserved Int64 defining-pollutant count |
| `Days NO2` | `num_days_main_pollutant_no2` | Preserved Int64 defining-pollutant count |
| `Days Ozone` | `num_days_main_pollutant_ozone` | Preserved Int64 defining-pollutant count |
| `Days PM2.5` | `num_days_main_pollutant_pm25` | Preserved Int64 defining-pollutant count |
| `Days PM10` | `num_days_main_pollutant_pm10` | Preserved Int64 defining-pollutant count |

The renamed source categories match EPA's definitions. The main-pollutant counts represent the pollutant setting the daily index, not counts of all days that pollutant was measured. EPA's current county report excludes SO2; bronze has no SO2 column, so none is lost. [EPA report definitions](https://www.epa.gov/outdoor-air-quality-data/about-airdata-reports).

### Metric ranges and conserved totals

Every row is identical to its independent source-derived expectation; consequently every per-year count sum and each per-year category/pollutant sum is conserved. Both partitions sum to 223,622 county-days. The four AQI > 100 categories sum to 5,595 county-days. AQI statistics and proportions are not additive; their sum is deliberately not interpreted here.

| Metric | Minimum | Maximum | Bronze = gold total, counts only | Gold NULLs |
| --- | ---: | ---: | ---: | ---: |
| `aqi_90th_percentile` | 27 | 140 | — | 0 |
| `max_aqi` | 35 | 357 | — | 0 |
| `median_aqi` | 12 | 71 | — | 0 |
| `num_days_good` | 3 | 351 | 122,233 | 0 |
| `num_days_hazardous` | 0 | 1 | 1 | 0 |
| `num_days_main_pollutant_co` | 0 | 6 | 27 | 0 |
| `num_days_main_pollutant_no2` | 0 | 128 | 2,833 | 0 |
| `num_days_main_pollutant_ozone` | 0 | 363 | 84,111 | 0 |
| `num_days_main_pollutant_pm10` | 0 | 113 | 1,788 | 0 |
| `num_days_main_pollutant_pm25` | 0 | 366 | 134,863 | 0 |
| `num_days_moderate` | 0 | 347 | 95,794 | 0 |
| `num_days_unhealthy` | 0 | 16 | 785 | 0 |
| `num_days_unhealthy_for_sensitive_groups` | 0 | 57 | 4,722 | 0 |
| `num_days_unhealthy_for_sensitive_groups_or_above` | 0 | 79 | 5,595 | 0 |
| `num_days_very_unhealthy` | 0 | 6 | 87 | 0 |
| `num_days_with_aqi` | 11 | 366 | 223,622 | 0 |
| `pct_days_unhealthy_for_sensitive_groups_or_above` | 0 | 0.2413793103448276 | — | 0 |

No value requires a source-defect mask. The national ZIPs contain AQI maxima above 500; Georgia's maximum is 357, and it is preserved as documented. Zero category/pollutant counts remain zero. Unmonitored counties are never filled with zero.

## Spot Checks

CSV row numbers below are one-based including the header. For every retained trace, the output file is `data/gold/health/air_quality_days/year={year}/counties.parquet`; every gold row has `tract_geoid=NULL`.

### Check 1 — Earliest year, leap year, full field trace and formula

- Bronze: `data/bronze/health/epa/air_quality_days/annual_aqi_by_county_2000.zip`, member `annual_aqi_by_county_2000.csv`, row 217: Georgia/Fulton/2000; days=366; category counts good/moderate/USG/unhealthy/very unhealthy/hazardous = `36/251/57/16/6/0`; max/90th/median=`228/136/70`; CO/NO2/ozone/PM2.5/PM10=`0/35/95/235/1`.
- Transform path: `read_year()` lines 718–734; `resolve_county_fips()` lines 742–765; `add_key_metric()` lines 768–779; `build_gold()` lines 922–948.
- Gold: key `(2000, "13121", NULL)`; all 15 published metrics match the values above with documented types. Numerator=`57+16+6+0=79`; proportion=`79/366=0.21584699453551912`. Category partition=`36+251+57+16+6+0=366`; pollutant partition=`0+35+95+235+1=366`.
- Result: MATCH — preserved observation; within-row arithmetic is correct; leap-day denominator is retained. No source rows are collapsed.

### Check 2 — Latest year and DeKalb name lookup

- Bronze: `data/bronze/health/epa/air_quality_days/annual_aqi_by_county_2025.zip`, matching CSV, row 185: Georgia/DeKalb/2025; days=365; categories=`213/152/0/0/0/0`; max/90th/median=`90/61/47`; pollutant counts=`0/31/75/259/0`.
- Transform path: read/filter at lines 696–734; lookup at lines 748–763; numerator/division at lines 774–779.
- Gold: key `(2025, "13089", NULL)`; all source metrics match, numerator=0 and proportion=0.0; no NULLs replace the genuine zero.
- Result: MATCH — preserved observation, correct casing/FIPS resolution and zero semantics.

### Check 3 — Documented hazardous-day extreme

- Bronze: `data/bronze/health/epa/air_quality_days/annual_aqi_by_county_2017.zip`, matching CSV, row 215: Georgia/Richmond/2017; days=364; categories=`198/165/0/0/0/1`; max/90th/median=`357/63/48`; pollutants=`0/0/93/266/5`.
- Transform path: metric casts at lines 718–724; derivation at lines 768–779; documented-extreme guard at lines 821–843.
- Gold: key `(2017, "13245", NULL)`; max AQI=357.0 and hazardous=1 preserved; numerator=1 and proportion=`1/364=0.0027472527472527475`. All remaining metrics match.
- Result: MATCH — the series' only hazardous day is retained, neither clipped nor row-filtered.

### Check 4 — Minimum monitoring coverage

- Bronze: `data/bronze/health/epa/air_quality_days/annual_aqi_by_county_2017.zip`, matching CSV, row 213: Georgia/Paulding/2017; days=11; categories=`10/1/0/0/0/0`; max/90th/median=`58/49/28`; PM2.5 defining days=11 and other pollutants=0.
- Transform path: `read_year()`, `add_key_metric()`, and the no-op dedup at lines 935–948.
- Gold: key `(2017, "13223", NULL)`; days=11, numerator=0, proportion=0.0, and all companion metrics match. No minimum-coverage filter drops the observation.
- Result: MATCH — sparse observations are preserved and their actual denominator is used. There is no Paulding row after 2017 in either bronze or gold.

### Check 5 — Highest observed share

- Bronze: `data/bronze/health/epa/air_quality_days/annual_aqi_by_county_2000.zip`, matching CSV, row 224: Georgia/Murray/2000; days=232; categories=`72/104/47/9/0/0`; max/90th/median=`185/126/67`; pollutants=`0/0/209/23/0`.
- Transform path: lines 718–734 and 768–779.
- Gold: key `(2000, "13213", NULL)`; numerator=`47+9+0+0=56`, proportion=`56/232=0.2413793103448276`, the global maximum; all other metrics match.
- Result: MATCH — proportion uses monitored days, without a calendar-year denominator or an erroneous division by 100.

### Check 6 — Negative/disposition trace, same county name outside Georgia

- Bronze: `data/bronze/health/epa/air_quality_days/annual_aqi_by_county_2000.zip`, matching CSV, row 5: Alabama/DeKalb/2000; days=354; USG=58, unhealthy=4; max=159. Georgia/DeKalb is separately present at row 212, days=366 and USG/unhealthy/very unhealthy=`49/13/6`.
- Transform path: the State filter at lines 704–714 runs before county-name resolution.
- Gold: Alabama's row is excluded and counted within the year's 1,071 non-Georgia removals. The sole `(2000, "13089", NULL)` row instead equals Georgia/DeKalb: days=366, numerator=68, proportion=`68/366`; it does not inherit Alabama's 354 days or its category counts.
- Result: MATCH — intentional geographic exclusion prevents a same-name county collision.

### Check 7 — Early sparse observation with nonzero numerator

- Bronze: `data/bronze/health/epa/air_quality_days/annual_aqi_by_county_2000.zip`, matching CSV, row 222: Georgia/Houston; days=21; categories=`3/17/1/0/0/0`; max/90th/median=`150/89/71`; all 21 defining-pollutant days are PM2.5.
- Transform path: metric casts and `add_key_metric()`, lines 718–734 and 768–779.
- Gold: key `(2000, "13153", NULL)`; numerator=1 and proportion=`1/21=0.047619047619047616`; all source cells match.
- Result: MATCH — the small denominator is retained, and AQI 150 remains in the USG band.

## Notes

- This is a transformation audit of the local 2026-06-25 EPA snapshot downloaded 2026-10-24, not an approval or publication action and not an independent reconstruction from raw daily monitor measurements. The annual source already contains its AQI statistics.
- No collapsed-row case exists; all within-row derived values were recomputed exhaustively. No suppression trace applies because every source metric is a nonnegative integer without blanks or suppression markers.
- Coverage is a source limitation, documented accurately: 403 of 822 county-years have fewer than 300 monitored days, and 175 fewer than 180. Neither missing counties nor unobserved calendar days can be interpreted as clean-air observations.
- The 26-file ledger fully reconciles the source's changing geography. Health's broader domain documentation still describes an earlier bronze-only stage; that stale overview does not affect this topic's current artifacts and is outside this transform-only review.
- Snapshot identifiers: transform SHA-256 `a33f6f56a36ac3eada2a0bf28815091afea488f4a9e95f80e33095e7900fa3a1`; contract SHA-256 `b14ea5ec68b159e4fa88e63bf73c2e64d6ec369f8ab8bbaa07297bd83b4cc067`; manifest SHA-256 `7b4b2ebb20337d23c30c9ac73dced95797aef15bd755b7a89c3fd51abd3b546d`; validation SHA-256 `69360d0ebd0303107f47cd4a576455fed29451d3bee5db9336f776eb15d3081e`.
