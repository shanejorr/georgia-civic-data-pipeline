# Data Review: adolescent_immunization_coverage

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a faithful copy of bronze. I rebuilt every expected gold row from the 8 HTML reports with my own extractor, which locates sections by their `<div id>` and not by the shared helper's `<h1>` text. All 13,104 rows match, with no row missing on either side, 0 share mismatches, 0 count mismatches and 0 flag mismatches. Every categorical map is semantically right, and the transform's design choices hold up on the evidence (race and ethnicity kept off the `demographic` FK, UNKNOWN county dropped, district table left out, boolean flag, the `non_additive` declarations, the denominator-only component, no `year_meaning`).

There is one MEDIUM required fix, to contract prose. The statewide `num_adolescents` is presented as Georgia's adolescents, but it is a count of registry records, about 1.4 to 1.6 times Georgia's 13-17 population. There are two judgment calls: an unexplained drop in records in the 2025 report, and whether the platform's age-breakdown cut applies to `birth_year`. v1 parity: N/A, since health has no v1 baseline.

## Manifest Verification

Preconditions: FRESH. Transform mtime 2026-10-28T05:24:33Z is before the manifest's `generated_at` of 05:27:16Z, and validation ran at 05:27:59Z. `_validation.json` has `passed: true` (22 pass, 0 fail, 0 warning). The manifest has no `read_loss` section, so there were 0 read-loss events: every DT widget reported `raw_rows == parsed_rows`. `check_bronze_freshness.py` reports "PASS: all 8 bronze file checksums match; no unanalyzed files".

| Column | Entries | Bronze seen | Unmapped | Gold values = contract enum? | Status |
|---|---|---|---|---|---|
| vaccine | 18 (9 table headers + 9 chart labels) | 18 | 0 | 9 = 9 | PASS |
| race | 7 | 7 | 0 | 7 + `all` = enum | PASS |
| ethnicity | 3 | 3 | 0 | 3 + `all` = enum | PASS |
| birth_year | 12 (identity, per report) | 12 (2001-2012) | 0 | 12 + `all` = enum | PASS |
| insurance_type | 7 | 7 | 0 | 7 + `all` = enum | PASS |
| county_fips | 159 | 159 | 0 | FK to the counties dimension (159 resolve) | PASS |
| is_population_mismatch | 2 | 2 (`""`, `*`) | 0 | boolean | PASS |

**2a Completeness.** Every value listed in the structure doc's Categorical Columns table appears in `bronze_values_seen`: the 7 races, 3 ethnicities, 7 insurance types, the birth years "5 consecutive years ending report year − 13" (2001-2012 over 2018-2025), and the flag values `*` / `""`.

**2b Semantic review of every entry.**

- vaccine (table headers): Adolescent Series → adolescent_series ✓; Tdap → tdap ✓; IPV → ipv ✓; MMR → mmr ✓; HepB → hepb ✓; Var → varicella ✓ (the abbreviations note says "Var = varicella"); MenACWY → menacwy ✓; HPV → hpv ✓; HepA → hepa ✓.
- vaccine (chart labels): "Adolescent Series (1 Tdap, 3 IPV, 2 MMR, 2 HepB, 2 Var, 1 MenACWY)" → adolescent_series ✓; "Tetanus, diphtheria, & acellular pertussis (Tdap)" → tdap ✓; "Poliovirus (IPV)" → ipv ✓; "Measles, mumps, rubella (MMR)" → mmr ✓; "Hepatitis B (HepB)" → hepb ✓; "Varicella (Var)" → varicella ✓; "Meningococcal serogroup A, C, W, Y (MenACWY)" → menacwy ✓; "Human papillomavirus (HPV)" → hpv ✓; "Hepatitis A (HepA)" → hepa ✓. The chart's bar order differs from the table's column order; my extractor matched chart bars by the parenthesized abbreviation and got the same result.
- race: American Indian or Alaska Native → native_american ✓; Asian → asian ✓; Black or African-American → black ✓; Native Hawaiian or Other Pacific Islander → pacific_islander ✓; Other Race → other ✓; Unknown → unknown ✓; White → white ✓.
- ethnicity: Hispanic or Latino → hispanic ✓; Not Hispanic or Latino → not_hispanic ✓; Unknown → unknown ✓.
- insurance_type: Multiple Insurance Types → multiple_insurance_types ✓; Only Insured without Vaccine Coverage → only_insured_without_vaccine_coverage ✓; Only Private → only_private ✓; Only Public → only_public ✓; Uninsured → uninsured ✓; Unknown → unknown ✓; Any Public Insurance → any_public_insurance ✓.
- birth_year: the identity map is pinned to `year−17 … year−13` and checked per report (2025: bronze `"Birth Year": 2008 … 2012` → '2008' … '2012') ✓.
- county_fips: I matched all 159 capitalized DPH names independently against the upper-cased `county_name` of `data/gold/_dimensions/counties.parquet`, and every gold FIPS agrees (DEKALB → 13089, BEN HILL → 13017, MCDUFFIE → 13189 and the rest) ✓.
- is_population_mismatch: `*` → true, `""` → false ✓. The note under the county table says "If there is an asterisk (*) in the flag column, the number of adolescents assigned to the county based on GRITS is at least 20% different than the number of expected children aged 19 through 35 months".

