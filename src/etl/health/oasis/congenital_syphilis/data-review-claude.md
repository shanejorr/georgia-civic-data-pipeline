# Data Review: congenital_syphilis

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are right, and the second STD fix pass landed exactly as stated. I rebuilt all 39,520 rows from the raw OASIS JSON with my own decoder, applying the decisions and the two-event rule independently. Counts, rates and births match on 39,520 of 39,520 rows, with 0 rows missing on either side.

**The integer-program bounds hold.** `_std.table_bounds` agrees with two independent methods on all 366 place-years that have a hidden cell:
- a brute-force enumeration of every whole-number filling of OASIS's 32-cell race × ethnicity table: complete on all 366, no node limit hit;
- my own MILP formulation.

The statuses agree on 366 of 366, and the `race_unknown` ranges on all 40 place-years with a published total.

**The mask matches the stated counts.**
- 16 county-years are masked on cases: Fulton 2000, Gwinnett 2022 and 14 whose total OASIS hides (all `-7`, `race_unknown` ≥ 1).
- 97 are masked on births, exactly the births topic's set.
- None is masked on both, and Georgia never.
- Cobb 2021 straddles and stays.
- Zero-case place-years keep every 0 (21,580 race rows, 0 NULL).

**Nothing else moved.** Against the previous gold, the only changes are:
- 586 race-group zeros restored in the births-masked place-years;
- 90 newly masked published zeros and 82 rates on the new case-masked place-years;
- 591 race-group births set to NULL;
- 0 value-to-value changes.

The earlier review fixes are in place. Two LOW fixes remain: the race mask is missing from Data Talk's cut (every sibling carries it there), and the case half of the mask has no gold-side check that bites. v1 parity: N/A (health).

## Manifest Verification

Preconditions:
- Transform mtime 2026-10-30T05:25:58Z ≤ manifest 05:28:56.93Z ≤ validation 05:28:57.13Z: FRESH.
- `passed: true`; all 22 checks pass, no warnings.
- `read_loss` absent.
- Bronze freshness: PASS (155 STD + 271 birth checksums, no unanalyzed files).

| column | entries | bronze seen | unmapped | status |
|--------|--------:|------------:|---------:|--------|
| demographic | 12 | 12 | 0 | PASS |

**Map review:**
- All Races / All Sexes → all;
- All Races × Hispanic → hispanic;
- the six non-Hispanic races → white, black, asian, native_american, pacific_islander, multiracial;
- residual → race_unknown;
- Male / Female → male / female.

Every entry is correct; this map is unchanged since the 2026-10-30 review, which checked every entry. `gold_values_produced` (11) equals the contract enum.

**2e Asian/PI: PASS (split convention)**: "Native Hawaiian or Other Pacific Islander | Not Hispanic" is its own raw row. **2f: PASS (single convention).**

**Row counts.** Manifest: bronze 2,561,832 decoded rows, gold 39,520, filtered 2,522,312. Explicitly filtered rows plus 160 `race_unknown` rows a year give 1,440 (2000-2007), 1,600 (2009) and 1,760 rows a year (2008, 2010-2023). The 2,720 dropped unrecorded-group rows are unchanged. The parquet total is 39,520, equal to `total_gold`.

## Column Coverage

| bronze | gold | status |
|---|---|---|
| Geography | county_fips (Georgia → NULL) | MAPPED |
| request `Times` | year | MAPPED |
| Race × Ethnicity, Sex | demographic | MAPPED |
| Sexually Transmitted Infections (Congenital Syphilis) | num_congenital_syphilis_cases | MAPPED |
| Sexually Transmitted Infection Rate | congenital_syphilis_rate_per_100k_births | MAPPED |
| Age-Adjusted rate | — | CORRECTLY EXCLUDED (never published for this cause) |
| dtt_birth Births | num_births | MAPPED |

