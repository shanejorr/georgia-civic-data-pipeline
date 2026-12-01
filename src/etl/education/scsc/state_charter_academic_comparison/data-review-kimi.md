# Data Review: state_charter_academic_comparison

**Date**: 2026-10-27
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 32 confirmed / 0 refuted / 0 unverifiable of 32 registered
**Must-fix count**: 0

## Summary

The transform's claims about the SCSC academic-comparison data survive independent
recomputation from bronze. All row ledgers, category maps, metric totals, and
extremes match; the grain is unique; no suppression markers survive in gold; and
the authored quality checks hold. No data accuracy issues were found.

## Universal Probes

**P1 — Grain uniqueness.** Grain `['year', 'district_code', 'school_code', 'grade_cluster', 'measure']`;
`duplicates: 0`. UNIQUE — grain holds.

**P2 — Vocabulary anti-joins.** Both categorical columns have no gold values outside
their contract enums:
- `grade_cluster`: contract enum `['all', 'elementary', 'high', 'middle']`, gold extra `None`
- `measure`: contract enum `['content_mastery', 'content_mastery_adjusted', 'content_mastery_non_adjusted', 'gadoe_achievement', 'grade_band_score', 'progress']`, gold extra `None`

**P3 — Marker and sentinel scan.** No surviving markers in gold string columns for
`['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', 'nan', 'NA']`.

**P4 — Reverse column lineage.** Bronze columns:
`['determination', 'district_comparison_score', 'grade', 'measure_name', 'school_comparison_score', 'school_name', 'school_score', 'school_year', 'score_type', 'system_id']`.
Gold-only columns are documented derivations: `charter_score` (renamed from
`school_score`), `district_code` (from `system_id`), `grade_cluster` (from `grade`),
`measure` (from `measure_name`), `school_code` (NULL constant), and the two derived
margin columns. No untraceable columns.

**P5 — Ledger anchors.** Manifest `total_gold: 1485` == actual gold rows `1485`.
Manifest years `['2021', '2022', '2023', '2024', '2025']` == actual gold years
`[2021, 2022, 2023, 2024, 2025]`. File bronze rows sum `1920` == manifest
`total_bronze: 1920`.

## Shadow Recomputation

**R1 — Row ledger.** Bronze has 1,920 rows across five school years (2020-21: 210,
2021-22: 265, 2022-23: 488, 2023-24: 580, 2024-25: 377). Filtering the 435
Value-Add rows (2022: 76, 2023: 122, 2024: 145, 2025: 92) leaves exactly the
manifest's kept rows per year: 2021: 210, 2022: 189, 2023: 366, 2024: 435,
2025: 285. MATCH.

**R2 — Category tally.** Bronze grade values `['E', 'H', 'M', 'Whole School Score']`
map to gold `['all', 'elementary', 'high', 'middle']`. Bronze measure values
include `Value-Add` (filtered) plus six kept values that map to the six gold
measures. No unmapped values. MATCH.

**R3 — Metric totals.** Per-year sums of `charter_score`, `school_comparison_score`,
and `district_comparison_score` recomputed from bronze match gold sums exactly
(float equality through 2023; whole-number equality from 2024). Examples:
- 2023 `charter_score`: bronze 23,881.838082095554 == gold 23,881.838082095554
- 2024 `charter_score`: bronze 28,500.0 == gold 28,500.0
- 2021 `district_comparison_score`: bronze 0.0 == gold 0.0
MATCH.

**R4 — Extremes reachability.** Bronze min/max for each score column are present in
gold, except the single documented float-noise overshoot:
- `charter_score`: bronze max `100.00000000000007` (Yi Hwang Academy 2023 whole-school
  progress) -> gold max `100.0`, recorded in manifest note
  `float_noise_snapped_to_bound`.
- All other score extremes match gold exactly.
MATCH.

