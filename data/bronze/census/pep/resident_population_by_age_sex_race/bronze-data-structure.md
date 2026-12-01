# resident_population_by_age_sex_race — Bronze Data Structure

## Overview

- Topic: resident_population_by_age_sex_race
- Source: pep (U.S. Census Bureau, Population Estimates Program)
- Files: 6 data files (CSV), a county file and a state file per series, spanning July 1, 2000 to July 1, 2025, plus 6 file-layout PDFs
- Unreadable files: none
- Year representation: county files: a coded `YEAR` column (codes differ by file, below); state files: wide `POPESTIMATE{YYYY}` columns (July 1, YYYY)
- Filename-to-data year offset: no year in the filenames beyond the series name (`co-est00int` / `st-est00int` = 2000-2010 intercensal, `cc-est2020int` / `sc-est2020int` = 2010-2020 intercensal, `cc-est2025` / `sc-est2025` = Vintage 2025)
- Detail levels: state (state files) and county (county files, SUMLEV 050)
- Percentage scale: no percentages; every value is a whole-person count
- Checksums generated: 2026-11-13

## Source Provenance

Copied from `_provenance.md` (written by `src/etl/census/pep/resident_population_by_age_sex_race/download.py`).

- **Source URL** (all under `https://www2.census.gov/programs-surveys/popest/`):
  - `datasets/2020-2025/counties/asrh/cc-est2025-alldata-13.csv` and `datasets/2020-2025/state/asrh/sc-est2025-alldata6.csv`
  - `datasets/2010-2020/intercensal/county/asrh/cc-est2020int-alldata-13.csv` and `datasets/2010-2020/intercensal/state/asrh/sc-est2020int-alldata6.csv`
  - `datasets/2000-2010/intercensal/county/co-est00int-alldata-13.csv` and `datasets/2000-2010/intercensal/state/st-est00int-alldata.csv`
  - Layout PDFs beside each, from `technical-documentation/file-layouts/`.
