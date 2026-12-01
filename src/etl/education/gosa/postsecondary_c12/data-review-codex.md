# Data Review: postsecondary_c12

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 bronze CSV's cohort 2021 is represented exactly in gold; an independent reconciliation of all 14 source files found no missing, extra, or altered gold rows.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, prioritizing the new cohort 2021
- Scope: bronze → `transform.py` → ODCS contract → generic validator → gold accuracy
- Artifact freshness: FRESH — all 14 bronze SHA-256 values match the structure report; the 2025 CSV predates the manifest, the contract and manifest follow the current transform, and passing validation follows the manifest.
- The approved topic adds a year without changing its seven-column schema or natural grain. Contract version `1.0.0` and schema hash `afe2abc74f9ed5efae21d79e7d6fe5443c7cde363ede99c1633b95483a81971b` match the previous contract.

## Files Reviewed

- Transform: `src/etl/education/gosa/postsecondary_c12/transform.py`
- Contract: `contracts/education/postsecondary_c12.odcs.yaml`
- Bronze files: all 14 `data/bronze/education/gosa/postsecondary_c12/postsecondary_c_12_report_2012.xlsx` through `postsecondary_c_12_report_2025.csv`, with full value reconciliation; the 2025 CSV received separate source-cell accounting.
- Gold files: all 42 Parquet files under `data/gold/education/postsecondary_c12/year=2008/` through `year=2021/`, three detail files per year.
- Manifest: `data/gold/education/postsecondary_c12/_transform_manifest.json`
- Validation report: `data/gold/education/postsecondary_c12/_validation.json`
- Supporting docs: `data/bronze/education/gosa/postsecondary_c12/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, education ETL conventions, and the repository data-cleaning standards.
- Prior `data-review-claude.md` and `data-review-codex.md` were not read to form these findings.

## Contract Verification

- Schema/parquet column match: PASS — all 42 files have `year`, `district_code`, `school_code`, `demographic`, `num_graduates`, `num_enrolled_in_college`, `num_earned_24_credits`, in contract order and with matching Int32/Utf8/Int64 types.
- Column roles and grain: PASS — year, geography FKs, demographic FK, and three count metrics; natural grain is year × district × school × demographic, with null geography at aggregate levels. The single key metric is `num_enrolled_in_college`.
- Metric units and derived quality checks: PASS — all three metrics are counts with nonnegative checks; authored SQL additionally enforces the cohort subset ordering and published-count threshold of 10.
- Categorical enums: PASS — the 14 actual demographic keys match the contract enum and manifest; `pacific_islander` is absent only from cohort 2008 as prescribed.
- Detail levels and layout metadata: PASS — schools, districts, states; year partitions 2008–2021; no unexpected gold files. `path_template`, default detail, partition column, and year range agree with output.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)` school, and demographic relationships are declared correctly.
- Schema hash/version consistency: PASS — the schema hash is unchanged from the pre-refresh contract; extending year coverage requires no schema version bump.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-25T14:09:32Z`; validator timestamp `2026-10-25T14:14:31Z`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passed, zero failed, zero warnings; all 13 SQL quality checks passed. Validator reports 201 district, 586 composite school, and 14 demographic keys resolved over all years.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — enrollment ≤ graduates, credits ≤ enrollment and graduates, published counts ≥10, state male + female = all across all three metrics, race-bucket sum ≤ all, state core rows populated, and 2008 Pacific Islander absence are checked.

## Manifest Verification

- Files processed coverage: PASS — 14 actual bronze files equal the 14 manifest entries, including `postsecondary_c_12_report_2025.csv` as `era_3_csv`, cohort year 2021, 644 rows, 48 columns. All documented checksums match. No unacknowledged `read_loss` event appears.
- Categorical and recode coverage: PASS — source labels and CSV prefixes map to the 14 contract values; manifest `unmapped_count: 0`; observed gold values match the enum. The 2025 CSV has exactly the expected 14 three-metric blocks, including the `TOTAL_ENROLLED_IN_COLLEGE` naming exception.
- Row-count reconciliation: PASS — 8,640 bronze entity rows expand to 120,386 gold rows; manifest totals match actual Parquet. Each of the 14 years and three detail files reconciled by natural key and by every metric value against an independent bronze read.
- Metric stats sanity: PASS — cohort 2021 gold null counts equal manifest (`num_graduates` 4,195; `num_enrolled_in_college` 5,142; `num_earned_24_credits` 5,894). Published values range from 10 to the state maxima of 110,347 / 58,810 / 36,546. No rates or percentages require scaling.

## Row and Join Accounting

| Cohort | Bronze entities | Blocks per entity | Gold rows | Source-to-gold key/value mismatches |
| --- | ---: | ---: | ---: | ---: |
| 2008 | 574 | 13 | 7,462 | 0 |
| 2009 | 577 | 14 | 8,078 | 0 |
| 2010 | 588 | 14 | 8,232 | 0 |
| 2011 | 592 | 14 | 8,288 | 0 |
| 2012 | 610 | 14 | 8,540 | 0 |
| 2013 | 614 | 14 | 8,596 | 0 |
| 2014 | 614 | 14 | 8,596 | 0 |
| 2015 | 628 | 14 | 8,792 | 0 |
| 2016 | 626 | 14 | 8,764 | 0 |
| 2017 | 634 | 14 | 8,876 | 0 |
| 2018 | 644 | 14 | 9,016 | 0 |
| 2019 | 646 | 14 | 9,044 | 0 |
| 2020 | 649 | 14 | 9,086 | 0 |
| **2021** | **644** | **14** | **9,016** | **0** |

- Bronze file/year disposition: PASS — the 2012–2022 XLSX data sheets and 2023–2025 CSVs each yield one distinct cohort (2008–2021). The 2012 label sheet and 2020 SQL sheet contain metadata, not data. Cohort 2021 has 1 state, 188 district, and 455 school source entities, yielding 14, 2,632, and 6,370 gold rows respectively.
- Filter accounting: N/A — no data rows filtered. Seven physically blank trailing rows in the 2019 XLSX have no cohort or entity fields and are excluded by the reader; 628 substantive rows reach gold. The source's absent Mountain Education entity in 2021 is a documented publisher coverage gap, not a transform filter; no zero is fabricated.
- Join accounting: N/A — the transform performs no joins or lookup enrichment. Direct 2021 dimension checks found zero unmatched district, composite school, or demographic keys; the generic validator passed the all-year FK check.
- Deduplication accounting: PASS — independent source checks found zero duplicate `(district, school)` entities per file and zero duplicate long-format natural keys. Cohort years do not overlap, so `deduplicate_by_detail_level` removes no substantive row; its tie-break never decides a result.
- Aggregation/unpivot accounting: PASS — each substantive entity row produces 13 or 14 demographic rows with three source counts per row. There is no collapsed-row aggregation or computed rate to recompute; official state and district aggregates are passed through from their own bronze rows. Every source metric cell, including each `TFS`, was compared to its gold value across all 120,386 rows.

## Reconciliation Checks

- Artifact freshness: PASS — all 14 documented SHA-256 checksums match, including the new file `55039c577d633b8da0e8fe60debbb2901d3d2fc5e767cd6b2f68e206b33e07a0`; source inventory equals manifest inventory.
- Contract freshness: PASS — emitted after the current transform; schema, latest year 2021, 14-year coverage, contract path, and Parquet agree. No legacy metadata artifact is used.
- Year coverage: PASS — source `SCHOOL_YEAR=2021.00000` and `#REPORTING_YEAR=2025` correctly produce gold `year=2021`; 2008–2021 are present without gaps or extra years.
- Row preservation: PASS — full independent bronze-to-gold comparison found zero missing keys, zero extra keys, and zero mismatched metric triples across all years. Cohort 2021 alone had 9,016 exact matches and 15,231 source `TFS` metric cells converted to null.
- Column coverage: PASS — source cohort year, entity codes, 14 demographic prefixes, and every one of the 42 new-file metric columns have a gold disposition. Source names are dimension attributes; reporting year is redundant publication metadata.
- Recode accuracy: PASS — `TOTAL→all`, `FRL→economically_disadvantaged`, `SWD→students_with_disabilities`, `TWOORMORE→multiracial`, `NATIVE→native_american`, and all remaining prefixes agree with the source and gold. Codes preserve required widths, including seven-digit charter districts.
- Asian-family demographic recodes (§5b): PASS — 2021 publishes distinct `ASIAN` and `PACIFIC` blocks. State graduates are 5,586 Asian and 108 Pacific Islander; seven race buckets sum to the 110,347 all-student graduate count. They correctly remain separate gold demographics.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — each 2021 entity has exactly one row per 14 source demographics, no synthesized `asian_pacific_islander` or other overlapping same-category rollup, and no duplicate natural key.
- Demographic collision aggregation before dedup (§5): N/A — all 14 source labels map one-to-one to distinct canonical keys; no collision occurs.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified from actual Parquet schemas.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appear in Parquet; detail level is encoded by filename.
- Canonical column vocabulary (§16): PASS — metric and key names follow the repository vocabulary.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or `subject` column.
- Tidy long format (§9): PASS — demographics are rows; the 42 wide bronze metric columns become three gold metric columns.
- FK keys present in dimension tables (§13): PASS — zero 2021 unmatched keys in districts, schools on `(district_code, school_code)`, or demographics; validator confirms full-series FK integrity.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract grain, demographic enum, key metric, and composite school FK match observed output.
- Standards compliance (§1–§16 remainder): PASS — suppression remains null, source aggregate rows use null lower-level geography, IDs are strings, counts are Int64, year is Int32, and no undocumented defaults or fabricated rows were observed.

