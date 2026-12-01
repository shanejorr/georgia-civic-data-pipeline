# Data Review: h2a_worker_housing

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The current gold faithfully aggregates the certified Georgia housing listings in the 14 shared OFLC workbooks; independent FY2020 and FY2026 Q3 recomputations match gold exactly, and no unexplained loss, multiplication, recode, join, schema, or metric defect was found.

## Summary

- Review date: 2026-09-26
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the freshness gate passed all 14 relative-path checksums with no unanalyzed files; gold was written at 2026-09-26 04:35:52 UTC, followed by the manifest, contract, and passing validation at 04:35:53 UTC.
- Direct source work used projected columns and immediate lazy Georgia/status filters on one representative main/addendum pair for every distinct layout: FY2020, FY2021, FY2022, FY2024, and FY2026 Q3. The two repeated-layout years (FY2023 and FY2025) are covered by the checksum gate, per-file runtime row/header records, pinned read counts, era guards, and exact manifest/gold reconciliation.

## Files Reviewed

- Transform: `src/etl/immigration/dol_oflc/h2a_worker_housing/transform.py`
- Contract: `contracts/immigration/h2a_worker_housing.odcs.yaml`
- Bronze files: 14 shared files under `data/bronze/immigration/dol_oflc/h2a_certifications/` — seven `H-2A_Disclosure_Data_FY*.xlsx` main workbooks and seven `*Housing*.xlsx` Addendum B workbooks, FY2020-FY2026 Q3, exactly as listed by relative path in this topic's structure report
- Gold files: 14 Parquet files — `states.parquet` and `counties.parquet` for each `year=2020` through `year=2026`
- Manifest: `data/gold/immigration/h2a_worker_housing/_transform_manifest.json`
- Validation report: `data/gold/immigration/h2a_worker_housing/_validation.json`
- Supporting docs: `data/bronze/immigration/dol_oflc/h2a_worker_housing/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the immigration domain conventions, and the data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — every file has, in order, `year`, `county_fips`, `num_housing_beds`, `num_housing_units`, `num_housing_sites`, `num_applications`; the validator independently confirms all 14 files match.
- Column roles and grain: PASS — `year` is the time key, `county_fips` is the global county FK, all four remaining columns are metrics, and the natural grain is `(year, county_fips)` with NULL county only on the single state row per year.
- Metric units and derived quality checks: PASS — all four metrics are non-negative integer counts; `num_housing_beds` is the sole key metric, appropriately has no component flags, and all four derived non-negative checks pass.
- Categorical enums: N/A — this annual housing aggregate has no gold categorical column.
- Detail levels and layout metadata: PASS — `states` is the default, `states.parquet`/`counties.parquet` exist for all seven fiscal years, partitioning and path metadata agree with disk, and FY2026 is expressly identified as Q3/partial.
- Foreign-key descriptors: PASS — `county_fips` targets the global counties dimension and all 1,113 populated county keys resolve.
- Schema hash/version consistency: PASS — new-topic version `1.0.0` and schema hash `5808dea8a31ed862d2ec6974d0524ab5d6e7bd8bd171243f19eb3b7cc96bb632` describe the emitted six-column schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-26T04:35:52.961836+00:00`; validation `2026-09-26T04:35:53.855165+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passes, 0 failures, 0 warnings; schema, uniqueness, all 13 quality checks, county FKs, vocabulary, geography nulling, and disclosure-control routing pass.
- Validator warnings explained: N/A — no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks pin every state total and county application sum, reconcile additive county totals to state totals after known unplaced sites, require complete 159-county grids and contiguous years, prohibit NULL metrics, enforce sites >= applications, and enforce empty-cell consistency.

## Manifest Verification

- Files processed coverage: PASS — all 14 checksum-pinned source workbooks appear once with the expected year, era, header, and row count; their 298,456 rows equal the manifest's `total_bronze`. Addendum B employment files, PDFs, worksite geocodes, and TIGER data are explicitly out of this housing transform's input scope.
- Categorical and recode coverage: PASS — all six Georgia-site raw `CASE_STATUS` values are exhaustively mapped to `kept` or `dropped`; certifications (including expired) and partial certifications (including expired) are kept, denied/withdrawn are dropped, and `unmapped_count` is 0.
- Row-count reconciliation: PASS — 298,456 source rows minus 288,074 explicitly accounted filters leaves 10,382 certified Georgia housing-site rows. These aggregate to seven state rows and 1,113 zero-completed county rows (1,120 gold rows total). Each year has exactly 160 rows.
- Metric stats sanity: PASS — all metrics are non-null, integral, and non-negative; state maxima and annual totals match direct bronze computations and the published manifest facts. Zeros reflect the complete county grid and the source's real zero-capacity listings.

## Row and Join Accounting

- Bronze file/year disposition: PASS — per-year bronze rows are 29,254 / 35,546 / 41,387 / 43,597 / 49,619 / 54,215 / 44,838 for FY2020-FY2026; all have a source-to-gold disposition.
- Filter accounting: PASS — explicit filters remove 133,345 non-Georgia main rows, 154,322 non-Georgia addendum rows, 401 Georgia sites on denied/withdrawn orders, and six duplicate main rows. Per-year residual site counts are 945 / 1,321 / 1,380 / 1,472 / 1,805 / 1,866 / 1,593, exactly the certified Georgia listings aggregated into gold.
- Join accounting: PASS — the main side is one row per `CASE_NUMBER` after deterministic duplicate handling; every addendum row matches its same-year main application (zero orphans in all seven years), so the left many-to-one join neither drops nor multiplies addendum sites. Direct FY2020 and FY2026 checks also found zero unmatched Georgia addendum sites.
- Deduplication accounting: PASS — four FY2020 and two FY2021 main-file case numbers duplicate; the latest determination wins. All six have non-Georgia housing and no Georgia addendum site, so deduplication cannot change this topic's gold. The post-grid natural grain has zero duplicates.
- Aggregation/unpivot accounting: PASS — no unpivot is involved. Each retained source row becomes one listed site; state metrics sum beds/units/sites and count distinct cases, while county metrics do the same after county placement. County sums differ from state only by explicitly listed unplaced sites (FY2022: 15 beds/1 unit/1 site; FY2025: 304/39/8; FY2026: 216/11/11). `num_applications` is deliberately non-additive across counties and its annual county sums are separately pinned.

## Reconciliation Checks

- Artifact freshness: PASS — all 14 shared-bronze hashes match the structure report; no new or missing input is present.
- Contract freshness: PASS — the contract timestamp follows the gold/manifest write, its schema matches every Parquet file, and there is no `_metadata.json` dependency.
- Year coverage: PASS — FY2020-FY2026 are present with no gaps; FY2026 is correctly marked partial through June 30, 2026.
- Row preservation: PASS — every row change is explained by Georgia membership, certified-status scope, six harmless non-Georgia duplicate cases, site-to-cell aggregation, or complete-grid zero filling.
- Column coverage: PASS — `year`, housing county/ZIP placement, `TOTAL_OCCUPANCY`, `TOTAL_UNITS`, source-row site count, and distinct `CASE_NUMBER` count feed every declared fact key/metric. Status is used only for the documented scope filter; addresses and case identifiers do not leak to gold.
- Recode accuracy: PASS — the sole categorical mapping is exact and exhaustive; county normalization fails closed, and every ZIP recovery/override is separately recorded by year and reason.
- Asian-family demographic recodes (§5b): N/A — no race or demographic data.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographic axis.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — `year`, `county_fips`, then the four metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet; case IDs, addresses, cities, and source county labels are transform-only.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — all counts use descriptive `num_*` names and the vocabulary validator passes.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one annual-geography observation per row.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — the applicable FK is `county_fips`; all populated values resolve in `counties.parquet`.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract grain and county join reflect the actual files; there are no topic categoricals to expose as filters.
- Standards compliance (catch-all for §1-§16 items not enumerated above): PASS — fiscal-year semantics, count dtypes/units, real-zero semantics, the housing-site disclosure-control exemption, one measure family, and year-partitioned output all match the domain and shared standards.

## Spot Checks

### Check 1

- Bronze: projected FY2020 main + Addendum B workbooks yielded 400/580 Georgia sites before status filtering and 365/580 afterward; the retained rows recomputed to 945 sites, 375 distinct applications, 40,036 `TOTAL_OCCUPANCY`, and 4,189 `TOTAL_UNITS`.
- Transform path: `_read_main`, `_read_addendum`, `read_fiscal_year`, `parse_capacity`, `filter_certified`, then `build_state_rows` (`transform.py:473-1067`, `transform.py:1466-1490`).
- Gold: FY2020 state row is exactly 40,036 beds / 4,189 units / 945 sites / 375 applications.
- Result: MATCH

### Check 2

- Bronze: projected FY2026 Q3 main + Addendum B workbooks yielded 751/875 Georgia sites before status filtering and 731/862 afterward; the retained rows recomputed to 1,593 sites, 739 applications, 62,105 beds, and 7,265 units.
- Transform path: the same read/join/filter/aggregate route, with FY2026's copied addendum-county detection feeding ZIP placement (`transform.py:713-829`, `transform.py:1192-1307`).
- Gold: FY2026 state row is exactly 62,105 beds / 7,265 units / 1,593 sites / 739 applications.
- Result: MATCH

### Check 3

- Bronze: FY2020 main row `H-300-19275-068069` is a kept certification with `HOUSING_STATE='GA'`, `HOUSING_COUNTY='APPLING'`, `TOTAL_OCCUPANCY='100'`, and `TOTAL_UNITS='1'`; Addendum row `H-300-19287-084917` is a kept Georgia Colquitt listing with 8 beds and 1 unit.
- Transform path: primary/addendum site projection, status join, strict integer parsing, Georgia filter, then site aggregation (`transform.py:613-710`, `transform.py:748-829`, `transform.py:890-1067`).
- Gold: both listings are included in the exact FY2020 aggregate recomputation in Check 1 and flow to county/state aggregates without identifier or address leakage.
- Result: MATCH

### Check 4

- Bronze: FY2020 main row `H-300-19283-080810` lists Georgia/Tattnall housing with 99 beds but has status `Determination Issued - Denied`; `H-300-19283-081039` lists 90 beds in Grady and is withdrawn.
- Transform path: `status_expr` maps them to `denied`/`withdrawn`; `filter_certified` maps both to `dropped`, records the removal, and excludes them before aggregation (`transform.py:467-471`, `transform.py:1006-1067`).
- Gold: neither value participates in the independently recomputed FY2020 state total; only certified/partially certified sites produce the matching 40,036 beds.
- Result: MATCH

### Check 5

- Bronze: in projected FY2026 Georgia Addendum B rows, all 28 job orders with at least three distinct ZIPs still carry only one non-null county; case `H-300-25223-234418` repeats `TOOMBS COUNTY` across Vidalia/Uvalda sites and multiple ZIPs. Nationally the manifest measures 774 of 775 qualifying groups with one county; the remaining Washington group has county blank, not a second county.
- Transform path: `county_per_job_order_share` classifies the FY2026 county field as copied, `blank_reason_expr` removes it, and `recover_county_from_zip` places each site independently (`transform.py:713-746`, `transform.py:1192-1307`).
- Gold: 851 of 862 retained FY2026 addendum sites are ZIP-placed, 11 remain state-only; county totals reconcile to the state row less precisely those 11 sites (216 beds, 11 units).
- Result: MATCH

### Check 6

- Bronze: projected representative pairs for the intervening main/addendum layouts independently recompute as FY2021 50,206 beds / 5,849 units / 1,321 sites / 521 applications; FY2022 51,931 / 5,549 / 1,380 / 609; and FY2024 66,485 / 7,552 / 1,805 / 827.
- Transform path: era recognition and alias-resolved projected reads feed the common Georgia/status/join/aggregate path (`transform.py:457-1067`, `transform.py:2268-2335`).
- Gold: each corresponding state row equals the projected-bronze recomputation exactly.
- Result: MATCH

## Notes

- Exact repeated listings are intentionally retained because the source cannot distinguish a duplicate entry from a second identical building; the manifest measures their maximum effect and the contract discloses it.
- County assignment remains less certain for ZIP-recovered sites, especially straddling ZIPs (the minimum dominant share is 43.92% in FY2026). This is not hidden: the transform never hand-maps an unusable ZIP, records all recovery/override counts, keeps unplaceable sites at state grain, and the contract gives the method and limitation.
- No prior Claude, Codex, or Kimi review was read before this report was written.
