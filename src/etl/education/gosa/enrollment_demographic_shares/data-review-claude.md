# Data Review: enrollment_demographic_shares

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This review covers the 2025 refresh: the new 2024-25 bronze file, the revised 2023-24 file, and
the rebuilt education dimensions. The data is correct. An independent re-read of the 2025 bronze
CSV, using its own column-to-demographic map, matches all 30,384 gold cells bit for bit
(`value mismatches: 0`, `bit-exact mismatches: 0`). Every 2025 NULL traces to a `TFS` cell
(5,477) or a blank cell (255), and the two add up to gold's 5,732 NULLs. The 19 DJJ Regional
Youth Detention Center rows each carry ED = 1.0 and 11 NULLs, as published. 2004-2024 gold is
byte-identical to the pre-refresh snapshot: 61 of 61 files, no byte differences. Hashing the
2004-2024 subset alone gives exactly the approved baseline `cafc488d…`. The revised 2024 file
also re-reconciles cell for cell against 2024 gold.

**v1 parity: DIFFERS, fully explained.** The v1 hash `049e2616…` was already superseded by
`cafc488d…` before this refresh. That change came from the pure-rename refactor
`pct_of_enrollment` → `enrollment_ratio`, recorded in the previous review. The refresh only adds
the `year=2025` partition (now `240a6294…`); the 2004-2024 part still hashes to `cafc488d…`.

The contract keeps version 2.0.0 and `schema_hash` `722d179d…`, which follows the version
policy: the refresh adds a year, no new enum value, no new column and no grain change. Every new
2025 claim in the served prose was re-measured and holds. The one Required Fix is a LOW
prose contradiction: a stale sentence in the `male_female_shares_sum_to_one` description, which
the refresh edited but left in place.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `demographic` | 24 (12 wide columns → key, plus 12 labels → key) | 12 of 12 wide columns | 0 | PASS |
| `met_ayp` | 2 | `No`, `Yes` | 0 | PASS |
| `improvement_status` | 5 | `ADEQ`, `ADEQ_DNM`, `DIST`, `NI`, `NI_AYP` | 0 | PASS |

The three maps are byte-identical to the pre-refresh manifest
(`{'demographic': True, 'improvement_status': True, 'met_ayp': True}`), and `reclassified` is
unchanged (the two 2022 charter aggregates).

**2b. Every map entry reviewed for meaning:**

| bronze → gold | correct? |
|---|---|
| `pct_asian_pacific_islander` / `Asian/Pacific Islander` → `asian_pacific_islander` | YES. The §5b combined bucket (see 2e) |
| `pct_black` / `Black` → `black` | YES |
| `pct_hispanic` / `Hispanic` → `hispanic` | YES |
| `pct_native_american` / `Native American` → `native_american` | YES |
| `pct_multiracial` / `Multiracial` → `multiracial` | YES |
| `pct_white` / `White` → `white` | YES |
| `pct_migrant` / `Migrant` → `migrant` | YES |
| `pct_economically_disadvantaged` / `Economically Disadvantaged` → `economically_disadvantaged` | YES |
| `pct_students_with_disabilities` / `Students With Disabilities` → `students_with_disabilities` | YES |
| `pct_english_learners` / `Limited English Proficient` → `english_learners` | YES. LEP is the older name for the same population |
| `pct_male` / `Male` → `male`; `pct_female` / `Female` → `female` | YES |
| `Yes` → `yes`; `No` → `no` | YES |
| `ADEQ`/`ADEQ_DNM`/`DIST`/`NI`/`NI_AYP` → lowercase | YES. Codes kept, only the case changes |

The bronze → wide renames for Era 7 (2023-2025) are confirmed by the independent 2025
reconciliation. It used its own map (`ENROLL_PCT_NATIVE`→`native_american`,
`ENROLL_PCT_ED`→`economically_disadvantaged`, and so on) and matched all 30,384 cells, so no
column is swapped.

**2c.** For all three columns, `gold_values_produced` equals the contract `enum`. **2d.**
`unmapped_count` = 0 everywhere.

