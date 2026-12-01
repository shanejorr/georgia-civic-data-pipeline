# Data Review: dementia_hospital_discharges

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Both decisions landed exactly as stated and nothing else moved. The current code, run without the decisions, rebuilds the pre-decision gold byte for byte: 20 of 20 files match `gold_sha_before.txt`. Applying decision 1 independently (21,120 rows of `dementia_with_mood_disturbance` and `dementia_with_psychotic_disturbance` in 2016-2021, every one with 0 stays and no rate) and an integer-exact decision-3 mask (78 county-years in 55 counties, never Georgia) to that rebuild reproduces current gold cell for cell. Over 401,280 rows there are 0 mismatches and 0 one-sided rows. Current gold also matches `gold_sha_after_decisions.txt` (20 of 20), so today's re-run changed no byte.

Three fixes:
- **MEDIUM**: the served prose still says counties add up to Georgia, and USAGE gives a pooling formula that runs up to 10% low for race groups. Both are the sibling topics' problem, and this topic shares it.
- **LOW**: `counties_add_to_georgia` now tests no race group in any year. A bounded form holds and could be enforced. This is also shared with the siblings.
- **LOW**: "no stay until 2023" is wrong. The first stays are in 2024 (psychotic) and 2025 (mood).

v1 parity: N/A (no v1 baseline for health).

## Manifest Verification

Preconditions:
- Transform mtime 2026-10-30T03:31:41Z; manifest generated 04:19:33.54Z; validation 04:19:33.79Z: FRESH.
- Every helper (`_hospital.py` 04:00:47Z, `_adrd.py`, `_rate_topic.py`) predates the run, so the contract was emitted by current code.
- Validation passed: 22 pass, 0 fail, 0 warnings.
- No `read_loss` section (0 events).

| Column | Entries | Bronze values seen | Unmapped | Status |
|--------|--------:|-------------------:|---------:|--------|
| cause | 25 | 25 | 0 | PASS: 24 `gold_values_produced` = 24-value contract enum |
| demographic | 12 | 12 | 0 | PASS: 11 produced = 11-value enum |

The maps are the ones the 2026-10-28 review verified entry by entry against the ICD-10-CM titles. The reading code is unchanged: the pre-decision rebuild with current code is byte-identical to the baseline.

**cause** (bronze → gold, all 25 entries): All ADRD Causes → all; Creutzfeldt-Jakob Disease → creutzfeldt_jakob_disease (A81.0); Vascular Dementia → vascular_dementia (F01); Dementia in Other Diseases → dementia_in_other_diseases (F02); Dementia with Anxiety → dementia_with_anxiety (read, never served: 0 stays in every cell of all 60 responses); Dementia with Behavioral Disturbance / Mood Disturbance / Psychotic Disturbance / Without Behavioral Disturbance → the four F02 subcodes; Unspecified Dementia → unspecified_dementia (F03); Huntington's Disease → huntingtons_disease (G10); Parkinson's Disease Only → parkinsons_disease_only; Alzheimer's Disease → alzheimers_disease (G30) and its four subtypes G30.0, G30.1, G30.8 and G30.9; Other Degenerative Diseases of the Nervous System → other_degenerative_nervous_system_diseases (G31) with frontotemporal_dementia (G31.09), senile_degeneration_of_brain (G31.1), alcoholic_degeneration_of_nervous_system (G31.2; the page spells "due to", the response "Due to", aliased), other_specified_degenerative_nervous_system_diseases (G31.8), neurocognitive_disorder_with_lewy_bodies (G31.83), corticobasal_degeneration (G31.85) and degenerative_nervous_system_disease_unspecified (G31.9). All correct.

**demographic** (all 12): All Races / All Sexes → all; All Races × Hispanic → hispanic; White, Black or African-American, Asian, American Indian or Alaska Native, Native Hawaiian or Other Pacific Islander, Multiracial (each × Not Hispanic) → white, black, asian, native_american, pacific_islander, multiracial; Race Unknown → race_unknown (computed: all minus the seven); Male / Female → male / female. All correct.

