# Data Review: chronic_conditions

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold is a faithful copy of bronze: a full join of every gold row to its bronze source rows (33,407 tract crude rows; 1,908 county crude + 1,908 county age-adjusted rows) finds 0 missing, 0 extra and 0 value mismatches in all six metric columns and in `year`. The `measure` recode (12 entries) is semantically correct, the row counts reconcile exactly (bronze = gold + filtered in both data years), and validation passed 22/22. v1 parity: N/A (no v1 baseline for the health domain). No Required Fixes. One LOW judgment item: CDC's county and tract estimates are not consistent with each other (121 of 1,908 county estimates fall outside the range of their own tracts' estimates, by up to 7.6 points for all_teeth_lost), and the contract does not say so.

## Manifest Verification

Preconditions: transform mtime 2026-10-28T08:12:33Z, `_places.py` mtime 08:19:18Z, manifest `generated_at` 08:19:26Z, `_validation.json` 08:20:24Z → FRESH. `passed: true`. No `read_loss` section (0 events). Bronze freshness gate: `PASS: all 4 bronze file checksums match; no unanalyzed files`.

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| measure | 12 | 12 (all 12 HLTHOUT measureids the structure doc lists) | 0 | PASS |

`gold_values_produced` (12) equals the contract `enum` (12) as sets; enum order is CDC's measureid order with `arthritis` (a 2023 measure) first.

Full map review (`measureid` → gold `measure`; CDC full name checked on every bronze row by `_check_measure_pins`):

