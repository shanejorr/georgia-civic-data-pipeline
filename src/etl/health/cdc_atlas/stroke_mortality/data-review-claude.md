# Data Review: stroke_mortality

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The values are right. An independent bronze-to-gold join, using none of `_atlas`'s
code, matches all 23,040 rows: 0 value mismatches, 0 rows on one side only, and all
12,057 `~` cells NULL in gold. The categorical maps, the race eras, the end-year
`year` and the Data Talk constraints all check out. Three served-prose statements are
wrong:
- the multiracial sentence in `limitations` is contradicted by gold's own county rows
  (MEDIUM);
- "CDC published no 2020-2022 window": CDC did publish one, as an ArcGIS Living Atlas
  layer (LOW);
- the COVID-19 sentence leaves out years 2020 and 2024, whose windows contain pandemic
  years (LOW).

v1 parity: N/A, since there is no v1 baseline for the health domain.

## Manifest Verification

Preconditions: transform mtime 2026-10-28T13:28:20Z, manifest generated 13:28:36Z,
`_validation.json` timestamp 13:30:22Z: FRESH. `passed: true`. `read_loss`: 0 events.
`_atlas.py` mtime (13:23:20Z) is before the run, so the gold reflects the current
shared module.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| demographic | 10 (6 bridged-era labels + 4 more for the single-race era; "Overall", "White", "Black", "Hispanic" appear in both) | 10 | 0 | PASS |
| sex | 3 | 3 | 0 | PASS |

**demographic: every entry**

| Bronze | Gold | Correct? |
|--------|------|----------|
| Overall | all | Yes: every race, Hispanic included |
| White | white | Yes: non-Hispanic white (evidence below) |
| Black | black | Yes: non-Hispanic Black |
| Hispanic | hispanic | Yes: Hispanic of any race |
| American Indian and Alaskan Native (2015-2017 to 2018-2020) | native_american | Yes |
| American Indian or Alaska Native (2019-2021 on) | native_american | Yes |
| Asian and Pacific Islander (2015-2017 to 2018-2020) | asian_pacific_islander | Yes: an explicit combined label (§5b), never `asian` |
| Asian (2019-2021 on) | asian | Yes: Asian alone (NHPI has its own label in the same files) |
| Native Hawaiian or Other Pacific Islander | pacific_islander | Yes |
| More than one race | multiracial | Yes |

**Hispanic exclusivity.** The bronze doc left this to "confirm from atlas
methodology". It is now confirmed directly by CDC/DHDSP: the 2020-2022 ArcGIS layer
owned by `data_cdc` (item `e1a428474df841b49822b4fe59a47ef0`) defines its race fields
as "AIA - American Indian and Alaska Native, non-Hispanic; ASN - Asian, non-Hispanic;
BLK - Black, non-Hispanic; HIS - Hispanic; NHP – Native Hawaiian or Other Pacific
Islander, non-Hispanic; MOR – More than one race, non-Hispanic; WHT - White,
non-Hispanic". The shared trends metadata (`heart_stroke_trends`) agrees: "race/ethnicity
(non-Hispanic American Indian/Alaska Native, non-Hispanic Asian/Pacific Islander,
non-Hispanic Black, Hispanic, non-Hispanic White)". So the groups are mutually
exclusive, and the mapping is correct. The transform could cite the ArcGIS
data dictionary in place of "caller's research; not re-read".

**sex**: Overall → all, Male → male, Female → female. All correct.

**2c contract cross-check.** `gold_values_produced` for demographic is the 9-value
contract enum, and for sex the 3-value enum. Match.

