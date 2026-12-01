# Data Review: financial_efficiency_star_rating

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The FY2025 refresh is correct in the data: every 2025 value in gold reproduces
bronze exactly. All 180 district rows match on all four metrics, and all 2,239
school rows match on their three metrics: max |diff| 0, 0 NULL mismatches. The 37
dropped school rows are exactly the 37 rows with no FESR, no `PPE_Avg` and no
`SS_Avg`. The 26 kept unrated rows carry only their PPE average. Every 2016-2019
and 2024 parquet file is byte-identical to the pre-refresh snapshot, and the
snapshot's hash equals the approved baseline (`f109c399…`). So the only gold change
is the two new `year=2025` files. v1 parity **DIFFERS**, and the difference is
explained: v2 is the breaking §2a split (2.0.0), 2.1.0 added the school averages,
and FY2025 is new. One LOW required fix: a served column description now
misstates how bronze stores the rating. Three judgment items. Two are the
deferred decisions, and I agree with both. The third is a release dependency:
two served claims about the sibling `per_pupil_expenditure` become true only
after that topic is re-run.

## Manifest Verification

**Categorical maps.** `categorical_mappings` is `{}` (also `{}` before the refresh):
the topic has no recode map. `is_non_compliant` is a boolean derived from
publisher-status sentinels, so the sentinel ledger (`masked_values`) is the
artifact to verify. The FY2025 files add no sentinel. Both 2025 workbooks store
`FESR` as Excel numbers (openpyxl cell types: district `int` 91 / `float` 89;
school `float` 1,108 / `int` 1,105 / empty 63). The string-parsed reads give 0
non-numeric `FESR`, `PPE_Avg`, `SS_Avg` or `PPE_pctl` cells in either file.

| Source | Sentinel / status | Bronze count | Manifest | Gold effect | Correct? |
| --- | --- | --- | --- | --- | --- |
| district 2018 `FESR` | `Non-Compliant` (730 Talbot) | 1 | 1, [2018] | rating NULL, flag TRUE | Yes (unchanged) |
| school 2017 `FESR` | `.` / `Non-Compliant` | 103 / 1 | 103 / 1, [2017] | rating NULL, flag FALSE / TRUE | Yes (unchanged) |
| school 2018 `FESR` | `.` / `Non-Compliant in 20YY` | 127 / 3 | 127 / 3, [2018] | rating NULL, flag FALSE / TRUE | Yes (unchanged) |
| district 2025 `FESR` | none (all 180 numeric) | 0 | none | flag FALSE on all 180 (derived from a non-NULL numeric FESR, as in 2016-2019/2024) | Yes |
| school 2025 `FESR` + `note` | `note` has one value, `This school is missing one or more years of PPE or Single Score data`, on exactly the 63 unrated rows (0 rated rows carry it; 0 unrated rows lack it) | 0 status cells | none | flag NULL on all 2,239 kept rows (no status published, same as 2024) | Yes. `_school_era_2025` raises on any other note text |

`masked_values` is identical to the pre-refresh manifest (`==` on the whole list).
The 2025 files add no mask. **2c:** gold `fesr_star_rating` for 2025 is exactly the
bronze distribution. Districts: 1.0 (4), 1.5 (19), 2.0 (26), 2.5 (27), 3.0 (39),
3.5 (29), 4.0 (21), 4.5 (14), 5.0 (1). Schools: 0.5 (10), 1.0 (43), 1.5 (214),
2.0 (321), 2.5 (367), 3.0 (392), 3.5 (377), 4.0 (291), 4.5 (140), 5.0 (58), plus
26 NULL. That is the bronze doc's 63 NULL less the 37 dropped rows. All values sit
inside the contract's `[0.5, 5]` and the half-step check. **2d:** no maps, so
`unmapped_count` is N/A.

**2e Asian/PI:** N/A. `NO_NHPI_LABEL_IN_BRONZE`, and there is no demographic column.
**2f:** N/A (no demographic column).

**Row-count reconciliation (3a/3b).** Actual parquet rows are 12,232, which equals
manifest `total_gold`. Every year has `filtered == filtered_explicit`. Bronze counts
are per-fiscal-year frames, so a back-window block adds bronze and filtered rows to
the earlier fiscal year.

