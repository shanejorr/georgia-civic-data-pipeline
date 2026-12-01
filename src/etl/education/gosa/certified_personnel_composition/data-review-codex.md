# Data Review: certified_personnel_composition

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh and all earlier years reconcile exactly from the shared bronze headcount rows to gold; no transformation defect was found.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first
- Scope: shared bronze → shared reader and topic transform → contract → validator → gold accuracy
- Artifact freshness: FRESH — all 15 current CSV checksums match the bronze profile; the manifest includes 2025; validation at `2026-10-25T00:52:19.250746+00:00` follows manifest generation at `2026-10-25T00:52:19.073013+00:00`. The current transform and shared reader predate those artifacts.

## Files Reviewed

- Transform: `src/etl/education/gosa/certified_personnel_composition/transform.py`
- Shared reader: `src/etl/education/gosa/_certified_personnel_shared.py`
- Contract: `contracts/education/certified_personnel_composition.odcs.yaml`
- Bronze files: all 15 `data/bronze/education/gosa/certified_personnel/certified_personnel_2011.csv` through `certified_personnel_2025.csv`; direct row reconciliation performed for each file
- Gold files: all 45 `data/gold/education/certified_personnel_composition/year=2011` through `year=2025` detail-level Parquet files
- Manifest: `data/gold/education/certified_personnel_composition/_transform_manifest.json`
- Validation report: `data/gold/education/certified_personnel_composition/_validation.json`
- Supporting docs: shared bronze profile, contract creation guide, Codex review contract, education ETL conventions, and data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — each of 45 files has the contract order `year, district_code, school_code, employee_type, staff_attribute_category, staff_attribute, num_staff`; types are Int32, Utf8, Utf8, Utf8, Utf8, Utf8, Int64.
- Column roles and grain: PASS — year, two geography FKs, three categoricals, and one count metric; natural key includes all six nonmetric columns. Gold has no duplicate key among 2,108,578 rows.
- Metric units and derived quality checks: PASS — `num_staff` is an integral, nonnegative `count`, the sole key metric; count range and 13 other SQL checks are in the emitted contract. The 2025 headcount source has no nonnumeric or fractional values.
- Categorical enums: PASS — three employee types, five attribute axes, and 17 attribute values agree across source distincts, explicit maps, manifest, gold, and contract. All manifest `unmapped_count` values are zero.
- Detail levels and layout metadata: PASS — 15 years × schools/districts/states, `year` partition, schools default, 2025 latest year, and matching path template. State and district rows have the required null geography keys.
- Foreign-key descriptors: PASS — district joins on `district_code`; school joins on composite `(district_code, school_code)`. For 2025, the 233 nonnull district keys and 2,791 school pairs all resolve; dimension lookup keys are unique.
- Schema hash/version consistency: PASS — emitted `schema_hash` is `67f87ed56ccdb8c85a96fa881bb5572287a273f2d73b9d43c15d3fee280ab9aa`, version remains `1.0.0`, and contract `year_range`/`available_years` include 2025. Adding a year changes coverage, not the schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp follows the manifest; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 checks passed, including schema on all 45 files, grain uniqueness, all 14 contract quality checks, composite school FK, and vocabulary.
- Validator warnings explained: N/A — zero warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — valid axis/value pairs, 51 state rows per year, complete 17-label and per-axis grids, race/certificate/employment/certification state-sum comparisons, and the exact two null-mask windows are enforced. Count nonnegativity is derived from the unit.

## Manifest Verification

