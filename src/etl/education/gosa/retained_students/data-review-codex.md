# Data Review: retained_students

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every source entity and all checked values; no bronze-to-gold accuracy defect was found.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, with full independent source-to-gold cell comparison for 2023–2025 and targeted checks of older schema eras.
- Scope: bronze → transform.py → contract → validator → gold; priority on new 2025 and reissued 2024 files.
- Artifact freshness: FRESH — all 22 bronze SHA-256 checksums match the bronze inventory; manifest generated at 2026-10-25 12:44:55 UTC after the bronze and transform files, contract emitted immediately after it, and passing validation written at 12:46:00 UTC.

## Files Reviewed

- Transform: `src/etl/education/gosa/retained_students/transform.py`
- Contract: `contracts/education/retained_students.odcs.yaml`
- Bronze files: all 22 files, `retained_students_2004.csv` through `retained_students_2025.csv`; directly parsed files representing each era and special path.
- Gold files: all 66 year/detail parquet files under `data/gold/education/retained_students/year=*/`.
- Manifest: `data/gold/education/retained_students/_transform_manifest.json`
- Validation report: `data/gold/education/retained_students/_validation.json`
- Supporting docs: `bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, education ETL conventions, and data-cleaning standards.

## Contract Verification

- Schema/parquet column match: PASS — all 66 files have the declared seven columns in order: `year`, `district_code`, `school_code`, `demographic`, `num_retained`, `num_students`, `pct_of_retained_cohort`.
- Column roles and grain: PASS — year, two geography FKs, demographic FK, and three metrics match the transform; natural key `(year, district_code, school_code, demographic)` is unique with NULL geography at aggregate levels.
- Metric units and derived quality checks: PASS — two `count` metrics and one `proportion`; 11 SQL checks include ranges, percentage/count identity, retained ≤ enrolled, structural NULL rules, and guarded race/gender partition sums.
- Categorical enums: PASS — nine demographic values match manifest and gold; `asian_pacific_islander` is the combined Asian-family bucket.
- Detail levels and layout metadata: PASS — `schools`, `districts`, `states` for every year 2004–2025, with year partitions and the declared default detail.
- Foreign-key descriptors: PASS — school FK uses composite `(district_code, school_code)`; district and demographic FKs match their dimensions.
- Schema hash/version consistency: PASS — contract custom properties give `year_range: 2004-2025`, schema hash `9a026e84857d0d0136be180ff026b8048541bc83f9f39b8af94c71c926420296`, and version `1.1.0`; authored columns and current parquet agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — 12:46:00 UTC follows manifest 12:44:55 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all reported checks pass; schema covers 66 files, all 11 quality SQL checks pass, and district, composite school, and demographic FKs resolve.
- Validator warnings explained: N/A — none reported.
- §15b quality-check coverage (cross-column invariants authored): PASS — percentage/count identity, race and gender totals, retained ≤ enrolled, and structural NULL rules are authored. Exact percentage sums would be invalid because tidy-era shares are rounded and some cells suppressed; count partition checks test the reliable invariant.

## Manifest Verification

- Files processed coverage: PASS — 22 inventory files and 22 `files_processed` entries; 2025 recorded as 2,508 rows with the 26-column tidy-era schema. No read-loss event.
- Categorical and recode coverage: PASS — demographic and reporting-level mappings have `unmapped_count: 0`; actual 2025 report/year/levels are `Retained K-12`, `2024-25`, and `State`/`District`/`School`. Eight demographic columns expand to eight canonical subgroups plus `all`.
- Row-count reconciliation: PASS — manifest total 53,513 bronze and 481,131 gold rows; 2025 has 2,508 bronze → 22,572 gold, exactly nine rows per entity. Actual 2025 files contain 1,872 district, 20,691 school, and 9 state rows.
- Metric stats sanity: PASS — 2025 published retained counts are 10–40,740, enrollment 1–1,695,288 on `all` rows only, and shares 0.01–1.0. Source `TFS` cells are NULL in gold, including the state American Indian share although its count remains 111.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 22 files match documented checksums and manifest years; 2024 reissue and 2025 addition both processed. Each year has three nonempty gold files, with no unexpected year. Names and `Grades_Served` are excluded as non-fact attributes; `#RPT_NAME` is a guarded constant.
- Filter accounting: PASS — no 2024 or 2025 rows filtered. Historical 2010 removes one malformed `SysSchoolid=' Few Students'` row with all metrics NULL and 53 duplicate rows across 53 keys, both manifest-recorded. The 2,506 source rows leave 2,452 entities and 22,068 gold rows.
- Join accounting: N/A — the transform has no join or lookup. The validator checks all foreign keys, including the composite school key.
- Deduplication accounting: PASS — 2025 has no duplicate source geography key, and all 22,572 expected natural keys occur once. In 2010, 52 duplicate pairs are identical; the `746:4050` pair has 13 versus 9 non-NULL fields, and gold retains the fuller row (`male=19`, `white=22`). No post-expansion row loss appears in year ledgers.
- Aggregation/unpivot accounting: PASS — each source entity yields one `all` row and eight subgroup rows. The 2025 source has 2,299 school, 208 district, and one state entity, yielding 20,691/1,872/9 gold rows. No 2025 rows collapse. The historical 2009 White state share is correctly derived as `20,064 / 61,642 = 0.3254923591`, replacing corrupt published `61.1%`.

