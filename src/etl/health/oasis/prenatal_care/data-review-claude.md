# Data Review: prenatal_care

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The data is right and every change in the 2026-10-30 fix pass landed as stated. I rebuilt all 270,240 rows from the raw OASIS responses with my own decoder and my own reading of every mask: 0 mismatches on every key, percent, count and births figure.
- **Decision 3 race mask:** the births topic's 97 county-years (2000-2012, 19 counties, never Georgia); 295 percents, 742 counts and 2,037 births NULLed.
- **Decision 4:** 1,530 rows (1,156 by the percent; 374 bounded, 101 at 0% and 273 withheld); 225 `race_unknown` counts.
- **0-of-0 mask:** 73 rows.
- **Nothing else moved.** Against the post-decision gold, every one of the 2,493 changed rows is one of these masks, and every change is a value going to NULL. The 26 state files and the 2013-2014 county files are byte-identical to `gold_sha_after_decisions.txt`.
- **All five earlier fixes are in place.** The new checks catch every regression I injected.

Three LOW fixes, prose and check coverage, none in the data:
1. The race-break prose quotes a now-NULL figure.
2. The county add-up checks skip 533 county sums.
3. The denominator sentence quotes an 88-point gap; served rows go up to 16.7.

v1 parity: N/A (health has no v1 baseline).

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| demographic | 9 | 9 | 0 | PASS |
| mother_age | 10 | 10 | 0 | PASS |
| payer | 8 | 8 | 0 | PASS |
| care_measure | 3 | 3 | 0 | PASS |

Every map entry, checked for meaning:
- **care_measure:**
  - Births Inadequate Kotelchuck Index → inadequate_kotelchuck;
  - Births with Late or No Prenatal Care → late_or_no_care;
  - Births with <5 Prenatal Care Visits → fewer_than_5_visits.
  - Correct, with their percent measures paired by name in my rebuild.
- **demographic, mother_age and payer:** the same maps as birth_outcomes, all correct:
  - All Races → all; Hispanic → hispanic; each race × Not Hispanic → its group; Race Unknown → race_unknown (residual);
  - All Mothers Reproductive → all; "10 - 14" … "45 - 55" → 10_14 … 45_55;
  - All Payors → all; Medicaid payors → medicaid; Medicare payors → medicare; Private Insurance → private_insurance; Self-Pay payors → self_pay; Peachcare payors → peachcare; All other payors → other; Unknown payors → unknown.

`gold_values_produced` equals the contract enum for all four columns.

- **2e Asian/PI:** PASS, split convention (`pacific_islander` is separate).
- **2f Mutual exclusivity:** PASS, single convention.

**Row reconciliation (unchanged):** 305,578 rows decoded from 130 responses, with the same filters as birth_outcomes, giving three measure rows per kept wide row.

| Years | Rows a year |
|---|---:|
| 2000-2007 | 8,640 |
| 2008-2012, 2015, 2017-2025 | 11,040 |
| 2013-2014 | 12,000 |
| 2016 | 11,520 |

The total is 270,240, equal to the manifest and the parquet. The masks NULL cells and keep every row.

## Column Coverage

