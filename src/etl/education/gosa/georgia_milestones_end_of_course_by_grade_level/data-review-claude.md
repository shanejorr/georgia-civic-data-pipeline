# Data Review: georgia_milestones_end_of_course_by_grade_level

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

Refresh review for the 2025 bronze file (school year 2024-25, 129,830 rows, Era 2 header unchanged from 2024). An independent bronze-to-gold rebuild of 2025, written without the transform or `src/utils`, matches gold on every row and every one of the 11 metric columns (0 mismatches, 0 unmatched keys). The new `Unknown` subgroup is correctly mapped to `race_unknown`: at state level the seven named race groups fall 1-3 students short of All Students in exactly the 7 fully-reported cells that carry an `Unknown` row and match exactly in the 3 that do not, while every other complementary pair (gender, economic, disability, EL, migrant) sums exactly to All Students. `algebra_i` / `coordinate_algebra` are absent from 2025 because the source file does not contain them; the Georgia Insights sister topic shows the same 4-course set for 2025. **Regression: all 27 parquet files for 2015-2024 are byte-identical to the pre-refresh snapshot.** **v1 parity: DIFFERS**, fully explained: the hash of current gold without `year=2025` equals the v1 baseline and the approved hash (`7ae6e546…1ab0`), so the only difference is the added 2025 partition. No required fixes. Three low-severity judgment calls from the 2026-09-03 review are still open; this refresh does not change them (see Notes).

## Manifest Verification

**Categorical map summary**

| column | map entries | bronze values seen | gold values produced | unmapped | status |
|---|---|---|---|---|---|
| demographic | 23 (effective slice of `DEMOGRAPHIC_ALIASES`; +`UNKNOWN` vs 1.1.0) | 23 | 23 | 0 | PASS: every entry semantically correct; equals contract enum (23) |
| grade_level | 9 (effective slice of `GRADE_LEVEL_MAP`) | 9 (`7`,`8`,`9`,`07`,`08`,`09`,`10`,`11`,`12`) | 6 (`07`-`12`) | 0 | PASS: equals contract enum (6) |
| subject | 11 (`SUBJECT_MAP`) | 11 | 11 | 0 | PASS: equals contract enum (11) |

**2a Completeness.** The bronze doc's demographic evolution lists 18 core labels + Active Duty (2021) + Homeless (2021+) + Military Connected and Foster Care (2022+) + Unknown (2025) = 23. All 23 are in `bronze_values_seen`. The doc's 11 course labels and all 9 `ACDMC_LVL` spellings are present too. In 2025 itself, the independent rebuild found no unmapped label (`unmapped dem: set() unmapped subj: set()`), 22 distinct gold demographics, and 4 subjects (`algebra_concepts_and_connections`, `american_literature_and_composition`, `biology`, `us_history`). Both counts match the doc's 2025 categorical table.

**2b Correctness, every entry.**

| bronze (upper-cased) | gold | correct? |
|---|---|---|
| ALL STUDENTS | all | yes (total row) |
| ASIAN | asian | yes. Bronze publishes a separate NHPI row in every year (split convention) |
| BLACK OR AFRICAN AMERICAN | black | yes |
| HISPANIC | hispanic | yes |
| WHITE | white | yes |
| TWO OR MORE RACES | multiracial | yes |
| AMERICAN INDIAN OR ALASKAN NATIVE | native_american | yes |
| NATIVE HAWAIIAN OR OTHER PACIFIC ISLANDER | pacific_islander | yes |
| **UNKNOWN** (new, 2025) | **race_unknown** (dimension category `race`) | **yes. Verified as the unknown-race residual (evidence below)** |
| MALE / FEMALE | male / female | yes |
| ECONOMICALLY DISADVANTAGED / NOT ECONOMICALLY DISADVANTAGED | economically_disadvantaged / not_economically_disadvantaged | yes (polarity correct) |
| STUDENTS WITH DISABILITIES / STUDENTS WITHOUT DISABILITIES | students_with_disabilities / students_without_disabilities | yes |
| LIMITED ENGLISH PROFICIENT / NOT LIMITED ENGLISH PROFICIENT | english_learners / not_english_learners | yes (polarity correct) |
| MIGRANT / NON-MIGRANT | migrant / not_migrant | yes |
| HOMELESS | homeless | yes |
| FOSTER CARE | foster_care | yes |
| ACTIVE DUTY (2021) | active_duty | yes. A distinct key, never in the same year as military_connected (enforced by `military_keys_era_scoped`) |
| MILITARY CONNECTED (2022+) | military_connected | yes |

