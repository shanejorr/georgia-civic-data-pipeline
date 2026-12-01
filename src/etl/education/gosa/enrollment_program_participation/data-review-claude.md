# Data Review: enrollment_program_participation

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

The 2025 refresh (school year 2024-25, publisher GOEWS) is accurate: an independent cell-level
reconciliation of the new bronze file `enrollment_by_subgroup_programs_2025.csv` against gold matches
all 22,788 rows (2,532 bronze entity rows x 9 programs; 20,907 school, 1,872 district, 9 state) with 0
count and 0 rate mismatches, all 5,117 `TFS` cells landing as NULL, and both §4b masks firing 0 times in
2025. The 2011-2024 gold is byte-identical to the pre-refresh snapshot (42 of 42 parquet files, sha256),
and the snapshot hash equals the `approved_gold_sha256` in `topic-status.yaml`. v1 parity **DIFFERS**,
fully explained: the 2026-06-24 column rename `student_count` -> `num_students` (explained in the
previous review) plus the three new `year=2025` files. The contract stays at `version: 1.1.0` with an
unchanged `schema_hash`, which is right for a new year with no new column or enum value. No Required
Fixes and no judgment calls; four optional prose and robustness notes are listed under Notes.

## Manifest Verification

Preconditions: transform mtime `2026-10-25T01:50:32Z` < manifest `generated_at` `2026-10-25T01:51:09Z`
< `_validation.json` timestamp `2026-10-25T01:52:09Z` (FRESH); the shared module
`_enrollment_subgroup_programs_shared.py` was last changed at 01:00Z, also before the manifest;
`"passed": true`; the manifest has no `read_loss` section (zero events). Bronze freshness gate:
`PASS: all 22 bronze file checksums match; no unanalyzed files`.

This is a derived topic, so there is no `data/bronze/education/gosa/enrollment_program_participation/`.
It reads the shared `data/bronze/education/gosa/enrollment_by_subgroup_programs/` (2011-2025 via
`min_year=2011`). The structure doc used is that directory's `bronze-data-structure.md` (Era 7 and
"Added 2026-10-24").

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| `program` | 9 | 9 | 0 | PASS |

`gold_values_produced` equals the contract `enum` for `program` (9 values, unchanged) (2c PASS);
`unmapped_count: 0` (2d PASS).

### Full map review: every entry (2b)

The manifest reconstructs `bronze_values_seen` from the emitted gold value, so completeness was checked
against the files directly: every 2011-2025 file has all 9 `ENROLL_COUNT_*` and all 9 program percent
columns under the expected names (my reconciliation script found `missing bronze columns: []` for 2025),
and the 2025 header uses `ENROLL_PERCENT_EIP_K_5`, not `ENROLL_PCT_EIP_K_5` (2a PASS). Each entry was
checked on the 2025 state row (bronze `DETAIL_LVL_DESC='State'`) and by its implied denominator
(count / rate), which must match the grade band the program serves:

