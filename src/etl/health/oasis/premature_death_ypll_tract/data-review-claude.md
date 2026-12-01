# Data Review: premature_death_ypll_tract

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Fresh review after decision 8 (complementary suppression, 2026-10-29). Gold is exactly bronze YPLL with
the 82 `0-4`-deaths cells and the 48 complementary cells NULL. An independent openpyxl rebuild matches all
13,980 rows (`num_ypll_75`: 0 mismatches). The NULL set is the same 130 cells as in
`deaths_all_causes_tract`, and no county-window has exactly one NULL, so nothing else moved and the rule
landed as written. But the rule skips county-windows with two or more `0-4` tracts, where the county YPLL
topic still isolates one death's years lost:
- McIntosh 2001-2005: 3.5 years, one death at 71;
- Chatham 2016-2020: 14.5 years, one death at 60.

That is the harm the tract YPLL rule exists to prevent (Fix 1, HIGH, shared with the sibling). Data Talk's
cut still says a NULL means fewer than 5 deaths, and its NULL count is stale (Fix 2, MEDIUM). v1 parity:
N/A (no v1 baseline for health).

## Manifest Verification

Preconditions: transform mtime 2026-10-30T03:14:13Z, before the manifest `generated_at` 03:32:30Z, which
is before `_validation.json` 03:32:31Z (FRESH). `passed: true` (20 pass, 0 fail, 0 warning). `read_loss`
absent (0 events).

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| (none) | 0 | 0 | 0 | N/A: `categorical_mappings` is `{}`; no categorical column |

- 2a-2d: N/A (no categoricals).
- 2e Asian/PI: N/A, no `demographic` column (gold: `year`, `county_fips`, `tract_geoid`, `num_ypll_75`).
- 2f: N/A.

Row-count reconciliation:

| Window (year) | Bronze rows (ypll75_*.xlsx) | Gold rows | Filtered | Expansion | Parquet rows |
|---------------|-----------------------------|-----------|----------|-----------|--------------|
| 2001-2005 (2005) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| 2006-2010 (2010) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| 2011-2015 (2015) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| 2016-2020 (2020) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| 2021-2025 (2025) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| **Total** | 13,980 | 13,980 | 0 | | 13,980 (= manifest `total_gold`, unchanged by decision 8) |

The deaths files are read but not counted as bronze rows, only to locate the mask (the manifest note
`deaths_file_use`). This is correct: gold rows come from the YPLL files one-to-one.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| window (file name, checked against the title) | `year` | MAPPED |
| Geography | `tract_geoid` | MAPPED (2,796/2,796 resolve) |
| (none) | `county_fips` | NULL on every row, checked |
| `\nNumber of YPLL 75` | `num_ypll_75` | MAPPED |
| `\nNumber of Deaths` | (none) | CORRECTLY EXCLUDED (served by the sibling; read for the masks) |
| `\nAverage Age at Death` | (none) | CORRECTLY EXCLUDED (sibling; file set checked only) |
| title, trailer | (none) | CORRECTLY EXCLUDED |

Contract prose fidelity. These agree with bronze and gold:
- the half-year convention;
- that the tracts add up to Georgia's YPLL exactly before the mask (the bronze report's reconciliation
  table, and `YPLL_PINS`);
- the zero-population sentence, now "1 tract in 2001-2005, 2 tracts in 2006-2010". The 2011-2015 tract,
  Chatham 13051980000 with 5 deaths, is a complementary cell now. Before, the sentence also listed
  2011-2015.

Removing "(planned)" after `premature_death_ypll_nchs_rankable` is right: that topic is built. The drift
is in the NULL wording and count inside Data Talk's cut, `purpose` and the column description (Fix 2).

## Value-Level Spot Checks

Bronze quoted from the `.xlsx` (openpyxl), gold beside it
(`data/_scratch/health/decisions/reviews/deaths_all_causes_tract.claude_traces.log`,
`premature_death_ypll_tract.claude_checks.log`).

Extremes first:

| Trace | Bronze | Gold | Verdict |
|-------|--------|------|---------|
| Global max YPLL | `ypll75_2021-2025.xlsx`, 13245010207 = 6023.5 (deaths 459, row 2477) | 6023.5 (= manifest `largest`) | MATCH |
| Global min served YPLL | `ypll75_2001-2005.xlsx`, 13007960200 = 9 (deaths 13, row 17) | 9.0 | MATCH |
| 2021-2025 min, before vs after | before: 77.0 (Clarke complementary tract, YPLL 77) | now 101.5; the 77.0 tract is NULL | MATCH (decision 8) |

