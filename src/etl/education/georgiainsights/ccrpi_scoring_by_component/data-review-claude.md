# Data Review: ccrpi_scoring_by_component

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is an exact image of bronze: an independent literal-string read of all 12 sheets, keyed 1:1 to all 37,279 gold rows (sentinel-filled join, zero unmatched on either side), reproduces every one of the 13 metric columns with **0 mismatching cells** (null-safe comparison, district/state rows included), including the bare-leading-decimal cells (`.5`, `.9`) in the 2012-2016 points columns and the `/100` rescale of `graduation_rate`. v1 parity **DIFFERS** for a documented reason — the current transform keeps the 9 `RTC` pseudo-district rows (2015-2017 x 3 clusters) that v1's `_drop_rtc_rows` removed; the current gold hash equals the `topic-status.yaml` approved baseline (`e7652fb4…`). The three required fixes are contract-level, not data-level: one served column description is contradicted by bronze (`readiness` is not "the only score component published for every cluster in 2022" — `content_mastery` is too), one exact source-wide identity is unenforced (`challenge_points = min(10, ed_el_swd_performance + etb_points)`, 0 violations in 17,209 rows), and two descriptions carry incomplete year lists.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| `grade_cluster` | 3 | `E`, `H`, `M` | 0 | PASS |

Full map review (every entry):

| Bronze | Gold | Correct? |
|---|---|---|
| `E` | `elementary` | Yes — CCRPI Elementary grade cluster |
| `M` | `middle` | Yes — CCRPI Middle grade cluster |
| `H` | `high` | Yes — CCRPI High grade cluster |

- 2a Completeness: the structure doc documents exactly `E`, `M`, `H` in every era; all three appear in `bronze_values_seen`. Independent literal scan: per-year cluster counts (e.g. 2013 E 1,540 / M 792 / H 636; 2024 E 1,613 / M 892 / H 742) match the structure doc's categorical tables exactly.
- 2c Contract cross-check: `gold_values_produced` = `[elementary, high, middle]` = contract `enum` (PASS).
- 2d Unmapped: `unmapped_count` = 0 (PASS).
- 2e Asian/PI conflation: **N/A** — snippet printed `SKIP: no demographic column`; `grep -iE 'pacific[ _-]?islander|native[ _-]?hawaiian|nhpi'` on the structure doc printed `NO_NHPI_LABEL_IN_BRONZE`. The topic has no demographic axis.
- 2f Mutual exclusivity: **N/A** — no demographic column.

Row-count reconciliation (manifest `row_counts` vs independent bronze read vs gold parquet):

| Year | Era | Bronze rows (manifest = independent read) | Gold rows (parquet) | Filtered | Factor | Structure-doc count |
|---|---|---|---|---|---|---|
| 2012 | era_1 | 2,991 | 2,991 | 0 | 1.0 | 2,991 |
| 2013 | era_1 | 2,968 | 2,968 | 0 | 1.0 | 2,968 |
| 2014 | era_2 | 2,978 | 2,978 | 0 | 1.0 | 2,978 |
| 2015 | era_2 | 3,060 | 3,060 | 0 | 1.0 | 3,060 |
| 2016 | era_2 | 3,079 | 3,079 | 0 | 1.0 | 3,079 |
| 2017 | era_2 | 3,069 | 3,069 | 0 | 1.0 | 3,069 |
| 2018 | era_3 | 3,099 | 3,099 | 0 | 1.0 | 3,099 |
| 2019 | era_3 | 3,138 | 3,138 | 0 | 1.0 | 3,138 |
| 2022 | era_3 | 3,200 | 3,200 | 0 | 1.0 | 3,200 |
| 2023 | era_4 | 3,212 | 3,212 | 0 | 1.0 | 3,212 |
| 2024 | era_4 | 3,247 | 3,247 | 0 | 1.0 | 3,247 |
| 2025 | era_4 | 3,238 | 3,238 | 0 | 1.0 | 3,238 |

