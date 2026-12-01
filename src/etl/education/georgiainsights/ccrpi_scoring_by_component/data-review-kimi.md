# Data Review: ccrpi_scoring_by_component

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold faithfully reproduces bronze: all 12 files (2012-2019, 2022-2025) reconcile
row-for-row (37,279 bronze = 37,279 gold, 0 filtered), all 26 extreme-row traces
(global min/max of every metric) and all 8 ordinary/suppression traces match
bronze verbatim, including the 110.3 bonus-overshoot max, the `graduation_rate`
0-100→0-1 rescale, and every suppression marker (`NA`, `TFS`, `Too Few
Students`, 2013 blank cells). v1 parity **DIFFERS — fully explained**: the
current gold deliberately keeps the 9 `RTC` pseudo-district rows (3 per year,
2015-2017) that v1's `_drop_rtc_rows` removed; all 9 rows trace to bronze
(`SYSTEM ID == "RTC"`), and the delta is exactly +9 rows as documented in the
transform docstring. Two Required Fixes: one MEDIUM contract-prose inaccuracy
(the `readiness` description's "only score component published for every
cluster in 2022" claim is refuted by `content_mastery`'s all-cluster 2022
publication) and one LOW missing non-negativity invariant for the six
points-era metric columns.

Freshness gate: **STALE (mtime-only false positive from the 2026-07-18 bulk
git refresh; override conditions verified)** — details and quoted outputs in
Validation Cross-Read and Notes.

## Manifest Verification

### Categorical mappings

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| grade_cluster | 3 | E, H, M | 0 | PASS |

Full map review (2b, 100% coverage — the only recode in this topic):

| bronze → gold | correct? |
|---------------|----------|
| E → elementary | YES — GaDOE Grade Cluster `E` is the elementary-school band (structure doc §Summary: "Grade Cluster (Elementary, Middle, High)") |
| M → middle | YES — middle-school band |
| H → high | YES — high-school band; consistent with `graduation_rate` landing exclusively on `H` rows (verified in bronze, see 4f) |

- 2a Completeness: PASS — the structure doc documents only `E`/`M`/`H` in
  every era (2013: E 1,540/M 792/H 636; 2017: E 1,561/M 830/H 678; 2019:
  E 1,577/M 854/H 707; 2024: E 1,613/M 892/H 742). No documented value is
  absent from `bronze_values_seen`.
- 2c Contract cross-check: PASS — `gold_values_produced` =
  `[elementary, high, middle]` = contract `enum` (contract lines 174-177).
- 2d Unmapped: PASS — `unmapped_count: 0`.
- 2e Asian/PI conflation: **N/A** — no `demographic` column; the skill's
  script prints `SKIP: no demographic column`.
- 2f Mutual exclusivity: **N/A** — no demographic axis exists in this topic.

The 13 metric renames (3 per-era family maps) were also reviewed 100%
(Step 6): each is a verbatim 1:1 header mapping (`ACHIEVEMENT POINTS →
achievement_points`, …, `SINGLE SCORE → ccrpi_single_score`); the two
similarly-named columns `PROGRESS POINTS → progress_points` (points era) and
`PROGRESS → progress` (score era) are distinct and confirmed uncrossed by the
extreme traces (`progress_points` MAX = 40.0 in 2015 from `PROGRESS POINTS`;
`progress` MAX = 100.0 in 2018 from `PROGRESS`).

### Row-count reconciliation (3a/3b)

| year | bronze | gold (manifest) | gold (parquet) | filtered | expansion |
|------|--------|-----------------|----------------|----------|-----------|
| 2012 | 2,991 | 2,991 | 2,991 | 0 | 1.0 |
| 2013 | 2,968 | 2,968 | 2,968 | 0 | 1.0 |
| 2014 | 2,978 | 2,978 | 2,978 | 0 | 1.0 |
| 2015 | 3,060 | 3,060 | 3,060 | 0 | 1.0 |
| 2016 | 3,079 | 3,079 | 3,079 | 0 | 1.0 |
| 2017 | 3,069 | 3,069 | 3,069 | 0 | 1.0 |
| 2018 | 3,099 | 3,099 | 3,099 | 0 | 1.0 |
| 2019 | 3,138 | 3,138 | 3,138 | 0 | 1.0 |
| 2022 | 3,200 | 3,200 | 3,200 | 0 | 1.0 |
| 2023 | 3,212 | 3,212 | 3,212 | 0 | 1.0 |
| 2024 | 3,247 | 3,247 | 3,247 | 0 | 1.0 |
| 2025 | 3,238 | 3,238 | 3,238 | 0 | 1.0 |
| **total** | **37,279** | **37,279** | **37,279** | 0 | 1.0 |

