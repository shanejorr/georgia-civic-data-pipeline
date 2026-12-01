# Data Review: georgia_milestones_end_of_grade_lexile

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This is a refresh review: the 2025 file (school year 2024-25) was added to an approved 2015-2024 topic. The gold values are correct. An independent stdlib re-parse of all 10 bronze files matches gold cell for cell (67,818 rows, 339,090 metric cells, 0 mismatches). The 2015-2024 parquet files are byte-identical to the pre-refresh snapshot. The 2025-specific handling also checks out: the uppercase `ALL` sentinel is handled, no sentinel reaches gold, `num_tested` really does equal the by-grade ELA tested count in 6,796 of 6,796 cells, and keeping both counts in the 18 cells where `num_with_lexile` exceeds `num_tested` is the correct §4b call. **v1 parity: DIFFERS, fully explained.** Hashing the gold without `year=2025` gives exactly the v1 / approved baseline `297f0033…`, so the only change is the new partition and the topic needs re-approval. There is one MEDIUM fix, and it is prose only. The served `num_tested` description says the pre-2025 surplus is "4-11% at state level", but the actual range is 4.1-16.5% (2021 grade 08 is +16.5%, 2023 grade 05 is +12.3%). One judgment call is carried forward unchanged from the 2026-09-03 review.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---:|---|---:|---|
| `detail_level` | 3 | `District Level`, `School Level`, `State Level` | 0 | PASS |
| `grade_level` | 6 | `03`-`08` | 0 | PASS |
| `subject` | 1 | `English Language Arts` (synthetic; bronze has no subject column) | 0 | PASS |

The manifest `categorical_mappings` block is identical to the pre-refresh manifest (`json.dumps` equality: `True`), so 2025 brought no new categorical values. That agrees with bronze doc item 16 ("no new `DETAIL_LEVEL` or grade values").

Full map review (every entry):

| Bronze → gold | Correct? |
|---|---|
| `State Level` → `state` | Yes. All 6 rows in 2025 carry `ALL` in both geography codes. |
| `District Level` → `district` | Yes. All 1,303 rows in 2025 carry `INSTN_NUMBER = ALL`. |
| `School Level` → `school` | Yes. All 5,601 rows in 2025 have 4-char codes. |
| `03`/`04`/`05`/`06`/`07`/`08` → same | Yes. These are canonical zero-padded grade codes; the EOG covers grades 3-8. |
| `English Language Arts` → `english_language_arts` | Yes. Lexile is produced only by the EOG ELA test. |

- 2c: `gold_values_produced` matches the contract enums (`grade_level` 03-08, `subject` `english_language_arts`). `detail_level` is dropped at export.
- 2d: `unmapped_count` is 0 everywhere.
- **2e Asian/PI conflation:** N/A, no demographic column.
- **2f Mutual exclusivity:** N/A, no demographic column.

Row-count reconciliation (manifest; `filtered` = 0 and expansion = 1.0 every year):

| Year | Bronze | Gold | Gold (parquet: school / district / state) | Pre-refresh snapshot |
|---|---:|---:|---|---|
| 2015 | 6,641 | 6,641 | 5,471 / 1,164 / 6 | identical |
| 2016 | 6,664 | 6,664 | 5,481 / 1,177 / 6 | identical |
| 2017 | 6,692 | 6,692 | 5,493 / 1,193 / 6 | identical |
| 2018 | 6,741 | 6,741 | 5,519 / 1,216 / 6 | identical |
| 2019 | 6,758 | 6,758 | 5,533 / 1,219 / 6 | identical |
| 2021 | 6,768 | 6,768 | 5,514 / 1,248 / 6 | identical |
| 2022 | 6,846 | 6,846 | 5,580 / 1,260 / 6 | identical |
| 2023 | 6,881 | 6,881 | 5,599 / 1,276 / 6 | identical |
| 2024 | 6,917 | 6,917 | 5,613 / 1,298 / 6 | identical |
| 2025 | 6,910 | 6,910 | 5,601 / 1,303 / 6 | new |
| **Total** | **67,818** | **67,818** | parquet sum = 67,818 = manifest `total_gold` | |