Assessment: expansion factor 1.0 everywhere (one bronze row = one gold row, no unpivot, no filtering), all 12 expected years present, 2020/2021 absent as documented (COVID pause). 3b: `sum(parquet rows)` = 37,279 = manifest `total_gold` (PASS). Detail-level split per year (state/district/school) from gold: 2012 3/570/2,418 … 2015 3/586/2,471 (586 = 583 + 3 RTC) … 2025 3/702/2,533 — every year matches the structure doc's counts as corrected in its Corrections section.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `SCHOOL YEAR` / `School Year` | `year` (asserted == filename year, then `pl.lit(year)`) | MAPPED |
| `SYSTEM ID` / `System ID` / `System Id` | `district_code` (`ALL` -> NULL, zfill(3); `RTC` kept) | MAPPED |
| `SYSTEM NAME` / `System Name` | — (districts dimension) | CORRECTLY EXCLUDED |
| `SCHOOL ID` / `School ID` / `School Id` (2013 `SCHOOL ID `) | `school_code` (`ALL` -> NULL, zfill(4)) | MAPPED |
| `SCHOOL NAME` / `School Name` | — (schools dimension) | CORRECTLY EXCLUDED |
| `Grade Configuration` (2014+) | — (school attribute, not a fact) | CORRECTLY EXCLUDED |
| `GRADE CLUSTER` / `Grade Cluster` | `grade_cluster` | MAPPED |
| `ACHIEVEMENT POINTS` | `achievement_points` | MAPPED (2012-2017) |
| `PROGRESS POINTS` | `progress_points` | MAPPED (2012-2017) |
| `ACHIEVEMENT GAP POINTS` | `achievement_gap_points` | MAPPED (2012-2017) |
| `ED/EL/SWD PERFORMANCE` | `ed_el_swd_performance` | MAPPED (2012-2017) |
| `ETB POINTS` | `etb_points` | MAPPED (2012-2017) |
| `CHALLENGE POINTS` | `challenge_points` | MAPPED (2012-2017) |
| `Content Mastery` / `Content \nMastery` | `content_mastery` | MAPPED (2018+) |
| `Progress` | `progress` | MAPPED (2018+) |
| `Closing Gaps` / `Closing\nGaps` | `closing_gaps` | MAPPED (2018+) |
| `Readiness` | `readiness` | MAPPED (2018+) |
| `Graduation Rate` | `graduation_rate` (/100) | MAPPED (2018+) |
| `CCRPI SCORE` / `CCRPI Score` / `CCRPI\nScore` | `ccrpi_score` | MAPPED (2012-2019; 2022 blanket NA; absent 2023+) |
| `SINGLE SCORE` / `Single Score` / `Single \nScore` | `ccrpi_single_score` (structure doc names it `single_score`; the cross-topic canonical name is used) | MAPPED |

Every gold column traces to a bronze column (no fabrication). Header canonicalization (`_canonicalize_column_name`: newline->space, whitespace collapse, uppercase) was verified independently: the same canonicalization on my literal read yields exactly the manifest's `bronze_columns` for all 12 files, and the `_require_columns` guard covers every renamed column per era. The 2022 disclaimer row was self-detected (my read at header 0 saw the `GIVEN THE IMPACT OF PANDEMIC-RELATED DATA LIMITATIONS…` text as the header; re-read at header 1 yields the 14 expected columns), matching the transform's retry.

**Contract prose fidelity (contradictions only):**
- `readiness` description: "The only score component published for every cluster in 2022." — **contradicted.** Bronze 2022: `CONTENT MASTERY` numeric n=3,044 (gold non-null by cluster: elementary 1,568 / middle 821 / high 655); `READINESS` numeric n=3,059. Structure doc: "`Content Mastery`, `Readiness`, and `Graduation Rate` remain reportable" / "Content Mastery, Readiness, and Graduation Rate (for high schools) carry real numbers." -> Fix 1.
- `school_code` description: "2017 and 2024 bronze ship un-padded values that zfill repairs" — **incomplete.** Literal-string scan, 3-character numeric `SCHOOL ID` counts: 2017 1,712; 2022 1,775; 2023 1,779; 2024 1,792; 2025 1,797 (2012-2016, 2018, 2019: all 4-char). Gold `school_code` is 100% 4-char (29,757 rows), so no data impact. -> Fix 3.
- `ed_el_swd_performance` null_meaning: "true-null (2013 ships 82 blank cells)" — **incomplete**: blank cells exist in every points-era year (2012 92, 2013 82, 2014 96, 2015 110, 2016 91, 2017 92). -> Fix 3.
- Everything else checked agrees with bronze: year range/gaps, suppression markers per year (`NA` all eras; `TFS` 2019/2022-2025; `Too Few Students` 2018 in Content Mastery 68 / Readiness 21 / Graduation Rate 28), `closing_gaps` `NA` counts 196/228/207 with zero blanks, points-era caps (progress max 21.3/22.4/20.9 then 40.0; gap max 15 then 10 from 2015; ETB max 2.0/2.0/3.0/2.5/2.5/2.5), aggregate max 110.3 in 2016, `RTC` 2015-2017 district-level only, the "SOLE source of ccrpi_single_score" claim (`financial_efficiency_star_rating` mentions the name only in prose; it is not a property there).

## Value-Level Spot Checks

**Full-row reconciliation (supersedes sampling).** Independent pandas `dtype=str, keep_default_na=False` read of each file's data sheet; expected gold = NULL for `NA`/`TFS`/`Too Few Students`/blank, else `float` (strict cast — no residual non-numeric strings exist), `/100` for Graduation Rate; keys built from `ALL` sentinels + zfill; joined 1:1 to gold on `(year, district_code, school_code, grade_cluster)` with NULL keys sentinel-filled. Output:

```
gold rows: 37279 | bronze rows: 37279 | joined: 37279
gold rows w/o bronze match: 0 | bronze rows w/o gold match: 0
achievement_points mismatches=0 (gold_nonnull=17772 exp_nonnull=17772 null=19507/19507)
progress_points mismatches=0 (17151/17151, null 20128/20128)
achievement_gap_points mismatches=0 (16831/16831, null 20448/20448)
ed_el_swd_performance mismatches=0 (17209/17209, null 20070/20070)
etb_points mismatches=0 (17772/17772) | challenge_points mismatches=0 (17772/17772)
content_mastery mismatches=0 (18233/18233) | progress mismatches=0 (14857/14857)
closing_gaps mismatches=0 (14981/14981) | readiness mismatches=0 (18641/18641)
graduation_rate mismatches=0 (3881/3881) | ccrpi_score mismatches=0 (23502/23502)
ccrpi_single_score mismatches=0 (23755/23755)
TOTAL mismatching cells: 0
```