**Contract prose fidelity.**
- **The 2026-10-30 fixes are in place.**
  - USAGE no longer says a NULL count is "never 0". It says a NULL may be "our race mask, which can hide a 0", and drops the single-row claim ("Never compute it for a single row").
  - `limitations` says "no disclosure suppression of its own … its one quality mask … can NULL a published count, 0 included".
  - `RACE_SENTENCE` says "add up to all wherever every count is published", and the count description and births-pooling sentence are qualified.
- **The mask prose is verified.**
  - "113 place-years are masked (never Georgia): 16 by cases, 97 by births" and "14 county-years whose total OASIS hides (race_unknown at least 1 of at most 4 cases); 1 county-year … straddles": verified.
  - `null_meaning` counts: cases 93, births 591, rates 484 (85 + 399).
  - NULL totals reconcile exactly. Counts: 95 + 1,072 + 356 + 93 = 1,616. Births: 11,520 + 591 = 12,111. Rates: 1,127 + 95 + 6,282 + 3,840 + 484 = 11,828.
- **The cut omits the mask** (Fix 1).

## Value-Level Spot Checks

**The full rebuild** (`congenital_syphilis.r2.claude_probe.py`, log `.r2.claude_probe.log`): cases, rate and births each have 39,520 of 39,520 cells equal, 0 expected-only rows and 0 gold-only rows.

**Extreme row.** Muscogee 2023 black, raw race-eth Black | Not Hispanic `7`, births 1,128. Gold: 7 / 1,128 / 620.5673758865248. MATCH. Georgia 2023 is 127 / 125,005 / 101.595936. MATCH.

**The two-event rule, raw tables** (`congenital_syphilis.r2.claude_trace.log`; cells: null = 0, `-7` = 1-4, `-6` ≥ 1):

- **Fulton 2000** (case-masked, total published). All 9, All | Hispanic `-7`, All | NH 8, All | Unknown 0; Black | NH `-7`; Unknown | All `-6` = Unknown | NH `-6`.
  - So Hispanic is 1 and `race_unknown` = 8 − Black NH ∈ [4, 7], a share of 44-78%.
  - Brute force agrees: R [4, 7], k = 5R − all ∈ [11, 26]; over.
  - Gold: race counts and rates NULL; births kept (black 6,638, white 4,374). MATCH.
- **Gwinnett 2022** (case-masked). All 6; All | Unknown `-6` = Black | Unknown `-6` + Unknown | Unknown `-6`, so it is at least 2; Unknown | NH 0.
  - So `race_unknown` ≥ 2 of 6 (33%). Brute force: R [2, 4], k [4, 14]; over.
  - Births share 0.32%, not masked on births.
  - Gold: every race count NULL (5 published zeros), births kept (hispanic 4,090). MATCH.
- **Gwinnett 2018** (hidden total). All `-7`, All | Hispanic `-7`, All | NH `-7`, All | Unknown `-7` (≥ 1), White | Unknown `-6`.
  - So R ≥ 1 and all ≤ 4. Brute force: R [1, 2], k [1, 6]; over.
  - Gold: asian, multiracial, native_american and pacific_islander (published 0s) are now NULL; births kept. MATCH.
- **Cobb 2021** (straddles). All 6; Hispanic and NH `-7`; Unknown | NH `-6`, Unknown | Hispanic `-6`, Black | Hispanic `-6`.
  - Brute force: R [1, 3], k [−1, 9]; straddles.
  - Gold keeps white, asian, multiracial, native_american and pacific_islander at 0 / rate 0. MATCH.
- **Catoosa 2000** (births only, no cases). Every CS cell 0; births 708 all, 327 known (53.8% unknown).
  - Gold: race counts 0 (kept), births NULL, rate NULL. all keeps 0 / 708 / 0.0. MATCH.