- **Retrieved**: 2026-11-13
- **Method**: scripted fetch (keyless file pulls; files kept verbatim under the publisher's names)

## Summary

The Census Bureau's July 1 resident population estimates for Georgia and its
159 counties, cross-classified by five-year age group, sex, and race and
Hispanic origin. One measure: the estimated number of people in each
age-sex-race cell. County files are Georgia only; state files are national
(Georgia is `STATE == '13'`).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Residents on July 1 of a year | county: `TOT_*`, `NH{WA,BA,IA,AA,NA,TOM}_{MALE,FEMALE}`, `H_{MALE,FEMALE}`; state: `POPESTIMATE{YYYY}` | `population` (count) | `resident_population_by_age_sex_race` |

Every served column is the same count over a different age, sex or race cell
(a subset hierarchy of one population). The sibling topic
`census/pep/resident_population` serves the totals for the state, counties and
cities; this topic's all-ages, both-sexes, all-races rows equal its state and
county rows exactly (checked below).

## Detail Levels

- **County:** the county files, `SUMLEV == '050'`, 159 counties (`COUNTY`, 3
  digits; gold `county_fips` = `STATE + COUNTY`).
- **State:** the state files' Georgia rows (`STATE == '13'`). The county files
  have no state row; the state file's cells equal the sum of the counties
  exactly (checked below).

## Eras

Three series. The three county files share one layout family; the state
files differ by series.

### County files

| Column | Description |
|--------|-------------|
| SUMLEV | `050` on every row |
| STATE, COUNTY | FIPS codes (zero-padded strings) |
| STNAME, CTYNAME | State and county names |
| YEAR | Coded estimate date (key below) |
| AGEGRP | Coded age group (key below) |
| TOT_POP, TOT_MALE, TOT_FEMALE | All races |
| WA_, BA_, IA_, AA_, NA_, TOM_ × MALE/FEMALE | Race alone (and two or more races), any origin (not served) |
| WAC_ … NAC_ × MALE/FEMALE | Race alone or in combination (2010s and V2025 only; not served: overlapping) |
| NH_ × MALE/FEMALE | Not Hispanic, all races (not served) |
| NHWA_, NHBA_, NHIA_, NHAA_, NHNA_, NHTOM_ × MALE/FEMALE | Not Hispanic, by race alone, and two or more races (served) |
| NHWAC_ … NHNAC_ × MALE/FEMALE | Not Hispanic, race alone or in combination (2010s and V2025 only; not served) |
| H_ × MALE/FEMALE | Hispanic, any race (served) |
| HWA_ … HTOM_, HWAC_ … HNAC_ × MALE/FEMALE | Hispanic by race (not served: the Hispanic group is served whole) |

`co-est00int-alldata-13.csv` has 50 columns (no `*AC_` alone-or-in-combination
columns); the two later files have 80.

**`YEAR` key (per the layout PDFs):**

| File | Served codes (July 1) | Dropped codes |
|------|----------------------|---------------|
| `co-est00int-alldata-13.csv` | 2 = 2000 … 11 = 2009 | 1 = April 1, 2000 base; 12 = April 1, 2010 census; 13 = July 1, 2010 (2010 comes from the 2010s series) |
| `cc-est2020int-alldata-13.csv` | 2 = 2010 … 11 = 2019 | 1 = April 1, 2010 base; 12 = April 1, 2020 census |
| `cc-est2025-alldata-13.csv` | 2 = 2020 … 7 = 2025 | 1 = April 1, 2020 base |

**`AGEGRP` key:**

| File | Total | Groups |
|------|-------|--------|
| `co-est00int-alldata-13.csv` | `99` | `0` = age 0, `1` = 1-4, `2` = 5-9, … `17` = 80-84, `18` = 85+ |
| `cc-est2020int-alldata-13.csv`, `cc-est2025-alldata-13.csv` | `0` | `1` = 0-4, `2` = 5-9, … `17` = 80-84, `18` = 85+ |

### State files

| File | Layout |
|------|--------|
| `sc-est2025-alldata6.csv` | SUMLEV, REGION, DIVISION, STATE, NAME, SEX, ORIGIN, RACE, AGE, ESTIMATESBASE2020, POPESTIMATE2020 … POPESTIMATE2025 |
| `sc-est2020int-alldata6.csv` | SUMLEV, REGION, DIVISION, STATE, NAME, SEX, ORIGIN, RACE, AGE, ESTIMATESBASE2010, POPESTIMATE2010 … POPESTIMATE2019, CENSUS2020POP |
| `st-est00int-alldata.csv` | REGION, DIVISION, STATE, NAME, SEX, ORIGIN, RACE, AGEGRP, ESTIMATESBASE2000, POPESTIMATE2000 … POPESTIMATE2009, CENSUS2010POP, POPESTIMATE2010 (no SUMLEV; nation + states) |

Keys: `SEX` 0 total, 1 male, 2 female. `ORIGIN` 0 total, 1 not Hispanic, 2
Hispanic. `RACE` 1 White alone, 2 Black alone, 3 American Indian and Alaska
Native alone, 4 Asian alone, 5 Native Hawaiian and Other Pacific Islander
alone, 6 two or more races; the 2000s file adds 0 = all races. `AGE` (the two
later files) is single years 0 … 84 and 85 (85 and over). `AGEGRP` (2000s
file) is 0 total, 1 = 0-4 … 18 = 85+.

## Data Profile

## File Checksums

Generated: 2026-11-13

| File | SHA-256 |
|------|---------|
| CC-EST2020INT-ALLDATA.pdf | 95082572c1b4aacc3b9bc0c77ff29a543b005137ef531202f0cd8629f6e49bac |
| CC-EST2025-ALLDATA.pdf | 7bf3664fa56986d0267bac34d22eea4ae694cc9a92c676b53219f55728b8de6b |
| SC-EST2020INT-ALLDATA6.pdf | 8b79fee285d924a5ad09412e9d16b8f6089719454c31d22da204240a16f74601 |
| SC-EST2025-ALLDATA6.pdf | c1579d41c92e9b126a504857bc44907e36aaa6da3383d1a172344f831ad2d496 |
| cc-est2020int-alldata-13.csv | 624f11f5a32cde18ed8561a3303d6cd19e036148ff33f8c2dc5027fa231d2177 |
| cc-est2025-alldata-13.csv | 8a8bd747eaed19809adc7f913fb7a3958ae1f5697963d16eb51f97b09cb17a68 |
| co-est00int-alldata-13.csv | 239d96ee24bb2807968e7412fd51fec39cd429783e6f6213d9dee2862e34137a |
| co-est00int-alldata.pdf | 70f2641d3551a64489eb976970ced2d50b29d9d3401e66c46e056834ea5018d5 |
| sc-est2020int-alldata6.csv | a88c2879490e3283896e953d1aeddc8f9afb95cd90ab40f2910304a2548bd654 |
| sc-est2025-alldata6.csv | 505fd45bfb15b96c0da1d67cf54d47b3b4cb8765a7814de6e0629dabd13258aa |
| st-est00int-alldata.csv | a83f02d9deca8bc02ba9b03d124a9b28906f4a17e831953cc42c86da2aef6a8a |
| st-est00int-alldata.pdf | 7530c548e5eaae3c417575b9bf23f80f9275f1bfcc4a7428775d8af2b1c5c678 |

#### `cc-est2025-alldata-13.csv`: sample (5 Georgia rows, selected columns)

| SUMLEV | COUNTY | CTYNAME        | YEAR | AGEGRP | TOT_POP | TOT_MALE | NHWA_FEMALE | NHBA_MALE | NHTOM_FEMALE | H_MALE |
|--------|--------|----------------|------|--------|---------|----------|-------------|-----------|--------------|--------|
| 050    | 263    | Talbot County  | 1    | 2      | 233     | 120      | 34          | 63        | 13           | 2      |
| 050    | 241    | Rabun County   | 6    | 7      | 873     | 411      | 360         | 19        | 8            | 50     |
| 050    | 031    | Bulloch County | 7    | 8      | 5073    | 2451     | 1527        | 601       | 83           | 241    |
| 050    | 241    | Rabun County   | 5    | 9      | 858     | 387      | 399         | 3         | 13           | 53     |
| 050    | 061    | Clay County    | 3    | 10     | 137     | 71       | 23          | 48        | 2            | 0      |

#### `cc-est2025-alldata-13.csv`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | SUMLEV  | COUNTY     | CTYNAME        | YEAR     | AGEGRP   | TOT_POP      | TOT_MALE     | NHWA_FEMALE | NHBA_MALE   | NHTOM_FEMALE | H_MALE      |
|------------|---------|------------|----------------|----------|----------|--------------|--------------|-------------|-------------|--------------|-------------|
| count      | 21147.0 | 21147.0    | 21147          | 21147.0  | 21147.0  | 21147.0      | 21147.0      | 21147.0     | 21147.0     | 21147.0      | 21147.0     |
| null_count | 0.0     | 0.0        | 0              | 0.0      | 0.0      | 0.0          | 0.0          | 0.0         | 0.0         | 0.0          | 0.0         |
| mean       | 50.0    | 161.490566 | null           | 4.0      | 9.0      | 7257.777557  | 3511.747387  | 1824.853833 | 1047.478886 | 122.817515   | 412.59337   |
| std        | 0.0     | 92.990253  | null           | 2.000047 | 5.477355 | 38060.162868 | 18330.984089 | 7810.322673 | 6716.322474 | 654.897091   | 2971.323526 |
| min        | 50.0    | 1.0        | Appling County | 1.0      | 0.0      | 38.0         | 12.0         | 3.0         | 0.0         | 0.0          | 0.0         |
| 25%        | 50.0    | 81.0       | null           | 2.0      | 4.0      | 604.0        | 298.0        | 185.0       | 48.0        | 7.0          | 9.0         |
| 50%        | 50.0    | 161.0      | null           | 4.0      | 9.0      | 1360.0       | 665.0        | 459.0       | 125.0       | 18.0         | 34.0        |
| 75%        | 50.0    | 243.0      | null           | 6.0      | 14.0     | 3961.0       | 1897.0       | 1176.0      | 384.0       | 60.0         | 143.0       |
| max        | 50.0    | 321.0      | Worth County   | 7.0      | 18.0     | 1.098791e6   | 527968.0     | 205345.0    | 214777.0    | 19087.0      | 130903.0    |

#### `cc-est2025-alldata-13.csv`: null counts (Georgia rows: 21,147)

| SUMLEV | COUNTY | CTYNAME | YEAR | AGEGRP | TOT_POP | TOT_MALE | NHWA_FEMALE | NHBA_MALE | NHTOM_FEMALE | H_MALE |
|--------|--------|---------|------|--------|---------|----------|-------------|-----------|--------------|--------|
| 0      | 0      | 0       | 0    | 0      | 0       | 0        | 0           | 0         | 0            | 0      |

#### `sc-est2025-alldata6.csv`: sample (5 Georgia rows, selected columns)

| SUMLEV | STATE | NAME    | SEX | ORIGIN | RACE | AGE | ESTIMATESBASE2020 | POPESTIMATE2020 | POPESTIMATE2025 |
|--------|-------|---------|-----|--------|------|-----|-------------------|-----------------|-----------------|
| 040    | 13    | Georgia | 2   | 1      | 2    | 67  | 16912             | 16983           | 19955           |
| 040    | 13    | Georgia | 2   | 0      | 5    | 27  | 90                | 89              | 117             |
| 040    | 13    | Georgia | 0   | 0      | 6    | 34  | 4834              | 4846            | 5874            |
| 040    | 13    | Georgia | 2   | 0      | 5    | 24  | 96                | 100             | 116             |
| 040    | 13    | Georgia | 0   | 1      | 4    | 83  | 821               | 825             | 1275            |

#### `sc-est2025-alldata6.csv`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | SUMLEV | STATE  | NAME    | SEX      | ORIGIN   | RACE     | AGE       | ESTIMATESBASE2020 | POPESTIMATE2020 | POPESTIMATE2025 |
|------------|--------|--------|---------|----------|----------|----------|-----------|-------------------|-----------------|-----------------|
| count      | 4644.0 | 4644.0 | 4644    | 4644.0   | 4644.0   | 4644.0   | 4644.0    | 4644.0            | 4644.0          | 4644.0          |
| null_count | 0.0    | 0.0    | 0       | 0.0      | 0.0      | 0.0      | 0.0       | 0.0               | 0.0             | 0.0             |
| mean       | 40.0   | 13.0   | null    | 1.0      | 1.0      | 3.5      | 42.5      | 9228.131783       | 9244.267873     | 9735.355728     |
| std        | 0.0    | 0.0    | null    | 0.816585 | 0.816585 | 1.708009 | 24.827056 | 17020.857246      | 17028.256393    | 17204.979852    |
| min        | 40.0   | 13.0   | Georgia | 0.0      | 0.0      | 1.0      | 0.0       | 0.0               | 0.0             | 0.0             |
| 25%        | 40.0   | 13.0   | null    | 0.0      | 0.0      | 2.0      | 21.0      | 120.0             | 121.0           | 147.0           |
| 50%        | 40.0   | 13.0   | null    | 1.0      | 1.0      | 4.0      | 43.0      | 1220.0            | 1236.0          | 1486.0          |
| 75%        | 40.0   | 13.0   | null    | 2.0      | 2.0      | 5.0      | 64.0      | 7121.0            | 7170.0          | 8610.0          |
| max        | 40.0   | 13.0   | Georgia | 2.0      | 2.0      | 6.0      | 85.0      | 111507.0          | 111993.0        | 131405.0        |

#### `sc-est2025-alldata6.csv`: null counts (Georgia rows: 4,644)

| SUMLEV | STATE | NAME | SEX | ORIGIN | RACE | AGE | ESTIMATESBASE2020 | POPESTIMATE2020 | POPESTIMATE2025 |
|--------|-------|------|-----|--------|------|-----|-------------------|-----------------|-----------------|
| 0      | 0     | 0    | 0   | 0      | 0    | 0   | 0                 | 0               | 0               |

#### `cc-est2020int-alldata-13.csv`: sample (5 Georgia rows, selected columns)

| SUMLEV | COUNTY | CTYNAME        | YEAR | AGEGRP | TOT_POP | TOT_MALE | NHWA_FEMALE | NHBA_MALE | NHTOM_FEMALE | H_MALE |
|--------|--------|----------------|------|--------|---------|----------|-------------|-----------|--------------|--------|
| 050    | 263    | Talbot County  | 1    | 7      | 331     | 166      | 42          | 91        | 4            | 0      |
| 050    | 241    | Rabun County   | 10   | 6      | 771     | 367      | 340         | 4         | 7            | 58     |
| 050    | 031    | Bulloch County | 12   | 1      | 4574    | 2270     | 1192        | 765       | 115          | 170    |
| 050    | 241    | Rabun County   | 8    | 14     | 1498    | 743      | 733         | 4         | 13           | 14     |
| 050    | 061    | Clay County    | 5    | 6      | 153     | 59       | 19          | 45        | 1            | 2      |

#### `cc-est2020int-alldata-13.csv`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | SUMLEV  | COUNTY     | CTYNAME        | YEAR    | AGEGRP   | TOT_POP      | TOT_MALE     | NHWA_FEMALE | NHBA_MALE   | NHTOM_FEMALE | H_MALE      |
|------------|---------|------------|----------------|---------|----------|--------------|--------------|-------------|-------------|--------------|-------------|
| count      | 36252.0 | 36252.0    | 36252          | 36252.0 | 36252.0  | 36252.0      | 36252.0      | 36252.0     | 36252.0     | 36252.0      | 36252.0     |
| null_count | 0.0     | 0.0        | 0              | 0.0     | 0.0      | 0.0          | 0.0          | 0.0         | 0.0         | 0.0          | 0.0         |
| mean       | 50.0    | 161.490566 | null           | 6.5     | 9.0      | 6730.696899  | 3274.427894  | 1829.384475 | 959.742028  | 80.206278    | 334.860697  |
| std        | 0.0     | 92.989337  | null           | 3.4521  | 5.477301 | 35132.885086 | 17012.960088 | 7921.729953 | 6234.212849 | 454.506024   | 2487.653475 |
| min        | 50.0    | 1.0        | Appling County | 1.0     | 0.0      | 28.0         | 3.0          | 3.0         | 0.0         | 0.0          | 0.0         |
| 25%        | 50.0    | 81.0       | null           | 4.0     | 4.0      | 602.0        | 294.0        | 186.0       | 43.0        | 3.0          | 6.0         |
| 50%        | 50.0    | 161.0      | null           | 7.0     | 9.0      | 1312.0       | 644.0        | 453.0       | 123.0       | 10.0         | 25.0        |
| 75%        | 50.0    | 243.0      | null           | 9.0     | 14.0     | 3443.0       | 1675.0       | 1130.0      | 349.0       | 35.0         | 103.0       |
| max        | 50.0    | 321.0      | Worth County   | 12.0    | 18.0     | 1.066709e6   | 516321.0     | 205475.0    | 209933.0    | 16381.0      | 111532.0    |

#### `cc-est2020int-alldata-13.csv`: null counts (Georgia rows: 36,252)

| SUMLEV | COUNTY | CTYNAME | YEAR | AGEGRP | TOT_POP | TOT_MALE | NHWA_FEMALE | NHBA_MALE | NHTOM_FEMALE | H_MALE |
|--------|--------|---------|------|--------|---------|----------|-------------|-----------|--------------|--------|
| 0      | 0      | 0       | 0    | 0      | 0       | 0        | 0           | 0         | 0            | 0      |

#### `sc-est2020int-alldata6.csv`: sample (5 Georgia rows, selected columns)

| SUMLEV | STATE | NAME    | SEX | ORIGIN | RACE | AGE | ESTIMATESBASE2010 | POPESTIMATE2010 | POPESTIMATE2019 | CENSUS2020POP |
|--------|-------|---------|-----|--------|------|-----|-------------------|-----------------|-----------------|---------------|
| 040    | 13    | Georgia | 2   | 1      | 2    | 67  | 9091              | 9277            | 16371           | 16989         |
| 040    | 13    | Georgia | 2   | 0      | 5    | 27  | 119               | 116             | 71              | 86            |
| 040    | 13    | Georgia | 0   | 0      | 6    | 34  | 1882              | 1938            | 4582            | 4806          |
| 040    | 13    | Georgia | 2   | 0      | 5    | 24  | 100               | 100             | 91              | 82            |
| 040    | 13    | Georgia | 0   | 1      | 4    | 83  | 284               | 299             | 737             | 831           |

#### `sc-est2020int-alldata6.csv`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | SUMLEV | STATE  | NAME    | SEX      | ORIGIN   | RACE     | AGE       | ESTIMATESBASE2010 | POPESTIMATE2010 | POPESTIMATE2019 | CENSUS2020POP |
|------------|--------|--------|---------|----------|----------|----------|-----------|-------------------|-----------------|-----------------|---------------|
| count      | 4644.0 | 4644.0 | 4644    | 4644.0   | 4644.0   | 4644.0   | 4644.0    | 4644.0            | 4644.0          | 4644.0          | 4644.0        |
| null_count | 0.0    | 0.0    | 0       | 0.0      | 0.0      | 0.0      | 0.0       | 0.0               | 0.0             | 0.0             | 0.0           |
| mean       | 40.0   | 13.0   | null    | 1.0      | 1.0      | 3.5      | 42.5      | 8345.165375       | 8365.732989     | 9167.186047     | 9226.504737   |
| std        | 0.0    | 0.0    | null    | 0.816585 | 0.816585 | 1.708009 | 24.827056 | 16999.190759      | 17002.541598    | 17042.418248    | 17032.778697  |
| min        | 40.0   | 13.0   | Georgia | 0.0      | 0.0      | 1.0      | 0.0       | 0.0               | 0.0             | 0.0             | 0.0           |
| 25%        | 40.0   | 13.0   | null    | 0.0      | 0.0      | 2.0      | 21.0      | 83.0              | 84.0            | 119.0           | 120.0         |
| 50%        | 40.0   | 13.0   | null    | 1.0      | 1.0      | 4.0      | 43.0      | 482.0             | 498.0           | 1143.0          | 1211.0        |
| 75%        | 40.0   | 13.0   | null    | 2.0      | 2.0      | 5.0      | 64.0      | 5039.0            | 5090.0          | 6969.0          | 7109.0        |
| max        | 40.0   | 13.0   | Georgia | 2.0      | 2.0      | 6.0      | 85.0      | 95588.0           | 94465.0         | 109687.0        | 111717.0      |

#### `sc-est2020int-alldata6.csv`: null counts (Georgia rows: 4,644)

| SUMLEV | STATE | NAME | SEX | ORIGIN | RACE | AGE | ESTIMATESBASE2010 | POPESTIMATE2010 | POPESTIMATE2019 | CENSUS2020POP |
|--------|-------|------|-----|--------|------|-----|-------------------|-----------------|-----------------|---------------|
| 0      | 0     | 0    | 0   | 0      | 0    | 0   | 0                 | 0               | 0               | 0             |

#### `co-est00int-alldata-13.csv`: sample (5 Georgia rows, selected columns)

| SUMLEV | COUNTY | CTYNAME        | YEAR | AGEGRP | TOT_POP | TOT_MALE | NHWA_FEMALE | NHBA_MALE | NHTOM_FEMALE | H_MALE |
|--------|--------|----------------|------|--------|---------|----------|-------------|-----------|--------------|--------|
| 050    | 263    | Talbot County  | 1    | 8      | 473     | 213      | 89          | 118       | 2            | 5      |
| 050    | 241    | Rabun County   | 11   | 3      | 1043    | 573      | 403         | 10        | 12           | 67     |
| 050    | 031    | Bulloch County | 13   | 0      | 834     | 429      | 221         | 155       | 19           | 34     |
| 050    | 241    | Rabun County   | 9    | 7      | 860     | 407      | 374         | 2         | 0            | 75     |
| 050    | 061    | Clay County    | 5    | 14     | 179     | 87       | 55          | 30        | 0            | 0      |

#### `co-est00int-alldata-13.csv`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | SUMLEV  | COUNTY     | CTYNAME        | YEAR     | AGEGRP    | TOT_POP      | TOT_MALE     | NHWA_FEMALE | NHBA_MALE   | NHTOM_FEMALE | H_MALE     |
|------------|---------|------------|----------------|----------|-----------|--------------|--------------|-------------|-------------|--------------|------------|
| count      | 41340.0 | 41340.0    | 41340          | 41340.0  | 41340.0   | 41340.0      | 41340.0      | 41340.0     | 41340.0     | 41340.0      | 41340.0    |
| null_count | 0.0     | 0.0        | 0              | 0.0      | 0.0       | 0.0          | 0.0          | 0.0         | 0.0         | 0.0          | 0.0        |
| mean       | 50.0    | 161.490566 | null           | 7.0      | 13.5      | 5643.393662  | 2765.347073  | 1694.30508  | 779.189598  | 34.011998    | 229.447508 |
| std        | 0.0     | 92.989179  | null           | 3.741703 | 20.328797 | 29590.130425 | 14488.246181 | 7655.960325 | 5288.625945 | 207.889185   | 1781.4113  |
| min        | 50.0    | 1.0        | Appling County | 1.0      | 0.0       | 8.0          | 2.0          | 1.0         | 0.0         | 0.0          | 0.0        |
| 25%        | 50.0    | 81.0       | null           | 4.0      | 5.0       | 527.0        | 246.0        | 168.0       | 34.0        | 1.0          | 3.0        |
| 50%        | 50.0    | 161.0      | null           | 7.0      | 10.0      | 1151.0       | 558.0        | 403.0       | 105.0       | 4.0          | 15.0       |
| 75%        | 50.0    | 243.0      | null           | 10.0     | 14.0      | 2841.0       | 1396.0       | 991.0       | 294.0       | 13.0         | 65.0       |
| max        | 50.0    | 321.0      | Worth County   | 13.0     | 99.0      | 926197.0     | 451082.0     | 213787.0    | 187066.0    | 7665.0       | 86678.0    |

#### `co-est00int-alldata-13.csv`: null counts (Georgia rows: 41,340)

| SUMLEV | COUNTY | CTYNAME | YEAR | AGEGRP | TOT_POP | TOT_MALE | NHWA_FEMALE | NHBA_MALE | NHTOM_FEMALE | H_MALE |
|--------|--------|---------|------|--------|---------|----------|-------------|-----------|--------------|--------|
| 0      | 0      | 0       | 0    | 0      | 0       | 0        | 0           | 0         | 0            | 0      |

#### `st-est00int-alldata.csv`: sample (5 Georgia rows, selected columns)

| STATE | NAME    | SEX | ORIGIN | RACE | AGEGRP | ESTIMATESBASE2000 | POPESTIMATE2000 | POPESTIMATE2009 | CENSUS2010POP | POPESTIMATE2010 |
|-------|---------|-----|--------|------|--------|-------------------|-----------------|-----------------|---------------|-----------------|
| 13    | Georgia | 2   | 1      | 1    | 18     | 50245             | 50468           | 61129           | 62093         | 62405           |
| 13    | Georgia | 2   | 2      | 6    | 17     | 20                | 20              | 34              | 32            | 23              |
| 13    | Georgia | 0   | 0      | 6    | 5      | 5558              | 5728            | 12484           | 13057         | 13175           |
| 13    | Georgia | 2   | 0      | 4    | 18     | 214               | 220             | 641             | 699           | 718             |
| 13    | Georgia | 0   | 1      | 4    | 12     | 6650              | 6802            | 15012           | 15692         | 15833           |

#### `st-est00int-alldata.csv`: describe (Georgia rows; strings cast to numbers where numeric)

| statistic  | STATE  | NAME    | SEX      | ORIGIN   | RACE     | AGEGRP   | ESTIMATESBASE2000 | POPESTIMATE2000 | POPESTIMATE2009 | CENSUS2010POP | POPESTIMATE2010 |
|------------|--------|---------|----------|----------|----------|----------|-------------------|-----------------|-----------------|---------------|-----------------|
| count      | 1197.0 | 1197    | 1197.0   | 1197.0   | 1197.0   | 1197.0   | 1197.0            | 1197.0          | 1197.0          | 1197.0        | 1197.0          |
| null_count | 0.0    | 0       | 0.0      | 0.0      | 0.0      | 0.0      | 0.0               | 0.0             | 0.0             | 0.0           | 0.0             |
| mean       | 13.0   | null    | 1.0      | 1.0      | 3.0      | 9.0      | 109428.945698     | 109972.304094   | 128599.44528    | 129492.437761 | 129825.724311   |
| std        | 0.0    | null    | 0.816838 | 0.816838 | 2.000836 | 5.479515 | 499986.076413     | 502201.239555   | 569666.145463   | 572552.699746 | 573810.886126   |
| min        | 13.0   | Georgia | 0.0      | 0.0      | 0.0      | 0.0      | 0.0               | 0.0             | 1.0             | 1.0           | 1.0             |
| 25%        | 13.0   | null    | 0.0      | 0.0      | 1.0      | 4.0      | 235.0             | 241.0           | 528.0           | 568.0         | 569.0           |
| 50%        | 13.0   | null    | 1.0      | 1.0      | 3.0      | 9.0      | 2167.0            | 2204.0          | 4554.0          | 4834.0        | 4870.0          |
| 75%        | 13.0   | null    | 2.0      | 2.0      | 5.0      | 14.0     | 60766.0           | 61508.0         | 86125.0         | 87953.0       | 88595.0         |
| max        | 13.0   | Georgia | 2.0      | 2.0      | 6.0      | 18.0     | 8.186653e6        | 8.227303e6      | 9.620846e6      | 9.687653e6    | 9.712587e6      |

#### `st-est00int-alldata.csv`: null counts (Georgia rows: 1,197)

| STATE | NAME | SEX | ORIGIN | RACE | AGEGRP | ESTIMATESBASE2000 | POPESTIMATE2000 | POPESTIMATE2009 | CENSUS2010POP | POPESTIMATE2010 |
|-------|------|-----|--------|------|--------|-------------------|-----------------|-----------------|---------------|-----------------|
| 0     | 0    | 0   | 0      | 0    | 0      | 0                 | 0               | 0               | 0             | 0               |

## Categorical Columns

| Column | Distinct values (Georgia rows) |
|--------|----------------|
| SUMLEV (county files) | `050` |
| YEAR (county files) | `1`-`13` (2000s), `1`-`12` (2010s), `1`-`7` (V2025); see the key above |
| AGEGRP (county files) | `0`-`18` and `99` (2000s); `0`-`18` (2010s, V2025) |
| SEX (state files) | `0`, `1`, `2` |
| ORIGIN (state files) | `0`, `1`, `2` |
| RACE (state files) | `1`-`6` (2010s, V2025); `0`-`6` (2000s) |
| AGE (state files, 2010s and V2025) | `0`-`85` (86 values) |
| AGEGRP (2000s state file) | `0`-`18` |

Georgia rows: county files 41,340 (2000s: 159 × 13 × 20), 36,252 (2010s: 159
× 12 × 19), 21,147 (V2025: 159 × 7 × 19); state files 1,197 (2000s: 3 × 3 ×
7 × 19), 4,644 (2010s and V2025: 3 × 3 × 6 × 86).

## Suppression Markers

None. Every count cell in every file is a non-negative integer: no nulls, no
non-numeric markers. Small counties have small cells (0 is common for, say,
Native Hawaiian and Pacific Islander men aged 80-84); these are modeled
estimates, not suppressed values.

## Race Groups (Asian / Pacific Islander check)

Asian alone (`NHAA`, RACE 4) and Native Hawaiian and Other Pacific Islander
alone (`NHNA`, RACE 5) are separate in every file, and two or more races
(`NHTOM`, RACE 6) exists in every file (all three series follow the 1997 OMB
standard). There is no "some other race" group: PEP reassigns those census
responses to the other races. So the seven groups `hispanic`, `white`,
`black`, `native_american`, `asian`, `pacific_islander`, `multiracial`
(non-Hispanic for the six races) are mutually exclusive and cover everyone,
in every year 2000-2025.

## Consistency Checks (run 2026-11-13)

- **Race groups add up to the total**: `NHWA + NHBA + NHIA + NHAA + NHNA +
  NHTOM + H = TOT` for each sex, every row of all three county files (exact).
- **Sexes add up**: `TOT_MALE + TOT_FEMALE = TOT_POP` (exact).
- **Age groups add up**: the 18 (2000s: 19) group rows sum to the total row
  for every county and year (exact).
- **State = sum of counties, cell by cell**: aggregating the state files to
  the five-year groups and the seven race groups by sex, every
  (year, age group, race, sex) cell equals the sum of the 159 counties:
  2,520 cells (2000s), 2,520 (2010s), 1,512 (V2025), 0 differences.
- **Totals match the sibling topic**: every county's all-ages `TOT_POP`
  equals its row in the `resident_population` city files (`sub-est*`), every
  year (0 differences).

## ETL Considerations

- **Read every column as a string first** (`infer_schema_length=0`):
  `COUNTY` and `STATE` are zero-padded. Read the files as Latin-1 /
  `utf8-lossy`.
- **Pinned `YEAR` maps per file** (the codes differ, and the 2000s file's
  code 13 = July 1, 2010 must be dropped in favor of the 2010s series).
- **Pinned `AGEGRP` maps per file**: in the 2000s file add code 0 (age 0)
  and code 1 (1-4) into `0_4`, and the total is `99`, not `0`.
- **State rows from the state files**: map single-year `AGE` to the
  five-year groups (`AGE // 5`, with 85 as `85_plus`), ORIGIN 2 to
  `hispanic`, ORIGIN 1 × RACE to the six non-Hispanic groups; drop SEX 0,
  ORIGIN 0 and (2000s) RACE 0 / AGEGRP 0 rows, then rebuild every total from
  the cells. The equality with the county sums is a quality check.
- **Totals.** `age_bracket = 'all'` comes from the total age row (county) or
  the sum of the groups (state); `sex = 'all'` is male + female;
  `demographic = 'all'` is `TOT_*` (county) or the sum of the seven groups
  (state). All are exact sums of the published cells.
- **Unpublished columns**: the race-alone-any-origin, alone-or-in-combination,
  `NH_` total and Hispanic-by-race columns are not served (they overlap the
  seven groups).
- **Vintage 2025 race basis**: built on the 2020 Modified Age and Race Census
  file (layout notes); race follows the 1997 OMB standard. A later vintage
  on the 2024 standard will change the race groups.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| SUMLEV, STATE, STNAME, REGION, DIVISION, NAME | not_in_gold | — | constant or used only to select Georgia |
| COUNTY | fact_key | county_fips | `13` + COUNTY on county rows; NULL on state rows |
| CTYNAME | dimension_attribute | — | county_name in the counties dimension |
| YEAR (county) / POPESTIMATE{YYYY} (state) | fact_key | year | July 1 estimate year |
| AGEGRP / AGE | fact_categorical | age_bracket | `under_5`, `5_9` … `80_84`, `85_plus`, `all` (codes match population_by_age) |
| `*_MALE` / `*_FEMALE` suffix, SEX | fact_categorical | sex | `male`, `female`, `all` |
| NHWA/NHBA/NHIA/NHAA/NHNA/NHTOM/H prefixes; ORIGIN × RACE | fact_key | demographic | `white`, `black`, `native_american`, `asian`, `pacific_islander`, `multiracial`, `hispanic`, `all` (FK to demographics) |
| TOT_*, served race-sex cells, POPESTIMATE{YYYY} | fact_metric | population | `unit: count`, key metric |
| WA_/BA_/IA_/AA_/NA_/TOM_, *AC_, NH_, HWA_…HNAC_ | not_in_gold | — | overlapping cuts of the same population |
| ESTIMATESBASE*, CENSUS*POP, dropped YEAR codes | not_in_gold | — | April 1 values and the superseded July 1, 2010 value |
