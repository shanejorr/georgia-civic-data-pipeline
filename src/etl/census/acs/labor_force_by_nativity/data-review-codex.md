# Data Review: labor_force_by_nativity

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 20 bronze files, 10 batch joins, 590 gold rows, and 9,440 metric cells reconcile exactly; the contract, manifest, validation report, and current Parquet outputs are fresh and mutually consistent.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 20 bronze checksums pass `scripts/check_bronze_freshness.py`; transform mtime `2026-09-23T20:26:21.518184+00:00` precedes manifest generation `2026-09-23T20:26:22.722723+00:00`, and validation timestamp `2026-09-23T20:27:37.458993+00:00` follows it.
- Result: the independent bronze reconstruction produced the same 590 natural keys as gold, with no missing or extra rows and zero mismatches across 590 rows x 16 metrics.

## Files Reviewed

- Transform: `src/etl/census/acs/labor_force_by_nativity/transform.py`
- Contract: `contracts/census/labor_force_by_nativity.odcs.yaml`
- Bronze files: all 20 `acs5subject_2020_*_b{1,2}.json` through `acs5subject_2024_*_b{1,2}.json` files (five vintages x states/counties x two batches)
- Gold files: all 10 Parquet files under `data/gold/census/labor_force_by_nativity/year=2020/` through `year=2024/` (`states.parquet` and `counties.parquet` per year)
- Manifest: `data/gold/census/labor_force_by_nativity/_transform_manifest.json`
- Validation report: `data/gold/census/labor_force_by_nativity/_validation.json`
- Supporting docs: `data/bronze/census/acs/labor_force_by_nativity/bronze-data-structure.md`, `data/bronze/census/acs/labor_force_by_nativity/_provenance.md`, `src/etl/census/CLAUDE.md`, `docs/contract-creation.md`, and `docs/codex-review-contract.md`
- Supporting code: topic `download.py`, shared `src/etl/census/acs/_acs.py`, shared `src/etl/census/acs/_nativity.py`, and the relevant contract/manifest/validator utilities

## Contract Verification

- Schema/parquet column match: PASS — each of the 10 Parquet files has the contract's exact 21 columns in order; `_validation.json` independently reports all 10 matching.
- Column roles and grain: PASS — `year`, the three Census geography FKs, `citizenship_status`, and 16 metrics have the correct roles; the natural grain is `year + county_fips + district_code + tract_geoid + citizenship_status`, with zero duplicate gold keys.
- Metric units and derived quality checks: PASS — the two population-count columns use `count`; the 14 published percentage/rate estimate and MOE columns use `proportion`; their ranges are source-appropriate and all derived range SQL checks pass. `pct_in_labor_force` is the sole key metric and `num_population_16_plus` is its published denominator component.
- Categorical enums: PASS — contract values `all`, `native`, `foreign_born`, `naturalized`, and `noncitizen` equal the manifest and actual gold sets. The order and meanings follow the shared `_nativity.py` hierarchy.
- Detail levels and layout metadata: PASS — `states` and `counties`, default `counties`, `year` partitioning, local/S3 paths, 2020-2024 year range, and the actual 10-file layout agree.
- Foreign-key descriptors: PASS — county, district, and tract descriptors target the expected dimensions. All 25 populated county FIPS values resolve; district and tract keys are intentionally unpopulated.
- Schema hash/version consistency: PASS — version is `1.0.0`; recomputing the hash from contract properties and grain yields the stored `4f3f5e89ed4a3bc232e5239317d0dd49c67a82cd4662a12df095dc76c8388ed4`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-23T20:26:22.722723+00:00`; validation `2026-09-23T20:27:37.458993+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 checks passed, 0 failed, 0 warned; all 30 contract SQL checks passed.
- Validator warnings explained: N/A — the report contains no warnings, including no null-rate spike or tidy-format warning.
- §15b quality-check coverage (cross-column invariants authored): PASS — 12 topic-authored checks cover the labor-force partitions, civilian/Armed Forces components, unemployment-rate denominator, both citizenship hierarchy identities, five-row completeness, state presence, county/state nesting, metric/MOE non-nullness, and always-NULL district/tract keys.

## Manifest Verification

