# Data Review: breastfeeding

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review, round 2 after the 2026-10-30 fix pass)
**Status**: NEEDS FIXES

## Summary

The fix pass landed as stated, and nothing else moved.
- **Independent rebuild.** I rebuilt the topic from the raw OASIS responses (gzip and JSON only), applying the new rules myself: the 0-of-0 bound, decision 4 tested and bounded, the residual rule and the race mask. It gives 48,640 rows, with 0 mismatches on `pct_of_births`, `num_births_breastfed` and `num_births`.
- **Mask counts.** Decision 4 masks 725 rows: 384 tested, plus 341 bounded (72 at 0% and 269 withheld, none in Georgia). `race_unknown` counts NULLed rise from 47 to 79. The race mask NULLs nothing, because no county-year from 2013 is over 20% unknown race.
- **What changed.** Against the round-1 post-decision gold, exactly 373 rows changed, all of them value → NULL: 341 bounded rows and 32 new residual NULLs. The 13 Georgia files are byte-identical to `gold_sha_after_decisions.txt`.
- **Reproducible.** Re-running the current transform into a scratch shadow reproduces all 26 parquet files and the contract byte for byte.
- **Earlier fixes.** All three round-1 fixes are in place: the add-up prose, the bounded extension and `count_null_only_where_masked`. The new Hall and 2024 caveats are true on served gold, and checked.

Three LOW items remain:
- the kept-0% count in the prose misses 28 rows (Fix 1);
- the add-up checks skip every sum that has a masked part, with no bounded form (Fix 2, the same as the siblings);
- a helper check description quotes the wrong grid range (Fix 3).

v1 parity: N/A (health).

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| demographic | 9 | 9 | 0 | PASS |
| mother_age | 10 | 10 | 0 | PASS |
| payer | 8 | 8 | 0 | PASS |

Each map entry, checked for meaning:
- **demographic**: All Races → all. White, Black or African-American, Asian, American Indian or Alaska Native, Native Hawaiian or Other Pacific Islander and Multiracial → white, black, asian, native_american, pacific_islander, multiracial; each is read from that race's Not Hispanic cell. Hispanic → hispanic (the All Races x Hispanic cell). Race Unknown → race_unknown (our residual). Correct, and my raw rebuild reads the cells the same way.
- **mother_age**: All Mothers Reproductive → all; "10 - 14" … "45 - 55" → 10_14 … 45_55. Correct.
- **payer**: All Payors → all; Medicaid payors → medicaid; Medicare payors → medicare; Private Insurance → private_insurance; Self-Pay payors → self_pay; Peachcare payors → peachcare; All other payors → other; Unknown payors → unknown. Correct.

`gold_values_produced` equals each contract enum. `value_coverage` gives medicare 2013-2014 and peachcare 2013-2016, with `missing_years: [2015]`.

**Asian/PI (Risk 1):** PASS, split convention. The script prints `Race buckets present: [... 'pacific_islander' ...] SPLIT`. **Mutual exclusivity (Risk 6):** PASS, single convention.

**Rows.** These are unchanged from round 1, since the fix pass only NULLs values:
- 305,578 rows were decoded and 256,938 filtered, each filter with a reason.
- 2000-2012 have 11,753 rows a year, every one coded `-4` (`check_withheld_years`).
- Gold has 4,000 rows a year in 2013-2014, 3,840 in 2016, and 3,680 in 2015 and 2017-2025.
- The total is 48,640, equal to `total_gold` and to the parquet row count.

## Column Coverage

| Bronze column | Gold column | Verdict |
|---|---|---|
| Geography / Times / Race x Ethnicity / Age / Payor | county_fips / year / demographic / mother_age / payer | MAPPED |
| Births | num_births | MAPPED (never NULL here) |
| Births Breastfed | num_births_breastfed | MAPPED (NULL on 804 mask rows) |
| Percent Births Breastfed | pct_of_births (/100) | MAPPED |
| SES Vulnerability | none | CORRECTLY EXCLUDED (no SES category) |
| other measures | none | CORRECTLY EXCLUDED (other families) |

**Contract prose against the bronze document:** no contradiction.
- The bronze doc's `-4` and `-5` codes agree: "`-4` 23,023 (too many missing records (>20%) …)".
- Its Payor row now says "The ACSC and births percent topics keep All Payors as payer `all`" (3dc11816), which matches gold.
- Bronze freshness: "PASS: all 271 bronze file checksums match; no unanalyzed files".

