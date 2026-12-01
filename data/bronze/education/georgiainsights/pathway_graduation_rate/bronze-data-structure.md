# pathway_graduation_rate - Bronze Data Structure

> **TOPIC ID RETIRED (education §2a restructure, 2026-07-17).** This bronze
> source is retained under the old topic name and now feeds four derived
> single-metric sibling topics: `pathway_completion_advanced_academic`,
> `pathway_completion_ctae`, `pathway_completion_fine_arts`, and
> `pathway_completion_world_language` — all reading this directory via
> `src/etl/education/georgiainsights/_pathway_completion_shared.py`, which
> also computes the joint 2021 all-four-zero suppression mask the split
> topics cannot detect individually. Do NOT author a transform under the id `pathway_graduation_rate` — the id is
> tombstoned in topic-status.yaml (`approved: false, retired: true`), which
> keeps `sync_topic_status.py` from re-adding it and excludes it from
> `/next-topic` candidacy; do not delete that entry.

## Overview

- Topic: pathway_graduation_rate
- Source: georgiainsights
- Files: 5 files spanning 2021-2025 (one `.xlsx` per cohort graduation year; the 2025 file was added 2026-10-24)
- Unreadable files: none
- Year representation: `COHORT YEAR` column in every file (single value per file matching the filename year, e.g., 2025). Dtype drifts across files — `Int64` in 2021/2022 and `String` in 2023-2025. Filename also embeds the same year as the leading token in `YYYY Pathways Graduation Rates.xlsx`.
- Filename-to-data year offset: same (filename year = COHORT YEAR = data year; re-verified for 2025: all 703 rows carry `COHORT YEAR = "2025"`)
- Detail levels: state (`SYSTEM ID = "ALL"`, `SCHOOL ID = "ALL"`), district (`SYSTEM ID = digits`, `SCHOOL ID = "ALL"`), school (`SYSTEM ID = digits`, `SCHOOL ID = digits`). Every file has exactly one state row.
- Percentage scale: 0-100 (each of the four columns is the four-year graduation rate of that area's pathway completers; see Correction 5)
- Checksums generated: 2026-10-24

## Source Provenance

- **Source page**: Georgia Insights (GaDOE) data downloads, `https://georgiainsights.gadoe.org/data-downloads/`
- **2021-2024 files**: exact download URLs not recorded at acquisition time; retrieved unknown (predates provenance tracking); method manual download (assumed; not recorded)
- **2025 file** (`2025 Pathways Graduation Rates.xlsx`): `https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/CTAE/Pathway%20Grad%20Rate/2025%20Pathways%20Graduation%20Rates.xlsx`
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl) of the publisher's download link, read from the data-downloads page that day; file name unchanged from the publisher's

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| 2021 Pathways Graduation Rates.xlsx | 94461ebf5e9794076da5d48760ca80062634014507a532debdec33b1fb15114a |
| 2022 Pathways Graduation Rates.xlsx | 732e6748e9987ef011090bfab97f2237e227a10278331108c28a2f5a688b6eb9 |
| 2023 Pathways Graduation Rates.xlsx | 07cce0e718ac936994ab386b89e28ce61285e1dbf5c10ea61ab3aa231e83352b |
| 2024 Pathways Graduation Rates.xlsx | e4afeb6c86a8b5e9fd6485dfaf0dff0296abdd93799780994dd35be261c24c72 |
| 2025 Pathways Graduation Rates.xlsx | d91c874fa43702207e070146d670f097b7a4ff47e771d7b91b17aab4e4280ef0 |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| 2021, 2022, 2024 | `Sheet1` (Data) | Default workbook sheet name. |
| 2023 | `2023` (Data) | Sheet was renamed to the year for this release. |
| 2025 | `2023` (Data) | The 2025 workbook's only sheet is also named `2023` (the publisher evidently reused the 2023 template); its data is cohort 2025 (`COHORT YEAR = "2025"` on every row). Never infer the year from the sheet name. |

All five files have a single data sheet with no separate legend/metadata sheet. Column headers are always on row 0 — no disclaimer banner row to skip. The transform should open the first (and only) sheet in each workbook rather than hard-coding a sheet name.

## Summary

> Read this section with Correction 5 (below): the four columns are the four-year
> adjusted cohort graduation rate of each area's **pathway completers**, not the
> share of graduates completing a pathway. The original glosses are kept as
> written; the "% of graduates who ..." phrasing is the misreading Correction 5
> retracts. The 2025 CTAE state value (98.45) matches GaDOE's 2026-01-13 release
> "Georgia CTAE graduation rate rises to 98.45%", cited there.

Georgia's CCRPI "Pathways" indicator measures the share of each graduating cohort that completed a coherent three-course sequence ("pathway") in one of four elective areas. Each metric is reported on a 0-100 percentage scale:

