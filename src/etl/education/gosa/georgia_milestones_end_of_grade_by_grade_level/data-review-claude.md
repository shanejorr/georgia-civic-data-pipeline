# Data Review: georgia_milestones_end_of_grade_by_grade_level

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The 2025 refresh (school year 2024-25) is accurate. An independent re-derivation of all 278,769 rows in the 2025 bronze file matches gold exactly: 0 mismatches across 11 metric columns, 0 unmatched keys either way, and every row sits in the right detail file. All 27 pre-refresh partitions (2015-2024) are byte-identical to the pre-refresh snapshot. **v1 parity: DIFFERS, and only because the year=2025 partition was added.** The hash of the current gold without year=2025 is `3b79a6c5…459a`, which is the v1 baseline and the `topic-status.yaml` approved hash. One MEDIUM Required Fix concerns served text only. The contract says untested grade×subject combinations "have no rows", but gold holds 4,872 `foster_care` placeholder rows at untested combinations in 2025 (4,055 in 2024). Two judgment calls are carried to Shane:
- **New (HIGH if confirmed):** these placeholder rows are phantom cells. Some carry a `num_tested` for a test that was never given, for example 732 foster-care students "tested" in grade-3 science.
- **Carried forward and updated (MEDIUM):** on-grade Foster Care placeholder shares are served as real values of the key metric.

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Status |
|---|---|---|---|---|
| `demographic` | 22 (effective `DEMOGRAPHIC_ALIASES` slice) | 22 (the 18 core labels + Active Duty, Homeless, Military Connected, Foster Care) | 0 | PASS |
| `grade_level` | 12 (6 bare + 6 zero-padded) | 12 (`3`–`8` in 2015/2019, `03`–`08` elsewhere incl. 2025) | 0 | PASS |
| `subject` | 11 (5 topic-local + 6 shared `SUBJECT_NORMALIZATION_MAP` entries that no bronze value reaches) | 5 | 0 | PASS |

**2a completeness**: every value the structure doc lists appears in `bronze_values_seen`. The 2025 file adds no categorical value. Independently read from bronze 2025: unknown demographic labels `set()`, unknown subject labels `set()`, grades `['03','04','05','06','07','08']`, `#ASSMT_CD` `['EOG_by_GRADE']`, `LONG_SCHOOL_YEAR` `['2024-25']`. The structure doc's consideration 24 says the same: "No new categorical values". Per-year gold sets (executed):
- `demographic`: 18 keys in 2015–2019; 2021 adds `active_duty` and `homeless`; 2022 adds `foster_care` and `military_connected` and drops `active_duty`; 2023, 2024 and 2025 have no changes (21 keys).
- `grade_level`: the same 6 values in every year.
- `subject`: 4 subjects through 2021; `physical_science` added in 2022 and present in 2025.

**2b full map review: `demographic`** (bronze uppercased → gold):

| Bronze | Gold | Correct? |
|---|---|---|
| ALL STUDENTS | `all` | yes, the total row |
| ASIAN | `asian` | yes. Asian-only under the split convention (NHPI is published separately every year; see 2e) |
| BLACK OR AFRICAN AMERICAN | `black` | yes |
| HISPANIC | `hispanic` | yes |
| WHITE | `white` | yes |
| TWO OR MORE RACES | `multiracial` | yes |
| AMERICAN INDIAN OR ALASKAN NATIVE | `native_american` | yes |
| NATIVE HAWAIIAN OR OTHER PACIFIC ISLANDER | `pacific_islander` | yes |
| MALE / FEMALE | `male` / `female` | yes |
| ECONOMICALLY DISADVANTAGED / NOT ECONOMICALLY DISADVANTAGED | `economically_disadvantaged` / `not_economically_disadvantaged` | yes. Complements, not conflated (2025 state grade-3 ELA: ED 95,015 + Not ED 32,180 = All 127,195) |
| STUDENTS WITH DISABILITIES / STUDENTS WITHOUT DISABILITIES | `students_with_disabilities` / `students_without_disabilities` | yes |
| LIMITED ENGLISH PROFICIENT / NOT LIMITED ENGLISH PROFICIENT | `english_learners` / `not_english_learners` | yes. LEP is the legacy federal label for EL |
| MIGRANT / NON-MIGRANT | `migrant` / `not_migrant` | yes |
| HOMELESS | `homeless` | yes (2021+) |
| ACTIVE DUTY | `active_duty` | yes (2021 only). Never co-occurs with `military_connected`; executed: `[(2021, ['active_duty']), (2022, ['military_connected']), … (2025, ['military_connected'])]` |
| MILITARY CONNECTED | `military_connected` | yes (2022+) |
| FOSTER CARE | `foster_care` | yes (2022+). The label mapping is right; the row content is the subject of the judgment calls |

**2b: `grade_level`**: `3`→`03` … `8`→`08` and `03`…`08` → themselves. All 12 are correct (§16 canonical 2-char codes).

**2b: `subject`**:
- `English Language Arts`→`english_language_arts`, `Mathematics`→`mathematics`, `Science`→`science`, `Social Studies`→`social_studies`, `Physical Science`→`physical_science`. All correct; Physical Science is kept distinct from Science.
- The six shared normalization entries are unreachable from these five values (informational).

**2c**: contract enum == gold distinct values for all three columns (executed: `demographic: enum==gold distinct: True (n=22)`, `grade_level … True (n=6)`, `subject … True (n=5)`). **2d**: `unmapped_count` = 0 for all three.

**2e Asian / Pacific Islander (Risk 1)**: executed on the latest year (2025):
```
2e year 2025 Race buckets present: ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'white']
SPLIT: separate pacific_islander bucket -> bare Asian is Asian-only
```
The positive evidence is the 2025 state grade-05 mathematics cell, quoted from bronze:
- `Asian … 7056`
- `Native Hawaiian or Other Pacific Islander … 120`
- the other buckets: black 44,715; hispanic 24,808; multiracial 6,586; native_american 282; white 42,934
- the sum is 126,501, equal to `all` = 126,501

