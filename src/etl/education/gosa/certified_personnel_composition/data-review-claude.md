# Data Review: certified_personnel_composition

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Refresh review for the new year 2025 (school year 2024-25, `certified_personnel_2025.csv`). An independent rebuild of 2025 straight from bronze (own label maps, no transform or helper import) matches gold on all 143,735 rows with 0 value mismatches, and 2011-2024 gold is byte-identical to the pre-refresh snapshot, whose hash equals the approved baseline (`025ee585…`). No Required Fixes. Two LOW judgment calls: the 30 districts with no 2025 district rows (passed through as published; the policy is already with Shane) and the thin headroom of two state axis-sum quality checks on support personnel, which a 2025-26 file may trip on legitimate data. v1 parity: N/A (no v1 baseline for this derived topic; v1 only has the retired `certified_personnel` id).

## Manifest Verification

Preconditions: transform mtime `2026-10-24T23:22:41Z` < manifest `generated_at` `2026-10-24T23:22:58Z` < validation `2026-10-24T23:23:50Z` (FRESH); shared helper `_certified_personnel_shared.py` mtime 23:18:29Z, also before the manifest. `_validation.json` `passed: true` (24 pass / 0 fail / 0 warning). `read_loss`: 0 events. Bronze freshness gate re-run: `PASS: all 15 bronze file checksums match; no unanalyzed files`.

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| `employee_type` | 3 | 3 | 0 | PASS |
| `staff_attribute_category` | 5 | 5 | 0 | PASS |
| `staff_attribute` | 17 | 17 | 0 | PASS |

`gold_values_produced` equals the contract `enum` for all three columns (3 / 5 / 17 values). The 2025 bronze file carries the same 7 families, 27 labels and 27 pairs (each 8,455 rows) as earlier years, so no new value reached the maps (verified: the 17 composition pairs in the 2025 file each have 8,455 rows; the Race/Ethnicity labels are exactly `Asian, Black, Hispanic, Multiracial, Native American, White`).

**`employee_type`** (shared helper map)

| Bronze | Gold | Correct? |
|---|---|---|
| Administrators | administrators | Yes |
| PK-12 Teachers | pk_12_teachers | Yes |
| Support Personnel | support_personnel | Yes |

**`staff_attribute_category`**

| Bronze | Gold | Correct? |
|---|---|---|
| Certificate Level | certificate_level | Yes |
| Certified Personnel | certification_status | Yes: the family holds Professional / Provisional certificate status |
| Gender | gender | Yes |
| Personnel | employment_status | Yes: the family holds Full-time / Part-time |
| Race/Ethnicity | race_ethnicity | Yes |

**`staff_attribute`**

| Bronze | Gold | Correct? |
|---|---|---|
| 4 Yr Bachelor's | 4_yr_bachelors | Yes |
| 5 Yr Master's | 5_yr_masters | Yes |
| 6 Yr Specialist's | 6_yr_specialists | Yes |
| 7 Yr Doctoral | 7_yr_doctoral | Yes |
| Other * | other | Yes: occurs only under Certificate Level in all 15 files (bronze doc) |
| Professional | professional | Yes |
| Provisional | provisional | Yes |
| Female | female | Yes |
| Male | male | Yes |
| Full-time | full_time | Yes |
| Part-time | part_time | Yes |
| Asian | asian_pacific_islander | Yes: combined bucket, see 2e |
| Black | black | Yes |
| Hispanic | hispanic | Yes |
| Multiracial | multiracial | Yes |
| Native American | native_american | Yes |
| White | white | Yes |

**2e Asian / Pacific Islander (Risk 1): PASS, remap already in place.** There is no `demographic` column, so the skill snippet skips; the math test was run on the staff race axis against the gender axis (the same population; no total row exists). `grep` of the bronze doc finds no NHPI label, only the doc's own sentence "still no Pacific Islander label"; the 2025 Race/Ethnicity labels are the 6 above. 2025 state sums, race vs gender: administrators 12,223 vs 12,222 (ratio 1.00008), PK-12 teachers 124,898 vs 124,887 (1.00009), support 19,362 vs 19,357 (1.00026). Ratio ≈ 1.00 means bare `Asian` is the combined bucket, which gold already publishes as `asian_pacific_islander`. Max |residual| across all 45 (year, employee_type) cells: 0.038% (2021 support).

