# Data Review: georgia_student_growth_model_end_of_course

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold faithfully reproduces bronze across all six reporting years (2015-2019, 2023) and all
three sheet layouts: 28/28 value-level traces MATCH (the global min and max of every one of
the 10 metrics, one ordinary entity per era, and all five suppression marker types), row
counts tie out exactly (23,861 bronze = 23,861 gold, expansion factor 1.0 in every year),
the aggregate feasibility screen is clean, and all 98 subject recodes are semantically
correct. One Required Fix (MEDIUM): the 2016 `9999`-sentinel mask is documented on only 2 of
the 5 masked columns' contract descriptions. v1 parity: DIFFERS — fully explained by the
canonical §16 column renames (`num_received_sgp`→`num_sgp_received`,
`pct_received_sgp`→`sgp_received_rate`, `pct_typical_or_high_growth`→
`pct_sgp_typical_or_high_growth`); v1's gold-data-structure.md reports the same 23,861 total
rows and identical per-metric non-null/null/min/max stats as the current manifest.
Freshness: STALE (mtime-only false positive from the 2026-07-18 bulk git refresh; override
conditions verified — see Notes).

## Manifest Verification

Categorical map summary (from `_transform_manifest.json` → `categorical_mappings`):

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| subject | 98 | 98 | 0 | PASS |

2a Completeness — PASS. Every distinct bronze value documented in
`bronze-data-structure.md` appears in `bronze_values_seen`: the 10 sheet-name stems
(9LIT, AMLIT, CAL, AGE, ALG, GEO, BIO, PHY, USH, ECO — each × the year/level combinations
the structure doc's sheet tables list), the 2015 State `Subject` column values (incl. the
short form "Economics"), the 2016-2019 combined-State `Subject` values (incl. the long form
"Economics/Business/Free Enterprise"), and the 2023 `<Level> - <Subject>` sheet names plus
the `Content Area` values ("Algebra I", "Coordinate Algebra"). No documented value is
missing from the ledger.

2b Correctness — PASS (100% of entries reviewed). Every entry is meaningfully right:

| bronze → gold | correct? |
|---|---|
| `EOC_9LIT_{2015..2019}_{School,State,System}` (17 ledger keys) → `9th_grade_literature_and_composition` | yes — 9LIT = Ninth Grade Literature (structure doc stem table) |
| `EOC_AMLIT_{2015..2019}_{School,State,System}` (17 keys) → `american_literature_and_composition` | yes |
| `EOC_CAL_{2015..2019}_{School,State,System}` (17 keys) → `coordinate_algebra` | yes — CAL = Coordinate ALgebra |
| `EOC_AGE_{2015..2019}_{School,State,System}` (17 keys) → `analytic_geometry` | yes — AGE = Analytic GEometry |
| `EOC_ALG_{2016..2019}_{School,System}` (8 keys) → `algebra_i` | yes — ALG first appears 2016 |
| `EOC_GEO_{2016..2019}_{School,System}` (8 keys) → `geometry` | yes — GEO first appears 2016 |
| `EOC_BIO_{2015,2016}_{School,State/System}` (5 keys) → `biology` | yes — BIO only 2015-2016 |
| `EOC_PHY_{2015,2016}_{School,State/System}` (5 keys) → `physical_science` | yes — PHY only 2015-2016 |
| `EOC_USH_{2015,2016}_{School,State/System}` (5 keys) → `us_history` | yes — USH only 2015-2016 |
| `EOC_ECO_{2015,2016}_{School,State/System}` (5 keys) → `economics_business_free_enterprise` | yes — 2015 short "Economics" = 2016 long form per structure doc ETL consideration 15 |
| "Algebra I" → `algebra_i` | yes |
| "American Literature & Composition" → `american_literature_and_composition` | yes |
| "Analytic Geometry" → `analytic_geometry` | yes |
| "Biology" → `biology` | yes |
| "Coordinate Algebra" → `coordinate_algebra` | yes |
| "Economics" → `economics_business_free_enterprise` | yes — same course, canonical long form |
| "Economics/Business/Free Enterprise" → `economics_business_free_enterprise` | yes |
| "Geometry" → `geometry` | yes |
| "Ninth Grade Literature & Composition" → `9th_grade_literature_and_composition` | yes |
| "Physical Science" → `physical_science` | yes |
| "United States History" → `us_history` | yes |
| "School - Algebra I" / "State - Algebra I" / "System - Algebra I" → `algebra_i` | yes — 2023 level-label sheet names |
| "School - Coordinate Algebra" / "State - Coordinate Algebra" / "System - Coordinate Algebra" → `coordinate_algebra` | yes |