| bronze pair | gold `program` | 2025 state bronze count / pct | gold (num_students, participation_rate) | implied denominator | correct? |
|---|---|---|---|---|---|
| `ENROLL_COUNT_REMEDIAL_GR_6_8` / `ENROLL_PCT_REMEDIAL_GR_6_8` | `remedial_gr_6_8` | `'84133'` / `'21.3'` | (84133, 0.213) | ~395k (grades 6-8) | YES |
| `ENROLL_COUNT_EIP_K_5` / `ENROLL_PERCENT_EIP_K_5` | `eip_k_5` | `'195780'` / `'26'` | (195780, 0.26) | ~753k (K-5) | YES; the never-renamed PERCENT spelling is read |
| `ENROLL_COUNT_REMEDIAL_GR_9_12` / `ENROLL_PCT_REMEDIAL_GR_9_12` | `remedial_gr_9_12` | `'62177'` / `'11.3'` | (62177, 0.113) | ~550k (9-12) | YES |
| `ENROLL_COUNT_SPECIAL_ED_K12` / `ENROLL_PCT_SPECIAL_ED_K12` | `special_ed_k_12` | `'229643'` / `'13.5'` | (229643, 0.135) | ~1.70M (K-12) | YES; `K12` regularized to `k_12` |
| `ENROLL_COUNT_ESOL` / `ENROLL_PCT_ESOL` | `esol` | `'142726'` / `'8.4'` | (142726, 0.084) | ~1.70M | YES |
| `ENROLL_COUNT_SPECIAL_ED_PK` / `ENROLL_PCT_SPECIAL_ED_PK` | `special_ed_pk` | `'11872'` / `'24'` | (11872, 0.24) | ~49k (Pre-K) | YES; distinct from K-12 |
| `ENROLL_COUNT_VOCATION_9_12` / `ENROLL_PCT_VOCATION_9_12` | `vocation_9_12` | `'313088'` / `'56.9'` | (313088, 0.569) | ~550k (9-12) | YES |
| `ENROLL_COUNT_ALT_PROGRAMS` / `ENROLL_PCT_ALT_PROGRAMS` | `alt_programs` | `'18037'` / `'1.2'` | (18037, 0.012) | ~1.5M (1.2% is coarse) | YES |
| `ENROLL_COUNT_GIFTED` / `ENROLL_PCT_GIFTED` | `gifted` | `'224038'` / `'13.2'` | (224038, 0.132) | ~1.70M | YES |

The two 9-12 programs give the same denominator, and the four K-12 programs agree with each other. A
swapped pair would break this.

**2e Asian / Pacific Islander**: N/A, because the topic has no `demographic` column (validator:
"No demographic column (skipped)"). The §5b decision belongs to the sibling topic.
**2f Mutual exclusivity**: N/A, same reason.

### Row-count reconciliation

| year | file | era | bronze rows | gold rows | factor | filtered |
|---|---|---|---|---|---|---|
| 2011 | `_2011.csv` | era_b_2011_2022 | 2,536 | 22,824 | 9.0 | 0 |
| 2012 | `_2012.xlsx` | era_b_2011_2022 | 2,488 | 22,392 | 9.0 | 0 |
| 2013 | `_2013.csv` | era_b_2011_2022 | 2,472 | 22,248 | 9.0 | 0 |
| 2014 | `_2014.csv` | era_b_2011_2022 | 2,460 | 22,140 | 9.0 | 0 |
| 2015 | `_2015.csv` | era_b_2011_2022 | 2,470 | 22,230 | 9.0 | 0 |
| 2016 | `_2016.csv` | era_b_2011_2022 | 2,474 | 22,266 | 9.0 | 0 |
| 2017 | `_2017.csv` | era_b_2011_2022 | 2,479 | 22,311 | 9.0 | 0 |
| 2018 | `_2018.csv` | era_b_2011_2022 | 2,489 | 22,401 | 9.0 | 0 |
| 2019 | `_2019.csv` | era_b_2011_2022 | 2,491 | 22,419 | 9.0 | 0 |
| 2020 | `_2020.csv` | era_b_2011_2022 | 2,497 | 22,473 | 9.0 | 0 |
| 2021 | `_2021.csv` | era_b_2011_2022 | 2,509 | 22,581 | 9.0 | 0 |
| 2022 | `_2022.csv` | era_b_2011_2022 | 2,516 | 22,644 | 9.0 | 0 |
| 2023 | `_2023.csv` | era_c_2023_2025 | 2,506 | 22,554 | 9.0 | 0 |
| 2024 | `_2024.csv` | era_c_2023_2025 | 2,523 | 22,707 | 9.0 | 0 |
| **2025** | `_2025.csv` | era_c_2023_2025 | **2,532** | **22,788** | 9.0 | 0 |

3a: every year has exactly 9x expansion and 0 filtered. The 2025 bronze count (2,323 School + 208
District + 1 State = 2,532) matches the structure doc's Era 7 table, and gold 2025 by level is
20,907 / 1,872 / 9 (= 2,323 / 208 / 1 x 9). The 2025 file routes to `era_c_2023_2025` with 38 columns.
3b: the gold parquet holds 336,978 rows, equal to manifest `total_gold`. The 2022 charter
reclassification (2 rows) is the only `reclassified` event and does not recur in 2025 (bronze: 0
`School` rows with `INSTN_NUMBER='ALL'`).

