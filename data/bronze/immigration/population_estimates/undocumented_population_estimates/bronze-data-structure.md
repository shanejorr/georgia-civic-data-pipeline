# undocumented_population_estimates — Bronze Data Structure

## Overview

- Topic: `undocumented_population_estimates`
- Source: `population_estimates` — **four independent estimators** of the size of
  the undocumented immigrant population, each a residual/assignment model over Census
  survey data: **Pew Research Center**, the **Migration Policy Institute (MPI)**, the
  **Center for Migration Studies of New York (CMS)**, and the **DHS Office of
  Homeland Security Statistics (OHSS)**. The platform term is *undocumented*; Pew,
  MPI and DHS say *unauthorized immigrant*, CMS says *undocumented*.
- Files: **12 files** (1.8 MB): 2 xlsx (Pew, MPI), 3 CSV + 3 JSON + 1 HTML (CMS),
  2 PDF (DHS). No year-based series of files — each estimator's *release* is one
  file, and the years live inside.
- Unreadable files: none.
- Year representation: **inside each file, and different for each estimator** —
  Pew: year columns `'23 … '90`; MPI: "Mid-2023" in the sheet title; CMS: the data
  year in the filename (`_2024`) and nothing inside the CSV; DHS: year columns in
  the PDF tables (January 1 of each year). See "Year representation".
- Filename-to-data year offset: Pew's `2025.08.21` is the release date (data
  through 2023); MPI's `2023` is the reference year; CMS's `2024` is the data year;
  DHS's `2024_0418` is the release date (data through January 2022).
- Detail levels: **state** (all four); **county** (MPI only, top counties — 10 in
  Georgia); Pew also carries a U.S. total, CMS a `NATIONWIDE` row, DHS a national
  total and an "Other/All other states" residual.
- Percentage scale: MPI's share columns are **0–1 proportions**
  (`0.0348…` = 3.48%); CMS's `famsize`/`inctot16a` are means, not percentages; Pew
  and DHS publish counts only (Pew with a ± margin of error in persons).
- Checksums generated: 2026-09-23

## Source Provenance

See [`_provenance.md`](_provenance.md) in this directory. In brief:

- **Source URLs**: Pew
  `https://www.pewresearch.org/wp-content/uploads/sites/20/2025/08/RE_2025.08.21_Unauthorized-immigrants_detailed-tables_state-trends.xlsx`
  (from the 2025-08-21 report page); MPI
  `https://mpi-production.sbx.so/sites/default/files/content-media/2025/10/MPI-2023_Unauthorized_Profiles-State-County-Topline_Estimates-FINAL.xlsx`
  (not linked from MPI's data-tool pages, pinned in the downloader; landing
  `https://www.migrationpolicy.org/data-tool/unauthorized-immigrants`); CMS
  `https://data.cmsny.org/data/{undoc,liminal,natz}_2024.{csv,json}` and
  `about.html` (the CSV names are read from the app's JS bundle at run time; the
  `.json` lookups need a same-site `Referer`); DHS
  `https://ohss.dhs.gov/sites/default/files/2024-06/2024_0418_ohss_…january-2018%25E2%2580%2593january-2022.pdf`
  and `…/2023-12/unauthorized_immigrant_population_estimates_2015_-_2018.pdf`
  (landing `https://ohss.dhs.gov/topics/immigration/illegal/population-estimates`).
- **Retrieved**: 2026-09-23
- **Method**: scripted fetch, `src/etl/immigration/population_estimates/download.py`
  (`--topics undocumented_population_estimates`). Publisher-dated/vintaged names are
  kept; the MPI workbook and CMS about page carry the retrieval date and are
  re-captured only when their bytes change.
- **Blocks**: none. MPI's file host and CMS's static host both answered; the
  reported MPI 403 did not recur with a browser user agent.

## File Checksums

Generated: 2026-09-23

