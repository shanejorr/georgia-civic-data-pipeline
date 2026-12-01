# enrollment_by_grade — Bronze Data Structure

## Overview

- Topic: enrollment_by_grade
- Source: georgiainsights
- Files: **70 CSVs** = the two FTE snapshot cycles merged into one topic:
  - **Fall (October Cycle 1, `-1` suffix):** 36 files spanning fiscal years
    2010-2027 (one District CSV + one School CSV per fiscal year, 18 years × 2).
    The FY2027 fall pair (`Fiscal Year2027-1`, the October 6, 2026 count) was
    added on 2026-11-11 (UTC); before that the fall half stopped at 2026.
  - **Spring (March Cycle 3, `-3` suffix):** 34 files spanning fiscal years
    2010-2026 (17 years × 2). The FY2026 spring pair (`Fiscal Year2026-3`,
    the March 5, 2026 count) was added on 2026-10-24; before that the spring
    half stopped at 2025. GaDOE has not yet taken the FY2027 spring (March
    2027) count, so fiscal year 2027 has the fall half only.
- Unreadable files: none.
- This topic is the union of the two former period-split topics
  `enrollment_october_grade` (fall) and `enrollment_march_grade` (spring). The
  snapshot period — previously encoded only in the topic name — is folded into
  an `enrollment_period` column (`fall` / `spring`), matching the period
  vocabulary of the GOSA `enrollment_by_grade_level` topic.
- Year representation: encoded in the filename
  (`...Fiscal Year{YYYY}-{1|3} {District|School}.csv`); also embedded in the
  in-file preamble (`FTE Enrollment by Grade Level(PK-12) - Fiscal Year
  {YYYY}-{1|3} Data Report`). No year column inside the data itself.
- Period representation: encoded in the filename cycle suffix — `-1` = October
  Cycle 1 = **fall**; `-3` = March Cycle 3 = **spring**. Also confirmable from
  the preamble caption (October vs March date) and the `-{1|3}` in the
  preamble title line.
- Filename-to-data year offset: same. Per Georgia DOE convention, fiscal year
  YYYY = school year ending in YYYY. `Fiscal Year 2010-1` is the October 2009
  count (fall of the 2009-2010 school year); `Fiscal Year 2010-3` is the March
  2010 count (spring of the same year). The newest file follows the same rule:
  `Fiscal Year2026-3` is the March 5, 2026 count (spring of the 2025-26 school
  year), so it maps to `year = 2026`, the same year as the October 7, 2025
  count already held as `Fiscal Year2026-1`. `Fiscal Year2027-1` is the
  October 6, 2026 count (fall of the 2026-27 school year), so it maps to
  `year = 2027`, a new year.
- Detail levels: state (single State-Wide Total row at end of every file),
  district (District file rows + the per-district `System Total` rows in the
  School file), school (per-school rows in the School file).
- Percentage scale: N/A — every metric is an enrollment count (Int64 ≥ 0).
- Checksums generated: 2026-11-10 (all 70 files re-hashed; the 68 files held
  before this refresh hash exactly as recorded on 2026-10-25, so none was
  revised; the two `Fiscal Year2027-1` hashes match `_provenance.md`).

## Source Provenance

- **Source page**: Georgia Insights (GaDOE) public data downloads,
  https://georgiainsights.gadoe.org/data-downloads/.
- **Files held before 2026-10-24 (FY2010-1 through FY2026-1, FY2010-3 through
  FY2025-3; 66 files)**: exact acquisition-time URLs not recorded; retrieved
  date unknown (predates provenance tracking); method assumed manual download.
  On 2026-10-24 the FY2025-1, FY2025-3 and FY2026-1 files were compared with
  GaDOE's current copies and match, so they were not replaced.
- **FY2026 spring files (added 2026-10-24)**, base URL
  `https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/Student%20Demographics/Enrollment%20March/Grade/`:
  - `FTE Enrollment by Grade Fiscal Year2026-3 School.csv`
  - `FTE Enrollment by Grade Fiscal Year2026-3 District.csv`
  - **Retrieved**: 2026-10-24.
  - **Method**: scripted fetch (curl) of the publisher's download links, read
    from the download page that day. File names are unchanged from the
    publisher's.
- **FY2027 fall files (added 2026-11-11)**, from `_provenance.md` (written by
  `src/etl/education/georgiainsights/download.py`), base URL
  `https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/Student%20Demographics/Enrollment%20October/Grade/`:
  - `FTE Enrollment by Grade Fiscal Year2027-1 District.csv`
  - `FTE Enrollment by Grade Fiscal Year2027-1 School.csv`
  - **Retrieved**: 2026-11-11T01:58:35Z and 01:58:36Z (UTC); publisher
    Last-Modified Tue, 03 Nov 2026 17:47:11 GMT.
  - **Method**: scripted fetch by the Georgia Insights downloader. File names
    are unchanged from the publisher's.
  - The same run verified the held FY2026-1 and FY2026-3 files identical to
    the publisher's current copies (2026-11-11T00:41Z, `_provenance.md`).

## File Checksums

Generated: 2026-11-10. All 70 files. The 68 files held before this refresh
match the hashes recorded on 2026-10-25 (the 66 files relocated from the two
source topics on 2026-05-22 and the FY2026 spring pair fetched 2026-10-24); the
two `Fiscal Year2027-1` files are new.

### Fall (October Cycle 1, `-1`)

