# Data Review: certified_personnel_compensation

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This refresh adds gold year 2025 (school year 2024-25), and gold matches bronze exactly. I rebuilt the table from the raw CSVs without the shared helper or the transform (read as strings, filter `DATA_CATEGORY == 'Positions'`, pivot). The rebuild matches all 124,034 gold rows and all 496,136 metric cells with zero differences, including the 8,455 rows of 2025. The 42 parquet files for 2011-2024 are byte-identical to the pre-refresh snapshot. All 7 categorical map entries are semantically correct. The 2024-25 source drops district rows for 30 of 233 districts, and gold carries that through exactly. v1 parity: **N/A, no v1 baseline** for this topic id. The gold hash now differs from the approved baseline, as expected with a new year, so `/approve-topic` is needed.

There are two Required Fixes, both in the served prose.

1. The contract calls the 112 sub-$5,000 salary cells "published values". 108 of them are a ~1/100-scale source unit error at 7 state/commission charter districts. Example: Georgia Cyber Academy teachers were $38,681.49 on 360 FTE in 2017, $395.69 on 387 FTE in 2018, and $40,680.74 on 393 FTE in 2019. Odyssey Charter School dropped from $37,948.91 in 2015 to $368.74 in 2016 and has stayed at that scale through 2025's $543.26.
2. `purpose` says district figures exist for every district.

I recommend masking those cells, but it changes approved gold, so it is Judgment Call 1.

## Manifest Verification

### Categorical map table

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| `employee_type` | 3 | 3 (`Administrators`, `PK-12 Teachers`, `Support Personnel`) | 0 | PASS |
| `measure_column` (Positions label → gold metric column) | 4 | 4 (`Average Annual Salary`, `Average Contract Days`, `Average Daily Salary`, `Number`) | 0 | PASS |

**2a Completeness.** The bronze doc lists the same 3 employee types and 4 `Positions` labels for 2024-25 ("the same 27 labels, … the same 3 values … No new value"). Both sets equal `bronze_values_seen`. I scanned all 15 files independently:

- every file carries exactly the 7 `DATA_CATEGORY` families;
- the Positions labels are exactly the 4, and the employee types exactly the 3;
- 0 non-numeric Positions `MEASURE` values;
- 0 duplicate (year, geography, employee_type, label) cells;
- 0 cells missing any of the 4 labels;
- 0 rows with district `ALL` and a real school code.

**2b Correctness (every entry):**

| Column | Bronze → Gold | Correct? |
|---|---|---|
| `employee_type` | `Administrators` → `administrators` | Yes, same group |
| `employee_type` | `PK-12 Teachers` → `pk_12_teachers` | Yes, punctuation only |
| `employee_type` | `Support Personnel` → `support_personnel` | Yes, same group |
| `measure_column` | `Number` → `fte_positions` | Yes. It is an FTE count, not a headcount: fractional values (2025 min 0.05, e.g. Baker 604/0183 administrators `.05`), and the 2025 state teacher `Number` 123,511.82 is below the 124,887 gender headcount the bronze doc reports. |
| `measure_column` | `Average Annual Salary` → `avg_annual_salary` | Yes (USD, `unit: currency`) |
| `measure_column` | `Average Daily Salary` → `avg_daily_salary` | Yes (USD, `unit: currency`) |
| `measure_column` | `Average Contract Days` → `avg_contract_days` | Yes (days, no unit; [0, 366] authored check) |

**2c Contract cross-check.** The `employee_type` contract enum (`administrators`, `pk_12_teachers`, `support_personnel`) equals `gold_values_produced`. `measure_column` values are column names, not an enum; the 4 produced names equal the 4 metric properties in the contract.

**2d Unmapped.** 0 for both columns.

**2e Asian/PI conflation: N/A.** There is no `demographic` column and no race metric. The race labels belong to the sibling `certified_personnel_composition`.

**2f Mutual exclusivity: N/A.** There is no demographic axis.

### Row-count reconciliation

Positions rows = bronze − `sibling_family_rows_served_by_other_split_topics`. Gold = Positions rows / 4 (pivot). The factor is 1/27 in every year.