**2e. Asian / Pacific Islander (Risk 1): PASS, positive evidence for the combined convention.**
The bronze doc has no NHPI label. Its only hits are the line "2025 still publishes the six race
buckets and no Pacific Islander column" and the `pct_asian_pacific_islander` mapping. The skill's
math test hits its guard: there is no `demographic == 'all'` row, by design, because the source
publishes no total share. The adapted test sums the six state race shares per year:
`(2004, 1.01, 6) … (2022, 1.0, 6), (2023, 1.0, 5), (2024, 1.0, 5), (2025, 1.0, 5)`.
2025: `asian_pacific_islander 0.05, black 0.36, hispanic 0.2, multiracial 0.05, native_american None (TFS), white 0.34`,
summing to 1.0. Six buckets with no remainder cover all enrollment, so the bare "Asian" bucket
must include NHPI. Mapping it to `asian_pacific_islander` is correct.

**2f. Mutual exclusivity (Risk 6): PASS, single convention.** Gold has `asian_pacific_islander`
only, never `asian` or `pacific_islander`.

**Row-count reconciliation:**

| year | bronze | ×12 | removed | gold | note |
|---|---|---|---|---|---|
| 2004 | 2,319 | 27,828 | 1,320 | 26,508 | 1 junk row (12 long rows) + 109 exact duplicate rows (1,308) |
| 2005-2008, 2010-2024 | — | — | 0 | bronze × 12 | expansion factor exactly 12.0 |
| 2009 | 2,418 | 29,016 | 48 | 28,968 | 4 duplicate-key groups |
| **2025** | **2,532** | **30,384** | **0** | **30,384** | 2,323 school + 208 district + 1 state (bronze doc) → 27,876 + 2,496 + 12 rows |
| total | 53,896 | 646,752 | 1,368 | **645,384** | |

**3b.** Parquet rows, read directly: `total 645384`, which equals manifest `total_gold`
(645,384). 2025 by file: `schools 27876`, `districts 2496`, `states 12`. 2004-2024 row counts
and per-year `metric_stats` are identical to the pre-refresh manifest (no diffs printed).

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `LONG_SCHOOL_YEAR` (2011+, cross-checked against the filename; 2025 = `['2024-25']`) / filename year (2004-2010) | `year` | MAPPED |
| `SCHOOL_DSTRCT_CD` / ID part 1 | `district_code` | MAPPED (2025: 3-digit ×2,452, 7-digit ×80) |
| `INSTN_NUMBER` / ID part 2 | `school_code` | MAPPED (2025 school codes all 4-digit) |
| `ENROLL_PCT_{ASIAN,NATIVE,BLACK,HISPANIC,MULTIRACIAL,WHITE,MIGRANT,ED,SWD,LEP,MALE,FEMALE}` (all era spellings) | `demographic` + `enrollment_ratio` (unpivoted) | MAPPED |
| `Met AYP` / `ayp_status`, `Improvement Status` / `ni_status` (2004-2010) | `met_ayp`, `improvement_status` | MAPPED (NULL in 2025: `AYP non-null in 2025: 0`) |
| `DETAIL_LVL_DESC` / sheet name / ID pattern | — (partition file) | CORRECTLY EXCLUDED |
| `#RPT_NAME` (constant `Enrollment_by_Subgroup_Metrics`) | — | CORRECTLY EXCLUDED |
| `SCHOOL_DSTRCT_NM`, `INSTN_NAME`, `GRADES_SERVED_DESC` (incl. the new 2025 `N/A`) | — (dimension attributes) | CORRECTLY EXCLUDED |
| 9 program `ENROLL_COUNT_*` / `ENROLL_PCT_*` / `ENROLL_PERCENT_EIP_K_5` pairs | — (sibling `enrollment_program_participation`) | CORRECTLY EXCLUDED |

No gold column lacks a bronze source. The rename maps are unchanged by the refresh; the shared
module diff touches only docstrings and the era label `era_c_2023_2024` → `era_c_2023_2025`.

**Contract prose against the bronze doc and gold: no contradiction with bronze.** Each new or
changed 2025 claim was re-measured on gold:

| contract / docstring claim | measured | verdict |
|---|---|---|
| coverage "2003-04 through 2024-25", summary "2004-2025", `year_range 2004-2025` | 22 partitions 2004-2025, `year_gaps: []` | TRUE |
| "0 [literal zeros] in each of 2023, 2024 and 2025" | gold zero rows by year end at `(2022, 5815)`; bronze 2025 `literal0` = 0 in all 12 columns | TRUE |
| "19 DJJ (district 891) RYDC schools … only the ED share, 1.0" | `2025 school entities with exactly 1 non-null share: 20 by district [('891', 19), ('614', 1)] ed values [None, 1.0]` (the 614 entity is Brooks Co ELC, migrant only) | TRUE |
| "statewide 0.68 (0.64 in 2024)" | `2024 state ED [0.64]`, `2025 state ED [0.68]` | TRUE |
| "school median 0.83 (0.73 in 2024)" | `2024 … school median 0.73`, `2025 … school median 0.83` | TRUE |
| "schools at exactly 1.0 … from 15% to 34%" | 2024 `15.148% of rows` / `15.253% of non-null`; 2025 `33.620%` / `33.824%` | TRUE |
| "values above 1.0 … 2004-2010 … all other demographics stay within [0, 1.02]" | `values > 1.02`: 2004 ED/SWD, 2006 ED, 2008 ED only; 2025 max `1.0` | TRUE |
| race check "0.93-1.02 over 46,718 entity-years" | `nonzero n 46718 min 0.93 max 1.02 >0.10 dev 0` (2025 adds 225 groups, range 0.99-1.02) | TRUE |
| male+female "0 of 22,403 non-NULL pairs" beyond 0.03 | `male+female pairs 22403 max dev 0.01 >0.03 0` | TRUE |
| "2023-2025 TFS extends to all demographic-share columns" | 2025 TFS counts > 0 in all 12 columns (ASIAN 675 … FEMALE 19), the same as the bronze doc table | TRUE |
| docstring/notes "26 district codes … (16 in 2024)", "16 codes in 2023 and 2024" | `2023 … 16`, `2024 … 16`, `2025 … 26` (incl. `799`, `891`) | TRUE |

The one contradiction found is internal to the contract, not against bronze (Fix 1).

## Value-Level Spot Checks

All 2025 bronze lines are quoted from `enrollment_by_subgroup_programs_2025.csv`. Bronze columns
run ASIAN, NATIVE, BLACK, HISPANIC, MULTIRACIAL, WHITE, MIGRANT, ED, SWD, LEP, …, MALE, FEMALE.

**Full-year reconciliation (2025, every cell).** The bronze is re-read independently
(`infer_schema_length=0`, own map, `TFS` → NULL, /100):
`gold rows 30384 expected 30384` · `unmatched bronze-side: 0 unmatched gold-side: 0` ·
`value mismatches: 0` · `bit-exact mismatches: 0` ·
`bronze TFS cells 5477 bronze blank cells 255 gold nulls 5732`. **MATCH.** The same script on
the revised 2024 file gives `gold rows 30276 expected 30276 … value mismatches: 0 … bit-exact mismatches: 0`.
**MATCH.**

**4a. Extreme rows**

| trace | bronze | expected | gold | verdict |
|---|---|---|---|---|
| 2025 min (0.001) | line 569 `"School","631","Clayton County","0114","Elite Scholars Academy School",…,"15","TFS","63","17","4","1","TFS","100",".1","5",…,"47","53"` | leading-dot `.1` → 0.001; ED 100 → 1.0 | SWD **0.001**, ED 1.0, API 0.15, black 0.63, hispanic 0.17, multiracial 0.04, white 0.01, EL 0.05, male 0.47, female 0.53, native/migrant NULL | MATCH |
| 2025 max (1.0) | 810 ED rows, plus black 3, EL 2, female 7, hispanic 1, male 9, SWD 6 at exactly 100; no bronze value > 100 (column maxima ≤ 100.0) | 1.0 | `2025 max 1.0` | MATCH |
| global max (1.32) | 2008 `School Level` `'SysSchoolID': '705:108' … 'Mountain Creek Academy' … 'Economically Disadvantaged Percentage of Enrollment': '132', 'With Disabilities …': '32', 'Met AYP': 'No', 'Improvement Status': '.'` | ED 1.32, SWD 0.32, met_ayp no, improvement_status NULL | ED **1.32**, SWD 0.32, white 0.84, hispanic 0.16, met_ayp `['no']`, improvement_status `[None]` | MATCH |
| global min (0.0) | 2022 state `'ENROLL_PERCENT_NATIVE': '0', 'ENROLL_PERCENT_MIGRANT': '0', … 'ENROLL_PERCENT_ED': '45', 'ENROLL_PERCENT_SWD': '12.7'` | real 0 → 0.0 | native 0.0, migrant 0.0, ED 0.45, SWD 0.127 | MATCH |