| File | SHA-256 |
|------|---------|
| FTE Enrollment by Grade Fiscal Year2010-1 District.csv | d4c54c35859c02d25a5807a143f18bda0ee1a6258b168ceb8711b29c2bf00862 |
| FTE Enrollment by Grade Fiscal Year2010-1 School.csv | 240661628371efd270d9bd2b7e4f7503b156b0e9b4ba13f8c8ad83f2e4a3db1f |
| FTE Enrollment by Grade Fiscal Year2011-1 District.csv | 3dbb38684f5aeddb386a133e06be4b3249df3c149f69eb6e56e4da43ecb55c91 |
| FTE Enrollment by Grade Fiscal Year2011-1 School.csv | 5520fcee4300abdfcec684050b53cb5cf9a54a08b2b10298351e3f0be2e6769e |
| FTE Enrollment by Grade Fiscal Year2012-1 District.csv | da5f13306fa3f8a591570e51c2d67bd068c38856dc775e624d5ca9d09fd890d1 |
| FTE Enrollment by Grade Fiscal Year2012-1 School.csv | 99563c28574fa3a16192b2631b3414cbd0adb334468c1bb1bebcc152394af7ab |
| FTE Enrollment by Grade Fiscal Year2013-1 District.csv | d57f2d30bdac8379e3a3dbc9b6fca3b6ce00748e4c1ef0d8f12d11ec0939eacf |
| FTE Enrollment by Grade Fiscal Year2013-1 School.csv | d2363f0e146a443b19deebac15a797d654b05794820e790c75db77ac697fbe5b |
| FTE Enrollment by Grade Fiscal Year2014-1 District.csv | 2c41cb40b32cdcd690c8ffb6d32bdd928b0c6e16736fb18d7ce5230ea8ccd464 |
| FTE Enrollment by Grade Fiscal Year2014-1 School.csv | 4f0476958c949f29a4e7e76eb90a65f1ccb0f1449714311c360708b8f2cb7f10 |
| FTE Enrollment by Grade Fiscal Year2015-1 District.csv | 2e56faeaaeb0031861f1d78b3415add7e13e18903bd239be760a6e5a1be6ba8d |
| FTE Enrollment by Grade Fiscal Year2015-1 School.csv | 6530e4b01c0a678830ae939628c7239b01cd550dff90ed4a92ae99a300d0c423 |
| FTE Enrollment by Grade Fiscal Year2016-1 District.csv | 13bbcdb413d6290b3447a5a3aacfe74eccb769c0ae4fbcda32dd961723211b6d |
| FTE Enrollment by Grade Fiscal Year2016-1 School.csv | 55d2a6bbf078938616bdca0f07ae94cd3d3b82c2b8fe40a8824c82c658665f13 |
| FTE Enrollment by Grade Fiscal Year2017-1 District.csv | ae1e6e9dc2e11c88c6393f1b6ed2d4c93775404d77bf0ac945d0fa9262b2583b |
| FTE Enrollment by Grade Fiscal Year2017-1 School.csv | e00822c2821bba6b5465bb4ff28f5dcf8660ffb21f4b9c0f1c284f7ec8d6e40c |
| FTE Enrollment by Grade Fiscal Year2018-1 District.csv | 8270397141094afe6b86c870fc9777b3b9e62dccb7428fc89625c83430ef52e2 |
| FTE Enrollment by Grade Fiscal Year2018-1 School.csv | 8777f27f291f0d53eb3b359f498e3620822cb2346a947f4bb2487491a78df01a |
| FTE Enrollment by Grade Fiscal Year2019-1 District.csv | 4bbff38bf5326503a37050a3fe4acffa030a93b1e6ff2b87bac39d0b36d785a5 |
| FTE Enrollment by Grade Fiscal Year2019-1 School.csv | 561bba9a63e551b6770de0cad0a1442cbe3c601d4c461b1e3e3109e56a5a92b7 |
| FTE Enrollment by Grade Fiscal Year2020-1 District.csv | 8bc3f73c5a1bb04a0cb8dd225b7af93afb7fb0c5392e1d7ffd78f4c9089de4f8 |
| FTE Enrollment by Grade Fiscal Year2020-1 School.csv | 4fe9914bfcea92e50382db0516c7cae85fa8c24f978871a518b1748608e7ee41 |
| FTE Enrollment by Grade Fiscal Year2021-1 District.csv | 081d92883ba7f15ebe4e06fa4a7aacece99055d8c975f5d5e34205ed8426f5b6 |
| FTE Enrollment by Grade Fiscal Year2021-1 School.csv | 6313ab47ea1b0e68629d932e8a158e0a38763ecf721b74b2da9d1a8ff6b086d8 |
| FTE Enrollment by Grade Fiscal Year2022-1 District.csv | 02b527cae15685f0c7639d31b0d0d5a0b4c2c75a5156ce16c0f79b338f032dc0 |
| FTE Enrollment by Grade Fiscal Year2022-1 School.csv | a175dd04e1a5d0623272f891b06a03cfa38c00119faf745d3410ffa1a8f6bdc0 |
| FTE Enrollment by Grade Fiscal Year2023-1 District.csv | 88ae1a906afca06b6f2297b3d1a6a1d728b673eb490bb94d3b170f520817265a |
| FTE Enrollment by Grade Fiscal Year2023-1 School.csv | 6131c073d0a0c4934255004cdc61689870aad392112d82e0c299f329104d810c |
| FTE Enrollment by Grade Fiscal Year2024-1 District.csv | 49bb875bdb9b83a37e91f3fe850e0419b4b067c9d52ffc6db4c8b4d723833b05 |
| FTE Enrollment by Grade Fiscal Year2024-1 School.csv | 1a929ce9b0371900b719a45229c028bdbc25773208a4170c96b4f2f78a47c2da |
| FTE Enrollment by Grade Fiscal Year2025-1 District.csv | ab7c499085ee1db027eb8c5f6f002f79dcfb5c93145d7e157b133592585af7ae |
| FTE Enrollment by Grade Fiscal Year2025-1 School.csv | 02de54ce36bbeb52158de4fc8d55584e838647b88cff1ee6ae560971a9feb90a |
| FTE Enrollment by Grade Fiscal Year2026-1 District.csv | 7ba7f63018658c32ca09c7ba684d07f84be10acbbf71e341d11c7efbe456d9c5 |
| FTE Enrollment by Grade Fiscal Year2026-1 School.csv | e1aa4723bf029061600c60ce69ffd77ff6681f6297dab9288987bc3f8206eade |
| FTE Enrollment by Grade Fiscal Year2027-1 District.csv | 2b217092e2aee1fe0db58336ad643898d0d665432f248829cf4c08b90a9ded80 |
| FTE Enrollment by Grade Fiscal Year2027-1 School.csv | 62adcb9e14dd4c8bbf306edacd4a0883080a2c716fa048605752cd46262361c4 |