| bronze | gold | CDC full name (bronze `measure`) | correct? |
|--------|------|-----------------------------------|----------|
| ARTHRITIS | arthritis | Arthritis among adults | Yes |
| BPHIGH | high_blood_pressure | High blood pressure among adults | Yes |
| CANCER | cancer_non_skin_or_melanoma | Cancer (non-skin) or melanoma among adults | Yes (purpose's "other than non-melanoma skin cancer" is the right reading) |
| CASTHMA | current_asthma | Current asthma among adults | Yes |
| CHD | coronary_heart_disease | Coronary heart disease among adults | Yes |
| COPD | copd | Chronic obstructive pulmonary disease among adults | Yes |
| DEPRESSION | depression | Depression among adults | Yes |
| DIABETES | diagnosed_diabetes | Diagnosed diabetes among adults | Yes |
| HIGHCHOL | high_cholesterol | High cholesterol among adults who have ever been screened | Yes (population "adults who have ever had their cholesterol checked" stated in limitations / non_additive) |
| OBESITY | obesity | Obesity among adults | Yes |
| STROKE | stroke | Stroke among adults | Yes |
| TEETHLOST | all_teeth_lost | All teeth lost among adults aged >=65 years | Yes (population "adults 65 and older" stated) |

2e Asian/PI conflation: N/A, no `demographic` column (validator: "No demographic column (skipped)").
2f Demographic mutual exclusivity: N/A, no `demographic` column.

Row-count reconciliation (manifest `row_counts`, cross-checked against the bronze doc's per-year/per-category counts):

| year | bronze | gold | filtered | other_places_category | age_adjusted_row_pivoted_into_crude_row | check |
|------|--------|------|----------|-----------------------|-------------------------------------------|-------|
| 2022 | 15,509 (tract 13,919 + county 1,590) | 2,942 (159 county + 2,783 tract) | 12,567 | 12,408 | 159 | 2,942 + 12,567 = 15,509 ✓ |
| 2023 | 108,570 (tract 97,440 + county 11,130) | 32,373 (1,749 county + 30,624 tract) | 76,197 | 74,448 | 1,749 | 32,373 + 76,197 = 108,570 ✓ |
| total | 124,079 | 35,315 | 88,764 | 86,856 | 1,908 | ✓ |

Actual parquet rows (4 files: `year=2022/{counties,tracts}.parquet`, `year=2023/{counties,tracts}.parquet`): 35,315 = manifest `total_gold`. Bronze HLTHOUT rows: tract 33,407 crude (2,784 × 12 − 1), county 3,816 = 1,908 crude + 1,908 age-adjusted, matching the structure doc's "HLTHOUT Health Outcomes (33,407 / 3,816)".

## Column Coverage

| bronze column | gold column | status |
|---------------|-------------|--------|
| year | year | MAPPED (per row, Int32; 2022 TEETHLOST, 2023 the rest) |
| stateabbr, statedesc | — | CORRECTLY EXCLUDED (constant; guarded = GA / Georgia) |
| countyname (tract file) | — | CORRECTLY EXCLUDED (dimension attribute; checked against tracts dim `county_name`) |
| countyfips (tract file) | — | CORRECTLY EXCLUDED (tracts dim carries it; checked equal) |
| locationname | — | CORRECTLY EXCLUDED (= GEOID on tracts, county name on counties; both checked) |
| datasource | — | CORRECTLY EXCLUDED (constant BRFSS; guarded) |
| category, categoryid | — | CORRECTLY EXCLUDED (routing; label checked against pin) |
| measureid | measure | MAPPED |
| measure, short_question_text | — | CORRECTLY EXCLUDED (pinned verbatim; full name quoted in the `measure` description) |
| data_value_unit | — | CORRECTLY EXCLUDED (constant %; guarded) |
| data_value_type, datavaluetypeid | (column split) | MAPPED by pivot: CrdPrv → `pct_adults` trio, AgeAdjPrv → `pct_adults_age_adjusted` trio. Deviates from the structure doc's proposed `prevalence_type` categorical; deliberate wide-form decision (same-event variants, §2a criterion 4), tidy_format check passes |
| data_value | pct_adults / pct_adults_age_adjusted | MAPPED (/100, round 3) |
| low_confidence_limit | pct_adults_ci_lower / pct_adults_age_adjusted_ci_lower | MAPPED (structure doc proposed `_ci_low`; `_ci_lower` matches the cancer topics' naming) |
| high_confidence_limit | pct_adults_ci_upper / pct_adults_age_adjusted_ci_upper | MAPPED |
| data_value_footnote_symbol, data_value_footnote | — | CORRECTLY EXCLUDED (100% NULL; a non-NULL footnote stops the run) |
| totalpopulation, totalpop18plus | — | CORRECTLY EXCLUDED (context, not components; deliberate) |
| geolocation | — | CORRECTLY EXCLUDED |
| locationid | county_fips (county rows) / tract_geoid (tract rows) | MAPPED |

No gold column lacks a bronze source (no fabrication). `_places.EXPECTED_COLUMNS` pins the exact column set per file, so a renamed source column stops the run instead of NULLing silently.

Contract prose fidelity (contradictions only, against the structure doc and the Socrata metadata JSON): none found. Checked: year range 2022–2023 and the per-measure BRFSS year (metadata: "2022 BRFSS data for 5 measures (all teeth lost, ...)"); no suppression (bronze footnotes 100% NULL); percent scale /100 and "rounded to 0.1 percentage point" (all 3 value columns in all 37,223 HLTHOUT bronze rows have exactly one decimal); "CDC cautions against using them to evaluate programs or policies" (metadata: "users are cautioned against using these estimates for program or policy evaluations"); "Census 2023 county population estimates among the county model's inputs and the 2020 Census among the tract model's" (county metadata: "Census Bureau 2023 county population estimate data"; tract metadata: "Census Bureau 2020 population data"); 2,784 of 2,796 tracts; the tracts dimension does carry `county_fips`, `tract_name` and `population_2020` as `usage` and `limitations` say.

## Value-Level Spot Checks

Exhaustive check first: every gold row joined to bronze on (geography, measure, value type). Executed output:

```
tract: gold 33407 bronze 33407 joined 33407 gold-only 0 bronze-only 0
tract mismatches: {'pct_adults': 0, 'pct_adults_ci_lower': 0, 'pct_adults_ci_upper': 0} year mismatch 0 aa non-null on tract 0 county_fips non-null 0
county: gold 1908 bronze crude 1908 bronze aa 1908 joined 1908 gold-only 0 bronze-only 0
county mismatches: {'pct_adults': 0, 'pct_adults_ci_lower': 0, 'pct_adults_ci_upper': 0, 'pct_adults_age_adjusted': 0, 'pct_adults_age_adjusted_ci_lower': 0, 'pct_adults_age_adjusted_ci_upper': 0} year mismatch 0 tract_geoid non-null 0
exact float equality tract pct_adults: 0   (rows where gold != round(bronze/100, 3))
```

Extreme rows (global max/min of every metric), bronze line quoted → gold:

| metric extreme | bronze (file:line) | expected | gold | verdict |
|----|----|----|----|----|
| `pct_adults` / both crude bounds MAX | tract:51524 `"2023",...,"Fulton","13121","13121003700",...,"High blood pressure among adults","%","Crude prevalence","72.8",,,"69.7","75.7","191","178",...,"BPHIGH","CrdPrv"` | 2023, tract 13121003700, high_blood_pressure, 0.728 / 0.697 / 0.757, AA NULL | 2023, 13121003700, high_blood_pressure, 0.728 / 0.697 / 0.757, AA NULL | MATCH (tiny tract: 178 adults, 0.035 sq mi; extreme but conceivable, preserved) |
| `pct_adults` / both crude bounds MIN | tract:13959 `"2023",...,"Chattahoochee","13053","13053020201",...,"Stroke among adults","%","Crude prevalence","0.5",,,"0.4","0.6",...,"STROKE","CrdPrv"` | 0.005 / 0.004 / 0.006 | 0.005 / 0.004 / 0.006 | MATCH (Fort Moore area) |
| `pct_adults_age_adjusted` + AA lower MAX | county:5528–5529 Hancock `"13141"` BPHIGH Crude `"53.0",,,"48.1","57.2"`; Age-adjusted `"46.7",,,"41.8","51.0"` | 0.53/0.481/0.572; AA 0.467/0.418/0.51 | 0.53/0.481/0.572; AA 0.467/0.418/0.51 | MATCH (no crude/AA swap: AA < crude in an older county) |
| AA trio MIN | county:4636–4637 Forsyth `"13117"` STROKE Crude `"2.4",,,"2.1","2.7"`; Age-adjusted `"2.2",,,"1.9","2.5"` | 0.024/0.021/0.027; AA 0.022/0.019/0.025 | same | MATCH |
| AA upper MAX | county:9586–9587 Randolph `"13243"` OBESITY Crude `"45.6",,,"36.2","54.3"`; Age-adjusted `"46.5",,,"37.3","55.3"` | 0.456/0.362/0.543; AA 0.465/0.373/0.553 | same | MATCH |

Ordinary traces, one per data year:

| trace | bronze | gold | verdict |
|----|----|----|----|
| 2022 tract (TEETHLOST) | tract:94079 `"2022",...,"Paulding","13223","13223120108",...,"All teeth lost among adults aged >=65 years","%","Crude prevalence","12.6",,,"10.2","15.2",...` | year 2022, tract 13223120108, all_teeth_lost, 0.126 / 0.102 / 0.152, AA NULL | MATCH (year from the row, 2022, not the file's 2025 release) |
| 2023 county (CHD) | county:656–657 Ben Hill `"13017"` Crude `"9.0",,,"7.9","10.1"`; Age-adjusted `"7.2",,,"6.4","8.0"` | 2023, 13017, coronary_heart_disease, 0.09/0.079/0.101, AA 0.072/0.064/0.08 | MATCH |
| 2023 county (COPD) | county:10746–10747 Terrell `"13273"` Crude `"11.6",,,"10.1","13.3"`; Age-adjusted `"9.4",,,"8.2","10.7"` | 2023, 13273, copd, 0.116/0.101/0.133, AA 0.094/0.082/0.107 | MATCH |
| documented gap | `grep -cE '"13053020206".*"TEETHLOST"'` → `0`; the tract's 11 other HLTHOUT rows present (e.g. tract:14079 Stroke `"0.6",,,"0.5","0.6"`) | 11 rows for 13053020206, no all_teeth_lost row | MATCH (missing estimate, no row, not a zero) |

Interval edge cases: crude bound equal to its estimate on exactly 3 rows (13053020206, 13121001702, 13179010102, all stroke; e.g. bronze `"0.6",,,"0.5","0.6"`), as the transform docstring states; 0 on the age-adjusted trio.

Crude vs age-adjusted sanity (county rows, mean AA/crude ratio): 0.83–0.91 for the age-related conditions (CHD 0.83, cancer 0.834, stroke 0.853, arthritis 0.871, BP 0.907), 1.004 for obesity, 1.022 for all_teeth_lost: the expected direction for Georgia counties older than the 2000 U.S. standard, so no crude/AA column swap.

4c Sentinel year-attribution: PASS. Year-bearing literals in transform.py are pins (`EXPECTED_MEASURE_YEARS`, `EXPECTED_ROWS_BY_YEAR`) and prose; `year` comes from each bronze row's `year` column (`pl.col("year").cast(pl.Int32)`, strict), checked against the per-measure pin on every row. Traced: TEETHLOST row above is 2022 in bronze and gold.

4d Aggregate-row reconciliation: no derived rows (county rows come from the county file; no state row). Feasibility screen (county estimate vs its own tracts): for the 11 2023 measures the county crude estimate tracks the 18+-population-weighted mean of its tracts (correlation 0.977–0.995, mean difference −0.21 to +0.02 points), so no county/tract misassignment or measure swap. But 121 of 1,908 county estimates lie outside the [min, max] of their tracts' estimates (2023 measures: at most 1.7 points outside, median 0.2–0.8; all_teeth_lost: 18 counties, up to 7.6 points outside, e.g. Barrow county:558 `"9.0",,,"7.1","11.0"` while its 18 tracts run 10.8 (tract 13013180401) to 24.4). Gold reproduces bronze exactly, so this is the source (separate county and tract model runs on different population inputs), not a transform defect → Judgment Call 1.

4e Dedup tie-break: N/A. One release, no overlap years; the full join is 1:1 on every key (no duplicate geography × measure × value type in bronze; `_check_geography` would stop the run). `deduplicate_by_levels` is a no-op (gold 35,315 = bronze crude rows 35,315).

4f Suppression semantics: N/A. Bronze footnote columns are 100% NULL in all HLTHOUT rows (`footnote non-null: 0` in both files) and no value is NULL or non-numeric; there is no suppressed cell to trace.

## Validation Cross-Read

`_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema` ("All 4 parquet file(s) match the contract"), `contract_quality_sql` ("All 17 contract quality checks pass"), `grain_uniqueness` (one row per (year, county_fips, tract_geoid, measure)), and `foreign_keys` ("county_fips -> counties: all 159 keys resolve", "tract_geoid -> tracts: all 2784 keys resolve") all pass. `geography_nulling` passes for counties and tracts.

schema_hash: `0ca1c7a7f7c03917998c40e24bb54474ddec90d8e2ee2aa5c00c3e1dbb6d9b14`.

§4b masking audit: no `_null_*` helpers in transform.py or `_places.py`; no `masked_values` section in the manifest. Correct: every value is in 0–100, and an off-scale, NULL or non-numeric value stops the run in `_cast_values` instead of being masked. Unit bounds (`proportion` → [0,1]) are enforced by the six `*_within_unit_interval` checks.

§15b coverage judgment: PASS. Authored checks cover each estimate inside its 95% interval (crude and AA), the AA trio NULL on every tract row and present on every county row, the crude trio on every row, exactly one geography key per row (no state row), the BRFSS year per measure, the full county grid (159 × 12), the full tract grid (2,784 × 12, special-use tracts absent, the one documented gap), and the year floor. I found no missing cross-column invariant (there are no counts, components or totals to reconcile).

v1 parity (Step 5d output verbatim):

```
DIFFERS from v1
  v1:  None
  now: b9797a12e4ca3ac254a02bdb9f1ff18bc20f7a7364d2af0ad1f3e0c685170ee0
```

`docs/rebuild/v1-baseline.yaml` has no `health/` entry (0 matches): N/A, no v1 baseline. The "DIFFERS" line only reflects the missing entry.

## Cross-Era Consistency

One era (the 2025 release, both files). No overlap years.

Cross-year NULL sweep (Step 3c): no FLAG and no INVESTIGATE lines. The age-adjusted trio is 94.6% NULL in both years (below the 0.95 threshold); split by level it is 0 NULL on all 1,908 county rows and 100% NULL on all 33,407 tract rows, the designed pattern (`null_meaning` set).

Year-over-year continuity (Step 3d): N/A. The two `year` values hold disjoint measures (2022 = all_teeth_lost only; 2023 = the other 11), so no measure has two years and there is no series to compare. `year_meaning` says exactly this.

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | `EXPECTED_COLUMNS` pins the exact column set per file; any change stops the run |
| Era routing | PASS | One era; files pinned per level (`RELEASE_FILES`); tract file may carry only CrdPrv (`VALUE_TYPES_BY_LEVEL`) |
| Filter logic logged + justified | PASS | `other_places_category` (86,856) and `age_adjusted_row_pivoted_into_crude_row` (1,908) on the manifest; bronze = gold + filtered per year |
| Normalization map completeness | PASS | 12/12 HLTHOUT measureids; `replace_strict` would raise on an unknown id; labels and year pinned per row |
| `strict=False` casts | PASS | Only `_cast_values` (value columns); every resulting NULL stops the run, so no silent coercion |
| Dedup keys + tie-break | PASS | Per-level keys; no-op (verified 1:1) |
| Year extraction | PASS | Per row from bronze `year`; pinned per measure; re-checked on gold (`check_gold`) and in contract SQL |
| County crude/AA pairing | PASS | `to_gold` stops on an unpaired county crude or AA row |
| Rounding | PASS | `(x/100).round(3)`; bronze has exactly one decimal, so it removes float noise only (0 rows differ from `round(bronze/100,3)`) |
| §4b masks (Step 5b) | PASS (none needed) | See Validation Cross-Read |
| `_places.py` (shared) | PASS for this topic | Nothing found that would be wrong for every category; manifest `files_processed` records each file under its latest data year (2023) while bronze rows are recorded per data year, as the code comment says |

## NEEDS_JUDGMENT

### Judgment Call 1: County and tract estimates disagree; the contract does not say so
- **Severity if confirmed**: LOW
- **Suspicion**: `usage` and the `pct_adults` description say crude prevalence is published for tracts and counties "so tract and county rows compare on it", and `limitations` says "never average tract figures into a county (use the county row)". Nothing warns that a county's figure need not sit within its own tracts' figures. A user (or Data Talk) comparing a tract with its county, or reading a county's tracts as its breakdown, can see contradictory numbers. The worst case is all_teeth_lost.
- **Evidence available**: 121 of 1,908 county estimates lie outside the [min, max] of their tracts' crude estimates. For the 2023 measures the gap is small (median 0.2–0.8 points, max 1.7). For all_teeth_lost (2022) 18 counties are outside, by up to 7.6 points: Barrow (13013) county `"9.0",,,"7.1","11.0"` (county:558) while its 18 tracts run 10.8 to 24.4; Baker (13007) county 29.6 vs tracts 22.6–24.0. County-vs-tract correlation is 0.977–0.995 for the 2023 measures and 0.845 for all_teeth_lost. Gold equals bronze on every row, so this is CDC's data. The metadata gives the two levels different population inputs ("Census Bureau 2023 county population estimate data" vs "Census Bureau 2020 population data").
- **Why uncertain**: This is a property of the source, not a transform defect. Whether it needs a caveat is a product call. Part of the all_teeth_lost gap in my weighted-mean screen comes from weighting by 18+ population, not 65+, but the outside-the-range finding does not depend on weights.
- **Location**: `_places.limitations()` / `_places.usage()` (shared prose, so the caveat would reach every PLACES category topic; the sibling topics should show the same pattern).
- **If confirmed, suggested fix**: Add one sentence to `limitations`, for example: "CDC models county and tract estimates separately (county estimates use 2023 county population estimates, tract estimates the 2020 Census), so a county's figure can fall outside the range of its own tracts' figures (most often for all_teeth_lost); compare a tract with other tracts, and a county with other counties." Optionally soften "tract and county rows compare on it" in `usage` and the `pct_adults` description.

## Notes

- schema_hash `0ca1c7a7f7c03917998c40e24bb54474ddec90d8e2ee2aa5c00c3e1dbb6d9b14`; validation 22 pass / 0 fail / 0 warning; contract quality SQL 17/17; gold sha256 (approve-topic function) `b9797a12e4ca3ac254a02bdb9f1ff18bc20f7a7364d2af0ad1f3e0c685170ee0`.
- The orchestrator's design choices were reviewed and are implemented as described:
  - **Wide crude + age-adjusted:** both trios match bronze on every row.
  - **AA on county rows only:** NULL on all tract rows, with `null_meaning`.
  - **Key metric:** `pct_adults` is crude prevalence and is never NULL.
  - **`measure`:** no total; declared `non_additive`.
  - **`year`:** the BRFSS year per measure, pinned three ways; `year_meaning` is truthful, and the `year` description never pairs "N-year" with "overlap".
  - **No state row and no population columns.**

  I agree with each choice. Using crude as the key metric means default county comparisons in the Explorer and Data Talk show burden rather than age-standardized rates, and `usage` says when to use the age-adjusted column.
- MCP `recommended_query` pins values through `value_coverage` (src/mcp/planning.py). That keeps a `year=2023` pin from suggesting all_teeth_lost. I did not test serving behavior (the topic is not served).
- The 12 tracts without estimates all have `population_2020` = 0 in the tracts dimension (9800 special-use and 9900 water tracts). So the purpose's "every Georgia county and census tract" holds for every populated tract, and `limitations` lists the 12 by GEOID. This is not a contradiction.
- Bronze structure doc imprecision (shared doc, not gold): it lists `totalpopulation` as "Census 2020" for both files. The county metadata says "Total population of census 2023 estimates" (Fulton county `totalpopulation` 1,079,105 is the 2023 estimate). Neither column reaches gold, and the contract states the vintages correctly.
- Cosmetic, shared prose: the `non_additive` reason's "(an adult can have two conditions, or two needs)" mentions "needs", which fits the social-needs topic but not this one. The `source` text "with the CDC Foundation" omits that the metadata names the Robert Wood Johnson Foundation as funder "in conjunction with the CDC Foundation". Neither is a contradiction.
- Scratch scripts used for this review are in the session scratchpad, outside the repo.
