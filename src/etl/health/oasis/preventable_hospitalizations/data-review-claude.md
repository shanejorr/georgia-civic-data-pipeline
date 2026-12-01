# Data Review: preventable_hospitalizations

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The decisions landed exactly as stated and nothing else moved. With every drop rule switched off in-process, the current reading code rebuilds the pre-decision gold byte-identical to the baseline (52 of 52 files match `gold_sha_before.txt`). Applying decisions 1, 5a and 3 independently to that rebuild reproduces current gold cell for cell: 1,626,560 rows, 0 differing rows. The 168 masked county-years are exactly `hospital_discharges_by_cause`'s.

The topic shares both sibling problems. `limitations` still says "Counties add up to Georgia.", which the race mask made false for race groups (MEDIUM, Fix 1). And `counties_add_to_georgia_*` now tests no race group at all (LOW, Fix 2). One more LOW prose fix covers a `null_meaning` that names a population column this topic does not have. v1 parity: N/A (no v1 baseline for health).

## Manifest Verification

Preconditions are met:
- transform mtime 2026-10-30T03:31:41Z, `_acsc.py` 03:26:17Z, `_hospital.py` 04:00:47Z.
- Manifest `generated_at` is 04:24:57Z and `_validation.json` 04:24:58Z: FRESH, including against both helpers.
- `passed: true`, 22 pass / 0 fail / 0 warning.
- `read_loss` is absent (0 events).

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| condition | 32 | 32 | 0 | PASS |
| demographic | 12 labels (11 gold codes) | 12 | 0 | PASS |
| payer | 8 | 8 | 0 | PASS |

**condition** (unchanged from the 2026-10-29 review). Every entry is semantically right:
- Total Ambulatory Care Sensitive Conditions → all
- the three groups → `avoidable_conditions`, `acute_conditions`, `chronic_conditions`
- Cancer of the cervix → cervical_cancer
- Dehydration volume depletion → dehydration
- Grand mal and other epileptic conditions → epilepsy
- Diabetes mellitus wo mention of comp or unspec hypoglycemia → diabetes_without_complications
- Diabetes wth ketoacidosis or hyperosmolar coma or other coma → diabetes_with_ketoacidosis_or_coma
- Diabetes wth oth spec or unspec complications → diabetes_with_other_complications
- Tuberculosis nonpulmonary → nonpulmonary_tuberculosis
- every other label → its snake_case name

The manifest's `gold_values_produced` still lists all 32, which is right: the three dropped conditions keep rows through 2015 (cervical, congenital syphilis) or 2016 (pulmonary TB). Contract `value_coverage` gives `cervical_cancer` and `congenital_syphilis` a last year of 2015.