The seven split buckets sum to `all` with ratio 1.0 on all 16 state (grade, subject) cells that have a tested `all` row. The other 2 state `all` cells, grade-07 science and social studies, are `TFS`. **PASS (split convention).**

**2f mutual exclusivity (Risk 6)**: no `asian_pacific_islander` in gold. Every category is a single convention. **PASS (single convention).**

**3a/3b row-count reconciliation** (manifest vs parquet; executed `3b parquet rows = 2274031 | manifest total_gold = 2274031 | EQUAL`):

| Year | Bronze | Gold | Filtered | Expansion | State / District / School (gold) | Doc's split |
|---|---|---|---|---|---|---|
| 2015 | 288,475 | 288,475 | 0 | 1.0 | 432 / 54,502 / 233,541 | same |
| 2016 | 290,060 | 290,060 | 0 | 1.0 | 432 / 54,872 / 234,756 | same |
| 2017 | 194,195 | 194,195 | 0 | 1.0 | 294 / 36,936 / 156,965 | same |
| 2018 | 194,378 | 194,378 | 0 | 1.0 | 292 / 37,380 / 156,706 | same |
| 2019 | 195,503 | 195,503 | 0 | 1.0 | 292 / 37,508 / 157,703 | same |
| 2021 | 170,679 | 170,679 | 0 | 1.0 | 304 / 36,045 / 134,330 | same |
| 2022 | 190,320 | 190,320 | 0 | 1.0 | 343 / 39,163 / 150,814 | same |
| 2023 | 192,568 | 192,568 | 0 | 1.0 | 348 / 39,890 / 152,330 | same |
| 2024 | 279,084 | 279,084 | 0 | 1.0 | 363 / 55,780 / 222,941 | same |
| **2025** | **278,769** | **278,769** | 0 | 1.0 | **367 / 55,726 / 222,676** | same ("367 state-level rows, 55,726 district-level rows, 222,676 school-level rows") |

Rows are preserved 1:1 every year. The 2025 count is flat against 2024 (−315), as the doc states. All 10 expected years are present; 2020 is absent by design. Bronze freshness gate (read-only): `PASS: all 10 bronze file checksums match; no unanalyzed files`.

## Column Coverage

The Gold Schema Classification in the structure doc still uses pre-standardization names (`test_component`, `beginning_count`, `beginning_pct`, integer `grade_level`). The mapping to the standardized gold names is unambiguous and is what the contract carries.

