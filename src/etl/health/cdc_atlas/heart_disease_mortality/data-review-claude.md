# Data Review: heart_disease_mortality

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

PASS. I ran my own reconciliation of all 23,040 bronze cells (7 CDC window CSVs, my own reader and race/sex map, not `_atlas`) against all 23,040 gold rows, joined on (year, county_fips, demographic, sex). It found 0 unmatched rows, 0 value mismatches and 0 differences in suppression: every `~ Insufficient Data` cell is NULL in gold (1,243 / 1,233 / 1,225 / 1,211 / 2,134 / 2,100 / 2,095 by year), and every published rate is carried exactly. v1 parity: N/A (non-education topic, no v1 baseline entry). Two things matter most. The race mapping (Hispanic of any race plus non-Hispanic groups, bridged `asian_pacific_islander` through 2020, single-race groups from 2021, never both in one year) is supported by CDC's own labels. The window-END-year convention is verified file by file: bronze `year` = start + 1 = CDC's center year, and gold `year` = end year.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| demographic | 10 (6 bridged-race + 8 single-race labels, 4 shared) | 10 | 0 | PASS |
| sex | 3 | 3 | 0 | PASS |

`gold_values_produced` equals the contract enum for both columns: demographic {all, white, black, hispanic, asian, pacific_islander, asian_pacific_islander, native_american, multiracial}; sex {all, male, female}. Every value the structure doc lists for `stratification1`/`stratification2` in both eras appears in `bronze_values_seen` (2a PASS).

**demographic: full map review (2b)**

| Bronze `stratification2` | Gold | Correct? |
|---|---|---|
| Overall | all | YES: every race, Hispanic included |
| White | white | YES: non-Hispanic white. CDC's 2022-2024 atlas maps say "White (Non-Hispanic) Adults Aged 35 Years and Older"; PCD 2024 (23_0339) takes "non-Hispanic Black adults and non-Hispanic White adults" for 2018-2020 from the Atlas. The canonical vocabulary has no `white_non_hispanic` variant, and the health convention is non-Hispanic `white` |
| Black | black | YES: "Black (Non-Hispanic)" on CDC's atlas maps, same evidence as White |
| Hispanic | hispanic | YES: Hispanic of any race |
| American Indian and Alaskan Native (bridged era) | native_american | YES: the trends dataset from the same CDC division (bronze `heart_stroke_trends` metadata) lists "non-Hispanic American Indian/Alaska Native" |
| American Indian or Alaska Native (single-race era) | native_american | YES |
| Asian and Pacific Islander (bridged era) | asian_pacific_islander | YES: an explicit combined label, never mapped to `asian` (§5b) |
| Asian (single-race era) | asian | YES: Native Hawaiian or Other Pacific Islander is a separate label in the same files, so this "Asian" is Asian only |
| Native Hawaiian or Other Pacific Islander | pacific_islander | YES |
| More than one race | multiracial | YES |

The non-Hispanic reading of AIAN, Asian, NHPI and multiracial in the single-race window files is inferred from the atlas convention: Hispanic is its own group, and the trends file and the atlas maps say non-Hispanic. The window files say nothing on this, and the contract discloses that ("the window files do not say so"). Low risk.

**sex: full map review**

| Bronze `stratification1` | Gold | Correct? |
|---|---|---|
| Overall | all | YES: both sexes |
| Male | male | YES |
| Female | female | YES |

**2e Asian/PI conflation: PASS, split convention plus an explicit combined label.** I ran the step-2e script on the latest year (2024): `Race buckets present: ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'white']` -> `SPLIT: separate pacific_islander bucket -> bare Asian is Asian-only`. Years 2017-2020 map the explicit bronze label "Asian and Pacific Islander" to `asian_pacific_islander`. The math test does not apply because no counts are published.

