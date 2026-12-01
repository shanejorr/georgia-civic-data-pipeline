# Data Review: state_charter_accountability_designations

**Date**: 2026-10-27
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 25 confirmed / 0 refuted / 1 unverifiable of 26 registered
**Must-fix count**: 0

## Summary

The transform's claims hold up under independent recomputation from bronze. The 240 bronze school-year rows expand to exactly 720 gold rows via the documented wide→long unpivot, every designation value maps cleanly, and all area/era vocabulary constraints are satisfied. The table is intentionally metric-free, so metric-only probes are skipped. One cross-topic consistency claim was not independently recomputed.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed on gold parquet.
- Full grain `['year','district_code','school_code','area','designation']`: **0 duplicates**.
- Coarser `year + district_code + area`: **0 duplicates**.

**P2 — Vocabulary anti-joins.**
- `area` values in gold ⊆ `{academic, financial, operations}`; enum values all present.
- `designation` values in gold ⊆ `{exceeds, meets, approaches, does_not_meet, varied, not_rated}`; enum values all present.
- Manifest `bronze_values_seen` ⊆ map keys for both `area` and `designation`; `unmapped_count = 0` for both.

**P3 — Marker and sentinel scan.** Scanned all gold string columns for `['*','**','***','TFS','N/A','ALL','Statewide']`.
- **No marker survivors** in gold.

**P4 — Reverse column lineage.**
- Gold columns `year, district_code, school_code, area, designation` all trace to bronze `school_year`, `system_id`, the three designation column names/values, or documented constants (`school_code = NULL`).
- Bronze columns classified as fact keys/categoricals all land in gold or are documented as excluded school attributes (`school_name`, `grades_served`, `address`, `city`, `zip`, `grade_band`, `charter_term`, `attendance_zone`).
- No untraceable gold column; no unaccounted bronze column.

**P5 — Ledger anchors.**
- Manifest `total_gold = 720`; actual gold rows = **720**.
- Manifest `years_processed = 6`; distinct gold years = **6** (`[2020,2021,2022,2023,2024,2025]`).

## Shadow Recomputation

**R1 — Row ledger.** Read bronze CSV independently and predicted gold rows per year as `bronze_rows × 3`:

| year | bronze rows | predicted gold | actual gold |
|------|-------------|----------------|-------------|
| 2020 | 30          | 90             | 90          |
| 2021 | 35          | 105            | 105         |
| 2022 | 37          | 111            | 111         |
| 2023 | 41          | 123            | 123         |
| 2024 | 49          | 147            | 147         |
| 2025 | 48          | 144            | 144         |

**Mismatches: 0.** `year` was recomputed as the ending year of `school_year` (`2024-2025` → 2025) and matched gold.

**R2 — Category tally.** Distinct raw values in `academic_designation`, `financial_designation`, and `ops_designation` were mapped to gold `area`/`designation` using the manifest maps. Result:
- Raw values: `Exceeds, Meets, Approaches, Does Not Meet, Varied, NA` plus empty cells.
- **Unmapped raw values: 0**.
- Per-year / per-area / per-designation counts from bronze match gold exactly (`count mismatches: 0`).

**R3 — Metric totals.** **Skipped.** This topic has no metric columns and no key metric by design (`designation` is a grain categorical). Counting schools is done by counting rows.

**R4 — Extremes reachability.** **Skipped.** No numeric metrics.