| File | SHA-256 |
|------|---------|
| 2024_0418_ohss_estimates-of-the-unauthorized-immigrant-population-residing-in-the-united-states-january-2018-january-2022.pdf | ae61e88ab0b5af76684c228580ae58a275335f8ef73528399b9cbf31bf810e88 |
| MPI-2023_Unauthorized_Profiles-State-County-Topline_Estimates-FINAL_2026-09-23.xlsx | 1d74b399b6b28f7506a10cbdc932cc86e7dd403a22516b0697291cf23549dd0d |
| RE_2025.08.21_Unauthorized-immigrants_detailed-tables_state-trends.xlsx | f3537f2c198387146d4dab594309d0286115f488739ba558d9099384065adb66 |
| cms_about_2026-09-23.html | 7e0d7399e55911e09e683f7932bd42105cd5fdd37c38e915531e4e51f1f5a968 |
| cms_liminal_2024.csv | 7f12d07588679245a4619daa1804b7189a76078361e808cd547ab47104cf4b98 |
| cms_liminal_2024.json | 199eaf6b7cd4f18200094dc837881108adffa96fa2ee5da8d1451dfaacf0c616 |
| cms_natz_2024.csv | 5f0ed9c60ab816d2aed64a8cad130b3eef19d96ac2fdab137d75bdaa0f43478e |
| cms_natz_2024.json | 0e40595c56163a00dfccba5b67dd8379ff3d38d2e5481a57893c77ef793717d7 |
| cms_undoc_2024.csv | f426f151663b03ddd8f951ec4e0f137280022e6134341dd5cfed870aaedf91fe |
| cms_undoc_2024.json | 889d4b114cd6625c18f61f12a26f3791addcef53247f62947f78463e8638d68f |
| unauthorized_immigrant_population_estimates_2015_-_2018.pdf | 489d46569bab42bb2561f171bbe97b6373ec0b5c0e7261b509d99d68dbf44a5d |

## Excel Sheet Structure

| File | Sheets | Notes |
|---|---|---|
| RE_2025.08.21_…_state-trends.xlsx (Pew) | `States 1990-2023` (Data) | One sheet, 72×48. Title in A1; column header in **row 4** (`State`, then `'23 '22 '21 '19 '18 '17 '16 '15 '14 '13 '12 '11 '10 '09 '08 '07 '06 '05 '03 '00 '98 '95 '90`, a blank spacer, then the same years `'23`–`'95` again under the row-3 super-header `Margin of error (plus or minus)`). Data rows 6 (`U.S. total`) and 8–58 (50 states + DC, alphabetical); rows 60–70 are `Note:`, `Source:`, `Publication:` prose. No 2020 (Pew skipped the pandemic ACS) and no MOE for 1990. |
| MPI-2023_…_Topline_Estimates-FINAL_2026-09-23.xlsx (MPI) | `U.S. and States` (Data), `U.S. and Counties` (Data) | States: title in row 2, header row 3 (`State`, `Number of Unauthorized Immigrants`, `State Share of the Total Unauthorized Immigrant Population`), 52 data rows (`United States` + 51) sorted by size, then a Methodology/Source prose block. Counties: header row 3 (`State`, `County`, `Number of Unauthorized Immigrants`, `County Share…`), a `United States` row, then 287 county rows across 42 states (Massachusetts as MSAs, a "suburban Denver counties" composite), notes `+`/`++`, then the same prose. Both prose blocks must be dropped by a numeric-value filter, not by row count. |

CMS ships CSV + JSON, DHS ships PDF — no sheets.

## Summary