## Reconciliation Checks

- Artifact freshness: PASS — 22 source checksums match; manifest, contract, validation, and gold year coverage are coherent.
- Contract freshness: PASS — current transform columns and parquet schema match emitted contract; no legacy metadata dependency.
- Year coverage: PASS — all and only 2004–2025; tidy source years agree with filenames, including `2024-25` → 2025.
- Row preservation: PASS — independent source-key/metric comparison for every 2023–2025 entity and demographic found zero missing keys, extra keys, or value mismatches at `1e-12` float tolerance: 67,554 metric cells in 2023, 67,986 in 2024, and 67,716 in 2025.
- Column coverage: PASS — 2025 enrollment, total retained, eight subgroup counts and eight shares are represented; source names and grade spans are intentionally excluded.
- Recode accuracy: PASS — `TFS` → NULL, percentages divide by 100, `ALL` geography sentinels → NULL, seven-digit charter codes persist, and no 2025 category is unmapped.
- Asian-family demographic recodes (§5b): PASS — 2025 has no separate Pacific Islander bucket; six state race counts sum to 40,740, exactly the retained total. Source `Asians=810` maps to `asian_pacific_islander=810`; split keys are absent.
- Demographic mutual exclusivity (§5a): PASS — six race and two gender rows per entity, with no split/combined Asian overlap or synthesized rollup. `all` is the intended total.
- Demographic collision aggregation before dedup (§5): N/A — eight raw labels map one-to-one to eight subgroup keys.
- Fact-table column order (§1): PASS — year → geography → demographic → metrics in actual parquet.
- Forbidden columns absent (§11/§12): PASS — `topic`, `detail_level`, names, grade spans, and crosswalk IDs are absent.
- Canonical column vocabulary (§16): PASS — `num_retained`, `num_students`, and `pct_of_retained_cohort` carry their declared count/share semantics.
- Shared categorical utilities (§10a): N/A — no `grade_level` or `subject` gold column.
- Tidy long format (§9): PASS — demographics are rows.
- FK keys present in dimension tables (§13): PASS — validator reports all 255 district, 2,917 composite school, and nine demographic keys resolve; no 2025 source key is lost.
- Contract-driven API semantics: PASS — grain, enum, key metric, layout, and composite school FK match served files. The contract documents source-absent district rows for 24 single-school charters in 2025; the transform does not fabricate them.
- Standards compliance (§1–§16): PASS — type, scale, suppression, geography, naming, layout, provenance, and quality behavior reviewed; no accuracy-affecting exception found.

## Spot Checks

### Check 1 — 2025 district and suppression