- **Advanced Academic pathway completion rate** — % of graduates who finished an Advanced Placement, International Baccalaureate, or dual enrollment pathway.
- **World Language pathway completion rate** — % of graduates who completed three or more courses in a single world language.
- **Fine Arts pathway completion rate** — % of graduates who completed a three-course Fine Arts sequence (visual arts, music, theater, dance).
- **CTAE pathway completion rate** — % of graduates who completed a Career, Technical, and Agricultural Education pathway (three sequenced CTAE courses in a single program area).

The metrics are published annually at the state, district, and school levels with no demographic breakdown (one row per geography per year). Pathway completion is a CCRPI Readiness indicator component and feeds into each school's CCRPI Readiness score.

## Measure-Family Assessment

- **Families found**: 4
- **Verdict**: SPLIT REQUIRED into 4 topics (done in the education §2a restructure, 2026-07-17; the retired id `pathway_graduation_rate` is a tombstone)

| Family | Event measured | Metric columns | Proposed key metric | Topic name |
|--------|----------------|----------------|--------------------|------------|
| 1 | Four-year graduation of Advanced Academic pathway completers | `ADVANCED ACADEMIC` | `advanced_academic_pathway_rate` | `pathway_completion_advanced_academic` |
| 2 | Four-year graduation of CTAE pathway completers | `CTAE` | `ctae_pathway_rate` | `pathway_completion_ctae` |
| 3 | Four-year graduation of Fine Arts pathway completers | `FINE ARTS` | `fine_arts_pathway_rate` | `pathway_completion_fine_arts` |
| 4 | Four-year graduation of World Language pathway completers | `WORLD LANGUAGE` | `world_language_pathway_rate` | `pathway_completion_world_language` |

