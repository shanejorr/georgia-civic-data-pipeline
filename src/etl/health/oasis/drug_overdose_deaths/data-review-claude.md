# Data Review: drug_overdose_deaths

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review, round 2: decision 3 race mask)
**Status**: NEEDS FIXES

## Summary

The race mask landed exactly as stated, and nothing else in gold moved:

- **The mask set is right.** It covers 33 county-years in 28 counties, 2000-2006 and 2013, and never Georgia. Recomputed straight from raw bronze, the set over 20% unknown is equal to gold's masked set.
- **The cells are right.** 1,386 `num_deaths` cells and 1,308 cells of each rate are NULLed, all on the seven race groups. Population and the all, sex and `race_unknown` rows are untouched.
- **Nothing else moved.** A shadow rebuild with the mask skipped is byte-identical to `gold_sha_before.txt` (equal to `gold_sha_after_decisions.txt`) in all 52 files. With the mask applied, the shadow is byte-identical to the current gold. Only the eight `year=2000…2006,2013/counties.parquet` files differ.

There are three LOW prose fixes:

- the mask commit left literal `{COUNT}` and `{POPULATION}` placeholders in the served `usage`;
- the `county_populations_add_to_georgia` description still says pooling the counties gives Georgia's crude rate;
- `usage` says the pooled formula equals the crude rate "on a single row", which rebuilds 34,174 rates OASIS withholds.

v1 parity: N/A (health topic).

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| drug_type | 6 | 6 | 0 | PASS |
| demographic | 12 | 12 | 0 | PASS |

**drug_type:** each entry is correct and unchanged since round 1:
- `Drug Overdoses Without F-Codes` → `all`;
- `All Opioids Without F-Codes` → `any_opioid`;
- `Natural, Semi-synthetic, Synthetic Opioids Without F-Codes` → `natural_semisynthetic_or_synthetic_opioid`;
- `Synthetic Opioids other than Methadone Without F-Codes` → `synthetic_opioid_other_than_methadone`;
- `Heroin Without F-Codes` → `heroin`;
- `Methadone Without F-Codes` → `methadone`.

`gold_values_produced` = the contract enum (6).

**demographic:** the same 12-entry map as every OASIS rate topic (Not Hispanic race groups, `Hispanic` any race, derived `race_unknown`, `Male`/`Female`). Correct.

**2e Asian/PI:** PASS, split convention. Race buckets present: `asian, black, hispanic, multiracial, native_american, pacific_islander, race_unknown, white`.

**2f exclusivity:** PASS, single convention.

**Row counts:**

| | Rows |
|---|---:|
| total_bronze | 1,465,100 |
| filtered: summary rows | 566,540 |
| filtered: non-platform race x ethnicity cells | 599,040 |
| filtered: race-eth/sex `all` duplicates | 49,920 |
| derived `race_unknown` (160 × 6 × 26) | +24,960 |
| total_gold (manifest = parquet) | 274,560 = 26 × 10,560 |

The mask changes no row count (cell diff: 274,560 before and after).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography | county_fips (Georgia → NULL) | MAPPED |
| request `Times` | year | MAPPED |
| Cause (drug list) | drug_type | MAPPED |
| Race × Ethnicity, Sex | demographic | MAPPED |
| Deaths | num_deaths | MAPPED |
| Death Rate | death_rate_per_100k | MAPPED |
| Age-Adjusted Death Rate | age_adjusted_death_rate_per_100k | MAPPED |
| Population (`dtt_population`) | num_population | MAPPED |
| SES Vulnerability | — | CORRECTLY EXCLUDED |
| Percent of Deaths by Cause | — | CORRECTLY EXCLUDED |

Contract prose fidelity: no contradiction with the bronze report.

## Value-Level Spot Checks

Raw bronze was read with the independent reader `data/_scratch/health/decisions/reviews/acsc.claude_raw_trace.py`, which uses no project code.