## Column Coverage

| bronze column (Era 7, 2025) | gold column | status |
|---|---|---|
| `LONG_SCHOOL_YEAR` (`'2024-25'`, the only value) | `year` = 2025 | MAPPED (cross-checked against the filename) |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED (`ALL` -> NULL; 3-digit x2,451, 7-digit x80) |
| `INSTN_NUMBER` | `school_code` | MAPPED (`ALL` -> NULL; all 2,323 school codes 4-digit) |
| `DETAIL_LVL_DESC` | (partition file) | CORRECTLY EXCLUDED: drives the schools/districts/states split |
| 9 x `ENROLL_COUNT_*` | `num_students` (long, by `program`) | MAPPED |
| 8 x `ENROLL_PCT_<program>` + `ENROLL_PERCENT_EIP_K_5` | `participation_rate` (long, /100) | MAPPED |
| `#RPT_NAME` | none | CORRECTLY EXCLUDED: constant `Enrollment_by_Subgroup_Metrics` |
| `SCHOOL_DSTRCT_NM`, `INSTN_NAME`, `GRADES_SERVED_DESC` | none | CORRECTLY EXCLUDED: dimension attributes (`GRADES_SERVED_DESC='N/A'` on the 19 RYDC rows never enters the fact table) |
| 12 demographic/sex `ENROLL_PCT_*` | none | CORRECTLY EXCLUDED: sibling `enrollment_demographic_shares` |

No gold column lacks a bronze source. The rename map `_ERA_BC_RENAME` lists both spellings explicitly
and keeps `ENROLL_PERCENT_EIP_K_5`. A leftover-`ENROLL_*` guard raises on any unmapped metric column.

## Value-Level Spot Checks

**Full 2025 reconciliation (stronger than spot checks).** I parsed the bronze file independently, with
my own parsing and not the shared module: `TFS` or blank -> NULL, pct/100, `ALL` -> NULL, and
zero-padding. I joined it to gold on (level, district_code, school_code, program). Result:
`unmatched bronze->gold: 0 unmatched gold->bronze: 0`, `count mismatches: 0 rate mismatches (exact
float eq): 0`. Per-program bronze sums equal gold sums exactly (for example `vocation_9_12` 936,320 =
936,320, `eip_k_5` 585,762 = 585,762), and NULL counts match per program. The only non-numeric token in
any of the 18 program columns is `TFS`. The same script was run for every year 2011-2024: 0 mismatches
everywhere except exactly the masked cells (2011 `alt_programs` 2,460 counts and `special_ed_pk` 2,527
rates; 2012 `special_ed_pk` 2,485 rates; 2019 `alt_programs` 2,478 counts). These sum to the manifest's
5,012 and 4,938.

### 4a Extreme rows (2025)

| metric | extreme | bronze | expected | gold | verdict |
|---|---|---|---|---|---|
| `num_students` max | state `vocation_9_12` | `ENROLL_COUNT_VOCATION_9_12='313088'`, pct `'56.9'` | 313088 | 313088 (0.569) | MATCH |
| `num_students` min | 601/1050 Altamaha Elementary `special_ed_pk` | `'10'` / `'21.3'` | 10 | 10 (0.213) | MATCH. 10 is the 2021+ floor: TFS covers counts below 10 |
| `participation_rate` max | 606/0205 Banks County Primary `special_ed_pk` | `'16'` / `'100'` | 1.0 | (16, 1.0) | MATCH |
| `participation_rate` max | 614/0394 Delta Innovative School `alt_programs` | `'123'` / `'100'` | 1.0 | (123, 1.0) | MATCH; an all-alternative school |
| `participation_rate` min | district 708 `alt_programs` | `'17'` / `'.2'` (leading-dot decimal) | 0.002 | (17, 0.002) | MATCH |

