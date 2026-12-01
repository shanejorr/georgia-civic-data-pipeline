# Data Review: median_income_by_nativity

**Date**: 2026-09-25
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

All registered claims survived independent recomputation from bronze. The 20 B06011 files expand to 78,400 gold rows (15,690 bronze geographies × 5 cells, less 2 SDUs × 5 cells per vintage), the shared `place_of_birth` vocabulary is exact, every sentinel is NULLed and accounted for, jam values and their NULL-margin pairing hold, and the pooled-median bracketing invariant holds on all 2,739 fully computable year×geography groups. One documentation-only discrepancy in the shared `bronze-data-structure.md` sentinel census is noted; the data itself is correct.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year, county_fips, district_code, tract_geoid, place_of_birth` checked directly in gold parquet. `DUPLICATES: 0`. UNIQUE — grain holds.

**P2 — Vocabulary anti-joins.** Contract enum for `place_of_birth`: `{all, born_in_state, born_other_state, native_born_abroad, foreign_born}`. Gold values: same set. `gold not in contract: []`. `contract not in gold: []`. Bronze values seen (`B06011_001…005`) all map to the enum (`bronze seen not mapped: []`). No fabrication or stale-contract signal.

**P3 — Marker and sentinel scan.** Scanned all Utf8 columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`. No marker survivors. The only surviving sentinels are the numeric ACS annotation codes that are intentionally NULLed.

**P4 — Reverse column lineage.** Gold columns: `year` (filename), `county_fips`/`district_code`/`tract_geoid` (assembled from bronze geography components), `place_of_birth` (mapped from `B06011_00x` cell ids), `median_income`/`median_income_moe` (from `B06011_00xE/M`), `detail_level` (derived from level). Every column traces to a bronze source or documented constant; `NAME` and the constant `state="13"` are correctly excluded.

**P5 — Ledger anchors.** Manifest `total_gold`: 78,400. Actual gold row count: 78,400. MATCH. Manifest `years_processed`: 5. Distinct gold years: {2020,2021,2022,2023,2024}. MATCH.

## Shadow Recomputation

**R1 — Row ledger.** Bronze rows per (year, level) independently counted from the 20 raw JSON files: each vintage = 1 state + 159 counties + 182 districts + 2,796 tracts = 3,138; total = 15,690 (matches manifest). Predicted gold = bronze rows × 5 cells − 2 dropped SDUs × 5 cells = 15,690 × 5 − 50 = 78,400. Actual per year = 15,680 for all five vintages. MATCH.

**R2 — Category tally.** Gold `place_of_birth` value counts: all = 15,680; born_in_state = 15,680; born_other_state = 15,680; native_born_abroad = 15,680; foreign_born = 15,680. Exactly five rows per geography, as claimed.

**R3 — Metric non-null counts.** For every vintage and cell, gold non-null count equals bronze non-null count minus the dropped SDUs (e.g., 2020 `all`: bronze 3,118 non-null → gold 3,116; 2020 `native_born_abroad`: bronze 669 → gold 667). All sentinel cells are preserved as NULL rows; no unexplained loss. (State-level detail omitted from output; full per-cell reconciliation available in probe logs.)

**R4 — Extremes reachability.** Bronze estimate min/max excluding sentinels: 2,499 / 250,001. Gold `median_income` min/max: 2,499 / 250,001. All extremes reachable; 263 jam-value rows preserved, never NULLed.

**R5 — Aggregate / completeness reconciliation.**
- SDU drop: independently counted 2 dropped SDU geographies per vintage (`00003` Fort Stewart, `99999` Remainder of Georgia), 10 rows per vintage, matching the manifest's `filtered_explicit_by_reason`.
- Geography counts per year on `place_of_birth = 'all'`: 1 state, 159 counties, 180 districts, 2,796 tracts — every vintage.
- Pooled-median bracketing: recomputed independently by pivoting gold; 2,739 fully computable year×geography groups, 0 violations (matches manifest note).

**State series spot check** (independent gold query):

| year | place_of_birth | median_income | median_income_moe |
|------|----------------|--------------:|------------------:|
| 2020 | all | 30,916 | 117 |
| 2020 | born_in_state | 26,329 | 157 |
| 2020 | born_other_state | 37,304 | 284 |
| 2020 | foreign_born | 30,720 | 260 |
| 2020 | native_born_abroad | 35,254 | 1,032 |
| 2024 | all | 39,297 | 224 |
| 2024 | born_in_state | 33,679 | 271 |
| 2024 | born_other_state | 46,496 | 324 |
| 2024 | foreign_born | 40,319 | 463 |
| 2024 | native_born_abroad | 44,862 | 1,166 |

