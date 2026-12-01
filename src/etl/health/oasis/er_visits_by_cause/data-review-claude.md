# Data Review: er_visits_by_cause

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Both decisions landed exactly as stated and nothing else moved. The current code rebuilds the pre-decision gold byte for byte: 48 of 48 files match the baseline hashes. Applying decision 1 (17,600 `lack_of_oxygen_to_the_fetus` rows from 2016, every one 0 with no rate) and an independent integer-exact decision-3 mask (146 county-years in 49 counties, never Georgia) to that rebuild reproduces current gold cell for cell: 0 mismatches and 0 one-sided rows across 2,025,280 rows. As in the discharge topic, two fixes follow from the mask:
- **MEDIUM:** the served "Counties add up to Georgia" and the USAGE pooling formula now run low for race groups.
- **LOW:** the county add-up check tests no race group from 2016.

Three judgment calls:
- DeKalb's race series is masked in five of ten years (new).
- Two from 2026-10-28 are still open: the 2011-2013 southwest Georgia cancer and anemia spike, and two unpinned 2016 ICD-10-CM steps.

v1 parity: N/A (no v1 baseline for health).

## Manifest Verification

Preconditions:
- transform mtime 2026-10-30T03:31:41Z; manifest generated 03:42:46.6Z; validation 03:42:47.1Z: FRESH.
- `_validation.json` passed: 21 pass, 0 fail, 1 warning.
- No `read_loss` section (0 events).
- `_hospital.py` was saved at 04:00:47Z, after this run. Regenerating the served prose and every authored quality check from current code, with the manifest's own `prose_facts` and `code_totals`, gives 0 differences in 42 comparisons. The rebuild above uses current code and matches gold. The late helper edit changes nothing in this topic.

| Column | Entries | Bronze values seen | Unmapped | Status |
|--------|--------:|-------------------:|---------:|--------|
| cause | 84 | 84 | 0 | PASS |
| demographic | 12 | 12 | 0 | PASS |

