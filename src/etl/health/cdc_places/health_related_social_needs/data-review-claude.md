# Data Review: health_related_social_needs

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is correct: all 20,601 gold rows match the 2025 PLACES bronze exactly. I compared every row, not a sample: 19,488 tract rows and 1,113 county rows, 6 metric columns, 0 mismatches, 0 rows only in bronze, 0 rows only in gold. The seven `measureid` → `measure` recodes are right when checked against CDC's names and measure definitions. Row counts reconcile exactly. Nothing is masked, suppressed or derived.

One MEDIUM fix: shared PLACES prose tells users that this topic's measures "cover different adults" and that "denominators differ by measure". For this category that is false: all seven measures cover all adults 18 and older. One LOW judgment call: the seven modeled measures move almost in lockstep across places (tract correlations up to 0.99). v1 parity: N/A, since the health domain has no v1 baseline.

## Manifest Verification

Preconditions: transform.py mtime 2026-10-28T09:17:51Z ≤ manifest `generated_at` 09:17:57Z ≤ `_validation.json` timestamp 09:24:59Z → FRESH. The shared `_places.py` mtime (08:43Z) also predates the manifest. Validation `passed: true` (22 pass, 0 fail, 0 warning). 0 read-loss events (no `read_loss` section). `check_bronze_freshness.py`: "PASS: all 4 bronze file checksums match; no unanalyzed files".

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| measure | 7 | 7 | 0 | PASS |

Full map review (`measure`). I checked each entry against the pinned CDC `measure` / `short_question_text` strings, which `_check_measure_pins` checks on every bronze row, and against CDC's definitions page (https://www.cdc.gov/places/measure-definitions/health-related-social-needs.html, fetched 2026-10-28):

| bronze `measureid` | CDC name (bronze) | gold value | correct? |
|---|---|---|---|
| EMOTIONSPT | Lack of social and emotional support among adults | `lack_of_social_emotional_support` | Yes. CDC: "sometimes, rarely, or never getting the social and emotional support needed", All Adults, Current |
| FOODINSECU | Food insecurity in the past 12 months among adults | `food_insecurity` | Yes. CDC: "food that they bought always/usually/sometimes did not last, and they didn't have money to get more", Past 12 months |
| FOODSTAMP | Received food stamps in the past 12 months among adults | `received_food_stamps` | Yes. CDC: "receiving food stamps, also called SNAP ... on an EBT card", Past 12 months |
| HOUSINSECU | Housing insecurity in the past 12 months among adults | `housing_insecurity` | Yes. CDC: "not able to pay mortgage, rent, or utility bill in the past 12 months" |
| LACKTRPT | Lack of reliable transportation in the past 12 months among adults | `lack_of_reliable_transportation` | Yes |
| LONELINESS | Loneliness among adults | `loneliness` | Yes. CDC: "always/usually/sometimes feeling lonely", Current |
| SHUTUTILITY | Utility services shut-off threat in the past 12 months among adults | `utility_shutoff_threat` | Yes. CDC: "electric, gas, oil, or water company threatened to shut off services ... prior 12 months" |

- 2a completeness: the bronze doc lists 7 SOCLNEED measureids, and all 7 are in `bronze_values_seen`. The executed check found SOCLNEED tract rows with measures `['EMOTIONSPT','FOODINSECU','FOODSTAMP','HOUSINSECU','LACKTRPT','LONELINESS','SHUTUTILITY']`, and the same 7 in the county file.
- 2c contract cross-check: `gold_values_produced` (7) equals the contract `enum` (7). PASS.
- 2d: `unmapped_count` 0. PASS.
- 2e Asian/PI: N/A. The topic has no `demographic` column (the script printed "SKIP: no demographic column").
- 2f mutual exclusivity: N/A, no demographic column.

Row-count reconciliation (manifest `row_counts`):

