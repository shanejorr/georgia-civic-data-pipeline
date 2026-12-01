# Data Review: undocumented_population_estimates

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 2

Summary: all 53 gold observations reconcile exactly to the four bronze sources, but the emitted contract understates the key metric's non-null guarantee and its authored quality SQL does not enforce Pew's documented 1990 MOE null rule.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — `transform.py` mtime 2026-09-24T01:43:51.754201+00:00; manifest generated 2026-09-24T01:46:32.705107+00:00; validation generated 2026-09-24T01:47:22.131448+00:00 and passed.

## Files Reviewed

- Transform: `src/etl/immigration/population_estimates/undocumented_population_estimates/transform.py`
- Contract: `contracts/immigration/undocumented_population_estimates.odcs.yaml`
- Bronze files: `RE_2025.08.21_Unauthorized-immigrants_detailed-tables_state-trends.xlsx`; `MPI-2023_Unauthorized_Profiles-State-County-Topline_Estimates-FINAL_2026-09-23.xlsx`; `cms_about_2026-09-23.html`; the `cms_undoc_2024`, `cms_liminal_2024`, and `cms_natz_2024` CSV/JSON pairs; `2024_0418_ohss_estimates-of-the-unauthorized-immigrant-population-residing-in-the-united-states-january-2018-january-2022.pdf`; and `unauthorized_immigrant_population_estimates_2015_-_2018.pdf`.
- Gold files: 26 Parquet files across 25 year partitions (25 `states.parquet` files and `year=2023/counties.parquet`), 53 rows total.
- Manifest: `data/gold/immigration/undocumented_population_estimates/_transform_manifest.json`
- Validation report: `data/gold/immigration/undocumented_population_estimates/_validation.json`
- Supporting docs: `data/bronze/immigration/population_estimates/undocumented_population_estimates/bronze-data-structure.md`, `data/bronze/immigration/population_estimates/undocumented_population_estimates/_provenance.md`, `src/etl/immigration/CLAUDE.md`, `.claude/skills/data-cleaning-standards/SKILL.md`, and `docs/contract-creation.md`.

## Contract Verification

- Schema/parquet column match: FAIL — the five names, order, and logical types match exactly, but `estimated_population` is emitted as `required: false` even though the transform, contract prose, quality SQL, bronze cells, and all 53 gold rows establish that it is never nullable.
- Column roles and grain: PASS — `year`, `county_fips`, and `estimator` form the real natural key; `county_fips` is correctly nullable on state rows, and `estimated_population` is the single key metric.
- Metric units and derived quality checks: FAIL — both measures correctly use `unit: count` and the derived non-negative checks pass, but the authored MOE co-null rules cover non-Pew rows and Pew 1995 onward without rejecting a non-null Pew 1990 MOE.
- Categorical enums: PASS — the contract enum, manifest output, and gold distinct values are exactly `cms`, `dhs_ohss`, `mpi`, and `pew`; no `all` rollup is fabricated.
- Detail levels and layout metadata: PASS — `states` and `counties`, default `states`, `year` partitioning, path template, and actual filenames agree. County output exists only for MPI in 2023.
- Foreign-key descriptors: PASS — `county_fips` targets the counties dimension, and every one of the ten emitted county keys resolves.
- Schema hash/version consistency: PASS — the stored and independently recomputed schema hashes both equal `83cce0bcdba222383b25ae547da811d78ae33ef5fd98284e1ac136390bf80f73`; version remains `1.0.0`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — generated after the manifest, with `passed: true`, 21 passes, 0 failures, and 1 warning.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, natural-key uniqueness, all 11 emitted quality checks, county foreign keys, canonical vocabulary, geography nulling, and disclosure checks passed.
- Validator warnings explained: PASS — the four MOE null-rate spikes are structural: 1990 is Pew without a published MOE; 2020 is DHS only; 2023 has one Pew row and eleven non-Pew rows; 2024 is CMS only.
- §15b quality-check coverage (cross-column invariants authored): FAIL — the published rule "Pew MOE from 1995 onward, none in 1990" is enforced in only one direction. The current validator would accept a populated `estimated_population_moe` on the Pew 1990 row.

## Manifest Verification

