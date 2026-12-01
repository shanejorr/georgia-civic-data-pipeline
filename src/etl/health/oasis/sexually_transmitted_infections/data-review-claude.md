# Data Review: sexually_transmitted_infections

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review, round 2)
**Status**: NEEDS FIXES

## Summary

The values are right, and both fix passes landed as stated with nothing else moved.
- **First fix pass.** It masked exactly the 14 county-years round 1 proved over 20%: 785 counts, 738 crude rates and 277 age-adjusted rates, matching round 1's Fix 1 to the cell.
- **Second fix pass.** It masked 68 more: 61 settled from "straddles" and 7 whose total OASIS hides. It unmasked none and changed no non-race row and no Georgia row.
- **Bounds.** `_std.table_bounds` is verified three ways:
  - against an independent continuous LP on all 3,840 place-years (0 status, `r_lo` or `r_hi` differences);
  - by exhaustive enumeration of every whole-number filling on 338 place-years (all 98 straddles, all 9 hidden-total, Echols 2011, the 38 closest calls, and 240 random over/within), via a column-sum DP: 0 differences;
  - by a plain itertools product on 294 of them, which agrees with the DP.
- **Gold mask.** Gold's masked set equals the verified "over" set exactly: 3,024 = 3,003 county-years + 21 Georgia years. All 214,154 published race-group cells are either shown as bronze or masked by whole place-year.
- **Contract.** It regenerates from the current code exactly.

One LOW fix: the contract cannot see the mask in 2,123 of the 3,003 masked county-years, or in the converse direction. Two judgment calls:
- OASIS's infection identities prove 18 of the 98 "straddling" county-years over 20%, including the one behind the topic's quoted highest rate;
- the small race groups' 2021-2023 drops are uncaveated.

v1 parity: N/A (health).

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| infection | 11 | 11 | 0 | PASS (= contract enum; Congenital Syphilis filtered as `causes_kept_by_another_topic`) |
| demographic | 12 | 12 | 0 | PASS (11 gold values = contract enum) |

**infection:**
- All STD Except Congenital Syphilis → all; Chancroid → chancroid; Chlamydia → chlamydia; Gonorrhea → gonorrhea; LGV → lymphogranuloma_venereum.
- Syphilis primary, secondary, early non-primary non-secondary, late latency, unknown latency and neuro- → primary_syphilis, secondary_syphilis, early_non_primary_non_secondary_syphilis, late_latent_syphilis, unknown_latency_syphilis, neurosyphilis.

All correct, and the glosses match DefSTD as quoted in the contract.

**demographic:** All Races / All Sexes → all; Hispanic (All Races × Hispanic) → hispanic; the six races × Not Hispanic → white, black, asian, native_american, pacific_islander, multiracial; Race Unknown → race_unknown (derived: all − the seven); Male / Female. All correct.

**Row counts.**

| years | demographics | infections | rows a year |
|---|---|---|---|
| 2000-2005 | 9 | 11 | 15,840 |
| 2006-2007 | 9 | 10 | 14,400 |
| 2008 | 11 | 10 | 17,600 |
| 2009 | 10 | 10 | 16,000 |
| 2010-2013 | 11 | 10 | 17,600 |
| 2014-2023 | 11 | 9 | 15,840 |

Places are 160 in every year. The total is 386,240, equal to the parquet sum and the manifest's `total_gold`.

The drops match the manifest exactly: pacific_islander 13,760, multiracial 15,360, neurosyphilis 31,680, unknown_latency_syphilis 17,600. None of the dropped keys remains in gold.

## Column Coverage

| bronze | gold | status |
|---|---|---|
| Sexually Transmitted Infections | num_sti_cases | MAPPED |
| Sexually Transmitted Infection Rate | sti_case_rate_per_100k | MAPPED |
| Age-Adjusted Sexually Transmitted Infection Rate | age_adjusted_sti_case_rate_per_100k (key) | MAPPED |
| Population (dtt_population) | num_population | MAPPED |
| Unknown sex rows | — | CORRECTLY EXCLUDED (in all only; caveated) |
| Congenital Syphilis | — | CORRECTLY EXCLUDED (own topic) |

Prose fidelity. The fixed claims all verify:
- the Pacific Islander population is 3,492-4,924 (OASIS population module, 2000-2007), and multiracial 68,636-136,447;
- 41,836 rows have a published case outside race_unknown, 45,057 with it, 71 of them without the key metric, 44 of those Georgia rows with 1-4 cases;
- race_unknown is NULL on 15,226 rows and published on 22,298 county rows, 411 of them 1-4;
- Georgia's unknown share runs from 16% (2022) to 53% (2001);
- USAGE: "never compute it for a single row";
- the count description: "NULL is OASIS's suppression (never a hidden 0) … or on a race group our race mask, which can hide a 0";
- limitations: "adds no disclosure suppression of its own … its one quality mask … can NULL a published count, 0 included".