The 2025 counts match the bronze doc exactly: 6,910 rows; DETAIL_LEVEL 5,601 / 1,303 / 6. Gold 2025 has 230 distinct district codes on district rows and 1,816 distinct schools, as the bronze doc says. `read_loss`, `masked_values` and `reclassified` are absent, meaning zero events.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| SCHOOL_YEAR | `year` | MAPPED. Filename year, cross-checked; the 2025 file has exactly one value, `2025` (6,910 rows). |
| DETAIL_LEVEL | (`detail_level`, dropped at export) | CORRECTLY EXCLUDED (not_in_gold; drives the file split) |
| SCHOOL_DSTRCT_CD | `district_code` | MAPPED. The `All`/`ALL` sentinel becomes NULL; codes are 3 or 7 digits. |
| SCHOOL_DSTRCT_NM | — | CORRECTLY EXCLUDED (dimension attribute) |
| INSTN_NUMBER | `school_code` | MAPPED. Sentinel becomes NULL; codes are 4 chars. |
| INSTN_NAME | — | CORRECTLY EXCLUDED (dimension attribute) |
| ACDMC_LVL_CD | `grade_level` | MAPPED |
| TOTAL_STUDENTS_TESTED | `num_tested` | MAPPED |
| STUDENTS_WITH_LEXILE | `num_with_lexile` | MAPPED |
| LEXILE_ON_OR_ABOVE_MIDPOINT | `num_at_or_above_lexile_midpoint` | MAPPED |
| NO_LEXILE_SCORE | `num_without_lexile` | MAPPED |
| AVG_LEXILE_SCORE | `avg_lexile_score` | MAPPED |
| (none) | `subject` | Constant `english_language_arts`, justified by §16 parity. Not fabricated: it is the implicit source subject. |

The rename map covers one era and its required-column guard hard-stops on any missing column. The 2025 header is byte-identical to 2024's.

## Value-Level Spot Checks

**Whole-file check first.** A stdlib `csv` re-parse (scratchpad `review_eog_lexile/rederive.py`) read each bronze file independently of `read_bronze_file`, polars and zfill. It mapped `''`/`TFS` to NULL, mapped each detail level to its gold file, and compared every metric cell to gold. For each year it reports bronze rows, gold rows, keys missing on either side, and mismatches:

```
2015: bronze rows 6641, gold rows 6641, only-bronze 0, only-gold 0, metric cells compared 33205, mismatches 0, null tokens {"''": 651}
...
2024: bronze rows 6917, gold rows 6917, only-bronze 0, only-gold 0, metric cells compared 34585, mismatches 0, null tokens {"'TFS'": 7658}
2025: bronze rows 6910, gold rows 6910, only-bronze 0, only-gold 0, metric cells compared 34550, mismatches 0, null tokens {"'TFS'": 7687}
```

All 10 years show 0 mismatches. In 2025, 7,687 `TFS` = 114 + 114 + 437 + 6,908 + 114, the per-column counts in the bronze doc. Raw grep counts 7,687 `"TFS"` and 2,630 `"ALL"` (= 6×4 + 1,303×2). The script asserts that every state row has `ALL` in both codes and every district row has `ALL` in INSTN_NUMBER. It also confirms bronze codes are already padded: unpadded bronze codes equal the gold keys.

### 4a Extreme-row traces (2025 first)