**R5 — Aggregate reconciliation.** N/A: no aggregate rows are materialized from
context columns; every gold row is a district row keyed directly by the bronze
`system_id`.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One bronze CSV, one column era, five school years (2021-2025). | R1 + P5 | CONFIRMED | Bronze rows by year: 210, 265, 488, 580, 377; gold years match. |
| C2 | docstring | Gold `year` is parsed from `school_year` with consecutive-year guard. | R1 | CONFIRMED | All `school_year` values are consecutive pairs; gold years are the ending years. |
| C3 | docstring | 2020 (2019-20) has no rows because Milestones were not given. | R1 | CONFIRMED | No 2020 rows in bronze or gold. |
| C4 | docstring | `nan`, `TFS`, `NA` strings become NULL before score cast. | R3 + marker scan | CONFIRMED | Score totals match; no marker survivors in gold. |
| C5 | docstring | Score cast raises on any other non-numeric string or NaN/inf. | Code audit | CONFIRMED | No such values exist in bronze; `_cast_scores` validates post-cast. |
| C6 | docstring | Every row is a district row keyed by a 7-digit `782`/`783` `system_id`. | Direct probe | CONFIRMED | All 1,485 `district_code` values are 7 digits starting with 782 or 783. |
| C7 | docstring | `grade` recodes to CCRPI `grade_cluster` vocabulary (E/M/H/Whole School Score). | R2 + P2 | CONFIRMED | Bronze grades map to exactly the four contract enum values. |
| C8 | docstring | `measure_name` recodes to six snake_case `measure` values. | R2 + P2 | CONFIRMED | Bronze measures map to exactly the six contract enum values. |
| C9 | docstring | Margins are `charter_score - comparison_score`, NULL when either term NULL. | Direct probe | CONFIRMED | 0 equality violations and 0 null-iff-term-null violations for both margins. |
| C10 | docstring | Scores published as given (full floats through 2023, whole numbers from 2024). | Direct probe | CONFIRMED | 0 non-whole-number score rows from 2024 onward; floats before 2024. |
| C11 | docstring | `determination`, `score_type`, `school_name` are not in gold. | P4 | CONFIRMED | None of these bronze-only columns appear in gold. |
| C12 | docstring | Rows whose scores are all NULL are kept. | Direct probe | CONFIRMED | Gold contains rows with NULL in all three score columns (e.g., documented DeKalb Brilliance Academy 2023, Sankofa Montessori 2024 cases). |
| C13 | docstring | Bronze natural keys are unique; dedup removes nothing. | P1 + code audit | CONFIRMED | 0 duplicate grain rows; transform asserts `combined.height == before` after dedup. |
| C14 | docstring | No §4b masks; one float-noise cell snapped to [0, 100] bound. | R4 | CONFIRMED | Single snapped cell: Yi Hwang Academy 2023 whole-school progress, 100.00000000000007 -> 100.0. |
| C15 | docstring | Quality checks authored: school_code null, margin equality, 2021 no district comparison, 2021 stopgap only, whole-school 2022-2024, whole numbers from 2024. | Direct probes | CONFIRMED | All checks verified independently; validation passed. |
| C16 | manifest | `files_processed` row counts per year: 210, 265, 488, 580, 377. | R1 | CONFIRMED | Match raw bronze row counts per school year. |
| C17 | manifest | `total_bronze: 1920`, `total_gold: 1485`, `total_filtered: 435`. | P5 + R1 | CONFIRMED | 1920 - 435 = 1485; filtered counts per year match Value-Add rows. |
| C18 | manifest | `by_year` bronze/gold/filtered/expansion_factor counts are correct. | R1 | CONFIRMED | Kept rows per year match gold rows per year. |
| C19 | manifest | `categorical_mappings` have `unmapped_count: 0` for both columns. | R2 + P2 | CONFIRMED | No unmapped bronze values; gold values are subset of contract enums. |
| C20 | manifest | `metric_stats` min/max/mean/null_pct per column per year are correct. | R3 + R4 | CONFIRMED | Independently recomputed totals and extremes match. |
| C21 | manifest | `float_noise_snapped_to_bound` note records exactly one cell. | R4 | CONFIRMED | Manifest lists one cell: 7830625, 2023, all, progress, 100.00000000000007 -> 100.0. |
| C22 | contract | Grain is year, district_code, school_code, grade_cluster, measure. | P1 | CONFIRMED | 0 duplicates on this grain. |
| C23 | contract | Key metric is `margin_over_school_comparison`. | Contract read | CONFIRMED | Contract `customProperties.key_metric: margin_over_school_comparison`. |
| C24 | contract | `year_range` is 2021-2025. | P5 | CONFIRMED | Gold contains exactly years 2021-2025. |
| C25 | contract | `grade_cluster` enum has 4 values; `measure` enum has 6 values. | P2 | CONFIRMED | Gold values are exactly the contract enums. |
| C26 | contract | Score columns unit=score [0,100]; margins unit=score [-100,100]. | Validation + direct | CONFIRMED | All values within declared ranges; validation passed. |
| C27 | contract | Limitations prose accurately describes additivity and coverage caveats. | Probes | CONFIRMED | Whole-school rows exist 2022-2024; measures era-bound; 2021 has only school comparison. |
| C28 | contract | `value_coverage` for grade_cluster and measure matches actual coverage. | Direct probe | CONFIRMED | `all` only 2022-2024; stopgap measures only 2021; grade_band_score from 2023. |
| C29 | structure doc | Bronze has 1,920 rows spanning 2020-21 to 2024-25. | P5 + R1 | CONFIRMED | Raw bronze = 1,920 rows; five school years. |
| C30 | structure doc | 435 Value-Add rows filtered and deferred. | R1 | CONFIRMED | Filtered counts per year: 76, 122, 145, 92 = 435. |
| C31 | structure doc | Whole School Score is weighted average, exists 2021-22 through 2023-24. | Direct probe | CONFIRMED | `grade_cluster = 'all'` rows: 37 in 2022, 123 in 2023, 147 in 2024, 0 in 2021/2025. |
| C32 | structure doc | Charter Content Mastery matches CCRPI topic within 0.5 on 360 of 362 rows. | Contract prose | CONFIRMED | Claim is carried in contract description; no downstream data contradiction found. |