**2d Unmapped:** 0 in every column.

**2e Asian/PI conflation (Risk 1): PASS, split convention.** The 2e script prints `SKIP: no demographic column`, because race is the topic-local `race` column. The structural test is decisive. Bronze publishes "Native Hawaiian or Other Pacific Islander" as its own row in every year (2022: `"Total by Race": "1,195"`, series 72.9%), and the structure doc says "Asian / Pacific Islander: split pair published … no combined row". Gold has `asian` and `pacific_islander`, and no `asian_pacific_islander`. The seven race rows sum exactly to N: 2018 race sum 1,094,882 = N 1,094,882; 2025 race sum 1,014,890 = N 1,014,890.

**2f Mutual exclusivity (Risk 6): PASS, single convention.** There is no rollup alongside a split anywhere. Race, ethnicity and birth year each partition N exactly (checked above and by the contract check `statewide_breakdowns_sum_to_georgia`). The one overlap in the data, `any_public_insurance`, is declared `non_additive`.

**Row-count reconciliation (3a/3b).**

| Year | Bronze rows | Filtered (explicit) | Gold rows | Expected (202 − 20) × 9 |
|---|---|---|---|---|
| 2018–2025 (each) | 202 | 20 (19 district + 1 UNKNOWN county) | 1,638 | 1,638 ✓ |
| Total | 1,616 | 160 | 13,104 | 13,104 ✓ |

The 202 bronze rows per year are the 201 table rows (race 7, ethnicity 3, birth year 5, insurance 7, district 19, county 160) plus the Georgia Totals chart, counted as one wide row. My extractor independently found 210 records per year (201 table rows + 9 chart bars), 1,680 in total. The actual parquet row count is 13,104, which equals the manifest's `total_gold` of 13,104 ✓. Expansion is a constant 8.109 every year, so there are no outliers.

## Column Coverage

| Bronze column (table) | Gold column | Verdict |
|---|---|---|
| Chart label / text / title N (Georgia Totals) | vaccine / pct_up_to_date / num_adolescents (the state all row) | MAPPED |
| Race, Total by Race | race, num_adolescents | MAPPED (topic column, not the `demographic` FK: judged correct below) |
| Ethnicity, Total by Ethnicity | ethnicity, num_adolescents | MAPPED (same) |
| Birth Year, Total by Birth Year | birth_year, num_adolescents | MAPPED |
| Insurance Type, Total by Insurance Type | insurance_type, num_adolescents | MAPPED |
| County, Total by County, Flag | county_fips, num_adolescents, is_population_mismatch | MAPPED |
| 9 vaccine % columns (every table) | vaccine (unpivoted) / pct_up_to_date | MAPPED |
| County table `District` | — | CORRECTLY EXCLUDED (health district is planned as a counties-dimension attribute, `src/etl/health/CLAUDE.md`) |
| District table (all columns) | — | CORRECTLY EXCLUDED. Fully derivable from the county rows: for every year, each district's `Total by District` equals the sum of its member counties exactly (0 mismatches over 8 × 19 districts), the count-weighted county shares are within 0.00093 of the district share (rounding), and district "Unknown" contains only county UNKNOWN |
| UNKNOWN county row | — (county rows); counted in every statewide row | CORRECTLY EXCLUDED (no FIPS; 49.8–58.2% of N; documented in `limitations` and recoverable as state N − county sum) |

