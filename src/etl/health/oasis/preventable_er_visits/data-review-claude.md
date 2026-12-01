# Data Review: preventable_er_visits

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The decisions landed exactly as stated and nothing else moved:
- With every drop rule switched off in-process, the current reading code rebuilds the pre-decision gold byte-identical to the baseline (48 of 48 files match `gold_sha_before.txt`).
- Applying decisions 1, 5a and 3 independently reproduces current gold cell for cell: 1,462,080 rows, 0 differing rows. `skin_grafts_with_cellulitis` and `congenital_syphilis` are gone from every year.
- The 146 masked county-years are exactly `er_visits_by_cause`'s.
- The late `_hospital.py` save is cosmetic for this topic: today's code rebuilds the served `purpose`, `usage`, `limitations`, every column description and `null_meaning`, and all 25 authored quality checks identically to the committed contract.

The topic shares both sibling problems:
- `limitations` still says "Counties add up to Georgia." (MEDIUM, Fix 1).
- `counties_add_to_georgia_*` tests no race group (LOW, Fix 2).

Two LOW prose fixes follow. v1 parity: N/A (no v1 baseline for health).

## Manifest Verification

Preconditions are met:
- transform mtime 2026-10-30T03:54:42Z, `_acsc.py` 03:26:17Z, `_hospital.py` 04:00:47Z.
- Manifest `generated_at` 04:04:12Z and `_validation.json` 04:04:13Z: FRESH by mtime. The brief's late save is checked by the prose rebuild above.
- `passed: true`, 22 pass / 0 fail / 0 warning.
- `read_loss` is absent (0 events).

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| condition | 32 | 32 | 0 | PASS (30 produced: two left out by decision 1) |
| demographic | 12 labels (11 gold codes) | 12 | 0 | PASS |
| payer | 8 | 8 | 0 | PASS |

**condition**: every entry is semantically right. It is the same map as `preventable_hospitalizations`; the special labels:
- Total Ambulatory Care Sensitive Conditions → all
- Cancer of the cervix → cervical_cancer
- Dehydration volume depletion → dehydration
- Grand mal and other epileptic conditions → epilepsy
- the three diabetes labels → `diabetes_without_complications` / `_with_ketoacidosis_or_coma` / `_with_other_complications`
- Tuberculosis nonpulmonary → nonpulmonary_tuberculosis

The map still reads `Skin grafts with cellulitis` and `Congenital syphilis` (bronze carries them), but `prune_gold_values` drops them from `gold_values_produced`. 30 values, equal to the contract enum (executed: `enum condition 30 True`).