| year | bronze | filtered: other_places_category | filtered: age_adjusted_row_pivoted_into_crude_row | gold | check |
|------|--------|------|------|------|------|
| 2022 | 15,509 (tract 13,919 + county 1,590) | 15,509 | 0 | 0 | the 5 biennial measures, none in SOCLNEED |
| 2023 | 108,570 (tract 97,440 + county 11,130) | 86,856 | 1,113 | 20,601 | 108,570 − 87,969 = 20,601 |
| total | 124,079 | 102,365 | 1,113 | 20,601 | bronze − filtered = gold exactly |

SOCLNEED bronze rows: tract 19,488 (all `CrdPrv`, all `year` 2023) and county 2,226 (1,113 `CrdPrv` + 1,113 `AgeAdjPrv`, all 2023). Gold = 19,488 tract rows + 1,113 county rows = 20,601, which equals the actual parquet row count and the manifest `total_gold`. All year counts match the bronze doc's categorical table. `years_processed: 2` with 2022 gold 0 is expected: the 2022 bronze rows belong to other categories.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| year | year | MAPPED (cast Int32; 2023 on every SOCLNEED row) |
| locationid (tract file) | tract_geoid | MAPPED |
| locationid (county file) | county_fips | MAPPED |
| measureid | measure | MAPPED (7/7) |
| datavaluetypeid / data_value_type | (pivot: crude trio vs age-adjusted trio) | MAPPED as wide columns. The bronze doc proposed a `prevalence_type` categorical; the transform pivots wide instead, which is the documented shared PLACES shape and the same as the siblings |
| data_value | pct_adults / pct_adults_age_adjusted | MAPPED (/100, round 3) |
| low_confidence_limit | pct_adults_ci_lower / pct_adults_age_adjusted_ci_lower | MAPPED |
| high_confidence_limit | pct_adults_ci_upper / pct_adults_age_adjusted_ci_upper | MAPPED |
| stateabbr, statedesc, datasource, data_value_unit | — | CORRECTLY EXCLUDED (constant; guarded as GA / Georgia / BRFSS / %) |
| countyname, countyfips, locationname | — | CORRECTLY EXCLUDED (checked against the tracts and counties dimensions on every row) |
| category, categoryid | — | CORRECTLY EXCLUDED (routing only) |
| measure, short_question_text | — | CORRECTLY EXCLUDED (pinned labels, carried in the contract enum description) |
| data_value_footnote_symbol, data_value_footnote | — | CORRECTLY EXCLUDED (0 non-null in SOCLNEED rows, executed; a non-null value stops the run) |
| totalpopulation, totalpop18plus, geolocation | — | CORRECTLY EXCLUDED (context; dimensions carry geography and population) |

Every gold column traces to bronze, and nothing is fabricated. The exact column-set guard (`EXPECTED_COLUMNS`) rules out a silent rename.

**Contract prose fidelity.** I checked these claims and found them correct:
- year 2023 for all 7 measures.
- No suppression, and the 0 footnotes.
- Proportion scale.
- "rounded to 0.1 percentage point": every SOCLNEED value has at most 1 decimal (executed `(True, True, True)` for both files).
- 2,784 of 2,796 tracts, with the 12 listed tracts absent.
- Counties on Census 2023 estimates and tracts on the 2020 Census (bronze doc, corrected 2026-10-28).
- "36 of 1,113 county figures" outside their tracts' range (reproduced: 36, all in counties with 1–3 tracts).
- "Five measures cover the past 12 months; loneliness and emotional support are current" (CDC page time frames).
- "Georgia did [ask the module] in 2023": CDC's "2023 Modules by State" page lists, for Georgia LLCP2023, "... Sexual Orientation, Social Determinants, Tobacco Cessation".
- The age-adjusted description's direction ("a county with more older adults shows a lower crude share of these needs"): age-adjusted exceeds crude in 145–154 of 159 counties for every measure. The exceptions are young counties (Long 7 of 7 measures, Clayton 6, Liberty 4, Bryan 4, Chattahoochee 3, Bulloch 3, Clarke 2).