Grade: `7`→`07`, `8`→`08`, `9`→`09`, `07`/`08`/`09`/`10`/`11`/`12` map to themselves. All correct. Subject: each of the 11 labels maps to its own snake_case course (`Algebra: Concepts and Connections` → `algebra_concepts_and_connections`; `Economics/Business/Free Enterprise` → `economics_business_free_enterprise`; …). No courses are merged, and the curriculum-era identities stay distinct. All correct.

**`Unknown` → `race_unknown` evidence (executed on 2025 bronze, state rows, `NUM_TESTED_CNT` by grade × course):**

```
has_unknown cells detail:
ACDMC_LVL TEST_CMPNT_TYP_NM                    all_n   race7_sum race7_gap race7_nulls
09        Biology                              66606   66604     2         0
10        Algebra: Concepts and Connections    14450   14449     1         0
10        American Literature and Composition  15488   15487     1         0
10        Biology                              58016   58015     1         0
11        American Literature and Composition  104356  104353    3         0
11        US History                           77769   77767     2         0
12        American Literature and Composition  13643   13641     2         0
12        Biology                              3853    3846      7         1   (one race bucket TFS)
Summary (race cells fully numeric): has_unknown=true cells 7 gap 1..3 gap_zero 0 | has_unknown=false cells 3 gap 0..0 gap_zero 3
fully-numeric pair gaps: gender cells 20 max abs gap 0 | econ 20 / 0 | swd 19 / 0 | el 17 / 0 | migrant 16 / 0
```

The published Unknown shares are consistent with those gaps. For example, the state row for grade 11 US History, `"ALL","ALL","ALL","ALL","11","Unknown","US History","TFS","TFS","TFS","TFS","TFS","0","50","50","0"`, implies an even count, and the gap is 2. The grade 11 American Literature Unknown row (100% proficient) is consistent with a gap of 3. A program-status or gender "unknown" would leave a gap in one of those pairs instead; none has one. The label is a race residual, mutually exclusive with the seven named groups. The dimension carries `race_unknown` in category `race` (label "Race Unknown"). The EOG by-grade sibling's 2025 file has no `Unknown` label (grep count 0), so no cross-topic inconsistency is introduced.

**Row-count reconciliation** (manifest `row_counts`; `total_filtered` = 0, every expansion factor 1.0):

| year | bronze | gold | year | bronze | gold |
|---|---|---|---|---|---|
| 2015 | 107,393 | 107,393 | 2021 | 53,855 | 53,855 |
| 2016 | 117,307 | 117,307 | 2022 | 64,443 | 64,443 |
| 2017 | 118,950 | 118,950 | 2023 | 66,273 | 66,273 |
| 2018 | 119,650 | 119,650 | 2024 | 138,747 | 138,747 |
| 2019 | 119,611 | 119,611 | **2025** | **129,830** | **129,830** |