| Bronze column | Gold column | Status |
|---|---|---|
| `#ASSMT_CD` (Era 2: 2024, 2025) | — | CORRECTLY EXCLUDED. Validated `== "EOG_by_GRADE"` and then dropped (`transform_file`) |
| `LONG_SCHOOL_YEAR` | `year` (filename year, cross-checked) | MAPPED. `2024-25`→2025 (gold `year` values in 2025 files: `[2025]`) |
| `SCHOOL_DISTRCT_CD` | `district_code` (zfill 3, `ALL`→NULL) | MAPPED. 2025 lengths: 3-char 263,958 rows, 7-char 14,444 rows (doc: "14,444 rows"); none truncated |
| `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED (districts dimension) |
| `INSTN_NUMBER` | `school_code` (zfill 4, `ALL`→NULL) | MAPPED. Every 2025 school code is 4 characters (222,676 rows) |
| `INSTN_NAME` | — | CORRECTLY EXCLUDED (schools dimension) |
| `ACDMC_LVL` | `grade_level` | MAPPED |
| `SUBGROUP_NAME` | `demographic` | MAPPED |
| `TEST_CMPNT_TYP_NM` | `subject` | MAPPED |
| `NUM_TESTED_CNT` | `num_tested` | MAPPED |
| `BEGIN/DEVELOPING/PROFICIENT/DISTINGUISHED_CNT` | `num_{beginning,developing,proficient,distinguished}_learner` | MAPPED |
| `BEGIN/DEVELOPING/PROFICIENT/DISTINGUISHED_PCT` | `pct_{…}_learner` (÷100) | MAPPED |
| (derived) | `pct_developing_learner_or_above`, `pct_proficient_learner_or_above` | DERIVED and documented as computed; not fabricated |

No gold column lacks a bronze source, and no bronze signal column is dropped. The rename maps are typo-free and shared by both eras. `_require_columns` hard-stops on any missing expected column.

**2025 geography vs the rebuilt dimensions**: 23 school pairs are new against 2024 and 25 have disappeared, matching the doc. Examples of new pairs: `604/0102` Baker County Elementary, `7830646/0646` Sankofa Montessori, `7830648/0648` Excelsior Village Academies, `7830649/0649` Rocky Creek Charter Academy. Three new 7-digit districts (`7830646`, `7830648`, `7830649`, all `commission_charter`) appear, and three are gone (`7830310`, `7820212`, `7820121`), also matching the doc. All resolve: 0 unresolved district FKs and 0 unresolved school FKs in 2025. The validator agrees: `district_code -> districts: all 239 keys resolve`, `school_code -> schools: all 1985 keys resolve`.

**Contract prose fidelity** (contradictions only). I checked these against the structure doc and gold, and they hold:
- year range: "2014-15 through 2024-25", year_range `2015-2025`, 2020 gap
- suppression regimes, and the `num_tested` NULL rate "~30-31% of 2024-2025 rows" (gold: 30.49% / 31.05%)
- pct columns "never NULL in 2024-2025" (0 NULLs)
- `num_distinguished_learner` "~70-76% of rows in recent years" (2025: 75.96%)
- the 0-100 → 0-1 scale and the split race convention
- "43 fully-unsuppressed state-level rows" (gold: 7/11/10/15 = 43)
- the quality-check prose "all other rows deviate by at most 0.002" (2025: 0.002) and "max bronze deviation 0.0005" (2025: 0.000500)
- source GOEWS

The prior review's Fix 1 (literal `%%` in `num_tested.null_meaning`) is resolved: `grep '%%'` on the contract returns nothing. **One contradiction was found:** the `subject` description and `limitations` say untested grade×subject combinations have no rows and that science/social_studies cover only grades 5+8 / 8. Gold has thousands of `foster_care` rows at untested combinations. See Fix 1.

## Value-Level Spot Checks

**Full-file re-derivation (2025).** I wrote an independent script that does not import the transform. It reads bronze as all-Utf8 and applies these rules: `ALL`→NULL, zfill(3)/zfill(4), hand-written subgroup and subject maps, `TFS`→NULL, `*_PCT`/100, and `_or_above` = the sum of shares with (1, 1.005] snapped to 1.0. It then full-joins the result with gold 2025 on the natural key. Executed output:
```
joined 278769 | only-bronze 0 | only-gold 0
rows in wrong detail file: 0
num_tested                mismatches=0  gold_nulls=86553   bronze_nulls=86553
num_beginning_learner     mismatches=0  gold_nulls=153536  bronze_nulls=153536
num_developing_learner    mismatches=0  gold_nulls=135803  bronze_nulls=135803
num_proficient_learner    mismatches=0  gold_nulls=153000  bronze_nulls=153000
num_distinguished_learner mismatches=0  gold_nulls=211741  bronze_nulls=211741
pct_* (4 cols), pct_*_or_above (2 cols)  mismatches=0  nulls=0
TOTAL MISMATCHES 0
```
Bronze 2025 markers: only `TFS` (NUM_TESTED 86,553; BEGIN 153,536; DEVELOPING 135,803; PROFICIENT 153,000; DISTINGUISHED 211,741), with 0 CSV nulls and no `TFS` in any `*_PCT` column. These equal the doc's counts and the gold NULL counts exactly.

The targeted traces below quote the bronze values, read verbatim as strings. Gold shares print rounded to 4 significant figures. All are **MATCH**.

**4a Extreme-row traces.**
- The global max/min of every metric lie in 2015–2024 partitions. Those partitions are byte-identical to the pre-refresh gold, where the prior review traced all 22.
- The **2025** max and min rows for every metric agree with the manifest `metric_stats` for 2025 (e.g. `num_tested` min 10 / max 129546, nulls 86553; pct columns nulls 0) and were traced:

| 2025 extreme | Bronze 2025 (dist, school, grade, subgroup, subject: N, B, D, P, Dist, B%, D%, P%, Dist%) | Gold | Verdict |
|---|---|---|---|
| `num_tested` max 129,546 | `ALL, ALL, 08, All Students, ELA: 129546, 31770, 45921, 36529, 15326, 24.5, 35.4, 28.2, 11.8` | 129546 / 31770 / 45921 / 36529 / 15326 / .245 .354 .282 .118; dev+ .754, prof+ .4 | MATCH |
| `num_beginning` max 44,582 | `ALL, ALL, 03, All Students, ELA: 127195, 44582, 37973, 30265, 14375, 35.1, 29.9, 23.8, 11.3` | identical; prof+ .351 | MATCH |
| `num_developing` max 47,711 | `ALL, ALL, 03, All Students, Mathematics: 127119, 23068, 47711, 39172, 17168, 18.1, 37.5, 30.8, 13.5` | identical; prof+ .443 | MATCH |
| `num_proficient` max 40,844 | `ALL, ALL, 05, All Students, ELA: 126572, 28728, 43250, 40844, 13750, 22.7, 34.2, 32.3, 10.9` | identical; prof+ .432 | MATCH |
| `num_distinguished` max 25,569 | `ALL, ALL, 08, All Students, Mathematics: 129420, 23164, 45204, 35483, 25569, 17.9, 34.9, 27.4, 19.8` | identical; prof+ .472 | MATCH |
| `num_tested` min 10 | `601, 5050 (Fourth District ES), 03, Male, Mathematics: 10, TFS, TFS, TFS, TFS, 10, 20, 40, 30` | 10, NULL×4, .1/.2/.4/.3, dev+ .9, prof+ .7 | MATCH |
| `num_beginning` min 10 | `601, ALL, 07, Female, Mathematics: 137, 10, 59, 57, 11, 7.3, 43.1, 41.6, 8` | identical; prof+ .496 | MATCH |
| `num_developing` min 10 | `601, ALL, 08, Black or African American, Social Studies: 45, 20, 10, 11, TFS, 44.4, 22.2, 24.4, 8.9` | 45/20/10/11/NULL; prof+ .333 | MATCH |
| `num_proficient` min 10 | `ALL, ALL, 08, Migrant, Physical Science: 27, TFS, TFS, 10, TFS, 25.9, 25.9, 37, 11.1` | 27/NULL/NULL/10/NULL; prof+ .481 | MATCH |
| `num_distinguished` min 10 | `ALL, ALL, 06, Migrant, ELA: 428, 244, 104, 70, 10, 57, 24.3, 16.4, 2.3` | identical; prof+ .187 | MATCH |
| `pct_beginning` max 1.0 / `pct_developing` min 0 / dev+ min 0 | `ALL, ALL, 07, Students with Disabilities, Science: TFS×5, 100, 0, 0, 0` (also `Female` 07 Science, same values) | NULL×5, 1/0/0/0, dev+ 0, prof+ 0 | MATCH |
| `pct_beginning` min 0 / prof+ min 0 (foster) | `ALL, ALL, 07, Foster Care, Social Studies: 697, TFS×4, 0, 0, 0, 0` | 697, NULL×4, 0/0/0/0, 0, 0 | MATCH (see Judgment Call 1) |
| `pct_developing` max 1.0 | `601, ALL, 05, Asian, Mathematics: TFS×5, 0, 100, 0, 0` | 0/1/0/0, dev+ 1, prof+ 0 | MATCH |
| `pct_proficient` max 1.0 | `601, ALL, 07, Native Hawaiian or Other Pacific Islander, ELA: TFS×5, 0, 0, 100, 0` | `pacific_islander`, 0/0/1/0, prof+ 1 | MATCH |
| `pct_proficient` min 0 | `ALL, ALL, 07, White, Social Studies: TFS×5, 100, 0, 0, 0` | 1/0/0/0 | MATCH |
| `pct_distinguished` max 1.0 | `603 (Bacon County), ALL, 05, Asian, ELA: TFS×5, 0, 0, 0, 100` | 0/0/0/1, both _or_above 1 | MATCH |
| `pct_distinguished` min 0 | `ALL, ALL, 07, All Students, Science: TFS×5, 100, 0, 0, 0` | 1/0/0/0 | MATCH |
| dev+ max 1.0 | `601, ALL, 03, Asian, Mathematics: TFS×5, 0, 50, 0, 50` | 0/.5/0/.5, dev+ 1, prof+ .5 | MATCH |
| prof+ max 1.0 | `601, ALL, 06, Asian, Mathematics: TFS×5, 0, 0, 100, 0` | prof+ 1 | MATCH |

There is no unit, scale, or column-swap error at any 2025 extreme. Every traced 0.0 or 1.0 share sits on a sub-10 (`TFS`) cell or on a Foster Care placeholder.

**4b Ordinary traces (2025)**, covering state, district, school, 13 subgroups, all 5 subjects, a 7-digit charter, and off-grade cells. All **MATCH**:
- **Doc sample, district:** `744 Union County, ALL, 06, Not Limited English Proficient, Mathematics: 197, 25, 69, 60, 43, 12.7, 35, 30.5, 21.8` → `744, NULL, not_english_learners, 06, mathematics, 197, 25, 69, 60, 43, .127, .35, .305, .218, .873, .523`.
- **Doc sample, school:** `721, 4054 Gracewood ES, 04, Non-Migrant, ELA: 51, 23, 18, TFS, TFS, 45.1, 35.3, 15.7, 3.9` → `721, 4054, not_migrant, 04, english_language_arts, 51, 23, 18, NULL, NULL, .451/.353/.157/.039, .549, .196`.
- **Doc sample, school:** `721, 3556 Johnson Health Science and Engineering Magnet, 07, Female, Mathematics: 53, TFS, 26, 18, TFS, 5.7, 49.1, 34, 11.3` → `53, NULL, 26, 18, NULL, .057/.491/.34/.113, .944, .453`.
- **Doc sample, school:** `633, 0197 Vaughan ES, 04, Male, Mathematics: 62, TFS, TFS, 24, 29, 3.2, 11.3, 38.7, 46.8` → `62, NULL, NULL, 24, 29, .032/.113/.387/.468, .968, .855`.
- **Doc sample, all-TFS school row:** `625, 0128 Savannah Classical Academy, 07, Military Connected, Mathematics: TFS×5, 0, 0, 0, 100` → `military_connected`, NULL×5, 0/0/0/1, both _or_above 1.
- **State, science 05:** `ALL, ALL, 05, All Students, Science: 126317, 40249, 30696, 35566, 19806, 31.9, 24.3, 28.2, 15.7` → identical; dev+ .682, prof+ .439.
- **State, social studies 08:** `… 08, All Students, Social Studies: 128790, 34469, 44324, 36231, 13766, 26.8, 34.4, 28.1, 10.7` → identical; prof+ .388.
- **State, physical science:** `… 08, Military Connected, Physical Science: 784, 106, 151, 342, 185, 13.5, 19.3, 43.6, 23.6` → `military_connected, physical_science`, identical; prof+ .672.
- **State subgroups:**
  - `Homeless`, 05 Science: `2984, 1624, 738, 496, 126` → `homeless`, identical (prof+ .208)
  - `Asian`, 05 Math: `7056, 478, 972, 2011, 3595, 6.8, 13.8, 28.5, 50.9` → `asian`, prof+ .794
  - `Not Economically Disadvantaged`, 03 ELA: `32180, 4929, 8154, 11152, 7945` → `not_economically_disadvantaged`, prof+ .594
  - `Economically Disadvantaged`, 03 ELA: `95015, 39653, 29819, 19113, 6430` → prof+ .269
  - `Limited English Proficient`, 04 Math: `15617, 5067, 6213, 3304, 1033` → `english_learners`, prof+ .278
  - `Two or More Races`, 06 ELA: `6029, …` → `multiracial`, prof+ .482
  - `American Indian or Alaskan Native`, 07 Math: `278, 73, 95, 59, 51` → `native_american`, prof+ .395
  - All of these are identical to bronze.
- **Foster Care, state shortfall rows (real data):**
  - `ALL, ALL, 08, Foster Care, Social Studies: 873, 328, 257, 85, 15, 37.6, 29.4, 9.7, 1.7` → `873, 328, 257, 85, 15, .376/.294/.097/.017, .408, .114`. The level sum is 685, a shortfall of 188 (the doc's "shortfall 3–188"), preserved.
  - `… 03, Foster Care, Mathematics: 732, 234, 316, 153, 26, 32, 43.2, 20.9, 3.6` → identical.
- **Foster Care, phantom off-grade rows:**
  - Raw bronze line: `"EOG_by_GRADE","2024-25","ALL","ALL","ALL","ALL","03","Foster Care","Science","732","TFS","TFS","TFS","TFS","0","0","0","0"` → gold `foster_care, 03, science, 732, NULL×4, 0/0/0/0, 0, 0`.
  - `667 Gwinnett, ALL, 04, Foster Care, Science: 45, TFS×4, 0, 0, 0, 0` → identical.
  - Gold reproduces bronze; the content is the subject of Judgment Call 1.
- **Off-grade non-foster audit cell:** `ALL, ALL, 07, All Students, Social Studies: TFS×5, 100, 0, 0, 0` → `all, 07, social_studies`, NULL×5, 1/0/0/0.
- **7-digit / new entities:** the new commission charters and Baker County pairs above resolve and carry their bronze values (they are inside the 0-mismatch full join).

**4c Sentinel year-attribution (Risk 3)**: the only year logic is `_resolve_year`, which takes the filename year and hard-checks it against `parse_school_year(LONG_SCHOOL_YEAR)`. The 2025 file carries only `2024-25`, and gold `year` is `[2025]`. **PASS.**

**4d Aggregate feasibility (Risk 4)**: aggregates come from bronze, not derived rows. Screen executed for 2025:
```
--- 2025 district vs schools: parent groups with children = 55726
  num_tested / num_beginning / num_developing / num_proficient / num_distinguished:
    parent < max child: 0 | parent < visible child sum: 0   (all five)
  pct_proficient_learner: outside child-implied bounds 0 of 40003
  pct_proficient_learner_or_above: outside child-implied bounds 0 of 40003
  fully-visible groups: 31310; exact num_tested reconciliation: 31310