**R5 — Aggregate reconciliation.** **N/A.** The only row-level reshaping is wide→long; there are no derived aggregate rows.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One bronze file, one 13-column era, six school years. | P4 + P5 | CONFIRMED | One CSV; headers match `ERA_SIGNATURES`; years 2020–2025. |
| C2 | docstring/manifest | Wide→long unpivot gives 3x expansion (240 bronze → 720 gold rows). | R1 | CONFIRMED | Predicted vs actual gold rows per year match; total = 720. |
| C3 | docstring | `year` is the ending year of `school_year`. | R1 | CONFIRMED | Raw `2024-2025` → gold `2025`; all 6 years produced. |
| C4 | docstring/manifest | Designations recode strictly to lowercase/snake; empty/NA → `not_rated`. | R2 | CONFIRMED | 0 unmapped raw values; counts match gold. |
| C5 | docstring/contract | Exactly 33 `not_rated` academic rows: 30 in 2020, DeKalb 7830637 in 2023, Sankofa 7830646 in 2024, Excelsior 7830648 in 2025. | R2 + raw queries | CONFIRMED | `not_rated` by year: 2020=30, 2023=1, 2024=1, 2025=1; raw rows show `null`, `null`, `NA` respectively. |
| C6 | docstring | A NULL financial or operations cell would raise; none exist. | Raw null counts | CONFIRMED | `financial_designation` nulls = 0; `ops_designation` nulls = 0. |
| C7 | docstring/contract | `exceeds`, `varied`, `not_rated` occur only for `area = academic`. | Additional check | CONFIRMED | Rows with those designations outside academic = 0. |
| C8 | docstring/contract | `exceeds` and `varied` appear only from 2024. | Additional check | CONFIRMED | Rows with `exceeds`/`varied` and `year < 2024` = 0. |
| C9 | contract quality | Every 2020 academic row is `not_rated`. | Additional check | CONFIRMED | `year=2020 AND area=academic AND designation <> 'not_rated'` = 0 rows. |
| C10 | contract quality | Every school-year has all three areas. | Additional check | CONFIRMED | Group by `year, district_code` with `COUNT(DISTINCT area) <> 3` = 0. |
| C11 | contract quality | Exactly one row per `(year, district_code, area)`. | P1 | CONFIRMED | Duplicates on `year + district_code + area` = 0. |
| C12 | contract quality | `school_code` is always NULL. | Additional check | CONFIRMED | `school_code IS NOT NULL` = 0 rows. |
| C13 | contract | Grain `(year, district_code, school_code, area, designation)` is unique. | P1 | CONFIRMED | Full-grain duplicates = 0. |
| C14 | contract | 51 distinct state charter schools (district codes). | Additional check | CONFIRMED | `district_code` n_unique = 51 in both bronze and gold. |
| C15 | contract | Year range 2020–2025 with no gaps. | P5 | CONFIRMED | Gold years = `[2020,2021,2022,2023,2024,2025]`. |
| C16 | contract/structure doc | 2025 headline counts: 28 of 48 exceed/meet academic, 22 meet financial, 42 meet operations. | Additional check | CONFIRMED | Academic `exceeds`+`meets` = 28; total schools = 48; financial `meets` = 22; operations `meets` = 42. |
| C17 | contract/structure doc | Excelsior 7830648 2024-25 bronze academic cell is `NA` (download), conflicting with CPF report. | Raw query | CONFIRMED | Raw row: `academic_designation = NA`; gold row = `not_rated`. |
| C18 | contract/structure doc | DeKalb 7830637 2022-23 and Sankofa 7830646 2023-24 academic cells are empty/NA. | Raw query | CONFIRMED | Raw rows show `null` for both. |
| C19 | docstring/contract | No metric columns and no key metric by design. | Manifest + gold schema | CONFIRMED | `metric_stats` is `{}`; gold columns are only keys/categoricals. |
| C20 | manifest | `files_processed` records one file and per-year bronze rows summing to 240. | Raw counts | CONFIRMED | Bronze rows by year: 30, 35, 37, 41, 49, 48 (sum = 240). |
| C21 | manifest | `categorical_mappings` have `unmapped_count = 0`. | P2 | CONFIRMED | No bronze value outside map keys. |
| C22 | contract | `limitations` accurately describe metric-free shape, `not_rated` reasons, and era boundaries. | R1 + R2 + checks | CONFIRMED | All quantitative statements verified. |
| C23 | structure doc | `(system_id, school_year)` is unique in bronze. | Raw query | CONFIRMED | Duplicates = 0. |
| C24 | structure doc | School attribute columns are not in gold. | P4 | CONFIRMED | All 7 attribute columns documented as excluded; none appear in gold. |
| C25 | contract/structure doc | Every financial designation matches the one implied by sibling `state_charter_financial_performance` indicator totals. | Not recomputed | UNVERIFIABLE | Requires sibling-topic indicator aggregation and framework thresholds; not probed in this review. |
| C26 | docstring | Collision guard raises on divergent designations; dedup removes nothing. | Pipeline outcome | CONFIRMED | Validation passed; gold row count equals predicted; no full-grain collisions. |

## Code Findings

Opened `transform.py` after the register was final.

- `_require_populated` checks `financial_designation` and `ops_designation` for NULLs. Bronze has 0 NULLs in those columns, so the guard is currently a no-op but correctly fails if SCSC ever adds an empty/NA financial or operations cell.
- `_unpivot_designations` fills NULL `_raw_designation` with the visible label `(empty or NA)` before strict mapping. This is safe because only `academic_designation` can be NULL (the two required columns would have raised earlier).
- `map_categorical` uses strict maps (`AREA_MAP`, `DESIGNATION_MAP`). The manifest shows `unmapped_count = 0` for both, confirming no fallback/default path was taken.
- `assert_no_natural_key_collisions` treats `designation` as the value that must agree on `(year, district_code, school_code, detail_level, area)`. No collisions were found.
- `deduplicate_by_detail_level` would raise if it removed any rows; `combined.height == before` held.
- `null_aggregate_geography` follows the education domain rules (`detail_level = district` ⇒ `school_code = NULL`).
- No inner joins, `strict=False` casts, `coalesce` defaults, or `replace_strict(..., default=...)` fallbacks are present in the topic-specific code.

## Required Fixes

None.

## NEEDS_JUDGMENT

### Judgment Call 1: Cross-topic financial-designation equivalence
- **Severity if confirmed**: LOW (semantic consistency, not a data error in this table)
- **Suspicion**: The contract and `bronze-data-structure.md` claim every financial designation matches the one implied by the sibling topic `state_charter_financial_performance` indicator totals. This review did not independently recompute that equivalence.
- **Evidence available**: The claim is documented in `bronze-data-structure.md` §8 as having been verified against bronze on 2026-10-27; the sibling topic's bronze files exist.
- **Why uncertain**: Recomputing it requires reproducing the sibling topic's indicator aggregation and framework thresholds (which changed in 2023-24), which is outside the scope of a claims-first audit of this transform.
- **Location**: `contracts/education/state_charter_accountability_designations.odcs.yaml` description and `src/etl/education/scsc/state_charter_financial_performance/transform.py`.
- **If confirmed false, suggested fix**: Reconcile the two transforms and document any divergence in both contracts; do not change this topic to match the sibling unless the sibling is confirmed correct.

## Notes

- `_validation.json` passed with `passed: true`; manifest `generated_at` precedes validation timestamp; transform mtime precedes manifest generation.
- `read_loss`: 0 events.
- `metric_stats`: empty object (`{}`), consistent with the metric-free design.
- Schema hash in contract: `943b7ac448d370ab3c5e83be73d3ab2b1ef91a7377979b0272928b96f858733b`.
- Metric-only probes (R3, R4) were skipped as instructed because the topic has no metric columns and no key metric by design.