- Files processed coverage: PASS — all 11 raw bronze artifacts are present. The six CMS files excluded from facts are individually accounted for: the liminal- and naturalization-eligible files describe different populations, while the HTML and JSON files are documentation/codebooks.
- Categorical and recode coverage: PASS — all four source layouts map deterministically to the four estimator values, actual gold matches `gold_values_produced`, and `unmapped_count` is zero.
- Row-count reconciliation: PASS — 81 Georgia source readings resolve to 53 gold cells. All 28 removed readings are DHS overlaps explicitly logged as superseded or confirming; per-year manifest counts exactly match the Parquet files.
- Metric stats sanity: PASS — final-frame manifest statistics match the Parquet data; counts are non-negative and on the source-published scale, and MOE nulls follow estimator coverage in the current gold.

## Row and Join Accounting

- Bronze file/year disposition: PASS — Pew supplies 23 Georgia state years (1990-2023 with source gaps), DHS supplies 18 selected state years (2000-2022 with source gaps), and MPI and CMS supply 2023 and 2024 respectively. No gold year lacks source support.
- Filter accounting: PASS — the 28 discarded Georgia readings are lower-precedence DHS duplicates/revisions. National rows, other states/counties, CMS's different-population files, and documentation artifacts are explicitly excluded rather than silently lost.
- Join accounting: PASS — MPI's 10 Georgia county rows left-join to 10 unique normalized county names, with 0 unmatched keys and no row multiplication. The resulting FIPS values are `13051`, `13057`, `13063`, `13067`, `13089`, `13117`, `13121`, `13135`, `13139`, and `13313`.
- Deduplication accounting: PASS — the final natural key has 0 duplicate groups. DHS precedence is deterministic (newer edition, appendix over Table 3, revised column over original); every losing reading is recorded before deduplication.
- Aggregation/unpivot accounting: PASS — Pew's wide year/MOE blocks are reshaped one cell per year; MPI's state/county sheets remain one row per geography; CMS selects its headline total only after checking component totals; DHS converts thousands to persons and collapses only documented overlapping readings.

## Reconciliation Checks

- Artifact freshness: PASS — transform, manifest, validation, and bronze checksum ordering is coherent; `check_bronze_freshness.py` reports all 11 checksums current and no unanalyzed file.
- Contract freshness: PASS — the current contract was emitted from the present transform/gold artifacts and has no `_metadata.json` dependency.
- Year coverage: PASS — actual years span 1990-2024 with only source-documented gaps; actual per-year/detail-level file counts match the manifest.
- Row preservation: PASS — a clean re-execution of the four parsers and DHS resolver produced 81 readings, 53 selected rows, and a frame exactly equal to the 53 rows on disk.
- Column coverage: PASS — all intended fact keys and both published measures are present. Source-only descriptions, shares, component profiles, national rows, and alternate populations are correctly excluded.
- Recode accuracy: PASS — every estimator mapping and all ten MPI county-name-to-FIPS mappings were checked against bronze and gold; no fallback value appears.
- Asian-family demographic recodes (§5b): N/A — no demographic column is published.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows are published.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization occurs.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is `year`, `county_fips`, `estimator`, `estimated_population`, `estimated_population_moe`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none is present in Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the topic-specific names are descriptive and do not conflict with a reserved cross-topic vocabulary.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — there is no grade or academic-subject field.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — estimator and year are row dimensions; the wide Pew source is correctly unpivoted.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — the applicable `county_fips` foreign key resolves for all 10 county rows; state rows correctly use NULL.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — grain, estimator filtering, and county joins are sound, but the public schema advertises the always-present key metric as optional.
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL — current values, keys, scale, suppression behavior, layout, and provenance conform; the two contract/validation semantics in Required Fixes remain.

## Spot Checks

### Check 1

- Bronze: Pew workbook `RE_2025.08.21_Unauthorized-immigrants_detailed-tables_state-trends.xlsx`, Georgia row, 2023 estimate `450,000` and 90% MOE `30,000`.
- Transform path: `read_pew()` and its detected estimate/MOE year maps, `transform.py:629-756`.
- Gold: `(year=2023, county_fips=NULL, estimator=pew, estimated_population=450000, estimated_population_moe=30000)`.
- Result: MATCH

### Check 2

