# Data Review: hospital_discharges_by_cause

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Both decisions landed exactly as stated and nothing else moved. The current code rebuilds the pre-decision gold byte for byte: 52 of 52 files match the baseline hashes. Applying decision 1 (17,600 `lack_of_oxygen_to_the_fetus` rows from 2016, every one 0 with no rate) and an independent integer-exact decision-3 mask (168 county-years in 61 counties, never Georgia) to that rebuild reproduces current gold cell for cell: 0 mismatches and 0 one-sided rows across 2,105,920 rows. Two fixes follow from the mask:
- **MEDIUM:** the served prose still says counties add up to Georgia and gives a pooling formula that runs low for race groups, which are now masked in some counties every year from 2016.
- **LOW:** the county add-up check now tests no race group from 2016, though a bounded form holds and could be enforced.

The two judgment calls from the 2026-10-28 review are still open. v1 parity: N/A (no v1 baseline for health).

## Manifest Verification

Preconditions:
- transform mtime 2026-10-30T03:31:41Z; manifest generated 03:47:31Z; validation 03:47:31.6Z: FRESH.
- `_validation.json` passed: 21 pass, 0 fail, 1 warning.
- No `read_loss` section (0 events).
- `_hospital.py` was saved at 04:00:47Z, after this run. Regenerating the served prose and the 25 authored quality checks from current code, with the manifest's own `prose_facts` and `code_totals`, gives 0 differences in 41 comparisons (limitations, usage, purpose, every column description and `null_meaning`, every authored query). The rebuild above uses current code and is byte-identical to the baseline before the decisions and cell-identical to gold after them. The late helper edit changes nothing in this topic.

| Column | Entries | Bronze values seen | Unmapped | Status |
|--------|--------:|-------------------:|---------:|--------|
| cause | 84 | 84 | 0 | PASS |
| demographic | 12 | 12 | 0 | PASS |

`categorical_mappings` and `files_processed` are identical to the pre-decision manifest (executed: `categorical same: True`, `files_processed same: True`). The map verified entry by entry against OASIS's DefMorb.html on 2026-10-28 is therefore the map in use. Re-confirmed here: `Lack of Oxygen to the Fetus -> lack_of_oxygen_to_the_fetus`, `Intentional Self-Harm (Suicide) -> self_harm`, `Throat Cancer -> esophageal_cancer`, `Meningitis -> meningococcal_infection`, `Neural Tube Defects -> nervous_system_malformations`, `COVID-19 -> covid_19`.

2c contract cross-check: `cause` enum (84) equals `gold_values_produced`, and so does `demographic` (11): both True. `lack_of_oxygen_to_the_fetus` stays in the enum because it has rows for 2000-2015. Its `value_coverage.last_year` moved 2025 -> 2015 (contract diff).

### cause: every entry (bronze -> gold; DefMorb ICD-10-CM / ICD-9-CM)