| Metric / extreme | Bronze (file:line) | Gold | Verdict |
|---|---|---|---|
| 2025 max `num_tested` 129,546 and max `num_with_lexile` 129,547 (state, grade 08) | `2025:6911` `2025,"State Level","ALL","ALL","ALL","ALL","08","129546","129547","73112","TFS","1138.2"` | dc NULL, sc NULL, 08: 129546 / 129547 / 73112 / NULL / 1138.2 | MATCH |
| 2025 max midpoint 73,831 (state, grade 07) | `2025:6910` `2025,"State Level","ALL","ALL","ALL","ALL","07","127609","127609","73831","TFS","1111.9"` | 127609 / 127609 / 73831 / NULL / 1111.9 | MATCH |
| 2025 max `num_without_lexile` 22 and min 17 (state, grades 03 and 04; the only 2 published cells) | `2025:6906` `…"03","127195","127193","53042","22","635.4"` / `2025:6907` `…"04","124338","124341","51736","17","789.3"` | 22 / 17 | MATCH |
| 2025 max avg 1432.3 | `2025:2954` `"644","DeKalb County","0309","Wadsworth Magnet School for High Achievers","08","55","55","54","TFS","1432.3"` | 644/0309/08: 55 / 55 / 54 / NULL / 1432.3 | MATCH |
| 2025 min avg 364.6 | `2025:6439` `"761","Atlanta Public Schools","5566","F. L. Stanton Elementary School","03","26","26","TFS","TFS","364.6"` | 26 / 26 / NULL / NULL / 364.6 | MATCH |
| 2025 min tested 10 (district) | `2025:709` `"District Level","718","Quitman County","ALL","ALL","08","10","10","TFS","TFS","990.5"` | 718/NULL/08: 10 / 10 / NULL / NULL / 990.5 | MATCH |
| 2025 min tested 10 (school) | `2025:1901` `"625",…,"0518","Savannah-Chatham E-Learning Academy","03","10","10","TFS","TFS","435.5"` | 10 / 10 / NULL / NULL / 435.5 | MATCH |
| 2025 school max tested 1,154 | `2025:6597` `"7820120",…,"0120","Georgia Cyber Academy (Virtual)","08","1154","1154","600","TFS","1107.2"` | 7820120/0120/08: 1154 / 1154 / 600 / NULL / 1107.2 (7-digit code passes through) | MATCH |
| 2025 school max midpoint 692 | `2025:4312` `"667","Gwinnett County","1510","North Gwinnett Middle School","08","781","781","692","TFS","1331.6"` | 781 / 781 / 692 / NULL / 1331.6 | MATCH |
| 2025 min midpoint 10 (district) | `2025:178` `"District Level","630","Clay County","ALL","ALL","05","18","18","10","TFS","947.8"` | 18 / 18 / 10 / NULL / 947.8 | MATCH |
| All-years max tested 148,592 | `2023:6882` `2023,"State Level","All",…,"08","148592","133196","77933","555","1150.1"` | 148592 / 133196 / 77933 / 555 / 1150.1 | MATCH |
| All-years max without 14,245 | `2021:6769` `…"08","96991","82740","46410","14245","1136.2"` | 96991 / 82740 / 46410 / 14245 / 1136.2 | MATCH |
| All-years min avg 300.0 | `2022:1254` `"District Level","799","State Schools","All","All","03","11","11","TFS","TFS","300"` | 799/NULL/03: 11 / 11 / NULL / NULL / 300.0 | MATCH |
| All-years max avg 1435.0 | `2023:2147` `"631",…,"0114","Elite Scholars Academy School","08","103","103","103","TFS","1435"` | 103 / 103 / 103 / NULL / 1435.0 | MATCH |

### 4b Ordinary traces (all columns)

| Entity | Bronze | Gold | Verdict |
|---|---|---|---|
| 2025 district 664 grade 07 | `2025:384` `"District Level","664","Gordon County","ALL","ALL","07","460","460","264","TFS","1092.9"` | `664`/NULL/`07`: 460 / 460 / 264 / NULL / 1092.9 | MATCH |
| 2025 school 611/0104 grade 05 (an excess cell) | `2025:1461` `"611","Bibb County","0104","Burdell Elementary School","05","62","63","32","TFS","938"` | 62 / 63 / 32 / NULL / 938.0 | MATCH (preserved, +1) |
| 2025 district 611 grade 05 (the district holding it) | `2025:64` `"District Level","611","Bibb County","ALL","ALL","05","1625","1626","626","TFS","884.8"` | 1625 / 1626 / 626 / NULL / 884.8 | MATCH |
| 2024 school 631/0200 grade 04 | `2024:2206` `"631","Clayton County","0200","Roberta T. Smith Elementary School","04","132","132","19","TFS","607"` | 132 / 132 / 19 / NULL / 607.0 | MATCH |
| 2015 district 601 grade 06 (pre-TFS era) | `2015:5` `2015,"District Level","601","Appling County","All","All","06",256,256,101,0,928.1` | 256 / 256 / 101 / 0 / 928.1 | MATCH |

### 4c Sentinel year-attribution (Risk 3)
N/A. Bronze holds no year-bearing strings. `year` comes from the filename and the transform raises if it disagrees with the single `SCHOOL_YEAR` value; 2025 has one value, `2025`, on all 6,910 rows. The only year literal in transform.py is `WITH_LEXILE_EXCESS_FROM_YEAR = 2025`, which scopes the quality check and does not parse anything.

### 4d Aggregate-row reconciliation (Risk 4): aggregates come from bronze, so the feasibility screen applies
Script: scratchpad `review_eog_lexile/aggregates.py`, run on every year.

