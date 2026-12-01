# Data Review: medicare_readmissions

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold is faithful to bronze. An independent rebuild from the two bronze JSON files matched all 1,782 gold rows on both metric columns with 0 mismatches. All 38 county `*` pairs are NULL together, and no NULL comes from anything else. v1 parity: N/A (health has no v1 baseline). There are two LOW prose fixes. `usage` and `limitations` say the counties "add up to less than" Georgia's count, which is false in 2018. The Care Compare comparison calls CMS's hospital measure "condition-specific", but Care Compare also publishes a hospital-wide one. There are two judgment calls:
- CMS's own state row lets a reader bound the one suppressed county in 2016 and 2017. The transform inherits this exposure and adds nothing to it.
- The caveat that counts fall as Original Medicare shrinks sits past Data Talk's 500-character cut.

Preconditions:
- Transform mtime 12:11:28Z is not newer than the manifest `generated_at` of 12:11:29Z.
- `_validation.json` (12:12:02Z) is newer than the manifest and has `passed: true` (22 pass, 0 fail, 0 warning).
- The manifest has no `read_loss` section.
- The shared helper `_geographic_variation.py` was last modified at 11:29:52Z, before this run, and is unchanged against HEAD.
- `check_bronze_freshness.py health cms medicare_readmissions`: "PASS: all 5 bronze file checksums match; no unanalyzed files".

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| age_bracket | 3 | `<65`, `>=65`, `All` | 0 | PASS |

Every entry in the full map review is correct:

| Bronze | Gold | Correct? |
|---|---|---|
| `All` | `all` | Yes. Every age, and the total. |
| `<65` | `under_65` | Yes. These are beneficiaries entitled by disability or ESRD. The methods paper says: "under the age of 65 and received Medicare because they were either disabled or had end-stage renal disease". |
| `>=65` | `65_plus` | Yes. |

- 2a completeness: the structure doc lists `BENE_AGE_LVL` "All" (county) and "All", "<65", ">=65" (state). All three are seen.
- 2c: `gold_values_produced` [65_plus, all, under_65] equals the contract enum.
- 2d: unmapped_count 0.
- 2e Asian/PI: N/A. There is no demographic column.
- 2f mutual exclusivity: N/A. Instead, the age brackets partition `all`: under_65 + 65_plus readmissions equal `all` exactly in all 11 years (manifest `age_bracket_partition`: 0 years off; contract check `age_brackets_add_up_to_all` passes).

Row-count reconciliation:

| Year | Bronze (3 state + 160 county) | Filtered (GA-UNKNOWN 13000) | Gold (3 state + 159 county) |
|---|---|---|---|
| 2014–2024, each | 163 | 1 | 162 |
| Total | 1,793 | 11 | 1,782 |

- The parquet rows sum to 1,782 across 22 files (11 years × states/counties), which equals manifest `total_gold`.
- Expansion factor 0.9939 in every year. The only filter is the dropped GA-UNKNOWN row, which is `*` on both readmission columns in all 11 years (bronze: 49 `*` cells per column = 38 county + 11 GA-UNKNOWN).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| YEAR | year | MAPPED (strict Int32 cast) |
| BENE_GEO_CD | county_fips | MAPPED (county rows; NULL on state rows; 13000 dropped) |
| BENE_AGE_LVL | age_bracket | MAPPED. The structure doc proposed "not_in_gold (filter to All)" or "keep as state-only rows". The transform keeps them, a documented judgment that matches `medicare_spending_per_capita`. |
| BENE_GEO_LVL, BENE_GEO_DESC | — | CORRECTLY EXCLUDED (detail level / label) |
| ACUTE_HOSP_READMSN_PCT | readmission_rate | MAPPED (key metric, proportion) |
| ACUTE_HOSP_READMSN_CNT | num_readmissions | MAPPED (metric_component numerator) |
| BENES_OM_CNT | — | CORRECTLY EXCLUDED. It is the denominator of the per-capita and per-1,000 figures in topics 1, 2 and 4 (structure doc), not of this rate. |
| 239 other columns | — | CORRECTLY EXCLUDED. Each is classified by family on the manifest (`source_columns_not_in_gold`): enrollment 5, mix 8, payment 144, users 34, volume 23, ER 3, PQI 22. An unclassified column stops the run. |