### Spring (March Cycle 3, `-3`)

| File | SHA-256 |
|------|---------|
| FTE Enrollment by Grade Fiscal Year2010-3 District.csv | 2398f0073cb198ec881d9265401dba44fe0a6ddd03aaa37350544666bd4a2eef |
| FTE Enrollment by Grade Fiscal Year2010-3 School.csv | 31f37e4fc90eba74df9a53bddce8de45a4f46004238420e8675234c05aebf0a7 |
| FTE Enrollment by Grade Fiscal Year2011-3 District.csv | b73b23029de3708f4a5634fc7e55870a8a6ec234057616ef5d4ab152e0c282b4 |
| FTE Enrollment by Grade Fiscal Year2011-3 School.csv | 636bf09ac1e938a89b099445abcdeda967200ac69a3012ba30d435f1cff4618d |
| FTE Enrollment by Grade Fiscal Year2012-3 District.csv | adfc415bf44b33d49c1d471539ed0ec108af716e3a7d2c00c84ec8e53a602efa |
| FTE Enrollment by Grade Fiscal Year2012-3 School.csv | d4f21e75395c9f720e11514a8c6178e05a7623a48dc6119822c5ab92e18a9a8e |
| FTE Enrollment by Grade Fiscal Year2013-3 District.csv | 40d9a29d01a5c459f1749c37eb69f04a6b54392a3062011857e39fed037abd6a |
| FTE Enrollment by Grade Fiscal Year2013-3 School.csv | 078643e620faecc5829434ef80d5c98ae5068dcf79b48163e927b6bb173d3052 |
| FTE Enrollment by Grade Fiscal Year2014-3 District.csv | f3a3a3bda54cdeafe34b466be04f6578d07c5aadf39f5910e283c52fd91cd559 |
| FTE Enrollment by Grade Fiscal Year2014-3 School.csv | b02e19e5115ef60cb0bf5e7ca448903946304c28f2ecec795b92d9bdbd8aa7e7 |
| FTE Enrollment by Grade Fiscal Year2015-3 District.csv | aba7bba004382815ec42c2985068e9a62ccad3d8fae8cb07294a1ea4c8cc65e7 |
| FTE Enrollment by Grade Fiscal Year2015-3 School.csv | bd2fbc3e7de91b951524afb264dc56fdf60f49bb0c6a1768304c1da844c68ee3 |
| FTE Enrollment by Grade Fiscal Year2016-3 District.csv | 23d4d601b46f913563c6849885e0b4301fcfc7abc9c2916514da8eb1639b1074 |
| FTE Enrollment by Grade Fiscal Year2016-3 School.csv | 070fa1fa465183017b999755d9820b0f757e4ffdf50229f1e4f609167c8cb519 |
| FTE Enrollment by Grade Fiscal Year2017-3 District.csv | d017382202dd0ee0c776523e5d1f2958900892e7d90ceac8433f845681802262 |
| FTE Enrollment by Grade Fiscal Year2017-3 School.csv | 730f60cbe814b220f2a6aa3b9bfc6dfba352672a4056542a512f9ceb991bcf08 |
| FTE Enrollment by Grade Fiscal Year2018-3 District.csv | 7b0ad5596567d3ed117c9d65303cb30c0054b2398b4ed3366182cffe21e8d3ae |
| FTE Enrollment by Grade Fiscal Year2018-3 School.csv | 1968a8ea78b7e91750b738c05aedda96f973d2d56aab68f216325611d2d7d255 |
| FTE Enrollment by Grade Fiscal Year2019-3 District.csv | 3f6e48ab431bcc06ab2b08d7e7d5fc70a2521c0957d74427cdde08fe9cf7bd71 |
| FTE Enrollment by Grade Fiscal Year2019-3 School.csv | b1c1d7786ed0f7e49b07b8b166392eaae9b85bc9434f8baddefa4c9286cff323 |
| FTE Enrollment by Grade Fiscal Year2020-3 District.csv | 762c0787d4df52e18862de4ccaf6cf8e2ec8e410f6fb77263b91bceff59ce26d |
| FTE Enrollment by Grade Fiscal Year2020-3 School.csv | 537a05945f7db16b784f3182c4a530942cc91a0ca65c3b4629d788f3b0551000 |
| FTE Enrollment by Grade Fiscal Year2021-3 District.csv | 57e4ac2ec6f98153320f5ddab8ea92d4c583ba8f5802e46e7a795de887f8952b |
| FTE Enrollment by Grade Fiscal Year2021-3 School.csv | a44c0fe253e497cb4bc317d4ad8ac7f9c2ed96e20fe3fce246fa6b3ac9e52ea9 |
| FTE Enrollment by Grade Fiscal Year2022-3 District.csv | 1c4d94bc165a7e6a54a6cba2909bef6bb9da16806d973cd025f6d3201e894d03 |
| FTE Enrollment by Grade Fiscal Year2022-3 School.csv | fd061da66b60732927e6843b2453626e819bb9363ac291eb77f1bc997b990871 |
| FTE Enrollment by Grade Fiscal Year2023-3 District.csv | 8da7d110d7aec16a231505cc4f5c302d22311ba022768a8553f31c33805f2f25 |
| FTE Enrollment by Grade Fiscal Year2023-3 School.csv | 9d2b6e474c424ca08c0d01392eb410e86c0adbd2cd48df28edb879c7031ff99a |
| FTE Enrollment by Grade Fiscal Year2024-3 District.csv | d0fb210ef1bed0578deb08c67b3cd0ea94118b851f15997ad3ec148425698342 |
| FTE Enrollment by Grade Fiscal Year2024-3 School.csv | 86f0b17a67c8396e5235155866057cf4977f1474c7cd1250d30b3142611c7ae3 |
| FTE Enrollment by Grade Fiscal Year2025-3 District.csv | 863768e473c8e4b9a25afa95a73f6e4b3447d115d9a5cbe6cdce81a0ab3bc4e2 |
| FTE Enrollment by Grade Fiscal Year2025-3 School.csv | bc6631bb5a2bbb4b1ef8b7a2fd365746c507902354fd74ada548481b995ff4d8 |
| FTE Enrollment by Grade Fiscal Year2026-3 District.csv | fa6a033c7a08e44b260860e8563ca63047217eebbd10d369ca86e80d4be949cc |
| FTE Enrollment by Grade Fiscal Year2026-3 School.csv | a2c108ccce6a32ec16582b59710ea55db968f0784f3515d69474cac93f4eba24 |