```
2025: district rows 1303, w/o school rows 0, district<max school 0, district<school sum 0, fully-published 1209 (with exact 1209, tested exact 1209), avg infeasible 0, e==0 avg max|diff| 0.0821
2024: district rows 1298, ..., district<school sum 0, fully-published 1205 (with exact 1203, tested exact 1205), avg infeasible 0, ...
```

- Every year 2015-2025 shows 0 districts below their largest school, 0 below the visible school sum, and 0 infeasible district averages. The tolerance is 0.1 because both the school and district averages are rounded to one decimal.
- In 2025, every fully published district equals its school sum exactly for both counts (1,209 / 1,209).
- In 2025, state rows equal the sum of district rows plus the suppressed districts: grade 05 126,572 = 126,572; grade 03 127,195 vs 127,181 with 2 suppressed (<10 each).
- The state "excess" is the net of the district differences:
  - Grade 04: state is +3 and the district sums are 124,324 − 124,321 = +3.
  - Grade 08: state is +1 and the district sums are 129,539 − 129,538 = +1. Two districts are +1, offset by a −1 elsewhere.
  - So the bronze doc's statement that the state rows "are not a plain sum of the listed cells" is right: other cells are −1/−2 (2025 has 6 school and 5 district cells with `with < tested`).

### 4e Dedup tie-break (Risk 5)
N/A. Each file covers a distinct year, and the stdlib parse asserted zero duplicate (level, district, school, grade) keys in all 10 files.

### 4f Suppression semantics
- `TFS` on every column: `2025:1335` `"604","Baker County","0183","Baker County Learning Academy","07","TFS","TFS","TFS","TFS","TFS"` → all five metrics NULL. Same for `2025:783` (district 731 grade 04). MATCH.
- Partial `TFS`: `2025:6439` (761/5566/03) has midpoint and without `TFS` → NULL, while tested/with/avg are kept. MATCH.
- First state-level `TFS`: 2025 state grades 05-08 `NO_LEXILE_SCORE` = `TFS` → NULL. Gold state rows have 0 NULLs in every metric for 2015-2024; in 2025 only `num_without_lexile` has 4. MATCH.
- In 2015-2019, the empty fields map to NULL (651 / 633 / 640 / 683 / 711 per year, all matched by the stdlib parse).

## Validation Cross-Read

- `_validation.json`: `passed: true`, 24 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (12/12), `grain_uniqueness` and `foreign_keys` (239 district / 1,985 school keys resolve) all pass.
- Freshness: transform mtime 14:48:32Z < manifest 15:08:40Z < validation 15:10:18Z → FRESH. `check_bronze_freshness.py`: `PASS: all 10 bronze file checksums match; no unanalyzed files`. The 2025 SHA-256 is `7a93d634…44b4`, matching the bronze doc.
- Contract `schema_hash`: `971f8f1c82d6b245c78083940fd83a5c5f13c30c86c1051d6cc24a1426f20420`, unchanged from the pre-refresh contract. `version` is 1.1.0, also unchanged.
- **No version bump is owed.** The contract diff contains only:
  - data-derived fields (year range, `available_years`, `value_coverage`, example-query years);
  - prose (descriptions, `null_meaning`, summary);
  - `source`/`source_url` (GOEWS, from `SOURCE_NAME`/`SOURCE_URL` in `src/etl/education/gosa/__init__.py`);
  - the authored quality checks (the old `lexile_counts_subset_chain` split into a strict midpoint ≤ with check plus a year-scoped with ≤ tested bound).

  All of these sit outside `schema_hash`, and authored checks and prose are explicitly unversioned. No column, type, enum value or grain changed.
