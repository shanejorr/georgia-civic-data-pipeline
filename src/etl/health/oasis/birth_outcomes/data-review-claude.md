# Data Review: birth_outcomes

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The data is right and the 2026-10-30 fix pass landed as stated. I rebuilt all 270,240 rows from the raw OASIS responses with my own decoder and my own reading of the masks: 0 mismatches on every key, percent, count and births figure.
- **Decision 3 race mask:** 97 county-years (2000-2012, 19 counties, never Georgia); 905 percents, 2,037 counts and 2,037 births NULLed. These are exactly the births topic's NULL place-years.
- **Nothing else moved.** Against the post-decision gold, the only changed cells are those 2,037 race-group rows, each going from a value to NULL. The 26 state files are byte-identical to `gold_sha_after_decisions.txt`.
- **Earlier fixes are in place:**
  - the new checks catch every NULL regression I injected;
  - `num_births` now equals the births topic's on all 74,880 joinable rows, NULLs included;
  - the births column states the preterm 2008-2014 and 2021 exception.

Four LOW fixes, all prose or check coverage, none in the data:
1. The race-break prose quotes a now-NULL figure.
2. Three column texts say the 20%-missing mask NULLs some rows; it NULLs none here.
3. The county add-up checks test no race group in 2000-2012.
4. The pooling instruction is not qualified for the race mask.

v1 parity: N/A (health has no v1 baseline).

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| demographic | 9 | 9 | 0 | PASS |
| mother_age | 10 | 10 | 0 | PASS |
| payer | 8 | 8 | 0 | PASS |
| outcome | 3 | 3 | 0 | PASS |

Every map entry, checked for meaning (unchanged since the 2026-10-30 morning review):
- **demographic:** All Races → all; Hispanic (All Races × Hispanic) → hispanic. Each race × Not Hispanic cell maps to its group: White → white, Black or African-American → black, Asian → asian, American Indian or Alaska Native → native_american, Native Hawaiian or Other Pacific Islander → pacific_islander, Multiracial → multiracial. Race Unknown → race_unknown (our residual). All correct; my raw rebuild uses exactly these cells.
- **mother_age:** All Mothers Reproductive → all; "10 - 14" … "45 - 55" → 10_14 … 45_55. Correct.
- **payer:** All Payors → all; Medicaid payors → medicaid; Medicare payors → medicare; Private Insurance → private_insurance; Self-Pay payors → self_pay; Peachcare payors → peachcare; All other payors → other; Unknown payors → unknown. Correct.
- **outcome:** Low Birthweight Births <2,500 grams → low_birthweight; Very Low Birthweight Births <1,500 grams → very_low_birthweight; Premature Births <37 Weeks Gestation → preterm. Correct.

`gold_values_produced` equals the contract enum for all four columns.

- **2e Asian/PI:** PASS, split convention. `pacific_islander` is a separate bucket (Georgia 2025 has all nine values).
- **2f Mutual exclusivity:** PASS, single convention. No `asian_pacific_islander` rollup.

**Row reconciliation (unchanged by the fix pass):**
- 305,578 rows decoded from 130 responses; 219,658 filtered with stated reasons:
  - summary rows: 68,458;
  - race-only and ethnicity cells: 99,840;
  - duplicate `all` rows: 8,320 + 4,160;
  - SES rows: 24,960;
  - payer rows before 2008 (5c): 8,960;
  - medicare and peachcare rows outside their years (5a): 4,960.
- Each kept wide row becomes three outcome rows.

| Years | Rows a year |
|---|---:|
| 2000-2007 | 8,640 |
| 2008-2012, 2015, 2017-2025 | 11,040 |
| 2013-2014 | 12,000 |
| 2016 | 11,520 |

The total is 270,240, equal to the manifest's `total_gold` and the parquet row count. The race mask NULLs cells and keeps every row.

## Column Coverage