| Trace | Bronze (Deaths, Death Rate, AA rate) | Gold | Verdict |
|---|---|---|---|
| Global max key metric: Crisp (13081) 2023, White / Not Hispanic, all (`c01_race-eth`) | `{Deaths: 12, Death Rate: 126.090…, AA: 152.7910938}` | 12, 126.09, 152.7910938, population 9,517 | MATCH |
| Max deaths: Georgia 2025 / 2022, all (`c01_none`) | 2025 `{1679, 14.8547…, 14.7521119}` | 1,679, 14.85, 14.75; 2022 2,678 (pinned) | MATCH |
| `none`: Fulton 2025, all | `{199, 18.1108…, 16.716982}` | 199, 18.11, 16.716982, population 1,098,791 | MATCH |
| `none`: Georgia 2025, synthetic opioids | `{785, 6.9452…, 7.1859901}` | 785, 6.95, 7.1859901 | MATCH |
| `race-eth`: Fulton 2024, Black / All Opioids / Not Hispanic | `{82, 17.5332…, 16.3122151}` | 82, 17.53, 16.3122151 | MATCH |
| `sex`: Fulton 2024, Heroin / Male | `{6, 1.1443…, 0.9462817}` | 6, 1.14, 0.9462817 | MATCH |
| 4f `-5`: Fulton 2024, Methadone (`c01_none`) | `{2, -5, -5, -5}` | 2, NULL, NULL | MATCH |
| Masked: Polk (13233) 2006, all (`c01_race-eth`) | All Ethnicities 7; Not Hispanic 5; Unknown 2 (28.6%); White/Not Hispanic `{5, 16.4989…, 16.5745366}` | white deaths and both rates NULL, population 30,305 kept; all 7, race_unknown 2, male 3 kept | MATCH (pre-mask white 5 / 16.50 / 16.57 = bronze) |

**4c sentinel year:** PASS (request `Times`).

**4d aggregates:** Georgia is OASIS's own row. Counties add up exactly outside the mask; `race_group_counties_bounded_by_georgia` covers the masked years.

**4e dedup:** N/A.

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning (2026-10-30T06:05:45Z). The manifest is fresh (06:05:44; transform mtime 05:27). There are no read-loss events.
- `schema_hash`: `ecfdd55396eaa8875f7df19b592dc159630e126efd00682690111632ebefd1b1`.

**The race mask, verified three ways:**

1. **Raw shares.** `drug_overdose_deaths.r2.claude_rawshares.log` computes race_unknown ÷ all on `Drug Overdoses Without F-Codes` from the raw `race-eth` responses, with no project code:
   - 4,160 place-years; 33 over 20%, in 28 counties, in 2000-2006 and 2013; Georgia over: 0 (its maximum is 3.4%, in 2002). The gold set is equal.
   - By year: 5/5/7/3/1/4/7, plus 1 in 2013 (Laurens, 1 of 4).
   - The only kept place-years at the line are exactly 20% (1 of 5): Forsyth 2000, 2003 and 2005, Murray 2002, Dawson 2025.
2. **Shadow rebuild.** `drug_overdose_deaths.r2.claude_shadow.log`: pre-mask equals the baseline in 52 of 52 files; post-mask equals the current gold in 52 of 52.
3. **Cell diff** (`drug_overdose_deaths.r2.claude_celldiff.log`):
   - `num_deaths`: 1,386 nulled; each rate: 1,308 nulled. 0 un-nulled, 0 changed values.
   - The changed cells are the seven race groups only, with 0 on Georgia rows. `num_population` is unchanged.
   - The 792 non-race rows in masked county-years keep their counts.

**§4b masking audit:**
- The race mask is recorded in `masked_values` (1,308 / 1,308 / 1,386, years 2000-2006 and 2013) and in the notes `unknown_race_mask` and `unknown_race_masked_place_years`.
- Each masked column's `null_meaning` carries the race-mask clause.
- The no-population mask (3,666 per rate) is unchanged.

**§15b coverage:** mutations in DuckDB memory (`drug_overdose_deaths.r2.claude_mutation.log`):

| Mutation | Checks that fail |
|---|---|
| Restore one masked county-year | `race_groups_masked_where_race_mostly_unknown` (42) |
| Restore one masked cell | the three subset checks, plus the mask check |
| NULL a race cell outside the mask | `counts_null_only_where_race_mostly_unknown`, `drug_types_never_exceed_all` |
| Mask Fulton 2010 | `counts_null_only_where_race_mostly_unknown` (42) |
| +1 on Fulton black 2004 | `race_groups_add_to_all`, `race_group_counties_bounded_by_georgia`, the crude-rate check |
| Move one death white → black in Fulton 2004 | `race_group_counties_bounded_by_georgia`, the crude-rate check |

No check skips every race group. The 2026-10-29 helper pass changed `_overdose.subset_checks` only by adding options; the topic's subset SQL is the same apart from the `skip_null_rows` wrapper the mask commit added.

**v1 parity:** N/A, no v1 baseline (health topic).

## Cross-Era Consistency