--- 2025 state vs districts: parent groups with children = 367
  (same five count screens) 0 / 0
  pct_proficient_learner: 0 of 345;  pct_proficient_learner_or_above: 0 of 345
  child-sum/parent ratio: median 0.9877
state gender/economic/el/swd/migrant/race partitions: 16 of 16 tested cells sum exactly to `all`
2025 max |pct - count/num_tested| = 0.000500
```
The geography screen is clean. One impossibility shows up on the demographic axis, not the geography axis: state `All Students`, grade 07, Science is `TFS` (fewer than 10 students) while the state `Foster Care` row in the same cell reports 697 tested. A subset cannot exceed its total. This is part of Judgment Call 1 and is not a geography aggregation error. **Cross-source check:** the 2025 state `all` rows agree with the independently published Georgia Insights sibling (`education/georgia_milestones_end_of_grade`) within 10–177 tested students and within 0.0023 on the key metric in every (grade, subject) cell. For example, grade-3 ELA is 0.351 here and 0.349 there.

**4e Dedup tie-break (Risk 5)**: `files_processed` maps 10 files to 10 distinct years, and `total_bronze == total_gold`. **N/A (no overlap years).**

**4f Suppression semantics (2025)**: 2025 has one marker type, `TFS`:
- `TFS` on `NUM_TESTED_CNT` with published shares: `601/5050 … 10, TFS, TFS, TFS, TFS, 10, 20, 40, 30` gives N=10 and NULL counts. The all-`TFS` Military Connected row above gives NULL for all counts, with the shares kept.
- `TFS` on one count: `721/4054 … TFS, TFS` (PROFICIENT, DISTINGUISHED) gives NULL for those two counts, with their shares .157/.039 published.
- Co-null fact: `2025 num_tested NULL but some level count non-null: 0`. The doc says the same: "No row with `NUM_TESTED_CNT = "TFS"` has any level count published".

**Regression check (2015–2024) against the pre-refresh snapshot**: executed, comparing one partition at a time:
```
year=2015 … year=2024: states / districts / schools — BYTES-EQUAL (27 of 27)
ALL PRE-REFRESH PARTITIONS BYTE-IDENTICAL: True
new partitions: ['year=2025'] | dropped: []
```
The contract diff against the pre-refresh contract is limited to prose (year range, 2022-2025 Foster Care wording, 28→43 shortfall rows, ~30→~30-31%), GOEWS source naming, auto-derived `value_coverage` / `available_years` / example queries, and the added year. `version` (1.1.0) and `schema_hash` are unchanged. This is correct: no column, type, or enum value changed.

## Validation Cross-Read

- `_validation.json` (2026-10-25T02:32:39Z): **passed = true; 23 pass / 0 fail / 1 warning.**
- `contract_parquet_schema` (30 files), `contract_quality_sql` (all 23 checks), `grain_uniqueness` (`year, district_code, school_code, demographic, grade_level, subject`) and `foreign_keys` (239 district, 1,985 school, 22 demographic keys) all pass.
- The one warning is `null_rate_spikes` for `num_tested` / `num_beginning_learner` / `num_developing_learner` in 2024 and 2025 (e.g. `num_tested year=2025: null_rate=31.0%`). It is explained by the bronze markers: GOSA extended `TFS` to `NUM_TESTED_CNT` from 2024, and the 2025 marker counts equal the gold NULL counts exactly (86,553 / 153,536 / 135,803).
- Contract `schema_hash` is `692af1c294d3905d0aeceba72f51ac9e4ab6c34b14fd9c9eb4fff20a69a28c7f` (unchanged by the refresh); `version` 1.1.0.

**5b §4b masking audit**: the transform has no `_null_*` helper, and the manifest has no `masked_values` section (zero masks, consistent). The only value alteration is `_cap_or_above`. In 2025 it snapped 1,169 genuine one-rounding-unit overshoots for `pct_developing_learner_or_above` and 7 for `pct_proficient_learner_or_above` (max raw sum 1.001), plus about 100 float-noise sums. 0 raw sums exceeded 1.005, and 0 gold values exceed 1.0. The snap is documented in both column descriptions and is bounded by the `within_unit_interval` checks. It is not a NULL mask; the counts are not on the manifest (informational, as before).

**5c §15b coverage judgment**: the eight authored checks cover the real invariants:
- the four-share partition, scoped to exclude `foster_care`
- both `_or_above` derivations and their nesting
- level count ≤ N; level sum ≤ N everywhere and = N below state
- share = count/N within rounding

All were re-verified on 2025: the max non-foster partition deviation is 0.002, the only level-sum shortfalls are the 15 state `foster_care` rows, and the max share-vs-count deviation is 0.0005. Coverage is adequate. Two facts hold at 100% outside `foster_care` and could optionally be authored: state demographic partitions sum to `all`, and every subgroup row has an `all` row in the same cell. The second is the guard that would surface Judgment Call 1. Neither is required.

**5d v1 parity**: executed output, verbatim:
```
DIFFERS from v1
  v1:  3b79a6c5782193084506310ca50ba02d1f4404b9c364e866b6b20b47d4eb459a
  now: c4d78bacc6006c2df4f284a0b06a37e0b384f20a57e16f458b4298738d7f7977