Curriculum-era courses are correctly kept distinct (`coordinate_algebra` vs `algebra_i`,
`analytic_geometry` vs `geometry`) per §16. The transform also raises on unmapped stems and
labels, so nothing can silently fall through.

2c Contract cross-check — PASS. `gold_values_produced` (10 values) equals the contract's
`subject` enum exactly, and gold parquet contains precisely those 10 distinct values
(executed: `sorted(df['subject'].unique())`).

2d Unmapped — PASS. `unmapped_count: 0`, `unmapped_values: []`.

2e Asian/Pacific-Islander conflation (Risk 1) — N/A. The topic has no `demographic` column
(structure doc: "no demographic breakdowns — every row is 'All Students'"; validator's
demographics check: "No demographic column (skipped)"), so no race recoding exists.

2f Demographic mutual exclusivity (Risk 6) — N/A (no demographic column; no rollup/split
pairs exist in any categorical).

Row-count reconciliation (manifest `row_counts` vs gold parquet):

| year | bronze | filtered | gold | expansion | assessment |
|------|--------|----------|------|-----------|------------|
| 2015 | 5,797 | 0 | 5,797 | 1.0 | OK (8+1,506+4,283 per-file) |
| 2016 | 6,507 | 0 | 6,507 | 1.0 | OK (10+1,692+4,805) |
| 2017 | 3,586 | 0 | 3,586 | 1.0 | OK (6+895+2,685) |
| 2018 | 3,337 | 0 | 3,337 | 1.0 | OK (6+819+2,512) |
| 2019 | 3,540 | 0 | 3,540 | 1.0 | OK (6+863+2,671) |
| 2023 | 1,094 | 0 | 1,094 | 1.0 | OK (2+211+881) |
| total | 23,861 | 0 | 23,861 | 1.0 | parquet row count executed: 23,861 == `total_gold` |