The cut (491 characters) carries the mask and "Georgia's race series starts in 2021".

## Value-Level Spot Checks

All checks used my own JSON decode (not `_dtt`, not `_std`). Log: `data/_scratch/health/decisions/reviews/sexually_transmitted_infections.r2.claude_rawtrace.log`.

| trace | bronze | gold | verdict |
|---|---|---|---|
| Max key metric | 2018 race-eth (Echols, Black, All STD…, Not Hispanic): n 8, crude 6015.04, adj 9140.59941; pop 133 | 8 / 6015.04 / 9140.59941 / 133 | MATCH (description quotes 9,140.6) |
| Max crude | 2013 sex (Chattahoochee, All STD…, Female): 250, 6021.19…, 4922.58…; pop 4152 | identical | MATCH |
| Max count | 2022 none (Georgia): 111,394, 1019.159, 1031.491; black 67,980, white 17,460, hispanic 6,770; male 49,723, female 61,652 | identical; race_unknown 18,080 (Georgia unmasked from 2021) | MATCH |
| Bounds-masked | 2011 Echols, all STIs (All Eth / Hisp / Not Hisp / Unknown): All Races 17 / 6 / -7 / -6; White 9 / -7 / -7 / -6; Black -7 / 0 / -7 / -6; Unknown race -6 / -6 / 0 / -6 | hispanic (published 6) → NULL; white and black (-7) NULL; race_unknown NULL | MATCH (round-1 Fix 1 case; enumerated 5r−A ∈ [18, 28]) |
| Hidden total, masked | 2020 Glascock: all -7; White -7 (0, -7, -6); Black -7 (0, -7, 0); Unknown race -6 | race rows NULL, zeros included; 5r−A = 6 on every filling | MATCH |
| Straddling, kept | 2000 Appling: all 76; All Races (-7, 57, -6); white 8; black 49 | white 8 / 61.43 / 66.66; black 49 / 1436.11 / 1246.37; asian 0 / 0.0 / NULL (adj -6) | MATCH (own-table range r 15-18, 19.7%-23.7%) |
| Ordinary 2023 | Fulton chlamydia: all 10,599; hispanic 469; white 898; black 6,889; asian 106; male 4,855; female 5,744 | identical (unmasked: 16-18% era) | MATCH |
| Ordinary 2005 | Bibb gonorrhea: all 669; white 16; black 279; asian 0; hispanic -7 | race rows NULL (Bibb 2005 masked); all, male 289, female 369 kept | MATCH |
| Ordinary 2014 | Chatham late latency: all 30; black 24; white 5 | race rows NULL (masked); race_unknown 1 (looser rule); sexes kept | MATCH |
| Georgia masked | 2019: all 94,978; black 53,876; white 15,054 | race rows NULL; race_unknown 21,266 | MATCH |
| Code -6 | 2022 Bartow, Pacific Islander, Chlamydia: n -6, rates -6 | NULL / NULL / NULL, pop 51 | MATCH |
| Code -5 | 2004 Georgia LGV: n 1, rates -5 | 1 / NULL / NULL | MATCH |

- **4c:** N/A. The year comes from the request.
- **4d:**
  - The state row is OASIS's Georgia row, which counts cases placed in no county.
  - `counties_within_georgia` (passes) is the feasibility screen, counting each hidden county all/sex cell as at least 1.
  - The no-county figures in the prose come from the manifest's `cases_in_no_county`.
- **4e:** N/A (each key is built once).