Assessment: PASS. Every expected year per the structure doc is present
(2012-2019, 2022-2025; 2020-2021 absent by design — COVID pause, documented
in contract `year_gaps`). Per-level gold counts match the structure doc
including its Corrections-section RTC accounting (state/district/school):
2012 3/570/2,418; 2013 3/574/2,391; 2014 3/579/2,396; 2015 3/586/2,471
(586 = 583 + 3 RTC); 2016 3/592/2,484; 2017 3/594/2,472 (594 = 591 + 3 RTC);
2018 3/604/2,492; 2019 3/639/2,496; 2022 3/666/2,531; 2023 3/678/2,531;
2024 3/702/2,542; 2025 3/702/2,533. Exactly 3 state rows in every year —
the doc's "2017: 6 state rows" misreading (a polars Int64-inference artifact,
its Corrections #2) is correctly NOT reproduced in gold.

## Column Coverage

From the structure doc's Gold Schema Classification:

| bronze column | gold column | status |
|---------------|-------------|--------|
| SCHOOL YEAR / School Year | (derives `year`, Int32) | MAPPED — filename + in-file year cross-checked |
| SYSTEM ID / System ID / System Id | district_code | MAPPED |
| SYSTEM NAME / System Name | — (districts dim) | CORRECTLY EXCLUDED — dimension attribute |
| SCHOOL ID / School ID / School Id | school_code | MAPPED |
| SCHOOL NAME / School Name | — (schools dim) | CORRECTLY EXCLUDED — dimension attribute |
| Grade Configuration | — | CORRECTLY EXCLUDED — school attribute (grade-offering list), documented `not_in_gold` in contract notes |
| GRADE CLUSTER / Grade Cluster | grade_cluster | MAPPED |
| ACHIEVEMENT POINTS / Achievement Points | achievement_points | MAPPED |
| PROGRESS POINTS / Progress Points | progress_points | MAPPED |
| ACHIEVEMENT GAP POINTS / Achievement Gap Points | achievement_gap_points | MAPPED |
| ED/EL/SWD PERFORMANCE / ED/EL/SWD Performance | ed_el_swd_performance | MAPPED |
| ETB POINTS / ETB Points | etb_points | MAPPED |
| CHALLENGE POINTS / Challenge Points | challenge_points | MAPPED |
| Content Mastery / Content \nMastery | content_mastery | MAPPED |
| Progress | progress | MAPPED |
| Closing Gaps / Closing\nGaps | closing_gaps | MAPPED |
| Readiness | readiness | MAPPED |
| Graduation Rate | graduation_rate | MAPPED (÷100 to 0-1 proportion) |
| CCRPI SCORE / CCRPI Score / CCRPI\nScore | ccrpi_score | MAPPED |
| SINGLE SCORE / Single Score / Single \nScore | ccrpi_single_score | MAPPED — see note |

Note: the doc's classification proposes gold name `single_score`; the transform
ships `ccrpi_single_score`, aligning with `ccrpi_score` and the cross-topic
naming convention (the education CLAUDE.md references `ccrpi_single_score` as
the canonical column). A justified refinement of the analysis artifact, not a
data issue. Every gold column traces to bronze; no fabricated columns
(`detail_level` is dropped at export per domain convention).

Contract prose fidelity (contradictions-only audit): year range/gaps,
suppression scheme, scale conventions, per-column ranges, and every
`not_in_gold` claim were checked against the structure doc and literal bronze
reads. Two claims were stress-tested against literal cell reads:

- `closing_gaps` null_meaning ("literal `NA` markers — 196/228/207 cells in
  2023/2024/2025, zero blank cells — a 'blank cells' reading is a
  schema-inference artifact") — **CONFIRMED CORRECT** (`keep_default_na=False`
  reads: 2023 `NA`=196/blank=0, 2024 `NA`=228/blank=0, 2025 `NA`=207/blank=0;
  counts equal the manifest null_counts). The structure doc's own Era 4
  "Float64 with true nulls" framing is the artifact, not the contract.