pre-refresh snapshot hash: 3b79a6c5782193084506310ca50ba02d1f4404b9c364e866b6b20b47d4eb459a == v1: True
current gold excluding year=2025: 3b79a6c5782193084506310ca50ba02d1f4404b9c364e866b6b20b47d4eb459a == v1: True
topic-status approved_gold_sha256 == v1: True
```
**Explanation:** the hash differs only because the new `year=2025` partition is hashed in. With that partition excluded, current gold reproduces the v1 / approved baseline byte for byte. Re-approval (`/approve-topic`) will be needed to capture the new baseline.

## Cross-Era Consistency

- **Overlap years**: none. **Era boundary**: Era 2 now covers 2024–2025. The 2025 header equals the 2024 header (18 columns); `era_2_2024_2025` matched both files, and the manifest routes 2015–2023 → `era_1_2015_2023`.
- **Cross-year NULL sweep (Risk 2)**: executed, `no column is >=95% NULL in any year`. 2025 NULL rates track 2024 (`num_tested` .3049→.3105, `num_beginning` .5462→.5508, pct columns 0→0). There is no era-localized rename signature.
- **3d level continuity (state, `all`, ELA+math summed over grades)**:
  - 2024→2025 tested ratios are 1.003 (ELA, math), 0.996 (physical science), 1.002 (science) and 1.000 (social studies).
  - No adjacent pair anywhere shows a >10x jump or a revert-next-year 1.5–2x shift. The known breaks are the documented 2017 grades-5/8 policy, the 2021 COVID dip (0.70) and the 2022 recovery (1.38).
  - The 2025 tested-weighted key metric moved ELA .418→.400 and math .418→.434. Grade-3 ELA fell .387→.351 and grade-8 ELA .448→.400. These are source values: gold equals bronze row-for-row, and Georgia Insights publishes .349 and .398 for the same cells.
- **Demographic composition, 2025**: state ELA+math tested counts for `economically_disadvantaged` rose 1.045x and for `not_economically_disadvantaged` fell 0.903x; the pair still sums exactly to `all` (1,118,335 + 403,765 = 1,522,100). `not_economically_disadvantaged` rows fell 10,104→7,162. This matches the doc's consideration 24, a source classification change. Every other subgroup's 2024→2025 ratio is between 0.987 and 1.064, except `foster_care` at 1.344 (6,640→8,924 state ELA+math tested), which is a small subgroup.
- **Foster Care quirk growth**: four-share deviators number 206/283/4,738/5,785 (2022–2025, all `foster_care`), and all-zero rows 157/173/4,106/4,909. These match the doc except for 2023 (283 in gold vs 282 in the doc), a boundary case already noted in the prior review.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only `#ASSMT_CD` (a validated constant), names, and `LONG_SCHOOL_YEAR` (folded into `year` after a hard equality check) leave; `_require_columns` raises on any missing expected column. |
| Era routing correctness | PASS | `era_2_2024_2025` (requires `#ASSMT_CD`) is listed first. The manifest has 8 files → era 1 and 2024 and 2025 → era 2. The rename from `era_2_2024` is cosmetic. |
| Filter logic logged + justified | PASS / N/A | There are no filters; `total_filtered = 0`. |
| Normalization map completeness vs structure doc | PASS | The 2025 file adds no labels; `unmapped_count = 0` on all three columns. |
| `strict=False` casts | PASS | The 2025 residue is only `TFS`, nulled by the reader. The full-file re-derivation, which casts strictly after mapping `TFS`→NULL, found 0 lost values. |
| Dedup keys + tie-break | PASS | 0 rows removed; the natural keys include `grade_level`; the collision guard runs first. |
| Year extraction | PASS | 2025 is cross-checked against `2024-25`. |
| Geography sentinel handling | PASS | `ALL` → NULL before zfill; the 7-digit codes pass through (14,444 rows in 2025). |
| `_cap_or_above` snap (5b) | LOW (note) | Bounded at one rounding unit and documented; the counts are not on the manifest. |
| Contract served text (Step 6) | MEDIUM | "untested combinations have no rows" is contradicted by the Foster Care placeholder rows (Fix 1). |
| Foster Care phantom cells | HIGH (judgment) | Judgment Call 1. |
| Foster Care on-grade placeholder shares | MEDIUM (judgment) | Judgment Call 2. |

