# Data Review: h2a_certifications

## Verdict

**Status**: PASS
**Must-fix count**: 0
Summary: Contract 1.1.0 and the current gold faithfully preserve the seven DOL disclosure workbooks' Georgia application counts, requested/certified positions, categoricals, geography disposition, and the new `num_workers_needed` field, including its source-backed FY2020 NULL propagation.

## Summary

- Review date: 2026-09-26
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 51 profiled source/support artifacts match the SHA-256 inventory; the seven processed workbooks match the manifest inventory; manifest `2026-09-26T03:20:09.080181+00:00`, contract 1.1.0 emitted with that run, and passing validation `2026-09-26T03:55:05.895980+00:00` is newer than the manifest.

## Files Reviewed

- Transform: `src/etl/immigration/dol_oflc/h2a_certifications/transform.py`
- Contract: `contracts/immigration/h2a_certifications.odcs.yaml`
- Bronze files: all 49 DOL files plus `census_geocoder_worksites.csv` and `tl_2020_13_county20.zip` were inventoried/checksummed; projected Georgia-row reads directly inspected FY2020, FY2021, FY2023, FY2024, and FY2026 Q3 main disclosure workbooks, covering all five schema eras; the remaining processed workbooks were reconciled through manifest file/header profiles and hard-pinned transform totals.
- Gold files: 14 Parquet files — `states.parquet` and `counties.parquet` for each FY2020-FY2026 partition.
- Manifest: `data/gold/immigration/h2a_certifications/_transform_manifest.json`
- Validation report: `data/gold/immigration/h2a_certifications/_validation.json`
- Supporting docs: `data/bronze/immigration/dol_oflc/h2a_certifications/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the data-cleaning standards/checklist, and `src/etl/immigration/CLAUDE.md`.

## Contract Verification

- Schema/parquet column match: PASS — all 14 files have the contract's exact nine-column order: `year`, `county_fips`, the three categoricals, then four metrics; validator `contract_parquet_schema` passed.
- Column roles and grain: PASS — `year` + nullable aggregate `county_fips` + `case_status` + `soc_occupation` + `labor_contractor` is the natural grain; a lazy full-gold key scan found 0 duplicate tuples.
- Metric units and derived quality checks: PASS — all four metrics are `Int64`/`unit: count`; `num_positions_certified` is the sole key metric. The generated non-negative checks and authored total, grid, partition, NULL-propagation, and hierarchy checks are coherent.
- Categorical enums: PASS — contract enums exactly match actual gold and manifest output: case status 5 values including `all`, occupation 7 including `all`, and labor-contractor 4 including `all`; every manifest `unmapped_count` is 0.
- Detail levels and layout metadata: PASS — `states`/`counties`, default `states`, year partitioning, FY2020-FY2026 range, and `immigration/h2a_certifications/year={year}/{detail}.parquet` match disk.
- Foreign-key descriptors: PASS — nullable `county_fips` targets the global counties dimension; validation resolved all 159 populated keys.
- Schema hash/version consistency: PASS — additive `num_workers_needed` is version 1.1.0; emitted schema hash is `0463d8e6603d2a1e3420f590e88664facaceb24aed575379f49c0feea3ea9ed4` and the current Parquet schema validates against it.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-09-26T03:55:05.895980+00:00` is newer than manifest generation `2026-09-26T03:20:09.080181+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 validator groups passed, including all 26 contract SQL checks, with 0 failures.
- Validator warnings explained: N/A — validation reports 0 warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover complete 140-state/159-county yearly grids, county/state reconciliation, all three categorical partitions, all four metrics, `num_workers_needed` NULL propagation, state totals, and required count relationships.

## Manifest Verification

- Files processed coverage: PASS — exactly the seven main FY2020-FY2026 Q3 disclosure workbooks are processed once; Addendum B workbooks are explicitly non-additive or a separate housing family, while record layouts/statistics PDFs are documented audit references.
- Categorical and recode coverage: PASS — actual sampled raw statuses, Y/N/blank contractor flags, and SOC values agree with the exhaustive manifest inventories and strict maps; all unmapped counts are 0.
- Row-count reconciliation: PASS — 138,151 national workbook rows minus 133,358 non-Georgia rows and 6 duplicate-case rows (all outside Georgia) leaves 4,787 Georgia applications. Aggregation plus complete grids yields exactly 299 rows/year (140 state + 159 county), 2,093 total, matching Parquet.
- Metric stats sanity: PASS — counts are non-negative; annual headline maxima equal the Georgia totals. `num_workers_needed` has 30 NULL gold cells, all in FY2020 and all nonempty; every later year's 299 rows is non-NULL.

## Row and Join Accounting

- Bronze file/year disposition: PASS — each current source artifact matches the profile checksum. The seven main workbooks feed this topic; 14 Addendum B workbooks, 21 record-layout PDFs, and 7 selected-statistics PDFs have explicit non-row-input dispositions.
- Filter accounting: PASS — the exact `WORKSITE_STATE = 'GA'` filter removes 133,358 rows; a guard rejects padded/spelled-out Georgia variants. All 4,787 retained Georgia rows are accounted for by year (417, 563, 614, 723, 851, 867, 752).
- Join accounting: PASS — county placement preserves application cardinality. The manifest accounts for 98 address-based county replacements, 58 address-filled blanks, 14 certain ZIP/city overrides, and 73 FY2025 ZIP recoveries; one FY2025 application remains state-only. State totals are invariant, county totals differ only by that pinned 99-certified/99-requested/1-application gap, and validator FK checks pass.
- Deduplication accounting: PASS — six source duplicate-case rows (four FY2020, two FY2021) are deterministically reduced to the latest determination and proven outside Georgia; the post-grid natural-key collision guard and direct gold scan both find no duplicate grain.
- Aggregation/unpivot accounting: PASS — no unpivot occurs. Each year's 4,787 total Georgia application rows collapse into a state categorical cube and county totals, then expand to a documented complete grid. Direct bronze-to-gold annual recomputation matches applications/certified/requested for sampled eras and the manifest pins for all seven.

## Reconciliation Checks

- Artifact freshness: PASS — profiled checksums and current inventory agree; no current bronze file is unanalyzed.
- Contract freshness: PASS — current transform emits contract 1.1.0 after export and before validation; no `_metadata.json` dependency.
- Year coverage: PASS — exactly FY2020-FY2026, with FY2026 Q3 explicitly identified as partial through 2026-06-30.
- Row preservation: PASS — all Georgia applications are preserved at state grain; the only county omission is the documented unplaceable FY2025 application, retained in state totals.
- Column coverage: PASS — every retained fact key, categorical, and metric has forward/reverse lineage. Wages and housing are intentionally separate measure-family topics; identifiers, names, and free text are correctly excluded.
- Recode accuracy: PASS — status prefix/expiry folding, SOC normalization/top-five grouping, contractor Y/N/blank mapping, and county-name normalization agree with bronze values and gold enums.
- Asian-family demographic recodes (§5b): N/A — no demographic column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `county_fips`, three categoricals, four metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — `detail_level` is used only before export; no identifier, address, employer/contact, name, or source-only field is in Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable count names use `num_*`; education-only clauses do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither column exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one row per natural grain; no wide categorical columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — the applicable `county_fips` FK resolves for all 159 keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract roles/enums expose the intended independent filters, key metric, total rows, and county join.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — fiscal-year semantics, partial-year caveat, suppression/zero semantics, data types, geography nulling, disclosure-control exemption, and one-measure-family rule are explicit and consistent.

## Spot Checks

### Check 1

- Bronze: `H-2A_Disclosure_Data_FY2020.xlsx`, 417 Georgia rows; direct projected read gives certified 27,614 and requested 29,442.
- Transform path: exact Georgia filter and numeric parsing (`transform.py:623-850`), followed by state aggregation (`transform.py:1303-1314`).
- Gold: FY2020 state `all/all/all` is 417 applications, 27,614 certified, 29,442 requested.
- Result: MATCH

### Check 2

- Bronze: FY2020 has exactly 18 Georgia rows with `TOTAL_WORKERS_NEEDED` blank, and exactly the same 18 have `H2A_LABOR_CONTRACTOR` blank; reported rows sum to 30,009. Examples include denied case `H-300-19275-044804` (65 requested) and certified case `H-300-19266-085879` (99 requested/certified).
- Transform path: strict parse and same-row assertion (`transform.py:784-829`), aggregate NULL-on-any-blank (`transform.py:501-513`), empty-cell zero rule (`transform.py:1289-1300`).
- Gold: FY2020 statewide `all/all/all` has `num_workers_needed = NULL`; 30 gold cells are NULL, all FY2020 and all with `num_applications > 0`; later years have no NULLs.
- Result: MATCH

### Check 3

- Bronze: FY2021 direct projected Georgia read gives 563 applications, 35,205 certified, 37,336 requested, and 40,795 workers needed, with no needed/contractor blanks.
- Transform path: the same strict reader/filter/metric pipeline and complete state grid.
- Gold: FY2021 state `all/all/all` has exactly 563 / 35,205 / 37,336 / 40,795.
- Result: MATCH

### Check 4

- Bronze: FY2023 direct projected Georgia read gives 723 applications, 37,536 certified, 40,180 requested, and 45,228 workers needed; raw expired and partial-expired statuses are present.
- Transform path: expiry suffixes fold into `certified`/`partially_certified`, then counts aggregate (`transform.py:875-890`, `transform.py:1303-1314`).
- Gold: FY2023 state total is 723 / 37,536 / 40,180 / 45,228; manifest records all six observed raw status strings and 0 unmapped rows.
- Result: MATCH

### Check 5

- Bronze: FY2024 direct projected Georgia read gives 851 applications, 43,436 certified, 45,320 requested, and 48,544 workers needed, with no needed/contractor blanks.
- Transform path: the era-4 header guard and the common strict reader/filter/metric pipeline (`transform.py:530-850`).
- Gold: FY2024 state `all/all/all` has exactly 851 / 43,436 / 45,320 / 48,544.
- Result: MATCH

### Check 6

- Bronze: `H-2A_Disclosure_Data_FY2026_Q3.xlsx` direct projected Georgia read gives 752 applications, 39,586 certified, 40,618 requested, and 43,451 workers needed; e.g. case `H-300-25223-234418` has expired certification, SOC `45-1011.00`, contractor Y, and 4/4/4 needed/requested/certified.
- Transform path: current-era header guard, status/SOC/contractor recodes, and state aggregation (`transform.py:530-749`, `transform.py:875-965`, `transform.py:1303-1314`).
- Gold: FY2026 `all/all/all` matches 752 / 39,586 / 40,618 / 43,451; the source case contributes to `certified` / `other` / `yes` as specified.
- Result: MATCH

### Check 7

- Bronze: the 138,151 workbook rows include 133,358 whose first worksite state is not `GA`; the six duplicate-case drops are also outside Georgia.
- Transform path: deterministic within-file duplicate resolution then exact first-worksite Georgia filter (`transform.py:538-709`).
- Gold: state totals reproduce DOL's Georgia selected-statistics totals exactly for all seven years, so excluded non-Georgia and superseded duplicate rows do not leak into Georgia gold.
- Result: MATCH

## Notes

- The audit used projected workbook reads and applied the Georgia predicate immediately; no check opened more than two workbooks. Gold reconciliation used lazy Parquet scans with column projection and predicates pushed into the scan.
- `bronze-data-structure.md` still describes a possible derived `share_certified`; the transform explicitly and coherently publishes its two source counts instead, so consumers can derive the ratio without adding a second headline metric. This is not bronze-data loss.