**demographic**: every entry is right:
- All Sexes / All Races → all; Male → male; Female → female
- (All Races, Hispanic) → hispanic
- the six non-Hispanic races → white / black / asian / native_american / pacific_islander / multiracial
- Race Unknown → race_unknown (residual, equal to OASIS's unknown-ethnicity cell)

**payer**: right; the same eight entries as the inpatient topic.

- **2a**: every Cause, Payor, Race, Ethnicity and Sex value in the structure doc is seen.
- **2c**: 30 / 11 / 8 equal the enums.
- **2d**: unmapped is 0.
- **2e Asian/PI**: PASS, split convention. Executed: "Race buckets present: ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white']". Bronze has a separate Native Hawaiian or Other Pacific Islander race (Era 3).
- **2f**: PASS, single convention.

**Row-count reconciliation** (against the pre-decision manifest):

| | Before | Now |
|---|---|---|
| total_bronze | 5,943,798 | 5,943,798 |
| total_gold | 1,638,400 | 1,462,080 |
| filtered (explicit) | 4,356,598 | 4,532,918 |

The 176,320 new filtered rows are the drops. Each row is counted once, under the first rule that matches:

| Drop | Rows | Arithmetic |
|---|---|---|
| skin_grafts_with_cellulitis, every year | 51,200 | 14 yrs x 160 x 10 slices + 10 yrs x 160 x 18 |
| congenital_syphilis, every year | 51,200 | the same |
| PeachCare 2002-2005 | 19,200 | 4 x 160 x 30 conditions (the 1,280 of the two removed conditions counted above) |
| cervical_cancer 2016-2025 | 28,800 | 10 x 160 x 18 |
| pulmonary_tuberculosis 2017-2025 | 25,920 | 9 x 160 x 18 |

Per-year grid:
- 2002-2005: 43,200 = 160 x 30 x 9
- 2006-2015: 48,000
- 2016: 83,520 = 160 x 29 x 18
- 2017-2025: 80,640 = 160 x 28 x 18

The parquet sum is 1,462,080, matching the manifest. 2000-2001 are still read, proved empty and filtered (365,148 rows each; `er_not_collected_rows_checked`).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography | county_fips (Georgia → NULL) | MAPPED |
| request `Times` | year | MAPPED (checked against the folder) |
| Cause (ACSC list) | condition | MAPPED (two conditions left out, decision 1) |
| Race x Ethnicity, Sex | demographic | MAPPED |
| Payor | payer | MAPPED (one-way) |
| SES Vulnerability | — | CORRECTLY EXCLUDED |
| Emergency Room Visits | num_er_visits | MAPPED |
| Percent ER Ambulatory Care Sensitive Conditions | pct_of_all_er_visits (/100) | MAPPED |
| Hospital Discharges, Percent ACSC | — | CORRECTLY EXCLUDED (family 1) |
| dtt_er `All Causes` Emergency Room Visits | num_er_visits_all_causes | MAPPED (equals `er_visits_by_cause` 24,320 rows and `er_visits_by_payer` 30,080 rows, checked at run time) |

No column is fabricated.

**Contract prose fidelity**: the decision prose matches bronze and the probe. `limitations` says:
- "OASIS's list has 28 conditions; skin_grafts_with_cellulitis and congenital_syphilis are left out of this topic ... (0 in every row of every year)"
- "cervical_cancer (28 visits in 2015; no rows from 2016); pulmonary_tuberculosis (19 visits in 2016; no rows from 2017)"
- "PeachCare has no rows before 2006"
- "It applies to 146 county-years (49 counties, never Georgia), the same as er_visits_by_cause's"

Contradictions remain: Fixes 1, 3 and 4.

## Value-Level Spot Checks

The bronze lines come from an independent raw reader (`acsc.claude_raw_trace.py`, no project code). It reads the first copy; `None` means 0.

**Extremes**

- **Global max percent**: Twiggs (13289) 2021, pacific_islander, all.
  - Bronze `acsc_2021_..._race-eth` | Native Hawaiian or Other Pacific Islander / Total / Not Hispanic: `'Emergency Room Visits': 5, 'Percent ER ...': 100`.
  - Bronze `er_2021_detailed_c01_race-eth` | same cell / All Causes: `'Emergency Room Visits': 5`.
  - Gold: (5, 5, 1.0). MATCH.
- **Global max count and denominator**: Georgia 2019, all.
  - Bronze `acsc_2019_..._none` | Total: `'Emergency Room Visits': 747273, 'Percent ER ...': 17.966942804487932`.
  - Bronze `er_2019_detailed_c01_none` | All Causes: `4159155`.
  - Gold: 747,273 / 4,159,155 / 0.17966942804487931. MATCH.
- **Global min nonzero percent**: Georgia 2012, nonpulmonary_tuberculosis.
  - Bronze: `'Emergency Room Visits': 5, 'Percent ER ...': 0.0001300426643973355`; All Causes 3,844,892.
  - Gold: (5, 3,844,892, 1.3004e-06). MATCH.

**Decision rows**

- **Removed conditions.** Bronze Georgia `Skin grafts with cellulitis`:
  - 2024: `'Hospital Discharges': 233, ... 'Emergency Room Visits': None, 'Percent ER ...': 0`
  - 2010: `375 ... None, 0`

  Bronze Georgia `Congenital syphilis`:
  - 2010: `11 ... None, 0`
  - 2015: `15 ... None, 0`

  So stays exist and ER visits never do. Gold has 0 rows of either condition. The probe: every one of the 102,400 rows was 0 (`skin_grafts_with_cellulitis_late_nonzero 0`, `congenital_syphilis_late_nonzero 0`).
- **cervical_cancer**: 2015 bronze ER `28`; 2016 `None, 0`.
- **pulmonary_tuberculosis**: 2016 ER `19`; 2017 `None, 0`.

  The probe found `dropped_nonzero_count 0` and `dropped_nonzero_pct 0` over all 176,320 rows.
- **Decision 5a.** Bronze `er_2005_detailed_c01_payer` | All Causes / Peachcare payors: `'Emergency Room Visits': None`. The ACSC payer cell is `None, 0`. The probe found every dropped PeachCare row has denominator 0. Georgia's PeachCare ER visits are 24,113 in 2006, so gold PeachCare starts in 2006.
- **failure_to_thrive and nonpulmonary_tuberculosis kept.**
  - failure_to_thrive: Georgia 6, 1, 1, 0, 3, 1, 2, 0, 0, 0 visits in 2016-2025.
  - nonpulmonary_tuberculosis: 8-22 a year.

  Both are present in gold.
- **Decision 3, Atkinson (13003) 2024.**
  - Bronze `er_2024_detailed_c01_race-eth`: `All Races / All Causes / All Ethnicities 3833` and `... / Unknown 2446`. The unknown share is 63.8%, above 20%.
  - Bronze ACSC `White / Total / Not Hispanic ... 'Emergency Room Visits': 121, 'Percent ER ...': 17.26`.
  - Gold: every race group NULL on all three metrics. all = (687, 3,833, 0.1792) is kept, and race_unknown = (449, 2,446, 0.18357) equals bronze `All Races / Total / Unknown: 'Emergency Room Visits': 449, 'Percent ER ...': 18.356500408830744`. MATCH.
- **Not collected.** Bronze `acsc_2001_..._none` | Georgia Total: `'Hospital Discharges': 190466, ... 'Emergency Room Visits': None, 'Percent ER ...': 0`. There is no gold row before 2002.

**One ordinary row per era**

| Era | Bronze | Gold |
|---|---|---|
| no race groups: Bibb (13021) 2005 male asthma | `acsc_2005_..._sex Asthma / Male: 'Emergency Room Visits': 395, 'Percent ER ...': 1.6001620417257445`; `er_2005_..._sex All Causes / Male: 24685` | (395, 24,685, 0.0160016) MATCH |
| payer: Fulton 2010 medicaid dehydration | `... Medicaid payors: 632, 0.809260397459537`; ER `78096` | (632, 78,096, 0.0080926) MATCH |
| race (unmasked): Fulton 2024 black asthma | `acsc_2024_..._c03_race-eth Black / Asthma / Not Hispanic: 2670, 1.3780787414579765`; ER `193748` | (2,670, 193,748, 0.0137808) MATCH |
| one-year drop: Walker (13295) 2007 | `acsc_2007_..._none Walker Total: 'Emergency Room Visits': 204, 13.492063492063492`; ER `1512` | (204, 1,512, 0.1349206) MATCH; pinned |

**Full-table evidence** (`acsc.claude_shadow_probe.py`):
- The pre-decision rebuild matches the baseline: `"shadow_files": 48, "baseline_files": 48, "shadow_vs_baseline_mismatch": []`.
- With the decisions applied independently: `"gold_rows": 1462080, "expected_rows": 1462080, "cell_diff_rows": 0`.

Decision 3 was applied integer-exact (5 x race_unknown > all on the denominator; condition all, payer all; counties):
- `"mask_place_years": 146, "mask_georgia": 0, "mask_counties": 49`
- by year: 35 / 24 / 20 / 15 / 13 / 12 / 10 / 7 / 4 / 6
- `"mask_edge_exactly_20pct": 0`
- `"masked_same_as_cause_topic": true`
- cells NULLed: 20,525 percents and 28,861 of each count, equal to the manifest's `masked_values`

- **4c**: N/A (year from `Times`).
- **4d**: Georgia rows are OASIS's own. Counties add up exactly for all, sex, payer and race_unknown, but not for race groups (Fixes 1 and 2).
- **4e**: N/A.
- **4f**: bronze `acsc_2017_ambulatoryca_c01_none` | DeKalb | Failure to thrive: `'Emergency Room Visits': 1, 'Percent ER ...': -5`. Gold DeKalb (13089) 2017 failure_to_thrive is (1, 265,589, NULL). MATCH. `-5` is unchanged by the decisions (227,689 rows before and after).

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning; `contract_parquet_schema` (48 files), `contract_quality_sql` (32 checks), `grain_uniqueness` and `foreign_keys` pass.
- `schema_hash`: 89d00bce697b4d2d514cbc2645ed81e93934f58cdefb37ea11ba6b7b4ab9a8e9 (before: 8e1ee4af...). Two enum values were removed and the counts became nullable. `version` stays 1.0.0 for an unapproved topic; no consumer has seen the old enum.
- **§4b masking audit**:
  - The no-visits mask has 90,493 events, down from 121,280. The 30,787 fewer are dropped rows with denominator 0: all 20,480 PeachCare 2002-2005 rows and 10,307 rows of dropped conditions in empty slices.
  - The race mask is recorded per column and year and stated in `null_meaning` (wording: Fix 3).
  - Both race-mask checks hold the mask both ways.
- **§15b coverage**: `full_grid_every_year` allows the drops. `no_condition_rows_where_not_recordable` covers the removed and dropped conditions, and `no_payer_rows_where_not_recordable` covers PeachCare. The hierarchy sizes come from the setting's groups (removed conditions out). The one gap is the county add-up for race groups (Fix 2).
- **v1 parity**: `N/A — no v1 baseline`.

## Cross-Era Consistency

- **Cross-year NULL sweep**: no flags. Count NULLs appear only from 2016, by the mask: 7,105 (2016, 35 x 7 x 29) falling to 784 (2024, 4 x 7 x 28); 1,176 in 2025.
- **Georgia series**: 0.1967 (2002) … 0.1846 (2015), 0.1812 (2016), 0.1582 (2020, COVID), 0.1688 (2024), 0.1594 (2025). There is no 10x jump. The denominator runs from 2.66M to 4.16M, with the 2020 drop. These rows are untouched by the decisions.
- **Boundaries**:
  - 2001/2002 (not collected): the topic starts in 2002.
  - 2005/2006 (PeachCare): starts in 2006.
  - 2015/2016 (race groups): race groups start in 2016.
- **Overlap years**: none.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | measures by name; counts checked |
| Era routing | PASS | 2000-2001 proved empty every run; race from 2016 |
| Filter logic logged and justified | PASS | drops proved 0 and recorded with reasons |
| Map completeness | PASS | page lists pinned; removed conditions pruned from the produced values only |
| `strict=False` casts | N/A | none |
| Dedup | PASS (no-op) | |
| Year extraction | PASS | `Times` |
| Decisions 1 / 5a / 3 | PASS | exact rows; byte-identical elsewhere; the cause topic's 146 county-years |
| Late `_hospital.py` save | PASS | gold and all served prose and checks rebuild identically with today's code |
| Served prose after the mask | MEDIUM | Fix 1 |
| County check coverage | LOW | Fix 2 |
| null_meaning / purpose wording | LOW | Fixes 3 and 4 |

## Required Fixes

### Fix 1: "Counties add up to Georgia." and the SUM/SUM recipe are wrong for race groups after the race mask
- **Severity**: MEDIUM
- **Issue**:
  - The race mask NULLs race-group counts in 4-35 counties every year from 2016. `limitations` still ends "Counties add up to Georgia." with no qualification.
  - `usage` and the `pct_of_all_er_visits` description offer "Combine places, years or groups within one condition as SUM(num_er_visits) / SUM(num_er_visits_all_causes)". Over counties, that pools only the unmasked ones, so it is not Georgia's figure, and nothing says so.
- **Evidence** (executed, `acsc.claude_county_addup.py`; condition all, payer all; Georgia vs the sum of counties):
  - 2017 black 295,406 vs 251,410 (−14.9%; pooled county percent 0.1872 vs Georgia's 0.1836)
  - 2018 pacific_islander 206 vs 174 (−15.5%)
  - 2018 asian 3,567 vs 3,049
  - 2016 white 255,113 vs 225,731 (35 masked counties)
  - 2017 asian pooled 0.1375 vs 0.1342
  - Contract `limitations` ends: "...OASIS marks no year provisional. Counties add up to Georgia. tract_geoid is always NULL."
- **Location**: `transform.py` `limitations_text` (last sentences), `USAGE`; `_acsc.percent_column` (the shared SUM/SUM sentence, kept by `percent_column_er`).
- **Suggested fix**:
  - Reword to "Counties add up to Georgia, except race groups from 2016, whose counts are NULL in the county-years the race mask covers."
  - Add to the SUM/SUM sentence that a race group pooled across counties covers only the unmasked counties and is not Georgia's figure.
  - Shared with `preventable_hospitalizations`.

### Fix 2: counties_add_to_georgia tests no race group; author the exact masked form
- **Severity**: LOW
- **Issue**: Both `counties_add_to_georgia_*` checks skip a whole (year, demographic, payer, condition) group when any row is NULL. Every year from 2016 has masked counties, so no race group is tested. A later county race-count defect would pass every check.
- **Evidence** (executed, 2016+, groups tested / groups):
  - `('all', 2248, 2248)`, `('female', 281, 281)`, `('male', 281, 281)`, `('race_unknown', 281, 281)`
  - every race group `0, 281`
  - Two replacement invariants hold for both counts:
    - **Bounded**: 0 ≤ Georgia − Σ unmasked counties ≤ Σ masked counties' (all − race_unknown). Output `(1967, 0, 0)`.
    - **Exact**: per (year, condition), the race groups' total gap = Σ masked counties' (all − race_unknown). Output `(281, 0)`.
- **Location**: `_acsc.quality_checks` (`counties_add_to_georgia_{col}`).
- **Suggested fix**: add the exact (or bounded) check for both counts. Shared with `preventable_hospitalizations`.

### Fix 3: The race-mask null_meaning says "the population are kept"; this topic has no population, and the denominator is NULLed too
- **Severity**: LOW
- **Issue**:
  - All three metric columns carry `hosp.race_mask_null_meaning`, written for the rate topics. It ends "the all, sex and race_unknown rows and the population are kept."
  - There is no population column, and on `num_er_visits_all_causes` the text describes a kept population while that column is itself NULL.
  - Payer rows (kept) are not named.
- **Evidence**: contract `null_meaning` of `pct_of_all_er_visits`, `num_er_visits` and `num_er_visits_all_causes`: "NULL on the race groups' rows ... of 146 county-years ...; the all, sex and race_unknown rows and the population are kept."
- **Location**: `_acsc.percent_column` and `_acsc._count_nulls` (both call `hosp.race_mask_null_meaning`).
- **Suggested fix**: an ACSC wording, e.g. "...: our mask; both counts and the percent are NULL there; the all, sex, payer and race_unknown rows are kept." Shared with `preventable_hospitalizations`.

### Fix 4: `purpose` says OASIS's list has 26 conditions; it has 28 (26 are served here)
- **Severity**: LOW
- **Issue**: `description_text` builds "in Georgia DPH OASIS's list of {len(SETTING.conditions)} conditions". Since decision 1 removed two conditions from the ER setting, the served `purpose` reads "OASIS's list of 26 conditions in 3 groups". OASIS's list has 28. The same contract's `limitations` says "OASIS's list has 28 conditions; skin_grafts_with_cellulitis and congenital_syphilis are left out of this topic", so the two served texts disagree.
- **Evidence**:
  - Contract `description.purpose`: "...in Georgia DPH OASIS's list of 26 conditions in 3 groups (avoidable, acute, chronic)."
  - The structure doc (Era 1, Cause) lists 28 conditions, Congenital syphilis and Skin grafts with cellulitis among them.
  - `preventable_hospitalizations`' purpose says "list of 28 conditions".
- **Location**: `transform.py` `description_text`.
- **Suggested fix**: "OASIS's list of 28 conditions in 3 groups (26 here: two cannot count an ER visit)", using `len(ac.CONDITIONS)` and `len(SETTING.conditions)`.

## NEEDS_JUDGMENT

### Judgment Call 1: failure_to_thrive's zeros, which the contract calls probably not real, are served as 0 under zero_is_real: true
- **Severity if confirmed**: LOW
- **Suspicion**: From 2016, `failure_to_thrive` has 0-6 ER visits a year statewide, mostly 0 in every county. `limitations` says "its 0s are probably not real absences (our reading)", yet they are served as count 0 and percent 0.0 under `null_semantics.zero_is_real: true`. Decision 1 did not name it for ER, and the rows are kept deliberately because visits exist.
- **Evidence available**:
  - Pins: 41 visits (2014) and 37 (2015), then 6, 1, 1, 0, 3, 1, 2, 0, 0, 0 (2016-2025).
  - The probe lists the nonzero 2016+ county rows: 1-2 visits in a handful of counties a year.
- **Why uncertain**: the values are OASIS's, and some visits exist. It is the same report item as the inpatient topic's.
- **Location**: `transform.py` `FAILURE_TO_THRIVE`, `emit_contract` (`zero_is_real`).
- **If confirmed, suggested fix**: decide it together with the inpatient topic, either keeping it with the caveat or a `zero_is_real_from_year`-style statement for this condition.

### Judgment Call 2: Payer caveats stay generic while the payer topic pins the coding blocks (carried from 2026-10-29, still open)
- **Severity if confirmed**: LOW
- **Suspicion**: `limitations` carries only `_payer.CODING_CAUTION`. `er_visits_by_payer` lists the county-years where one hospital's coding drives a payer's share (e.g. Cobb 2007 self-pay, Dougherty 2016 all other payers). In those county-years this topic's payer percent describes one hospital's coded visits.
- **Evidence available**:
  - The 2026-10-29 review's figures: Cobb 2007 self_pay all-cause 127,621 of 156,158; Dougherty 2016 `other` 26,617 of 32,798.
  - PeachCare Georgia all-cause ER visits: 24,113 (2006), 1,314 (2007), 7,199 (2008), from the probe.
  - The decisions did not touch this.
- **Why uncertain**: the percent is internally valid for the visits coded to each payer, and the inpatient sibling has the same generic wording.
- **Location**: `transform.py` `limitations_text` (payer sentences).
- **If confirmed, suggested fix**: one sentence naming `er_visits_by_payer`'s payer-coding county-years and advising care comparing a county's payer percents across years.

## Notes

- schema_hash 89d00bce697b4d2d514cbc2645ed81e93934f58cdefb37ea11ba6b7b4ab9a8e9; validation 22/0/0; 1,462,080 rows, 24 years.
- The 2026-10-29 review's Fix 1 (sex break) is in (`SEX_SHIFT`, `KIDNEY_BY_SEX`, `FEMALE_ABOVE_MALE_COUNTIES`). Its Judgment Call 1 is resolved by decision 1.
- Helper pass: the ER glosses and one-year drops now come from `_hospital` (`hosp.ER_ONE_YEAR_DROPS`, 11 county-years; Walker 2007 pinned). The gold and the prose are unchanged by the move.
- `null_meaning` quotes mask events counted before the race mask: "-5, 227,689 rows" and "our mask, 90,493 rows". In served gold, 4,050 and 4,286 of those rows are now race-masked (223,639 rows with 1-4 visits; 86,207 with denominator 0). The counts are true as events; not raised.
- The transform docstring still says "gold (1.64 million rows)". It is not served.
- Probe peak memory: 1.95 GB, 3m00s. Scratch files are under `data/_scratch/health/decisions/reviews/`:
  - `acsc.claude_shadow_probe.py`, `acsc.claude_county_addup.py`, `acsc.claude_raw_trace.py`, `acsc.claude_prose_regen.py` (log `acsc.claude_prose_regen.log`)
  - `preventable_er_visits.claude_shadow_probe.{json,log}`, `preventable_er_visits.claude_county_addup.log`
  - the shadow export `preventable_er_visits.claude_shadow_predecision/`

  The transform was not re-run.