- Bronze: `retained_students_2025.csv` line 2, district `601`: enrolled `3194.00000`, retained `55`, Black `11` / `20`, Male `33` / `60`, Asian `TFS`.
- Transform path: `_transform_tidy` → `_melt_to_long` → `_normalize_demographics` (lines 671–774, 380–465).
- Gold: 2025 `districts.parquet`, district `601`: `all=(55,3194,NULL)`, `black=(11,NULL,0.20)`, `male=(33,NULL,0.60)`, Asian/Pacific Islander count and share NULL.
- Result: MATCH — one source row reshaped into nine; suppressed cells remain NULL.

### Check 2 — 2025 school

- Bronze: `retained_students_2025.csv` line 252, `607`/`3052`: enrolled `1869`, retained `24`, Black `TFS`, Male `10` / `42`.
- Transform path: `_transform_tidy` and long expansion (lines 671–774, 380–465).
- Gold: 2025 `schools.parquet`, same keys: `all=(24,1869,NULL)`, Black count/share NULL, `male=(10,NULL,0.42)`.
- Result: MATCH.

### Check 3 — 2025 state and combined Asian bucket

- Bronze: `retained_students_2025.csv` line 2509, state `ALL`/`ALL`: enrolled `1,695,288`, retained `40,740`; six race counts `810+111+17,264+9,842+1,724+10,989=40,740`; Male `23,884`, Female `16,856`; American Indian share `TFS`.
- Transform path: sentinel nulling, Asian label override, demographic normalization (lines 742–765, 334–347, 434–465).
- Gold: 2025 `states.parquet`, NULL geography: `all=(40,740,1,695,288,NULL)`, `asian_pacific_islander=810`, `native_american=(111,NULL,NULL)`, Male `23,884`, Female `16,856`.
- Result: MATCH — race/gender totals reconcile; no share fabricated for the suppressed cell.

### Check 4 — earliest and coded wide eras

- Bronze: 2004 `SysSchoolid=601:1050`, total retained `12`, Black `2` / `16.7`; 2007 `SysSchoolid=601:103`, `Retained_NN=42`, `Retained_TW=19`, `Retained_PW=45.2`.
- Transform path: `_transform_wide_v2` / `_transform_wide_v1`, geography split and long expansion (lines 537–668, 380–432).
- Gold: 2004 school `601`/`1050` has `all=12`, Black `2` / `0.167`; 2007 school `601`/`0103` has `all=42`, White `19` / `0.452`. `num_students` is NULL in both years because wide source has no enrollment.
- Result: MATCH.

### Check 5 — historical repair and deduplication

- Bronze: 2009 state White count `20,064`, total `61,642`, published White percent `61.1` (corrupt); 2010 `746:4050` has two rows, one with four extra reported Male/White cells (`19`, `63.3`, `22`, `73.3`).
- Transform path: `_transform_wide_v2` derives 2009 share (lines 605–668); `_dedup_bronze_duplicates` keeps the 2010 row with more non-NULL metric cells (lines 495–535).
- Gold: 2009 state White share `0.3254923591` = `20,064/61,642`; 2010 `746`/`4050` Male `19` and White `22` occur once each.
- Result: MATCH — formula and duplicate disposition verified.

### Check 6 — 2012 corrupt enrollment

- Bronze: 2012 state retained `56,406`, enrollment `27,864,309`, versus state enrollment near 1.6 million in adjacent years.
- Transform path: `_null_corrupt_2012_num_students` (lines 847–878), recorded as 2,485 masked entity values.
- Gold: 2012 state `all` retains `num_retained=56,406` and has `num_students=NULL`.
- Result: MATCH — invalid enrollment masked without losing retained observations.

## Notes

- New 2025 and reissued 2024 received exhaustive key and metric-cell comparison. Older years received checksum, manifest/year-ledger, validator, and representative source-to-gold checks across distinct schema paths and the exceptional 2009/2010/2012/2022 logic.
- Source-absent 2025 district aggregates for 24 single-school charters and districts `799`/`891` are a documented coverage limit, not transform row loss; corresponding school rows remain served.