| Year | Bronze | Sibling-family filtered | Positions rows | Gold (manifest) | Gold (parquet) |
|---|---:|---:|---:|---:|---:|
| 2011 | 220,347 | 187,703 | 32,644 | 8,161 | 8,161 |
| 2012 | 220,725 | 188,025 | 32,700 | 8,175 | 8,175 |
| 2013 | 217,566 | 185,334 | 32,232 | 8,058 | 8,058 |
| 2014 | 218,160 | 185,840 | 32,320 | 8,080 | 8,080 |
| 2015 | 220,833 | 188,117 | 32,716 | 8,179 | 8,179 |
| 2016 | 221,130 | 188,370 | 32,760 | 8,190 | 8,190 |
| 2017 | 222,021 | 189,129 | 32,892 | 8,223 | 8,223 |
| 2018 | 222,966 | 189,934 | 33,032 | 8,258 | 8,258 |
| 2019 | 223,425 | 190,325 | 33,100 | 8,275 | 8,275 |
| 2020 | 224,127 | 190,923 | 33,204 | 8,301 | 8,301 |
| 2021 | 225,315 | 191,935 | 33,380 | 8,345 | 8,345 |
| 2022 | 226,638 | 193,062 | 33,576 | 8,394 | 8,394 |
| 2023 | 227,583 | 193,867 | 33,716 | 8,429 | 8,429 |
| 2024 | 229,797 | 195,753 | 34,044 | 8,511 | 8,511 |
| **2025** | **228,285** | **194,465** | **33,820** | **8,455** | **8,455** |