Bare-leading-decimal parse check (2012-2016 cells like `.5`): `etb_points` 4,396 cells, 4,396 equal `float('0'+raw)`; `ed_el_swd_performance` 866/866; `challenge_points` 1,416/1,416 (e.g. 2012 district 610 high `.8` -> 0.8).

**4a Extreme-row traces** (global max/min per metric; bronze literal quoted):

| Metric | MAX bronze -> gold @ entity | MIN bronze -> gold @ entity | Verdict |
|---|---|---|---|
| `achievement_points` | `'59.9'` -> 59.9 @ 2012 644/0288 E (DeKalb / Kittredge Magnet; 4 tied) | `'2.6'` -> 2.6 @ 2015 644/1100 M (International Student Center) | MATCH |
| `progress_points` | `'40'` -> 40.0 @ 2015 604/0105 M (462 tied — 2015+ cap) | `'6.3'` -> 6.3 @ 2012 627/0111 H (Crossroads Alternative) | MATCH |
| `achievement_gap_points` | `'15'` -> 15.0 @ 2012 613/2050 M (472 tied) | `'0'` -> 0.0 @ 2012 601/5050 E | MATCH |
| `ed_el_swd_performance` | `'10'` -> 10.0 @ 2012 619/4050 M | `'0'` -> 0.0 @ 2012 604/0105 E (3,307 tied) | MATCH |
| `etb_points` | `'3'` -> 3.0 @ 2014 705/5050 E (Murray / Northwest Elem; the only 3.0 — 2014 cap) | `'0'` -> 0.0 @ 2012 601/0103 H | MATCH |
| `challenge_points` | `'10'` -> 10.0 @ 2012 619/4050 M | `'0'` -> 0.0 @ 2012 604/0105 E | MATCH |
| `content_mastery` | `'100'` -> 100.0 @ 2018 633/0175 H (Cobb / Walton High; 357 tied) | `'0'` -> 0.0 @ 2023 799/1893 M (Atlanta Area School for the Deaf) | MATCH |
| `progress` | `'100'` -> 100.0 @ 2018 601/0277 E | `'11.4'` -> 11.4 @ 2023 700/0210 H (Miller County High) | MATCH |
| `closing_gaps` | `'100'` -> 100.0 @ 2018 601/5050 E (2,302 tied) | `'0'` -> 0.0 @ 2018 605/0189 H (Baldwin High; 303 tied) | MATCH |
| `readiness` | `'100'` -> 100.0 @ 2018 622/0112 H (KidsPeace) | `'0'` -> 0.0 @ 2022 727/0195 E (Big A Elementary) | MATCH |
| `graduation_rate` | `'100'` -> 1.0 @ 2018 625/0115 H (Woodville-Tompkins; 86 tied) | `'0'` -> 0.0 @ 2018 648/0507 H (Youth Villages at Inner Harbour) | MATCH (/100) |
| `ccrpi_score` | `'110.3'` -> 110.3 @ 2016 667/1019 H (Gwinnett School of Math, Sci & Tech) | `'11.5'` -> 11.5 @ 2019 7991893/1893 E (Atlanta Area School for the Deaf) | MATCH (bonus overshoot preserved) |
| `ccrpi_single_score` | `'110.3'` -> 110.3 @ 2016 667/1019 H | `'8'` -> 8.0 @ 2013 7991895/1895 E (Georgia School for the Deaf) | MATCH |

The 12 points-era rows with `achievement_points` > 50 in 2015-2017 (e.g. 2017 644/288 E Kittredge Magnet `'56.2'`, progress `'40'`, gap `'10'`, challenge `'2.5'`, CCRPI `'108.7'`) are verbatim bronze magnet/STEM-school rows whose components sum exactly to the published CCRPI score — extreme-but-conceivable, preserved.