**2f Mutual exclusivity (Risk 6): PASS, single convention.** Only `asian_pacific_islander` is produced; no `asian` or `pacific_islander`.

**Row-count reconciliation** (manifest `row_counts`; the only filter is `non_composition_families_owned_by_sibling_topics`, the 10 labels of the sibling topics):

| Year | Bronze | Filtered | Gold | Gold / bronze |
|---|---:|---:|---:|---:|
| 2011 | 220,347 | 81,610 | 138,737 | 0.6296 |
| 2012 | 220,725 | 81,750 | 138,975 | 0.6296 |
| 2013 | 217,566 | 80,580 | 136,986 | 0.6296 |
| 2014 | 218,160 | 80,800 | 137,360 | 0.6296 |
| 2015 | 220,833 | 81,790 | 139,043 | 0.6296 |
| 2016 | 221,130 | 81,900 | 139,230 | 0.6296 |
| 2017 | 222,021 | 82,230 | 139,791 | 0.6296 |
| 2018 | 222,966 | 82,580 | 140,386 | 0.6296 |
| 2019 | 223,425 | 82,750 | 140,675 | 0.6296 |
| 2020 | 224,127 | 83,010 | 141,117 | 0.6296 |
| 2021 | 225,315 | 83,450 | 141,865 | 0.6296 |
| 2022 | 226,638 | 83,940 | 142,698 | 0.6296 |
| 2023 | 227,583 | 84,290 | 143,293 | 0.6296 |
| 2024 | 229,797 | 85,110 | 144,687 | 0.6296 |
| 2025 | 228,285 | 84,550 | 143,735 | 0.6296 |
| **Total** | 3,348,918 | 1,240,340 | 2,108,578 | |

The ratio is exactly 17/27 in every year, as expected from the complete 27-label grid (228,285 × 17/27 = 143,735). Summed gold parquet rows = 2,108,578 = manifest `total_gold`. No dedup removals (no `duplicate_rows_deduped` event). 2025 by level: schools 133,399, districts 10,285, states 51 (= bronze 211,869 / 16,335 / 81 × 17/27). The 2025 district count is lower than 2024 (11,764) because of the 30 missing district aggregates (Judgment Call 1), not lost rows.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `#RPT_NAME` | — | CORRECTLY EXCLUDED (constant `CERTIFIED_PERSONNEL`, asserted in Era 1; 2025 verified constant) |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED (2025 file: single value `2024-25` → 2025) |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED (`ALL` → NULL) |
| `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `INSTN_NUMBER` | `school_code` | MAPPED (`ALL` → NULL) |
| `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `GRADES_SERVED_DESC` | — | CORRECTLY EXCLUDED (never read by the shared reader; only part of the era signature). 2025 has 0 nulls and 26,541 literal `N/A` values; no gold effect: gold has 7 columns, and the validator's `no_suppression_markers` check passed |
| `DATA_CATEGORY` | `staff_attribute_category` | MAPPED (5 composition families; the other 2 go to sibling topics) |
| `DATA_SUB_CATEGORY` | `staff_attribute` | MAPPED (17 labels) |
| `EMPLOYEE_TYPE` | `employee_type` | MAPPED |
| `MEASURE` | `num_staff` | MAPPED (Int64; 2025: 0 non-numeric and 0 fractional values in the 17 labels) |

The bronze doc's Gold Schema Classification (`measure_family` / `measure_label` / `measure_value`) describes the retired single-topic layout; the banner records the split. Not a gold defect.

