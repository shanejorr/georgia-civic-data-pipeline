# english_learner_exit_rate — Bronze Data Structure

## Overview

- Topic: english_learner_exit_rate
- Source: gosa
- Files: 14 files spanning FY2019–FY2025 — one district-level CSV and one
  state-level CSV per fiscal year (filenames prefixed `district_` and `state_`
  to make the source detail level traceable after the merge of the legacy
  `_district_level` and `_state_level` topics).
- Unreadable files: none
- Year representation: present in both the filename (`{detail_level}_FY{YYYY}.csv`)
  and a `FISCAL_YEAR` column (4-digit ending year, e.g. `2025`). One year per
  file.
- Filename-to-data year offset: same — filename year always equals the
  `FISCAL_YEAR` value (re-confirmed for FY2025: both FY2025 files carry the
  single value `2025`). The fiscal year equals the ending calendar year of
  the school year (FY2025 = school year 2024-25).
- Detail levels: `district` (regular districts, charter LEAs, the
  `State Schools` LEA and state-agency systems) and `state` (one statewide
  aggregate row per FY). No school-level detail.
- Percentage scale: 0–100 (for `EL_EXIT_RATE` and `STATE_EL_EXIT_RATE`).
- Checksums generated: 2026-10-25

## Source Provenance

- **Publisher**: Governor's Office of Education and Workforce Strategy (GOEWS, formerly the Governor's Office of Student Achievement, GOSA).
- **Source URL**: https://goews.georgia.gov/dashboards-data-report-card/downloadable-data (GOEWS Downloadable Data page; the old `gosa.georgia.gov` page redirects there). Files are served from `https://download.gosa.ga.gov/<year>/<file>`.
- **FY2019–FY2024 files**:
  - **Retrieved**: unknown — predates provenance tracking
  - **Method**: manual download (assumed; not recorded at acquisition time)
  - The held FY2024 files were compared on 2026-10-24 with the files the download page currently links for FY2024 and match them (no revision; checksums unchanged).
- **FY2025 files** (school year 2024-25), renamed to the directory's `{detail_level}_FY{YYYY}.csv` pattern:
  - `district_FY2025.csv` — **Source file URL**: https://download.gosa.ga.gov/2025/EL_EXIT_RATES_DISTRICT_LEVEL_2025_2026-02-10_19_43_14.csv
  - `state_FY2025.csv` — **Source file URL**: https://download.gosa.ga.gov/2025/EL_EXIT_RATES_STATE_LEVEL_2025_2026-02-19_00_27_20.csv (186 bytes)
  - **Retrieved**: 2026-10-24
  - **Method**: scripted fetch (curl) of the publisher's download links, read from the download page that day
  - The publisher's 2025 file names use the plural `EL_EXIT_RATES_*` stem (earlier years' legacy names used `english_learners_el_exit_rate_*`); the plural matches the `#RPT_NAME` value the files themselves carry. The file-name change has no effect on the columns.

## File Checksums

Generated: 2026-10-25