Each column has its own denominator (that area's completers) and its own
suppression pattern, so no column is a component, subset, or same-event variant
of another. All four topics run their own pipeline against this shared bronze
through `_pathway_completion_shared.py`. **The 2025 file does not change the
verdict**: same four columns, no new metric, no count columns.

## Eras

### Era 1: 2021-2025 (single era)

All five files share the same 9 columns in the same order (2025 re-verified 2026-10-24: identical names and order to 2024):

| Column | Description |
|--------|-------------|
| `COHORT YEAR` | Cohort graduation year (e.g., 2024). **Dtype drift**: `Int64` in 2021 and 2022; `String` in 2023-2025. Single value per file, always equal to the filename year. |
| `SYSTEM ID` | GOSA district code. **Dtype drift**: `Int64` in 2021/2022 (so state rows have `SYSTEM ID = null` because `"ALL"` cannot be cast); `String` in 2023-2025 (state rows have `SYSTEM ID = "ALL"`). Standard districts have 3-digit codes (e.g., `625`); state charter networks have 7-digit codes (e.g., `7830634`). |
| `SYSTEM NAME` | District name, title case (e.g., `Savannah-Chatham County`). State-level row value is `All Systems`. State charter networks use names like `State Charter Schools- Georgia Cyber Academy` in 2021-2024; **2025 renames every network prefix** to `State Specialty Schools I- ...` (`782xxxx` codes) or `State Specialty Schools II- ...` (`783xxxx` codes), codes unchanged (see ETL Considerations, "2025 file"). |
| `SCHOOL ID` | GOSA school code. String in every file. 2021-2023 mix unpadded 3-char codes with naturally-4-digit codes (Correction 1); 2024 and 2025 ship uniformly 4-char, zero-padded codes (e.g., `0195`). State- and district-level aggregate rows use the literal string `"ALL"`. |
| `SCHOOL NAME` | School name, title case (e.g., `Islands High School`). District aggregate rows use `All Schools`; state aggregate row also uses `All Schools`. 2025 has 6 school names with a trailing space (e.g., `'Metter High School '`); names are dimension attributes, never in the fact table. |
| `ADVANCED ACADEMIC` | Advanced Academic pathway completion rate (%). 0-100 scale. **Dtype drift**: `Float64` in 2021 (no suppression markers; see ETL Considerations); `String` in 2022-2025 because of the suppression markers `NA` and `TFS`. |
| `WORLD LANGUAGE` | World Language pathway completion rate (%). Same dtype-by-year pattern. |
| `FINE ARTS` | Fine Arts pathway completion rate (%). Same dtype-by-year pattern. |
| `CTAE` | CTAE (Career, Technical, and Agricultural Education) pathway completion rate (%). Same dtype-by-year pattern. |

#### Sample Data (2024 file)

```text
COHORT YEAR | SYSTEM ID | SYSTEM NAME              | SCHOOL ID | SCHOOL NAME                    | ADVANCED ACADEMIC | WORLD LANGUAGE | FINE ARTS | CTAE
2024        | ALL       | All Systems              | ALL       | All Schools                    | 99.50             | 99.26          | 97.89     | 98.24
2024        | 625       | Savannah-Chatham County  | 0411      | Islands High School            | 100.00            | 100.00         | 100.00    | 98.92
2024        | 748       | Ware County              | 0195      | Ware County High School        | 99.29             | 98.08          | 97.78     | 94.42
2024        | 733       | Taylor County            | ALL       | All Schools                    | 100.00            | TFS            | 100.00    | 100.00
2024        | 622       | Carroll County           | 0112      | KidsPeace                      | NA                | NA             | NA        | NA
```

#### Sample Data (2025 file)

```text
COHORT YEAR | SYSTEM ID | SYSTEM NAME                                               | SCHOOL ID | SCHOOL NAME                    | ADVANCED ACADEMIC | WORLD LANGUAGE | FINE ARTS | CTAE
2025        | ALL       | All Systems                                               | ALL       | All Schools                    | 99.70             | 99.39          | 98.29     | 98.45
2025        | 748       | Ware County                                               | ALL       | All Schools                    | 99.34             | 100.00         | 100.00    | 99.66
2025        | 731       | Taliaferro County                                         | ALL       | All Schools                    | TFS               | TFS            | NA        | TFS
2025        | 633       | Cobb County                                               | 0707      | Hillgrove High School          | 99.70             | 98.73          | 97.52     | 99.64
2025        | 7820108   | State Specialty Schools I- Mountain Education High School | 0108      | Mountain Education High School | 58.33             | TFS            | 17.07     | 40.00
```

(The 2025 values below 80 are all at dropout-recovery / alternative / online
schools: Mountain Education, Foothills Regional, Coastal Plains (school rows and
their single-school network district rows), Elizabeth Andrews High School (CTAE
38.46), Gwinnett Online Campus (Fine Arts 72.09).)

#### Statistics

| File | Rows | State rows | District rows | School rows |
|------|-----:|-----------:|--------------:|------------:|
| 2021 | 688 | 1 | 195 | 492 |
| 2022 | 690 | 1 | 194 | 495 |
| 2023 | 694 | 1 | 195 | 498 |
| 2024 | 701 | 1 | 197 | 503 |
| 2025 | 703 | 1 | 198 | 504 |

Numeric summary of pathway metrics (non-null values only):

| Year | Column | n | min | max | mean |
|------|--------|--:|----:|----:|-----:|
| 2021 | Advanced Academic | 688 | 0.0 | 100.0 | 88.67 |
| 2021 | World Language | 688 | 0.0 | 100.0 | 76.37 |
| 2021 | Fine Arts | 688 | 0.0 | 100.0 | 84.17 |
| 2021 | CTAE | 688 | 0.0 | 100.0 | 87.43 |
| 2022 | Advanced Academic | 550 | 30.43 | 100.0 | 99.05 |
| 2022 | World Language | 388 | 41.3 | 100.0 | 98.65 |
| 2022 | Fine Arts | 495 | 18.18 | 100.0 | 96.55 |
| 2022 | CTAE | 596 | 15.79 | 100.0 | 96.96 |
| 2023 | Advanced Academic | 564 | 58.82 | 100.0 | 99.24 |
| 2023 | World Language | 407 | 35.0 | 100.0 | 98.66 |
| 2023 | Fine Arts | 507 | 22.0 | 100.0 | 97.04 |
| 2023 | CTAE | 597 | 24.75 | 100.0 | 97.48 |
| 2024 | Advanced Academic | 579 | 38.71 | 100.0 | 99.16 |
| 2024 | World Language | 394 | 36.0 | 100.0 | 99.12 |
| 2024 | Fine Arts | 522 | 21.43 | 100.0 | 97.29 |
| 2024 | CTAE | 600 | 24.29 | 100.0 | 97.90 |
| 2025 | Advanced Academic | 584 | 58.33 | 100.0 | 99.55 |
| 2025 | World Language | 410 | 90.91 | 100.0 | 99.58 |
| 2025 | Fine Arts | 530 | 17.07 | 100.0 | 97.95 |
| 2025 | CTAE | 605 | 35.11 | 100.0 | 98.09 |

2025: no `0` cell, no value outside [0, 100], every numeric cell has exactly 2 decimals.

Note the stark year-over-year shift: 2021 reports many low (and zero) values, while 2022-2025 consistently show means near 99%. This is because 2021 encoded "no applicable students" as `0` (non-suppressive zeros), whereas 2022+ encodes that as `NA`/`TFS` suppression markers — see "ETL Considerations: 2021 zero-encoding" below.

#### Null Counts

In every file, all 9 columns have zero true nulls (2025 re-verified: 0 nulls, 0 empty strings in every column). Suppression (for 2022-2025) is always via text markers, not null. The only exception is the state-level row in the 2021 and 2022 files where `SYSTEM ID` is `null` because the column was parsed as `Int64` and `"ALL"` could not be cast — reading those files with `schema_overrides={"SYSTEM ID": pl.String}` recovers `"ALL"`.

#### Categorical Columns

`SYSTEM ID` and `SCHOOL ID` are identifier columns with categorical behavior only via their sentinel value `"ALL"`. Everything else in those columns is numeric-looking strings.

| Column | Distinct "category" values | Notes |
|--------|----------------------------|-------|
| `SYSTEM ID` | `"ALL"` (1 row per file, state aggregate) | Numeric values otherwise |
| `SCHOOL ID` | `"ALL"` (1 per district row + 1 state row per file) | Numeric values otherwise |

There are no true categorical columns (no demographic breakdown, no subject/pathway type column — each pathway is a separate metric column).

#### Suppression Markers

| Column | Year | Non-numeric values (counts) |
|--------|------|-----------------------------|
| `SYSTEM ID` (via `pl.String` override) | 2021-2024 | `ALL` (1) — state aggregate row |
| `SCHOOL ID` | 2021 | `ALL` (196) |
| `SCHOOL ID` | 2022 | `ALL` (195) |
| `SCHOOL ID` | 2023 | `ALL` (196) |
| `SCHOOL ID` | 2024 | `ALL` (198) |
| `SCHOOL ID` | 2025 | `ALL` (199) |
| `ADVANCED ACADEMIC` | 2021 | (none — column is Float64 with real zeros; see ETL Considerations) |
| `ADVANCED ACADEMIC` | 2022 | `NA` (64), `TFS` (76) |
| `ADVANCED ACADEMIC` | 2023 | `NA` (58), `TFS` (72) |
| `ADVANCED ACADEMIC` | 2024 | `NA` (59), `TFS` (63) |
| `ADVANCED ACADEMIC` | 2025 | `NA` (63), `TFS` (56) |
| `WORLD LANGUAGE` | 2021 | (none) |
| `WORLD LANGUAGE` | 2022 | `NA` (136), `TFS` (166) |
| `WORLD LANGUAGE` | 2023 | `NA` (168), `TFS` (119) |
| `WORLD LANGUAGE` | 2024 | `NA` (171), `TFS` (136) |
| `WORLD LANGUAGE` | 2025 | `NA` (169), `TFS` (124) |
| `FINE ARTS` | 2021 | (none) |
| `FINE ARTS` | 2022 | `NA` (77), `TFS` (118) |
| `FINE ARTS` | 2023 | `NA` (66), `TFS` (121) |
| `FINE ARTS` | 2024 | `NA` (70), `TFS` (109) |
| `FINE ARTS` | 2025 | `NA` (67), `TFS` (106) |
| `CTAE` | 2021 | (none) |
| `CTAE` | 2022 | `NA` (50), `TFS` (44) |
| `CTAE` | 2023 | `NA` (45), `TFS` (52) |
| `CTAE` | 2024 | `NA` (49), `TFS` (52) |
| `CTAE` | 2025 | `NA` (54), `TFS` (44) |

**2025 introduces no new marker**: the only non-numeric tokens in the four rate
columns are `NA` and `TFS` (no `*`, blank, `No Data`, or whitespace-padded
token). Rows with all four rates as markers: 85 (2022), 86 (2023), 84 (2024),
86 (2025).

Per GaDOE conventions used across GeorgiaInsights releases:
- `TFS` = "Too Few Students" — small-cell suppression (denominator below reporting threshold).
- `NA` = "Not Applicable" — no applicable students in that pathway at that geography (e.g., an alternative school with no regular graduates; a K-8 academy that appears only because it has a district enrollment roll-up).

Both markers map to NULL in gold. Downstream users should treat them identically unless the distinction is called out.

## ETL Considerations

### 2021 zero-encoding (most important)

The 2021 file has **zero suppression markers** across all four pathway columns (columns read as `Float64` rather than `String`). Instead, there are 368 numeric `0.0` values concentrated at specialty schools (KidsPeace psychiatric facility, alternative schools, junior highs, E-Learning academies, detention facilities) and at small rural districts for less-common pathways — the same row identities that appear as `NA`/`TFS` in 2022-2024. Examples:

- `622 / 112 / KidsPeace`: 2021 = `(0, 0, 0, 0)`; 2024 = `(NA, NA, NA, NA)`.
- `625 / 107 / UHS of Savannah Coastal Harbor`: 2021 = `(0, 0, 0, 0)`; 2024 = `(NA, NA, TFS, NA)`.
- `602 / ALL / Atkinson County` (district row): 2021 = `(100, 0, 100, 97.65)`; the `0` for World Language at a small rural district mirrors the `TFS` pattern in later years for the same geography. **(Inaccurate, noted 2026-10-24: Atkinson's later `TFS` cells are in Fine Arts; its World Language column is numeric in 2022-2025 (100 / 100 / 100 / 97.37), which is why Correction 6 preserves this 2021 zero.)**

**The transform must distinguish legitimate zeros from zero-encoded suppression in the 2021 file, and there is no clean signal to do it with.** Without a denominator column (cohort size) in this topic, the best we can do is one of:

1. **Preserve the 2021 zeros as-is** and document this in `gold-data-structure.md` / `_metadata.json` so downstream users know 2021 rates near 0 may mean "0%" or "suppressed" ambiguously.
2. **Heuristic null-out** for 2021 rows where all four pathway values are 0 (47 such rows — almost certainly all suppression, since it is extremely unlikely a graduating cohort completed no pathway in any of the four areas) and leave partial-zero rows intact. This is safer than blanket-nulling.
3. **Blanket null-out** every 2021 zero, risking false nullification of a few legitimate district-level zeros.

Recommendation: adopt option 2 (null-out rows where all four pathway values = 0 in 2021 only) and document the remaining 2021 zeros as genuine rates. Flag the decision in `transform.py` with a comment and confirm the row count (47) in the transform manifest.

### Column and sheet dtype drift across years

Polars infers different dtypes for the same logical column depending on whether the workbook cells are all numeric (2021) or contain text markers (2022-2024):

| Column | 2021 | 2022 | 2023 | 2024 | 2025 |
|--------|------|------|------|------|------|
| COHORT YEAR | Int64 | Int64 | String | String | String |
| SYSTEM ID | Int64 | Int64 | String | String | String |
| SCHOOL ID | String | String | String | String | String |
| ADVANCED ACADEMIC | Float64 | String | String | String | String |
| WORLD LANGUAGE | Float64 | String | String | String | String |
| FINE ARTS | Float64 | String | String | String | String |
| CTAE | Float64 | String | String | String | String |

(2025 stores every cell, numerics included, as text, like 2024.)

To avoid losing the state-row `SYSTEM ID = "ALL"` in 2021/2022, read every file with `schema_overrides={"COHORT YEAR": pl.String, "SYSTEM ID": pl.String, "SCHOOL ID": pl.String, "ADVANCED ACADEMIC": pl.String, "WORLD LANGUAGE": pl.String, "FINE ARTS": pl.String, "CTAE": pl.String}`, then cast numerics with `cast(pl.Float64, strict=False)` after suppression handling.

### Suppression marker vocabulary

Two markers — `NA` and `TFS` — both map to NULL. Use `strict=False` casting or replace explicitly. No other markers appear (no `No Data`, no `*`, no blank strings).

### Geography sentinels and ID padding

State-level row: `SYSTEM ID == "ALL"` AND `SCHOOL ID == "ALL"`. District-level: `SYSTEM ID == "<digits>"` AND `SCHOOL ID == "ALL"`. School-level: both are digits. No `(SYSTEM ID = "ALL", SCHOOL ID != "ALL")` rows exist in any file (verified).

Per `src/etl/education/CLAUDE.md`:
- Map `"ALL"` sentinels to NULL before zfill.
- `district_code`: `.cast(pl.Utf8).str.zfill(3)` — preserves 7-digit charter codes (e.g., `7830634`) while padding standard 3-digit codes.
- `school_code`: `.cast(pl.Utf8).str.zfill(4)` — 2021-2023 files store school IDs as 3 chars (e.g., `195`), while 2024 stores them as 4 chars (`0195`). After zfill, both become `0195`.

### Sheet name for 2023

The 2023 workbook has one sheet named `2023` rather than `Sheet1`. The transform should open the first sheet of each workbook (e.g., via openpyxl's default worksheet or `pl.read_excel(..., sheet_id=1)`) rather than hard-coding a sheet name.

### No demographic breakdown

This topic has no subgroup/demographic column — each row is (year, district, school) only. The `demographic` gold key is therefore N/A and should be omitted from the fact table entirely (per root `CLAUDE.md`, demographic is included only when the topic breaks out subgroups).

### State charter networks use 7-digit SYSTEM IDs

State charter school networks (e.g., `7820120 / State Charter Schools- Georgia Cyber Academy`, `7830634 / State Charter Schools II- Georgia School for Innovation`) use 7-digit `SYSTEM ID` codes. These must be preserved through the zfill step (zfill(3) leaves them untouched because they are already longer than 3). Their `district_code` values should match the `district_type = state_charter` or `commission_charter` entries in `districts.parquet` — verify the dimension covers them before transforming; a few may need to be added.

### Year column handling

`COHORT YEAR` is guaranteed to match the filename year in every file (verified). The transform can safely parse the year from the filename as a sanity check but should use the column value as the source of truth (cast from string to `pl.Int32`).

### Percentage scale: no conversion needed

All four pathway metrics are already on the 0-100 scale. Per `src/etl/education/CLAUDE.md` "Percentage Scale Exceptions" (which lists score columns and star ratings), pathway completion rates are standard percentages — but by the root `CLAUDE.md` default, percentages should go to 0-1. Check the universal `data-cleaning-standards` skill before deciding; if 0-100 is required for alignment with other CCRPI "percent meeting" metrics, keep as-is. Otherwise divide by 100. **This is the one remaining decision for the transform.**

### 2025 file (added 2026-10-24)

Re-verified against `2025 Pathways Graduation Rates.xlsx` (cohort 2025):

- **Same era.** Identical 9 column names and order to 2021-2024, so the
  existing era signature matches (its key, formerly `era_1_2021_2024`, was
  renamed `era_1_2021_2025` in the 2026-10-24 refresh; the label only reaches
  the manifest).
- **Sheet named `2023`.** The only sheet is named `2023` although the data is
  cohort 2025. Reading the first sheet (the shared reader's behavior) is
  correct; never key the year on the sheet name. `COHORT YEAR` is `"2025"` on
  all 703 rows and equals the filename year.
- **Layout.** 703 rows: 1 state, 198 district, 504 school. No orphan
  `(SYSTEM ID = "ALL", SCHOOL ID != "ALL")` row; `(SYSTEM ID, SCHOOL ID)` is
  unique; all IDs are digit strings (or `ALL`). `SYSTEM ID` is 3 chars (668
  rows) or 7 chars (34 rows, 17 networks); `SCHOOL ID` is uniformly 4-char
  zero-padded, as in 2024, so `zfill(3)` / `zfill(4)` are no-ops on it.
- **Suppression.** Only `NA` and `TFS`, as in 2022-2024; both -> NULL. No `0`
  cell anywhere (the no-zero regime from 2022 continues, so each topic's
  `no_zero_rates_from_2022` check should hold), no value outside [0, 100], 2
  decimals throughout. The 2021 two-stage zero mask is untouched by this file:
  it reads only 2021 and the 2022 lookback year, so its asserted counts (47
  rows; lookback AA 21, WL 101, FA 36, CTAE 13) should not move.
- **Identity churn vs 2024.** 9 identities are new in 2025: Gwinnett `667/1821`
  Devereux Ackerman Academy - Gwinnett; Henry `675/0805` Impact Academy High
  School; Jenkins `682/0202` Virtual Preparatory Academy of GA @ Jenkins; Pike
  `714/0111` GA Baptist Children's Home - Meansville Campus; Gainesville City
  `776/0212` Horizon Academy School; and two new single-school networks with
  their district rows, `7820620` Discovery Regional High School (`0620`) and
  `7830642` Destinations Career Academy of Georgia (Virtual) (`0642`). 7 are
  gone: `609/0392` Hurricane Transition Academy, `631/0381` 7 Pillars Career
  Academy, `644/0500` DeKalb Alternative School, `644/0503` East DeKalb Special
  Education Center, `674/1051` Arrow Academy Alternative School, and network
  `7830310` Fulton Leadership Academy (school + district rows). **Every 2025
  district code and (district, school) key is present in the rebuilt
  `data/gold/education/_dimensions/` (2026-10-24): 0 missing.**
- **Network renaming (names only).** Every state charter network's
  `SYSTEM NAME` prefix changed: `State Charter Schools- X` ->
  `State Specialty Schools I- X` and `State Charter Schools II- X` ->
  `State Specialty Schools II- X`; codes are unchanged. Four ordinary schools
  were also renamed on the same keys (e.g. `604/0105` Baker County K12 School ->
  Baker County High School; `721/3556` Johnson Magnet -> Johnson Health Science
  and Engineering Magnet School). Names are dimension attributes and never reach
  the fact table, so this has no gold effect here.
- **Trailing spaces.** 6 `SCHOOL NAME` values end in a space (`621/0101`,
  `642/0198`, `644/0103`, `683/0201`, `719/0177`, `781/0101`). Names are dropped
  from the fact, so no effect.
- **Value check.** The 2025 state CTAE value, 98.45, matches GaDOE's
  2026-01-13 release on the cohort 2025 CTAE graduation rate cited in
  Correction 5, confirming the metric definition and the year mapping.

### No 2020 or earlier data

The pathway graduation rate is a relatively new CCRPI indicator, reported in this dataset starting with the 2021 cohort. No 2020 file exists (cohort 2020 was the COVID graduation class; CCRPI scoring was suspended). No pre-2021 historical file exists in this topic.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `COHORT YEAR` | fact_key | `year` | Cast to `pl.Int32` via `cast(pl.Utf8).cast(pl.Int32)`. Matches filename year. |
| `SYSTEM ID` | fact_key | `district_code` | Cast to `pl.Utf8`, map `"ALL"` → NULL for state row, then `zfill(3)`. Preserve 7-digit charter codes. |
| `SYSTEM NAME` | dimension_attribute | — | Goes to `districts.parquet` dimension; `All Systems` maps to NULL/state. Drop from fact. |
| `SCHOOL ID` | fact_key | `school_code` | Cast to `pl.Utf8`, map `"ALL"` → NULL for state/district rows, then `zfill(4)`. |
| `SCHOOL NAME` | dimension_attribute | — | Goes to `schools.parquet` dimension; `All Schools` maps to NULL. Drop from fact. |
| `ADVANCED ACADEMIC` | fact_metric | `advanced_academic_pathway_rate` | `pl.Float64`, 0-100 scale (subject to final percentage-scale decision; see ETL Considerations). Cast `NA`/`TFS` → null. Apply 2021 all-zero-row null-out. |
| `WORLD LANGUAGE` | fact_metric | `world_language_pathway_rate` | Same handling as above. |
| `FINE ARTS` | fact_metric | `fine_arts_pathway_rate` | Same handling as above. |
| `CTAE` | fact_metric | `ctae_pathway_rate` | Same handling as above. |

The gold fact table will have one row per `(year, district_code, school_code)` tuple with no demographic breakdown. Output per `src/etl/education/CLAUDE.md` convention:

```
data/gold/education/pathway_graduation_rate/
├── year=2021/{states,districts,schools}.parquet
├── year=2022/{states,districts,schools}.parquet
├── year=2023/{states,districts,schools}.parquet
├── year=2024/{states,districts,schools}.parquet
├── _metadata.json
└── README.md
```

## Corrections (2026-06-12 rebuild verification)

Stale or imprecise claims found while re-verifying every invariant against the
bronze files during the clean-room transform rewrite. Each item states the
evidence; the body of this document above is preserved as originally written.

1. **2021-2023 `SCHOOL ID` values are NOT uniformly 3-char.** The column table
   and the "Geography sentinels and ID padding" section claim "Standard schools
   have 3-digit codes in 2021-2023 (e.g., `195`)" with 2024 zero-padding to 4.
   Re-verified with string-typed reads: 2021-2023 each mix unpadded 3-char codes
   with naturally-4-digit codes (2021: 142 distinct 3-char + 80 distinct 4-char,
   e.g. `1018`, `1052`; 2022: 146 + 83; 2023: 147 + 85; none of the 4-char codes
   are zero-padded). Only 2024 ships uniformly 4-char, zero-padded codes
   (`0100`, ...). The prescribed remedy is unchanged — `zfill(4)` pads the
   3-char codes and passes naturally-4-digit codes through — but the width-drift
   description above is an overgeneralization.

2. **The "SYSTEM ID = null" state rows in 2021/2022 are a polars
   type-inference artifact, not bronze nulls.** The Null Counts section already
   frames this conditionally; confirming for the record: the shared
   `read_bronze_file()` Excel path (pandas `read_excel(dtype=str)`) yields
   **zero** `SYSTEM ID` nulls in every file — the state row carries the literal
   string `ALL` in all four years. No `schema_overrides` workaround is needed
   under the shared reader.

3. **The projected gold layout's `_metadata.json` is process-stale.** Under the
   contract-emitting pipeline there is no `_metadata.json` (and no
   `gold-data-structure.md` as referenced in the "2021 zero-encoding" section);
   the transform emits `contracts/education/pathway_graduation_rate.odcs.yaml`,
   `README.md`, `_transform_manifest.json`, and `_validation.json` instead.

4. **Resolved decisions.** The percentage-scale question ("the one remaining
   decision for the transform") is resolved: all four rates are standard
   percentages, divided by 100 to the canonical 0-1 scale (`unit: proportion`).
   The 2021 zero-encoding handling adopts option 2 (null-out the 47 rows where
   all four pathway values are 0; re-verified count 47, with 368 total zero
   cells in 2021 and zero `0` cells in 2022-2024), recorded per column via
   `manifest.record_masked` and guarded by the `no_all_zero_pathway_rows`
   contract quality check.

5. **(2026-09-05) The metric is the four-year cohort graduation rate of pathway
   completers, not the share of the cohort completing a pathway.** The Summary
   above ("measures the share of each graduating cohort that completed a coherent
   three-course sequence", with the four bullets glossed as "% of graduates who
   finished/completed ..." and the closing "Pathway completion is a CCRPI Readiness
   indicator component") was the origin of a misreading that the 2026-07 split
   carried into the four `pathway_completion_*` contracts and transform
   docstrings (which went as far as calling the upstream label a misnomer and
   stating "this is NOT a graduation rate"). The upstream label "Pathways
   Graduation Rates" is accurate. Each per-area column is the four-year adjusted
   cohort graduation rate of the students who completed that area's pathway
   (numerator = pathway completers who earned a regular diploma within four
   years; denominator = pathway completers). Evidence: (a) the bronze `CTAE`
   state rows — 97.12 (2022), 97.75 (2023), 98.24 (2024) — match, to the
   hundredth, GaDOE's press releases "CTAE graduation rate rises to 97.75%"
   (2024-04-19, which also quotes the 2022 rate as 97.12%) and "CTAE graduation
   rate rises to 98.24%" (2025-02-13); a later release ("Georgia CTAE graduation
   rate rises to 98.45%", 2026-01-13, the 2025 value; not yet ingested when this correction was written, and matched by the 2025 bronze state row since 2026-10-24) defines
   the figure as the rate "which applies to students who complete a Career
   Pathway" and notes it exceeds the overall state graduation rate by 11.25
   points. (b) Georgia's ESSA Consolidated State Plan describes the identical
   per-area construct for all four areas ("94.8 percent of students who
   completed a CTAE pathway graduated within four years ... for advanced academic
   pathway completers, it is 99.1%"), with the same ordering the bronze state
   rows show (Advanced Academic highest), and separately defines the genuinely
   different CCRPI Readiness "Pathway Completion" indicator as the percentage of
   students completing any pathway — a single rate, not four per-area rates near
   99%. (c) Internal plausibility: a ~99.5% statewide share of graduates
   completing an AP/IB/dual-enrollment pathway is impossible (and the Advanced
   Academic column exceeds the CTAE column every year, although CTAE pathways
   are far more common); the per-area minima are dropout-recovery charters where
   graduation rates are known to be low and all four columns fall together.
   Consequences for this document: the Overview's "percentages of graduates
   completing each pathway type" and the Summary/column-table glosses should be
   read as "graduation rate of that area's pathway completers"; `NA` means no
   pathway completers in the cohort at that entity and `TFS` means too few
   completers to report; and a genuine 2021 `0` means no completer of that
   pathway graduated within four years (the same identities appear as `NA`/`TFS`
   from 2022, so most surviving 2021 zeros are still suppression, as the
   "2021 zero-encoding" section argues). The gold values were already correct
   (bronze ÷ 100); only the served prose in the four transforms and the shared
   module docstring were corrected. The `pathway_completion_*` topic ids and
   `*_pathway_rate` column names were left in place pending a separate rename
   decision.

6. **(2026-09-05) The 2021 zero-encoding remedy is extended with a per-column
   2022 lookback (data review Judgment Call 1, confirmed by the owner).** Option
   2 above masks only the 47 rows where all four pathway values are 0, leaving
   180 zero cells in 2021 (AA 22, WL 105, FA 39, CTAE 14) that the "2021
   zero-encoding" section and Correction 5 already argue are mostly suppression.
   Re-verified with a NULL-safe identity match from the 2021 file to the 2022
   file (`SYSTEM ID`, `SCHOOL ID` after `ALL` -> NULL and zfill, so district
   rows match district rows): 171 of the 180 cells carry `NA`/`TFS` in the same
   column in 2022 (AA 21, WL 101, FA 36, CTAE 13); 6 have identities absent
   from the 2022 file (`721` / `391` Alternative Education Center at Morgan: AA,
   WL, FA; `721` / `392` Performance Learning Center: WL, FA; `772` / `110`
   Morris Innovative High School: FA); and 3 are numeric in 2022 (`602` / `ALL`
   and `602` / `103` Atkinson County, WL `0` -> `100`; `761` / `212` KIPP
   Atlanta Collegiate Academy, CTAE `0` -> `100`). One case is provable: 2021
   Bleckley County `612` publishes district CTAE `100` and Bleckley County High
   School `105` CTAE `100`, so Success Academy `115` CTAE `0` cannot be a 0%
   rate (one non-graduating completer would pull the district below 100) — it
   encodes zero completers. The shared module now masks in two stages: the
   joint all-four-zero rows (47), then, per column, each surviving 2021 zero
   cell whose identity carries `NA`/`TFS` in that column in 2022 (171 cells —
   the 2022 marker is the source's own statement that the entity had no or too
   few completers of that pathway). The 9 cells with no 2022 evidence either
   way (6 absent, 3 numeric) are preserved as published; 2021 keeps AA 1, WL 4,
   FA 3, CTAE 1 zero cells. Both counts are asserted at transform time
   (`EXPECTED_2021_MASKED_ROWS == 47` and the per-column
   `EXPECTED_2021_LOOKBACK_MASKED_CELLS`), and each stage is ledgered
   separately in every sibling's transform manifest. Lookback premise,
   re-verified: the 2022 rate columns contain no non-numeric token other than
   `NA`/`TFS` and no empty cell, so on the transform's frame (which NULLs both
   markers at read) a 2022 NULL is exactly an `NA`/`TFS` marker. Contract
   `version` bumped to 1.1.0 on all four `pathway_completion_*` topics (value
   semantics change on existing 2021 rows). The "Recommendation" in the "2021
   zero-encoding" section and item 4 above describe the pre-extension state.
