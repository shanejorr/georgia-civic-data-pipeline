# Data Review: premature_death_ypll_tract

**Date**: 2026-10-30
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 17 confirmed / 0 refuted / 0 unverifiable of 17 registered
**Must-fix count**: 0
**Blocker**: none

## Summary

The topic's claims about the small-cell mask, complementary suppression, state reconciliation, and row shape were independently recomputed from bronze and all held. The gold file is a faithful 1:1 copy of the published tract YPLL values with the documented NULLing applied; no required fixes or open judgments remain.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year`, `county_fips`, `tract_geoid` is unique: `DUPLICATES: 0`; 13,980 rows; years `[2005, 2010, 2015, 2020, 2025]`.

**P2 — Vocabulary anti-joins.** No categorical columns; no mappings; contract enums are year only and match gold exactly.

**P3 — Marker and sentinel scan.** No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `0-4`) survive in any gold string column; `county_fips` is NULL on all 13,980 rows.

**P4 — Reverse column lineage.** Gold columns: `year` from filename/title window; `tract_geoid` from bronze `Geography`; `num_ypll_75` from bronze `\nNumber of YPLL 75`; `county_fips` is the documented NULL placeholder. All traceable.

**P5 — Ledger anchors.** Manifest: `total_bronze` 13,980, `total_gold` 13,980, 5 years. Actual gold rows: 13,980; rows per year: 2,796 each; distinct tract GEOIDs: 2,796. Matches.

## Shadow Recomputation

**R1 — Row ledger.** Read bronze `ypll75_*.xlsx` directly: 2,796 tract rows per window, 13,980 total. Gold has 13,980 rows. Expansion factor 1.0; no filtering. MATCH.

**R2 — Category tally.** No categorical fields; GEOID set matches the 2,796-tract dimension exactly (FK check: 0 missing). MATCH.

**R3 — Metric totals and masking.** Independently recomputed from bronze:

- Published YPLL sums per window: 3,380,215.0 / 3,482,170.5 / 3,514,062.5 / 3,946,201.0 / 4,426,981.5 — equal to the pinned `STATE_YPLL_75` values (diff 0.0 each).
- Deaths `0-4` tracts per window: 23 / 14 / 15 / 15 / 15.
- Gold NULLs per year: 32 / 22 / 24 / 26 / 26.
- Primary mask mismatches (YPLL NULL not where deaths are `0-4`, or YPLL non-NULL where deaths are `0-4`): 0.
- The 48 "mismatches" above are exactly the complementary-suppression cells (9 / 8 / 9 / 11 / 11 per window). MATCH.

**R4 — Extremes reachability.** Bronze YPLL global max 6,023.5 (2025, tract 13245010207) appears as gold max. Bronze YPLL min 0.5 (2025) is in a `0-4` deaths tract and correctly NULLed. No bronze extreme is silently dropped and no gold extreme lacks a bronze source. MATCH.

