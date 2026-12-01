# Data Review: enrollment_october_gender_race_ethnicity

**Date**: 2026-11-10
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This review covers the FY2027-1 refresh (the October 6, 2026 count, gold `year` 2027). The refreshed year matches bronze cell for cell: an independent rebuild of the 2027 District and School files gives 35,868 expected cells, and all 35,868 equal gold, with 19,099 `*` cells NULL and 0 extra or missing rows. Held years 2010-2026 did not change: their 51 parquet files hash to the approved baseline `8e1bad7b…`, and their manifest entries (row counts, metric stats, categorical maps, file rows and columns) match the production manifest on R2. The only difference is the era label, renamed from `era_1_2010_2026_fte_cycle1` to `era_1_2010_2027_fte_cycle1`. v1 parity **DIFFERS**, for two known reasons: the 2026-06-24 rename `student_count` → `num_students`, which was already explained in the previous review, and the new `year=2027` files. The contract text is accurate. The one Required Fix is LOW and covers the bronze document only: four statements in `bronze-data-structure.md` are no longer true, or never were. One LOW judgment call is carried forward.

## Manifest Verification

### Categorical map table

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| `gender` | 2 | 2 (`Female`, `Male`) | 0 | PASS |
| `race` | 7 | 7 (all seven bronze race/ethnicity column names) | 0 | PASS |

The refreshed manifest's `categorical_mappings` equals the production (pre-refresh) manifest's, key for key (`old == new: True`).

**2a Completeness.** The structure doc lists `Female`, `Male` and `Total`, plus seven race columns, across all 36 files. The FY2027-1 section says "no new categorical value (`Gender` is still `Female` / `Male` / `Total`)". Executed on the 2027 District and School files: `Gender values: ['Female', 'Male', 'Total']`, and the column lists in both files are identical to FY2026-1. `Total` is filtered out before `record_categorical`, by design, and its removal is recorded through `record_filtered` (45,420 rows in total, 2,563 of them in 2027). No documented value went unencountered.

**2b Correctness (every entry):**

| Column | Bronze → gold | Correct? |
|--------|---------------|----------|
| `gender` | `Female` → `female` | Yes |
| `gender` | `Male` → `male` | Yes |
| `race` | `Ethnic Hispanic` → `hispanic` | Yes. A non-overlapping bucket: the 2027 state Total sums to 1,345,462 for the six races plus 327,189 Hispanic, giving 1,672,651. That equals the `State-Wide Total` of the sibling `FTE Enrollment by Grade Fiscal Year2027-1 District.csv` (` ,State-Wide Total,1672651,…`), so the seven buckets partition total enrollment. |
| `race` | `Race AmericanIndian` → `native_american` | Yes |
| `race` | `Race Asian` → `asian` | Yes. Bronze has a separate `Race Pacific Islander` column in all 36 files (the split convention). |
| `race` | `Race Black` → `black` | Yes |
| `race` | `Race Pacific Islander` → `pacific_islander` | Yes |
| `race` | `Race White` → `white` | Yes |
| `race` | `Two or more Races` → `multiracial` | Yes |

**2c Contract cross-check.** `gold_values_produced` for `race` (7 values) and `gender` (`female`, `male`) equals the contract `enum` lists. The contract `value_coverage` row counts (asian 20,499; black 78,951; hispanic 64,933; multiracial 39,098; native_american 1,161; pacific_islander 694; white 72,620; female 137,820; male 140,136) equal the non-null counts queried from gold. PASS.

**2d Unmapped.** 0 / 0. PASS.

### 2e Asian / Pacific Islander conflation (Risk 1): PASS, split convention

The snippet was adapted to the `race` column, because this topic follows the race × gender two-column convention. Printed output:

```
demographic column present: False -> adapted to race
Race buckets present (state, year 2027 ): ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'white']
SPLIT: separate pacific_islander bucket -> bare Asian is Asian-only
state 2027 sum over 7 races x 2 genders = 1672651
rollup keys present in race column: NONE
```

Positive evidence: the 2027 state row is Asian 44,524 F / 47,238 M against Pacific Islander 862 F / 820 M, which are clearly separate populations.

### 2f Demographic mutual exclusivity (Risk 6): PASS, single convention

There is no `asian_pacific_islander` or other rollup in `race`, and no `all` or `total` in `gender`.

### Row-count reconciliation (3a)

Expected gold per year = `(bronze − bronze/3 Total rows) × 7 − 14 state twins`.

