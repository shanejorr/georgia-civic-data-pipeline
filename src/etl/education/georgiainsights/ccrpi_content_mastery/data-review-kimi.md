# Data Review: ccrpi_content_mastery

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a faithful republishing of all 13 bronze files: 1,707,230 rows with a
1.0 bronze→gold expansion factor in every year, all 38 categorical map entries
semantically correct, and 21/21 value-level spot checks (including every
metric's global extremes and both `100.00+` sentinel repairs) matching bronze
exactly. v1 parity: **DIFFERS — explained** (all 35 per-year/detail row splits
are identical to v1's `gold-data-structure.md`; the hash change is the
intentional `target` → `indicator_target` column rename from commit 38f21e24 —
a parquet schema difference, not a data difference; the 2.0.0 grain change is
contract metadata only). Two MEDIUM Required Fixes, both about unenforced
invariants in the contract's quality list (the data itself passes both today):
no lower-bound check on the key metric `indicator_score` (declared
`value_min: 0` is never enforced), and the verified 2021 score↔learner-band
formula is narrated in prose but not authored as a quality check.

## Manifest Verification

### Categorical map summary

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| assessment_type | 4 | 4 (CRCT, EOC, EOCT, EOG) | 0 | PASS |
| ccrpi_flag | 4 | 4 (G, G*, R, Y) | 0 | PASS |
| demographic | 11 | 12 spellings | 0 | PASS |
| grade_cluster | 3 | 3 (E, H, M) | 0 | PASS |
| subject | 16 | 16 | 0 | PASS |

2a completeness: every distinct value documented in `bronze-data-structure.md`
appears in `bronze_values_seen`. The 12 demographic spellings are the 10
subgroups × the documented cross-era drift (`American Indian/Alaskan [Native]`,
`Students With/with Disability`). Trailing-space subjects (`'Science       '`
2012-2017, `'Reading       '` 2012-2013) are stripped before mapping, so they
appear as their normalized forms — re-verified `'Science       '` exists in the
2017 bronze (`Science labels 2017: ["'Physical Science'", "'Science       '"]`).
`NA` (flag) and suppression strings never reach `record_categorical` because
`SUPPRESSION_VALUES` nulls them at read — intended.

2b semantic verification of every map entry:

| bronze → gold | correct? |
|---|---|
| CRCT→crct, EOCT→eoct, EOG→eog, EOC→eoc | ✓ — matches education CLAUDE.md `assessment_type` vocabulary (CRCT/EOCT = pre-2015 program; EOG/EOC = Milestones-era) |
| G→green, G*→green_star, Y→yellow, R→red | ✓ — bronze doc: "G (green / met target), G* (green with caveat), Y (yellow), R (red / missed target)"; §16 vocabulary |
| ALL STUDENTS→all | ✓ (verified against `DEMOGRAPHIC_ALIASES` via executed lookup) |
| ASIAN/PACIFIC ISLANDER→asian_pacific_islander | ✓ — §5b-correct combined bucket, NOT `asian` |
| BLACK→black, HISPANIC→hispanic, WHITE→white | ✓ |
| MULTI-RACIAL→multiracial | ✓ |
| AMERICAN INDIAN/ALASKAN→native_american, AMERICAN INDIAN/ALASKAN NATIVE→native_american | ✓ — same concept, era spelling drift only |
| ECONOMICALLY DISADVANTAGED→economically_disadvantaged | ✓ |
| STUDENTS WITH DISABILITY→students_with_disabilities | ✓ |
| ENGLISH LEARNERS→english_learners | ✓ |
| E→elementary, M→middle, H→high | ✓ |
| ENGLISH LANGUAGE ARTS→english_language_arts; ENGLISH→english_language_arts | ✓ — 2021-2022 `Content Area` short label for the same ELA indicator (bronze doc: "Normalize `English` → `English Language Arts` for cross-era consistency") |
| MATHEMATICS→mathematics, SCIENCE→science, SOCIAL STUDIES→social_studies | ✓ |
| READING→reading | ✓ — CRCT Reading is a distinct subject, not an ELA alias (contract documents this) |
| 9TH GRADE LITERATURE AND COMPOSITION→9th_grade_literature_and_composition; AMERICAN LITERATURE AND COMPOSITION→american_literature_and_composition | ✓ — EOCT course names |
| BIOLOGY→biology, PHYSICAL SCIENCE→physical_science, US HISTORY→us_history, ECONOMICS/BUSINESS/FREE ENTERPRISE→economics_business_free_enterprise | ✓ |
| MATHEMATICS-1→mathematics_1, MATHEMATICS-2→mathematics_2 | ✓ — EOCT Math I/II courses (2012-2014) |
| ALGEBRA I/COORDINATE ALGEBRA→algebra_i_coordinate_algebra, GEOMETRY/ANALYTIC GEOMETRY→geometry_analytic_geometry | ✓ — bronze ships the combined curriculum-transition label (2015-2017); keeping the combined gold value is faithful (no uncombined bronze label exists to split into) |

2c contract cross-check (executed): all five `gold_values_produced` equal the
contract `enum` exactly (`assessment_type: produced=4 enum=4 match=True`;
`ccrpi_flag: 4/4 True`; `demographic: 10/10 True`; `grade_cluster: 3/3 True`;
`subject: 15/15 True`).

2d unmapped: `unmapped_count = 0` for all five columns.

2e Asian/PI conflation (Risk 1): **PASS — explicit combined bucket**. The
manifest emits `asian_pacific_islander` from the explicit bronze label
`Asian/Pacific Islander`; `gold_values_produced` contains neither `asian` nor
`pacific_islander`. Grep of the bronze doc confirms no separate Pacific
Islander / NHPI label in any era — every era's categorical listing shows only
the combined label (e.g. 2013: `ALL Students …, Asian/Pacific Islander
(13,658), Black …`). The math test was run as positive evidence per the triage;
its ratio is not meaningful here because the topic has no count metric
(`indicator_score` is a score): executed output `Race buckets present:
['asian_pacific_islander', 'black', 'hispanic', 'multiracial',
'native_american', 'white']` / `indicator_score: year=2025 total=736.96
race_sum=4728.86 ratio=6.4167 -> OK`. The convention decision rests on the
structural evidence (explicit combined label in every era), which is
conclusive.

2f mutual exclusivity (Risk 6): **PASS — single convention**. The combined
bucket is emitted with no split pair; no per-natural-key overlap is possible.

### Row-count reconciliation

| year | bronze | gold | filtered | expansion |
|---|---|---|---|---|
| 2012 | 138,000 | 138,000 | 0 | 1.0 |
| 2013 | 136,595 | 136,595 | 0 | 1.0 |
| 2014 | 171,495 | 171,495 | 0 | 1.0 |
| 2015 | 148,606 | 148,606 | 0 | 1.0 |
| 2016 | 149,312 | 149,312 | 0 | 1.0 |
| 2017 | 150,402 | 150,402 | 0 | 1.0 |
| 2018 | 125,160 | 125,160 | 0 | 1.0 |
| 2019 | 125,520 | 125,520 | 0 | 1.0 |
| 2021 | 110,900 | 110,900 | 0 | 1.0 |
| 2022 | 111,590 | 111,590 | 0 | 1.0 |
| 2023 | 112,430 | 112,430 | 0 | 1.0 |
| 2024 | 113,750 | 113,750 | 0 | 1.0 |
| 2025 | 113,470 | 113,470 | 0 | 1.0 |

Assessment: bronze == gold in every year (no filtering, no unpivot, no dedup
loss). All 13 expected years present per the structure doc (2012-2019,
2021-2025; 2020 correctly absent — COVID pause, also declared in the contract's
`year_gaps`). Actual parquet total executed: `total gold rows: 1707230` ==
manifest `total_gold`. Per-year bronze counts also match the structure doc's
per-era statistics (e.g. 2017: 150,402).

## Column Coverage

| bronze column | gold column | verdict |
|---|---|---|
| SCHOOL YEAR / School Year | `year` | MAPPED (filename cross-check raises on disagreement) |
| SYSTEM ID / System ID / System Id | `district_code` | MAPPED (`"ALL"`→NULL state, `"RTC"`→pseudo-district kept, zfill(3)) |
| SYSTEM NAME / System Name | — | CORRECTLY EXCLUDED (dimension_attribute — districts dim) |
| SCHOOL ID / School ID / School Id | `school_code` | MAPPED (`"ALL"`→NULL, zfill(4); bronze 2017 stores unpadded, e.g. `"288"`→`'0288'` — verified on the Kittredge trace) |
| SCHOOL NAME / School Name | — | CORRECTLY EXCLUDED (dimension_attribute — schools dim) |
| GRADE CLUSTER / Grade Cluster | `grade_cluster` | MAPPED |
| Grade Configuration | — | CORRECTLY EXCLUDED (`not_in_gold`: school attribute, not a test metric — reason holds) |
| REPORTING CATEGORY / Reporting Label | `demographic` | MAPPED |
| ASSESSMENT TYPE / Assessment Type | `assessment_type` | MAPPED (2012-2017 only; NULL 2018+ — pinned by `assessment_type_era_coverage`) |
| ASSESSMENT SUBJECT / Indicator / Content Area | `subject` | MAPPED (name per structure-doc Correction #7) |
| PARTICIPATION RATE / Participation Rate | `participation_rate` | MAPPED (0-100 eras ÷100; 0-1 eras passthrough) |
| MEETS & EXCEEDS RATE / Meets Exceeds Rate / Weighted Proficiency Rate / Achievement Rate / Indicator Score | `indicator_score` | MAPPED (single unified key metric) |
| Beginning/Developing/Proficient/Distinguished Learner (or Level 1-4) | `pct_beginning/developing/proficient/distinguished_learner` | MAPPED (0-100 ÷100) |
| — (derived) | `pct_developing_learner_or_above`, `pct_proficient_learner_or_above` | DERIVED — declared as derived in the contract ("Derived cumulative: … clipped at 1.0"), enforced by `or_above_cumulative_consistency` |
| Target | `indicator_target` | MAPPED (renamed from v1's `target` by the 38f21e24 naming standardization) |
| Flag | `ccrpi_flag` | MAPPED (`NA`→NULL at read) |

No gold column lacks a bronze source (the two `_or_above` columns are the
declared derivations). Transform rename maps re-read per era: no typos, no
unhandled conditional columns; `_require_columns` raises on any missing
expected column; era-3's distinct keys `INDICATOR` (subject) vs `INDICATOR
SCORE` (metric) are both mapped correctly.

**Contract prose fidelity** (contradictions only — none found). Every
checkable claim in `purpose` / column `description` / `notes` was verified
against bronze or gold: reconstructed-span `[100.005, 150.0]` on 1,772 rows
(executed: `2021 rows with score > 100: 1772  min: 100.005  max: 150.0`);
2023 sentinel count 2,683 (bronze count executed: `2023 sentinel count: 2683`);
participation quirk "94 rows (21 in 2012, 73 in 2013; max 1.059/1.084)" —
manifest maxima 1.059 (2012) / 1.084 (2013), bronze `108.4` traced; "State-level
participation collapses to ~0.65 in 2021" — executed state mean 0.6547;
"146 defective 2021 source rows (worst sum 0.7646)" — bronze executed: worst
deviation 23.54 → worst sum 76.46, 26 rows beyond the 0.025 tolerance;
target "observed range [1.7, 95.0]" — 95.0 (2019) and 1.7 (2025) both traced
to bronze; "all 32,470 math rows" (2024 quality-check prose) — bronze executed:
`2024 math rows: 32470 Target uniques: [nan] Flag uniques: [nan]`; "max observed
146.154" (2017 WPR) — traced to bronze `146.154`; combined Asian/PI bucket
claim ✓; 2020 absence ✓. The structure doc's Gold Schema Classification names
(`content_area`, `beginning_learner_pct`, `flag`, `target`) were superseded by
its own Corrections #7 and the later `target`→`indicator_target` rename — the
contract does not repeat the stale names, so no contradiction.

## Value-Level Spot Checks

Extreme rows first (each: bronze file+row+value → expected transform → gold → verdict).

| # | trace | bronze evidence (quoted) | expected | gold | verdict |
|---|---|---|---|---|---|
| T1 | indicator_score global min, 2012 | `611 Bibb County, 0386 Southwest High School, H, Students With Disability, EOCT, 9th Grade Literature and Composition, PARTICIPATION "97", MEETS EXCEEDS "0"` | 0.97 / 0.0 | 0.97 / 0.0 | MATCH |
| T2 | "No Data" suppression, 2012 | `601 Appling County, 0103 Appling County High School, H, American Indian/Alaskan, EOCT, 9th Grade Literature…, "No Data", "No Data"` | NULL / NULL | NULL / NULL | MATCH |
| T3 | participation_rate global max, 2013 | `667 Gwinnett County, 1112 Moore Middle School, M, White, CRCT, English Language Arts, "108.4", "95.6"` | 1.084 / 95.6 | 1.084 / 95.6 | MATCH |
| T4 | ordinary era-1, 2013 | `644 DeKalb County, 2068 Stone Mountain Elementary School, E, English Learners, CRCT, English Language Arts, "95", "52.6"` | 0.95 / 52.6 | 0.95 / 52.6 | MATCH |
| T5 | "Too Few Students" suppression, 2013 | `734 Telfair County, 0101 Telfair County Middle School, M, Asian/Pacific Islander, CRCT, Mathematics, "Too Few Students", "Too Few Students"` | NULL / NULL | NULL / NULL | MATCH |
| T6 | ordinary era-2, 2016 | `761 Atlanta Public Schools, 0101 Parkside Elementary School, E, ALL Students, EOG, English Language Arts, "100", "43.376"` | 1.0 / 43.376 | 1.0 / 43.376 | MATCH |
| T7 | indicator_score era-2 max (>100 by design), 2017 | `644 DeKalb County, 288 Kittredge Magnet School, E, Asian/Pacific Islander, EOG, Social Studies, "100", "146.154"` | 1.0 / 146.154 | 1.0 / 146.154 | MATCH |
| T8 | ordinary era-3, 2018 (0-1 passthrough era) | `761, 0101 Parkside Elementary School, E, ALL Students, English Language Arts, "0.996", "48.92", TARGET "46.67", FLAG "G"` | 0.996 / 48.92 / 46.67 / green | identical | MATCH |
| T9 | "TFS" suppression, 2018 | `601, 0103 Appling County High School, H, Asian/Pacific Islander, English Language Arts, "TFS", "TFS", "TFS", (empty)` | NULL ×4 | NULL ×4 | MATCH |
| T10 | indicator_target global max, 2019 | `625 Savannah-Chatham County, ALL/All Schools, E, Asian/Pacific Islander, Mathematics, "0.9949", "94.4", TARGET "95", FLAG "G"` | 0.9949 / 94.4 / 95.0 / green | identical | MATCH |
| T11 | indicator_score global max — 2021 sentinel reconstruction | `629 Clarke County, 0102 Cedar Shoals High School, H, White, English, PARTICIPATION "0.00", B "0.00", D "0.00", P "0.00", DIST "100.00", ACHIEVEMENT RATE "100.00+"` | 0.5·0+0+1.5·100 = 150.0; bands 0/0/0/1.0 | 0.0 / 150.0; bands 0/0/0/1.0; or_above 1.0/1.0 | MATCH |
| T12 | pct_proficient_learner global max, 2021 | `721 Richmond County, 4562 Davidson Magnet School, H, Economically Disadvantaged, English, "65.22", B "0.00", D "6.67", P "93.33", DIST "0.00", "96.67"` | 0.6522 / 96.67; 0.9333 | identical | MATCH |
| T13 | pct_developing_learner global max, 2022 | `735 Terrell County, ALL/All Schools, H, ALL Students, English, "100", B "0", D "91.3", P "8.7", DIST "0", "54.35"` | 1.0 / 54.35; 0.913 | identical | MATCH |
| T14 | ordinary era-5, 2022 | `761, 100 Herman J. Russell West End Academy, M, ALL Students, English, "98.86", B 48.48, D 34.45, P 15.55, DIST 1.52, "35.06"` | 0.9886 / 35.06; or_above 0.5152 / 0.1707 | identical | MATCH |
| T15 | 2023 sentinel cap | `603 Bacon County, 3050 Bacon County Elementary School, E, Multi-Racial, Mathematics, "1", "100.00+", TARGET "90", FLAG "G"` (bronze sentinel count executed: 2,683) | cap → 100.0 / 90.0 / green | 1.0 / 100.0 / 90.0 / green | MATCH |
| T16 | ordinary era-8, 2023 | `761, 100 West End Academy, M, ALL Students, English Language Arts, "0.9972", "33.49", "36.71", "R"` | 0.9972 / 33.49 / 36.71 / red | identical | MATCH |
| T17 | ordinary 2024 (header_row=1 file) | `761, 100 West End Academy, M, ALL Students, English Language Arts, "0.9971", "36.95", "35.14", "G"` | 0.9971 / 36.95 / 35.14 / green | identical | MATCH |
| T18 | 2024 math target/flag suppression | bronze 2024: all 32,470 Mathematics rows `Target=NA`, `Flag=NA` | target/flag NULL, score kept | 0.9971 / 34.36 / NULL / NULL | MATCH |
| T19 | indicator_target global min, 2025 | `667 Gwinnett County, 1114 Gwinnett Intervention Education Center (GIVE) West, H, Economically Disadvantaged, English Language Arts, "0.9333", "9.82", "1.7", "G*"` | 0.9333 / 9.82 / 1.7 / green_star | identical | MATCH |
| T20 | pct_beginning_learner global max, 2021 | `621 Candler County, ALL/All Schools, M, Students With Disability, Science, "95.65", B "100.00", D/P/DIST "0.00", "0.00"` | 0.9565 / 0.0; beginning 1.0 | 0.9565 / 0.0; 1.0 | MATCH |
| T21 | "NA" suppression, 2025 | `601, 103, H, American Indian/Alaskan Native, English Language Arts, "NA", "NA", "NA", "NA"` (raw-string read; bronze counts: NA 19,610, TFS 30,630) | NULL ×4 | NULL ×4 | MATCH |

4c sentinel year-attribution (Risk 3): **N/A**. The transform never parses a
year out of a bronze string — `year` comes from `extract_year_from_filename`,
and `_derive_keys` raises unless the SCHOOL YEAR column equals the filename
year (`sheet_years != {year}` → ValueError). The one year-bearing sentinel
string in the source — the 2024 file's row-0 disclaimer ("…new mathematics
standards and assessments in the 2023-2024 school year") — is structurally
excluded: era detection fails at `header_row=0` and the retry at
`header_row=1` skips it; gold 2024 has exactly the bronze data rows (113,750),
all carrying `year=2024`.

4d aggregate-row reconciliation (Risk 4): **PASS — aggregates come from
bronze; screen artifacts explained and bronze-verified**. The transform
derives no district/state rows (1.0 expansion everywhere; no `.mean()` on any
percentage). Feasibility screens:
- State vs districts: 30 of 1,446 populated state cells land outside the
  visible district [min, max] — **all 30 are `native_american` cells with only
  1-5 visible districts** (of ~190). Cause: suppression geometry, not garbling.
  Direct evidence: in the 2014 `native_american`/H/`9th_grade_literature` cell,
  only 2 of 192 district rows have a non-null score while the bronze state row
  is published directly — `ALL/All Systems, H, American Indian/Alaskan, EOCT,
  9th Grade Literature and Composition, "97.3", "92.5"` → gold 92.5, exact
  match. The state aggregate legitimately covers the 190 suppressed districts'
  students.
- District vs schools (cells with ≥5 schools reporting): 35 of 29,898 cells
  outside visible school [min, max], all small-subgroup cells (multiracial,
  asian_pacific_islander, hispanic, english_learners) with 5-7 visible schools
  in districts with dozens of schools. Three were traced to bronze and match
  exactly: 2022 DeKalb `644/ALL, Multi-Racial, E, Mathematics` bronze `"65.11"`
  → gold 65.11; 2018 Atlanta `761/ALL, Hispanic, E, Social Studies` bronze
  `"49.36"` → gold 49.36; 2014 Fayette `656/ALL, Asian/Pacific Islander, E,
  Reading` bronze `"98.8"` → gold 98.8. GaDOE computes aggregates from the full
  student population but publishes only non-suppressed school cells; gold
  faithfully republishes GaDOE's own aggregates. No provable violation.

4e dedup tie-break (Risk 5): **N/A** — each year ships exactly one bronze file
(`files_processed`: 13 files / 13 years), so no overlap years exist. Dedup is
defensive only: the natural key is unique within every file (the collision
guard ran before dedup and the pipeline completed), and the 1.0 expansion
factor in every year proves dedup dropped nothing.

4f suppression semantics: **PASS** — all four marker families traced to NULL:
`No Data` (T2, 2012), `Too Few Students` (T5, 2013), `TFS` (T9, 2018), `NA`
(T21, 2025, raw-string read), plus the 2024 mathematics Target/Flag `NA` (T18).
`zero_is_real` confirmed: bronze `"0"` → gold 0.0, not NULL (T1, T20).

## Validation Cross-Read

`_validation.json`: `"passed": true`, summary `pass: 21, fail: 0, warning: 0`
— `contract_parquet_schema` (35 files), `grain_uniqueness`
(`['year', 'district_code', 'school_code', 'demographic', 'grade_cluster',
'subject']`), `contract_quality_sql` (26 checks), and `foreign_keys`
(`district_code -> districts: all 247 keys resolve`; `school_code -> schools:
all 2584 keys resolve`; `demographic -> demographics: all 10 keys resolve`)
all pass. No warnings to explain (the null-rate spike check passed too).

Contract `schema_hash`:
`f8e9597e6cc0a0dc077c31b89d6bd3916db8ce038727fce0d8b670b651a8134e` (version
2.1.0).

**Freshness verdict: STALE (mtime-only false positive from the 2026-07-18 bulk
git refresh; override conditions verified).** The mechanical check prints
STALE (`transform mtime : 2026-07-18T17:12:06.889889+00:00` > `manifest gen :
2026-07-17T01:06:15.087291+00:00`). Override conditions:
- (a) `git status --porcelain -- src/etl/education/georgiainsights/ccrpi_content_mastery/transform.py`
  → **empty** (no uncommitted changes).
- (b) `git log -1 --format=%cI -- …/transform.py` → `2026-07-16T21:19:19-04:00`
  (= 2026-07-17T01:19:19Z), which is 13m04s **after** the manifest's
  `generated_at` (2026-07-17T01:06:15.087291+00:00), so the literal `≤` test
  does not hold — but its stated intent ("the manifest was produced by the code
  currently on disk") is proven three ways: (i) the last commit touching
  transform.py is `aadf24f6 chore(contracts): regenerate 43 contracts with
  value_coverage`, whose entire diff to this file is the one-line
  `version="2.0.0"` → `version="2.1.0"` bump; (ii) that commit message states
  "then re-ran all 43 transforms (self-validating)" — run preceded commit,
  which makes commit > generated_at unavoidable in this normal run-then-commit
  flow; (iii) the contract on disk says `version: 2.1.0`, a string emitted only
  by the post-bump transform.py, and gold parquet + manifest + validation
  mtimes are all 2026-07-16 21:06:15 EDT, 13 minutes before the commit. The
  manifest was produced by the code currently on disk.
- (c) `_validation.json` has `"passed": true` and its `timestamp`
  (2026-07-17T01:06:15.468699+00:00) ≥ the manifest's `generated_at`
  (2026-07-17T01:06:15.087291+00:00) — executed check printed
  `val_ts >= gen : True`.

Other preconditions: all artifacts exist; `read_loss events: 0 (0
unacknowledged)`; `reclassified` section has 2 events, both with year + count +
reason (2021: 1,772 reconstructed; 2023: 2,683 capped).

**§4b masking audit**: the transform contains no `_null_*` helper and declares
"No §4b NULL masks" (module docstring: "Every observed value is within its
metric's possible domain"); the manifest accordingly has no `masked_values`
section — consistent. The two `reclassified` repairs (not masks — value
repairs of the `100.00+` sentinel) carry counts + reasons + years, are
documented in the `indicator_score` contract description and `notes`, and are
kept enforceable by range guards (`indicator_score_structural_ceiling` ≤150,
`indicator_score_bounded_years` ≤100 in the nine structurally bounded years).
Verified in gold: 2021 has exactly 1,772 rows >100 spanning [100.005, 150.0];
2023 max is exactly 100.0.

**§15b coverage judgment**: the 26 authored/derived checks cover the enum
conformities, ratio/proportion/target ranges, band partition sums (2022 exact,
2021 budget-scoped to the verified source defect), the `_or_above` cumulative
identities, band co-suppression, score↔band co-null, all four era-coverage
structural facts, the 2024 math nulling, and the participation >1 era
restriction. Two invariants are real, verified to hold, and unenforced —
Required Fixes 1 and 2.

**v1 parity (executed verbatim)**:

```
DIFFERS from v1
  v1:  a14eac092eb92c4bb95129d294f4cc53008d699cf0ba8b91d71ac30b47d74740
  now: c86e5c76b237dd6028056f7bb5e9aae18002b86c389ab98d9feec06e402b6258
```

DIFFERS explained: all 35 per-year/detail parquet splits are identical to v1's
`gold-data-structure.md` (executed: "ALL 35 per-year/detail splits identical to
v1 gold-data-structure.md"; total 1,707,230 both sides), and v1's transform
used the same sentinel policies (2021 reconstruct / 2023 cap) and the same
0-1 participation scaling. The byte difference is the intentional
`target` → `indicator_target` column rename (v1 transform has
`"target": pl.Float64` / `.alias("target")`; renamed by commit 38f21e24
"refactor(naming): standardize dataset & column names across all contracts") —
a parquet schema change that alters the hash without altering any value. The
2.0.0 grain change (assessment_type dropped from the contract grain) is
contract metadata and does not touch parquet bytes. v1's "silent defensive
mean-aggregation" never fired (natural keys are unique in every file), so its
removal changes no values either.

## Cross-Era Consistency

- **Overlap years**: none — one file per year, 13 distinct years.
- **Cross-year NULL sweep (executed)**: the only ~100%-NULL-year flags are the
  four documented structural gaps, each pinned by a passing contract quality
  check: `assessment_type` NULL 2018+ (`assessment_type_era_coverage`),
  `pct_*_learner` NULL outside 2021-2022 (`learner_bands_only_2021_2022`),
  `indicator_target`/`ccrpi_flag` NULL outside 2018-2019/2023-2025
  (`indicator_target_flag_era_coverage`). No `INVESTIGATE` lines (no column
  NULL in every year); no era-localized rename signature. The elevated 2024
  `indicator_target` null rate (62.76% vs ~45% in sibling era-3 years) is
  source-driven: all 32,470 2024 math rows ship Target=`NA` (verified in
  bronze), pinned by `indicator_target_flag_2024_mathematics_null`.
- **Era-boundary level continuity** (state-level, demographic=`all`,
  indicator_score mean, executed): 2014 80.68 → 2015 58.58 → 2016 61.75 →
  2017 63.78 → 2018 65.26 → 2019 67.87 → 2021 59.88 → 2022 62.27 → 2023
  62.70 → 2024 65.47 → 2025 67.00. No >10x jumps. The two visible steps are
  both documented regime changes, not scale bugs: 2014→2015 is the CRCT→
  Milestones transition plus the Meets&Exceeds→Weighted-Proficiency metric
  change (Georgia's 2015 Milestones proficiency drop is public record), and
  2019→2021 is the COVID year plus the Achievement Rate metric change
  (participation collapsed to 0.655 statewide — faithful to bronze, documented
  in the contract). Within eras, means are stable (78.3-79.1 in 2012-2014;
  51.3-55.2 in 2015-2017; 56.4-58.8 in 2018-2019; 50.8-58.4 in 2021-2025).
- **Assessment-program continuity**: 2012-2014 CRCT (E/M) + EOCT (H); 2015-2017
  EOG (E/M) + EOC (H); subject sets match the documented era vocabularies
  (mathematics_1/2 only 2012-2014; algebra_i_coordinate_algebra and
  geometry_analytic_geometry only 2015-2017 — also consistent with the
  contract's data-derived `value_coverage` blocks).
- **Dedup**: no overlap years; tie-break never exercised (Risk 5 N/A).

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` raises on any missing expected bronze column before rename; final `select(STANDARD_COLUMNS)`; only documented exclusions (names, Grade Configuration) |
| Era routing correctness | PASS | Column-signature detection (not year ranges) with the 2024 `header_row=1` retry; signatures verified mutually exclusive (2021 fails era_5 on `INDICATOR SCORE`, 2022 fails era_4 on `ACHIEVEMENT RATE`); `files_processed` shows all 13 years in the documented eras |
| Filter logic logged+justified | PASS | Zero rows filtered in every year (bronze==gold); RTC pseudo-district rows kept and documented (allowlisted `state_special` district) |
| Normalization map completeness vs structure doc | PASS | All documented bronze values mapped (Step 2a); trailing-space `Science`/`Reading` stripped before mapping; `No Data` (absent from `SUPPRESSION_VALUES` by design) nulled at cast time per code comment |
| `strict=False` casts | PASS | Used only on metric columns where the residual non-numeric values are documented suppression strings; sentinel strings handled explicitly before casting; an unexpected sentinel in a policy-less era raises |
| Dedup keys + tie-break | PASS | Defensive only; collision guard precedes dedup; tie-break `sort_col="indicator_score"` prefers reported rows; 1.0 expansion proves nothing dropped |
| Year extraction | PASS | Filename year + SCHOOL YEAR column cross-check raises on mismatch; no string-parsed years (Risk 3 N/A) |
| §4b masks recorded (Step 5b) | PASS | No masks exist; manifest `masked_values` absent consistently; the 2 `reclassified` repairs are counted, reasoned, and contract-documented |
| Declared `value_min: 0` on key metric unenforced | MEDIUM | Fix 1 — no `indicator_score >= 0` quality check exists |
| 2021 score↔band formula narrated but unenforced | MEDIUM | Fix 2 — verified to hold on all 54,471 populated 2021 rows (max dev 0.005) yet not authored as a check |

## Required Fixes

### Fix 1: Author a non-negativity quality check for the key metric `indicator_score`
- **Severity**: MEDIUM
- **Issue**: `indicator_score` declares `unit: score` with `value_min: 0`, but
  no contract quality check enforces the lower bound. The emitter derives
  `within_range` checks only when both `value_min` and `value_max` are
  resolvable (src/utils/contract_emitter.py: `score`/`rating`/`percentile` →
  within `[value_min, value_max]` when bounds are resolvable), and this column
  deliberately declares no `value_max` (>100 is legitimate). The two authored
  score checks bound only above (`indicator_score_bounded_years` >100 in nine
  years; `indicator_score_structural_ceiling` >150). A negative score — e.g.
  from a future sign error in the sentinel-reconstruction arithmetic — would
  pass all 26 checks and the validator, while the served `value_min: 0`
  declaration (consumed by Data Explorer's y-axis) claims the bound.
- **Evidence**: executed `grep -n 'indicator_score < 0\|indicator_score_non_negative\|score >= 0' contracts/education/ccrpi_content_mastery.odcs.yaml` → `NO_LOWER_BOUND_CHECK_ON_INDICATOR_SCORE`. The 26-check quality list contains `indicator_score_bounded_years` and `indicator_score_structural_ceiling` but no lower-bound check. The data satisfies the bound today: manifest `min_val: 0.0` for `indicator_score` in all 13 years.
- **Location**: `_emit_contract_and_readme()` in `src/etl/education/georgiainsights/ccrpi_content_mastery/transform.py` — the `quality_checks=[…]` list.
- **Suggested fix**: Author `indicator_score_non_negative`:
  `SELECT COUNT(*) FROM {object} WHERE indicator_score IS NOT NULL AND indicator_score < 0` with `mustBe: 0`
  (dimension `accuracy`; description noting scores are rates weighted ≥ 0, min observed 0.0).

### Fix 2: Author the 2021 achievement-rate formula as a quality check
- **Severity**: MEDIUM
- **Issue**: The topic's central repair — reconstructing 1,772 `100.00+`
  sentinel rows as `0.5*developing + proficient + 1.5*distinguished` — rests on
  GaDOE's published weighting, which the transform's docstring verifies "on all
  52,699 numeric 2021 rows: max deviation 0.005". This score↔band
  component-total identity is exactly the class of cross-column invariant §15b
  says to author, and it holds in gold on every populated 2021 row today, but
  no quality check pins it. A future regression in band scaling, band column
  order, or the reconstruction weights would stay undetected as long as values
  remained within [0, 150] and the partition budgets. (The identity is
  2021-specific: in 2022 GaDOE caps the published Indicator Score at 100 and
  some cells are not band-derivable — verified below — so the check must be
  scoped to 2021 only.)
- **Evidence**: executed on gold — `2021: non-null score rows=54471, formula violations(>0.01)=0; max |score - formula| = 0.005000000000023874` (bands are 0-1, so the score-scale formula is `50*dev + 100*prof + 150*dist`). 2022 counter-evidence scoping the check: `2022: non-null score rows=61158, formula violations(>0.01)=13402, max 53.455`, and the max-deviation row is faithful to bronze — `708/0105, Asian/Pacific Islander, H, Science`: bronze bands `B 10.71 / D 0 / P 25 / DIST 64.29` with published `INDICATOR SCORE "67.98"` (the formula would give 121.435; sibling rows English/Math/Social Studies publish `100` where the formula exceeds 100 — the 2022 score is capped and not universally band-derivable). The contract narrates the 2021 formula only in prose (`indicator_score` description): `grep -n '50 \* pct_developing\|achievement_rate_formula\|0.5\*developing' contracts/education/ccrpi_content_mastery.odcs.yaml` hits only the description text (line 403).
- **Location**: `_emit_contract_and_readme()` in `src/etl/education/georgiainsights/ccrpi_content_mastery/transform.py` — the `quality_checks=[…]` list.
- **Suggested fix**: Author `achievement_rate_formula_2021`:
  `SELECT COUNT(*) FROM {object} WHERE year = 2021 AND indicator_score IS NOT NULL AND ABS(indicator_score - (50*pct_developing_learner + 100*pct_proficient_learner + 150*pct_distinguished_learner)) > 0.01` with `mustBe: 0`
  (dimension `consistency`; description citing GaDOE's published weighting verified on all numeric 2021 rows to 0.005 = half the last published decimal; the 0.01 tolerance covers 2-decimal publication rounding).

## Notes

- Contract `schema_hash`: `f8e9597e6cc0a0dc077c31b89d6bd3916db8ce038727fce0d8b670b651a8134e`; contract version 2.1.0; validation 21 pass / 0 fail / 0 warning; 26 contract quality checks pass; FK resolution 247 districts / 2,584 schools / 10 demographics.
- Freshness verdict: **STALE (mtime-only false positive from the 2026-07-18 bulk git refresh; override conditions verified)** — full evidence quoted in Validation Cross-Read above.
- 2022 Indicator Score methodology observation (surfaced, not a defect): gold republishes bronze verbatim (traced on the extreme rows), but the 2021 band-weighted formula does not describe 2022's published scores — of 61,158 populated 2022 rows, 41,104 match the formula within rounding (≤0.015), 2,304 of the large deviations are the structural 100-cap, and ~3,016 rows (e.g. the 708/0105 science row at 64.58% participation, published 67.98 vs formula 121.435) follow no derivable rule. No contract text claims a 2022 formula, so there is no contradiction; noted so consumers do not assume 2021-style derivability for 2022.
- Naming-drift note (documentation, not data): education CLAUDE.md's cross-topic table lists the canonical CCRPI target column as `target`, but the three target-bearing CCRPI topics (`ccrpi_content_mastery`, `ccrpi_graduation_rate`, `ccrpi_progress`) all emit `indicator_target` after the 38f21e24 naming standardization; the emitted contracts are mutually consistent and pass `canonical_vocabulary`. One side of the documentation should eventually be reconciled; no gold change needed.
- `read_loss`: 0 events (Excel whole-sheet reads, raw == parsed by construction). `reclassified`: 2 events, both verified in bronze (1,772 and 2,683 sentinel rows) and in gold (span [100.005, 150.0]; 2023 max exactly 100.0; 2023 rows at exactly 100.0 total 2,784 = 2,683 capped + 101 genuine).
- Suppression-marker accounting ties out end-to-end for 2025 as a sample year: bronze raw-string counts NA 19,610 + TFS 30,630 = 50,240 = manifest `indicator_score` 2025 `null_count` (50,240).