## Required Fixes

### Fix 1: Contract says untested grade×subject combinations have no rows, but 4,872 Foster Care placeholder rows sit at untested combinations (2025)
- **Severity**: MEDIUM
- **Issue**: Served grounding text contradicts gold and the structure doc. The REST schema, MCP `describe_dataset` and Data Talk all read it.
  - The `subject` description says: "science and social_studies are restricted to grades 5 and 8 from 2017 (social_studies to grade 8 only from 2021) … The natural grade x subject sparsity is preserved — untested combinations have no rows; rare out-of-pattern audit/retest cells are retained."
  - `limitations` says: "science/social_studies grades 5+8 only from 2017, social_studies grade 8 only from 2021".
  - In fact, from 2022 GOSA publishes `foster_care` rows at grade×subject combinations that were not administered. They carry all-zero shares (key metric 0.0), and some carry a `num_tested`. They are not "rare audit/retest cells". The `pct_beginning_learner` caveat calls them "all-zero placeholder rows on fully-suppressed cells", but they are mostly cells for tests that were never given.
- **Evidence**:
  - Structure doc, grid note: "The 2024 and 2025 off-grade Science / Social Studies cells are almost all `Foster Care` all-zero-percentage placeholder rows (4,055 of 4,129 off-grade rows in 2024; 4,872 of 4,962 in 2025)."
  - Gold 2025 off-grade rows (subject, grade: rows / foster_care):
    - science: 03 645/645, 04 601/601, 06 449/449, 07 498/453
    - social_studies: 03 645/645, 04 601/601, 05 576/576, 06 449/449, 07 498/453
  - Off-grade rows by year are 13/8/16/12 (2017–2021, no foster) and 198/184/4,129/4,962 (2022–2025, of which foster 163/173/4,055/4,872). All 4,872 foster off-grade rows in 2025 are all-zero.
  - Raw bronze: `"…","ALL","ALL","ALL","ALL","03","Foster Care","Science","732","TFS","TFS","TFS","TFS","0","0","0","0"`. No `All Students` grade-03 Science row exists at state level in the 2025 file.