- **§4b masking audit.** There are no `_null_*` helpers and no `record_masked` calls, and `masked_values` is absent. Nothing is masked, and correctly so: observed avg 300.0-1435.0 sits inside the enforced [0, 2000], and no count is negative.
- **§4b judgment on the 18 cells where `num_with_lexile` > `num_tested` (2025): the handling is right.**
  - Executed: strict `with > tested` gives `[(2025, 18)]` and no other year. The excess is +1 in all 8 school and 8 district cells, and +3 / +1 at state grades 04 / 08. The maximum relative excess is 1.6% (611/0104/05, 63 vs 62).
  - Each value is a possible count, so §4b's own test ("is this value physically possible for this metric?") puts this in the extreme-but-conceivable bucket. The inconsistency is between two columns and only a few students wide; it is not a value off the scale.
  - Neither value can be shown to be the wrong one. Masking would destroy a value that checks out:
    - `num_tested` equals the by-grade ELA tested count in 6,796 of 6,796 cells (scratchpad `vs_by_grade.py`: `2025: … both published 6796, tested==ach 6796, tested>ach 0, tested<ach 0`).
    - `num_with_lexile` is published with the average as its N (co-null 0 violations), so NULLing it would orphan the key metric.
  - This matches the §4b `participation_rate` > 1 precedent.
  - The preserve mechanics are all present:
    - values are kept;
    - `_warn_with_lexile_exceeds_tested` logs every cell on each run;
    - all 18 cells are listed in the manifest `notes`;
    - the `num_with_lexile` and `num_tested` descriptions document it with counts, the state cells and the likely cause, labeled "most plausibly".
- **Tolerance soundness: sound, no change required.**
  - The `CASE WHEN year >= 2025 THEN 3 ELSE 0 END` bound keeps 2015-2024 strict (0 violations). Executed in 2025: tolerance 0 gives 18 violations, 1 gives 1, 2 gives 1, 3 gives 0.
  - +3 is exactly the observed maximum (state grade 04, the net of three +1 districts). A future file with a larger excess, or any excess before 2025, fails loudly, which is the intended drift alarm.
  - The one weakness is that the bound is absolute and ignores detail level. A school cell could carry +3 on 10 students (30%) and pass, while observed school and district cells never exceed +1.
  - Optional tightening, not required: a level-scoped bound, `num_with_lexile > num_tested + CASE WHEN year < 2025 THEN 0 WHEN district_code IS NULL THEN 3 ELSE 1 END`. It shows 0 violations on current gold.
- **§15b coverage.** The authored checks cover:
  - the key metric and denominator co-null (`avg_lexile_score` NULL iff `num_with_lexile` NULL);
  - midpoint ≤ with (strict, 0 violations 2015-2025);
  - with ≤ tested (year-scoped bound);
  - without ≤ tested (strict, 0 violations).

  The sum identity correctly stays unauthored: both published 2025 `num_without_lexile` cells fail it, as in every prior year. Tested/with co-null holds in 2025 (0 rows differ) but not in 2021-2024 (1-13 rows differ), so it cannot be enforced across the topic. No obvious invariant is missing.
- **v1 parity** (verbatim):
  ```
  DIFFERS from v1
    v1:  297f00339bf7e9c825860a91dafee7c7202d1782ae81427c7eb27c1ac3b86afd
    now: 7510400912b50f9899a7971b2b927652b4962664f0f5717f8b01ecebc93fe500
  ```
  Explained. Hashing the pre-refresh snapshot gives `297f00339bf7…86afd`. Hashing current gold without `year=2025` gives the same `297f00339bf7…86afd`, which is also the `approved_gold_sha256` in `topic-status.yaml`. All 27 earlier parquet files are byte-identical, so the only difference is the new `year=2025` partition (3 files). `check_approved_topics.py` will flag drift until `/approve-topic` captures the new baseline.

## Cross-Era Consistency

- Overlap years: none.
- State-level year-over-year sums (2024 → 2025): `num_with_lexile` ×1.003, midpoint ×0.981, `num_tested` ×0.969, avg 939.0 → 932.9. There is no jump above 10× and no revert pattern anywhere in 2015-2025. The only notable moves are already documented:
  - 2021 COVID participation (×0.715);
  - the 2025 `num_tested` drop at grades 05 and 08 (139,030 → 126,572 and 142,381 → 129,546), the counting change, while `num_with_lexile` moves 126,197 → 126,572 and 129,724 → 129,547.
- Cross-year NULL sweep: `FLAG num_without_lexile: ~100% NULL only in [2022, 2023, 2024, 2025]`. This is the documented `TFS` regime (2021 94.4%, 2022 98.8%, 2023 99.4%, 2024 99.3%, 2025 99.97% = 6,908 / 6,910), and the stdlib parse confirms each NULL is a bronze `TFS`. It is not a rename bug. Every other column has no flag.
- Sentinel case change: gold has 0 codes containing `ALL`. 2025 district codes are 3 or 7 characters (6,472 / 432) and NULL on the 6 state rows; school codes are 4 characters (5,601) and NULL on the 1,309 aggregate rows.
- Counting basis of `TOTAL_STUDENTS_TESTED`, compared with the by-grade ELA All Students `NUM_TESTED_CNT`:
  - 2025: equal in 6,796 of 6,796 cells.
  - 2024: equal in 4,600 of 6,808 cells, above in 2,208, below in 0.
  - 2023: equal in 4,638 of 6,767 cells.

  The contract's "(2024: 4,600 of 6,808 cells)" is exact.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Required-column guard in `_transform_era1`; the 2025 header is identical to 2024's. |