Independent recomputation of per-file bronze rows (header=1, marker nulling, all-blank-row
drop) matched the manifest for all six spot-checked files:
`SGP_EOC_Aggs_School_Level_2023.xlsx` 881/881, `GSGM_EOC_2015_School.xls` 4,283/4,283,
`GSGM_EOC_2017_School_Level.xlsx` 2,685/2,685, `GSGM_EOC_2019_System_Level.xlsx` 863/863,
`GSGM_EOC_2016_State_Level.xls` 10/10, `SGP_EOC_Aggs_State_Level_2023.xlsx` 2/2. The 2023
files' blank spacer row (quoted from a raw read of `State - Algebra I`: a first row of all
empty strings) and the `EOC_AGE_2019_System` orphan row (raw row 182: lone `TFS` in
`% Received SGP`, no geography — quoted from bronze) are correctly dropped before bronze
counts are recorded, which is why expansion is exactly 1.0. All six expected years per the
structure doc are present; no 2020-2022 partitions exist (COVID gap, documented).

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| (filename year) | `year` | MAPPED — filename-only, sheet-name year asserted equal |
| `Key` (2015-2017 school) | `district_code` + `school_code` | MAPPED — corrected 3+4 split (`zfill(7)` → `slice(0,3)`/`slice(3,4)`); trace below |
| `System Code` | `district_code` | MAPPED — zfill(3), 7-digit charters preserved |
| `School Code` (2018+) | `school_code` | MAPPED — zfill(4) covers unpadded 2018 ints |
| sheet stem / `Subject` / `Content Area` | `subject` | MAPPED — see §2b |
| `State` (2015-2017 state) | — | CORRECTLY EXCLUDED — constant "Georgia" (verified in 2015 State trace below) |
| `System Name` / `School Name` | — | CORRECTLY EXCLUDED — dimension attributes (districts/schools dims) |
| `N Tested` / `Number Tested` | `num_tested` | MAPPED |
| `N Received SGP` / `Number Received SGP` | `num_sgp_received` | MAPPED — canonical name per `src/utils/vocabulary.py:44-47` (supersedes the structure doc's `n_received_sgp` suggestion) |
| `% Received SGP` | `sgp_received_rate` | MAPPED — canonical `..._rate` suffix per §16 (supersedes the doc's `pct_received_sgp`) |
| `Median SGP` / `SGP Median` | `sgp_median` | MAPPED — natural 1-99 scale kept (not /100) |
| `% Proficient Learner and above/Above` | `pct_proficient_learner_or_above` | MAPPED |
| `% Developing Learner and above/Above` | `pct_developing_learner_or_above` | MAPPED |
| `% Typical or High Growth` | `pct_sgp_typical_or_high_growth` | MAPPED — kept separate from 2023 `pct_sgp_typical_growth` (correct: ≥35 vs 35-65) |
| `% SGP Low/Typical/High Growth` (2023) | `pct_sgp_low_growth` / `pct_sgp_typical_growth` / `pct_sgp_high_growth` | MAPPED |
| `RESA` (2023) | — | CORRECTLY EXCLUDED — district attribute, not a fact metric |
| (title row 0) | — | CORRECTLY EXCLUDED — skipped via `header=1` |

Every gold column traces back to bronze (no fabrication); `detail_level` is correctly dropped
at export (implicit in the per-detail parquet filenames). Rename-map review: `_HEADER_MAP`
covers every header the structure doc documents, including the newline-embedded variants
(verified live: `Median \nSGP`, `% \nProficient Learner and above`, `%\n Typical or High
Growth` in `GSGM_EOC_2018_State_Level.xlsx`, `Number\nReceived SGP` + `RESA ` in the 2023
Coordinate Algebra sheet) and the 2019 `and Above` capitalization — all collapse to covered
keys via `_canonical_header`. Unknown headers raise instead of silently dropping.

Contract prose fidelity — no contradictions found. Checked against the structure doc and
live bronze: year range and the 2020-2022 gap; the era metric split (2015-2019
typical-or-high vs 2023 three-band); 0-100→0-1 rescaling; subject coverage by year
(8 → 10 → 6 → 2); `num_tested` "Never suppressed where published" (bronze counts are always
numeric); `num_sgp_received` "Suppressed (NULL) for small cohorts in the 2019 files only"
(verified: count-column TFS exists only in 2019 — 464 school + 112 system = 576 cells,
matching the manifest's 2019 `num_sgp_received` null_count of 576 exactly); the district_code
description of the 782/783 promotion (verified below).

## Value-Level Spot Checks

Extreme-row traces first (global min and max of every metric), then ordinary per-era rows,
then suppression traces. Bronze values quoted verbatim from `header=1, dtype=str` reads.

Extremes — all MATCH:

| metric | gold extreme | bronze evidence (file/sheet/row) | verdict |
|---|---|---|---|
| `num_tested` MAX | 2015 state coordinate_algebra = 149583 | `GSGM_EOC_2015_State.xls`/`EOC_CAL_2015_State`: `N Tested='149583'` | MATCH |
| `num_tested` MIN | 2015 607/0198 coordinate_algebra = 1 | `EOC_CAL_2015_School` Key `6070198` (Barrow/Westside Middle): `N Tested='1'` | MATCH |
| `num_sgp_received` MAX | 2015 state coordinate_algebra = 134577 | same state sheet: `N Received SGP='134577'` | MATCH |
| `num_sgp_received` MIN | 2015 607/0198 = 1 | same row: `N Received SGP='1'` | MATCH |
| `sgp_received_rate` MIN | 2015 district 664 biology = 0.03 | `EOC_BIO_2015_System` System Code `664` (Gordon): `% Received SGP='3'` (16/459=3.5%) | MATCH |
| `sgp_received_rate` MAX (1.0 ×1441) | 2015 district 604 biology = 1.0 | same sheet, System Code `604` (Baker): `% Received SGP='100'` | MATCH |
| `sgp_median` MIN | 2015 667/1010 analytic_geometry = 1.0 | `EOC_AGE_2015_School` Key `6671010` (Gwinnett/Bay Creek MS): `Median SGP='1'` | MATCH |
| `sgp_median` MAX | 2015 721/4562 physical_science = 97.0 | `EOC_PHY_2015_School` Key `7214562` (Richmond/Davidson Magnet): `Median SGP='97'` | MATCH |
| `pct_proficient_learner_or_above` MIN (0.0 ×281) | 2016 district 608 coordinate_algebra = 0.0 | `EOC_CAL_2016_System` System Code `608` (Bartow): `% Proficient Learner and above='0'` | MATCH (real zero) |
| `pct_proficient_learner_or_above` MAX (1.0 ×444) | 2015 608/0301 coordinate_algebra = 1.0 | `EOC_CAL_2015_School` Key `6080301` (Adairsville MS): `% Proficient…='100'` | MATCH |
| `pct_developing_learner_or_above` MIN (0.0 ×22) | 2016 629/0104 physical_science = 0.0 | `EOC_PHY_2016_School` Key `6290104` (Clarke/Classic City HS): `% Developing…='0'` | MATCH |
| `pct_developing_learner_or_above` MAX (1.0 ×1722) | 2015 605/0100 coordinate_algebra = 1.0 | `EOC_CAL_2015_School` Key `6050100` (Baldwin/Oak Hill MS): `% Developing…='100'` | MATCH |
| `pct_sgp_typical_or_high_growth` MIN (0.0 ×3) | 2016 627/0111 american_literature = 0.0 | `EOC_AMLIT_2016_School` Key `6270111` (Chattooga Academy): `% Typical or High Growth='0'` | MATCH |
| `pct_sgp_typical_or_high_growth` MAX (1.0 ×31) | 2015 district 604 9th_grade_lit = 1.0 | `EOC_9LIT_2015_System` System Code `604`: `% Typical or High Growth='100'` | MATCH |
| `pct_sgp_low_growth` MIN | 2023 628/0297 algebra_i = 0.03636 | `School - Algebra I` 628/0297 (Cherokee/Woodstock MS): `% SGP Low Growth='3.6363636363636362'` | MATCH |
| `pct_sgp_low_growth` MAX | 2023 721/0394 algebra_i = 0.95 | same sheet 721/0394 (Richmond/Belair K-8): `% SGP Low Growth='95'` | MATCH |
| `pct_sgp_typical_growth` MIN | 2023 706/2067 algebra_i = 0.0 | same sheet 706/2067 (Muscogee/Rothschild Leadership): `% SGP Typical Growth='0'` | MATCH |
| `pct_sgp_typical_growth` MAX | 2023 683/0201 algebra_i = 0.6667 | same sheet 683/0201 (Johnson County HS): `% SGP Typical Growth='66.66666666666667'` | MATCH |
| `pct_sgp_high_growth` MIN (0.0 ×18) | 2023 622/0102 algebra_i = 0.0 | same sheet 622/0102 (Carroll/Temple MS): `% SGP High Growth='0'` | MATCH |
| `pct_sgp_high_growth` MAX | 2023 631/0215 algebra_i = 0.76923 | same sheet 631/0215 (Clayton/Stilwell): `% SGP High Growth='76.92307692307692'`; also carries 2023's max `SGP Median='91'` | MATCH |

Ordinary traces (one entity per era, all columns) — all MATCH:

- Era 1 (2017): `EOC_9LIT_2017_School` Key `6090291` (Ben Hill/Fitzgerald HS) bronze
  `244 / 232 / 95 / 36 / 33 / 69 / 52` → gold `num_tested=244, num_sgp_received=232,
  sgp_received_rate=0.95, sgp_median=36.0, pct_proficient=0.33, pct_developing=0.69,
  pct_sgp_typical_or_high_growth=0.52`. MATCH.
- Era 2 (2019): `EOC_9LIT_2019_School` 622/3050 (Carroll/Bowdon HS) bronze
  `92 / 86 / 93.478261 / 40.5 / 73.255814 / 93.023256 / 59.302326` → gold `92 / 86 /
  0.934783 / 40.5 / 0.732558 / 0.930233 / 0.593023`. MATCH (float era, ÷100 correct).
- Era 3 (2023): `School - Algebra I` 655/0193 (Fannin County MS) bronze
  `Number Received SGP='27', SGP Median='28', Low='51.851851851851855',
  Typical='33.333333333333336', High='14.814814814814815'` → gold `27 / 28.0 / 0.518519 /
  0.333333 / 0.148148`. MATCH.
- Combined-state layout (2018): `EOC_2018_State` row "Algebra I" bronze
  `124686 / 113577 / 91 / 50 / 38 / 72 / 66` (headers carry embedded `\n`: `Median \nSGP`)
  → gold 2018 state algebra_i `124686 / 113577 / 0.91 / 50.0 / 0.38 / 0.72 / 0.66`. MATCH.
- 2023 state (level_label): `State - Algebra I` bronze `112408 / 49 / 35.35513486584585 /
  31.326951818375917 / 33.317913315778235` → gold `num_sgp_received=112408, sgp_median=49.0,
  bands 0.353551/0.313270/0.333179`. MATCH.
- Charter promotion (2015): `EOC_9LIT_2015_School` Key `7820108` (State Charter Schools-
  Mountain Education Charter HS) bronze `86 / 28 / 33 / 59.5 / 21 / 82 / 71` → gold keyed
  `district_code='7820108', school_code='0108'` with `86 / 28 / 0.33 / 59.5 / 0.21 / 0.82 /
  0.71`. MATCH. Zero bare 782/783 school-level rows remain in 2015-2017 gold; promoted
  7-digit-campus school rows by year = 69/78/44, exactly the manifest `reclassified` counts.

4c Sentinel year-attribution (Risk 3) — N/A. No year column exists in the data; year comes
only from the filename (`re.search(r"20\d{2}", filename)`), and stem-layout sheet names embed
the same year, which is asserted equal to the filename year (raise on mismatch). Grep of
transform.py for year literals found only docstring/comment text and the two regexes.

4d Aggregate-row reconciliation (Risk 4) — PASS (aggregates come from bronze; feasibility
screen run instead). State vs sum of district `num_sgp_received` per (year, subject): ratio
1.000000 for every 2015-2018 and 2023 pair; 2019 pairs 0.9977-0.9998 — explained by the 112
system-level TFS suppressions in the 2019 count column. District vs schools: 0 districts
with `num_sgp_received < max school count`; `school_sum/district` ratio median = 1.0 (the
4 zero-ratio cells are 2019 district 731/891 rows whose school counts are all TFS-suppressed);
20 district rows with no school rows are exactly the 799-prefix state-school codes
(7991893/7991894/7991895, 2016). 205 district `sgp_median` values fall outside the
[min, max] of their schools' medians — ALL 205 have partial school coverage (suppressed
school medians and/or school_sum < district count), under which a pooled-cohort median can
legitimately leave the school-median range; 0 unexplained. (A pooled median is bounded by
group medians only when group coverage is complete.)

4e Dedup tie-break (Risk 5) — N/A. `files_processed` shows each (year, detail_level) slice
fed by exactly one bronze file; no year is covered by two eras. Dedup is defensive only,
with `assert_no_natural_key_collisions` running first (validator `grain_uniqueness` passed).

4f Suppression semantics — PASS. One trace per marker type, each landing as gold NULL with
counts intact:

| marker | bronze evidence | gold | verdict |
|---|---|---|---|
| `----` (2015-2016) | `EOC_CAL_2015_School` Key `6070198`: all five rate/median cells `'----'`, counts `1/1` | 2015 607/0198 CAL: 5 metric NULLs, `num_tested=1, num_sgp_received=1` | MATCH |
| `----` (2017 residue) | `EOC_GEO_2017_School` Key `7050108` (Murray/Pleasant Valley): `% Proficient='----'` | 2017 705/0108 GEO: `pct_proficient=NULL`, rest intact (`106/83/0.78/42.0/0.25/0.52`) | MATCH |
| `TFS` (2017) | `EOC_9LIT_2017_School` Key `6690105` (Hall/Lanier Career Academy): 5 cells `'TFS'`, counts `19/9` | 2017 669/0105 9LIT: 5 NULLs, counts 19/9 | MATCH |
| `TFS` in count column (2019) | raw scan: school 464 + system 112 = 576 cells in `N/Number Received SGP` | manifest 2019 `num_sgp_received` null_count = 576 | MATCH (exact) |
| `NULL` literal (2017 school) | raw scan: 33 literals (31 `% Proficient`, 1 `% Developing`, 1 `% Typical or High`); e.g. Key `6340195` (Coffee County HS) `% Proficient='NULL'` | 2017 634/0195 9LIT: `pct_proficient=NULL`, rest intact (`32/24/0.75/41.5/0.25/0.54`) | MATCH (counts exactly as documented) |
| `--` (2023) | `School - Algebra I` 625/0125 (Savannah-Chatham/Tybee Island Maritime): `SGP Median='--'`, bands `'--'`, `Number Received SGP='10'` | 2023 625/0125 ALG: 4 NULLs, `num_sgp_received=10` | MATCH |
| `9999` sentinel (2016 PHY System) | 11 rows × 5 metric columns (e.g. System Code `630` Clay: counts `9/8`, five `'9999'`; `7991894` GA Academy for the Blind: counts `8/5`, five `'9999'`) | 2016 630 PHY and 7991894 PHY: counts intact, 5 metric NULLs each | MATCH |

Full 18-file scan for `9999`: exactly 55 cells, all in `EOC_PHY_2016_System`, none in count
columns — the transform's sweep scope and the manifest's masked counts (5 columns × 11) are
exactly right.

## Validation Cross-Read

- `_validation.json`: `"passed": true`, 20 pass / 0 fail / 1 warning. The one warning
  (`null_rate_spikes`: 2023 100% NULL on `num_tested`, `sgp_received_rate`,
  `pct_proficient_learner_or_above`, `pct_developing_learner_or_above`,
  `pct_sgp_typical_or_high_growth`) is a genuine bronze coverage gap, verified directly:
  2023 sheets carry only `Number Received SGP`, `SGP Median`, and the three band shares
  (State 6 cols / System 8 / School 10) — the legacy five metrics are not reported in the
  Full-Year 2022-2023 files. Not a rename bug (Risk 2 ruled out with bronze evidence).
- Required checks all pass: `contract_parquet_schema` (18 files), `grain_uniqueness`
  (`['year','district_code','school_code','subject']`), `contract_quality_sql` (17 checks),
  `foreign_keys` (district_code: 210 keys resolve; school_code: 1,049 keys resolve).
- Contract `schema_hash`: `b61cbc13276d29f15eb1165e51a0bae4fe514b4bb6dd4989f5be02a6433e4db1`.
- §4b masking audit: `_null_9999_sentinel` is recorded in `masked_values` (5 columns × 11,
  reason + years [2016]) — counts verified against bronze (55 cells, quoted above). Range
  guards present (`sgp_median` [1,99]; proportions [0,1]) so a leaked sentinel could not
  pass validation. Documentation: present on `sgp_median` and
  `pct_proficient_learner_or_above` descriptions; MISSING on the other three masked columns
  (`sgp_received_rate`, `pct_developing_learner_or_above`,
  `pct_sgp_typical_or_high_growth`) → Fix 1. `_null_residual_markers` never fires (0
  whitespace-wrapped markers exist in any bronze file — executed scan), purely defensive.
- §15b coverage judgment: the 17 authored checks cover the topic's real invariants
  (subset `num_sgp_received ≤ num_tested`, rate-matches-counts ±0.02, nested
  proficient ≤ developing, bands sum to 1.0, era growth-metric mutual exclusivity). The one
  candidate that is not authorable (`pct_sgp_typical_or_high_growth == pct_sgp_typical_growth
  + pct_sgp_high_growth` — the families never co-occur on a row) is documented in the
  transform docstring and replaced by the mutual-exclusivity check. A
  `num_sgp_received == 0 ⇒ sgp_median IS NULL` check would be vacuous (min is 1). No missing
  obvious invariant.
- v1 parity (executed): `v1: 9deafb8c2a9753925c75c38adce94dc45b2f59ec958ecd8988de3cd15ef0a9de`
  / `now: 8336c5bfc30f34d6d83c3b570ec3ddd06937671fd35d0426ce59503080b57d63` → DIFFERS.
  Explained: v1's transform used the pre-canonical column names (`num_received_sgp`,
  `pct_received_sgp`, `pct_typical_or_high_growth` — quoted from
  `git show v1-pipeline:.../transform.py`); v2 renames them per `src/utils/vocabulary.py`
  §16 (`num_sgp_received`, `sgp_received_rate`, `pct_sgp_typical_or_high_growth`). Same Key
  parse (`slice(0,3)`/`slice(3,4)`), same charter promotion, same 9999 handling in both.
  v1 gold-data-structure.md: "Total rows: 23,861" and per-metric stats (`num_tested`
  non-null 22,767/null 1,094; `num_received_sgp` non-null 23,285/null 576;
  `pct_typical_or_high_growth` non-null 20,001; band columns 964 non-null; min/max
  1/149,583, 1/134,577, 0.04/0.95, 0/0.67, 0/0.77) are all identical to the current
  manifest — values unchanged, schema renamed. DIFFERS fully explained.

## Cross-Era Consistency

- Overlap years: none — each (year, detail_level) comes from exactly one file
  (`files_processed`), so no era-boundary dedup winner exists to check.
- Layout routing confirmed per file: 2015 State → `per_subject_stem`; 2016-2019 State →
  `state_combined`; 2023 → `level_label`; all System/School 2015-2019 → `per_subject_stem`
  (manifest era column), matching the structure doc's sheet tables.
- Year-over-year state-level continuity (all 38 state rows printed): no >10x jumps; no
  single-year 1.5-2x shift that reverts. The two large composition moves are the documented
  Georgia math-course transition and are internally consistent: coordinate_algebra
  149,583 (2015) → 33,401 (2016) while algebra_i appears at 109,378 (CAL+ALG sums: 149,583
  vs 142,779); analytic_geometry 102,605 (2016) → 28,912 (2017) while geometry rises
  39,321 → 105,557. Sustained shifts, not the cumulative-publication signature. The
  2019→2023 gap is the documented COVID reporting hiatus (no 2020-2022 files exist).
- Cross-year NULL sweep (executed per skill): flags exactly the two era metric families —
  the five legacy metrics NULL only in 2023, the three SGP band columns NULL only in
  2015-2019. Both are genuine bronze coverage gaps (see Validation Cross-Read), and the
  contract's `era_growth_metrics_mutually_exclusive` check enforces the boundary. No
  INVESTIGATE (100% NULL in every year) columns.
- Subject coverage by year (executed on gold, key-metric-non-null rows) matches the
  contract's `value_coverage` block exactly (e.g. 9th_grade_lit 2015-2019/3,562 rows;
  algebra_i 2016-2023/4,017; biology 2015-2016/1,271; coordinate_algebra 2015-2023/1,796).

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | `_rename_and_drop` raises on any header not in `_HEADER_MAP`; drops are explicit (`_drop_state` constant, `_drop_name` dimension attributes, `_drop_resa` justified district attribute) |
| Era routing correctness | PASS | Layout detected structurally from sheet-name shapes (no hardcoded years); stem sheets assert embedded year + level against the filename (raise on mismatch); verified per-file layout assignments in the manifest |
| Filter logic logged+justified | PASS | Blank-spacer-row drop logged; NULL-subject filter defensive + logged if it fires; both verified against real bronze oddities (2023 spacer row, EOC_AGE_2019_System orphan TFS row — quoted above) |
| Normalization map completeness vs structure doc | PASS | All 10 stems + 11 Subject/Content-Area labels + 6 level-label names covered; unmapped stems/labels raise; `apply_subject_normalization` §10a backstop applied |
| `strict=False` casts | LOW (accepted) | Non-numeric residue would silently NULL, but mitigations verified: reads are `dtype=str` with era-complete `na_values`, the residual-marker sweep runs pre-cast, authoring-time full-file scans documented all non-numeric values, and my independent scans reproduced every documented count exactly (33 NULL literals, 15 `----` in 2017, 576 count-TFS in 2019, 55 `9999` cells) |
| Dedup keys + tie-break | PASS | Guard-first (`assert_no_natural_key_collisions` before `deduplicate_by_detail_level`); single-file slices make dedup defensive; `grain_uniqueness` passes |
| Year extraction | PASS | Filename-only (`20\d{2}`), sheet-name year asserted equal; no in-data year strings exist to mis-attribute |
| 9999-mask documentation on served column descriptions | MEDIUM | Recorded in the manifest and documented on 2 of 5 masked columns; missing on `sgp_received_rate`, `pct_developing_learner_or_above`, `pct_sgp_typical_or_high_growth` → Fix 1 |