**The bounds, verified** (`…r2.claude_bounds.{py,log}`, `…r2.claude_bruteforce.parquet`, `…r2.claude_goldmask.log`):
- My decode equals round 1's `_dtt` extraction on all 32 cells of all 3,840 place-years.
- `_std.table_bounds` versus an independent `linprog` LP over the same identities shows 0 differences in status, `r_lo` and `r_hi`. The status counts are over 3,024, within 718, straddles 98.
- **Brute force.** Hidden cells take -7 → 1..4 and -6 → 1..cap, the boxes tightened by sound interval propagation.
  - Every filling meeting the 12 identities was enumerated by a DP over the race rows (state = partial column sums, exact) on 338 place-years: 150 over, 98 straddles, 90 within. That covers all 98 straddles, the 9 hidden-total place-years (7 over, 2 within: Echols 2000 and 2003), and 38 edge cases where 5r−A sits at exactly 1 (over) or 0 (within).
  - Result: 0 status differences, 0 `r`-range differences and 0 `5r−A`-range differences against the LP.
  - Naive `itertools.product` enumeration on 294 of them equals the DP.

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` pass (159 counties, 11 demographics).
- `schema_hash`: unchanged across both fix passes (no column or enum change).
- Freshness:
  - transform 05:31:21Z and `_std` 05:26Z, both before the manifest (05:32:31Z) and validation (05:32:31Z);
  - bronze gate PASS (155 + 271 files);
  - nothing modified since the commit (ecc0e398).
- **Masking audit.**
  - **No-population mask:** 3,386 per rate.
  - **Race mask:** 168,283 counts, 166,098 crude and 116,400 adjusted. These equal the round-1 contract plus the two passes' diffs exactly (163,722 + 785 + 3,776; 161,757 + 738 + 3,603; 114,312 + 277 + 1,811). It is recorded per column and year and described in all three `null_meaning`s.
  - **Run-time:** `check_count_nulls` proves the NULL total is the code totals + the race_unknown rule + the mask.
  - **Contract enforcement is partial** (Fix 1):
    - the 880 masked county-years with a published race_unknown are covered by `race_groups_masked_where_race_mostly_unknown`, which catches a planted un-NULLed Bibb 2005 count;
    - the 2,123 masked county-years with NULL race_unknown are not: un-NULLing Echols 2011 hispanic (6) passes every check;
    - nothing tests the converse: NULLing Fulton 2023 black chlamydia passes every check.
- **§15b:** otherwise complete. Checks cover:
  - the crude identity, the 1-4 withholding, rates only beside a count, zero → zero, no rate without population, and no county count of 1-4;
  - Georgia always published, its race NULLs only where masked;
  - the drops, the infection and race partitions with the 2015 rule, populations, counties within Georgia and the grid.
- v1 parity: N/A, no v1 baseline.

## Cross-Era Consistency

- NULL sweep: no era-localized all-NULL column.
- Georgia all-STI series 2000-2023: no ×10 jumps and no one-year spike or dip that reverts. The 2006 step (51,037 → 62,388) is on DPH's asks list, and the 2016 Grady and 2020 COVID breaks are pinned and caveated.
- Era boundaries hold:
  - the dropped stages (late latency 700 → 1,130 in 2014) and neurosyphilis (4 in 2005, then dropped);
  - multiracial and Pacific Islander rows begin in 2008 (3 and 11 cases), multiracial dropped again in 2009;
  - Georgia's race rows are masked 2000-2020 (22% in 2019-2020) and served 2021-2023 (16-18%).
- The fix passes, diffed against the two pre-fix snapshots (`std_tract/…_gold_before.parquet`, `…_before.parquet`), show only value → NULL changes on race rows of 14 + 68 county-years.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | three measures + population carried |
| Era routing | PASS | one shape; stage and group drops pinned and proven 0 (`apply_drops`) |
| Filter logic | PASS | every filtered row logged by reason; drops match the grid |
| Normalization maps | PASS | 11/11 infections, 12/12 groups |
| `strict=False` casts | PASS | decoder raises on count mismatch; codes explicit |
| Dedup | PASS | collision guard; no-op |
| Year extraction | PASS | from the request |
| Race mask (decision 3) | PASS (values); LOW (contract) | gold = verified "over" set; Fix 1 |
| Mask scope (own table only) | JUDGMENT | Judgment Call 1 |

## Asian / Pacific Islander and Mutual Exclusivity

- 2e: **PASS, split convention.** pacific_islander is a separate bucket (OASIS's own non-Hispanic Native Hawaiian or Other Pacific Islander), and asian is Asian only.
- 2f: **PASS, single convention.** There are 0 `asian_pacific_islander` rows.

## Required Fixes

### Fix 1: The contract cannot see the race mask in 2,123 masked county-years, or the converse anywhere
- **Severity**: LOW
- **Issue**: `race_groups_masked_where_race_mostly_unknown` tests the mask only where gold's race_unknown on `infection = 'all'` is published and over 20%. That covers 880 of the 3,003 masked county-years. The 2,123 measured on the bounds (race_unknown NULL) are untested. No check bounds where a race group's count may be NULL, so a published count NULLed outside the mask passes. The run-time `check_count_nulls` tests only the NULL total, so an un-NULL plus a stray NULL would cancel there too.
- **Evidence**: Planted mutations on a DuckDB view of gold (`…r2.claude_checks.log`):
  - un-NULL Echols 2011 hispanic all (bronze 6): **no check fires**;
  - NULL Fulton 2023 black chlamydia's count and rates: **no check fires**;
  - un-NULL Bibb 2005 white gonorrhea (16): `race_groups_masked_where_race_mostly_unknown` fires (1).
- **Location**: `quality_checks()` (`rt.unknown_race_check`, the only mask check)
- **Suggested fix**: List the masked place-years in the contract and check both ways against the list, as `_ypll.race_mask_checks` does:
  - every race-group figure NULL in a listed place-year;
  - a race-group count NULL elsewhere only where OASIS hides it. Gold cannot show codes, so that half is bounded by the `-7` rule: a county race count NULL outside the list implies the place-year's race_unknown is NULL, or the cell is 1-4.

  Same item as congenital_syphilis's round-2 LOW (its 16 place-years).

## NEEDS_JUDGMENT

### Judgment Call 1: OASIS's infection identities prove 18 of the 98 "straddling" county-years over 20%
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The bound reads only the place's own race × ethnicity table of all STIs. OASIS's infection tables add more identities:
  - from 2015 each race × ethnicity cell of `all` equals the sum of that cell over the infections, as the contract's `infections_add_to_all_from_2015` holds on gold;
  - before 2015, `all` is at least that sum.

  With them, 18 of the 98 left unmasked are surely over 20% and 10 surely within. Gold serves 949 race-group counts and 930 crude rates in those 18 county-years, the masked set's own kind of figure.
- **Evidence**: My own LP: 11 tables × 32 cells, each with its 12 identities, plus the infection identity, rounded inward (`…r2.claude_coupled.{py,log}`). Result: 18 over, 10 within, 70 still straddling. This reproduces the orchestrator's earlier probe (`std_tract/cause_coupled_sti.parquet`) exactly.
  - **Echols 2018** is the clearest case. Chlamydia's All Races row is 15 = 0 (Hispanic) + 9 (Not Hispanic) + Unknown, so its unknown-ethnicity cell is 6. Gonorrhea, secondary and early syphilis show 0 unknown ethnicity, and the unknown-race row's Not Hispanic cell is 0. So race_unknown is exactly 6 of 20: **30%**. That county-year holds the topic's highest key metric, black 9,140.6 on 8 cases, which the column description quotes.
  - The others: Appling 2000 (5r−A = 4), Miller 2000 and 2006, Randolph 2001, Dawson 2002, Rabun 2003, Talbot 2006, Pickens 2007, Schley 2009, Pulaski 2014, Stewart 2015, Wilkinson 2017, Monroe and Bartow 2019, Putnam and Troup 2020, Heard 2022.
  - The orchestrator's County Summary coupling (not re-derived here) settles 12 more or the same: 9 over, 3 within.
- **Why uncertain**: `src/etl/health/CLAUDE.md` states the scope on purpose ("The bound reads the place's own table only, not County Summary or the other causes"), written after that probe. The fix ledger has no ruling either way. Decision 3's wording is "above 20%", and round 1's analogous 14 county-years were a MEDIUM fix.
- **Location**: `_std.unknown_share_bounds` / `table_bounds`; `Capture` in `transform.py`
- **If confirmed, suggested fix**: Bound each place on its 11 infection tables jointly, adding the per-cell infection identity (equality from 2015, ≥ before). Optionally add County Summary = the counties' sum. Then update the 98 / 3,003 figures in limitations, CLAUDE.md and the highest-rate sentence. If declined, record the scope as a ruling in the ledger.

### Judgment Call 2: Georgia's small race groups fall sharply across 2021-2023, the only years its race rows are served
- **Severity if confirmed**: LOW
- **Suspicion**: Unmasked Georgia, all STIs:
  - multiracial 366 → 108 → 66;
  - native_american 148 → 103 → 63;
  - pacific_islander 67 → 61 → 34;
  - all STIs 106,467 → 111,394 → 109,777.

  OASIS's unknown-race (Not Hispanic) cell tripled the year before: 778 (2020) → 2,551 (2021) → 3,273 → 3,270. This looks like recording, and it sits on DPH's asks list ("the 2021–2022 STI race-group breaks"). Limitations caveat the 2019 race break but not this one, and Data Talk would present a falling trend.
- **Evidence**: Bronze Georgia race × ethnicity rows 2017-2023 and gold (Georgia race rows NULL 2000-2020).
- **Why uncertain**: It could be real. It is three years on small counts, and the cause is unconfirmed (our reading).
- **Location**: `limitations_text`
- **If confirmed, suggested fix**: One sentence after the cut: the small groups' 2021-2023 counts fall while all STIs hold steady, probably recording (our reading); don't read them as trends.

## Notes

- Codex PASS (0 must-fix) ran in parallel. Kimi was not run (out of credit).
- Mask outcomes (manifest `unknown_share_outcomes`):
  - exact 1,857;
  - masked 3,024 (21 Georgia years; 7 counties with a hidden total);
  - kept 718 (2 with a hidden total);
  - undetermined 98, by year as in the manifest.
- The unscaled `pooled_rates` per-N issue is the known platform item (`fix-weighted-rate-scale`), not a topic fix.
- Probes (read-only), all `data/_scratch/health/decisions/reviews/sexually_transmitted_infections.r2.claude_*`: `bounds`, `bruteforce`, `goldmask`, `golddiff`, `coupled`, `checks`, `sweeps`, `rawtrace`, `prose_regen` (`.py`, `.log`, `.parquet`, `.csv`).