| Era routing | PASS | Single signature `era_1_2015_2025`; all 10 files route to it (manifest `files_processed`). |
| Filter logic | PASS | No filters; 0 filtered rows in every year. |
| Normalization maps vs structure doc | PASS | DETAIL_LEVEL `replace_strict` with a sentinel default; grade via `normalize_grade_column`; sentinel matched case-insensitively via `_is_all_sentinel` (`str.to_uppercase() == "ALL"`) before zfill. |
| `strict=False` casts | PASS | The stdlib parse ran `int()`/`float()` on every non-`''`/`TFS` token in all 10 files without error, so no other token exists for the casts to swallow. |
| Dedup keys and tie-break | PASS | Safety net only; zero duplicate keys per file. The collision guard runs before it. |
| Year extraction | PASS | Filename year cross-checked against the single `SCHOOL_YEAR` value. |
| §4b masks (5b) | PASS | None needed. The with > tested excess is preserved, logged and documented, with a bounded check (above). |

## Required Fixes

### Fix 1: `num_tested` description understates the pre-2025 state-level surplus ("4-11%"; actual 4.1-16.5%)
- **Severity**: MEDIUM
- **Issue**: The served `num_tested` description says that through 2024, "in grade 08 from 2018 and in grades 05 and 08 in 2023-2024 it exceeds the ELA tested count in GOSA's EOG achievement file (georgia_milestones_end_of_grade) by 4-11% at state level". The data contradicts this in two ways.
  - The range is wrong. 2021 grade 08 is +16.5% and 2023 grade 05 is +12.3%, both outside "4-11%".
  - "from 2018" suggests every year since 2018, but grade 08 has no surplus in 2022.

  This sentence was edited in this refresh ("from 2023" became "in 2023-2024"). The range itself predates the refresh: it came from the 2026-09 fix loop and is in the approved 1.1.0 contract. Data Talk or MCP grounding on it would quote a wrong bound for 2021 and 2023.
- **Evidence**: Bronze doc item 10 gives the inputs: "2023 grade 05 142,160 / 126,259 / 94 / 126,614 (TESTED +15,546)" is 12.3%, and "Grade 08 in 2018/2019/2021 also over-counts (+5,147 / +6,093 / +13,759)". I joined gold state rows to the sibling `georgia_milestones_end_of_grade` gold (ELA, `eog`). These are every state cell with \|surplus\| > 1%, as year/grade: `num_tested` vs sibling (surplus):
  - 2018/08: 130,233 vs 125,086 (+4.1%)
  - 2019/08: 130,838 vs 124,745 (+4.9%)
  - 2021/08: 96,991 vs 83,232 (+16.5%)
  - 2023/05: 142,160 vs 126,614 (+12.3%)
  - 2023/08: 148,592 vs 133,668 (+11.2%)
  - 2024/05: 139,030 vs 126,752 (+9.7%)
  - 2024/08: 142,381 vs 130,485 (+9.1%)

  2022 grade 08 does not appear. `num_with_lexile` stays within 0.69% of the sibling in every state cell 2015-2025.
- **Location**: `_emit_contract_and_readme()` in transform.py, in the `num_tested` column `description` and the 4th `notes` entry ("…in grade 08 from 2018 and grades 05/08 in 2023-2024 … by 4-11% at state level…").
- **Suggested fix**: Replace the clause with: "Through 2024 NOT reliably the ELA test-taker count: in grade 08 in 2018, 2019, 2021, 2023 and 2024 and in grade 05 in 2023-2024 it exceeds the ELA tested count in GOSA's EOG achievement file (georgia_milestones_end_of_grade) by 4-17%% at state level (2021 grade 08: 96,991 vs 83,232; 2023 grade 08: 148,592 vs 133,668)." Make the same correction in the notes entry. Keep `%%` in the description string, which is %-formatted; the notes string uses a single `%`. This changes prose only: no data change and no `schema_hash` or version change. Optionally, the bronze doc §10 "in grade 08 from 2018" can get the same wording.

