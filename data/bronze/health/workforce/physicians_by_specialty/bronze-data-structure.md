# physicians_by_specialty — Bronze Data Structure

## Overview

- Topic: physicians_by_specialty
- Source: workforce (Georgia Board of Health Care Workforce, formerly the Georgia Board for Physician Workforce)
- Files: 7 files (2.5 MB), two kinds:
  - `physician_data.zip` (344 KB, kept zipped as served): the Physician Workforce dashboard's data download, 2 CSVs, `physician_data/physician_individual.csv` (39,103 rows, 12 columns) and `physician_data/physician_summary.csv` (477 rows, 8 columns); members dated 2025-04-28. Survey periods 2019–2020, 2021–2022, 2023–2024.
  - 6 PDFs from the board's "Physicians by Specialty by County" page, kept under the server's file names: `2006 Specialty by County Spreadsheet.pdf`, `Physicians by County_Specialty2008.pdf`, `Physician Workforce Primary Care Core Specialties 2010.pdf`, `2013 Rate and Rank Data.pdf`, `2015 Rate and Rank Data.pdf`, `2017 Physicians Rate and Rank Report.pdf`. Five of them are a county table (159 counties × 5–8 specialties: number, rate per 100,000, rank); the 2010 file is a narrative profile with **no county table** (state, MSA/non-MSA and Primary Care Service Area figures).