## Spot Checks

### Check 1 — new state aggregate and split race

- Bronze: `postsecondary_c_12_report_2025.csv`, line 2 (`ALL/ALL`), `SCHOOL_YEAR=2021.00000`: `TOTAL` = 110,347 / 58,810 / 36,546; `ASIAN` = 5,586 / 4,163 / 3,626; `PACIFIC` = 108 / 47 / 27.
- Transform path: `transform.py:596-696` reads the CSV, maps the 14 blocks, normalizes demographics, and nulls the state geography.
- Gold: `year=2021/states.parquet` has the exact three metric triples under `all`, `asian`, and `pacific_islander`, with both geography keys null.
- Result: MATCH — source aggregate preserved; no subgroup rollup was synthesized.

### Check 2 — new suppressed cells

- Bronze: 2025 CSV, Appling County High School `601/0103`, `FRL_HS_GRADS=13`, `FRL_IN_COLLEGE=TFS`, `FRL_EARNED_24CREDITS=TFS`.
- Transform path: `transform.py:340-349,487-498,633-696` casts source counts and maps `FRL` to `economically_disadvantaged`.
- Gold: `year=2021/schools.parquet`, key `601/0103/economically_disadvantaged`: `(13, NULL, NULL)`.
- Result: MATCH — two suppressed cells remain unknown, not zero.

