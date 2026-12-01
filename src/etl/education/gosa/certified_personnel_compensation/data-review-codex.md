# Data Review: certified_personnel_compensation

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh and all earlier years reconcile exactly from the shared bronze Positions records to the four gold metrics; no transform accuracy defect was found.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first
- Scope: shared bronze -> shared reader and topic transform -> ODCS contract -> validator -> gold accuracy
- Artifact freshness: FRESH — all 15 bronze SHA-256 values match the 2026-10-24 bronze profile; the current transform predates the manifest, contract, 45 parquet files, and passing validation from the same 2026-10-25 00:57 UTC run.
- Priority: the new `certified_personnel_2025.csv` (2024-25 school year), then the prior 2023-24 and 2022-23 files and the 2010-11 baseline.

## Files Reviewed

- Transform: `src/etl/education/gosa/certified_personnel_compensation/transform.py`; shared reader: `src/etl/education/gosa/_certified_personnel_shared.py`
- Contract: `contracts/education/certified_personnel_compensation.odcs.yaml`
- Bronze files: all 15 `data/bronze/education/gosa/certified_personnel/certified_personnel_2011.csv` through `certified_personnel_2025.csv`, including direct reads and checksum verification of each
- Gold files: all 45 `data/gold/education/certified_personnel_compensation/year={2011..2025}/{schools,districts,states}.parquet`
- Manifest: `data/gold/education/certified_personnel_compensation/_transform_manifest.json`
- Validation report: `data/gold/education/certified_personnel_compensation/_validation.json`
- Supporting docs and code: shared bronze `bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, data-cleaning standards and checklist, education domain conventions, reader and transform utilities, and the pipeline/review skill instructions. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all 45 files have exactly `year, district_code, school_code, employee_type, fte_positions, avg_annual_salary, avg_daily_salary, avg_contract_days` in contract order and matching types (`Int32`, strings, four `Float64`).
- Column roles and grain: PASS — year, composite geography FKs, employee-type categorical, and four metrics; primary key is `(year, district_code, school_code, employee_type)`, with geography NULL at aggregate levels. `avg_annual_salary` is the one key metric; `fte_positions` is its denominator component.
- Metric units and derived quality checks: PASS — FTE positions are fractional counts with a nonnegative guard; annual and daily salary are currency; contract days intentionally have no percentage-style unit and have an authored `[0, 366]` check. The annual/daily/days reconciliation, three state rows per year, and all-four-metrics-present checks are authored and passed.
- Categorical enums: PASS — `employee_type` has exactly `administrators`, `pk_12_teachers`, `support_personnel`, matching bronze recodes, manifest, and gold.
- Detail levels and layout metadata: PASS — schools, districts, states; 15 `year=*` partitions; path template, default detail, available years, year range `2011-2025`, and zero-is-real semantics agree with the files.
- Foreign-key descriptors: PASS — district FK targets `districts.district_code`; school FK targets the composite `(district_code, school_code)` school key.
- Schema hash/version consistency: PASS — current emitted contract reports version `1.0.0` and schema hash `e00ffea94b1d4b03140629f26a99507e7706e7891fb5a99220f7cbe8a6e2a654`; schema and year range agree with the current transform and files. The 2025 addition changes coverage, not the column schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation at `2026-10-25T00:57:04.432472+00:00` follows manifest generation at `2026-10-25T00:57:04.353557+00:00`; `passed: true`, 24 pass, 0 fail, 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks passed; the validator resolved 245 district keys and 3,375 school keys across gold.
- Validator warnings explained: N/A — none. The transform's separate low-salary source warning is discussed below.
- §15b quality-check coverage (cross-column invariants authored): PASS — contract includes annual salary versus daily salary times days, range for contract days, four-metric completeness, and the published three state groups; no partition sum or co-null pattern applies.

## Manifest Verification

- Files processed coverage: PASS — exactly the 15 current CSVs, one year each, with the expected 9-column 2011-2022 and 11-column 2023-2025 eras. All file counts and columns match independent reads; no read-loss event exists. The 2025 file is recorded as 228,285 rows, year 2025.
- Categorical and recode coverage: PASS — the three observed employee labels and four observed Positions labels exhaust both maps; each has `unmapped_count: 0`. All seven source `DATA_CATEGORY` families are recognized by the shared reader.
- Row-count reconciliation: PASS — manifest totals 3,348,918 bronze rows and 124,034 gold rows. Explicit sibling-family filtering removes 2,852,782 rows; the remaining 496,136 Positions rows pivot four-to-one into exactly 124,034 gold rows, with no dedup loss. The manifest's broader `total_filtered` includes the 372,102-row pivot collapse.
- Metric stats sanity: PASS — the four manifest metric summaries agree with gold. In 2025, all 8,455 values per metric are non-null; FTE positions range 0.05-123,511.82, annual salary 543.26-216,680.02, daily salary 3.00-1,339.02, and contract days 93-260. The 2025 maximum absolute annual-versus-daily-times-days difference is $4.275, within the authored $5 tolerance.

## Row and Join Accounting

The table accounts for every source file. `Other families` are explicitly filtered into the composition and experience siblings. `Positions` is four source rows per final gold row. School, district, and state columns count actual parquet rows.

| Year | Bronze | Other families | Positions | Schools | Districts | States | Gold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2011 | 220,347 | 187,703 | 32,644 | 7,618 | 540 | 3 | 8,161 |
| 2012 | 220,725 | 188,025 | 32,700 | 7,599 | 573 | 3 | 8,175 |
| 2013 | 217,566 | 185,334 | 32,232 | 7,466 | 589 | 3 | 8,058 |
| 2014 | 218,160 | 185,840 | 32,320 | 7,486 | 591 | 3 | 8,080 |
| 2015 | 220,833 | 188,117 | 32,716 | 7,586 | 590 | 3 | 8,179 |
| 2016 | 221,130 | 188,370 | 32,760 | 7,580 | 607 | 3 | 8,190 |
| 2017 | 222,021 | 189,129 | 32,892 | 7,605 | 615 | 3 | 8,223 |
| 2018 | 222,966 | 189,934 | 33,032 | 7,640 | 615 | 3 | 8,258 |
| 2019 | 223,425 | 190,325 | 33,100 | 7,647 | 625 | 3 | 8,275 |
| 2020 | 224,127 | 190,923 | 33,204 | 7,664 | 634 | 3 | 8,301 |
| 2021 | 225,315 | 191,935 | 33,380 | 7,691 | 651 | 3 | 8,345 |
| 2022 | 226,638 | 193,062 | 33,576 | 7,732 | 659 | 3 | 8,394 |
| 2023 | 227,583 | 193,867 | 33,716 | 7,757 | 669 | 3 | 8,429 |
| 2024 | 229,797 | 195,753 | 34,044 | 7,816 | 692 | 3 | 8,511 |
| **2025** | **228,285** | **194,465** | **33,820** | **7,847** | **605** | **3** | **8,455** |
| **Total** | **3,348,918** | **2,852,782** | **496,136** | **114,734** | **9,255** | **45** | **124,034** |

- Bronze file/year disposition: PASS — all 15 files processed once. In 2025, the seven family counts are 42,275 Certificate Level; 16,910 each Certified Personnel, Gender, and Personnel; 33,820 Positions; and 50,730 each Race/Ethnicity and Years Experience. These sum to 228,285.
- Filter accounting: PASS — 2025 removes 194,465 non-Positions rows, exactly the sum of the six sibling families; e.g. `Gender/Female` at district `644` is correctly excluded from compensation. No Positions row is filtered.
- Join accounting: N/A — the reader and transform contain no data join. The contract's downstream FK joins were independently checked for 2025: zero unmatched district codes and zero unmatched composite school keys.
- Deduplication accounting: PASS — zero duplicate raw natural keys in any file; zero incomplete or repeated Positions label groups; pivot yields unique gold keys. The defensive dedup removes zero rows in every year.
- Aggregation/unpivot accounting: PASS — the four 2025 Positions labels each have 8,455 source rows, and every `(year, district, school, employee)` group has exactly four distinct labels. The pivot does not calculate or synthesize averages; it places each published value into its named metric column. There are no aggregate calculations from school to district or state.
- Source aggregate coverage: PASS — 2025 has 233 districts with school rows and only 203 with published district aggregate rows, leaving 30 without a district row. Gold likewise has no district rows for those 30, while retaining their school rows and the three state rows. This is documented source behavior, not transform loss.

## Reconciliation Checks

- Artifact freshness: PASS — all 15 bronze checksums match the profile; current gold, manifest, contract, and validator were generated after the current transform and 2025 bronze file.
- Contract freshness: PASS — emitted from the current transform, matches parquet, and has no `_metadata.json` dependency.
- Year coverage: PASS — source, manifest, contract, and gold cover exactly 2011-2025 with no gaps.
- Row preservation: PASS — independent source pivot outer-joined to gold over all 15 years found zero missing keys, zero extra keys, and zero differences in any of the four metric columns across 124,034 rows. The join treated NULL aggregate geography keys as equal.
- Column coverage: PASS — `LONG_SCHOOL_YEAR` supplies year; `SCHOOL_DSTRCT_CD` and `INSTN_NUMBER` supply the geography keys; `EMPLOYEE_TYPE` supplies the categorical; `MEASURE` supplies four metrics under `DATA_CATEGORY`/`DATA_SUB_CATEGORY`. Source names, 2023-2025 report name, and grades served are dimension/report attributes, not compensation facts.
- Recode accuracy: PASS — all three employee labels map to their intended canonical values; four measure labels map one-to-one to the four metrics. `ALL` becomes NULL before zero-padding; real three- and seven-character district IDs and four-character school IDs are preserved. 2025 source year is `2024-25`, correctly labeled 2025.
- Asian-family demographic recodes (§5b): N/A — this topic has no race or demographic field; race records are assigned to the composition sibling.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column or demographic aggregation.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — year, district, school, employee type, then four metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in the parquet schema.
- Canonical column vocabulary (§16): PASS — `fte_positions` and `avg_*` names describe their measures; no applicable grade, subject, tested-count, proficiency, or rate naming issue.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or academic `subject` output.
- Tidy long format (§9): PASS — employee group remains a categorical row key; the four columns are distinct measures of the same positions, not encoded demographic categories or years.
- FK keys present in dimension tables (§13): PASS — validator finds all 245 district and 3,375 composite school keys across gold; independent 2025 anti-joins find zero unmatched keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract grain, employee enum, and composite school FK match gold and dimensions.
- Standards compliance (catch-all for §1–§16): PASS — source numeric values parse without suppression or NULL, IDs retain string type, four-metric completeness and source aggregate geography are preserved, and impossible values were not observed. FTE counts are fractional by design, so `Float64` is correct for this measure.

## Spot Checks

### Check 1 — earliest era, state aggregate

- Bronze: `certified_personnel_2011.csv`, `SCHOOL_DSTRCT_CD=ALL`, `INSTN_NUMBER=ALL`, Administrators, Positions: Number `8550.58`, annual `84673.61`, daily `392.33`, days `215.82`.
- Transform path: shared reader `ALL` -> NULL and employee recode; topic Positions filter and pivot (`transform.py:248-295`).
- Gold: 2011 `states.parquet`, `(NULL, NULL, administrators)` with `8550.58, 84673.61, 392.33, 215.82`.
- Result: MATCH — four source values preserved; published aggregate passed through.

### Check 2 — first 11-column era, district aggregate

- Bronze: `certified_personnel_2023.csv`, district `644`, school `ALL`, PK-12 Teachers: Number `6251.66`, annual `70064.84`, daily `367.09`, days `190.86`.
- Transform path: shared 2023-2025 era assertion and sentinel normalization; Positions pivot (`transform.py:248-295`).
- Gold: 2023 `districts.parquet`, `(644, NULL, pk_12_teachers)` with `6251.66, 70064.84, 367.09, 190.86`.
- Result: MATCH.

### Check 3 — new year, district aggregate

- Bronze: `certified_personnel_2025.csv`, `LONG_SCHOOL_YEAR=2024-25`, district `644`, school `ALL`, PK-12 Teachers: Number `6761.88`, annual `76692.22`, daily `402.7`, days `190.44`.
- Transform path: school year -> 2025; shared employee and geography recodes; four-label pivot (`transform.py:243-295`).
- Gold: 2025 `districts.parquet`, `(644, NULL, pk_12_teachers)` with `6761.88, 76692.22, 402.7, 190.44`.
- Result: MATCH.

### Check 4 — new year, school and source anomaly

- Bronze: `certified_personnel_2025.csv`, district `7820110`, school `0110`, PK-12 Teachers: Number `34.47`, annual `543.26`, daily `3`, days `180.86`.
- Transform path: one-to-one label pivot, then low-salary warning without value replacement (`transform.py:269-295,341-357`).
- Gold: 2025 `schools.parquet`, `(7820110, 0110, pk_12_teachers)` with `34.47, 543.26, 3.00, 180.86`. Published daily × days = `542.58`, within `$0.68` of published annual.
- Result: MATCH — no invented weighted average; the suspect low source salary is preserved and disclosed.

### Check 5 — negative filter disposition

- Bronze: `certified_personnel_2025.csv`, district `644`, school `ALL`, PK-12 Teachers has `Gender/Female=5128` and `Gender/Male=1637`.
- Transform path: `DATA_CATEGORY == "Positions"` (`transform.py:248`), with 194,465 non-Positions rows recorded in the 2025 manifest.
- Gold: no gender column or gender-specific compensation row; these records belong to `certified_personnel_composition`.
- Result: MATCH — intentional measure-family filter.

## Needs Follow-up

- The 2025 bronze file publishes three average annual salaries below $5,000 at Odyssey Charter School (`7820110/0110`): $1,018.85 for administrators, $543.26 for teachers, and $599.62 for support personnel. The transform and contract explicitly warn that this school's salary figures have long appeared about 1/100 of comparable years; they preserve the source values. This is a source interpretation question, not a proven bronze-to-gold transform mismatch. Seek publisher clarification before changing already-approved historical values.

## Notes

- This is a read-only audit. Only this review report was written; transform, contract, bronze, gold, and validation artifacts were not changed.
- The topic was approved before this 2025 refresh. The stored approval hash in `topic-status.yaml` is an earlier baseline; the approval workflow should capture the refreshed gold baseline after review.