- `readmission_sources()` requires the release's `ACUTE_HOSP_READMSN_*` columns to be exactly the two mapped ones.
- Nothing in gold is fabricated: the 6 gold columns are 4 keys plus 2 CMS columns copied as published.

Contract prose fidelity: no contradictions with the structure doc or the CMS PDFs.
- Year range 2014–2024: correct.
- `*` = fewer than 11: correct. The dictionary says "All variables are suppressed where the count of beneficiaries or count of users is less than 11".
- 0–1 scale: correct ("`ACUTE_HOSP_READMSN_PCT` max 0.4167").
- `NA` never occurs in these columns: correct (manifest `source_markers`: not_produced 0).
- The rate definition matches the methods paper: "the number of readmissions divided by the total number of admissions where the beneficiary was discharged alive".
- "planned or unplanned" and the index-stay year match the dictionary: "readmissions within 30 days of an acute hospital stay during the reference period, where the reference period refers to an inpatient hospital stay during the calendar year, regardless of whether the readmission was planned or unplanned".
- Residence geography matches the methods paper: "beneficiaries living in different parts of the United States".
- The MA figure (60% "of Georgia's beneficiaries with Part A and B") is BENES_MA_CNT / BENES_WTH_PTAPTB_CNT = 1,055,414 / 1,771,502 = 0.5958, which matches MA_PRTCPTN_RATE.

Two inaccuracies that do not come from bronze are Fixes 1 and 2.

## Value-Level Spot Checks

All bronze quotes are raw strings from `gv_county_ga.json` and `gv_state_ga.json`. The expected transform is: `*` → NULL, otherwise the number as published (rate Float64, count Int64), with age mapped by `AGE_MAP`.

Extreme rows (manifest per-year max and min):

| Role | Bronze row | Bronze CNT / PCT | Gold (county_fips, age) | Gold count / rate | Verdict |
|---|---|---|---|---|---|
| Global max rate | 2023 GA-Baker 13007 All | `"20"` / `"0.4167"` | 13007, all | 20 / 0.4167 | MATCH |
| Global min rate | 2024 GA-Dooly 13093 All | `"11"` / `"0.0866"` | 13093, all | 11 / 0.0866 | MATCH |
| Global min count (11, several ties) | 2014 GA-Chattahoochee 13053 All | `"11"` / `"0.1196"` | 13053, all | 11 / 0.1196 | MATCH |
| Global max count | 2014 GA 13 All | `"43307"` / `"0.1792"` | NULL, all | 43307 / 0.1792 | MATCH |

Ordinary and bracket rows:

| Bronze row | Bronze CNT / PCT | Gold | Verdict |
|---|---|---|---|
| 2024 GA All | `"28328"` / `"0.1833"` | NULL, all: 28328 / 0.1833 | MATCH |
| 2024 GA `<65` | `"4494"` / `"0.2619"` | NULL, under_65: 4494 / 0.2619 | MATCH |
| 2024 GA `>=65` | `"23834"` / `"0.1735"` | NULL, 65_plus: 23834 / 0.1735 | MATCH (4494 + 23834 = 28328) |
| 2014 GA `<65` / `>=65` | `"13143"`/`"0.2275"`, `"30164"`/`"0.164"` | 13143 / 0.2275, 30164 / 0.164 | MATCH (sum 43307) |
| 2019 GA-Fulton 13121 | `"3275"` / `"0.2092"` | 3275 / 0.2092 | MATCH |
| 2014 GA-Appling 13001 | `"138"` / `"0.1825"` | 138 / 0.1825 | MATCH |
| 2018 GA-Taliaferro 13265 | `"12"` / `"0.2105"` | 12 / 0.2105 | MATCH |