- Bronze: MPI county sheet, Gwinnett County, estimate `121,000`, share of U.S. total `0.008803058`; national total `13,738,000` gives 120,936.4 before source rounding.
- Transform path: `_check_mpi_share()`, `_resolve_mpi_counties()`, and `read_mpi()`, `transform.py:810-929`.
- Gold: `(year=2023, county_fips=13135, estimator=mpi, estimated_population=121000, estimated_population_moe=NULL)`; the county join is one-to-one.
- Result: MATCH

### Check 3

- Bronze: `cms_undoc_2024.csv`, Georgia row: `yrsusa_tot=502000`; five years-in-U.S. bands `184000 + 102000 + 58000 + 40000 + 118000 = 502000`; age and sex totals are also `502000`. The separate `entry_tot=130000` belongs to a smaller source universe.
- Transform path: CMS codebook label resolution and total cross-checks in `read_cms()`, `transform.py:934-999`.
- Gold: `(year=2024, county_fips=NULL, estimator=cms, estimated_population=502000, estimated_population_moe=NULL)`.
- Result: MATCH

### Check 4

- Bronze: the newer DHS appendix publishes revised Georgia values including 2010 `430` thousand, 2015 `370` thousand, and 2018 `390` thousand; lower-precedence readings include `460`, `390`, and `380` thousand respectively.
- Transform path: `read_dhs()` and `resolve_dhs()`, `transform.py:1004-1276`, select the newer appendix/revised values and multiply thousands by 1,000 while recording every loser.
- Gold: DHS rows for 2010 `430000`, 2015 `370000`, and 2018 `390000`, each with NULL MOE.
- Result: MATCH

### Check 5

- Bronze: `cms_liminal_2024.csv` and `cms_natz_2024.csv` describe liminal-status and naturalization-eligible populations, not the undocumented-population fact measure.
- Transform path: file routing in `transform_file()` and manifest-only exclusion, `transform.py:1108-1170`.
- Gold: no rows from either alternate-population file; both CSV/JSON pairs remain explicitly listed in manifest file accounting.
- Result: MATCH

## Required Fixes

### Fix 1: Declare the key metric non-null in the emitted schema

- **Severity**: MEDIUM
- **Issue**: `estimated_population` is the always-present headline value, but the authored column declaration omits `nullable: False`, so the public ODCS contract emits `required: false`. This contradicts the dataset's actual row semantics and can cause API consumers to treat the key metric as optional.
- **Evidence**: Every selected bronze cell contains a numeric estimate and all 53 gold rows contain `estimated_population`; gold has 0 key-metric nulls, `estimated_population_never_null` passes, and the authored description says a row exists only when an estimate is published. Nevertheless the contract property is `required: false` because transform logic at the metric declaration leaves nullability at its default.
- **Location**: `src/etl/immigration/population_estimates/undocumented_population_estimates/transform.py:1555-1572`
- **Suggested fix**: Add `"nullable": False` to the `estimated_population` column declaration, rerun the transform so the contract emits `required: true`, and rerun generic validation.

### Fix 2: Enforce the complete Pew MOE null pattern in contract quality SQL

- **Severity**: MEDIUM
- **Issue**: The authored quality checks enforce MOE non-nullness for Pew from 1995 onward and nullness for non-Pew estimators, but do not reject an erroneous non-null MOE on Pew's 1990 row. That leaves a documented cross-column/source-era invariant unenforced by the standalone contract validator.
- **Evidence**: The Pew bronze header has MOE columns for 1995-2023 but none for 1990, and the gold Pew 1990 row correctly has `estimated_population_moe=NULL`. Transform logic `moe_only_pew` permits any Pew MOE, while `pew_moe_published_from_1995` only rejects NULL from 1995 onward; therefore a fabricated 1990 Pew MOE would pass both current SQL checks even though the contract's null meaning says Pew publishes none for 1990.
- **Location**: `src/etl/immigration/population_estimates/undocumented_population_estimates/transform.py:1638-1662`
- **Suggested fix**: Add an authored quality check that requires Pew 1990 MOE to be NULL, or replace the existing Pew completeness check with one bidirectional check that rejects `(year = 1990 AND MOE IS NOT NULL)` and `(year >= 1995 AND MOE IS NULL)`; rerun the transform and validator.

## Notes

- No bronze-to-gold value, row, join, recode, scale, or deduplication mismatch was found. Both required fixes concern machine-readable contract guarantees that are weaker than the already-correct current data and transform assertions.
- The audit did not rerun the transform because review mode permits writing only this report; independent parser execution and read-only validation were used instead.