| File | SHA-256 |
|------|---------|
| district_FY2019.csv | 51a975e40649f8c2bb4114cf51f4b32cd0f24dd875fe6388b83981bc318eba28 |
| district_FY2020.csv | ccd7219a23de7b5343718d9ef10c536c4c4d423a6802d5c74b3cf47a3b9f2060 |
| district_FY2021.csv | 5250ade7f6203f63a719bfa9978f23f59689a720a0e7c02119eb9d6a126067ac |
| district_FY2022.csv | 068c02cb2e528f0304b4864e8b561cf44986f441b51e5820ca2d7e04e7ff1711 |
| district_FY2023.csv | da44f080f2187928bfa0168da0a23054d3919a9aa4ac364ae5420834b164e861 |
| district_FY2024.csv | 3b71e93a631aa9804883623c573d4c9c94349860a0322928082428ff9b341d72 |
| district_FY2025.csv | 98124660946035ae053567456ef01c3b18a5aff86073de2b86c8f05870292d6e |
| state_FY2019.csv | 7e17d774d17bfaef358172203091deb74f7cacba8994af063cab45bd4dffe843 |
| state_FY2020.csv | 0ee75cecab875cbbcabb5604fa085506907fbd517b052602b1230e0534032ec5 |
| state_FY2021.csv | 3e7981d42733e7d8efc69a12af898e2ba11ba35f4bf48dafccc684688c180f02 |
| state_FY2022.csv | d11096890f936a7cc3316277e247e49c170e67191f0ed0d3b5b42b6430a86238 |
| state_FY2023.csv | df9fbb527d14328fac2f2df442d3e96e5a0975eef19db669a80619abdd6f4237 |
| state_FY2024.csv | 3be843c5989c1dd7f09a5f98fe317fa210ca555c8f6fbac6e8e5dd816f5f272a |
| state_FY2025.csv | 1f35af02e20d449608a96da2dbf339ec03db783f89ae26367e9b020c2f7338a8 |

## Provenance

This bronze directory is the merged product of two legacy GOSA topics that
were consolidated into one to reduce cross-topic union queries at the API
layer. A third legacy topic, `english_learners_el_exit_rate_3yr_for_report_card`,
covered FY2021–FY2024 only and republished the same metric values for the
same `(year, district_code)` cells. A row-by-row diff against the
`_district_level` and `_state_level` gold parquet for FY2021–FY2024
returned **zero mismatches**, so the report-card bronze was dropped during
the merge — the `_district_level` + `_state_level` files cover the full
FY2019–FY2024 range and contain the same metric values.

| Source CSV (legacy) | Renamed in this bronze | FY |
|---|---|---|
| `english_learners_el_exit_rate_district_level_2019.csv` | `district_FY2019.csv` | 2019 |
| `english_learners_el_exit_rate_district_level_2020.csv` | `district_FY2020.csv` | 2020 |
| `english_learners_el_exit_rate_district_level_2021.csv` | `district_FY2021.csv` | 2021 |
| `english_learners_el_exit_rate_district_level_2022.csv` | `district_FY2022.csv` | 2022 |
| `english_learners_el_exit_rate_district_level_2023.csv` | `district_FY2023.csv` | 2023 |
| `english_learners_el_exit_rate_district_level_2024.csv` | `district_FY2024.csv` | 2024 |
| `english_learners_el_exit_rate_state_level_2019.csv` | `state_FY2019.csv` | 2019 |
| `english_learners_el_exit_rate_state_level_2020.csv` | `state_FY2020.csv` | 2020 |
| `english_learners_el_exit_rate_state_level_2021.csv` | `state_FY2021.csv` | 2021 |
| `english_learners_el_exit_rate_state_level_2022.csv` | `state_FY2022.csv` | 2022 |
| `english_learners_el_exit_rate_state_level_2023.csv` | `state_FY2023.csv` | 2023 |
| `english_learners_el_exit_rate_state_level_2024.csv` | `state_FY2024.csv` | 2024 |
| `EL_EXIT_RATES_DISTRICT_LEVEL_2025_2026-02-10_19_43_14.csv` (fetched 2026-10-24) | `district_FY2025.csv` | 2025 |
| `EL_EXIT_RATES_STATE_LEVEL_2025_2026-02-19_00_27_20.csv` (fetched 2026-10-24) | `state_FY2025.csv` | 2025 |

The FY2025 files came straight from the publisher's download page (the
merge happened before they existed); the page links one district file and
one state file for 2025 and no separate report-card edition.

## Summary

This dataset reports each Georgia LEA's annual English Learner (EL) program
exit activity, plus a single statewide aggregate per fiscal year. For every
LEA and the statewide row, three metrics are reported per fiscal year:

- `num_el_exits` — number of EL students who exited the EL program.
- `num_el_students` — total EL student enrollment for the fiscal year.
- `el_exit_rate` — exit rate as a proportion (gold 0–1 scale; bronze 0–100).

There is no demographic breakdown, no grade breakdown, and no school-level
detail. Suppressed cells use the literal string `TFS` ("too few students")
in the district-level files (district aggregates can be small). State-level
files are never suppressed (statewide totals are always >100k students).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the FY2025 files, which carry the
  same three metric columns and nothing else)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Exit from the EL program during the fiscal year | EL_EXIT_COUNT (numerator component), EL_STUDENT_COUNT (denominator component), EL_EXIT_RATE (key metric) | `el_exit_rate` | — (existing topic `english_learner_exit_rate`) |

The two counts are the rate's numerator and denominator (§2a component
criterion); the rate reconciles with exit / students within rounding in
every year.

## Eras

Two distinct file groups (`district_*` and `state_*`) carry their own
schema histories. The transform routes each file by its filename prefix to
the appropriate handler and then applies era-detection within each group.

### District files (district_FY2019 – district_FY2025)

#### District Era 1: 2019, 2020, 2021, 2022, 2024 (no `#RPT_NAME` header)

5 files share an identical 6-column header. 2023 and 2025 use District
Era 2 — the eras alternate (Era 1 through 2022, Era 2 in 2023, Era 1 in
2024, Era 2 again in 2025), so era detection must be by column signature,
never by year range.

| Column | Description |
|--------|-------------|
| FISCAL_YEAR | GOSA fiscal year as a 4-digit integer. One value per file. |
| SYSTEM_ID | GOSA district / LEA code (3-digit standard or 7-digit charter). |
| SYSTEM_NAME | District / LEA name (e.g. `Appling County`, `State Schools`). |
| EL_EXIT_COUNT | Number of EL students who exited services. Integer ≥10 or `TFS`. |
| EL_STUDENT_COUNT | Total EL student count for the LEA. Integer ≥10 or `TFS`. |
| EL_EXIT_RATE | Exit rate, 0–100 percent. `TFS` in 2019–2022. **2024 quirk**: numeric for every row, including suppressed-count rows (see ETL Considerations). |

SYSTEM_ID `890` (Dept. of Corrections) carries an empty quoted name (`""`)
in 2021, 2022 and 2024 (all metrics suppressed); it is absent in 2019–2020.

#### District Era 2: 2023, 2025 (with `#RPT_NAME` header)

The 2023 and 2025 files carry a leading `#RPT_NAME` column whose only value
is `EL_EXIT_RATES_DISTRICT_LEVEL`. All other columns are identical to
District Era 1. The 2025 header is byte-identical to the 2023 header
(`#RPT_NAME,FISCAL_YEAR,SYSTEM_ID,SYSTEM_NAME,EL_EXIT_COUNT,EL_STUDENT_COUNT,EL_EXIT_RATE`);
both files quote every field and use LF line endings (the Era 1 files use
CRLF and leave some numerics unquoted).

| Column | Description |
|--------|-------------|
| #RPT_NAME | Report name; constant `EL_EXIT_RATES_DISTRICT_LEVEL` (235 of 235 rows in 2025). Drop during transform. |
| FISCAL_YEAR | `2023` or `2025` (single value per file). |
| SYSTEM_ID | Same as District Era 1. |
| SYSTEM_NAME | Same as District Era 1. 2023: **one row has `null` for `SYSTEM_NAME`** (SYSTEM_ID `890`, an unquoted empty field) — all metrics for this row are `TFS`. 2025: no null or empty names; `890` reads `Department of Corrections`. |
| EL_EXIT_COUNT | Same as District Era 1, with `TFS` suppression. |
| EL_STUDENT_COUNT | Same as District Era 1, with `TFS` suppression. |
| EL_EXIT_RATE | Same as District Era 1; uses `TFS` for every suppressed row (the 2024 quirk does NOT apply in 2023 or 2025). |