**demographic** (an effective slice; the real map is `_rate_topic.RACE_ETH_LABELS`). Every entry is right:
- All Sexes and All Races → all; Male → male; Female → female.
- (All Races, Hispanic) → hispanic.
- The six non-Hispanic races (White, Black or African-American, Asian, American Indian or Alaska Native, Native Hawaiian or Other Pacific Islander, Multiracial) → white / black / asian / native_american / pacific_islander / multiracial.
- Race Unknown → race_unknown (residual, proved to equal OASIS's All Races x Unknown-ethnicity cell).

**payer**: All Payors→all, Medicaid payors→medicaid, Medicare payors→medicare, Private Insurance→private_insurance, Self-Pay payors→self_pay, Peachcare payors→peachcare, All other payors→other, Unknown payors→unknown. All right. `peachcare` is still produced, from 2006.

- **2a**: every Cause, Payor, Race, Ethnicity and Sex value in the structure doc is seen. SES is read and proved, but not served.
- **2c**: `gold_values_produced` equals the contract enum (32 / 11 / 8).
- **2d**: unmapped is 0.
- **2e Asian/PI**: PASS, split convention. Executed: "Race buckets present: ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white']". Bronze has a separate "Native Hawaiian or Other Pacific Islander" race (structure doc, Era 3).
- **2f**: PASS, single convention (no `asian_pacific_islander`).

**Row-count reconciliation** (manifest, against the pre-decision manifest in `data/_scratch/health/decisions/hospital/before/`):

| | Before | Now |
|---|---|---|
| total_bronze | 5,436,648 | 5,436,648 |
| total_gold | 1,740,800 | 1,626,560 |
| filtered (explicit) | 3,747,048 | 3,861,288 |

The 114,240 new filtered rows are exactly the drops:

| Drop | Rows | Arithmetic |
|---|---|---|
| PeachCare 2000-2005 | 30,720 | 6 yrs x 160 places x 32 conditions |
| cervical_cancer 2016-2025 | 28,800 | 10 x 160 x 18 slices (11 demographics + 7 payers) |
| congenital_syphilis 2016-2025 | 28,800 | 10 x 160 x 18 |
| pulmonary_tuberculosis 2017-2025 | 25,920 | 9 x 160 x 18 |

Per-year grid in gold:
- 2000-2005: 46,080 = 160 x 32 x 9
- 2006-2015: 51,200
- 2016: 86,400 = 160 x 30 x 18
- 2017-2025: 83,520 = 160 x 29 x 18

Parquet rows sum to 1,626,560, matching the manifest. The other four filter reasons are unchanged (summary 1,402,088; breakdown totals 317,440; SES 798,720; non-platform race cells 1,228,800).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography | county_fips (Georgia → NULL) | MAPPED |
| request `Times` | year | MAPPED (`decode_file` stops unless Times == folder year) |
| Cause (ACSC list) | condition | MAPPED (deliberate rename of the doc's generic `cause`) |
| Race x Ethnicity, Sex | demographic | MAPPED |
| Payor | payer | MAPPED (one-way) |
| SES Vulnerability | — | CORRECTLY EXCLUDED (proved valid; awaits an SES category) |
| Hospital Discharges | num_discharges | MAPPED |
| Percent Ambulatory Care Sensitive Conditions | pct_of_all_discharges (/100) | MAPPED |
| Emergency Room Visits, Percent ER ... | — | CORRECTLY EXCLUDED (family 2) |
| dtt_discharge `All Causes` Hospital Discharges | num_discharges_all_causes | MAPPED |

No column is fabricated.

**Contract prose fidelity**: the decision prose is accurate. `limitations` says:
- "three have no rows after it ... cervical_cancer (160 stays in 2015; no rows from 2016); congenital_syphilis (15 stays in 2015; no rows from 2016); pulmonary_tuberculosis (63 stays in 2016; no rows from 2017)"
- "PeachCare has no rows before 2006"
- "It applies to 168 county-years (61 counties, never Georgia), the same as hospital_discharges_by_cause's"

All match bronze and the probe. Two contradictions remain (Fixes 1 and 3).

## Value-Level Spot Checks

All bronze lines below come from an independent raw reader (`acsc.claude_raw_trace.py`, no project code). It reads the first copy of each value list; `None` means 0 and a negative value is a code.

**Extremes**

- **Global max percent**: Hancock (13141) 2024, asian, all.
  - Bronze `acsc_2024_ambulatoryca_c01_race-eth` | Asian / Total ACSC / Not Hispanic: `'Hospital Discharges': 7, 'Percent ...': 87.5`.
  - Bronze `discharge_2024_detailed_c01_race-eth` | Asian / All Causes / Not Hispanic: `'Hospital Discharges': 8`.
  - Gold: (7, 8, 0.875). MATCH.
- **Global max count and denominator**: Georgia 2025, all/all/all.
  - Bronze `acsc_2025_..._none` | Total: `226635, 19.816623982106584`.
  - Bronze `discharge_2025_detailed_c01_none` | All Causes: `1143661`.
  - Gold: 226,635 / 1,143,661 / 0.19816623982106585. MATCH.
- **Global min nonzero percent**: Georgia 2008, congenital_syphilis.
  - Bronze: `'Hospital Discharges': 9, 'Percent ...': 0.0008405503923969415`; All Causes 1,070,727.
  - Gold: (9, 1,070,727, 8.4055e-06). MATCH.

**Decision rows**

- **Decision 1, dropped rows.** The bronze is 0 in the first year without rows:
  - cervical 2016: `Georgia | Cancer of the cervix | {'Hospital Discharges': None, 'Percent ...': 0}`
  - congenital syphilis 2016: `None, 0`
  - pulmonary TB 2017: `None, 0`

  The years before carry stays: cervical 2015 `160`, congenital syphilis 2015 `15`, pulmonary TB 2016 `63`. The probe found every one of the 114,240 dropped rows has count 0 and percent 0 or NULL (`dropped_nonzero_count 0`, `dropped_nonzero_pct 0`).
- **Decision 5a.** Bronze for Georgia 2005 PeachCare:
  - ACSC payer `Total / Peachcare payors {'Hospital Discharges': None, ...}`
  - discharge payer `All Causes / Peachcare payors {'Hospital Discharges': None}`

  In 2006 the same All Causes cell is `1329`. The probe found every dropped PeachCare row has denominator 0 (`dropped_peach_nonzero_denominator 0`). Gold PeachCare starts in 2006 (Georgia 430 / 1,329 / 0.3236).
- **failure_to_thrive kept.** Bronze `acsc_2021_..._none` | DeKalb | Failure to thrive: `1, -5`. Gold DeKalb (13089) 2021: (1, 71,550, NULL). The probe found the only nonzero 2016+ all/all rows are Georgia and DeKalb 2021.
- **nonpulmonary_tuberculosis kept.** Georgia 17-36 stays a year in 2016-2025, all present in gold.
- **Decision 3, Atkinson (13003) 2024.**
  - Bronze discharge race-eth `All Races / All Causes / All Ethnicities 897` and `... / Unknown 501`. The unknown share is 55.9%, above 20%.
  - Bronze ACSC `White / Total / Not Hispanic {'Hospital Discharges': 34, 'Percent ...': 16.19}` and `All Races / Total / Hispanic {8, 12.70}`.
  - Gold: every race group NULL on all three metrics. all = (165, 897, 0.1839) and race_unknown = (106, 501, 0.2116) are kept. MATCH.

**One ordinary row per era**

| Era | Bronze | Gold |
|---|---|---|
| no race groups: Bibb (13021) 2005 male asthma | `acsc_2005_..._sex Asthma / Male: 86, 0.93458`; discharge `All Causes / Male: 9202` | (86, 9,202, 0.0093458) MATCH |
| payer: Fulton 2010 medicaid dehydration | `Dehydration volume depletion / Medicaid payors: 543, 2.40830`; discharge `22547` | (543, 22,547, 0.0240830) MATCH |
| race groups (unmasked): Fulton 2024 black asthma | `acsc_2024_..._c03_race-eth Black / Asthma / Not Hispanic: 346, 0.61274`; discharge `56468` | (346, 56,468, 0.0061274) MATCH |

**Full-table evidence** (`acsc.claude_shadow_probe.py`):
- The pre-decision rebuild matches the baseline: `"shadow_files": 52, "baseline_files": 52, "shadow_vs_baseline_mismatch": []`.
- With the decisions applied independently: `"gold_rows": 1626560, "expected_rows": 1626560, "cell_diff_rows": 0`.

Decision 3 was applied integer-exact (5 x race_unknown > all on the denominator; condition all, payer all; counties):
- `"mask_place_years": 168, "mask_georgia": 0, "mask_counties": 61`
- by year: 42 / 39 / 21 / 17 / 13 / 10 / 8 / 6 / 3 / 9
- `"mask_edge_exactly_20pct": 0`
- `"masked_same_as_cause_topic": true`
- cells NULLed: 22,925 percents and 34,398 of each count, equal to the manifest's `masked_values`

- **4c sentinel year**: N/A. The year comes from the request `Times`, which must equal the folder year.
- **4d aggregates**: the Georgia rows are OASIS's own. For all, sex, payer and race_unknown, counties add up to Georgia exactly. For race groups they no longer do: see Fix 1 for the gap and Fix 2 for the check that skips them.
- **4e dedup**: N/A (each key built once).
- **4f suppression**: the DeKalb 2021 `-5` on 1 stay becomes NULL (above). `-5` covers 311,195 rows before and after the decisions, unchanged.

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning, covering `contract_parquet_schema`, `contract_quality_sql` (32 checks), `grain_uniqueness` and `foreign_keys`.
- `schema_hash`: 75bcee460dfb141a9f401589fd1c74bdb9288c693e823e027a5e1245119a8425 (before: e04fc0a9...). The counts became nullable. `version` stays 1.0.0, which is right for an unapproved topic.
- **§4b masking audit**:
  - The no-stays mask has 141,264 events, down from 181,632. The 40,368 fewer are the dropped rows that had denominator 0: all 30,720 PeachCare rows, plus 9,648 rows of dropped conditions in empty race or payer slices.
  - The race mask is recorded per column and year (22,925 / 34,398 / 34,398) and stated in `null_meaning` (wording: Fix 3).
  - Guards: `race_groups_masked_where_race_mostly_unknown` and `counts_null_only_where_race_mostly_unknown` hold the mask both ways; the unit interval and non-negativity are auto-derived.
- **§15b coverage**: the new checks are `full_grid_every_year` (per-year counts allow the drops), `no_condition_rows_where_not_recordable`, `no_payer_rows_where_not_recordable` and the two race-mask checks. The hierarchy, partition and denominator checks skip masked rows correctly (`skip_null_rows`; `masked = 0` per place-year). One gap: the county add-up for race groups (Fix 2).
- **v1 parity**: `N/A — no v1 baseline` (health has no entries).

## Cross-Era Consistency

- **Cross-year NULL sweep**: no FLAG or INVESTIGATE lines. Count NULLs appear only from 2016, by the mask: 8,820 (2016, 42 x 7 x 30) falling to 609 (2024, 3 x 7 x 29), 1,827 in 2025.
- **Georgia series**: 0.1950 (2000) … 0.1890 (2015), 0.2041 (2016, the ICD-10-CM break), 0.1777 (2020), 0.1858 (2024), 0.1982 (2025). There is no 10x jump. The denominator runs smoothly from 944,990 to 1,143,661. These rows are untouched by the decisions.
- **Boundaries**: the race boundary (2015/2016) and the PeachCare boundary (2005/2006) are as decided. Condition rows end at the year the decision table names.
- **Overlap years**: none.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | measures picked by name; `check_counts` stops on a coded, NULL or fractional count |
| Era routing | PASS | breakdown by file pattern plus request checks; race from 2016, checked every run |
| Filter logic logged and justified | PASS | drops proved 0 (`hosp.drop_rules`) and recorded per year with reasons |
| Map completeness | PASS | page lists pinned |
| `strict=False` casts | N/A | none |
| Dedup | PASS (no-op) | collision guard first |
| Year extraction | PASS | request `Times` |
| Decision 1 / 5a | PASS | exactly the decided rows; byte-identical elsewhere |
| Decision 3 | PASS | 168 county-years, the cause topic's; both counts and the percent NULL |
| Served prose after the mask | MEDIUM | Fix 1 |
| County check coverage | LOW | Fix 2 |
| null_meaning wording | LOW | Fix 3 |

## Required Fixes

### Fix 1: "Counties add up to Georgia." and the SUM/SUM recipe are wrong for race groups after the race mask
- **Severity**: MEDIUM
- **Issue**:
  - The race mask NULLs race-group counts in 3-42 counties every year from 2016, so a race group's county rows no longer add up to Georgia's. `limitations` still ends "Counties add up to Georgia." with no qualification.
  - `usage` and the `pct_of_all_discharges` description both offer "Combine places, years or groups within one condition as SUM(num_discharges) / SUM(num_discharges_all_causes)". Over counties, that pools only the unmasked ones. Both parts are NULL together, so it yields the percent of the unmasked counties, not Georgia's, and nothing says so.
  - A user or Data Talk summing county race rows gets a total up to 40% short, under a contract that says it is Georgia's.
- **Evidence** (executed, `acsc.claude_county_addup.py`; condition all, payer all; Georgia vs the sum of counties):
  - 2016 white 101,986 vs 88,836 (42 masked counties); 2017 white 103,794 vs 89,454 (−13.8%); 2017 native_american 384 vs 232 (−39.6%).
  - 2016 hispanic 3,292 vs 2,957; pooled county percent 0.0936 vs Georgia's 0.0931. 2017 asian 0.0914 vs 0.0951.
  - Contract `limitations` ends: "...OASIS marks no year provisional. Counties add up to Georgia. tract_geoid is always NULL."
- **Location**: `transform.py` `limitations_text` (last sentences), `USAGE`; `_acsc.percent_column` (the shared SUM/SUM sentence).
- **Suggested fix**:
  - Reword to "Counties add up to Georgia, except race groups from 2016, whose counts are NULL in the county-years the race mask covers."
  - In the SUM/SUM sentence, add that a race group pooled across counties covers only the unmasked counties and is not Georgia's figure; use Georgia's own row for the state.
  - The same wording is shared with `preventable_er_visits` and matches the `hospital_discharges_by_cause` Fix 1.

### Fix 2: counties_add_to_georgia tests no race group; author the exact masked form
- **Severity**: LOW
- **Issue**: Both `counties_add_to_georgia_*` checks skip a whole (year, demographic, payer, condition) group whenever any row in it is NULL. Every year from 2016 has masked counties, so the checks no longer cover any race group. A later defect in county race counts (a swapped FIPS, a mis-joined race cell) would pass every contract check.
- **Evidence** (executed, 2016+, groups tested / groups):
  - `('all', 2328, 2328)`, `('female', 291, 291)`, `('male', 291, 291)`, `('race_unknown', 291, 291)`
  - every race group `0, 291`: asian, black, hispanic, multiracial, native_american, pacific_islander, white
  - Two replacement invariants hold on current gold for both counts:
    - **Bounded**: 0 ≤ Georgia − Σ unmasked counties ≤ Σ over masked counties of (all − race_unknown), same year and condition. Output `(2037, 0, 0)`.
    - **Exact**: per (year, condition), Σ over the seven race groups of (Georgia − Σ unmasked counties) = Σ over masked counties of (all − race_unknown). Output `(291, 0)`.
- **Location**: `_acsc.quality_checks` (`counties_add_to_georgia_{col}`, `nulls = 0` branch).
- **Suggested fix**: add the exact check (or the bounded one per race group) for both counts, so county race counts stay under test. Shared with `preventable_er_visits`.

### Fix 3: The race-mask null_meaning says "the population are kept"; this topic has no population, and the denominator is NULLed too
- **Severity**: LOW
- **Issue**:
  - All three metric columns carry `hosp.race_mask_null_meaning`, written for the rate topics. It ends "the all, sex and race_unknown rows and the population are kept."
  - This topic has no population column. On `num_discharges_all_causes`, the only denominator, the text says a population is kept while that column is itself NULL.
  - It also omits that payer rows are kept, which `limitations` states correctly.
- **Evidence**: contract `null_meaning` of `pct_of_all_discharges`, `num_discharges` and `num_discharges_all_causes`: "NULL on the race groups' rows ... of 168 county-years ...: our mask, OASIS's own 20% threshold for missing items; the all, sex and race_unknown rows and the population are kept." The schema has no population column.
- **Location**: `_acsc.percent_column` and `_acsc._count_nulls` (both call `hosp.race_mask_null_meaning`).
- **Suggested fix**: an ACSC wording: "...: our mask; both counts and the percent are NULL there; the all, sex, payer and race_unknown rows are kept." Shared with `preventable_er_visits`.

## NEEDS_JUDGMENT

### Judgment Call 1: Zeros the contract calls not real are still served as 0 under zero_is_real: true
- **Severity if confirmed**: LOW
- **Suspicion**: Decision 1 settled the conditions that cannot be recorded, but two zero series remain that the contract itself calls not real absences:
  - `skin_grafts_with_cellulitis` is 0 in every place in 2013 and 2019. `limitations`: "not real".
  - `failure_to_thrive` is 0 from 2016 except DeKalb 2021. `limitations`: "probably not real absences".

  Both are served as count 0 and percent 0.0 under `null_semantics.zero_is_real: true`. Shane's rule says to keep the row and NULL it when a value exists but is not shown.
- **Evidence available**:
  - Gold Georgia skin grafts: 159 / 0 / 168 stays in 2012-2014 and 155 / 0 / 190 in 2018-2020 (pinned `SKIN_GRAFT_GAPS`).
  - Failure to thrive: 146 in 2015, 0 in 2016-2025 except 1 in 2021 (pins), and that one stay is a bronze `1, -5` (DeKalb).
- **Why uncertain**:
  - The rows are as OASIS publishes them. The transform keeps failure_to_thrive deliberately, as a report item, because a stay exists.
  - Skin grafts' gap years were not part of decision 1.
- **Location**: `transform.py` `SKIN_GRAFT_GAPS`, `FAILURE_TO_THRIVE_*`, `emit_contract` (`zero_is_real`).
- **If confirmed, suggested fix**:
  - NULL both counts and the percent of skin_grafts_with_cellulitis 2013 and 2019, recorded and with a `null_meaning`.
  - Or set `zero_is_real_until_year`-style caveats.
  - Leave failure_to_thrive to Shane's call on the report item.

### Judgment Call 2: 2025's rise sits in the conditions counted by secondary diagnosis (carried from 2026-10-29, still open)
- **Severity if confirmed**: LOW
- **Suspicion**: The 2025 headline (19.82%, up from 18.58%) may reflect more secondary-diagnosis coding rather than more preventable illness.
- **Evidence available**:
  - Georgia nutritional_deficiencies went from 30,423 to 39,775 (+31%) and dehydration from 46,309 to 52,785 (+14%). Principal-diagnosis conditions are flat (asthma 4,665 → 4,580).
  - All-cause stays rose 3.4%.
  - The decisions did not touch these rows.
- **Why uncertain**: nutritional coding has grown every year since 2008, and nothing in bronze shows a recording change.
- **Location**: `transform.py` `limitations_text` (the 2025 sentence).
- **If confirmed, suggested fix**: add "(our reading: the rise is in conditions counted by secondary diagnosis)", or ask DPH.

## Notes

- schema_hash 75bcee460dfb141a9f401589fd1c74bdb9288c693e823e027a5e1245119a8425; validation 22/0/0. 1,626,560 rows, 26 years.
- The 2026-10-29 review's four fixes are in:
  - race_unknown carries OASIS's percent;
  - `vaccine_preventable_conditions` and the groups are in the ICD-10-CM list;
  - the payer link is DefMorb.html;
  - the bacterial pneumonia gloss has the under-2-months exclusion.
- The decisions page listed `failure_to_thrive` among the inpatient drops. The transform keeps it because a stay exists (DeKalb 2021), as the task brief states and `limitations` explains. This is Shane's report item, not a defect.
- `null_meaning` quotes mask events counted before the race mask: "-5, 311,195 rows" and "our mask, 141,264 rows". In served gold, 3,981 and 7,492 of those rows are now race-masked (gold has 307,214 rows with 1-4 stays and 133,772 with denominator 0). The counts are true as mask events; I did not raise this as a fix.
- The transform docstring still says "gold (1.74 million rows)". It is not served.
- Probe peak memory: 2.07 GB, 3m08s. Scratch files are under `data/_scratch/health/decisions/reviews/`:
  - `acsc.claude_shadow_probe.py`, `acsc.claude_county_addup.py`, `acsc.claude_raw_trace.py`
  - `preventable_hospitalizations.claude_shadow_probe.{json,log}`, `preventable_hospitalizations.claude_county_addup.log`
  - the shadow export `preventable_hospitalizations.claude_shadow_predecision/`

  The transform was not re-run.
