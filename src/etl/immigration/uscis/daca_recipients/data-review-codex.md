# Data Review: daca_recipients

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 1.1.0 output faithfully preserves the 34-row Georgia series, adds a source-backed non-grain `as_of_date` to every row, and passes the fresh contract-driven validation with no accuracy defects found.

## Summary

- Review date: 2026-09-26
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 50 bronze checksums match the profile, no unanalyzed bronze files exist, the manifest was generated at 2026-09-26T04:16:16.552955+00:00, and the passing validation report is newer at 2026-09-26T04:17:38.068857+00:00.
- Change focus: contract 1.1.0 adds `as_of_date` while retaining the 1.0.0 natural grain and prior measure series. The field is complete, typed as `date`, derived directly from each report heading, and pinned to the expected release calendar by two new quality checks.
- Regression check: compared with the committed 1.0.0 transform, `EXPECTED_SERIES`, `EXPECTED_GAPS`, `FISCAL_QUARTER_BY_MONTH`, `GEORGIA_SHARE_BOUNDS`, `METRIC_COLUMNS`, `NATURAL_KEYS`, and `STATE_KEYS` are byte-equivalent at the Python AST level. Because the transform still asserts every Georgia count and national total against that unchanged series before export, all 34 pre-existing `(year, quarter, county_fips, num_active_recipients)` rows and values are unchanged.

## Files Reviewed