- Files processed coverage: PASS — the manifest lists exactly the current 20 JSON files with their actual headers and row counts (1 state or 159 counties per file); no current file is omitted or unexpected.
- Categorical and recode coverage: PASS — all five source column blocks appear in `bronze_values_seen`, every map entry is semantically correct (`C01` total -> `all`, `C02` Native -> `native`, `C03` Foreign-born -> `foreign_born`, `C04` Naturalized citizen -> `naturalized`, `C05` Not a U.S. citizen -> `noncitizen`), and `unmapped_count` is 0.
- Row-count reconciliation: PASS — the manifest's per-year gold counts `115, 105, 120, 125, 125` and `total_gold: 590` equal Parquet. The independent process ledger is 800 joined geography rows - 682 explicitly filtered all-NULL county rows = 118 published geographies; unpivot x five citizenship blocks = 590 gold rows. The manifest's generic derived `filtered` count is not the filter ledger because filtering and five-way expansion occur in the same pipeline; `filtered_explicit: 682` records the actual removals.
- Metric stats sanity: PASS — all 480 recomputed year/metric statistic fields (minimum, maximum, mean, null/non-null counts, and null percentage) match the manifest; all 16 metrics have zero NULLs in served rows. Counts are non-negative and proportions/MOEs remain within `[0, 1]`.
- Read-loss/masking provenance: PASS — all 20 JSON payloads have zero malformed-width rows; the manifest correctly omits `read_loss`, `masked_values`, and `reclassified` because there are no events. The actual source contains 9,440 populated metric cells, 54,560 NULL cells belonging exactly to the 682 unpublished county rows, and no annotation sentinel.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every file is processed. The two files for each vintage/detail pair are column batches of the same geography rows, so logical bronze counts are recorded after joining: 160 geographies per year (one state + 159 counties), 800 total.
- Filter accounting: PASS — county removals are 137 (2020), 139 (2021), 136 (2022), 135 (2023), and 135 (2024), totaling 682. Every removed row has all 80 S0501 cells NULL, no retained row is partially NULL, and all five state rows are retained. The code-backed rule is at `transform.py:558-598`.
- Join accounting: PASS — each of the 10 state/county batch pairs joins 1:1 on its geography components: `1 x 1 -> 1` for states and `159 x 159 -> 159` for counties. Across all joins there are zero left-only keys, right-only keys, duplicate keys, NAME disagreements, or malformed rows. The guarded join is at `transform.py:477-520`.
- Deduplication accounting: PASS — the independently reconstructed pre-dedup output has 590 unique natural keys and current gold has zero duplicate keys. No overlapping source observation exists, so the explicit `num_population_16_plus` tie-break at `transform.py:1114-1121` is a no-op.
- Aggregation/unpivot accounting: PASS — no source rows collapse and no metric is aggregated or recomputed. The only reshape expands each of 118 retained geography rows into the five source-published citizenship blocks, producing exactly 590 rows at `transform.py:601-636`; count and MOE cells pass through, while each source percent and percentage-point MOE is divided by 100.

## Field-Level Lineage

| Gold field(s) | Bronze source | Transform disposition | Audit result |
|---|---|---|---|
| `year` | Filename vintage | Emitted as `Int32` | All 2020-2024 rows match their file vintage |
| `county_fips` | `state + county` | Concatenated as zero-padded strings; NULL for state | All keys match, including preserved leading zeros |
| `district_code`, `tract_geoid` | No served source level | Documented NULL constants | NULL on all 590 rows |
| `citizenship_status` | S0501 C01-C05 column block | Shared five-value hierarchy recode | All five mappings and 118 complete groups match |
| `num_population_16_plus` / `_moe` | S0501 row 048 E/M | Integer pass-through | Exact across all 1,180 cells |
| Seven proportion estimates / MOEs | S0501 rows 049-055 E/M | Divide source 0-100 values by 100 | Exact across all 8,260 cells |
| `NAME` | Bronze geography label | Correctly excluded dimension attribute | No name column in gold |

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate, transform/manifest ordering, validation/manifest ordering, inventory, and actual output all agree.
- Contract freshness: PASS — contract columns, order, roles, units, enum, year range, detail levels, layout, quality checks, and schema hash match current transform/gold; there is no `_metadata.json` dependency.
- Year coverage: PASS — vintages 2020, 2021, 2022, 2023, and 2024 each have state and county output; there are no unexpected years.
- Row preservation: PASS — exact ledger: 800 joined bronze geographies -> 118 published geographies after the documented 682-row all-NULL filter -> 590 five-block gold rows. No unexplained loss or fabrication remains.
- Column coverage: PASS — every structure-report `fact_key`, `fact_categorical`, and `fact_metric` is represented under the current canonical name; source `NAME` and component `state`/`county` fields have valid star-schema dispositions. Reverse lineage exists for every gold value.
- Recode accuracy: PASS — all C01-C05 mappings preserve the Census meanings. The transform deliberately uses the repo-wide shared `citizenship_status` hierarchy rather than the structure report's alternative partition proposal; the contract warns consumers not to sum the axis and exact count checks prove `all = native + foreign_born` and `foreign_born = naturalized + noncitizen` for all 118 geography-year groups.
- Asian-family demographic recodes (§5b): N/A — this topic has no race or `demographic` field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — there is no demographics FK. `citizenship_status` is a separately named, explicitly documented hierarchy copied from source, not a mutually exclusive demographics category.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions occur.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — actual order is `year`, the three Census geography FKs, `citizenship_status`, then 16 metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in any Parquet file.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable universal forms are canonical: count uses `num_`, shares use `pct_`, and the conventional rate is `unemployment_rate` without a redundant suffix.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither `grade_level` nor `subject` exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — citizenship is a row categorical; the metrics are distinct same-event measures with different meanings/denominators, not a categorical axis left wide.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 25 distinct populated `county_fips` values exist in the global counties dimension; district and tract FKs are unpopulated by design and the validator reports no unresolved key.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain and `citizenship_status` enum support deterministic filtering; `county_fips` joins correctly, the default detail is counties, and limitations prominently disclose the partial county universe and hierarchy.
- Standards compliance (catch-all for §1-§16 items not enumerated above): PASS — types, scale, suppression behavior, geography nulling, one-family scope, partitioned layout, manifest coverage, validation order, and source limitations conform. There are no impossible retained values or silent cast losses.

