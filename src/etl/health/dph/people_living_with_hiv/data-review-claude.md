# Data Review: people_living_with_hiv

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold data is accurate. An independent `pdftotext -layout` parse of all six reports matches every county row in gold: 954 of 954 rows, count and rate, 0 mismatches. All 50 statewide rows (Georgia plus race) recompute exactly. The method (count x 100,000 / the report's general-population Total) gives DPH's printed 2023 rate (591.1, from 591.1112) and 2024 rate (598.3, from 598.3251). The race mapping is semantically correct, and each year carries exactly one Asian/Pacific Islander convention.

The three required fixes are all LOW and about prose and documentation:
- served prose says "counts of 5-11" but omits Webster 2020's printed rate on a count of 3;
- the 1-4 censoring invariant is enforced only at runtime, not in the contract;
- the shared structure doc is stale for the tables this topic reads.

The main judgment call is the one the caller flagged. This topic keeps DPH's 2019-2021 county rates printed on counts under 12. The sibling `hiv_new_diagnoses` NULLs them under DPH's stated rule.

v1 parity: N/A, no v1 baseline (health domain).

## Manifest Verification

### Categorical maps

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---:|---:|---:|---|
| demographic | 17 | 17 | 0 | PASS |
| county_fips | 159 | 159 | 0 | PASS |

Nothing is recorded under `read_loss`, `masked_values` or `reclassified`: zero events. Preconditions are fresh:
- transform mtime 11:44:23Z, `_hiv.py` 11:43:50Z, manifest 11:44:34Z, validation 11:45:28Z;
- `passed: true`.

### demographic: every entry (each checked against the PDF text)

| Bronze label (years) | Gold | Correct? |
|---|---|---|
| Total (all) | all | Yes |
| Black/Non Hispanic (2019-2021) | black | Yes |
| White/Non Hispanic (2019-2021) | white | Yes |
| Hispanic/Latino, Any Race (2019-2022) | hispanic | Yes (any race) |
| American Indian/Alaska Native (2019-2022) | native_american | Yes. Non-Hispanic by CDC convention, since Hispanic is "Any Race". |
| Asian/Native Hawaiian/Pacific Islander (2019-2021) | asian_pacific_islander | Yes. Explicit combined label (§5b). |
| Multiple races (2019-2021) | multiracial | Yes |
| Black or African American/non-Hispanic (2022) | black | Yes |
| White/non-Hispanic (2022) | white | Yes |
| Asian (2022-2024) | asian | Yes. Native Hawaiian/Pacific Islander is printed separately in the same table, so "Asian" means Asian only. |
| Native Hawaiian/Pacific Islander (2022) | pacific_islander | Yes |
| Multiple Races (2022-2024) | multiracial | Yes |
| Black or African American, non-Hispanic (2023-2024) | black | Yes |
| White, non-Hispanic (2023-2024) | white | Yes |
| Hispanic or Latino, Any Race (2023-2024) | hispanic | Yes |
| American Indian or Alaska Native (2023-2024) | native_american | Yes |
| Native Hawaiian or Pacific Islander (2023-2024) | pacific_islander | Yes |

`race_unknown` is derived (the Georgia total minus the groups), not mapped. The DPH methods page backs the residual: "Counts in the gender, race/ethnicity, and age categories may not add up to the overall totals due to a small number of cases with missing information (<2 percent)" (2019 p. methods; 2022 the same). The residual is 1.1-1.5% of the total every year.

The population-table labels (`POPULATION_RACE_LABELS`, 13 entries, values recorded under `notes.population_tables`) match the printed Table 30 / 31 / 37 rows exactly. In 2023-2024 the printed groups, including Multiracial and "American Indian or Alaskan Native" (printed without a non-Hispanic label), partition the Total exactly: 11,029,227 and 11,180,878. That confirms the OASIS groups are mutually exclusive.

**2c Contract cross-check:** `gold_values_produced` (9 values) plus the derived `race_unknown` equals the contract enum of 10 values. PASS.

### county_fips

There are 159 names, 159 FIPS codes and 0 unresolved. A spot check against known FIPS: Fulton 13121, DeKalb 13089, Decatur 13087, Ben Hill 13017, Jeff Davis 13161, McDuffie 13189, McIntosh 13191, Stewart 13259, Webster 13307, Quitman 13239, Chattahoochee 13053, Candler 13043. The validator also passed `foreign_keys`: "county_fips -> counties: all 159 keys resolve".

### 2a completeness

The shared `bronze-data-structure.md` does not list the race-table or population-table labels (see Fix 3). Completeness was therefore checked against the PDF text itself: all 17 race labels printed across Table 5 (2019-2022) and Table 8 (2023-2024) appear in `bronze_values_seen`.

### 2e Asian / Pacific Islander (Risk 1)

PASS, with a split convention 2022-2024 and an explicitly labelled combined convention 2019-2021.
- `grep` on the structure doc: `NO_NHPI_LABEL_IN_BRONZE` (the doc never analyzes the race tables).
- The PDF prints a separate NHPI row from 2022: "Native Hawaiian/Pacific Islander 16 0.0 7 0.0" (2022), "Native Hawaiian or Pacific Islander 12" (2023), "10" (2024).
- 2019-2021 print "Asian/Native Hawaiian/Pacific Islander 298 / 320 / 325", mapped to `asian_pacific_islander`.

Math test output, latest year:

```
2024 ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white'] total 66898 race_sum 66898 ratio 1.0 known-groups ratio 0.9887
```

The ratio is 1.0 by construction (the `race_unknown` residual), and the known groups alone come to 0.985-0.989 in every year. Positive evidence for the combined convention in 2019-2021: the 2019 population Asian 454,147 plus NHPI 6,641 gives 460,788, which is the denominator used.

### 2f Mutual exclusivity (Risk 6)

PASS. Each year has a single convention: `asian_pacific_islander` only in 2019-2021, `asian`/`pacific_islander` only in 2022-2024. The contract check `one_asian_pacific_islander_convention_per_year` enforces this, and it passes. The topic as a whole carries both conventions; see Judgment Call 2.

### Row counts

| Year | Bronze rows | Filtered (district rows; GA Total row) | Derived (+race_unknown) | Gold |
|---|---:|---:|---:|---:|
| 2019 | 184 | 18 | +1 | 167 |
| 2020 | 184 | 18 | +1 | 167 |
| 2021 | 184 | 18 | +1 | 167 |
| 2022 | 185 | 18 | +1 | 168 |
| 2023 | 186 | 18 + 1 | +1 | 168 |
| 2024 | 186 | 18 + 1 | +1 | 168 |
| Total | 1,109 | 110 | +6 | 1,005 |

Bronze rows per year are the 177 or 178 county-table rows, plus Table 5/8's Total, plus 6 or 7 race rows. Bronze minus explicitly filtered rows, plus the one `race_unknown` row, equals gold every year, as the manifest's `row_accounting` note says. The actual parquet count is 1,005, equal to `total_gold`.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Data year (HIV_REPORTS pin; table titles) | year | MAPPED |
| County row label | county_fips | MAPPED |
| District row label | none | CORRECTLY EXCLUDED: no geography key; cross-check only |
| "Georgia (Total)" row (2023-2024) | none (checked against Table 8; its PWH rate kept) | CORRECTLY EXCLUDED as a row; values used |
| Table 5/8 Total PWH N | num_people_with_hiv (Georgia row) | MAPPED |
| Table 5/8 Race/Ethnicity rows N | demographic + num_people_with_hiv (state) | MAPPED. The structure doc classifies these as not_in_gold (Fix 3). |
| PWH / PLWH N (county table) | num_people_with_hiv | MAPPED |
| PWH / PLWH Rate/100,000 (county table) | people_with_hiv_per_100k | MAPPED |
| General-population table (T30/T31/T37) | none (denominator of our state and race rates) | Used, not stored |
| HIV Diagnoses N / rate | none | CORRECTLY EXCLUDED: sibling `hiv_new_diagnoses` |
| Table 5/8 column %, Ever Stage 3, gender identity, birth sex, age, transmission | none | CORRECTLY EXCLUDED: no population printed, so the key metric would be NULL |
| Stewart footnote digit | none (limitations) | CORRECTLY EXCLUDED |

Every gold column traces to bronze. There is no fabrication: `race_unknown` and the computed rates are declared as our calculation.

**Contract prose fidelity.** I checked the served prose against the bronze doc and the PDFs for year range, censoring markers, the rate denominator, the snapshot and re-issue dates, and the 834-1,238 unassigned figure (recomputed independently: 911 / 875 / 980 / 908 / 1,238 / 834). There are no contradictions apart from the Webster omission in Fix 1.

## Value-Level Spot Checks

### Full independent parse

I wrote my own regex over my own `pdftotext -layout` output, independent of `_hiv.py`, and joined it to gold by county FIPS.

```
2019 pdf counties parsed 159 gold counties 159 mismatches 0
... (2020-2024 identical)
TOTAL MISMATCHES 0
```

Column order: every county-table header puts diagnoses to the left of PWH. Examples: 2019 "HIV Diagnoses (all stages) PLWH as of 12/31/2019", and 2022-2024 "HIV Diagnoses PWH", repeated on every continuation page.

### Extreme rows (4a)

| Trace | Bronze line (quoted) | Gold | Verdict |
|---|---|---|---|
| Global max rate, Stewart 2023 | `Stewart Co.4  9  ---  148  3,166.5` | 148 / 3166.5 | MATCH |
| Max rate in other years, Stewart | 2019 `<5 - 121 1827.5`; 2020 `0 0.0 123 1838.8`; 2021 `<5 -- 123 2,302.9`; 2022 `<5 --- 132 2839.9`; 2024 `<5 --- 140 2911.2` | identical | MATCH |
| Global min rate, Oconee 2022 | `Oconee Co.  <5  ---  23  52.8` | 23 / 52.8 | MATCH |
| Min rate, Pike 2021 (count 11, small-count rate kept) | `Pike County  <5  --  11  56.5` | 11 / 56.5 | MATCH |
| Min rate, Towns 2019 (count 7, kept) | `Towns County  0  0.0  7  58.2` | 7 / 58.2 | MATCH |
| Min rate, Banks 2020 | `Banks County  0  0.0  13  67.2` | 13 / 67.2 | MATCH |
| Max county count, Fulton 2024 | `Fulton Co.  481  44.1  17,441  1599.6` | 17441 / 1599.6 | MATCH |
| Min count, Webster 2020 (decided keep) | `Webster County  0  0.0  3  115.6` | 3 / 115.6 | MATCH |
| Georgia max count, 2024 | Table 8 `Total 66,898 100.0 31,602 100.0`; Table 35 `Georgia (Total) 2,485 22.2 66,898 598.3` | 66898 / 598.3 | MATCH |

### Ordinary rows, one per era (4b)

- **Era 1 (2019, "County" labels):** `Bartow County 7 6.5 213 197.7` becomes 213 / 197.7. MATCH.
- **Era 2 (2022, "Co." labels):** `Newton Co. 17 14.5 457 388.5` becomes 457 / 388.5. MATCH.
- **Era 3 (2024, Georgia Total row):** `Bartow Co. 19 16.2 304 258.7` becomes 304 / 258.7. MATCH.
- `Clarke` gives 456/355.3, 478/368.0 and 521/400.8 (2019, 2022, 2024). MATCH.

### State and race rows: all 50 recomputed

Each is count x 100,000 / the printed population, rounded half-up to 0.1, with no rate under 12 and none where no population is printed. Counts were re-read from the PDF:
- 2019 Table 5: "Black/Non Hispanic 39,848 67.9 ..."
- 2024 Table 8: "Multiple Races 4,056 6.1 ..."
- 2024: "Native Hawaiian or Pacific Islander 10 0.0 ..." gives a NULL rate (count under 12).

Population figures were re-read from Table 30 / 31 / 37. Examples: 2019 "Total 10,617,423"; 2024 "Total 11,180,878", "Multiracial 241,537".

```
2019 all  58594 10617423 551.8665 551.9 OK
2023 all  65195 11029227 591.1112 591.1 OK   (DPH printed 591.1)
2024 all  66898 11180878 598.3251 598.3 OK   (DPH printed 598.3)
2019 asian_pacific_islander 298 460788 64.6718 64.7 OK
2024 multiracial 4056 241537 1679.2458 1679.2 OK
2024 pacific_islander 10 8111 123.2894 None OK
mismatches 0
```

The denominator is verified for every year, not only 2023-2024. In 2020, every county has a rate, and the county-implied populations sum to 10,710,344 against the table's 10,710,017 (ratio 1.00003). In the other years the gap is the counties without a rate.

### 4c Sentinel year attribution

PASS.
- Year comes from the pinned `HIV_REPORTS` map (2024 has the file `..._202604.pdf`; 2023 has `..._2023_updated on 3.13.26_ally.pdf`, whose issue dates are not data years).
- `state_pwh_rows` asserts the year in the Table 5/8 title (for example "...GA,2024").
- The county-table header says "PLWH as of 12/31/2019".

### 4d Aggregate reconciliation

The state rows come from bronze (Table 5/8), never from summed counties. I reconciled districts against counties independently:
- every district equals its counties' sum where no county is `<5`, except the five 2019 pins (1-1 +1, 4 +1, 5-1 -1, 8-1 +1, 9-2 +1), all reproduced;
- districts with censored counties lie within [k, 4k];
- unassigned (state minus the 18 districts) is 911 / 875 / 980 / 908 / 1,238 / 834, equal to `UNASSIGNED_PWH`.

Per-district residuals over censored counties are deliberately not quoted here (health rule: never undo a publisher's suppression). Feasibility: the state count exceeds the county sum every year (for example 2024: 66,898 > 66,061). PASS.

### 4e Dedup tie-break

N/A: one report per year, no overlapping years. The collision guard and `grain_uniqueness` pass.

### 4f Suppression semantics

- `<5` with a rate marker: 2019 `Webster County 0 0.0 <5 -` gives count NULL, rate NULL.
- 2021 `Quitman County 0 0.0 <5 --` gives NULL, NULL.
- `---` on a count of 5-11: 2022 `Chattahoochee Co. <5 --- 11 ---` gives 11, NULL.
- 2023 `Webster Co. 0 0.0 5 ---` gives 5, NULL.

PASS. No PWH count is 0 in any county, so `zero_is_real` is untested but declared correctly.

## Validation Cross-Read

- `_validation.json`: 22 pass, 0 fail, 0 warning. `contract_parquet_schema`, `contract_quality_sql` (all 15 checks), `grain_uniqueness`, `foreign_keys` and `geography_nulling` (counties and states) all pass. `null_rate_spikes` passes.
- schema_hash: `f21014e7f1f61edb232191d10d3a60fb7bfa289bcea6e0d7a9f3951a98c9527d`.
- **§4b masking audit:** no `_null_*` helper is called, `null_rates_under_rule` is not used, and the manifest has no `masked_values` section. This is consistent with the docstring ("§4b masks: none").
- **§15b coverage:** the authored checks cover rows per year, county rows carrying only `all`, the race groups summing to Georgia, one A/PI convention per year, NULL count implying a NULL rate, the rate rule by era, a rate on every count of 12 or more, county sum below state, zero count exactly when the rate is zero, the year floor and `tract_geoid` NULL. The publisher's 1-4 censoring invariant is missing; it was dropped from the shared set because of Webster 2020 (Fix 2). The Georgia `all` row's count and rate are implicitly covered by `race_groups_sum_to_georgia_count` and `rate_present_on_counts_of_12_or_more`.
- **v1 parity:** `entry present: False`, so it is N/A (no v1 baseline for the health domain). The script prints `DIFFERS from v1 / v1: None / now: 319e57eb60d69f13f7ff96ab10baa1d166fa5f4bf5968e24b62305d311471cf4` only because no baseline exists.
- **Data Talk lead:** `_truncate_at_sentence(limitations, 500)` returns five complete sentences, 466 characters. They cover per-100,000, the correctional and Stewart detention inflation, county rows below the state (834-1,238 unassigned), "our calculation" for the 2019-2022 statewide and all race rates, and the 2022 small-count rate change. Those are the must-see caveats. The only inaccuracy is "counts of 5-11" (Fix 1). Below the cut: the A/PI convention change, the 2019-2020 `race_unknown` approximation (no rate is affected) and the race-definition caveat (see Judgment Call 3).

## Cross-Era Consistency

- **Overlap years:** none.
- **Era boundaries** (2021 to 2022: "County" to "Co." labels and the rate rule applied; 2022 to 2023: the Georgia (Total) row and Table 35):
  - Georgia: 551.9, 559.7, 569.6, 586.3, 591.1, 598.3, which is smooth.
  - County count sum: 57,677, 59,074, 60,532, 63,073, 63,957, 66,061 (+1.4% to +4.2% a year; it equals the structure doc's sums).
  - Mean county rate: 335.4, 336.7, 351.0, 379.4, 390.8, 399.8. The 2022 step (+8.1%) is partly composition: 6 small counties lose their rates under the rule.
  - No jump of 10x or more and no reverting level shift.
- **Cross-year NULL sweep:** no FLAG or INVESTIGATE output. NULL counts per year: count 1/0/2/1/0/1, rate 3/2/4/9/8/9. The rate NULLs are `race_unknown` every year, multiracial before 2023, Pacific Islander 2024, and the county `<5` and `---` cells.
- **2019 and 2020 report internals:** the race percents imply a base of 58,643-58,716 (2019) and 60,072-60,160 (2020), not the printed totals of 58,594 and 59,949. So the `race_unknown` residual (839 in both years, verified from the PDFs: 58,594 - 57,755 and 59,949 - 59,110) is approximate, as `limitations` says.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | The row regex needs all four tokens, and any unparsed four-value line inside the block stops the run. The independent parse matches 954/954. |
| Era routing | PASS | `detect_layout` works by content; `check_column_order` asserts Diagnoses is left of PWH. |
| Filter logic logged and justified | PASS | 108 district rows and 2 Georgia (Total) rows are recorded with reasons. |
| Normalization map completeness | PASS | 17/17 race labels, 13 population labels, and strict equality with `EXPECTED_RACES` per year. |
| `strict=False` casts | PASS | None; `_typed_rows` uses `strict=True`. |
| Dedup keys and tie-break | N/A | No-op by construction; the collision guard runs before it. |
| Year extraction | PASS | Pinned file-to-year map plus a title assertion. |
| §4b masks | N/A | None declared or needed. The 2019-2021 small-count rates are a judgment call, not a §4b defect. |
| Served prose | LOW | "counts of 5-11" omits Webster 2020's rate on 3 (Fix 1). |
| Contract invariants | LOW | 1-4 censoring is enforced only at runtime (Fix 2). |

## Required Fixes

### Fix 1: Served prose says small-count rates were printed on "counts of 5-11"; 2020 Webster's is on a count of 3
- **Severity**: LOW
- **Issue**: The `limitations` lead (the sentence Data Talk reads) says "DPH printed county rates on counts of 5-11 in 2019-2021 but not from 2022." The rate column description says "including 2019-2021 rates on counts of 5-11 that later reports withhold." Gold also serves Webster County 2020 with count 3 and rate 115.6, a rate on a count below 5. The later "6, 7 and 7 small counties" counts it in 2020's 7, but nothing says that one of those rates sits on a 1-4 count. Separately, `usage` says "No population is published", while the topic itself uses the report's printed Georgia and race populations; it means county populations.
- **Evidence**: The 2020 PDF county table has `Webster County 0 0.0 3 115.6`. Manifest `rates_on_counts_under_12_kept_as_served["2020"]` includes `{"county_name": "Webster", "pwh_n": 3, "pwh_rate": 115.6}`. The 2020 counties on counts of 5-11 are Towns 9, Glascock 7, Taliaferro 9, Quitman 5, Schley 6 and Baker 7, which is 6, not 7.
- **Location**: `LIMITATIONS`, `COLUMNS[RATE]["description"]` and `USAGE` in transform.py.
- **Suggested fix**: Change "counts of 5-11" to "counts under 12" in the lead and in the rate description; the lead stays under 500 characters (about 469). Optionally add "(and a rate)" to the Webster sentence below the cut. Change `USAGE` to "No county population is published, so county rates cannot be pooled...".

### Fix 2: Author the 1-4 censoring invariant as a contract check, with its one pinned exception
- **Severity**: LOW
- **Issue**: DPH censors every count of 1-4 as `<5`. The shared `published_count_never_1_to_4` check was dropped from `_SHARED_CHECK_NAMES` because of Webster 2020. The invariant now lives only in the runtime guard in `county_rows` (`UNCENSORED_SMALL_COUNTS`), so `validate_topic.py` and `check_contracts.py --s3-test` cannot see it. The sibling topic carries it.
- **Evidence**: The `_SHARED_CHECK_NAMES` tuple keeps only `zero_count_exactly_when_rate_zero`, `year_not_before_2000` and `tract_geoid_always_null`. The contract has no check bounding counts away from 1-4. In gold, the only count of 1-4 is (2020, 13307, 3).
- **Location**: `QUALITY_CHECKS` in transform.py.
- **Suggested fix**: Add `published_count_1_to_4_only_at_pinned_cell`: `SELECT COUNT(*) FROM {object} WHERE num_people_with_hiv BETWEEN 1 AND 4 AND NOT (year = 2020 AND county_fips = '13307')`, `mustBe: 0`. Generate the exception from `UNCENSORED_SMALL_COUNTS` through the FIPS of the name.

### Fix 3: The shared structure doc does not cover the tables this topic reads
- **Severity**: LOW
- **Issue**: `data/bronze/health/dph/hiv_surveillance/bronze-data-structure.md` analyzes only the county table. Its Gold Schema Classification still lists "State/district demographic tables (sex, gender identity, race/ethnicity, …) | not_in_gold (for these two topics)". This topic serves the Table 5/8 race section and uses the general-population tables (T30/T31/T37) as rate denominators. None of that is documented in the doc: the 17 race labels and their eras, the 2019-2021 combined versus 2022+ split Asian/NHPI, the population labels and the Multiracial row from 2023, or the 2019-2020 percent-base mismatch. The doc's "rates are printed on counts of 5–11 (... PWH: 6, 7 and 7)" also counts Webster 2020's count of 3. Codex, Kimi and the 2a completeness step all audit against this doc.
- **Evidence**: The Gold Schema Classification row is quoted above. No race or population labels appear in the doc (`grep` NHPI gives `NO_NHPI_LABEL_IN_BRONZE`). The PDF lines quoted in the 2e and spot-check sections show what it omits.
- **Location**: The shared `bronze-data-structure.md`, which `/bronze-data-structure` regenerates; not transform.py.
- **Suggested fix**: Add a section for the state PWH table's race rows and the general-population table: labels by year, the A/PI convention break, the exact partition in 2023-2024, and the 2019-2020 non-reconciliation. Reclassify the race rows as used by `people_living_with_hiv` (state rows), and correct the 2020 small-count tally to 6 on 5-11 plus Webster on 3.

## NEEDS_JUDGMENT

### Judgment Call 1: The 2019-2021 small-count county rates are kept here but NULLed in the sibling topic
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The two topics read the same county table under the same DPH footnote but apply opposite rate policies.
  - The sibling `hiv_new_diagnoses` applies DPH's stated rule to every year (`_hiv.null_rates_under_rule`: 32, 23 and 31 county rates plus Upson 2020 NULLed).
  - This topic keeps the 20 printed PWH rates on counts under 12 (2019: 6, 2020: 7 including Webster's 3, 2021: 7). It also applies the rule to its own race rows in every year.
  - So within one topic, county and race rows follow different rules. Across the two topics, the same county and year can carry a diagnoses rate NULLed on a count of 7 next to a PWH rate kept on a count of 7.
  - A small county's series breaks in 2022. For example, Taliaferro has 585.6, 576.2 and 577.7, then NULL, NULL, NULL; Data Explorer's line just ends.
- **Evidence available**:
  - Footnote 2 in every year: "Rates are not calculated when numerator is <12." (2019-2021) and "…when the numerator is <12." (2022-2024).
  - 2019 methods: "Rates are not presented for case numbers less than 12 because these rates have relative standard errors greater than 30% and are considered unreliable."
  - Yet 2019 prints `Towns County 0 0.0 7 58.2` and 2021 prints `Pike County <5 -- 11 56.5`.
  - Manifest `rates_on_counts_under_12_kept_as_served` lists all 20 cells.
- **Why uncertain**: The health rule is "inherit each publisher's suppression". This topic reads it as what DPH printed. The sibling reads it as what DPH says its rule is. These rates reveal nothing, because the counts are printed, so it is a reliability and consistency choice, not a disclosure one.
- **Location**: `county_rows` and `SMALL_COUNT_RATES` / `LIMITATIONS` in transform.py; the `no_rate_under_12_from_2022_or_on_race_rows` check.
- **If confirmed, suggested fix**: Recommended: apply DPH's stated rule in both topics. In this topic:
  - call `null_rates_under_rule(..., censored_col=...)` on the county rows (20 masks recorded per year and reason, including Webster 2020's 115.6; the count is kept);
  - replace `no_rate_under_12_from_2022_or_on_race_rows` with a rate-exactly-where-count-is-12-or-more check (PWH has no zero counts);
  - drop `SMALL_COUNT_RATES` from the lead, which frees about 70 characters of the Data Talk lead for Judgment Call 3.

  The alternative is to keep the printed rates here and stop NULLing them in the sibling. Either way, the two topics should agree.

### Judgment Call 2: Era-split Asian/Pacific Islander convention within one topic (a platform first)
- **Severity if confirmed**: LOW
- **Suspicion**: `asian_pacific_islander` (2019-2021) and `asian` / `pacific_islander` (2022-2024) share one topic. This is the first committed contract with both in its enum (a `grep` over `contracts/` finds only this one). §5a's operative rule, "never emit both for the same topic/year/geography", is met, and the contract check enforces one convention per year. But the checklist summary line in `data-cleaning-standards` (§5a, "never both within one topic") reads more strictly.
- **Evidence available**: The bronze labels are quoted in 2e. The contract `value_coverage` gives asian 2022-2024, pacific_islander 2022-2023 (2024's rate is NULL) and asian_pacific_islander 2019-2021.
- **Why uncertain**: The alternatives are worse. Collapsing 2022-2024 into a synthesized combined row is forbidden by §5b. Dropping 2019-2021 race rows, or splitting the topic by era, loses data or fragments it. It is a convention decision for Shane, not a data error.
- **Location**: `EXPECTED_RACES` and the `demographic` description.
- **If confirmed, suggested fix**: Keep it as built (recommended) and align the checklist wording with §5a's per-year rule. Otherwise, drop the 2019-2021 race rows.

### Judgment Call 3: The multiracial race rate may partly reflect the gap between numerator and denominator race definitions
- **Severity if confirmed**: LOW
- **Suspicion**: The multiracial rate (our calculation) is the highest race rate in both years it is served: 1,596.7 in 2023 and 1,679.2 in 2024, against Black at 1,238.4 and 1,245.5. Multiple races are 5.7% of people with HIV (3,726 / 65,195 in 2023) but 2.1% of the OASIS population (233,359). Surveillance race comes from case reports, which can list several races across documents, while population race is Census-based. A Data Talk "which group has the highest rate" answer would name multiracial. The general caveat ("Race in surveillance comes from case reports, population race from Census-based estimates") sits below the 500-character cut.
- **Evidence available**: The `notes.race_rows` 2023-2024 figures above; 2023 Table 8 "Multiple Races 3,726 5.7"; Table 37 "Multiracial 233,359 2.1%".
- **Why uncertain**: Speculative. CDC also publishes multiracial prevalence rates over Census multiple-race populations, and I did not find a published Georgia or national multiracial rate to compare against. The pattern may be real.
- **Location**: `LIMITATIONS` and `add_race_rates`.
- **If confirmed, suggested fix**: Put a short sentence in the lead naming the multiracial rate as the least comparable. Room comes from Judgment Call 1's cleanup or from dropping "Rates are per 100,000 residents.". The alternative is to withhold the multiracial rate in every year.

## Notes

- schema_hash `f21014e7f1f61edb232191d10d3a60fb7bfa289bcea6e0d7a9f3951a98c9527d`; validation 22 pass, 0 fail, 0 warning; 15 contract quality checks; 1,005 gold rows (167 a year in 2019-2021, 168 in 2022-2024).
- **Multiracial population before 2023.** The 2019-2022 population tables omit Multiracial. Total minus the printed groups (200,720; 209,710; 217,873; 226,701) runs continuously into the printed 2023 and 2024 Multiracial figures (233,359; 241,537). A 2019-2022 multiracial rate is therefore computable. The transform conservatively withholds it, which is fine and documented.
- **race_unknown has no rate.** `race_unknown` never has a rate, so it is absent from `value_coverage` and never suggested by a `recommended_query`. Its rows exist so the counts add up, as the health domain rule requires.
- **Unassigned figures.** The 834-1,238 unassigned figure is the state total minus the district rows. In 2019 the district rows differ from their county sums by one in five districts, so "no county" and "no district" differ by a handful that year. That is negligible and needs no change.
- **Scratch files.** Independent extraction files are under `data/_scratch/review_plwh/` (pdftotext output only) and can be deleted.