One contradiction is found → Fix 1.

## Value-Level Spot Checks

**Whole-table check (beyond spot checks).** I rebuilt the expected gold from bronze independently: SOCLNEED rows, crude trio /100 rounded to 3, the age-adjusted trio left-joined on level × locationid × measureid, and measureid recoded. I then full-joined it to gold on level × geography × measure. Result: 20,601 = 20,601, only-in-bronze 0, only-in-gold 0, and mismatches 0 on each of `pct_adults`, `pct_adults_ci_lower`, `pct_adults_ci_upper`, `pct_adults_age_adjusted`, `pct_adults_age_adjusted_ci_lower` and `pct_adults_age_adjusted_ci_upper`. The age-adjusted trio is NULL on all 19,488 tract rows and present on all 1,113 county rows.

**4a Extreme rows** (global max and min of every metric):

| metric | extreme | bronze line (quoted) | expected | gold | verdict |
|---|---|---|---|---|---|
| pct_adults, ci_lower MAX | tract 13021011500 (Bibb) FOODSTAMP | `"2023","GA","Georgia","Bibb","13021","13021011500","BRFSS","Health-Related Social Needs","Received food stamps in the past 12 months among adults","%","Crude prevalence","75.1",,,"70.9","79.0","1010","721",...` | 0.751 / 0.709 / 0.790 | 0.751 / 0.709 / 0.79 | MATCH |
| pct_adults, ci_lower, ci_upper MIN | tract 13121009804 (Fulton) FOODSTAMP | `...,"13121009804",...,"Crude prevalence","1.6",,,"1.2","2.1","2514","1688",...` | 0.016 / 0.012 / 0.021 | 0.016 / 0.012 / 0.021 | MATCH |
| pct_adults_ci_upper MAX | tract 13121006802 (Fulton) FOODSTAMP | `...,"13121006802",...,"Crude prevalence","74.3",,,"66.9","80.8","1384","663",...` | 0.743 / 0.669 / 0.808 | 0.743 / 0.669 / 0.808 | MATCH |
| pct_adults_age_adjusted, its ci_upper MAX | county 13163 (Jefferson) LONELINESS | `"2023","GA","Georgia","Jefferson",...,"Loneliness among adults","%","Age-adjusted prevalence","43.4",,,"37.4","49.5",...,"13163","SOCLNEED","LONELINESS","AgeAdjPrv",...` (crude `"42.1",,,"36.2","48.1"`) | AA 0.434 / 0.374 / 0.495; crude 0.421 / 0.362 / 0.481 | same | MATCH |
| pct_adults_age_adjusted_ci_lower MAX | county 13063 (Clayton) LONELINESS | `...,"Clayton",...,"Age-adjusted prevalence","43.2",,,"38.3","48.1",...` (crude `"43.4",,,"38.4","48.3"`) | AA 0.432 / 0.383 / 0.481 | 0.432 / 0.383 / 0.481 | MATCH |
| pct_adults_age_adjusted (+ both bounds) MIN | county 13117 (Forsyth) SHUTUTILITY | `...,"Forsyth",...,"Utility services shut-off threat in the past 12 months among adults","%","Age-adjusted prevalence","4.4",,,"3.6","5.3","272887","203939","13117",...` (crude identical `"4.4",,,"3.6","5.3"`) | 0.044 / 0.036 / 0.053 | 0.044 / 0.036 / 0.053 | MATCH |

These extremes are plausible as real model output. A 75% SNAP-receipt tract in Macon has 721 adults, and Fulton's Buckhead-area tract is at 1.6%. Neither is a §4b case.