**4b. Ordinary traces (2025 first, then one per earlier era)**

| entity | bronze | gold | verdict |
|---|---|---|---|
| 2025 State | line 2533 `"State","ALL",…,"ALL",…,"5","TFS","36","20","5","34","TFS","68","13.5","12",…,"51","49"` | API 0.05, native NULL, black 0.36, hispanic 0.2, multiracial 0.05, white 0.34, migrant NULL, ED 0.68, SWD 0.135, EL 0.12, male 0.51, female 0.49; both geography keys NULL | MATCH |
| 2025 District 601 | line 2 `"District","601","Appling County","ALL",…,"1","TFS","20","20","5","55","7","99","16.1","13",…,"51","49"` | 0.01, NULL, 0.2, 0.2, 0.05, 0.55, 0.07, 0.99, 0.161, 0.13, 0.51, 0.49; school_code NULL | MATCH |
| 2025 School 601/0103 | line 212 `"School","601",…,"0103","Appling County High School",…,"1","TFS","24","19","4","52","7","99","17","8",…,"52","48"` | 0.01, NULL, 0.24, 0.19, 0.04, 0.52, 0.07, 0.99, 0.17, 0.08, 0.52, 0.48 | MATCH |
| **2025 DJJ RYDC 891/1898** | line 2509 `"School","891","Department of Juvenile Justice","1898","Aaron Cohn Regional Youth Detention Center","N/A",,,,,,,,"100",,,,…` | ED **1.0**; the other 11 demographics NULL; 12 rows present | MATCH |
| 2025 DJJ YDC 891/0104 | line 2510 `…"0104","Atlanta Youth Development Campus",…,"TFS","TFS","71","4","TFS","25","TFS","100","12.5","4",…,"100","TFS"` | API NULL, native NULL, black 0.71, hispanic 0.04, multiracial NULL, white 0.25, migrant NULL, ED 1.0, SWD 0.125, EL 0.04, male 1.0, female NULL | MATCH |
| 2025 DJJ YDC 891/0598 | line 2522 `…"Macon Youth Development Campus",…,"TFS","TFS","89","3","TFS","8","TFS","100","25","TFS",…,"TFS","100"` | black 0.89, hispanic 0.03, white 0.08, ED 1.0, SWD 0.25, female 1.0, male NULL | MATCH |
| 2025 blank-not-TFS small school 614/0395 | line 329 `"Brooks County Early Learning Center","PK",,,,,,,"1",,"TFS","TFS",…` | migrant 0.01; the other 11 NULL | MATCH |
| 2010 (abbreviated headers) 601:103 | `'A': '1', 'B': '24', 'H': '8', 'N': '0', 'U': '2', 'W': '65', 'L': '1', 'ED': '57', 'S': '15', 'ayp_status': 'No', 'ni_status': 'ADEQ_DNM'` | 0.01, 0.24, 0.08, 0.0, 0.02, 0.65, EL 0.01, ED 0.57, SWD 0.15; met_ayp `no`, improvement_status `adeq_dnm`; migrant/male/female NULL | MATCH |
| 2015 (sex-gap era) 601/0103 | `ASIAN '1', NATIVE '0', BLACK '22', HISPANIC '11', MULTIRACIAL '2', WHITE '64', MIGRANT '4', ED '59', SWD '12.7', LEP '2'` | 0.01, 0.0, 0.22, 0.11, 0.02, 0.64, 0.04, 0.59, 0.127, 0.02; male/female NULL | MATCH |

2004-2009 and 2011-2023 are covered by the byte-identity proof. The 2004-2024 gold is the same
bytes as the approved gold, which the 2026-09-03 review traced cell by cell across all five
transform eras.