##### FY2025 file (representative of the new data)

Sample (5 rows, seed 7; default type inference):

```
#RPT_NAME                    FISCAL_YEAR SYSTEM_ID SYSTEM_NAME     EL_EXIT_COUNT EL_STUDENT_COUNT EL_EXIT_RATE
EL_EXIT_RATES_DISTRICT_LEVEL 2025        710       Paulding County 154           1312             11.7
EL_EXIT_RATES_DISTRICT_LEVEL 2025        737       Tift County     52            496              10.5
EL_EXIT_RATES_DISTRICT_LEVEL 2025        675       Henry County    169           1521             11.1
EL_EXIT_RATES_DISTRICT_LEVEL 2025        607       Barrow County   201           1837             10.9
EL_EXIT_RATES_DISTRICT_LEVEL 2025        785       Rome City       133           992              13.4
```

Statistics: 235 rows, 0 nulls in every column. `FISCAL_YEAR` = 2025 on
every row; `SYSTEM_ID` 601–7830649 (183 three-digit codes, 52 seven-digit
codes, no non-numeric codes, no duplicates). The three metric columns load
as strings because of `TFS`; numeric values only:

| Column | Numeric n | `TFS` n | Min | Max |
|--------|-----------|---------|-----|-----|
| EL_EXIT_COUNT | 98 | 137 | 10 | 3,712 |
| EL_STUDENT_COUNT | 178 | 57 | 10 | 37,136 |
| EL_EXIT_RATE | 98 | 137 | 5.4 | 41.0 |

Null counts: 0 in all seven columns (suppression is the `TFS` string, never
an empty cell).

Categorical columns: `#RPT_NAME` (1 value, above); `SYSTEM_NAME` (235
distinct names, one per row). Suppression markers: `TFS` only, in all
three metric columns; no other non-numeric value appears. Counts are plain
integers (no commas or decimals); the rate is published to one decimal,
except 7 rows whose value is a whole number written without a decimal
(e.g. `8`, `12`, `41`).

Co-suppression patterns (FY2025): all three published — 98 rows; exit
count and rate `TFS` with the student count published — 80 rows (student
counts 10–161); all three `TFS` — 57 rows. No row has a published exit
count with a suppressed student count, and no row has a published rate
with a suppressed count.

Reconciliation (FY2025): where all three are published, |rate/100 −
exit/students| ≤ 0.000487 (98 rows); no row has exit count > student
count.

Row order: the FY2025 file is not sorted by code (its first row is `698`
McIntosh County; `601` Appling County is row 94). No ETL impact.

#### District-file row counts

| Year | Era | Rows | EL_EXIT_COUNT non-null n | EL_STUDENT_COUNT non-null n | EL_EXIT_RATE non-null n | Notes |
|------|-----|------|--------------------------|-----------------------------|-------------------------|-------|
| 2019 | Era 1 | 213 | 92  | 166 | 92  | Three individual `State Schools-…` rows (`7991893` Atlanta Area School for the Deaf, `7991894` Georgia Academy for the Blind, `7991895` Georgia School for the Deaf — all metrics `TFS`); no `799` aggregate. |
| 2020 | Era 1 | 210 | 88  | 167 | 88  | No State Schools rows at all — neither individual `State Schools-…` rows nor a `799` aggregate (verified: zero rows matching `(?i)state school` or a 799-prefix code). |
| 2021 | Era 1 | 222 | 84  | 174 | 84  | First year `State Schools` (SYSTEM_ID 799) appears as a single aggregate row. |
| 2022 | Era 1 | 223 | 96  | 175 | 96  | |
| 2023 | Era 2 | 227 | 105 | 179 | 105 | One null `SYSTEM_NAME` for SYSTEM_ID `890` (all metrics suppressed). |
| 2024 | Era 1 | 235 | 105 | 178 | **235** | EL_EXIT_RATE quirk — see ETL Considerations. |
| 2025 | Era 2 | 235 | 98  | 178 | 98  | Rate co-suppressed with the counts again (2024 quirk not repeated). 3 LEAs new vs 2024, 3 gone (see ETL Considerations). |