## Summary

GaDOE FTE (Full-Time Equivalent) enrollment counts for every Georgia public
school and district, broken out by grade level (Pre-K, Kindergarten,
Grades 1-12). The single metric is **headcount enrollment per grade per entity
per snapshot period**. Georgia takes two FTE counts per school year for
funding-formula calculations: the **October** count (first Tuesday of October,
Cycle 1, fall) and the **March** count (first week of March — the first
Thursday in 15 of 17 years, the first Friday in 2013 and 2022, per the file
preamble captions, e.g. "March 4, 2010 (FTE 2010-3)", "March 1, 2013 (FTE
2013-3)", "March 6, 2025 (FTE 2025-3)", "March 5, 2026 (FTE 2026-3)"; Cycle 3,
spring). An earlier draft
of this sentence said "third Tuesday of March", which no spring caption
supports (corrected 2026-09-05). This topic carries both, distinguished by
`enrollment_period`. There
is no demographic breakdown (no race, gender, or special-population columns) —
the only dimensions are geography (district/school), grade, and the snapshot
period.

Each file also contains a pre-aggregated `Total` column equal to the row-wise
sum of the 14 grade columns (verified bit-exact for every row in every file of
both periods); this is the same `Total` enrollment used in many other GaDOE
topics' denominators.

The two snapshot families are structurally identical — identical column
headers, identical sheet layout, identical row-type conventions, and the same
quirks (column-header whitespace, the `SChool` typo, the state-schools era
split). They differ only in the filename suffix (`-1` fall vs `-3` spring), the
preamble caption (October vs March date), and the exact bounds of the
state-schools split era (see ETL Considerations).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (unchanged by the FY2026 spring and FY2027 fall
  files, which carry the same 15 count columns and nothing else)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Students enrolled on a GaDOE FTE count date (October or March) | the 14 grade columns + `Total` (unpivoted into one `num_students` with `grade_level`) | `num_students` | `enrollment_by_grade` (existing) |

The 14 grade counts are a subset hierarchy of `Total` (they sum to it exactly),
so they are one family. The two count dates are same-event variants (the same
enrollment headcount taken at two points in the school year), kept apart by the
`enrollment_period` grain column and declared non-additive across it.

## Eras

### Single layout, two periods (fall 2010-2027; spring 2010-2026)

Column names are **identical across all years and both periods** for both the
District file (17 columns) and the School file (18 columns — adds
`SChool Name`). The District and School files differ only in (a) the presence
of the `SChool Name` column and (b) some leading-whitespace differences in
column headers (see ETL Considerations).

#### District file columns (17 columns)

Column header strings shown verbatim — note the leading spaces:

| Column (verbatim) | Description |
|-------------------|-------------|
| `System ID` | GOSA district code. 3 digits for standard districts (e.g., `601`), 7 digits for state charter / state specialty schools (e.g., `7820108`). Also used as a sentinel: blank/whitespace value identifies the State-Wide Total row at the end of the file. |
| `' System Name'` (leading space) | District name in title case (e.g., `Appling County`). `State-Wide Total` for the state row. **Null/empty** in the split era for the three state schools (System IDs `7991893/4/5`). |
| `' Total'` (leading space) | Int64. Total FTE enrollment across all grades; equals the row-wise sum of the 14 grade columns (verified). |
| `' Grade PK'` (leading space) | Int64. Pre-Kindergarten enrollment count. |
| `Grade KK` | Int64. Kindergarten enrollment count. |
| `' Grade 01'` (leading space) | Int64. Grade 1 enrollment. |
| `Grade 02` ... `Grade 12` | Int64. Grades 2-12 enrollment counts. |

#### School file columns (18 columns)

Same as District plus `SChool Name`. Subtle whitespace differences vs the
District file (`'Grade PK'` no leading space in School vs `' Grade PK'` with
leading space in District):

| Column (verbatim) | Description |
|-------------------|-------------|
| `System ID` | Same as District file. |
| `' System Name'` | Same as District file (null in District file vs `''` empty string in School file for the split-era state schools — both mean "missing name"). |
| `' SChool Name'` | School name in title case, prefixed with the 4-digit GOSA school code: `NNNN-School Name`. **Special values:** `' System Total'` (with leading space) for per-district aggregate rows; `'  '` (whitespace) on the State-Wide Total row. **Anomaly:** in the split era the three state schools appear as `1893-N/A`, `1894-N/A`, `1895-N/A`. |
| `' Total'` | Int64. Same as District file. |
| `Grade PK` (no leading space) | Int64. Pre-Kindergarten enrollment. |
| `Grade KK` ... `Grade 12` | Int64. Kindergarten and Grades 1-12. |

