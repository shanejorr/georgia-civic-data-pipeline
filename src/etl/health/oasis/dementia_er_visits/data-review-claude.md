# Data Review: dementia_er_visits

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Both decisions landed exactly as stated and nothing else moved:
- **Pre-decision rebuild**: the current code, run without the decisions, rebuilds the pre-decision gold byte for byte (18 of 18 files match `gold_sha_before.txt`).
- **Decision 1**, applied independently: 31,680 rows of `dementia_with_anxiety`, `dementia_with_mood_disturbance` and `dementia_with_psychotic_disturbance` in 2016-2021, every one with 0 visits and no rate.
- **Decision 3**, applied as an integer-exact mask: 124 county-years in 53 counties, never Georgia.
- **Result**: the decisions applied to the rebuild reproduce current gold cell for cell (0 mismatches, 0 one-sided rows over 364,320 rows). Current gold also matches `gold_sha_after_decisions.txt` (18 of 18), so today's re-run changed no byte.
- **2025**: still held back and recorded as filtered, with Georgia at 3,070 visits as pinned.

This topic shares both sibling problems:
- **MEDIUM**: the served prose still says counties add up to Georgia, and USAGE gives a pooling formula that runs up to 15% low for race groups.
- **LOW**: `counties_add_to_georgia` now tests no race group in any year. A bounded form holds and could be enforced.

The new F02 sentence is accurate here. Georgia's first visits are in 2022 (anxiety) and 2023 (mood and psychotic), and the prose computes them from gold. v1 parity: N/A (no v1 baseline for health).

## Manifest Verification

Preconditions:
- Transform mtime 2026-10-30T03:31:41Z; manifest generated 04:20:28.84Z; validation 04:20:29.10Z: FRESH.
- Every helper predates the run.
- Validation passed: 22 pass, 0 fail, 0 warnings.
- No `read_loss` section.

| Column | Entries | Bronze values seen | Unmapped | Status |
|--------|--------:|-------------------:|---------:|--------|
| cause | 25 | 25 | 0 | PASS: 25 `gold_values_produced` = 25-value contract enum |
| demographic | 12 | 12 | 0 | PASS: 11 produced = 11-value enum |

The maps are the ones the 2026-10-28 review verified entry by entry against OASIS's definitions page (DefADRDER.html, the ICD-10-CM table). The reading code is unchanged: the pre-decision rebuild with current code is byte-identical to the baseline.

**cause** (all 25):
- All ADRD Causes → all.
- Creutzfeldt-Jakob Disease → creutzfeldt_jakob_disease (OASIS: A81, glossed).
- Vascular Dementia → vascular_dementia (F01).
- Dementia in Other Diseases → dementia_in_other_diseases (F02), with its five subtypes:
  - Anxiety (F02.84 and severity codes);
  - Behavioral Disturbance;
  - Mood (F02.83, ...);
  - Psychotic (F02.82, ...);
  - Without Behavioral Disturbance.
- Unspecified Dementia → unspecified_dementia (F03).
- Huntington's Disease → huntingtons_disease (G10).
- Parkinson's Disease Only → parkinsons_disease_only (G20).
- Alzheimer's Disease → alzheimers_disease (G30), with G30.0, G30.1, G30.8 and G30.9.
- Other Degenerative Diseases → other_degenerative_nervous_system_diseases (G31), with G31.09, G31.1, G31.2 ("due to" aliased), G31.8, G31.83, G31.85 and G31.9.

All correct.

**demographic** (all 12): All Races / All Sexes → all; Hispanic → hispanic; the six race × Not Hispanic pairs → white, black, asian, native_american, pacific_islander, multiracial; Race Unknown → race_unknown (computed); Male / Female. All correct.

2e Asian/PI: PASS, split convention (race buckets present include `pacific_islander`; `asian_pacific_islander` rows 0).
2f mutual exclusivity: PASS (single convention).

### Row-count reconciliation