- **Breakdowns:** `none`, `race-eth` and `sex` are one shape a year, 2000-2025, full grid 10,560 rows a year.
- **Georgia all-overdose series:** 383 (2000) to 2,678 (2022) to 1,679 (2025). The largest year-over-year move is 1.37x (2019 → 2020), a real change; the pinned 2006 opioid dip is caveated.
- **Cross-year NULL sweep:** no column is ~100% NULL in any year. `num_deaths` NULLs are only the mask's: 210/210/294/126/42/168/294 in 2000-2006 and 42 in 2013 (= masked county-years × 7 × 6).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Every measure is accounted for |
| Era routing | PASS | One batch per breakdown per year |
| Filter logic | PASS | Recorded with reasons |
| Normalization completeness | PASS | 6 + 12 entries, 0 unmapped |
| `strict=False` casts | PASS | Negative-value guard |
| Dedup | PASS | Documented no-op |
| Year extraction | PASS | Request `Times` |
| Race mask order | PASS | After the pins and the no-population proof; `served_facts` after it. The facts taken before the mask (`race_facts`, opioid shares, peak, overlap) are Georgia rows, and the newest-year county counts are 2025, so none is touched by the mask. Served-row figures (73% without a rate, the highest rate 152.8) are taken after it |
| Served `usage` text | FLAG | Fixes 1 and 3 |
| Served check prose | FLAG | Fix 2 |

## Required Fixes

### Fix 1: Literal `{COUNT}` and `{POPULATION}` placeholders in the served `usage`
- **Severity**: LOW
- **Issue**: The served `usage` now reads "Never sum {COUNT} or {POPULATION} across drug_type values: the types overlap and nest, and the population repeats on every row."
  - The `USAGE` string line holding that sentence lost its `f` prefix when the race-mask sentences were inserted, so the column names never get filled in.
  - Before the mask commit it read "Never sum num_deaths or num_population across drug_type values" (`git show b1b210f6:contracts/health/drug_overdose_deaths.odcs.yaml`, usage).
  - This is the topic's main misuse warning (summing overlapping drug types), served to REST, MCP and Data Talk. The `non_additive` declaration and the `drug_type` description ("Never sum across drug_type") still carry the rule, so the damage is limited.
- **Evidence**: `contracts/health/drug_overdose_deaths.odcs.yaml`, line 25: `use Georgia''s own row. Never sum {COUNT} or {POPULATION} across drug_type values`. The source is `src/etl/health/oasis/drug_overdose_deaths/transform.py`, `USAGE`, line 625: `"Georgia's: use Georgia's own row. Never sum {COUNT} or {POPULATION} across "`, which has no `f` prefix.
- **Location**: `USAGE` in `src/etl/health/oasis/drug_overdose_deaths/transform.py`.
- **Suggested fix**: Make that line an f-string (or write the names out), re-run, and confirm the contract reads "Never sum num_deaths or num_population across drug_type values". No gold change.

### Fix 2: `county_populations_add_to_georgia` still says pooling the counties gives Georgia's crude rate
- **Severity**: LOW
- **Issue**: The served description of this quality check reads "County populations add up to Georgia's for every group but race_unknown, so the pooled crude rate of all counties is Georgia's".
  - Under the race mask, race groups' county deaths are NULL in 33 county-years while their populations stay.
  - So for race groups in those years, the pooled crude rate of all counties is not Georgia's, whether the pool runs over the rows with a count (as `usage` says) or naively.
  - This is the same gap the `deaths_by_cause_nchs_rankable` round-2 review (Fix 1) names for this topic.
- **Evidence**: `drug_overdose_deaths.r2.claude_pooling.log`, 2006, `drug_type = 'all'`. Columns: Georgia's crude rate / pooled over county rows with a count / naive:

  | Group | Georgia | Pooled (rows with a count) | Naive |
  |---|---:|---:|---:|
  | all | 7.70 | 7.70 | 7.70 |
  | white | 10.44 | 10.54 | 10.14 |
  | black | 4.39 | 4.43 | 4.39 |
  | hispanic | 0.71 | 0.73 | 0.71 |