- **Location**: `_emit_contract_and_readme` in transform.py: the `subject` column `description`, the `limitations=` string, and the `pct_beginning_learner` description caveat.
- **Suggested fix**: Amend the prose; no gold change, and all three fields sit outside `schema_hash`.
  - `subject` description: replace "untested combinations have no rows" with "untested combinations have no rows except `foster_care` placeholder rows: from 2022 GOSA publishes `foster_care` cells at science grades 3/4/6/7 and social_studies grades 3–7 (163 / 173 / 4,055 / 4,872 rows in 2022–2025) that have no all-students row and carry all-zero shares. They are not test results. Genuine out-of-pattern audit cells are rare (8–90 rows a year)."
  - `limitations`: add the same caveat after "physical_science grade 8 only".
  - `pct_beginning_learner` caveat: change "all-zero placeholder rows on fully-suppressed cells" to "all-zero placeholder rows, mostly at grade × subject combinations that were not administered".
  - If Judgment Call 1 is later confirmed and these rows are removed, re-scope the wording then.

## NEEDS_JUDGMENT

### Judgment Call 1: Foster Care phantom cells serve tested counts and 0% proficiency for tests that were not administered
- **Severity if confirmed**: HIGH
- **Suspicion**: The 2022–2025 Foster Care rows include thousands of cells for which no test was given. They are publisher-fabricated placeholders. Some publish a `num_tested` copied from the subgroup's ELA count, and all publish shares of 0/0/0/0, so the key metric is 0.0. Gold serves them as real results: "732 foster-care students tested in grade-3 science, 0% proficient" in 2025, a year with no grade-3 science test.
- **Evidence available** (executed on gold, which equals bronze row-for-row):
  - **Orphan rows.** Rows whose `(district, school, grade, subject)` cell has **no `all` row**: 0 in 2021, then 149 / 168 / 4,053 / 4,871 in 2022 / 2023 / 2024 / 2025. **Every one is `foster_care`; no other subgroup has an orphan row in any year.**
  - **Subset exceeds total.** In 4 cells a year (2024 and 2025) the `all` row exists but is `TFS` while the `foster_care` row publishes N ≥ 10. Raw 2025 bronze: `"ALL","ALL","ALL","ALL","07","All Students","Science","TFS",…,"100","0","0","0"` against `"ALL","ALL","ALL","ALL","07","Foster Care","Science","697","TFS","TFS","TFS","TFS","0","0","0","0"`.
  - **Copied counts.** Taking orphan rows plus subset-exceeds-total rows, 163 / 175 / 4,057 / 4,875 rows a year qualify, and all 2024–2025 rows of that set are all-zero. 186 of them in 2025 publish `num_tested`, and 175 of those equal the same entity-grade's `foster_care` ELA count. State example: grade-03 ELA, Math, Science and Social Studies all read `732`. Science and Social Studies are not given in grade 3; ELA has `732, 414, 202, 89, 21, 56.6, 27.6, 12.2, 2.9`.
  - **Share of the subgroup.** These rows are 4,872 of the 12,804 `foster_care` rows in 2025 (38%).
  - **Prior judgment.** The prior review's 477 "all-zero with `num_tested` ≥ 10" rows (2022–2024) are this same phantom set. Its own example (2023 Bibb grade-04 Social Studies, N=11) is a subject not given in grade 4 since 2021.
- **Why uncertain**:
  - The transform preserves these rows on purpose. Its docstring says "Zeros and shortfalls are published GOSA values on a possible domain — not §4b-impossible", and the 2026-10-24 refresh added "In 2024-2025 most off-grade Science / Social Studies rows are such placeholders". The topic was approved with them (2026-06-24), and v1 parity depends on them.
  - §4b covers NULLing an impossible value with the row kept. Dropping publisher-fabricated *rows* is a filter decision that the standards do not spell out.
  - The fix would change approved 2022–2024 gold as well as 2025.