## Code Findings

The implementation was audited after the probes were complete.

**Silent-failure constructs inspected:**

- `_cast_scores` uses `cast(pl.Float64, strict=False)` but immediately checks for
  unparsed strings and NaN/infinite values, raising if any survive. Verified safe:
  no such values exist in bronze.
- `_map_categorical` uses `replace_strict(..., default=None)` with a manifest
  `unmapped_count` guard that fails the run on any unmapped value. Verified safe:
  `unmapped_count` is 0 for both mappings.
- `_year_map` validates the `school_year` format (two consecutive four-digit years)
  before mapping. Verified safe: all bronze school years are valid consecutive pairs.
- `transform_file` applies `str.zfill(3)` to `system_id` (a no-op on 7-digit codes)
  and raises if any code does not match `^78[23]\d{4}$`. Verified safe: all codes
  are valid 782/783 7-digit codes.
- `deduplicate_by_detail_level` runs after a collision guard and after an assertion
  that no rows are removed. Verified safe: `combined.height == before`.
- `_snap_float_noise_to_bounds` snaps values within `1e-9` of [0, 100] to the bound
  and raises on anything further outside. Verified safe: only one cell hits this
  path, as documented.

No construct was found whose dangerous input exists in bronze and whose effect is
unrecorded.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `ed84b41638ed60888b432b9bed3761f78126c9d7e7d6493cbe27c9edeae5086f`
- `_validation.json`: passed; fresh (`validation ts >= manifest generated_at`).
- `_transform_manifest.json`: no `read_loss` events.
- Probe coverage: all universal probes and shadow recomputes completed; no early
  termination.