**2f Mutual exclusivity: PASS, one convention per year.** `years with both conventions: 0`. 2017-2020 carry {all, asian_pacific_islander, black, hispanic, native_american, white}; 2021, 2023 and 2024 carry {all, asian, black, hispanic, multiracial, native_american, pacific_islander, white}. The contract check `race_groups_follow_each_years_convention` enforces this.

**Row-count reconciliation (3a/3b)**

| Year (window) | Era | Bronze | Filtered | Gold | Expansion |
|---|---|---|---|---|---|
| 2017 (2015-2017) | bridged_race | 2,880 | 0 | 2,880 | 1.0 |
| 2018 (2016-2018) | bridged_race | 2,880 | 0 | 2,880 | 1.0 |
| 2019 (2017-2019) | bridged_race | 2,880 | 0 | 2,880 | 1.0 |
| 2020 (2018-2020) | bridged_race | 2,880 | 0 | 2,880 | 1.0 |
| 2021 (2019-2021) | single_race | 3,840 | 0 | 3,840 | 1.0 |
| 2023 (2021-2023) | single_race | 3,840 | 0 | 3,840 | 1.0 |
| 2024 (2022-2024) | single_race | 3,840 | 0 | 3,840 | 1.0 |

2,880 = 160 locations x 3 sexes x 6 groups; 3,840 = 160 x 3 x 8, as the structure doc states. The parquet totals read back are states 144 + counties 22,896 = 23,040, equal to the manifest's `total_gold` of 23,040. All seven expected windows are present. No 2022 exists because CDC published no 2020-2022 window. Bronze rows outside Georgia: 0.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| year (center year) | year (window END year) | MAPPED: transformed by the window pin; bronze `year` checked = start + 1 in every file |
| locationid | county_fips (NULL on the state row) | MAPPED |
| stratification2 | demographic | MAPPED |
| stratification1 | sex | MAPPED |
| data_value | age_adjusted_death_rate_per_100k | MAPPED |
| data_value_footnote_symbol / data_value_footnote | (NULL metric + null_meaning) | CORRECTLY EXCLUDED: `~` / `Insufficient Data` exactly where data_value is empty (0 exceptions, below) |
| locationdesc | (counties dimension) | CORRECTLY EXCLUDED: names checked against the dimension |
| geographiclevel | (detail_level -> file split) | CORRECTLY EXCLUDED |
| data_value_type | (contract prose) | CORRECTLY EXCLUDED: pinned per level (state unsmoothed, county smoothed) |
| locationabbr, datasource, class, topic, topicid, data_value_unit, stratificationcategory1/2 | none | CORRECTLY EXCLUDED: constants, checked |
| y_lat, x_lon, geocoded_column (2015-2017), georeference (2019-2021) | none | CORRECTLY EXCLUDED: centroids |
| none | tract_geoid | Always NULL, by design (health key shape) |