`categorical_mappings` and `files_processed` are identical to the pre-decision manifest (executed: both True). The map verified entry by entry against DefMorb.html on 2026-10-28 (and identical to the discharge topic's, the same Detailed tree) is the map in use. The ER glosses regenerate unchanged except the `lack_of_oxygen_to_the_fetus` gloss, now "the cause has no rows from 2016".

2c: the `cause` (84) and `demographic` (11) enums equal `gold_values_produced`. `lack_of_oxygen_to_the_fetus` `value_coverage.last_year` moved 2025 -> 2015.

### cause: every entry (bronze -> gold)

The same 84 labels and codes as `hospital_discharges_by_cause` (one `hosp.hospital_detailed_causes()` tree, checked against the ER page's own `causeGDDS.json` by `rt.check_page_cause_tree`):
- All Causes -> all.
- 15 groups: infectious_and_parasitic_diseases, cancers, anemias, endocrine_nutritional_and_metabolic_diseases, mental_and_behavioral_disorders, nervous_system_diseases, major_cardiovascular_diseases, respiratory_diseases, digestive_diseases, genitourinary_diseases, musculoskeletal_diseases, perinatal_conditions, birth_defects, sids, external_causes.
- Their 68 listed causes. These include the definition-led codes `esophageal_cancer` (Throat Cancer, C15), `meningococcal_infection` (Meningitis, A39), `nervous_system_malformations` (Neural Tube Defects, Q00-Q07), `self_harm` and `assault` (visits, mostly survived), and `unintentional_poisoning` (Poisoning, X40-X49).

All correct, as verified on 2026-10-28.

### demographic: every entry

| Bronze cell | Gold | Correct? |
|---|---|---|
| none response; All Races x All Ethnicities; All Sexes | all | Yes (none kept, others cross-checks) |
| All Races x Hispanic | hispanic | Yes |
| White / Black or African-American / Asian / AIAN / NHPI / Multiracial, each x Not Hispanic | white / black / asian / native_american / pacific_islander / multiracial | Yes |
| computed: all minus the seven | race_unknown | Yes (residual mismatches 0, every 2016+ place-year) |
| Male / Female | male / female | Yes |

2e Asian/PI: PASS, split convention (`asian` and `pacific_islander` both present, no `asian_pacific_islander`).

2f: PASS, single convention.

2d: `unmapped_count` is 0 for both.

### Row-count reconciliation

| Years | Bronze rows/yr | Filtered (explicit)/yr | Derived race_unknown/yr | Gold/yr | Check |
|---|---:|---:|---:|---:|---|
| 2002-2015 | 69,069 | 28,749 | 0 | 40,320 | unchanged |
| 2016-2025 | 829,794 | 697,154 (was 695,394) | 13,440 | 146,080 (was 147,840) | 829,794 - 697,154 + 13,440 = 146,080 = 160 x 83 x 11 |

- Totals: bronze 9,264,906 (unchanged); bronze - gold 7,239,626 (+17,600); gold 2,025,280 = manifest `total_gold` = DuckDB count.
- `rows_dropped`: 1,760 a year, 2016-2025.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography / request `Times` / Cause | county_fips / year / cause | MAPPED |
| Race x Ethnicity (2016+), Sex | demographic | MAPPED |
| Emergency Room Visits | num_er_visits | MAPPED (now nullable: race mask; `required` false) |
| Emergency Room Visit Rate | er_visit_rate_per_100k | MAPPED |
| Age-Adjusted Emergency Room Visit Rate | age_adjusted_er_visit_rate_per_100k (key metric) | MAPPED |
| Population (dtt_population) | num_population | MAPPED (never masked) |
| Deduplicated family, SDR flag, percents, Payor, SES | - | CORRECTLY EXCLUDED |
| - | tract_geoid | always NULL |

Contract prose fidelity:
- Data Talk's cut (executed `_truncate_at_sentence`) is 496 characters. It ends "Race groups start in 2016 and run low (unknown ethnicity is only in race_unknown; NULL above 20%).", so the mask is inside the cut.
- The mask sentence, the three `null_meaning` clauses and the decision-1 sentence agree with gold and bronze.
- Contradiction: "Counties add up to Georgia." with the USAGE formula (Fix 1).

## Value-Level Spot Checks

Bronze values come from my own raw reader (`claude_raw_trace.py`, `claude_raw_unknown_share.py`; 9 measures per row in the ER requests, `null` = 0), not the transform's decoder.

| # | Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|---|
| 1 | Global max key metric (sex row) | 2026-10-28 trace: `er_2019_..._c01_sex` Lanier Female 3,577; 72,821.66; 75,122.34; pop 4,912 | unchanged | (2019, 13173, female, all): 3,577; 72,821.6612; 75,122.3374; 4,912 (cell-identical in the probe) | MATCH |
| 2 | Max crude (tie at 100,000; 21 rows) | 2026-10-28 trace: `er_2017_..._c19_race-eth` Macon Multiracial External Causes NH 155; 100000; -3; pop 155 | unmasked (Macon 2017 unknown 13 of 4,661) | (2017, 13193, multiracial, external_causes): 155; 100,000.0; NULL; 155 | MATCH |
| 3 | Max count | 2026-10-28 trace: `er_2019_..._c01_none` Georgia All Causes 4,159,155 | unchanged | 4,159,155; 39,078.406; 39,725.656 | MATCH |
| 4 | Decision 1, last kept year | `er_2015_..._c01_none` Georgia Lack of Oxygen to the Fetus 3; -5; -5 | row kept, rates NULL | probe: Georgia 2010-2015 = 0, 3, 0, 3, 1, 3 | MATCH |
| 5 | Decision 1, dropped | `er_2016_..._c01_none` and `er_2025_..._c01_none` Georgia Lack of Oxygen: 0; 0; 0 | no row | none; probe: 17,600 dropped, 0 nonzero counts, 0 nonzero rates | MATCH |
| 6 | sids kept (decided) | `er_2016_..._c01_none` Georgia SIDS 0; 0; 0 | kept as 0 | grid 146,080 = 160 x 83 x 11 (only lack_of_oxygen dropped); `sids_zero_from_2016` check passes | MATCH |
| 7 | Mask, just above 20% | `er_2016_..._c01_race-eth` Telfair All Causes: all 5,421; hispanic 86, white 2,315, black 1,889, asian 7, multiracial 31 -> race_unknown 1,093, share 0.2016 | race groups NULL | (2016, 13271): all 5,421; race_unknown 1,093; black/white/hispanic NULL, pop 4,878 / 6,828 / 1,954 kept | MATCH |
| 8 | Mask, just below 20% | `er_2016_..._c01_race-eth` DeKalb: all 254,327; hispanic 6,226, white 30,558, black 157,087, asian 3,270, AIAN 540, NHPI 114, multiracial 6,400 -> 50,132, share 0.1971 | published | (2016, 13089): black 157,087 / 40,140.388 / 39,769.608; hispanic 6,226; white 30,558; race_unknown 50,132 | MATCH |
| 9 | Mask, big county above 20% | `er_2023_..._c01_race-eth` DeKalb: all 236,081 -> race_unknown 48,251, share 0.2044 | masked | (2023, 13089): race groups NULL; all 236,081; pop black 390,388 kept | MATCH |
| 10 | Mask, highest share | `er_2019_..._c01_race-eth` Camden: all 24,375, race_unknown 23,978 (0.9837) | masked | (2019, 13039): race groups NULL; all 24,375 | MATCH |
| 11 | Pre-2016 era | all 2002-2015 files byte-identical to the baseline; the 2026-10-28 traces stand (Clarke 2005, Walker 2006-2008, Thomas cancers, Clinch women) | - | - | MATCH |

Whole-topic proof (`claude_probe_premask.py er_visits_by_cause`, then `claude_probe_from_shadow.py er_visits_by_cause`):
- The pre-decision rebuild has 2,042,880 rows and its export matches `gold_sha_before.txt` in 48 of 48 files.
- Drop: 17,600 rows (1,760 a year; 1,600 per demographic). 0 have a nonzero count, 0 a nonzero rate.
- Mask, 5 x race_unknown > all on cause `all`: 146 county-years (35/24/20/15/13/12/10/7/4/6), 49 counties, Georgia 0. None sits at exactly 20%.
- Expected cells NULLed: AA 44,282, crude 74,503, count 84,826 (= 146 x 7 x 83). These equal the manifest `masked_values`.
- Expected vs gold: 2,025,280 = 2,025,280; only-expected 0; only-gold 0. Cell mismatches: 0 in every column.

4c: N/A (year from `Times`).

4d: Georgia's row is OASIS's. County sums equal Georgia for all, male, female and race_unknown (830 of 830 groups each, 2016+). Race groups: Fixes 1-2. The bounded screen holds on all 5,810 race groups.

4e: N/A.

4f: unchanged; the 2026-10-28 `-5` / `-3` / `-2` / `null` traces sit in cells the probe shows unchanged.

## Validation Cross-Read

`_validation.json`: passed, 21 / 0 / 1. `contract_parquet_schema` (48 files), `contract_quality_sql` (33 checks), `grain_uniqueness` and `foreign_keys` all pass. `schema_hash` 89a8e4de280bed6c24e3b92108da738cffdd711942024cc121d2e5d779c0503e (was 4bfbbc76...: `num_er_visits` became nullable); version 1.0.0 (unapproved).

Warning (`null_rate_spikes`, AA 2016-2025 at 42.6-51.1% vs a 17.5% median): era composition (eight race demographics from 2016, with high AA NULL shares by construction) plus the race mask. Expected.

§4b masking audit:

| Mask | Recorded | Documented | Enforced |
|---|---|---|---|
| No population | `masked_values` per year 2016-2025: 1,645, 1,151, 1,801, 2,535, 2,790, 2,214, 1,886, 1,561, 1,404, 1,397 = 18,384 (each less the dropped rows; was 18,608) | crude `null_meaning` "(our mask, 18,384 rows)" | `no_rate_without_population` |
| Race mask | AA 44,282, crude 74,503, count 84,826, years 2016-2025, equal to the independent probe; notes `unknown_race_mask`, `unknown_race_masked_place_years` | `null_meaning` on all three columns ("146 county-years"); limitations; `demographic` description | `race_groups_masked_where_race_mostly_unknown`, `counts_null_only_where_race_mostly_unknown` |

§15b:
- The decision-1 check replaces the zero check; `sids_zero_from_2016` stays.
- `full_grid_every_year` pins 40,320 / 146,080.
- The hierarchy and partition sums skip masked rows (decision 3).
- Loss: `counties_add_to_georgia` tests 0 of 5,810 race-group sums (Fix 2).

v1 parity: N/A.

## Cross-Era Consistency

- Only 2016-2025 files changed (20 of 48). The 28 files for 2002-2015 are unchanged.
- Georgia never masked (unknown 16.4% in 2016 down to 5.9% in 2024).
- Cross-year NULL sweep: no column >= 95% NULL in any year. Max: count 13.9%, crude 34.9%, AA 51.1%, population 9.1%.
- `num_er_visits` is NULL only on the seven race groups, 12,118 rows each (= 146 x 83).
- A large county crosses the threshold back and forth: Judgment Call 1.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops / era routing / year extraction | PASS | unchanged |
| Filter logic | PASS | drop recorded as filtered with its reason, proved 0 |
| Normalization map | PASS | identical |
| `strict=False` casts | N/A | none |
| Dedup | PASS | no-op |
| §4b masks | PASS | two masks, recorded, documented, enforced |
| Mask order | PASS | pins (incl. Houston 2017 multiracial and Clinch women, both unmasked) and the no-population proof before the mask; `served_facts` after |
| Served prose vs mask | MEDIUM | Fix 1 |
| Check coverage | LOW | Fix 2 |

## Required Fixes

### Fix 1: "Counties add up to Georgia" and the USAGE pooling formula are now wrong for race groups
- **Severity**: MEDIUM
- **Issue**: The race mask NULLs race-group counts in 4-35 counties every year from 2016 but keeps their populations. So:
  - a race group's county rows no longer add up to Georgia's;
  - USAGE's `SUM(num_er_visits) * 100000 / SUM(num_population)` over counties adds the masked counties' populations without their visits and runs low;
  - `county_populations_add_to_georgia`'s "so the pooled crude rate of all counties is Georgia's" fails for race groups.

  `limitations` states "Counties add up to Georgia." without exception.
- **Evidence**:
  - Executed on gold, cause `all`, Hispanic: 2017 Georgia 149,935 vs counties 135,361. The USAGE formula gives 13,101.1 against Georgia's crude 14,511.6 (-9.7%). 2016: 146,526 vs 134,867; 13,474.2 vs 14,639.0.
  - 2024 Black: Georgia 1,685,587 vs counties 1,683,207 (4 masked counties). Formula 48,295.5; over rows with both parts 48,549.3; Georgia 48,363.8.
  - USAGE: "for one cause, combine places or groups by adding the counts: SUM(num_er_visits) * 100000 / SUM(num_population) is their crude rate (pooled_rates)".
- **Location**: transform.py `limitations_text` ("Counties add up to Georgia."), `USAGE`, the `counties_add_to_georgia` / `county_populations_add_to_georgia` descriptions in `quality_checks()`, and the docstring.
- **Suggested fix**: As in `hospital_discharges_by_cause` Fix 1:
  - "Counties add up to Georgia, except race groups from 2016, whose counts are NULL in the county-years the race mask covers."
  - Pool only over rows where `num_er_visits` is not NULL, and say a race group pooled across counties covers only the unmasked ones.
  - Limit the "pooled crude rate of all counties is Georgia's" clause to all, male and female.

### Fix 2: counties_add_to_georgia no longer tests any race group; author the bounded form
- **Severity**: LOW
- **Issue**: `skip_null` drops a whole (year, demographic, cause) group when any county is NULL. Every year from 2016 has at least 4 masked counties, so the check covers no race group.
- **Evidence**: Executed (2016+), groups checked / total by demographic: `('asian', 0, 830), ('black', 0, 830), ('hispanic', 0, 830), ('multiracial', 0, 830), ('native_american', 0, 830), ('pacific_islander', 0, 830), ('white', 0, 830)`; all, male, female and race_unknown 830 / 830. The bounded invariant, 0 <= Georgia - sum(unmasked counties) <= sum over masked counties of (all - race_unknown), same cause, holds on all 5,810 race groups: `(5810, 0, 0)`.
- **Location**: `_hospital.counties_add_check` (skip_null branch) or `quality_checks()`.
- **Suggested fix**: Author the bounded check (shared with the discharge topic). It passes on current gold.

## NEEDS_JUDGMENT

### Judgment Call 1: DeKalb's race series is masked in five of its ten years
- **Severity if confirmed**: LOW
- **Suspicion**: DeKalb's unknown share hovers around the threshold. Its race groups are published in 2016, 2020, 2021, 2024 and 2025 and NULL in 2017-2019 and 2022-2023. One of Georgia's largest counties (about 157,000 Black visits in 2016) loses half its race series, while the published years at 19.0-19.7% unknown run nearly as low as the masked ones. That follows decision 3's rule; the question is only whether to say so.
- **Evidence available**: Unknown share on all causes, from the pre-mask rebuild: 19.7, 21.5, 22.2, 20.8, 15.9, 19.0, 20.9, 20.4, 18.5, 17.9% (2016-2025). Gold black all-cause NULL in `[2017, 2018, 2019, 2022, 2023]`. Bronze `er_2016_..._c01_race-eth`: 50,132 of 254,327 unknown (0.1971); `er_2023_...`: 48,251 of 236,081 (0.2044). The discharge topic has a milder case: Clayton, masked 2016-2019 (29.5% to 20.8%), then 18.2% in 2020.
- **Why uncertain**: Any threshold splits series near it; Shane chose 20% knowingly.
- **Location**: transform.py `race_mask_sentence` / `limitations_text`.
- **If confirmed, suggested fix**: One pinned sentence after the cut: "near 20% a county's race series can come and go (DeKalb: masked in 2017-2019 and 2022-2023)". No change to the rule.

### Judgment Call 2: Undocumented 2011-2013 spike in cancer and anemia ER visits in six southwest Georgia counties (carried from 2026-10-28, still open)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: Thomas, Grady, Decatur, Brooks, Colquitt and Mitchell show cancer and anemia visits 10-40 times their other years in 2011-2013 (37% of Georgia's cancer ER visits in 2011, about 3% otherwise). Georgia's cancer series rises 63% in 2011 and falls back by 2014. Not pinned or caveated (executed: no "Thomas" or "Grady" in `limitations`).
- **Evidence available**: Bronze `er_20{10,12,14}_detailed_c01_none ['Thomas','Cancers']` -> 12 / 510 / 31 (2026-10-28 trace). The pre-2016 files are byte-identical, so the figures are unchanged.
- **Why uncertain**: OASIS documents nothing; a recording change is our reading.
- **Location**: transform.py `reporting_gaps_sentence` / `facts` / pins.
- **If confirmed, suggested fix**: Pin Thomas cancers 2010/2012/2014 and the six-county 2011 share; add one sentence after the reporting-gaps sentence.

### Judgment Call 3: ICD_SHIFT leaves out two 2016 steps (carried from 2026-10-28, still open)
- **Severity if confirmed**: LOW
- **Suspicion**: Two 2016 steps are not pinned: `unintentional_poisoning` (8,806 in 2014 -> 13,361 in 2017, flat after) and `alcoholic_liver_disease` (312 -> 567). The two hypertensive causes keep rising after the pinned 2017 figure. Executed: neither cause appears in `limitations`.
- **Evidence available**: 2026-10-28 review (Georgia, all), unchanged files.
- **Why uncertain**: Part of the poisoning rise may be the real 2016-2017 overdose rise.
- **Location**: transform.py `ICD_SHIFT`.
- **If confirmed, suggested fix**: Add both to `ICD_SHIFT`, or one sentence naming the steps.

## Notes

- schema_hash 89a8e4de280bed6c24e3b92108da738cffdd711942024cc121d2e5d779c0503e; validation 21 / 0 / 1; 2,025,280 rows, 24 years.
- The 2026-10-28 review's one fix (Clinch County's women, crude rate withheld) is in: pinned in `CLINCH_WOMEN` and named in USAGE and the AA `null_meaning`.
- `sids` stays 0 from 2016, caveated, as decided (R95 exists in ICD-10-CM); the contract's `zero_is_real: true` with the "probably not real absences" caveat is that decision.
- The mask uses the all-cause share for every cause, as decided, so a cause whose own race is fully known can be masked.
- `pooled_rates` on the per-100,000 crude rate is computed unscaled by MCP today. That is the platform prerequisite `fix-weighted-rate-scale` (no OASIS rate topic is served before it), not a topic fix.
- Probe peak memory: 1.31 GB rebuild, 1.6 GB comparison. Scratch files: `data/_scratch/health/decisions/reviews/er_visits_by_cause.claude_*` and the shared `claude_*.py` scripts; shadow `er_visits_by_cause.claude_shadow_predecision/`. The transform was not re-run.