**Contract prose fidelity**: no contradictions with the bronze doc. Checked: year span "2010-11 through 2024-25"; no suppression in any year; 7-digit charter codes from 2012; combined `asian_pacific_islander`; "30 of 233 districts … 29 single-school state charter and specialty districts plus `799` … 6 districts in 2017-18 and 2 in 2018-19" (matches the gold per-year sweep below); "1,938 cells" (per-year counts sum to 1,938: 1,811 for 2011-2024 plus 127 for 2025); check descriptions "0.038%" (observed 0.038%), "6 staff, 0.005%" (2024 teachers 123,842 vs 123,848), "907 staff, 0.72%, 2025 PK-12 teachers" (125,794 − 124,887 = 907), "0.96%, 2025 support" (188 / 19,545 GREATEST-relative), certification "0.47%, 2024 support" (still the max; 2025 support is 0.46%).

## Value-Level Spot Checks

**Full 2025 reconciliation (independent rebuild).** I re-derived every 2025 composition row from `certified_personnel_2025.csv` with my own hand-written maps and sentinel logic, without importing the transform or helper, and joined on the full key with nulls equal: expected-only 0, gold-only 0, `num_staff` mismatches **0 of 143,735**. Mixed-sentinel rows (district `ALL`, school real): 0.

**4a Extreme rows (2025; also the global max across all years).**

| Trace | Bronze (file line) | Gold | Verdict |
|---|---|---|---|
| Global max | `certified_personnel_2025.csv:228235` `"ALL",…,"ALL",…,"Personnel","Full-time","PK-12 Teachers","120093"` | states, pk_12_teachers, employment_status/full_time = 120093 | MATCH |
| Min (0; 63,728 zero cells in 2025) | `:461` `"601","Appling County","ALL",…,"Certificate Level","4 Yr Bachelor's","Administrators","0"` | districts 601, administrators, 4_yr_bachelors = 0 | MATCH |
| School-level max | `:218532` `"7820613",…,"0613","Foothills Regional High School",…,"Certified Personnel","Professional","Support Personnel","560"` and `:218545` `…"Personnel","Part-time","Support Personnel","560"` | schools 7820613/0613 support professional = 560, part_time = 560 | MATCH. Plausible: the series is continuous (part_time 463 → 498 → 527 → 561 → 547 → 560, 2020-2025) |
| District-level max | `:119992` `"667","Gwinnett County","ALL",…,"Personnel","Full-time","PK-12 Teachers","12477"` | districts 667 pk_12_teachers full_time = 12477 | MATCH |
| Asian label | `:228257` `"ALL",…,"Race/Ethnicity","Asian","PK-12 Teachers","2258"` | states pk_12_teachers asian_pacific_islander = 2258 | MATCH |

**4b Ordinary traces (all 17 labels per entity).**

- Era 1, 2025, school 614/0193 Quitman Elementary, PK-12 teachers: bronze 4 Yr Bachelor's 23, 5 Yr Master's 17, 6 Yr Specialist's 5, 7 Yr Doctoral 0, Other * 0, Professional 45, Provisional 0, Full-time 45, Part-time 0, Female 39, Male 6, Asian 1, Black 14, Hispanic 0, Multiracial 0, Native American 0, White 30. Gold identical under the mapped labels. 0 mismatches.
- Era 1, 2025, new district code 7830648/0648 Excelsior Village Academies (first appears 2025; FK resolves), PK-12 teachers: bronze Professional 2, Full-time 1, Part-time 1, Female 2, Black 2, 4 Yr Bachelor's 1, 5 Yr Master's 1, rest 0. Gold identical. 0 mismatches.
- Era 2, 2015, school 644/5067 Southwest DeKalb High, administrators: bronze 5 Yr Master's 1, 6 Yr Specialist's 2, 7 Yr Doctoral 2, Professional 5, Full-time 5, Female 1, Male 4, Black 5, rest 0. Gold identical. 0 mismatches.

**§4b mask traces.**

- 2017 state, PK-12 teachers: bronze `Certified Personnel / Professional` 2689 and `Provisional` 679 → gold NULL (both). The other 15 labels match (Full-time 111072, Female 92194, Asian 1281 → asian_pacific_islander 1281). The only 2 differences are the masked cells.
- 2020 district 667, PK-12 teachers: bronze `Provisional` 81 → gold NULL; `Professional` 11050 → gold 11050 (served). The only difference is the masked cell.

