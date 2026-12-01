# Data Review: sat_scores_recent

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every source school row and its metrics, derives district and state rows from the published context values, and extends the component vocabulary's year coverage correctly. No bronze-to-gold accuracy defect was found.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, with an exhaustive 2025 value reconciliation and cross-era checks
- Scope: bronze → `transform.py` → contract → validator → gold
- Artifact freshness: FRESH — all 23 bronze checksums match the structure report; all 23 files appear in the manifest; the passing validation timestamp (2026-10-25 13:44:41 UTC) follows manifest generation (13:43:25 UTC).

## Files Reviewed

- Transform: `src/etl/education/gosa/sat_scores_recent/transform.py`
- Contract: `contracts/education/sat_scores_recent.odcs.yaml`
- Bronze files: all 23 files in `data/bronze/education/gosa/sat_scores_recent/` (2004–2025, including both 2016 formats); direct row inspection of 2004, 2005, 2007, 2008, 2011, both 2016 files, 2017, 2024, and 2025
- Gold files: all 66 year/detail Parquet files under `data/gold/education/sat_scores_recent/`; direct value comparison for all 2025 rows
- Manifest: `data/gold/education/sat_scores_recent/_transform_manifest.json`
- Validation report: `data/gold/education/sat_scores_recent/_validation.json`
- Supporting docs: `data/bronze/education/gosa/sat_scores_recent/bronze-data-structure.md`, `docs/codex-review-contract.md`, repo ETL and cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — all 66 files have `year, district_code, school_code, demographic, test_component, num_tested, avg_score` in that order; validator independently passed `contract_parquet_schema`.
- Column roles and grain: PASS — year, composite district/school FKs, demographic FK, component categorical, and two metrics agree with the natural grain; 2025 has no duplicate grain tuple.
- Metric units and derived quality checks: PASS — `num_tested` is a nonnegative `count` represented as Float64 to preserve source-published fractional values in earlier years; `avg_score` is `score` with component-specific SQL bounds. The authored SQL also checks component sums, source year windows, count/average consistency, and unsuppressed state rows.
- Categorical enums: PASS — the 10 demographic and 15 component contract values equal manifest values and actual gold distinct values. The returning 2025 EBRW label uses its existing canonical value; 2025 has no Reading Test or WritLang Test rows.
- Detail levels and layout metadata: PASS — schools, districts, and states appear in each year partition; `path_template` and `year_range: 2004-2025` agree with disk.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)`, and demographic targets are correct; the validator resolves all keys (193 districts, 596 schools, 10 demographics across the topic).
- Schema hash/version consistency: PASS — contract `version: 1.2.0` matches the transform declaration; the contract carries schema hash `675005c92aa47a74bca9b4271362bb5d6105914ed5d308994fe51dd31d69efba`. The 2025 refresh adds no column or enum value; the data-derived coverage includes 2025.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, 23 passes, zero failures, one warning; timestamp follows the manifest.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass, including all 16 quality SQL checks.
- Validator warnings explained: PASS — the warning concerns high `num_tested` null rates in 2021–2023 (source TFS suppression) and high `avg_score` null rates in 2008–2010 (wide demographic cells with zero counts or source suppression). The 2025 null rate is lower and was checked directly against source TFS markers.
- §15b quality-check coverage (cross-column invariants authored): PASS — composite/section formulas, score ranges, era windows, state completeness, and average/count co-presence are enforced; the 2025 Math + EBRW identity is included.

## Manifest Verification

- Files processed coverage: PASS — the actual 23 source filenames equal `files_processed`, including `sat_scores_recent_2025.csv` as era 6 with 1,389 rows and 17 columns. All source checksums match the bronze structure report.
- Categorical and recode coverage: PASS — both manifest categoricals have `unmapped_count: 0`; observed 2025 raw labels are 451 each of Combined, Math, and EBRW, plus 9 each of four essay components. The transform's map covers all seven exactly.
- Row-count reconciliation: PASS — manifest `total_gold: 177,954` equals the sum of the 66 Parquet files. For 2025, 1,389 bronze school rows become 1,389 school + 587 published-context district + 7 published-context state rows = 1,983 gold rows. The manifest records the same totals.
- Metric stats sanity: PASS — 2025 has 1,711 non-null and 272 null values for each metric; nulls are 198 school and 74 distinct district suppressed rows, none at state level. 2025 `avg_score` spans 3.2–1,342.5 across essay and SAT components, within component-specific bounds. All 2025 tested counts are whole-valued; the Float64 type remains necessary for prior years.

## Row and Join Accounting

- Bronze file/year disposition: PASS — 2004–2010 wide `Recent*` cells feed this topic while `High*` feeds the sibling; 2011–2025 school rows and their published district/state context fields feed gold; national values and names remain out of scope. Both 2016 files are kept because old and redesigned component values are distinct. No extra gold year or unaccounted file exists.
- Filter accounting: PASS — the manifest records 59,052 empty wide demographic/component cells (both metrics null) and three 2008–2010 legend rows removed. The 2004 CSV has 2 truncated re-appended fragments, explicitly recorded as read loss; the intact originals remain. No 2025 rows are filtered.
- Join accounting: N/A — the transform uses no external join or lookup to construct gold. The null-safe self-lookup in `_null_invalid_sat_scores` only identifies composites sharing a masked component; its left join preserves row count. The modal rollup's anti-join restores fully suppressed groups. Dimension FKs are validated after export.
- Deduplication accounting: PASS — 2004 contains 25 byte-identical re-appended source records; their 72 populated melted cells are the only deduplicated gold rows. The natural-key collision guard runs before dedup. The 2025 source and gold each have zero duplicate school/component keys, and the 2025 rollups have unique keys.
- Aggregation/unpivot accounting: PASS — 2004: 2,245 parsed rows × 30 cells − 54,189 empty cells − 72 duplicate cells = 13,089 gold rows. 2005–2007: 30 cells per row, less the recorded empty cells. 2008–2010: one legend removed per file, then 37 cells per entity, matching 20,757/20,942/21,497 gold rows. For 2011–2025, school rows are 1:1; each distinct district/component and state/component group produces exactly one row. In 2025 district 667's 28 Combined school rows all carry the published pair `(4,964, 1,109.9)`, and gold carries that pair once, rather than recomputing it from school rows. In 2024 the state Combined context pair `(32,976, 1,043.6)` has 435 votes versus 3 anomalous `(37,140, 505.4)` votes; gold keeps the former.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksums, manifest inventory, partitions, and validator timestamps agree.
- Contract freshness: PASS — current contract describes all observed columns and 2004–2025 coverage; no legacy metadata dependency.
- Year coverage: PASS — 22 reporting years, 2004–2025; 2016 correctly uses two source files and one year partition.
- Row preservation: PASS — all 1,389 2025 source school keys join one-to-one to gold; unmatched source and gold counts are both zero, and both metric mismatch counts are zero. The 587 district and 7 state source groups each have exactly one context pair; all pairs match gold with zero unmatched groups or metric mismatches. For every 2011–2024 year, source school counts and distinct district/state group counts match the respective gold files.
- Column coverage: PASS — source identifiers, component, school/district/state counts and averages, and year have traceable gold destinations. Source names, national benchmarks, flags, and old-format `High*` values have documented dispositions.
- Recode accuracy: PASS — all 2025 raw component labels map to the intended canonical values; the 2025 era-6 header, `2024-25` year, SAT/Recent flags, and suppression markers were inspected. Earlier wide suffixes and the distinct 2016 old/new vocabularies were checked against actual source rows.
- Asian-family demographic recodes (§5b): PASS — earlier wide files publish bare `Asian` without a separate Pacific Islander bucket; the topic-local map emits `asian_pacific_islander`, and 2025 has only `all`.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — no mixed Asian-only/Pacific-Islander/combined keys; earlier raw labels map one-to-one to canonical demographic keys.
- Demographic collision aggregation before dedup (§5): N/A — no two earlier raw labels map to one canonical key, and 2025 has only All Students.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified from actual Parquet schema.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — absent from all gold files.
- Canonical column vocabulary (§16): PASS — `num_tested` and `test_component` are canonical; the documented Float64 exception preserves source fractional combined counts through 2024.
- Shared categorical utilities applied (§10a): N/A — this topic has no grade or academic subject column.
- Tidy long format (§9): PASS — demographic and SAT component values are rows, not wide columns.
- FK keys present in dimension tables (§13): PASS — validator confirms all district, composite school, and demographic keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract grain, component enum, and composite school FK match actual data.
- Standards compliance: PASS — source TFS and `Too Few Students` become null; identifiers are padded strings; impossible SAT scores are masked while rows and counts remain; 2025 scores remain on the published component scales.

## Spot Checks

### Check 1 — 2025 digital school and official rollups

- Bronze: `sat_scores_recent_2025.csv`, Appling `601/0103`: Combined `(42, 982.6)`, EBRW `(42, 508.8)`, Math `(42, 473.8)`; Combined district `(42, 982.6)` and state `(44,720, 1,037)`.
- Transform path: `_transform_long` (lines 846–923) maps the three labels, casts metrics, and `_modal_aggregate_rows` (754–843) chooses the published context pair.
- Gold: school `601/0103` has those three exact pairs, district Combined `(42, 982.6)`, state Combined `(44,720, 1,037)`. `508.8 + 473.8 = 982.6`. Across all 569 complete 2025 school/district/state groups, the maximum absolute Combined minus Math plus EBRW difference is 0.1 after published rounding.
- Result: MATCH

### Check 2 — 2025 suppressed school preserved

- Bronze: `sat_scores_recent_2025.csv`, `610/0106`, Combined has `TFS` for both school metrics while the state context pair is `(44,720, 1,037)`.
- Transform path: `_to_float_expr` (372–380) casts TFS to null; `_transform_long` preserves the school row.
- Gold: `year=2025/schools.parquet` retains `610/0106/combined_test_score` with null count and score; the statewide Combined row remains published.
- Result: MATCH

### Check 3 — wide era and demographic recode

- Bronze: 2005 `601:2050` has All Students `Recent Total=933`, `Number Taken=79`; Asian `Recent Total=0`, `Number Taken=0`.
- Transform path: `_era1_cells` and `_melt_wide_demographics` (531–655) unpivot, remap Asian to the combined Asian/Pacific Islander key, and null the impossible zero average while keeping zero tested.
- Gold: `year=2005/schools.parquet` has `601/2050/all/verbal_math=(79, 933)` and `601/2050/asian_pacific_islander/verbal_math=(0, NULL)`.
- Result: MATCH

### Check 4 — 2008 standalone composite and source suppression

- Bronze: 2008 `601:103` has standalone `Recent Total=1437`, suffixed `Recent Total0=969`, `Number Taken0=60`, and Asian `Recent TotalA='Too Few Students'`, `Number TakenA=0`; the file also has one header legend with null `SysSchoolId`.
- Transform path: `_split_compound_id` drops the legend; `_transform_era3` creates separate `verbal_math_writing` and `verbal_math` rows; numeric cast and zero-sentinel logic null the Asian average.
- Gold: `601/0103/all` has `(60, 1437)` and `(60, 969)` on the respective components; Asian `verbal_math` is `(0, NULL)`.
- Result: MATCH

### Check 5 — 2016 dual source

- Bronze: `sat_scores_recent_2016_old_format.csv` has `601/0103/Combined=(76, 1350)`; `sat_scores_recent_2016_new_format.csv` has the same school with `Combined Test Score=(34, 1053)`.
- Transform path: era routing (930–1003) keeps both files and maps them to distinct components.
- Gold: `year=2016/schools.parquet` has both `combined=(76, 1350)` and `combined_test_score=(34, 1053)` at that school.
- Result: MATCH

## Notes

- This review prioritized complete 2025 school and published-rollup value comparison. Earlier eras received source-row traces, full row-count accounting, and validator-backed schema and invariant checks; an exhaustive metric-by-metric comparison of every earlier bronze cell was outside this refresh review.
- The bronze structure report contains some older proposed handling that differs from the final transform (for example, dropping one 2016 file). The actual files demonstrate distinct old and redesigned component values, and both are correctly retained in gold.