| Years | Bronze decoded/yr | Filtered explicit/yr | Derived race_unknown/yr | Gold/yr |
|---|---:|---:|---:|---:|
| 2016-2021 | 216,545 | 181,825 (was 176,545) | 4,000 | 38,720 = 160 × 11 × 22 |
| 2022-2024 | 216,545 | 176,545 (unchanged) | 4,000 | 44,000 = 160 × 11 × 25 |
| 2025 | 216,545 | 216,545 (held back) | 0 | 0 |

- Gold 364,320 (was 396,000; -31,680). This equals the manifest `total_gold` and the parquet rows read.
- `filtered_explicit_by_reason`:
  - held back 216,545;
  - decision 1 (`code_added_october_2022`) 31,680 = 3 codes × 6 years × 1,760;
  - summary rows 652,905;
  - non-platform race cells 864,000;
  - duplicate all rows 72,000.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography | county_fips (NULL on the state row) | MAPPED |
| request `Times` | year | MAPPED (2025 held back) |
| Cause (ADRD Causes) | cause | MAPPED |
| Race × Ethnicity, Sex | demographic | MAPPED |
| Emergency Room Visits | num_er_visits | MAPPED (now nullable: race mask) |
| Emergency Room Visit Rate | er_visit_rate_per_100k | MAPPED |
| Age-Adjusted Emergency Room Visit Rate | age_adjusted_er_visit_rate_per_100k (key metric) | MAPPED |
| dtt_population Population | num_population | MAPPED (never masked: 0 cell mismatches) |
| Payor, SES Vulnerability | - | CORRECTLY EXCLUDED |
| - | tract_geoid | always NULL |

Contract prose fidelity:
- Contract diff against the pre-decision commit (`912a588b~1`) holds the decision sentences, the three race-mask `null_meaning` clauses, the decision-1 `value_coverage` (three codes `first_year` 2022), the wrapped or replaced quality checks, and the expected data-derived counts (-2 rows 89,986 → 82,561; no-population mask 5,171 → 4,727). The "highest" sentence is unchanged (5,253.2, Washington, asian, 2023, no tie).
- Data Talk cut (executed): 498 characters. It ends "Race-group rates run low (some lack ethnicity; NULL above 20%).", so the mask is inside the cut.
- The F02 sentence "Georgia's first visits come in 2022-2023" is true: anxiety 1 visit in 2022, mood 2 and psychotic 7 in 2023.
- The only contradiction is "Counties add up to Georgia." together with the USAGE formula (Fix 1).

## Value-Level Spot Checks

All bronze values come from my own raw reader (`dementia.claude_raw_trace.py`, `python3 -I`; `[count, crude, age-adjusted]`, `null` = 0).

| # | Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|---|
| 1 | Global max key metric | `2023/..._c01_race-eth` Washington / Asian / All ADRD / NH `[7, 7291.666666666667, 5253.187029299999]` | as published | (2023, 13303, asian, all): 7 / 7291.6667 / 5253.1870, pop 96 (7 / 96 × 100,000 = 7,291.67) | MATCH |
| 2 | Georgia totals (max count) | `2016/..._c01_none` Georgia All ADRD `[3463, 33.5606, 36.1043535]`; `2024` `[4141, 36.9593, 31.6997518]` | as published | 3,463 / 33.560637 / 36.104354 (pop 10,318,636); 4,141 / 36.959328 / 31.699752 (pop 11,204,208) | MATCH |
| 3 | Decision 3, masked (county max share) | `2016/..._c01_race-eth` Hall All ADRD: All × All 79; Hispanic 0; White NH 5; Black NH `[1, -5, -5]`; rest 0 → race_unknown 73, share 0.924 | race groups NULL on every cause; all, sex, race_unknown, population kept | (2016, 13139): all 79; male 27, female 52; race_unknown 73; all seven race groups NULL / NULL / NULL, populations kept (white 119,460, hispanic 52,785, ...) | MATCH |
| 4 | Decision 3, exactly 20% (not masked) | `2022/..._c01_race-eth` Haralson All ADRD: All × All 15; Hispanic `[1, -5, -5]`; White NH `[11, 39.3335, 31.6673]` → race_unknown 3, share 0.200 | published | (2022, 13143): white 11 / 39.3335 / 31.6673; hispanic 1 / NULL / NULL; race_unknown 3 | MATCH |
| 5 | Decision 1, dropped | Georgia `none` 2016 and 2021: Anxiety, Mood, Psychotic all `[0, 0, 0]`. Raw scan of all 6 responses a year (payer and SES included): 0 cells with a nonzero count for the three codes in 2016-2021 | no row before 2022 | none. Probe: 31,680 rows dropped, 0 with a nonzero count, 0 with a nonzero rate | MATCH |
| 6 | Decision 1, kept rows | Georgia `none` 2022: Anxiety `[1, -5, -5]`, Mood `[0, 0, 0]`, Psychotic `[0, 0, 0]`; 2023: Anxiety `[2, -5, -5]`, Mood `[2, -5, -5]`, Psychotic `[7, 0.06327, 0.05401]` | rows from 2022 | 2022: 1 / NULL / NULL, 0 / 0.0 / 0.0, 0 / 0.0 / 0.0; 2023: 2, 2, 7 / 0.06327 / 0.054011 | MATCH |
| 7 | Held-back year | `2025/..._c01_none` Georgia All ADRD `[3070, 27.1615, 22.4708]`, Unspecified Dementia `[1541, ...]` | no 2025 rows; pinned 3,070 / 1,541 | gold years 2016-2024; manifest `years_held_back` 3,070 / 1,541 | MATCH |
| 8 | Ordinary, c02 batch and sex | `2024/..._c02_race-eth` Cobb Alzheimer's Unspecified: All `[51, 6.4649, 5.9385]`, Black NH `[15, 7.0425, 10.2159]`; `2024/..._c01_sex` Cobb All ADRD: Male `[118, 30.9555, 31.6827]`, Female `[128, 31.3966, 26.0124]` | as published | identical (pops 788,879 / 212,994 / 381,192 / 407,687) | MATCH |
| 9 | Houston 2017 multiracial (pinned caveat) | `2017/..._c01_race-eth` Houston: All 56; Multiracial NH `[34, 611.6208, 2452.5839226]`; Unknown ethnicity 0 | published (share 0%, not masked) | multiracial 34 / 611.6208 / 2452.5839, pop 5,559; black 4 / NULL / NULL | MATCH |

Whole-topic proof (`dementia.claude_probe.py dementia_er_visits`, output `dementia_er_visits.claude_probe.json`):
- **Pre-decision rebuild**: `hosp.build_gold` with no drop and no race mask, 2016-2024. 396,000 rows; export matches `gold_sha_before.txt` in 18 of 18 files.
- **Decision 1**: 31,680 rows (5,280 a year, 2016-2021; 10,560 per code). 0 have a nonzero count, 0 a nonzero rate.
- **Mask**: integer-exact (5 × race_unknown > all, on cause `all`).
  - 124 county-years (37/20/15/10/10/7/13/6/6 for 2016-2024), 53 counties, Georgia 0.
  - Five county-years sit at exactly 20% and stay unmasked (Haralson 2022 above).
  - 60 place-years with no visits are not masked.
  - The residual race_unknown is exact.
- **Expected cells NULLed**: AA 11,419, crude 18,679, count 19,621 (= 2,803 rows per race group × 7). These equal the manifest `masked_values`.
- **Expected vs gold**: 364,320 = 364,320; only-expected 0; only-gold 0; cell mismatches 0 in every column.

4c sentinel year attribution: N/A.
4d aggregate rows: county sums equal Georgia for all, male, female and race_unknown (0 differences). For race groups, see Fixes 1 and 2. The bounded screen holds on all 1,449 race groups.
4e dedup: N/A.
4f suppression: -5 (traces 3, 4, 8) and -2/-3 map to NULL. Codes are unchanged from the 2026-10-28 review.

## Validation Cross-Read