| Year | Bronze (old -> new) | Filtered (old -> new) | Gold district + school (old -> new) | Cause of change |
| --- | --- | --- | --- | --- |
| 2014-2022 | unchanged | unchanged | 0 (2016-2019: unchanged) | none |
| 2016 | 540 | 360 | 180 + 0 | unchanged |
| 2017 | 7,294 | 4,869 | 180 + 2,245 | unchanged |
| 2018 | 4,869 | 2,433 | 180 + 2,256 | unchanged |
| 2019 | 4,888 | 2,487 | 180 + 2,221 | unchanged |
| 2023 | 4,902 -> 7,358 | 4,902 -> 7,358 | 0 | 2025 file FY23 block: 180 district rows (overlap merged) + 2,276 school rows (2,239 merged onto the 2023 file's keys + 37 empty new-school keys under the absent-key reason) |
| 2024 | 2,455 -> 4,911 | 84 -> 2,540 | 180 + 2,191 (unchanged) | 2025 file FY24 block: 180 district merged + 2,255 school merged + 21 empty new-school keys |
| 2025 | new 2,456 (180 + 2,276) | 37 | 180 + 2,239 | 37 school rows with no rating-family fact (`no_rating_family_facts_row_lives_in_per_pupil_expenditure`) |

Reason deltas reconcile exactly:

- District merge: 1,440 -> 1,800 (+360 = FY23 + FY24).
- School first-non-null merge: 11,123 -> 15,617 (+4,494 = 2,239 + 2,255).
- Absent keys: 167 -> 225 (+58 = 37 + 21).
- No-fact rows: 116 -> 153 (+37 for 2025).
- Every other reason is unchanged.

Total filtered: 22,989 + 4,912 + 37 = 27,938. The 2025 expansion factor of 0.985
is the 37 no-fact drops, the same structure as 2024's 0.966.

## Column Coverage

All 33 district and 80 school 2025 headers were read from the manifest's
`bronze_columns` and the workbooks.

| Bronze column (2025) | Gold column here | Status |
| --- | --- | --- |
| `system_id` (both), `school_id` (school) | `district_code` (zfill 3; 7-digit charters kept), `school_code` (zfill 4) | MAPPED |
| district `PPE_Avg`, `SS_Avg`, `PPE_pctl`, `FESR` | `per_pupil_expenditure_three_year_avg`, `ccrpi_three_year_avg`, `per_pupil_expenditure_percentile`, `fesr_star_rating` | MAPPED (`DISTRICT_ROLLING_MAP_MIXED`, required by `_district_require_columns`) |
| school `PPE_Avg`, `SS_Avg`, `FESR` | `per_pupil_expenditure_three_year_avg`, `ccrpi_three_year_avg`, `fesr_star_rating` | MAPPED (`SCHOOL_ROLLING_MAP`, report-year frame only) |
| school `note` | (read only for classification) | CORRECTLY EXCLUDED: explains missing ratings; no compliance status |
| school `State_Local_Exp_PPE_Avg`, `Federal_Exp_PPE_Avg` | none | DROPPED, ledgered `read_loss` (2,239 / 2,239 non-null cells). See Judgment Call 3 |
| district `District_Excluded_Amt_23/24/25` | none | NOT CARRIED, ledgered `read_loss` (180 / 180 / 180). This is a spending-panel (family 1) column, not this topic's. See Judgment Call 2 |
| `District_*` / `Sch_*` per-year amounts, enrollment, PPE, weight, central-cost and charter-allocation workings | none | CORRECTLY EXCLUDED (the annual panel lives in `per_pupil_expenditure`) |
| `District_SingleScore_{yy}`, `Sch_SingleScore_{yy}` | none | CORRECTLY EXCLUDED per the signed-off `ccrpi_single_score` drop (see Notes) |
| `SystemName`, `SchName`, `sys_sch` | none | dimension attributes / redundant concatenated id |

The publisher's own variable-key sheets confirm the semantics of every mapped
header:

- District `PPE_Avg`: "Three-Year (FY23, FY24, and FY25) District Per-Pupil Expenditure Average".
- District `SS_Avg`: "Three-Year (FY23, FY24, and FY25) District College and Career Ready Performance Index Single Score Average".
- District `FESR`: "2025 District Financial Efficiency Star Rating".
- The school key gives the same labels at school level.

No gold column lacks a bronze source. The era signatures do not collide. The
district `era_2025` signature (`system_id`, `District_Amt_25`) cannot match the
2024 file, which carries `School_Amt_24`. The school `era_2025` signature
(`Sch_PPE_25`, `Sch_With_CC_25`, `Sch_SingleScore_25`) is disjoint from the
`era_2024` signature. Both are cross-checked against the filename year.

**Contract prose fidelity.** The FY2025-specific prose is true of gold and bronze:

- Year ranges: 2016-2019, 2024, 2025 (district) and 2017-2019, 2024, 2025 (school);
  `available_years` and `year_gaps` 2020-2023.
- Windows: FY19+FY23+FY24 (2024) and FY23+FY24+FY25 (2025), per the key sheet.
- "180 rated districts, none non-compliant."
- Counts 2,239 / 2,213 (non-null `PPE_Avg` / `SS_Avg`), 26 kept unrated, 37
  omitted, and 2,239 NULL flags.
- "up to $237,664, 2025": the global max is 667/0708, 237,664.29.
- District ratings observed 1.0-5.0. `ccrpi_three_year_avg` ≤ 100 on 2025 school
  rows (max 99.9).
- "their CCRPI averages rest on FY2023-FY2025 school single scores that no other
  served topic carries": `ccrpi_scoring_by_component`'s single score ends with 2019
  (its own quality check `ccrpi_score and ccrpi_single_score end with 2019`).

One contradiction: the `fesr_star_rating` description's bronze-storage sentence
(Fix 1). Two other served claims depend on the not-yet-re-run sibling
(Judgment Call 1).

## Value-Level Spot Checks

Bronze was read with `read_bronze_file` (first sheet, all cells as strings) and gold
from the year partitions. **Population-wide 2025 comparison:**

- District: 180 bronze rows joined 180 gold rows (0 unmatched either way). Max
  |gold − bronze| is 0.0 for `PPE_Avg`, `SS_Avg`, `PPE_pctl` and `FESR`, with 0
  NULL mismatches. `is_non_compliant` is FALSE on 180 rows.
- School: 2,239 gold rows all found in bronze. Max |diff| is 0.0 for `PPE_Avg`
  (2,239 non-null), `SS_Avg` (2,213) and `FESR` (2,213), with 0 NULL mismatches.
  The 37 bronze rows absent from gold are all class "no FESR, no `PPE_Avg`, no
  `SS_Avg`". Percentile is NULL on every school row.

**4a Extreme rows, 2025 district** (bronze `PPE_Avg, SS_Avg, PPE_pctl, FESR` →
gold `ppe_avg, ccrpi_avg, pctl, rating, flag`):

| Role | District | Bronze | Gold | Verdict |
| --- | --- | --- | --- | --- |
| max PPE avg, pctl 100 | 630 Clay County | `'31922.12', '73.6', '100', '2'` | 31922.12, 73.6, 100, 2.0, False | MATCH |
| min PPE avg, pctl 1 | 691 Long County | `'9501.81', '70.3', '1', '4'` | 9501.81, 70.3, 1, 4.0, False | MATCH |
| max SS avg, only 5.0 rating | 708 Oconee County | `'11772.880000000001', '93.1', '11', '5'` | 11772.88, 93.1, 11, 5.0, False | MATCH |
| min SS avg | 670 Hancock County | `'20943.77', '52.2', '97', '1'` | 20943.77, 52.2, 97, 1.0, False | MATCH |
| min rating (1.0) | 646 Dooly County | `'17698.100000000002', '59.9', '89', '1'` | 17698.10, 59.9, 89, 1.0, False | MATCH |

**4a Extreme rows, 2025 school** (bronze `PPE_Avg, SS_Avg, FESR`):

| Role | School | Bronze | Gold (ppe_avg, ccrpi_avg, rating, flag) | Verdict |
| --- | --- | --- | --- | --- |
| max PPE avg (global max, all years) | 667/0708 Oakland Meadow School (`Sch_K12_Enrollment_25='64'`; `Sch_PPE_23/24/25` = 261,267.22 / 244,107.06 / 207,618.59) | `'237664.29', None, None`, note = missing-data text | 237664.29, NULL, NULL, NULL | MATCH (kept unrated row) |
| min PPE avg | 625/0516 Savannah Classical Academy Charter HS | `'3057.06', '89.5', '4.5'` | 3057.06, 89.5, 4.5, NULL | MATCH |
| max SS avg | 667/1019 Gwinnett School of Mathematics, Science and Technology | `'12126.26', '99.9', '5'` | 12126.26, 99.9, 5.0, NULL | MATCH |
| min SS avg | 660/1320 Skyview High School | `'13089.78', '12.9', '2'` | 13089.78, 12.9, 2.0, NULL | MATCH |
| max rating | 607/0300 Barrow Arts and Sciences Academy | `'11348.89', '90.2', '5'` | 11348.89, 90.2, 5.0, NULL | MATCH |
| min rating | 644/0810 Elizabeth Andrews High School | `'40515.840000000004', '27.8', '0.5'` | 40515.84, 27.8, 0.5, NULL | MATCH |

**4b Ordinary traces, the two new eras:**

| Entity | Bronze | Gold | Verdict |
| --- | --- | --- | --- |
| district 657 Floyd (the contract example) | `'14141.24', '81.2', '67', '3'` | 14141.24, 81.2, 67, 3.0, False | MATCH |
| district 610 Berrien / 631 Clayton / 730 Talbot | `'11687.61','71.9','8','4'` / `'14430.38','69.2','71','2'` / `'23304.26','58.8','98','1'` | identical, flag False | MATCH |
| school 601/0103 Appling County HS (`school_id='103'` → `0103`) | `Sch_PPE_23/24/25` 11620.75 / 12300.57 / 13236.02, `Sch_SingleScore_*` 81.4 / 69.3 / 75.9, `PPE_Avg '12385.78'`, `SS_Avg '75.5'`, `FESR '3.5'` | 12385.78, 75.5, 3.5, NULL | MATCH |
| charter school 7820108/0108 Mountain Education Center | `'10244.53', '47.5', '2.5'` | district_code `7820108`, school_code `0108`; 10244.53, 47.5, 2.5, NULL | MATCH |
| kept unrated 604/0183 Baker County Learning Academy | `PPE_Avg '27282.6'`, `SS_Avg None`, `FESR None`, single scores all None, note set | 27282.60, NULL, NULL, NULL | MATCH |
| dropped 604/0102 Baker County Elementary | `Sch_PPE_23 None, Sch_PPE_24 None, Sch_PPE_25 '16426.11'`, `PPE_Avg/SS_Avg/FESR None` | no 2025 row (spending fact belongs to `per_pupil_expenditure`) | MATCH |

The 37 dropped rows all lack the FY23 block (37/37 `Sch_PPE_23` NULL; 21 also lack
FY24), which matches the bronze doc's "schools new since FY23". The 26 kept rows
have PPE in all three years but miss at least one single score (21 / 20 / 18 NULL
in FY23 / FY24 / FY25), which matches "a single-score year was missing".

**Publisher in-file identities (2025, column-swap screen):**

- District `PPE_Avg` = mean(`District_PPE_23/24/25`), max |diff| $0.0039.
- District `SS_Avg` = mean of the three single scores, max 0.033 (one-decimal
  rounding).
- School `PPE_Avg` = mean(`Sch_PPE_23/24/25`), max $0.0041 over 2,239 rows.
- `PPE_pctl` is monotone in `PPE_Avg` (the `percentile_monotone_in_ppe_three_year_avg`
  check passed). It takes 100 distinct values 1-100, and the 180 codes are 601-793,
  set-identical to every other publication year.
- The 2025 rating grid has the same shape as 2024. 1.0 stars sit at pctl 89-98 /
  SS 52.2-59.9 (2024: 90-98 / 51.8-59.3). 4.5 stars sit at pctl 1-19 / SS
  80.2-87.0 (2024: 1-17 / 80.2-88.0).

**Regression of 2016-2019 and 2024 (vs the pre-refresh snapshot):**

- All 9 earlier parquet files are byte-identical (sha256 prefixes): 2016
  `c20b2c84…`; 2017 `177cf199…`/`c55cf090…`; 2018 `96852c0e…`/`dad20670…`; 2019
  `4f2d8a6e…`/`d08aba93…`; 2024 `3819ecbc…`/`93284e3d…`.
- All 20 (metric, year) `metric_stats` cells are equal.
- The old 17 `files_processed` entries and the old 2 `read_loss` events are equal.
- The snapshot's gold hash, recomputed with `approve_topic._hash_paths`, is
  `f109c3992e8f0c5953d72f529092d44fe6123efed76ebea8dabb9684a52e975f`. That equals
  the `approved_gold_sha256` in `topic-status.yaml` (approved 2026-09-05).

**4c Sentinel year-attribution (Risk 3): PASS.** `transform.py`'s year literals are
prose and quality SQL. The year-bearing sentinels are routed by the shared
`sentinel_year_map`, and the 2025 files carry none. Re-traced in gold (unchanged
bytes):

- Cirrus 7830611/0611: 2017, 2018 and 2019 are NULL/TRUE (2018-file
  `Non-Compliant in 2017` routed to 2017). 2024 is 2.0/NULL; 2025 is 2.0/NULL
  (bronze `'2'`).
- 730/0190: 2017 is 1.5/False (not back-routed), 2018 NULL/TRUE.

The six TRUE flags in gold are exactly the documented six.

**4d Aggregate rows (Risk 4): N/A for derivation; feasibility screen PASS.**

- No row is derived by the transform. District and school rows are independent
  publisher downloads, and ratings are not summable.
- Screen: a district's three-year PPE average should sit within its schools' range
  (3-digit systems). 2025 has 2 outliers: 604 Baker 19,472.81 vs schools
  22,480.71-27,282.60, whose regular schools 0102/0184 are new and dropped; and 662
  at $15.82 below its minimum school. 2024 also has 2 (604, 765).
- The CCRPI average is not a school mean. 3 districts fall outside their school
  range in both 2024 and 2025.
- Same incidence before and after: no new defect signature.

**4e Dedup tie-break (Risk 5): PASS.** FY2023 and FY2024 are now covered by two
publications at both levels. Rating-family columns are overlaid only on each
workbook's report-year frame (`_district_attach_rolling`,
`_school_attach_report_year_metrics`), so the 2025 file's FY24 block carries NULL
rating cells and cannot compete in the first-non-null merge. Byte-identical 2024
partitions prove the 2024 publication won every 2024 cell.