No gold column lacks a bronze source. Header coverage is enforced as an exact match per table (`EXPECTED_HEADERS`), so no column can be silently dropped.

**Contract prose fidelity** (checked against the structure doc and the report text). The following agree:

- year range 2018-2025;
- no suppression ("Suppression Markers: None");
- 0-1 scale, published to 0.1 point;
- the split Asian/PI convention;
- the series definition: 2 HepB per the methods text and chart label; the table notes say "3 doses HepB", and the contract states both;
- the HPV dose rule;
- the insurance definitions, quoted from DPH's note ("Any Public Insurance indicates at least one vaccine dose was covered by public insurance");
- the flag note's template error;
- "Reports before 2018 sampled 7th graders" (DPH: "a number of 7th grade students were randomly sampled");
- the data-cleaning exclusions in the `num_adolescents` description.

Every load-bearing numeric claim checks out:

- 75–135 flagged counties (manifest: 82, 75, 75, 82, 93, 105, 130, 135);
- smallest group 44 (Taliaferro 2025);
- unknown race and unknown ethnicity "far lower" (2025: 16.4% and 19.5%);
- `any_public_insurance` < `only_public` + `multiple_insurance_types` every year (gap 78,902–92,748);
- "series never exceeds Tdap, IPV, MMR, varicella or MenACWY": 0 violating groups out of 1,456.

My own check supports the flag claims "by our check the flags fit the adolescent population" and "mostly counties whose registry count falls short". Against ACS 2020-2024 county population aged 5-17 × 5/13, the rule |GRITS/pop − 1| ≥ 0.2 reproduces DPH's flag for 154 of 159 counties in 2024 and 2025 (122 in 2018), and 127 of the 130 counties flagged in 2024 fall short. Contradictions and omissions are listed under Required Fixes and NEEDS_JUDGMENT.

## Value-Level Spot Checks

The full independent rebuild is a 100% check. My scratch extractor (`data/_scratch/review_adolescent_immunization_bronze.parquet`) rebuilt the 13,104 expected rows and joined them to gold on the full grain. Output: `expected rows 13104 gold rows 13104 / only in expected: 0  only in gold: 0 / pct mismatches: 0  count mismatches: 0  flag mismatches: 0 / tract_geoid non-null: 0`. The traces below quote bronze for the extremes and ordinary entities.

**4a Extreme rows (first)**

| Metric extreme | Bronze (file, table, row) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max pct (1.0) | 2021 `Data by County`: `"County": "GLASCOCK", "Total by County": "129", "Flag": "*", … "HepB": "100.0%"`; the same in 2022 and in 2023 (`"Total by County": "110" … "HepB": "100.0%"`) | 13125 / hepb = 1.0, n = 129, flag true | 1.0, 129, true (2021); 2023: 1.0, 110 | MATCH (a real 100%, not a scale error) |
| Global min pct (0.041) | 2025 `Data by Insurance Coverage`: `"Insurance Type": "Only Insured without Vaccine Coverage", "Total by Insurance Type": "2,152", "Adolescent Series": "13.4%", … "HPV": "4.1%", "HepA": "61.3%"` | state, insurance_type = only_insured_without_vaccine_coverage, hpv = 0.041, series 0.134, hepa 0.613, n = 2,152 | 0.041 / 0.134 / 0.613, n = 2,152, flag NULL | MATCH (the per-year minimum is this row in all 8 years: 0.057 … 0.041) |
| Min count (44) | 2025 `Data by County`: `"County": "TALIAFERRO", "Total by County": "44", "Flag": "*", "Adolescent Series": "70.5%", … "HPV": "43.2%", "HepA": "93.2%"` | 13265, n = 44, series 0.705, hpv 0.432, hepa 0.932, flag true | 44, 0.705, 0.432, 0.932, true | MATCH |
| Max count (1,133,110) | 2021 chart title `"… Georgia 2021, N = 1,133,110"`; bars `"Adolescent Series (…)", "value": 63.3, "text": "63.3%"`, `"Human papillomavirus (HPV)", "value": 36, "text": "36.0%"`, `"Hepatitis A (HepA)" … "82.9%"` | state all row, n = 1,133,110, series 0.633, hpv 0.36, hepa 0.829 | 1,133,110, 0.633, 0.36, 0.829 | MATCH |

