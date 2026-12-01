# Data Review: community_resilience

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 15,411 served rows and 200,343 metric cells reconcile to bronze, including the documented 360 zero-universe masks; no unexplained loss, duplication, recode, or value change was found.

## Summary

- Review date: 2026-10-28 (America/New_York; audit began October 27; runtime artifact timestamps below are UTC).
- Review mode: Contract-and-manifest-first, independent of other review reports.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review.
- Artifact freshness: FRESH — all 27 profiled source checksums match; all 18 CSVs appear in the manifest; transform mtime precedes manifest generation; passing validation follows generation.
- Independently read every national CSV with Python's CSV reader using Latin-1 or UTF-8 with BOM handling, and compared every served metric with Decimal-derived expectations. This does not invoke the transform's value-conversion functions.
- Reviewed all nine editions, all identifier eras, both geography levels, decimal count margins, the old tract-vintage exclusion, and zero-universe masking. No critical-failure early stop was necessary.

## Files Reviewed

- Transform: `src/etl/census/cre/community_resilience/transform.py`.
- Contract: `contracts/census/community_resilience.odcs.yaml`.
- Bronze files: all 18 `CRE_{16..24}_{County|Tract}.csv` files and all nine `cre_file_layout_{2016..2024}.pdf` files under `data/bronze/census/cre/community_resilience/`; the PDFs are explanatory documentation, not additional observations. Also read that directory's `bronze-data-structure.md`.
- Gold files: all 14 Parquet files under `data/gold/census/community_resilience/`: `year=2016` through `year=2024/counties.parquet`, plus `year=2020` through `year=2024/tracts.parquet`.
- Manifest: `data/gold/census/community_resilience/_transform_manifest.json`.
- Validation report: `data/gold/census/community_resilience/_validation.json`.
- Dimension data and contracts: `data/gold/_dimensions/counties.parquet`, `data/gold/_dimensions/tracts.parquet`, `contracts/_dimensions/counties.odcs.yaml`, `contracts/_dimensions/tracts.odcs.yaml`, and `contracts/education/_dimensions/districts.odcs.yaml`.
- Supporting context: root `AGENTS.md`/`CLAUDE.md`; `src/etl/CLAUDE.md`; `src/etl/census/CLAUDE.md`; `topic-status.yaml`; `docs/contract-creation.md`; `docs/codex-review-contract.md`; the data-cleaning standards and checklist; bronze-data-structure, transform-topic, data-review-claude, fix-from-reviews, and full-pipeline skill instructions. No prior review report was read.
- Shared implementation inspected: relevant reader, harmonization, era detection, deduplication, geography nulling, export, manifest, metadata, contract emitter/reader, vocabulary, and generic validation code in `src/utils/`.
- Publisher methodology cross-checks: [2016 quick guide](https://www2.census.gov/programs-surveys/demo/technical-documentation/community-resilience/2016/cre_quick_guide_2016.pdf), [2019 quick guide](https://www2.census.gov/programs-surveys/demo/technical-documentation/community-resilience/2019/cre_quickguide_2019.pdf), [2020 quick guide](https://www2.census.gov/programs-surveys/demo/technical-documentation/community-resilience/2020/cre_quick_guide_2020.pdf), and [2024 detailed technical documentation](https://www2.census.gov/programs-surveys/demo/technical-documentation/community-resilience/2024/cre_techdoc_2024.pdf).

## Contract Verification

- Schema/parquet column match: PASS — all 14 files have the same 17 columns, in exactly the contract and `STANDARD_COLUMNS` export order, with matching physical types.
- Column roles and grain: PASS — `year`, three geography FKs, and 13 metrics; natural grain is `(year, county_fips, district_code, tract_geoid)`. Exactly one of county/tract is populated per row; district is always NULL. All 15,411 grain tuples are unique.
- Metric units and derived quality checks: PASS — six share/share-margin columns have `proportion`; seven population/count/count-margin columns have `count`. Point counts are Int64; count margins are Float64, preserving the publisher's fractional margins in 2021–2022. `pct_three_plus_components` is the sole key metric, with the correct numerator and denominator markers.
- Categorical enums: N/A — no demographic or topic-specific categorical is served. Source band identifiers select companion metric columns rather than producing categorical rows.
- Detail levels and layout metadata: PASS — counties default; counties in 2016–2024, tracts in 2020–2024; year partitions, local/S3 paths, available years, and empty year-gap list agree with actual files. No state, district, empty, or unexpected Parquet files exist.
- Foreign-key descriptors: PASS — county and tract targets and primary keys agree with their dimension contracts. The retained district FK describes the shared districts key but has no populated fact values.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed hash `657c579e7ddcc95ca3b45a557f4d29fd0a99cfb0eceed3a589fb22c44b55d00a` matches. Rebuilding the contract in memory from the current transform's captured metadata arguments and detected gold years/detail levels reproduced the complete parsed contract exactly, including descriptions and all 24 SQL checks. No contract was written.

## Validator Verification

- `_validation.json` fresh + passing: PASS — transform mtime `2026-10-28T03:51:50.661503+00:00`; manifest generated `2026-10-28T03:51:51.699568+00:00`; validation timestamp `2026-10-28T03:52:41.349723+00:00`, with `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing checks, zero failures; the quality-SQL check reports all 24 contract assertions passing. Geography and disclosure checks run separately for the two detail levels.
- Validator warnings explained: N/A — zero warnings. The only metric NULLs are the six share/share-margin columns on 12 zero-universe tracts per served tract year.
- §15b quality-check coverage (cross-column invariants authored): PASS — ten authored checks cover count partitioning, share partitioning, share/count formulas, share-margin/count-margin formulas, zero-universe co-nulling, zero-universe count/margin zeros, count completeness, tract-to-county count sums, annual geography shape, and always-NULL district codes. Single-column ranges and nonempty output are also enforced.

## Manifest Verification

- Files processed coverage: PASS — all 18 CSVs, with exact national record counts, column sequences, filename years, and identifier eras. The nine PDFs have a clear documentation-only disposition.
- Categorical and recode coverage: PASS — `categorical_mappings: {}` is appropriate because there are no served categorical fields or categorical-value recodes. Independently checked both filename-level mappings, all three band mappings (`3` -> three-plus, `12` -> one/two, `0` -> zero), and geography derivations. No fallback categories or unmapped values occur.
- Row-count reconciliation: PASS — 23,282 Georgia input rows minus 7,871 explicitly excluded 2010-vintage tract rows equals 15,411 gold rows. National filtering is separately recorded in the manifest notes; it is not included in `row_counts.total_bronze`.
- Metric stats sanity: PASS — recomputed all 117 metric/year summaries, including counts, NULL fractions, minima, maxima, and means, at the manifest's precision; zero discrepancies. No negative or nonfinite metric values. Share ranges are three-plus `0.0045–0.8584`, one/two `0.1386–0.9816`, and zero `0.0029–0.7435`; share margins are within `0.0221–0.2571` overall.
- Read loss and masks: PASS — no `read_loss` events; independent CSV record counts equal physical nonblank data-line counts in every file. Six manifest masks each account for exactly 60 values, all in 2020–2024; the 12 nonzero masked values per column are all from 2021. Every masked row remains in gold, with its seven count/count-margin fields unchanged.

## Row and Join Accounting

- Bronze file/year disposition: PASS — ledger below covers every source CSV. Each raw national record is either outside Georgia, a deliberately excluded older Georgia tract, or a served observation. No row is consumed twice.
- Filter accounting: PASS — 718,984 out-of-state records removed from 742,266 national records, leaving 23,282 Georgia records. Then 7,871 older tract records are excluded for the documented 2020-vintage dimension rule. Neither zero-population nor water tracts are dropped from served years.
- Join accounting: PASS — the only transform join is the diagnostic full join in `reconcile_tracts_to_counties()` (`transform.py:806–838`), not a fact-producing enrichment. In all nine years, 159 unique county keys join to 159 unique tract-sum keys: 159 joined rows, zero unmatched keys on either side, and zero mismatches across all four count sums. Tract-vintage membership testing does not multiply rows. All 159 county dimension keys and 2,796 tract dimension keys are unique and resolve; representative fact-to-dimension left joins preserve all 1,431 county rows and 13,980 tract rows respectively.
- Deduplication accounting: PASS — no duplicate source Georgia geography keys and no duplicate combined natural keys. `deduplicate_by_levels(..., sort_col="num_population")` is therefore a no-op: 15,411 rows before and after, with no retained-row tie to adjudicate. County and tract keys remain distinct through their NULL geography patterns.
- Aggregation/unpivot accounting: PASS — served observations are selected one-to-one from their source rows; no served row is synthesized by aggregation or unpivot. Tract aggregation is diagnostic only, and is independently recomputed below. Harmonization, concatenation, geography nulling, and rate masking do not change the selected row count.

All filenames in this ledger are under `data/bronze/census/cre/community_resilience/`. Gold counts refer to the matching year/detail file under `data/gold/census/community_resilience/`.

| Bronze file | National rows | Georgia rows | Outside Georgia | Older tract exclusion | Gold rows |
|---|---:|---:|---:|---:|---:|
| CRE_16_County.csv | 3,142 | 159 | 2,983 | 0 | 159 |
| CRE_16_Tract.csv | 73,056 | 1,969 | 71,087 | 1,969 | 0 |
| CRE_17_County.csv | 3,142 | 159 | 2,983 | 0 | 159 |
| CRE_17_Tract.csv | 73,056 | 1,969 | 71,087 | 1,969 | 0 |
| CRE_18_County.csv | 3,142 | 159 | 2,983 | 0 | 159 |
| CRE_18_Tract.csv | 73,056 | 1,969 | 71,087 | 1,969 | 0 |
| CRE_19_County.csv | 3,142 | 159 | 2,983 | 0 | 159 |
| CRE_19_Tract.csv | 72,739 | 1,964 | 70,775 | 1,964 | 0 |
| CRE_20_County.csv | 3,143 | 159 | 2,984 | 0 | 159 |
| CRE_20_Tract.csv | 84,414 | 2,796 | 81,618 | 0 | 2,796 |
| CRE_21_County.csv | 3,143 | 159 | 2,984 | 0 | 159 |
| CRE_21_Tract.csv | 84,414 | 2,796 | 81,618 | 0 | 2,796 |
| CRE_22_County.csv | 3,144 | 159 | 2,985 | 0 | 159 |
| CRE_22_Tract.csv | 84,415 | 2,796 | 81,619 | 0 | 2,796 |
| CRE_23_County.csv | 3,144 | 159 | 2,985 | 0 | 159 |
| CRE_23_Tract.csv | 84,415 | 2,796 | 81,619 | 0 | 2,796 |
| CRE_24_County.csv | 3,144 | 159 | 2,985 | 0 | 159 |
| CRE_24_Tract.csv | 84,415 | 2,796 | 81,619 | 0 | 2,796 |
| **Total** | **742,266** | **23,282** | **718,984** | **7,871** | **15,411** |

The three band estimates partition `POPUNI` exactly on all 23,282 Georgia source rows. The following county-only sums match gold; where tract gold exists, its sums equal the same values. County and tract levels are reconciled separately, never summed together.

| Year | Universe | Zero components | One/two components | Three-plus components |
|---|---:|---:|---:|---:|
| 2016 | 10,126,102 | 3,548,004 | 4,163,715 | 2,414,383 |
| 2017 | 10,240,993 | 3,648,318 | 4,255,435 | 2,337,240 |
| 2018 | 10,324,766 | 3,714,523 | 4,320,504 | 2,289,739 |
| 2019 | 10,421,269 | 3,794,334 | 4,419,918 | 2,207,017 |
| 2020 | 10,513,916 | 3,803,519 | 4,532,321 | 2,178,076 |
| 2021 | 10,610,107 | 3,826,013 | 4,588,126 | 2,195,968 |
| 2022 | 10,739,778 | 3,968,876 | 4,670,675 | 2,100,227 |
| 2023 | 10,851,107 | 3,992,226 | 4,757,806 | 2,101,075 |
| 2024 | 11,002,936 | 4,062,807 | 4,860,766 | 2,079,363 |

## Reconciliation Checks

- Artifact freshness: PASS — 27/27 source hashes match the profile, no unprofiled CSV/PDF exists, source inventory matches manifest, and runtime artifacts remain unchanged during review.
- Contract freshness: PASS — complete in-memory regeneration from current authoring matches the on-disk contract; no `_metadata.json` dependency.
- Year coverage: PASS — nine county years and five tract years. Each pre-2020 tract edition has 709 keys absent from the 2020 dimension; all 2,796 keys match in each later edition. Even an unchanged-looking older GEOID is not selectively mixed into the newer boundary vintage.
- Row preservation: PASS — exhaustive key-set equality for every served file, with zero missing or extra gold keys; all exclusions are counted above.
- Column coverage: PASS — all profiled fact keys and all 13 fact metrics are retained. Reverse lineage for every gold field is listed below.
- Recode accuracy: PASS — filename edition, County/Tract detail selection, band identity, STATE 13 selection, and GEO_ID suffixes agree with actual source values. Every Georgia suffix also equals its independently zero-padded FIPS components, including unpadded 2019 county components. All Georgia source text is ASCII, so the production reader's lossy UTF-8 setting does not change any retained data.
- Asian-family demographic recodes (§5b): N/A — no race or demographic breakdown.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recoding or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `county_fips`, `district_code`, `tract_geoid`, then the 13 metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no redundant source identifiers, names, CBSA codes, or water flags in facts; the natural county/tract FK identifiers are correctly retained.
- Canonical column vocabulary (§16): PASS — all metric names use the appropriate `num_` or `pct_` form; current validator vocabulary check passes. Education-only names do not apply.
- Shared categorical utilities applied (§10a): N/A — no grade, subject, or demographic columns.
- Tidy long format (§9): PASS — one geography/year observation per row. The three vulnerability bands are same-event companion statistics under §2a criterion 4, with one headline share and its components; no demographic, year, or test-component column groups.
- FK keys present in dimension tables (§13): PASS — all populated county/tract keys resolve, with zero unmatched or duplicate dimension keys; no populated district, school, or demographic keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — declared natural grain, geography defaults, units, numerator/denominator, and FK descriptors match gold. There are no categorical filters to misrepresent.
- Standards compliance (catch-all for §1–§16): PASS for accuracy — one measure family; correct types, IDs, scales, NULL semantics, partitioning, collision guard, and pre/post-export validation seams. Strict numeric casts are intentional: every Georgia source metric is numeric and non-NULL, and malformed new values fail instead of silently becoming data. Float64 count margins preserve published precision.

### Field-level lineage

The mapping is the same in every CSV era. `parse_file_name()` is at `transform.py:679`; geography extraction/checking at `:687–753`; casts at `:756–775`; metric selection at `:899–923`; zero-universe mask at `:926–966`.

| Gold field | Source and disposition |
|---|---|
| year | `CRE_yy_*.csv` edition, `2000 + yy`, Int32; same reference year as publisher layout |
| county_fips | County `GEO_ID` suffix after `0500000US`, string; NULL on tract rows |
| district_code | Documented NULL string constant; source has no school-district geography |
| tract_geoid | Tract `GEO_ID` suffix after `1400000US`, string; NULL on county rows |
| pct_three_plus_components | `PRED3_PE / 100`, four decimal places; NULL iff universe is zero |
| pct_three_plus_components_moe | `PRED3_PM / 100`, same precision and zero-universe mask |
| num_three_plus_components | `PRED3_E`, Int64, unchanged |
| num_three_plus_components_moe | `PRED3_M`, Float64, unchanged |
| pct_one_two_components | `PRED12_PE / 100`, same precision and zero-universe mask |
| pct_one_two_components_moe | `PRED12_PM / 100`, same precision and zero-universe mask |
| num_one_two_components | `PRED12_E`, Int64, unchanged |
| num_one_two_components_moe | `PRED12_M`, Float64, unchanged |
| pct_zero_components | `PRED0_PE / 100`, same precision and zero-universe mask |
| pct_zero_components_moe | `PRED0_PM / 100`, same precision and zero-universe mask |
| num_zero_components | `PRED0_E`, Int64, unchanged |
| num_zero_components_moe | `PRED0_M`, Float64, unchanged |
| num_population | `POPUNI`, Int64, unchanged |

`STATE`, `COUNTY`, and `TRACT` are redundant validation inputs, not extra facts. `NAME` is descriptive, `CBSA` is out of this topic's geography grain, and `WATER_TRACT` is a source diagnostic. Their omission loses no profiled fact metric or categorical. All 13 served metric fields were checked exhaustively, not merely through samples or aggregates.

## Spot Checks

CSV line numbers below include the header as line 1. Gold paths share prefix `data/gold/census/community_resilience/`; bronze paths share prefix `data/bronze/census/cre/community_resilience/`.

### Check 1: Earliest county edition

- Bronze: `CRE_16_County.csv`, line 389, `GEO_ID=0500000US13001`: `POPUNI=18144`; three-plus `5906 ±1078`, `32.55 ±5.94` percent; one/two `8040 ±1166`, `44.31 ±6.43`; zero `4198 ±1065`, `23.14 ±5.87`.
- Transform path: filename parsing, suffix extraction, strict numeric casts, and `to_gold()` (`transform.py:679–775`, `:899–923`).
- Gold: `year=2016/counties.parquet`, county `13001`: the same counts/margins; three-plus `0.3255 ±0.0594`, one/two `0.4431 ±0.0643`, zero `0.2314 ±0.0587`; population `18144`; other geography keys NULL. Disposition: preserved with rate rescaling.
- Result: MATCH.

### Check 2: BOM/older-method county edition

- Bronze: `CRE_19_County.csv`, line 389, county `13001`: `POPUNI=18086`, `PRED3_E=6375`, `PRED3_M=1901`, `PRED3_PE=35.25`, `PRED3_PM=10.51`.
- Transform path: shared reader handles the BOM; unchanged measure mapping and published-rate selection (`transform.py:699–708`, `:756–775`, `:899–923`).
- Gold: `year=2019/counties.parquet`: `num_population=18086`, three-plus count `6375`, count margin `1901.0`, share `0.3525`, share margin `0.1051`. Disposition: preserved. The 2019 share margin remains published, rather than being replaced by count-margin/population.
- Result: MATCH. Across every 2019 county/band, the maximum share-margin discrepancy from that ratio is `0.0002553675992192639`, within the documented 2019 tolerance `0.0003`; other served years stay within `0.00005` plus floating-point noise.

### Check 3: Latest CBSA-era county and tract

- Bronze: `CRE_24_County.csv`, line 391, Appling `13001`: universe `18328`; zero/one-two/three-plus counts `5941/8351/4036`; three-plus rate/margin `22.02/5.11`. `CRE_24_Tract.csv`, line 21292, tract `13001950100`: universe `3004`; counts `898/1398/708`; three-plus rate/margin `23.57/10.45`. Both have blank CBSA.
- Transform path: CBSA-specific column signatures, geography checks, and `to_gold()` (`transform.py:183–189`, `:704–732`, `:899–923`); CBSA is not selected into facts.
- Gold: `year=2024/counties.parquet`, county `13001`: population `18328`, counts unchanged, three-plus `0.2202 ±0.0511`. `year=2024/tracts.parquet`, tract `13001950100`: population `3004`, counts unchanged, three-plus `0.2357 ±0.1045`; count margin `314.0`. Disposition: preserved with correct detail-level NULLs.
- Result: MATCH.

### Check 4: Fractional count margin

- Bronze: `CRE_21_Tract.csv`, line 21291, tract `13001950100`: universe `3019`, three-plus estimate `994`, count margin `349.2`, share `32.92`, share margin `11.57`.
- Transform path: Float64 count-margin cast and direct selection (`transform.py:756–775`, `:899–923`).
- Gold: `year=2021/tracts.parquet`: `994`, `349.2`, `0.3292`, `0.1157`, universe `3019`. Disposition: preserved without truncating the fractional margin. The 2022 counterpart also preserves its `309.8` count margin.
- Result: MATCH.

### Check 5: Nonzero modeled rates over zero population

- Bronze: `CRE_21_Tract.csv`, line 21453, tract `13029980000`: `POPUNI=0`, all band counts/count margins `0`, but zero/one-two/three-plus rates `39.92/45.14/14.94` and margins `9.93/10.11/7.72`. WATER_TRACT is blank, so testing only the water flag would miss this case.
- Transform path: `_null_rates_over_zero_population()` tests population, not water status (`transform.py:926–966`).
- Gold: `year=2021/tracts.parquet`: row retained; all six share/share-margin fields NULL; all seven count/count-margin fields remain zero. Disposition: valid mask of undefined rates, with one event per metric represented in manifest totals.
- Result: MATCH. The flagged water tract `13039990000`, line 21504, is likewise retained with NULL shares and zero counts. In 2022–2024, published zero-rate placeholders receive the same documented treatment.

### Check 6: Explicit older-tract and out-of-state exclusions

- Bronze: `CRE_16_Tract.csv`, line 18343, tract `13001950100`: population `3149`, three-plus count `738`. `CRE_19_Tract.csv`, the same GEOID: `COUNTY="1"`, population `3075`, `PRED12_PE=39.150002`. Separately, `CRE_24_County.csv`, line 2, is Autauga County, Alabama, `GEO_ID=0500000US01001`, population `61306`.
- Transform path: pre-2020 tract editions are reconciled then excluded as whole vintages (`transform.py:841–872`, `:1022–1053`); other-state filtering is at `:710–725`. The 2019 suffix remains well formed after comparison with padded component codes.
- Gold: no 2016 or 2019 tract file, and no Alabama key. Georgia county estimates for those older years remain present and reconcile to the full older tract source. Disposition: intentional, counted exclusion; an older GEOID's presence in the new dimension does not prove unchanged boundaries.
- Result: MATCH.

### Check 7: Formula-level tract-to-county reconciliation

- Bronze: `CRE_24_Tract.csv`, lines 21292–21298, the seven Appling tracts have three-plus counts `708 + 395 + 562 + 731 + 501 + 288 + 851 = 4036`; their universes sum `3004 + 2155 + 1892 + 3179 + 2474 + 1487 + 4137 = 18328`. These equal the county CSV's published counts.
- Transform path: diagnostic `group_by`/sum and one-to-one county comparison (`transform.py:806–838`); served county rows still come directly from the county CSV.
- Gold: `year=2024/counties.parquet`, county `13001`, has `4036/18328`; the ratio is `0.22020951549541684`, which reproduces the published `0.2202` at source precision. The corresponding seven gold tract counts sum identically. No averaging of tract percentages or margins occurs.
- Result: MATCH. Independently checked this four-count reconciliation for every county in every edition: 1,431 county/year groups, zero mismatches. There is no collapsed-row fact output; this diagnostic is the transform's only aggregation case.

## Notes

- The review assesses fidelity to the publisher's estimates, not the validity of the Census's underlying statistical model. Method-related differences are preserved, with served limitations warning about comparisons across editions.
- Publisher checks confirm that the historical 2016–2018/2020 series was released after 2024 and largely uses that production methodology with the corresponding year's inputs. The [2016 guide, section 4](https://www2.census.gov/programs-surveys/demo/technical-documentation/community-resilience/2016/cre_quick_guide_2016.pdf) supports that distinction from the original experimental release; it is not evidence of a transform scale error.
- The [2020 guide, sections 1 and 4](https://www2.census.gov/programs-surveys/demo/technical-documentation/community-resilience/2020/cre_quick_guide_2020.pdf) identifies 2020 ACS/PEP and 2020 Census inputs and additional pandemic-related weighting/variance changes. The contract's general cross-edition caution applies; this review does not infer a trend from the series.
- The [2024 technical documentation, sections 1 and 5.4](https://www2.census.gov/programs-surveys/demo/technical-documentation/community-resilience/2024/cre_techdoc_2024.pdf) supports the modeled-estimate description, in-universe group-quarter treatment, and changed county variance procedure. Recomputed median county three-plus margin/estimate ratios match the manifest in all nine years (`0.185, 0.191, 0.187, 0.374, 0.222, 0.335, 0.263, 0.201, 0.205`).
- The bronze profile's statement that all zero-population tract metrics are zero has a 2021 rate exception. Actual bronze, current transform, contract descriptions, and masked-value provenance correctly handle it; the profile's imprecision is not a transform defect.
- Only this report was created. The transform, contracts, bronze, gold, validation outputs, and topic approval state were not changed or regenerated.
