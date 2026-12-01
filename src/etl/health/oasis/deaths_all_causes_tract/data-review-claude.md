# Data Review: deaths_all_causes_tract

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Fresh review after decision 8 (complementary suppression, 2026-10-29). Gold is exactly bronze minus the
82 OASIS `0-4` / `*` cells and the 48 complementary cells: an independent openpyxl rebuild matches all
13,980 rows cell for cell (`num_deaths`, `avg_age_at_death` and the sibling's `num_ypll_75`: 0
mismatches), so nothing else moved, and no county-window is left with exactly one NULL. But the rule
covers only county-windows with exactly one `0-4` tract, and its premise that two or more `0-4` tracts
"already hide each one" fails: DeKalb 2001-2005's two hidden tracts are each exactly 4 deaths by
subtraction from the county topic, and in McIntosh 2001-2005 and Chatham 2016-2020 the county residuals
reveal one death and its age (Fix 1, HIGH). Data Talk's cut still tells the narrator a NULL means fewer
than 5 deaths (Fix 2, MEDIUM). v1 parity: N/A (health has no v1 baseline).

## Manifest Verification

Preconditions: transform mtime 2026-10-30T03:13:29Z < manifest `generated_at` 03:32:28Z <=
`_validation.json` 03:32:29Z (FRESH); `passed: true` (20 pass, 0 fail, 0 warning); `read_loss` absent
(0 events; the helper records raw = parsed = 2,796 per file).

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| (none) | 0 | 0 | 0 | N/A: `categorical_mappings` is `{}`; the topic has no categorical column |

- 2a-2d: N/A (no categoricals; the bronze report lists none).
- 2e Asian/PI conflation: N/A, no `demographic` column (gold columns: `year`, `county_fips`,
  `tract_geoid`, `num_deaths`, `avg_age_at_death`).
- 2f Mutual exclusivity: N/A, same reason.

Row-count reconciliation (manifest `row_counts`, checked against the parquet):

| Window (year) | Bronze rows | Gold rows | Filtered | Expansion | Parquet rows |
|---------------|-------------|-----------|----------|-----------|--------------|
| 2001-2005 (2005) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| 2006-2010 (2010) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| 2011-2015 (2015) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| 2016-2020 (2020) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| 2021-2025 (2025) | 2,796 | 2,796 | 0 | 1.0 | 2,796 |
| **Total** | 13,980 | 13,980 | 0 | | 13,980 (= manifest `total_gold`, = before the change) |

All five windows the structure doc lists are present. The `deaths_*` and `avg_age_*` files join 1:1 per
window; row counts are unchanged by decision 8 (cells NULLed, rows kept).

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| window (file name, checked against the title row) | `year` (window end year) | MAPPED |
| Geography | `tract_geoid` | MAPPED (2,796/2,796 resolve; FK check passes) |
| (none) | `county_fips` | NULL on every row (health two-FK layout), checked |
| `\nNumber of Deaths` (deaths_*.xlsx) | `num_deaths` | MAPPED |
| `\nAverage Age at Death` (avg_age_*.xlsx) | `avg_age_at_death` | MAPPED |
| `\nNumber of YPLL 75` (ypll75_*.xlsx) | (none) | CORRECTLY EXCLUDED (sibling topic; read only for the decision-8 tie-break) |
| title row, trailer | (none) | CORRECTLY EXCLUDED (checked, pinned; citation in contract `source`) |

No fabricated column. Contract prose fidelity: the year range, windows, `0-4` / `*` markers, the "12 of
the 15 `0-4` tracts of 2021-2025 had no residents" figure (manifest 12/15), and the served extremes
(16.8 and 87.8) all agree with bronze and gold. The new sentence "OASIS's county deaths and YPLL ...
equal the sum of the county's tracts" holds (below). The only drift is the NULL wording inside Data
Talk's cut and the two column descriptions (Fix 2).

## Value-Level Spot Checks

All quoted from the bronze `.xlsx` (openpyxl, row number in the sheet) beside gold
(`data/_scratch/health/decisions/reviews/deaths_all_causes_tract.claude_traces.log`).