### 4b Ordinary traces

| year / era | entity | bronze | gold | verdict |
|---|---|---|---|---|
| 2025 era_c | district 601 Appling County (all 9 programs) | e.g. `ENROLL_COUNT_EIP_K_5='311'`, `ENROLL_PERCENT_EIP_K_5='21.8'`; `ENROLL_COUNT_SPECIAL_ED_PK='33'`/`'15'`; `ENROLL_COUNT_ALT_PROGRAMS='37'`/`'1.3'` | (311, 0.218); (33, 0.15); (37, 0.013) | MATCH (9/9) |
| 2025 era_c | school 601/0177 Appling County Elementary (`PK,KK,01-05`) | EIP `'205'`/`'21.3'`; SPED PK `'23'`/`'15'`; ALT `'TFS'`/`'TFS'`; REMEDIAL_GR_6_8 blank | (205, 0.213); (23, 0.15); (NULL, NULL); (NULL, NULL) | MATCH (9/9) |
| 2025 era_c | school 601/0103 Appling County High (`09-12`) | SPED PK `'TFS'`/`'TFS'`; ALT `'17'`/`'2.3'`; VOC `'675'`/`'66.2'`; EIP blank | (NULL, NULL); (17, 0.023); (675, 0.662); (NULL, NULL) | MATCH (9/9) |
| 2025 era_c | new commission charter 7830648/0648 Excelsior Village Academies | GIFTED blank; SPED K12 `'13'`/`'14.4'` | (NULL, NULL); (13, 0.144) | MATCH |
| 2023 era_c | 741/1052 LaGrange High | GIFTED `'194'`/`'14.9'`; VOC `'628'`/`'48.3'` | (194, 0.149); (628, 0.483) | MATCH |
| 2021 era_b (TFS counts) | 601/0277 Appling County Primary | GIFTED `'TFS'`/`'1.6'`; EIP `'141'`/`'28.4'` | (NULL, 0.016); (141, 0.284) | MATCH (rate kept, count TFS) |
| 2018 era_b | 601/0177 | EIP `'145'`/`'25'`; ESOL `'71'`/`'12.3'` | (145, 0.25); (71, 0.123) | MATCH |
| 2012 era_b (XLSX) | 601/0177 | SPED PK `'0'`/`'0'`; EIP `'54'`/`'10.1'` | (0, NULL by mask); (54, 0.101) | MATCH |
| 2011 era_b (alt mask) | 601/0103 | ALT `'717'`/`'2.9'`; GIFTED `'65'`/`'6.9'` | (NULL by mask, 0.029); (65, 0.069) | MATCH |
| 2019 era_b (alt mask) | state | ALT `'1602163'`/`'0.8'` | (NULL, 0.008) | MATCH |

### DJJ (district 891) Regional Youth Detention Center rows, new in 2025

The 2025 bronze has 24 school rows under `891`, and 19 of them have `GRADES_SERVED_DESC='N/A'`. For
each of the 19, 0 of the 18 program cells is non-blank: no `TFS`, no number, only blanks. For example,
891/1898 Aaron Cohn RYDC has all 18 program cells `None`, and gold has 9 rows of (NULL, NULL). Gold
2025 has 22 all-NULL `891` entities (198 rows): the 19 RYDCs (171 rows) plus 891/0104, 0598 and 4199,
whose program cells are all `TFS` or blank (14/4/0, 14/4/0 and 12/6/0 TFS/blank/numeric). The other
two `891` entities (0298, 0898) carry published values. In all, 2025 has 31 all-NULL entity-years:
the 22 in `891` plus 9 small schools that are all `TFS` or blank (for example 714/0111 GA Baptist
Children's Home with 6 TFS and 12 blank cells, and the new 7830649/0649 Rocky Creek Charter Academy
with 10 TFS and 8 blank). This matches the transform docstring's "16 in 2023, 19 in 2024, 31 in 2025
including the 19" (re-measured: 16 / 19 / 31). All 24 `891` keys resolve in the rebuilt schools
dimension (for example `('891','1898','Aaron Cohn Regional Youth Detention Center')`). Keeping these
rows is consistent with how every earlier all-NULL entity-year is handled, and the
`nine_program_rows_per_entity_year` check requires it. Verdict: kept correctly, and correctly
described in both `null_meaning` texts as cause (d) "not published".

