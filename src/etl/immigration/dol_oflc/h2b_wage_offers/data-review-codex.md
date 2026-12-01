# Data Review: h2b_wage_offers

## Verdict

**Status**: PASS
**Must-fix count**: 0
Summary: The current gold faithfully reproduces the shared H-2B bronze wage records: all seven fiscal-year workbooks reconcile, the hourly-only exclusions are exact, position-weighted averages independently match gold across all four schema eras, and the contract-driven validator passes all 22 checks.

## Summary

- Review date: 2026-09-26
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — `check_bronze_freshness.py immigration dol_oflc h2b_wage_offers` passed all 9 checksum entries with no unanalyzed files; the manifest was generated at 2026-09-26T03:50:21Z and the passing validation at 2026-09-26T03:55:38Z.

## Files Reviewed

- Transform: `src/etl/immigration/dol_oflc/h2b_wage_offers/transform.py`
- Shared transform logic: `src/etl/immigration/dol_oflc/_wage_shared.py` and `src/etl/immigration/dol_oflc/h2b_certifications/transform.py`
- Contract: `contracts/immigration/h2b_wage_offers.odcs.yaml`
- Bronze files: seven shared H-2B disclosure workbooks, FY2020-FY2026 Q3, plus `../h2b_certifications/census_geocoder_worksites.csv` and `../h2b_certifications/tl_2020_13_county20.zip`; direct projected reads covered FY2020, FY2024, FY2025, and FY2026 (all four schema eras)
- Gold files: 14 Parquet files, `year=2020` through `year=2026`, with `counties.parquet` and `states.parquet` in each partition
- Manifest: `data/gold/immigration/h2b_wage_offers/_transform_manifest.json`
- Validation report: `data/gold/immigration/h2b_wage_offers/_validation.json`
- Supporting docs: `data/bronze/immigration/dol_oflc/h2b_wage_offers/bronze-data-structure.md`, the shared sibling structure report, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the ETL workflow skills, the data-cleaning standards/checklist, and `src/etl/immigration/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — all 14 Parquet files have the exact contract order `year`, `county_fips`, `soc_occupation`, `avg_hourly_wage_offer`, `num_positions_with_wage`, `num_applications_with_wage` and types Int32/string/string/Float64/Int64/Int64.
- Column roles and grain: PASS — the natural key is `year` + nullable higher-grain `county_fips` + `soc_occupation`; direct scanning found zero duplicate key tuples.
- Metric units and derived quality checks: PASS — the average is `currency`; both supporting metrics are non-negative `count`s; `num_positions_with_wage` is the average's denominator. Fourteen authored SQL checks cover bounds, co-nullness, complete grids, categorical partitions, weighted-average recomposition, county/state reconciliation, and exact state pins.
- Categorical enums: PASS — actual gold contains exactly `all`, the five named occupations, and `other`, matching both the contract and transform vocabulary.
- Detail levels and layout metadata: PASS — `states` is the default, each of seven years has 7 state rows and 159 county rows, and the path template matches the 14 actual files.
- Foreign-key descriptors: PASS — `county_fips` targets the global counties dimension; validation resolved all 159 values.
- Schema hash/version consistency: PASS — contract version is 1.0.0 with schema hash `8b5afc879434274beaea3d7b1593c89f65726a21d0c5af1f8af62c1ce270a009`, year range 2020-2026, and the emitted schema matches current gold.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation timestamp 2026-09-26T03:55:38Z is later than manifest generation at 2026-09-26T03:50:21Z; `passed: true` with 22 pass, 0 fail, 0 warning.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, uniqueness, all 14 contract SQL checks, county FK resolution, and canonical vocabulary passed.
- Validator warnings explained: N/A — the report contains no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — the contract enforces complete grids, non-null counts, wage NULL iff N=0, plausible wage bounds, occupation sums, weighted means, county/state reconciliation, and exact annual statewide pins.

## Manifest Verification

- Files processed coverage: PASS — all seven disclosure workbooks appear with the correct fiscal year, schema era, and national row count; the two ancillary county-placement artifacts are checksum-pinned by the topic structure report and their effects are recorded in the sibling address/county notes. See Needs Follow-up for the provenance-list presentation.
- Categorical and recode coverage: PASS — `soc_occupation` records every observed raw SOC value, the explicit repairs, the five named groups and `other`; `unmapped_count` is 0 and actual gold values match the contract enum.
- Row-count reconciliation: PASS — 101,403 national rows minus 99,481 non-Georgia rows leaves 1,922 Georgia applications. Of those, 462 have no certified positions and 9 certified applications (209 positions) use a non-hourly unit, leaving 1,451 applications and 37,661 positions in the statistic. Gold then intentionally aggregates those positions into a complete 166-row-per-year grid (1,162 rows total).
- Metric stats sanity: PASS — actual gold wages range from $8.63 to $27.92, counts are non-null and non-negative, and wage NULLs occur only on zero-position grid cells.

## Row and Join Accounting

- Bronze file/year disposition: PASS — FY2020-FY2026 national row counts are 9,401; 9,798; 14,401; 15,501; 17,674; 17,553; and 17,075. Georgia rows are pinned at 160; 172; 299; 295; 338; 330; and 328. Every fiscal year produces exactly 166 gold rows; FY2026 is explicitly documented as Q3/partial.
- Filter accounting: PASS — the exact ledger is 101,403 national -> 1,922 Georgia after dropping 99,481 out-of-state applications -> 1,460 certified applications after dropping 462 with no certified position -> 1,451 hourly applications after dropping 9 non-hourly applications. The excluded units and positions are pinned by year and reconcile to the sibling's certified-position totals.
- Join accounting: PASS — shared county placement preserves the pinned Georgia application counts, records 88 address-based county overrides and one certain ZIP-based override, and leaves only two unplaced applications, both denied with zero certified positions. Consequently every wage-bearing application is county-placeable; the contract's county/state reconciliation check passes for positions and distinct applications with no unexplained multiplication.
- Deduplication accounting: PASS — each workbook asserts unique `CASE_NUMBER`; the completed gold grids pass the natural-key collision guard before formal detail-level deduplication, and actual gold has zero duplicate natural-key groups.
- Aggregation/unpivot accounting: PASS — 37,661 certified positions are explicitly expanded from 1,451 applications, then aggregated into statewide occupation parts/totals and annual county totals. Occupation N/application parts sum to `all`, and each `all` wage recomposes as the position-weighted mean of its parts to one cent. There is no wide-to-long unpivot.

## Reconciliation Checks

- Artifact freshness: PASS — all 9 documented shared-bronze checksums match; transform predates manifest, contract, and validation; validation is newest.
- Contract freshness: PASS — current transform emitted a contract matching current Parquet; there is no `_metadata.json` dependency.
- Year coverage: PASS — FY2020-FY2026 are contiguous in bronze, manifest, contract, and gold; FY2026 partial-year semantics are explicit.
- Row preservation: PASS — every source row has an accounted disposition, and all 37,870 certified Georgia positions equal 37,661 included hourly positions plus 209 non-hourly positions.
- Column coverage: PASS — every published key, categorical, and metric traces to fiscal-year metadata, shared county placement, `SOC_CODE`, `BASIC_WAGE_RATE_FROM`, `TOTAL_WORKERS_CERTIFIED`, or `CASE_NUMBER`; range tops are used only for documented limitations and no person/name/free-text field enters gold.
- Recode accuracy: PASS — SOC normalization is strict, two malformed codes have explicit recorded dispositions, the top-five ranking is pinned, and all remaining valid SOCs intentionally map to `other`.
- Asian-family demographic recodes (§5b): N/A — no demographic field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is year, county FK, occupation, then the three metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet; `detail_level` is used only during export routing.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — count columns use `num_`; no topic-specific canonical-name conflict applies.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or academic subject.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — occupation is row-valued and years are partitioned rows.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 159 non-null county FIPS values resolve; no education or demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, occupation enum, total value, key metric, and county relationship are coherent with actual rows.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — federal fiscal-year semantics, partial-year warning, zero/NULL meaning, one-measure-family scope, position weighting, and no-suppression exemption are all explicit and consistent with the data.

## Spot Checks

### Check 1

- Bronze: projected lazy analysis of `../h2b_certifications/H2B_Disclosure_Data_FY2020.xlsx` found 140 Georgia applications with 3,958 certified positions; five non-hourly applications held 115 positions, leaving 135 applications and 3,843 positions whose direct position-weighted bottom-of-range hourly offer is $13.05.
- Transform path: `prepare_wage_applications()` and `select_wage_applications()` at `transform.py:194-216`, followed by position expansion/mean aggregation at `transform.py:290-303`.
- Gold: FY2020 state/`all` is `$13.05`, 3,843 positions, 135 applications.
- Result: MATCH

### Check 2

- Bronze: FY2020 case `H-400-19246-050284` has `PER = Week`, `BASIC_WAGE_RATE_FROM = 8.50`, and 10 certified positions; the other four weekly rows bring the excluded FY2020 total to 5 applications/115 positions.
- Transform path: the exact-unit filter and pinned exclusion ledger in `_wage_shared.select_wage_applications()`, called at `transform.py:201-212`.
- Gold: the case contributes to none of the wage cells; statewide N is 3,958 - 115 = 3,843. The manifest records the five FY2020 exclusions verbatim.
- Result: MATCH

### Check 3

- Bronze: projected lazy analysis of `../h2b_certifications/H-2B_Disclosure_Data_FY2026_Q3.xlsx` found 237 Georgia certified hourly applications, 5,993 positions, and a direct weighted average of $17.82. Its five SOC 45-4011 applications contain 108 positions and average $17.36.
- Transform path: SOC mapping at sibling `transform.py:941-978`, then wage expansion/aggregation at topic `transform.py:290-303`.
- Gold: FY2026 state/`all` is `$17.82`, 5,993 positions, 237 applications; `forest_conservation_workers` is `$17.36`, 108 positions, 5 applications.
- Result: MATCH

### Check 4

- Bronze: direct projected reads of the era-2 FY2024 and era-3 FY2025 workbooks independently yield `$15.59` over 6,256 hourly positions/247 applications after excluding 15 positions, and `$16.76` over 6,270 positions/241 applications after excluding 19 positions.
- Transform path: shared projected reader and Georgia filter, then `select_wage_applications()` and `build_gold()`.
- Gold: the corresponding state/`all` rows exactly match all six values.
- Result: MATCH

## Needs Follow-up

- `_transform_manifest.json.files_processed` names the seven primary workbooks but not the checksum-pinned Census Geocoder CSV and TIGER county ZIP used by shared county placement. Their use and effects are evidenced extensively in manifest notes and the freshness gate covers them, so this is not evidence of skipped data or incorrect gold; recording ancillary inputs in the manifest's file list would make provenance accounting clearer.

## Notes

- Workbook checks used column projection and applied the exact Georgia predicate before aggregation; no check opened more than two workbooks. Gold checks used lazy Parquet scans with projected expressions.
- No collapsed-row defect was found: direct weighted-mean recomputations for every schema era matched the gold state totals, while contract SQL independently verifies occupation-part recomposition and county/state reconciliation for every year.