- `readiness` description ("The only score component published for every
  cluster in 2022") — **REFUTED** (Required Fix 1): `content_mastery` is also
  published for all three clusters in 2022 (gold: E 1,568/1,605, M 821/872,
  H 655/723 non-null).

## Value-Level Spot Checks

### 4a Extreme-row traces (global min and max of every metric — 26/26 MATCH)

Bronze read independently with pandas `dtype=str` + `na_values=SUPPRESSION_VALUES`
(disclaimer-row retry for 2022); gold sentinels resolved (`ALL`↔NULL) before
lookup. `graduation_rate` expected = bronze ÷ 100.

| metric | extreme | year | entity (d/s/cluster) | bronze value | gold value | verdict |
|--------|---------|------|----------------------|--------------|------------|---------|
| achievement_points | MIN | 2015 | 644/1100/middle (International Student Center) | '2.6' | 2.6 | MATCH |
| achievement_points | MAX | 2012 | 644/0288/elementary (Kittredge Magnet School) | '59.9' | 59.9 | MATCH |
| progress_points | MIN | 2012 | 627/0111/high (Crossroads Alternative School) | '6.3' | 6.3 | MATCH |
| progress_points | MAX | 2015 | 604/ALL/middle (Bibb County district row) | '40' | 40.0 | MATCH |
| achievement_gap_points | MIN | 2012 | 666/ALL/elementary | '0' | 0.0 | MATCH |
| achievement_gap_points | MAX | 2012 | 618/ALL/high | '15' | 15.0 | MATCH |
| ed_el_swd_performance | MIN | 2012 | 604/ALL/elementary | '0' | 0.0 | MATCH |
| ed_el_swd_performance | MAX | 2012 | 619/ALL/middle | '10' | 10.0 | MATCH |
| etb_points | MIN | 2012 | 601/ALL/elementary | '0' | 0.0 | MATCH |
| etb_points | MAX | 2014 | 705/5050/elementary (Northwest Elementary School) | '3' | 3.0 | MATCH |
| challenge_points | MIN | 2012 | 604/ALL/elementary | '0' | 0.0 | MATCH |
| challenge_points | MAX | 2012 | 619/ALL/middle | '10' | 10.0 | MATCH |
| content_mastery | MIN | 2023 | 799/1893/middle (Atlanta Area School for the Deaf) | '0' | 0.0 | MATCH |
| content_mastery | MAX | 2018 | 633/0175/high (Walton High School) | '100' | 100.0 | MATCH |
| progress | MIN | 2023 | 700/ALL/high | '11.4' | 11.4 | MATCH |
| progress | MAX | 2018 | 620/ALL/high | '100' | 100.0 | MATCH |
| closing_gaps | MIN | 2018 | 605/ALL/high | '0' | 0.0 | MATCH |
| closing_gaps | MAX | 2018 | 603/ALL/high | '100' | 100.0 | MATCH |
| readiness | MIN | 2022 | 727/0195/elementary (Big A Elementary School) | '0' | 0.0 | MATCH |
| readiness | MAX | 2018 | 622/0112/high (KidsPeace) | '100' | 100.0 | MATCH |
| graduation_rate | MIN | 2018 | 648/0507/high (Youth Villages at Inner Harbour) | '0' | 0.0 | MATCH |
| graduation_rate | MAX | 2018 | 7830103/ALL/high | '100' → 1.0 | 1.0 | MATCH (÷100 rescale correct) |
| ccrpi_score | MIN | 2019 | 7991893/ALL/elementary | '11.5' | 11.5 | MATCH |
| ccrpi_score | MAX | 2016 | 667/1019/high (Gwinnett School of Mathematics, Science and Technology) | '110.3' | 110.3 | MATCH (bonus overshoot preserved, not capped) |
| ccrpi_single_score | MIN | 2013 | 7991895/ALL/elementary | '8' | 8.0 | MATCH |
| ccrpi_single_score | MAX | 2016 | 667/1019/high (Gwinnett School of Mathematics, Science and Technology) | '110.3' | 110.3 | MATCH |

### 4b Ordinary traces (one entity per era — all MATCH on all columns)

- Era 1 (2013): 766/0193/E Carrollton Elementary School — bronze
  `ACHIEVEMENT POINTS='49.5', PROGRESS POINTS=NA, ACHIEVEMENT GAP POINTS='6',
  ED/EL/SWD PERFORMANCE='4', ETB POINTS='1', CHALLENGE POINTS='5',
  CCRPI SCORE='79', SINGLE SCORE='79'` → gold 49.5/NULL/6.0/4.0/1.0/5.0/79.0/79.0.
  MATCH (also the Era-1 `NA` suppression trace).
- Era 2 (2016): 667/1019/H GSMST — bronze '55','40','10','3.3','2','5.3','110.3','110.3'
  → gold identical. MATCH.
- Era 2 RTC (2015): `SYSTEM ID='RTC'`, `SCHOOL ID='ALL'`, E — bronze
  '10.4','24.8',NA,NA,'0','0','39.1','40.8' → gold district_code='RTC',
  school_code=NULL, 10.4/24.8/NULL/NULL/0.0/0.0/39.1/40.8. MATCH. The 2016 and
  2017 RTC rows also trace verbatim (2016 E: '12.8','20.9',NA,'0','0','0','37.4','44.3';
  2017 E: '12.1',NaN,NaN,NaN,'0','0','24.2','43') — all 9 kept RTC rows verified.
- Era 3 (2019): 628/5050/H Cherokee High School — bronze '73.2','80.3','68.8','72.5','81.3','76.0','76.0'
  → gold 73.2/80.3/68.8/72.5/**0.813**/76.0/76.0. MATCH (graduation_rate rescale).
- Era 3 COVID year (2022): 601/0103/H Appling County High School (bronze
  `SCHOOL ID='103'` un-padded → gold `'0103'`, zfill repair verified) — bronze
  '63.1',NA,NA,'76.2','90.6',NA,NA → gold 63.1/NULL/NULL/76.2/0.906/NULL/NULL. MATCH.
- Era 4 (2024): 738/4050/E Toombs Central Elementary Schl. — bronze
  '87.9','100','81.3','90',NA → gold 87.9/100.0/81.3/90.0/NULL, and
  ccrpi_score/ccrpi_single_score NULL (columns absent at source). MATCH.
- State rows (3d-flag corroboration): 2013 ALL/ALL/E bronze
  `ACHIEVEMENT GAP POINTS='9'` → gold 9.0; 2014 ALL/ALL/E bronze `'5'` → gold 5.0.
  MATCH — the 9.0→5.0 state-level movement flagged in 3d is source-real.

### 4c Sentinel year-attribution (Risk 3): PASS

`extract_year_from_filename` returns the data year for all 12 filenames,
including the publication-date traps: `2014 CCRPI Scoring by
Component.03.10.2016.xls` → 2014; `2016 ...12.08.16.xlsx` → 2016;
`2019 ...04_01_20.xls` → 2019; `2023 ...12_14_23.xlsx` → 2023. The transform
additionally asserts the in-file `SCHOOL YEAR` equals the filename year
(`_assert_in_file_year`; verified single-valued `'2022'` in the 2022 read; the
passing run covers all 12). No year-bearing strings exist inside data rows.

### 4d Aggregate-row reconciliation (Risk 4): PASS — aggregates come from bronze

The transform derives nothing; state/district rows are GaDOE-published.
Feasibility screen results:

- **State vs districts**: 0 violations — every published state value lies
  within its district values' [min, max] for every metric × year × cluster.
- **District vs its schools**: overshoots exist but are concentrated in
  tiny visible-school counts (n_schools 1-4, suppression-heavy) and in the
  bonus-point columns (`etb_points` 1,721/3,463, `challenge_points` 1,281/3,463,
  `ccrpi_single_score` 2,509/4,688). All flagged rows traced verbatim to
  bronze-published district rows, e.g.:
  - 2013 district 652 (Elbert County) E: bronze publishes
    `ACHIEVEMENT GAP POINTS='13'`, `CCRPI SCORE='80'`, `SINGLE SCORE='73.7'`
    for `All Schools` while its two visible schools ship gap=3/3,
    CCRPI 71/70.3 — the district row is internally consistent
    (46.6+16.7+13+3.7 = 80.0 ✓). GaDOE computes district aggregates from
    district-level data, not school averages.
  - 2012 district 601 (Appling) E: bronze publishes `ETB POINTS='0'` for
    `All Schools` while all four visible schools ship `.5` — ETB is awarded
    on district-level criteria.
  Since gold == bronze on every flagged row examined and the per-row
  points-era identity is quality-checked (0 violations), no transform
  garbling exists; the pattern is source methodology + suppression.
- The additive variant (state vs Σdistricts) is not meaningful for 0-100
  composite scores; the range screen above substitutes.

### 4e Dedup tie-break (Risk 5): N/A

No overlap years — `files_processed` maps 12 files to 12 distinct years, one
era each. Dedup is a guarded no-op: bronze == gold per year (0 filtered) and
`main()` raises if `deduplicate_by_detail_level` ever removes a row.

### 4f Suppression semantics: PASS (one trace per marker type, literal quotes)

- `NA` (all eras): 2013 Carrollton `PROGRESS POINTS=NA` → gold NULL (above);
  2022 blanket `NA` verified literally: `PROGRESS/CLOSING GAPS/CCRPI SCORE/
  SINGLE SCORE` each `{'NA': 3200}` (all rows), matching the file's disclaimer
  row ("...no Summative Ratings (no overall 0-100 CCRPI or Single Score
  reported); for Progress, no ELA and math progress (SGPs) reported; no
  Closing Gaps reported...").
- `TFS` (2019): Price Academy (611/0307/E) literal
  `CONTENT MASTERY='TFS', PROGRESS='TFS', CLOSING GAPS='NA', READINESS='TFS'`
  → all gold NULL. Column-level ties: 2019 `CONTENT MASTERY` TFS=77+NA=60=137
  = manifest null_count; `READINESS` TFS=24+NA=38=62 = manifest null_count.
- `Too Few Students` (2018): Baker County Learning Center (604/0183/H)
  literal `READINESS='Too Few Students'` → gold NULL. Counts: `CONTENT
  MASTERY` TFS=68 (+NA 32 = 100 = manifest), `READINESS` TFS=21 (+NA 1 = 22 =
  manifest), `GRADUATION RATE` TFS=28 (+NA 2,431 = 2,459 = manifest) —
  matching the structure doc's Corrections #3 exactly.
- 2013 blank cells: `ED/EL/SWD PERFORMANCE` blank=82, NA=22 (→ 104 = manifest
  null_count). Traced 601/0277/E (Appling County Primary School) and
  603/0102/E: bronze blank → gold NULL while achievement/etb/challenge stay
  populated (54.0/0.5/0.5) — consistent with the co-null trio covering
  achievement+etb+challenge only.

## Validation Cross-Read

- `_validation.json`: **passed=true**, summary **20 pass / 0 fail /
  1 warning**, timestamp 2026-07-18T02:02:40.988768+00:00.
  `contract_parquet_schema` (36 files), `contract_quality_sql` (15 checks),
  `grain_uniqueness` (['year','district_code','school_code','grade_cluster']),
  `foreign_keys` (districts 246 keys, schools 2,576 keys) all pass; three
  `geography_nulling` checks pass.
- The 1 warning (`null_rate_spikes`, 8 spikes: `ccrpi_score` and
  `ccrpi_single_score` 100% NULL in 2022-2025) is **explained, not
  escalated**: 2022 ships all four aggregate columns as literal `NA` on all
  3,200 rows (verified above), and 2023-2025 drop the two columns at source
  (manifest `bronze_columns` for Era 4 files list 12 columns without
  `CCRPI SCORE`/`SINGLE SCORE`; literal Era 4 reads confirm). Both facts are
  documented in the contract's notes and `null_meaning`s.
- Contract `schema_hash`:
  `f645754de4375353548b0277aa3d05a986ea906620d6d72ded655ddfe07739f0`.
- §4b masking audit (5b): PASS — no §4b masks exist. The manifest has no
  `masked_values` section (absent = zero events), the docstring states "No
  §4b masks", and the only `_null_*` helper (`_null_id_sentinels_and_format`)
  is structural geography-sentinel nulling (documented in contract
  `limitations`: "State rows have NULL district_code and school_code.
  District rows have NULL school_code.") whose correctness the validator's
  geography_nulling checks enforce. Over-100 aggregate values are
  extreme-but-conceivable (bonus points), preserved + documented, not masked.
- §15b coverage judgment (5c): the 15 authored checks cover the topic's real
  invariants — era NULL structure (3), 2022 COVID blackout, single-score
  within-entity constancy, points-era component-sum identity, co-null trio,
  graduation-rate-high-only, plus per-metric range checks for the score era
  and the proportion bound. One gap: the six points-era metrics and the two
  aggregates carry `unit: score` with no `value_min`, so no non-negativity
  check exists (Required Fix 2, LOW).
- v1 parity (5d), verbatim output:

  ```
  DIFFERS from v1
    v1:  f9fd2660901fb92bb9477a10cbca5da4b9d5b35714198f3ac249628a8b95d75b
    now: e7652fb48c392dda31e796a3b2be4a0ca38d5580e87b433a5c37742b390c1d25
  ```

  DIFFERS is **explained and verified**: v1's transform (`git show
  v1-pipeline:.../transform.py`) contains `_drop_rtc_rows` filtering
  `system_name == "Residential Treatment Center"` (9 rows, 2015-2017). The
  current transform deliberately keeps them (docstring: "deliberate v1-parity
  break, +9 rows"); gold carries exactly 9 `district_code='RTC'` rows
  (3 × 2015/2016/2017, all district-level), each traced verbatim to bronze
  (`SYSTEM ID == "RTC"` literal). `RTC` is an allowlisted pseudo-district in
  the districts dimension (`state_special`), consistent with the sibling
  topics ccrpi_content_mastery and ccrpi_graduation_rate, and the FK check
  passes. No other parity delta was found (v1 gold would be 37,270 rows =
  37,279 − 9).

- **Freshness-gate override** (per orchestrator instruction; the precondition
  script printed STALE):

  ```
  transform mtime : 2026-07-18T17:12:06.891889+00:00
  manifest gen    : 2026-07-18T02:02:40.870922+00:00
  validation ts   : 2026-07-18T02:02:40.988768+00:00
  validation pass : True
  STALE
  read_loss events: 0 (0 unacknowledged)
  ```

  - (a) `git status --porcelain -- src/etl/education/georgiainsights/ccrpi_scoring_by_component/transform.py`
    → **EMPTY** (no uncommitted changes). HOLDS.
  - (b) `git log -1 --format=%cI -- .../transform.py` →
    `2026-07-17T22:34:16-04:00` (= 2026-07-18T02:34:16Z), which is ~32 min
    **after** the manifest's `generated_at` — the mechanical ≤ test does not
    hold as written, but its stated intent ("the manifest was produced by the
    code currently on disk") is **proven by stronger artifact evidence**:
    commit `15676acb` changed transform.py only in `_emit_contract_and_readme`
    (version 1.1.0→1.2.0, key_metric → `content_mastery`, description text);
    the contract committed in the same commit carries the data-derived
    `value_coverage` recomputed on `content_mastery` non-null (grade_cluster
    windows moved 2012-2019 → 2018-2025) — emittable only by the post-edit
    code; the transform writes the manifest and emits the contract in the
    same run (validation timestamp is 0.12 s after the manifest's), and no
    later run exists (it would have refreshed `generated_at`). The 02:02:40Z
    run therefore used the on-disk (HEAD) code; the commit simply recorded
    the already-generated artifacts afterward (standard edit → run → commit;
    commit message: "Parquet unchanged — no drift, no re-approval needed").
    Gold parquet files carry the same 02:02:40Z timestamp as the manifest.
  - (c) `_validation.json` `"passed": true` and `timestamp`
    2026-07-18T02:02:40.988768+00:00 ≥ `generated_at`
    2026-07-18T02:02:40.870922+00:00. HOLDS.
  - Verdict: **STALE (mtime-only false positive from the 2026-07-18 bulk git
    refresh; override conditions verified)** — the 17:12:06Z mtime matches
    the fleet-wide bulk working-tree refresh that touched every education
    transform.py; content provenance is established by the evidence chain
    above. Full Steps 1-9 executed.

## Cross-Era Consistency

- Overlap years: none (one file per year; see 4e).
- Cross-year NULL sweep (3c): the only ~100%-NULL-year patterns exactly match
  documented bronze structure — points metrics NULL 2018-2025 (columns absent
  from 2018+ files per manifest `bronze_columns`), score metrics NULL
  2012-2017 (absent from Era 1-2 files), `progress`/`closing_gaps`
  additionally NULL 2022 (blanket `NA`, verified literally), aggregates NULL
  2022-2025 (2022 blanket `NA` + 2023+ column absence). No column is NULL in
  every year; no unexplained era-localized NULL island exists (Risk 2 PASS).
- Era-boundary level continuity (3d): all flagged movements are documented
  source-framework events, not scale bugs — `progress_points` state mean
  15.97→34.23 across 2014→2015 (the documented Progress redesign, max ~22→40,
  contract-noted); `achievement_points` mean 45.97→28.85 across the same
  boundary (**verified in bronze**: 45.9718 vs 28.8471 — the 2015 framework
  reweighting; values verbatim, identity quality-checked); small-value ratio
  noise on `ed_el_swd_performance`/`challenge_points` (0-10 scale, e.g.
  0.6→0.0); `closing_gaps` middle 80.0→52.5 spans the COVID gap + 2022
  suspension. No >10x like-for-like jump, no reverting 1.5-2x cumulative-
  publication signature (and no count/currency metrics exist to which that
  signature would apply).
- The 2015-2017 sub-era cap changes (gap 15→10 in 2015, ETB 2.0/3.0/2.5,
  progress ~22→40) match the manifest per-year maxima exactly and the
  structure doc's Corrections #4 (contract text correct; doc's original Era 2
  table wrong, its Corrections section agrees with the contract).

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | `_require_columns` guard on keys + every era's metric family; manifest `bronze_columns` confirm complete coverage per era; only documented exclusions (names → dims, Grade Configuration, SCHOOL YEAR) are unselected |
| Era routing correctness | PASS | Most-specific signatures first (era_3 before era_4, era_2 before era_1 — subset relations documented); all 12 files routed to the documented era per manifest |
| Filter logic logged+justified | PASS | No filters exist (0 filtered rows); dedup is a guarded no-op that raises on any removal |
| Normalization map completeness | PASS | grade_cluster map covers all bronze values (E/M/H only, per every per-year table in the structure doc) |
| `strict=False` casts | PASS | Metric casts after suppression-nulling; null counts tie exactly to literal marker counts in every probed column/year (2013, 2018, 2019, 2022, 2023-2025) — no unintended nulling |
| Dedup keys + tie-break | PASS | Natural key unique in all 12 bronze files (structure doc Corrections #5); 0 rows removed; tie-break (non-null then higher ccrpi_score) never exercised |
| Year extraction | PASS | 12/12 filenames resolve correctly incl. publication-date traps; in-file year asserted equal |
| Missing non-negativity invariant on points-era metrics | LOW | `unit: score` with no `value_min` → no derived range check; negative points would be impossible data but are unenforced (Required Fix 2) |
| Served prose accuracy | MEDIUM | `readiness` description's "only score component published for every cluster in 2022" refuted by data (Required Fix 1) |

## Required Fixes

### Fix 1: `readiness` contract description falsely claims unique all-cluster 2022 coverage

- **Severity**: MEDIUM
- **Issue**: The served `readiness` column description states "The only score
  component published for every cluster in 2022." This is refuted by the data:
  `content_mastery` was also published for all three grade clusters in 2022
  (and is in fact the topic's key metric). Served contract prose grounds the
  REST schema endpoint, MCP `describe_dataset`, and Data Talk — an MCP/LLM
  consumer could wrongly conclude Content Mastery is unavailable for some
  clusters in 2022.
- **Evidence**: Gold 2022 non-null counts by cluster — `content_mastery`:
  elementary 1,568/1,605, middle 821/872, high 655/723; `readiness`:
  elementary 1,579/1,605, middle 841/872, high 639/723. Both span every
  cluster (with suppression gaps in both). The structure doc's 2022 blackout
  note contradicts the claim directly: "`Content Mastery`, `Readiness`, and
  `Graduation Rate` (for high schools) remain reportable." The contract's own
  notes say "Rows are retained — Content Mastery, Readiness, and high-cluster
  Graduation Rate carry real numbers."
- **Location**: `_emit_contract_and_readme` in transform.py, the `readiness`
  column declaration's `description` (line ~1056-1061).
- **Suggested fix**: Reword the sentence to credit both components, e.g.
  "One of two score components (with Content Mastery) published for every
  cluster in 2022 — Progress, Closing Gaps, and the aggregate scores were
  suspended that year, and Graduation Rate is high-cluster only." Re-run the
  transform (contract-only change; parquet unchanged).

### Fix 2: No non-negativity quality check for the six points-era metrics (and the two aggregates)

- **Severity**: LOW
- **Issue**: The six points-era metric columns (`achievement_points`,
  `progress_points`, `achievement_gap_points`, `ed_el_swd_performance`,
  `etb_points`, `challenge_points`) and the two aggregates (`ccrpi_score`,
  `ccrpi_single_score`) declare `unit: score` without `value_min`, so the
  emitter derives no range check for them. CCRPI points/scores are
  non-negative by definition — an obvious invariant that is currently
  unenforced; a garbled bronze republish emitting negative values would pass
  validation. (Per-era `value_max` caps drift — progress ~22→40, gap 15→10,
  ETB 2.0/3.0/2.5 — so only the lower bound is era-stable; the over-100
  aggregate overshoot is by design, so no upper bound applies there.)
- **Evidence**: Contract `quality:` list (15 checks) contains no
  non-negativity check for these eight columns; observed minima are all ≥ 0
  (manifest: achievement_points min 2.6, progress_points 6.3,
  achievement_gap_points 0.0, ed_el_swd_performance 0.0, etb_points 0.0,
  challenge_points 0.0, ccrpi_score 11.5, ccrpi_single_score 8.0). Compare
  the score-era columns, which do pin `value_min: 0, value_max: 100` and get
  derived range checks.
- **Location**: `_emit_contract_and_readme` in transform.py — the six
  points-era column declarations (add `"value_min": 0`); optionally the two
  aggregate declarations.
- **Suggested fix**: Add `"value_min": 0` to the six points-era metric
  declarations (and optionally to `ccrpi_score`/`ccrpi_single_score`) so the
  emitter derives a `>= 0` quality check, then re-run the transform
  (contract-only change; parquet unchanged).

## Notes

- Contract `schema_hash`: `f645754de4375353548b0277aa3d05a986ea906620d6d72ded655ddfe07739f0`
  (contract version 1.2.0; key_metric `content_mastery`).
- Validation summary: 20 pass / 0 fail / 1 warning (8 null-rate spikes, all
  explained by the 2022 COVID blackout + 2023 source column drop — see
  Validation Cross-Read).
- Freshness verdict: **STALE (mtime-only false positive from the 2026-07-18
  bulk git refresh; override conditions verified)**. Condition (a) holds
  literally; condition (c) holds literally; condition (b)'s mechanical
  commit-time test (`2026-07-18T02:34:16Z` ≰ `2026-07-18T02:02:40Z`) does not
  hold as written, but its intent — the manifest was produced by the code
  currently on disk — is proven by the emission-provenance evidence chain
  quoted in Validation Cross-Read (the v1.2.0 contract's recomputed
  `value_coverage` could only have been emitted by the post-edit code, in the
  same run that wrote the manifest). Flagged transparently for the
  orchestrator; no re-run was needed to establish provenance.
- Caveat-completeness observation (not a fix): the contract's "Points-era
  sub-era scale changes" note names progress/gap/ETB but not
  `achievement_points`, whose mean also shifts across the 2014→2015 framework
  boundary (45.97 → 28.85, verified in bronze: 45.9718 → 28.8471). The
  note's own advice ("stay within one framework sub-era for trends") already
  covers the phenomenon generically; the column description's stated range
  (2.6-59.9) is accurate.
- Structure-doc artifact note (not a gold/contract finding): the doc's Era 4
  "Closing Gaps Float64 with true nulls" framing is a polars inference
  artifact — literal reads show `NA` marker strings (196/228/207 cells,
  zero blanks), as the contract correctly states. The doc's Corrections
  section already handles the analogous artifacts for other columns.
- Pre-existing working-tree state: `git status --porcelain` before writing
  this report showed ` M src/etl/education/georgiainsights/ccrpi_scoring_by_component/data-review-claude.md`
  (predates this review; not read, not modified by this review) and
  `?? src/etl/education/georgiainsights/ccrpi_scoring_by_component/data-review-kimi.md`
  (the prior halt stub this report overwrites). This review modified no file
  other than `data-review-kimi.md`.
