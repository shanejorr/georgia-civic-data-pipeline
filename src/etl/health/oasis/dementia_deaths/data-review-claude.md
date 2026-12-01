# Data Review: dementia_deaths

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review, round 2: decision 3 race mask)
**Status**: NEEDS FIXES

## Summary

The race mask landed exactly as stated, and nothing else in gold moved:

- **The mask set is right.** It covers 35 county-years in 19 counties, 2000-2006, and never Georgia. Recomputed straight from raw bronze, the set over 20% unknown is equal to gold's masked set.
- **The cells are right.** 3,920 `num_deaths` cells and 3,646 cells of each rate are NULLed, all on the seven race groups. Population and the all, sex and `race_unknown` rows are untouched.
- **Nothing else moved.** A shadow rebuild with the mask skipped is byte-identical to `gold_sha_before.txt` (equal to `gold_sha_after_decisions.txt`) in all 52 files. With the mask applied, the shadow is byte-identical to the current gold. Only the seven `year=2000…2006/counties.parquet` files differ from the baseline.

The prose is qualified almost everywhere, with two LOW gaps:

- the `county_populations_add_to_georgia` description still says pooling the counties gives Georgia's crude rate;
- `usage` says the pooled formula equals the crude rate "on a single row", which rebuilds 67,762 rates OASIS withholds on 1-4 deaths.

v1 parity: N/A (health topic).

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| cause | 25 | 25 | 0 | PASS (16 served; 9 unused causes dropped after the zero-death proof) |
| demographic | 12 | 12 | 0 | PASS |

**cause:** every entry is OASIS's label in snake_case and means the same thing. This was verified in round 1 and is unchanged (`map_used` identical).
- `All ADRD Causes` → `all`; the 7 served groups; the 4 Alzheimer's subtypes; the 4 G31 subtypes. `Degenerative Disease of Nervous System` → `degenerative_nervous_system_disease_unspecified` (G31.9, our reading, glossed).
- The 9 causes with no death are mapped and then dropped: `dementia_in_other_diseases` and its 5 subtypes, `frontotemporal_dementia`, `neurocognitive_disorder_with_lewy_bodies`, `corticobasal_degeneration`.
- `gold_values_produced` = the contract enum (16).

**demographic:**
- `All Races`/`All Sexes` → `all`; `White`, `Black or African-American`, `Asian`, `American Indian or Alaska Native`, `Native Hawaiian or Other Pacific Islander`, `Multiracial` (each Not Hispanic) → `white`, `black`, `asian`, `native_american`, `pacific_islander`, `multiracial`.
- `Hispanic` → `hispanic` (any race); `Race Unknown` → `race_unknown` (derived); `Male`/`Female` → `male`/`female`.
- All correct.

**2e Asian/PI:** PASS, split convention. Race buckets present: `asian, black, hispanic, multiracial, native_american, pacific_islander, race_unknown, white`. Bronze has a separate `Native Hawaiian or Other Pacific Islander` row.

**2f exclusivity:** PASS, single convention.

**Row counts:**

| | Rows |
|---|---:|
| total_bronze | 5,818,540 |
| filtered: summary rows | 2,074,540 |
| filtered: non-platform race x ethnicity cells | 2,496,000 |
| filtered: race-eth/sex `all` duplicates of `none` | 208,000 |
| filtered: unused causes (9 × 160 × 11 × 26) | 411,840 |
| derived `race_unknown` (160 × 25 × 26) | +104,000 |
| total_gold (manifest = parquet) | 732,160 = 26 × 28,160 |

The mask changes no row count (checked in `mask_unknown_race` and by the cell diff: 732,160 before and after).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography | county_fips (Georgia → NULL) | MAPPED |
| request `Times` | year | MAPPED |
| Cause | cause | MAPPED |
| Race × Ethnicity, Sex | demographic | MAPPED |
| Deaths | num_deaths | MAPPED |
| Death Rate | death_rate_per_100k | MAPPED |
| Age-Adjusted Death Rate | age_adjusted_death_rate_per_100k | MAPPED |
| Population (`dtt_population`) | num_population | MAPPED |
| SES Vulnerability | — | CORRECTLY EXCLUDED (decided 2026-10-27) |
| Percent of Deaths by Cause | — | CORRECTLY EXCLUDED (computable) |

Contract prose fidelity: no contradiction with the bronze report. The years (2000-2025), the `-5` withholding on 1-4 events and the split race convention all agree.

## Value-Level Spot Checks

Raw bronze was read with the independent reader `data/_scratch/health/decisions/reviews/dementia.claude_raw_trace.py`, which uses no project code.