Four modeled estimates of one quantity — how many undocumented immigrants live in
Georgia — that differ in method, reference date, rounding and, for the most recent
year, by up to 25%: **Pew 450,000 (2023)**, **MPI 479,000 (mid-2023)**, **CMS 502,000
(data year 2024)**, **DHS OHSS 340,000 (January 2022)**. Pew supplies the only long
series (1990–2023, with a 90% margin of error), DHS the only official federal series
(2000–2022 revised, in thousands), MPI the only county detail, and CMS the only
demographic profile (entry period, years in the U.S., age, sex, birthplace, race,
language, education, employment, poverty, insurance, and a "liminal status" split
naming DACA, TPS, parole, SIJS, U/T visas and pending asylum).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC, with **`estimator` as a categorical** (not a split)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | the stock of undocumented immigrants resident in a place at a reference date, as modeled by an estimator | Pew estimate + MOE; MPI number + share; CMS `*_tot` totals and category counts; DHS state estimate | `num_undocumented` (the estimator's headline state count) | — (single topic) |

All four sources measure the **same event** — the undocumented population stock —
so the §2a litmus tests point one way: a single headline metric (the estimate) is
not an arbitrary choice; a one-sentence summary needs no "and" between two nouns; and
the columns differ by *who estimated* and *when*, not by *what happened*. The
differences between publishers (method, reference date, rounding, whether an MOE
exists) are attributes of the estimate, which is exactly what a categorical `estimator`
(`pew` / `mpi` / `cms` / `dhs_ohss`) with per-value coverage in the contract's
`value_coverage` block expresses; a user comparing the four side by side is the
point of the topic. A split into four topics would put the same number on four
contracts and defeat the comparison.

Two things are **not** the same family and stay out of this topic (recorded so
`/transform-topic` does not sweep them in):

- **CMS's `liminal` and `natz` files** count different populations — people holding a
  temporary protection *within* the undocumented estimate (liminal; a subset that
  could be a categorical of the undocumented count, and is also reported inside the
  undocumented CSV's `lim_*` columns), and lawful permanent residents *eligible to
  naturalize* (a wholly different stock). The naturalization-eligible population is a
  separate topic if ever wanted; it is archived here only because CMS publishes the
  three files as one release.
- **CMS's demographic profile columns** (age, sex, birthplace, language, poverty,
  insurance …) are breakdowns of the same undocumented stock, so they *are* this
  family. **Update 2026-09-25:** they are served by the sibling topic
  `undocumented_population_characteristics` (sex, age, region and country of birth,
  years in the U.S.), which reads `cms_undoc_2024.csv` / `.json` from this directory.
  It is split from this topic for shape, not family: this table compares four
  estimators, only CMS publishes breakdowns, and CMS publishes each breakdown as a
  never-crossed margin. See `../undocumented_population_characteristics/bronze-data-structure.md`.

## Eras

There are no time-based eras; each estimator is its own layout. Four layouts.

### Layout A — Pew state trends (xlsx, 1 file)

Sheet `States 1990-2023`, read with `pl.read_excel(..., read_options={"header_row": 3})`
and the columns stripped: shape (62, 47) including prose rows.

| Column | Description |
|---|---|
| `State` | `U.S. total`, 50 states + `District of Columbia` (alphabetical); prose rows `Note:`, `Source:`, `Publication:` below |
| `'23` … `'90` (23 columns) | estimated unauthorized immigrant population, rounded by size (to 5,000 below 100,000; 10,000 from 100,000 to 250,000; 25,000 from 250,000 to 1 million; 50,000 above); as of July 1 for the ACS-based 2005–2023 estimates, March 1 for the CPS-based 1995–2003 ones and April 1 (Census Day) for 1990 (Pew, "Methodology A: Unauthorized immigrant estimates", 2025-08-21); **no 2020 column** |
| `'23` … `'95` (22 MOE columns; polars suffixes them `_1`) | margin of error, ± persons, **90% confidence interval**; none for 1990 |

Georgia row (estimate columns, oldest → newest):

| '90 | '95 | '98 | '00 | '03 | '05 | '06 | '07 | '08 | '09 | '10 | '11 | '12 | '13 | '14 | '15 | '16 | '17 | '18 | '19 | '21 | '22 | '23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 35,000 | 55,000 | 120,000 | 170,000 | 275,000 | 375,000 | 400,000 | 425,000 | 425,000 | 425,000 | 400,000 | 400,000 | 400,000 | 400,000 | 375,000 | 375,000 | 400,000 | 375,000 | 375,000 | 350,000 | 350,000 | 400,000 | **450,000** |

Georgia MOE: ±30,000 ('23, '22), ±25,000 ('21, '19, '18), ±20,000–25,000 back to '05,
±90,000 ('03), ±95,000 ('00), ±80,000 ('98), ±85,000 ('95). U.S. total '23: 14,000,000
±250,000.

**Check: Pew Georgia 2023 = 450,000, series 1990–2023** — confirmed (23 estimate
years from '90 to '23; 2020 absent by design).

Statistics: all 51 state rows non-null in every estimate column; numeric values sit
on the size-banded grid above (multiples of 5,000 below 100,000, 10,000 to 250,000,
25,000 to 1 million, 50,000 above); the U.S. total is a separate row, not the
column sum (rounding). Null counts: none inside the data block; the polars frame's
nulls are all in the spacer column and prose rows. Categorical: `State` (52 values
incl. `U.S. total`). Suppression markers: `<5,000` (104 cells) and `<10,000` (39 cells)
in the estimate block for small states and early years, none on the Georgia row and
none in the MOE block.

Notes in the sheet: *"Estimates for 2022 differ from previously published estimates.
American Community Survey data has been supplemented to take into account additional
immigrants added to Census Bureau population estimates."* and *"Margin of error
represents 90% confidence interval."* Publication:
`https://www.pewresearch.org/race-and-ethnicity/2025/08/21/u-s-unauthorized-immigrant-population-reached-a-record-14-million-in-2023/`.

### Layout B — MPI mid-2023 topline (xlsx, 1 file, 2 sheets)

`U.S. and States` (header row 3; 52 data rows sorted descending):

| Column | Description |
|---|---|
| `State` | `United States` then 51 (50 states + DC), sorted by estimate |
| `Number of Unauthorized Immigrants` | integer, rounded to the nearest 1,000 |
| `State Share of the Total Unauthorized Immigrant Population` | 0–1 proportion of the U.S. figure, unrounded |

Georgia: **479,000**, share 0.0348 (rank 6). United States 13,738,000.

`U.S. and Counties` (header row 3; `United States` + 287 county rows in 42 states;
the smallest published county is 1,000):

| Column | Description |
|---|---|
| `State` | state name (blank on the U.S. row) |
| `County` | `<County> County, <State>`; composites `Miami-Dade-Monroe Counties, Florida`, `Boston-Cambridge-Newton MSA,++ Massachusetts-New Hampshire`, `Suburban Denver counties+` |
| `Number of Unauthorized Immigrants` | rounded to 1,000 |
| `County Share of the Total Unauthorized Immigrant Population` | 0–1 proportion of the U.S. figure |

Georgia counties (10): Gwinnett 121,000 · Cobb 55,000 · DeKalb 47,000 · Fulton
35,000 · Hall 27,000 · Clayton 17,000 · Cherokee 16,000 · Whitfield 14,000 · Forsyth
12,000 · Chatham 8,000 (sum 352,000 = 73% of the state figure; the other 149 counties
are not published). Names, not FIPS — map through `add_county_fips()`.

Source line in both sheets: *"MPI analysis of U.S. Census Bureau 2019-23 ACS and 2023
(along with 2008) SIPP data, weighted to 2023 unauthorized immigrant population
estimates provided by Jennifer Van Hook of The Pennsylvania State University."* No
release date is stated inside; the URL path says October 2025 and the server's
`Last-Modified` 2026-06-12. Suppression markers: none (counties below 1,000 are
simply absent). Categorical: `State` (52), `County` (288 incl. U.S.).

### Layout C — CMS State and National Data Tool (3 CSV + 3 JSON + 1 HTML, data year 2024)

Each CSV is **one row per state plus `NATIONWIDE`** (52 rows: FIPS 1–56 with the
usual gaps, then `statefips = NATIONWIDE`) and a **wide set of coded columns**;
the matching JSON is the only codebook (`{"entry_catp1": "2020 to 2022", …}`).

| File | Shape | Population | Codebook keys |
|---|---|---|---|
| `cms_undoc_2024.csv` / `.json` | 52 × 144 | undocumented residents | 153 (13 defined but absent from the CSV; `famsize`, `inctot16a` present but undefined) |
| `cms_liminal_2024.csv` / `.json` | 52 × 113 | liminally-legal subset (DACA, TPS, parole, SIJS, U/T visa, pending asylum) | 122 |
| `cms_natz_2024.csv` / `.json` | 52 × 122 | LPRs eligible to naturalize | 138 |
| `cms_about_2026-09-23.html` | — | methodology page (logical-edit + control-total method; ACS PUMS; undercount adjustment) | — |

Column families in `cms_undoc_2024.csv` (each `<family>_tot` plus `<family>_catpN`
categories; the label for every code is in the JSON):

| Family | `_tot` label | Categories (from the JSON) |
|---|---|---|
| `entry` | Total (a smaller universe the codebook does not define) | 2020 to 2022 · 2010 to 2019 · 2000 to 2009 · 1990 to 1999 · Before 1990 |
| `yrsusa` | Total | Less than 5 years · 5 to 9 · 10 to 14 · 15 to 19 · 20 years and over |
| `age` | Total | Under 5 · 5 to 17 · 18 to 20 · 21 to 24 · 25 to 34 · 35 to 44 · 45 to 64 · 65 and over |
| `sex` | Total | Female · Male |
| `bpl_cat_cont` | Total: All Countries | Africa · Asia · Caribbean · Central America · Europe · North America · Oceania · South America |
| `bpl_cat_ctry` (31) | — | Argentina · Brazil · Canada · China · Colombia · Dominican Republic · Ecuador · El Salvador · Ethiopia · Bangladesh · Guatemala · Haiti · Honduras · India · Jamaica · Korea · Mexico · Nicaragua · Nigeria · Pakistan · Peru · Philippines · Poland · Venezuela · Vietnam · Nepal · Afghanistan · Ukraine · Russia · Ghana · Chile |
| `race` | Total | Asian non-Hispanic · Black non-Hispanic · Hispanic · White non-Hispanic · Other non-Hispanic |
| `yrimmig` | Total | before 1990 · 1991 to 1994 · 1995 to 1999 · 2000 to 2004 · 2005 to 2009 · 2010 to 2019 · 2020 onward |
| `marst` | Total (15+) | Married to American citizen · Married to legal noncitizen · Married to unauthorized · All other |
| `speakeng` | Total 5 years and older | Does not speak English · Speaks English a little · … well · … very well or only English |
| `language` | Total | Sub-Saharan African languages · Chinese · Dravidian · English · Filipino · French · Hindi · Portuguese · Spanish · Other language |
| `school` | Total 3 years and older | Enrolled · Not enrolled |
| `educ` | Total 18 years and older | Less than high school · High school · Some college · B.A. or higher |
| `citech` | Total | Access to computer · Access to internet · Access to both |
| `hcovany_cat_child` / `_adult` / `_all` | Total children / adults / Total | with / without health insurance coverage |
| `empstat` | Total 16 years and older | Employed · Unemployed · Not in the labor force |
| `occ` | Total 16+ in the labor force | Management… · Service · Sales and Office · Natural Resources, Construction, and Maintenance · Production, Transportation, and Material Moving |
| `poverty` | Total | Above poverty threshold · Below or equal to poverty threshold |
| `lim` | Total | DACA recipient · TPS · Parole · SIJS · U/T Visa · Pending Asylum Claim |
| `famsize`, `inctot16a` | (undefined in the JSON) | floats: mean family size and mean total income of persons 16+, by inspection (3.84 and 36,952 for Georgia) |

Georgia (`statefips = 13`), undocumented file: **`yrsusa_tot` = 502,000** (the
headline; `age_tot`, `sex_tot`, `bpl_tot`, `race_tot`, `poverty_tot`, `citech_tot`,
`hcovany_cat_all_tot` all 502,000); `entry_tot` 130,000 (a different, undefined
universe — its five period bands, down to "Before 1990" at 2,000, sum to 129,000);
continent of birth: North America 169,000 · Central America
107,000 · South America 87,000 · Asia 78,000 · Africa 28,000 · Caribbean 24,000 ·
Europe 8,000 · Oceania 1,000; top countries: Mexico 168,000 · Guatemala 52,000 ·
Venezuela 51,000 · India 40,000 · El Salvador 24,000 · Honduras 21,000 · Colombia
14,000 · Haiti 14,000; liminal within it 193,000 (Pending asylum 129,000 · TPS 43,000
· Parole 39,000 · DACA 19,000 · U/T 18,000 · SIJS 5,000). Liminal file Georgia
`yrsusa_tot` 193,000; naturalization-eligible file Georgia `bpl_tot` 190,000.

Statistics: every count is a **multiple of 1,000**; sub-universe totals differ from
the headline (`marst_tot` 449,000 = age 15+, `educ_tot` 432,000 = 18+, `occ_tot`
342,000 = in the labor force). `NATIONWIDE` undocumented `yrsusa_tot` is the national
figure. Null counts: none — absent values are the marker below. Categorical:
`statefips` (51 FIPS + `NATIONWIDE`), `statename`.

Suppression markers: **`--`** in 815 cells of the undocumented file (730 in the 31
`bpl_cat_ctry*` country columns, 85 in the eight `bpl_cat_contp*` continent columns;
none on Georgia's row) and 140 of the liminal file (which has no country columns: 139
in the continent columns, 1 in `bpl_tot`), none in the naturalization file — the site
states countries "with fewer than 1,000 estimated undocumented residents" are not
shown. Read as NULL-suppressed (a value 1–999), not zero.

Term and date: CMS says **undocumented**; the tool labels the release **data year
2024**; the underlying ACS vintage is not stated on the site (the about page
describes the method as ACS-PUMS-based with 2010 population controls and an
undercount adjustment).

### Layout D — DHS OHSS estimates (2 PDFs)

Both reports are prose-plus-tables publications with the same state tables:

| Report | Published | Table 3 (top states, full counts) | Appendix table (thousands) |
|---|---|---|---|
| `unauthorized_immigrant_population_estimates_2015_-_2018.pdf` (14 pp.) | January 2021 (Bryan Baker) | *Estimated Unauthorized Immigrant Population by Top States of Residence: 2015-2018* — 10 states + `All other states` | Table A2-1: state × {2000, 2005–2018, with `2010*` and `2015**` revision columns} |
| `2024_0418_ohss_…january-2018-january-2022.pdf` (20 pp.) | April 2024 (Bryan Baker and Robert Warren) | *Unauthorized Immigrant Population Estimates by Top 10 States of Residence: 2018–2020 and 2022* — 10 states + `Other or Unknown`; `2018*` revised; **no 2021** ("Estimates for 2021 are not available") | Table A2-1 (second block, `State`): state × {2000, 2005–2020, 2022, with `2010*`, `2015**`, `2018**`} |

Georgia rows, as extracted with `pdftotext -layout` (feasibility test, one per
report):

- 2015–2018 report, Table 3: `Georgia … 370,000 400,000 400,000 380,000`
  (2015, 2016, 2017, 2018); Appendix A2-1 (thousands):
  `220 470 490 490 460 480 460 430 440 400 390 410 390 370 400 400 380`
  (2000, 2005, 2006, 2007, 2008, 2009, 2010, 2010*, 2011, 2012, 2013, 2014, 2015,
  2015**, 2016, 2017, 2018).
- 2018–2022 report, Table 3: `Georgia 390,000 360,000 360,000 340,000`
  (2018*, 2019, 2020, 2022); Appendix A2 (thousands):
  `220 470 490 490 460 480 460 430 440 400 390 410 390 370 400 400 380 390 360 360 340`
  (2000, 2005–2010, 2010*, 2011–2015, 2015**, 2016, 2017, 2018, 2018**, 2019, 2020,
  2022).

Both layouts parse with one regex per table (`^\s*Georgia[ .]*\s+([\d,]+(?:\s+[\d,]+)+)`
on the `-layout` text, after locating the table by its heading), so extraction is
feasible without OCR. The revision columns (`2010*` re-based to the 2010 Census,
`2015**` and `2018**` re-based to the updated methodology) mean **the same year has
two values in one table**; take the starred/revised value as current and record
the other as superseded. Rounding: 10,000 in both tables (the appendix is shown in
thousands, and every appendix cell is a multiple of 10). Suppression marker: `***`
for "not available" (appears for Washington 2005 and Venezuela pre-2007, never for
Georgia). Term: **unauthorized immigrant**,
population "residing in the United States on January 1" of each year.

## Detail levels

| Estimator | State | County | National |
|---|---|---|---|
| Pew | 50 + DC (names) | — | `U.S. total` row |
| MPI | 50 + DC (names) | top counties, 10 in Georgia (names) | `United States` row |
| CMS | 50 + DC (**FIPS** `statefips` + name) | — | `NATIONWIDE` row |
| DHS | top 10 states only, Georgia included (names) + residual | — | `Total` row |

Georgia is a `state`-level row for all four; MPI adds `county` rows for 10 counties
(names → FIPS via `add_county_fips()`). The domain's `county_fips` is NULL on state
rows and set on MPI's county rows; no county row exists for the other three
estimators (a county grid would be NULL for them, and MPI's 149 unpublished
counties are "not estimated", not zero — say so in `null_meaning`).

## Year representation

Each estimator's **own reference date**, which must be recorded per estimator (the
domain CLAUDE.md rule for modeled estimates):

| Estimator | Where the year lives | Reference | Gold `year` |
|---|---|---|---|
| Pew | column headers `'23` … `'90` (two-digit, apostrophe) | the survey's reference date: July 1 (ACS, 2005–2023), March 1 (CPS, 1995–2003), April 1 (1990 census), per Pew's Methodology A; 2020 absent | the calendar year (1990–2023 minus 2020) |
| MPI | sheet title "Mid-2023" | mid-2023 (2019–23 ACS 5-year, weighted to 2023) | 2023 |
| CMS | filename `_2024` only (no column) | "data year 2024" per the tool | 2024 |
| DHS | column headers in the tables | **January 1** of the named year; 2021 absent; revised columns `2010*`, `2015**`, `2018**` | the named year, with a reference-date note; revised values supersede |

None of these is a federal fiscal year. The topic carries no `month`. The four
reference dates for the "latest" estimate differ by up to two years (DHS January
2022 vs CMS 2024), which the contract's `limitations` must state alongside the
method differences before anyone charts the four as one line.

## ETL Considerations

1. **`estimator` is the first categorical, and every other column depends on it.**
   Rounding differs (Pew 5,000/10,000/25,000/50,000 by size; MPI 1,000; CMS 1,000;
   DHS 10,000 in both tables, the appendix shown in thousands); only Pew has a margin
   of error; only MPI has counties; only CMS has demographics. Contract `value_coverage` will show the year span per
   estimator; do not fill a cross-estimator grid.
2. **Pew's header is in row 4 with two-digit years** (`'23`), and the MOE block
   repeats the same headers, so polars suffixes them `_1`; map explicitly
   (`'23` → 2023, `'90` → 1990) and pair each MOE column by position. The U.S. total
   row is not the column sum. Drop the `Note:`/`Source:`/`Publication:` rows by
   requiring a numeric estimate.
3. **MPI's sheets end in prose**; filter to rows whose count column is numeric. Its
   share columns are proportions of the *national* figure — derivable, keep out of
   gold or treat as `unit: proportion`. County names carry the state (`Gwinnett
   County, Georgia`) and two composites (Miami-Dade-Monroe, suburban Denver, Boston
   MSA) that are not counties — only Georgia's 10 are needed and all are single
   counties.
4. **CMS columns are codes; the JSON is the codebook.** Read `cms_*_2024.json`
   first and rename columns through it. Thirteen JSON keys have no CSV column and
   `famsize`/`inctot16a` have no JSON entry; `entry_tot` is *not* the population
   total (a smaller universe the codebook labels only "Total" — 130,000 for Georgia
   against 502,000; its bands include "Before 1990", so it is not entrants since 1990).
   Use `yrsusa_tot` (or `age_tot`/`sex_tot`, all equal) as the headline. Sub-universe
   totals (`marst_tot` 15+, `educ_tot` 18+, `empstat_tot` 16+, `occ_tot` labor force,
   `speakeng_tot`/`language_tot` 5+, `school_tot` 3+) are denominators of their own
   families, not of the population.
5. **CMS `--` is suppression below 1,000**, confined to the birthplace columns
   (country and continent; in the liminal file also `bpl_tot`). Cast with
   `strict=False` → NULL and set `null_meaning` ("fewer than 1,000; not published").
   `NATIONWIDE` is a row, not a state; give it the state-level `all`-style treatment
   or drop it (the platform is Georgia-only).
6. **The CMS `liminal` and `natz` files are different populations.** `liminal` is a
   subset of the undocumented estimate and is also present as `lim_*` columns inside
   the undocumented file (Georgia 193,000 both ways); `natz` counts LPRs eligible to
   naturalize and is not undocumented at all. Neither belongs in this topic's fact
   table; they are archived because CMS publishes the three as one release.
7. **DHS PDFs need a table-locating parser, not a page number**: find the heading
   line (`Table 3` / `Table A2-1`), then the `Georgia` line, then split on whitespace.
   The appendix carries revised duplicates for 2010, 2015 and 2018 (`*`/`**`);
   prefer the revised value and record the superseded one on the manifest. The 2018
   value changed between editions (380,000 in the 2021 report, 390,000 in the 2024
   report) — take the newer edition for overlapping years. `***` = not available.
8. **The 13 older DHS reports (1990–2000 … January 2014) were deliberately not
   collected**: the 2024 edition's appendix restates every year from 2000 with the
   current methodology, which is the series to publish; the originals would add
   only superseded values. If pre-2000 DHS figures are ever wanted, they are on the
   same landing page.
9. **Term.** Gold and the contract use *undocumented*; the `limitations` text must
   record each estimator's own term (*unauthorized immigrant* for Pew, MPI, DHS;
   *undocumented* for CMS) so a user can cross-check the publications.
10. **No suppression by this platform is needed**: every value is a published
    aggregate from the estimator (exempt topic under the domain's disclosure rule).

## Gold Schema Classification

| Bronze column (file) | Gold Role | Gold Name | Notes |
|---|---|---|---|
| Pew `State`; MPI `State`; CMS `statename`/`statefips`; DHS state label | fact_key | (state detail level) | Georgia rows only; `county_fips` NULL |
| MPI `County` | fact_key | `county_fips` | 10 Georgia counties via `add_county_fips()`; NULL for other estimators |
| Pew year headers; MPI "Mid-2023"; CMS filename year; DHS year headers | fact_key | `year` | each estimator's own reference year; no `month` |
| (source file) | fact_categorical | `estimator` | `pew` / `mpi` / `cms` / `dhs_ohss` |
| Pew `'YY` estimate; MPI `Number of Unauthorized Immigrants`; CMS `yrsusa_tot`; DHS state estimate | fact_metric | `estimated_population` | `unit: count`, **`key_metric: True`**; rounded per estimator (state in `limitations`) |
| Pew `'YY` MOE | fact_metric | `estimated_population_moe` | `unit: count`; ± at 90% confidence; NULL for the other estimators (`null_meaning`: not published) |
| MPI share columns | not_in_gold | — | proportion of the national figure; derivable |
| CMS `*_catpN` demographic breakdowns | not_in_gold (this topic) | — | served by the sibling `undocumented_population_characteristics` (`demographic`, `age_bracket`, `region_of_birth`, `country_of_birth`, `years_in_us`), 2026-09-25 |
| CMS `lim_*` | not_in_gold | — | subset of the CMS undocumented count (DACA / TPS / parole / SIJS / U-T visa / pending asylum); the six categories overlap (Georgia: 253,000 across them vs `lim_tot` 193,000), so they cannot form one categorical |
| CMS `entry_*`, `famsize`, `inctot16a` | not_in_gold | — | different, undefined universe (130,000 vs 502,000 for Georgia) / means without a definition |
| CMS `cms_liminal_2024.*`, `cms_natz_2024.*` | not_in_gold | — | different populations (see consideration 6) |
| DHS `Other or Unknown` / `All other states`, `Total` | not_in_gold | — | national residuals |
| DHS revised columns (`2010*`, `2015**`, `2018**`) | fact_metric (supersede) | `estimated_population` | the revised value replaces the original for that year; record on the manifest |
| Prose rows, notes, methodology text, `cms_about_*.html` | not_in_gold | — | documentation; cite in `limitations` |