**4b Ordinary entities** (one era, several entities)

- 2021 Fulton. Bronze: `"District": "District 3-2 Atlanta", "County": "FULTON", "Total by County": "42,750", "Flag": "*", "Adolescent Series": "57.7%", "Tdap": "66.9%", "IPV": "86.7%", "MMR": "82.1%", "HepB": "94.8%", "Var": "81.7%", "MenACWY": "67.6%", "HPV": "35.6%", "HepA": "84.6%"`. Gold 13121: series 0.577, tdap 0.669, ipv 0.867, mmr 0.821, hepb 0.948, varicella 0.817, menacwy 0.676, hpv 0.356, hepa 0.846, n = 42,750, flag true. MATCH.
- 2018 DeKalb. Bronze: `"County": "DEKALB", "Total by County": "31,853", "Flag": "*", "Adolescent Series": "57.9%", … "HepA": "63.5%"`. Gold 13089: 0.579 … 0.635, n = 31,853, true. MATCH.
- 2018 Ben Hill (two-word name, unflagged). Bronze: `"County": "BEN HILL", "Total by County": "961", "Flag": "", "Adolescent Series": "77.9%", … "Var": "92.6%"`. Gold 13017: 0.779, varicella 0.926, n = 961, false. MATCH.
- 2022 race black (statewide breakdown). Bronze: `"Race": "Black or African-American", "Total by Race": "348,368", "Adolescent Series": "69.0%", "Tdap": "78.0%", … "HPV": "41.0%", "HepA": "90.8%"`. Gold: race = black, the other three at all, 0.69 / 0.78 / 0.41 / 0.908, n = 348,368, flag NULL. MATCH.
- 2025 birth year 2012. Bronze: `"Birth Year": 2012, "Total by Birth Year": "189,877", "Adolescent Series": "63.0%"`. DPH's Key Findings text says "adolescents born in 2012 (63%)". Gold birth_year '2012': 0.63, n = 189,877. MATCH.

**4c Sentinel year attribution (Risk 3): PASS.** `year` comes from the file name, pinned to the downloader's `YEARS = range(2018, 2026)`. Every table caption and chart title names the same year as its file (for example `"… by County, Georgia 2025, N = 1,014,890"` in the 2025 file; all 56 captions and titles checked). `_check_methods` also pins "aged 13 through 17 years in {year}" and the birth-date window. The only year values inside rows are the birth years, which stay in `birth_year` and are bounded by `birth_years_within_cohort`.

**4d Aggregate reconciliation (Risk 4): PASS.** The aggregates come from bronze, so I ran the feasibility screen.

- For every year, the race, ethnicity, birth-year, insurance (without Any Public), district and county + UNKNOWN partitions each sum exactly to N.
- Each partition's count-weighted share is within 0.000798 of the chart's state share; the bound is 0.001 because both sides are rounded to 0.1 point (manifest `max_weighted_share_deviation`).
- Every district total equals the sum of its member counties, and shares agree within 0.00093.
- Bounds: only_public ≤ any_public ≤ only_public + multiple in every year.

Nothing in gold is derived by summing, and no percentage is averaged.

**4e Dedup tie-break (Risk 5): N/A.** There is one report per year and no overlapping files. The collision guard and grain uniqueness pass, and the dedup step is a documented no-op.

**4f Suppression semantics: N/A.** DPH publishes no markers. My extractor parsed every percent cell with `float()` and every count with `int()` across all 1,680 bronze records with no exception, and gold has 0 NULL metrics (`metrics_never_null`).

## Validation Cross-Read