Exhaustive rebuild: all 1,782 non-GA-UNKNOWN bronze rows were rebuilt independently and full-joined to gold on (year, county_fips, age_bracket): 1,782 joined, 0 unmatched, 0 mismatches on either column.

- **4c Sentinel year attribution:** N/A. `year` comes from `YEAR` (strict cast). The year literals in `transform.py` are all in the docstring.
- **4d Aggregate rows:** CMS publishes the state rows; none are derived.
  - The state count is at least the sum of published counties in all 11 years (contract check `state_at_least_published_counties` and manifest note).
  - Feasibility screen: pooling the published counties as Σcount / Σ(count / rate) reproduces the state rate within 0.0001 in every year (e.g. 2014 state 0.1792 vs counties 0.17919; 2024 0.1833 vs 0.18351).
  - The counties' implied admissions are 99.7–100.005% of the state's.
  - In every year the state `all` rate lies between the two bracket rates.
- **4e Dedup tie-break:** N/A. There is one era and no overlap years. The helper asserts (YEAR, BENE_GEO_CD, BENE_AGE_LVL) unique; the `deduplicate_by_levels` call is a no-op.
- **4f Suppression:** 2024 GA-Taliaferro 13265 bronze `"*"` / `"*"` → gold NULL / NULL. All 38 county `*` pairs are NULL together (contract `count_and_rate_suppressed_together` passes), and Georgia's rows are never suppressed. `*` is the only marker in these columns: 0 `NA`, and any other non-numeric value stops the run. The smallest published count is 11, so counts are consistent with suppression on fewer than 11 readmissions. No residual is stored or printed in gold, contract prose or manifest. The served data does still let a reader bound a lone suppressed county from CMS's own state row (Judgment Call 1).

## Validation Cross-Read

- `_validation.json` shows 22 pass / 0 fail / 0 warning, all passing, including the four this review checks first:
  - `contract_parquet_schema` (22 files)
  - `contract_quality_sql` (15 checks)
  - `grain_uniqueness`
  - `foreign_keys` (159 county keys resolve; no tract keys)
- `schema_hash` `d96c0db2527e1c93eb7781393e450c77afd103d8bcc429872889f577b83f1982`, version 1.0.0.

§4b masking audit:
- There is no `_null_*` helper and no `masked_values` section.
- None is needed: all rates are in [0.0866, 0.4167] and all counts ≥ 11. The `count_and_rate_agree` check holds on all 1,744 published cells (some whole number of admissions fits each count and 4-decimal rate).
- The `unit: proportion` bound keeps any future out-of-range rate enforceable.

§15b coverage: the authored checks cover the topic's real invariants.
- Co-suppression.
- The ≥ 11 floor.
- Georgia never suppressed.
- Count and rate agree.
- Age partition: counts exact, and the `all` rate between the brackets.
- State ≥ published counties.
- The helper's checks: years, no tracts, 159 counties a year, 3 state brackets a year, brackets state-only.

The cross-family check "readmissions ≤ IP stays" runs in the transform only and warns rather than fails; that is acceptable. No missing invariant was found.

Platform behaviour verified in code:
- With only a numerator tagged, MCP `aggregate(weighted_rate)` returns `WEIGHTED_RATE_UNAVAILABLE` (`tools.py`: "does not declare numerator+denominator components"). The admissions denominator is unpublished and is neither derived nor tagged, as the platform rule requires.
- Data Talk's `catalog.model_family` sends a proportion without a denominator to WLS ("any other numeric metric (incl. a rate whose denominator is unpublished)"). No Poisson per-N path applies.
- The HIV topics are the precedent for a numerator-only `metric_component`.