**4c. Year attribution (Risk 3): PASS.** No year is parsed from a data string. 2025
`LONG_SCHOOL_YEAR` is `['2024-25']` → 2025, cross-checked against the filename by
`_transform_era_bc`, which raises on drift.

**4d. Aggregate feasibility (Risk 4): PASS.** Aggregates come from bronze, so the check is
whether each published district share lies within the min-max range of its fully visible school
rows (±0.015 for integer rounding), and the state share within the district range:
`2023 comparisons 1739 violations 0` · `2024 comparisons 1839 violations 0` ·
`2025 comparisons 1752 violations 0`. The state share is outside the district range in no year.
District 891 publishes no District row in 2023, 2024 or 2025, so the earlier 891 SWD anomaly
(previous Judgment Call 1) has no 2025 instance.

**4e. Dedup tie-break (Risk 5): N/A for 2025.** There is one file per year, so no overlap years.
The 2025 bronze has `dup keys 0`, and manifest 2025 `filtered_explicit: 0`. The 2004 and 2009
dedup is unchanged (collision guard plus byte identity).

**4f. Suppression.** `TFS` → NULL: 2025 state `ENROLL_PCT_NATIVE "TFS"` → `native_american`
NULL. Blank → NULL: RYDC 891/1898. Leading-dot decimals: 631/0114 `".1"` → 0.001. `TFS` is the
only non-numeric token in the 2025 demographic columns (`other_nonnumeric` = 0 in all 12), so the
`strict=False` cast dropped nothing.

## Validation Cross-Read

`_validation.json`: `passed: true`, summary `pass 24, fail 0, warning 0`.
`contract_parquet_schema` passes ("All 64 parquet file(s) match the contract"),
`contract_quality_sql` passes ("All 13 contract quality checks pass", including the new
`no_published_zero_shares_2023_2025`), `grain_uniqueness` passes
(`['year', 'district_code', 'school_code', 'demographic']`), and `foreign_keys` passes
(`district_code -> districts: all 255 keys resolve`, `school_code -> schools: all 2953 keys resolve`,
`demographic -> demographics: all 12 keys resolve`). The new 2025 entities, including the three
new single-school charter codes and the 19 RYDC schools, resolve against the rebuilt dimensions.
`null_rate_spikes` passes.

`schema_hash`: `722d179db8baebdb238b7d106216caf5bd9fe11d9f3f9ff1f8f35a5caccb37c3`. It is
unchanged against HEAD, and the pre-refresh snapshot contract equals HEAD (`SNAPSHOT_EQUALS_HEAD`).

**Version policy: PASS.** `version: 2.0.0` is unchanged. Comparing the snapshot with the current
contract, no `enum` value, `version` or `schema_hash` line changed. The changes are year
coverage, the new year in `available_years`, prose, example queries, one added quality check and
the GOEWS source rename. None of these bumps the version under the policy: a new year alone
does not, and quality checks and prose sit outside `schema_hash`.

**5b. §4b masking: N/A.** The transform has no `_null_*` mask helper (`_null_if_all` nulls the
`ALL` geography sentinel and is not a value mask), and the manifest has no `masked_values`
section. The docstring's "No §4b masks" still holds for 2025: no negatives, no value above 1.0.

**5c. Quality-check coverage: adequate.** The authored checks pin the race partition, the sex
partition, the 12-row grid, the era gaps, the AYP structure (NULL after 2010, constant within an
entity-year), the unscaled-value guard, and the zero-free 2023-2025 regime. The new check's SQL
(`WHERE year BETWEEN 2023 AND 2025 AND enrollment_ratio = 0`) matches its description, and the
description agrees with the bronze doc: "zeros are blank or `TFS`". No obvious invariant is
missing. One optional addition: pin "no value above 1.0 from 2011 on", which the description
asserts and gold satisfies (values > 1.0 exist only in 2004-2010).

**5d. v1 parity, verbatim:**

```
DIFFERS from v1
  v1:  049e261643441695d8cba851eb8378e826e3457d9efd2da83feb132f541e06a9
  now: 240a629460e312c3fadb2b459110c85686b07a85c98e40e9cdddfdd5539a7c45
```