Ordinary traces, one per window:

| Window | Tract | Bronze YPLL | Gold | Verdict |
|--------|-------|-------------|------|---------|
| 2001-2005 | 13089023504 | 2734.5 | 2734.5 | MATCH |
| 2006-2010 | 13089023448 | 2112 | 2112.0 | MATCH |
| 2011-2015 | 13089023444 | 2514 | 2514.0 | MATCH |
| 2016-2020 | 13089023448 | 1704.5 | 1704.5 | MATCH |
| 2021-2025 | 13089023446 | 1492 | 1492.0 | MATCH |

Suppression traces (4f), one per kind:

| Kind | Bronze | Gold |
|------|--------|------|
| Small-cell mask (OASIS publishes YPLL on `0-4` deaths) | 13063980000, 2021-2025: deaths `'0-4'` (row 528), YPLL 0.5 | NULL |
| OASIS's own `0-4` YPLL | 13039990000, 2021-2025: YPLL `'0-4'`, deaths `'0-4'` | NULL |
| Complementary | 13053020203, 2021-2025: deaths 7, YPLL 437.5 | NULL |
| Complementary | 13039010500, 2011-2015: deaths 5, YPLL 296.5 | NULL |
| Zero-population tract kept | 13183980000, 2001-2005: deaths 20, YPLL 241.5 | 241.5 |
| Zero-population tract now complementary | 13051980000, 2011-2015: deaths 5, YPLL 107.5 | NULL |

- **Full-table rebuild:** expected = bronze YPLL, NULL where deaths are `0-4` or on an independently
  computed decision-8 cell. Result: `g_y: mismatches vs independent rebuild = 0`. Also
  `deaths NULL set == ypll NULL set: True 130 130`.
- **Every file hash changed** against `gold_sha_before.txt` (each window has complementary cells).
- **Served sums vs Georgia** (pins): the shortfall is 5,707.5 / 3,023.5 / 4,176.0 / 4,221.5 / 5,720.5
  years. That is the masked cells' YPLL, never stored.
- **4c Sentinel year attribution:** PASS (window from the checked file name and title).
- **4d Aggregate rows:** none built. County screen against `premature_death_ypll_nchs_rankable`
  (`cause = 'all'`, `demographic = 'all'`, five years summed): `all county-windows YPLL county == bronze
  tract YPLL (0-4 as 0): True` (795 county-windows). So the decision's premise holds for YPLL.
- **4e Dedup:** N/A (no overlap; one row per window x tract).

### Decision 8 verification

| Check | Result |
|-------|--------|
| Complementary cells | 48 (9/8/9/11/11), the same cells as the sibling, independently reproduced |
| `masked_values` | Small-cell: 11/4/5/5/5 (the published YPLL on `0-4` deaths). Complementary: 9/8/9/11/11. |
| NULL per window | 32/22/24/26/26 = deaths `0-4` (23/14/15/15/15) + complementary |
| County-windows with exactly one NULL among 2+ tracts | 0 (county from the dimension) |
| Lone windows: YPLL residual of the hidden pair | 75.0 to 1,853.5 years. With the pair's other tract at 5+ deaths, it does not isolate the `0-4` tract's YPLL. |
| Rows / anything else moved | 13,980 / no |

The docstring's example holds: Clayton 2021-2025, the `0-4` tract's 1 death and 0.5 years. That tract's
complementary tract has 39 deaths, so the pair's residual is 743.0.

## Validation Cross-Read