Year description: "Calendar year of the first (index) hospital stay, 2014-2024 (CMS's 2014-2024 release): ..." does not trigger `planning.overlapping_period_years`: `_OVERLAP` does not match, `_N_YEAR` returns None, and the source has no "N-Year Estimates".

Data Talk lead: `_truncate_at_sentence(limitations, 500)` returns 484 characters. That cut keeps the four lead sentences (Original Medicare only; the MA share; all-cause and not risk-adjusted; "Counties with too few readmissions are NULL.").

v1 parity: `docs/rebuild/v1-baseline.yaml` has no health entries (`grep -c "health/"` → 0). N/A, no v1 baseline.

## Cross-Era Consistency

There is one era (`gv_puf`, 246 columns, 2014–2024) and no overlap years.

Cross-year NULL sweep: no FLAG or INVESTIGATE lines. `readmission_rate` and `num_readmissions` are 0–4.9% NULL per year, and those NULLs are the county suppressions: 2, 2, 1, 1, 0, 3, 5, 7, 4, 5, 8 rows for 2014–2024.

Year-over-year continuity, Georgia `all`:

| | 2014 | 2016 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|---|
| Rate | 0.1792 | 0.1792 | 0.1854 | 0.1886 | 0.1872 | 0.1812 | 0.1828 | 0.1813 | 0.1833 |
| Count | 43,307 | 42,031 | 43,287 | 43,034 | 35,346 | 30,395 | 29,355 | 28,344 | 28,328 |

- No jumps over 10x and no single-year level shift that reverts.
- The count falls about 35% while the rate is flat. This follows the Original Medicare population (948,452 → 716,088; bronze BENES_OM_CNT), with the 2020 COVID drop on top.
- The under-65 count falls from 13,143 to 4,494 as under-65 Original Medicare shrinks from 185,914 to 66,491.
- County median rate runs 0.172–0.184 every year.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `readmission_sources()` pins the family's columns exactly, and an unclassified release column stops the run. |
| Era routing | PASS | One schema; the helper checks headers, levels, keys and per-year row counts. |
| Filter logic | PASS | Only GA-UNKNOWN is dropped. It is recorded per year (`unknown_county_13000`: 11), and the run stops if it ever carries a number. |
| Normalization map completeness | PASS | `AGE_MAP` covers all three levels; `replace_strict` fails on an unknown level. |
| `strict=False` casts | PASS | Used only in `check_inpatient_stays` (a diagnostic on columns not served). Gold casts are strict after `*`/`NA` → NULL. |
| Dedup keys + tie-break | PASS (no-op) | Keys are unique by assertion; `sort_col` is the key metric. |
| Year extraction | PASS | `YEAR` is strict-cast; the years must equal the release label's range. |
| §4b masks (5b) | N/A | None needed (see above). |
| Readmissions vs IP stays note | Note only | 0 places have more readmissions than IP covered stays. However, in 46 of 1,744 cells the admissions implied by count / rate exceed IP covered stays (Baker 2023: at least 48 implied vs 44 stays). CMS's readmission denominator is not a subset of "covered stays". Nothing served claims it is. |

## Required Fixes

### Fix 1: "The counties add up to less than Georgia's" is false in a year with no suppressed county
- **Severity**: LOW
- **Issue**: `usage` says "The counties add up to less than Georgia's num_readmissions (suppressed counties and beneficiaries CMS places in no county)". `limitations` says "The county readmission counts also leave out suppressed counties, so they add up to less than Georgia's." In 2018 no county is suppressed (manifest `suppression_facts.by_year` has no 2018 entry), and the 159 counties' readmissions equal Georgia's exactly. So the served claim is wrong for that year. The authored invariant (`state_at_least_published_counties`) is the correct statement: never more than Georgia's.
- **Evidence**: Gold, Georgia `all` minus the sum of published counties per year: exactly 0 in 2018 (0 suppressed counties). It is positive in every year with a suppressed county. The figures are deliberately not printed (Judgment Call 1).
- **Location**: `build_usage()` and `build_limitations()` (the clause appended to `gv.state_row_sentence(om_gap)`).
- **Suggested fix**: Prose only. Say what is always true and print no figure. For example, in `usage`: "The counties' num_readmissions add up to no more than Georgia's, and to less in years with suppressed counties". In `limitations`: "The county readmission counts leave out suppressed counties, so they never add up to more than Georgia's." Do not name 2018 or say "exactly": that would state CMS's suppressed GA-UNKNOWN count for the year.