#### District-file suppression

The only suppression marker across all district files is the literal string
`TFS`. All bronze cells with no published value contain this marker, never
empty / null (except the 890 SYSTEM_NAME cases noted above).

| Column | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|--------|------|------|------|------|------|------|------|
| EL_EXIT_COUNT  | 121 | 122 | 138 | 127 | 122 | 130 | 137 |
| EL_STUDENT_COUNT | 47 | 43 | 48 | 48 | 48 | 57 | 57 |
| EL_EXIT_RATE  | 121 | 122 | 138 | 127 | 122 | **0** (Float64; numeric values published for every row) | 137 |

### State files (state_FY2019 – state_FY2025)

Each state file contains exactly **one row** — the statewide aggregate for
that fiscal year. Three schema eras detected by column signature:

#### State Era 1: 2019, 2020, 2021 (`STATE_`-prefixed metric columns)

| Column | Description |
|--------|-------------|
| FISCAL_YEAR | 4-digit fiscal year. |
| STATE_EL_EXIT_COUNT | Statewide count of EL students who exited services. |
| STATE_EL_STUDENT_COUNT | Statewide total EL student population. |
| STATE_EL_EXIT_RATE | Statewide exit rate, 0–100 percent. |

#### State Era 2: 2022, 2024 (no prefix)

The `STATE_` prefix is dropped — otherwise identical to State Era 1. Note:
State Era 2 is non-contiguous (2023 sits between the two State Era 2 files
and uses State Era 3).

| Column | Description |
|--------|-------------|
| FISCAL_YEAR | 4-digit fiscal year. |
| EL_EXIT_COUNT | Same as State Era 1's `STATE_EL_EXIT_COUNT`. |
| EL_STUDENT_COUNT | Same as State Era 1's `STATE_EL_STUDENT_COUNT`. |
| EL_EXIT_RATE | Same as State Era 1's `STATE_EL_EXIT_RATE`. |

#### State Era 3: 2023, 2025 (extra constant descriptor columns)

Same metric columns as State Era 2, plus three constant identifier columns
that all carry `"State of Georgia"` or the report-name string. The header
also begins with a literal `#` on `#RPT_NAME` (Polars reads it as a regular
column name). The FY2025 state file (186 bytes, LF line endings, every field
quoted) has exactly the FY2023 header and constants; like the district
group, the state eras alternate by year (Era 2 in 2024, Era 3 in 2025).

| Column | Description |
|--------|-------------|
| #RPT_NAME | Constant `EL_EXIT_RATES_STATE_LEVEL`. Drop during transform. |
| FISCAL_YEAR | `2023` or `2025`. |
| SYSTEM_ID | Constant `State of Georgia`. Drop. |
| SYSTEM_NAME | Constant `State of Georgia`. Drop. |
| EL_EXIT_COUNT | Same as State Era 2. |
| EL_STUDENT_COUNT | Same as State Era 2. |
| EL_EXIT_RATE | Same as State Era 2. |

#### State-file values (one row per file)

| Year | EL_EXIT_COUNT | EL_STUDENT_COUNT | EL_EXIT_RATE |
|------|---------------|------------------|--------------|
| 2019 | 12,125 | 121,921 | 9.94 |
| 2020 | 11,841 | 127,512 | 9.29 |
| 2021 | 9,627  | 124,925 | 7.71 |
| 2022 | 14,348 | 136,295 | 10.53 |
| 2023 | 14,215 | 143,070 | 9.94 |
| 2024 | 15,519 | 155,372 | 9.99 |
| 2025 | 17,027 | 154,590 | 11.01 |