### Check 3 — new charter code

- Bronze: 2025 CSV, Furlow Charter School `7830626/0626`: `TOTAL` = `17 / 11 / TFS`; the source has its own district aggregate and school row.
- Transform path: `transform.py:633-696` preserves the seven-digit district code, four-digit school code, and both detail levels.
- Gold: `year=2021/schools.parquet`, `7830626/0626/all`: `(17, 11, NULL)`; the corresponding district aggregate is present.
- Result: MATCH.

### Check 4 — original XLSX era

- Bronze: `postsecondary_c_12_report_2012.xlsx`, data sheet row 4, `601/0103`, `Total All` = `163 / 99 / 67`; no Pacific Islander block exists in this file.
- Transform path: `transform.py:382-451,501-527,633-696` stitches the header and expands only 13 groups.
- Gold: `year=2008/schools.parquet`, `601/0103/all`: `(163, 99, 67)`; cohort 2008 has no Pacific Islander rows.
- Result: MATCH.

### Check 5 — intermediate XLSX era and padded code

- Bronze: `postsecondary_c_12_report_2019.xlsx`, data sheet row 4, district `601`, numeric school code `103`, `Total All` = `239 / 124 / 85`.
- Transform path: `transform.py:382-451,680-696` preserves source metrics and pads the school code to `0103`.
- Gold: `year=2015/schools.parquet`, `601/0103/all`: `(239, 124, 85)`.
- Result: MATCH.

## Notes

- Cohort 2021 has no Mountain Education `7820108/0108` source row. Gold correctly has none, and the contract limitations identify the publisher coverage gap. The reported 375 graduates come from another publisher file and are not imputed into C12.
- The source's official district and state rows should be queried directly: summing only published school subgroup cells loses suppressed contributions. This is documented in the contract and does not indicate transform loss.
