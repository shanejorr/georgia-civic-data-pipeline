# Data Review: h2b_certifications

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Current contract 1.1.0, manifest, validator output, bronze workbooks, and gold parquet reconcile; the new `nature_of_need` categorical, pinned SOC ranking, and `(Returned)` handling are accurate, with no required transform fixes.

## Summary

- Review date: 2026-09-26
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 37 checksummed bronze artifacts match `bronze-data-structure.md`, there are no unanalyzed files, the transform predates the 2026-09-26T03:48:39Z manifest, the 1.1.0 contract was emitted with that gold run, and the passing 2026-09-26T03:54:25Z validation is newer than the manifest.
- Outcome: Seven annual disclosure workbooks contribute 101,403 national application rows. The exact Georgia filter removes 99,481 non-Georgia rows and retains 1,922 Georgia applications. Those applications become a complete 7-year grid of 8,463 gold rows: 1,050 state cells and 159 county cells per year.

## Files Reviewed

- Transform: `src/etl/immigration/dol_oflc/h2b_certifications/transform.py`
- Contract: `contracts/immigration/h2b_certifications.odcs.yaml`
- Bronze files: all seven main disclosure workbooks, FY2020 through FY2026 Q3, represented in the manifest; direct projected reads of `H2B_Disclosure_Data_FY2020.xlsx` and `H-2B_Disclosure_Data_FY2026_Q3.xlsx`; inventory and checksums for the seven Appendix A workbooks, 14 record-layout PDFs, seven selected-statistics PDFs, `census_geocoder_worksites.csv`, and `tl_2020_13_county20.zip`
- Gold files: 14 parquet files under `data/gold/immigration/h2b_certifications/year=2020` through `year=2026` (`states.parquet` and `counties.parquet` in each partition)
- Manifest: `data/gold/immigration/h2b_certifications/_transform_manifest.json`
- Validation report: `data/gold/immigration/h2b_certifications/_validation.json`
- Supporting docs: `data/bronze/immigration/dol_oflc/h2b_certifications/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, data-cleaning and pipeline skill instructions, and `src/etl/immigration/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — contract and lazy parquet scan have the same ordered columns: `year`, `county_fips`, `case_status`, `soc_occupation`, `cap_status`, `nature_of_need`, `num_positions_certified`, `num_positions_requested`, `num_applications`.
- Column roles and grain: PASS — `year` + nullable higher-grain `county_fips` + the four categoricals is the actual unique natural grain; the three remaining columns are count metrics. No duplicate grain group exists across 8,463 rows.
- Metric units and derived quality checks: PASS — all three metrics are `unit: count`; their non-negative checks pass, and 16 authored topic checks cover source totals, county reconciliation, complete grids, categorical partitions, era restrictions, metric relationships, and the SOC pin (24 contract SQL checks total after emitted checks).
- Categorical enums: PASS — contract enums equal the declared grids and actual gold: case status (6 including `all`), SOC occupation (7), cap status (5), and nature of need (5). Manifest `unmapped_count` is zero for every categorical.
- Detail levels and layout metadata: PASS — `states` and `counties`, default `states`, `year` partitions, `immigration/h2b_certifications/year={year}/{detail}.parquet`, and 2020-2026 coverage match disk.
- Foreign-key descriptors: PASS — `county_fips` targets the global counties dimension; validator resolved all 159 observed county keys.
- Schema hash/version consistency: PASS — transform and contract both declare 1.1.0 for the additive `nature_of_need` field; contract schema hash `216345ac14729403ae6ab11d8e2adff7c22df3df2836dcf0602f9d6b369ee90e` covers the current nine-column grain/schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `generated_at` is 2026-09-26T03:48:39.074096Z; validation timestamp is 2026-09-26T03:54:25.101587Z; `passed: true`, 22 pass, 0 fail, 0 warning.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, natural-grain uniqueness, all 24 quality SQL checks, county FK resolution, geography nulling, and canonical vocabulary pass.
- Validator warnings explained: N/A — no warnings were emitted.
- §15b quality-check coverage (cross-column invariants authored): PASS — source totals and county gaps are pinned; every categorical partition must sum to `all` for all three metrics; complete grids and non-null metrics are enforced; certified positions cannot exceed requested positions; outcome/count relationships and the FY2024 cap-status break are enforced; named SOC totals are pinned.

## Manifest Verification

