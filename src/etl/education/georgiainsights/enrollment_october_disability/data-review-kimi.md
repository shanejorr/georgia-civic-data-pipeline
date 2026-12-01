# Data Review: enrollment_october_disability

**Date**: 2026-09-05
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS JUDGMENT
**Claims**: 38 registered / 36 confirmed / 0 refuted / 2 unverifiable-pending-judgment
**Must-fix count**: 0
**Blocker**: none

## Summary

All quantitative claims about the data survived independent recomputation from bronze: row counts, expansion factor 17, category mappings, yearly metric totals, and extremes all match gold and the manifest. The source's suppression rule (`*` → NULL, counts < 10) is correctly applied and enforced by contract checks. The one open issue is a design-level contradiction between the transform and `bronze-data-structure.md`: the transform publishes disability type as a `demographic` foreign key, while the structure doc specifies it should be a topic-local `disability_category` fact-categorical with a `student_count` metric. Both designs are internally consistent and the data is accurate, but the divergence needs a human decision because the structure doc is treated as the ground-truth inventory.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed natural key `['year', 'district_code', 'school_code', 'demographic']`; result: `DUPLICATES: 0` — grain holds.

**P2 — Vocabulary anti-joins.** Gold distinct `demographic` values are exactly the contract enum; no bronze values seen outside the map; no enum values missing from gold. Result: no fabrication or stale-contract signals.