- **Location**: `quality_checks()` in `src/etl/health/oasis/drug_overdose_deaths/transform.py`, the `county_populations_add_to_georgia` dict.
- **Suggested fix**: "County populations add up to Georgia's for every group but race_unknown (the race mask keeps them), so the pooled crude rate of all counties is Georgia's for all, male and female." (the hospital topics' wording). No gold change.

### Fix 3: `usage` says the pooled formula equals the crude rate "on a single row"
- **Severity**: LOW
- **Issue**: `usage` reads "SUM(num_deaths) * 100000 / SUM(num_population) over rows where num_deaths is not NULL is their crude death rate (pooled_rates), equal to death_rate_per_100k on a single row."
  - On a single row with 1-4 deaths, OASIS withholds the rate (NULL here), while the formula returns a value.
  - So the claim is false there, and it invites rebuilding a withheld rate, against the `null_meaning` ("Never recompute a withheld rate from the counts") and the limitations ("never recomputes a withheld rate").
  - congenital_syphilis and fetal_deaths dropped the same claim; STI says "Never compute it for a single row".
- **Evidence**: `drug_overdose_deaths.r2.claude_pooling.log` finds 34,174 served rows (not race_unknown, population > 0, 1-4 deaths, crude NULL). Example: Appling (13001) 2000, all, all: 1 death, population 17,396, crude NULL; the formula gives 5.75.
- **Location**: `USAGE` in `src/etl/health/oasis/drug_overdose_deaths/transform.py` (the same edit as Fix 1).
- **Suggested fix**: Replace "equal to death_rate_per_100k on a single row" with "(never for a single row: where OASIS withholds a rate on 1-4 deaths, it stays withheld)". No gold change.

## NEEDS_JUDGMENT

### Judgment Call 1: the mask rests almost entirely on tiny totals here
- **Severity if confirmed**: LOW
- **Suspicion**: 32 of the 33 masked county-years have 4 or fewer overdose deaths in total. Polk 2006, with 7, is the exception.
  - 10 have a single death, of unknown race: Berrien and Pike 2000, Rabun 2001, Appling, Stewart and Worth 2002, Early 2003, Early and Ware 2005, Lee 2006.
  - In those, the masked race-group counts were exact zeros plus at most one death.
  - The 2013 entry (Laurens, 1 of 4) is the only masked year after 2006.
- **Evidence available**: `drug_overdose_deaths.r2.claude_rawshares.log` (the full list with totals). The CLAUDE.md section already says "Measured on a small total, so a county with only a few overdose deaths can trip it".
- **Why uncertain**: The rule as decided has no floor (Shane, decision 3), and the hospital review logged the floor question as optional. Here the effect is most visible: the mask hides 1,386 cells to avoid bias from 1-2 unknown deaths per county-year.
- **Location**: `_hospital.mask_unknown_race` / `rt.UNKNOWN_RACE_SHARE_MAX`.
- **If confirmed, suggested fix**: A platform-wide minimum total (for example 5 or more events) before the share is tested, decided once for every OASIS topic.

### Judgment Call 2: "the platform adds no suppression of its own" beside a mask that NULLs counts
- **Severity if confirmed**: LOW
- **Suspicion**: `rt.SUPPRESSION_SENTENCE` in `limitations` says "OASIS publishes every count, however small … the platform adds no suppression of its own". The race mask NULLs 1,386 counts.
- **Evidence available**:
  - The mask is named inside Data Talk's cut ("Race groups are NULL in 33 county-years (2000-2006 and 2013) with over 20% unknown race").
  - It is named again after the cut, and `num_deaths` says "NULL only by the race mask".
- **Why uncertain**: "suppression" reads as small-cell disclosure control. This is the same carried judgment as the `deaths_by_cause_nchs_rankable` round-2 review.
- **Location**: `rt.SUPPRESSION_SENTENCE` (`src/etl/health/oasis/_rate_topic.py`).
- **If confirmed, suggested fix**: At the next helper pass, "adds no small-cell suppression of its own (its masks are named below)".

## Notes

- schema_hash `ecfdd55396eaa8875f7df19b592dc159630e126efd00682690111632ebefd1b1`; validation 22/0/0; 274,560 rows; 26 years.
- Data Talk's cut is 497 characters and holds the mask clause, the MIOV contrast and "never add across them".
- Qualified prose (no finding):
  - `limitations` "Counties add up to Georgia, except a race group's deaths in a year the race mask NULLs some of its county rows";
  - the race sentence "add up to all wherever the race mask (below) leaves them";
  - the `demographic` description;
  - the crude-rate description's pooling ("race rows the race mask NULLs left out");
  - the `counties_add_to_georgia` description.
- Pre-existing nit, not a fix: the key metric's `-2` `null_meaning` says "so a crude rate can exist where this one does not (code -2, 89 rows)". In this topic no row has an age-adjusted rate NULL beside a published crude rate (0 rows), and every age-adjusted NULL with residents has 1-4 deaths. dementia_deaths fitted the same helper text in its round 1 (`ADJUSTED_MINUS_2_NOTE`).
- The unscaled `pooled_rates` per-N is the platform item `fix-weighted-rate-scale`, not a topic fix.
- Scratch: `data/_scratch/health/decisions/reviews/drug_overdose_deaths.r2.claude_*` (shadow pre/post gold, pre-mask parquet, logs).
