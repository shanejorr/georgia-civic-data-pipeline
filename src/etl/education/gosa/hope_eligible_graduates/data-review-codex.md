# Data Review: hope_eligible_graduates

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every source school and state row, correctly re-keys three charter schools, and accounts for the one additional gold district row. No bronze-to-gold accuracy defect was found.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first; full 2025 key-and-value reconciliation, with cross-era checks.
- Scope: bronze → `transform.py` → ODCS contract → generic validator → gold Parquet.
- Artifact freshness: FRESH. All 22 bronze file SHA-256 values match the current structure report. The transform mtime (2026-10-25 03:05:08 UTC) precedes the manifest (03:06:00 UTC); validation passed at 03:06:59 UTC. The contract was emitted between manifest and validation.
- Assumption: The documented 2025 charter identity mapping is valid. The same three seven-digit keys occur with the same school codes in 2024 gold, and all 2025 keys resolve in the dimensions. The other 2025 GOEWS topics cited by the transform were not independently audited.

## Files Reviewed

- Transform: `src/etl/education/gosa/hope_eligible_graduates/transform.py` (including the 2025 re-key path at lines 454–623).
- Contract: `contracts/education/hope_eligible_graduates.odcs.yaml`.
- Bronze: all 22 files in `data/bronze/education/gosa/hope_eligible_graduates/`, 2004–2025; direct row comparison for 2025 and the 19 ordinary years, with separate accounting for 2004 and 2008.
- Gold: all 66 `year=*` Parquet files in `data/gold/education/hope_eligible_graduates/`, three detail levels for each of 22 years.
- Manifest: `data/gold/education/hope_eligible_graduates/_transform_manifest.json`.
- Validation report: `data/gold/education/hope_eligible_graduates/_validation.json`.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, the data-cleaning standards and review checklist, `src/etl/education/CLAUDE.md`, and `data/bronze/education/gosa/hope_eligible_graduates/bronze-data-structure.md`. Prior review reports were not consulted.

## Contract Verification

- Schema/parquet column match: PASS — all 66 files have, in order, `year`, `district_code`, `school_code`, `num_graduates`, `num_hope_eligible`, `hope_eligible_rate` with Int32/String/String/Int64/Int64/Float64 types.
- Column roles and grain: PASS — year, two geography FKs, then three metrics; natural key `(year, district_code, school_code)` is unique across detail levels. `hope_eligible_rate` is the key metric; eligible and graduate counts are its numerator and denominator.
- Metric units and derived quality checks: PASS — counts use `count`, rate uses `proportion`; contract quality SQL checks nonnegative counts, the [0,1] rate range, eligible ≤ graduates, rate/count reconciliation, geographic containment, derived sums, suppression co-nulls, one state row, and charter-key structure. All 13 passed.
- Categorical enums: N/A — the only recode is `DETAIL_LVL_DESC` → internal `detail_level`, which selects files and is intentionally excluded from the fact schema. Its three source labels and outputs match the manifest.
- Detail levels and layout metadata: PASS — `schools`, `districts`, `states`; default `schools`; year-partitioned path and local/S3 servers match actual layout; available years are 2004–2025 without gaps.
- Foreign-key descriptors: PASS — district FK and composite `(district_code, school_code)` school FK agree with the dimension contracts and validation.
- Schema hash/version consistency: PASS — version remains 1.0.0 and schema hash `09bef34719e284141e0b1b30494b268f25cc91bf4d8295935c38624d7e371346` is unchanged from the pre-refresh contract; only coverage/prose changed.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest 2026-10-25 03:06:00 UTC; validator 03:06:59 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passes, zero fails or warnings; all 66 schemas match; all 13 quality checks pass; 204 district and 625 school keys resolve.
- Validator warnings explained: N/A — zero warnings. The 2025 nulls are source `TFS` cells, not an era rename failure.
- §15b quality-check coverage: PASS — authored checks cover the count subset, rate formula, co-null suppression rule, parent/child geographic relations, and 2025 charter shape. There is no partition-of-categories or demographic invariant for this topic.