- `_validation.json`: 20 pass, 0 fail, 0 warning. `contract_parquet_schema`, `contract_quality_sql` ("All
  7 contract quality checks pass", including `no_lone_null_tract_in_a_county`), `grain_uniqueness` and
  `foreign_keys` pass.
- `schema_hash` 103478682b042b9a659f2cc3d699beed4f6c0e0a312ce2d249dcdbfe114c2909, the same as before the
  decision. `version` 1.0.0 is right: only prose and a quality check changed.
- **§4b masking audit:** two masks, the small-cell rule and the complementary cells. Both are in
  `masked_values` per window with reasons, and both in `null_meaning`. The complementary one is also in
  `limitations` (after the cut). Range guards intact: `num_ypll_75_non_negative`, `ypll_in_half_years`,
  `published_ypll_positive`. The column `description`, `purpose` and the cut sentence were not updated
  (Fix 2).
- **§15b coverage:** half-year step, positivity, tract-only, completeness and the lone-NULL check cover
  the table's invariants. Fix 1 needs a run-time guard against the county totals: no SQL on this table
  alone can see it.
- **v1 parity:** N/A, no v1 baseline.

## Cross-Era Consistency

- No overlap years.
- NULL sweep: 32/22/24/26/26 per window, no column near 100% NULL. Before decision 8 it was 23/14/15/15/15.
- Served YPLL sums by window: x1.031, 1.009, 1.123, 1.122. No >10x jump and no reverting shift.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | One value column per file, read by the checked reader |
| Era routing | PASS | File set pinned; window checked against the title |
| Filter logic | PASS | No rows filtered |
| Normalization maps | N/A | No categoricals |
| `strict=False` casts | PASS | None |
| Dedup keys + tie-break | PASS | No-op by construction |
| Year extraction | PASS | Window end year |
| YPLL-against-deaths guards | PASS | YPLL `0-4` only in `0-4` deaths tracts; never above 74.5 years per death (max 62.5 per death) |
| Complementary suppression scope | FLAG | Only county-windows with exactly one `0-4` tract (Fix 1) |
| Complementary pick size | FLAG | Shared with the sibling (Judgment Call 1). The YPLL residuals of lone pairs are 75+ years, so it is weaker here. |
| §4b mask audit | PASS with Fix 2 | Recorded, `null_meaning` updated; cut, `purpose` and description stale |

## Required Fixes

### Fix 1: Complementary suppression misses county-windows with two or more `0-4` tracts
- **Severity**: HIGH
- **Issue**: `secondary_suppression` protects only county-windows with exactly one `0-4` tract. With two
  or more, the county YPLL topic, summed over the window, minus the published tracts gives the hidden
  tracts' total years lost. The county deaths topic gives their total deaths. Where the deaths total is 1,
  the YPLL total is one person's years lost, which gives their age at death. Where the deaths total pins
  each cell, the counts are recovered outright. Decision 8 was meant to rule out both. The YPLL rule of
  2026-10-27 exists to stop one death's age being read.
- **Evidence**: `premature_death_ypll_nchs_rankable` and `deaths_by_cause_nchs_rankable` (`cause='all'`,
  `demographic='all'`, the window's five years summed) against this gold and the sibling's. Source:
  `deaths_all_causes_tract.claude_multi.log`.
  - **McIntosh (13191), 2001-2005:**
    - county YPLL [1037.0, 1252.5, 1065.0, 1334.0, 1100.0] sums to 5,788.5;
    - published tract YPLL is 5,785.0, so the residual is 3.5;
    - residual deaths: 1, over 13191980000 and 13191990000 (both no 2020 residents);
    - so one death at 71.
  - **Chatham (13051), 2016-2020:** residual deaths 1 and YPLL 14.5, over 13051980000 and 13051990000:
    one death at 60.
  - **DeKalb (13089), 2001-2005:** residual deaths 8 over two cells capped at 4. So 13089023115 and
    13089980000 each had exactly 4 deaths, 157.5 years between them.
  - **If the water tracts (`...990000`) are taken as 0** (they are `0-4` for deaths and YPLL in every
    window):
    - Liberty 2011-2015: 13179010103 had 3 deaths and 164.5 years;
    - Chatham 2021-2025: 13051980000 had 2 deaths and 36 years.
- **Location**: `src/etl/health/oasis/_tract_maps.py`, `secondary_suppression`. The window filter is
  `lone = windows.filter(pl.col("primary") == 1)`. The docstring's premise ("a county-window with two or
  more `0-4` tracts already hides each one") repeats in `secondary_null_meaning`, `secondary_sentence`
  and the transform docstring's decision 7.
- **Suggested fix**: the same as the sibling's Fix 1, one change in the shared helper. Extending decision 8
  is Shane's call. The simplest rule: every county-window with any `0-4` tract gets one complementary cell
  of 5+ deaths. That adds 13 county-windows, 61 in all. Narrower: only where the residual deaths pin a cell
  or equal 1, or where every other hidden tract is water-only. Check it at run time against the county
  totals, update the counts in `null_meaning` and `limitations`, then re-run both tract topics.

### Fix 2: The NULL wording and count inside Data Talk's cut, and in `purpose` and the column description, are stale
- **Severity**: MEDIUM
- **Issue**: Data Talk's narrator reads only the `limitations` cut. The cut's second sentence says: "YPLL
  is NULL wherever the tract had fewer than 5 deaths in the window (our mask, 14-23 tracts per window)".
  Since decision 8, 22-32 tracts per window are NULL, and 48 of them had 5 to 167 deaths. Told about a
  complementary tract, the narrator would say it had fewer than 5 deaths. `purpose` ("NULL where a tract
  had fewer than 5 deaths in a window") and the `num_ypll_75` description ("NULL where the tract had fewer
  than 5 deaths in the window (our small-cell mask)") say the same. Only `null_meaning` and the
  post-cut sentence mention the complementary cells.
- **Evidence**:
  - `_truncate_at_sentence(limitations, 500)` prints the three opening sentences, the second quoted above.
  - Gold has `NULL by year: {2005: 32, 2010: 22, 2015: 24, 2020: 26, 2025: 26}`.
  - The manifest has `secondary_deaths_range: [5, 167]`.
  - Complementary tract 13053020203 (2021-2025) has bronze deaths 7.
- **Location**: `transform.py` `limitations_text()`, the second sentence; the `description=` argument of
  `emit_contract()`; the `description` in `column_declarations()`.
- **Suggested fix**: state both reasons and the total count inside the cut, e.g. "YPLL is NULL where the
  tract had fewer than 5 deaths in the window, and in one more tract of some counties that we hide so a
  county total cannot reveal it (22-32 tracts per window), so tracts no longer add up to Georgia's total."
  Keep `check_limitations_cut` passing, and update `purpose` and the column description to match.

## NEEDS_JUDGMENT

### Judgment Call 1: The fewest-deaths pick narrows the hidden tract's range (shared with the sibling)
- **Severity if confirmed**: LOW
- **Suspicion**: The complementary tract is the county's fewest-deaths tract, often 5 to 8 deaths. In 9
  of 48 lone windows the hidden pair's deaths total is under 9. A reader who can tell the two NULLs apart
  then bounds the `0-4` tract tighter than 0-4. For YPLL the effect is small: the smallest pair residual
  is 75.0 years (Clayton 2001-2005), so the pair never isolates the `0-4` tract's years.
- **Evidence available**:
  - `deaths_all_causes_tract.claude_lone_windows.csv`;
  - Chattahoochee 2006-2010: true 3 deaths, bound 0-3;
  - in 4 windows the pair totals 5, which pins true zeros;
  - no non-zero count and no individual YPLL is pinned.
- **Why uncertain**: Decision 8 names the fewest-deaths pick. Only ranges narrow, and the only exact
  values revealed are zeros.
- **Location**: `_tract_maps.secondary_suppression`.
- **If confirmed, suggested fix**: pick the fewest-deaths tract with at least 9 deaths (same tie-breaks),
  in the shared helper. Then re-run both topics.

## Notes

- `schema_hash` 103478682b042b9a659f2cc3d699beed4f6c0e0a312ce2d249dcdbfe114c2909; version 1.0.0;
  validation 20/0/0; 7 quality checks.
- Stale text in code, not served: the transform docstring's decision 6 still says "(1 / 2 / 1 / 0 / 0
  tracts)". The served `limitations`, generated from gold, correctly drops 2011-2015.
- Decision 8 only stops the platform's own tables from revealing a lone tract. OASIS's Mapping Tool still
  publishes the complementary tracts' YPLL (and the small-cell YPLL the platform masks), so anyone
  combining OASIS's map with the county totals can recover them. Context, not a finding.
- Scratch, all read-only, in `data/_scratch/health/decisions/reviews/`:
  - `premature_death_ypll_tract.claude_checks.py` and `.log`;
  - the shared rebuild `deaths_all_causes_tract.claude_checks.py` and `.log` (both topics);
  - `deaths_all_causes_tract.claude_multi.log`;
  - `deaths_all_causes_tract.claude_traces.log`.
- Neither this topic nor the county YPLL topic is approved or served. Fix 1's recovery becomes public only
  when both are served.