## Required Fixes

### Fix 1: 9999-sentinel mask undocumented on 3 of the 5 masked columns' contract descriptions
- **Severity**: MEDIUM
- **Issue**: The §4b mask of the undocumented `9999` suppression sentinel (11 rows × 5 metric
  columns in `EOC_PHY_2016_System`, 2016) is recorded in the manifest and documented in the
  contract descriptions of `sgp_median` and `pct_proficient_learner_or_above`, but the served
  descriptions of the other three masked columns — `sgp_received_rate`,
  `pct_developing_learner_or_above`, and `pct_sgp_typical_or_high_growth` — never mention it.
  Per the review standard (Step 5b: every mask must be documented in the column's contract
  description), a consumer of those columns (REST schema endpoint, MCP `describe_dataset`,
  Data Talk) sees 11 unexplained NULLs in 2016 physical-science system rows.
- **Evidence**: manifest `masked_values` lists all five columns with count 11, years [2016]
  (verified: exactly 55 `9999` cells exist in bronze, all in `EOC_PHY_2016_System`, e.g.
  System Code `630` Clay County row: `N Tested='9'`, `N Received SGP='8'`, then
  `% Received SGP='9999'`, `Median SGP='9999'`, `% Proficient Learner and above='9999'`,
  `% Developing Learner and above='9999'`, `% Typical or High Growth='9999'`). Contract:
  `sgp_median` description says "The 2016 System Physical Science sheet stored an
  undocumented 9999 suppression sentinel in 11 rows — impossible on this scale, NULLed per
  §4b" and `pct_proficient_learner_or_above` cross-references it; the descriptions of
  `sgp_received_rate` ("Share of tested students who received an SGP … NULL in 2023 (not
  reported)."), `pct_developing_learner_or_above`, and `pct_sgp_typical_or_high_growth`
  contain no 9999 mention. Gold confirms the mask landed in all five columns (2016 district
  630 PHY: counts 9/8 intact, all five rate/median columns NULL).