**`-6` really means ≥ 1 case** (the bound's box). Of 19,091 all/race rows with births < 100, 18,976 show a published 0 and none shows a count above 0. A small group with no case is shown as 0, so a `-6` cell always holds a case.

4c sentinel years: N/A (the year comes from the request `Times`). 4d: Georgia comes from bronze; `counties_within_georgia` passes. 4e dedup: N/A.

**4f suppression**: `-7` 1,072, `-6` 95 and `-5` 1,127 are all NULL in gold (rebuild exact).

## Validation Cross-Read

- `_validation.json`: passed. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` pass.
- `schema_hash` is `04cd65a783e692b1b9de47fae27da761610a899812a154e21f2c6525f88cfa98`, unchanged from before the fix (`ecc0e398^`). The version stays 1.0.0.

**§4b masks.**
- The no-births mask: 6,282 rows, recorded per year.
- The race mask, four manifest events: cases 93 / rate 85, and births 591 / rate 399. All four equal my independent expected counts. The `unknown_share_outcomes` note reads exact 59, masked 16, kept 371, undetermined 1, no_cases 3,452, and hidden totals 14 / 312 / 0.
- Enforced:
  - the births half: `race_group_births_masked_where_mothers_race_mostly_unknown`, outside the unrecorded years. It has teeth: 2 unmasked place-years in testable years sit at (18%, 20%];
  - `race_group_births_masked_together`;
  - `no_case_place_years_keep_every_count`;
  - `rate_null_where_births_null`.
- The case half's only check does not bite on any masked place-year (Fix 2).

**§15b coverage.** Fix 2 is the one gap.

**v1 parity**: N/A, no v1 baseline (health).

## Cross-Era Consistency

There are no overlap years. The NULL sweep flags no column. Georgia's series is unchanged: it is never masked, its state files are byte-identical to the after-decisions baseline, and 2020-2023 run 81, 93, 101 and 127 cases. The changed county files are exactly the masked years: 2000-2012, 2017, 2018, 2022 and 2023. The 7 county files of 2013-2016 and 2019-2021 are byte-identical to `gold_sha_after_decisions.txt`.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | rebuild exact |
| era routing | PASS | one layout per breakdown |
| filter logic | PASS | the drops are proven 0 before dropping |
| normalization map | PASS | 12 of 12 |
| `strict=False` casts | PASS | rebuild exact |
| dedup | PASS | no-op after the collision guard |
| year extraction | PASS | `Times` |
| case-share bound (`table_bounds`) | PASS | agrees with brute force and an independent MILP on all 366 place-years |
| births share | PASS | float `> 0.2` equals the integer rule (0 place-years at exactly 20%) |
| race mask outside Data Talk's cut | LOW | Fix 1 |
| case half unenforced on gold | LOW | Fix 2 |

## Required Fixes

### Fix 1: The race mask is not inside Data Talk's 500-character cut
- **Severity**: LOW
- **Issue**: Data Talk reads `limitations` only up to the cut (`_truncate_at_sentence(limitations, 500)`, 464 characters here). The cut explains a NULL count only as OASIS's suppression: "(NULL; with no case it shows 0)". It never mentions our race mask. Yet 93 race-group counts (all published zeros), 591 race-group births and 484 rates are NULL by the mask. Every sibling with a race mask states it inside the cut: STI, infant_deaths, births, deaths_by_cause_nchs_rankable, pregnancies and fetal_deaths. A narrator seeing a NULL race count here would call it OASIS-hidden (at least 1 case).
- **Evidence**: The cut ends "...male and female are the baby's sex, with no births count." There is no "mask" or "20%" in it. Siblings' cuts, for example infant_deaths: "race-group deaths or births are NULL where over 20% of the place-year's lack race, rates with either (our mask)."
- **Location**: `limitations_text()` (`head`), `src/etl/health/oasis/congenital_syphilis/transform.py`.
- **Suggested fix**: add a clause inside the cut, for example "Race groups' cases or births are NULL where over 20% lack race (our mask)." There are 36 characters spare, so tighten elsewhere in `head`: for example, drop "not per resident," or shorten the race sentence. Then confirm with `_truncate_at_sentence`.

### Fix 2: The case half of the race mask is not enforced on gold for any of its 16 place-years
- **Severity**: LOW
- **Issue**: `race_group_cases_masked_where_cases_mostly_unknown` tests the case half only where `race_unknown` is published. None of the 16 case-masked place-years has a published `race_unknown`: 14 have a hidden total, and in Fulton 2000 and Gwinnett 2022 OASIS hides a count it subtracts. The 32 place-years whose share gold can compute are all at or below 20% (max 0.1905). A regression in `_std.table_bounds` or `unknown_share_outcomes` that stopped masking them would pass every contract check. The YPLL topics face the same limit (the share is not readable from gold) and list their masked county-years in the contract (`_ypll.race_mask_checks`).
- **Evidence**: probe output "case-masked place-years with published race_unknown: 0 of 16"; "exact-share place-years 32 max share 0.19047619047619047 over 20%: 0".
- **Location**: `quality_checks()` (the case-half check), `src/etl/health/oasis/congenital_syphilis/transform.py`.
- **Suggested fix**: author a check listing the 16 case-masked (year, county_fips) pairs from the run (as `_ypll.race_mask_checks` does) that requires every race group's count and rate to be NULL there. Keep the existing published-share check beside it.

## Notes

- **The case half masks only zeros.** All 93 counts it set to NULL were published 0s (85 in the hidden-total county-years, 3 in Fulton 2000, 5 in Gwinnett 2022). Every nonzero race count in those place-years was already hidden by OASIS. This is the ruled rule ("surely above 20%"), recorded as a fact, not a finding.
- **The looser `race_unknown` rule withholds some exact values.** In 27 of the 59 place-years whose case share is exact (OASIS's table pins `race_unknown`), gold's `race_unknown` is NULL, because OASIS hides a count it subtracts; for example Fulton 2010, DeKalb 2012 and Fulton 2015, each with `race_unknown` exactly 0. Publishing them would reveal nothing beyond OASIS's table. This is per the owner's rule (Shane, 2026-10-29), mentioned for completeness.
- **Ledger rulings checked.**
  - Two-event rule: cases by their own share (surely above, for the STD bounds); zeros stay; births by the births topic's set, never by the case share; the rate where either. Verified cell-exact.
  - The 14 hidden-total county-years (Judgment 1 applied): verified, 85 published zeros.
  - The lone hidden county (Judgment 3) was accepted as inherited and is not re-raised.
- **Earlier review fixes.**
  - Claude Fix 1 (NULL-count prose) is in place.
  - Claude Fix 2 (the full-table bound) is in place, with Gwinnett 2022 now masked.
  - Codex's single-row pooling claim is dropped from USAGE and from the rate description.
- **Kimi** was not run (out of credit); the 2026-10-30 Kimi re-run is still pending.
- **Probe files**, under `data/_scratch/health/decisions/reviews/`:
  - `congenital_syphilis.r2.claude_probe.py` and `.log`: raw decode, brute force, own MILP, helper comparison, two-event rebuild and cell diff;
  - `congenital_syphilis.r2.claude_bounds.parquet`: per place-year bounds from all three methods;
  - `congenital_syphilis.r2.claude_trace.py` and `.log`: raw tables;
  - `congenital_syphilis.r2.claude_r1diff.log`: the diff against the previous gold;
  - `congenital_syphilis.r2.claude_sha_current.txt`: current gold hashes.
- The brute force caps a `-6` cell at the published total (exact, since every cell is at most `all`), at 4 under a `-7` total, and at 99 under a `-6` total (9 county-years, all "within" by every method).
- schema_hash `04cd65a783e692b1b9de47fae27da761610a899812a154e21f2c6525f88cfa98`; contract version 1.0.0; 39,520 rows; validation 22 of 22 pass.