Total 1,036,059 = 1,036,059. Actual parquet rows (lazy scan): 1,036,059. The 2025 detail split is states 427 / districts 37,909 / schools 91,494, exactly the doc's 2025 breakdown. 2020 is absent as documented (COVID).

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `#ASSMT_CD` (Era 2) | — | CORRECTLY EXCLUDED (asserted constant `EOC_by_GRADE` in 2024 and 2025, then dropped) |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED (filename year; LSY `2024-25` cross-checked → 2025) |
| `SCHOOL_DISTRCT_CD` | `district_code` | MAPPED (zfill(3), `ALL`→NULL; 2025's six new 7-digit charter codes pass through and resolve in the dimension) |
| `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `INSTN_NUMBER` | `school_code` | MAPPED (zfill(4), `ALL`→NULL) |
| `INSTN_NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `ACDMC_LVL` | `grade_level` | MAPPED |
| `SUBGROUP_NAME` | `demographic` | MAPPED |
| `TEST_CMPNT_TYP_NM` | `subject` | MAPPED |
| `NUM_TESTED_CNT` | `num_tested` | MAPPED |
| `BEGIN_CNT` / `DEVELOPING_CNT` / `PROFICIENT_CNT` / `DISTINGUISHED_CNT` | `num_<level>_learner` | MAPPED |
| `BEGIN_PCT` / `DEVELOPING_PCT` / `PROFICIENT_PCT` / `DISTINGUISHED_PCT` | `pct_<level>_learner` (÷100) | MAPPED |
| (derived) | `pct_developing_learner_or_above`, `pct_proficient_learner_or_above` | MAPPED (derived; capped within 0.005) |

No gold column lacks a bronze origin. The refactor of `_transform_era` into `_derive_keys` / `_normalize_categoricals` / `_cast_metrics` keeps the same rename maps (`COUNT_MAP`, `PCT_MAP`), and `_require_columns` still hard-stops on any missing column.

**Contract prose fidelity (refresh-touched text).** I checked every statement changed in 1.1.0 → 1.2.0 against the bronze doc and gold. All agree, and none contradicts the doc:
- Purpose: "2014-15 through 2024-25".
- `demographic`: race_unknown "2025 only … 24 rows, every count suppressed, shares published". Gold: 24 rows (8 state / 8 district / 8 school), 0 non-null counts, 0 NULL shares.
- `num_tested`: "~55% in 2024 and ~52% in 2025". Gold: 54.8% / 52.0%.
- `num_distinguished_learner`: "~88% in 2024, ~87% in 2025". Gold: 88.3% / 87.2%.
- The pct `null_meaning` "never NULL in 2024-2025" holds: 0 NULLs.
- `level_counts_sum_le_num_tested` "exact equality holds 2015-2022 and 2025": 2025 has 10,160 fully-reported rows and 0 undershoots.
- `pct_levels_match_count_ratio` "max deviation 0.0005 on every 2015-2025 row": max deviation is 0.0005 in each of the 10 years.
- `subject`: "algebra_i and coordinate_algebra last published 2024". `value_coverage` agrees: last_year 2024.
- The contract's claim of no literal zeros outside the three documented year/column pairs holds for 2025: 0 zeros in any count column; every count's 2025 minimum is 10.

## Value-Level Spot Checks

**Full 2025 rebuild (strongest evidence).** `recon_year.py` reimplements the mapping independently with no `src` imports and reads bronze with `python -I`. It then full-joins on (district, school, demographic, grade, subject) with NULL-equal keys:

```
join: total=129830 only_bronze=0 only_gold=0 | detail mismatch: 0 | year mismatch: 0
num_tested mismatches=0 (nulls 67480=67480) | num_beginning 0 (92958) | num_developing 0 (96090)
num_proficient 0 (98431) | num_distinguished 0 (113203) | pct_* x4: 0 (nulls 0) | both _or_above: 0
TOTAL value mismatches: 0
cap applied (dev_or_above raw>1): 708 max raw 1.001 | (prof_or_above raw>1): 31 max raw 1.001
```

The same script on 2015 (Era 1, empty-field suppression) and 2024 (Era 2) also returns `TOTAL value mismatches: 0`, with NULL counts equal to the bronze marker counts.

**4a Extreme rows, 2025 (gold ← bronze CSV fields):**

| metric | gold | bronze row | verdict |
|---|---|---|---|
| num_tested max | 104,356 (state, all, `11`, american_literature) | `ALL,ALL,11,All Students,American Literature and Composition,104356,23563,37385,34247,9161,22.6,35.8,32.8,8.8` (line 129661) | MATCH |
| num_tested min | 10 (602, district, SWD, `10`, ACC) | `602,ALL,10,Students with Disabilities,Algebra: Concepts and Connections,10,TFS,TFS,TFS,TFS,20,70,10,0` | MATCH |
| num_beginning max | 26,551 (state, all, `09`, ACC) | `ALL,ALL,09,All Students,Algebra: Concepts and Connections,98080,26551,32858,27611,11060,…` | MATCH |
| num_developing max / num_proficient max | 37,385 / 34,247 | the line 129661 row above | MATCH |
| num_distinguished max | 14,318 (state, all, `08`, ACC) | `ALL,ALL,08,All Students,Algebra: Concepts and Connections,25137,487,2635,7697,14318,1.9,10.5,30.6,57` | MATCH |
| every count min | 10 | e.g. `601,ALL,11,Female,American Literature and Composition,130,26,56,38,10,20,43.1,29.2,7.7` → num_distinguished 10 | MATCH |
| pct_* max 1.0 / min 0.0 | e.g. 601 district, all, `10`, us_history → pct_beginning 1.0, or_above 0.0 | `601,ALL,10,All Students,US History,TFS,TFS,TFS,TFS,TFS,100,0,0,0` | MATCH (shares published on fully suppressed cells, as documented) |

**4b Ordinary rows (all columns):**
- 2025 school row, bronze line 55466: `"664","Gordon County","0106","Sonoraville High School","10","Female","Biology","138","35","37","50","16","25.4","26.8","36.2","11.6"`. Gold: 664/0106, female, `10`, biology → 138 / 35 / 37 / 50 / 16; shares 0.254 / 0.268 / 0.362 / 0.116; dev-or-above 0.746; prof-or-above 0.478. **MATCH.**
- 2025 seven-digit charter district row with partial TFS, line 125113: `"7830623",…,"ALL","ALL","11","Students without Disabilities","US History","59","TFS","TFS","44","TFS","0","13.6","74.6","11.9"`. Gold: 59 / NULL / NULL / 44 / NULL; shares 0.0 / 0.136 / 0.746 / 0.119; dev-or-above 1.001 capped to 1.0; prof-or-above 0.865. **MATCH.**
- 2025 `race_unknown` school row, line 71129: `"675","Henry County","0805","Impact Academy High School","09","Unknown","Biology","TFS",×5,"0","0","0","100"`. Gold: 675/0805, race_unknown, `09`, biology → all counts NULL; shares 0/0/0/1.0; both or-above 1.0. **MATCH.**
- 2025 `race_unknown` state row, line 129701 (grade 11 US History, shares 0/50/50/0). Gold: counts NULL; shares 0.0/0.5/0.5/0.0; prof-or-above 0.5. **MATCH.**
- Era 1, 2015 extreme: `ALL,ALL,9,All Students,9th Grade Literature and Composition,126260,28937,48450,41096,7777,22.9,38.4,32.5,6.2`. Gold: state, all, `09`, 9th_grade_literature → 126,260 (unpadded grade `9` → `09`). **MATCH**, inside the 0-mismatch full rebuild of 2015.

**4c Sentinel year attribution.** N/A. The year comes from the filename and is cross-checked against the single `LONG_SCHOOL_YEAR` (`['2024-25']` → 2025, with a hard stop on mismatch). No bronze string carries an embedded year that could be misattributed.

**4d Aggregate feasibility (bronze-published aggregates), 2025:**
```
num_tested: district<max_school=0  district<visible_school_sum=0  fully-visible cells=12355 exact=12355
num_beginning/developing/proficient/distinguished: 0 / 0 violations; fully-visible 6225/6426/6042/2599, all exact
state num_tested: state<visible_district_sum=0; fully-visible=7 exact=7
```
There are zero impossibly low parents. Every fully visible district equals its school sum exactly.

Cross-topic check against the Georgia Insights sister (`georgiainsights/georgia_milestones_end_of_course`, 2025 state `full_year`): by-grade `all` sums divided by sister `num_tested` give ACC 143,794/143,619 = 1.0012, American Lit 134,338/134,672 = 0.9975, Biology 137,944/137,860 = 1.0006, US History 100,425/100,192 = 1.0023. All are within 0.25%, from an independent publication.

**4e Dedup tie-break.** N/A. No overlap years (one file per year). The 2025 full join produced exactly 129,830 rows with no duplicates on the natural key, so dedup was a no-op.

**4f Suppression semantics.**
- 2025 `TFS` in all five counts → five NULLs, with shares kept (line 129701 above).
- 2025 partial `TFS` → NULL in those cells only (line 125113).
- 2015 empty CSV fields on fully suppressed rows: 7,335 per metric column → 7,335 gold NULLs.
- 2025 bronze scan found no marker other than `TFS` in any metric column and 0 `TFS` in any `*_PCT` column (`BEGIN_PCT: nulls=0 nonnumeric=[]` …).

## Validation Cross-Read

`_validation.json` (2026-10-25T02:56:11Z): **passed = true; 23 pass, 0 fail, 1 warning.**
- `contract_parquet_schema` (30 files) passes, as do `contract_quality_sql` (all 26 checks), `grain_uniqueness`, and `foreign_keys` (220 district keys, 1,077 school keys, 23 demographic keys all resolve, including the six new 2025 charter districts and the 28 new school pairs).
- `geography_nulling` ×3, `percentage_scale`, `demographics` ("All 23 demographic values are canonical"), and `id_formatting` all pass.
- The one warning is `null_rate_spikes`, 8 spikes, all in 2024 and 2025: `num_tested` 54.8% / 52.0% and band counts 71.6-77.0% against medians of 7-52%. This is explained by the publisher's broadened `TFS` on `NUM_TESTED_CNT` since 2024. 2025 bronze `TFS` counts are 67,480 / 92,958 / 96,090 / 98,431, equal to the gold NULL counts and the doc's 2025 marker table. It is documented in the `num_tested` null_meaning and is not a defect.

Contract `schema_hash`: `3dc8d61a284dbb7ec8b9910959b0c7860acfab1e87eeebd5a0e7475d1a503b2b`, version **1.2.0** (was `742035fe…` at 1.1.0). The diff against the snapshot contract changes only:
- the `demographic` enum (`race_unknown` added);
- `value_coverage` / `total_row_years` / `available_years` (add 2025);
- descriptions;
- the renamed and widened quality check `pct_levels_never_null_from_2024` (`year >= 2024`);
- source / publisher name (GOEWS).

A new enum value is a minor bump under the repo policy, so 1.2.0 is correct.

**5b §4b masking audit.** transform.py has no `_null_*` helper, and the manifest has no `masked_values` / `read_loss` / `reclassified` section. That is consistent with no impossible values: every 2025 share is in [0, 100], every count is ≥ 10 or `TFS`, and the four-share sum is at most 100.2. The only value change is `_cap_or_above`: 708 + 31 cells in 2025, each a raw 1.001 → 1.0. It is documented in both columns' descriptions and bounded by the `*_equals_component_sum` checks (see Notes, carried-forward item 2).

**5c §15b coverage judgment.** The 11 authored checks cover:
- count↔share ratio;
- co-null in both directions, era-scoped;
- shares never NULL from 2024 (now covering 2025);
- band-sum ≤ num_tested and single band ≤ num_tested;
- share sum ≤ 1.0025;
- both `_or_above` derivations;
- the military-key era scope and the curriculum year ranges.

2025 adds no new cross-column invariant. Leaving the 2025 absence of `algebra_i` / `coordinate_algebra` unasserted (documented in the check description) is reasonable, because the source does not declare those courses retired. No gaps.

**5d v1 parity, executed output:**
```
DIFFERS from v1
  v1:  7ae6e546374b695fbe869f804663b514d0d950c307b460882d6584b4180a1ab0
  now: f4121c6be75b07019ef8eff0e74799fd94902e186570b61cca5c81183df00034
snapshot hash: 7ae6e546374b695fbe869f804663b514d0d950c307b460882d6584b4180a1ab0
current gold minus year=2025 hash: 7ae6e546374b695fbe869f804663b514d0d950c307b460882d6584b4180a1ab0
```
Explained: the DIFFERS comes entirely from the added `year=2025` partition. Without it, current gold hashes to the v1 baseline and to `topic-status.yaml`'s `approved_gold_sha256`.

## Cross-Era Consistency

- **Regression, 2015-2024 vs the pre-refresh snapshot.** Checked one year partition at a time (`regression.py`). Every one of the 27 files (`schools` / `districts` / `states` × 9 years) has equal row counts, equal schema, `frame_equal=True` after a key sort, and **identical file bytes** (sha256 prefixes match; e.g. `year=2024/schools.parquet` `aed4244a9dcf` = `aed4244a9dcf`). The current files were rewritten at 2026-10-24 22:49 and are still byte-identical, so the `_transform_era` refactor and prose edits changed no earlier value. Output line: `ALL 2015-2024 PARTITIONS IDENTICAL`.
- **Overlap years:** none. Era 2 now spans 2024 and 2025 (`files_processed`: both `era_2_2024_2025`, both with `#ASSMT_CD` first). Era detection is by signature, not year.
- **2024→2025 continuity (state `all` rows):**
  - `num_tested` sum: 521,074 → 516,501 (0.99×).
  - `num_proficient_learner` sum: 158,927 → 154,064 (0.97×).
  - Weighted prof-or-above per course: ACC 0.441 → 0.451, American Lit 0.419 → 0.406, Biology 0.449 → 0.443, US History 0.388 → 0.387.
  - The unweighted row mean of prof-or-above rises 0.352 → 0.393 only because 2024's small, low-scoring `algebra_i` (2,347 tested, 0.064) and `coordinate_algebra` (346 tested, 0.055) retake rows drop out.
  - No >10× jump. No 1.5-2× shift that reverts.
- **3c cross-year NULL sweep:** no `FLAG` or `INVESTIGATE` line printed, so Risk 2 is ruled out. 2025 null rates: counts 52.0% / 71.6% / 74.0% / 75.8% / 87.2%; all six shares 0.0%, same pattern as 2024.
- **Curriculum timeline:** 2025 has only `algebra_concepts_and_connections` (38,287 bronze rows), `american_literature_and_composition` (29,089), `biology` (33,484) and `us_history` (28,970), as in the bronze doc. `algebra_i` / `coordinate_algebra` are absent from the 2025 bronze file itself (not dropped by the transform: 0 rows only in bronze), and the Georgia Insights sister's 2025 state rows carry the same 4 courses.
- **Grade padding:** 2025 grades are all zero-padded, mapping to `07` 1,138 / `08` 8,060 / `09` 25,401 / `10` 34,174 / `11` 34,245 / `12` 26,812 rows, exactly the doc's counts.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` unchanged in the refactor; only `#ASSMT_CD` (constant, asserted) and the two name columns are dropped. |
| Era routing correctness | PASS | Signature-based; label renamed `era_2_2024_2025` (cosmetic); 2025 routed to Era 2 with `#ASSMT_CD == ["EOC_by_GRADE"]` asserted. |
| Filter logic logged + justified | PASS | No row filters (`total_filtered` 0). |
| Normalization map completeness | PASS | 23 / 9 / 11 entries cover every documented bronze value; `UNKNOWN` resolves through the existing shared alias; `unmapped_count` 0. |
| `strict=False` casts | PASS | Only on metric columns; 2025 scan found no non-numeric token besides `TFS` (counts) and none in shares, so nothing is silently nulled. |
| Dedup keys + tie-break | N/A / PASS | No duplicate keys (2025 join is 1:1); the collision guard runs first. |
| Year extraction | PASS | Filename 2025 = LSY `2024-25` ending year (hard stop otherwise). |
| Refactor equivalence | PASS | 2015-2024 output byte-identical to the snapshot; 2025 equals the independent rebuild. |
| `_cap_or_above` clamp (5b) | LOW (carried forward) | 708 + 31 cells capped in 2025; not counted in the manifest. See Notes. |

## Notes

- **Preconditions.** Transform mtime 2026-10-25T02:48:36Z < manifest `generated_at` 02:49:21Z; `_validation.json` 02:56:11Z ≥ manifest; `passed: true`; `read_loss` absent (0 events). Result: **FRESH**. `scripts/check_bronze_freshness.py`: `PASS: all 10 bronze file checksums match; no unanalyzed files`.
- **Risk hypotheses:**
  1. Asian/PI: PASS, split convention. The 2025 state race buckets include `pacific_islander`, and no `asian_pacific_islander` appears anywhere.
  2. Column rename: PASS (3c sweep clean).
  3. Sentinel year: N/A.
  4. Derived aggregates: N/A. Aggregates come from bronze; the feasibility screen is clean.
  5. Dedup: N/A.
  6. Mutual exclusivity: PASS. `race_unknown` is the race residual, not a rollup, and no combined bucket coexists with its splits.
  7. Semantic mapping: PASS (all 43 entries, including `UNKNOWN` → `race_unknown`).
- **Open judgment calls from the 2026-09-03 review, unchanged by this refresh** (still open in the code; not re-raised here because the refresh neither causes nor worsens them):
  1. Fully suppressed cells whose published shares sum well below 1.0 serve a headline value of 0.0. 2024 still has rows summing to 0.0. In 2025 there are 5 such `num_tested`-NULL rows, summing to 0.5-0.75 and all `foster_care` (e.g. line 76209 `"684","Jones County","ALL","ALL","10","Foster Care","American Literature and Composition","TFS",×5,"0","50","0","0"` → prof-or-above 0.0). The bronze doc reports the same minimum of 50.0.
  2. `_cap_or_above` changes are not recorded in the manifest, and its 0.005 tolerance is wider than the maximum rounding overshoot of 0.0015 (2025: 708 / 31 cells, max raw 1.001).
  3. Served-prose precision: `num_tested` null_meaning "~7-8% of rows in 2015-2019" (actual 6.4-7.2%), and the schema-level `zero_is_real: true` / "NULL (not zero)" wording sits beside the three published-zero year/column pairs.
- **Cosmetic, not served:**
  - The transform docstring gives the 2024 share-sum minimum as 0.068 (the minimum among rows with a reported `num_tested`) but 2025's as 0.50 (overall; 0.942 among reported rows). The overall 2024 minimum is 0.0. Docstring and `notes` only; `write_data_dictionary` ignores `notes`.
  - The `num_tested` / `num_*` null_meanings say "Suppressed by GOSA" for every year, including the GOEWS-published 2025 file. This is a naming nit, not a contradiction.
- **Environment:** `scripts/check_contracts.py` was not run. The installed datacontract-cli is too old for apiVersion v3.2.0, which affects every contract, not just this topic.
- **Scratch scripts** (all read-only; bronze read with `python -I`) live in `<scratchpad>/eocg/review/`: `unknown_check.py`, `recon_year.py`, `regression.py`, `feasibility.py`, `gold_checks.py`.
- Reviewer checks only. No files other than this report were created or modified in the repository.