**4b Ordinary traces** (one entity per era, all columns, bronze literal -> gold):
- Era 1, 2013 Glynn County / Glynn Academy `663`/`4752`/`H`: `'47.2'`/`'16.1'`/`'13.8'`/`'3.4'`/`'0'`/`'3.4'`/`'80.5'`/`'80.5'` -> 47.2 / 16.1 / 13.8 / 3.4 / 0.0 / 3.4 / 80.5 / 80.5 — MATCH (all 8 metrics).
- Era 1, 2012 state row `ALL`/`ALL`/`E` (`All Systems` / `All Schools`): `'45.6'`/`'16.3'`/`'7'`/`'5.6'`/`'0'`/`'5.6'`/`'74.5'`/`'74.1'` -> 45.6 / 16.3 / 7.0 / 5.6 / 0.0 / 5.6 / 74.5 / 74.1 with `district_code`=NULL, `school_code`=NULL — MATCH.
- Era 2, 2014 district row Cherokee `628`/`ALL`/`M`: `'53.4'`/`'16.8'`/`'10'`/`'2.5'`/`'0'`/`'2.5'`/`'82.7'`/`'77.2'` -> 53.4 / 16.8 / 10.0 / 2.5 / 0.0 / 2.5 / 82.7 / 77.2, `school_code`=NULL — MATCH.
- Era 2, 2016 `RTC`/`ALL`/`H` (`Residential Treatment Center` / `All RTC Schools`): `'12'`/`'30.1'`/`'5.6'`/`'0'`/`'0'`/`'0'`/`'47.7'`/`'44.3'` -> 12.0 / 30.1 / 5.6 / 0.0 / 0.0 / 0.0 / 47.7 / 44.3 as a district-level row with `district_code`=`RTC` — MATCH; districts dim: `RTC` / `Residential Treatment Center` / `state_special`.
- Era 2, 2017 Columbia County / Grovetown Middle `636`/`103`/`M` (un-padded bronze code): `'29.8'`/`'31.4'`/`'5'`/`'0.5'`/`'1'`/`'1.5'`/`'67.7'`/`'67.7'` -> gold `school_code`=`0103`, 29.8 / 31.4 / 5.0 / 0.5 / 1.0 / 1.5 / 67.7 / 67.7 — MATCH (zfill).
- Era 3, 2019 Cherokee County / Cherokee High `628`/`5050`/`H`: `'73.2'`/`'80.3'`/`'68.8'`/`'72.5'`/`'81.3'`/`'76.0'`/`'76.0'` -> 73.2 / 80.3 / 68.8 / 72.5 / **0.813** / 76.0 / 76.0 — MATCH (graduation rate /100).
- Era 3, 2022 state row `ALL`/`ALL`/`H`: `'64.7'`/`'NA'`/`'NA'`/`'73.2'`/`'84.7'`/`'NA'`/`'NA'` -> 64.7 / NULL / NULL / 73.2 / 0.847 / NULL / NULL — MATCH (COVID blanket NA on progress, closing gaps, both aggregates).
- Era 4, 2024 Meriwether County / Greenville High `699`/`300`/`H`: `'36.1'`/`'39.1'`/`'100'`/`'70.1'`/`'85'` -> `school_code`=`0300`, 36.1 / 39.1 / 100.0 / 70.1 / 0.85 — MATCH.
- Era 4, 2025 charter district row `7820108`/`ALL`/`H` (Mountain Education High School): `'52.1'`/`'85.9'`/`'30.6'`/`'29.1'`/`'16.1'` -> 52.1 / 85.9 / 30.6 / 29.1 / 0.161 with 7-digit code preserved — MATCH.

**4c Sentinel year-attribution:** transform.py's only year-bearing code is `extract_year_from_filename` (first 4-digit token) plus `_assert_in_file_year`. Trace: the 2014 file `2014 CCRPI Scoring by Component.03.10.2016.xls` has in-file `SCHOOL YEAR` distinct = `['2014']`; gold year=2014 has 2,978 rows (= that file) and year=2016 has 3,079 (= the 2016 file's own 3,079 rows) — the embedded publication date `2016` never won. Every file's in-file year equals its filename year (12/12). PASS.

**4d Aggregate rows come from bronze -> feasibility screen.** District value vs `[min, max]` of its school rows (same year x cluster), no student counts available:

| Metric | District rows w/ school rows | Outside school range | Multi-school districts outside |
|---|---|---|---|
| `achievement_points` | 3,463 | 294 (8.5%) | 158 / 1,701 (9.3%), max gap 2.3 |
| `progress_points` | 3,438 | 52 (1.5%) | 2 / 1,484, max gap 0.1 |
| `achievement_gap_points` | 3,356 | 110 (3.3%) | 56 / 1,453, max gap 10.0 |
| `ccrpi_score` | 4,661 | 1,350 (29.0%) | 217 / 2,165 (10.0%), max gap 10.5 |
| `content_mastery` | 3,715 | 133 (3.6%) | 23 / 1,686 (1.4%), max gap 4.1 |
| `progress` | 3,068 | 169 (5.5%) | 50 / 1,302 (3.8%), max gap 3.6 |
| `closing_gaps` | 3,050 | 225 (7.4%) | 148 / 1,379 (10.7%), max gap 26.9 |
| `readiness` | 3,735 | 144 (3.9%) | 95 / 1,776 (5.3%), max gap 40.6 |
| `graduation_rate` | 1,147 | 72 (6.3%) | 8 / 384 (2.1%), max gap 0.032 |