**4b Ordinary traces** (one era; one county and one tract, all columns):
- County Fulton (13121) FOODINSECU: bronze `"2023","GA","Georgia","Fulton","BRFSS",...,"Food insecurity in the past 12 months among adults","%","Crude prevalence","14.8",,,"11.7","17.9","1079105","856802","13121",...` and `...,"Age-adjusted prevalence","14.7",,,"11.6","17.8",...`. Gold: `pct_adults` 0.148 / 0.117 / 0.179, `pct_adults_age_adjusted` 0.147 / 0.116 / 0.178, `tract_geoid` NULL. MATCH.
- County Miller (13201) LACKTRPT: bronze crude `"11.3",,,"9.6","13.1"` and age-adjusted `"12.5",,,"10.6","14.7"`. Gold 0.113 / 0.096 / 0.131 and 0.125 / 0.106 / 0.147. MATCH (this is also the bronze doc's sample row).
- Tract 13135050537 (Gwinnett) HOUSINSECU: bronze `"2023","GA","Georgia","Gwinnett","13135","13135050537",...,"Housing insecurity in the past 12 months among adults","%","Crude prevalence","24.0",,,"20.3","27.7","5587","4237",...`. Gold 0.24 / 0.203 / 0.277, age-adjusted trio NULL, `county_fips` NULL. MATCH.

**4c Sentinel year-attribution**: PASS. `year` is cast from the bronze `year` column, not parsed from a string or file name. All 21,714 SOCLNEED bronze rows carry `"2023"`, and `_check_measure_pins` stops the run if any row's year differs from its measure's pin. The year literals in transform.py are pins and prose only.

**4d Aggregate rows**: none are derived (no state row; county rows come from the county file). Feasibility variant, county estimate vs its tracts: I compared each county's crude estimate with the 18+-population-weighted mean of its tracts' crude estimates (weights = tract-file `totalpop18plus`). Across all 1,113 county × measure pairs the median absolute gap per measure is 0.12–0.54 points and the max is 3.3 points (Dougherty 13095 food stamps: county 29.4% vs weighted tract mean 32.7%, tract range 8.0–68.3%). No swap or garbling. 36 county figures fall outside their own tracts' min–max (25 in one-tract counties, 9 in two-tract, 2 in three-tract), which matches the manifest's `counties_outside_tract_range` 36 and the `limitations` sentence.

**4e Dedup tie-break**: N/A. There is one release and no overlap years. The reader stops on any duplicate geography × measure × value type, and gold rows (20,601) equal the bronze crude rows (19,488 + 1,113), so dedup dropped nothing.

**4f Suppression**: N/A. SOCLNEED rows carry 0 footnotes and every value is numeric (executed). No marker exists to trace.

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` ("All 17 contract quality checks pass"), `grain_uniqueness` (`['year','county_fips','tract_geoid','measure']`) and `foreign_keys` ("county_fips -> counties: all 159 keys resolve"; "tract_geoid -> tracts: all 2784 keys resolve") all pass. `null_rate_spikes` passes. The age-adjusted columns are 94.6% NULL, which is exactly the 19,488 tract rows and is documented by `null_meaning`.
- `schema_hash`: `8023d35f3058adba7245766c7fca2a0c7fea630d50e51be4b48c492a21a09e2b`, version 1.0.0.
- §4b masking audit: there are no `_null_*` helpers in transform.py or `_places.py`, and the manifest has no `masked_values` section. None is needed: every value is in [0, 100] percent (the reader stops otherwise), and every estimate lies strictly inside its interval (0 rows where the estimate equals a bound; 0 zero-width intervals). PASS.
- §15b coverage: the shared set covers the topic's real invariants: crude and age-adjusted estimates inside their intervals; age-adjusted present on county rows only; the crude trio on every row; one geography key per row; BRFSS year per measure; the full county and tract grids; year ≥ 2000. I looked for a social-needs-specific invariant. `utility_shutoff_threat ≤ housing_insecurity` holds on all 2,943 place rows, but it is not a logical rule: a shut-off threat can follow a late payment the adult did eventually make. As a check it would be an empirical tripwire, not an invariant, and the transform's "no inequality holds" reasoning stands. `received_food_stamps > food_insecurity` on 163 rows confirms that no subset relation exists there. No missing invariant. PASS.
- v1 parity: `N/A — no v1 baseline`. `docs/rebuild/v1-baseline.yaml` has no entry for `health/cdc_places/health_related_social_needs` (executed: `v1 entry: None`), and the health domain postdates the baseline.

## Cross-Era Consistency

There is one era (the 2025 release) and one gold year (2023), so no overlap years, era boundaries or year-over-year continuity exist to test (3d N/A).

Cross-year NULL sweep: no `FLAG` or `INVESTIGATE` lines. `measure` and the crude trio are 0% NULL. The age-adjusted trio is 94.6% NULL (19,488 / 20,601), which is the tract rows exactly, the documented county-only statistic.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Exact column-set guard per file; the dropped columns are the bronze doc's `not_in_gold` set |
| Era / level routing | PASS | One era; the level comes from the pinned file (`RELEASE_FILES`); tract GEOIDs are 11 digits and county FIPS 5, both checked against their dimension along with the tract's county and county name |
| Filter logic logged + justified | PASS | `other_places_category` 102,365 and `age_adjusted_row_pivoted_into_crude_row` 1,113, per year on the manifest; bronze = gold + filtered |
| Normalization map completeness | PASS | 7/7, `replace_strict`, pins re-checked by `check_measure_pins()` |
| `strict=False` casts | PASS | `_cast_values` casts with `strict=False`, then stops on any NULL, non-numeric or off-scale value, so nothing silently NULLs |
| Dedup keys + tie-break | PASS (no-op) | Duplicates stop the reader; gold = bronze crude row count |
| Year extraction | PASS | From the bronze `year` column, pinned per measure |
| §4b masks (5b) | PASS (none) | No mask and none needed |
| Shared prose for an all-adults category | MEDIUM | Fix 1 |

## Required Fixes

### Fix 1: Shared PLACES prose says the social-needs measures cover different adults with different denominators
- **Severity**: MEDIUM
- **Issue**: The served contract text says this topic's measures "cover different adults" and that "denominators differ by measure". All seven SOCLNEED measures are shares of all adults 18 and older, so the claim is false here. It also contradicts the parenthetical beside it. API, MCP `describe_dataset` and Data Talk ground on this text, so a narrator can tell users that food insecurity and housing insecurity have different denominators.
- **Evidence**: Contract `limitations`: "Measures never add up: each is a different estimate, one adult can count in several, and each covers its own adults (every measure counts adults 18 and older), so denominators differ by measure." `non_additive[0].reason`: "...; the measures also cover different adults (every measure counts adults 18 and older). There is no total: pick one measure." `measure` description: "measures never add (one adult can count in several, and they cover different adults)."
  - Refuted by the bronze doc's measure list, where every SOCLNEED measure is plain "... among adults": "EMOTIONSPT (Lack of social and emotional support among adults)", "FOODINSECU (Food insecurity in the past 12 months among adults)", "LONELINESS (Loneliness among adults)", "SHUTUTILITY (Utility services shut-off threat in the past 12 months among adults; ...)". The same doc names narrower groups where they exist ("ACCESS2 (Current lack of health insurance among adults aged 18-64 years ...)", "MAMMOUSE (Mammography use among women aged 50-74 years)").
  - CDC's definitions page labels all seven "All Adults", and each estimate's probability "was then applied to the detailed population estimates", that is, the area's adults.
  - The transform's own docstring says "Every measure covers all adults 18 and older".
- **Location**: `src/etl/health/cdc_places/_places.py`: `limitations()` ("each covers its own adults (...), so denominators differ by measure"), `non_additive()` ("the measures also cover different adults (...)"), `_measure_description()` ("and they cover different adults"). The wording is correct for `chronic_conditions` and `prevention_services`, which have narrower groups, and equally wrong for any all-adults category (RISKBEH, DISABLT, HLTHSTAT).
- **Suggested fix**: Branch on whether the category has a measure whose `population != ADULTS`. Keep today's wording for categories with narrower groups, so the reviewed `chronic_conditions` and `prevention_services` contracts are unchanged. For all-adults categories, say e.g. "Measures never add up: each is a different estimate and one adult can count in several, though all cover the same adults (18 and older)". Drop "so denominators differ by measure" and "they cover different adults". Re-run this transform (and later the other all-adults PLACES topics).

## NEEDS_JUDGMENT

### Judgment Call 1: The seven modeled measures move almost in lockstep across places
- **Severity if confirmed**: LOW
- **Suspicion**: The PLACES estimates come from a multilevel model driven largely by each area's demographic make-up (age, sex, race and ethnicity, and ACS covariates). So the seven social-needs measures rank tracts and counties almost identically. Data Talk's analysis toolkit tests "relationships across counties", and a user who asks whether transportation barriers go with food insecurity will get a near-perfect relationship. That result is largely built into the model, not an independent finding. Also, tract-to-tract differences in any one measure mostly reflect composition, not separately measured local need.
- **Evidence available**: The executed correlations of `pct_adults`, sampled below:
  - Tract level (2,784 tracts): food_insecurity ~ lack_of_reliable_transportation 0.992; food_insecurity ~ received_food_stamps 0.988; received_food_stamps ~ utility_shutoff_threat 0.987; food_insecurity ~ housing_insecurity 0.986; lowest pair loneliness ~ received_food_stamps 0.752.
  - Tract Spearman, food stamps ~ transportation: 0.988.
  - County level (159 counties): range 0.758 (loneliness ~ received_food_stamps) to 0.995 (food_insecurity ~ lack_of_reliable_transportation).
  - Gold equals bronze on every row, so this is the source's property, not a transform defect.
- **Why uncertain**: This is a general property of every PLACES category, and `limitations` already says a figure "is not a survey result for that tract or county". Whether a sentence about cross-measure relationships is worth adding to the shared prose, or a Data Talk analysis guard is needed for modeled estimates, is an owner call that spans all PLACES topics. I did not check whether the sibling categories are as collinear.
- **Location**: `src/etl/health/cdc_places/_places.py` `limitations()` / `usage()` (shared), or Data Talk's analysis dispatch for model-based topics.
- **If confirmed, suggested fix**: Add to the shared `limitations`: "Because one model built from each area's population make-up produces every measure, the measures rise and fall together across places (here, tract correlations of 0.75–0.99): a relationship between two PLACES measures is largely built into the model, not evidence that one need drives another."

## Notes

- `schema_hash` `8023d35f3058adba7245766c7fca2a0c7fea630d50e51be4b48c492a21a09e2b`; contract version 1.0.0; validation 22 pass / 0 fail / 0 warning; manifest: 0 read-loss events, 0 masks, 0 unmapped values.
- Risk hypotheses:
  1. Asian/PI: N/A (no demographic column).
  2. Rename typo: PASS (NULL sweep clean; one era).
  3. Sentinel year: PASS (year from the bronze column, pinned).
  4. Derived aggregation: N/A (none derived; the county-vs-tract screen found no swap).
  5. Dedup inversion: N/A (no overlap; no-op dedup).
  6. Mutual exclusivity: N/A.
  7. Semantic mapping: PASS (7/7 against CDC names and definitions).
- External checks (fetched 2026-10-28): CDC PLACES Health-Related Social Needs measure definitions (time frames, response cut-offs, "All Adults", CDC's housing-insecurity caveat "does not include housing and neighborhood safety, housing quality, crowding, or residential stability", all matching `MEASURE_DEFINITIONS`); CDC BRFSS "2023 Modules by State" (Georgia LLCP2023 includes "Social Determinants").
- Scratch scripts: `data/_scratch/review_hrsn_claude/` (`full_compare.py`, `extremes.py`, `plaus.py`).
- Fix 1 lives in the shared helper. The sibling `risk_behaviors` (all-adults category, being built in this checkout) would pick up the same correction; its files were not touched.