### Fix 2: The Care Compare comparison calls CMS's hospital measure "condition-specific"
- **Severity**: LOW
- **Issue**: `limitations` says the measure "is not CMS's hospital readmission measure (Care Compare, the Hospital Readmissions Reduction Program), which is risk-adjusted, condition-specific and reported by hospital." HRRP measures are condition-specific. Care Compare, however, also publishes the Hospital-Wide All-Cause Unplanned Readmission measure (HWR, READM-30-HOSP-WIDE), which is not condition-specific. The real difference from this file is that both CMS hospital measures are risk-standardized, count only unplanned readmissions, and are attributed to a hospital. This file counts planned and unplanned readmissions, unadjusted, by residence. Served prose that misdescribes Care Compare could give a grounded but wrong answer to "how is this different from Care Compare?". It also matters for the planned D3 topic `health/cms/hospital_readmissions`.
- **Evidence**: CMS BPCI Advanced fact sheet (cms.gov, NQF 1789): "The Hospital-Wide All-Cause Unplanned Readmission measure evaluates whether a patient has an unplanned readmission within 30 days of discharge ... CMS also reports the measure on the Hospital Compare website." The GV dictionary counts readmissions "regardless of whether the readmission was planned or unplanned".
- **Location**: `build_limitations()` (the "Counted by where beneficiaries live ..." sentence). The `readmission_rate` description says only "not CMS's hospital-level readmission measure (Care Compare)" and is fine.
- **Suggested fix**: Reword, for example: "...this is not CMS's hospital readmission measures (Care Compare, the Hospital Readmissions Reduction Program), which count only unplanned readmissions, are risk-adjusted and are reported by hospital, for specific conditions or hospital-wide."

## NEEDS_JUDGMENT

### Judgment Call 1: In 2016 and 2017 Georgia minus its published counties bounds the one suppressed county
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The orchestrator's brief: "nothing may let a reader back a suppressed figure out of totals (including the Georgia-minus-counties gap)".
  - In 2016 and 2017 exactly one county's readmissions are `*`. CMS publishes Georgia's count, so Georgia minus the 158 published counties equals that county's suppressed count plus GA-UNKNOWN's readmissions.
  - GA-UNKNOWN had only a few Original Medicare beneficiaries in those years (helper gap 0–3 a year, nonzero in both). In 2018 its readmissions were 0.
  - So a reader can recover the suppressed county's count from served rows to within a few. In the other years, 2 to 8 counties share the gap.
  - Implied admissions (count / rate) give a second, looser path: the published counties pool to within 0.0001 of the state rate.
- **Evidence available**:
  - Computed privately from gold. Per year, the gap is under 11 when one county is suppressed (2016, 2017), 0 with none (2018), and within 10 × the suppressed-county count plus 10 otherwise. The values are deliberately not written here.
  - What the transform stores: no residual row, no gap in prose, and only a pass/fail note on the manifest (`state_at_least_published_counties`).
  - What the prose says: both `null_meaning`s say "Never filled in from Georgia minus the other counties", and `usage` says "never fill a suppressed county in as Georgia minus the others".