### 4c Sentinel year-attribution: N/A

There are no year-bearing strings in the facts. `year` comes from `LONG_SCHOOL_YEAR` (2025 file: the
single value `'2024-25'`) and is cross-checked against the filename. The year literals in
`transform.py` are the mask pins (`< 2013`, `is_in([2011, 2019])`), not parsing.

### 4d Aggregates come from bronze: feasibility screen (2025)

- District vs schools: 1,536 district rows with a count, 0 below their largest school. In the 369
  district-program rows where every school count is published, the school sum equals the district
  exactly for 7 of the 9 programs. The exceptions are `gifted` (27 rows, school sum up to 1.018x the
  district, the documented unduplicated-count case) and one `special_ed_k_12` row at 0.995x.
- State vs children: the school sum over the state is between 0.92 and 1.003 per program, lowest for
  `special_ed_pk` (0.80, where TFS is heaviest at school level). The district sum over the state is
  between 0.975 and 0.999, because 26 district codes have no District row.
- State vs district, all years: 0 violations on 25,006 pairs.

No impossible aggregate.

### 4e Dedup tie-break: N/A

There are no overlap years. The 2025 bronze has 0 duplicate `(DETAIL_LVL_DESC, SCHOOL_DSTRCT_CD,
INSTN_NUMBER)` keys, and the dedup is a no-op in every year (0 filtered).

### 4f Suppression semantics

- 2025 `TFS`: 5,117 count cells and 5,117 pct cells. Gold has 0 non-NULL counts where bronze is `TFS`
  and 0 non-NULL rates where bronze is `TFS`.
- The 2025 per-column TFS counts match the structure doc exactly: REMEDIAL 6-8 134, EIP 72,
  REMEDIAL 9-12 140, SPED K12 52, ESOL 711, SPED PK 1,886, VOC 40, ALT 1,939, GIFTED 143.