**4c Sentinel year attribution (Risk 3): N/A.** The only year literals in transform.py are the mask predicates (`year == 2017`, `year == 2020`) and prose. `year` comes from `LONG_SCHOOL_YEAR` (single value `2024-25` in the 2025 file → 2025; filename year agrees).

**4d Aggregate rows (Risk 4): aggregates come from bronze, so I ran the feasibility screen.** 2025:
- District row < max school row: 127 cells, **all `part_time`** (documented multi-school dedup). Every year 2011-2025 shows the same pattern only in `part_time` (116-146 per year, 1,938 total).
- District row > school-row sum: 376 cells. 369 are `full_time`, a long-standing pattern (335-370 per year since 2011, the mirror image of the part_time dedup). The other 7 are all Pulaski County `716`: its Central Office school `8010` has 54 rows in the 2024 file and 0 in the 2025 file (`grep -c '"2024-25","716","[^"]*","8010"'` → 0), while the district aggregate still counts that staff (administrators gender sum: district 13, schools 10). A faithful passthrough of a source omission; no gold defect.
- State row ≥ sum of district rows: 0 violations (e.g. female administrators state 8,565 vs district sum 8,296; the gap includes the 30 districts without aggregates).
- Single-school districts that still publish aggregates: 1,173 of 1,173 (district, employee_type, label) cells equal their one school's row.
- No derived aggregation in the transform (no group-by or mean that builds district/state rows).

**4e Dedup tie-break (Risk 5): N/A.** Each file carries one `LONG_SCHOOL_YEAR` (asserted); years are disjoint; the collision guard passed; 0 rows deduped.

**4f Suppression: N/A.** No suppression markers in any year. 2025: 0 non-numeric `MEASURE` values in the composition families.

## Validation Cross-Read

- `_validation.json`: passed, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` (45 files), `grain_uniqueness`, `contract_quality_sql` (14 checks), `foreign_keys` (`district_code` 245 keys, `school_code` 3,375 keys resolve), and `geography_nulling` on all three levels pass. `null_rate_spikes`: pass.
- Contract `schema_hash`: `67f87ed56ccdb8c85a96fa881bb5572287a273f2d73b9d43c15d3fee280ab9aa`, unchanged from the pre-refresh contract (the contract diff touches only prose, `value_coverage` row counts and years, example queries, the GOEWS source name and URL, `year_range`, and `available_years` + 2025). `version` stays 1.0.0, which is correct (no schema change).
- **§4b masking audit: PASS.** One mask helper (`_apply_source_defect_masks`, two windows). Manifest `masked_values`: 16,446 rows for 2017 (= 139,791 × 2/17, the whole certification axis) and 8,301 rows for 2020 (= 141,117 / 17, provisional), each with a reason and years. Both are documented in the `num_staff` `description` and `null_meaning`, and enforced by `num_staff_null_only_in_defect_mask_windows` (biconditional) plus the unit-derived `num_staff_non_negative`. 2025 has 0 NULLs, as the biconditional requires.
- **§15b coverage: adequate.** 14 checks: enum, valid pairs, 51 state rows a year, complete 17-label grid, per-axis sub-grid, and four state axis-sum checks (race, certificate level, employment status, certification status, each against gender). The earlier review's missing-check findings are resolved. No district-coverage assumption exists anywhere (correct for 2025). Headroom concern: Judgment Call 2.
- **v1 parity (5d)**, output verbatim:

```
DIFFERS from v1
  v1:  None
  now: 40a1d1c4114815a33fff05f7f74475e1ee75d6d3bbe1623ff6f2caab9e6d71d9