| Year | District rows | School rows | Bronze | Total dropped | Twins | `filtered_explicit` | Expected | Manifest gold | OK |
|-----:|------:|------:|------:|------:|---:|------:|------:|------:|:--:|
| 2010-2026 | (unchanged; see the per-year table in the prior review, every year identical in the refreshed manifest) | | 128,571 | 42,857 | 238 | 43,095 | 599,760 | 599,760 | OK |
| 2027 | 723 | 6,966 | 7,689 | 2,563 | 14 | 2,577 | 35,868 | 35,868 | OK |
| **All** | | | **136,260** | **45,420** | **252** | **45,672** | **635,628** | **635,628** | OK |

2027 by level (gold): 14 state, 3,360 district (14 × 240), and 32,494 school (14 × 2,321 System ID / school-code pairs). This is exactly the structure doc's "Expected gold for 2027: … 35,868 rows (14 state, 3,360 district, 32,494 school)". The expansion factor is 4.66485, the same as every earlier year. All 18 years are present (`year_gaps: []`).

**Held-year manifest diff** (refreshed manifest vs the production manifest on R2, generated 2026-10-28, read only):

```
old files 34 new files 36 added ['...Fiscal Year2027-1 District.csv', '...Fiscal Year2027-1 School.csv'] removed []
files_processed field diffs on held files: {('era', 'era_1_2010_2026_fte_cycle1', 'era_1_2010_2027_fte_cycle1')}
(no row_counts diffs for 2010-2026; no metric_stats diffs for 2010-2026)
categorical equal: True
```

**3b** The parquet rows sum to 635,628, equal to manifest `total_gold`. MATCH.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| filename `Fiscal YearYYYY-1` | `year` | MAPPED (cross-checked against preamble line 2; 2027: `… - Fiscal Year 2027-1 Data Report`) |
| `System ID` | `district_code` | MAPPED (`""` → NULL before zfill; 2027 has 549 three-digit and 171 seven-digit District-file rows; across 2010-2027, 185 + 75 = 260 codes, all resolving in the districts dimension) |
| `System Name` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `School ID` code prefix | `school_code` | MAPPED (2027: 0 non-state IDs fail `^\d{4}-`; 2,736 composite keys across all years resolve) |
| `School ID` name part | — | CORRECTLY EXCLUDED (dimension attribute) |
| `Gender` `Female` / `Male` | `gender` | MAPPED |
| `Gender` `Total` | — | CORRECTLY EXCLUDED (2027: `Total == F + M` on 927 + 7,053 fully published triples, 0 violations; no triple has a published Total with a suppressed component, so the drop loses no information) |
| 7 race/ethnicity counts | `num_students` × `race` | MAPPED (unpivot) |

**Contract prose fidelity (contradictions only).** I checked the served text against the bronze document and the data: `purpose` and `summary` ("2010-2027"), `year_range`, `available_years` (2010-2027), the `year` description (2026 = October 2025), `num_students` (">= 15 … across all 36 bronze files", "State-level cells are never suppressed"), `null_meaning` ("over 99.8% of school cells in every year; no school-level Pacific Islander cell is published in 2010, 2011, 2017-2021 or 2023"), the `race` partition statement, the `gender` Total statement, and the quality-check descriptions. **No contradiction found.**

- `null_meaning`, executed per year: the lowest school suppression shares are 0.99846 (American Indian, 2010) and 0.99869 (Pacific Islander, 2015). In 2027 they are 0.99935 (AI, 3 published cells) and 0.99978 (PI, 1 published cell). Years with 0 published school PI cells are exactly 2010, 2011, 2017-2021 and 2023, so 2027 correctly stays off that list.
- The `district_code` wording "7-digit code for state charters" is still imprecise but not refuted (Judgment Call 1, carried forward).

The bronze document itself carries four stale or wrong statements (Fix 1).

## Value-Level Spot Checks

Bronze rows were read as the transform reads them (skip the 4-line preamble, strip headers), without `* → NULL`, so the marker stays visible.

### Full reconciliation, 2027 (and 2026 as a control)