- Files processed coverage: PASS — the manifest names exactly one main workbook for each FY2020-FY2026 era with declared/read row counts of 9,401, 9,798, 14,401, 15,501, 17,674, 17,553, and 17,075. Appendix A is explicitly non-additive and excluded; the PDFs are layout/statistics references. The checksummed geocoder CSV and TIGER archive are consumed by the guarded county-placement path.
- Categorical and recode coverage: PASS — all observed raw case statuses, cap descriptors, 136 SOC-code spellings, and the four nature-of-need values have explicit dispositions; every mapping has `unmapped_count: 0`. `NATURE_OF_TEMPORARY_NEED` maps strictly from `One-Time Occurrence`, `Seasonal`, `Peakload`, and `Intermittent`; blank or unseen Georgia values hard-fail.
- Row-count reconciliation: PASS — 101,403 national rows minus 99,481 explicitly logged non-Georgia rows equals 1,922 Georgia applications. Aggregation plus the intentional complete-grid expansion yields 8,463 gold rows (1,209 per year). Actual parquet counts match the manifest exactly.
- Metric stats sanity: PASS — all 8,463 cells have non-null, non-negative integer metrics. Annual state maxima equal the pinned Georgia totals; no scale, range, or null-rate anomaly appears.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all seven main files are read once with projected columns; FY2020-FY2023 use era 1, FY2024 era 2, FY2025 era 3, and FY2026 Q3 era 4. Every other checksummed artifact is either a code/geography input or explicitly documented as a non-additive/reference exclusion.
- Filter accounting: PASS — `WORKSITE_STATE == 'GA'` is applied before county mapping. Removed rows are recorded by year (9,241; 9,626; 14,102; 15,206; 17,336; 17,223; 16,747), totaling 99,481. The transform rejects padded/spelled Georgia variants rather than silently dropping them.
- Join accounting: PASS — county-name mapping raises on every unmatched non-null Georgia county; geocoder input enforces unique `address_key` and fails on missing Georgia addresses; ZIP lookup is one row per ZIP; other geography lookup sides are unique on their join keys. Pinned address/ZIP reclassification counts and exact state/county reconciliation demonstrate no join loss or multiplication.
- Deduplication accounting: PASS — every workbook asserts unique `CASE_NUMBER`; no Georgia case appears in multiple years. `assert_no_natural_key_collisions` runs before gold deduplication, and the actual parquet has zero duplicate grain groups; gold dedup therefore removes no legitimate observation.
- Aggregation/unpivot accounting: PASS — there is no unpivot. The 1,922 application rows are collapsed into marginal state cubes and annual county totals, then zero-filled onto a declared grid. Each year has exactly 1,050 state rows (6 x 7 x 5 x 5) and 159 county rows. The four categorical partition checks prove that each application's contribution recombines to the `all` cells without duplication.

## Reconciliation Checks

- Artifact freshness: PASS — `check_bronze_freshness.py immigration dol_oflc h2b_certifications` reports all 37 checksums matching and no unanalyzed files; manifest, gold, contract, and validation form one current run.
- Contract freshness: PASS — contract 1.1.0 matches current transform declarations and current parquet; no `_metadata.json` dependency exists.
- Year coverage: PASS — contiguous FY2020-FY2026 partitions; FY2026 is correctly disclosed as partial through Q3.
- Row preservation: PASS — every retained Georgia application contributes once to the state totals and, except two documented unplaceable FY2022 denied applications, once to a county total. The only county gap is exactly 2 applications / 6 requested / 0 certified in FY2022.
- Column coverage: PASS — every gold key, categorical, and metric traces to a source column, filename fiscal year, or declared grid constant. Employer/person/contact/wage fields do not enter this fact table; wages are correctly routed to the sibling measure-family topic.
- Recode accuracy: PASS — case status, cap status, nature of need, SOC grouping, and county placement agree with source semantics and manifest evidence. The two exceptional raw SOC codes (`4 7-2061.00`, `23`) have explicit `other` dispositions.
- Asian-family demographic recodes (§5b): N/A — no demographic field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual parquet order is year, county FK, four categoricals, then three metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in parquet; address, case number, employer identity, labels, and `detail_level` are absent.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — count metrics use `num_` names and no conflicting canonical family applies.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or academic subject field.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — year and all breakdowns are row keys; no wide year/category metric columns exist.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 159 non-null county FIPS keys resolve in the counties dimension.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — each categorical is independently filterable, `county_fips` has the correct FK descriptor, `num_positions_certified` is the sole key metric, and totals are explicitly represented by `all`.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs/types, federal-fiscal-year semantics, real-zero policy, complete grids, partial-year disclosure, one-measure-family scope, manifest coverage, and final validation conform.