```

  `v1: None`: `docs/rebuild/v1-baseline.yaml` has no entry for `education/gosa/certified_personnel_composition`, only the retired parent `education/gosa/certified_personnel` (a different shape). Recorded as **N/A — no v1 baseline**. The relevant baseline is the topic's own approval: the pre-refresh snapshot hashes to `025ee58531802af4986dee83e51b958b698cad31fc4d697f514e0405f9b5a0ec`, which equals `approved_gold_sha256` in `topic-status.yaml`. The current hash differs only by the three new 2025 files.

## Cross-Era Consistency

- **Regression 2011-2024 vs the pre-refresh snapshot: identical.** 42 of 42 parquet files are byte-identical (SHA-256). The only new files are `year=2025/{districts,schools,states}.parquet`. Rows per (year, level): 0 of 42 cells differ. Natural-key full join: 1,964,843 rows on both sides, 0 `num_staff` mismatches, NULL counts 24,747 / 24,747.
- **Era boundary (Era 2 → Era 1, 2022 → 2023)**: unchanged from approved gold; state gender totals 120,303 → 121,754 (teachers).
- **2024 → 2025 (new year)**: all 51 state cells move by a ratio between 0.6 and 1.29. The extremes are small-n cells: administrators `other` 10 → 6, administrators `native_american` 14 → 18. State totals (gender axis): administrators 12,388 → 12,222, teachers 123,848 → 124,887, support 18,709 → 19,357. Part-time falls (administrators 2,300 → 1,782, teachers 6,842 → 5,701), which reverses the 2024 spike (1,767 / 5,384 in 2023). No >10x jump in any adjacent pair. The adjacent-pair sweep (ratio outside [0.67, 1.5]) flags only small-n cells (≤ 222 staff) and the previously reviewed multiracial steps of 2012 and 2018.
- **3c Cross-year NULL sweep**: NULLs only in 2017 (16,446 / 139,791 = 11.76%, the certification axis) and 2020 (8,301 / 141,117 = 5.88%, provisional), both the documented masks. 2025: 0. No era-localized all-NULL column.
- **District-row coverage by year (gold = bronze)**: missing district aggregates in 2018 (6: 7820618, 7830615-7830619), 2019 (2: 7830620, 7830621), and 2025 (30). None in other years. No district row lacks school rows in any year.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only `#RPT_NAME`, `GRADES_SERVED_DESC` and the two name columns are dropped, all documented. The new 2025 `N/A` literal has no path to gold |
| Era routing | PASS | Manifest: 2023-2025 → `era_1_2023_2025_rpt_name` (11 columns), 2011-2022 → `era_2_2011_2022_base` (9 columns). The label rename changes no logic (both branches use the same key) |
| Filter logic logged + justified | PASS | One recorded filter reason. 2025: 84,550 = 228,285 × 10/27 |
| Normalization map completeness | PASS | 3 + 5 + 17 entries; 0 unmapped; `replace_strict` default would fail the manifest on a new label |
| `strict=False` casts | PASS | `MEASURE` cast; a NULL or fractional guard raises before the Int64 cast. 2025: 0 / 0 |
| Dedup keys + tie-break | PASS | Collision guard before dedup; 0 rows removed |
| Year extraction | PASS | From `LONG_SCHOOL_YEAR`, single value per file asserted, filename cross-checked |
| §4b masks (5b) | PASS | Recorded, documented, range-guarded, biconditional check |
| District-row passthrough | PASS (policy open) | Gold equals bronze for the 30 districts; see Judgment Call 1 |

## NEEDS_JUDGMENT

### Judgment Call 1: District rows for the 30 districts the 2024-25 file omits (policy already deferred to Shane)
- **Severity if confirmed**: LOW
- **Suspicion**: In 2025 gold has no district rows for 30 districts that have school rows: 29 single-school state charter / specialty districts and `799` State Schools (4 schools). A district-level query or chart for those districts ends at 2024, even though, for the 29 single-school ones, the school row is the district figure GOEWS used to publish.
- **Evidence available**: Bronze 2025: 233 districts have rows, 203 have `INSTN_NUMBER = ALL` aggregates; the missing 30 are exactly the list in the bronze doc. Gold district codes in 2025: 203; school-row districts: 233; the gold gap equals the bronze gap. For the districts that still publish aggregates, the single-school aggregate equals the school row in 1,173 of 1,173 cells (2025). State rows still cover these staff (state ≥ district sum in every cell). The limitation is stated in the contract `limitations` and the transform docstring.
- **Why uncertain**: Copying a school row into a district row is synthesis, not passthrough. It fits the 29 single-school districts but not `799` (4 schools; school sums can exceed district counts). This is a policy choice already deferred to Shane, not a data error.
- **Location**: `main()` in `src/etl/education/gosa/certified_personnel_composition/transform.py` (and the two sibling transforms, which share the bronze)
- **If confirmed, suggested fix**: Either leave as is (current, documented), or, for single-school districts only, emit a district row equal to the school row, flagged in the contract `limitations` as built rather than published, and leave `799` absent.