#### Row Counts Per File

(School-file totals **include** the single State-Wide Total row at the end of
every file plus one `System Total` row per district.)

##### Fall (`-1`)

| Year | District rows (incl. State-Wide) | School rows (incl. all aggregates) | School rows: per-district `System Total` | School rows: actual schools |
|-----:|----:|----:|----:|----:|
| 2010 | 187 | 2,458 | 186 | 2,271 |
| 2011 | 193 | 2,485 | 192 | 2,292 |
| 2012 | 197 | 2,489 | 196 | 2,292 |
| 2013 | 199 | 2,474 | 198 | 2,275 |
| 2014 | 199 | 2,462 | 198 | 2,263 |
| 2015 | 199 | 2,466 | 198 | 2,267 |
| 2016 | 204 | 2,468 | 203 | 2,264 |
| 2017 | 208 | 2,500 | 207 | 2,292 |
| 2018 | 214 | 2,514 | 213 | 2,300 |
| 2019 | 214 | 2,516 | 213 | 2,302 |
| 2020 | 216 | 2,516 | 215 | 2,300 |
| 2021 | 222 | 2,528 | 221 | 2,306 |
| 2022 | 224 | 2,537 | 223 | 2,313 |
| 2023 | 227 | 2,541 | 226 | 2,314 |
| 2024 | 235 | 2,557 | 234 | 2,322 |
| 2025 | 235 | 2,558 | 234 | 2,323 |
| 2026 | 238 | 2,554 | 237 | 2,316 |
| 2027 | 241 | 2,562 | 240 | 2,321 |

##### Spring (`-3`)

| Year | District rows (incl. State-Wide) | School rows (incl. all aggregates) | School rows: per-district `System Total` | School rows: actual schools |
|-----:|----:|----:|----:|----:|
| 2010 | 187 | 2,457 | 186 | 2,270 |
| 2011 | 195 | 2,485 | 194 | 2,290 |
| 2012 | 197 | 2,488 | 196 | 2,291 |
| 2013 | 199 | 2,472 | 198 | 2,273 |
| 2014 | 199 | 2,463 | 198 | 2,264 |
| 2015 | 199 | 2,466 | 198 | 2,267 |
| 2016 | 204 | 2,467 | 203 | 2,263 |
| 2017 | 208 | 2,499 | 207 | 2,291 |
| 2018 | 214 | 2,513 | 213 | 2,299 |
| 2019 | 214 | 2,516 | 213 | 2,302 |
| 2020 | 216 | 2,516 | 215 | 2,300 |
| 2021 | 222 | 2,528 | 221 | 2,306 |
| 2022 | 224 | 2,537 | 223 | 2,313 |
| 2023 | 227 | 2,541 | 226 | 2,314 |
| 2024 | 235 | 2,557 | 234 | 2,322 |
| 2025 | 235 | 2,558 | 234 | 2,323 |
| 2026 | 238 | 2,554 | 237 | 2,316 |

Each year/period's District file has exactly one State-Wide Total row at the
end; each School file has one State-Wide Total row plus one `System Total` row
per district. The District file row count minus 1 = the School file
`System Total` count, every year/period — verified.

#### Suppression Markers

**None.** Verified cell-by-cell across all 70 files in both periods (the two
FY2026 spring files re-checked on 2026-10-25 and the two FY2027 fall files on
2026-11-10: every `Total` and grade cell is a non-negative integer, no nulls).
The only
"non-numeric" value found in any column read as Utf8 is the literal `' '`
(single space) in `System ID` on the State-Wide Total row, a structural
sentinel, not a suppression marker. All grade columns and the `Total` column
are clean integer counts in every row of every file. (Enrollment headcounts are
not small-cell suppressed; suppression applies to rate metrics and demographic
breakdowns, neither of which exists here.)

### FY2026 spring files (added 2026-10-24)

Analyzed 2026-10-25. **Same era**: the raw header line of both new files is
byte-identical to every earlier file of its type (one distinct District header
and one distinct School header across all 68 files), so the era's spring range
simply extends to 2026. No new grade labels: the same 14 `Grade PK`..`Grade 12`
columns plus `Total`.

- **Preamble**: line 2 is `FTE Enrollment by Grade Level(PK-12) - Fiscal Year
  2026-3 Data Report`; line 3 is `" March 5, 2026 (FTE 2026-3)"` (March 5, 2026
  is the first Thursday of March). The caption has a leading space inside the
  quotes, as the FY2026-1 caption (`" October 7, 2025 (FTE 2026-1)"`) does; no
  earlier spring caption has it. The transform reads only line 2, so this does
  not matter.
- **Read check**: District 238 data lines → 238 parsed rows; School 2,554 →
  2,554. No quoted multi-line fields.
- **Rows**: District file 238 (237 districts + State-Wide Total); School file
  2,554 (2,316 schools + 237 `System Total` + 1 State-Wide Total). Identical
  entity set to the FY2026-1 (October) files: no district or school is added
  or dropped between the two FY2026 counts.
- **System ID**: 183 three-digit codes, 54 seven-digit codes, and the `' '`
  state sentinel (District file). No other shapes. No duplicate
  `(System ID, school code)` pair in the School file; every school row matches
  `^\d{4}-`.
- **Null counts**: zero in every column of both files.
- **Statistics (District file, incl. the state row)**: `Total` min 70
  (7830652 Simple Vue Academy Charter School), median 2,525, max 1,702,086 (the
  State-Wide Total); grade columns min 0.