**R5 — Aggregate reconciliation.** No aggregate rows are built; the claim is that tract rows only are served. Verified: `county_fips` non-null count = 0, no county/state rows. MATCH.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Rows are tract rows only; no county or Georgia rows. | P4, P5, R5, contract quality check `tract_rows_only` | CONFIRMED | `county_fips` NULL on 13,980/13,980 rows; `tract_rows_only` validation pass. |
| C2 | docstring | `year` is each window's end year: 2005, 2010, 2015, 2020, 2025. | P1, R1 | CONFIRMED | Gold distinct years: `[2005, 2010, 2015, 2020, 2025]`; 2,796 rows per year. |
| C3 | docstring | `county_fips` is NULL on every row (health two-FK layout). | P3 | CONFIRMED | `county_fips` non-null count = 0. |
| C4 | docstring | YPLL is NULL wherever the tract's deaths are `0-4` in the same window. | R3 | CONFIRMED | 0 primary-mask mismatches; primary NULLs match deaths `0-4` counts (23/14/15/15/15). |
| C5 | docstring | OASIS's own `0-4` YPLL cells all lie in tracts whose deaths are `0-4`. | R3 | CONFIRMED | 0 YPLL `0-4` cells outside deaths `0-4` tracts. |
| C6 | docstring | Before the mask, published tract YPLL sums to OASIS's Georgia YPLL exactly. | R3 | CONFIRMED | Sums equal pins to 0.0 in all five windows. |
| C7 | docstring | Complementary suppression: in 48 county-windows with exactly one `0-4` tract, the tract with the fewest published deaths (ties: least YPLL, then GEOID) is also NULL. | R3 | CONFIRMED | Recomputed 48 secondary cells; all 48 are NULL in gold; no county-year has exactly one NULL tract. |
| C8 | docstring | 12 zero-population tracts keep YPLL where OASIS placed 5+ deaths. | dimension probe | CONFIRMED | 1 tract in 2005 and 2 tracts in 2010 have non-NULL YPLL among the 12 zero-population GEOIDs. |
| C9 | docstring / contract | YPLL values are in half-year steps. | R3, contract quality check `ypll_in_half_years` | CONFIRMED | 0 half-year violations in bronze; 0 violations in gold; quality check pass. |
| C10 | docstring / contract | Every served YPLL value is > 0. | R4, contract quality check `published_ypll_positive` | CONFIRMED | Min non-NULL YPLL ranges 9.0–101.5 across windows; quality check pass. |
| C11 | docstring / contract | No county and window has exactly one NULL tract among two or more tracts. | R3, contract quality check `no_lone_null_tract_in_a_county` | CONFIRMED | 0 such county-years; quality check pass. |
| C12 | contract | Each of the 5 years has one row per 2020 tract (2,796). | P1, P5, contract quality check `every_tract_in_every_window` | CONFIRMED | 2,796 rows per year; 2,796 distinct GEOIDs; FK check 0 missing. |
| C13 | contract | `tract_geoid` values are valid 2020 Georgia tracts. | P4, FK check | CONFIRMED | All gold GEOIDs exist in `data/gold/_dimensions/tracts.parquet`. |
| C14 | docstring | Georgia YPLL totals are pinned from `dtt_mortality`, not re-read at transform time. | R3 | CONFIRMED | Independent bronze recomputation matches pinned `STATE_YPLL_75` exactly. |
| C15 | docstring | `deaths_*.xlsx` is read only for the mask; `avg_age_*.xlsx` is not read. | transform code audit | CONFIRMED | `read_windows` reads `ypll75` and `deaths` measures only; `check_file_set` verifies `avg_age` files exist but they are not ingested. |
| C16 | contract | Limitations describe the mask, window semantics, non-summability, and complementary suppression. | cross-read contract + probes | CONFIRMED | All prose elements match the recomputed figures (48 county-windows, 14–23 masked tracts per window, half-year steps, 2001-2005 to 2021-2025). |
| C17 | contract | `null_meaning` says a NULL can stand for 0 or more; never filled in. | cross-read contract + R3 | CONFIRMED | Contract `null_meaning` states this explicitly; bronze proves some `0-4` cells are true zeros. |

## Code Findings

The implementation was audited after the claim register was finalized. No refutations were found; the code cleanly implements the verified claims.

- **`fill_null(MAX_SMALL_CELL_DEATHS)`** in `check_ypll_against_deaths` (`transform.py:258`): used only for a defensive upper-bound check (`YPLL <= 74.5 * max(4, deaths)`). The dangerous case (a real death count > 4 being overwritten) does not occur because `deaths` is only NULL where bronze shows `0-4`. Verified safe.
- **`fill_null(False)`** in `apply_secondary` (`_tract_maps.py:566`): flags non-secondary rows. Safe by construction.
- **`how="full", coalesce=True`** in `check_same_suppression` (`_tract_maps.py:437`): validation-only full join; any mismatch fails the run. Safe.
- **`how="inner"`** joins between YPLL and deaths frames (`transform.py:232`, `_tract_maps.py:491`): the two measures have identical tract sets, so no row loss; `validate="1:1"` on the transform join enforces this.
- **`how="left"`** join to county tract counts (`_tract_maps.py:505`): every tract GEOID's first five digits map to a valid county; 0 lone-`0-4` county-windows had `tracts == 1`. Safe.
- **No `strict=False` casts, `replace_strict(..., default=...)`, or silent fallback columns** were found in the topic transform or the helper it depends on.

## Notes

- `_validation.json`: `passed: true`; all 20 checks pass, including `tract_rows_only`, `every_tract_in_every_window`, `ypll_in_half_years`, `published_ypll_positive`, and `no_lone_null_tract_in_a_county`.
- `schema_hash`: `103478682b042b9a659f2cc3d699beed4f6c0e0a312ce2d249dcdbfe114c2909`.
- Preconditions: transform mtime before manifest generation; validation timestamp after manifest generation; 0 unacknowledged `read_loss` events.
- This review did not read `data-review-claude.md` or `data-review-codex.md` before finalizing the claim register and probes.
