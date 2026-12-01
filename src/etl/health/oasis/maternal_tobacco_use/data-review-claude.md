# Data Review: maternal_tobacco_use

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review, round 2 after the 2026-10-30 fix pass)
**Status**: NEEDS FIXES

## Summary

The fix pass landed as stated, and nothing else moved.
- **Independent rebuild.** I rebuilt the topic from the raw OASIS responses (gzip and JSON only), applying the new rules myself: the race mask on the births topic's share, decision 4 tested and bounded, and the residual rule. It gives 90,080 rows, with 0 mismatches on `pct_births_tobacco_use`, `num_births_tobacco_use` and `num_births`.
- **Race mask.** It covers 97 county-years (2000-2012, 19 counties, never Georgia), the same place-years as the births topic, and NULLs 679 race-group rows (307 percents). Tift 2011 is among them.
- **Decision 4.** It masks 236 rows: 211 tested, plus 25 bounded (6 at 0% and 19 withheld, Georgia's unknown payer in 2016 and 2019 among them), with 43 residuals.
- **What changed.** Against the round-1 post-decision gold, exactly 704 rows changed, all of them value → NULL: 679 by the race mask and 25 bounded. 35 of 52 files are byte-identical to `gold_sha_after_decisions.txt`.
- **Reproducible.** Re-running the current transform into a scratch shadow reproduces all 52 files and the contract byte for byte.
- **Cross-topic.** `num_births` now equals the births topic on all 74,880 race and age rows, NULLs included (679 on both sides).
- **Earlier fixes.** All five round-1 fixes are in place.

Three LOW items remain, two of them the siblings' round-2 findings:
- the race-break prose still quotes Tift's masked 2011 figure and says the masked county-years "run far low" (Fix 1);
- the add-up checks have no bounded form (Fix 2);
- the SUM(count) / SUM(births) pooling sentences ignore the counts the masks NULL while `num_births` stays (Fix 3).

v1 parity: N/A (health).

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| demographic | 9 | 9 | 0 | PASS |
| mother_age | 10 | 10 | 0 | PASS |
| payer | 8 | 8 | 0 | PASS |

Each map entry, checked for meaning (the same maps as breastfeeding):
- **demographic**: All Races → all. The six races, each read from its Not Hispanic cell → white, black, asian, native_american, pacific_islander, multiracial. Hispanic → hispanic (the All Races x Hispanic cell). Race Unknown → race_unknown (our residual). Correct.
- **mother_age**: All Mothers Reproductive → all; "10 - 14" … "45 - 55" → 10_14 … 45_55. Correct.
- **payer**: All Payors → all; Medicaid, Medicare, Private Insurance, Self-Pay, Peachcare, All other, Unknown → medicaid, medicare, private_insurance, self_pay, peachcare, other, unknown. Correct.

`gold_values_produced` equals each contract enum.

**Asian/PI (Risk 1):** PASS, split convention ("SPLIT"). **Mutual exclusivity (Risk 6):** PASS, single convention.

**Rows:**
- 305,578 rows were decoded, 215,498 filtered and 90,080 kept, equal to the parquet row count.
- Per year: 2,880 (2000-2007, no payer rows); 3,680 (2008-2012, 2015, 2017-2025); 4,000 (2013-2014); 3,840 (2016).
- No row was dropped by the fix pass.

## Column Coverage

| Bronze column | Gold column | Verdict |
|---|---|---|
| Geography / Times / Race x Ethnicity / Age / Payor | county_fips / year / demographic / mother_age / payer | MAPPED |
| Births | num_births | MAPPED (NULL on 679 race-mask rows) |
| Births to Mothers that Used Tobacco During Pregnancy | num_births_tobacco_use | MAPPED (NULL on 958 mask rows) |
| Percent Births to Mothers that Used Tobacco During Pregnancy | pct_births_tobacco_use (/100) | MAPPED |
| SES Vulnerability | none | CORRECTLY EXCLUDED (no SES category) |
| other measures | none | CORRECTLY EXCLUDED (other families) |

**Contract prose against the bronze document:** no contradiction.
- The `-5` code is the only one on served cells (20,962 rows).
- The bronze Payor row now says the births percent topics keep payer `all`, which matches gold.
- Bronze freshness: PASS (271 checksums).

## Value-Level Spot Checks

The raw rebuild (`maternal_tobacco_use.r2.claude_rawrebuild.log`) found 0 mismatches on all 90,080 rows.

| Trace | Bronze (Births; Tobacco; Percent) | Gold (pct / count / births) | Verdict |
|---|---|---|---|
| Max count: `birth_2000_none` Georgia | 132286; 10861; 8.34716714316456 | 0.08347 / 10861 / 132286 | MATCH |
| Exact year: `birth_2009_none` Georgia | 141332; 9201; 6.510202926442703 (= 9201/141332) | 0.0651020… / 9201 / 141332 | MATCH |
| Certificate break: `birth_2007_none` / `birth_2008_none` Georgia | 7.046586777972264 / 6.31666814913139 | 0.070466 / 0.063167 | MATCH |
| Max served percent: `birth_2003_mage` Jasper 15-17 | 9; 5; 55.55555555555556 | 0.5556 / 5 / 9 | MATCH (quoted "56% … 5 of the 9") |
| 2025 range: `birth_2025_none` Cobb / Bibb | 8614; 13; 0.1511… / 1762; 75; 4.2637… | 0.001511 / 13 / 8614; 0.042638 / 75 / 1762 | MATCH (quoted 0.15%, 4.26%) |
| Race mask: `birth_2011_race-eth` Tift Black NH | 16; None; 0 | NULL / NULL / NULL | MATCH (births topic also NULL) |
| Race mask: `birth_2011_race-eth` Tift White NH | 43; 5; 11.627906976744185 | NULL / NULL / NULL | MATCH |
| Race mask keeps: `birth_2011_none` Tift | 578; 5; 0.8680555555555556 | 0.008681 / 5 / 578 | MATCH |
| Race mask keeps: Tift 2011 race_unknown | our residual | NULL / 0 / 414 | MATCH |
| After the mask: `birth_2015_race-eth` Tift Black NH | 199; 8; 4.0201005025125625 | 0.0402 / 8 / 199 | MATCH |
| Bounded 0%, Georgia: `birth_2016_payer` Georgia Unknown | 344; None; 0 (bound 204, so ≥140 unknown, 40.7%) | NULL / NULL / 344 | MATCH |
| Bounded withheld, Georgia: `birth_2019_payer` Georgia Unknown | 133; 2; −5 (bound 100, so ≥31, 23.3%) | NULL / NULL / 133 | MATCH |
| Bounded 0%: `birth_2016_payer` Fulton Unknown | 33; None; 0 (bound 21, so ≥12) | NULL / NULL / 33 | MATCH |
| Bounded 0%, lone in its breakdown: `birth_2011_payer` Chatham Unknown | 40; None; 0 | NULL / NULL / 40 | MATCH |
| Bounded withheld: `birth_2000_mage` Catoosa 35-39 | 48; 1; −5 (bound 17, so ≥30) | NULL / NULL / 48 | MATCH |
| Tested: `birth_2004_none` Catoosa | 808; 82; 26.282051282051285 (312 known, 496 unknown) | NULL / NULL / 808 | MATCH |
| Tested: `birth_2012_none` Catoosa | 780; 138; 31.724137931034484 | NULL / NULL / 780 | MATCH |
| Residual: Catoosa 2004 race_unknown | inputs masked | NULL / NULL / 497 | MATCH |

Other steps:
- **4c (year attribution):** N/A.
- **4e (dedup):** N/A.
- **4d (aggregates):** Georgia comes from bronze.
  - All 379 tested county→Georgia sums of the count pass, and so do all 472 for births.
  - The bounded form holds on every sum the checks skip (Fix 2).
- **Cross-topic:** `num_births` equals the births topic on all 74,880 race and age rows (679 NULL on both sides, 0 value differences), and `births_by_payer` on all 15,200 payer rows.

## Validation Cross-Read

- **`_validation.json`:** passed, 22 pass / 0 fail / 0 warnings at 2026-10-30T05:46:57Z, fresh.
- **`schema_hash`:** `7d500f7223a510d481aff13041c4285c3bf7ccc91664cdafdb7aacd9a293ee78`. In round 1 it was `a64585f8…`. It changed because `num_births` became nullable under the race mask, and the version stays 1.0.0. The topic is unapproved, so this is noted only.

**§4b masking audit** (manifest `masked_values`):

| Mask | Recorded | In `null_meaning` | Checked by |
|---|---|---|---|
| No births | 16,948 | yes | `no_percent_without_births` |
| Race mask | pct 307, count 679, births 679 | percent, count and births ("97 place-years") | `race_groups_masked_where_race_mostly_unknown`, `births_null_only_where_race_masked` |
| 20% tested | 211 + 211 | yes | `masked_where_over_20_percent_unknown` |
| 20% bounded | pct 6, count 25 | yes ("25 of them 0% or withheld rows …") | `masked_where_bound_proves_over_20_percent_unknown` |
| Residual | 43 | yes | `count_null_only_where_masked` (pins 236 and 43) |

**Regression probe** (`maternal_tobacco_use.r2.claude_nullprobe.log`). I ran every contract SQL check on in-memory regressions of gold. Real gold fails nothing, and each regression is caught:

| Regression | Caught by |
|---|---|
| A. Count NULLed on the withheld rows | `count_null_only_where_masked` (20,823) |
| B. Births NULLed on an age row | `births_null_only_where_race_masked` (1) |
| C. Tift 2011 black restored (one row of the race mask undone) | `race_groups_masked_where_race_mostly_unknown` (1) |
| C2. The whole race mask undone | the same check (679) |
| D. One extra race count NULLed | `count_null_only_where_masked` (1) |
| E. The bounded extension undone | `count_null_only_where_masked` (25) and the bounded check (5) |
| E1. One lone bounded row restored | both checks |
| F. The tested mask undone | 211 |

**§15b coverage:** the round-1 NULL-bound gap is closed. The add-up checks still lack a bounded form (Fix 2).

**Fix-pass claims (the brief):**

| Claim | Evidence | Verdict |
|---|---|---|
| Decision 4 extension: 6 at 0% + 19 withheld, incl. Georgia's unknown payer 2016 and 2019; 211 → 236 | rebuild: tested 211, bounded 25 (6 / 19, Georgia 2); diff: 25 bounded rows, all value → NULL | CONFIRMED |
| Decision 3 on the births topic's 97 county-years: 679 rows, 307 percents, incl. Tift 2011 | rebuild: 97 place-years, 19 counties, cells pct 307, count 679, births 679; "race-masked place-years == births topic's NULL place-years: True" | CONFIRMED |
| Add-up and pooling prose qualified | the add-up sentences and descriptions all say "where every … is published", and every "NULLs some" is true here (mother's-age 166 and payer 17 count NULLs, besides the race mask). The SUM/SUM pooling sentences are not qualified (Fix 3) | PARTLY |
| Withheld share re-quoted: 30.7% | 21,059 / 68,545 = 0.3072, served as "31%" | CONFIRMED |
| Births-equals prose fixed | "its num_births equals this topic's, NULLs included"; the join shows 679 NULL on both sides and 0 differences | CONFIRMED |
| Check descriptions cite no decision numbers | `grep -i decision` on the contract: none | CONFIRMED |
| `percent_published_otherwise` reworded | "Every row with births and a published count, other than 1-4 events, has the percent …" | CONFIRMED |
| New checks bound every NULL | probes A-F | CONFIRMED |
| Nothing else moved | 704 changed rows, all explained; shadow byte-identical | CONFIRMED |

**Sibling round-2 checks:**
- **Prose quoting masked figures:**
  - The Tift race-break quote is present (Fix 1).
  - Catoosa 2004's 26.3%, the 2012 and 2019 spikes, and "up to 22.6 points (Dade 2007)" are quoted as OASIS's figures in sentences saying those rows are masked. That is deliberate, not a finding.
  - Every served figure I recomputed matches: 31%, Jasper 56%, Cobb 0.15% / Bibb 4.26%, Georgia's series and the certificate break, and Sumter/Walton/Macon Hispanic births (none of them race-masked).
- **County add-up checks without a bounded form:** present (Fix 2).
- **Topic-agnostic "NULLs some" where none:** none here. The "no 0% is provably 0 of 0" sentence is true: 0 rows have a bound of 0.

## Cross-Era Consistency

- **NULL sweep:** no column is ~100% NULL in any year.
- **Certificate break:** 7.40%, 7.05%, 6.32%, 6.51% for 2006-2009, pinned and caveated inside the cut.
- **Race break:**
  - Georgia's race groups are served throughout, with the 2007-2008 break caveated.
  - All 84 county-years with over 25% `race_unknown` are now race-masked: their race groups are NULL.
  - From 2013, no county-year is over 17%.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | measures projected by name |
| Era routing (certificate, payer from 2008) | PASS | `payer_recording_eras`, `full_grid_every_year` |
| Filter logic | PASS | every filter has a reason |
| Normalization maps | PASS | complete |
| `strict=False` casts | PASS | none bearing on values |
| Dedup | PASS | no-op behind the collision guard |
| Year extraction | PASS | from the request |
| Mask order (race mask, then decision 4 with the bound; race-masked rows never bounded) | PASS | rebuild agrees cell for cell |
| Race-break facts taken before the race mask | FLAG | Fix 1 |
| Pooling prose under masks | FLAG | Fix 3 |
| Add-up check coverage | FLAG | Fix 2 |
| §4b masks | PASS | audit above |

## Required Fixes

### Fix 1: The race-break prose quotes Tift's masked 2011 black births and says the masked county-years "run far low"
- **Severity**: LOW
- **Issue**: `limitations` (from `bh.race_break_prose(f)`) says: "in 84 county-years of 2000-2012 (none since; 17 counties) more than 25% of births have no recorded race or ethnicity …, so those counties' race groups run far low (Tift: 414 of its births in 2011 had no recorded race or ethnicity, and its black births were 16 in 2011 and 199 in 2015)."
  - On served gold, every one of those 84 county-years has its race groups NULL: the race mask covers them.
  - Tift 2011 black is NULL / NULL / NULL, as it is in the births topic.

  So the prose describes values no longer served and quotes one of them. The race-mask sentence follows, but nothing bridges the two. This is the family-wide item already raised on birth_outcomes, prenatal_care and pregnancies.
- **Evidence**: `maternal_tobacco_use.r2.claude_quotes.log`:
  - "county-years >25% race_unknown: 84 | with race groups NULL (masked): 84";
  - "Tift 2011 black: [{… None, None, None}] | births topic: [{'num_births': None}]".

  Raw `birth_2011_race-eth` Tift Black NH reads "Births = 16".
- **Location**: `limitations_text()` in `src/etl/health/oasis/maternal_tobacco_use/transform.py`, which calls `bh.race_break_prose(f)` with no `masked_note`; `bh._county_race_break_prose`.
- **Suggested fix**: Pass the births topic's bridge as `masked_note`: " The county-years among them with more than 20% of births of unknown race have their race groups NULL here (our mask)." Or fix it once in `_births` for every caller, as proposed for the other births topics.

### Fix 2: The add-up checks skip every sum with a masked part, and there is no bounded form
- **Severity**: LOW
- **Issue**: `counties_add_to_georgia_*` requires all 159 counties published, and the `_partition` checks require every part published. So every sum with a masked part is untested. It is the same helper gap as breastfeeding Fix 2 and the birth_outcomes and prenatal_care round-2 items.
- **Evidence**: `maternal_tobacco_use.r2.claude_sums.log`.
  - **Count:** counties→Georgia 184 of 563 sums untested (race 103, age 61, payer 10, totals 10); race→all 106 of 4,160; mother_age 50; payer 14 of 2,880.
  - **`num_births`:** counties→Georgia 91 of 563 and race→all 97 of 4,160 untested, all under the race mask.
  - **Bounded form:** `0 <= total − Σ published <= Σ masked parts' num_births`, with the place-year's all − race_unknown births standing in for a race-masked row's NULL births. It holds on every testable sum: 182, 64, 8, 8, 91 and 97, 0 violations.
- **Location**: `_sum_checks()` and `_partition()` in `src/etl/health/oasis/_birth_pct.py`
- **Suggested fix**: Add the bounded form beside each exact check. For race-masked rows, cap a race group's births by the place-year's all − race_unknown (as `_hospital.race_county_checks` does).

### Fix 3: SUM(count) / SUM(births) is described as "the share of all births with reported use", but the masks NULL counts while `num_births` stays
- **Severity**: LOW
- **Issue**: Two served sentences give the pooled ratio a meaning, "the share of all births with reported use, counting unknown status as no use":
  - the `num_births` description ("SUM(num_births_tobacco_use) / SUM(num_births) is the share of all births with reported use, counting unknown status as no use");
  - `usage` ("SUM(…) / SUM(…) is a different figure, the share of all births with reported use, counting unknown status as no use").

  The 20%-missing mask NULLs the count on 236 rows and the residual rule on 43, while keeping `num_births` (60,202 births on those 279 rows). A SUM over rows that include them silently counts those births as no use as well. A region total built this way runs low. The pooling qualification the fix pass added elsewhere ("wherever every count is published") is missing from these two sentences.
- **Evidence**: `maternal_tobacco_use.r2.claude_quotes.log`. Counties pooled for the totals row:

  | Year | Over all rows | Over rows with a count | Georgia's own count / births | Masked county totals |
  |---|---|---|---|---|
  | 2019 | 3.910% | 4.067% | 4.012% | 3, 4,884 births |
  | 2012 | 5.770% | 5.847% | 6.034% | 3 |
  | 2004 | 7.547% | 7.644% | 7.727% | 3 |
- **Location**: `usage_text()` and `births_column()` (description) in `src/etl/health/oasis/maternal_tobacco_use/transform.py`; also `percent_column()` ("SUM(…) / SUM(…) is a different, lower figure (usage)").
- **Suggested fix**: Qualify both to rows whose count is published: "SUM(num_births_tobacco_use) / SUM(num_births) over rows with a published count …; where our masks NULL a count, leave its num_births out too".

## NEEDS_JUDGMENT

### Judgment Call 1: The race mask is not in Data Talk's 500-character cut
- **Severity if confirmed**: LOW
- **Suspicion**: The cut explains NULL percents and counts only by the 20% mask. It does not explain the 679 race-group rows whose `num_births` is NULL too (the race mask), so the narrator sees NULL births with no reason. It does say "race groups from 2010 (Georgia) or 2013 (counties)", which steers comparisons away from those years.
- **Evidence available**: `_truncate_at_sentence(limitations, 500)` returns the three cut sentences, 499 characters. The race-mask sentence is far later.
- **Why uncertain**: The cut is full, and prenatal_care carries the same judgment (round 2).
- **Location**: `cut_text()` in `transform.py`
- **If confirmed, suggested fix**: Shorten the county list in the cut sentence to make room for "race groups are NULL where over 20% of a county-year's births lack race (2000-2012)", or put that in `num_births`'s `null_meaning`. The latter is already there, so possibly no change is needed.

## Notes

- **schema_hash** `7d500f72…ee78`; validation 22 pass / 0 fail / 0 warnings; 32 contract quality checks.
- **Masked totals that can be summed back.** 4 of the 42 masked county totals can still be summed exactly from fully published mother's-age rows, and 1 from payers. The same was true in round 1.
  - CLAUDE.md now claims this only for race rows, and the prose says "never rebuild a masked count".
  - This is a quality mask, not disclosure control, so it is not a finding. The mask simply does not hold through those breakdowns.
- **Nits:**
  - The percent's `null_meaning` reads "… (our mask, 16,948 rows); Where more than 20% …", with a capital after a semicolon (`bp.missing_null_meaning`).
  - The docstring's decision 9 has a sentence fragment: "Before that (a judgment item: …)."
  - The docstring says both "these 40 county totals" (decision 9: 100+ births, ≥20%) and "the 42 county totals" (the mask). Both are true, but confusing.
- **Scratch evidence**, under `data/_scratch/health/decisions/reviews/`:
  - `maternal_tobacco_use.r2.claude_rawrebuild.{py,log}` and `_expected.parquet`;
  - `.claude_diff.{py,log}`;
  - `.claude_nullprobe.{py,log}`;
  - `.claude_sums.{py,log}`;
  - `.claude_quotes.{py,log}`;
  - `.claude_crosstopic.{py,log}`;
  - `.claude_rawcells.log` and `.claude_goldtraces.log`;
  - `.claude_shadow.{py,log}` and the `maternal_tobacco_use.r2.claude_shadow/` folder.