**4f Suppression: N/A.** No cell-level suppression in either 2025 file (bronze doc;
`no_suppression_markers` passed). The 2025 files carry no sentinel.

## Validation Cross-Read

`_validation.json` (2026-10-25T01:47:02Z, after manifest `generated_at`
01:43:41Z): **passed, 21 pass / 0 fail / 1 warning.**

- `contract_parquet_schema`: 11 files.
- `contract_quality_sql`: all 18 checks (15 authored + 3 unit-derived), including
  the renamed `school_rolling_only_in_2019_2024_2025`.
- `grain_uniqueness`: `year, district_code, school_code`.
- `foreign_keys`: 226 district keys, 2,352 school keys resolve.
- `geography_nulling`: districts and schools.
- The one warning, `null_rate_spikes`, is the expected structural pattern:
  `per_pupil_expenditure_three_year_avg` and `ccrpi_three_year_avg` are ~92.6% NULL
  in 2017/2018 because no 2017/2018 school file has a `PPE_Avg`/`SS_Avg` header
  (the manifest's `bronze_columns` show only `FESR`, `Notes`). This is documented in
  `null_meaning` and enforced by `school_rolling_only_in_2019_2024_2025`.

Contract `version: 2.1.0` and `schema_hash`
`388fc5498ebc79a423c540b8a32ea8ff4fd6351d222cf2ef695e8f9f99d89fa1` are unchanged
from the pre-refresh contract. That is correct: a new year adds no column, enum
value or grain change. `scripts/check_bronze_freshness.py`: "PASS: all 19 bronze
file checksums match; no unanalyzed files".

**§4b masking audit (5b).** `transform.py` has no `_null_*` helper. The shared
masks are unchanged and the 2025 files add none. Each `fesr_star_rating` mask
class (1 + 103 + 1 + 127 + 3 = 235) is:

- recorded on the manifest;
- described in the column's contract `description`;
- guarded by `value_min 0.5` / `value_max 5` and `fesr_star_rating_half_step`.

Pass-through masks on columns this topic does not serve (school placeholder $0,
the 2021 PPE trio) are the documented shared-manifest scoping.

**§15b coverage (5c).** The 15 authored checks cover the 2025 shape: the six report
years, the school years, the rolling-average era limit extended to 2025, rating
implies averages (2019/2024/2025), the 0-100 CCRPI scale on 2025 school rows,
rating or flag on every district row, the 180 universe, and percentile
monotonicity. No obvious invariant is missing for the new year. One optional
addition: `is_non_compliant IS NULL` on every 2019/2024/2025 school row except
2019 7830611/0611. That claim is asserted in served `null_meaning` but held only
by construction (`pl.lit(None)` plus the raise on unknown note text). Not
required.

**v1 parity (5d), verbatim output:**

```
DIFFERS from v1
  v1:  d511dc22b5de9cd330920561941310348ef6ed5407a3a6e9bd941845966305dc
  now: 66334791f05b6471e40d05ff668f82c11fd5f08f6d5982a57fc24bb62b5e7149
```

Explained. The v1 baseline hashes the pre-split merged FY2014-FY2024 panel. v2 is
the breaking 2026-07 §2a split (report-year rows, 5 columns). 2.1.0 (2026-09) added
the 2019/2024 school averages and the 100 + 22 kept unrated school rows. Today adds
only `year=2025/{districts,schools}.parquet`: every earlier file is byte-identical,
and the pre-refresh hash equals the approved baseline `f109c399…`.
`check_approved_topics.py` will report drift on this topic until it is
re-approved.

## Cross-Era Consistency

- **Overlap years:** FY2023 (non-report, filtered) and FY2024 now each have two
  publications. The publication-wins overlay leaves no competing rating value (4e);
  the 2024 bytes are unchanged.
- **Era-boundary continuity (3d), district means:**

  | Year | PPE 3-yr avg | CCRPI avg | Rating mean | Percentile mean |
  | --- | --- | --- | --- | --- |
  | 2016 | 8,659.81 | 72.34 | 2.883 | 50.28 |
  | 2017 | 9,006.93 | 72.66 | 2.889 | 50.28 |
  | 2018 | 9,375.25 | 72.45 | 2.874 | 50.28 |
  | 2019 | 9,835.04 | 72.78 | 2.900 | 50.28 |
  | 2024 | 12,646.69 | 72.84 | 2.900 | 50.28 |
  | 2025 | 14,218.29 | 72.69 | 2.903 | 50.28 |

  The 2024→2025 PPE step (×1.124) is consistent with dropping FY19 from the window
  and adding FY25 (nominal dollars). There is no >10x jump and no revert pattern.
- **School continuity:** median PPE avg 12,432.20 → 14,089.56 (×1.133); CCRPI
  mean 73.82 → 73.57; rating mean 2.965 → 2.941.
- **Same schools in both years (2,174):** PPE-avg ratio median 1.136 (IQR
  1.111-1.164), correlation 0.954. CCRPI-avg correlation 0.955. Rating correlation
  0.942. 1,362 schools keep the same rating and none moves ≥ 2 stars.
- **Same districts:** 122 keep their rating, 29 rise, 29 fall (two of three window
  years are shared). Key alignment is sound: a mis-padded `school_code` would
  destroy these correlations and fail the FK check.
- **Cross-year NULL sweep (3c), per level:** only structural flags.
  - School `per_pupil_expenditure_three_year_avg` / `ccrpi_three_year_avg` NULL in
    2017/2018 (no source column).
  - School `per_pupil_expenditure_percentile` NULL every year (district-only by
    design).
  - School `is_non_compliant` NULL in 2019/2024/2025 (no status column; 2025 same as
    2024).
  - District rows: no flags.
- **District universe:** the 180 codes are set-identical in all six publication
  years. Charter-authorizer codes appear on school rows only (41 rows in 2025).

## Transform Logic Risks

| Risk | Severity | Details |
| --- | --- | --- |
| Silent column drops | PASS | The two new unmapped 2025 column groups (`District_Excluded_Amt_{yy}`; school `*_Exp_PPE_Avg`) are ledgered as acknowledged `read_loss` events with non-null cell counts. `District_Excluded_Amt_{yy}` is also listed in `required` so the ledger cannot name an absent header. |
| Era routing correctness | PASS | New district/school `era_2025` signatures are distinct from every earlier era and cross-checked against the filename year. Every rating-family header is required (`_district_require_columns`; the rolling-columns raise in `_school_attach_report_year_metrics`). |
| Filter logic logged + justified | PASS | 37 no-fact 2025 rows and the 58 new back-window absent keys ledgered; `filtered == filtered_explicit` every year. |
| Normalization completeness vs the structure doc | PASS | The doc's 2025 statements (numeric FESR, no sentinel, `note` = missing-data text only) are enforced: the numeric path plus a raise on any other `note` text. |
| `strict=False` casts | PASS | 0 non-numeric cells in any 2025 rating-family column, so the casts NULL nothing silently. |
| Dedup keys + tie-break | PASS | Report-year-only overlay; byte-identical 2024. |
| Year extraction | PASS | Fiscal years from the 2-digit block suffixes (`_23/_24/_25`); report year 2025 = filename year = key-sheet "2025 … Star Rating". |
| §4b masks (5b) | PASS | No new masks; 235 rating cells unchanged. |
| Served prose on bronze storage type | LOW | Fix 1. |

## Required Fixes

### Fix 1: `fesr_star_rating` description says bronze stores the rating "as strings in later files"; the 2025 files and the 2019/2024/2025 school files store numbers
- **Severity**: LOW
- **Issue**: The served column description says "Bronze stores it as Float64 in
  early files and as strings in later files". After the refresh the latest files,
  both 2025 workbooks, store `FESR` as numbers. The school files have been the
  reverse of the sentence all along: text sentinels mixed into 2017/2018, numbers
  in 2019/2024/2025. The sentence is now false for the newest publication at both
  levels. Low impact: it describes source storage, not the served values, and the
  NULLing statement that follows it is correct. This is outside the enumerated
  prose-audit subjects, hence LOW rather than MEDIUM.
- **Evidence**: Cell types read this review:
  - District 2016 `float`/`int` 92/88.
  - District 2018 numbers plus 1 `str` (Talbot).
  - District 2019 and 2024 `.xls` `text` 180/180.
  - **District 2025 `int` 91 / `float` 89.**
  - School 2017 `int` 1,071 / `float` 1,070 / `str` 104; school 2018 numbers plus
    `str` 130.
  - School 2019 `number` 2,120 / empty 133; school 2024 `number` 2,169 / empty 106.
  - **School 2025 `float` 1,108 / `int` 1,105 / empty 63.**

  Bronze doc, District Pattern F: "`FESR` is numeric in every row (no `Non-Compliant`
  sentinel this year)". The transform's own `notes` entry (not emitted into the
  contract) has the right breakdown: "districts store FESR numeric in 2016-2018 and
  2025 and as strings in 2019/2024".