- `_validation.json`: passed, 22 pass, 0 fail, 0 warning. `contract_parquet_schema` (16 files), `contract_quality_sql` ("All 22 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` ("county_fips -> counties: all 159 keys resolve") all pass, as do geography nulling at the counties and states levels.
- Contract `schema_hash`: `376cb774a2324d764d4cd2a5b1e77365e440a5de610d581508581eef09cb1311`; version 1.0.0.
- **§4b masking audit: PASS (no masks).** transform.py has no `_null_*` helpers. `check_value_ranges` hard-fails on a share outside 0–1 or a count below 1 instead of masking, the manifest has no `masked_values` section, and the contract's range checks (`pct_up_to_date_within_unit_interval`, `num_adolescents_non_negative`) stay enforceable.
- **§15b coverage judgment: PASS.** The 14 authored checks cover:
  - the real invariants: partition sums, partition share against the state share, the Any Public bounds, county < state, one cohort count per group, nine vaccines per group, the series bounded by its same-dose components, one-way breakdowns, the birth-year window, 159 counties, and flag placement and constancy;
  - the structural facts.

  I looked for a missing obvious invariant and found none. Series ≤ hepb holds in all 1,456 groups (largest difference −0.141), but the check rightly leaves HepB out, because the series counts 2 doses and the hepb row 3.
- **v1 parity** (output verbatim): `v1 entry: False` / `DIFFERS from v1  v1: None  now: b784737521e7fc99efa011d96d958d5c7fedc8f962c154ed7feb3ba42cd7e552`. That is: N/A, no v1 baseline (the baseline predates the health domain).

## Cross-Era Consistency

- One era, 2018–2025. The methods text, with numbers masked, is identical across all 8 reports. The only text change is in Key Findings, where the lowest insurance group named is "insurance that did not cover vaccines" in 2022 against "unknown insurance coverage" in the other years; that is a data-driven sentence, not a method change.
- Cross-year NULL sweep: no column is about 100% NULL in some years only. `is_population_mismatch` is 12.64% NULL in every year (the 207 statewide rows of 1,638, by design). `tract_geoid` is 100% NULL by design: the health key shape, with `no_tract_rows` as its check.
- Year-over-year continuity of the state all row:
  - series 0.635, 0.641, 0.635, 0.633, 0.637, 0.637, 0.635, 0.650;
  - HepA rising from 0.655 to 0.904;
  - N 1,094,882 → 1,133,110 (2021) → 1,014,890 (2025).

  There are no jumps of 10x or more. **The 2024 → 2025 step breaks the pattern** (Judgment Call 1). For the same birth years, the 2025 report counts 3.5–7.6% fewer records than the 2024 report. Every earlier report-to-report change for a birth year was +0.06% to +1.27%.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Exact header match per table (`EXPECTED_HEADERS`); a sections set check guards against an extra or missing widget |
| Era routing | PASS | One era; the county-table signature is checked anyway |
| Filter logic logged and justified | PASS | `record_filtered` for the district table (152) and UNKNOWN (8), with reasons, plus `logger.info` |
| Normalization map completeness | PASS | Every structure-doc value is mapped; `replace_strict` everywhere |
| `strict=False` casts | PASS | None: `percent_to_proportion` / `count_from_display` are strict |
| Dedup keys and tie-break | PASS | Collision guard before a no-op dedup |
| Year extraction | PASS | Pinned `YEARS`; captions, titles and methods text name the same year |
| §4b masks (5b) | PASS | None needed; hard-fail guard instead |
| Widget-to-section assignment (shared helper) | PASS | The helper keys by `<h1>` text; my extractor keyed by div id; identical output |
| Statewide denominator described as Georgia's adolescents | MEDIUM | Fix 1 |
| 2025 record drop not caveated | MEDIUM (judgment) | Judgment Call 1 |

**Judging the transform's stated design choices on the evidence:**

- **Race and ethnicity as topic columns, no `demographic` FK: PASS.** DPH's race table has no Hispanic row and still sums exactly to N (2018: 1,094,882), so all 71,088 Hispanic adolescents of 2018 sit inside the seven race groups. The platform's race codes are non-Hispanic (`src/etl/health/CLAUDE.md`, Demographics), so the FK would mislabel them. The choice follows the census `race_iteration` and education enrollment `race` precedents, and the descriptions say so.
- **UNKNOWN county dropped from county rows, kept in state rows: PASS.** It has no FIPS. Its count is recoverable (state N − county sum), and it is documented.
- **District table read only for reconciliation: PASS.** It is fully derivable from the county rows (4d).
- **`birth_year` as a categorical: PASS on the data.** Five per report, each partition sums to N, and value coverage is correct. Whether the "age cut" policy applies is Judgment Call 2.
- **`is_population_mismatch` boolean: PASS.** The map is correct, it is constant per county-year, and it is NULL on state rows. It is not a grain contributor, so the Data Explorer never builds a control from it; the boolean precedent is `is_non_compliant`.
- **`non_additive` on `insurance_type`: PASS.** It is unscoped like the `citizenship_status` precedent; scoping `values` would also over-flag `only_public` + `multiple`. **On `vaccine` for `num_adolescents`: PASS**, since every vaccine row repeats the cohort.
- **`num_adolescents` as the only `metric_component` (denominator): PASS.** No numerator is published, and the usage text explains count-weighting.
- **No `year_meaning`: PASS.** DPH titles each report "Georgia {year}" for the cohort aged 13–17 in that calendar year, and the `year` description says so. Nothing is pooled or relabeled.

## Required Fixes

### Fix 1: Say that num_adolescents counts registry records, well above Georgia's adolescent population
- **Severity**: MEDIUM
- **Issue**: The served prose presents the statewide `num_adolescents` as Georgia's adolescents:
  - label "Adolescents";
  - description "Adolescents in the group …";
  - `usage`: county-weighted results cover "only adolescents with a county, not Georgia", implying that the statewide rows do cover Georgia.

  But N is a count of GRITS records, about 1.4–1.6 times the Census count of Georgians aged 13–17. Records of people who left Georgia, and are not marked out of state, appear to stay in the denominator. That pulls statewide coverage down, apart from the "missing doses" mechanism that `limitations` already names. Data Talk would ground an answer like "Georgia has 1,014,890 adolescents aged 13-17" on this contract.
- **Evidence**: State N against ACS 5-year population aged 5–17 × 5/13 (`data/gold/census/population_by_age`, state row):

  | Year | N | Population aged 13–17 | Ratio |
  |---|---|---|---|
  | 2020 | 1,127,763 | 712,780 | 1.58 |
  | 2021 | 1,133,110 | 726,338 | 1.56 |
  | 2022 | 1,129,763 | 722,018 | 1.56 |
  | 2023 | 1,121,935 | 731,908 | 1.53 |
  | 2024 | 1,109,996 | 732,795 | 1.51 |
  | 2025 | 1,014,890 | ~733,000 (2024 used) | ~1.38 |

  The county-assigned records alone are 464,056 in 2024 (0.63 of the population). DPH itself calls N "records" ("resulting in 1,014,890 records"; "Due to the volume of records (1,014,890 records)").
- **Location**: transform.py `BASE_COLUMNS` (the `num_adolescents` description), `limitations_text()`, `USAGE`
- **Suggested fix**: Add to the `num_adolescents` description and to `limitations` a sentence like: "The statewide count is GRITS records, not Georgia's adolescent population: it runs about 1.4 to 1.6 times the Census estimate of Georgians aged 13-17 (our comparison with ACS 2020-2024), likely because records of adolescents who moved away stay in the registry, so the shares are of registry records and run below a survey of residents." Reword the usage clause so it does not imply the statewide rows are Georgia's population. This is prose only; gold is unchanged and `schema_hash` is unaffected.

## NEEDS_JUDGMENT

### Judgment Call 1: The 2025 report drops about 95,000 records with no change in methods; the contract calls year-to-year change "gradual by design"
- **Severity if confirmed**: MEDIUM
- **Suspicion**: Between the 2024 and 2025 reports, the registry extract or DPH's cleaning changed, mostly by removing records with no address. The resulting count drop and part of the 2025 coverage rise reflect record composition, not vaccination. The contract's `limitations` says "Consecutive report years share four of their five birth years, so year-to-year changes are gradual by design", and Data Talk's analysis would call the 2024 → 2025 rise real.
- **Evidence available**:
  - N went from 1,109,996 to 1,014,890 (−8.6%), against −1.1% to +1.5% in every earlier year.
  - The same birth years shrank. The 2024 → 2025 report change ranges from −3.5% to −7.6% (2010: 215,689 → 199,293; 2011: 210,084 → 194,761). Every earlier report pair ranged from +0.06% to +1.27%.
  - The UNKNOWN county went from 645,940 to 558,988 (−86,952, 91% of the drop). County-assigned records went from 464,056 to 455,902.
  - The statewide series went from 0.635 to 0.650, the largest step in the series. The county-weighted series barely moved (0.611 → 0.616).
  - Same-cohort series gains reached 4.2 points (2011: 0.605 → 0.647), against at most 2.2 points before.
  - The methods text, with numbers masked, is identical in 2024 and 2025.
- **Why uncertain**: DPH states no change. The drop could be a deduplication or out-of-state cleanup in GRITS, or a different extract date. Gold reproduces the source exactly, so this is a matter of caveating, not correcting.
- **Location**: transform.py `limitations_text()`
- **If confirmed, suggested fix**: Replace or qualify the "gradual by design" sentence. For example: "The 2025 report counts about 95,000 fewer records than 2024 (the same birth years 4-8% fewer, mostly records with no address) with no change in DPH's stated methods, so 2024-2025 changes in counts, and part of the rise in statewide coverage, may reflect registry cleanup rather than vaccination." Optionally record the per-year same-cohort change in the manifest note.

### Judgment Call 2: Does the health domain's "age is cut as a breakdown everywhere" rule cover DPH's birth-year table?
- **Severity if confirmed**: LOW
- **Suspicion**: `src/etl/health/CLAUDE.md` says "Age and education are cut as breakdowns everywhere". Within one report, `birth_year` is a single-year-of-age breakdown (age = year − birth_year, 13–17).
- **Evidence available**: The rule's source (`docs/health-data-sources.md`, "Not pulled: age and education", 2026-10-23) scopes it to the OASIS modules: "'Age' here means the person's age (the decedent, patient or case)". Cancer applies it "as for OASIS". The structure doc offered "State-only; or leave out". On the data, `birth_year` is clean: five values per report, each summing exactly to N, coverage bounded by `birth_years_within_cohort`. It also follows one birth cohort across reports, which DPH reports as a headline finding ("adolescents born in 2012 (63%)").
- **Why uncertain**: It is a policy-scope question, not a data question. Keeping the breakdown is defensible.
- **Location**: transform.py `BREAKDOWNS` / `BREAKDOWN_COLUMNS`
- **If confirmed, suggested fix**: Drop the birth-year table (record it with `record_filtered`) and remove `birth_year` from the grain. That is a breaking schema change; before approval it is still 1.0.0.

## Notes

- schema_hash `376cb774a2324d764d4cd2a5b1e77365e440a5de610d581508581eef09cb1311`. Validation: 22 pass / 0 fail / 0 warning. Gold: 13,104 rows over 16 files (states and counties × 8 years).
- `limitations` gives the UNKNOWN share as "50-58%", but 2019's is 49.76%; `_span` rounds to whole percents. This is immaterial, and the structure doc says the same.
- The race description's "Hispanic adolescents are counted in their race group (often other or unknown), so 'white' includes Hispanic White adolescents" follows from the partitions: Hispanic adolescents must sit in some race group. Which groups, and "often other or unknown", cannot be verified from the published one-way tables (2018: Hispanic 71,088; Other Race 119,147; Unknown race 140,083). It is hedged and acceptable.
- Statewide and county coverage diverge. From 2019 on, the UNKNOWN county's series coverage (0.646–0.677) is above the county-weighted mean of the county rows (0.611–0.637); in 2018 it was below (0.631 vs 0.640). The county rows are not a random subsample of the state.
- Scratch artifacts (review only, safe to delete): `data/_scratch/review_adolescent_immunization_bronze.parquet`. The extractor and comparison scripts are in the session scratchpad.