2e Asian/PI: PASS, split convention. Executed: race buckets present `['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white']`; `asian_pacific_islander` rows 0.
2f mutual exclusivity: PASS (single convention).

### Row-count reconciliation

| Years | Bronze decoded/yr | Filtered explicit/yr | Derived race_unknown/yr | Gold/yr |
|---|---:|---:|---:|---:|
| 2016-2021 | 216,545 | 181,825 (was 178,305) | 4,000 | 38,720 = 160 × 11 × 22 |
| 2022-2025 | 216,545 | 178,305 (unchanged) | 4,000 | 42,240 = 160 × 11 × 24 |

- Bronze 2,165,450 (unchanged). Gold 401,280 (was 422,400; -21,120). This equals the manifest `total_gold` and the parquet rows read.
- `filtered_explicit_by_reason`:
  - summary rows 725,450;
  - non-platform race × ethnicity cells 960,000;
  - duplicate all rows 80,000;
  - `dementia_with_anxiety` 17,600;
  - decision 1 (`code_added_october_2022`) 21,120 = 2 causes × 6 years × 160 places × 11 groups.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography (county; `Georgia`) | county_fips (NULL on the state row) | MAPPED |
| request `Times` | year | MAPPED |
| Cause (ADRD Causes) | cause | MAPPED |
| Race × Ethnicity, Sex | demographic | MAPPED |
| Hospital Discharges | num_discharges | MAPPED (now nullable: race mask) |
| Hospital Discharge Rate | discharge_rate_per_100k | MAPPED |
| Age-Adjusted Hospital Discharge Rate | age_adjusted_discharge_rate_per_100k (key metric) | MAPPED |
| dtt_population Population | num_population | MAPPED (never masked: 0 cell mismatches) |
| Payor, SES Vulnerability | - | CORRECTLY EXCLUDED (bronze doc `not_in_gold`; decided 2026-10-27) |
| - | tract_geoid | always NULL |

Contract prose fidelity:
- Contract diff against the pre-decision commit `10a0c569`: the decision sentences, the three `null_meaning` race-mask clauses, the decision-1 `value_coverage` (both codes `first_year` 2022) and the wrapped or added quality checks. Also the expected data-derived counts: -2 codes 95,334 → 90,384; no-population mask 5,374 → 5,078; zero-stay -2 rows 89,847 → 80,662.
- The only other change is the "highest" sentence's cause. Three rows tie at 666.1 (Berrien, black, 2020: `all`, `alzheimers_disease` and `alzheimers_disease_unspecified`, 12 stays each). The pick flipped twice across runs (`alzheimers_disease` → `alzheimers_disease_unspecified` → `all`). This is the known tie-break issue already logged for the fix pass, so it is not re-raised here.
- Data Talk cut (executed `_truncate_at_sentence`): 496 characters. It ends "...so race-group rates run low (NULL above 20%).", so the mask is inside the cut.
- Contradictions: "Counties add up to Georgia." with the USAGE formula (Fix 1), and "no stay until 2023" (Fix 3).

## Value-Level Spot Checks

All bronze values come from my own raw reader (`dementia.claude_raw_trace.py`, run with `python3 -I`; `values` row-major, `[count, crude, age-adjusted]`, `null` = 0), not the transform's decoder.

| # | Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|---|
| 1 | Global max key metric | `2020/..._c01_race-eth` Berrien / Black / All ADRD Causes / Not Hispanic `[12, 613.4969325153374, 666.1034076]`; `c02` Alzheimer's Disease, Unspecified: same values | as published | (2020, 13019, black, all): 12 / 613.4969 / 666.1034, pop 1,956 (12 / 1,956 × 100,000 = 613.497) | MATCH |
| 2 | Max crude 2025 | `2025/..._c01_race-eth` Wilcox / Black / All ADRD / NH `[15, 478.31632653061223, 359.7982635]` | as published | (2025, 13315, black, all): 15 / 478.3163 / 359.7983, pop 3,136 | MATCH |
| 3 | Max count | `2025/..._c01_none` Georgia All ADRD Causes `[4484, 39.67176831687303, 32.5244296]` | as published | 4,484 / 39.671768 / 32.52443, pop 11,302,748 | MATCH |
| 4 | Decision 3, masked (county max share) | `2025/..._c01_race-eth` Thomas All ADRD: All × All 66; Hispanic 0; White NH 8; Black NH 11; Multiracial NH 2; Asian, AIAN, NHPI NH 0 → race_unknown 45, share 0.682 | race groups' count and rates NULL on every cause; all, sex, race_unknown and population kept | (2025, 13275): all 66; male 29, female 37; race_unknown 45 (alzheimers 12); every race group NULL / NULL / NULL with populations 25,862 (white), 16,322 (black) and the rest kept | MATCH |
| 5 | Decision 3, exactly 20% (not masked) | `2017/..._c01_race-eth` Coffee All ADRD: All × All 20; White NH `[15, 60.5449, 47.2354]`; Black NH `[1, -5, -5]`; Hispanic 0 → race_unknown 4, share 0.200 | published: the rule is "above 20%" | (2017, 13069): white 15 / 60.5449 / 47.2354; black 1 / NULL / NULL; hispanic 0 / 0.0 / 0.0; race_unknown 4 | MATCH |
| 6 | Decision 1, dropped | Georgia `none` 2016 and 2021: Mood `[0, 0, 0]`, Psychotic `[0, 0, 0]`; 2021 Fulton sex, Mood: all three rows `[0, 0, 0]`. Every cell of these codes (and anxiety) in every response, payer and SES included, has count 0 in 2016-2023 (executed) | no row before 2022 | none. Probe: 21,120 rows dropped, 0 with a nonzero count, 0 with a nonzero rate | MATCH |
| 7 | Decision 1, kept rows | Georgia `none` 2022 and 2023: both `[0, 0, 0]`; 2024 Psychotic `[2, -5, -5]`; 2025 Mood `[1, -5, -5]`, Psychotic `[1, -5, -5]` | rows from 2022 | rows present from 2022; Georgia counts 0, 0, 0 / 2, 1 (psychotic), 0, 0, 0, 1 (mood) | MATCH |
| 8 | Ordinary, county | `2024/..._c01_race-eth` Fulton All ADRD: All 342 / 31.3627 / 30.6340; White NH 131 / 32.6700 / 23.9923; Black NH 197 / 42.1225 / 42.7535; Asian NH 4 / -5 / -5; Multiracial NH 7 / 20.4058 / 40.3735; Hispanic 3 / -5 / -5; Unknown ethnicity 0 | as published; race_unknown 342 - 342 = 0 | identical; asian and hispanic rates NULL; race_unknown 0 | MATCH |
| 9 | Sex rows and -5 | `2024/..._c01_sex` Fulton Frontotemporal: All 3, Male 1, Female 2, all `-5`; All ADRD Male `[153, 29.18, 32.6429]`, Female `[189, 33.38, 28.9713]` | counts kept, rates NULL | frontotemporal all 3, male 1, female 2, rates NULL; male 153 / 29.1800 / 32.6429; female 189 / 33.3842 / 28.9713 | MATCH |

Whole-topic proof (`dementia.claude_probe.py dementia_hospital_discharges`, output `dementia_hospital_discharges.claude_probe.json`):
- **Pre-decision rebuild**: `hosp.build_gold` with only the anxiety drop, no race mask. 422,400 rows; export matches `gold_sha_before.txt` in 20 of 20 files.
- **Decision 1**: 21,120 rows (3,520 a year, 2016-2021; 10,560 per code). 0 have a nonzero count, 0 a nonzero rate.
- **Mask**: integer-exact (5 × race_unknown > all, on cause `all`).
  - 78 county-years (28/19/6/7/1/2/4/1/2/8 for 2016-2025), 55 counties, Georgia 0.
  - Nine county-years sit at exactly 20% and stay unmasked (Coffee 2017 above; eight with 1 of 5 stays).
  - 57 place-years with no stays have no share and are not masked.
  - Residual race_unknown equals all minus the groups everywhere.