- **Location**: `_emit_contract_and_readme` in
  `src/etl/education/gosa/financial_efficiency_star_rating/transform.py` (the
  `fesr_star_rating` column `description`).
- **Suggested fix**: Replace the sentence with something like: "Bronze stores it as
  numbers in the 2016-2018 and 2025 district files and the 2019/2024/2025 school
  files, as text in the 2019/2024 district files, and as numbers mixed with text
  status sentinels in the 2017/2018 school files." Re-run the transform. This is
  prose only, outside `schema_hash`; gold bytes are unaffected.

## NEEDS_JUDGMENT

### Judgment Call 1: Two served claims hold only after `per_pupil_expenditure` is re-run on the same bronze
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The contract now says:
  - (a) "The annual spending panel behind the ratings (expenditures, FTE enrollment,
    per-pupil expenditure, FY2014-FY2025) lives in the sibling per_pupil_expenditure
    topic" (`limitations`);
  - (b) "the 2024 and 2025 values equal the served three-year mean of their window
    (max difference $0.004)" (`per_pupil_expenditure_three_year_avg.description`;
    also in `limitations`).

  The sibling's gold still stops at FY2024 (`data/gold/education/per_pupil_expenditure/`
  has `year=2014` … `year=2024`), so both are false of the served surface today.
  Publishing this topic's gold and contract alone would ship a grounded claim of
  FY2025 spending data that the API cannot return.