Explanation: the snapshot hashes to `cafc488d194c3d9f7e567c7be8190576711892811f0d260c216a16a1350b9e45`,
which equals `topic-status.yaml` `approved_gold_sha256`. The current gold minus `year=2025`
gives `current 2004-2024 subset hash: cafc488d…` as well. So:

- **v1 → approved**: the earlier pure-rename `pct_of_enrollment` → `enrollment_ratio`, as
  recorded in the 2026-09-03 review.
- **approved → now**: only the three added `year=2025` files.

## Cross-Era Consistency

- **Overlap years:** none (one file per school year).
- **Era 7 boundary (2024 → 2025):** state shares move smoothly (black 0.36→0.36, hispanic
  0.19→0.2, white 0.35→0.34, SWD 0.133→0.135, EL 0.12→0.12, male/female 0.51/0.49). School-level
  means change by between 0.980× and 1.067× for every demographic.
- **Per-school panel, 2023→24 compared with 2024→25** (entities with |Δ| > 0.20): black 3→4,
  hispanic 0→4, white 3→3, SWD 4→6, EL 1→4, sex 0-1, API/multiracial/migrant/native 0→0. No
  column-shift signature appears. Only ED changes sharply (161 → 310 entities), which matches
  the documented 2025 ED jump.
- **Cross-year NULL sweep:** the only flags are `met_ayp` / `improvement_status`, ~100% NULL
  2011-2025. That is structural and pinned by `ayp_columns_null_post_2010`. 2025 NULL rates per
  demographic (API 0.276, migrant 0.859, native 0.878, the others 0.006-0.077) sit within or
  just above the 2023-24 rates. The small rise in black/white/sex comes from the 19 RYDC
  entities × 11 NULLs.
- **Level continuity (3d):** no jump above 10× and no 1.5-2× level shift that reverts. The
  school-mean ratios flagged > 1.5× (2023 migrant, 2023 native, 2012 EL) are the documented
  2023 zero-suppression and 2011 LEP-suppression effects, unchanged from the approved gold.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Rename coverage guard (`leftover ENROLL_*`, `_ERA_BC_REQUIRED_DEMO`) ran on 2025; all 12 demographic columns populated |