Every gold column traces to bronze; nothing is fabricated. The structure doc proposed `deaths_per_100k` and a center-year `year`. Gold uses `age_adjusted_death_rate_per_100k` (the `cancer_mortality` name) and the end year (the health domain's pooled-window convention). Both are documented design decisions, not drift.

**Contract prose fidelity.** I found no contract claim that the bronze data refutes. The structure doc's ETL section states "AIAN and NHPI are suppressed for every county and the state in every window: all-null groups", but bronze contradicts the doc, not the contract:
- `heart_disease_2015_2017_mfvi-hkb9.csv` line 2045: `"2016","GA","Georgia","State",...,"105.9",...,"Sex","Overall","Race/Ethnicity","American Indian and Alaskan Native","T2","13",...`
- line 57: `"2016","GA","Rabun County",...,"391.4",...,"Overall","Race/Ethnicity","American Indian and Alaskan Native","T2","13241",...`
- `heart_disease_2022_2024_mri7-5jtw.csv` line 3836: `"2023","GA","Georgia","State",...,"288.3",...,"Overall","Race/Ethnicity","Native Hawaiian or Other Pacific Islander","T2","13",...`

The contract's "American Indian/Alaska Native 0-1 [counties]; Native Hawaiian/Pacific Islander rates are published for Georgia only (some years), never for a county" matches the data: Rabun is the only AIAN county, in 2017, 2018 and 2021; Georgia has AIAN rates every year and NHPI rates in 2021, 2023 and 2024. The doc's per-window coverage counts for the windows it profiles (AIAN 0/0/0 in 2018-2020 and 2022-2024) are correct; only its blanket sentence is wrong (see Notes). The year range, suppression scheme, rate scale (per 100,000, no percentages), demographic convention and every `not_in_gold` claim agree with the structure doc.

## Value-Level Spot Checks

All gold values below come from the year-partitioned gold parquet. The full-table reconciliation (0 mismatches out of 23,040) backs every trace.

**4a Extreme rows (the per-year max and min from the manifest; global max and min first)**

| Trace | Bronze (file:line, value) | Expected | Gold | Verdict |
|---|---|---|---|---|
| GLOBAL MAX: 2021, Clinch 13065, black, male | `heart_disease_2019_2021_55yu-xksw.csv`:1146 `"2020","GA","Clinch County","County",...,"1813.6",...,"Age-adjusted, Spatially Smoothed, 3-year Average Rate",,,"Sex","Male","Race/Ethnicity","Black","T2","13065"` | center 2020 -> year 2021; 1813.6 | 1813.6 | MATCH (extreme-but-conceivable small-county smoothed rate, preserved; noted in the transform docstring) |
| GLOBAL MIN: 2024, Cobb 13067, multiracial, female | `heart_disease_2022_2024_mri7-5jtw.csv`:3691 `"2023","GA","Cobb County",...,"3.3",...,"Sex","Female","Race/Ethnicity","More than one race","T2","13067"` | center 2023 -> 2024; 3.3 | 3.3 | MATCH (the low multiracial rates are disclosed in limitations) |
| 2017 max: Polk 13233, black, male | `heart_disease_2015_2017_mfvi-hkb9.csv`:2001 `"2016","GA","Polk County",...,"1035",...,"Male",...,"Black","T2","13233"` | 1035.0 | 1035.0 | MATCH |
| 2017 min: Coweta 13077, API, female | same file:2175 `"2016","GA","Coweta County",...,"34.9",...,"Female",...,"Asian and Pacific Islander","T2","13077"` (Overall 180.9 at :202, Male 375.1 at :2859) | asian_pacific_islander; 34.9 | 34.9 | MATCH (mapped to the combined bucket, not asian) |
| 2020 max: Clinch 13065, black, male | `heart_disease_2018_2020_jiwm-ppbh.csv`:1146 `"2019","GA","Clinch County",...,"1507.2",...,"Male",...,"Black","T2","13065"` | center 2019 -> 2020; 1507.2 | 1507.2 | MATCH |
| 2024 max: Franklin 13119, black, male | `heart_disease_2022_2024_mri7-5jtw.csv`:1173 `"2023","GA","Franklin County",...,"1551.3",...,"Male",...,"Black","T2","13119"` (Overall 778.1 :1014, Female 317.3 :1332) | 1551.3 / 778.1 / 317.3 | 1551.3 / 778.1 / 317.3 | MATCH |
| Other per-year extremes (2018 Clinch 1016.8 / Gordon 13129 hispanic female 47.1; 2019 Bacon 883.8 / Gordon hispanic female 31.9; 2020 min Habersham hispanic male 24.6; 2021 min Cobb multiracial male 15.5; 2023 Franklin 1581.9 / DeKalb multiracial female 13.6) | covered by the full-table join | equal | equal | MATCH |

**4b Ordinary traces, one entity per era**

| Era | Trace | Bronze | Gold | Verdict |
|---|---|---|---|---|
| bridged (2018-2020) | Fulton 13121, all/all | `jiwm-ppbh.csv`:61 `"2019","GA","Fulton County",...,"269.1",...,"Overall",...,"Overall","T2","13121"` | year 2020, county_fips 13121, tract_geoid NULL, all, all, 269.1 | MATCH |
| bridged (2018-2020) | Fulton 13121, API x all/male/female | :1969 `"130"` Overall; :2128 `"153.6"` Male; :2287 `"108"` Female, all "Asian and Pacific Islander" | asian_pacific_islander all 130.0 / male 153.6 / female 108.0 | MATCH |
| single-race (2022-2024) | Fulton 13121, female x black/asian/hispanic | `mri7-5jtw.csv`:1333 `"263.4"` Black; :2764 `"107.2"` Asian; :1810 `"87.2"` Hispanic | 2024 black female 263.4; asian female 107.2; hispanic female 87.2 | MATCH |
| single-race (2019-2021), state row | Georgia, all/all | `55yu-xksw.csv`:3818 `"2020","GA","Georgia","State",...,"357.2",...,"Age-adjusted, 3-year Average Rate",...,"Overall",...,"Overall","T2","13"` | year 2021, county_fips NULL, all, all, 357.2 | MATCH (geography nulled, unsmoothed state rate) |
| single-race (2022-2024), state row | Georgia multiracial female | `mri7-5jtw.csv`:3841 `"29.2"` (Overall 40.6 :3839, Male 54.9 :3840) | 2024 NULL-county multiracial female 29.2 (all 40.6, male 54.9) | MATCH (40.6 is the figure quoted in limitations) |

**4c Sentinel year attribution (Risk 3): PASS.** Gold `year` comes from the pinned window, not from the bronze string. Every pin is checked against its dataset title, and my reconciliation asserted `year == start + 1` (CDC's center year) in each file before setting gold year = end. For example, the file `heart_disease_2022_2024_*` has `year` "2023" on every row and lands in gold `year=2024`. transform.py has no year-string parsing; its year literals are in the docstring only.

**4d Aggregate rows (Risk 4): N/A for derivation, feasibility screen run.** The Georgia rows are CDC's own unsmoothed rates; none is derived. Screens:
- The Georgia all-race rate lies inside its race groups' range for every year x sex: `state all-race outside race range: 0`.
- Georgia vs the published county range for the same year x group x sex: `Georgia outside county range (n>=5 counties): 0`; 6 cells at n <= 4. Three are AIAN, where Rabun is the only county (Georgia 105.9 / 85.0 / 77.1 vs Rabun 391.4 / 514.2 / 397.6). Three are multiracial with 4 counties (Georgia 39.8 vs 49.7-145.7). Both are expected: counties are published only where deaths suffice, and they are smoothed, so the published set is selected upward. No provable violation; the contract already says multiracial rates are not comparable.
- Sex bracketing: 103 of 3,738 cells with all three sexes have the both-sexes rate outside the male-female range, exactly the docstring's figure. Only 1 of the 103 is a state (unsmoothed) row: Georgia AIAN 2017, all 105.9 vs female 106.7 and male 109.3. The source publishes exactly this (`mfvi-hkb9.csv` lines 2045 / 140 / 2797). Direct age-standardization does not bracket when the male-female ordering flips across age groups, and the contract says the both-sexes rate is not their average.

**4e Dedup tie-break (Risk 5): N/A.** No overlap years: each window is one gold year. `grain_uniqueness` passes, and the collision guard plus the per-file uniqueness check make the dedup a documented no-op.

**4f Suppression semantics: PASS.**
- `mfvi-hkb9.csv`:465 `"2016","GA","Rabun County",...,,"per 100,000 population",...,"~","Insufficient Data","Sex","Female","Race/Ethnicity","American Indian and Alaskan Native","T2","13241"` -> gold 2017 / 13241 / native_american / female = NULL.
- `mri7-5jtw.csv`:3837 (Georgia NHPI Male, `~` / `Insufficient Data`) -> gold 2024 / NULL / pacific_islander / male = NULL.
- Across all bronze: `any fn=~ with value: 0`, `any value null w/o fn: 0`, `zeros in bronze: 0`. The bronze suppressed-cell counts per year equal the gold NULL counts per year exactly.

## Validation Cross-Read

- `_validation.json` (2026-10-28T13:24:26Z): `passed: true`, 22 pass, 0 fail, 0 warning. `contract_parquet_schema` (14 files), `contract_quality_sql` (12 checks), `grain_uniqueness`, `foreign_keys` (159 counties, 9 demographics, no tract keys), `geography_nulling` (counties and states) and `null_rate_spikes` all pass. No warnings to explain.
- Freshness: transform.py mtime 13:22:32Z < manifest 13:23:23Z < validation 13:24:26Z. `_atlas.py` was modified at 13:23:20Z, but its `.pyc` was compiled at 13:23:22Z, before gold was written at 13:23:23Z, so the run used the current helper. `scripts/check_bronze_freshness.py`: `PASS: all 14 bronze file checksums match; no unanalyzed files`. read_loss: 0 events.
- schema_hash: `062c7ddac7ac4ea43dc3bd32cb435f4fc128677f7985bf436a1e35224ae72d9e` (version 1.0.0).
- **§4b masking audit: N/A, no mask.** The transform and `_atlas.py` have no `_null_*` helper, and the manifest has no `masked_values` section. Every published rate is a positive number to 0.1 (`rate_published_to_one_decimal`); no impossible values were found (min 3.3, max 1,813.6, no zeros). The extreme-but-conceivable values are preserved and documented.
- **§15b coverage judgment: PASS.** The authored checks cover the topic's real invariants:
  - full 160-row structure per year x demographic x sex;
  - tract always NULL;
  - pinned years;
  - each year's race convention with all three sexes (the §5b never-both rule);
  - all-race both-sexes rate published everywhere;
  - nested publication (a group's rate only where the all-race rate is, a sex's only where both sexes' is);
  - 0.1 precision.
  Rates of sexes and races do not bracket their totals (above), so leaving out a bracketing check is correct. No obvious invariant is missing.
- **v1 parity: N/A, no v1 baseline.** `grep heart_disease docs/rebuild/v1-baseline.yaml` -> `NO_V1_BASELINE_ENTRY` (the baseline has 0 health entries).
- Data Talk cut: `_truncate_at_sentence(limitations, 500)` keeps 432 characters, ending "...so they are not an annual series; there is no 2020-2022 window (no 2022)." The modeled-estimate, ages-35+ and overlapping-window caveats are all inside the cut.

## Cross-Era Consistency

- **Overlap years:** none. Each CDC window maps to exactly one gold year (2017-2021, 2023, 2024); 2022 is a documented gap.
- **Era boundary (2020 -> 2021, bridged -> single race):** Georgia all/all goes 345.0 -> 357.2 (+3.5%, the window adds 2021, a COVID-19 year). White 350.8 -> 366.1, Black 379.0 -> 395.7, Hispanic 131.6 -> 139.2. Georgia asian_pacific_islander 149.3 (2020) -> asian 151.1 (2021): continuous, and the contract says not to compare them. Era routing is by each file's own label set, checked against the pinned first single-race year; the manifest records `bridged_race` for the 2017-2020 files and `single_race` for 2021, 2023 and 2024.
- **Year-over-year continuity (3d):** state-level ratios between adjacent years span 0.713-1.121; no >10x jumps and no revert-next-year level shifts. The two moves beyond +/-20% are small groups: NHPI 409.5 -> 292.0 (2021 -> 2023) and AIAN female 106.7 -> 83.5. The county all/all mean goes 390.2, 393.0, 392.0, 398.2, 413.4, 419.8, 407.4. The median absolute county change between adjacent gold years is 3.05% / 3.66% / 3.48% / 4.70% / 6.42% / 4.59%, matching the docstring. The larger 2021 -> 2023 step is two years with one shared year. Its extremes are small counties (Stewart 258.7 -> 373.4, Clinch 757.0 -> 506.0, Lincoln, Jenkins).
- **Cross-year NULL sweep (3c):** no column is ~100% NULL in only some years. tract_geoid is NULL in every year by design (a key column, excluded from the sweep). The metric's NULL share is 42-43% in the bridged years and 55-56% in the single-race years, because the two added groups (NHPI, multiracial) are mostly withheld.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Header pinned to the 20 source columns in order plus at most one Socrata point column; every unread column is listed in the manifest's `not_in_gold` note with a reason |
| Era routing correctness | PASS | Era from each file's own `stratification2` label set, which must match exactly one era and the pinned year (2021 = first single-race year); manifest eras correct |
| Filter logic logged + justified | PASS | Only the Georgia filter (drops 0, recorded via `record_filtered` if ever non-zero); no other filters |
| Normalization map completeness | PASS | All 10 race labels and 3 sex labels mapped with `replace_strict` (an unknown label stops the run); `unmapped_count` 0 |
| `strict=False` casts | PASS | None; `data_value` is cast with `strict=True` after the footnote/emptiness cross-check |
| Dedup keys + tie-break | PASS (no-op) | Per-file uniqueness check on (locationid, sex, race) plus `assert_no_natural_key_collisions`; `sort_col` = rate |
| Year extraction | PASS | Gold year from the pinned window end; bronze center year checked = start + 1 per file; pins cross-checked against downloader tables and dataset titles |
| §4b masks | N/A | No masks; nothing impossible in the source |

## Notes

- **schema_hash** `062c7ddac7ac4ea43dc3bd32cb435f4fc128677f7985bf436a1e35224ae72d9e`; validation 22 pass, 0 fail, 0 warning; 23,040 rows (144 state, 22,896 county) across 7 years.
- **Structure doc erratum (not a gold or contract defect):** `data/bronze/health/cdc_atlas/heart_disease_mortality/bronze-data-structure.md`, ETL Considerations, says "AIAN and NHPI are suppressed for every county and the state in every window: all-null groups." Bronze refutes this: Georgia's AIAN rate is published in every window (e.g. 105.9 in 2015-2017), Rabun County's AIAN rate in 2015-2017, 2016-2018 and 2019-2021, and Georgia's NHPI rate in all three single-race windows (e.g. 288.3 in 2022-2024). Gold and the contract follow the bronze data correctly. Correcting that sentence when the doc is next regenerated would keep future reviewers from being misled. It needs no transform change, so it is not a Required Fix.
- **Optional wording (not contradictions):**
  - The limitations say NHPI rates are published "for Georgia only (some years)". In fact Georgia's both-sexes NHPI rate is published in every year the group exists (2021, 2023, 2024), and the male and female NHPI rates are always withheld.
  - "Every window's dataset description ... [is] the same" holds for the method sentence the reader checks ("{start} to {end}, 3-year average. Rates are age-standardized. County rates are spatially smoothed."). The tails differ slightly ("race/ethnicity" vs "racial/ethnic group"; the atlas URL is absent in 2021-2023 and 2022-2024).
- **Race convention evidence:** the CDC atlas maps text (cdc.gov/heart-disease-and-stroke-data/quick-maps) labels the 2022-2024 groups "Black (Non-Hispanic)" and "White (Non-Hispanic)"; PCD 2024 23_0339 uses the Atlas's 2018-2020 non-Hispanic Black and White rates; and bronze `heart_stroke_trends` metadata lists non-Hispanic AIAN, API, Black and White plus Hispanic. These support mutually exclusive groups.
- **Serving gate (not a data issue):** per `src/etl/health/CLAUDE.md`, Year semantics, this pooled-window topic should not be served before Data Talk's multi-year window fix. The `year` description avoids the "N-year ... overlap" trigger by spelling "three-year", as designed.