`_validation.json`: passed, 22 pass / 0 fail / 0 warnings. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` (159 counties, 11 demographics) all pass. Contract `schema_hash` bd952b6fc9f1b5687bebe348fd21744ee82ce1df072e36b496cd6bd3dca4bcf7 (was a5bd733d...: `num_er_visits` `required` true → false). Version 1.0.0 (unapproved).

§4b masking audit:

| Mask | Recorded | Documented | Enforced |
|---|---|---|---|
| No population (crude NULL where `num_population` 0) | `masked_values` per year 2016-2024, 4,727 in all (re-recorded for served rows after the drop) | crude `null_meaning` "(our mask, 4,727 rows)" | `no_rate_without_population` |
| Race mask (decision 3) | AA 11,419, crude 18,679, count 19,621, years 2016-2024, all equal to the independent probe; notes `unknown_race_mask`, `unknown_race_masked_place_years` | `null_meaning` on all three columns ("124 county-years"); `limitations`; `demographic` description | `race_groups_masked_where_race_mostly_unknown` and `counts_null_only_where_race_mostly_unknown` |

§15b coverage:
- `no_rows_of_october_2022_f02_codes_before_2022` replaces the old zero-visit check.
- The nesting checks count the subtypes present per year (`present_count_sql`).
- `full_grid_every_year` pins 38,720 / 44,000 rows per year.
- One loss: `counties_add_to_georgia` now tests 0 of 207 groups for each race group (Fix 2).

v1 parity: N/A (no v1 baseline for health).

## Cross-Era Consistency

- One coding era (ICD-10-CM). Georgia is never masked, and its all-ADRD series is unchanged: 3,463 / 3,297 / 3,385 / 3,618 / 3,033 / 3,330 / 3,808 / 4,136 / 4,141. Year-on-year ratios are 0.84-1.14, with no >10× jump and no one-year revert.
- Cross-year NULL sweep: no FLAG and no INVESTIGATE. Max NULL share: AA 47.9%, crude 31.1%, count 14.7% (2016), population 9.1%.
- `num_er_visits` is NULL only on the seven race groups, 2,803 rows each.
- Unknown share at Georgia: 13.60% (2016), 6.82, 5.05, 2.71, 3.36, 1.98, 3.18, 0.77, 0.82% (2024). Masked county-years follow it: 37 → 6, with a bump to 13 in 2022.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | decoder requires every measure |
| Era routing | PASS | race groups every year; the not-read note is checked empty |
| Filter logic logged and justified | PASS | decision 1 recorded with `F02_REASON`, proved 0 before `finish_year`; 2025 recorded with `HELD_BACK_REASON` and pinned |
| Normalization map | PASS | unchanged |
| `strict=False` casts | N/A | none |
| Dedup | PASS | documented no-op |
| Year extraction | PASS | request `Times` |
| §4b masks | PASS | two masks, recorded, documented, enforced |
| Mask order | PASS | pins (Houston's multiracial included) and the no-population proof run before the mask; `served_facts` after |
| Served prose vs mask | MEDIUM | Fix 1 |
| Check coverage | LOW | Fix 2 |

## Required Fixes

### Fix 1: "Counties add up to Georgia" and the USAGE pooling formula are now wrong for race groups
- **Severity**: MEDIUM
- **Issue**: The race mask NULLs race-group counts in 6-37 counties every year (2016-2024) but keeps their populations. So:
  - a race group's county rows no longer add up to Georgia's;
  - USAGE's `SUM(num_er_visits) * 100000 / SUM(num_population)` over counties adds the masked counties' populations without their visits, so it runs low;
  - the `county_populations_add_to_georgia` description promises "so the pooled crude rate of all counties is Georgia's", which no longer holds for race groups.

  `limitations` still says "Counties add up to Georgia." flatly. This is the same defect as `er_visits_by_cause` and `hospital_discharges_by_cause`.
- **Evidence**:
  - Executed on gold, cause `all`: 2016 white, Georgia 1,886 vs counties 1,669 (-11.5%). The USAGE formula over all counties gives 30.62 against Georgia's crude 34.60 (-11.5%); over rows with both parts, 37.87.
  - 2016 black: 981 vs 875; formula 27.68 vs 31.03. 2017 asian: 13 vs 11 (-15.4%).
  - 187 of 1,449 race-group (year, demographic, cause) groups differ from Georgia. All, male, female and race_unknown add exactly.
  - `limitations`: "...the race groups' populations add to all, as do male and female. OASIS marks no year provisional. Counties add up to Georgia."
  - USAGE: "for one cause, combine places or groups by adding the counts: SUM(num_er_visits) * 100000 / SUM(num_population) is their crude rate (pooled_rates)".
- **Location**: transform.py `limitations_text` ("Counties add up to Georgia."), `USAGE`, the `er_visit_rate_per_100k` description ("Combine places or groups as SUM(...)"), and the `county_populations_add_to_georgia` and `counties_add_to_georgia` descriptions in `quality_checks()`.
- **Suggested fix**: use the wording the sibling fixes settle on.
  - "Counties add up to Georgia, except race groups, whose counts are NULL in the county-years the race mask covers."
  - Pool only over rows where `num_er_visits` is not NULL, and say a race group pooled across counties then covers only the unmasked counties.
  - Drop "so the pooled crude rate of all counties is Georgia's", or limit it to all, male and female.

### Fix 2: counties_add_to_georgia no longer tests any race group; author the bounded form
- **Severity**: LOW
- **Issue**: `hosp.counties_add_check(..., skip_null=True)` leaves out a whole (year, demographic, cause) group when any county is NULL. Every year 2016-2024 has 6 or more masked counties, so the check now covers no race group. A later defect in county race counts would pass every contract check. Shared with the sibling hospital topics.
- **Evidence**: Executed (DuckDB on gold), groups tested / total: `('asian', 0, 207), ('black', 0, 207), ('hispanic', 0, 207), ('multiracial', 0, 207), ('native_american', 0, 207), ('pacific_islander', 0, 207), ('white', 0, 207)`; all, male, female and race_unknown 207 of 207. The bounded invariant 0 ≤ Georgia − Σ unmasked counties ≤ Σ over masked counties of (all − race_unknown), same year and cause, holds on every race group: `(1449, 0, 0, 187)`.
- **Location**: `_hospital.counties_add_check` (the `skip_null` branch), or one more check in transform.py `quality_checks()`.
- **Suggested fix**: add the bounded check for race groups. One shared helper change covers all the hospital topics.

## Notes

- schema_hash bd952b6fc9f1b5687bebe348fd21744ee82ce1df072e36b496cd6bd3dca4bcf7; validation 22 pass / 0 fail / 0 warnings; 364,320 rows, 2016-2024.
- The 2026-10-28 review's three fixes are in and still served: the vascular break, Houston 2017, and the -3 wording (41 rows, 29 with no visits).
- The transform docstring's "Memory" paragraph still says "gold (396,000 rows)". It is now 364,320. This is a code comment and is not served.
- Several masked county-years rest on 1-8 visits (for example county 13039 in 2020: all 8 visits of unknown ethnicity). That is as decided ("above 20%" with no minimum).
- 2025 bronze shows the F-code drop behind the hold-back. Mood and anxiety, which have nonzero cells in 2023-2024, have none in 2025. This is consistent with the pinned fall, and not a gold matter.
- `pooled_rates` on a per-100,000 rate is computed unscaled by MCP today: the known platform item `fix-weighted-rate-scale`, not a topic fix.
- Probe peak memory 0.60 GB, 27 s. Scratch files are under `data/_scratch/health/decisions/reviews/`: `dementia.claude_probe.py`, `dementia.claude_checks.py`, `dementia.claude_raw_trace.py`, `dementia_er_visits.claude_probe.{json,log}`, `dementia_er_visits.claude_checks.log` and the shadow export `dementia_er_visits.claude_shadow_predecision/`. The transform was not re-run.