| Era routing | PASS | 2025 → `era_c_2023_2025` (manifest `files_processed`); its header is byte-identical to 2023-24 |
| Filter logic | PASS | No 2025 filters; the 2004 junk row and 2004/2009 dedup are recorded on the manifest |
| Normalization map completeness | PASS | 12/12 wide columns, `unmapped_count` 0 |
| `strict=False` casts | PASS | 2025 demographic columns have 0 non-numeric tokens besides `TFS` (nulled at read) |
| Dedup keys + tie-break | PASS / N/A | 2025 has 0 duplicate keys; the collision guard ran |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` `2024-25` → 2025, filename cross-check |
| §4b masking (5b) | N/A | No masks; none needed |

## Required Fixes

### Fix 1: `male_female_shares_sum_to_one` description still says the race partition has no check

- **Severity**: LOW
- **Issue**: The served contract contradicts itself. The `male_female_shares_sum_to_one`
  quality description ends: "The race partition carries no analogous check: six
  integer-rounded buckets plus real all-zero race rows make no tolerance provable (see the
  transform docstring)." The same contract defines `race_shares_sum_to_one`, and the transform
  docstring now says the race check is "authored at a loose tolerance". This sentence is left
  over from before the race check was added. The refresh edited this description (19,921 →
  22,403 pairs) and kept the sentence. The text reaches consumers through MCP `get_contract`.
- **Evidence**: `contracts/education/enrollment_demographic_shares.odcs.yaml` contains both
  `name: race_shares_sum_to_one` ("they sum to 1 within a loose 0.10 tolerance … observed range
  0.93-1.02 over 46,718 entity-years, 0 violations") and, under `male_female_shares_sum_to_one`,
  "The race partition carries no analogous check". Measured: `race: … nonzero n 46718 min 0.93 max 1.02 >0.10 dev 0`.
- **Location**: `_emit_contract_and_readme()` in `transform.py`, the
  `male_female_shares_sum_to_one` entry of `quality_checks=`.
- **Suggested fix**: Replace the last sentence with one that matches the race check, for
  example: "The race partition is pinned separately by race_shares_sum_to_one at a looser 0.10
  tolerance (six integer-rounded buckets)." Re-run the transform; the change is prose only, with
  no version bump and no `schema_hash` change.

## NEEDS_JUDGMENT

### Judgment Call 1: The new district-coverage paragraph never reaches consumers

- **Severity if confirmed**: LOW
- **Suspicion**: The refresh added a `notes=` paragraph: "Some district codes have School rows
  but no District row … 16 codes in 2023 and 2024, 26 in 2025 … district-level coverage of
  these codes varies by year." It reads as consumer guidance. But `write_data_dictionary` ignores
  `notes`: `src/utils/metadata.py` says "notes: Accepted for backward compatibility; unused since
  the gold README was retired". So the paragraph appears in no served text. A district-level
  question about `891` or a single-school charter code in 2025 finds no row, and nothing in the
  contract says why.
- **Evidence available**: the counts in the paragraph are correct (`2025 codes with schools but
  no district row: 26 [... '799', '891']`, 16 in 2023 and 16 in 2024). The contract has no text
  about missing District rows; `limitations` is the auto-derived two sentences.
- **Why uncertain**: this is publisher layout, not a data error, and a missing row is already
  an honest answer ("no data"). Whether it deserves a served caveat is a product call. The same
  is true of the existing, also-unused note on the 2009/2010 missing state rows.
- **Location**: `_emit_contract_and_readme()` in `transform.py` (`notes=` vs a `limitations=`
  override or the `enrollment_ratio` description).
- **If confirmed, suggested fix**: Move one sentence into a `limitations=` override, keeping the
  auto-derived sentences. For example: "Some district codes (799 state schools, 891 Department
  of Juvenile Justice, and single-school state charters) have School rows but no District row in
  some years, and no district rows are synthesized; 2009 and 2010 have no state row."

## Notes

- **Preconditions.** The skill snippet printed
  `transform mtime : 2026-10-25T01:20:05.628272+00:00` ·
  `manifest gen : 2026-10-25T01:20:30.462750+00:00` ·
  `validation ts : 2026-10-25T01:21:55.485551+00:00` · `validation pass : True` · `FRESH` ·
  `read_loss events: 0 (0 unacknowledged)`. The shared module
  `_enrollment_subgroup_programs_shared.py` was modified at 2026-10-25 01:00 UTC, before the
  manifest. Bronze freshness:
  `PASS: all 22 bronze file checksums match; no unanalyzed files`.
- **Contract**: version 2.0.0; `schema_hash 722d179db8baebdb238b7d106216caf5bd9fe11d9f3f9ff1f8f35a5caccb37c3`;
  13 quality checks; 64 parquet files; `available_years` 2004-2025, `year_gaps: []`.
- **Re-approval needed.** The current full gold hash is `240a6294…`, so `topic-status.yaml`
  (`cafc488d…`) will show drift until `/approve-topic` captures the new baseline. The education
  dimension rebuild will also show as dimension-baseline drift; that is outside this topic's
  review.
- **`zero_is_real: true` is still accurate.** No 0 is published in 2023-2025, so every published
  0 in the series is real. Switching to `zero_is_real_until_year=2022` would not change Data
  Talk's `zeros:` line, which fires only on a published 0. The NULL-means-near-zero caveat
  correctly lives in the `enrollment_ratio` description.
- **2025 entities with all 12 shares NULL**: 640/5050, 781/0408, 652/0113 and 714/0111 (Pre-K
  centers and GA Baptist Children's Home, blank rather than `TFS`; the bronze doc reports the
  same 5-row pattern in 2024, with 614/0395 carrying only migrant). The description's "usually
  means 'at or near zero'" covers this as an exception. It is not a contradiction.
- **Carried over from the 2026-09-03 review and unchanged by the refresh** (not re-raised):
  `demographic` has no `value_coverage`, so era-bound `male`/`female`/`migrant` can be pinned in
  years they do not cover. That is a shared-emitter matter.
- Scratch scripts for this review are in
  `<scratchpad>/review_eds/`.