- Files processed coverage: PASS — all 15 CSVs, 2011–2025, with correct 9-column (2011–2022) and 11-column (2023–2025) era signatures. The 2025 file is recorded as 228,285 rows, 11 columns, year 2025. No unacknowledged read-loss events were recorded.
- Categorical and recode coverage: PASS — actual 2025 source has the same seven families, 27 valid family/label pairs and three employee types as earlier files; the composition map covers its five families and 17 labels. `Asian` maps to `asian_pacific_islander`; no separate Pacific Islander bucket appears in any file.
- Row-count reconciliation: PASS — 3,348,918 source rows = 2,108,578 gold rows + 1,240,340 explicitly filtered sibling-family rows. For 2025, 228,285 = 143,735 + 84,550; the excluded 84,550 are 33,820 `Positions` and 50,730 `Years Experience` rows. No duplicate rows were removed.
- Metric stats sanity: PASS — manifest 2025 `num_staff` has 143,735 nonnull rows, zero nulls, minimum 0, maximum 120,093. Across all years, only the documented 2017 and 2020 windows are null (16,446 and 8,301 rows). Counts and ranges match gold.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every source file maps to its matching year; no source year or gold partition is missing or extra. For 2025 the 143,735 composition rows divide into 133,399 school, 10,285 district, and 51 state rows, exactly as in source after the family filter.
- Filter accounting: PASS — `filter_and_map()` (lines 287–299) logs and removes only `Positions` and `Years Experience`, owned by sibling topics. The 2025 source state `Positions/Average Annual Salary = 71,558.37` for PK-12 teachers is properly excluded from this headcount fact.
- Join accounting: PASS — the bronze-to-gold transform performs no joins or lookups. For the contract's downstream dimension joins, the 2025 district and composite school lookup sides have zero duplicate keys and zero unmatched nonnull gold keys; therefore those joins should not multiply or discard rows.
- Deduplication accounting: PASS — raw composition natural keys and gold natural keys have zero duplicate groups in every year. The defensive dedup step (lines 425–465) removed zero rows.
- Aggregation/unpivot accounting: N/A — this source is already long; the transform performs no row-collapse, rollup, weighted formula, or unpivot. Published district and state rows pass through. The 2025 state PK-12 teacher race bucket sum is 124,898 versus gender bucket sum 124,887 (11, or 0.0088%, apart), consistent with the declared near-equality check and combined Asian/Pacific Islander interpretation.

## Reconciliation Checks

- Artifact freshness: PASS — all 15 bronze SHA-256 hashes match the profiling table; 2025 hash is `5c48ac3cac96541d28293c576e321da48e1ed258b177394e433d721c231421cb`. Manifest, contract, validator, and Parquet were generated after the current code and profile.
- Contract freshness: PASS — emitted schema, year coverage, layout, and gold match; no legacy `_metadata.json` dependency.
- Year coverage: PASS — 2011–2025 inclusive in source, manifest, contract, and gold.
- Row preservation: PASS — independent exact, null-aware, bidirectional row comparisons of all six keys plus `num_staff` found zero missing and zero extra rows in each of 15 years after the documented sibling-family filter and two source-defect masks.
- Column coverage: PASS — `LONG_SCHOOL_YEAR`, both code fields, `EMPLOYEE_TYPE`, `DATA_CATEGORY`, `DATA_SUB_CATEGORY`, and `MEASURE` feed the fact. Names and `GRADES_SERVED_DESC` are dimension metadata; `#RPT_NAME` is a checked constant. The two noncomposition measure families feed sibling topics.
- Recode accuracy: PASS — all explicit employee, axis, and value maps match observed source distincts and actual gold values; `Other *` is correctly a certificate level. No default sentinel survives to gold.
- Asian-family demographic recodes (§5b): PASS — source has only `Asian`, no separate Pacific Islander/NHPI label. The 2025 state teacher race sum nearly equals the gender sum, supporting the combined `asian_pacific_islander` bucket.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — this is a staff-attribute topic without a `demographic` FK; its race axis has the combined Asian/Pacific Islander value only, never split values or a duplicate rollup.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column and no raw categorical collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, district, school, three topic categoricals, metric.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none in actual Parquet.
- Canonical column vocabulary (§16): PASS — `num_staff` is a descriptive count metric; no conflicting grade, subject, score, or rate columns apply.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or academic `subject` field.
- Tidy long format (§9): PASS — axis and attribute values are rows, not category-coded columns.
- FK keys present in dimension tables (§13): PASS — 2025: 233/233 district keys and 2,791/2,791 school pairs resolve; both dimension key sets are unique. Generic validation passes all-year FKs.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, enums, dependent axis/attribute filter, and FK descriptors agree with actual fact rows.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — string IDs retain 3/7-digit district and 4-digit school forms, aggregate sentinels become nulls, counts retain Int64 values, and 2025 real zero counts remain zero.