- **Invariants re-verified on the new pair**: `Total` equals the sum of the 14
  grades on every row of both files; the two State-Wide Total rows are equal on
  all 15 counts; State-Wide Total = sum of the 237 district rows; every School
  file `System Total` row equals its District file row on all 15 counts; the
  school rows of each district sum to the district row on all 15 counts.
- **State schools**: consolidated under district `799` (`State Schools`, with
  schools `1893`/`1894`/`1895` under their proper names), as in every year since
  2020. No `N/A` school names.
- **Entity changes vs FY2025-3 (the previous spring file)**: five district
  codes appear: four new charter campuses, `7820622` (Cherokee Classical
  Academy School), `7830650` (Four Points Preparatory Academy), `7830651`
  (Movement School South Fulton Elementary) and `7830652` (Simple Vue Academy
  Charter School), plus `890` (Department of Corrections, school `0198`, 161
  students; it also appears in FY2022 and FY2026-1). Two disappear: `7830642`
  (Destinations Career Academy of Georgia (Virtual)) and `7830647` (RISE
  Preparatory Charter School). Nine school keys appear and 16 disappear in all
  (the district changes above, plus ordinary openings, closings and
  reorganizations; e.g. McDuffie County's `0179` Maxwell Elementary and `4050`
  Thomson Elementary drop out and a Maxwell Elementary appears under the new
  code `0295`).
  Every FY2026-3 district code and `(district, school)` pair is present in the
  rebuilt education dimensions.
- **Names** (not read by the transform; dimension concern): the charter
  campuses carry the GaDOE prefixes `State Specialty Schools I-` (state
  charters, `782xxxx`) and `State Specialty Schools II-` (commission charters,
  `783xxxx`) in `System Name`. In this bronze the prefix first appears in FY2025
  (both cycles); codes are unchanged. Two charter names differ from FY2025-3:
  `7830613` is now `BIA Charter School` (was `Brookhaven Innovation Academy`)
  and `7830619` `Jonquil Preparatory Academy` (was `International Academy of
  Smyrna`). One `System Name` differs between the two FY2026-3 files:
  `7820612` is `... Ivy Preparatory Academy  Inc` (double space, no comma) in
  the District file and `... Ivy Preparatory Academy, Inc` in the School file.
- **Plausibility**: the spring 2026 state total (1,702,086) is 0.75% below the
  fall 2026 count (1,715,031). Spring has been below fall in every year
  2010-2025, by 0.11% (2024) to 0.66% (2010), so the 2026 drop is slightly
  larger than any earlier year's but follows the same pattern.

### FY2027 fall files (added 2026-11-11)

Analyzed 2026-11-10. **Same era**: the raw header line of both new files is
byte-identical to every earlier file of its type (one distinct District header
across the 35 District files and one distinct School header across the 35
School files), so the era's fall range simply extends to 2027. No new grade
labels: the same 14 `Grade PK`..`Grade 12` columns plus `Total`.

- **Preamble**: line 2 is `FTE Enrollment by Grade Level(PK-12) - Fiscal Year
  2027-1 Data Report`; line 3 is `" October 6, 2026 (FTE 2027-1)"` (October 6,
  2026 is the first Tuesday of October), with the same leading space inside the
  quotes as both FY2026 captions.
- **Read check**: District 241 data lines → 241 parsed rows; School 2,562 →
  2,562. No quoted multi-line fields.
- **Rows**: District file 241 (240 districts + State-Wide Total); School file
  2,562 (2,321 schools + 240 `System Total` + 1 State-Wide Total).
- **System ID**: District file 183 three-digit codes, 57 seven-digit codes, and
  the `' '` state sentinel; School file 2,447 rows with three-digit codes, 114
  with seven-digit codes, 1 sentinel. No other shapes. No duplicate district
  code in the District file and no duplicate `(System ID, school code)` pair in
  the School file; every school row matches `^\d{4}-`.
- **Null counts**: zero in every column of both files.
- **Statistics**: District file (incl. the state row) `Total` min 13 (7820621
  Southern Rivers Completion High School), median 2,407, max 1,672,651 (the
  State-Wide Total); School file `Total` min 3 (646/0205 Dooly County Prep
  Academy and two Department of Juvenile Justice sites); grade columns min 0.
- **Invariants re-verified on the new pair**: `Total` equals the sum of the 14
  grades on every row of both files; the two State-Wide Total rows are equal on
  all 15 counts; State-Wide Total = sum of the 240 district rows; every School
  file `System Total` row equals its District file row on all 15 counts; the
  school rows of each district sum to the district row on all 15 counts.
- **State schools**: consolidated under district `799` (`State Schools`, with
  schools `1893`/`1894`/`1895` under their proper names), as in every year since
  2020. No `N/A` school names. District `890` (Department of Corrections,
  school `0198`, 267 students) is present, as in FY2026-1.
- **Entity changes vs FY2026-1 (the previous fall file)**: four district codes
  appear, all new charter campuses: `7820621` (Southern Rivers Completion High
  School, 13 students), `7830653` (Academy for Innovation in Medicine School,
  143), `7830654` (The Meliora School, 120) and `7830655` (Northwest Georgia
  Charter Academy, 129). One disappears: `7830645` (Zest Preparatory Academy
  School, 253 in fall 2026). 18 school keys appear (the four charter campuses;
  605/0304 Baldwin Success Academy School, 625/0521 REACH Public School,
  631/0385 Tapestry Public Charter School (Clayton), 631/0386 Riverdale Early
  Learning Center School, 651/0391 Creekside Elementary School, 667/1822 Murphy
  Middle School, 676/0116 Houston Connect, 710/0412 Receiving Hope Center,
  710/0413 Crossroads Elementary School, 721/0400 Langford-Tutt Middle School,
  725/0298 Seminole County Middle School, 727/0295 Eastanollee Elementary
  School, 774/0413 Irish Academy, 789/0199 Georgia Digital School at
  Thomasville City) and 13 disappear (605/0301 Midway Hills Primary, 660/0386
  Independence High School, 682/0202 Virtual Preparatory Academy of GA @
  Jenkins, 711/0392 Peach County Achievement Academy, 721/0301 Jenkins-White
  Elementary, 721/2050 Barton Chapel Elementary, 721/5058 Murphey Middle,
  721/5564 Tutt Middle, 727/0296 Stephens County Fifth Grade Academy, 758/1050
  Wilkinson County Primary, 761/1419 KIPP Soul Primary, 761/1422 KIPP Soul
  Academy, 7830645/0645 Zest Preparatory Academy School). The same 4 district
  codes and 18 school keys are new against FY2026-3, and the same 1 district
  and 13 school keys are gone.