- Transform: `src/etl/immigration/uscis/daca_recipients/transform.py`
- Contract: `contracts/immigration/daca_recipients.odcs.yaml`
- Bronze files: all 50 inventoried inputs (29 PDF, 10 CSV, 11 XLSX); direct source spot checks covered each of the five parser eras plus an expiration-only negative/disposition case.
- Gold files: ten `states.parquet` files under `data/gold/immigration/daca_recipients/year=2017` through `year=2026` (34 rows total).
- Manifest: `data/gold/immigration/daca_recipients/_transform_manifest.json`
- Validation report: `data/gold/immigration/daca_recipients/_validation.json`
- Supporting docs: `data/bronze/immigration/uscis/daca_recipients/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the immigration domain instructions, and the data-cleaning standards/checklist.

## Contract Verification

- Schema/parquet column match: PASS — contract and every parquet file have `year`, `quarter`, `county_fips`, `as_of_date`, `num_active_recipients` in that order; physical types are Int32, string, string, date, Int64.
- Column roles and grain: PASS — primary key remains (`year`, `quarter`, `county_fips`); `as_of_date` is required but has no primary-key marker because `exclude_from_grain=True` is authored in `contract_columns()`.
- Metric units and derived quality checks: PASS — `num_active_recipients` remains the sole key metric with `unit: count`; its non-negative check and the topic's rounding/calendar checks pass.
- Categorical enums: PASS — `quarter` has exactly `q1`–`q4`; manifest values and gold distinct values agree, with `unmapped_count: 0`.
- Detail levels and layout metadata: PASS — state-only data, `states` default detail, year partitioning, and the local/S3 path templates agree with the ten files.
- Foreign-key descriptors: PASS — `county_fips` points to the global counties dimension and is structurally NULL for every statewide row.
- Schema hash/version consistency: PASS — the additive column is reflected by version 1.1.0 and schema hash `224ea3d8d0d0187f3cd2b8dc1a7eee55e12fd97627a48dcf516fee492d20a97e` (independently recomputed from the properties and unchanged grain); no existing column was renamed, retyped, or removed.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-09-26T04:17:38.068857+00:00 is newer than the manifest; `passed: true`, 20 passes, 0 failures, 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, grain uniqueness, all nine quality SQL checks, foreign keys, vocabulary, geography nulling, and disclosure checks pass.
- Validator warnings explained: N/A — there are no warnings and no metric NULLs.
- §15b quality-check coverage (cross-column invariants authored): PASS — release-grid coverage, known gaps, statewide geography, rounding, fiscal-quarter/date consistency, and exact `(year, quarter) -> as_of_date` release mapping are enforced. The two new date checks reject NULL, mis-quartering, superseded dates, unpublished dates, and extra quarter/date rows.

## Manifest Verification

- Files processed coverage: PASS — all 50 current bronze data files appear in `files_processed` and `notes.file_accounting`; checksum verification reports no stale or unanalyzed files. Each file is published, superseded, cross-check-only, or skipped as a national expiration-only table with no Georgia State table.
- Categorical and recode coverage: PASS — month-to-fiscal-quarter mapping covers every observed month and has zero unmapped values.
- Row-count reconciliation: PASS — 40 preferred/cross-checked snapshot readings become 34 gold rows after three companion readings and three earlier same-quarter snapshots are explicitly removed; all 34 rows match both the expected-series projection and the manifest snapshot ledger exactly, and per-year manifest totals equal the parquet counts.
- Metric stats sanity: PASS — all 34 counts are non-null, non-negative, multiples of ten, and within the source-backed 14,070–22,180 range; yearly manifest statistics match gold.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the manifest gives all 50 inputs an explicit role and records the source file, era, release date, Georgia count, and national-total parse check for each published snapshot.
- Filter accounting: PASS — six readings are explicitly removed: three agreeing PDF companions in favor of CSV and three earlier snapshots superseded by later snapshots in the same fiscal quarter. National-only expiration files are classified before snapshot-row accounting and documented individually.
- Join accounting: N/A — the transform performs no joins or lookup merges.
- Deduplication accounting: PASS — the three genuine same-quarter releases are explicitly resolved by latest `as_of_date`; the later generic deduplication uses the same date ordinal and is a no-op after the collision guard.
- Aggregation/unpivot accounting: N/A — no bronze rows are aggregated or unpivoted into the metric; one Georgia State-table count is selected per retained snapshot.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksum gate, manifest/gold row counts, and validator chronology all agree.
- Contract freshness: PASS — 1.1.0 contract matches current parquet and current transform declarations; there is no `_metadata.json` dependency.
- Year coverage: PASS — FY2017–FY2026 has exactly the 34 published fiscal-quarter cells; FY2018 q1 and FY2023 q3 remain absent as documented and enforced.
- Row preservation: PASS — 34 retained source snapshots produce 34 gold rows; no unexplained loss, multiplication, or fabricated quarter exists. The unchanged expected-series and key constants provide a direct regression check that the four pre-existing exported columns retain the 1.0.0 values.
- Column coverage: PASS — `year`, `quarter`, `county_fips`, and `num_active_recipients` retain their prior meanings; new `as_of_date` traces to the parsed `As of` heading and is carried unchanged through `build_gold()`.
- Recode accuracy: PASS — fiscal year and quarter are correctly computed from the source date, including October–December mapping to q1 of the next federal fiscal year.
- Asian-family demographic recodes (§5b): N/A — no demographic breakdown is published in this fact table.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic rows.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — the domain order is `year`, `quarter`, `county_fips`, then non-grain snapshot attribute `as_of_date`, then the metric; validator confirms the expected prefix.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — exported parquet contains none of them.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — `num_active_recipients` is the canonical count-style name for this event.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor academic subject exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one observation per fiscal-quarter row and one metric column.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — the only FK, `county_fips`, is intentionally NULL at state grain; validator reports no populated unresolved keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain excludes the functionally dependent date; `quarter` is the breakdown; the sole FK descriptor and key metric are coherent.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — correct types, statewide geography nulling, source suppression semantics, exact count lineage, year partitioning, and one-measure-family scope all conform.

## Spot Checks

### Check 1

- Bronze: `DACA_Population_Data_Mar_31_2018.pdf`, State or Territory of Residence section, `As of March 31, 2018`: Grand Total 693,850 and Georgia 21,880. The earlier Country of Birth section separately has Georgia 10, confirming why table scoping matters.
- Transform path: `state_sections()`/`scan_text()` -> `as_of_date()` -> `cast_readings()` -> `build_gold()`.
- Gold: FY2018 q2, `county_fips=NULL`, `as_of_date=2018-03-31`, `num_active_recipients=21880`.
- Result: MATCH

### Check 2

- Bronze: `Active_DACA_Recipients_Sept_FY22_qtr4.pdf`, State table headed `As of September 30, 2022`: TOTAL 589,660 and Georgia 19,310 (while the preceding Country of Birth Georgia cell is `D`).
- Transform path: era-4 paired-column `scan_text()` -> exact expected-series assertion -> fiscal mapping -> `build_gold()`.
- Gold: FY2022 q4, `county_fips=NULL`, `as_of_date=2022-09-30`, `num_active_recipients=19310`.
- Result: MATCH

### Check 3

- Bronze: `active_daca_recipients_fy2026_q3_v1.xlsx`, `Demographics_FY26_State`, heading `As of June 30, 2026`: Total 436,350 and Georgia 14,070.
- Transform path: `xlsx_sheet_grid()`/`scan_grid()` -> exact expected-series assertion -> `cast_readings()` -> `build_gold()`.
- Gold: FY2026 q3, `county_fips=NULL`, `as_of_date=2026-06-30`, `num_active_recipients=14070`.
- Result: MATCH

### Check 4

- Bronze: `DACA_Population_Data_Jan_31_2018.pdf` reports Georgia 21,410 as of 2018-01-31; `DACA_Population_Data_Mar_31_2018.pdf` reports Georgia 21,880 as of 2018-03-31. Both fall in FY2018 q2.
- Transform path: `drop_superseded_snapshots()` explicitly keeps the later date, logs one filtered reading, and `deduplicate_by_levels(..., sort_col="as_of_ordinal")` is a no-op safety net.
- Gold: exactly one FY2018 q2 row, dated 2018-03-31 with 21,880; no 2018-01-31 row.
- Result: MATCH

### Check 5

- Bronze: `2_Approximate_Active_DACA_Recipients_Demographics_-_Feb_28_2019.pdf`, era 2 State table, `As of February 28, 2019`: Grand Total 673,340 and Georgia 21,480; the Country of Birth table separately has Georgia 10.
- Transform path: split-release classification -> State-scoped `scan_text()` -> `as_of_date()` -> later-snapshot selection for FY2019 q2.
- Gold: FY2019 q2, `county_fips=NULL`, `as_of_date=2019-02-28`, `num_active_recipients=21480`; the earlier 2019-01-31 value is explicitly superseded.
- Result: MATCH

### Check 6

- Bronze: `DACA_Population_Receipts_since_Injunction_Sep_30_2019.pdf`, era 3, begins with application and renewal tables but later has the Active DACA State table `As of September 30, 2019`: Grand Total 652,880 and Georgia 20,900.
- Transform path: State-heading section isolation skips the preceding I-821D application tables -> `scan_text()` -> exact series assertion.
- Gold: FY2019 q4, `county_fips=NULL`, `as_of_date=2019-09-30`, `num_active_recipients=20900`.
- Result: MATCH

### Check 7

- Bronze: `1_Approximate_Active_DACA_Recipients_-_Feb_28_2019.pdf` contains the expiration-month table and `Number with Renewal Pending` (Grand Total 673,340 / 38,710) but no State or Territory table and no Georgia State row.
- Transform path: `transform_file()` recognizes the expiration-only signature, records the file as skipped, and emits no reading.
- Gold: no application metric or duplicate FY2019 q2 row is emitted; the retained row is the Georgia population count from the Demographics companion.
- Result: MATCH

## Notes

- The review followed the requested bounded approach: all inventories/checksums and gold rows were reconciled, while raw-document inspection sampled every schema era rather than re-parsing all 8.9 MB independently.
- No collapsed-row formula exists to recompute: retained observations are direct source counts. The only many-to-one case is the documented latest-snapshot selection in three quarters, checked above.
- A post-draft comparison with the committed prior Codex report confirms that its sole 1.0.0 finding — missing contract enforcement of exact quarter coverage — is resolved by the new `quarter_coverage_matches_releases` SQL check; that comparison did not drive this review's findings.
- Repository changes outside this report pre-existed this audit and were not modified.