Extremes first:

| Trace | Bronze | Gold | Verdict |
|-------|--------|------|---------|
| Global max deaths | `deaths_2021-2025.xlsx` row 1147, 13111050400 = 684; avg_age = 75.9 | 684 / 75.9 | MATCH |
| Global min deaths | `deaths_2001-2005.xlsx` row 2206, 13191110202 = 5; avg_age 63.6 | 5 / 63.6 | MATCH |
| Min served avg age | `avg_age_2001-2005.xlsx`, 13053020201 = 16.8 (deaths 6) | 16.8 / 6 (= `LOWEST_AVG_AGE` pin) | MATCH |
| Max avg age | `avg_age_2006-2010.xlsx`, 13121009607 = 87.8 (deaths 308) | 87.8 / 308 (= `HIGHEST_AVG_AGE` pin) | MATCH |
| Bronze min avg age (now complementary) | `deaths_2021-2025.xlsx` row 356, 13053020203 = 7, avg_age = 12 | NULL / NULL | MATCH (decision-8 cell, Chattahoochee 2021-2025) |
| Bronze 2011-2015 min (now complementary) | `deaths_2011-2015.xlsx` row 212, 13039010500 = 5, avg_age = 15.2 | NULL / NULL | MATCH (decision-8 cell, Camden) |

Ordinary traces, one per window (era = window; one era per measure):

| Window | Bronze (deaths row, deaths, avg_age) | Gold | Verdict |
|--------|--------------------------------------|------|---------|
| 2001-2005 | 13089023504, row 1020: 170, 61.2 | 170, 61.2 | MATCH |
| 2006-2010 | 13089023448, row 1018: 129, 61.8 | 129, 61.8 | MATCH |
| 2011-2015 | 13089023444, row 1014: 147, 59.5 | 147, 59.5 | MATCH |
| 2016-2020 | 13089023448, row 1018: 147, 65.7 | 147, 65.7 | MATCH |
| 2021-2025 | 13089023446, row 1016: 142, 67.4 | 142, 67.4 | MATCH |

Full-table rebuild (`deaths_all_causes_tract.claude_checks.py`, bronze read with openpyxl, not through
`_tract_maps`): expected = bronze value, NULL on the `0-4` cells and on an independently computed
decision-8 pick (fewest published deaths, then least YPLL, then GEOID, among the county's non-`0-4`
tracts, county from the tracts dimension). Output: `g_d: mismatches vs independent rebuild = 0`,
`g_a: ... = 0`, `g_y: ... = 0`. The independent pick is 48 cells, deaths 5-167, the same 48 the transform
NULLed. Before/after published sums move by exactly the complementary deaths: 2005 326,758 -> 326,391
(367), 2010 343,179 -> 343,025 (154), 2015 375,152 -> 374,878 (274), 2020 438,388 -> 438,104 (284), 2025
506,154 -> 505,748 (406). Every file's hash changed against `gold_sha_before.txt`, as expected (every
window has complementary cells).

- **4c Sentinel year attribution:** the only year source is the file name window, which the reader
  checks against the title row ("..., All Counties, 2021-2025") and `Window.year` = end year. PASS.