| Trace | Bronze (Deaths, Death Rate, AA rate) | Gold | Verdict |
|---|---|---|---|
| Global max key metric: Glascock (13125) 2012 male, all ADRD (`c01_sex`) | `[5, 337.837…, 546.1581706]` | 5, 337.84, 546.1581706 | MATCH |
| Global max crude: Taliaferro (13265) 2021 female, all (`c01_sex`) | `[6, 787.4015748031496, 414.25…]` | 6, 787.40 | MATCH |
| Min non-zero: Georgia 2023, `Degeneration of Nervous System Due to Alcohol` (`c01_none`) | `[5, 0.045192964…, 0.0309005]` | 5, 0.0452, 0.0309 | MATCH |
| Max deaths: Georgia 2025, all (`c01_none`) | `[11427, 101.099…, 89.8855059]` | 11,427 | MATCH |
| `none`: Fulton 2024, all | `[871, 79.8739…, 83.257657]` | 871, 79.87, 83.257657, population 1,090,468 | MATCH |
| `race-eth`: Fulton 2024, Black / Alzheimer's / Not Hispanic (`c02`) | `[126, 26.941…, 31.5610041]` | 126, 26.94, 31.5610041 | MATCH |
| `sex`: Fulton 2024, Senile Degeneration of Brain / Female | `[231, 40.8029…, 35.2129178]` | 231, 40.80, 35.2129178 | MATCH |
| 4f `-5`: Fulton 2024, Huntington's (`c01_none`) | `[1, -5, -5, -5]` | 1, NULL, NULL | MATCH |
| Masked: Catoosa (13047) 2004, all ADRD (`c01_race-eth`) | All Ethnicities 29; Not Hispanic 15; Unknown 14 (48.3%); White/Not Hispanic `[15, 27.10, 32.84]` | white, black and hispanic deaths and rates NULL; white population 55,343 (= `dtt_population` `population_2004_age-race-eth`, White, All Detailed Ages, Not Hispanic, 55343); all 29, race_unknown 14, male 10, female 19 kept | MATCH (pre-mask white 15 / 27.10 / 32.84 = bronze) |

**4c sentinel year:** PASS. `rt.decode_file` checks the request's `Times` against the folder year.

**4d aggregates:** Georgia is OASIS's own row. Counties add up exactly outside the race mask (`counties_add_to_georgia`). In masked years, `race_group_counties_bounded_by_georgia` bounds the race groups.

**4e dedup:** N/A. Each key is built once.

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning (2026-10-30T06:04:53Z). The manifest is fresh (06:04:53, transform mtime 05:25). There are no read-loss events.
- `schema_hash`: `b4d6b4a119422083818132877b77c818a2e9cf4ad1906ed073851da384f26982`.

**The race mask, verified three ways:**

1. **Raw shares.** `dementia_deaths.r2.claude_rawshares.log` computes race_unknown ÷ all on `All ADRD Causes` from the raw `race-eth` responses, with no project code:
   - 4,160 place-years; 35 over 20%, in 19 counties, in 2000-2006; Georgia over: 0 (its maximum is 2.1%, in 2004). The gold set is equal.
   - By year: 5/5/6/3/10/3/3.
   - The nearest kept place-years are exactly 20%: 7 county-years at 1 of 5, plus Walker 2001 at 4 of 20. These stay, as "over 20%" says.
2. **Shadow rebuild.** `dementia_deaths.r2.claude_shadow.log` runs the transform's own steps with the gold dir redirected:
   - pre-mask equals the baseline in 52 of 52 files;
   - post-mask equals the current gold in 52 of 52 files.
3. **Cell diff of current gold against the pre-mask frame** (`dementia_deaths.r2.claude_celldiff.log`):
   - `num_deaths`: 3,920 nulled; each rate: 3,646 nulled. 0 un-nulled, 0 changed values.
   - The changed cells are the seven race groups only, in 2000-2006, with 0 on Georgia rows. `num_population` is unchanged.
   - The 2,240 non-race rows in masked county-years keep their counts.
   - Of the masked rows, 3,764 had 0 deaths, 114 had 1-4 and 42 had 5 or more (583 deaths in all).

**§4b masking audit:**
- The race mask is recorded in `masked_values`: 3,646 / 3,646 / 3,920, years 2000-2006, matching the gold. The notes `unknown_race_mask` and `unknown_race_masked_place_years` are present.
- Each masked column's `null_meaning` carries the race-mask clause.
- The no-population mask (9,776 per rate) is unchanged from round 1.

**§15b coverage:** the checks were run on mutated copies in DuckDB memory (`dementia_deaths.r2.claude_mutation.log`):