- **Dimension coverage** (the education dimensions built 2026-10-29, as
  hydrated into this worktree): district code `7820621` and six school keys are
  **not** in them: 605/0304 Baldwin Success Academy School (87 students),
  625/0521 REACH Public School (145), 631/0386 Riverdale Early Learning Center
  School (210), 774/0413 Irish Academy (168), 7820621/0621 Southern Rivers
  Completion High School (13), 789/0199 Georgia Digital School at Thomasville
  City (156). The first transform run on 2026-11-10 failed its FK-integrity
  check on them; the dimensions were rebuilt the same day to add them, and the
  check now passes. The other 12 new school keys and 3 new district codes were
  already in the dimensions (most as name-only `active = false` rows from
  `SCHOOLS_ADDED` / `DISTRICTS_ADDED` in `build_dimensions.py`, which now
  appear in this bronze).
- **Names** (not read by the transform; dimension concern): `7830613` is `BIA
  Charter School` and `7830619` `Jonquil Preparatory Academy`, as in FY2026-3.
  `7820612` still reads `... Ivy Preparatory Academy  Inc` (double space, no
  comma) in the District file and `... Ivy Preparatory Academy, Inc` in the
  School file. 676/0116 is `Houston Connect` here; the schools dimension names
  that key `Houston County Win Academy` from earlier bronze.
- **Plausibility**: the fall 2027 state total (1,672,651) is 2.47% below fall
  2026 (1,715,031) and 1.73% below spring 2026 (1,702,086). It is the largest
  fall-to-fall drop in the 18 fall files (the next largest are -2.24% in 2021
  and -1.69% in 2026). The drop is broad: the largest districts all fall
  (Gwinnett -5,229, DeKalb -3,271, Cobb -2,933, Fulton -2,438, Clayton -2,082),
  as does every grade but grade 5 (+1.38%; kindergarten -4.96%). Jenkins County
  falls from 2,789 to 1,120 because its virtual school (0202) closed. These are
  the publisher's figures; nothing in the files suggests a parsing or coverage
  problem (all invariants hold).

## ETL Considerations

### File-Level Header Skip

Every CSV (both periods, both file types, every year) has the same 4-row
preamble before the column header row:

```text
Row 0: Georgia Department of Education
Row 1: FTE Enrollment by Grade Level(PK-12) - Fiscal Year YYYY-{1|3} Data Report
Row 2: "<Oct|October|March> D, YYYY... (FTE YYYY-{1|3})"
Row 3: (single space, not a truly blank line)
Row 4: System ID, System Name, ...   <-- actual column header
Row 5+: data rows
```

The transform reads with `pl.read_csv(..., skip_rows=4)` and verifies the
line-2 title + year before parsing.

### Period from the Cycle Suffix

`Fiscal Year YYYY-1` = October Cycle 1 = **fall**; `Fiscal Year YYYY-3` = March
Cycle 3 = **spring**. The transform parses the suffix from the filename (and
cross-checks it against the preamble cycle) and writes it to the
`enrollment_period` column with values `fall` / `spring` — matching the GOSA
`enrollment_by_grade_level` vocabulary. This is the only structural difference
between the two former topics; everything else is identical.

The FY2026 spring pair needs no new mapping: suffix `-3` maps to the existing
`spring` value, and the files land in the existing `year=2026` partition beside
the FY2026 fall rows (the year-2026 entity block goes from one period to two).
The transform's prose (module docstring, `main()` comment, the contract's
description and `year` column description, file counts) was updated on
2026-10-25 to say both periods span 2010-2026 across 68 files.

The FY2027 fall pair needs no new mapping either: suffix `-1` maps to `fall`,
and the files open a new `year=2027` partition that holds **fall rows only**
until GaDOE publishes the March 2027 (FY2027-3) count. So 2027 is the first
year with one period: a fall-versus-spring comparison has no 2027 pair, and
prose saying both periods cover every year must say the spring half ends at
2026. The table-wide `both_periods_present` check still holds (it asks only
that each period appear somewhere).

### Column Header Quirks (whitespace + typo)

Source column headers contain inconsistent leading whitespace and an embedded
typo (`SChool` not `School`). The transform strips every header at read; the
`SChool` typo is preserved because it is the real header. A rename-coverage
guard raises if any expected column is missing post-strip.

### Three Detail Levels Encoded Structurally

| Gold detail level | Source file | Identifying pattern |
|-------------------|-------------|---------------------|
| `state` | Either file (one kept) | `System ID` is whitespace-only / blank; row label is `State-Wide Total` |
| `district` | District file rows (excluding State-Wide) | `System ID` non-blank in the District file |
| `school` | School file only | `' SChool Name'` starts with `NNNN-` (i.e., not `System Total`, not whitespace) |

The transform reads district rows from the District file and school rows from
the School file; the School file's per-district `System Total` aggregate rows
are dropped (bit-equal to the District file rows, verified for every district
in every year/period). Both files publish an identical State-Wide Total row per
period; the transform keeps one copy.

### School Code Extraction