- **Location**: `main()` in transform.py, after `null_aggregate_geography` and before `check_null_rate_spikes` / `validate_output` / `manifest.record_gold_from_dataframe`.
- **If confirmed, suggested fix**:
  - Remove (filter) `foster_care` rows whose `(year, district_code, school_code, grade_level, subject)` cell has no `demographic = 'all'` row, or whose `all` row has `num_tested` NULL while the foster row's `num_tested` is non-NULL. That is 163 / 175 / 4,057 / 4,875 rows in 2022–2025, each recorded on the manifest (`record_filtered`) with the reason "publisher placeholder cell for a grade × subject not administered".
  - Alternatively, keep the rows and §4b-mask all 11 metrics with `record_masked`.
  - Author a quality check that every non-`all` row has an `all` row in its cell, so the pattern cannot return unseen.
  - Update Fix 1's prose, re-run the transform, and re-approve.
  - Data Talk / Data Explorer then stop offering foster-care science at grades 3/4/6/7.

### Judgment Call 2: On-grade Foster Care placeholder shares are served as real values of the key metric (carried forward, updated for 2025)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: On `foster_care` cells that were tested, GOSA publishes `0` for a share whenever that level's count is suppressed, rather than the rounded share it publishes for every other subgroup. Gold preserves these zeros, so the key metric is understated on those rows. The previous review raised this (2026-09-03). No decision is recorded, and the transform still preserves the zeros.
- **Evidence available**:
  - **2025 breakdown.** The four-share deviators (5,785, all `foster_care`) split into 4,872 off-grade all-zero rows (Judgment Call 1), 37 on-grade all-zero rows, 869 on-grade partial rows with suppressed counts, and 7 fully-unsuppressed shortfall rows.
  - **Partial example (2024 bronze):** `611, ALL, 05, Foster Care, Science, 14, TFS×4, 50/14.3/0/7.1` gives a share sum of .714 and a key metric of .071.
  - **Impact on the mean key metric.** Across `foster_care` rows, 2022–2025 means are 0.059 / 0.073 / 0.114 / 0.118 with these rows included, against 0.131 / 0.132 / 0.196 / 0.204 without them. 10,113 of the 12,804 2025 `foster_care` rows serve a key metric of 0.0.
  - **Correction to the prior suggested fix.** That fix masked rows with a share sum below 0.98 and assumed the shortfall rows sum to at least 0.98. That no longer holds: 2025 fully-unsuppressed shortfall rows have real share sums as low as 0.769. Example: `ALL, ALL, 08, Foster Care, Social Studies, 873, 328, 257, 85, 15, 37.6, 29.4, 9.7, 1.7` sums to 0.784, with 188 students unassigned.
- **Why uncertain**: Each zero is individually inside [0, 1]; it is the tuple that is impossible. Whether §4b reaches jointly impossible tuples is an interpretation, and preserving them is the approved choice.
- **Location**: same as Judgment Call 1 (a `_null_foster_care_placeholder_shares` helper in `main()`).
- **If confirmed, suggested fix**: On `foster_care` rows where **at least one level count is NULL** and the four shares sum outside 1 ± 0.02, NULL the four `pct_*_learner` columns and both `_or_above` columns. Record each with `manifest.record_masked(...)` for years 2022–2025. Leave the fully-unsuppressed shortfall rows alone, because their shares are true shares of `num_tested`. Then drop the `foster_care` exclusion from `pct_levels_sum_to_one_excluding_foster_care` only if the shortfall rows are scoped out by count completeness, update the prose, re-run, and re-approve. If preservation is instead confirmed, add to the key metric's description that `foster_care` zeros from 2022 are not comparable to other subgroups' zeros.

## Notes

- **Freshness**: FRESH. Transform mtime is 2026-10-25T02:17:05Z, before manifest `generated_at` 2026-10-25T02:29:07Z, and the validation ran at 02:32:39Z with passed = true. Read-loss events: 0 (no `read_loss` / `masked_values` / `reclassified` sections, which means zero events).
- **Contract**: `schema_hash` `692af1c294d3905d0aeceba72f51ac9e4ab6c34b14fd9c9eb4fff20a69a28c7f`, `version` 1.1.0, both unchanged by the refresh. Validation: 23 pass / 0 fail / 1 warning (null-rate spikes, explained above). Grain `year, district_code, school_code, demographic, grade_level, subject`; key metric `pct_proficient_learner_or_above` with `num_tested` as `metric_component: denominator`.
- **Approval**: gold now hashes to `c4d78bacc6006c2df4f284a0b06a37e0b384f20a57e16f458b4298738d7f7977`. `topic-status.yaml` still holds `3b79a6c5…459a`, so `check_approved_topics.py` will report drift until `/approve-topic` recaptures the baseline (expected after a refresh).
- **Out of scope (schools dimension, not this topic's transform)**:
  - Several 2025 school names in the rebuilt `schools` dimension are still truncated even though this topic's 2025 bronze carries the full form. Examples: `682/0202` dim "Virtual Preparatory Academy Of Ga A" vs bronze "Virtual Preparatory Academy of GA @ Jenkins"; `644/1103` "Barack H Obama Elementary Magnet Sc" vs "Barack H. Obama Elementary Magnet School of Technology"; `660/0307` "Georgia Baptist Childrens Home And"; `7830612/0612` "Southwest Georgia Stem Charter Acad".
  - The repair rule in `build_dimensions.py` probably misses them because the full form differs in punctuation (`.`, `'`, `/`, `@`) from the truncated punctuation-stripped name. The other differences between bronze and the dim (40 of 1,816 pairs) are punctuation or renames.
  - Fact accuracy is unaffected. This is flagged for the dimension owner.
- **Informational**: the manifest `subject.map_used` lists six shared normalization entries that no bronze value in this topic reaches. The structure doc's Gold Schema Classification still uses pre-standardization names.
- **Scripts**: the review scripts (independent full-file re-derivation, regression byte-compare, feasibility screen, Foster Care classification) are in the session scratchpad and were not written to the repo.