Totals: bronze 3,348,918, gold 124,034 (the parquet sum equals the manifest `total_gold`). The 2025 gold count of 8,455 equals the bronze doc's "8,455 cells × 27 rows". By detail level, 2025 has 3 state, 605 district and 7,847 school rows, against 3 / 692 / 7,816 in 2024. Every (year, detail level) count equals the rebuild from bronze.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `#RPT_NAME` | — | CORRECTLY EXCLUDED: constant `CERTIFIED_PERSONNEL`, asserted per Era 1 file |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED: `2024-25` → 2025; one value per file, asserted; matches the filename year |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED: `ALL` → NULL before zfill; 3- and 7-digit codes kept |
| `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED: dimension attribute |
| `INSTN_NUMBER` | `school_code` | MAPPED: `ALL` → NULL; uniformly 4 characters |
| `INSTN_NAME` | — | CORRECTLY EXCLUDED: dimension attribute |
| `GRADES_SERVED_DESC` | — | CORRECTLY EXCLUDED: never selected by `_transform_file`. The literal `N/A` on 26,541 lines of the 2025 file (`grep -c '"N/A"'` = 26541, matching the bronze doc) has **no gold effect**; the rebuild, which never reads the column, matches gold exactly. |
| `DATA_CATEGORY` | — (row filter) | CORRECTLY EXCLUDED as a column: filter `== 'Positions'`; the other 6 families are served by the sibling topics; a new family hard-stops the reader |
| `DATA_SUB_CATEGORY` | pivot → 4 metric columns | MAPPED (map above) |
| `EMPLOYEE_TYPE` | `employee_type` | MAPPED |
| `MEASURE` | `fte_positions`, `avg_annual_salary`, `avg_daily_salary`, `avg_contract_days` | MAPPED: Float64 cast, no masking |

Every gold column traces to bronze; nothing is fabricated. The bronze doc's Gold Schema Classification still describes the retired long-shape parent. Its column roles hold for this pivoted sibling, and the doc itself names the pivot as the alternative layout.

**Contract prose fidelity.** I checked these claims against the bronze doc and gold, and all hold:

- year span 2010-11 through 2024-25;
- no suppression markers;
- 7-digit codes from 2012 onward;
- observed days [30, 260] overall and [93, 260] in 2025;
- max annual $250,831.94 overall and $216,680.02 in 2025;
- max daily $2,764.56;
- 112 sub-$5,000 cells, 110 of them at 7-digit districts and 57 at `7820110`;
- 5 zero-salary cells (2011, 2012 ×2, 2013, 2023);
- 30 of 233 districts with no district rows in 2025, 6 in 2018 and 2 in 2019.

One assertion is refuted: `purpose` says the source publishes the measures for "every … school district" (Fix 2). The served text on the sub-$5,000 cells is accurate on counts, but it mischaracterizes what the values are (Fix 1).

## Value-Level Spot Checks

The full rebuild found 0 mismatches in 496,136 cells. The traces below quote the bronze values behind the extremes and one ordinary entity per era.

### 4a Extreme rows (global and 2025)

| Trace | Bronze (file, values) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global and 2025 max `fte_positions` | `certified_personnel_2025.csv`, `2024-25, ALL, All Column Values, ALL, Positions, Number, PK-12 Teachers, 123511.82` (annual 71558.37, daily 376.01, days 190.31) | state row, both geo keys NULL | 2025 · NULL · NULL · pk_12_teachers · 123511.82 / 71558.37 / 376.01 / 190.31 | MATCH |
| Global min `fte_positions` | `certified_personnel_2011.csv`, `2010-11, 660, Fulton County, 6414, North Metro GNETS Program, Number, Support Personnel, 0.01` (40804.07 / 214.76 / 190) | pass through | 2011 · 660 · 6414 · support_personnel · 0.01 / 40804.07 / 214.76 / 190.0 | MATCH |
| 2025 min `fte_positions` | `2024-25, 604, Baker County, 0183, Baker County Learning Academy, Number, Administrators, .05` (96500 / 419.57 / 230) | `.05` → 0.05 | 2025 · 604 · 0183 · administrators · 0.05 / 96500.0 / 419.57 / 230.0 | MATCH |
| Global max `avg_annual_salary` | `certified_personnel_2017.csv`, `2016-17, 731, Taliaferro County, 0102, …, Average Annual Salary, Administrators, 250831.94` (FTE 0.37, daily 1121.98, days 223.56) | pass through | 2017 · 731 · 0102 · administrators · 0.37 / 250831.94 / 1121.98 / 223.56 | MATCH |
| Global min `avg_annual_salary` / `avg_daily_salary` | `certified_personnel_2011.csv`, `2010-11, 604, Baker County, 8010, Central Office, Average Annual Salary, Administrators, 0` (daily 0, days 230, Number 1) | real 0.0 | 2011 · 604 · 8010 · administrators · 1.0 / 0.0 / 0.0 / 230.0 | MATCH |
| 2025 max `avg_annual_salary` | `2024-25, 752, Webster County, 8010, Central Office, Average Annual Salary, Administrators, 216680.02` (Number `.5`, daily 942.09, days 230) | pass through | 2025 · 752 · 8010 · administrators · 0.5 / 216680.02 / 942.09 / 230.0 | MATCH |
| 2025 min `avg_annual_salary` / `avg_daily_salary` (Odyssey) | `certified_personnel_2025.csv` lines 218226–218229: `"…","7820110","State Charter Schools- Odyssey Charter School","0110","Odyssey Charter School",…,"Positions","Average Annual Salary","PK-12 Teachers","543.26"` / `"Average Contract Days",…,"180.86"` / `"Average Daily Salary",…,"3"` / `"Number",…,"34.47"` | pass through (no mask) | 2025 · 7820110 · 0110 · pk_12_teachers · 34.47 / 543.26 / 3.0 / 180.86 | MATCH (value suspect, see Fix 1 / JC1) |
| Odyssey 2025, other groups | lines 218222–218225 administrators `1018.85` / `154.67` / `6.59` / `1.98`; lines 218230–218233 support `599.62` / `185` / `3.24` / `3` | pass through | administrators 1.98 / 1018.85 / 6.59 / 154.67; support 3.0 / 599.62 / 3.24 / 185.0 | MATCH |
| Global max `avg_daily_salary` / min `avg_contract_days` | `certified_personnel_2018.csv`, `2017-18, 699, Meriwether County, 0100, Unity Elementary School (PK-5), Average Daily Salary, Administrators, 2764.56` (annual 82936.92, days 30, Number 2) | pass through | 2018 · 699 · 0100 · administrators · 2.0 / 82936.92 / 2764.56 / 30.0 | MATCH |
| 2025 max `avg_daily_salary` / min `avg_contract_days` | `2024-25, 733, Taylor County, 0104, Taylor County Primary School, Average Daily Salary, Administrators, 1339.02` (annual 124529.1, days 93, Number `.49`) | pass through | 2025 · 733 · 0104 · administrators · 0.49 / 124529.1 / 1339.02 / 93.0 | MATCH |
| Global max `avg_contract_days` | `certified_personnel_2011.csv`, `2010-11, 601, Appling County, 0109, Baxley Wilderness Institute, Average Contract Days, Administrators, 260` (52000 / 200 / 0.5) | pass through | 2011 · 601 · 0109 · administrators · 0.5 / 52000.0 / 200.0 / 260.0 | MATCH |
| 2025 max `avg_contract_days` | `2024-25, 799, State Schools, 1893, Atlanta Area School for the De…, Average Contract Days, Administrators, 260` (103968.1 / 399.88 / 3) | school row of a district with no 2025 district row | 2025 · 799 · 1893 · administrators · 3.0 / 103968.1 / 399.88 / 260.0 | MATCH |

### 4b Ordinary traces (one per era)

| Era | Bronze | Gold | Verdict |
|---|---|---|---|
| Era 2 (2011-2022), school | `certified_personnel_2016.csv` lines 182775–182778: `"2015-16","741","Troup County","0189","Long Cane Elementary School","Positions","Average Annual Salary","PK-12 Teachers",51320.63` / `…Average Contract Days…,190` / `…Average Daily Salary…,270.11` / `…Number…,32` | 2016 · 741 · 0189 · pk_12_teachers · 32.0 / 51320.63 / 270.11 / 190.0 | MATCH |
| Era 2, state | lines 221088–221091: `"2015-16","ALL","All Column Values","ALL",…,"Average Annual Salary","PK-12 Teachers",54215.23` / `190.44` / `284.68` / `112173.19` | 2016 · NULL · NULL · pk_12_teachers · 112173.19 / 54215.23 / 284.68 / 190.44 | MATCH |
| Era 1 (2023-2025), 2025 school | `certified_personnel_2025.csv` lines 163848–163851: `"CERTIFIED_PERSONNEL","2024-25","710","Paulding County","0210","Sara M. Ragsdale Elementary",…,"Average Annual Salary","PK-12 Teachers","74040"` / `"187.2"` / `"395.5"` / `"49"` | 2025 · 710 · 0210 · pk_12_teachers · 49.0 / 74040.0 / 395.5 / 187.2 | MATCH |
| Era 1, 2025 district | lines 165522–165525: `"…","710","Paulding County","ALL","All Column Values",…,"Average Annual Salary","PK-12 Teachers","77842"` / `"187.47"` / `"415.23"` / `"2143.27"` | 2025 · 710 · NULL · pk_12_teachers · 2143.27 / 77842.0 / 415.23 / 187.47 | MATCH |

### 4c Sentinel year attribution: N/A

`year` comes only from `LONG_SCHOOL_YEAR`. There is one value per file, asserted, and it is cross-checked against the filename (2025 file → `2024-25` → 2025). No row value carries a year.

### 4d Aggregate-row reconciliation (aggregates come from bronze; feasibility screen, all 15 years)

- No district FTE is below its largest school's FTE.
- No district FTE is more than 2% below its school sum (min ratio 0.994).
- 76 (year, district, employee_type) groups have district FTE more than 2% above the school sum (max ratio 1.38; 2 groups in 2025). These are positions carried only on the district row, matching the contract's `non_additive` declaration on `school_code` for `fte_positions`.
- No district salary lies below the bound implied by its school rows.
- In the 9,121 groups whose school FTE covers the district FTE within 0.5%, the FTE-weighted school salary reproduces the district average within [0.9988, 1.0008]. In 2025 that is 603 groups, within [0.99985, 1.00019].
- **State vs districts, 2025:** state FTE equals Σ district FTE plus Σ school FTE of the districts that have no district row, within 0.002%. Teachers: 121,612.69 + 1,899.19 = 123,511.88 against the published 123,511.82. The same holds in 2018 and 2019.
- The FTE-weighted salary ratio is 1.0000 in every year.
- So the 2025 district-row gap loses nothing at state level.
- The published district and state averages are FTE-weighted means that already include the mis-scaled charter cells (JC1).

### 4e Dedup tie-break: N/A

Each file covers one school year and the years don't overlap. There are 0 duplicate bronze cells and dedup removed 0 rows.

### 4f Suppression semantics: N/A

The Positions family has no suppression markers in any of the 15 files (0 unparseable `MEASURE` values). All four metrics have 0 NULLs.

### 2025 district-row gap (passthrough check)

Gold 2025 has school rows for 233 districts and district rows for 203. The 30 missing are exactly the bronze doc's list:

`7820108, 7820110, 7820120, 7820412, 7820612, 7820613, 7820614, 7820615, 7820616, 7820618, 7820620, 7830103, 7830210, 7830410, 7830610, 7830612, 7830613, 7830614, 7830617, 7830618, 7830619, 7830621, 7830624, 7830625, 7830627, 7830628, 7830636, 7830648, 7830649, 799`

Also:

- No gold district row exists without school rows (so nothing was synthesized).
- 4 districts publish only 2 employee types (605 = 203 × 3 − 4).
- In other years the gap is 6 in 2018 (`7820618`, `7830615`–`7830619`), 2 in 2019 (`7830620`, `7830621`) and 0 elsewhere.
- In 2025 the 25 single-school districts that still publish district rows match their one school row exactly in 69 of 69 (district, employee_type) groups.

## Validation Cross-Read

- `_validation.json`: `passed: true`, 24 pass / 0 fail / 0 warning, timestamp 2026-10-25T00:39:40Z. `contract_parquet_schema` (45 files), `contract_quality_sql` (7 checks), `grain_uniqueness`, `foreign_keys` and all three `geography_nulling` checks pass. `null_rate_spikes` and `tidy_format` give no warnings.
- `schema_hash` is `e00ffea94b1d4b03140629f26a99507e7706e7891fb5a99220f7cbe8a6e2a654`, unchanged from the pre-refresh contract. The contract diff touches only prose, example-query years, `value_coverage` rows, `year_range` and `available_years`. `version` stays 1.0.0, which is correct because the schema did not change.
- **§4b masking audit:** there are no `_null_*` helpers, and `masked_values` and `read_loss` are absent (0 events). The transform keeps the sub-$5,000 cells on the "extreme-but-conceivable → preserve + document" path. §4b requires that path to document "why it is suspect" plus the gold row identifiers, and to surface the rows through a sanity warning in the transform. The contract instead calls them "likewise published values, preserved", gives no identifiers, and there is no warning. That is Fix 1; whether to mask is JC1.
- **§15b coverage:** the authored checks cover the day range, annual = daily × days, 3 state rows per year, and no NULL metrics. Two invariants that hold in every row today are unauthored, as already noted in the 2026-09-03 review: `fte_positions > 0` (overall min 0.01, 2025 min 0.05) and district FTE ≥ max school FTE (0 violations). See JC4.
- **v1 parity (verbatim):**
  ```
  v1 entry present: False | parent present: True
  DIFFERS from v1
    v1:  None
    now: b9f40c0add1ea8322e3f7f362148453a5affa991ce1ccfa54e45e7b878bbca09
  ```
  → **N/A, no v1 baseline** for this topic id; the baseline only has the retired 27-label parent `education/gosa/certified_personnel`, which is not comparable. The current hash also differs from `approved_gold_sha256` `4a15eb1f…dfedd0c` in `topic-status.yaml`. That is expected and fully explained: the `year=2025` partition was added, and 2011-2024 are byte-identical to the snapshot. Re-run `/approve-topic` after review.

## Cross-Era Consistency

- **Regression (2011-2024):** all 42 parquet files (14 years × schools / districts / states) are SHA-256 identical to the pre-refresh snapshot. Row counts per (year, detail level) match in 42 of 42. The natural-key join gives 0 keys only in the snapshot, 0 only in current gold, and 0 value differences in all 4 metrics. The schemas are identical.
- **Era boundary (2022 → 2023) and 2024 → 2025:** state-row adjacent-year ratios for all 3 employee types and 4 metrics range from 0.982 to 1.08, with no flags. In 2025 the annual salary rose 5.2% for administrators, 6.0% for teachers and 8.0% for support staff; FTE rose 2.1%, 0.6% and 0.02%; contract days changed by at most 0.4%.
- **Cross-year NULL sweep:** no metric has a NULL in any year. Geography NULLs follow detail level exactly (state rows 100% / 100%, district rows `school_code` 100%, school rows 0%).
- **Entity-level scale breaks:** this is the JC1 evidence. There are 60 adjacent-year salary steps of more than ×20 or less than ×0.05, all at 8 charter districts and nowhere else: `7820110`, `7820119`, `7820120`, `7820212`, `7820512`, `7820616`, `7830613`, `7830619`. For 7 of them the ratios are 0.007–0.011 down and 83–126 up, with FTE and contract days stable.
- **Overlap years:** none.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_transform_file` selects columns explicitly; dropped are `#RPT_NAME` (asserted), `GRADES_SERVED_DESC`, and the two name columns |
| Era routing correctness | PASS | Manifest: 2011–2022 → `era_2_2011_2022_base`, 2023–2025 → `era_1_2023_2025_rpt_name`; the 2025 file has the same 11 columns as 2024 |
| Filter logic logged + justified | PASS | Positions only; 194,465 rows in 2025 (2,852,782 overall) recorded as sibling-family rows; the new `KNOWN_DATA_CATEGORIES` stop passes (all files carry the 7 families) |
| Normalization map completeness | PASS | 3/3 employee types and 4/4 Positions labels; a new label fails the `"99999999"` sentinel guard |
| `strict=False` casts | PASS | `MEASURE` only; 0 unparseable values; `compensation_metrics_never_null` would catch a future marker |
| Dedup keys + tie-break | PASS | Collision guard first; 0 duplicate cells; 0 rows removed |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` single value asserted; filename agrees |
| District-row passthrough (2025) | PASS | 605 district rows = bronze; the 30 absent districts match the bronze doc; nothing synthesized |
| §4b masking / preserve path (5b) | FLAG | No mask. The preserve path lacks §4b's "why suspect + identifiers + sanity warning" (Fix 1); mask decision is JC1 |
| Reconciliation check tolerance | FLAG (LOW) | Fixed $5 has $0.02 margin; a rounding-derived bound fits every row (JC3) |

## Required Fixes

### Fix 1: Served prose presents the sub-$5,000 salary cells as real salaries; 108 of 112 are a ~1/100-scale source unit error
- **Severity**: MEDIUM
- **Issue**: The `avg_annual_salary` description says "very low positive averages (under $5,000, 112 cells in 2011-2025, almost all at state charter schools) are likewise published values, preserved". `avg_daily_salary` and `limitations` say nothing about them. The transform docstring argues they are "internally consistent (annual = daily x contract days) and recur at the same entities, so they are extreme-but-published". Neither argument holds:
  - The daily figure is just annual ÷ days, so a mis-scaled annual gives a consistent mis-scaled daily.
  - Recurrence at the same entities points to a persistent entity-level reporting error, not legitimacy.

  108 of the 112 cells, at 7 charter districts, are about 1/100 of the same school's salary in adjacent years at similar FTE and contract days. The served text tells MCP and Data Talk these are real figures, so "Odyssey Charter School PK-12 teachers averaged $543.26 a year in 2024-25" would be stated as a cited fact, and these cells would top any "lowest-paid" ranking. §4b's preserve path requires documenting why a value is suspect plus its identifiers, and surfacing it through a sanity warning. None of that is done.
- **Evidence**:
  - Georgia Cyber Academy, `7820120`/`0120` PK-12 Teachers:
    - `certified_personnel_2017.csv` lines 214257–214260: `"2016-17","7820120",…,"Average Annual Salary","PK-12 Teachers",38681.49` / days `230` / daily `168.18` / Number `360`
    - `certified_personnel_2018.csv` lines 214797–214800: `…"2017-18","7820120",…,"Average Annual Salary","PK-12 Teachers",395.69` / days `230.08` / daily `1.72` / Number `387`
    - `certified_personnel_2019.csv` lines 214851–214854: `…40680.74` / `230` / `176.87` / `393`

    Gold carries all three verbatim (2018: 387.0 / 395.69 / 1.72 / 230.08). A 387-FTE teaching staff on 230-day contracts cannot have a true average annual salary of $395.69 between years at $38.7k and $40.7k; ×100 gives $39,569, between its neighbours.
  - Odyssey, `7820110`/`0110` teachers:
    - `certified_personnel_2015.csv` line 214095: `…,37948.91`, FTE 27.19, days 183.25
    - `certified_personnel_2016.csv` line 213501: `…,368.74`, FTE 28.97, days 181.72
    - `certified_personnel_2025.csv` lines 218226–218229: `"543.26"` / `"180.86"` / `"3"` / `"34.47"`

    The ×100 series runs $36,874 (2016) to $54,326 (2025), continuing the 2012–2015 level of $35,337–$37,949.
  - All 60 adjacent-year steps beyond ×20 or ×0.05 in the dataset fall at these 7 charters plus `7820512` (a ×29.6 step in 2013). Ratios for `7820119` 2014, `7820120` 2015–2018, `7820212` 2012, `7820616` 2017, `7830613` 2017–2018 and `7830619` 2018–2019 are 0.007–0.011 down and 83–126 up.
  - The 112 cells:
    - 108 at those 7 districts (57 `7820110`, 18 `7820120`, 10 `7830613`, 6 `7820119`, 6 `7820212`, 6 `7820616`, 5 `7830619`);
    - 2 at `7820512` 2012 ($2,194.20, then $65,000);
    - `605`/`6104` 2013 ($89);
    - `660`/`0307` 2023 ($4,000, between $40,000-level years: ×1/10).
  - The 2025 share is 3 cells, all Odyssey: administrators $1,018.85 / daily $6.59, teachers $543.26 / $3.00, support $599.62 / $3.24.
- **Location**: `_emit_contract()` in `src/etl/education/gosa/certified_personnel_compensation/transform.py` (the `avg_annual_salary` and `avg_daily_salary` `description`s and `limitations=`); the module docstring ("Complete grid, no suppression…" bullet); `main()`, which has no sanity warning.
- **Suggested fix** (no gold change):
  - Replace the sentence in `avg_annual_salary` and add a shorter version to `avg_daily_salary` and `limitations`. Suggested wording: "112 cells (2012–2025) publish average salaries under $5,000. At 7 state/commission charter districts (7820110 Odyssey Charter School every year 2016–2025; 7820120 Georgia Cyber Academy 2015, 2016 and 2018; 7820119 2014; 7820212 2012; 7820616 2017; 7830613 2017–2018; 7830619 2018–2019; 108 cells) the annual and daily figures are about 1/100 of the same school's salaries in adjacent years at similar FTE and contract days, so they are a source unit error, not actual pay. They are preserved as published; do not read them as salary levels. The published district and state averages include them, FTE-weighted."
  - Reword the 0.0 sentence. It now says both "a real published figure" and "reports positions without salary data". Suggested: "5 cells publish 0.0; the source does not say whether this means unpaid or unreported."
  - In `main()`, log a warning that lists (year, district_code, school_code, employee_type) for every cell with `0 < avg_annual_salary < 5000`, so re-runs keep flagging them.
  - Correct the docstring's reasoning.
  - If Shane picks the JC1 mask, describe the mask in this text instead.

### Fix 2: `purpose` claims district figures for every school district
- **Severity**: MEDIUM
- **Issue**: The contract `purpose` reads "For every Georgia public school, school district, and the state as a whole, publishes four position measures per employee group". In 2024-25 the source publishes no district rows for 30 of 233 districts, and none for 6 in 2017-18 and 2 in 2018-19. `limitations` states the exception, but `purpose` contradicts it and is the first thing a grounding layer reads.
- **Evidence**: `bronze-data-structure.md`: "Detail levels: state, district, school (2024-25: district aggregate rows absent for 30 of 233 districts …)". Gold 2025 has school rows for 233 districts and district rows for 203.
- **Location**: `_emit_contract()`, `description=` argument (projected to `description.purpose`).
- **Suggested fix**: Change the clause to "For every Georgia public school, for each school district where the source publishes district rows (all but 30 of 233 in 2024-25), and for the state as a whole, publishes …". No gold change.

## NEEDS_JUDGMENT

### Judgment Call 1: Mask the ~1/100-scale salary cells instead of preserving them (recommended)
- **Severity if confirmed**: MEDIUM. Each affected cell is off by about ×100, but only 112 of 124,034 rows (0.09%) are involved, and the published state rows are GOEWS's own.
- **Suspicion**: §4b's test is whether the value is physically possible for the metric. For the 108 cells at the 7 charter districts it is not: these are not average annual salaries of the positions counted, but the same quantity in hundreds of dollars. On that reading, preserving them verbatim is not right under §4b. Preserving is defensible only on the narrow reading that any non-negative currency value is "possible".
- **Evidence available**: as in Fix 1. Ratio steps of 83–126 / 0.007–0.011 with stable FTE and contract days. Three are round trips: `7820120` 2017→2018→2019, `7820119` 2013→2014→2015 and `7820616` 2016→2017→2018. The other steps are one-way returns to normal scale: `7820120` 2016→2017, `7820212` 2012→2013, `7830613` 2018→2019 and `7830619` 2018/2019→2019/2020. The Odyssey series steps down in 2016 and stays at the ~1/100 scale through 2025. No entity outside these charters has such a step.
- **Why uncertain**: There is no publisher confirmation. Odyssey never reverts, so the data alone cannot rule out a change in what it reports (for example teachers paid by a management company). Masking also changes approved gold in 13 earlier years (2012–2024), and Shane's decision on the same cluster from the 2026-09-03 review (its Judgment Call 1) is still open. Rescaling ×100 would be a repair beyond what the data proves.
- **Location**: a new `_null_unit_error_salaries` step in `main()` of `src/etl/education/gosa/certified_personnel_compensation/transform.py`, after `null_aggregate_geography()` and before `validate_output()` / `record_gold_from_dataframe()`; plus `_quality_checks()` and the column declarations.
- **If confirmed, suggested fix**:
  - NULL `avg_annual_salary` and `avg_daily_salary`, keeping `fte_positions` and `avg_contract_days` and the row. The rule is either:
    - `0 < avg_annual_salary < 5000` (112 cells; also catches the $89, $2,194.20 and $4,000 cells), or
    - pinned to the 8 charter districts' sub-$5,000 cells (110), if Shane wants only the proven pattern.
  - `manifest.record_masked(...)` with the per-year counts.
  - Describe the mask in both descriptions and `limitations`.
  - Set the two salary columns `nullable: True`.
  - Narrow `compensation_metrics_never_null` to `fte_positions` / `avg_contract_days`, and add a guard check `avg_annual_salary > 0 AND avg_annual_salary < 5000` mustBe 0.
  - Masking school/district cells does not change GOEWS's published state averages, which include these cells FTE-weighted. The effect is about $15 on the 2025 state teacher average and about $132 on 2018 (Georgia Cyber Academy). Say so in the text.
  - Re-approve afterwards.

### Judgment Call 2: Rebuild 2025 district rows for the 29 single-school districts (not recommended without Shane)
- **Severity if confirmed**: LOW
- **Suspicion**: 2025 has no district rows for 29 single-school charter/specialty districts and for `799`. District-level queries and the Data Explorer's district view return nothing for them. Summing district rows for 2025 understates state FTE by 1.6% (teachers) to 3.4% (support).
- **Evidence available**:
  - Every 2025 single-school district that still publishes district rows matches its school row exactly (69/69 groups, all 4 metrics), and the bronze doc reports the same across all families in 2024.
  - The missing districts' school rows are in gold, and the state rows account for them: state FTE = Σ districts + those schools, within 0.002%.
  - `799` has 4 schools and cannot be rebuilt reliably. District FTE can exceed the school sum (76 groups across years), and averages would need FTE weighting.
- **Why uncertain**: This is a synthesis decision already deferred to Shane. The current passthrough is exact and `limitations` describes it accurately (Fix 2 fixes `purpose`).
- **Location**: `main()` in `transform.py`, after dedup.
- **If confirmed, suggested fix**: For the 29 single-school districts only, copy the school row as the district row, record the rows on the manifest, and say in `limitations` that 2025 district rows for those 29 are copied from their one school row. Leave `799` absent.

### Judgment Call 3: The fixed $5 reconciliation tolerance has a $0.02 margin
- **Severity if confirmed**: LOW
- **Suspicion**: `annual_salary_reconciles_daily_times_days` hard-stops the transform above $5. The worst cell is 2018 Meriwether `699`/`0102` administrators: 50512.6 against 1515.38 × 33.33, an error of 4.98, a $0.02 margin. The 2025 max is 4.28 (`767`/`8010` administrators), a $0.73 margin. The error is pure 2-decimal rounding of daily and days, so a future cell with a high daily rate and fractional days could exceed $5 legitimately and stop a refresh. Meanwhile the fixed $5 is looser than rounding allows for ordinary cells (about $2.5).
- **Evidence available**: every one of 124,034 cells satisfies |annual − daily × days| ≤ 0.005 × (daily + days) + 0.005 (max ratio 0.992; 0 violations).
- **Why uncertain**: The check passes today. This is robustness, not a current inaccuracy.
- **Location**: `_quality_checks()`, `annual_salary_reconciles_daily_times_days`.
- **If confirmed, suggested fix**: Replace `> 5.0` with `> 0.005 * (avg_daily_salary + avg_contract_days) + 0.01` and restate the description as a rounding bound.

### Judgment Call 4: Two 2026-09-03 judgment calls remain open (unchanged by 2025)
- **Severity if confirmed**: LOW
- **Suspicion**:
  - (a) The 2018 Meriwether County (`699`) administrator rows carry 30–40 contract days with daily salaries of $1,515–$2,765. They supply the contract's observed day floor (30) and the global daily max ($2,764.56) without a caveat.
  - (b) The invariants `fte_positions > 0` and district FTE ≥ max school FTE hold in every row but are not authored as checks.
- **Evidence available**: In 2025, days are [93, 260], FTE min is 0.05 and daily max is $1,339.02, so 2025 adds no new instance. Gold has 0 rows with `fte_positions <= 0` and 0 hierarchy violations.
- **Why uncertain**: (a) is conceivable for part-year appointments; (b) is a plausibility floor rather than a hard rule.
- **Location**: `_emit_contract()` descriptions (`avg_daily_salary`, `avg_contract_days`) and `_quality_checks()`.
- **If confirmed, suggested fix**: (a) one sentence naming the 2018 Meriwether anomaly; (b) author `fte_positions_strictly_positive` (`WHERE fte_positions IS NOT NULL AND fte_positions <= 0`, mustBe 0) and optionally a self-join check that district FTE ≥ max school FTE.

## Notes

- **Freshness.** Precondition output:
  ```
  transform mtime : 2026-10-25T00:26:40Z
  manifest gen    : 2026-10-25T00:39:17Z
  validation ts   : 2026-10-25T00:39:40Z
  validation pass : True
  FRESH
  read_loss events: 0 (0 unacknowledged)
  ```
  The shared helper `_certified_personnel_shared.py` was last modified at 00:39:36Z, after the manifest was written. Its uncommitted diff only changes docstrings, renames the era key to `era_1_2023_2025_rpt_name` (the manifest already uses the new name), and adds the `KNOWN_DATA_CATEGORIES` stop, none of which can change gold. My rebuild, which does not use the helper, matches gold cell for cell either way. Bronze freshness: `check_bronze_freshness.py education gosa certified_personnel` → "PASS: all 15 bronze file checksums match; no unanalyzed files".
- **Validation:** 24 pass / 0 fail / 0 warning. `schema_hash` `e00ffea94b1d4b03140629f26a99507e7706e7891fb5a99220f7cbe8a6e2a654`, version 1.0.0, `available_years` 2011–2025, `year_gaps` [].
- **Manifest:** `read_loss`, `masked_values` and `reclassified` are absent (0 events). `filtered_explicit_by_reason` = {`sibling_family_rows_served_by_other_split_topics`: 2,852,782}; both categoricals have 0 unmapped.
- **Approval:** current gold SHA-256 is `b9f40c0add1ea8322e3f7f362148453a5affa991ce1ccfa54e45e7b878bbca09`, against approved `4a15eb1fc35a2fddd0b59c943fb6fd8a19d1b08e6c654a26adbacd9e1dfedd0c`. The difference is the added 2025 partition, so re-approval is required.
- **Scope:** I reviewed only the Positions family. The other 23 labels belong to the sibling topics and were correctly excluded here.
- **Scratch scripts** (not tracked): `<scratchpad>/cpc_review/recon.py` (rebuild and snapshot diff), `.../cpc_review/extremes.py`, `.../cpc_review/checks.py`, `.../cpc_review/scale_breaks.py`, `.../cpc_review/feas.py`.