- **Evidence available**: The claims will be true once the sibling is re-run.
  - Its FY2023/FY2024 school and district PPE equal the 2025 file's FY23/FY24
    blocks exactly: max |diff| 0.0 at both levels.
  - Mean(served FY23, served FY24, bronze `Sch_PPE_25`) vs the 2025 school `PPE_Avg`
    has max |diff| $0.0041 over 2,239 rows, with 0 rows > $0.01.
  - The FY2025 sibling rows will come from the 2025 file, its own base publication.
- **Why uncertain**: This is a release-sequencing matter, not a defect in this
  topic's data. The caller states the sibling has not been re-run yet, and the
  refresh plan presumably re-runs it.
- **Location**: release process. The prose lives in `_emit_contract_and_readme` in
  `transform.py`.
- **If confirmed, suggested fix**: Re-run `per_pupil_expenditure` (shared
  `_fesr_shared.py`), review it, then approve, commit and `rclone copy` both topics
  together. Do not push this topic's `year=2025` gold or merge its contract before
  the sibling's FY2025 rows exist. After the sibling run, re-check (b) against its
  served FY2025 school `per_pupil_expenditure`.

### Judgment Call 2: `District_Excluded_Amt_{yy}` (FY23-FY25) is not carried
- **Severity if confirmed**: LOW (for this topic)
- **Suspicion**: The 2025 district workbook adds a district excluded-expenditure
  figure (180 non-null cells per year). It is deliberately not carried and is
  ledgered as an acknowledged `read_loss` dropped-column event pending an owner
  schema decision.