An independent rebuild (my own code, not the transform's) drops `Total`, unpivots the seven columns, maps `*` → NULL, and keeps one copy of the state twins after comparing them:

```
[2027] state twins District vs School unequal cells: 0 of 14
[2027] expected rows 35868; gold rows 35868
[2027] only in expected 0; only in gold 0; value mismatches 0      (null-safe comparison)
[2027] suppressed (*) expected cells 19099; gold NULL 19099
[2026] expected rows 35756; gold rows 35756
[2026] only in expected 0; only in gold 0; value mismatches 0
```

### 4a Extreme rows (2027)

- **Global max: 303,799, the state Male Black cell** (manifest 2027 `max_val` 303799.0). Bronze `…Fiscal Year2027-1 District.csv`:
  `"","State-Wide","Male","166532","2270","47238","303799","820","287599","45199"` (the School file's `"","State-Wide","State-Wide","Male",…` row is identical). Gold state male [hispanic, AI, asian, black, PI, white, multi] = `[166532, 2270, 47238, 303799, 820, 287599, 45199]`, and female = `[160657, 2163, 44524, 297032, 862, 269863, 44093]` against the bronze Female row `"160657","2163","44524","297032","862","269863","44093"`. All 14 **MATCH**; Total correctly absent.
- **Largest district cell: 667 Gwinnett, Hispanic Male = 31,627.** Bronze `"667","Gwinnett County","Male","31627","221","11996","28053","85","12674","4044"`; gold `667` male `[31627, 221, 11996, 28053, 85, 12674, 4044]`. **MATCH.**
- **Largest school cell: 7820120/0120 Georgia Cyber Academy, Black Male = 2,349.** Bronze `…"0120-Georgia Cyber Academy (Virtual)","Male","540","22","70","2349","*","1273","346"`; gold `[540, 22, 70, 2349, None, 1273, 346]`. **MATCH** (PI `*` → NULL).
- **Global min: 15** (manifest `min_val` 15; 363 gold cells equal 15 in 2027, 0 below). Bronze `"601","Appling County","0103-Appling County High School","Female","96","*","*","115","*","219","15"`; gold 601/0103 female `[96, None, None, 115, None, 219, 15]`, male `[108, None, None, 102, None, 249, 17]` against bronze Male `"108","*","*","102","*","249","17"`. **MATCH.** Bronze minima by column: District 15 in every column except PI 17; School 15 except AI 21 and PI 18 (as the structure doc says).

### 4b Ordinary traces (2027, including the new roster)

- **District 675 Henry County**: bronze `Female "2693","59","517","13322","*","2312","1201"` / `Male "2737","70","592","13508","17","2500","1234"`. Gold: hispanic 2693/2737, AI 59/70, asian 517/592, black 13322/13508, PI NULL/17, white 2312/2500, multiracial 1201/1234. **MATCH.**
- **New commission charter 7830653 Academy for Innovation in Medicine School** (district and school rows): bronze district `Female "*","*","*","67","*","*","*"`, `Male … "50" …`; school `0653-…` rows identical. Gold district and school: black 67 / 50, 12 NULLs each. **MATCH**; 7-digit code kept whole.
- **New state charter 7820621 Southern Rivers Completion High School**: every bronze cell is `*` in both files (`"7820621",…,"Female","*","*","*","*","*","*","*"`). Gold has 14 district and 14 school rows, all NULL. **MATCH.**
- **New school 605/0304 Baldwin Success Academy School** (one of the six pairs the dimension rebuild added): bronze `Female … "19" …` / `Male … "48" …` (black only). Gold black 19 / 48, other cells NULL. **MATCH.**
- **New school 667/1822 Murphy Middle School**: bronze `Female "99","*","21","250","*","66","15"` / `Male "105","*","15","229","*","93","32"`. Gold female `[99, None, 21, 250, None, 66, 15]`, male `[105, None, 15, 229, None, 93, 32]`. **MATCH.**
- **7820412/0412 Georgia Connections Academy** (the only published school PI cell in 2027): bronze `Female "507","21","99","1544","18","1506","372"` / `Male "433","*","95","1448","*","1280","319"`. Gold PI female 18, AI female 21, AI and PI male NULL. **MATCH.** The structure doc's "3 American Indian … and 1 Pacific Islander cell" holds: gold has AI at 7820120/0120 (25 F, 22 M) and 7820412/0412 (21 F), and PI only at 7820412/0412 (18 F).

### 4c Sentinel year-attribution (Risk 3): PASS

The year comes only from `FILENAME_PATTERN` and is cross-checked against `PREAMBLE_YEAR_PATTERN`, raising on any mismatch. 2027 preamble: line 2 `FTE Enrollment by Race/Ethnicity and Gender - Fiscal Year 2027-1 Data Report`, line 3 `" October 6, 2026 (FTE 2027-1)"`. Gold `year` 2027 = the fiscal year, consistent with every earlier year. No year appears in the data rows.

### 4d Aggregate feasibility screen (Risk 4): aggregates come from bronze; PASS

| Year | District cells | District < max school | District < visible school sum | District suppressed, school published | Fully published | Exact = school sum |
|---:|---:|---:|---:|---:|---:|---:|
| 2025 | 3,290 | 0 | 0 | 0 | 890 | 890 |
| 2026 | 3,318 | 0 | 0 | 0 | 913 | 913 |
| 2027 | 3,360 | 0 | 0 | 0 | 919 | 919 |

Every 2027 district has school rows. State < visible district sum: 0. State < visible school sum: 0. Coverage of the 2027 state cell by published district cells: black 0.9997-0.9998, white 0.9995-0.9996, hispanic 0.9987-0.9988, asian 0.986-0.989, multiracial 0.992-0.995, native_american 0.78, pacific_islander 0.59-0.65. These match the earlier years' shares, which reflect district-level suppression rather than error.

### 4e Dedup tie-break (Risk 5): PASS

The 2027 District-file and School-file state rows are identical (0 of 14 cells differ; bronze rows quoted under 4a). Gold keeps one copy, and 14 twins are recorded under `duplicate_state_rows_…` for 2027.

### 4f Suppression semantics: PASS

`*` is the only non-numeric value in either 2027 file (`non-numeric values in count columns: {'*'}`, both files). Traces: Henry County PI Female `*` → NULL; Southern Rivers, all 21 bronze cells in each file `*` → all 28 gold cells (14 district, 14 school) NULL. Publish/suppress patterns over (Female, Male, Total) in 2027:

- District: fff 697, ftf 28, tff 35, ttt 927.
- School: fff 8,441, ftf 461, tff 299, ttt 7,053.

No pattern has a published Total with a suppressed component, so dropping `Total` discards no published number in 2027 either.

## Validation Cross-Read

`_validation.json` (2026-11-11T02:48:48Z): `passed: true`, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` passes (54 files); `contract_quality_sql` passes all 10 checks; `grain_uniqueness` passes (`year, district_code, school_code, race, gender`); `foreign_keys`: `district_code -> districts: all 260 keys resolve`, `school_code -> schools: all 2736 keys resolve`; the three `geography_nulling` checks pass; `null_rate_spikes` passes. Freshness: transform mtime 02:48:27Z ≤ manifest 02:48:47Z ≤ validation 02:48:48Z (FRESH). `read_loss` is absent (0 events): 2027 District has 728 lines − 5 = 723 parsed, and School 6,971 − 5 = 6,966. `check_bronze_freshness.py`: `PASS: all 36 bronze file checksums match; no unanalyzed files`.

**schema_hash**: `ed137f9d5a165e37f018c7a89234153a59494127b5d164105adc5cf4ce6628f2`, unchanged; contract `version: 1.1.0`, correctly not bumped (no schema change).

**Transform diff** (`git diff`): prose only, as stated. The docstring and comment counts changed (34 → 36 files, 17 → 18 years, 123,666 → 131,646 triples, where 123,666 + 927 + 7,053 = 131,646), along with the contract description, summary and quality-check descriptions, plus the manifest era label. There is no logic change.

**5b §4b masking audit**: no `_null_*` helpers and no `masked_values` section, consistent with the docstring ("No section 4b masks"). N/A, PASS.

**5c §15b coverage**: the prior review's Judgment Call 1 was applied on 2026-09-05 (`14107a84`): `state_cell_not_below_district_sum`, `district_cell_not_below_school_sum` and `race_gender_partition_complete_every_geography` are now authored, alongside the floor, never-suppressed-state and state-partition checks. All pass with 2027 included. The exact district = Σ school identity (919 of 919 in 2027) stays unauthored. It is a source property, and the one-sided checks cover the defect direction. No new invariant arrives with the refresh. PASS.

**5d v1 parity**, verbatim:
```
key present in v1 baseline: True
DIFFERS from v1
  v1:  e3ad1be5b8a96cf8b48e1828daca3a9a61fa3c8a9d395aa069c99f68d1766882
  now: 4c301ad9615fc6159a3ae9126c3a24087a78a5d6de663e9609ce9bcd2769c081
```
**Explained.** The held years 2010-2026 hash to `8e1bad7b76208808f2521383986a8f096e340d3f8477a42437d38d5094f052e3`, which is the approved baseline in `topic-status.yaml`. The prior review traced that baseline's difference from v1 to the `student_count` → `num_students` rename (commit `38f21e24`, 2026-06-24) and found no value change. The rest of the difference is the three new `year=2027` files. Not a data finding.

## Cross-Era Consistency

Single era (`era_1_2010_2027_fte_cycle1`). The FY2027-1 headers are identical to FY2026-1, stray whitespace included (` Gender` with 1 space in District, `  Gender` with 2 in School, `  Two or more Races ` with a trailing space). No overlap years exist; the only duplicates are the within-year state twins (identical in 2027).

**3c cross-year NULL sweep**, verbatim: `no flags`.

**3d level continuity.** State totals: … 1,744,662 (2025) → 1,715,031 (2026) → **1,672,651 (2027)**. The year-over-year ratio is 0.9753, the largest single-year decline in the series (2021: 0.9776). It is not a scale or parsing signature: it is not a >10× jump or a one-year step that reverts. It is the publisher's figure, for four reasons:

1. It equals the sibling GaDOE FY2027-1 enrollment-by-grade `State-Wide Total` exactly (1,672,651).
2. The March 2026 count (`…Fiscal Year2026-3 District.csv`, state Total sums to 1,702,086) shows the decline already under way between October 2025 and October 2026.
3. The decline is broad. 180 districts fell and 55 grew. The largest drops are Gwinnett −5,229, DeKalb −3,271, Cobb −2,933, Fulton −2,438 and Clayton −2,110. Jenkins County fell 2,756 → 1,119 when its virtual school 682/0202 left the roster.
4. It runs across races: white 0.9665, black 0.9747, hispanic 0.9740, asian 0.9967, while multiracial (1.0161) and native_american (1.0324) grew.

This is a real-world change worth knowing (Hispanic enrollment fell for the second year after years of growth), not a defect.

**Roster changes (2026 → 2027), executed**:
- Districts: 237 → 240. New: 7820621, 7830653, 7830654, 7830655. Gone: 7830645 (Zest Preparatory; its 2024-2026 gold rows are unchanged).
- School pairs: 2,316 → 2,321, with 18 new and 13 gone. These lists match the structure doc's FY2027-1 section exactly.
- All 240 districts and 2,321 pairs in 2027 gold resolve in the rebuilt dimensions. The new 7-digit codes are typed 7820621 → `state_charter` and 7830653/4/5 → `commission_charter`.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `require_race_columns` + `base_required` guards; the 2027 columns are identical to earlier years. |
| Era routing | PASS | Single era; the filename pattern matched both 2027 files; preamble title and year verified. |
| Filter logic logged + justified | PASS | 2027 Total drop of 2,563 (= 7,689 / 3) plus 14 twins recorded; `filtered` 0. |
| Normalization map completeness | PASS | 9/9 entries; unmapped 0. |
| `strict=False` casts | PASS | `*` is the only non-numeric value in 2027 (both files). |
| Dedup keys + tie-break | PASS | 2027 twins identical; the collision guard ran. |
| Year extraction | PASS | 2027 filename year = preamble year. |
| §4b masks (5b) | N/A | None, and none needed. |
| Geography nulling / zfill | PASS | 7-digit codes preserved (75 across all years); `State-Wide` → NULL. |
| Held-year stability | PASS | 2010-2026 gold byte-identical to the approved baseline; manifest entries unchanged except the era label. |

## Required Fixes

### Fix 1: Correct four statements in bronze-data-structure.md that are not true now
- **Severity**: LOW
- **Issue**: The bronze document (not served; gold and the contract are correct) contains statements that the refresh or earlier work made false, or that were never true. Readers and future refresh agents work from this document.
- **Evidence**:
  - (a) Lines 543-551, "Dimension coverage": "Not in the districts dimension: `7820621` … Not in the schools dimension (6 pairs) … the gold FK-integrity check fails on them until the education dimensions are rebuilt". The dimensions have since been rebuilt. Executed: `2027 gold district codes 240 missing from dim 0`; `2027 gold school pairs 2321 missing from dim 0`; `_validation.json` `foreign_keys`: "all 260 keys resolve", "all 2736 keys resolve".
  - (b) Line 562 (Corrections): "Actual gold column order: `year`, `district_code`, `school_code`, `race`, `gender`, `student_count`". Gold, the contract and the manifest name the metric `num_students` (the §16 rename on 2026-06-24). The Gold Schema Classification table (lines 453-462) and line 348 also still say `student_count`.
  - (c) Line 184: "Any (race, geography, gender) cell with a true count below 16 is suppressed with `*`". The floor is 15: 15 is published (363 gold cells equal 15 in 2027, 0 below), and the same document's line 348 says "< 15 (inclusive lower bound 15 verified)".
  - (d) Line 322: "7-digit charter-system / state-specialty codes (71 distinct)", an unscoped count. With 2027 there are 75 (the refresh section itself says "75 distinct 7-digit codes (71 through 2026, plus 4 new)").
- **Location**: `data/bronze/education/georgiainsights/enrollment_october_gender_race_ethnicity/bronze-data-structure.md` (not transform.py).
- **Suggested fix**: (a) Add a dated line to "Dimension coverage": the districts and schools dimensions were rebuilt on 2026-11-10 and now carry 7820621 and the six pairs; the FK check passes (260 district codes, 2,736 school keys). (b) Add a Corrections entry saying the metric is `num_students`. (c) Change "below 16" to "below 15". (d) Scope the line 322 count ("through 2026") or update it to 75.

## NEEDS_JUDGMENT

### Judgment Call 1: `district_code` description calls every 7-digit code a "state charter" (carried forward)
- **Severity if confirmed**: LOW
- **Suspicion**: The served description "7-digit code for state charters" (REST schema, MCP `describe_dataset`, Data Talk grounding) is broader than the data supports. The districts dimension types this topic's 75 seven-digit codes as 50 `commission_charter`, 22 `state_charter` and 3 `state_school`. In 2027 alone the 57 codes are 42 `commission_charter` and 15 `state_charter`. The 4 new codes (1 `state_charter`, 3 `commission_charter`) do not change the picture.
- **Evidence available**: a join of gold `district_code` to `data/gold/education/_dimensions/districts.parquet` (output above). The bronze doc calls them "charter-system / state-specialty codes".
- **Why uncertain**: The prior review (2026-09-03) raised this, and the 2026-09-05 fix batch did not adopt it. The wording is domain boilerplate used in 4 transforms, so it may be intentional (Georgia calls SCSC-authorized schools "state charter schools"), and `district_type` is already served through the join.
- **Location**: `_emit_contract_and_readme` → `columns[1]["description"]` in `transform.py`.
- **If confirmed, suggested fix**: Two options. (1) Leave as is (prose only, no version bump). (2) Reword it to "7-digit code for state charter schools (State Charter Schools Commission and other state-authorized charters) and state schools; see `district_type` in the districts dimension", in this topic or domain-wide.

## Notes

- **schema_hash** `ed137f9d…6628f2`, contract `version 1.1.0`, validation 24/0/0, `read_loss` 0 events, no `masked_values`, `unmapped_count` 0/0.
- **Approval follow-up (human)**: the full-topic hash is now `4c301ad9615fc6159a3ae9126c3a24087a78a5d6de663e9609ce9bcd2769c081` against the approved `8e1bad7b…`. `check_approved_topics.py` will report drift until `/approve-topic` is re-run. The held-year subset hashes to the old baseline exactly.
- **Search index follow-up**: the contract `purpose` and `summary` text changed (2010-2026 → 2010-2027), which changes the topic's search text. Per the root CLAUDE.md, the embedding index needs `scripts/build_search_index.py --publish` before this ships.
- **Risk hypotheses**:
  - 1 PASS (split convention; 2027 state sum 1,672,651).
  - 2 PASS (`no flags`).
  - 3 PASS (2027 filename year = preamble year).
  - 4 PASS (screen: 0 impossible aggregates; 919/919 exact in 2027).
  - 5 PASS (2027 twins 0/14 differ).
  - 6 PASS (single convention).
  - 7 PASS (9/9 entries).
- **Dimension observations (outside this topic, for the dimension owner)**: all 18 new 2027 school pairs carry `active = false`, as the dimension's rule requires, because the SY 2025-26 NCES snapshot does not list them as open. Title-casing gives "Academy For Innovation In Medicine School" and "Georgia Digital School At Thomasville City" against bronze "Academy for Innovation in Medicine School" and "…at Thomasville City". Neither affects this fact table.
- **Production manifest read**: the pre-refresh manifest was copied read-only from `r2:georgia-data-gold/education/enrollment_october_gender_race_ethnicity/_transform_manifest.json` into a scratch directory for the held-year diff. Nothing was written to R2.
- **Scratch scripts** for the full reconciliation and screens (`recon2027.py`, `inv2027.py`, `screen.py`) live in the session scratchpad, not in the repo.