| Bronze column | Gold column | Verdict |
|---|---|---|
| Geography | county_fips (Georgia → NULL) | MAPPED |
| request Times | year | MAPPED |
| Race x Ethnicity | demographic | MAPPED |
| Age (mother's) | mother_age | MAPPED |
| Payor | payer | MAPPED (from 2008; figures from 2015) |
| SES Vulnerability | none | CORRECTLY EXCLUDED |
| Births | num_births | MAPPED |
| Births Inadequate Kotelchuck Index / with Late or No Prenatal Care / with <5 Prenatal Care Visits | num_births_with_measure (by care_measure) | MAPPED |
| the three Percent measures | pct_of_births (/100) | MAPPED |
| other measures | none | CORRECTLY EXCLUDED (other families' topics) |

**Contract prose against the bronze document:** no contradiction on the years, the `-4` and `-5` codes, the known-status denominator ("Percents exclude unknowns") or the split race convention. **Prose against the served gold:** see Notes and Fixes 1 and 3.

## Value-Level Spot Checks

**The independent rebuild** is `prenatal_care.r2.claude_rawrebuild.py`, which reads only gzip and JSON. It applies:
- the one-way slices, the residual, the payer eras, the `-4` and `-5` codes and the no-births mask;
- the known-status bound, rebuilt in integers (the total's count × 100 / percent, minus the breakdown's lower bounds), from which the 0-of-0 mask and the decision-4 bounded extension follow;
- the race mask, from raw births;
- decision 4 on positive percents and the residual rule.

Output:
```
expected rows 270,240; gold rows 270,240
num_births mismatches: 0; num_births_with_measure mismatches: 0; pct_of_births mismatches: 0
race mask: 97 place-years, 19 counties, years 2000-2012, georgia 0; cells pct 295, count 742, births 2037
0-of-0 rows: 73
decision 4: tested 1156, bounded 374 (0%: 101, withheld: 273), total 1530; race_unknown counts nulled 225
race-masked place-years == births topic's NULL place-years: True (ours 97, births 97)
```

Quoted traces of the new masks (first copy of the raw cells):

| Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|
| Bounded, 0% row: Carroll 2001, 40-44, Kotelchuck (`birth_2001_none`, `birth_2001_mage`) | none: Births 1468, count 131, 9.842223891810669% → 1,331 known. Ages' lower bounds 1+60+149+411+378+232+90+0+0 = 1,321. 40-44: Births 13, count null, Percent 0 | bound 10, so at most 10 of 13 known: at least 3 unknown (23%) > 20%. Mask | NULL / NULL / 13 | MATCH |
| Bounded, withheld row: Gilmer 2004, 40-44, Kotelchuck | none: 395, 82, 21.243523316062177% → 386 known. Ages' lower bounds sum to 383 (40-44: Births 7, count 2, Percent -5) | at most 2 + 3 = 5 of 7 known: at least 2 unknown (29%). Mask | NULL / NULL / 7 | MATCH |
| 0-of-0, payer: Chatham 2015 unknown payer, Kotelchuck (r1 trace) | none 954 at 24.928% → 3,827 known; the other payers' denominators 1,683 + 1,456 + 129 + 559 = 3,827; unknown payer: 12 births, count null, 0% | bound 0, so 0 of 0: percent NULL, count kept | NULL / 0 / 12 | MATCH |
| Race mask: Tift 2011 (a `-4` year) | `birth_2011_race-eth` Black × Not Hispanic Births 16; race_unknown 414 of 578 | race groups' births NULL | black num_births NULL; all 578, race_unknown 414 kept | MATCH |
| Race mask, published year: Rabun 2001 (race_unknown 35 / 174 = 20.1%) | White × Not Hispanic Births 117 | race groups NULL | white NULL / NULL / NULL | MATCH |
| Not masked: Hart 2008 (59 / 296 = 19.9%; a `-4` year) | White Births 169 | kept | white num_births 169 | MATCH |

- **Ordinary entity per breakdown and era:** covered by the full rebuild: 2000-2006, 2007 (visits only), the `-4` years and 2015-2025, every place and slice.
- **4c Sentinel year attribution:** N/A.
- **4d Aggregates:**
  - Georgia comes from bronze; `race_unknown` is the only derived row and matches everywhere.
  - Add-up checks pass where every count is published. Where a county count is masked they are untested (Fix 2); the bounded form holds on all 212 race-group sums.
- **4e Dedup:** N/A.
- **4f Suppression:** `-5` (47,960 percents) and `-4` (81,280 rows, counts and percents) are all NULL in gold.

**Cross-topic equalities (previous Fix 5):** `num_births` here against:
- births: 74,880 rows join, 0 mismatches including NULL against value; 679 rows NULL in both;
- birth_outcomes: 90,080 rows, 0 mismatches;
- births_by_payer: 15,200 rows, 0 mismatches.

## Validation Cross-Read

- **`_validation.json`:** passed. 21 pass, 0 fail, 1 warning.
  - Timestamp 05:46:04.81Z, after the manifest's 05:46:04.36Z.
  - Transform mtime 05:25Z; `_birth_pct.py` 05:37:57Z. Fresh.
  - The warning is `null_rate_spikes` on 2007-2014: OASIS's `-4` years, as documented.
  - Schema, quality SQL (35 checks), grain and FKs all pass.
- **`schema_hash`:** `9e9962e869d4968d4254d7532d6ba451e967f1813972a603525abc42361b3050`, version 1.0.0.
  - Previously `53627c2b…`; `num_births` became nullable.
  - Unapproved, so 1.0.0 stays.

**§4b masking audit:** each mask is recorded on the manifest (count, reason, years), documented in `null_meaning` and enforced by a check.

| Mask | Manifest | Documented | Enforced by |
|---|---|---|---|
| no births | 35,890 | pct null_meaning | `no_percent_without_births` |
| 0 of 0 (`mask_no_known_status`) | 73 (payer 66, demographic 4, mother_age 3) | pct null_meaning, limitations | `zero_percent_null_iff_no_known_status` |
| race (`mask_unknown_race`) | 295 / 742 / 2,037 | all three null_meanings, limitations | `race_groups_masked_where_race_mostly_unknown`, `births_null_only_where_race_masked`, `count_null_only_where_masked` |
| decision 4, tested | 1,156 percents + 1,156 counts | pct and count null_meaning | `masked_where_over_20_percent_unknown` |
| decision 4, bounded | 101 percents + 374 counts | both null_meanings, limitations | `masked_where_bound_proves_over_20_percent_unknown` |
| residual | 225 | count null_meaning | `count_null_only_where_masked` (pinned to 225) |

**Every new check, probed** on in-memory regressions, using the contract's own SQL:

`prenatal_care.r2.claude_nullprobe.py`:
```
real failing checks: []
A_count_null_on_withheld failing checks: [('count_null_only_where_masked', 47537)]
B_births_null_on_age_row failing checks: [('births_null_only_where_race_masked', 3)]
C_race_mask_undone_tift_2011_black failing checks: [('race_groups_masked_where_race_mostly_unknown', 3), ('no_figure_exactly_in_oasis_missing_records_years', 3)]
D_extra_race_count_null failing checks: [('count_null_only_where_masked', 3)]
```

`prenatal_care.r2.claude_maskprobe.py`, each mask undone on one row:
```
E0_bounded_zero (Carroll 2001 40_44 Kotelchuck): [('masked_where_bound_proves_over_20_percent_unknown', 1), ('count_null_only_where_masked', 1)]
Ew_bounded_withheld (Gilmer 2004 40_44): [('masked_where_bound_proves_over_20_percent_unknown', 1), ('count_null_only_where_masked', 1)]
F_zero_of_zero (Terrell 2000 hispanic): [('masked_where_bound_proves_over_20_percent_unknown', 1), ('zero_percent_null_iff_no_known_status', 1)]
G_tested (Bulloch 2000 15_17): [('masked_where_over_20_percent_unknown', 1), ('count_null_only_where_masked', 1), ...]
```
The previous Fix 4 (the loosened `-4` check) is resolved: probe A, a NULL count on 47,537 withheld rows, now fails.

**§15b coverage:** the list covers:
- the known-status proof, withholding, no-births, 0-of-0 and the residual;
- count ≤ births, one breakdown per row and births equal across measures;
- the add-up checks, payer eras, full grid and `-4` years;
- both decision-4 checks and the three race-mask and NULL-bound checks.

The one gap is Fix 2.

**Fix-pass claims (the brief):**

| Claim | Evidence | Verdict |
|---|---|---|
| Race mask: 742 counts, 295 percents | rebuild: 295 / 742 / 2,037 in births' 97 county-years | CONFIRMED |
| Decision 4 extension: 374 rows (101 at 0%, 273 withheld); 1,156 → 1,530 | rebuild 374 / 101 / 273; total 1,530; manifest events 101 pct + 374 count | CONFIRMED |
| 0-of-0 mask: 73 rows | rebuild 73; all 73 keep their count of 0 | CONFIRMED |
| Nothing else moved | 2,493 changed rows against the post-decision gold: race 2,037, bounded 374, 0-of-0 73, new residuals 9 (216 → 225), 0 unexplained, all value → NULL; the 1,156 tested rows unchanged | CONFIRMED |
| Add-up prose qualified (previous Fix 1) | limitations "wherever every count is published. Our masks NULL some (…)"; demographic, mother_age and payer descriptions and the RACE / MOTHER_AGE sentences qualified; CLAUDE.md "cannot be summed from its race rows" | CONFIRMED |
| Quoted figures after the masks (previous Fix 2) | served: border late 2023 "7.3% in 2023; Dade and Walker NULL here" (gold: Catoosa 0.0730, Dade and Walker NULL); Glynn late "31.6%-44.5% where served (NULL in 2015, 2017 and 2018 …)" (gold: 2016 0.3161, 2019-2021 0.4059-0.4447; 2015, 2017, 2018 NULL); Glynn visits and Kotelchuck ranges, Chatham, Richmond, Georgia 2006/2015/2023/2024 and the late-break series all served | CONFIRMED (but Fix 3: one quote missed) |
| Withheld share on served gold | "35%"; served 0.3506 of 140,145 rows | CONFIRMED |
| Births-equals prose (previous Fix 5) | 0 mismatches against births, birth_outcomes and births_by_payer | CONFIRMED |
| `-4` check replaced (previous Fix 4) | probe A fails `count_null_only_where_masked` | CONFIRMED |
| 100% percents | "41 rows … at most 69" holds (served: 41, max count 69); the border 2024-2025 late rows among them | CONFIRMED |
| Glynn tops Kotelchuck (200+ births) in 2016-2021 | on served gold: 13127 exactly in 2016-2021 | CONFIRMED |

v1 parity: N/A (health has no v1 baseline).

## Cross-Era Consistency

- **NULL sweep:** `pct_of_births` and the count are about 100% NULL in 2008-2014 only. These are OASIS's documented `-4` years, kept as rows with `num_births`.
- **Georgia's series:**
  - Kotelchuck: 9.2%-13.2% (2000-2006), then 19.4%, 19.2%, 19.0%, 19.6%, 19.0%, 18.6%, 16.9%, 17.0%, 18.8%, 23.1% and 21.3% (2015-2025);
  - late or no care: the documented 2016 and 2019 jumps (5.7 → 8.8 → 5.6; 9.5);
  - all three rise in 2024. All caveated.
- **Era boundaries:** the race mask's published-year cells are all in 2000-2007; 2008-2012 are `-4` years, so there it NULLs `num_births` only. Decision 4 and 0-of-0 fall in 2000-2007 and 2015-2025, never on Georgia's totals row.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | decoder raises on value-count mismatch; measures by name |
| Era routing | PASS | `BLACKOUT` per measure, `check_blackout` before and after the masks; payer eras |
| Filter logic logged and justified | PASS | every filter carries a manifest reason |
| Normalization maps vs the bronze document | PASS | complete |
| `strict=False` casts | PASS | none bearing on values |
| Dedup keys and tie-break | PASS | no-op, with the collision guard |
| Year extraction | PASS | from the request |
| Mask order | PASS | pins and facts on OASIS's figures, then 0-of-0 → race → decision 4, then `masked_facts` on the served gold; the bound is valid under the race mask (it only loosens inside race-masked breakdowns, whose groups are masked anyway); confirmed by the independent rebuild |
| §4b masks | PASS | audit above |

## Required Fixes

### Fix 1: The race-break prose quotes a figure the race mask now NULLs, and says those county-years' race groups "run far low"
- **Severity**: LOW
- **Issue**: The shared county sentence reads "in 84 county-years of 2000-2012 … more than 25% of births have no recorded race or ethnicity …, so those counties' race groups run far low (Tift: … its black births were 16 in 2011 and 199 in 2015)". All 84 county-years are inside the race mask, so their race groups are NULL, not low. Tift 2011 black `num_births` is NULL here; the prose serves 16. The fix pass's rule is "quoted figures are taken after the masks". The figure comes from `_births.RACE_BREAK_COUNTY_BIRTHS`, which is pinned before the mask. This is the same sentence and the same LOW as in birth_outcomes, births, maternal_tobacco_use and pregnancies (the ledger's round-2 pregnancies item).
- **Evidence**:
  - Served gold: Tift 2011 black `num_births` NULL.
  - Raw `birth_2011_race-eth` Tift × Black × Not Hispanic: Births = 16.
  - The 84 county-years over 25% are a subset of the 97 masked; in birth_outcomes' identical births all 84 have NULL race groups.
- **Location**: `_county_race_break_prose` in `src/etl/health/oasis/_births.py` (via `bh.race_break_prose` in `limitations_text`).
- **Suggested fix**: Once in `_births`: say those county-years' race groups are NULL under the race mask, and quote Tift as OASIS's figure, NULL here (or only its 2015 figure).

### Fix 2: The county add-up checks skip every sum with a masked county: 533 of 1,122 publishable sums untested
- **Severity**: LOW
- **Issue**: `counties_add_to_georgia_num_births_with_measure` requires all 159 county counts (`k = 159`). Every measure-year-slice with a county masked by decision 4 or the race mask is skipped. Of 1,689 count sums, 567 have no Georgia count (531 in the `-4` years, 36 masked Georgia rows), 589 are tested and 533 go untested. Race groups alone account for 212 of 380 publishable sums. `counties_add_to_georgia_num_births` skips 273 of 546 race-group sums the same way. Before decision 4, every published sum was tested. A dropped or doubled county row in a masked measure-year would now pass. This is the same LOW as birth_outcomes Fix 3 and the ledger's hospital, ACSC, pregnancies and fetal/infant items.
- **Evidence**:
  - `prenatal_care.r2.claude_county_bound2.py`, race-group count sums: `[(546 sums, 166 with Georgia's count NULL, 168 tested, 212 untested, 0 violations)]` of 0 ≤ Georgia − Σ published counties ≤ Σ over the NULL-count county rows of their births (or the county's all − race_unknown births where race-masked).
  - All slices: 1,689 / 567 / 589 / 533.
  - `prenatal_care.r2.claude_county_bound.log`, num_births: 273 untested race-group sums, 0 bound violations.
- **Location**: `_sum_checks` in `src/etl/health/oasis/_birth_pct.py`.
- **Suggested fix**: When k < 159 because counts are masked, check 0 ≤ Georgia − Σ published ≤ Σ masked rows' `num_births` (race-masked rows: the county's all − race_unknown births). One helper change covers all four percent topics.

### Fix 3: The denominator sentence quotes an 88-point gap that only masked rows show; served rows go up to 16.7 points
- **Severity**: LOW
- **Issue**: Limitations: "the percent runs up to 2.85 percentage points above num_births_with_measure / num_births for Georgia and up to 88 points in small groups". `group_points_max` comes from `unknown_facts` on the pre-mask gold (the proof tally). A row with an 88-point gap has about 88% of its births of unknown status, so decision 4 NULLs it. On the served gold, decision 4 caps the gap at 20 points; the largest is 16.7 (Burke, 13033, 2001, mother_age 10_14, Kotelchuck: 100% on 5 of 6 births). This is the same class as previous Fix 2 (quoted figures taken after the masks). The sentence next to it already says "(masked, below)" for the 18 county rows that leave out over half their births.
- **Evidence**:
  - Manifest `prose_facts.unknown.group_points_max = 88.0952`.
  - Served gold: max(pct − count / births) × 100 = 16.67 (2001, 13033, 10_14, inadequate_kotelchuck, 1.0, 5, 6). Georgia's 2.85 is served unchanged.
- **Location**: `unknown_facts()` and `denominator_sentence()` in `src/etl/health/oasis/prenatal_care/transform.py`.
- **Suggested fix**: Take `group_points_max` on the served gold in `masked_facts` ("up to 17 points in small groups"), or label 88 as OASIS's figure on rows masked here. The docstring's decision 3 says the same.

## NEEDS_JUDGMENT

### Judgment Call 1: The race mask is not in Data Talk's 500-character cut
- **Severity if confirmed**: LOW
- **Suspicion**: The cut ends "… Glynn 2015-2021 (visits, Kotelchuck)." It explains the `-4` years and the border Kotelchuck NULLs, not the race mask. A Data Talk question on a race group in a 2000-2007 county-year the mask covers (295 percents) gets a NULL the narrator cannot explain from the cut. birth_outcomes' cut has "NULL where over 20% lack race (our mask)". The ledger's congenital_syphilis LOW is the same kind of item.
- **Evidence available**: `_truncate_at_sentence(limitations, 500)` output (Notes). The `null_meaning` of all three metric columns does state the mask.
- **Why uncertain**: The cut is full of the topic's larger artifacts. The masked percents are few (295) and all in the old-certificate years, which the cut already says not to compare with 2015-2025.
- **Location**: `lead_text()` in `src/etl/health/oasis/prenatal_care/transform.py`.
- **If confirmed, suggested fix**: Shorten the lead and add "race groups NULL where over 20% lack race (our mask)".

## Notes

- **schema_hash** `9e9962e869d4968d4254d7532d6ba451e967f1813972a603525abc42361b3050`. Validation: 21 pass, 1 warning (the `-4` years), 0 fail; 35 quality SQL checks.
- **Data Talk cut** (the first 500 characters): "OASIS's percent of births with inadequate prenatal care (Kotelchuck), late or no care, or under 5 visits, among births with care recorded (not num_births). The measures overlap: never add them. None published 2008-2014 (2007: visits only); never compare 2000-2007 with 2015-2025 (new birth certificate). Artifacts (our reading): late or no care jumps in 2016 and 2019; Catoosa, Dade and Walker 2024-2025 (late over 90%; Kotelchuck known for 10-18%, masked); Glynn 2015-2021 (visits, Kotelchuck)."
- **Served claims checked against gold:**
  - "Georgia's own unknown-payer rows are among them every year from 2015": at least one measure masked in each of 2015-2025;
  - "73 rows, most of them payers": 66 payers;
  - "18 county rows … (masked, below)": all over 50% unknown, so all masked;
  - CLAUDE.md's prenatal figures (1,530 / 1,156 / 374 / 101 / 273 / 225; 73; 742 / 295) all hold.
- **Nit, not a fix:** the add-up sentence says "the race mask 742 race-group counts and their num_births in 97 county-years". The race mask NULLs 2,037 `num_births`; 1,295 of them are in the `-4` years 2008-2012, where `num_births` is the only figure. The `race_mask_sentence` and the births `null_meaning` give the 2,037. `add_up_sentence` could use `race["cells"][BIRTHS]` for the births half.
- **Nit:** the transform docstring says "1.0 on 43 rows"; the served figure is 41, after the border Kotelchuck rows were masked. It also says "up to 88 points in a small group" (Fix 3).
- **Carried, not re-raised:** the `-4` years kept as rows and medicare served with births only (2013-2014, both `-4` years). These follow decision 5a's rule; `value_coverage` omits medicare.
- **Scratch evidence**, all under `data/_scratch/health/decisions/reviews/`:
  - `prenatal_care.r2.claude_rawrebuild.py` and `.log` (plus `_expected.parquet`);
  - `prenatal_care.r2.claude_diff.py` and `.log` (plus `_diff_changes.parquet`);
  - `prenatal_care.r2.claude_nullprobe.py` and `.log`;
  - `prenatal_care.r2.claude_maskprobe.py` and `.log`;
  - `prenatal_care.r2.claude_county_bound*.py` and `.log`;
  - `prenatal_care.r2.claude_quotes.py` and `.log`.