- **Evidence available**:
  - It is a family-1 spending amount for one fiscal year (bronze doc measure-family
    table). It is no input to the rating, so this topic loses nothing it should
    serve. I agree with the deferral here.
  - Evidence relevant to the owner's choice in `per_pupil_expenditure`: it is
    **not** the district analogue of the school `excluded_expenditures`. Summed
    2025 school `Sch_Excluded_25` covers only a median 7.0% of
    `District_Excluded_Amt_25` (p05 2.8%, p95 20.6%) across the 3-digit districts.
  - The district figure is itself a median 2.88x `District_Amt_25` (bronze doc
    medians: excluded $138.0M vs amount $45.8M).
  - So the transform note's option "populate `excluded_expenditures` on the
    FY2023-FY2025 district rows" would put two different quantities in one column.
- **Why uncertain**: It is an owner schema decision for the sibling topic, and the
  publisher's key labels it only "FY25 District Excluded Expenditures" (no
  definition).
- **Location**: `DISTRICT_ERA_SPECS["era_2025"]["dropped_columns"]` /
  `DISTRICT_DROPPED_NOTE` in `src/etl/education/gosa/_fesr_shared.py`.
- **If confirmed, suggested fix**: Leave it ledgered. If it is carried, use a new
  district-only `per_pupil_expenditure` column with its own definition (minor bump
  there), not `excluded_expenditures`. Consider revising `DISTRICT_DROPPED_NOTE` to
  drop or caveat the `excluded_expenditures` option given the 7% coverage.