## Spot Checks

### Check 1: 2025 state race recode and count

- Bronze: `certified_personnel_2025.csv`, `2024-25 / ALL / ALL / PK-12 Teachers / Race/Ethnicity / Asian / 2258`.
- Transform path: shared reader lines 156–186 translates year and aggregate sentinels; topic lines 299–347 map axis/value and cast count.
- Gold: `year=2025/states.parquet`, `(2025, NULL, NULL, pk_12_teachers, race_ethnicity, asian_pacific_islander, 2258)`.
- Result: MATCH — preserved, recoded, and aggregate keys nulled.

### Check 2: 2025 new charter school with absent district aggregate

- Bronze: `certified_personnel_2025.csv`, `2024-25 / 7820620 / 0620 / Administrators / Gender / Female / 7`; no `7820620 / ALL` aggregate row exists in the source.
- Transform path: shared reader lines 162–186 preserves the 7-digit/4-digit codes and school detail; topic lines 299–347 map the value; export splits detail.
- Gold: `year=2025/schools.parquet`, `(2025, 7820620, 0620, administrators, gender, female, 7)`; no 2025 district row for `7820620`.
- Result: MATCH — school observation preserved; no district count fabricated.

### Check 3: 2025 certificate `Other *`

- Bronze: `certified_personnel_2025.csv`, `2024-25 / ALL / ALL / PK-12 Teachers / Certificate Level / Other * / 615`.
- Transform path: topic lines 299–347 maps `Other *` to `other` under `certificate_level`.
- Gold: `year=2025/states.parquet`, `(2025, NULL, NULL, pk_12_teachers, certificate_level, other, 615)`.
- Result: MATCH — preserved with correct axis and value.

### Check 4: Earlier 9-column era

- Bronze: `certified_personnel_2011.csv`, `2010-11 / 601 / 0103 / PK-12 Teachers / Gender / Female / 45`.
- Transform path: shared reader's base-era detection and year/ID mapping, then topic family/value map.
- Gold: `year=2011/schools.parquet`, `(2011, 601, 0103, pk_12_teachers, gender, female, 45)`.
- Result: MATCH — preserved.

### Check 5: Earlier 11-column era

- Bronze: `certified_personnel_2023.csv`, `2022-23 / ALL / ALL / PK-12 Teachers / Race/Ethnicity / Asian / 1917`.
- Transform path: shared reader's report-name era check; topic race map.
- Gold: `year=2023/states.parquet`, `(2023, NULL, NULL, pk_12_teachers, race_ethnicity, asian_pacific_islander, 1917)`.
- Result: MATCH — preserved and recoded.

### Check 6: Source-defect masking without row loss

- Bronze: `certified_personnel_2017.csv` state PK-12 teachers `Certified Personnel / Professional = 2689` and `Provisional = 679`, while gender `Female = 92194`, `Male = 22974` (certification sum 3,368 versus gender 115,168); `certified_personnel_2020.csv` state teachers `Provisional = 900` while `Professional = 113229` and gender sum is 118,038.
- Transform path: topic mask predicates and row-preserving null assignment, lines 358–400.
- Gold: 2017 professional and provisional teacher state rows both exist with `num_staff = NULL`; 2020 provisional exists with `NULL` while professional retains 113,229. Manifest records 16,446 and 8,301 masked cells.
- Result: MATCH — source defects masked as documented, without deleting keys.

## Notes

- The source omits 2025 district aggregates for 30 districts that still have school rows (29 single-school charter/specialty districts and `799`); gold preserves this source coverage. Summing school assignments would not generally reproduce distinct district staff, so no synthesized district rows are warranted by this audit.
- The 2025 state employment-status axis exceeds the gender-axis total by 907 PK-12 teachers (0.72% of the employment sum). Both values pass through from bronze, and the contract's 1% source-consistency tolerance covers the observed difference. This is a documented source discrepancy, not a transformation mismatch.