## Spot Checks

### Check 1 — earliest-era nature-of-need aggregation

- Bronze: projected read of `H2B_Disclosure_Data_FY2020.xlsx`, filtered immediately to `WORKSITE_STATE = 'GA'`, has 160 applications. Raw need values recompute to One-Time Occurrence 3 applications / 1 certified / 277 requested; Peakload 101 / 1,844 / 2,065; Seasonal 56 / 2,113 / 2,253; no blank need value.
- Transform path: `map_nature_of_need()` at `transform.py:1025-1046`, then `cube_aggregate()` via `build_state_rows()` at `transform.py:1528-1539`.
- Gold: FY2020 state rows with the other three categoricals at `all` contain `one_time_occurrence` 3 applications / 1 certified, `peakload` 101 / 1,844, `seasonal` 56 / 2,113, `intermittent` 0 / 0, and `all` 160 / 3,958.
- Result: MATCH

### Check 2 — latest-era nature-of-need aggregation

- Bronze: projected read of `H-2B_Disclosure_Data_FY2026_Q3.xlsx`, filtered immediately to Georgia, has 328 applications. Raw need values recompute to Intermittent 2 applications / 0 certified / 11 requested; One-Time Occurrence 4 / 0 / 70; Peakload 254 / 3,870 / 5,381; Seasonal 68 / 2,123 / 2,716; no blank need value.
- Transform path: strict map at `transform.py:1025-1046`; full grid and zero fill at `transform.py:1528-1539`.
- Gold: corresponding FY2026 state rows contain 2 / 0, 4 / 0, 254 / 3,870, and 68 / 2,123, with the `all` row 328 applications / 5,993 certified.
- Result: MATCH

### Check 3 — `(Returned)` status fold and corrected meaning

- Bronze: FY2020 has 125 ordinary Certification plus 14 Certification `(Returned)` rows, so the base certified bucket has 139 applications; returned rows contribute 399 of its 3,949 certified positions. FY2026 has 196 ordinary plus 35 returned Certifications (231 certified applications) and 4 ordinary plus 2 returned Partial Certifications (6 partial applications); all returned rows remain counted as DOL certifications.
- Transform path: `CASE_STATUS_MAP` and `_case_status_key()` at `transform.py:451-475` and `709-716`; disclosure prose at `transform.py:2121-2142` states that the employer returned the certification unused and may re-file, so these are certifications but not evidence that workers arrived.
- Gold: FY2020 `certified` is 139 applications / 3,949 positions; FY2026 `certified` is 231 / 5,894 and `partially_certified` is 6 / 99. Contract limitations carry the corrected unused-return gloss and warn of possible repeated job slots.
- Result: MATCH

### Check 4 — pinned SOC ranking

- Bronze: the manifest's transform-time Georgia SOC aggregation pins the top six at 37-3011 19,595; 45-4011 4,671; 51-3022 1,504; 37-2012 1,099; 53-7064 969; and sixth-place 47-4051 963. The fifth/sixth margin is six positions; any source drift hard-fails.
- Transform path: `map_soc_occupation()` / `_record_soc_distribution()` at `transform.py:933-1023`, plus contract check `_soc_ranking_check()` at `transform.py:1887-1921`.
- Gold: a lazy scan of state rows with all other categoricals fixed to `all` reproduces the five named totals in exactly that order; the passing contract SQL independently enforces them.
- Result: MATCH

### Check 5 — intentional non-Georgia disposition

- Bronze: FY2020 contains 9,401 rows; 9,241 are outside Georgia (for example case `H-400-20003-231018`, worksite state `MA`) and 160 are Georgia. FY2026 Q3 contains 17,075 rows; 16,747 are outside Georgia (for example case `H-400-25259-310582`, state `PA`) and 328 are Georgia.
- Transform path: `_filter_georgia()` at `transform.py:779-817`, before county joins or aggregation.
- Gold: FY2020 and FY2026 total state cells report 160 and 328 applications respectively; manifest filter counts match the direct workbook calculation.
- Result: MATCH

## Notes

- Workbook evidence was intentionally bounded: each direct check read only the earliest and latest workbooks, projected only the needed columns, and applied the Georgia filter immediately. Cross-year accounting relies on the transform's hard source assertions, the current manifest, and contract quality checks.
- Gold checks used lazy parquet scans with column selection and year/state/category filters applied before collection.
- No prior `data-review-claude.md` or prior `data-review-codex.md` content was read before this report was written.