## Manifest Verification

- Files processed coverage: PASS — one manifest entry for each of the 22 current bronze files; each recorded source row count matches a fresh read, including 660 rows in the new `hope_eligible_graduates_2025.csv`. No unacknowledged `read_loss` event.
- Categorical and recode coverage: PASS — actual 2023–2025 labels are exactly `DISTRICT`, `SCHOOL`, `STATE`, mapped to `district`, `school`, `state`; `unmapped_count: 0`.
- Row-count reconciliation: PASS — 13,092 source rows and 13,432 gold rows. Changes are 2004 +165, 2008 +174, and 2025 +1; every other year is one-to-one. Manifest totals and actual Parquet counts agree.
- Metric stats sanity: PASS — 2025 gold has 22 null graduate counts, 58 null eligible counts, and 58 null rates, matching source `TFS` counts. The 2025 rate range is 0.0275–0.971; all 22 source years have zero negative counts, eligible > graduates, out-of-range rates, or rate/count deviations above 0.005.

## Row and Join Accounting

| Year or era | Source rows | Gold rows | Disposition |
| --- | ---: | ---: | --- |
| 2025, state | 1 | 1 | Published state row preserved: 124,881 graduates, 62,509 eligible, 0.5005 rate. |
| 2025, schools | 466 | 466 | Every source school retained; three parent-coded charters re-keyed to seven-digit district codes. |
| 2025, districts | 193 | 194 | 191 ordinary rows retained; two charter parent rows replaced by three per-charter rows after count reconciliation. |
| 2004 | 348 | 513 | One all-null footer removed; eight trailing-`x` sub-tallies summed into sibling school rows; 174 district rows derived from schools; published state row retained. |
| 2008 | 382 | 556 | 377 keyed school rows become 376 after the Westside pair is summed; four unkeyed school rows contribute to 179 district and one state aggregates; one fully orphaned row is excluded, matching the published State Level sheet. |
| Other 19 years | 11,702 | 11,702 | Each source key and all three metric values reconciled to gold; no duplicate or extra key. |

- Bronze file/year disposition: PASS — all 22 files were read. The 2025 `LONG_SCHOOL_YEAR` is `2024-25` in all 660 rows and maps to spring 2025; `#RPT_NAME` is constant `HOPE Eligible`. The composite-key eras, the 2008 workbook, and the 2023–2025 explicit-level era were inspected directly.
- Filter accounting: PASS — 2004 one null footer plus eight merged-away sub-tally rows; 2008 one orphan and one duplicate school key merged; no 2025 observation is discarded. The 2025 parent district rows are replaced by their constituent charter district rows.
- Join accounting: PASS — the 2025 parent-district/school full join has two distinct parent keys on each side and zero unmatched keys. Parent 782 is 334/57 = its one school; parent 783 is 65/44 = 27/16 + 38/28. The 2004 semi/anti duplicate-key split uses eight unique keys and eight two-row groups; no multiplication. Other paths have no data joins.
- Deduplication accounting: PASS — source 2025 `(level, district, school)` keys are unique, the re-keyed final natural keys are unique, and the post-concatenation collision guard found none. Across 2005–2007 and 2009–2024, every source key maps to exactly one gold key; the global defensive dedup has nothing to remove.
- Aggregation/unpivot accounting: PASS — 2004 has 338 final school rows and 174 derived districts; all district counts equal their constituent school sums (school totals 68,029/42,146), while the separately published state total 68,163/42,233 is preserved. The 2008 source Westside 241/61 + 140/30 becomes one 381/91 gold school row at 91/381 = 0.2388451444; four unkeyed rows add 226/42 only to aggregates, yielding district/state totals 81,569/31,443. There is no unpivot.

## Reconciliation Checks