The 4-digit GOSA school code is the leading prefix of `' SChool Name'`
(`NNNN-Friendly Name`), extracted with `^(\d{4})-` and `zfill(4)`-padded
defensively. Verified across all years/periods: every actual school row matches
`^\d{4}-` (the only non-matches are aggregate rows, filtered out separately).
A failed extraction raises.

### State Schools (district 799) Era Split

The three state schools (`1893-Atlanta Area School for the Deaf`,
`1894-Georgia Academy for the Blind`, `1895-Georgia School for the Deaf`)
appear under two organizational structures depending on the year:

- **Consolidated under district `799`** with proper school names: fall
  2010-2011 and 2020-2027; spring 2010 and 2020-2026.
- **Split into three 7-digit pseudo-districts** `7991893`/`7991894`/`7991895`
  (school names `1893-N/A` etc., null/empty `System Name`): **fall 2012-2019;
  spring 2011-2019**. Note the boundary differs by one year between the two
  periods.

The transform preserves bronze identifiers as-is (district_code = the 7-digit
pseudo-code, school_code = `1893`/`1894`/`1895`) rather than remapping to 799 —
rewriting bronze IDs is discouraged. **Because IDs are never remapped, the
slightly different split boundary between the two periods needs no branching in
the transform** — it is documentation-only. Names are the dimension builder's
concern.

### Year + Period Come From the Filename, Not the Data

There is no `year`, `school_year`, or `period` column inside the data. The
transform injects `year` (parsed from the filename, cross-checked against the
preamble) and `enrollment_period` (parsed from the cycle suffix). Cast year to
`pl.Int32` per education domain.

### Total Equals Sum of Grades

The `Total` column is **always** the row-wise sum of the 14 grade columns
(verified bit-exact for every row in every file of both periods). It is
preserved as the `grade_level = 'all'` row in gold, and the
`all_equals_sum_of_grades` contract check re-asserts the identity on every
validation run.

### District Codes — Two Width Patterns

`System ID` is 3 digits (standard districts) or 7 digits (state charter /
specialty / state-school pseudo-districts). The transform uses `.str.zfill(3)`
(pads only if shorter; 7-digit codes pass through unchanged) and never
truncates.

### State-Wide Total Row Has Blank `System ID`

The State-Wide Total row has `System ID = ' '` (single space). The transform
identifies state rows by whitespace-only `System ID`, maps them to
`detail_level = state` with NULL district_code and school_code, BEFORE zfill so
the blank cannot mint a phantom district "000".

## Gold Schema

Long form, one row per `(year, district_code, school_code, enrollment_period,
grade_level)`:

| Gold column | Type | Source |
|-------------|------|--------|
| `year` | `pl.Int32` | Filename, cross-checked against preamble. |
| `district_code` | `pl.Utf8` | `System ID`; blank → NULL (state), `zfill(3)`. FK to districts dim. |
| `school_code` | `pl.Utf8` | 4-digit prefix of `' SChool Name'`; NULL for state/district rows. FK to schools dim. |
| `enrollment_period` | `pl.Utf8` | Cycle suffix: `-1` → `fall`, `-3` → `spring`. |
| `grade_level` | `pl.Utf8` | 14 grade columns + `Total`, normalized to `pk`/`k`/`01`..`12`/`all`. |
| `num_students` | `pl.Int64` | The 14 grade cells + `Total` cell, unpivoted. Renamed from the source topics' `student_count`. |

### Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `System ID` | fact_key | `district_code` | Blank → NULL (state), `zfill(3)`; FK to districts dimension |
| `System Name` | dimension_attribute | — | `district_name` in the districts dimension |
| `SChool Name` (4-digit prefix) | fact_key | `school_code` | `^(\d{4})-` prefix; FK to schools dimension |
| `SChool Name` (name part) | dimension_attribute | — | `school_name` in the schools dimension |
| `Total` | fact_metric | `num_students` at `grade_level = 'all'` | Int64 count |
| `Grade PK` .. `Grade 12` | fact_metric | `num_students` at `grade_level` `pk`/`k`/`01`..`12` | Unpivoted; Int64 counts |
| filename cycle suffix | fact_categorical | `enrollment_period` | `-1` → `fall`, `-3` → `spring` |
| filename year | fact_key | `year` | Int32 |

`detail_level` is carried internally for geography nulling / export splitting,
then dropped — it is implicit in the per-detail-level filename
(`states.parquet` / `districts.parquet` / `schools.parquet`). Output is split
per the education domain convention:

```text
data/gold/education/enrollment_by_grade/
  year=YYYY/
    states.parquet      # state-wide rows (both periods)
    districts.parquet   # district aggregate rows (both periods)
    schools.parquet     # school rows (both periods)
```

(The dimension joins live in `data/gold/education/_dimensions/`.)

## Provenance of This Merge

This topic supersedes the two former period-split topics:

- `enrollment_october_grade` → `enrollment_period = 'fall'`
- `enrollment_march_grade` → `enrollment_period = 'spring'`

The bronze CSV bytes are unchanged (relocated from the two source bronze dirs,
checksums identical). That covers the 66 files present at the merge; the FY2026
spring pair was fetched directly into this directory on 2026-10-24, and the
FY2027 fall pair on 2026-11-11. The transform was authored by merging the two source
transforms: a single shared body now threads `enrollment_period` (from the
cycle suffix) onto every row, renames the metric `student_count → num_students`,
and folds both snapshot families into one gold fact table. Every per-period
invariant carried over from the two source transforms' verification (see their
prior `bronze-data-structure.md` history): `Total == sum of 14 grades`,
School-file `System Total` rows bit-equal the District file, State-Wide twins
bit-equal across the District/School files, state = Σ districts, schools = Σ
district per grade — all re-asserted as contract quality checks, now grouped by
`enrollment_period`.