- Gold NULL counts equal TFS plus blank for each program (for example ALT 1,962 = 1,939 + 23, ESOL
  735 = 711 + 24, GIFTED 320 = 143 + 177, matching the structure doc's 2025 null table).
- In 2023, 2024 and 2025 the count and pct of every program are `TFS` on exactly the same rows and
  blank on exactly the same rows (0 row mismatches for all 9 pairs in each year).
- Examples: 611/0307 Price Academy EIP `'TFS'`/`'TFS'` -> (NULL, NULL), and district 7830617 EIP
  `'TFS'`/`'TFS'` -> (NULL, NULL).

## Validation Cross-Read

`_validation.json`: `passed: true`, 23 pass / 0 fail / 1 warning. `contract_parquet_schema` (45 files),
`grain_uniqueness`, `contract_quality_sql` ("All 11 contract quality checks pass") and `foreign_keys`
("district_code -> districts: all 249 keys resolve", "school_code -> schools: all 2698 keys resolve")
all pass. My own check also resolves every 2025 key in the rebuilt dimensions: 2,323 school keys and
234 district codes, 0 missing, including new districts `7820620` (state_charter), `7830648` and
`7830649` (commission_charter), and `891` (state_agency).

The warning is `null_rate_spikes`: `num_students` at 51-54% NULL in 2021-2025 and `participation_rate`
at 51-52% in 2023-2025, against medians of 28.9% and 28.6%. Both are explained by the documented TFS
rollout (counts from 2021, percentages from 2023). 2025 (51.4%) is in line with 2023-2024.

**schema_hash**: `0c3a1c756de1011f75889dced2a657ce3a06e5f308d031414aa3674f1d31b4da`, identical in the
pre-refresh contract, in HEAD and now.

**Version policy**: PASS. The contract stays at `version: 1.1.0`. The refresh adds a year only: same 6
columns and types, same 9-value `program` enum, same grain. The changed fields (`year_range`,
`available_years`, `value_coverage`, example queries, descriptions, `null_meaning`, two new quality
checks, source/tag renamed to GOEWS) are all outside `schema_hash`, which is unchanged. No bump is
required.

**§4b masking audit (5b)**: PASS.

| helper | manifest record | 2025 | documented in column description | range guard |
|---|---|---|---|---|
| `_null_pre_2013_special_ed_pk_rates` | `participation_rate`, 5,012, years [2011, 2012], with reason | 0 (year-pinned `< 2013`) | yes (`participation_rate`) | `unit: proportion` [0,1] + `special_ed_pk_rate_null_pre_2013` |
| `_null_impossible_special_ed_pk_rates` | not recorded (fires 0 times; 2013-2025 special_ed_pk max = 1.0) | 0 | yes ("would be defensively NULLed too (none exist today)") | proportion bound |
| `_null_alt_programs_count_publishing_error` | `num_students`, 4,938, years [2011, 2019], with reason | 0 (year-pinned `is_in([2011, 2019])`) | yes (`num_students`) | `alt_programs_count_kept_only_for_all_alt_entities_2011_2019` |

My bronze-to-gold mismatches in exactly these cells (2,527 + 2,485 and 2,460 + 2,478) independently
confirm both counts. In 2025 the publishing error does not recur: state alt count 18,037, 0 district
alt counts above 5,000, and 15 school rows at rate >= 0.95 kept as published.

**§15b coverage (5c)**: PASS. The 7 authored checks cover the hierarchy, the 9-row structure, both mask
structures, count/rate co-null, and the two new zero-suppression facts. I verified the new checks
against bronze:
- `no_published_zero_counts_2021_2025`: bronze literal-zero count cells are 0 in each of 2021, 2022,
  2023, 2024 and 2025 (2011-2020 have thousands, for example 2,312 in 2011).
- `no_published_zero_rates_2023_2025`: bronze literal-zero pct cells are 0 in 2023, 2024 and 2025,
  while 2021 and 2022 still have 3,987 and 3,828, so the start year 2023 is right.

The re-measured figures in the check descriptions are correct: 25,007 district rows and 133 state
rows with a count, 783 `gifted` district rows whose school sum exceeds the district, and 7,815 rows in
2021-2022 with rate 0 and NULL count. The pre-refresh values (23,471 / 124 / 742) also re-derive when
limited to years before 2025.

**5d v1 parity**: output verbatim:

```
DIFFERS from v1
  v1:  1e84aa81b977ec4abf305f06244ef27335ada367e2f07d8b0c66f37ba834c482
  now: 8ab298d625c91bd961226527fa4d74df0380e2218c38a9876567f747ab90089e
```

**Explained.**
- The pre-refresh snapshot hashes to `c7446ced194c3d9f7e567c7be8190576711892811f0d260c216a16a1350b9e45`,
  which equals `approved_gold_sha256` in `topic-status.yaml`. The previous review traced that hash's
  difference from v1 to one intentional change: the 2026-06-24 rename `student_count` ->
  `num_students` (commit `38f21e24`), with no value change.
- The refresh then added exactly three files (`year=2025/{districts,schools,states}.parquet`). The other
  42 parquet files have identical sha256 before and after.

So DIFFERS means one rename plus one new year. `/approve-topic` must re-capture the baseline
(`8ab298d6...`), or `check_approved_topics.py` will report drift.

## Cross-Era Consistency

- **Eras**: `era_b_2011_2022` (12 files, including the 2012 XLSX path and TFS on counts in 2021-2022)
  and `era_c_2023_2025` (3 files). 2025 has the Era 7 header byte for byte (38 columns, `#RPT_NAME`,
  `ENROLL_PERCENT_EIP_K_5` kept) and routes by column signature. Only the era label changed in the
  shared module (`era_c_2023_2024` -> `era_c_2023_2025`). That label reaches the manifest only, not the
  gold.
- **Overlap years**: none.
- **Revised 2024 file**: 2024 gold is byte-identical to the snapshot, which confirms that the
  `GRADES_SERVED_DESC`-only change never reaches the fact table.
- **2024 -> 2025 state-level continuity**: count ratios run from 0.93 (`remedial_gr_9_12`) to 1.06
  (`esol`), and rate ratios from 0.93 to 1.09. There is no level shift. Across all adjacent year pairs,
  only the long-known pre-2025 `alt_programs` swings appear (2011->2012 rate, the 2019 dip, the
  2021->2022 recovery). Nothing near 10x appears anywhere.
- **Cross-year NULL sweep (3c)**: no column is ~100% NULL in only some years. At the (year, program)
  level, the only 100%-NULL slices are `special_ed_pk` rates in 2011 and 2012 (the documented mask).
  No count slice is fully NULL.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS (LOW hardening note) | All 18 program columns are present in 2025, and leftover `ENROLL_*` columns raise. A program pair missing entirely from a future file would be padded with typed NULLs and only logged at INFO. `_ERA_BC_REQUIRED_DEMO` guards demographics only. No gold impact today; see Notes |
| Era routing | PASS | 2025 -> `era_c_2023_2025` by signature; 38 columns recorded |
| Filter logic | PASS | 0 rows filtered in 2011-2025; no filter applies in this topic's years |
| Normalization map completeness | PASS | 9/9 program pairs; EIP PERCENT spelling handled |
| `strict=False` casts | PASS | only `TFS` and blanks (plus `''` in 2021-2022) become NULL; leading-dot `.2` parses to 0.002; 0 value mismatches |
| Dedup keys / tie-break | PASS / N/A | 0 duplicate keys; dedup removes nothing |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` `'2024-25'` -> 2025, cross-checked against the filename |
| §4b masks (5b) | PASS | recorded, documented, range-guarded; 0 firings in 2025 |

## Notes

- Validation: 23 pass / 0 fail / 1 warning (documented null-rate spikes). schema_hash
  `0c3a1c75...b4da` (unchanged). Contract `version: 1.1.0` (correct: new year only).
- Re-approval needed: the gold hash moves from the approved `c7446ced...` to `8ab298d6...` because of
  the 2025 partition. Run `/approve-topic education gosa enrollment_program_participation`.
- Optional, non-blocking notes. None of these is a data inaccuracy in gold, and none is in Required
  Fixes:
  1. The `aggregate_count_never_below_child_count` description lists "state vs district/school".
     Its query joins only school-level children (`c.school_code IS NOT NULL`), so state vs district is
     true in the data (0 violations on 25,006 pairs) but not asserted. This is unchanged since before
     the refresh. Either reword it ("state and district rows vs their school rows") or widen the
     child filter for state parents.
  2. The transform docstring (lines 53-54 and 320) says "61 district rows exceed 5,000 in each error
     year vs exactly 1 elsewhere". Gold shows exactly 1 such district row in 2012-2018 and 0 in
     2020-2025. The text is in the code docstring only, not served. The bronze doc has the same
     wording next to its own "no district row above 5,000" for 2025.
  3. Shared-module hardening: a required-columns check for the 18 program columns in Era B/C files
     would turn a future dropped pair into a hard failure instead of an INFO log. Today only the
     count/rate co-null check would catch a half-missing pair (outside 2021-2022), and nothing would
     catch a fully missing pair.
  4. Style: the contract `purpose` says "the share GOSA publishes" in the present tense. The domain
     rule names the current publisher GOEWS in present-tense prose. This is cosmetic.
- Pre-existing, not a finding: 38 rows in 2011-2020 carry `participation_rate = 0.0` with a count of
  1-3 (one-decimal rounding at large entities). That is a published, rounded value, not a suppressed
  cell, so `zero_is_real: true` stays correct. None occur from 2021 on.
- Evidence scripts are in the session scratchpad (`full_recon.py`, `trace.py`, `tfs_pairs.py`,
  `era_traces.py`). They are not part of the repo.