## Value-Level Spot Checks

The raw rebuild (`breastfeeding.r2.claude_rawrebuild.log`) found 0 mismatches on all 48,640 rows. The only code on served slices is `Percent Births Breastfed -5`, on 8,362 rows.

| Trace | Bronze (Births; Breastfed; Percent) | Gold (pct / count / births) | Verdict |
|---|---|---|---|
| Max count: `birth_2017_none` Georgia | 129158; 105569; 82.47835869870933 | 0.8247835869870933 / 105569 / 129158 | MATCH |
| Newest: `birth_2025_none` Fulton | 10932; 9073; 83.13937505727115 | 0.8313937505727116 / 9073 / 10932 | MATCH |
| Max percent, largest base: `birth_2023_payer` Hall Self-Pay | 456; 456; 100 | 1.0 / 456 / 456 | MATCH |
| Min positive: `birth_2015_payer` Early All other | 66; 7; 10.606060606060606 | 0.10606… / 7 / 66 | MATCH |
| Lowest 100+ (quoted): `birth_2014_none` Early | 124; 29; 23.96694214876033 | 0.2397 / 29 / 124 | MATCH |
| Hall 2024 (new caveat): `birth_2024_none` Hall | 3098; 2602; 84.01679044236357 | 0.8402 / 2602 / 3098 | MATCH |
| Bounded 0% (brief's example): `birth_2013_race-eth` Glynn, All Races x Hispanic | 106; 0; 0 (race bound 1, so ≥105 unknown) | NULL / NULL / 106 | MATCH (new mask) |
| Bounded 0%: `birth_2013_payer` Glynn Unknown payors | 171; 0; 0 (bound 5) | NULL / NULL / 171 | MATCH |
| Bounded withheld: `birth_2014_payer` Glynn Unknown payors | 104; 2; −5 (bound 0, so ≥102 unknown) | NULL / NULL / 104 | MATCH |
| Bounded withheld: `birth_2013_race-eth` Glynn Asian NH | 17; 4; −5 (bound 1, so ≥12 of 17 unknown) | NULL / NULL / 17 | MATCH |
| Bounded withheld, small: `birth_2013_payer` Atkinson Unknown | 3; 2; −5 (bound 0, so ≥1 of 3) | NULL / NULL / 3 | MATCH |
| Bounded 0%, newest year: `birth_2025_race-eth` Bacon Multiracial NH | 2; 0; 0 (bound 1, so ≥1 of 2) | NULL / NULL / 2 | MATCH |
| Tested, Georgia: `birth_2016_payer` Georgia Unknown | 344; 83; 77.57009345794393 (implied 107 known: 68.9% unknown) | NULL / NULL / 344 | MATCH |
| Kept, Georgia: `birth_2018_payer` Georgia Unknown | 218; 163; 84.4559585492228 (193 known: 11.5%) | 0.8446 / 163 / 218 | MATCH |
| Tested white, same place: `birth_2013_race-eth` Glynn White NH | 525; 20; 76.92307692307693 (26 known) | NULL / NULL / 525 | MATCH |
| Residual: Glynn 2013 race_unknown | inputs masked | NULL / NULL / 5 | MATCH |
| 0-of-0: `birth_2013_payer` Brantley Unknown | 24; 0; 0 | NULL / 0 / 24 | MATCH (count kept; Judgment Call 1) |
| `-5` kept: `birth_2014_payer` Georgia Medicare | 4; 2; −5 | NULL / 2 / 4 | MATCH |
| `-5` kept: `birth_2013_payer` Washington Unknown | 2; 1; −5 | NULL / 1 / 2 | MATCH |
| Kept 0%, masked total: `birth_2013_mage` Washington 15-17 | 7; 0; 0 (total: 247; 81; 46.82, so 30% unknown, masked) | 0.0 / 0 / 7 | MATCH (Fix 1) |

Other steps:
- **4c (year attribution):** N/A, the year comes from the request.
- **4e (dedup):** N/A, each key is built once.
- **4d (aggregates):** Georgia comes from bronze.
  - All 188 county→Georgia sums of the count that the check tests pass, and so do all 304 for births.
  - The bounded form holds on every sum the check skips (Fix 2).
- **Cross-topic:** `num_births` equals the births topic on all 37,440 race and age rows, and `births_by_payer` on all 11,200 payer rows, with nothing missing on either side.

## Validation Cross-Read

- **`_validation.json`:** passed, 22 pass / 0 fail / 0 warnings at 2026-10-30T05:46:30Z, fresh: the transform's mtime is 05:34 and the manifest was generated at 05:46.
- **`schema_hash`:** `968260eb83636c4b87190069a66606fee14e62a0bbf72c33ae553f5fa59ac4a1`, unchanged since round 1.
- **Helper changes:** the `_payer.py` change after the run (0d2a2f20) touches only `share_quality_checks`, and the shadow re-emits the contract byte-identically.

**§4b masking audit** (manifest `masked_values`, all with years):

| Mask | Recorded | In `null_meaning` | Checked by |
|---|---|---|---|
| No births | 9,464 by year | yes | `no_percent_without_births` |
| 0-of-0 | 163 by year | yes (percent) | `zero_percent_null_iff_no_known_status` |
| 20% tested | 384 pct + 384 count | yes | `masked_where_over_20_percent_unknown` |
| 20% bounded | 72 pct + 341 count | yes, "341 of them 0% or withheld rows that OASIS's other rows bound" | `masked_where_bound_proves_over_20_percent_unknown` |
| Residual | 79 | yes (count) | `count_null_only_where_masked` (pins 725 and 79) |
| Race mask | 0 cells | "NULLs no row here" | `race_groups_masked_where_race_mostly_unknown`, `births_null_only_where_race_masked` |

**Regression probe** (`breastfeeding.r2.claude_nullprobe.log`). I ran every contract SQL check on in-memory regressions of gold. Real gold fails nothing, and each regression is caught:

| Regression | Caught by |
|---|---|
| A. Count NULLed on the withheld rows | `count_null_only_where_masked` (8,093) |
| B. `num_births` NULLed on one age row | `births_null_only_where_race_masked` (1) |
| D. One published race count NULLed | `count_null_only_where_masked` (1) |
| E. The whole bounded extension undone | `count_null_only_where_masked` (341) and the bounded check (228) |
| E1. One lone bounded row restored | both checks (1 each) |
| F. The tested mask undone | 384 |
| G. The 0-of-0 mask undone | 142 |

**§15b coverage:** the round-1 gap (no NULL-count bound) is closed. One gap remains: the add-up checks test only sums with every part published (Fix 2).

**Fix-pass claims (the brief):**

| Claim | Evidence | Verdict |
|---|---|---|
| Decision 4 extension: 72 at 0% + 269 withheld, Glynn 2013 hispanic and unknown payer among them; 384 → 725; residual 47 → 79 | rebuild: tested 384, bounded 341 (72 / 269), total 725, residual 79; diff: 341 bounded + 32 new residual, all value → NULL | CONFIRMED |
| Decision 3 for percent topics: none here | rebuild 0 place-years; births topic's NULL place-years in 2013-2025: 0 | CONFIRMED |
| Add-up and pooling prose qualified | `add_up_sentence`, `RACE_SENTENCE`, `MOTHER_AGE_SENTENCE`, demographic, mother_age and payer descriptions all say "where every … is published"; every "our masks NULL some" is true here: race groups 127 count NULLs (plus 79 `race_unknown`), mother's ages 178, payers 400 and totals 20, which sum to 725 | CONFIRMED |
| Withheld share re-quoted after masks: 24% | 8,981 / 37,096 = 0.2421 on served gold | CONFIRMED |
| Check descriptions no longer cite decision numbers | `grep -i decision` on the contract: none | CONFIRMED |
| `percent_published_otherwise` reworded | "… and a published count has the percent (… our masks NULL the percent with its count)" | CONFIRMED |
| New checks bound every NULL | probes A-G above | CONFIRMED |
| Hall plateau and 2024 fall caveated and checked | served Hall 0.9822-0.9889 for 2013-2023 (2,433-2,820 births), 0.8402 and 0.7639 after; Georgia 0.8366 → 0.8065, with 22 of 30 counties of 1,000+ births falling; `hall_facts` and `fall_facts` raise if moved | CONFIRMED |
| Nothing else moved | 373 changed rows, all explained; Georgia files equal the post-decision hashes; shadow byte-identical | CONFIRMED |

**Sibling round-2 checks:**
- **Prose quoting masked figures.** The only masked figures quoted are Glynn 2013's total (30 of 47 known, 63.8%) and its unknown payer (171 births at 0%). Each sits in the sentence that says it is masked, so the quote is deliberate. Every other quoted figure is recomputed on served gold and matches: the 2025 range 53.2% (13185) to 91.9% (13117), the lowest 24.0% (13099, 2014), 19 jumps in 13 counties, Fayette 40.9-46.2% since 2018, Hall, the 2024 fall, 24%, and "most in 2013-2014" (491 of 725). The exception is the kept-0% count (Fix 1).
- **This topic has no Tift race-break quote.**
- **County add-up checks without a bounded form:** present here (Fix 2).
- **Topic-agnostic "NULLs some" where none:** none. The race-mask sentences say "NULLs no row here", and the births column is not nullable. One helper description quotes a grid range that does not fit this topic (Fix 3).

## Cross-Era Consistency

- **NULL sweep:** no column is ~100% NULL in any served year.
- **Statewide series:** 0.7825 (2013) … 0.8366 (2023), 0.8065, 0.7993, with no scale break. The 2024 fall is now caveated.
- **Recording jumps:** the 19 county-year jumps are the same on raw and served gold, and none touches a masked total.
- **Race recording:** `race_unknown` is at most 17% of any county-year's births, so the race mask NULLs nothing.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | measures projected by name |
| Era routing (`-4` years) | PASS | `check_withheld_years` |
| Filter logic | PASS | every filter has a reason |
| Normalization maps | PASS | complete |
| `strict=False` casts | PASS | none bearing on values |
| Dedup | PASS | no-op behind the collision guard |
| Year extraction | PASS | from the request |
| Mask order (0-of-0, race, then decision 4 with the bound on pre-mask counts) | PASS | rebuild agrees cell for cell |
| Served facts after the masks | FLAG | `served_zero_facts` loses 28 rows whose place-year total is masked (Fix 1) |
| Add-up check coverage | FLAG | Fix 2 |
| §4b masks | PASS | audit above |

## Required Fixes

### Fix 1: The kept-0% count in `limitations` misses the 28 rows in county-years whose total is masked
- **Severity**: LOW
- **Issue**: `zero_sentence` says: "Elsewhere, in a place and year with births of unknown status, a 0% can still rest on few births of known status (764 rows, 13 with 5+ births), served as published."
  - `served_zero_facts` finds those place-years from the served total row, `abs(pct - count/births) > 0`. On the 20 county totals decision 4 masked, that expression is NULL, so their place-years drop out.
  - Those are exactly the place-years with the most unknown status (over 20%). The true count is 792 rows, 15 with 5+ births.
- **Evidence**: `breastfeeding.r2.claude_quotes.log`:
  - "kept 0% rows in place-years with unknowns (pre-mask total): 792 | 5+ births: 15 | of them in place-years whose total is masked: 28 (5+: 2)".
  - Example: `birth_2013_mage` Washington 15-17 "Births = 7; Births Breastfed = 0; Percent = 0", served as 0.0. Washington's 2013 total ("Births = 247; Births Breastfed = 81; Percent = 46.82") is 30% unknown and masked.
  - Pre-mask, `zero_rows_place_has_unknowns` was 864: 864 − 72 bounded = 792.
- **Location**: `served_zero_facts()` in `src/etl/health/oasis/breastfeeding/transform.py`
- **Suggested fix**: Take the place-years with births of unknown status from the pre-mask totals: pass them out of `facts()`, or keep the `unknown` frame from `zero_facts`. Then count the served 0% rows against that set; it should give 792 and 15.

### Fix 2: The add-up checks skip every sum with a masked part, and there is no bounded form
- **Severity**: LOW
- **Issue**: Two families of checks skip any sum that has a NULL part:
  - `counties_add_to_georgia_num_births_breastfed` requires `k = 159`;
  - the `_partition` checks (`race_groups_`, `mother_ages_`, `payers_add_to_all_num_births_breastfed`) require every part published.

  So a sum with a masked part is never tested, and a wrong published count in such a group would pass. The same gap was raised for birth_outcomes and prenatal_care in round 2, in the shared helper.
- **Evidence**: `breastfeeding.r2.claude_sums.log`, for the count:
  - counties→Georgia: 304 sums, 188 tested, 116 untested (39 age, 37 payer, 38 race, 2 totals; 10 with Georgia itself masked);
  - race→all: 79 of 2,080 untested;
  - mother_age→all: 83 untested;
  - payer→all: 333 untested.

  The bounded form `0 <= total − Σ published parts <= Σ masked parts' num_births` holds on every testable one: 106, 59, 63 and 313 sums, 0 violations.
- **Location**: `_sum_checks()` and `_partition()` in `src/etl/health/oasis/_birth_pct.py`
- **Suggested fix**: Add the bounded form beside each exact check, as `_hospital.race_county_checks` now does (0d2a2f20). Where the total itself is masked, the sum stays untestable.

### Fix 3: `full_grid_every_year` description gives a row range this topic never has
- **Severity**: LOW
- **Issue**: The served description reads "Every year has 160 places x its slices x 1 measures: 2,880-4,000 rows (payers served from 2008; …)". `_structure_checks` computes the range over `bh.EXPECTED_YEARS` (2000-2025), so 2,880 is a no-payer year that this 2013-2025 topic does not serve. Every served year has 3,680-4,000 rows. The SQL itself is right.
- **Evidence**: contract `quality` entry `full_grid_every_year`. Gold per year: 4,000 (2013-14), 3,680 (2015, 2017-25) and 3,840 (2016).
- **Location**: `_structure_checks()` in `src/etl/health/oasis/_birth_pct.py`, or a local override in `quality_checks()` of `transform.py` (as `payer_eras_check` already is)
- **Suggested fix**: Compute the range over the topic's served years, or reword it locally. Also "1 measures" → "1 measure".

## NEEDS_JUDGMENT

### Judgment Call 1: The 163 0-of-0 rows are provably 100% unknown but keep their count of 0
- **Severity if confirmed**: LOW
- **Suspicion**: These rows are proved to have no births of known status, which is over 20% unknown. Decision 4's served rule, in the count's `null_meaning`, says such a row's "percent and the count are NULL". Here only the percent is.
  - Example: Brantley 2013 unknown payer is NULL / 0 / 24.
  - The bounded rows beside them (Glynn 2013 unknown payer, 171 births at 0%) have both NULL.
  - Nothing served says the 0-of-0 counts stay.
- **Evidence available**: The probe "0-of-0 rows r2: 163 | pct NULL in gold: 163 | count kept 0: 163". `src/etl/health/CLAUDE.md` says "The 0-of-0 rows keep their count of 0 … unlike the bounded rows: an unevenness left for later."
- **Why uncertain**: It is a deliberate deferral by the fix pass, not an accident. The 0 is OASIS's true count of births reported breastfed.
- **Location**: `bp.bounded_unknown_births` (excludes rows whose percent is already NULL); `bp.count_null_meaning`
- **If confirmed, suggested fix**: Either NULL the count on 0-of-0 rows too, recorded and pinned in `count_null_only_where_masked`. Or add one clause to the count's `null_meaning`: "rows whose percent is 0 of 0 keep their count of 0".

### Judgment Call 2: Carried from rounds 0-1 (ledger: "rest stays judgment")
- **Severity if confirmed**: LOW
- **Suspicion**: Two items:
  - 792 kept 0% rows still sit in place-years with births of unknown status, beside `zero_is_real: true`. The prose caveats them.
  - A `num_births_known_status` column could serve as the true denominator.
- **Evidence available**: as in round 1. The Hall and 2024 items of this call are now applied.
- **Why uncertain**: Both are presentation choices.
- **Location**: `emit_contract()`, the column specs
- **If confirmed, suggested fix**: as in round 1.

## Notes

- **schema_hash** `968260eb…a4a1`; validation 22 pass / 0 fail / 0 warnings; 33 contract quality checks.
- **Nit:** the percent's `null_meaning` reads "… (our mask, 163 rows); Where more than 20% …", with a capital W after a semicolon (`bp.missing_null_meaning` starts with "Where").
- **Scratch evidence**, under `data/_scratch/health/decisions/reviews/`:
  - `breastfeeding.r2.claude_rawrebuild.{py,log}` and `_expected.parquet`;
  - `.claude_diff.{py,log}`;
  - `.claude_nullprobe.{py,log}`;
  - `.claude_sums.{py,log}`;
  - `.claude_quotes.{py,log}`;
  - `.claude_crosstopic.{py,log}`;
  - `.claude_rawcells.log` and `.claude_goldtraces.log`;
  - `.claude_shadow.{py,log}` and the `breastfeeding.r2.claude_shadow/` folder.