- **Why uncertain**: The exposure is CMS's. Its public file carries the same state row and county rows, and CMS's suppression is not complementary. The domain rule (Shane, 2026-10-27) is "inherit each publisher's suppression ... The platform adds no blanket rule". Its "never undo" clause covers residuals the platform computes or stores, which this transform does not. The settled precedent is the spending topic's "lone suppressed service = 'all' minus the others" (`src/etl/health/CLAUDE.md`: "A lone suppressed service is never filled in as `all` minus the others"). That was resolved with prose, not by withholding data. This case is stronger, though: a geographic county, and readmissions of people.
- **Location**: The served gold as a whole (`state` row vs `counties` rows). Prose in `build_usage()` and `emit_contract()` (`null_meaning`).
- **If confirmed, suggested fix**: Recommended: accept as inherited CMS exposure, consistent with the 2026-10-27 rule and the spending precedent, and keep the existing "never filled in" prose. The alternative is to depart from CMS. Complementary suppression (NULL a second county in 2016 and 2017, or withhold the state count) would invent suppression the source does not apply and break the state ≥ counties identity. Not recommended.

### Judgment Call 2: The count-trend caveat is outside Data Talk's 500-character cut
- **Severity if confirmed**: LOW
- **Suspicion**: The narrator sees `num_readmissions` in every table, because it is the tagged numerator and `select_display_columns` includes components. The count falls about 35% from 2014 to 2024 (43,307 → 28,328) while the rate is flat. The decline comes from Original Medicare shrinking (948,452 → 716,088; under 65, 185,914 → 66,491), not from fewer readmissions per stay. The sentence that says so ("...the readmission counts fall with it, so compare years by the rate") sits around character 1,400. The narrator gets only `about`, the 484-character cut, `source` and the short descriptions; the `num_readmissions` description that says it is not one of them.
- **Evidence available**: `_truncate_at_sentence(limitations, 500)` returns 484 characters ending "...Counties with too few readmissions are NULL." A tested alternative cuts at 495 and keeps all five sentences: replace the third and fourth lead sentences with "All-cause (planned or not), not risk-adjusted. Counts fall as Original Medicare shrinks: compare years by the rate. Small counties may be NULL." (`LEAD_SENTENCES` would become 5.)
- **Why uncertain**: Which caveats count as must-see is an owner judgment (the domain list names estimates, pooled windows and modelled figures). A data turn defaults to the rate, and the narrator is barred from causal speculation, so a misreading needs a count question.
- **Location**: `build_limitations()` (lead order), `LEAD_SENTENCES`, `_check_lead()`.
- **If confirmed, suggested fix**: Adopt the shorter lead above (or similar). Re-run so `_check_lead` verifies the cut still falls at a sentence end.

## Notes

- `schema_hash` `d96c0db2527e1c93eb7781393e450c77afd103d8bcc429872889f577b83f1982`, version 1.0.0. Validation 22/0/0; 15 contract quality checks pass.
- Prose facts checked against bronze:
  - Purpose: 17.9% (0.1792), 18.3% (0.1833), 26.2% (0.2619) and 17.4% (0.1735, half up). MA 60%.
  - Limitations: Original Medicare 35% of beneficiaries (716,088 / 2,035,215) and 20–49% by county; Clayton 76%. OM 948,452 / 716,088 and under 65 185,914 / 66,491.
  - Suppression: "38 county rows ... in 11 small counties (most often Taliaferro in 7 years, Chattahoochee 6, Webster 5)" matches gold (13265: 7, 13053: 6, 13307: 5).
- The manifest note `state_minus_counties_num_om_beneficiaries` (0–3) is the GA-UNKNOWN beneficiary range from the shared helper. It is manifest-only by design and not served. The same treatment was not raised in the `medicare_dual_eligibles` review, since it identifies no place and anyone can compute it from CMS's rows.
- `usage` says "'under_65' and '65_plus' ... add up to 'all'". That holds for counts only; the `age_bracket` description makes the rate rule explicit. Not raised.
- No file other than this report was modified. The rebuild and probes ran from the session scratchpad, read-only against bronze, gold and the contract.