The worst cases are verbatim bronze, e.g. 2013 Elbert County `652`/`ALL`/`E`: `ACHIEVEMENT GAP POINTS`=`'13'`, `CCRPI SCORE`=`'80'` while its two schools (0104 Elbert County Middle, 0313 Elbert County Elementary) both carry gap `3` / CCRPI `71`, `70.3`; 2024 Dept. of Juvenile Justice `891`/`ALL`/`H`: `READINESS`=`'44.4'`, `CONTENT MASTERY`=`'8.4'` while its six Youth Development Campus rows carry readiness `100` x5, `85` and Content Mastery `TFS`/`NA`; 2022 Lee County `688`/`ALL`/`H`: Content Mastery `'77.2'` vs schools `'58.9'`, `'73.1'`. No transform-introduced swap or garbling is possible (0 mismatching cells above); the pattern is a property of how GaDOE computes CCRPI components at each level (non-additive: gap points depend on the level's own subgroup gap, closing gaps is a share of subgroup targets met, DJJ readiness pools indicators absent at individual facilities) and is unprovable without student counts -> Judgment Call 1 (contract caveat). State row vs district `[min, max]`: 0 state rows outside the district range for any metric (achievement 18/18, ccrpi_score 24/24, content_mastery 18/18, progress 15/15, closing_gaps 15/15, readiness 18/18, graduation_rate 6/6 inside). No `.mean()`-on-percentage derivation exists (nothing is derived).

**4e Dedup tie-break:** N/A — `files_processed` lists 12 files with 12 distinct years; no year is covered by two files. Bronze natural key `(SYSTEM ID, SCHOOL ID, GRADE CLUSTER)` is unique in every file (asserted in my join build: `is_unique().all()`); the transform's dedup is a guarded no-op (raises if it removes a row).

**4f Suppression semantics** (one per marker):
- `NA` -> NULL: 2013 Carrollton City / Carrollton Elementary `766`/`0193`/`E`: `PROGRESS POINTS`=`'NA'` -> `progress_points`=NULL; siblings `'49.5'`/`'6'`/`'4'`/`'1'`/`'5'`/`'79'`/`'79'` -> 49.5/6.0/4.0/1.0/5.0/79.0/79.0. MATCH.
- `Too Few Students` -> NULL: 2018 Bibb County / Price Academy `611`/`0307`/`E`: `Content Mastery`=`'Too Few Students'` -> NULL, `Readiness`=`'Too Few Students'` -> NULL, `Single Score`=`'37.1'` -> 37.1. MATCH.
- `TFS` -> NULL: 2019 Baldwin County / Midway Hills Primary `605`/`0301`/`E`: `Progress`=`'TFS'` -> NULL; `Content Mastery` `'43.5'` -> 43.5, `Closing Gaps` `'80.0'` -> 80.0. MATCH. 2024 Baker County Learning Academy `604`/`183`/`H`: `Graduation Rate`=`'TFS'` -> NULL (and `school_code` -> `0183`). MATCH.
- Blank cell -> NULL: 2013 Appling County Primary `601`/`0277`/`E`: `ED/EL/SWD PERFORMANCE`=`''` -> NULL while `ETB POINTS`=`'.5'` -> 0.5 and `CHALLENGE POINTS`=`'.5'` -> 0.5. MATCH.
- Blanket `NA` (2022): state row trace above; bronze scan confirms `PROGRESS`, `CLOSING GAPS`, `CCRPI SCORE`, `SINGLE SCORE` are `'NA'` on all 3,200 rows -> 100% NULL in gold (pinned by `covid_2022_progress_closing_gaps_null` + `aggregate_scores_null_from_2022`).

Complete suppression inventory from the literal scan (no marker outside `NA` / `TFS` / `Too Few Students` / blank exists in any metric column of any year; `SUPPRESSION_VALUES` covers the three strings and pandas nulls the blanks). No `100.00+`-style cap sentinel anywhere (confirmed).

## Validation Cross-Read

- `_validation.json` (2026-07-18T02:02:40Z): **passed=true**, 20 pass / 0 fail / 1 warning. `contract_parquet_schema` (36 files), `contract_quality_sql` (15 checks), `grain_uniqueness` (`year, district_code, school_code, grade_cluster`), `foreign_keys` (246 district keys, 2,576 school keys resolve), `geography_nulling` x3, `percentage_scale`, `id_formatting` all pass.
- Warning `null_rate_spikes`: `ccrpi_score` / `ccrpi_single_score` 100% NULL in 2022-2025 (median 6.2% / 5.3%). Explained: bronze 2022 ships both as blanket `NA` (3,200/3,200) and the 2023-2025 files do not carry the columns (12-column era-4 signature) — pinned by `aggregate_scores_null_from_2022`. Not a defect.
- Contract `schema_hash`: `f645754de4375353548b0277aa3d05a986ea906620d6d72ded655ddfe07739f0`; version 1.2.0 (1.1.0 -> 1.2.0 moved `key_metric` from `ccrpi_single_score` to `content_mastery`; additive).
- **5b §4b masking audit:** transform.py contains no `_null_*` helper and the manifest has no `masked_values` section (absent = zero events, consistent). The only value-altering steps are suppression-marker nulling at read (documented in every column's `null_meaning`) and the `graduation_rate / 100` rescale (documented, unit `proportion`, range check `[0,1]`). Verified by the 0-mismatch reconciliation that no other value was altered or masked. PASS.
- **5c §15b coverage:** authored checks cover era-scoped NULL structure (2), the 2022 blackout, single-score constancy within entity-year, the points-era component-sum identity, the achievement/ETB/challenge co-null trio, and graduation-rate-on-high-only — all re-verified here. One exact, source-wide invariant is missing: `challenge_points = min(10, ed_el_swd_performance + etb_points)` — tested on all 17,209 points-era rows with the three columns non-null: **0 violations**; the uncapped sum identity fails only at the cap (187 rows, all with `challenge_points`=10.0, e.g. 2012 `781`/`0104`/E challenge 10.0 = min(10, 10.0 + 0.5)); on the 563 rows where `ed_el_swd_performance` is a blank cell, `challenge_points` == `etb_points` in 563/563. The contract description calls it "predominantly ED/EL/SWD performance + ETB points" — it is exact. -> Fix 2 (MEDIUM). The points columns and both aggregates carry `unit: score` without bounds (no derived range check); observed minima are all >= 0 (`negative values: 0` for all eight), so nothing is currently violated — noted, not required.
- **5d v1 parity** (snippet output verbatim):

```
DIFFERS from v1
  v1:  f9fd2660901fb92bb9477a10cbca5da4b9d5b35714198f3ac249628a8b95d75b
  now: e7652fb48c392dda31e796a3b2be4a0ca38d5580e87b433a5c37742b390c1d25
current == topic-status baseline: True
```

  Explanation: v1's transform (`git show v1-pipeline:…/transform.py`, `_drop_rtc_rows` at lines 450-473) filtered every row with `System Name == 'Residential Treatment Center'`; the current transform keeps them as `district_code = 'RTC'` district-level rows — exactly 9 rows (2015/2016/2017 x E/M/H, traced above), matching the transform docstring's "deliberate v1-parity break, +9 rows". v1's `STANDARD_COLUMNS` are identical, v1 also rescaled `graduation_rate / 100.0` (line 891) and read with `na_values=SUPPRESSION_VALUES` (line 376), so no other systematic difference is expected. The current hash equals the approved baseline captured 2026-06-12 (commit 2163a790, "review-confirmed DIFFERS"), and the orchestrator's 2026-09-03 `check_approved_topics.py` run reported all 56 approved topics matching. DIFFERS is explained.

## Cross-Era Consistency

- **Overlap years:** none (one file per year). Era routing per manifest: 2012-2013 `era_1_points_no_config`, 2014-2017 `era_2_points_with_config`, 2018/2019/2022 `era_3_scores_with_aggregates`, 2023-2025 `era_4_scores_no_aggregates` — consistent with each file's actual column set (14 / 15 / 14 / 12 columns).
- **3c cross-year NULL sweep** (snippet output): every metric is FLAGged as ~100% NULL in exactly its era-absent years — points columns in 2018-2025, score columns in 2012-2017 (`progress`/`closing_gaps` additionally 2022), aggregates in 2022-2025. No column is NULL in every year; no NULL year falls inside a column's publishing era. All flags are structural bronze absence pinned by quality checks -> PASS (no rename-typo signature).
- **3d state-level continuity** (all adjacent-year pairs, per cluster): the only >10x flag is `ed_el_swd_performance` / `challenge_points` middle 2015 -> 2016: `.6` -> `0` — bronze 2016 `ALL`/`ALL`/`M` literally carries `ED/EL/SWD PERFORMANCE`=`'0'`, `ETB POINTS`=`'0'`, `CHALLENGE POINTS`=`'0'` (2015: `'.6'`/`'0'`/`'.6'`). A real published zero on a 0-10 bonus component, not a scale change. The 2012->2013->2014 high-cluster 2.1 -> 3.2 -> 1.6 pattern is on the same small bonus metric (not a count/currency) — not the cumulative-publication signature. Points-era scale redesigns (progress ~22 -> 40, gap 15 -> 10 at 2015) are documented in the column descriptions and visible in the state rows (progress 15.7-16.7 through 2014, 33.8-35.2 from 2015). Score-era state values are smooth (content_mastery high 66.9 / 70.0 / 64.7 / 65.0 / 68.2 / 69.2 for 2018 / 2019 / 2022 / 2023 / 2024 / 2025; graduation_rate 0.82 -> 0.872).
- **Era-boundary column handling:** 2018's embedded-newline headers and 2013's trailing-space `SCHOOL ID ` canonicalize correctly (verified by matching the manifest's `bronze_columns`); the 2023 sheet name `CCRPI by Component` is mapped explicitly.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` guards the 6 key columns + every era's metric renames; era-absent families are NULL-filled by `harmonize_columns` (structural absence, quality-checked). |
| Era routing correctness | PASS | Signature order specific-first (Era 3 before Era 4, Era 2 before Era 1); 12/12 files routed to the era matching their literal column set. |
| Filter logic logged + justified | PASS | No filters; `total_filtered` = 0; 37,279 in = 37,279 out. |
| Normalization map completeness | PASS | `GRADE_CLUSTER_MAP` covers the only three values observed in all 12 files; `replace_strict(default=None)` + manifest gate. |
| `strict=False` casts | PASS | After `na_values=SUPPRESSION_VALUES` nothing non-numeric remains: my strict (raising) cast of every non-suppressed cell succeeded in all 13 columns x 12 years; bare `.5`-style cells parse correctly (6,678/6,678). |
| Dedup keys + tie-break | PASS | Guarded no-op; bronze key unique per file; `year` in the key; raises on any removal. |
| Year extraction | PASS | Filename first 4-digit token, asserted equal to the single in-file `SCHOOL YEAR` (12/12); publication-date tokens ignored. |
| Detail-level derivation | PASS | `ALL` sentinels (never true nulls under `dtype=str` — confirmed: `SYSTEM ID` non-numeric values are only `ALL` x3 and, 2015-2017, `RTC` x3 per year), name columns cross-checked; state 3 / district / school counts match the corrected structure doc every year. |
| §4b masks (Step 5b) | PASS | None exist and none are needed (all observed values in-domain); manifest has no `masked_values`. |
| Contract prose (Step 6) | FLAG | `readiness` "only score component … 2022" contradicted by bronze (Fix 1); incomplete year lists in `school_code` / `ed_el_swd_performance` prose (Fix 3). |
| §15b coverage (Step 5c) | FLAG | Exact capped challenge-points identity unenforced (Fix 2). |

## Required Fixes

### Fix 1: `readiness` description wrongly claims it is the only component published for every cluster in 2022
- **Severity**: MEDIUM
- **Issue**: The served column description for `readiness` ends "The only score component published for every cluster in 2022." In 2022 `content_mastery` is also published for every cluster; a grounded answer to "which CCRPI components were reported in 2022?" would omit Content Mastery.
- **Evidence**: Bronze 2022 literal scan: `'CONTENT MASTERY': non-numeric={'TFS': 82, 'NA': 74} | numeric n=3044`; gold 2022 `content_mastery` non-null by cluster: elementary 1,568 / 1,605 rows, middle 821 / 872, high 655 / 723 (readiness 1,579 / 841 / 639). Structure doc ("2022 metric blackout"): "`Content Mastery`, `Readiness`, and `Graduation Rate` (for high schools) carry real numbers." Contract line 397: "rows. The only score component published for every cluster in 2022."
- **Location**: `_emit_contract_and_readme` in `transform.py`, `columns=[…]` entry `"name": "readiness"`, `description`.
- **Suggested fix**: Replace the sentence with "Published for every cluster in 2022 alongside content_mastery (progress and closing_gaps were suspended that year; graduation_rate is high-cluster only)." Re-run the transform to re-emit the contract (gold is unchanged; approved hash stays `e7652fb4…`).

### Fix 2: Author the exact points-era identity `challenge_points = min(10, ed_el_swd_performance + etb_points)` as a quality check
- **Severity**: MEDIUM
- **Issue**: An exact, source-wide cross-column invariant of the points era is unenforced (§15b): Challenge Points are the ED/EL/SWD Performance points plus the ETB points, capped at 10. The contract describes the relationship only as "predominantly", so a future republish that garbles either component would pass validation.
- **Evidence**: Executed on gold: `challenge == min(10, ed_el_swd + etb) (points era): tested=17209 violations=0`. The uncapped sum has 187 violations, all at the cap (e.g. 2012 `781`/`0104`/elementary challenge 10.0, ed_el_swd 10.0, etb 0.5; 2013 `644`/`0705`/elementary 10.0 / 9.9 / 0.5). On the 563 rows where `ed_el_swd_performance` is a blank bronze cell, `challenge_points == etb_points` in 563/563 (blank behaves as 0 in the source arithmetic; gold correctly keeps it NULL rather than fabricating a zero). Every input cell is verbatim bronze (0-mismatch reconciliation), so the identity is a property of the source.
- **Location**: `_emit_contract_and_readme` in `transform.py`, `quality_checks=[…]` (add after `points_era_achievement_etb_challenge_co_null`); `challenge_points` column `description`.
- **Suggested fix**: Add `{"name": "points_era_challenge_equals_capped_ed_el_swd_plus_etb", "dimension": "accuracy", "query": "SELECT COUNT(*) FROM {object} WHERE year <= 2017 AND challenge_points IS NOT NULL AND ed_el_swd_performance IS NOT NULL AND etb_points IS NOT NULL AND ABS(challenge_points - LEAST(10, ed_el_swd_performance + etb_points)) > 0.05", "mustBe": 0}` and change the `challenge_points` description from "predominantly ED/EL/SWD performance + ETB points" to "exactly ED/EL/SWD performance + ETB points, capped at 10 (0 violations source-wide; enforced as a quality check)".

### Fix 3: Incomplete year lists in two served descriptions (`school_code`, `ed_el_swd_performance`)
- **Severity**: LOW
- **Issue**: Two descriptions state bronze facts that the literal bronze contradicts. `school_code`: "2017 and 2024 bronze ship un-padded values that zfill repairs" — five years do. `ed_el_swd_performance` null_meaning: "true-null (2013 ships 82 blank cells)" — every points-era year ships blank cells. No data impact (gold `school_code` is 100% 4-character; every blank reconciles to NULL), but the served text is factually wrong.
- **Evidence**: Literal `dtype=str` scan, 3-character numeric `SCHOOL ID` counts: 2017 1,712; 2022 1,775; 2023 1,779; 2024 1,792; 2025 1,797 (all other years 0). Blank `ED/EL/SWD PERFORMANCE` cells: 2012 92, 2013 82, 2014 96, 2015 110, 2016 91, 2017 92. Contract line 150 ("2017 and 2024 bronze ship un-padded values") and line 280 ("2013 ships 82 blank cells"). Gold: `school_code` length distribution `[(4, 29757)]`.
- **Location**: `_emit_contract_and_readme` in `transform.py`, `school_code` `description` and `ed_el_swd_performance` `null_meaning`.
- **Suggested fix**: `school_code`: "(zero-padded; 2017 and 2022-2025 bronze ship un-padded 3-digit values that zfill repairs)". `ed_el_swd_performance`: "or true-null (every 2012-2017 file ships ~80-110 blank cells, e.g. 82 in 2013)". Re-emit the contract.

## NEEDS_JUDGMENT

### Judgment Call 1: District/state component scores are not bounded by their school rows — add a contract caveat?
- **Severity if confirmed**: LOW
- **Suspicion**: Users (and Data Talk) may expect a district's component score to sit within the range of its schools. It often does not: among multi-school districts, `closing_gaps` is outside its schools' [min, max] in 148 / 1,379 cases (max gap 26.9), `ccrpi_score` in 217 / 2,165 (max gap 10.5), `readiness` in 95 / 1,776 (max gap 40.6), `achievement_gap_points` in 56 / 1,453 (max gap 10.0).
- **Evidence available**: All such values are verbatim bronze (0-mismatch reconciliation), e.g. 2013 Elbert County district/E `ACHIEVEMENT GAP POINTS`=`'13'` vs both schools `3`; 2024 Dept. of Juvenile Justice district/H `READINESS`=`'44.4'` vs six campus rows at `100`/`85`; 2022 Lee County district/H `CONTENT MASTERY`=`'77.2'` vs schools `'58.9'`, `'73.1'`. State rows are always inside the district range (0 exceptions). The CCRPI methodology computes each level from its own pooled student data with non-additive rules (gap points from the level's own subgroup gap; closing gaps as the share of subgroup targets met; readiness over indicators that individual facilities may lack), which explains the pattern.
- **Why uncertain**: Without student counts per row the feasibility bounds cannot be computed, so a genuine source garble cannot be distinguished from methodology; nothing in the transform can have caused it.
- **Location**: `_emit_contract_and_readme` (`write_data_dictionary(limitations=…)` or a `notes` entry that is actually served — the current `notes=[…]` list does not appear in the emitted contract).
- **If confirmed, suggested fix**: Add a served limitation sentence: "District and state rows are computed by GaDOE from pooled student-level data at that level, not aggregated from the school rows; component scores (notably closing_gaps, achievement_gap_points, readiness) can legitimately fall outside the range of an entity's school rows."

## Notes

- **Freshness (Precondition 2).** The mtime check printed `STALE` (transform mtime 2026-07-18T17:12:06Z vs manifest `generated_at` 2026-07-18T02:02:40.870922Z; validation ts 2026-07-18T02:02:40.988768Z). mtime staleness is a checkout artifact: `git status --porcelain -- src/etl/education/georgiainsights/ccrpi_scoring_by_component/` is empty (clean tree), and `git log -1 --format='%cI %h %s' -- …/transform.py` = `2026-07-17T22:34:16-04:00 15676acb etl(education): Part 2 fixes — retained_students §4c tags, ccrpi key metric, enrollment serve flip` — 32 minutes after the manifest was generated (run-then-commit). That commit's diff touches only the contract declaration (version 1.1.0 -> 1.2.0, `key_metric` moved to `content_mastery`, description text), and the on-disk contract already carries version 1.2.0 with `key_metric: content_mastery`, so gold/manifest/contract were produced by the committed transform. Treated as FRESH. The topic is `approved: true` (2026-06-12) and the orchestrator's 2026-09-03 `check_approved_topics.py` run reported all 56 approved topics and 4 dimension baselines matching; the 5d snippet independently confirms the current gold hash equals `approved_gold_sha256` `e7652fb48c392dda31e796a3b2be4a0ca38d5580e87b433a5c37742b390c1d25`.
- Precondition 3: `passed: true` (20 pass / 0 fail / 1 warning). Precondition 4: manifest has no `read_loss` section (0 events; whole-sheet Excel reads cannot drop rows).
- Contract `schema_hash` `f645754de4375353548b0277aa3d05a986ea906620d6d72ded655ddfe07739f0`; key metric `content_mastery` (unit `score`, bounds [0, 100], no `metric_component` — correct for a score with no published counts).
- Structure-doc claims superseded by the transform's Corrections section were all independently confirmed by the literal scan: `SYSTEM ID` is never null (only `ALL` x3 per year and `RTC` x3 in 2015-2017); `Too Few Students` appears in three 2018 columns (68 / 21 / 28); the achievement-gap cap drops to 10 in 2015 (max 15.0 / 15.0 / 15.0 then 10.0 / 10.0 / 10.0).
- Observation (not served, no fix): the transform's `notes` claim that `ccrpi_score` and `ccrpi_single_score` "coincide for single-cluster entities" has 11 bronze exceptions in 16,527 single-cluster entity-years, all 7-digit charter district rows differing by 0.5-1.5 points (e.g. 2017 `7820614`/ALL/E `CCRPI SCORE`=`'78.3'`, `SINGLE SCORE`=`'79.3'`). Verbatim bronze; the `notes` list is not emitted into the contract, so nothing served is wrong.
- Method caveat: an earlier pass of my reconciliation joined on NULL geography keys (which polars never matches) and used a null-dropping predicate, silently skipping the 7,522 district + state rows; the figures in this report come from the corrected sentinel-keyed, null-safe run (37,279 = 37,279 = 37,279, 0 unmatched). Scratch files were isolated under a topic-private cache directory because the shared scratchpad `bronze_cache/` was being written by other concurrent reviews.
- No file other than this report was created or modified in the repository; the transform was not re-run.