| Bronze column | Gold column | Verdict |
|---|---|---|
| Geography | county_fips (Georgia → NULL) | MAPPED |
| request Times | year | MAPPED |
| Race x Ethnicity | demographic | MAPPED |
| Age (mother's) | mother_age | MAPPED |
| Payor | payer | MAPPED (from 2008) |
| SES Vulnerability | none | CORRECTLY EXCLUDED (no SES category yet) |
| Births | num_births | MAPPED |
| Low / Very Low Birthweight Births, Premature Births | num_births_with_outcome (by outcome) | MAPPED |
| the three Percent measures | pct_of_births (/100) | MAPPED |
| other 26 measures | none | CORRECTLY EXCLUDED |

Every gold column traces back to bronze.

**Contract prose against the bronze document:** no contradiction on the years, the `-5` suppression, the percent scale or the split race convention. The one known disagreement, the bronze document's "births is not their `metric_component` denominator", is the carried owner judgment (Judgment Call 1).

**Prose against the served gold:** several served claims are checked under Notes. Three contradictions are Fixes 1, 2 and 4.

## Value-Level Spot Checks

**The independent rebuild** is `birth_outcomes.r2.claude_rawrebuild.py`, which reads only gzip and JSON. It applies:
- the one-way slices, the residual and the payer eras;
- `-5` → NULL, OASIS null → 0, /100, and the no-births mask;
- the race mask, recomputed from raw: race_unknown births (all minus the seven groups) × 5 > all births on the place-year;
- the integer-exact 20% rule.

Output:
```
expected rows 270,240; gold rows 270,240
num_births mismatches: 0; num_births_with_outcome mismatches: 0; pct_of_births mismatches: 0
race mask: 97 place-years, 19 counties, years 2000-2012, georgia 0; cells pct 905, count 2037, births 2037
decision 4: tested 0, bounded 0 (0%: 0, withheld: 0), total 0; race_unknown counts nulled 0
race-masked place-years == births topic's NULL place-years: True (ours 97, births 97)
```

Quoted traces, edge cases of the new mask first (raw cells are the first copy):

| Trace | Bronze | Gold (low_birthweight, mother_age and payer `all`) | Verdict |
|---|---|---|---|
| Masked, deep: Tift 2011 (`birth_2011_none`, `birth_2011_race-eth`) | all: Births 578, LBW 58, 10.0346%. Black × Not Hispanic: Births 16, LBW 8, Percent 50. White: 43, 10, 23.2558%. race_unknown = 414 of 578 = 71.6% | all 0.100346 / 58 / 578; black NULL / NULL / NULL; white NULL / NULL / NULL; race_unknown NULL / 35 / 414 | MATCH (masked; all and race_unknown kept) |
| Masked, at the edge: Rabun 2001 | all: Births 174, LBW 12. White: 117, 9, 7.6923%. Hispanic: 20, null, 0. race_unknown 35 / 174 = 20.11% | white and hispanic NULL in all three columns; race_unknown NULL / 3 / 35 | MATCH (just over 20%) |
| Not masked, at the edge: Hart 2008 | all: Births 296, LBW 44, 14.8649%. White: 169, 28, 16.5680%. Black: 43, 11, 25.5814%. race_unknown 59 / 296 = 19.93% | white 0.165680 / 28 / 169; black 0.255814 / 11 / 43 | MATCH (just under 20%, kept) |
| Max percent (r1, unchanged): `birth_2019_mage` Barrow 45-55 | Births 5; Premature 5, Percent 100 | preterm 1.0 / 5 / 5 | MATCH |
| Max count (r1, unchanged): `birth_2007_none` Georgia | Births 150804; Premature 21256, 14.0951% | 0.140951 / 21256 / 150804 | MATCH |
| Inexact year (r1, unchanged): `birth_2021_none` Georgia | Births 123971; LBW 13148, 10.6084% | 0.106084 / 13148 / 123971; 13148 / 0.106084 = 123,939 = births − 32 (pinned) | MATCH |

- **Ordinary entity per breakdown:** covered by the full rebuild. Every place, slice and outcome in every year matches.
- **4c Sentinel year attribution:** N/A. Year comes from the request's `Times`.
- **4d Aggregates:**
  - Georgia comes from bronze, never derived. `race_unknown` is the only derived row and matches my raw residual everywhere.
  - Race groups and mother's ages add up to all, and counties to Georgia, where every count is published. The masked race county-years are bounded in Fix 3's probe: 0 violations.
- **4e Dedup:** N/A. Each key is built once, with the collision guard.
- **4f Suppression:** OASIS uses only `-5` on these percents (64,768 cells), all NULL in gold. Counts are never coded.

**Cross-topic equalities (previous Fix 2):**
- **births:** joined on year, place, demographic and mother_age (payer `all`), per outcome: 74,880 of 74,880 rows join, with 0 mismatches including NULL against value. 679 rows are NULL in both.
- **births_by_payer:** joined on year, place and payer: 15,200 of 15,200 rows, 0 mismatches.

## Validation Cross-Read

- **`_validation.json`:** passed. 22 pass, 0 fail, 0 warn.
  - Timestamp 05:45:33.77Z, after the manifest's 05:45:33.30Z.
  - Transform mtime 05:29Z; `_birth_pct.py` 05:37:57Z, `_births.py` 05:14Z and `_payer.py` 05:37:58Z all predate the run. Fresh.
  - `contract_parquet_schema`, `contract_quality_sql` (33 checks), `grain_uniqueness` and `foreign_keys` all pass.
- **`schema_hash`:** `4a5680d16f5e8df1bff4f276133726ade64734f44611282e4bbbc191de57be9d`, version 1.0.0.
  - The hash changed from `92e6fca2…` because `num_births` went from `required: true` to `false`.
  - The topic is unapproved, so 1.0.0 stays.

**§4b masking audit:**
- **`mask_no_births`:**
  - recorded as 50,844 cells in per-year, per-outcome events;
  - documented in `pct_of_births.null_meaning`;
  - enforced by `no_percent_without_births`.
  - 756 of those rows are race groups in masked county-years, so they now show `num_births` NULL rather than 0. See Notes.
- **`mask_unknown_race` (new here):**
  - recorded as three manifest events (905, 2,037 and 2,037) with reason and years 2000-2012; the manifest note `race_mask` agrees;
  - documented in the `null_meaning` of all three metric columns and in `limitations`;
  - enforced by three checks: `race_groups_masked_where_race_mostly_unknown`, `births_null_only_where_race_masked` and `count_null_only_where_masked`.
- **`mask_missing_share`:**
  - fires on no row; my independent integer recompute agrees (0 tested, 0 bounded);
  - documented and enforced by `masked_where_over_20_percent_unknown`.

**New checks, probed** (`birth_outcomes.r2.claude_nullprobe.py`, the contract's 33 quality SQL entries run on in-memory regressions):
```
real failing checks: []
A_count_null_on_withheld failing checks: [('count_null_only_where_masked', 64392)]
B_births_null_on_age_row failing checks: [('births_null_only_where_race_masked', 3)]
C_race_mask_undone_tift_2011_black failing checks: [('race_groups_masked_where_race_mostly_unknown', 3)]
D_extra_race_count_null failing checks: [('count_null_only_where_masked', 3)]
```
The previous Fix 1 (nothing bounded a NULL count) is resolved.

**§15b coverage:** the quality list covers:
- the percent proof (bounded in the inexact years), withholding, no-births and the residual;
- count ≤ births, one breakdown per row, births equal across outcomes (now allowing all-NULL);
- the add-up checks on both counts, the payer eras and the full grid;
- decision 4 and VLBW inside LBW;
- the three race-mask and NULL-bound checks.

One gap is Fix 3: the county add-up checks are blind to race groups in every masked year.

**Fix-pass claims (the brief):**

| Claim | Evidence | Verdict |
|---|---|---|
| Race mask: 2,037 rows, 905 percents, the births topic's 97 county-years | raw rebuild: 97 place-years, 905 / 2,037 / 2,037; the set equals births' NULL place-years | CONFIRMED |
| Only those cells moved | against the post-decision gold (r1 raw rebuild, matched to `gold_sha_after_decisions.txt`): 2,037 changed rows, all in the race-mask set, all value → NULL, 0 outside. State files byte-identical; county files 2013-2025 byte-identical | CONFIRMED |
| Count NULL bounded (previous Fix 1) | `count_null_only_where_masked` catches probes A and D | CONFIRMED |
| Births-equals prose (previous Fix 2) | "its num_births equals this topic's, NULLs included" holds: 0 mismatches | CONFIRMED |
| Add-up prose qualified | limitations: "wherever every count is published. Our masks NULL some …"; demographic description qualified | CONFIRMED (but Fixes 2 and 4) |
| Births column states the preterm 2008-2014 and 2021 exception | served: "except where OASIS's own leaves out … (preterm 2008-2014 and every outcome in 2021; at most 0.011 percentage points for Georgia)". The manifest's Georgia gap max is 0.0107 | CONFIRMED |
| Denominator untag rejected (ledger) | `num_births` keeps `metric_component: denominator` | AS RULED (Judgment Call 1) |

v1 parity: N/A (health has no v1 baseline).

## Cross-Era Consistency

- **Cross-year NULL sweep:** no column is about 100% NULL in any year. The race mask touches at most 14 county-years in any one year.
- **Statewide year-over-year:**
  - births move at most ±5.4% a year;
  - percents move at most 7.6% a year, except preterm's documented 2008 break (|ratio − 1| = 0.158; 14.1% → 11.9%).
- **Era boundaries:** the race recording break (2007-2008), the preterm break, the border-county birthweight (2008-2010, 2012) and the payer eras are unchanged and still pinned. The race mask lands entirely inside 2000-2012, the window the prose already calls not comparable for counties.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | the decoder raises on an unexpected value count; measures are projected by name |
| Era routing | PASS | `payers_served(year)`, checked by `check_payer_eras` |
| Filter logic logged and justified | PASS | every filter has a manifest reason |
| Normalization maps vs the bronze document | PASS | all 4 complete |
| `strict=False` casts | PASS | none bearing on values |
| Dedup keys and tie-break | PASS | no-op, with the collision guard |
| Year extraction | PASS | from the request |
| Mask order | PASS | pins and `check_no_births` run before the race mask, the race mask before decision 4, facts after; matches the docstring |
| Pre-2008 payer era prose | FLAG (LOW, note; carried) | `PAYER_ERA_SENTENCE` quotes 2000-2006 payer recording that no longer reaches gold, so no check retests it on a re-pull |
| §4b masks | PASS | audit above |

## Required Fixes

### Fix 1: The race-break prose quotes a figure the race mask now NULLs, and says those county-years' race groups "run far low"
- **Severity**: LOW
- **Issue**: The shared county race-break sentence says: "in 84 county-years of 2000-2012 … more than 25% of births have no recorded race or ethnicity …, so those counties' race groups run far low (Tift: 414 of its births in 2011 had no recorded race or ethnicity, and its black births were 16 in 2011 and 199 in 2015)". All 84 of those county-years are inside the race mask, so their race groups are NULL here, not low. Tift 2011 black is NULL in all three columns, yet the prose serves "16" as a figure. The fix pass's own rule is "quoted figures are taken after the masks". This one comes from `_births.RACE_BREAK_COUNTY_BIRTHS`, pinned before the mask. The same sentence is served in births, prenatal_care and maternal_tobacco_use.
- **Evidence**:
  - On gold, county-years with race_unknown / all > 25%: 84, of which race groups NULL: 84.
  - Tift 2011 gold: black (NULL, NULL, NULL). Raw `birth_2011_race-eth` Tift × Black × Not Hispanic: Births = 16.
  - The limitations go on to say the race mask NULLs these rows, so the two sentences disagree.
- **Location**: `_county_race_break_prose` in `src/etl/health/oasis/_births.py` (via `bh.race_break_prose`, called from `limitations_text` here). Family-wide.
- **Suggested fix**: Say these county-years' race groups are NULL under the race mask (or "would run far low"). Quote Tift as OASIS's figure ("OASIS counts 16 black births in 2011, NULL here") or quote its 2015 figure only. Fix it once in `_births` and re-run the five births topics that serve it.

### Fix 2: Three served texts say the 20%-missing mask NULLs some counts; here it NULLs none
- **Severity**: LOW
- **Issue**: The served text contradicts itself:
  - `mother_age`'s description: "The groups' counts add up to all where every group's is published (our 20%-missing mask NULLs some: limitations)".
  - `payer`'s description: "their counts add up to all where every payer's is published (our 20%-missing mask NULLs some: limitations)".
  - The limitations' `MOTHER_AGE_SENTENCE`: "(our 20%-missing mask NULLs some, below)".
  - The same limitations then say: "Our mask for rows with more than 20% … NULLs no row here".

  The helper's wording is right for the known-status topics, where the mask fires. It is wrong for this topic, where it never does.
- **Evidence**:
  - The manifest note `missing_share_masked_rows.rows = 0`.
  - Gold: 2,037 NULL counts, all race-mask rows (race groups); 0 NULL counts on any mother's age or payer row.
  - The independent recompute gives 0 tested and 0 bounded.
- **Location**: `mother_age_column`, `PAYERS_ADD_UP_MASKED` / `payer_column` and `MOTHER_AGE_SENTENCE` in `src/etl/health/oasis/_birth_pct.py`.
- **Suggested fix**: Make the parenthesis depend on `missing["rows"]`. With no rows, write "The groups' counts add up to all" (and the payers'). Pass the facts into the two column builders and turn the sentence into a function.

### Fix 3: The county add-up checks test no race group in any race-masked year
- **Severity**: LOW
- **Issue**: `counties_add_to_georgia_num_births_with_outcome` and `counties_add_to_georgia_num_births` require all 159 county values (`k = 159`). Every year from 2000 to 2012 has a race-masked county, so each race group's county→Georgia sum goes untested in those years: 273 of 546 sums per count column. A transform bug that dropped or doubled a county's race row in 2000-2012 would pass. This is the hospital and ACSC LOW the ledger already rules on: add the bounded form.
- **Evidence**: `birth_outcomes.r2.claude_county_bound.py` → `num_births_with_outcome [(546 sums, 273 tested, 273 untested, 0 bound violations, 0)]`, and the same for `num_births`. The bound is 0 ≤ Georgia − sum of published counties ≤ the masked counties' (all − race_unknown). It holds on all 273.
- **Location**: `_sum_checks` in `src/etl/health/oasis/_birth_pct.py`.
- **Suggested fix**: Where k < 159 because of race-masked counties, check 0 ≤ Georgia − Σ published counties ≤ Σ over the masked counties of (all − race_unknown) for the same year and measure. The check then covers all four births percent topics.

### Fix 4: The pooling instruction is not qualified for the race mask
- **Severity**: LOW
- **Issue**: Neither USAGE ("Combine places, years or groups within one outcome as SUM(num_births_with_outcome) / SUM(num_births), never an average of percents") nor the `pct_of_births` description says that in 2000-2012 a race group's masked county-years drop out of such a pool. Both columns are NULL there, so the pooled figure is unbiased for the counties it covers. It silently covers fewer places than asked: a pooled black low-birthweight percent for Tift and its neighbours in 2011 leaves Tift out. The limitations' add-up sentence covers sums, not this ratio. The births topic's USAGE states the analogous case ("a race group's SUM across counties skips them"). The brief says the pooling prose was qualified; it was not here.
- **Evidence**: USAGE and the `pct_of_births` description, as served (quoted above). Gold has 2,037 race rows with both columns NULL in 97 county-years.
- **Location**: `USAGE` in `src/etl/health/oasis/birth_outcomes/transform.py`; `bp.percent_column` (its "Combine places …" sentence) in `_birth_pct.py`.
- **Suggested fix**: Add a clause: "a race group's pool across counties in 2000-2012 leaves out the county-years our race mask NULLs (both counts NULL)".

## NEEDS_JUDGMENT

### Judgment Call 1: Carried owner judgments, unchanged by the fix pass
- **Severity if confirmed**: LOW to MEDIUM
- **Suspicion**:
  - (a) `num_births` stays tagged as the percent's `metric_component` denominator, although OASIS's denominator leaves out births of unknown value in preterm 2008-2014 and every outcome in 2021. The gap is at most 0.011 points for Georgia and 4.5455 points in a group of 12. The ledger rejects Codex's untag as a fix and keeps it as a judgment; the births column now states the exception.
  - (b) The Tennessee-border birthweight (Catoosa, Dade, Walker 2008-2010 and 2012) is caveated and pinned, not masked.
  - (c) The pre-2008 county preterm swings beyond the statewide break.
- **Evidence available**: the manifest's `percent_proof` (`georgia_max_gap_percentage_points.preterm = 0.0107`, `max_gap_percentage_points.preterm = 4.5455`); `prose_facts.border`; the passing pins.
- **Why uncertain**: These are owner decisions, recorded as such in the ledger and the transform docstring.
- **Location**: `src/etl/health/oasis/birth_outcomes/transform.py` (docstring decisions 3, 7, 10; `births_column`).
- **If confirmed, suggested fix**: as in the earlier reviews.

## Notes

- **schema_hash** `4a5680d16f5e8df1bff4f276133726ade64734f44611282e4bbbc191de57be9d`. Validation: 22 pass, 0 fail, 0 warn; 33 quality SQL checks.
- **Served claims checked against gold:**
  - "its num_births equals this topic's, NULLs included": holds;
  - births_by_payer equality: holds;
  - "97 county-years (2000-2012, 19 counties; never Georgia), 2,037 race-group rows": holds;
  - "Counties add up to Georgia, and the race groups … wherever every count is published": holds;
  - the Data Talk cut (the first 500 characters) includes "NULL where over 20% lack race (our mask)".
- **Not a fix:** the no-births mask's "50,844 rows" counts mask events taken before the race mask. 756 of those rows (race groups with 0 births in masked county-years) now show `num_births` NULL rather than 0.
- **Not a fix:** `SUPPRESSION_SENTENCE` says "the platform adds no suppression of its own". The masks are quality masks, not disclosure control, and the limitations describe them, so this is consistent.
- **Scratch evidence**, all under `data/_scratch/health/decisions/reviews/`:
  - `birth_outcomes.r2.claude_rawrebuild.py` and `.log` (plus `_expected.parquet`);
  - `birth_outcomes.r2.claude_diff.py` and `.log`;
  - `birth_outcomes.r2.claude_nullprobe.py` and `.log`;
  - `birth_outcomes.r2.claude_county_bound.py` and `.log`;
  - the raw cells come from `birth_pct.claude_rawcells.py`.