- **Expected cells NULLed**: AA 7,055, crude 11,586, count 12,222 (= 78 × 7 × causes served that year). These equal the manifest `masked_values`.
- **Expected vs gold**: 401,280 = 401,280 rows; only-expected 0; only-gold 0; cell mismatches 0 in tract_geoid, both rates, the count and the population.

4c sentinel year attribution: N/A (year comes only from the request `Times`).
4d aggregate rows: Georgia's row is OASIS's. County sums equal Georgia for all, male, female and race_unknown (0 differences). For race groups, see Fixes 1 and 2. The bounded screen holds on all 1,596 race groups.
4e dedup: N/A (no overlap years; c01 and c02 cause batches disjoint).
4f suppression: -5 (traces 5, 8, 9) and -2/-3 (trace 4's unknown cells) map to NULL. Codes are unchanged from the 2026-10-28 review, whose -3 and no-population traces sit in files the rebuild shows unchanged.

## Validation Cross-Read

`_validation.json`: passed, 22 pass / 0 fail / 0 warnings. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` (159 counties, 11 demographics) all pass. Contract `schema_hash` 3ae263aa58624bfb14e323ae5f7f606b607e51e86b6a7e61135629a88ef6773c (was ab4dc000...: `num_discharges` `required` true → false). Version stays 1.0.0 (unapproved).

§4b masking audit:

| Mask | Recorded | Documented | Enforced |
|---|---|---|---|
| No population (crude NULL where `num_population` 0) | `masked_values` per year, 440 ... 408, 5,078 in all (re-recorded for served rows after the drops) | crude `null_meaning` "(our mask, 5,078 rows)"; limitations | `no_rate_without_population` |
| Race mask (decision 3) | three entries: AA 7,055, crude 11,586, count 12,222, years 2016-2025, all equal to the independent probe; notes `unknown_race_mask`, `unknown_race_masked_place_years` | `null_meaning` on all three columns ("78 county-years"); `limitations`; `demographic` description | `race_groups_masked_where_race_mostly_unknown` and `counts_null_only_where_race_mostly_unknown` (both ways) |

Range guards: rates `rate_per_population` ≥ 0; count ≥ 0. PASS.

§15b coverage:
- `no_rows_of_october_2022_f02_codes_before_2022` and the per-year `full_grid_every_year` (38,720 / 42,240) enforce decision 1.
- The hierarchy checks use `skip_null_rows` and the race partition uses `skip_null`, which is right for a place-year mask.
- One loss: `counties_add_to_georgia` now tests 0 of 228 groups for each race group (Fix 2).

v1 parity: N/A (no v1 baseline for health).

## Cross-Era Consistency

- There is one coding era (ICD-10-CM from 2016) and three breakdown shapes. Only the F02 drop and the mask changed rows. Georgia's rows are never masked, and its all-ADRD series is unchanged: 3,839 / 3,971 / 3,842 / 3,848 / 3,457 / 3,501 / 3,746 / 3,770 / 4,057 / 4,484. Year-on-year ratios are 0.90-1.11, with no >10× jump and no one-year revert.
- Cross-year NULL sweep (executed): no FLAG and no INVESTIGATE. Max NULL share by year: AA 47.4%, crude 29.4%, count 11.1% (2016, the mask), population 9.1% (race_unknown).
- `num_discharges` is NULL only on the seven race groups, 1,746 rows each.
- Unknown share at Georgia: 11.20% (2016), 5.49, 1.93, 2.13, 1.21, 0.46, 1.58, 0.24, 0.44, 2.68% (2025). The masked county-years fall with it, 28 → 1, then rise to 8 in 2025 with Georgia's share.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | decoder requires every measure; all three kept |
| Era routing | PASS | race groups every year (`race_from` 2016 = first year); the helper's not-read note is checked empty |
| Filter logic logged and justified | PASS | decision-1 drop recorded as filtered with `F02_REASON`, proved 0 on the bronze-built frame before `finish_year` |
| Normalization map | PASS | identical to the verified map |
| `strict=False` casts | N/A | none |
| Dedup | PASS | documented no-op |
| Year extraction | PASS | request `Times` |
| §4b masks | PASS | two masks, recorded, documented, enforced |
| Mask order | PASS | pins and the no-population proof run before the mask; `served_facts` after, so "70% ... without a rate" (34,788 / 49,468) describes served rows |
| Served prose vs mask | MEDIUM | Fix 1 |
| Check coverage | LOW | Fix 2 |
| New-code prose | LOW | Fix 3 |

## Required Fixes

### Fix 1: "Counties add up to Georgia" and the USAGE pooling formula are now wrong for race groups
- **Severity**: MEDIUM
- **Issue**: The race mask NULLs race-group counts in 1-28 counties every year (2016-2025) but keeps their populations. So:
  - a race group's county rows no longer add up to Georgia's;
  - USAGE's `SUM(num_discharges) * 100000 / SUM(num_population)` over counties adds the masked counties' populations without their stays, so it runs low;
  - the `county_populations_add_to_georgia` description promises "so the pooled crude rate of all counties is Georgia's", which no longer holds for race groups.

  `limitations` still says "Counties add up to Georgia." flatly. This is the same defect as `hospital_discharges_by_cause` and `er_visits_by_cause`.
- **Evidence**:
  - Executed on gold, cause `all`: 2016 white, Georgia 2,421 vs counties 2,168 (-10.5%). The USAGE formula over all counties gives 39.78 against Georgia's crude 44.42 (-10.4%); over rows with both parts, 46.23.
  - 2017 Hispanic: 46 vs 41 (-10.9%); formula 3.97 vs 4.45. 2016 multiracial: 48 vs 43.
  - 218 of 1,596 race-group (year, demographic, cause) groups differ from Georgia. All, male, female and race_unknown still add exactly (0 differences).
  - Contract `limitations`: "...the race groups' populations add to all, as do male and female. ... Counties add up to Georgia."
  - USAGE: "for one cause, combine places or groups by adding the counts: SUM(num_discharges) * 100000 / SUM(num_population) is their crude rate (pooled_rates)".
- **Location**: transform.py `limitations_text` ("Counties add up to Georgia."); `USAGE`; the `discharge_rate_per_100k` description ("Combine places or groups as SUM(...)"); the `county_populations_add_to_georgia` and `counties_add_to_georgia` descriptions in `quality_checks()`; and the docstring's "counties add to Georgia".
- **Suggested fix**: use the wording the sibling fixes settle on.
  - "Counties add up to Georgia, except race groups, whose counts are NULL in the county-years the race mask covers."
  - In USAGE and the crude description, pool only over rows where `num_discharges` is not NULL, and say a race group pooled across counties then covers only the unmasked counties, so it is not Georgia's figure.
  - Drop "so the pooled crude rate of all counties is Georgia's", or limit it to all, male and female.

### Fix 2: counties_add_to_georgia no longer tests any race group; author the bounded form
- **Severity**: LOW
- **Issue**: `hosp.counties_add_check(..., skip_null=True)` leaves out a whole (year, demographic, cause) group when any county in it is NULL. Every year 2016-2025 has at least one masked county, so the check now covers no race group at all. A later defect in county race counts (a swapped FIPS, a mis-joined race cell) would pass every contract check. Shared with the sibling hospital topics.
- **Evidence**: Executed (DuckDB on gold), groups tested / total: `('asian', 0, 228), ('black', 0, 228), ('hispanic', 0, 228), ('multiracial', 0, 228), ('native_american', 0, 228), ('pacific_islander', 0, 228), ('white', 0, 228)`; all, male, female and race_unknown 228 of 228. Masked counties by year: `(2016, 28), (2017, 19), (2018, 6), (2019, 7), (2020, 1), (2021, 2), (2022, 4), (2023, 1), (2024, 2), (2025, 8)`. The bounded invariant 0 ≤ Georgia − Σ unmasked counties ≤ Σ over masked counties of (all − race_unknown), same year and cause, holds on every race group: `(1596, 0, 0, 218)` (groups, below 0, above the bound, differing).
- **Location**: `_hospital.counties_add_check` (the `skip_null` branch), or one more check in transform.py `quality_checks()`.
- **Suggested fix**: add the bounded check for race groups, as proposed for `hospital_discharges_by_cause`. It passes on current gold and keeps county race counts under test. One shared helper change fixes all the hospital topics.

### Fix 3: "no stay until 2023" is wrong for the two new F02 subcodes
- **Severity**: LOW
- **Issue**: `limitations` says the mood and psychotic disturbance codes "have no rows before 2022 ... and no stay until 2023". Read plainly, that says the first stays came in 2023. They didn't:
  - every place had 0 of both codes in 2022 and 2023;
  - psychotic disturbance first appears in 2024 (2 stays), mood disturbance in 2025 (1 stay).

  The domain CLAUDE.md gets this right ("stay 0 until 2025 and 2024 respectively"). The cause glosses ("so 0 before 2023") and the check `new_dementia_subcodes_zero_before_2023` are true but looser than the data.
- **Evidence**:
  - Raw bronze, every response of every breakdown: cells with a nonzero count are none in 2016-2023; Psychotic 82 cells in 2024; Mood 57 and Psychotic 57 in 2025 (executed).
  - Georgia `none`: 2023 Mood `[0, 0, 0]`, Psychotic `[0, 0, 0]`; 2024 Psychotic `[2, -5, -5]`; 2025 Mood `[1, -5, -5]`.
  - Gold county sums, demographic all: mood 2022-2025 = 0, 0, 0, 1; psychotic = 0, 0, 2, 1.
- **Location**: transform.py `limitations_text` ("and no stay until {NEW_SUBCODES_FROM}"), `CAUSE_GLOSS` (the two subcodes), `NEW_SUBCODES_FROM`.
- **Suggested fix**: say "no stay before 2024 (psychotic) or 2025 (mood): 2 and 1 stays statewide in their first year". Pin those first years, so a re-pull that moves them stops the run. Optionally tighten the check to the pinned years.

## Notes

- schema_hash 3ae263aa58624bfb14e323ae5f7f606b607e51e86b6a7e61135629a88ef6773c; validation 22 pass / 0 fail / 0 warnings; 401,280 rows, 10 years.
- The 2026-10-28 review's three wording fixes are in, and the prose still carries them: the vascular move from 2022, the Alzheimer's subtype caveat, and "race_unknown never has a rate".
- Decision 3 measures the share on cause `all` only, so a masked county-year can lose race rows of a cause whose own race is fully known. That is as decided. Several masked county-years rest on 1-4 stays (for example, 1 stay of unknown ethnicity out of 1). That is also as decided ("above 20%" with no minimum).
- In a year with one masked county (2020, 2023), its race counts equal Georgia minus the other counties. This is a quality mask, not disclosure control: OASIS publishes those counts. It is not a finding.
- `pooled_rates` on a per-100,000 rate is computed unscaled by MCP today. That is the known platform item `fix-weighted-rate-scale` (domain CLAUDE.md: no OASIS rate topic is served before it), not a topic fix. Codex's Fix 1 is that item.
- Probe peak memory 0.64 GB, 29 s. Scratch files are under `data/_scratch/health/decisions/reviews/`: `dementia.claude_probe.py`, `dementia.claude_checks.py`, `dementia.claude_raw_trace.py`, `dementia_hospital_discharges.claude_probe.{json,log}`, `dementia_hospital_discharges.claude_checks.log` and the shadow export `dementia_hospital_discharges.claude_shadow_predecision/`. The transform was not re-run.