FY2025 check: 17,027 / 154,590 = 11.0143%, published as 11.01. FY2025 is
the first year the statewide EL count falls (155,372 → 154,590) while the
exit count rises (15,519 → 17,027), so the rate jumps about one point;
the published values are internally consistent.

#### State-file suppression

No suppression markers appear in any state file. State totals are large
enough (>100k students) that no privacy threshold is triggered. The
`FISCAL_YEAR` and three metric columns in all seven files load as pure
numeric types (or as Utf8 with no `TFS` markers when read with
`infer_schema_length=0`).

## ETL Considerations

- **Two file groups, five eras (two district, three state).** The
  transform routes each file by the filename prefix (`district_` or
  `state_`) to a group-specific handler, then within each group detects
  the era by column presence. This is required, not just resilient: FY2025
  reintroduced `#RPT_NAME` (district Era 2, state Era 3) after FY2024 had
  dropped it, so eras alternate by year. The FY2025 files match the
  existing FY2023 signatures exactly; no new era.
- **FY2025 file names (publisher side).** The 2025 downloads are named
  `EL_EXIT_RATES_DISTRICT_LEVEL_2025_…csv` / `EL_EXIT_RATES_STATE_LEVEL_2025_…csv`
  (plural `RATES`). They are renamed into the `{detail_level}_FY{YYYY}.csv`
  pattern in bronze, so the transform's filename-prefix routing and
  filename-year cross-check are unaffected.