### Judgment Call 3: The school `*_Exp_PPE_Avg` split stays dropped although it reconciles in 2025
- **Severity if confirmed**: LOW
- **Suspicion**: The original drop rested partly on "does not reconcile to
  `PPE_Avg`". In the 2025 file it does.
- **Evidence available**:
  - Exact reconciliation recomputed this review (|`PPE_Avg` −
    `State_Local_Exp_PPE_Avg` − `Federal_Exp_PPE_Avg`| on 2,239 rows): 1,549 rows
    at $0.00, 688 at $0.01, and 2 at $0.02 (none > $0.025).
  - For comparison, 2019 has 358 rows > $0.015 (max $2,493.83) and 2024 has 15
    (max $134.27).
  - The split is no rating input. Carrying it would give a one-year-clean,
    two-year-inconsistent column. I agree with keeping it dropped on the
    no-rating-input rationale, as the updated ledger note says.
- **Why uncertain**: It is an owner-accepted loss. Only its stated rationale changed
  for 2025.
- **Location**: `SCHOOL_DROPPED_ROLLING_COLUMNS`, `SCHOOL_SPLIT_RECONCILIATION`,
  `_record_dropped_school_rolling_columns` in `_fesr_shared.py`.
- **If confirmed, suggested fix**: Keep the drop. Optional precision cleanup of the
  ledger counts, which are float-noise artifacts of the `> 0.01` test:
  - The 2025 note's "317 of 2,239 rows differ from PPE_Avg by more than $0.01 (max
    $0.02)" is really 688 rows at one cent plus 2 at two cents.
  - The bronze doc's "496 of 2,239" does not reproduce under any threshold tried.
  - The 2019/2024 counts (638 / 319) carry the same artifact (358 / 15 rows exceed
    $0.015). Their non-reconciliation conclusions still hold.

  A `> 0.015` threshold, or a count per cent value, would state the result exactly.