- **4d Aggregate rows / feasibility:** no derived rows. County-total screen against the county OASIS
  topics (`deaths_by_cause_nchs_rankable` and `premature_death_ypll_nchs_rankable`, `cause = 'all'`,
  `demographic = 'all'`, summed over each window's five years): `no-primary county-windows: 734 deaths
  equal: True`; `all county-windows YPLL county == bronze tract YPLL (0-4 as 0): True` (795). In the 48
  lone windows the residual (the `0-4` tract's true deaths) is 0 in 28, 1 in 4, 2 in 9, 3 in 2, 4 in 5;
  18 lone `0-4` tracts have non-zero YPLL, max 213 (Cobb 13067031113, 2001-2005), as the guide says.
- **4e Dedup tie-break:** N/A, windows do not overlap; one row per window x tract (grain check passes).
- **4f Suppression:** `deaths_2021-2025.xlsx` row 528, 13063980000 = `'0-4'`, avg_age `'*'`, YPLL 0.5
  -> gold NULL / NULL (and NULL YPLL in the sibling). `0-4` cells equal `*` cells cell for cell in every
  window (23/14/15/15/15), checked independently.

### Decision 8 verification

| Check | Result |
|-------|--------|
| Lone-`0-4` county-windows | 48 (9/8/9/11/11), as stated |
| Complementary cells NULL in deaths, average age and YPLL | yes; deaths NULL set == YPLL NULL set (130 = 82 + 48) |
| County-windows with exactly one NULL among 2+ tracts | 0 (deaths and YPLL; county taken from the dimension, not the GEOID) |
| Lone `0-4` tract alone in its county | 0 |
| Ties broken by YPLL | 2, reproduced |
| Rows unchanged | 13,980 |
| `masked_values` | 9/8/9/11/11 per column per window, 96 in all |
| Anything else moved | no (0 mismatches above) |

What the county topics still let a reader recover:

- **County-windows with 2+ `0-4` tracts (13; not covered by the rule):** DeKalb 2001-2005 residual 8
  over two cells capped at 4, so both are exactly 4; McIntosh 2001-2005 and Chatham 2016-2020 residual 1
  death with YPLL residual 3.5 and 14.5, so one death at 71 and one at 60. Fix 1.
- **Lone windows (the rule's own cells):** the pair total is `0-4` tract + complementary tract. In 4
  windows it is 5 (the `0-4` tract is a true 0); in 9 it is under 9, so the `0-4` tract's range narrows
  below 0-4 (Chattahoochee 2006-2010 true 3, bound 0-3; DeKalb 2006-2010 true 2, bound 0-3). No non-zero
  count is pinned exactly. Judgment Call 1.

## Validation Cross-Read

- `_validation.json`: 20 pass, 0 fail, 0 warning. `contract_parquet_schema`, `contract_quality_sql`
  ("All 9 contract quality checks pass", including the new `no_lone_null_tract_in_a_county`),
  `grain_uniqueness` and `foreign_keys` ("tract_geoid -> tracts: all 2796 keys resolve") pass.
- `schema_hash` eb1659b231fea5fdafb1c1930d8db19f288f7f7625dbb3c9b2cd031778f8e709, `version` 1.0.0: unchanged
  against the pre-decision contract (the diff touches only `limitations`, both `null_meaning`s, one
  quality-check description and the new check). Correct per the version policy (prose and quality checks
  are outside the hash).
- **§4b masking audit:** the one mask is `apply_secondary`. Recorded in `masked_values` per column and
  window with the reason; documented in both `null_meaning`s and `limitations` (after the Data Talk cut);
  range guards intact (`value_min` 0 / `value_max` 120 on the average, `published_deaths_at_least_five`,
  `num_deaths_non_negative`). The column `description`s were not updated (Fix 2). No impossible-value mask
  (an average outside 0-120 stops the run).
- **§15b coverage:** co-null (`deaths_and_average_age_suppressed_together`), the marker rule
  (`published_deaths_at_least_five`), the 0.1 step, completeness, tract-only and the lone-NULL check cover
  the real invariants. The lone-NULL check cannot see Fix 1 (it needs the county totals), so a fix there
  needs its own run-time guard.
- **v1 parity:** N/A, no v1 baseline (health domain).

## Cross-Era Consistency

- No overlap years (back-to-back windows).
- Cross-year NULL sweep: `num_deaths ok [32, 22, 24, 26, 26]`, `avg_age_at_death ok [32, 22, 24, 26, 26]`
  (OASIS `0-4` + complementary), no column near 100% NULL anywhere.
- Window-to-window published deaths: x1.051, 1.093, 1.169, 1.154; deaths-weighted mean age 69.03 -> 70.63.
  No >10x jump, no reverting level shift.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Two columns per file, both read; reader stops on a cell beyond column B |
| Era routing | PASS | File set pinned; window from name, checked against the title |
| Filter logic | PASS | No rows filtered; non-tract rows inside the data block stop the run |
| Normalization maps | N/A | No categoricals |
| `strict=False` casts | PASS | None; openpyxl keeps Excel types, anything but a number or the marker stops the run |
| Dedup keys + tie-break | PASS | No-op by construction (one row per window x tract, checked) |
| Year extraction | PASS | End year of the checked window |
| Complementary suppression scope | FLAG | Only `primary == 1` windows (Fix 1) |
| Complementary pick size | FLAG | Fewest deaths narrows the `0-4` range in 9 windows (Judgment Call 1) |
| §4b mask audit | PASS with Fix 2 | Recorded and in `null_meaning`; not in the column descriptions or Data Talk's cut |

## Required Fixes

### Fix 1: Complementary suppression misses county-windows with two or more `0-4` tracts
- **Severity**: HIGH
- **Issue**: `secondary_suppression` adds a complementary cell only where a county-window has exactly one
  `0-4` tract, on the premise that two or more `0-4` tracts already hide each one. They don't always:
  the county topics' window totals minus the published tracts give the hidden tracts' sum, and several
  sums pin the cells. This is a recovery of `0-4` tracts from county totals, which decision 8 was meant
  to rule out. It affects both tract topics: they share the NULL set.
- **Evidence**: run against `deaths_by_cause_nchs_rankable` and `premature_death_ypll_nchs_rankable`
  (`cause='all'`, `demographic='all'`, the window's five years summed) and this gold
  (`deaths_all_causes_tract.claude_multi.log`):
  - **DeKalb (13089), 2001-2005:** county deaths [4079, 4148, 4099, 4113, 3961], sum 20,400; published
    tract sum 20,392; residual 8 over two NULL tracts, 13089023115 (2020 population 1,395) and
    13089980000 (population 0). Each is at most 4, so each is exactly 4. No assumption needed.
  - **McIntosh (13191), 2001-2005:** residual deaths 1, residual YPLL 3.5 over 13191980000 and
    13191990000 (both population 0). So exactly one death, at 71 (75 - 3.5 - 0.5). The tract YPLL rule of
    2026-10-27 exists to stop exactly this.
  - **Chatham (13051), 2016-2020:** residual deaths 1, residual YPLL 14.5 over 13051980000 and
    13051990000: one death, at 60.
  - **Under one likely assumption:** the five water tracts (`...990000`: Camden, Chatham, Glynn,
    Liberty, McIntosh) are `0-4` for deaths and YPLL in every window. A reader who takes them as 0 also
    gets:
    - Liberty 2011-2015: tract 13179010103 (population 1,827) had exactly 3 deaths (YPLL 164.5);
    - Chatham 2021-2025: 13051980000 had 2 deaths (YPLL 36).
  - Of the 13 county-windows with 2+ `0-4` tracts, the rest reveal nothing non-zero: McIntosh
    2006-2025's residual is 0 (two true zeros); the others are 7 over 8 cells, 2 over 4, 6 over 2 (each
    2-4) and 3 over 2 (Fulton 2011-2015, with a special-use tract).
- **Location**: `src/etl/health/oasis/_tract_maps.py`, `secondary_suppression`:
  `lone = windows.filter(pl.col("primary") == 1)`. The prose that states the premise: the docstring
  ("a county-window with two or more `0-4` tracts already hides each one"), `secondary_null_meaning`,
  `secondary_sentence`, and the health guide's OASIS tract section.
- **Suggested fix**: decision 8 needs an extension, and the rule is Shane's call. Simplest: every
  county-window with any `0-4` tract gets one complementary cell (same pick), 13 more county-windows,
  61 in all. Each window then hides a tract of 5 or more deaths, so no residual pins a `0-4` cell or
  isolates one death's YPLL. Narrower: add a cell only where the residual pins a cell (residual = 4 x k,
  or residual 1 to 4 with every other hidden tract in the window water-only), or where the YPLL residual
  isolates one death. Either way:
  - check it at run time against the county totals (the transform does not read them now);
  - update the counts in `null_meaning`, `limitations` and the guide;
  - re-run both tract topics.

### Fix 2: Data Talk's cut and the column descriptions still say a NULL means fewer than 5 deaths
- **Severity**: MEDIUM
- **Issue**: Decision 8 adds 48 NULL cells that hold 5 to 167 deaths. Data Talk's narrator reads only the
  `limitations` cut and the short descriptions. The cut ends: "OASIS shows fewer than 5 deaths as '0-4',
  so those deaths and their average age are NULL." The complementary sentence comes after the cut. So a
  narrator shown a complementary tract would say it had fewer than 5 deaths. The served column
  descriptions say the same: `num_deaths`: "NULL where OASIS shows '0-4' (fewer than 5, possibly none)";
  `avg_age_at_death`: "NULL where OASIS shows '*' (fewer than 5 deaths)". Only `null_meaning` mentions the
  complementary cells.
- **Evidence**: `_truncate_at_sentence(limitations, 500)` printed the four opening sentences, ending at
  the '0-4' sentence above. Gold: 13053020203 (2021-2025, bronze 7 deaths) and 13039010500 (2011-2015, 5
  deaths) are NULL; the complementary cells hold 5-167 deaths (manifest `secondary_deaths_range`).
- **Location**: `transform.py` `limitations()` (fourth sentence) and `column_declarations()` (both
  `description`s).
- **Suggested fix**: word the fourth sentence so a NULL covers both cases, for example "Deaths and
  average age are NULL where OASIS shows fewer than 5 deaths ('0-4'), and in one more tract of some
  counties that we hide so the county total cannot reveal it." Keep it inside the cut (check with
  `_truncate_at_sentence`). Add the same clause to both column descriptions.

## NEEDS_JUDGMENT

### Judgment Call 1: The fewest-deaths pick narrows the hidden tract's range in 9 county-windows
- **Severity if confirmed**: LOW
- **Suspicion**: The complementary tract is the county's tract with the fewest deaths, often 5 to 8. The
  pair total (`0-4` tract + complementary) is then under 9. A reader who can tell the two NULLs apart
  (easy: the complementary tract has dozens of deaths in its other windows) bounds the `0-4` tract at
  0 to (total - 5) instead of 0 to 4.
- **Evidence available**: `deaths_all_causes_tract.claude_lone_windows.csv`:
  - 9 of 48 lone windows have a pair total under 9;
  - Chattahoochee 2006-2010: true 3, complementary 5, bound 0-3;
  - DeKalb 2006-2010: true 2, complementary 6, bound 0-3;
  - 4 windows total exactly 5 (Chatham 2011-2015, Fulton 2016-2020, Camden 2006-2010 and 2011-2015),
    pinning the `0-4` tract at 0, all true zeros;
  - no non-zero count is pinned.
- **Why uncertain**: Decision 8 names the fewest-deaths pick explicitly. A narrower range is not exact
  recovery, and the only exact values revealed are zeros.
- **Location**: `_tract_maps.secondary_suppression` (`candidates.sort("deaths", "ypll", "tract_geoid")`).
- **If confirmed, suggested fix**: pick the fewest-deaths tract with at least 9 deaths. The pair total is
  then at least 9, so every value 0-4 stays possible. Same tie-breaks. Re-run both topics.

## Notes

- `schema_hash` eb1659b231fea5fdafb1c1930d8db19f288f7f7625dbb3c9b2cd031778f8e709; version 1.0.0;
  validation 20/0/0; 9 quality checks.
- Scope of decision 8: it stops the platform's own tables from giving a lone `0-4` tract away. OASIS's
  Mapping Tool still publishes the complementary tracts' values, so anyone who combines OASIS's map with
  the county totals can still recover the lone tracts. Context, not a finding.
- Scratch (read-only scripts and logs), all in `data/_scratch/health/decisions/reviews/`:
  - `deaths_all_causes_tract.claude_checks.py` / `.log` (rebuild, decision-8 checks, county screen);
  - `deaths_all_causes_tract.claude_multi.py` / `.log` (Fix 1 traces);
  - `deaths_all_causes_tract.claude_traces.py` / `.log` (spot checks);
  - `deaths_all_causes_tract.claude_lone_windows.csv`.
- Neither county topic is approved or served yet, and neither are these tract topics. The recovery in
  Fix 1 becomes public only when both sides are served.