| Mutation | Checks that fail |
|---|---|
| Restore one masked county-year | `race_groups_masked_where_race_mostly_unknown` (112) |
| Restore one masked cell | that check, plus `groups_add_up_to_all` and `alzheimers_subtypes_add_up_outside_2009_2014` |
| NULL one race cell outside the mask | `counts_null_only_where_race_mostly_unknown` |
| Mask Fulton 2010 | `counts_null_only_where_race_mostly_unknown` (112) |
| +1 on a race group in an unmasked county in 2004, or on Georgia's 2004 black row | `race_groups_add_to_all`, `groups_add_up_to_all`, the crude-rate check |
| Move one death between two race groups (sums kept) | the crude-rate check, `groups_add_up_to_all` |

So no check skips every race group:
- the hierarchy and group checks drop only NULL rows;
- `race_groups_add_to_all` skips only masked county-years;
- `counties_add_to_georgia` skips race groups in 2000-2006 (784 of 2,912 group-year-cause sums), and the bounded check covers those.

**v1 parity:** N/A, no v1 baseline (health topic).

## Cross-Era Consistency

- **Breakdowns:** `none`, `race-eth` and `sex` are one shape a year, and every year 2000-2025 is present (full grid 28,160 rows a year).
- **Georgia's all-ADRD series** has no jump above 1.18x year over year: 2,537 deaths (2000) to 11,427 (2025); age-adjusted 43.1 to 89.9; 2020 103.6 (COVID-19).
- **Cross-year NULL sweep:** no column is ~100% NULL in any year. `num_deaths` NULLs are only the mask's: 560/560/672/336/1,120/336/336 in 2000-2006 (= masked county-years × 7 × 16), 0 from 2007.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Every measure is accounted for |
| Era routing | PASS | One shape per breakdown |
| Filter logic | PASS | Filters recorded with reasons |
| Normalization completeness | PASS | 25 + 12 entries, 0 unmapped |
| `strict=False` casts | PASS | The negative-value guard runs after decoding |
| Dedup | PASS | Documented no-op |
| Year extraction | PASS | Request `Times` |
| Race mask order | PASS | After the pins, group sums and no-population proof (they read published counts); `served_facts` after it. The facts taken before the mask are Georgia-only or outside 2000-2006 (Alzheimer's shortfall: 183 rows before and after). `multiracial_lowest_from` re-run on masked gold: 2013, unchanged |
| Served check prose | FLAG | Fix 1 |
| Pooling usage | FLAG | Fix 2 |

## Required Fixes

### Fix 1: `county_populations_add_to_georgia` still says pooling the counties gives Georgia's crude rate
- **Severity**: LOW
- **Issue**: The served description of this quality check reads "County populations add up to Georgia's for every group but race_unknown, so the pooled crude rate of all counties is Georgia's".
  - Under the race mask, race groups' county deaths are NULL in 35 county-years of 2000-2006 while their populations stay.
  - So for race groups in those years, the pooled crude rate of all counties is not Georgia's, whether the pool runs over the rows with a count (as `usage` says) or naively.
  - The hospital topics already limit this clause; the sibling round-2 review of `deaths_by_cause_nchs_rankable` (Fix 1) names this topic as carrying the same text.
- **Evidence**: `dementia_deaths.r2.claude_pooling.log`, 2004, cause `all`. Columns: Georgia's crude rate / pooled over county rows with a count / naive SUM over all county rows:

  | Group | Georgia | Pooled (rows with a count) | Naive |
  |---|---:|---:|---:|
  | all | 40.39 | 40.39 | 40.39 |
  | white | 54.25 | 55.14 | 53.03 |
  | black | 22.82 | 22.87 | 22.74 |
  | hispanic | 3.49 | 3.34 | 3.32 |

  The contract text is `contracts/health/dementia_deaths.odcs.yaml`, quality `county_populations_add_to_georgia`.
- **Location**: `quality_checks()` in `src/etl/health/oasis/dementia_deaths/transform.py`, the `county_populations_add_to_georgia` dict.
- **Suggested fix**: Word it as `hospital_discharges_by_cause` does: "County populations add up to Georgia's for every group but race_unknown (the race mask keeps them), so the pooled crude rate of all counties is Georgia's for all, male and female." No gold change.

### Fix 2: `usage` says the pooled formula equals the crude rate "on a single row"
- **Severity**: LOW
- **Issue**: `usage` reads "SUM(num_deaths) * 100000 / SUM(num_population) over rows where num_deaths is not NULL is their crude death rate (pooled_rates), equal to death_rate_per_100k on a single row."
  - On a single row with 1-4 deaths, OASIS withholds the rate, so `death_rate_per_100k` is NULL while the formula returns a value.
  - The sentence is therefore false there, and it invites rebuilding a withheld rate.
  - It contradicts the key metric's `null_meaning` ("Never recompute a withheld rate from the counts") and the domain rule "Keep hidden rates NULL; never recompute them from counts".
  - congenital_syphilis and fetal_deaths dropped the same claim (fix ledger); STI says "Never compute it for a single row".
- **Evidence**: `dementia_deaths.r2.claude_pooling.log` finds 67,762 served rows (not race_unknown, population > 0, 1-4 deaths, crude rate NULL) where the formula yields a figure OASIS withholds. Example: Appling (13001) 2000, all, `parkinsons_disease_only`: 1 death, population 17,396, crude NULL; the formula gives 5.75.
- **Location**: `USAGE` in `src/etl/health/oasis/dementia_deaths/transform.py`.
- **Suggested fix**: Replace "equal to death_rate_per_100k on a single row" with "(never for a single row: where OASIS withholds a rate on 1-4 deaths, it stays withheld)". The hospital wording "on a single row where OASIS publishes it" would also be true. Pooling across places stays legitimate. No gold change.

## NEEDS_JUDGMENT

### Judgment Call 1: "the platform adds no suppression of its own" beside a mask that NULLs counts
- **Severity if confirmed**: LOW
- **Suspicion**: `rt.SUPPRESSION_SENTENCE` in `limitations` says "OASIS publishes every count, however small … the platform adds no suppression of its own". The race mask now NULLs 3,920 counts.
- **Evidence available**:
  - The same `limitations` names the mask inside Data Talk's cut ("Race groups are NULL in 35 county-years (2000-2006) with over 20% unknown race") and again after it.
  - `num_deaths`' description says "NULL only by the race mask".
- **Why uncertain**: "suppression" reads as small-cell disclosure control, which this quality mask is not. This is the same judgment as the `deaths_by_cause_nchs_rankable` round-2 review's Judgment Call 1, carried to the helper.
- **Location**: `rt.SUPPRESSION_SENTENCE` (`src/etl/health/oasis/_rate_topic.py`).
- **If confirmed, suggested fix**: At the next helper pass, "adds no small-cell suppression of its own (its masks are named below)".

### Judgment Call 2: the mask has no minimum-deaths floor (carried)
- **Severity if confirmed**: LOW
- **Suspicion**: 15 of the 35 masked county-years rest on a total of 4 or fewer ADRD deaths:
  - Dade 2001 and Quitman 2001: 1 death each, of unknown race;
  - Camden, Clinch and Rabun 2000: 3 each;
  - Charlton 2004: 3, of which 2 unknown.

  3,764 of the 3,920 masked counts were 0.
- **Evidence available**: `dementia_deaths.r2.claude_rawshares.log` (the full masked list with totals).
- **Why uncertain**: The rule as decided (Shane, decision 3) has no floor, and the hospital review already logged this as an optional owner question.
- **Location**: `_hospital.mask_unknown_race` / `rt.UNKNOWN_RACE_SHARE_MAX`.
- **If confirmed, suggested fix**: A platform-wide floor (for example, mask only where the total is 5 or more), decided once for every OASIS topic.

## Notes

- schema_hash `b4d6b4a119422083818132877b77c818a2e9cf4ad1906ed073851da384f26982`; validation 22/0/0; 732,160 rows; 26 years.
- Data Talk's cut is 499 characters and ends with the mask clause (`_truncate_at_sentence(limitations, 500)`).
- Qualified prose (no finding):
  - `limitations` "Counties add up to Georgia, except a race group's deaths in a year the race mask NULLs some of its county rows";
  - the race sentence "add up to all wherever the race mask (below) leaves them";
  - the `demographic` description;
  - the pooling sentences in `usage` and on the crude rate;
  - the `counties_add_to_georgia` and `race_groups_add_to_all` descriptions.
- Code tallies quoted in `null_meaning` (`-5` 67,593; `-2` 283; no-population 9,776) count OASIS's codes and our no-population mask, and stay true on served gold. Two nits, not fixes:
  - 114 race-masked rows had 1-4 deaths, so their rates were already withheld;
  - 160 of the 9,776 no-population rows have a NULL count (race mask), where the prose says "the count stays 0".
- The helper pass of 2026-10-29 left this gold byte-identical (the pre-mask shadow equals the baseline).
- The unscaled `pooled_rates` per-N is the platform item `fix-weighted-rate-scale`, not a topic fix.
- Scratch: `data/_scratch/health/decisions/reviews/dementia_deaths.r2.claude_*` (shadow pre/post gold, pre-mask parquet, logs).