## Notes

- Freshness:
  - `transform.py` mtime 01:22:02Z and `_fesr_shared.py` 01:17:18Z (EDT 21:17),
    both before manifest `generated_at` 01:43:41Z; validation 01:47:02Z (FRESH).
  - `read_loss`: 4 events, all `lost_rows 0` with a `note`. These are the 2019,
    2024 and 2025 school split drops and the 2025 district excluded columns. All
    acknowledged.
- Contract diff vs the pre-refresh contract:
  - Only prose and quality-check text/SQL changed: year lists extended to 2025, the
    GOEWS publisher rename (`source`, `source_url`, tags), example queries moved to
    2025, `available_years` + 2025, `year_range` 2016-2025, and one check renamed.
  - `version` 2.1.0 and `schema_hash` unchanged. The quality-check count stays 18.
- Gold hash now `66334791f05b6471e40d05ff668f82c11fd5f08f6d5982a57fc24bb62b5e7149`,
  against the approved `f109c3992e8f…`. Re-approval (`/approve-topic`) is needed.
  The delta is the two 2025 files only.
- Cross-topic flag (extends the 2026-09 review's note): the 2025 workbooks add
  FY2025 single scores (`Sch_SingleScore_25` 2,254 non-null, `District_SingleScore_25`
  180). Like FY2023/FY2024, they appear on the served surface only in averaged form,
  as this topic's `ccrpi_three_year_avg`. `ccrpi_scoring_by_component` serves no
  single score after 2019.
- `scripts/check_contracts.py` was not run (known local datacontract-cli/apiVersion
  mismatch; environment issue per the caller).