**P3 — Marker and sentinel scan.** Scanned all Utf8 columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`; result: `scan complete` with zero marker survivors. `num_students` is `Int64` with 29,598 nulls (matching total suppressed cells).

**P4 — Reverse column lineage.** Gold columns `year`, `district_code`, `school_code`, `demographic`, `num_students` all trace to filename metadata, `System ID`, constant NULL, or the unpivoted 17 disability columns. `System Name` is correctly dropped as a dimension attribute. Result: every column traceable.

**P5 — Ledger anchors.** Actual gold rows: 48,246 = manifest `total_gold`: 48,246. Distinct gold years: 2014–2026 = manifest `years_processed`: 13. Per-year gold counts match manifest for all 13 years.

## Shadow Recomputation

**R1 — Row ledger.** Recomputed from raw bronze files (4 preamble + 1 header lines removed): parsed rows match manifest `bronze` per year; `parsed × 17` matches manifest `gold` per year; expansion factor is exactly 17.0 for every year.

| Year | Bronze rows | Expected gold | Manifest gold | Match |
|------|-------------|---------------|---------------|-------|
| 2014 | 201 | 3,417 | 3,417 | yes |
| 2015 | 201 | 3,417 | 3,417 | yes |
| 2016 | 206 | 3,502 | 3,502 | yes |
| 2017 | 209 | 3,553 | 3,553 | yes |
| 2018 | 213 | 3,621 | 3,621 | yes |
| 2019 | 213 | 3,621 | 3,621 | yes |
| 2020 | 216 | 3,672 | 3,672 | yes |
| 2021 | 222 | 3,774 | 3,774 | yes |
| 2022 | 223 | 3,791 | 3,791 | yes |
| 2023 | 227 | 3,859 | 3,859 | yes |
| 2024 | 235 | 3,995 | 3,995 | yes |
| 2025 | 235 | 3,995 | 3,995 | yes |
| 2026 | 237 | 4,029 | 4,029 | yes |

**R2 — Category tally.** Bronze disability codes are exactly the 17 columns `AUT`, `BL`, `D`, `DB`, `EBD`, `HH`, `MID`, `MoID`, `OHI`, `OI`, `PID`, `SDD`, `SI`, `SID`, `SLD`, `TBI`, `VI`. Mapped gold values are exactly the 17 snake_case values in the contract enum; `unmapped_count` = 0.

**R3 — Metric totals.** Summed non-suppressed bronze cells per year and compared to gold `num_students` sums; all 13 years match exactly (e.g., 2014: 187,100; 2026: 240,858).

**R4 — Extremes reachability.** Bronze non-null count: 18,648; bronze min: 10, max: 10,526. Gold non-null count: 18,648; gold min: 10, max: 10,526. Bronze global extremes are reached in gold.

**R5 — Aggregate reconciliation.** No aggregate rows are synthesized; every `(year, district_code)` block in gold has exactly 17 rows. `school_code` is uniformly NULL; no state or school detail files exist. District-block completeness check passes: 0 blocks with ≠ 17 rows.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Single era, one District file per year; all 13 files share one post-strip column set. | R1 + file read | CONFIRMED | All files have identical 19-column set after stripping. |
| C2 | docstring | Year exists only in filename/preamble; no year column in data. | File inspection | CONFIRMED | Row 5 headers are `System ID`, `System Name`, 17 disability codes. |
| C3 | docstring | Raw data-line count equals parsed row count for all 13 files. | R1 | CONFIRMED | `data_lines == parsed` for every year (e.g., 2026: 237 == 237). |
| C4 | docstring | District-only topic; no state/school rows; System IDs are 3-digit or 7-digit only. | ID scan + R5 | CONFIRMED | 184 3-digit + 68 7-digit codes; no other shapes; all `school_code` NULL. |
| C5 | docstring | `*` is the only suppression marker; true count is below 10 (possibly zero). | P3 + bronze scan | CONFIRMED | No marker survivors; 29,598 `*` cells become NULL. |
| C6 | docstring | Source never publishes literal `0`; every non-suppressed value ≥ 10. | Bronze scan | CONFIRMED | 0 literal `"0"` cells; all non-suppressed values ≥ 10. |
| C7 | docstring | `DB` (deaf_blind) is 100% suppressed in all 13 years. | Bronze scan + gold scan | CONFIRMED | 2,838 deaf_blind rows in gold, all `num_students` NULL. |
| C8 | docstring | Suppressed cells become NULL; rows preserved. | Gold null tally | CONFIRMED | 29,598 nulls in gold = 29,598 `*` cells in bronze. |
| C9 | docstring | No published total column / no `all` category. | Enum scan + R5 | CONFIRMED | Only 17 disability values; no `all`; every block has 17 rows. |
| C10 | docstring | Disability modeled as `demographic` FK; 17 codes map 1:1 to demographics dimension; no `all` row. | P2 + FK check | CONFIRMED | All 17 values resolve in `demographics.parquet` with `demographic_category='disability'`. |
| C11 | docstring | `HH` = Hard of Hearing (not Hospital/Homebound); `BL` = Blind (not Blind/Low Vision). | Mapping inspection | CONFIRMED | Map emits `hard_of_hearing` and `blind`; labels match demographics dim. |
| C12 | docstring | IDs 7991893/4/5 have blank `System Name` in 2014–2019; rows preserved. | Bronze + gold presence | CONFIRMED | Three codes appear only in 2014–2019 with non-suppressed counts. |
| C13 | docstring | No duplicate System IDs within a file; years do not overlap. | R1 + grain check | CONFIRMED | `data_lines == parsed` and P1 shows zero duplicates across all years. |
| C14 | docstring | No section 4b masks (no impossible values). | Bronze scan + R4 | CONFIRMED | Min 10, max 10,526; no out-of-range values. |
| C15 | manifest | 13 files processed, years 2014–2026. | P5 | CONFIRMED | 13 years present, no gaps. |
| C16 | manifest | Per-file bronze rows match structure doc. | R1 | CONFIRMED | 2014=201, ..., 2026=237. |
| C17 | manifest | Expansion factor exactly 17.0 per year. | R1 | CONFIRMED | All years `parsed × 17 = gold`. |
| C18 | manifest | Categorical mapping has 17 bronze → 17 gold values, `unmapped_count=0`. | R2 | CONFIRMED | Bronze codes exactly map keys; gold values exactly contract enum. |
| C19 | manifest | Metric stats per year: null_pct ~59–64%, min=10, max grows over years. | Gold recomputation | CONFIRMED | e.g., 2026 null_pct=63.71%, min=10, max=10,040. |
| C20 | manifest | Total bronze 2,838; total gold 48,246. | P5 | CONFIRMED | Matches actual parquet counts. |
| C21 | contract | Purpose/description: district-level, 17 categories, 2014–2026. | File + data inspection | CONFIRMED | Topic is district-only, 17 disability values, 13 years. |
| C22 | contract | Limitations accurate: suppression NULLs, district-only, deaf_blind 100% suppressed, no grade breakdown, state schools drop after 2019. | Multi-probe | CONFIRMED | All statements verified in probes above. |
| C23 | contract | `null_semantics`: `suppressed_to_null=true`, `zero_is_real=true`. | Bronze scan | CONFIRMED | No literal 0 published; `*` covers <10 including possible zero. |
| C24 | contract | Year range 2014–2026, no gaps. | P5 | CONFIRMED | All 13 consecutive years present. |
| C25 | contract | Enum contains exactly 17 disability values. | P2 | CONFIRMED | Gold values = enum values. |
| C26 | contract | `num_students` is `count`, key metric, NULL means suppressed. | Column inspection + R4 | CONFIRMED | `Int64`, ≥10 when non-null, NULL matches bronze `*`. |
| C27 | contract | `school_code` always NULL. | Gold scan | CONFIRMED | `unique school_code values: [None]`. |
| C28 | contract | `district_block_complete_17_categories` quality check holds. | R5 | CONFIRMED | 0 blocks with ≠ 17 rows; validation passed. |
| C29 | structure | Year is filename-only; FTE year = gold year. | Filename/preamble check | CONFIRMED | All 13 filename years match preamble years. |
| C30 | structure | Header on row 5, 4 preamble rows. | File inspection | CONFIRMED | `skip_rows=4` parses correctly. |
| C31 | structure | Column-header whitespace stripped. | Code audit | CONFIRMED | `df.rename({c: c.strip() for c in df.columns})` present. |
| C32 | structure | `System ID` cast to Utf8 then `zfill(3)`. | ID scan | CONFIRMED | 3-digit codes zero-padded; 7-digit codes preserved. |
| C33 | structure | Blank `System Name` only for 7991893/4/5 in 2014–2019. | Bronze scan | CONFIRMED | Only those IDs have blank names and only in those years. |
| C34 | structure | No state-aggregate rows. | R5 | CONFIRMED | No `state` detail file; all rows have `district_code` populated. |
| C35 | structure | No school-level data. | R5 | CONFIRMED | No `schools` detail file; `school_code` always NULL. |
| C36 | structure | Wide bronze format unpivoted to tidy long format. | R1 + R2 | CONFIRMED | 17 columns → one `demographic` + one `num_students`. |
| C37 | structure | Disability category should be a topic-local `disability_category` fact-categorical, not a `demographic` FK. | Design comparison | UNVERIFIABLE / NEEDS JUDGMENT | Structure doc says `disability_category`; transform uses `demographic`. Both resolve; see Judgment Call 1. |
| C38 | structure | Gold metric should be `student_count`, not `num_students`. | Design comparison | UNVERIFIABLE / NEEDS JUDGMENT | Same design conflict as C37; see Judgment Call 1. |

## Code Findings

The transform implementation was inspected after the claim register and probes were complete. It contains good failure-loud guards for the failure modes recomputation cannot see:

- **Missing bronze columns** (`_transform_file_frame`, lines 295–301): raises if any of `System ID`, `System Name`, or the 17 disability columns are absent. Verified safe — all files contain them.
- **Bad System ID shapes** (`_transform_file_frame`, lines 308–314): raises for IDs not matching `^(\d{3}|\d{7})$`. Verified safe — all IDs are 3 or 7 digits.
- **Nonconforming cells** (`_transform_file_frame`, lines 320–329): raises if any disability cell is not digits or `*`. This protects the subsequent `strict=False` cast on line 354 from silently coercing a new marker to NULL. Verified safe — only digits and `*` exist in bronze.
- **`replace_strict(..., default=None)`** (`_transform_file_frame`, line 370): an unknown disability code would map to NULL. Verified safe — all 17 bronze codes are in `DISABILITY_CATEGORY_MAP` and `unmapped_count=0`.
- **`pl.lit(None).cast(pl.Utf8).alias("school_code")`** (`_transform_file_frame`, line 350): intentional constant NULL for the district-only topic, matching education domain convention.
- **`deduplicate_by_detail_level`** (`main`, lines 446–452): runs as drift protection even though no duplicates exist; tie-break prefers the row with a reported count. Safe because collision guard runs first.

No silent-failure construct was found whose dangerous input actually exists in bronze.

## Required Fixes

None.

## NEEDS JUDGMENT

### Judgment Call 1: Disability category column semantics — `demographic` FK vs. topic-local `disability_category`

- **Severity if confirmed**: MEDIUM
- **Suspicion**: The transform publishes the 17 IDEA disability categories in a column named `demographic` and treats them as a foreign key to the global `demographics` dimension. The topic's own `bronze-data-structure.md` explicitly classifies this axis as a topic-specific `disability_category` fact-categorical and specifies the metric should be named `student_count`, not `num_students`.
- **Evidence available**:
  - `bronze-data-structure.md` §"Disability category is a fact-categorical, not a demographic": "There is no `demographic` column at all in this fact table because the population is fixed (students receiving special-education services)." It names the column `disability_category` and the metric `student_count`.
  - `transform.py` docstring: "Disability is modeled as a `demographic` FK. The 17 IDEA category codes ... are published in the `demographic` column as an FK into the global demographics dimension's `disability` demographic_category."
  - The global `demographics.parquet` dimension does contain all 17 values with `demographic_category='disability'`, so the FK is resolvable.
  - Validation passes, including the `demographics` check and the `foreign_keys` check.
  - No data accuracy errors: row counts, totals, and mappings are all correct.
- **Why uncertain**: Both designs are internally consistent. The `demographic` FK design makes the topic joinable with other education topics on the same dimension and is supported by the existing dimension table. The `disability_category` design matches the bronze-data-structure author's intent that disability type is not a demographic breakdown of a general student population but a categorical split of a fixed special-education population. The structure doc is treated as the ground-truth inventory for the review, so a direct contradiction is a finding, but it is not a data-accuracy defect.
- **Location**: `transform.py` `STANDARD_COLUMNS` (lines 194–201), `_emit_contract_and_readme` column declarations (lines 526–622), and the module docstring (lines 67–75).
- **If confirmed, suggested fix**: If the structure-doc design is preferred, change `demographic` → `disability_category` and `num_students` → `student_count` in `STANDARD_COLUMNS`, the unpivot code, and the `write_data_dictionary` call; remove the `demographic` FK block from the contract (it will be auto-derived as a plain categorical instead of an FK). If the transform design is preferred, update `bronze-data-structure.md` to reflect the actual gold schema and explain why disability type is treated as a demographic dimension value.

## Notes

- `schema_hash`: `12b4db534db42ba58a3efa248df57ac8c049ab7af5270b4fbc9691a4d1460195`
- Validation: 19 pass / 0 fail / 0 warning; `passed: true`.
- This review did not read `data-review-claude.md`, `data-review-codex.md`, or any prior `data-review-kimi.md` before the claim register and probes were finalized.
- All probes used fresh polars code against raw bronze CSVs and gold parquet; no transform functions were imported or executed as evidence.