- **Location**: `main()` → `write_data_dictionary(columns=[...])` in
  `src/etl/education/georgiainsights/georgia_student_growth_model_end_of_course/transform.py`
  — the `description` strings for `sgp_received_rate`, `pct_developing_learner_or_above`,
  and `pct_sgp_typical_or_high_growth` (transform.py lines ~997-1071).
- **Suggested fix**: Append the existing cross-reference sentence ("The 9999 sentinel note on
  sgp_median also applies (11 NULLed values in 2016 Physical Science system rows).") to the
  `description` of `sgp_received_rate`, `pct_developing_learner_or_above`, and
  `pct_sgp_typical_or_high_growth`, then re-run the transform (re-emits gold + contract and
  re-validates).

## Notes

- Contract `schema_hash`: `b61cbc13276d29f15eb1165e51a0bae4fe514b4bb6dd4989f5be02a6433e4db1`
  (contract version 1.1.0).
- Validation summary: 20 pass / 0 fail / 1 warning (warning explained above — genuine 2023
  bronze coverage gap). `read_loss` events: 0. `reclassified` events: 69/78/44 (2015/2016/2017)
  charter SYSTEM→CAMPUS promotions — all verified above.
- Freshness verdict: **STALE (mtime-only false positive from the 2026-07-18 bulk git
  refresh; override conditions verified)**. The precondition script printed STALE solely
  because `transform.py` mtime (2026-07-18T17:12:06.892889+00:00 — the documented bulk
  working-tree refresh timestamp) > manifest `generated_at` (2026-07-17T01:12:52.100206+00:00).
  Override evidence: (a) `git status --porcelain -- src/etl/education/georgiainsights/georgia_student_growth_model_end_of_course/transform.py`
  is EMPTY — no uncommitted changes; (b) the code on disk produced the manifest —
  `git log -1 --format=%cI` = 2026-07-16T21:19:19-04:00 (2026-07-17T01:19:19Z, ~6.5 min after
  `generated_at`), and `git show aadf24f -- transform.py` is exactly a one-line
  `version="1.1.0"` addition (contract-emission metadata; commit message: "One-line version=
  minor bump … then re-ran all 43 transforms … gold parquet is byte-identical"), while the
  on-disk contract carries `version: 1.1.0` — only the post-edit code could have emitted it,
  so condition (b) holds in substance under the documented bump → re-run → commit sequence;
  (c) `_validation.json` has `"passed": true` and `timestamp`
  2026-07-17T01:12:52.203365+00:00 ≥ manifest `generated_at` 2026-07-17T01:12:52.100206+00:00.
- All findings were derived independently from the primary artifacts (transform.py,
  bronze-data-structure.md, the ODCS contract, `_transform_manifest.json`,
  `_validation.json`, the 18 bronze workbooks, and the gold parquet); no prior review report
  for this topic was read.