- Years with county × specialty data: 2006, 2008, 2013, 2015, 2017 (PDFs), 2019–20, 2021–22, 2023–24 (zip). Nothing for 2000–2005, 2007, 2009–2012, 2014, 2016, 2018 at county level: the page's "2000" link returns 404 (checked 2026-10-24), and the board published no 2002/2004/2011/2012 county table on the page. The 2010 profile carries state-level rates by specialty for 1998, 2000, 2002, 2004, 2006, 2008, 2010.
- Unreadable files: none. All PDFs have a text layer (Excel or PScript exports; no scanning, no OCR needed). The zip's CSVs are UTF-8, LF, no BOM.
- Year representation: PDFs: the year in the title ("PHYSICIANS BY SPECIALTY BY COUNTY, GEORGIA 2017") and in the population column header ("2017 Population"); the file names carry the same year. Zip: `survey_period` column, a two-year license-renewal cycle ("2019-2020").
- Filename-to-data year offset: same (PDF file-name year = title year). Across products: the board's "2020" rate-and-rank PDF (on the same page, not pulled) reproduces the zip's 2019–2020 totals exactly (24,914 physicians; family medicine 3,176, internal medicine 4,059, pediatrics 2,048, OB/GYN 1,363, general surgery 788, emergency medicine 1,453, psychiatry 1,075), so a PDF year is the **end year of the renewal cycle** it reports.
- Detail levels: county (all 159 in every county table) plus a state row in 2006 and 2008 ("GEORGIA") and a "Totals" row in 2015 and 2017; none in 2013; zip has no state rows (sum of counties).
- Percentage scale: no percentages. Rates are per 100,000 population (PDFs, zip summary).
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/workforce/download.py`):

- **Source URL**:
  - zip: https://data.insights.georgia.gov/dch/healthcare_workforce/physician/physician_data.zip — the target of a URL action in the State of Georgia Physician Workforce Tableau dashboard (https://prod.insights.georgia.gov/views/StateofGeorgiaPhysicianWorkforce/PhysicianWorkforceOverview), listed on https://gdac.georgia.gov/health-0
  - PDFs: listed on https://healthcareworkforce.georgia.gov/main-publications-reports/data-publications/physicians-specialty-county:
    - 2006: https://healthcareworkforce.georgia.gov/document/document/2006-specialty-county-spreadsheetpdf/download
    - 2008: https://healthcareworkforce.georgia.gov/document/publication/2008/download
    - 2010: https://healthcareworkforce.georgia.gov/document/publication/physician-workforce-primary-carecore-specialties-2010/download
    - 2013: https://healthcareworkforce.georgia.gov/document/publication/2013/download
    - 2015: https://healthcareworkforce.georgia.gov/document/publication/2015/download
    - 2017: https://healthcareworkforce.georgia.gov/document/publication/2017/download
- **Retrieved**: zip 2026-10-24 (UTC; server Last-Modified 2025-04-28); PDFs 2026-10-24 (UTC; server Last-Modified 2019-07-11 for those that send one)
- **Method**: scripted fetch (plain GETs), saved as served; PDF names from `Content-Disposition`.
- Not pulled (from the same page): "2000" (HTTP 404), "1998" (`PRIMARY 98.pdf`, 1998 data, before the 2000 start), "2020" and "2024" rate-and-rank PDFs (cycles the zip holds).

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| 2006 Specialty by County Spreadsheet.pdf | 25626a31c11f4fa8ddc4addddad6934f3b903d68b4d67647ae1b501d788bfa5a |
| 2013 Rate and Rank Data.pdf | c315b135f729f6a86e9dd1a6380d411b59c2d883c7b9737956ad87fff9309753 |
| 2015 Rate and Rank Data.pdf | 3df5a95633c863855850853068cecbe3981009bfe1aa64f5f8469040080a1f9a |
| 2017 Physicians Rate and Rank Report.pdf | b3c605137aa16ed306c393a247d24e6f5f1bf0763ba90082247c6c65396e8715 |
| Physician Workforce Primary Care Core Specialties 2010.pdf | 6cf1c46c7360d5c3f112fb9c07cb17c7a4940119a06bdb8756de5ccb5116ffa7 |
| Physicians by County_Specialty2008.pdf | 0c026425ea2119aa432bd7f1631237bb7c62fa2b829fc1418d15733631a3e1cb |
| physician_data.zip | 6b86ab6296762ef9defca41781e70e00f16afaf8356d70206c49630df8545ae3 |

Zip members (read in memory, not extracted): `physician_data/physician_individual.csv` (3,468,631 bytes), `physician_data/physician_summary.csv` (29,057 bytes).

## Excel Sheet Structure

Not applicable (CSVs inside a zip, and PDFs). The PDFs are Excel or PScript exports of one table each (2010 excepted):

| File | Pages | Page size | Producer | Content |
|------|------:|-----------|----------|---------|
| 2006 Specialty by County Spreadsheet.pdf | 5 | letter portrait | Acrobat Distiller 5 (from "2006 Specialty by County Spreadsheet.xls"), "Updated: 5/6/08" | county table, 5 specialties + all-specialty count, state row |
| Physicians by County_Specialty2008.pdf | 5 | letter portrait | Acrobat Distiller 5 (from "Physicians by County by Specialty.xlsx"), 2011-08-25 | county table, same layout as 2006, state row |
| Physician Workforce Primary Care Core Specialties 2010.pdf | 19 | letter | Acrobat Distiller 10, 2014-07-11 | narrative profile: state rates by specialty 1998–2010 (p. 6), MSA/non-MSA counts and rates 2008 and 2010 (p. 4), top-10 PCSAs and PCSA maps per specialty (pp. 10–19); no county table |
| 2013 Rate and Rank Data.pdf | 3 | 1037 × 1342 pt | Excel 2013, 2017-02-22 | county table, 6 specialties, no state row |
| 2015 Rate and Rank Data.pdf | 3 | letter | Excel 2013, 2018-01-23 | county table, 6 specialties, "Totals" row (counts) |
| 2017 Physicians Rate and Rank Report.pdf | 4 | 1008 × 612 pt landscape | Excel 2016, 2018-09-07 | county table, 7 specialties + all physicians, "Totals" row (population + counts) |

| Member (zip) | Role | Notes |
|--------|------|-------|
| physician_individual.csv | Data | Physician counts by survey period × county × specialty × race × age group × gender × Medicaid/Medicare acceptance flags |
| physician_summary.csv | Data (county summary) | Per county and period: hours worked, physician rate per 100K, census and estimated population, PCSA, MSA flag |

## Summary

The state's count of actively licensed physicians practicing in each Georgia county, from license-renewal surveys, by specialty. For 2006–2017 (PDFs) the counts cover the core specialties only: family medicine (family practice), internal medicine, pediatrics, OB/GYN and general surgery in every edition, emergency medicine from 2013, psychiatry and an all-physicians total with rate and rank in 2017 (2006 and 2008 give an all-specialty count without rate). Each count comes with the board's rate per 100,000 residents and the county's rank on that rate. For 2019–2024 (zip) the counts cover all 180 specialty labels with the physicians' race, age group, gender and Medicaid/Medicare acceptance. State totals: all physicians 18,422 (2006), 19,046 (2008), 22,030 (2017), 24,914 (2019–20), 27,750 (2021–22), 27,954 (2023–24). The 2010 profile adds a state-level series of rates by specialty for 1998–2010 (biennial).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`health/workforce/physicians_by_specialty`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A licensed physician actively practicing in the county in the survey year/cycle | PDFs: "# of Physicians" per specialty and all specialties, population, "Rate per 100,000", "Rank". Zip: physician_count; physician_rate_per_100K_resident, total_hours_worked, estimated_population, census_population (summary) | `physicians_per_100k` = num_physicians / population × 100,000, with `num_physicians` (numerator) and `population` (denominator) as `metric_component` counts | `health/workforce/physicians_by_specialty` |

All metric columns count the same event (a practicing physician in a county) or are derived from it: the per-specialty counts are a subset hierarchy of the all-physicians count (key metric's numerator split by a `specialty` grain column with an `all` total), the PDF rates are the count over the edition's population (verified to ±0.05 on every row but two, see ETL Considerations), and the ranks are a derived ordering of the rate (not stored in gold). `total_hours_worked` (zip only, missing 2021–22) is a same-event variant. The other professions (nurses, pharmacists, …) and the PDFs' PCSA and MSA tables are out of scope for this topic.

## Eras

Eras for the PDFs are table-layout eras; the zip is its own era.

### Era P1: 2006 and 2008 PDFs (`2006 Specialty by County Spreadsheet.pdf`, `Physicians by County_Specialty2008.pdf`)

Title "PHYSICIANS BY SPECIALTY BY COUNTY, GEORGIA, {year} / Number, Rate and Rank", 5 letter pages, the header repeated on each page, counties alphabetical (Appling … Worth), then a "GEORGIA" row and footnotes on the last page. 17 values per county row:

| Column (as printed) | Description |
|--------|-------------|
| County | County name (title case, "DeKalb", "McDuffie" as the counties dimension spells them) |
| Popula-tion {year} | County population used for the rates. 2008 footnote: Governor's Office of Planning and Budget; 2006: source not stated |
| PRIMARY CARE (Generalists): Family Practice # / Rate / Rank | Count of physicians, rate per 100,000, rank of the county on the rate |
| Internal Medicine # / Rate / Rank | same |
| Pediatrics # / Rate / Rank | same |
| OB/GYN # / Rate / Rank | same (not under the "Primary care" banner) |
| General Surgery # / Rate / Rank | same |
| TOTAL ALL SPEC. # | Count of all practicing physicians, every specialty (no rate, no rank) |

Footnotes: 2006 "Source: Composite State Board of Medical Examiners, Georgia Physician Survey, 2006. 2 Rate per 100,000 population. 3 Rate by Rank"; 2008 "Source: Georgia Composite Medical Board, Georgia Physician Survey, 2008. Population: Governor's Office of Planning and Budget, State of Georgia. … 3 Rank ordered by rate per 100,000 population." Page footer 2008: "Prepared by: Georgia Board for Physician Workforce www.gbpw.georgia.gov".

#### Sample Data

```
County        Pop 2006   FP#  Rate  Rank  IM#  Rate  Rank  Peds#  Rate  Rank  OBGYN#  Rate  Rank  GS#  Rate  Rank  ALL#
Appling         17,737     4  22.6    92    8  45.1     9      2  11.3    47       3  16.9    15    2  11.3    21    32
Bibb           154,492    67  43.4    24   79  51.1     5     35  22.7    11      40  25.9     3   32  20.7     3   588
Echols           4,102     1  24.4    85    0     0   108      0     0    82       0     0    80    0     0    72     1
Fulton         934,242   233  24.9    81  544  58.2     3    291  31.1     4     247  26.4     2  115  12.3    17  3,894
GEORGIA      9,109,209 2,391            2,471             ####                 1,027               699           18,422