| Bronze label | Gold | Correct? |
|---|---|---|
| All Causes | all | Yes |
| Infectious and Parasitic Diseases (A00-B99) | infectious_and_parasitic_diseases | Yes (holds COVID-19 too, as the gloss says) |
| Blood Poisoning (A40-A41) / HIV/AIDS (B20-B24) / TB (A15-A19) / Meningitis (A39) / COVID-19 (U07.1) | septicemia / hiv_disease / tuberculosis / meningococcal_infection / covid_19 | Yes (5) |
| Cancers (C00-C97) | cancers | Yes |
| Oral / Throat (C15, esophagus) / Stomach / Colon (C18-C21) / Liver / Pancreatic / Lung / Skin (C43) Cancer | oral_cancer / esophageal_cancer / stomach_cancer / colorectal_cancer / liver_cancer / pancreatic_cancer / lung_cancer / melanoma | Yes (8) |
| Breast / Cervical / Uterine / Ovarian / Prostate / Testicular / Bladder / Kidney / Brain Cancer | breast_cancer / cervical_cancer / uterine_cancer / ovarian_cancer / prostate_cancer / testicular_cancer / bladder_cancer / kidney_cancer / brain_cancer | Yes (9) |
| Lymph Cancer (Hodgkin's Disease) / Leukemia | hodgkin_lymphoma / leukemia | Yes |
| Blood Diseases (Anemias) / Sickle Cell Anemia | anemias / sickle_cell_anemia | Yes |
| Endocrine, Nutritional and Metabolic Diseases / Diabetes / All other Endocrine... | endocrine_nutritional_and_metabolic_diseases / diabetes / other_endocrine_nutritional_and_metabolic_diseases | Yes |
| Mental and Behavioral Disorders / Disorders Related to Drug Use (F10-F19) / All other Mental... | mental_and_behavioral_disorders / substance_use_disorders / other_mental_and_behavioral_disorders | Yes |
| Nervous System Diseases / Alzheimer's / Parkinson's / All other Nervous System | nervous_system_diseases / alzheimers_disease / parkinsons_disease / other_nervous_system_diseases | Yes |
| Major Cardiovascular Diseases (I00-I78) | major_cardiovascular_diseases | Yes |
| High Blood Pressure (I10, I12) / Rheumatic Fever and Heart Diseases / Hypertensive Heart Disease (I11) / Obstructive Heart Disease (I20-I25) / Stroke / Hardening of the Arteries (I70) / Aortic Aneurysm and Dissection / Hypertensive Heart and Chronic Kidney Disease (I13) / All other Other Diseases of Circulatory System | hypertension / rheumatic_heart_disease / hypertensive_heart_disease / ischemic_heart_disease / stroke / atherosclerosis / aortic_aneurysm_and_dissection / hypertensive_heart_and_chronic_kidney_disease / other_arterial_diseases | Yes (9) |
| Respiratory Diseases / Flu / Pneumonia / Bronchitis / Emphysema / Asthma / All other Chronic Lower Respiratory Diseases (J44, J47) | respiratory_diseases / influenza / pneumonia / bronchitis / emphysema / asthma / other_chronic_lower_respiratory_diseases | Yes (7) |
| Digestive System Diseases / Alcoholic Liver Disease / All other Chronic Liver Disease and Cirrhosis | digestive_diseases / alcoholic_liver_disease / other_chronic_liver_disease_and_cirrhosis | Yes |
| Reproductive and Urinary System Diseases (N00-N99) / Kidney Diseases / Kidney Infections / All other Genitourinary | genitourinary_diseases / kidney_diseases / kidney_infections / other_genitourinary_diseases | Yes |
| Bone and Muscle Diseases | musculoskeletal_diseases | Yes |
| Fetal and Infant Conditions (P00-P96) / Prematurity (P07) / Lack of Oxygen to the Fetus (P20-P21; 768) / Respiratory Distress Syndrome (P22) / Birth-Related Infections (P35-P39) | perinatal_conditions / prematurity_and_low_birth_weight / lack_of_oxygen_to_the_fetus / respiratory_distress_syndrome / perinatal_infections | Yes; lack_of_oxygen rows end in 2015 (decision 1) |
| Birth Defects (Q00-Q99) / Neural Tube Defects (Q00-Q07) / SIDS (R95) | birth_defects / nervous_system_malformations / sids | Yes |
| External Causes / Motor Vehicle Crashes / Falls / Accidental Shooting / Drowning / Fire and Smoke Exposure / Poisoning (X40-X49) / Suffocation / All Other Unintentional Injury | external_causes / motor_vehicle_crashes / falls / accidental_shooting / drowning / fire_and_smoke_exposure / unintentional_poisoning / suffocation / other_unintentional_injuries | Yes (9) |
| Intentional Self-Harm (Suicide) / Assault (Homicide) / Legal Intervention | self_harm / assault / legal_intervention | Yes (stays, mostly survived) |

### demographic: every entry

| Bronze cell | Gold | Correct? |
|---|---|---|
| none response (every list at all); All Races x All Ethnicities; All Sexes | all | Yes (none kept; the others cross-checks) |
| All Races x Hispanic | hispanic | Yes |
| White / Black or African-American / Asian / American Indian or Alaska Native / Native Hawaiian or Other Pacific Islander / Multiracial, each x Not Hispanic | white / black / asian / native_american / pacific_islander / multiracial | Yes |
| computed: all minus the seven groups | race_unknown | Yes (executed: residual mismatches 0 on every 2016+ place-year) |
| Male / Female | male / female | Yes |

2e Asian/PI: PASS, split convention. Executed: `Race buckets present: ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white'] / SPLIT`. `asian_pacific_islander` rows: 0.

2f mutual exclusivity: PASS (single convention).

2d: `unmapped_count` is 0 for both columns.

### Row-count reconciliation

| Years | Bronze rows/yr | Filtered (explicit)/yr | Derived race_unknown/yr | Gold/yr | Check |
|---|---:|---:|---:|---:|---|
| 2000-2015 | 69,069 | 28,749 | 0 | 40,320 | 160 x 84 x 3, unchanged |
| 2016-2025 | 880,509 | 747,869 (was 746,109) | 13,440 | 146,080 (was 147,840) | 880,509 - 747,869 + 13,440 = 146,080 = 160 x 83 x 11 |

- Totals: bronze 9,910,194 (unchanged); filtered 7,804,274 (+17,600); gold 2,105,920 (-17,600). This equals the manifest `total_gold` and the parquet rows read (DuckDB count 2,105,920).
- The only by-year changes are 2016-2025: `gold` -1,760 and `filtered_explicit` +1,760 each year. 1,760 = 160 places x 11 groups x 1 cause (manifest `rows_dropped`: 1,760 per year 2016-2025).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography (county; `Georgia`) | county_fips (NULL on the state row) | MAPPED |
| request `Times` | year | MAPPED |
| Cause (OASIS Detailed) | cause | MAPPED |
| Race x Ethnicity, Sex | demographic | MAPPED (race groups from 2016) |
| Hospital Discharges | num_discharges | MAPPED (now nullable: race mask) |
| Hospital Discharge Rate | discharge_rate_per_100k | MAPPED |
| Age-Adjusted Hospital Discharge Rate | age_adjusted_discharge_rate_per_100k (key metric) | MAPPED |
| Population (dtt_population) | num_population | MAPPED (never masked: 0 cell mismatches) |
| Deduplicated family, SDR/SDDR flags, percents | - | CORRECTLY EXCLUDED (bronze doc "Not in gold") |
| Payor / SES Vulnerability | - | CORRECTLY EXCLUDED (payer topic; SES decided 2026-10-27) |
| - | tract_geoid | always NULL (checked) |

Contract prose fidelity:
- The decision-3 sentences, the three `null_meaning` clauses and the `lack_of_oxygen_to_the_fetus` sentence and gloss agree with gold and bronze.
- Data Talk's cut is 458 characters (executed `_truncate_at_sentence`). It ends "Race groups start in 2016 and run low (unknown ethnicity is only in race_unknown; NULL above 20%).", so the mask is inside the cut.
- The contradiction is "Counties add up to Georgia." together with the USAGE pooling formula (Fix 1).

## Value-Level Spot Checks

All bronze values below come from my own raw reader (`claude_raw_trace.py`, `claude_raw_unknown_share.py`: JSON `values` row-major, 12 measures per row, `null` = 0), not the transform's decoder.

| # | Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|---|
| 1 | Global max key metric | `2008/discharge_2008_detailed_c01_sex`: Washington All Causes Female 3,498; 32,891.39633; AA 32,476.81408 | as published | (2008, 13303, female, all): 3,498; 32,891.3963; 32,476.8141; pop 10,635 | MATCH |
| 2 | Global max crude (unmasked) | `2021/..._c01_race-eth` Rabun: AIAN x Not Hispanic All Causes 37; 97,368.42105; AA -3. All x All 1,605; All x Unknown 47 (share 2.9%) | published, not masked | (2021, 13241, native_american, all): 37; 97,368.4211; NULL; pop 38. race_unknown 47 | MATCH |
| 3 | Global max count | `2025/..._c01_none` Georgia All Causes 1,143,661; 10,118.43315; AA -3 | AA NULL | 1,143,661; 10,118.4331; NULL; pop 11,302,748 | MATCH |
| 4 | Decision 1, last kept years | `2015/..._c01_none` Georgia Lack of Oxygen to the Fetus 36; 0.35322; 0.39519 | row kept | (2015, NULL, all, lack_of_oxygen_to_the_fetus) 36 (probe: 2010-2015 = 29, 28, 34, 27, 44, 36) | MATCH |
| 5 | Decision 1, dropped | `2016/..._c01_none` and `2025/..._c01_none` Georgia: 0; 0; 0. `2016/..._c02_sex` Fulton: All/Male/Female 0; 0; 0. `2020/..._race-eth` Fulton: every race x ethnicity cell 0; 0 | no row | none. Probe: 17,600 rows dropped, 0 with a nonzero count, 0 with a nonzero rate | MATCH |
| 6 | Decision 3, just above 20% | `2023/..._c01_race-eth` Early All Causes: all 661; groups hispanic 6, white 202, black 301, asian 2, multiracial 16 -> race_unknown 134, share 0.2027 | race groups NULL on every cause; all, male, race_unknown, population kept | (2023, 13099): all 661; male 267; race_unknown 134; black/white/hispanic count, crude, AA NULL, pop 5,407 / 4,593 / 238 kept. Stroke: all 19, race_unknown 0, race groups NULL | MATCH (stroke masked by the all-cause share, as decided) |
| 7 | Decision 3, just below 20% | `2018/..._c01_race-eth` Hart All Causes: all 2,418; hispanic 27, white 1,492, black 399 -> race_unknown 481, share 0.1989 | published | (2018, 13147): white 1,492 / 7,748.64 / 6,596.48; black 399; hispanic 27; stroke white 36, black 12 | MATCH |
| 8 | Decision 3, highest share | `2018/..._c01_race-eth` Glynn: all 10,005, race_unknown 8,653 (0.8649); Stroke all 257, race_unknown 236 | masked | (2018, 13127): race groups NULL on all and stroke; all 10,005; race_unknown 8,653 / 236 | MATCH |
| 9 | Ordinary, race era, unmasked county | `2024/..._c15_race-eth` Fulton Stroke: All x All 2,784 / 255.30323 / 239.30059; White x NH 685 / 170.83189 / 128.30684; Black x NH 1,770 / 378.46067 / 363.82278; AIAN x NH 6 / 412.08791 / 512.68658; NHPI x NH 1 / -5 / -3 | as published | all 2,784 / 255.3032 / 239.3006; white 685 / 170.8319 / 128.3068; black 1,770 / 378.4607 / 363.8228; native_american 6 / 412.0879 / 512.6866; pacific_islander 1 / NULL / NULL; race_unknown 28 | MATCH |
| 10 | Pre-2016 era | All 2000-2015 files are byte-identical to the baseline; the 2026-10-28 traces (2005 Cobb diabetes, all and sex) stand | - | - | MATCH |

Whole-topic proof (`hospital_discharges_by_cause.claude_probe_premask.py`, then `claude_probe_from_shadow.py`):
- The pre-decision rebuild (`drop=()`, no mask; current code) has 2,123,520 rows and its export matches `gold_sha_before.txt` in 52 of 52 files.
- Drop: 17,600 rows (1,760 a year; 1,600 per demographic). 0 have a nonzero count, 0 a nonzero rate.
- Mask, integer-exact (5 x race_unknown > all on cause `all`): 168 county-years (42/39/21/17/13/10/8/6/3/9 for 2016-2025), 61 counties, Georgia 0. No county-year sits at exactly 20%. The residual race_unknown equals all minus the groups everywhere.
- Expected cells NULLed: AA 48,132, crude 84,321, count 97,608 (= 168 x 7 x 83). These equal the manifest `masked_values` entries.
- Expected vs gold: 2,105,920 = 2,105,920 rows; only-expected 0; only-gold 0. Cell mismatches: tract_geoid 0, AA 0, crude 0, count 0, population 0.

4c sentinel year attribution: N/A; year comes only from the request `Times`.

4d aggregate rows: Georgia's row is OASIS's. County sums equal Georgia for `all`, male, female and race_unknown (830 of 830 groups each, 2016+). Race groups: see Fix 1 and Fix 2. The bounded screen holds on all 5,810 race groups.

4e dedup: N/A (no overlap years).

4f suppression: unchanged. In trace 9, NHPI's crude -5 and AA -3 are NULL; the -5/-3/-2 traces of 2026-10-28 sit in files or cells shown unchanged.

## Validation Cross-Read

`_validation.json`: passed, 21 pass / 0 fail / 1 warning. `contract_parquet_schema`, `contract_quality_sql` (32 checks), `grain_uniqueness` and `foreign_keys` all pass. Contract `schema_hash` cc0c6e4f697448415b8e31132a992f69fecae430fcd796fb777bdbabb99cd24f (was 54473d72...: `num_discharges` `required` true -> false; version stays 1.0.0, unapproved).

Warning (`null_rate_spikes`, AA 2016-2025 at 45.7-55.2% vs a 25.0% median) is era composition: 2016 AA NULL share is race_unknown 1.000, pacific_islander 0.975, native_american 0.860, asian 0.688, against all 0.226. The race mask adds to it, which is why 2024 (45.7%) now crosses the threshold. Expected, not a defect.

§4b masking audit:

| Mask | Recorded | Documented | Enforced |
|---|---|---|---|
| No population (rates NULL where `num_population` 0) | `masked_values` per year, 2016 1,650 ... 2025 1,410 (each 1,670 ... 1,427 before, less the dropped rows) | crude `null_meaning` "(our mask, 18,498 rows)"; limitations | `no_rate_without_population` |
| Race mask (decision 3) | three entries: AA 48,132, crude 84,321, count 97,608, years 2016-2025, all equal to the independent probe; notes `unknown_race_mask`, `unknown_race_masked_place_years` | `null_meaning` on all three columns ("168 county-years"); `limitations`; `demographic` description | `race_groups_masked_where_race_mostly_unknown` and `counts_null_only_where_race_mostly_unknown` (both ways) |

Range guards: rates `rate_per_population` >= 0; count >= 0. PASS.

§15b coverage:
- The decision-1 check `no_lack_of_oxygen_to_the_fetus_rows_from_2016` replaces the zero check.
- `full_grid_every_year` now pins 40,320 / 146,080 rows per year.
- Hierarchy and partition checks use `skip_null_rows` / `skip_null` as decision 3 says.
- One loss: `counties_add_to_georgia` now tests 0 of 5,810 race-group sums (Fix 2).

v1 parity: N/A (no v1 baseline for health).

## Cross-Era Consistency

- Only 2016-2025 files changed (20 of 52). The 32 files for 2000-2015 are unchanged, and the pre-decision rebuild matches all 52.
- Georgia rows are never masked. Georgia's all-cause series is cell-identical to before.
- Cross-year NULL sweep (executed): no column is >= 95% NULL in any year. Max NULL share: count 16.7%, crude 39.2%, AA 55.2%, population 9.1% (race_unknown).
- `num_discharges` is NULL only on the seven race groups, 13,944 rows each (= 168 x 83).
- Unknown share at Georgia: 13.25% (2016), 11.57, 8.24, 6.66, 5.67, 4.79, 5.08, 3.38, 3.15, 3.78% (2025). The masked county-years fall with it (42 -> 3, with 9 in 2025).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | unchanged; decoder requires every measure |
| Era routing | PASS | race groups from 2016; ethnicity check each run |
| Filter logic logged and justified | PASS | drop recorded as filtered with `NO_ICD10CM_REASON`, proved 0 on the bronze-built frame |
| Normalization map | PASS | identical to the verified map |
| `strict=False` casts | N/A | none |
| Dedup | PASS | documented no-op |
| Year extraction | PASS | request `Times` |
| §4b masks | PASS | two masks, recorded, documented, enforced |
| Mask order | PASS | pins and the no-population proof run before the mask; `served_facts` after, so "37% ... without a rate" and the highest key metric describe served rows |
| Served prose vs mask | MEDIUM | Fix 1 |
| Check coverage | LOW | Fix 2 |

## Required Fixes

### Fix 1: "Counties add up to Georgia" and the USAGE pooling formula are now wrong for race groups
- **Severity**: MEDIUM
- **Issue**: The race mask NULLs race-group counts in 3-42 counties every year from 2016 but keeps their populations. So:
  - a race group's county rows no longer add up to Georgia's row;
  - USAGE's recipe `SUM(num_discharges) * 100000 / SUM(num_population)` over counties adds the masked counties' populations without their stays, so it runs low;
  - `county_populations_add_to_georgia`'s description promises "the pooled crude rate of all counties is Georgia's", which no longer holds for race groups, even pooled over rows carrying both parts.

  `limitations` states "Counties add up to Georgia." flatly. A user or Data Talk combining counties for a race group gets a figure up to 11% low, under a contract that says it is Georgia's.
- **Evidence**:
  - Executed on gold, cause `all`, Hispanic: 2016 Georgia 35,348 vs counties 31,585. The USAGE formula over all counties gives 3,155.6 against Georgia's crude 3,531.5 (-10.6%). In 2017: 41,018 vs 36,797; 3,561.4 vs 3,970.0.
  - 2024 Black: Georgia 377,621 vs counties 376,964 (3 masked counties). Formula 10,816.1; over rows with both parts 10,862.1; Georgia 10,834.9.
  - Contract `limitations`: "...the race groups' populations add to all, as do male and female. ... Counties add up to Georgia."
  - USAGE: "for one cause, combine places or groups by adding the counts: SUM(num_discharges) * 100000 / SUM(num_population) is their crude rate (pooled_rates)".
- **Location**: transform.py `limitations_text` (the "Counties add up to Georgia." sentence), `USAGE`, the `county_populations_add_to_georgia` and `counties_add_to_georgia` descriptions in `quality_checks()`, and the docstring's "counties add to Georgia".
- **Suggested fix**:
  - Reword to "Counties add up to Georgia, except race groups from 2016, whose counts are NULL in the county-years the race mask covers."
  - In USAGE, combine counts and populations only over rows where `num_discharges` is not NULL (MCP `weighted_rate` already does), and say a race group pooled across counties then covers only the unmasked ones and is not Georgia's figure.
  - Drop "so the pooled crude rate of all counties is Georgia's" or limit it to all, male and female.
  - This is the same wording fix the `infant_deaths` review asked for. `er_visits_by_cause` shares it.

### Fix 2: counties_add_to_georgia no longer tests any race group; author the bounded form
- **Severity**: LOW
- **Issue**: `hosp.counties_add_check(..., skip_null=True)` drops a whole (year, demographic, cause) group when any county is NULL. Every year from 2016 has at least 3 masked counties, so the check now covers no race group at all, only all, male, female and race_unknown. A later defect in county race counts (a swapped FIPS, a mis-joined race cell) would pass every contract check.
- **Evidence**: Executed (DuckDB on gold, 2016+): groups checked / total by demographic: `('asian', 0, 830), ('black', 0, 830), ('hispanic', 0, 830), ('multiracial', 0, 830), ('native_american', 0, 830), ('pacific_islander', 0, 830), ('white', 0, 830)`; all, male, female and race_unknown 830 of 830. A bounded invariant, 0 <= Georgia - sum(unmasked counties) <= sum over masked counties of (all - race_unknown) for the same cause, holds on all 5,810 race groups: `(5810, 0, 0)`.
- **Location**: `_hospital.counties_add_check` (skip_null branch), or one more check in transform.py `quality_checks()`.
- **Suggested fix**: For the masked case, add a check that Georgia's race-group count is at least the sum of its unmasked counties and exceeds it by no more than the masked counties' known-race stays (all minus race_unknown, same cause). It passes on current gold and keeps county race counts under test. Shared with the ER topic.

## NEEDS_JUDGMENT

### Judgment Call 1: Small race groups' rates can be implausibly high (carried from 2026-10-28, still open)
- **Severity if confirmed**: LOW
- **Suspicion**: Where hospitals and OASIS's Census-based population classify race differently, a small non-Hispanic group's stays approach or exceed its population. `limitations` warns only that race groups "run low".
- **Evidence available**:
  - Rabun 2021 (trace 2): 37 non-Hispanic AIAN stays among 38 residents (crude 97,368.4), unmasked (2.9% unknown).
  - Executed on current gold, county all-cause rows: stays above population: asian 6, native_american 10, pacific_islander 10.
  - Crude rates above 30,000: asian 10, black 1, multiracial 29, native_american 20, pacific_islander 12. The mask removed only a few (native_american 11 -> 10 and 23 -> 20).
- **Why uncertain**: These are OASIS's published figures; no row is provably wrong.
- **Location**: transform.py `limitations_text` / `RACE_DETAIL`.
- **If confirmed, suggested fix**: one pinned sentence after the cut ("small groups' rates can also run implausibly high...: Rabun 2021, 37 non-Hispanic American Indian stays among 38 residents"). No mask.

### Judgment Call 2: Undocumented county reporting anomalies (carried from 2026-10-28, still open)
- **Severity if confirmed**: LOW
- **Suspicion**: Pickens 2013 and 12 small counties in 2000 look like reporting artifacts, uncaveated, unlike Washington 2007-2008.
- **Evidence available**: Pickens (13227) all-cause stays 3,588 / 5,703 / 3,548 in 2012-2014; crude 12,242.8 / 19,358.5 / 11,866.2 (executed, unchanged). The 2000 cluster (Baker, Chattahoochee, Clay, McIntosh, Marion, Montgomery, Schley, Stewart, Talbot, Taylor, Twiggs, Webster): 5,954 stays vs 9,656 in 2001. The files are byte-identical to the last review.
- **Why uncertain**: OASIS publishes them as final; a facility's non-reporting or duplicates is our inference.
- **Location**: transform.py `limitations_text` / `PINS`.
- **If confirmed, suggested fix**: pin and caveat both as Washington is ("kept as published, probably a reporting problem (our reading)").

## Notes

- schema_hash cc0c6e4f697448415b8e31132a992f69fecae430fcd796fb777bdbabb99cd24f; validation 21 pass / 0 fail / 1 warning; 2,105,920 rows, 26 years.
- The 2026-10-28 review's three fixes are in: `lack_of_oxygen_to_the_fetus` is now dropped (decision 1); hypertensive_heart_and_chronic_kidney_disease and respiratory_distress_syndrome are in `ICD_SHIFT`, with emphysema pinned; and "OASIS codes the withheld all-cause age-adjusted rate -3" names its subject.
- Decision 3 measures the share on cause `all` only, so a cause can be masked where its own race is fully known. Early 2023 stroke: 19 stays, race_unknown 0, race groups NULL. That is as decided ("a county-year's race rows are masked together").
- `pooled_rates` on a per-100,000 rate is computed unscaled by MCP today. That is the platform prerequisite `fix-weighted-rate-scale` (domain CLAUDE.md: no OASIS rate topic is served before it), not a topic fix.
- Probe peak memory: 1.29 GB for the rebuild, 1.6 GB for the comparison. Scratch files are under `data/_scratch/health/decisions/reviews/` (`hospital_discharges_by_cause.claude_*`, `claude_probe_from_shadow.py`, `claude_raw_*.py`, `claude_prose_staleness.py`). The shadow export is `hospital_discharges_by_cause.claude_shadow_predecision/`. The transform was not re-run.