### Judgment Call 2: Two state axis-sum checks have single-digit headroom on support personnel in 2025
- **Severity if confirmed**: LOW
- **Suspicion**: The 2025-26 refresh may fail validation (and halt the transform) on legitimate data. The support-personnel residuals that these checks bound have grown steadily, and 2025 sits just under both tolerances.
- **Evidence available**: Executed state axis sums, 2025 support_personnel: employment_status 19,545 vs gender 19,357 → |188| vs threshold 0.01 × 19,545 = 195.45 (7.45 staff of headroom; 2024 had 22.75). certification_status 19,268 vs gender 19,357 → |89| vs 0.005 × 19,357 = 96.8 (7.8 staff of headroom; 2024 had 6.5). Employment residual (relative to gender) by year for support: 0.94% (2022), 0.93%, 0.89%, 0.97% (2025); it is always a non-negative excess. The earlier review raised the certification tolerance as a judgment call, and it was not changed.
- **Why uncertain**: Tight tolerances are tripwires for defects like 2016-17. Widening them lowers sensitivity. In the 2020 provisional defect, the teachers cell (−4.1%) would trip either tolerance, but the administrators (−0.25%) and support (−0.71%) cells pass even the current ones, so the checks are coarse guards either way. Keeping them tight risks a false halt on a legitimate trend. Shane's trade-off.
- **Location**: `_quality_checks()` → `state_employment_status_sums_match_gender_sums` (`0.01 * GREATEST(...)`) and `state_certification_sums_match_gender_sums` (`0.005 * GREATEST(...)`) in `transform.py`
- **If confirmed, suggested fix**: Widen to 0.02 (employment, kept one-sided if desired) and 0.01 (certification), and update the two descriptions. No gold change.

## Notes

- Scope: a year-2025 refresh of an approved topic. The 2025 value checks are a full rebuild from bronze (not a sample); 2011-2024 are verified byte-identical to approved gold rather than re-traced.
- Shared bronze: `data/bronze/education/gosa/certified_personnel/` (`BRONZE_DIR` in `_certified_personnel_shared.py`). The freshness gate was run on that directory.
- New 2025 district codes `7820620`, `7830648`, `7830649` resolve in the districts dimension (validator FK check; `7830648/0648` traced above).
- Validation: 24 pass / 0 fail / 0 warning; 14 contract quality checks. Contract `schema_hash` `67f87ed5…ab9aa` (unchanged); `version` 1.0.0.
- Adaptations: the verbatim 2e snippet exits at "no demographic column", so the math test used the gender axis. 3c was run as a per-year NULL sweep on `num_staff` (the only nullable non-key column; the categoricals are required non-null by the contract).
- Stale bronze-doc wording, not a gold issue: the ETL Considerations bullet "Era signature covers 2025" still names the era label `era_1_2023_2024_rpt_name`; the helper now uses `era_1_2023_2025_rpt_name`.
- Carried forward from the previous review, no new evidence in 2025: the multiracial-series steps at 2012 and 2018 (a possible `limitations` caveat) are still not mentioned in the contract. The 2025 multiracial values are continuous with 2024 (administrators 151 → 148, teachers 2,006 → 2,048, support 243 → 253).
- Review scripts (scratch, not part of the repo): `<scratchpad>/cpc_regress.py`, `<scratchpad>/cpc_2025_trace.py`, `<scratchpad>/cpc_checks.py`, `<scratchpad>/cpc_traces.py`.