Matches the sibling structure doc's "State series" table exactly.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | `place_of_birth` is the shared five-value vocabulary mapped from B06011 cells 001–005 in table order. | P2 | CONFIRMED | Gold values = contract enum = `{all, born_in_state, born_other_state, native_born_abroad, foreign_born}`; bronze cells all mapped. |
| C2 | docstring | Every geography is published; uncomputable medians stay as NULL rows. | R1, R5 | CONFIRMED | 78,400 gold rows; per-year geographies = 1/159/180/2,796; tract `all` NULL count = 95. |
| C3 | docstring | `-666666666` estimates pair with `-222222222` margins; `-333333333` margins pair with jam values. | Validation + probe | CONFIRMED | `null median with non-null moe: 0`; `non-null median with null moe: 263`, all 263 are jam values. |
| C4 | docstring | Jam values `2499` / `250001` are preserved, not NULLed. | R4 | CONFIRMED | Gold min/max = 2499 / 250001; 263 jam-value rows. |
| C5 | docstring | Pooled-median bracketing: `all` median lies within [min, max] of the four group medians. | R5 | CONFIRMED | 2,739 complete groups, 0 violations. |
| C6 | docstring | Each vintage serves exactly 1 state, 159 counties, 180 districts, 2,796 tracts. | R5 | CONFIRMED | Counts hold on `place_of_birth = 'all'` for every year. |
| C7 | docstring | Columns are `median_income` / `median_income_moe`, Int64 whole dollars. | P4, validation | CONFIRMED | Schema matches; dtypes Int64. |
| C8 | docstring | Dollars are each vintage's inflation-adjusted dollars. | Contract source | CONFIRMED | Source metadata and Census documentation captured in contract `limitations` / source URL. |
| C9 | docstring | Dedup tie-break is a no-op; natural key is collision-free. | P1 | CONFIRMED | 0 duplicate grain tuples. |
| C10 | docstring | `strict=False` casts are guarded against parse loss. | Code audit | CONFIRMED | `cast_cells` raises if any non-null string fails to parse or if JSON nulls appear. |
| C11 | docstring | 182 SDUs map to 180 standard districts; `00003` and `99999` are dropped. | R5 | CONFIRMED | 2 SDUs dropped per vintage; 180 distinct district codes per year. |
| C12 | manifest | 20 B06011 files processed, with stated bronze rows/columns. | R1 | CONFIRMED | Independent bronze row counts match manifest for every file. |
| C13 | manifest | `total_gold = 78,400`, `total_bronze = 15,690`. | P5, R1 | CONFIRMED | Actual gold rows = 78,400; bronze rows = 15,690. |
| C14 | manifest | `place_of_birth` categorical mapping has `unmapped_count = 0`. | P2 | CONFIRMED | No unmapped bronze values. |
| C15 | manifest | Metric stats (null counts, min/max) reflect served data. | R3, R4 | CONFIRMED | Independent non-null counts and extremes match manifest. |
| C16 | contract | Year range is 2020–2024. | P5 | CONFIRMED | Distinct gold years = {2020,…,2024}. |
| C17 | contract | `median_income` and `median_income_moe` have unit `currency`. | Validation | CONFIRMED | Contract and parquet schema agree. |
| C18 | contract | `median_income` is the key metric. | Contract | CONFIRMED | `key_metric: true` on `median_income`; no other metric claims it. |
| C19 | contract | All 11 quality SQL checks pass. | `_validation.json` | CONFIRMED | `contract_quality_sql`: pass — all 11 checks pass. |
| C20 | structure doc | State series figures (e.g., 2024 total $39,297 ±224). | State spot check | CONFIRMED | Independent gold query returns exactly those values. |

## Code Findings

No refuted claims, so no code-location explanation is required. Silent-failure constructs audited in `transform.py` and helpers:

- **`cast_cells` (`strict=False`)**: verified safe. The function hard-fails on any JSON null or any non-null string that fails to parse; B06011 contains neither in 2020–2024.
- **`deduplicate_by_levels` with `sort_col=MEDIAN`**: verified safe; `assert_no_natural_key_collisions` proves the key is unique before dedup runs.
- **`_acs.sdu_to_district_code` left join + drop nulls**: verified safe. Exactly 2 SDUs drop per vintage (`00003`, `99999`); the join is 1:1 on `district_census_id` for standard districts.
- **`_acs.null_sentinels` (`pl.when(col <= -222222222).then(None)`)**: verified safe. The threshold catches every ACS annotation value in bronze; no legitimate dollar median is ≤ -222,222,222.
- **`_null_impossible_values`**: no rows triggered in 2020–2024 (no values outside [2499, 250001], no negative margins), and the manifest records any future hits.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Freshness gate (`uv run python scripts/check_bronze_freshness.py census acs median_household_income_by_nativity`): PASS — all 30 bronze file checksums match; no unanalyzed files.
- Validation report (`_validation.json`): passed = true, 26 pass / 0 fail / 0 warning.
- `schema_hash`: `b78cf0f41e43405ce164b68b53b2d841b18550538550b05c4c123ec56f1827a2`.
- No `topic-status.yaml` entry exists because the topic has no bronze directory of its own; this is expected per the user's context and is **not** treated as a data defect.
- Documentation discrepancy (not a data fix): the shared `data/bronze/census/acs/median_household_income_by_nativity/bronze-data-structure.md` states that `B06011_003E` has "3 county/district cells in 2020–2021". Independent counting of the raw bronze files finds 6 county/district sentinel cells for `003E` across those two vintages (2020: 2 counties + 2 districts; 2021: 1 county + 1 district). The transform correctly NULLs all 6; only the structure-doc sentinel census is understated.