## Spot Checks

### Check 1: Earliest-vintage state total and scale

- Bronze: `acs5subject_2020_states_b1.json`, Georgia C01: row 048 `8296817 ± 3182`, row 049 `63.3 ± 0.1`, row 053 `5.6 ± 0.1`.
- Transform path: guarded batch join and typing at `transform.py:477-555`; state geography assembly and five-block unpivot/scaling at `transform.py:601-651`.
- Gold: `year=2020/states.parquet`, `citizenship_status=all`: `8296817 ± 3182`, `pct_in_labor_force=0.633 ± 0.001`, `unemployment_rate=0.056 ± 0.001`, with all geography FKs NULL.
- Result: MATCH

### Check 2: Latest-vintage county foreign-born row

- Bronze: `acs5subject_2024_counties_b1.json` + `_b2.json`, Gwinnett County (`state=13`, `county=135`) C03: row 048 `261903 ± 4156`, row 049 `70.6 ± 0.8`, row 053 `3.4 ± 0.4`.
- Transform path: 1:1 join on `(state, county)` at `transform.py:485-520`, FIPS assembly and C03 -> `foreign_born` mapping/scaling at `transform.py:601-651`.
- Gold: `year=2024/counties.parquet`, `county_fips=13135`, `citizenship_status=foreign_born`: `261903 ± 4156`, `pct_in_labor_force=0.706 ± 0.008`, `unemployment_rate=0.034 ± 0.004`.
- Result: MATCH

### Check 3: Middle-vintage noncitizen row

- Bronze: `acs5subject_2022_counties_b1.json` + `_b2.json`, Floyd County (`state=13`, `county=115`) C05: row 048 `4508 ± 531`, row 049 `69.0 ± 6.4`, row 053 `0.5 ± 0.7`.
- Transform path: C05 -> `noncitizen` and percent/MOE scaling at `transform.py:601-636`.
- Gold: `year=2022/counties.parquet`, `county_fips=13115`, `citizenship_status=noncitizen`: `4508 ± 531`, `pct_in_labor_force=0.690 ± 0.064`, `unemployment_rate=0.005 ± 0.007`.
- Result: MATCH

### Check 4: Intentional unpublished-county filter

- Bronze: both 2024 Appling County batches contain 80 of 80 S0501 metric cells as JSON `null`.
- Transform path: the all-or-nothing null guard and explicit unpublished-geography filter at `transform.py:558-598`.
- Gold: zero rows for `year=2024`, `county_fips=13001`; the manifest records Appling within the 135 explicitly filtered 2024 counties.
- Result: MATCH

### Check 5: Source hierarchy preservation

- Bronze: 2024 Georgia state row has foreign-born `1,152,869`, naturalized `577,626`, and noncitizen `575,243`; `577,626 + 575,243 = 1,152,869` exactly.
- Transform path: C03/C04/C05 pass through independently at `transform.py:601-636`; no aggregation constructs the subtotal.
- Gold: the three `num_population_16_plus` values are identical to bronze, and the same hierarchy has zero mismatches across all 118 year-geography groups.
- Result: MATCH

## Notes

- The exhaustive reconciliation covers every populated bronze metric cell, not only the five displayed traces: 9,440 comparisons, zero mismatches.
- No rows are collapsed or aggregated by the transform, so no derived weighted-average or rollup formula requires recomputation. The source-published citizenship subtotal identities were nevertheless recomputed for every geography-year group and have zero mismatches.
- There are no suppression markers or partially populated geography rows in the current bronze inventory. Published zeros remain real values; only wholly unpublished county records are excluded.
- No prior `data-review-claude.md`, `data-review-kimi.md`, or `data-review-codex.md` was read when forming these findings.