- Artifact and contract freshness: PASS — current checksums, matching inventories, current timestamps, unchanged schema hash, and a passing validator. No legacy `_metadata.json` dependency.
- Year coverage and row preservation: PASS — 22 contiguous years, 2004–2025. For 2025 an independently built expected map has 661 unique keys; gold has exactly those 661 keys, with no missing, extra, or metric-mismatched row, including nulls and rates to floating-point tolerance.
- Column coverage and recode accuracy: PASS — each source key and metric has explicit lineage to gold. Year comes from the filename and is checked against the in-file school year; geography codes are padded and `ALL` becomes null; source 0–100 percentages divide by 100. Names and report labels are dimension/metadata fields and are excluded. All observed level labels map correctly.
- Asian-family recodes (§5b), demographic mutual exclusivity (§5a), and collision aggregation (§5): N/A — no era publishes demographic rows or columns.
- Fact-table order, forbidden columns, canonical vocabulary, and tidy format: PASS — only natural keys and the three same-family metrics are present; no report labels, names, `topic`, or `detail_level` columns. `num_graduates` and `hope_eligible_rate` follow the canonical vocabulary.
- Shared categorical utilities (§10a): N/A — no grade or subject column.
- FK keys present in dimensions (§13): PASS — generic validator resolved every district and composite school key, including the three re-keyed 2025 charters.
- Contract-driven API semantics: PASS — declared grain, key metric, geography FKs, and detail-file layout match gold; no filterable topic categorical exists.
- Standards compliance (§1–§16): PASS — required types, geography nulling, suppression-to-null, percent scale, year partitioning, manifest accounting, and gold-only fact fields were observed.

## Spot Checks

### Check 1: New-year ordinary school

- Bronze: 2025 CSV, `SCHOOL` 601/0103, 242 graduates, 99 eligible, 40.91 percent.
- Transform path: `_transform_era1` (lines 588–623) and `_cast_metrics` (lines 348–366).
- Gold: `year=2025/schools.parquet`, 601/0103, 242, 99, 0.4091.
- Result: MATCH — preserved with 0–100 to 0–1 scaling.

### Check 2: New-year suppression

- Bronze: 2025 CSV, `SCHOOL` 604/0183, all three metric cells `TFS`.
- Transform path: `read_bronze_file` followed by `_cast_metrics` and `_transform_era1`.
- Gold: `year=2025/schools.parquet`, 604/0183, all three metrics null.
- Result: MATCH — row retained; suppressed values did not become zero.

### Check 3: New-year charter re-key and parent collapse

- Bronze: 2025 CSV, 783/0103 = 27/16/59.26, 783/0210 = 38/28/73.68; parent `DISTRICT` 783/ALL = 65/44/67.69.
- Transform path: `_assert_parent_rows_equal_school_sums` and `_rekey_parent_coded_charters` (lines 454–584).
- Gold: 7830103/0103 and 7830210/0210 school rows at 0.5926 and 0.7368; matching one-school district rows under 7830103 and 7830210; no 783 parent row. The 2024 school and district rows already used these seven-digit keys.
- Result: MATCH — 27+38=65 and 16+28=44; two source parent rows become three source-backed charter rows across 782/783 without duplicating a student count.

### Check 4: Earlier merge and derived rollup

- Bronze: 2008 `School Level`, two 721/2574 Westside rows 241/61 and 140/30. Four rows with a district but no school ID total 226/42; the fully orphaned Renaissance row is 28/0.
- Transform path: `_transform_era4_2008` (lines 669–805) and `_derive_aggregates` (lines 388–437).
- Gold: Westside 381/91 and 0.2388451444; state 81,569/31,443, equal to the source `State Level` sheet and district sum. Renaissance is absent.
- Result: MATCH — real duplicate cohorts are summed, and the source's own state-total exclusion is reproduced.

## Notes

- The source's 2004 state row is higher than the itemized school sum by 134 graduates and 87 eligible graduates. This is a documented source discrepancy; both published and derived levels remain faithful to their inputs.
- The 2008 published `System Level` and `State Level` sheets are pre-aggregations, not additional atomic input; the independently computed state total matches `State Level`.