## NEEDS_JUDGMENT

### Judgment Call 1: Pre-2021 blank cells read as small-cell suppression, not "genuinely empty source cells" (carried forward from the 2026-09-03 review, unchanged by this refresh)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The served `null_meaning` on all five metrics says "2015-2019: genuinely empty source cell", and the `num_tested` description says "genuinely empty in the source". This frames pre-2021 NULLs as missing data, but they behave like the later `TFS` suppression rule written as blank fields. The 2026-09-05 batch fix loop deferred this item (judgment calls are not applied in batch), and the contract wording is unchanged.
- **Evidence available**: Manifest `min_val` for `num_tested` and `num_with_lexile` is exactly 10 in every 2015-2019 year, and no value below 10 is ever published. That is the same floor as the 2021+ `TFS` era, where the bronze doc says the "smallest published count is 10 in every column and year". Blanks run 126-143 per column per year, and none fall at state level.
- **Why uncertain**: GOSA/GOEWS does not document a pre-2021 blanking rule for this file, so the inference rests on the data pattern alone. The midpoint and without counts below 10, including 0, *are* published pre-2021, so the rule would apply to the row's tested population, not to every count.
- **Location**: The `null_meaning` on the five metric declarations, the "genuinely empty" phrase in the `num_tested` description, and the suppression `notes` entry, all in `_emit_contract_and_readme()`.
- **If confirmed, suggested fix**: Re-word to "2015-2019: blank cell, consistent with GOSA's pre-TFS small-cell suppression (no tested/with count below 10 is ever published); 2021+: GOSA TFS (too few students) suppression." No data change.

## Notes

- **Contract and run identity.** `schema_hash` `971f8f1c82d6b245c78083940fd83a5c5f13c30c86c1051d6cc24a1426f20420`, version 1.1.0. Validation 24/0/0 at 2026-10-25T15:10:18Z. The manifest was generated 2026-10-25T15:08:40Z.
- **Regression check of 2015-2024** against the pre-refresh snapshot. Row counts per (year, detail level) are identical (27 of 27). Natural-key anti-joins are 0 in both directions. Value diffs are 0 for all 5 metrics. All 27 parquet files are SHA-256-identical. Manifest `metric_stats`, `row_counts.by_year` and `categorical_mappings` for 2015-2024 are identical. This independently confirms the transform agent's "zero differences".
- **2025-specific prose verified:**
  - **2025 counting basis**: 6,796 of 6,796 cells; the 2024 figure is 4,600 of 6,808.
  - **The 18 excess cells**: the bronze doc item 14 table matches gold and the manifest note exactly.
  - **`num_without_lexile` suppression**: 6,908 of 6,910 cells are suppressed (99.97%). This includes 4 of 6 state rows, which is the first state-level NULL in any year.
  - **The 2024 → 2025 grade 05/08 state figures** quoted in the `num_tested` description match gold.
- **Scope of "num_with_lexile tracks the ELA tested count within 1%".** This holds at state level (≤0.69% every year). At cell level the 2025 maximum is 3.3%, on small schools with ±1 differences. The bronze doc says the same thing, so this is not a finding.
- **The basis-change caveat is scoped to grades 05/08.** That is materially right. In 2024, only 18 of 4,542 sub-state cells at grades 03/04/06/07 ran more than 5% above the by-grade ELA count, against 1,030 of 2,260 at grades 05/08. The 2024 → 2025 `num_tested` comparison at other grades is affected only marginally, in a handful of cells (maximum 24.5%, school 667/1214 grade 06).
- **Prior Judgment Call 2** (what `TOTAL_STUDENTS_TESTED` counts) is effectively resolved for 2025, where it equals the by-grade ELA count. The current description already re-scopes the column ("Published TOTAL_STUDENTS_TESTED … NOT reliably the ELA test-taker count" through 2024), so it is not re-raised.
- **Not run.** `scripts/check_contracts.py` is not usable locally: the installed datacontract-cli predates apiVersion v3.2.0, which is an environment issue, not this topic's. Nothing was written to R2.
- **Review scripts** (scratchpad, read-only): `<scratchpad>/review_eog_lexile/rederive.py`, `vs_by_grade.py` and `aggregates.py` in the same folder.