**2e Asian/PI (Risk 1): PASS, both conventions explicit.** In 2017-2020 gold
publishes `asian_pacific_islander` from bronze's explicit "Asian and Pacific
Islander" label. From 2021 the script prints `SPLIT: separate pacific_islander bucket
-> bare Asian is Asian-only`, because the bronze files carry "Native Hawaiian or Other
Pacific Islander" beside "Asian". The math test does not apply (rates only, no
counts). The structural evidence is the bronze label itself.

**2f mutual exclusivity (Risk 6): PASS.** I grouped every (year, county_fips, sex)
looking for `asian_pacific_islander` alongside `asian` or `pacific_islander`. 0 groups
have both. Years 2017-2020 carry exactly
`[all, asian_pacific_islander, black, hispanic, native_american, white]`, and
2021/2023/2024 carry exactly
`[all, asian, black, hispanic, multiracial, native_american, pacific_islander, white]`.

**Row-count reconciliation**

| Year (window) | Bronze | Gold | Filtered | Factor |
|---|---|---|---|---|
| 2017 (2015-2017) | 2,880 | 2,880 | 0 | 1.0 |
| 2018 (2016-2018) | 2,880 | 2,880 | 0 | 1.0 |
| 2019 (2017-2019) | 2,880 | 2,880 | 0 | 1.0 |
| 2020 (2018-2020) | 2,880 | 2,880 | 0 | 1.0 |
| 2021 (2019-2021) | 3,840 | 3,840 | 0 | 1.0 |
| 2023 (2021-2023) | 3,840 | 3,840 | 0 | 1.0 |
| 2024 (2022-2024) | 3,840 | 3,840 | 0 | 1.0 |
| **Total** | **23,040** | **23,040** | 0 | |

2,880 = 160 places × 3 sexes × 6 race groups, and 3,840 = 160 × 3 × 8, as in the
structure doc. The parquet row sum is 23,040 (14 files), equal to the manifest's
`total_gold`. All seven windows the structure doc lists are present. There is no
2022, by design.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| year (center year) | year (end year = center + 1) | MAPPED: verified per file: `2016`→2017, `2017`→2018, `2018`→2019, `2019`→2020, `2020`→2021, `2022`→2023, `2023`→2024 |
| locationid | county_fips (NULL on state) | MAPPED |
| stratification1 | sex | MAPPED |
| stratification2 | demographic | MAPPED |
| data_value | age_adjusted_death_rate_per_100k | MAPPED (strict Float64 cast) |
| data_value_footnote_symbol / _footnote | (NULL metric + null_meaning) | CORRECTLY EXCLUDED: `~` exactly where data_value is empty |
| data_value_type | (contract prose) | CORRECTLY EXCLUDED: pinned per level |
| locationdesc | (counties dimension) | CORRECTLY EXCLUDED: checked against the dimension |
| geographiclevel | (detail_level) | CORRECTLY EXCLUDED |
| locationabbr, datasource, class, topic, topicid, data_value_unit, stratificationcategory1/2 | (none) | CORRECTLY EXCLUDED: constants, checked |
| y_lat, x_lon, geocoded_column, georeference | (none) | CORRECTLY EXCLUDED: centroids |
| (none) | tract_geoid | Health-domain key shape, always NULL (quality check); not fabricated data |

No gold column is fabricated. The header is required by name and order (20 columns
plus at most one point column), so an era-specific rename cannot drop a column
silently.

Prose fidelity against `bronze-data-structure.md` holds on every point, with no
contradictions:
- year range and windows;
- suppression marker (`~` / `Insufficient Data`);
- no percentage scale;
- the combined → split race convention;
- every `not_in_gold` claim ("No deaths, population or confidence interval is
  published": bronze has only `data_value`).

The contradictions found come from the data itself (Fix 1) and from outside sources
(Fixes 2 and 3).

## Value-Level Spot Checks

**Full reconciliation (beyond spot checks).** I wrote an independent script that
reads every bronze CSV with `infer_schema_length=0`, applies its own race and sex
maps and the end-year label, and full-joins to gold on (year, county_fips,
demographic, sex):
- join rows 23,040; gold-only 0; bronze-only 0;
- value mismatches 0;
- gold NULL where bronze is `~`: 12,057 of 12,057;
- gold non-NULL where bronze is `~`: 0;
- `tract_geoid` non-NULL: 0.

**4a: extreme rows (per-year maxima, then zeros and minima)**

| Bronze file / row (quoted) | Expected | Gold | Verdict |
|---|---|---|---|
| stroke_2015_2017: `year='2016' locationid='13017' Ben Hill County, Male, Black, data_value='260.8'` (smoothed type) | 2017/13017/black/male 260.8 | 260.8 | MATCH |
| stroke_2016_2018: `'13295' Walker County, Male, Black, '230.3'` | 2018 … 230.3 | 230.3 | MATCH |
| stroke_2017_2019: `'13119' Franklin County, Male, Black, '262.4'` | 2019 … 262.4 | 262.4 | MATCH |
| stroke_2018_2020: `'13201' Miller County, Male, Black, '342.4'` | 2020 … 342.4 | 342.4 | MATCH |
| stroke_2019_2021: `'13023' Bleckley County, Female, Black, '236.8'` | 2021 … 236.8 | 236.8 | MATCH |
| stroke_2021_2023: `year='2022' '13287' Turner County, Male, Black, '406.8'` (global max, `HIGHEST_RATE`) | 2023/13287/black/male 406.8 | 406.8 | MATCH |
| stroke_2022_2024: `'13105' Elbert County, Male, Black, '228.7'` | 2024 … 228.7 | 228.7 | MATCH |
| stroke_2015_2017: `'13051' Chatham County, Male, Hispanic, data_value='0'`, no footnote | 2017/13051/hispanic/male 0.0 | 0.0 | MATCH (published zero, not suppression) |
| stroke_2015_2017: `'13127' Glynn County, Overall, Hispanic, '0'` | 2017/13127/hispanic/all 0.0 | 0.0 | MATCH |
| stroke_2022_2024: `'13051' Chatham County, Overall, More than one race, '0'` | 2024/13051/multiracial/all 0.0 | 0.0 | MATCH |
| stroke_2017_2019: `'13153' Houston County, Female, Hispanic, '0.7'` (2019 min) | 0.7 | 0.7 | MATCH |
| stroke_2019_2021: `'13115' Floyd County, Female, Hispanic, '1.1'` (2021 min) | 1.1 | 1.1 | MATCH |
| stroke_2021_2023: `'13067' Cobb County, Male, More than one race, '4.9'` (2023 min) | 4.9 | 4.9 | MATCH |

The other four zero cells (Chatham 2018, Houston 2020 and 2024, Colquitt 2024; all
Hispanic male, bronze `'0'`) match too, by the full join and the
`zero_rates_only_at_the_documented_cells` quality check.

**Zeros: plausibility verdict (keep, as designed).** The zeros and near-zeros cluster
in Hispanic groups of counties with young, mobile Hispanic populations: Houston
(Robins AFB), Chatham, Liberty (Fort Stewart; Hispanic all 8.6-9.3 in 2018-2021),
Colquitt (farm labor), Glynn. The same cells swing widely between windows (Chatham
Hispanic male 0.0, 0.0, … 43.7, 74.4, 94.7, 90.5). That is what smoothed estimates
for small groups look like, not a unit or column error. A zero needs essentially no
deaths in the county's smoothing neighborhood. Under the archived CDC rule ("At least
5,000 population years within the county" is enough), such a cell can still be
published. So the zeros are conceivable, and keeping them as published is correct.

**4b: ordinary traces, one or more per era**

| Era | Bronze (quoted) | Gold | Verdict |
|---|---|---|---|
| bridged | stroke_2018_2020: `'13219' Oconee County, Male, White, '83.1'` | 2020/13219/white/male 83.1 | MATCH |
| bridged | stroke_2018_2020: `'13135' Gwinnett County, Male, Hispanic, '42.2'` | 2020/13135/hispanic/male 42.2 | MATCH |
| bridged | stroke_2015_2017: `'13121' Fulton County, Male, Asian and Pacific Islander, '75.9'` | 2017/13121/asian_pacific_islander/male 75.9 | MATCH |
| bridged, state | stroke_2018_2020: `'13' Georgia, State, Overall, Overall, '83'`, type `Age-adjusted, 3-year Average Rate` | 2020/NULL/all/all 83.0 | MATCH |
| single | stroke_2022_2024: `'13109' Evans County, Overall, Black, '106.9'` | 2024/13109/black/all 106.9 | MATCH |
| single | stroke_2021_2023: `'13121' Fulton County, Female, Asian, '68.8'` | 2023/13121/asian/female 68.8 | MATCH |
| single, state | stroke_2022_2024: `'13' Georgia, Overall, Overall, '84.1'` and `Overall, More than one race, '17.9'` | 2024/NULL/all/all 84.1; multiracial/all 17.9 | MATCH |

**4c: sentinel year attribution (Risk 3): PASS.** `year` comes from the pinned window
(dataset id → start/end), and the transform requires bronze `year` to equal the
center year. My independent read confirms that each file's single bronze `year`
equals end − 1 (`stroke_2015_2017 … center years ['2016'] end 2017`, through
`stroke_2022_2024 … ['2023'] end 2024`). No year is parsed out of free text.

**4d: aggregate feasibility (Risk 4): PASS.** No rows are derived: the Georgia row is
CDC's own unsmoothed rate. Rates cannot be summed, so I ran the screen as a range
check. All 107 published Georgia rates lie inside the 10th-90th percentile of the
published county rates for the same (year, demographic, sex): `outside county min-max:
0 ; outside p10-p90: 0`.

**4e: dedup tie-break (Risk 5): N/A.** Each window file is one gold year. The windows
overlap in calendar years, but no gold key appears in two files (the collision guard
and `grain_uniqueness` pass), so the dedup is a no-op.

**4f: suppression semantics: PASS.** Only one marker exists:
- stroke_2018_2020: `'13061' Clay County, Overall, Asian and Pacific Islander,
  data_value='', '~', 'Insufficient Data'` → gold 2020/13061/asian_pacific_islander/all
  NULL.
- stroke_2022_2024: `'13241' Rabun County, Female, Native Hawaiian or Other Pacific
  Islander, '', '~'` → gold NULL.
- stroke_2019_2021 Georgia `Overall, More than one race, '', '~'` → gold
  2021/NULL/multiracial/all NULL.

## Validation Cross-Read

- `_validation.json`: 22 pass, 0 fail, 0 warning. `contract_parquet_schema` (14
  files), `contract_quality_sql` (14 checks), `grain_uniqueness`, `foreign_keys`
  (county_fips 159 keys, demographic 9 keys, tract_geoid none populated) and
  geography nulling (counties, states) all pass. `null_rate_spikes` passes. The
  transform's own warning at the 2021 race-era change is expected: Pacific Islander
  is always withheld and multiracial mostly.
- `schema_hash`: `062c7ddac7ac4ea43dc3bd32cb435f4fc128677f7985bf436a1e35224ae72d9e`
  (version 1.0.0).
- **5b §4b masking audit: N/A.** There are no `_null_*` helpers and no
  `masked_values` section, so nothing is masked. The zeros and the maximum are kept as
  extreme-but-conceivable values and pinned twice: run-time (`check_documented_extremes`)
  and on gold (the `zero_rates_only_at_the_documented_cells` quality check). The
  non-negative range guard comes from the unit.
- **5c §15b coverage: PASS.** The quality list covers:
  - the full grid (160 rows per year × demographic × sex);
  - the race convention per year, with all three sexes;
  - nested publication (group ⊂ all-race, sex ⊂ both-sexes);
  - the all/all rate published everywhere;
  - AIAN/NHPI never published;
  - the zero cells;
  - the 0.1 rounding.

  Rates are not additive, so there is no partition or component invariant to add.
- **Data Talk constraints (caller's checks): PASS.**
  - `_truncate_at_sentence(limitations, 500)` returns 425 characters, exactly the lead,
    covering the modeled estimates (adults 35+, age-standardized, smoothed), the end-year
    naming and "consecutive windows share two of their three years ... not an annual
    series", plus "no 2020-2022 window (no 2022)". The transform also asserts the cut.
  - The `year` description has no `\boverlap` match and no `\d+[- ]year` match (it says
    "three-year"). The `source` has no "N-year estimates", so
    `src/mcp/planning.overlapping_period_years` returns None, as intended.
- **CDC rules quoted in `null_meaning`: verified.** I could not fetch the live CDC page
  (Akamai blocks scripts) or the restoredcdc mirror (502). The Wayback copy of
  `cdc.gov/heart-disease-stroke-atlas/statistical-methods/index.html` lists:
  - smoothed: "At least 20 events within the county and its adjacent neighbors. OR At
    least 16 events within the county. OR At least 5,000 population years within the
    county. AND all 3 of the following criteria: At least 6 population years for each
    age group … The number of population years in an age group was greater than the
    number of events. At least 100 population years within the county.";
  - unsmoothed: "At least 100 population years within the county. At least 20 events
    within the county."

  The prose matches. The page states the unsmoothed rule for county rates, so applying
  it to the Georgia row is a mild inference. The data agree with it: Georgia's
  multiracial both-sexes rate is published in 2023 and 2024 while its male and female
  rates are withheld.
- **v1 parity: N/A, no v1 baseline.** `docs/rebuild/v1-baseline.yaml` has no health
  entries ("no stroke entry in v1 baseline"; health keys: 0).

## Cross-Era Consistency

- **Georgia all-race, both sexes:** 86.0, 84.9, 83.3, 83.0 | 85.8, 87.3, 84.1
  (2017-2020 | 2021, 2023, 2024). The race-era boundary has no jump, and no adjacent
  pair differs by more than ~3.5%. White (82.2 → 78.2 | 81.3, 82.5, 79.2) and Black
  (102.8 → 102.6 | 107.4, 110.3, 107.1) are continuous, with the pandemic-era rise
  inside the 2021 and 2023 windows. There are no >10x or reverting level shifts.
- **County all/all mean:** 90.6, 89.3, 87.5, 87.4, 90.6, 93.3, 90.6. Smooth.
- **Overlapping-window feasibility screen (new).** An LP asks, for each cell, whether
  non-negative annual rates can reproduce its published 3-year averages. A smoothed
  rate is not exactly a 3-year mean, so this is a screen, not proof.
  - All 480 all-race cells, across all seven windows: 0 cells need more than a 5%
    deviation. The windows are coherent, and the end-year labelling is consistent.
  - Race-specific, within each era: 2 of 1,557 bridged cells and 3 of 1,586
    single-race cells need more than 5%, at most 14.4%. All are small smoothed groups.
    One is the pinned maximum: Turner Black men 176.9 / 406.8 / 164.4 (2021/2023/2024)
    need an 8.8% deviation, because 2021-2023 implies 2021 ≥ 727 while 2019-2021 caps
    it near 531.
  - Verdict: model noise of the smoothing, not a transform error. The values are CDC's,
    and the design keeps and documents the maximum. No fix.
- **Cross-year NULL sweep (Risk 2): PASS.** `sex` is 0% NULL. The key metric is
  46.4/46.3/46.0/45.5% NULL in 2017-2020 and 58.8/58.7/58.4% from 2021. The step comes
  from adding the always-withheld `pacific_islander` and the mostly-withheld
  `multiracial` cells; it is not a rename. No column is ~100% NULL in one era.
  `tract_geoid` is NULL in every year by design (quality check).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Header required by name and order; only `geocoded_column`/`georeference` may follow |
| Era routing | PASS | Era from the file's own race labels, checked against the pinned first single-race year (2021) |
| Filter logic | PASS | Georgia filter drops 0 rows and is recorded on the manifest if it ever does |
| Normalization map completeness | PASS | 10/10 race labels and 3/3 sex labels from the structure doc seen and mapped |
| `strict=False` casts | PASS | None; `cast(pl.Float64, strict=True)` plus a 0.1-rounding check |
| Dedup keys + tie-break | PASS (no-op) | Collision guard, then `deduplicate_by_levels` on per-level keys |
| Year extraction | PASS | From the pinned window; bronze center year checked |
| §4b masks (5b) | N/A | No masks; extremes pinned |
| Served prose | FLAG | Fixes 1-3 below |

## Required Fixes

### Fix 1: Multiracial sentence in `limitations` is contradicted by the county rows
- **Severity**: MEDIUM
- **Issue**: `limitations` says "Multiracial rates are far below every other group's
  (Georgia 2022-2024: 17.9 against 84.1 for all races) … don't compare them with other
  groups." Gold's own county multiracial rates refute the general claim: 9 of the 39
  published county multiracial cells are not below every other group in their county,
  and 5 exceed the county's all-race rate. Data Talk and MCP would ground a wrong
  statement ("multiracial rates are always far lower") in this text.
- **Evidence**: Executed comparison per (year, county, sex), county multiracial rate
  vs the county's all-race rate:
  - 2023 Cobb (13067) women: 124.4 vs 93.1.
  - 2023 Cobb, both sexes: 101.2 vs 97.4.
  - 2023 Gwinnett (13135) men: 115.4 vs 82.7.
  - 2024 Gwinnett men: 99.2 vs 75.8.
  - 2024 DeKalb (13089) men: 84.7 vs 77.6.

  Bronze agrees: for example, stroke_2021_2023 `'13067' Cobb County, Female, More than
  one race` = 124.4 (full join, 0 mismatches). Summary line:
  `published county multiracial cells: 39 ; >= some other group: 9 ; above all-race: 5`.
- **Location**: `_atlas.multiracial_sentence` (shared and owned by the sibling, so the
  fix needs coordination), called from `limitations()` in `transform.py`. Its fallback
  branch ("the few county multiracial rates are far below every other group's") makes
  the same claim.
- **Suggested fix**: Limit the claim to the Georgia row and describe the county rows as
  they are. For example: "Georgia's multiracial rate is far below every other group's
  (2022-2024: 17.9 against 84.1 for all races), probably because death certificates
  record more than one race less often than population estimates do (our reading).
  The few county multiracial rates swing widely (0 to 124.4) and can exceed the
  county's all-race rate: don't compare multiracial rates with other groups." Derive
  the range from gold, as the rest of the prose does. This can be a stroke-local
  override, like `method_text`, until `_atlas` adopts it. Heart disease uses the same
  helper and should be checked the same way.

### Fix 2: "CDC published no 2020-2022 window" is not true
- **Severity**: LOW
- **Issue**: `year_meaning` says "CDC published no 2020-2022 window, so there is no
  2022", and the `year` description says "(no 2020-2022 window was published)". CDC/DHDSP
  did publish a 2020-2022 stroke window: it is not on data.cdc.gov, but it is in the
  ArcGIS Living Atlas. Data Talk's narrator receives `year_meaning` verbatim, so it
  could tell users CDC never published that period. The `limitations` lead ("there is
  no 2020-2022 window (no 2022)") is true for this table and can stay.
- **Evidence**:
  - ArcGIS item `e1a428474df841b49822b4fe59a47ef0`: title "U.S. Stroke Mortality
    2020-2022", owner `data_cdc`, created 2024-11-29, snippet "County-level Stroke death
    rates, United States, adults ages 35+, 2020 - 2022", `accessInformation` "Centers for
    Disease Control and Prevention (CDC) / Division for Heart Disease and Stroke
    Prevention". It is a hosted Feature Service
    (`services3.arcgis.com/ZvidGQkLaDJxRSJ2/.../US_Stroke_Mortality_2020_2022/FeatureServer/1`,
    79 fields such as `ALL_A_35UP`, `BLK_M_35UP`).
  - The Socrata catalog query (data.cdc.gov, "Stroke Mortality Data Among US Adults")
    lists only the seven pinned windows plus the undated `kgsi-35re`. That confirms the
    docs' narrower wording, "No 2020–2022 window is in the catalog".
- **Location**: `_atlas.year_meaning` and `_atlas.year_description` (shared). The same
  wording also appears in the `transform.py` docstring, the `download.py` provenance
  note and `bronze-data-structure.md`; those are not served.
- **Suggested fix**: Say "data.cdc.gov has no 2020-2022 dataset (CDC posted that window
  only as an ArcGIS map layer, not used here), so there is no 2022". Whether to ingest
  that layer is Judgment Call 1.

### Fix 3: The COVID-19 sentence leaves out years 2020 and 2024
- **Severity**: LOW
- **Issue**: `limitations` (from `method_text`) says "Years 2021 and 2023 (2019-2021,
  2021-2023) include COVID-19 pandemic years." Year 2020 is the 2018-2020 window, which
  contains 2020, the first pandemic year. Year 2024 (2022-2024) contains 2022 (and
  2023, inside the U.S. public health emergency). A reader comparing 2020 with 2021 as
  pre- and post-pandemic would be misled.
- **Evidence**: The window labels in `year_meaning`: "2020 = 2018-2020; 2021 =
  2019-2021; 2023 = 2021-2023; 2024 = 2022-2024".
- **Location**: `method_text()` in `transform.py`, which is stroke's own code.
- **Suggested fix**: "Years 2020, 2021, 2023 and 2024 (windows 2018-2020 through
  2022-2024) contain COVID-19 pandemic years (2020-2022); only 2017-2019 are
  pre-pandemic."

## NEEDS_JUDGMENT

### Judgment Call 1: Ingest CDC's 2020-2022 ArcGIS window to fill year 2022?
- **Severity if confirmed**: LOW
- **Suspicion**: A CDC/DHDSP 2020-2022 stroke window exists (Fix 2). Adding it would
  close the 2022 gap in the series.
- **Evidence available**: In a read-only query of four Georgia counties, the layer's
  all-race values fit our neighboring windows:

  | County | ArcGIS `ALL_A_35UP` (2020-2022) | Gold 2021 | Gold 2023 |
  |---|---|---|---|
  | Chatham | 85.76 | 82.5 | 88.7 |
  | Fulton | 84.24 | 85.2 | 83.7 |
  | Houston | 79.66 | 81.7 | 84.1 |
  | Turner | 91.53 | 91.5 | 99.1 |

  The race fields look garbled:
  - Fulton `BLK_A_35UP = -1` (suppressed, impossible for Fulton's Black population;
    gold has 116.3 in 2021 and 120.2 in 2023);
  - Chatham `WHT_A_35UP = 124.8` against `ALL_A_35UP = 85.8` (gold Chatham white is
    68.6 and 81.7);
  - the layer's description names "Bridged-Race Postcensal Population Estimates" while
    its race groups are single-race.
- **Why uncertain**: I checked only four counties. The layer is a map product, not a
  data.cdc.gov dataset. It reports -1 for withheld cells and is unrounded. It also
  carries age-band fields that our windows do not.
- **Location**: `src/etl/health/cdc_atlas/download.py`, `_atlas.WINDOW_PINS`.
- **If confirmed, suggested fix**: My recommendation is not to ingest it, because the
  race fields look unreliable. Fix the prose only (Fix 2). If it is ingested anyway,
  limit it to the all-race rows and check every race field against the neighboring
  windows first.

## Notes

- schema_hash `062c7ddac7ac4ea43dc3bd32cb435f4fc128677f7985bf436a1e35224ae72d9e`;
  validation 22 pass / 0 fail / 0 warning; 14 contract quality checks pass.
- Design points checked and agreed with:
  - end-year `year` (the window screen shows coherent windows);
  - every window served;
  - race on `demographic`, never both conventions in one year;
  - `sex` as its own column;
  - no CI, `metric_component` or `pooled_rates` (bronze has no counts, population or
    interval);
  - `~` → NULL with the CDC rules quoted;
  - the seven zeros and the 406.8 maximum kept and pinned;
  - the Data Talk cut and the year-description constraint.
- The 14 near-zero rates (0 < rate < 5) in the prose agree with the manifest: 11
  Hispanic, 2 multiracial (Cobb men 2023 and 2024) and 1 Asian and Pacific Islander
  (Chatham women 2017).
- Fixes 1 and 2 touch prose produced by the shared `_atlas.py`, which this review does
  not edit. Each can be a stroke-local override or a coordinated change with
  `heart_disease_mortality`.
- Web evidence: the ArcGIS item JSON and the Wayback copy of CDC's statistical methods
  page. Both were fetched read-only, one request each, into this session's scratchpad.