County        Pop 2008   FP#  Rate  Rank  IM#  Rate  Rank  Peds#  Rate  Rank  OBGYN#  Rate  Rank  GS#  Rate  Rank  ALL#
Bibb           154,891    74  47.8    21   73  47.1     8     38  24.5     9      35  22.6     8   27  17.4     8   621
Echols           4,155     1  24.1    97    0   0.0   128      0   0.0   100       0   0.0    84    0   0.0    92     1
GEORGIA      9,533,761 2,524            2,500            1,583                 1,041               730           19,046
```

#### Statistics

| Edition | Counties | Population (sum) | FP | IM | Peds | OB/GYN | Gen. surgery | All specialties | Counties with 0 FP / IM / Peds / OBGYN / GS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2006 | 159 | 9,109,209 | 2,391 | 2,471 | 1,548 | 1,027 | 699 | 18,422 | 8 / 28 / 65 / 69 / 67 |
| 2008 | 159 | 9,533,761 | 2,524 | 2,500 | 1,583 | 1,041 | 730 | 19,046 | 6 / 32 / 60 / 76 / 68 |

County sums equal the GEORGIA row exactly for every column printed. Ranges: county population 1,848 (Taliaferro 2008) to 990,790 (Fulton 2008); all-specialty count 0 to 3,894 (Fulton 2006); family practice rate up to 152.9 per 100,000 (2006).

#### Null Counts

No blank cells in county rows. Zero rates print as "0" (2006) or "0.0" (2008).

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| County | All 159 Georgia counties, each once, spelled as in the counties dimension |
| Specialty (column groups) | Family Practice, Internal Medicine, Pediatrics, OB/GYN, General Surgery, TOTAL ALL SPEC. |

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| GEORGIA row, Pediatrics # (2006) | `####` (Excel's column-too-narrow overflow, printed into the PDF; the county sum is 1,548) |

No suppression of small counts: 1s and 2s are printed.

### Era P2: 2010 PDF (`Physician Workforce Primary Care Core Specialties 2010.pdf`)

"Georgia's Physician Workforce: Primary Care/Core Specialties, based on the 2010 Licensure Data", 19 pages: executive summary, U.S. comparison (AMA data), and per-specialty profiles. **No county table.** Tables that are data:

| Page | Table | Geography | Years | Measures |
|---:|---|---|---|---|
| 4 | Selected Specialties by MSA/Non MSA Designation | MSA vs non-MSA Georgia | 2008, 2010 | Number and rate for family medicine, internal medicine, pediatrics, OB/GYN, general surgery (e.g. 2010 family medicine MSA 2,056 / 26.2, non-MSA 573 / 31.1) |
| 6 | Total Physicians by Specialty and Rate, 1998–2010 | State | 1998, 2000, 2002, 2004, 2006, 2008, 2010 | Rate per 100,000 for 37 specialty rows (Allergy & Immunology … Urological Surgery) and "State Total" (193, 192, 193, 202, 202, 200, 204); "Not Listed" for two cells (Pain Medicine 1998, Physical Medicine & Rehabilitation 2002); no counts |
| 7, 10–19 | trend charts, "Top 10 Primary Care Service Areas" per specialty (counts in parentheses, e.g. "Area 22: Fulton (256)") and PCSA deficit/adequate/surplus maps | State, PCSA | 2000–2010 | chart labels only (e.g. family medicine supply 2,143 / 2,171 / 2,293 / 2,391 / 2,524 / 2,629 for 2000–2010) |

The map pages print PCSA area numbers next to county names; they are not county counts. pdftotext drops the "ti"/"ft" ligatures in this file ("Infec ous Disease", "Plas c Surgery").

### Era P3: 2013 and 2015 PDFs (`2013 Rate and Rank Data.pdf`, `2015 Rate and Rank Data.pdf`)

Title "PHYSICIANS BY SPECIALTY BY COUNTY, GEORGIA {year} / Number, Rate and Rank", 3 pages, header on each page, footer "Georgia Board for Physician Workforce www.gbpw.georgia.gov". No source footnote. 19 values per county row:

| Column (as printed) | Description |
|--------|-------------|
| County Name | County name; spelled "Dekalb", "Mcduffie", "Mcintosh" (normalize to the dimension's "DeKalb", "McDuffie", "McIntosh") |
| {year} Population | County population used for the rates (source not stated) |
| Primary Care (Generalist): Family Medicine — # of Physicians / Rate per 100,000 / Rank | count, rate, rank |
| Internal Medicine — same | |
| Pediatrics — same | |
| OB/GYN — # of Physicians / Rate / Rank | |
| General Surgery — same | |
| Emergency Medicine — same | new in this era |

No all-physician total. 2013 has no state row; 2015 ends with "Totals" (counts only: 2860, 3060, 1740, 1314, 648, 1128, equal to the county sums).

#### Sample Data

```
County Name   2013 Pop   FM#  Rate  Rank  IM#  Rate  Rank  Peds#  Rate  Rank  OBGYN#  Rate  Rank  GS#  Rate  Rank  EM#  Rate  Rank
Bibb           154,721    68  44.0    20   92  59.5     5     37  23.9     8      39  25.2     7   29  18.7     3   25  16.2    19
Murray          39,267     6  15.3   126    4  10.2    99   (blank) 0.0    98       0   0.0    81    0   0.0    83    1   2.5    92
Taliaferro       1,703     0   0.0   149    0   0.0   124      0   0.0    98       0   0.0    81    0   0.0    83    0   0.0    96

County Name   2015 Pop   FM#  Rate  Rank  IM#  Rate  Rank  Peds#  Rate  Rank  OBGYN#  Rate  Rank  GS#  Rate  Rank  EM#  Rate  Rank
Bibb           153,721    68  44.2    17   98  63.8     4     38  24.7     7      43  28.0     5   24  15.6     7   22  14.3    26
Jenkins          8,957     3  33.5    44 (blank) 0.0  125      1  11.2    51       0   0.0    81    0   0.0    85    0   0.0    97
Fulton       1,010,562   322  31.9    49  646  63.9     2    338  33.4     4     346  34.2     3  114  11.3    18  228  22.6     8
Totals                  2860             3060            1740                 1314             648             1128
```

#### Statistics

| Edition | Counties | Population (sum) | FM | IM | Peds | OB/GYN | Gen. surgery | Emergency | Counties with 0 FM / IM / Peds / OBGYN / GS / EM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2013 | 159 | 9,992,167 | 2,726 | 2,867 | 1,680 | 1,296 | 680 | 1,043 | 11 / 36 / 61 / 79 / 77 / 64 |
| 2015 | 159 | 10,214,860 | 2,860 | 3,060 | 1,740 | 1,314 | 648 | 1,128 | 15 / 35 / 64 / 79 / 75 / 63 |

#### Null Counts

Three blank count cells, each with rate "0.0" beside it (a zero printed as blank): Murray 2013 pediatrics; Jenkins and Jones 2015 internal medicine. No other blanks.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| County Name | All 159 counties, each once ("Dekalb", "Mcduffie", "Mcintosh" in this casing) |
| Specialty (column groups) | Family Medicine, Internal Medicine, Pediatrics, OB/GYN, General Surgery, Emergency Medicine |

#### Suppression Markers

None (blank cells above are zeros). Small counts are printed.

### Era P4: 2017 PDF (`2017 Physicians Rate and Rank Report.pdf`)

Title "PHYSICIANS BY SPECIALTY BY COUNTY, GEORGIA 2017 / Number, Rate and Rank", 4 landscape pages, header on each page; last page "Totals" row and "Source: Georgia Board for Physician Workforce". 25 values per county row: `2017 Population`, then # of Physicians / Rate per 100,000 / Rank for Family Medicine, Internal Medicine, Pediatrics, OB/GYN, General Surgery, Emergency Medicine, **Psychiatry** (new) and **All Physicians** (new, with rate and rank). County names as in era P3 ("Dekalb", "Mcduffie", "Mcintosh"). This is also the layout of the board's 2020 and 2024 rate-and-rank PDFs (not pulled).

#### Sample Data

```
County Name   2017 Pop  FM#  Rate Rank  IM#  Rate Rank  Peds# Rate Rank  OBGYN# Rate Rank  GS# Rate Rank  EM# Rate Rank  Psych# Rate Rank  All#  Rate  Rank
Appling         18,521    7  37.8   33    3  16.2   69     1   5.4   80     0   0.0   85    1  5.4   54    0  0.0  106     1   5.4   44    16  86.4    71
Bibb           152,862   72  47.1   15   89  58.2    8    42  27.5    8    43  28.1    5   24 15.7    8   25 16.4   21    30  19.6    8   654 427.8     4
Echols           3,936    0   0.0  149    0   0.0  123     0   0.0   97     0   0.0   85    0  0.0   82    0  0.0  106     0   0.0   76     0   0.0   152
Totals      10,429,379 2,895           3,185           1,848          1,304           646           1,226          1,093            22,030
```

#### Statistics

159 counties; population sum 10,429,379; counts: family medicine 2,895, internal medicine 3,185, pediatrics 1,848, OB/GYN 1,304, general surgery 646, emergency medicine 1,226, psychiatry 1,093, all physicians 22,030 (all equal to the "Totals" row). Counties with 0: FM 11, IM 37, Peds 63, OB/GYN 75, GS 78, EM 54, psychiatry 84, all physicians 8. All-physician rate 0–636.3 per 100,000.

#### Null Counts

No blank cells.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| County Name | All 159 counties ("Dekalb", "Mcduffie", "Mcintosh") |
| Specialty (column groups) | Family Medicine, Internal Medicine, Pediatrics, OB/GYN, General Surgery, Emergency Medicine, Psychiatry, All Physicians |

#### Suppression Markers

None.

### Era Z: `physician_data.zip`, survey periods 2019–2020 to 2023–2024 (one release, both members)

physician_individual.csv:

| Column | Description |
|--------|-------------|
| survey_period | "2019-2020", "2021-2022", "2023-2024" |
| race | White, Black, Asian/Pacific Islander, Other, Unknown, Not Available (all of 2021–22), Not Applicable |
| age_group | 34 and Under, 35 - 49, 50 - 64, 65+, Unknown, Not Applicable |
| gender | Male, Female, Unknown, Not Applicable |
| county_name | County name in capitals ("FULTON", "DEKALB") |
| pcsa | Primary Care Service Area number (1–96), one per county |
| specialty | Specialty label in capitals (180 values incl. "UNKNOWN", "OTHER", "RESIDENT", "Not Applicable") |
| accept_medicaid, new_medicaid, accept_medicare, new_medicare | Y, N, Unknown, Not Available (2021–22), Not Applicable |
| physician_count | Count of physicians, float text ("2.0"); 0 only on "Not Applicable" rows |

physician_summary.csv:

| Column | Description |
|--------|-------------|
| survey_period | as above |
| county_name | County name in capitals |
| msa | Y / N: county in a metropolitan statistical area |
| pcsa | Primary Care Service Area number |
| total_hours_worked | Total weekly hours reported by the county's physicians; "Not Available" for every 2021–22 row |
| physician_rate_per_100K_resident | Physicians per 100,000 residents (float; 2019–20 rounded to 1 decimal) |
| census_population | A constant base population the board labels as Census (same in all periods); it sums to 10,710,017, not the 2020 Census count of 10,711,908, so its exact source is unconfirmed |
| estimated_population | Population estimate for the period (the rate's denominator) |

#### Sample Data

physician_individual.csv:

```
survey_period  race           age_group  gender  county_name  pcsa  specialty           accept_medicaid  new_medicaid   accept_medicare  new_medicare   physician_count
2019-2020      Unknown        35 - 49    Female  BIBB         46    INTERNAL MEDICINE   Unknown          Unknown        Unknown          Unknown        2.0
2019-2020      White          35 - 49    Male    FULTON       22    ORTHOPEDIC SURGERY  Y                Y              N                N              1.0
2021-2022      Not Available  50 - 64    Female  GLYNN        93    DERMATOLOGY         Not Available    Not Available  Not Available    Not Available  1.0
2021-2022      Not Available  35 - 49    Male    DEKALB       23    SURGERY             Not Available    Not Available  Not Available    Not Available  16.0
2023-2024      Unknown        50 - 64    Female  DEKALB       23    NEUROLOGY           Y                Y              Y                Y              1.0
```

physician_summary.csv:

```
survey_period  county_name  msa  pcsa  total_hours_worked  physician_rate_per_100K_resident  census_population  estimated_population
2021-2022      BROOKS       Y    81    Not Available       24.610841075493756                15357.0            16253.0
2019-2020      JASPER       Y    36    250.0               34.2                              14483.0            14599.0
2023-2024      WILCOX       N    64    90.0                22.781637999772183                8502.0             8779.0
2023-2024      ECHOLS       Y    82    0.0                 0.0                               4002.0             3709.0
```

#### Statistics

- physician_count: 0–198, integer-valued (stored "N.0"), sum 80,618 over all rows; per period 24,914 / 27,750 / 27,954 (13,803 / 8,716 / 16,584 rows).
- physician_rate_per_100K_resident: 0–1,062.2 (sum over rows not meaningful).
- total_hours_worked: 0–232,952 (2021–22 "Not Available").
- census_population 1,562–1,077,402 (sum 10,710,017 every period); estimated_population 1,387–1,091,550 (period sums 10,830,008 / 10,912,876 / 11,029,227).

#### Null Counts

No nulls in either file; missing information is spelled out ("Unknown", "Not Available", "Not Applicable").

#### Categorical Columns

| Column | Distinct Values (row counts) |
|--------|----------------|
| survey_period | 2023-2024 16,584; 2019-2020 13,803; 2021-2022 8,716 |
| race | White 13,332; Unknown 9,536; Not Available 8,706; Black 4,123; Asian/Pacific Islander 2,469; Other 908; Not Applicable 29 |
| age_group | 35 - 49 14,291; 50 - 64 12,466; 65+ 7,006; 34 and Under 3,725; Unknown 1,586; Not Applicable 29 |
| gender | Male 22,749; Female 14,369; Unknown 1,956; Not Applicable 29 |
| accept_medicaid | Y 17,058; Not Available 8,706; Unknown 7,868; N 5,442; Not Applicable 29 |
| new_medicaid | Y 15,383; Not Available 8,706; Unknown 7,871; N 7,114; Not Applicable 29 |
| accept_medicare | Y 18,063; Not Available 8,706; Unknown 7,872; N 4,433; Not Applicable 29 |
| new_medicare | Y 16,997; Not Available 8,706; Unknown 7,872; N 5,499; Not Applicable 29 |
| county_name | 159 Georgia counties (FULTON 5,091 rows … ); every county appears in every period |
| pcsa | 96 values (1–96), one per county |
| msa (summary) | N 255; Y 222 |
| specialty | 180 labels (157 used in 2019–20, 148 in 2021–22, 142 in 2023–24). Largest by rows: FAMILY MEDICINE 4,325; INTERNAL MEDICINE 4,027; PEDIATRICS 2,494; OBSTETRICS AND GYNECOLOGY 1,892; EMERGENCY MEDICINE 1,746; PSYCHIATRY 1,446; ANESTHESIOLOGY 1,310; UNKNOWN 1,253; SURGERY 1,171; ORTHOPEDIC SURGERY 1,031; OPHTHALMOLOGY 807; CARDIOVASCULAR DISEASE 752. Full list: ABDOMINAL RADIOLOGY, ABDOMINAL SURGERY, ADDICTION PSYCHIATRY, ADOLESCENT MEDICINE, ADULT CARDIOTHORACIC ANESTHESIOLOGY, ADULT RECONSTRUCTIVE ORTHOPAEDICS, ADVANCED HEART FAILURE AND TRANSPLANT CARDIOLOGY, AEROSPACE MEDICINE, ALLERGY, ASTHMA, IMMUNOLOGY, ANATOMIC & CLINICAL PATHOLOGY, ANESTHESIOLOGY, ANESTHESIOLOGY CRITICAL CARE MEDICINE, BARIATRIC SURGERY, BIOCHEMICAL GENETICS, BLOOD  BANKING/TRANSFUSION MEDICINE, BRAIN INJURY MEDICINE, CARDIO THORACIC SURGERY, CARDIOLOGY, CARDIOTHORACIC SURGERY, CARDIOVASCULAR DISEASE, CARDIOVASCULAR DISEASE/CARDIOLOGY, CARDIOVASCULAR SURGERY, CHEMICAL PATHOLOGY, CHILD ABUSE PEDIATRICS, CHILD AND ADOLESCENT PSYCHIATRY, CHILD NEUROLOGY, CHILD PSYCHIATRY, CLINICAL CARDIAC ELECTROPHYSIOLOGY, CLINICAL INFORMATICS, CLINICAL NEUROPHYSIOLOGY, CLINICAL PHARMACOLOGY, COLON AND RECTAL SURGERY, COMPLEX GENERAL SURGICAL ONCOLOGY, CONGENITAL CARDIAC SURGERY, CRANIOFACIAL SURGERY, CRITICAL CARE MEDICINE, CYTOPATHOLOGY, DERMATOLOGY, DERMATOPATHOLOGY, DEVELOPMENTAL AND BEHAVIORAL PEDIATRICS, DIAGNOSTIC RADIOLOGY, EMERGENCY MEDICINE, ENDOCRINE SURGERY, ENDOCRINOLOGY/DIABETES, EPIDEMIOLOGY, EPILEPSY, FAMILY MEDICINE, FAMILY PRACTICE, FEMALE PELVIC MEDICINE AND RECONSTRUCTIVE SURGERY, FOOT AND ANKLE ORTHOPAEDICS, FORENSIC PATHOLOGY, FORENSIC PSYCHIATRY, GASTROENTEROLOGY, GENERAL PRACTICE, GERIATRIC MEDICINE, GERIATRIC PSYCHIATRY, GYNECOLOGIC ONCOLOGY, HAND SURGERY, HEAD AND NECK, HEAD AND NECK SURGERY, HEMATOLOGY, HEMATOLOGY AND ONCOLOGY, HOSPICE AND PALLIATIVE MEDICINE, HOSPITALIST, INFECTIOUS DISEASE, INTERNAL MEDICINE, INTERNAL MEDICINE - CRITICAL CARE, INTERVENTIONAL CARDIOLOGY, INTERVENTIONAL RADIOLOGY, LEGAL MEDICINE, MATERNAL AND FETAL MEDICINE, MAXILLOFACIAL SURGERY, MEDICAL BIOCHEMICAL GENETICS, MEDICAL GENETICS, MEDICAL TOXICOLOGY, MOLECULAR GENETIC PATHOLOGY, MUSCULOSKELETAL ONCOLOGY, MUSCULOSKELETAL RADIOLOGY, NEONATAL-PERINATAL MEDICINE, NEPHROLOGY, NEUROLOGICAL SURGERY, NEUROLOGY, NEUROMUSCULAR MEDICINE, NEUROMUSKULOSKELETAL MEDICINE, NEUROPATHOLOGY, NEURORADIOLOGICAL DIAGNOSTIC / ENDOVASCULAR  SURGERY, NEURORADIOLOGICAL ENDOVASCULAR SURGERY, NEURORADIOLOGY, NEUROSURGERY, NEUROSURGERY CRITICAL CARE, NEUROTOLOGY, NUCLEAR CARDIOLOGY, NUCLEAR MEDICINE, NUCLEAR RADIOLOGY, NUTRITION, Not Applicable, OBSTETRICS AND GYNECOLOGY, OCCUPATIONAL MEDICINE, ONCOLOGY, OPHTHALMIC PLASTIC AND RECONSTRUCTIVE SURGERY, OPHTHALMOLOGY, ORTHOPEDIC SPINE, ORTHOPEDIC SPORTS MEDICINE, ORTHOPEDIC SURGERY, ORTHOPEDIC TRAUMA, ORTHOPEDICS, OTHER, OTOLARYNGOLOGY, OTOLOGY, OTORHINOLARYNGOLOGY ENT, PAIN MANAGEMENT, PAIN MEDICINE, PATHOLOGICAL HEMATOLOGY, PATHOLOGY, PATHOLOGY-ANATOMIC AND CLINICAL, PEDIATRIC ALLERGY/IMMUNOLOGY, PEDIATRIC ANESTHESIOLOGY, PEDIATRIC CARDIOLOGY, PEDIATRIC CRITICAL CARE MEDICINE, PEDIATRIC DERMATOLOGY, PEDIATRIC EMERGENCY MEDICINE, PEDIATRIC ENDOCRINOLOGY, PEDIATRIC GASTROENTEROLOGY, PEDIATRIC HEMATOLOGY/ONCOLOGY, PEDIATRIC INFECTIOUS DISEASES, PEDIATRIC NEPHROLOGY, PEDIATRIC NEUROLOGY, PEDIATRIC OPHTHALMOLOGY, PEDIATRIC ORTHOPAEDIC SURGERY, PEDIATRIC ORTHOPAEDICS, PEDIATRIC OTOLARYNGOLOGY, PEDIATRIC PATHOLOGY, PEDIATRIC PLASTIC SURGERY, PEDIATRIC PULMONOLOGY, PEDIATRIC RADIOLOGY, PEDIATRIC REHABILITATION, PEDIATRIC RHEUMATOLOGY, PEDIATRIC SPORTS MEDICINE, PEDIATRIC SURGERY, PEDIATRIC TRANSPLANT HEPATOLOGY, PEDIATRIC UROLOGY, PEDIATRICS, PHYSICAL MEDICINE AND REHABILITATION, PLASTIC SURGERY, PLASTIC SURGERY - INTEGRATED, PREVENTIVE MEDICINE, PROCEDURAL DERMATOLOGY, PSYCHIATRY, PSYCHOSOMATIC MEDICINE, PUBLIC HEALTH, PUBLIC HEALTH AND GENERAL PREVENTIVE MED, PULMONARY CRITICAL CARE, PULMONARY DISEASE AND CRITICAL CARE MEDICINE, PULMONARY DISEASES, RADIATION ONCOLOGY, RADIOLOGY, RADIOLOGY - DIAGNOSTIC, REHABILITATIVE NEUROMUSCULAR MEDICINE, REPRODUCTIVE ENDOCRINOLOGY/INFERTILITY, RESIDENT, RHEUMATOLOGY, SLEEP MEDICINE, SPINAL CORD INJURY MEDICINE, SPORTS MEDICINE, SURGERY, SURGICAL CRITICAL CARE, SURGICAL ONCOLOGY, THERAPEUTIC RADIOLOGY, THORACIC SURGERY, TRANSFUSION MEDICINE, TRANSPLANT HEPATOLOGY, TRANSPLANT SURGERY, TRAUMATIC SURGERY, UNDERSEA AND HYPERBARIC MEDICINE, UNKNOWN, UROLOGY, VASCULAR AND INTERVENTIONAL RADIOLOGY, VASCULAR NEUROLOGY, VASCULAR RADIOLOGY, VASCULAR SURGERY |

Asian / Pacific Islander check: race has only a combined "Asian/Pacific Islander" bucket (no separate Pacific Islander) → map to `asian_pacific_islander`. Race buckets (incl. Unknown) sum to each period's total; 2021–22 has no race at all (every row "Not Available").

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| total_hours_worked (summary) | "Not Available" (all 159 rows of 2021–2022) |

No suppression in physician_count: small counts (1, 2) are published.

## ETL Considerations

### PDFs (2006–2017)

- **Parse with column positions, not token counts.** `pdftotext -layout` (or pdfplumber words with x positions) gives one line per county; the regex `^\s*(County name)\s+(numbers…)` finds all 159 counties in every county table. Three count cells are blank (Murray 2013 pediatrics; Jenkins and Jones 2015 internal medicine), which shifts a whitespace split by one token; each blank sits next to a "0.0" rate and is a zero. A position-based parser (or the rule "a float where a count is expected means the count was blank") handles them; assert 3 values per specialty after fixing.
- **Repeated page headers** (2–4 per file) and footers must be skipped; header lines never start with a county name.
- **State rows:** "GEORGIA" (2006, 2008: population + counts), "Totals" (2015: counts; 2017: population + counts), none in 2013. Every printed total equals the sum of the 159 county rows, so state totals can be computed for all editions; the one printed state cell that is unusable is 2006 pediatrics `####` (an Excel overflow), whose county sum is 1,548. Prefer computing the state row from counties and assert against the printed totals where they exist.
- **Rates are the board's, on the board's population.** count / population × 100,000 matches the printed rate to ±0.05 on every row except two publisher inconsistencies: Barrow 2006 family practice (14 physicians, population 59,437, printed 21.9; computed 23.6) and Union 2013 pediatrics (count 1, printed rate 0.0 and the rank given to zeros, 98). Recompute rates from count and population in gold (or keep the printed rate and flag those two); record the mismatches on the manifest. The population columns are the board's estimates for that year: the Census Bureau's county estimates as first published in 2022 and 2024 (the 2024 edition uses the July 1, 2023 estimate: 11,029,227), apparently in 2013 and 2017 too, and the Governor's Office of Planning and Budget in 2008. A rate computed with the latest Census vintage would differ slightly. (Corrected 2026-10-28 from the topic's data review; this report first said "not Census PEP".)
- **Ranks** are not facts to keep: 2006 uses dense ranking (ties share a rank, the next rank follows on), 2008–2017 rank on unrounded rates (matches competition ranking on the printed rates for 136–156 of 159 rows). Drop them; they can be recomputed.
- **Specialty coverage differs by edition** (structurally different coverage): FM/FP, IM, pediatrics, OB/GYN and general surgery in all five; emergency medicine 2013+; psychiatry 2017; an all-specialty count 2006, 2008 and 2017 (not 2013, 2015). Do not fill a specialty missing from an edition with 0. "Family Practice" (2006, 2008) and "Family Medicine" (2013+) are the same column. The PDF specialties map onto zip labels: FAMILY MEDICINE (+ FAMILY PRACTICE), INTERNAL MEDICINE, PEDIATRICS, OBSTETRICS AND GYNECOLOGY, SURGERY (= general surgery), EMERGENCY MEDICINE, PSYCHIATRY; the board's 2020 PDF reproduces those seven zip sums for 2019–2020 exactly, which confirms the mapping for the five-to-seven core specialties.
- **County names:** 2006 and 2008 match the counties dimension; 2013–2017 print "Dekalb", "Mcduffie", "Mcintosh" (case only). Map case-insensitively via the county crosswalk.
- **Years:** single years 2006, 2008, 2013, 2015, 2017 (PDF title = file name), then the zip's cycles. Gaps: no county data 2000–2005, 2007, 2009–2012, 2014, 2016, 2018. The 2010 PDF's state-level rate series (1998–2010) could back-fill state rates for 2000, 2002, 2004, but only as rates (no counts, no population) and on the board's 37-specialty grouping; it is probably not worth a gold row. Do not read the 2010 maps as county data.
- **Population** is a plain column per edition; keep it as the rate's denominator (`metric_component` denominator).
- The PDFs are not personal data and carry no suppression; small counts (1, 2) are published.

### Zip (2019–2024)

- **Read from the zip in memory** (`zipfile` + `polars.read_csv(io.BytesIO(...))`, all columns as strings first).
- **Zero-physician counties**: each period has 9–10 rows with `specialty`, `race`, `age_group`, `gender` and the acceptance flags all "Not Applicable" and `physician_count` 0. They mark counties with no active physician (2023–24: ATKINSON, BAKER, ECHOLS, HANCOCK, MONTGOMERY, QUITMAN, SCHLEY, TALIAFERRO, TREUTLEN, WEBSTER; matches the board's 10 counties without a physician). Real zeros; keep as county totals of 0, not as a "Not Applicable" specialty.
- **17 duplicate key rows** (identical on all 11 categorical columns, different counts; 12 in 2019–20, 12 in 2021–22, 10 in 2023–24 rows involved): sum them in the transform (likely specialty labels merged in the export); record on the manifest.
- **Specialty labels are inconsistent and change by period** (180 labels; 142–157 per period): near-duplicates (CARDIOTHORACIC SURGERY / CARDIO THORACIC SURGERY; FAMILY MEDICINE / FAMILY PRACTICE; ORTHOPEDICS / ORTHOPEDIC SURGERY; double spaces in "BLOOD  BANKING…"). A specialty-group mapping (primary care, OB-GYN, pediatrics, psychiatry/behavioral health, surgery, …) is needed for a stable categorical; keep the raw label too or map every label (unmapped = 0 gate).
- **2021–22 lacks race and the Medicaid/Medicare flags** ("Not Available") and hours worked: coverage differs by period; demographic and acceptance splits are only valid for 2019–20 and 2023–24.
- **Overlapping categoricals**: race, age group, gender and the four acceptance flags all cross in one row, so any one-way breakdown is a sum across the others; the `all` totals must be computed in the transform.
- **Rate denominator**: `estimated_population` (period-specific), verified exact; `census_population` is a constant base the board labels as Census, repeated (sums to 10,710,017, not the 2020 Census's 10,711,908).
- **County names** in capitals → FIPS via the shared county crosswalk. `pcsa` and `msa` are county attributes (not facts).
- **year**: a two-year survey period; map to a `year` (e.g. the second year: 2020, 2022, 2024) with `year_meaning` naming the renewal cycle, or keep the period label. The board's own 2020 PDF labels the 2019–2020 cycle "2020", so the end year lines up with the PDF years.
- Physician count is stored as "N.0" text: cast to float then int (all integer-valued).
- **Combining PDFs and zip** in one topic: the zip has 180 specialty labels and demographic splits; the PDFs have only the core specialties and no demographics. A `specialty` grain column restricted to the shared core set (plus `all`) gives a consistent 2006–2024 series; the zip-only labels are rows that exist only from 2019–20. Demographic rows (race, gender, age) exist only for zip years (and not race for 2021–22); the PDF years carry only `all`.

## Gold Schema Classification

PDF columns (all editions):

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (title / file-name year) | fact_key | year | 2006, 2008, 2013, 2015, 2017; end year of the renewal cycle |
| County / County Name | fact_key | county_fips | Name → FIPS via crosswalk (case-insensitive) |
| GEORGIA / Totals row | fact_key (state row) | county_fips NULL | Recompute from counties; assert against printed totals |
| Specialty column group (Family Practice/Medicine, Internal Medicine, Pediatrics, OB/GYN, General Surgery, Emergency Medicine, Psychiatry, TOTAL ALL SPEC./All Physicians) | fact_categorical | specialty | Shared vocabulary with the zip's core labels; `all` = all physicians |
| # / # of Physicians | fact_metric | num_physicians | `count`, numerator |
| Population / {year} Population | fact_metric | population | `count`, denominator (board's estimate) |
| Rate / Rate per 100,000 | fact_metric | physicians_per_100k | Key metric, `rate_per_population`; recompute and compare |
| Rank | not_in_gold | — | Derived ordering; inconsistent tie rules |
| 2010 profile tables (state rates 1998–2010, MSA/non-MSA, PCSA top 10) | not_in_gold | — | No county grain; state rates without counts |

Zip columns (2019–2024):

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| survey_period | fact_key | year | End year of the cycle (2020, 2022, 2024); `year_meaning` names the renewal cycle |
| county_name | fact_key | county_fips | Via crosswalk |
| specialty | fact_categorical | specialty (or specialty_group) | Needs a mapping; core labels align with the PDF columns; non-additive if both raw and group kept |
| race | fact_key | demographic | asian_pacific_islander combined; 2021–22 unavailable |
| gender | fact_categorical / demographic | sex | |
| age_group | fact_categorical | age_group | |
| accept_medicaid, new_medicaid, accept_medicare, new_medicare | fact_categorical (or not_in_gold) | accepts_medicaid etc. | Subset splits; not in 2021–22 |
| physician_count | fact_metric | num_physicians | numerator, `count` |
| (derived) | fact_metric | physicians_per_100k | key metric, `rate_per_population` |
| estimated_population | fact_metric | population | denominator (metric_component) |
| physician_rate_per_100K_resident | not_in_gold | — | Recomputed from components (verified identical) |
| total_hours_worked | fact_metric (optional) or not_in_gold | total_hours_worked | Missing 2021–22 |
| census_population | not_in_gold | — | constant base labelled Census (not the 2020 Census count) |
| pcsa, msa | dimension_attribute / not_in_gold | — | County attributes |