- **Single suppression marker (`TFS`) — but inconsistent application.**
  All three district metric columns use the literal `TFS`. The transform
  must convert `TFS` → null before casting (handled by
  `read_bronze_file`'s built-in SUPPRESSION_VALUES). 2019–2023 district
  files use `TFS` for every metric column when a row is suppressed.
  **2024 is the exception**: `EL_EXIT_COUNT` and `EL_STUDENT_COUNT` use
  `TFS` (130 and 57 rows respectively), but `EL_EXIT_RATE` was published
  as a numeric value for every row. Across the 130 exit-suppressed rows
  the published rates span 0–100 (65 read `0`); 57 of the 130 also have
  `EL_STUDENT_COUNT` = `TFS` (46 of those read `0`; Ivy Preparatory
  Academy, SYSTEM_ID `7820612`, reads `100`). These rates are not derivable from
  suppressed counts and should be treated as suppressed too — null
  `el_exit_rate` whenever either `num_el_exits` or `num_el_students`
  is suppressed (which nulls 130 of 235 rows in 2024).
  **FY2025 returns to co-suppression**: `EL_EXIT_RATE` is `TFS` on exactly
  the 137 rows whose `EL_EXIT_COUNT` is `TFS`, so the rate mask is a no-op
  for 2025 (expected masked cells: still 130, all FY2024). The FY2024
  quirk is a one-year anomaly so far; keep the uniform mask in case it
  recurs.
- **`#RPT_NAME` is constant and informational only.** Drop it whenever
  it appears (district 2023 + 2025, state 2023 + 2025).
- **Era 3 state-row constants.** In the 2023 and 2025 state files, `SYSTEM_ID` and
  `SYSTEM_NAME` both equal `"State of Georgia"`. These are encoded in
  gold via `detail_level = "state"` and NULL geography keys; drop both
  bronze columns.
- **State-name-prefix column rename.** State Era 1 uses `STATE_EL_EXIT_COUNT`,
  `STATE_EL_STUDENT_COUNT`, `STATE_EL_EXIT_RATE`. The transform renames
  them to the canonical `EL_EXIT_COUNT` / `EL_STUDENT_COUNT` /
  `EL_EXIT_RATE` (which then become `num_el_exits` / `num_el_students`
  / `el_exit_rate` in gold).
- **Numeric columns are stored as quoted strings (district files).** All
  three district metric columns need explicit casts after the `TFS`
  replacement. `EL_EXIT_COUNT` and `EL_STUDENT_COUNT` are integers ≥ 10.
  `EL_EXIT_RATE` is a one-decimal-place float on a 0–100 scale (district
  files; whole-number rates are written without a decimal, e.g. `12`);
  state files publish the rate with two decimal places. FY2025 district
  rates span 5.4–41.0 where published (the 41.0 is `7820614`
  International Charter School of Atlanta, 16 / 39); the cross-year max
  stays within 0–100.
- **`SYSTEM_ID` district code formatting.** Codes are 3-digit standard
  (`601`–`899`) or 7-digit charter (`7820120`, `7830210`, `7991893`,
  etc.). Apply `.cast(pl.Utf8).str.zfill(3)` per
  `src/etl/education/CLAUDE.md` — never truncate. 7-digit codes are
  preserved as-is by `str.zfill(3)` because they already exceed the
  3-digit minimum.
- **Detail-level routing.** Every district-file row is `detail_level =
  "district"`. Every state-file row is `detail_level = "state"`. Per the
  education domain conventions, state rows have `district_code = NULL`
  and `school_code = NULL`. District rows have `district_code = SYSTEM_ID`
  and `school_code = NULL`.
- **Charter and state-school LEAs included.** Rows like `State Charter
  Schools-Georgia Cyber Academy` (`7820120`), `Commission Charter
  Schools-Pataula Charter Academy` (`7830210`), and `State Schools-Atlanta
  Area School for the Deaf` (`7991893`) are first-class district rows,
  not aggregates. Their 7-digit `district_code` will get a null
  `district_census_id` from `add_census_district_code()`, which is
  expected behavior.
- **Charter LEA composition changes year over year.** 2019 has 213 rows,
  2024 has 235 rows. The growth is driven primarily by new charter LEAs
  being added (e.g. `7820619` State Charter Schools- Utopian Academy for
  the Arts Trilith first appears in 2024) and by the State Schools
  representation changing: three individual `State Schools-…` rows
  (`7991893`–`7991895`) in 2019 only, none at all in 2020, then a single
  consolidated `799` row from 2021 onward. No `(year,
  district_code)` duplicates are present in any single bronze file.
- **FY2025 LEA roster (235 rows, same count as 2024).** New vs FY2024:
  `7820620` (Discovery Regional High School), `7830648` (Excelsior Village
  Academies), `7830649` (Rocky Creek Charter Academy) — all three with
  every metric `TFS`. Absent in FY2025 but present in FY2024: `7820121`
  (Utopian Academy for the Arts Charter School), `7820212` (Cherokee
  Charter Academy), `7830310` (Fulton Leadership Academy). Every FY2025
  `SYSTEM_ID` (after `zfill(3)`) exists in the rebuilt districts dimension
  (`data/gold/education/_dimensions/districts.parquet`), so the FK check
  should pass with no dimension change. FY2025 mix by dimension
  `district_type`: 180 standard, 13 state_charter, 39 commission_charter,
  1 state_school (`799`), 2 state_agency (`890`, `891`).
- **No 782/783 parent-coded rows.** No file in any year carries a bare
  3-digit `782` or `783` code (State / Commission Charter Schools parent
  roll-ups); every charter row uses its own 7-digit code.
- **FY2025 charter-name prefixes changed (dimension-only).** 21 FY2025
  charter names use new `State Specialty Schools I-` / `State Specialty
  Schools II-` prefixes in place of `State Charter Schools-` / `State
  Charter Schools II-` / `Commission Charter Schools-` (e.g. `7830210`
  Pataula Charter Academy, `7820614` International Charter School of
  Atlanta); the remaining charters keep the old prefixes. 18 names changed
  vs FY2024, all prefix-only except the cleanup of doubled names (e.g.
  `7830611` "Cirrus Charter Academy- Cirrus Charter Academy" → "Cirrus
  Charter Academy"). Codes are unchanged, and names are not in the fact
  table, so there is no gold impact.
- **`7830103` name.** This topic's district files name `7830103`
  `Commission Charter Schools-CCAT School` in every year FY2019–FY2025;
  the rebuilt districts dimension carries `Statesboro STEAM Academy` for the
  same code (latest name across all topics). The code is unchanged, so the
  fact rows are unaffected.
- **District 890 name.** NULL in FY2023 (unquoted empty field), an empty
  quoted string in FY2021, FY2022 and FY2024, absent in FY2019–2020, and
  `Department of Corrections` in FY2025. All metrics are suppressed in
  every year it appears. The row is still emitted to gold; the districts
  dimension carries the name (`Department of Corrections`, `state_agency`).
- **Filename year = `FISCAL_YEAR`.** Confirmed across all 14 files. Use
  `FISCAL_YEAR.cast(pl.Int32)` for the gold `year` column.
- **No demographic breakdown.** Every row is "All EL students" — there is
  no demographic dimension in this topic. Per data-cleaning-standards §5,
  omit the `demographic` column entirely.
- **Natural primary keys.** The natural key for the gold fact is
  `(year, district_code)` for district rows and `(year,)` for state rows.
  No `(year, district_code)` duplicates exist within the source bronze.

## Gold Schema Classification

| Bronze Column | Source File Group | Gold Role | Gold Name | Notes |
|---------------|-------------------|-----------|-----------|-------|
| #RPT_NAME | district 2023 + 2025, state 2023 + 2025 | not_in_gold | — | Constant report-name string; drop. |
| FISCAL_YEAR | both | fact_key | year | Cast to `pl.Int32`. |
| SYSTEM_ID | district (all years), state 2023 + 2025 | fact_key (district only) | district_code | Cast to `pl.Utf8`, `.str.zfill(3)`. State-row value (`State of Georgia`) is replaced by NULL via `null_aggregate_geography`. |
| SYSTEM_NAME | district (all years), state 2023 + 2025 | dimension_attribute / drop | — | District: stored in districts dimension table. State 2023 + 2025: constant `"State of Georgia"`, drop. |
| EL_EXIT_COUNT | district (all years), state 2022–2025 | fact_metric | num_el_exits | `pl.Int64`. `TFS` → NULL. |
| EL_STUDENT_COUNT | same as above | fact_metric | num_el_students | `pl.Int64`. `TFS` → NULL. |
| EL_EXIT_RATE | same as above | fact_metric | el_exit_rate | `pl.Float64` on 0–1 scale (bronze 0–100 ÷ 100). District 2024 quirk: null whenever either count column is null. |
| STATE_EL_EXIT_COUNT | state 2019–2021 | fact_metric | num_el_exits | Same as `EL_EXIT_COUNT`; renamed during transform. |
| STATE_EL_STUDENT_COUNT | state 2019–2021 | fact_metric | num_el_students | Same as `EL_STUDENT_COUNT`; renamed during transform. |
| STATE_EL_EXIT_RATE | state 2019–2021 | fact_metric | el_exit_rate | Same as `EL_EXIT_RATE`; renamed during transform. |
| — (synthesized) | both | fact_key | school_code | Always NULL — no school-level detail in this topic. |
| — (synthesized) | both | transient pipeline column | detail_level | `"district"` for district-file rows, `"state"` for state-file rows. **Not persisted in gold parquet** — `export_to_parquet` drops it and encodes the detail level in the output filename (`districts.parquet` / `states.parquet`), per `src/etl/education/CLAUDE.md` ("Columns NOT Stored in Fact Tables") and validator check 5 (star-schema compliance forbids a `detail_level` column). The approved v1 gold and its ODCS contract carry no `detail_level` property; the REST API surfaces detail-level selection via its own `detail` parameter. (An earlier revision of this doc claimed the column was persisted — that was never true of the emitted gold.) |
