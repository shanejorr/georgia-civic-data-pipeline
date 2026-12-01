# h1b_lca_positions — Bronze Data Structure

## Overview

- Topic: h1b_lca_positions
- Source: dol_oflc — U.S. Department of Labor, Employment and Training
  Administration, Office of Foreign Labor Certification (OFLC) **Labor Condition
  Application (LCA) program disclosure data** for H-1B, H-1B1 (Chile, Singapore) and
  E-3 (Australia) specialty-occupation positions (Form ETA-9035/9035E), from the OFLC
  Performance Data page
- Files: **53 files, 3,197.2 MB**, spanning federal fiscal years **FY2020–FY2026 Q3**:
  - 25 disclosure workbooks (one per fiscal quarter for FY2020–FY2025, plus the single
    FY2026 Q3 year-to-date file; 80,622–437,496 data rows × 96–98 columns; one row per
    application, i.e. per LCA)
  - 7 `LCA_Worksites` workbooks (one per fiscal year; 444,064–936,558 rows × 22 columns;
    one row per worksite listed on an application, the first worksite included)
  - 7 disclosure record-layout PDFs, 7 worksites record-layout PDFs and 7
    selected-statistics PDFs (OFLC's one-page fiscal-year dashboard, incl. positions
    certified by state of employment)
- Unreadable files: none. `#NAME?` formula-error cells occur one to five per workbook,
  only in free-text columns (`EMPLOYER_PROVINCE`, `EMPLOYER_POC_JOB_TITLE`,
  `EMPLOYER_POC_FIRST_NAME`, `TRADE_NAME_DBA`, `WORKSITE_ADDRESS2`,
  `SECONDARY_ENTITY_BUSINESS_NAME`, `PW_SURVEY_PUBLISHER`); `polars.read_excel`
  (fastexcel) aborts dtype inference on them unless the column is forced to string
  (ETL consideration 12). Nine workbooks declare a sheet `<dimension>` of 0.56–1.04 M
  rows while holding 107k–437k data rows: the remainder are **empty trailing `<row>`
  elements**, verified cell by cell (Excel Sheet Structure below). No file is truncated
  at Excel's 1,048,576-row limit.
- Year representation: **federal fiscal year (Oct 1 – Sep 30) and quarter, in the
  filename only** (`FY2025_Q3`); there is no year column. The fiscal year is defined on
  **`DECISION_DATE`** (record layout: applications "where the date of the determination
  was issued during the reporting period"), verified — every file's `DECISION_DATE`
  min/max lies inside its window (per-file table below). **A finished year is the union
  of its quarter files deduplicated by `CASE_NUMBER`**, because some quarter files are
  cumulative year-to-date extracts and re-determined cases recur (Quarterly-file
  structure below).
- Filename-to-data year offset: none — `FY2025` means decisions dated 2024-10-01 to
  2025-09-30. **`FY2026_Q3` is a partial year** (decisions 2025-10-01 to 2026-06-30, a
  single cumulative file) that DOL will supersede with quarterly files. Sheet names are
  not reliable year labels: the FY2020 Q1–Q3 workbooks are named `LCA_FY2021_Q*` and
  the FY2022 Q1–Q3 workbooks `LCA_Disclosure_Data_FY2022_Q4`; the filename and the
  decision dates agree, the sheet tab does not.
- Detail levels: **state and county of the first (primary) worksite** (`WORKSITE_STATE`
  two-letter, `WORKSITE_COUNTY` name, plus `WORKSITE_CITY` and `WORKSITE_POSTAL_CODE`);
  the worksites files list every worksite of an application with the same fields
  (state spelled out, `GEORGIA`). County is a **name**, never a FIPS code, in mixed
  case (`FULTON` / `Fulton` / `FULTON COUNTY`), and is **NULL on 83% of rows nationally
  in FY2025 Q4** (all of 2025-07-01 → 09-30).
- Percentage scale: no percentage columns. Counts of positions/workers, dollar wages
  (`WAGE_RATE_OF_PAY_FROM/TO`, `PREVAILING_WAGE`, per `WAGE_UNIT_OF_PAY` /
  `PW_UNIT_OF_PAY` = Year, Hour, Month, Week or Bi-Weekly), counts of worksites.
- Checksums generated: 2026-09-23

## Source Provenance

Copied from `_provenance.md` (written by the downloader).

- **Source URL**: https://www.dol.gov/agencies/eta/foreign-labor/performance (the
  "Performance Data" page; every file link is read from it at run time — no URL is
  hardcoded). FY2020–FY2025 files are served under
  `https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/`, the FY2026 Q3 disclosure
  workbook under `https://www.dol.gov/media/` and the other FY2026 Q3 files under
  `…/oflc/pdfs/FY26Q3/`. Per-file URLs are in `_provenance.md`.
- **Retrieved**: 2026-09-23 (UTC)
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.dol_oflc.download --topics h1b_lca_positions`
  (opt-in: the topic is not in the downloader's default set because the pull is
  3.2 GB; re-runnable; existing files are skipped; `--force` re-downloads). Files are
  selected by regex on program, file kind, fiscal year and quarter; DOL's own basenames
  are kept. Transport notes: dol.gov's HTML page answers only over HTTP/2 to a browser
  identity (`_download.get_text` falls back to `curl --http2` on the 403); file URLs need
  the page's `Referer` plus `Sec-Fetch-Site: same-origin` (what a browser sends when the
  link is clicked; a header-less direct navigation and every `HEAD` are refused), and
  Akamai's bot-manager cookie must first be obtained from a one-byte `Range` request to a
  record-layout PDF (a cookie-less session is refused on the `.xlsx` paths). The 53 files
  downloaded in about two minutes on 2026-09-23 with no failure.
- **Coverage**: federal fiscal years FY2020–FY2025 (October 1, 2019 through
  September 30, 2025), complete; plus FY2026 through Q3 (October 1, 2025 through
  June 30, 2026), a partial year that later releases will supersede.
- **Selection rule**: the LCA disclosure kind is marked non-cumulative in the
  downloader, so **every quarter listed for a finished year is taken** (24 files) plus
  the single FY2026 Q3 file; `LCA_Worksites`, the record layouts and the selected
  statistics follow the page's cumulative rule (newest quarter per fiscal year, one file
  per year). The downloader's docstring describes the finished-year quarters as disjoint
  slices; this analysis shows that three of them (FY2021 Q2, FY2021 Q3, FY2023 Q2) are
  cumulative year-to-date files instead, which the union-and-deduplicate rule below
  absorbs. No downloader change was needed.
- **Not collected**: LCA Appendix A (additional employer information for H-1B
  dependent or willful-violator employers; no worksite) and its record layouts. Nothing
  before FY2020 (the pre-FLAG record layouts differ).
- **Citation**: U.S. Department of Labor, Employment and Training Administration,
  Office of Foreign Labor Certification, LCA (H-1B, H-1B1, E-3) program disclosure data
  and selected statistics (OFLC Performance Data); analyzed by Georgia Civic Data.

## File Checksums

Generated: 2026-09-23 (SHA-256, streamed; identical to the table in `_provenance.md`)

| File | SHA-256 |
|------|---------|
| LCA_Disclosure_Data_FY2020_Q1.xlsx | 81eadae9c98270ff7ad805f5c18e8bf1f701c89f724d692814f6d9857ac97669 |
| LCA_Disclosure_Data_FY2020_Q2.xlsx | b6f48f0a34f79cc88d4eab399d88089c8fc96f860bfd5f86efc4f8e4d61877f1 |
| LCA_Disclosure_Data_FY2020_Q3.xlsx | 7cbe8a317254bbff2a3e50b2895cd0fdf84c0fb082289b9355999ef95ea74030 |
| LCA_Disclosure_Data_FY2020_Q4.xlsx | a2226a54a083884d640ce203d78e5abd78ecbbdac69002e762816b3324eb4112 |
| LCA_Disclosure_Data_FY2021_Q1.xlsx | 2c78f5c51a66e92aa32be81e5e8d2b55680cc9e7324ac384f8198ff7398f54ca |
| LCA_Disclosure_Data_FY2021_Q2.xlsx | b8d00413afb250e2a9a500ce438c68f4636d50bbf39016174a1dadc9050f5b5a |
| LCA_Disclosure_Data_FY2021_Q3.xlsx | 8831a35fd26e02f24442fd256d5ad5b73d136549c151e1fa19ddf3b4f0944c4c |
| LCA_Disclosure_Data_FY2021_Q4.xlsx | 02bc4e046a251ce61b6f0790d2f4ff1dc07758ec3a39bee0c6b5d58003840051 |
| LCA_Disclosure_Data_FY2022_Q1.xlsx | 4bf41232b0fff6805675d11d5504b5cbbc99ce10ae5d5efaa6f603041b670dc5 |
| LCA_Disclosure_Data_FY2022_Q2.xlsx | fe1b5fa2e7559388df25dc3d1c3d97d8cd80753cd9e4ac9c23791fa15caf9256 |
| LCA_Disclosure_Data_FY2022_Q3.xlsx | d1b82f549d772d71254933490a573e4bbd6d767245f290b4d4decd1ab6a0a120 |
| LCA_Disclosure_Data_FY2022_Q4.xlsx | 4b6ee1656fc7f59fb6f4314f3e7a31439c971d06994554b16307bbd96a35618e |
| LCA_Disclosure_Data_FY2023_Q1.xlsx | ddd9ef471d50c98c17c9582ecd9206c0145d6b71dcfb94d0c2f01bebf114a5d5 |
| LCA_Disclosure_Data_FY2023_Q2.xlsx | e97120dbd5f721bf3f200689d652830b8aa11fb37c36ab64423bde5678d3b9c5 |
| LCA_Disclosure_Data_FY2023_Q3.xlsx | ab4c36b9808c5f594dd5df56f16b59a1da62a2926436c5190d2d62902bb832eb |
| LCA_Disclosure_Data_FY2023_Q4.xlsx | a070600b44add357335c159109bd1747e6a683b95acb985e464f0fefbbb5561c |
| LCA_Disclosure_Data_FY2024_Q1.xlsx | 7071a06025f54bf639c0fa6a899e2560e5789e9d6ba0ace63372e8c902f32303 |
| LCA_Disclosure_Data_FY2024_Q2.xlsx | 30546d3b5367534e82912691aaea0b0d0cde34f081a517857f6fd3518040ea24 |
| LCA_Disclosure_Data_FY2024_Q3.xlsx | bb61afdac6e1f68dba752d3ec39f6cc587de40fcf6326a18b1b8f13083067334 |
| LCA_Disclosure_Data_FY2024_Q4.xlsx | 23bc116e679e7ff10b9ac947dc4faf7942ae59ef1c3ffb5a10be61c4ae31ba30 |
| LCA_Disclosure_Data_FY2025_Q1.xlsx | 17c08eccf8b2d543f502553f502b8165d85e3e93d86de6f7dbaed3e87c86911d |
| LCA_Disclosure_Data_FY2025_Q2.xlsx | bc5aaf90fa89ee2666757fe8b065ae95a8b40dde785df04adba226b4fb388d30 |
| LCA_Disclosure_Data_FY2025_Q3.xlsx | fcabedf38c8cc3036334b7d38981878d29afb3d8ad7455ec12f127ed091a0d5e |
| LCA_Disclosure_Data_FY2025_Q4.xlsx | 81ebf97d471014b91ae685cb7eb505369d7c80af2de67944ddd7531814976370 |
| LCA_Disclosure_Data_FY2026_Q3.xlsx | f8ca8448a528671f784d3692923775a13741c99caec2816b2fe30c8885bd28b3 |
| LCA_FY2020_Worksites.xlsx | 7c7f45589f848f850b20d401c37b6c2c98c92ba1750dbcab4eb5b66baadba18b |
| LCA_Record_Layout_FY20.pdf | d00fd208399eb0cb9d94da1e2e1e22354857fcdcf15712d175a92902f61688b7 |
| LCA_Record_Layout_FY2021.pdf | 3559bd9d354c9d87349b408fddad2fb6dc0cee299ef53fcdab345adf59c99513 |
| LCA_Record_Layout_FY2022_Q4.pdf | 8ef4ea01ecaa0d587a3cf90b824fac17a0c2156d6b6aae55186bb2d0b4e7eeb0 |
| LCA_Record_Layout_FY2023_Q4.pdf | 9989c5aebed47a56e92c6e79b591fb55cd502c8e05171904a2594009650b5a38 |
| LCA_Record_Layout_FY2024_Q4.pdf | 6fb4ab6f504cce66f1bdc4da100348079f9212e589a93eeafce7bd0b6ae39730 |
| LCA_Record_Layout_FY2025_Q4.pdf | cfb76ee122becffb860e71aa6e2f061ba5f8f5afee41690095ab8d8a1af1b18f |
| LCA_Record_Layout_FY2026_Q3.pdf | 64a9f1f4cbda0f389760e225c1947e4e9403382d493a2f026d7ca01e9c715cdc |
| LCA_Selected_Statistics_FY2020_Q4.pdf | efb8b66ae625e0cbc6637a87f9fc03a6d204723eec513e4507decaf532d29944 |
| LCA_Selected_Statistics_FY2021.pdf | 1b432d3b8d316d97f47b16aa6d69e17a8866054d5f28e2e5ea8fc40726806358 |
| LCA_Selected_Statistics_FY2022_Q4.pdf | 4f9bd68ee933937be74a6d5542a205ebf83b646b117764b615c6823bd79ff283 |
| LCA_Selected_Statistics_FY2023_Q4.pdf | 464454fc163d55b72b6fddce952f9cbd14c0cfea87a518b4d27455727179bb88 |
| LCA_Selected_Statistics_FY2024_Q4.pdf | 22d2096ac034fa42676e12daecd8b3736fc52aee8f04d3dfcba34291462c1da2 |
| LCA_Selected_Statistics_FY2025_Q4.pdf | eb9ec3623fe4959abe523a368447f2ea26ffd6675f1e478f2a1c9d08e3d1c51c |
| LCA_Selected_Statistics_FY2026_Q3.pdf | c7639de05a00a152d94fc9832adfda3f84fdf66cdac84644d525ace0bb39f6e2 |
| LCA_Worksite_Record_Layout_FY2020.pdf | 95c60a7f6303170decdea90f8e6fb3b4118b1962e7028eb59010f92daa1c4614 |
| LCA_Worksite_Record_Layout_FY2021.pdf | 2d4314913f13cef3f4134e6394aad2cd8a64d7dea1859cd338e07920a1775af6 |
| LCA_Worksite_Record_Layout_FY2022_Q4.pdf | 151bf311b13e15d225005cba7cc46242f8031813f87c2b74faf56b97d7e72570 |
| LCA_Worksite_Record_Layout_FY2023_Q4.pdf | e3811364afa7f9cc0444e3ed6049cbfde648d776291badc01c826e92d4fee8e3 |
| LCA_Worksites_FY2021.xlsx | 5dc9aa73bee826bcb9e272b8c2ece5b2ba2d9c885f3f7a1da9d1607a580f5870 |
| LCA_Worksites_FY2022_Q4.xlsx | 4041fd43347832dcac96c93b6ef3290a2428a69a65b41b378e6ba389db4cc992 |
| LCA_Worksites_FY2023_Q4.xlsx | d84e9ea0453771eda1c5161f9d5cb0c4ceae08694c5646efd263567def6aa012 |
| LCA_Worksites_FY2024_Q4.xlsx | 1c1466d5dff5c5c94b0b2b5fc66b3254a83d16518f06c0a0ba60b20b6da763d2 |
| LCA_Worksites_FY2025_Q4.xlsx | 87f012902dbadbd14c98be65d498e3ca9ea66490d35b865d171228e538b153d8 |
| LCA_Worksites_FY_2026_Q3.xlsx | 55b103ef49fcfb884201d23b93560e0012de4735456f3e7647b3466cc45d2835 |
| LCA_Worksites_Record_Layout_FY2024_Q4.pdf | 43754f9863e95f87adce1d3b34c3f5b4f14849af4d4b3771bc81df66e1c2a521 |
| LCA_Worksites_Record_Layout_FY2025_Q4.pdf | ffad3b30ec43b2202e7d45fb90cca82c762820d1f6ab1a04af4a914136ea7cb3 |
| LCA_Worksites_Record_Layout_FY2026_Q3.pdf | fe3635f43946d04a2f402b8040a9c946920436c9371ebbd37130a9209a6410f3 |
| census_geocoder_worksites.csv | f6e4b8dd236805c379fcdf0e63b04aab49171b91fabf6148786bb10f2d10f39e |
| tl_2020_13_county20.zip | e73f04b4b56abc2fe8b780994725524000c725ae486a0a7befb7fa087232aaee |

## Excel Sheet Structure

Every workbook has **exactly one sheet**, holding the data with a single header row (no
banner rows, no legend or summary sheets). Sheet names vary and are sometimes wrong
(`LCA_FY2021_Q1` for the FY2020 Q1 file; `LCA_Disclosure_Data_FY2022_Q4` for all four
FY2022 quarters; `LCA_Disclsosure_Data_FY2023_Q2`, DOL's typo; bare `Q1`…`Q4` for
FY2024); read sheet 0 by position, never by name.

| File(s) | Sheet | Notes |
|---------|-------|-------|
| `LCA_Disclosure_Data_FY2020_Q1..Q4.xlsx` | `LCA_FY2021_Q1`, `LCA_FY2021_Q2`, `LCA_FY2021_Q3`, `LCA_FY2020Q4` | 112,017 / 157,173 / 190,749 / 117,395 rows × 96 |
| `LCA_Disclosure_Data_FY2021_Q1..Q4.xlsx` | `LCA_FY2021_Q1`, `LCA_FY2021_Q2`, `LCA_FY2021_Q3`, `LCA_FY2021Q4` | 80,622 / 213,481 / 405,626 / 126,576 rows × 96 (Q2, Q3 cumulative) |
| `LCA_Disclosure_Data_FY2022_Q1..Q4.xlsx` | `LCA_Disclosure_Data_FY2022_Q4` (all four) | 120,306 / 151,603 / 235,530 / 118,645 rows × 96 |
| `LCA_Disclosure_Data_FY2023_Q1..Q4.xlsx` | `LCA_Disclosure_Data_FY2023_Q1`, `LCA_Disclsosure_Data_FY2023_Q2`, `…_Q3`, `…_Q4` | 98,735 / 231,544 / 186,389 / 127,939 rows × 96 (Q2 cumulative) |
| `LCA_Disclosure_Data_FY2024_Q1..Q4.xlsx` | `Q1`, `Q2`, `Q3`, `Q4` | 99,692 / 123,978 / 216,470 / 120,897 rows × 97 |
| `LCA_Disclosure_Data_FY2025_Q1..Q4.xlsx` | `LCA_Disclosure_Data_FY2025_Q1` … `_Q4` | 107,414 / 132,133 / 238,425 / 118,580 rows × 97 (Q1) / 98 (Q2–Q4) |
| `LCA_Disclosure_Data_FY2026_Q3.xlsx` | `LCA_Disclosure_Data_FY2026_Q3` | 437,496 rows × 98 (year to date) |
| `LCA_FY2020_Worksites.xlsx` … `LCA_Worksites_FY_2026_Q3.xlsx` | `LCA_FY2020Q4_Worksites`, `LCA_Worksite_FY2021Q4`, `LCA_Worksites_FY2022_Q4`, `…FY2023_Q4`, `…FY2024_Q4`, `…FY2025_Q4`, `LCA_Worksites_FY2026_Q3` | 685,327 / 785,881 / 936,558 / 803,849 / 841,561 / 897,289 / 444,064 rows × 22 |

**Trailing empty rows.** Nine disclosure workbooks declare far more rows than they hold:

| File | `<dimension>` rows | Data rows | First empty row |
|---|---|---|---|
| `LCA_Disclosure_Data_FY2023_Q2.xlsx` | 1,038,113 | 231,544 | 231,545 |
| `LCA_Disclosure_Data_FY2023_Q3.xlsx` | 691,391 | 186,389 | 186,390 |
| `LCA_Disclosure_Data_FY2023_Q4.xlsx` | 632,941 | 127,939 | 127,940 |
| `LCA_Disclosure_Data_FY2024_Q3.xlsx` | 694,404 | 216,470 | 216,471 |
| `LCA_Disclosure_Data_FY2024_Q4.xlsx` | 598,831 | 120,897 | 120,898 |
| `LCA_Disclosure_Data_FY2025_Q1.xlsx` | 1,042,871 | 107,414 | 107,415 |
| `LCA_Disclosure_Data_FY2025_Q3.xlsx` | 683,534 | 238,425 | 238,426 |
| `LCA_Disclosure_Data_FY2025_Q4.xlsx` | 563,689 | 118,580 | 118,581 |
| `LCA_Disclosure_Data_FY2026_Q3.xlsx` | 1,032,735 | 437,496 | 437,497 |

Verified by reading every row with DuckDB's `read_xlsx(..., stop_at_empty=false)`:
in each file the last row with any non-null cell is row *data rows* and every later
`<row>` element is empty (styled cells, no values). Three files therefore sit within
6–16k rows of Excel's 1,048,576 limit **only because of empty formatting rows**; the
data ends 600k–930k rows earlier, and the real row counts equal DOL's own quarterly
"applications processed" figures (Cross-check below). A reader that materializes the
declared range (openpyxl `ws.max_row`, `iter_rows()` without a stop, fastexcel's
`total_height`) yields 0.4–0.9 M all-NULL rows per file; drop all-null rows or stop at
the first empty row. The seven worksites workbooks and the other 16 disclosure workbooks
declare exactly their data rows.

No sheets need concatenating within a file. Across files, each fiscal year's quarter
workbooks are unioned and deduplicated (below); the worksites file joins to the year on
`CASE_NUMBER`.

## Summary

The disclosure file is **one row per Labor Condition Application** (Form ETA-9035/9035E):
the employer, the job (title, SOC, full/part time, employment dates), the number of
**worker positions** the LCA covers (`TOTAL_WORKER_POSITIONS`, split by the petition
basis — new employment, continued employment, change of employer, amendment, …), the
offered wage and the prevailing wage with its OES level for the first worksite, the
first worksite's address/city/county/state/ZIP, the number of worksites, the employer's
H-1B-dependent and willful-violator attestations, and OFLC's determination
(`CASE_STATUS`: Certified, Certified - Withdrawn, Withdrawn, Denied, dated
`DECISION_DATE`). About 560,000 applications a year are processed nationally, 94–97% of them
certified, for roughly 0.8–1.0 million positions.

**An LCA is not a visa.** OFLC certifies that the employer's wage and working-condition
attestations for the stated positions and worksite are acceptable; the employer then
files an I-129 petition with USCIS, which is subject to the H-1B cap lottery, and the
worker is admitted (or changes status) separately. Certified positions therefore
**overstate** H-1B employment: one worker's job change or extension generates a new LCA,
employers file for more positions than they petition, and cap-subject petitions can
lose the lottery. The Q3 (April–June) bulge every year is the cap-season filing wave.
The platform's metric is **positions certified on LCAs whose first worksite is in
Georgia**, DOL's own "positions certified by state of employment" statistic — verified
against the published figure for every fiscal year (Cross-check section). Georgia is the
ninth or tenth state: **26,301 positions certified in FY2025** (2.9% of 910,968
nationally), on 20,797 applications with status `Certified`; 72% of the positions are in
computer and mathematical occupations (SOC 15-xxxx) and 60% of those with a known
county have a Fulton County first worksite.

The `LCA_Worksites` files enumerate **every** worksite of an application (the first
worksite included — rows per case equal `TOTAL_WORKSITE_LOCATIONS`), each with its own
wage, prevailing wage and county. They are the only place a *secondary* Georgia worksite
of an application filed for another state is visible (about 3,400 such cases a year),
but their per-worksite `WORKSITE_WORKERS` is not additive to positions (a Georgia
row-sum of 39,058 workers against 26,301 certified positions in FY2025) and the FY2026
Q3 worksites extract is incomplete (Worksites section). They are an optional input.

## Measure-Family Assessment

- **Families found**: 1 (plus the wage offer, split off on 2026-09-25 - below)
- **Verdict**: SINGLE TOPIC (`h1b_lca_positions`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | An OFLC labor-condition determination on an LCA: the certified job slots (positions) | `TOTAL_WORKER_POSITIONS` (key, summed over certified determinations; also summed over all determinations as the requested count), the count of applications (rows, same event), `NEW_EMPLOYMENT` / `CONTINUED_EMPLOYMENT` / `CHANGE_PREVIOUS_EMPLOYMENT` / `NEW_CONCURRENT_EMPLOYMENT` / `CHANGE_EMPLOYER` / `AMENDED_PETITION` (a partition of the same positions by petition basis — same event, subset hierarchy), `WAGE_RATE_OF_PAY_FROM` and `PREVAILING_WAGE` (same-event statistics: the wage offered and the prevailing wage for the certified positions, `WAGE_UNIT_OF_PAY = 'Year'` only), `WORKSITE_WORKERS` (positions at the first worksite — a subset of the same positions) | `num_positions_certified` | `h1b_lca_positions` (this topic) |

Every metric column is a count of, or a statistic over, the same certified job slots;
there is no second event noun. `num_positions_requested` is the denominator of
`share_certified` (§2a component), `num_applications` counts the same determinations,
the petition-basis columns are a subset hierarchy of the positions. The wages were
first classified here as same-event statistics; on 2026-09-25 §2a was applied strictly
and the offered wage became its own topic, `h1b_wage_offers` (median annual offer over
certified positions, `WAGE_UNIT_OF_PAY = 'Year'`, §4b floor at the prevailing wage and
$15,080; doc-only bronze dir `../h1b_wage_offers/`): a wage is a price, not a count of
job slots - the key-metric choice is arbitrary, the summary needs "and", it covers only
annual-wage certified LCAs and a median is not additive, and no serving surface could
chart it inside this table. The prevailing wage is not served. **Requested versus certified**: an LCA is certified whole or not
at all (there is no partial certification, unlike H-2A), so the requested and certified
position counts differ only by the denied and withdrawn applications; `share_certified`
is ~97–98% and the interesting split is the status, not the count. **Applications versus
positions**: `TOTAL_WORKER_POSITIONS` is 1 on 96–97% of Georgia certified applications
(mean 1.2–1.5), so the two counts move together; positions is the key metric because it
is what DOL publishes by state and what "how many H-1B jobs" means to a user. The
worksites file's `WORKSITE_WORKERS` is the same slots placed per site and is not a
separate family; it is not additive and is not proposed as a metric.

## Cross-check against DOL's selected statistics

DOL's `LCA_Selected_Statistics_*.pdf` tabulate applications processed (certified /
denied / withdrawn), positions requested and certified, and "Review of Positions
Certified — Top 10 States of Employment". **Every published figure is reproduced from
the bronze by one rule**, applied to each fiscal year's quarter files unioned and
deduplicated by `CASE_NUMBER` (latest `DECISION_DATE` wins):

- **certified** = `CASE_STATUS = 'Certified'`, **plus** `'Certified - Withdrawn'` rows
  whose `ORIGINAL_CERT_DATE` falls inside the fiscal year (certified this year, withdrawn
  this year — DOL counts the certification);
- **withdrawn** = `'Withdrawn'`, plus the other `'Certified - Withdrawn'` rows (certified
  in an earlier year, withdrawn this year — the certification was counted then);
- **denied** = `'Denied'`;
- **positions requested** = Σ `TOTAL_WORKER_POSITIONS` over all rows **except** those
  earlier-year certified withdrawals; **positions certified** = Σ over the certified set.

| Fiscal year | Applications (dedup) | PDF processed | Certified apps (rule) | PDF | Positions certified (rule) | PDF | Positions requested (rule) | PDF | **Georgia positions certified (rule)** | **PDF Georgia** |
|---|---|---|---|---|---|---|---|---|---|---|
| FY2020 | 577,334 | 577,334 | 558,626 | 558,626 | 857,386 | 857,386 | 875,553 | 875,553 | **24,849** | **24,849** (2.9%, 10th) |
| FY2021 | 528,902 | 528,902 | 507,235 | 507,235 | 1,027,735 | 1,027,735 | 1,045,621 | 1,045,621 | **26,770** | **26,770** (2.6%, 10th) |
| FY2022 | 626,084 | 626,084 | 590,326 | 590,326 | 1,041,124 | 1,041,124 | 1,060,690 | 1,060,690 | **31,395** | **31,395** (3.0%, 9th) |
| FY2023 | 543,580 | 543,573 | 508,103 | 508,096 | 925,194 | 925,187 | 942,020 | 942,013 | **25,259** | **25,259** (2.7%, 9th) |
| FY2024 | 561,037 | 561,037 | 524,612 | 524,612 | 790,845 | 790,845 | 808,091 | 808,091 | **25,706** | **25,706** (3.3%, 9th) |
| FY2025 | 594,821 | 594,819 | 561,507 | 561,505 | 910,970 | 910,968 | 934,673 | 934,671 | **26,301** | **26,301** (2.9%, 9th) |
| FY2026 Q3 (Oct–Jun) | 437,496 | 437,496 | 409,668 | 409,668 | 830,710 | 830,710 | 844,209 | 844,209 | **17,316** | not listed — Georgia is outside the top 10; the 10th state (Utah) has 17,628 |

**The FY2025 Georgia figure (26,301) matches exactly, as does every other year.** The
+7 (FY2023) and +2 (FY2025) national residuals are re-determined cases that the
cumulative FY2023 Q2 file and the FY2025 slices carry twice; DOL's own dedup keeps a
row this analysis discards. Denied and withdrawn application counts match every year
(FY2025: 3,921 denied, 29,393 withdrawn = 9,511 `Withdrawn` + 19,882 earlier-certified
`Certified - Withdrawn`). The simpler definitions do **not** match: `Certified` alone
gives Georgia 25,262 in FY2025, `Certified` + all `Certified - Withdrawn` gives 26,963.
The PDF's period is "Data as of September 30, 2025" (June 30, 2026 for FY2026 Q3).

## Quarterly-file structure (the union-and-deduplicate rule)

The performance page says each data set is "cumulative for the fiscal year, containing
unique records identified by the applicable OFLC case number based on the most recent
date a case determination decision was issued". For LCA that is true of the FY2026 Q3
year-to-date file and of three finished-year files, and false of the other 21, which
are quarterly slices. Measured on `DECISION_DATE` and `CASE_NUMBER`:

| Fiscal year | Q1 | Q2 | Q3 | Q4 | Cases appearing in two files (all `Certified` → `Certified - Withdrawn`) | Union rows → distinct cases |
|---|---|---|---|---|---|---|
| FY2020 | slice Oct–Dec | slice Jan–Mar | slice Apr–Jun | slice Jul–Sep | 0 | 577,334 → 577,334 |
| FY2021 | slice Oct–Dec | **cumulative Oct–Mar** (contains all 80,622 Q1 cases) | **cumulative Oct–Jun** (contains all 213,481 Q2 cases) | slice Jul–Sep | 5,886 (Q1∩Q4 402, Q2∩Q4 1,123, Q3∩Q4 3,300) | 826,305 → 528,902 |
| FY2022 | slice | slice | slice | slice | 0 | 626,084 → 626,084 |
| FY2023 | slice | **cumulative Oct–Mar** (contains all 98,735 Q1 cases) | slice Apr–Jun | slice Jul–Sep | 3,026 (Q1∩Q3 403, Q1∩Q4 427, Q2∩Q3 1,270, Q2∩Q4 1,022) | 644,607 → 543,580 |
| FY2024 | slice | slice | slice | slice | 0 | 561,037 → 561,037 |
| FY2025 | slice | slice | slice | slice | 1,731 (Q1∩Q2 682, Q1∩Q3 454, Q1∩Q4 595) | 596,552 → 594,821 |
| FY2026 | — | — | **cumulative Oct–Jun** (year to date) | — | — | 437,496 → 437,496 |

Three publishing behaviours coexist: clean slices with re-determined cases removed from
the earlier quarter (FY2020, FY2022, FY2024), slices that keep both determinations
(FY2025), and cumulative Q2/Q3 files (FY2021, FY2023). One rule handles all of them:
**per fiscal year, union every quarter file, then keep one row per `CASE_NUMBER` — the
row with the latest `DECISION_DATE` (ties: the later quarter file).** Within a file every
`CASE_NUMBER` is unique and no row is duplicated. The result equals DOL's published
application counts (table above). Never stack the quarter files without this dedup:
FY2021 would count 826,305 applications instead of 528,902.

**Across fiscal years** 8,588–13,219 cases recur in the next year's files (FY2020→FY2021
9,030; FY2021→FY2022 13,219; FY2022→FY2023 12,070; FY2023→FY2024 8,588; FY2024→FY2025
9,068; FY2025→FY2026 8,678): certified in one year, withdrawn in the next. The fiscal
year of each determination is what is published, so there is no cross-year dedup — the
withdrawal is counted in the later year (as a withdrawn application, with its positions
excluded from that year's requested count, per the DOL rule above).

**The year-to-date hazard.** `LCA_Disclosure_Data_FY2026_Q3.xlsx` (437,496 rows) is the
whole of FY2026 so far. When DOL closes the year it will list four FY2026 files, one of
them (`…_Q3.xlsx`) under the **same basename** at a different URL with different
content; the downloader warns when a bronze file is listed at a new URL and never
deletes. On that release: `--force` the FY2026 files, retire the year-to-date file
deliberately, and regenerate this document.

## Eras

Eras follow the skill's rule (identical column-name sets), which the per-quarter
spelling flips make numerous: nine exact-name eras over 25 files, on top of two real
additions. They are presented as **five substantive eras** with the spelling variants
tabulated once. The 98-column current layout is described in full (Era 5); earlier eras
list their differences. `FY2020_Q1` and `FY2025_Q4` are profiled in full;
intermediate eras give what changed plus per-file totals.

| Files | `H-1B_DEPENDENT` spelled | `EMPLOYER_POC_ADDRESS` spelled | Columns | Substantive era |
|---|---|---|---|---|
| FY2020 Q1–Q4 | `H-1B_DEPENDENT` | `EMPLOYER_POC_ADDRESS1` / `2` | 96 | 1 |
| FY2021 Q1 | `H1B_DEPENDENT` | `EMPLOYER_POC_ADDRESS_1` / `_2` | 96 | 2 |
| FY2021 Q2 | `H-1B_DEPENDENT` | `…ADDRESS1` / `2` | 96 | 2 |
| FY2021 Q3 | `H1B_DEPENDENT` | `…ADDRESS_1` / `_2` | 96 | 2 |
| FY2021 Q4 | `H-1B_DEPENDENT` | `…ADDRESS1` / `2` | 96 | 2 |
| FY2022 Q1 – FY2023 Q4 (8 files) | `H_1B_DEPENDENT` | `…ADDRESS1` / `2` | 96 | 3 |
| FY2024 Q1–Q4 | `H_1B_DEPENDENT` | `…ADDRESS1` / `2` | 97 (+ `EMPLOYER_FEIN`) | 4 |
| FY2025 Q1 | `H-1B_DEPENDENT` | `…ADDRESS1` / `2` | 97 | 5 |
| FY2025 Q2 – FY2026 Q3 (4 files) | `H_1B_DEPENDENT` | `…ADDRESS1` / `2` | 98 (+ `LAWFIRM_BUSINESS_FEIN`) | 5 |

Column order is stable: `EMPLOYER_FEIN` is inserted after `EMPLOYER_PHONE_EXT` and
`LAWFIRM_BUSINESS_FEIN` after `LAWFIRM_NAME_BUSINESS_NAME`; nothing is ever removed.
The record-layout PDFs list 96 / 96 / 96 / 96 / 97 / 98 / 98 fields for FY2020–FY2026
and spell the dependent flag `H-1B_DEPENDENT` throughout.

### Disclosure file — per-file summary

| File | Sheet | `<dimension>` rows | Data rows | Unique `CASE_NUMBER` | `DECISION_DATE` min → max | GA rows | GA Σ positions (Certified + Certified-Withdrawn) | GA `WORKSITE_COUNTY` NULL |
|---|---|---|---|---|---|---|---|---|
| `LCA_Disclosure_Data_FY2020_Q1.xlsx` | `LCA_FY2021_Q1` | 112,017 | 112,017 | 112,017 | 2019-10-01 → 2019-12-31 | 3,949 | 4,662 | 0 |
| `LCA_Disclosure_Data_FY2020_Q2.xlsx` | `LCA_FY2021_Q2` | 157,173 | 157,173 | 157,173 | 2020-01-01 → 2020-03-31 | 5,225 | 6,760 | 1 |
| `LCA_Disclosure_Data_FY2020_Q3.xlsx` | `LCA_FY2021_Q3` | 190,749 | 190,749 | 190,749 | 2020-04-01 → 2020-06-30 | 6,440 | 9,134 | 0 |
| `LCA_Disclosure_Data_FY2020_Q4.xlsx` | `LCA_FY2020Q4` | 117,395 | 117,395 | 117,395 | 2020-07-01 → 2020-09-30 | 4,000 | 4,435 | 0 |
| `LCA_Disclosure_Data_FY2021_Q1.xlsx` | `LCA_FY2021_Q1` | 80,622 | 80,622 | 80,622 | 2020-10-01 → 2020-12-31 | 2,730 | 3,735 | 0 |
| `LCA_Disclosure_Data_FY2021_Q2.xlsx` | `LCA_FY2021_Q2` | 213,481 | 213,481 | 213,481 | 2020-10-01 → 2021-03-31 | 6,958 | 10,180 | 0 |
| `LCA_Disclosure_Data_FY2021_Q3.xlsx` | `LCA_FY2021_Q3` | 405,626 | 405,626 | 405,626 | 2020-10-01 → 2021-06-30 | 13,902 | 21,161 | 0 |
| `LCA_Disclosure_Data_FY2021_Q4.xlsx` | `LCA_FY2021Q4` | 126,576 | 126,576 | 126,576 | 2021-07-01 → 2021-09-30 | 4,543 | 6,349 | 0 |
| `LCA_Disclosure_Data_FY2022_Q1.xlsx` | `LCA_Disclosure_Data_FY2022_Q4` | 120,306 | 120,306 | 120,306 | 2021-10-01 → 2021-12-31 | 4,464 | 6,298 | 0 |
| `LCA_Disclosure_Data_FY2022_Q2.xlsx` | `LCA_Disclosure_Data_FY2022_Q4` | 151,603 | 151,603 | 151,603 | 2022-01-01 → 2022-03-31 | 5,241 | 7,471 | 0 |
| `LCA_Disclosure_Data_FY2022_Q3.xlsx` | `LCA_Disclosure_Data_FY2022_Q4` | 235,530 | 235,530 | 235,530 | 2022-04-01 → 2022-06-30 | 9,380 | 13,284 | 0 |
| `LCA_Disclosure_Data_FY2022_Q4.xlsx` | `LCA_Disclosure_Data_FY2022_Q4` | 118,645 | 118,645 | 118,645 | 2022-07-01 → 2022-09-30 | 4,356 | 5,134 | 0 |
| `LCA_Disclosure_Data_FY2023_Q1.xlsx` | `LCA_Disclosure_Data_FY2023_Q1` | 98,735 | 98,735 | 98,735 | 2022-10-01 → 2022-12-31 | 3,572 | 4,127 | 0 |
| `LCA_Disclosure_Data_FY2023_Q2.xlsx` | `LCA_Disclsosure_Data_FY2023_Q2` | 1,038,113 | 231,544 | 231,544 | 2022-10-01 → 2023-03-31 | 8,051 | 10,033 | 0 |
| `LCA_Disclosure_Data_FY2023_Q3.xlsx` | `LCA_Disclosure_Data_FY2023_Q3` | 691,391 | 186,389 | 186,389 | 2023-04-01 → 2023-06-30 | 8,162 | 9,429 | 0 |
| `LCA_Disclosure_Data_FY2023_Q4.xlsx` | `LCA_Disclosure_Data_FY2023_Q4` | 632,941 | 127,939 | 127,939 | 2023-07-01 → 2023-09-30 | 5,089 | 6,622 | 0 |
| `LCA_Disclosure_Data_FY2024_Q1.xlsx` | `Q1` | 99,692 | 99,692 | 99,692 | 2023-10-02 → 2023-12-31 | 4,097 | 4,651 | 0 |
| `LCA_Disclosure_Data_FY2024_Q2.xlsx` | `Q2` | 123,978 | 123,978 | 123,978 | 2024-01-01 → 2024-03-31 | 4,597 | 6,028 | 0 |
| `LCA_Disclosure_Data_FY2024_Q3.xlsx` | `Q3` | 694,404 | 216,470 | 216,470 | 2024-04-01 → 2024-06-30 | 9,156 | 10,603 | 0 |
| `LCA_Disclosure_Data_FY2024_Q4.xlsx` | `Q4` | 598,831 | 120,897 | 120,897 | 2024-07-01 → 2024-09-30 | 4,796 | 5,223 | 0 |
| `LCA_Disclosure_Data_FY2025_Q1.xlsx` | `LCA_Disclosure_Data_FY2025_Q1` | 1,042,871 | 107,414 | 107,414 | 2024-10-01 → 2024-12-31 | 4,206 | 5,527 | 0 |
| `LCA_Disclosure_Data_FY2025_Q2.xlsx` | `LCA_Disclosure_Data_FY2025_Q2` | 132,133 | 132,133 | 132,133 | 2025-01-01 → 2025-03-31 | 4,736 | 6,298 | 0 |
| `LCA_Disclosure_Data_FY2025_Q3.xlsx` | `LCA_Disclosure_Data_FY2025_Q3` | 683,534 | 238,425 | 238,425 | 2025-04-01 → 2025-06-30 | 9,027 | 10,095 | 0 |
| `LCA_Disclosure_Data_FY2025_Q4.xlsx` | `LCA_Disclosure_Data_FY2025_Q4` | 563,689 | 118,580 | 118,580 | 2025-07-01 → 2025-09-30 | 4,341 | 5,696 | 3,673 |
| `LCA_Disclosure_Data_FY2026_Q3.xlsx` | `LCA_Disclosure_Data_FY2026_Q3` | 1,032,735 | 437,496 | 437,496 | 2025-10-01 → 2026-06-30 | 15,406 | 17,894 | 0 |

Georgia positions in this table are the raw file's `Certified` + `Certified - Withdrawn`
rows (not the DOL rule, which needs the year); the FY2021 Q2/Q3 and FY2023 Q2 rows are
cumulative and must not be added to their Q1. `CASE_NUMBER` is unique within every file.

`CASE_STATUS` counts per file (all four values appear in every file; there is no
"Partial Certification" and no "(Expired)" variant in the LCA program):

| File | Certified | Certified - Withdrawn | Withdrawn | Denied | Σ `TOTAL_WORKER_POSITIONS` (all rows) |
|---|---|---|---|---|---|
| FY2020 Q1 | 104,216 | 5,261 | 1,812 | 728 | 163,530 |
| FY2020 Q2 | 150,011 | 2,884 | 3,092 | 1,186 | 276,593 |
| FY2020 Q3 | 181,172 | 4,331 | 3,649 | 1,597 | 278,705 |
| FY2020 Q4 | 110,222 | 4,262 | 2,439 | 472 | 160,657 |
| FY2021 Q1 | 75,064 | 3,333 | 1,723 | 502 | 204,787 |
| FY2021 Q2 | 199,971 | 8,055 | 4,280 | 1,175 | 517,722 |
| FY2021 Q3 | 381,037 | 14,812 | 7,602 | 2,175 | 857,243 |
| FY2021 Q4 | 116,297 | 7,419 | 2,343 | 517 | 214,261 |
| FY2022 Q1 | 109,771 | 8,017 | 2,068 | 450 | 220,758 |
| FY2022 Q2 | 140,408 | 7,613 | 2,814 | 768 | 305,548 |
| FY2022 Q3 | 220,832 | 8,917 | 4,349 | 1,432 | 379,577 |
| FY2022 Q4 | 105,210 | 10,789 | 2,200 | 446 | 179,309 |
| FY2023 Q1 | 88,021 | 8,475 | 1,847 | 392 | 182,434 |
| FY2023 Q2 | 210,262 | 16,232 | 4,120 | 930 | 496,525 |
| FY2023 Q3 | 174,127 | 7,868 | 3,243 | 1,151 | 276,130 |
| FY2023 Q4 | 115,849 | 9,382 | 2,165 | 543 | 196,678 |
| FY2024 Q1 | 87,417 | 9,724 | 1,652 | 899 | 156,896 |
| FY2024 Q2 | 114,141 | 6,620 | 2,160 | 1,057 | 218,738 |
| FY2024 Q3 | 203,176 | 7,895 | 3,439 | 1,960 | 303,665 |
| FY2024 Q4 | 110,162 | 8,313 | 1,880 | 542 | 152,170 |
| FY2025 Q1 | 98,749 | 6,610 | 1,614 | 441 | 176,463 |
| FY2025 Q2 | 122,547 | 6,781 | 2,008 | 797 | 242,466 |
| FY2025 Q3 | 224,127 | 8,611 | 4,045 | 1,642 | 360,939 |
| FY2025 Q4 | 106,613 | 9,082 | 1,844 | 1,041 | 182,988 |
| FY2026 Q3 | 401,412 | 26,303 | 7,224 | 2,557 | 863,076 |

### Era 1: FY2020 Q1–Q4 (96 columns)

The FLAG-era base layout, with the **pre-FY2021 vocabularies**: Y/N flags
(`AGENT_REPRESENTING_EMPLOYER`, `SECONDARY_ENTITY`, `H-1B_DEPENDENT`,
`WILLFUL_VIOLATOR`, `SUPPORT_H1B`, `AGREE_TO_LC_STATEMENT`, `APPENDIX_A_ATTACHED` are
`Y` / `N` / `N/A`, later `Yes` / `No` / `N/A`), `STATUTORY_BASIS` as `WAGE` / `BOTH` /
`DEGREE`, `PW_OTHER_SOURCE` with the extra values `OES` (10,915 in Q1), `SURVEY` and
`PWD`, `PW_WAGE_LEVEL` with a stray `V` (21 rows, Q1 only), `SUPPORT_H1B` with a stray
`NA`, and `PW_OES_YEAR` as a bare year (`2019`, `2020`) on 10% of rows alongside the
`7/1/2019 - 6/30/2020` range form. SOC codes are the **2010 SOC** (`15-1132.00` Software
Developers, Applications; `15-1121.00` Computer Systems Analysts), some without the
`.00` suffix (`15-1132` 4,728 rows). Q1 has 13,331 rows (Q2: 2) with NULL
`WORKSITE_WORKERS`, `TOTAL_WORKSITE_LOCATIONS` and `APPENDIX_A_ATTACHED` (the earliest
FLAG cases); from Q3 these are populated. NULL `WORKSITE_COUNTY` is rare before the
FY2025 Q4 blackout: 5 / 74 / 21 / 2 rows nationally in FY2020 Q1–Q4 (one Georgia row,
Q2) and 0–9 per file from FY2021 through FY2025 Q3.

<!-- LCA_Disclosure_Data_FY2020_Q1.xlsx: 112,017 rows x 96 cols -->
#### Sample Data (LCA_Disclosure_Data_FY2020_Q1.xlsx, 5 rows, analytically relevant columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | I-200-19270-946939 | I-200-19282-079363 | I-200-19330-167272 | I-200-19304-118633 | I-200-19353-208648 |
| CASE_STATUS | Certified | Certified | Certified | Certified | Certified |
| RECEIVED_DATE | 2019-09-27 | 2019-10-09 | 2019-11-26 | 2019-10-31 | 2019-12-19 |
| DECISION_DATE | 2019-10-03 | 2019-10-17 | 2019-12-04 | 2019-11-07 | 2019-12-27 |
| ORIGINAL_CERT_DATE |  |  |  |  |  |
| VISA_CLASS | H-1B | H-1B | H-1B | H-1B | H-1B |
| JOB_TITLE | MANAGER JC50 | HR Specialist | Software Engineer | Computer Systems Analyst 3 | ACCOUNTING MANAGER |
| SOC_CODE | 15-1121 | 13-1071.00 | 15-1132.00 | 15-1121.00 | 13-2011.01 |
| SOC_TITLE | COMPUTER SYSTEMS ANALYST | Human Resources Specialists | Software Developers, Applications | Computer Systems Analysts | Accountants |
| FULL_TIME_POSITION | Y | Y | Y | Y | Y |
| BEGIN_DATE | 2019-10-05 | 2019-10-10 | 2020-05-25 | 2019-11-06 | 2019-12-30 |
| END_DATE | 2022-10-05 | 2022-10-09 | 2023-05-24 | 2022-11-05 | 2022-12-29 |
| TOTAL_WORKER_POSITIONS | 1 | 1 | 1 | 1 | 1 |
| NEW_EMPLOYMENT | 0 | 0 | 0 | 1 | 0 |
| CONTINUED_EMPLOYMENT | 1 | 1 | 1 | 0 | 0 |
| CHANGE_PREVIOUS_EMPLOYMENT | 0 | 0 | 0 | 0 | 0 |
| NEW_CONCURRENT_EMPLOYMENT | 0 | 0 | 0 | 0 | 0 |
| CHANGE_EMPLOYER | 0 | 0 | 0 | 0 | 1 |
| AMENDED_PETITION | 0 | 0 | 0 | 0 | 0 |
| EMPLOYER_STATE | TX | NJ | WA | IL | CA |
| EMPLOYER_COUNTRY | UNITED STATES OF AMERICA | UNITED STATES OF AMERICA | UNITED STATES OF AMERICA | UNITED STATES OF AMERICA | UNITED STATES OF AMERICA |
| NAICS_CODE | 541512 | 541511 | 51121 | 5416 | 812910 |
| AGENT_REPRESENTING_EMPLOYER | N | N | N | N | Y |
| WORKSITE_WORKERS |  | 1 | 1 | 1 | 1 |
| SECONDARY_ENTITY | Y | N | N | Y | N |
| WORKSITE_CITY | San Antonio | North Brunswick | Redmond | Bentonville | LOS ANGELES |
| WORKSITE_COUNTY | Bexar | MIDDLESEX | KING | BENTON | LOS ANGELES |
| WORKSITE_STATE | TX | NJ | WA | AR | CA |
| WORKSITE_POSTAL_CODE | 87832 | 08902 | 98052 | 72712 | 90034 |
| WAGE_RATE_OF_PAY_FROM | 97531 | 62587 | 170607 | 77500 | 75000 |
| WAGE_RATE_OF_PAY_TO |  | 64000 |  | 146800 |  |
| WAGE_UNIT_OF_PAY | Year | Year | Year | Year | Year |
| PREVAILING_WAGE | 97531 | 62587 | 133598 | 72925 | 67101 |
| PW_UNIT_OF_PAY | Year | Year | Year | Year | Year |
| PW_WAGE_LEVEL | III | II | III | III | II |
| PW_OES_YEAR | 2020 | 7/1/2019 - 6/30/2020 | 7/1/2019 - 6/30/2020 | 7/1/2019 - 6/30/2020 | 7/1/2019 - 6/30/2020 |
| PW_OTHER_SOURCE | OES |  |  |  |  |
| TOTAL_WORKSITE_LOCATIONS |  | 1 | 1 | 1 | 1 |
| H-1B_DEPENDENT | Y | Y | N | N | N |
| WILLFUL_VIOLATOR | N | N | N | N | N |
| SUPPORT_H1B | Y | Y | N/A | N/A | N/A |
| STATUTORY_BASIS | WAGE | WAGE |  |  |  |
| PUBLIC_DISCLOSURE | Disclose Business | Disclose Business | Disclose Business | Disclose Business | Disclose Business |

#### Statistics (LCA_Disclosure_Data_FY2020_Q1.xlsx, metric and date columns)

| statistic | `TOTAL_WORKER_POSITIONS` | `WORKSITE_WORKERS` | `WAGE_RATE_OF_PAY_FROM` | `WAGE_RATE_OF_PAY_TO` | `PREVAILING_WAGE` | `TOTAL_WORKSITE_LOCATIONS` |
|---|---|---|---|---|---|---|
| count | 112,017 | 98,686 | 112,017 | 36,708 | 110,057 | 98,686 |
| min | 1 | 1 | 7 | 8 | 7 | 1 |
| median | 1 | 1 | 97,762 | 115,000 | 91,957 | 1 |
| mean | 1.46 | 1.47 | 103,822.95 | 122,456.23 | 91,752.56 | 1.15 |
| max | 275 | 275 | 11,300,000 | 13,081,154 | 760,202 | 10 |
| sum | 163,530 | 145,306 | 11,629,935,769 | 4,495,123,226 | 10,098,011,542 | 113,365 |
| non_numeric | 0 | 0 | 0 | 0 | 0 | 0 |

| date column | min | max | unparsed |
|---|---|---|---|
| `RECEIVED_DATE` | 2016-04-27 | 2019-12-31 | 0 |
| `DECISION_DATE` | 2019-10-01 | 2019-12-31 | 0 |
| `ORIGINAL_CERT_DATE` | 2016-06-09 | 2019-12-31 | 0 |
| `BEGIN_DATE` | 2016-09-30 | 2020-06-21 | 0 |
| `END_DATE` | 2017-10-05 | 2023-06-20 | 0 |

`RECEIVED_DATE`, `ORIGINAL_CERT_DATE` and `BEGIN_DATE` reach back to 2016: long-pending
and amended cases. `WAGE_RATE_OF_PAY_FROM` max 11,300,000 and `WAGE_RATE_OF_PAY_TO` max
13,081,154 are employer typos (annual figures with extra digits), not real wages (ETL
consideration 14).

#### Null Counts (LCA_Disclosure_Data_FY2020_Q1.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| `CASE_NUMBER` | 0 | 0.0% |
| `CASE_STATUS` | 0 | 0.0% |
| `RECEIVED_DATE` | 0 | 0.0% |
| `DECISION_DATE` | 0 | 0.0% |
| `ORIGINAL_CERT_DATE` | 106,756 | 95.3% |
| `VISA_CLASS` | 0 | 0.0% |
| `JOB_TITLE` | 1 | 0.0% |
| `SOC_CODE` | 0 | 0.0% |
| `SOC_TITLE` | 0 | 0.0% |
| `FULL_TIME_POSITION` | 0 | 0.0% |
| `BEGIN_DATE` | 0 | 0.0% |
| `END_DATE` | 0 | 0.0% |
| `TOTAL_WORKER_POSITIONS` | 0 | 0.0% |
| `NEW_EMPLOYMENT` | 0 | 0.0% |
| `CONTINUED_EMPLOYMENT` | 0 | 0.0% |
| `CHANGE_PREVIOUS_EMPLOYMENT` | 0 | 0.0% |
| `NEW_CONCURRENT_EMPLOYMENT` | 0 | 0.0% |
| `CHANGE_EMPLOYER` | 0 | 0.0% |
| `AMENDED_PETITION` | 0 | 0.0% |
| `EMPLOYER_NAME` | 0 | 0.0% |
| `EMPLOYER_STATE` | 0 | 0.0% |
| `EMPLOYER_COUNTRY` | 0 | 0.0% |
| `NAICS_CODE` | 0 | 0.0% |
| `AGENT_REPRESENTING_EMPLOYER` | 0 | 0.0% |
| `WORKSITE_WORKERS` | 13,331 | 11.9% |
| `SECONDARY_ENTITY` | 1,961 | 1.8% |
| `SECONDARY_ENTITY_BUSINESS_NAME` | 65,089 | 58.1% |
| `WORKSITE_ADDRESS1` | 0 | 0.0% |
| `WORKSITE_CITY` | 0 | 0.0% |
| `WORKSITE_COUNTY` | 5 | 0.0% |
| `WORKSITE_STATE` | 0 | 0.0% |
| `WORKSITE_POSTAL_CODE` | 0 | 0.0% |
| `WAGE_RATE_OF_PAY_FROM` | 0 | 0.0% |
| `WAGE_RATE_OF_PAY_TO` | 75,309 | 67.2% |
| `WAGE_UNIT_OF_PAY` | 0 | 0.0% |
| `PREVAILING_WAGE` | 1,960 | 1.7% |
| `PW_UNIT_OF_PAY` | 1,960 | 1.7% |
| `PW_TRACKING_NUMBER` | 111,719 | 99.7% |
| `PW_WAGE_LEVEL` | 6,409 | 5.7% |
| `PW_OES_YEAR` | 6,409 | 5.7% |
| `PW_OTHER_SOURCE` | 96,911 | 86.5% |
| `PW_OTHER_YEAR` | 108,282 | 96.7% |
| `PW_SURVEY_PUBLISHER` | 108,509 | 96.9% |
| `PW_SURVEY_NAME` | 108,872 | 97.2% |
| `TOTAL_WORKSITE_LOCATIONS` | 13,331 | 11.9% |
| `AGREE_TO_LC_STATEMENT` | 0 | 0.0% |
| `H-1B_DEPENDENT` | 339 | 0.3% |
| `WILLFUL_VIOLATOR` | 339 | 0.3% |
| `SUPPORT_H1B` | 6,720 | 6.0% |
| `STATUTORY_BASIS` | 69,221 | 61.8% |
| `APPENDIX_A_ATTACHED` | 13,331 | 11.9% |
| `PUBLIC_DISCLOSURE` | 0 | 0.0% |
| `PREPARER_BUSINESS_NAME` | 51,164 | 45.7% |

Contact and representation columns not shown: the `EMPLOYER_POC_*`, `AGENT_ATTORNEY_*`
and `PREPARER_*` name/phone/email columns are 0–45% NULL and are not ETL inputs.

#### Categorical Columns (FY2020 Q1)

| Column | Distinct values (count) |
|---|---|
| `CASE_STATUS` | `Certified` 104,216, `Certified - Withdrawn` 5,261, `Withdrawn` 1,812, `Denied` 728 |
| `VISA_CLASS` | `H-1B` 108,338, `E-3 Australian` 3,104, `H-1B1 Chile` 299, `H-1B1 Singapore` 276 |
| `FULL_TIME_POSITION` | `Y` 110,784, `N` 1,233 |
| `H-1B_DEPENDENT` | `N` 64,859, `Y` 43,558, `N/A` 3,261, `NULL` 339 |
| `WILLFUL_VIOLATOR` | `N` 108,348, `N/A` 3,266, `NULL` 339, `Y` 64 |
| `PW_WAGE_LEVEL` | `II` 50,953, `III` 27,249, `IV` 17,040, `I` 10,115, `NULL` 6,409, `N/A` 230, `V` 21 |
| `WAGE_UNIT_OF_PAY` | `Year` 105,578, `Hour` 5,999, `Month` 191, `Week` 129, `Bi-Weekly` 120 |
| `PW_UNIT_OF_PAY` | `Year` 104,344, `Hour` 5,623, `NULL` 1,960, `Month` 42, `Bi-Weekly` 30, `Week` 18 |
| `PW_OTHER_SOURCE` | `NULL` 96,911, `OES` 10,915, `Survey` 3,142, `CBA` 636, `SURVEY` 355, `PWD` 40, `SCA` 12, `DBA` 6 |
| `SUPPORT_H1B` | `N/A` 60,458, `Y` 43,248, `NULL` 6,720, `NA` 1,272, `N` 319 |
| `STATUTORY_BASIS` | `NULL` 69,221, `WAGE` 32,851, `BOTH` 9,784, `DEGREE` 161 |
| `APPENDIX_A_ATTACHED` | `N/A` 98,534, `NULL` 13,331, `Y` 152 |
| `PUBLIC_DISCLOSURE` | `Disclose Business` 109,408, `Disclose Employment` 1,670, `Disclose Business and Employment` 909, `N/A` 30 |
| `AGREE_TO_LC_STATEMENT` | `Y` 112,017 |
| `SECONDARY_ENTITY` | `N` 63,888, `Y` 46,168, `NULL` 1,961 |
| `AGENT_REPRESENTING_EMPLOYER` | `Y` 72,760, `N` 39,257 |
| `TOTAL_WORKSITE_LOCATIONS` | `1` 88,105, `NULL` 13,331, `2` 7,869, `3` 2,043, `4` 356, `5` 137, `6` 71, `7` 43, `8` 24, `10` 23, `9` 15 |
| `NEW_EMPLOYMENT` | `0` 94,613, `1` 15,616, `4` 454, `5` 428, `2` 397, `10` 173, `50` 73, `30` 49, `3` 43, `8` 35, `20` 27, `25` 22 … (26 distinct) |
| `CONTINUED_EMPLOYMENT` | `0` 73,219, `1` 37,301, `4` 431, `2` 320, `5` 288, `3` 231, `10` 99, `15` 50, `8` 36, `20` 19, `6` 17, `12` 3 … (15 distinct) |
| `CHANGE_PREVIOUS_EMPLOYMENT` | `0` 100,793, `1` 9,893, `4` 424, `2` 308, `5` 247, `15` 154, `3` 119, `10` 41, `8` 30, `6` 7, `20` 1 |
| `NEW_CONCURRENT_EMPLOYMENT` | `0` 111,134, `1` 731, `4` 126, `5` 19, `2` 5, `3` 1, `10` 1 |
| `CHANGE_EMPLOYER` | `0` 82,679, `1` 27,823, `4` 425, `2` 334, `5` 296, `15` 160, `3` 136, `10` 98, `8` 39, `6` 14, `20` 10, `12` 1 … (14 distinct) |
| `AMENDED_PETITION` | `0` 88,487, `1` 21,135, `3` 1,006, `4` 426, `2` 395, `5` 322, `15` 154, `10` 46, `8` 30, `6` 15, `20` 1 |
| `EMPLOYER_COUNTRY` | `UNITED STATES OF AMERICA` 112,016, `CANADA` 1 |
| `WORKSITE_STATE` | `CA` 21,647, `TX` 11,598, `NY` 8,006, `WA` 6,762, `NJ` 6,379, `IL` 5,606, `NC` 4,651, `MA` 4,062, `GA` 3,949, `PA` 3,874, `MI` 3,290, `VA` 3,281 … (55 distinct) |
| `PW_OES_YEAR` | `7/1/2019 - 6/30/2020` 94,693, `NULL` 6,409, `2019` 6,235, `2020` 3,573, `2018` 1,106, `2015` 1 |

#### High-cardinality columns (FY2020 Q1)

| Column | Distinct | Top values (count) |
|---|---|---|
| `SOC_CODE` | 722 | `15-1132.00` 36,183, `15-1121.00` 12,524, `15-1133.00` 5,157, `15-1132` 4,728, `15-1199.00` 2,356, `15-1121` 2,315, `11-3021.00` 2,238, `15-1199.02` 2,174, `15-1199.01` 2,156, `15-1131.00` 1,785 |
| `SOC_TITLE` | 879 | `Software Developers, Applications` 36,400, `Computer Systems Analysts` 12,391, `Software Developers, Systems Software` 5,180, `SOFTWARE DEVELOPERS, APPLICATIONS` 4,459, `Computer Occupations, All Other` 2,374, `Computer and Information Systems Manager` 2,246, `Computer Systems Engineers/Architects` 2,176, `Software Quality Assurance Engineers and` 2,152, `Computer Programmers` 1,793, `COMPUTER SYSTEMS ANALYST` 1,777 |
| `NAICS_CODE` | 1,345 | `541511` 31,923, `541512` 15,527, `611310` 4,858, `54151` 3,532, `5416` 3,022, `541211` 2,998, `541611` 2,857, `454110` 2,507, `51121` 2,267, `541519` 1,981 |
| `JOB_TITLE` | 32,171 | `Software Engineer` 3,680, `Senior Systems Analyst JC60` 2,857, `Software Developer` 2,730, `Manager JC50` 2,464, `SOFTWARE ENGINEER` 2,010, `SOFTWARE DEVELOPER` 1,748, `Senior Software Engineer` 1,248, `SOFTWARE DEVELOPMENT ENGINEER II` 886, `System Analyst JC65` 772, `Senior Software Developer` 768 |
| `WORKSITE_COUNTY` | 1,850 | `SANTA CLARA` 7,922, `KING` 6,042, `NEW YORK` 5,588, `DALLAS` 3,556, `SAN FRANCISCO` 3,142, `COOK` 2,951, `FULTON` 2,436, `LOS ANGELES` 2,424, `SAN MATEO` 2,145, `MECKLENBURG` 1,912 |
| `WORKSITE_CITY` | 6,212 | `New York` 4,040, `San Francisco` 2,097, `Chicago` 1,845, `SEATTLE` 1,665, `Redmond` 1,619, `NEW YORK` 1,532, `Charlotte` 1,521, `Atlanta` 1,495, `Sunnyvale` 1,472, `San Jose` 1,336 |
| `WORKSITE_POSTAL_CODE` | 7,289 | `98052` 1,801, `94043` 1,407, `94105` 1,342, `94089` 1,085, `75024` 1,047, `98109` 1,003, `94025` 891, `60606` 805, `98101` 788, `95054` 782 |
| `PW_SURVEY_PUBLISHER` | 421 | `NULL` 108,509, `Willis Towers Watson` 420, `Radford Global Technology Survey` 312, `Radford` 261, `WILLIS TOWERS WATSON` 207, `RADFORD` 194, `AON` 163, `Willis Towers Watson Data Services, Inc.` 146, `TOWERS WATSON` 107, `Willis Towers Watson Data Services` 102 |

Georgia in FY2020 Q1: 3,949 rows (Certified 3,689 / 4,461 positions; Certified -
Withdrawn 196 / 201; Withdrawn 49 / 53; Denied 15 / 15), 75 distinct `WORKSITE_COUNTY`
spellings, none NULL: `FULTON` 2,433, `COBB` 380, `DEKALB` 290, `GWINNETT` 190, `Fulton` 185, `FORSYTH` 89, `FORSYTHE` 43, `MUSCOGEE` 37, `FAYETTE` 29, `RICHMOND` 29, `Cobb` 21, `CHATHAM` 19, `CLARKE` 17, `BIBB` 13, `Gwinnett` 10, `HALL` 8, `Muscogee` 8, `TIFT` 8, `Dekalb` 7, `ROCKDALE` 7, `Clarke` 6, `FULTON COUNTY` 6, `THOMAS` 6, `DOUGHERTY` 5, `BARROW` 5 …

#### Suppression Markers

None. These are administrative extracts with no suppressed cells; a missing value is
an unanswered or inapplicable form item. String columns that are numeric-with-text are
`PW_OES_YEAR` (a year in FY2020–FY2021 Q1, a `7/1/YYYY - 6/30/YYYY` range afterwards,
plus the empty string `''` — a *string*, not a NULL — on 4–10% of rows in 14 of the 25
files (FY2020 Q2–Q4 and most files from FY2023 Q2 on); the other 11 files carry a NULL
instead) and the postal codes (ZIP+4 on 0.4% of Georgia rows; leading
zeros preserved in the disclosure file, `08902`, but **dropped in the worksites files**,
`8844` — irrelevant for Georgia's 3xxxx ZIPs).

### Era 2: FY2021 Q1–Q4 (96 columns; two spellings)

Same column set as FY2020 with the dependent flag and POC address columns respelled
in Q1 and Q3 (table above). **The vocabulary switch happens between Q1 and Q2**:
FY2021 Q1 still uses `Y` / `N` (and `STATUTORY_BASIS` = `Wage` / `Both` / `Degree`,
title case), FY2021 Q2 onward uses `Yes` / `No` / `N/A` and the spelled-out
`STATUTORY_BASIS` phrases (`$60,000 or higher annual wage`, `Masters Degree or higher
in related specialty`, `Both $60,000 or higher in annual wage and Masters Degree or
higher in related specialty`). FY2021 Q1 has 2,635 NULL dependent flags (its `H1B_DEPENDENT`
has no `N/A` value). `FULL_TIME_POSITION` is `Y` / `N` in every file of every era.
Q2 and Q3 are cumulative (80,622 → 213,481 → 405,626 rows); Q4 is a slice. FY2021
totals after dedup: 528,902 applications, Georgia 18,349 rows / 26,770 positions
certified (DOL rule).

### Era 3: FY2022 Q1 – FY2023 Q4 (96 columns, `H_1B_DEPENDENT`)

Column set unchanged; the dependent flag settles on `H_1B_DEPENDENT`. The **SOC
vocabulary changes from the 2010 to the 2018 SOC during FY2022**: `15-1132.00`
(Software Developers, Applications) and `15-1252.00` (Software Developers) coexist in
the FY2022 files (Georgia: 8,121 vs 1,498 certified applications); from FY2023 only the
2018 codes appear (`15-1252.00`, `15-1299.08` Computer Systems Engineers/Architects,
`15-1299.09` Information Technology Project Managers, `15-1253.00` Software Quality
Assurance Analysts and Testers, `15-1211.00` Computer Systems Analysts). `PW_OES_YEAR`
switches from NULL to the empty string `''` for a non-OES source in FY2023 Q2 (as it
already did in FY2020 Q2–Q4). FY2023 Q2 is cumulative (Q1 + Q2); FY2023 Q3 and Q4 are
slices that repeat 1,270 + 1,022 re-determined Q2 cases. Totals after dedup: FY2022
626,084 applications / Georgia 23,441 rows / 31,395 positions (Georgia's peak year);
FY2023 543,580 / 21,223 / 25,259.

### Era 4: FY2024 Q1–Q4 (97 columns)

Adds `EMPLOYER_FEIN` (the employer's IRS employer identification number; never NULL).
Four clean slices, no overlaps; the Q1 file starts 2023-10-02 (no October 1
determinations). Totals: 561,037 applications / Georgia 22,646 rows / 25,706 positions.

### Era 5: FY2025 Q1 – FY2026 Q3 (97–98 columns)

FY2025 Q1 keeps 97 columns (and reverts the spelling to `H-1B_DEPENDENT` for one
file); FY2025 Q2 adds `LAWFIRM_BUSINESS_FEIN` (98 columns), which FY2025 Q3, Q4 and
FY2026 Q3 keep. Two data events fall in this era: the **FY2025 Q4 county blackout**
(`WORKSITE_COUNTY` NULL on 98,769 of 118,580 rows nationally and 3,673 of 4,341 Georgia
rows, every month July–September 2025, while city and ZIP are complete) and the
**FY2026 Q3 ` COUNTY` suffix** (`FULTON COUNTY` 7,903 rows beside `FULTON` 281 — both
forms in the same file, no NULLs). FY2026 Q3 also carries the October–November 2025
federal shutdown: 1,459 determinations dated October 2025 (55 for Georgia) against
34–47k in the following months.

| Column | Description |
|--------|-------------|
| `CASE_NUMBER` | OFLC application id (`I-200-25261-317190`); unique within a file. The prefix encodes the class: `I-200` H-1B, `I-201` H-1B1 Chile, `I-202` H-1B1 Singapore, `I-203` E-3 Australian (exact 1:1 with `VISA_CLASS`, verified FY2025 Q4) |
| `CASE_STATUS` | Final determination: `Certified` / `Certified - Withdrawn` / `Withdrawn` / `Denied` (no prefix, no trailing spaces) |
| `RECEIVED_DATE` | Date the application reached OFLC |
| `DECISION_DATE` | Date of the determination — **defines the fiscal year** |
| `ORIGINAL_CERT_DATE` | Populated only on `Certified - Withdrawn` rows (100% of them, 0% of others): the date the LCA was certified before the employer withdrew it. **Decides whether DOL counts the row as certified this year** (Cross-check) |
| `VISA_CLASS` | `H-1B` (97%), `E-3 Australian`, `H-1B1 Chile`, `H-1B1 Singapore` |
| `JOB_TITLE` | Free-text job title (35,604 distinct in FY2025 Q4) |
| `SOC_CODE`, `SOC_TITLE` | Occupation: 2018 SOC / O*NET code with `.00` or an O*NET suffix (`15-1299.08`); some rows lack the suffix (`17-2071`). 662 codes, 598 titles in FY2025 Q4; titles vary in punctuation for a code |
| `FULL_TIME_POSITION` | `Y` / `N` |
| `BEGIN_DATE`, `END_DATE` | Requested employment period (up to three years; `END_DATE` reaches 2029) |
| `TOTAL_WORKER_POSITIONS` | **Number of worker positions on the LCA — the key metric** (Form section B.7); 1–400 |
| `NEW_EMPLOYMENT`, `CONTINUED_EMPLOYMENT`, `CHANGE_PREVIOUS_EMPLOYMENT`, `NEW_CONCURRENT_EMPLOYMENT`, `CHANGE_EMPLOYER`, `AMENDED_PETITION` | Positions by petition basis (B.7a–7f): integer counts stored as strings, `0` on most rows; they partition `TOTAL_WORKER_POSITIONS` |
| `EMPLOYER_NAME`, `TRADE_NAME_DBA`, `EMPLOYER_ADDRESS1/2`, `EMPLOYER_CITY`, `EMPLOYER_STATE`, `EMPLOYER_POSTAL_CODE`, `EMPLOYER_COUNTRY`, `EMPLOYER_PROVINCE`, `EMPLOYER_PHONE`, `EMPLOYER_PHONE_EXT`, `EMPLOYER_FEIN` (FY2024+) | Employer identity and business address (**not** the worksite; `EMPLOYER_COUNTRY = 'GEORGIA'` is the country — up to 57 rows per file, 462 in all from FY2021 Q4, with NULL `EMPLOYER_STATE`) |
| `NAICS_CODE` | Employer's NAICS industry code, 2–6 digits (`541511` custom computer programming 23%, `611310` colleges and universities, `541512` computer systems design, `513210` software publishers) |
| `EMPLOYER_POC_*` (14 columns) | Employer point-of-contact name, title, address, phone, email |
| `AGENT_REPRESENTING_EMPLOYER` | `Yes` / `No` |
| `AGENT_ATTORNEY_*` (13 columns), `LAWFIRM_NAME_BUSINESS_NAME`, `LAWFIRM_BUSINESS_FEIN` (FY2025 Q2+), `STATE_OF_HIGHEST_COURT`, `NAME_OF_HIGHEST_STATE_COURT` | Representative's identity, contact details and bar standing |
| `WORKSITE_WORKERS` | Workers placed at the first worksite; equals `TOTAL_WORKER_POSITIONS` on 99.98% of rows (20 lower, 1 higher in FY2025 Q4) |
| `SECONDARY_ENTITY`, `SECONDARY_ENTITY_BUSINESS_NAME` | `Yes` / `No` — workers placed at a third party's site (21% of rows), and its name |
| `WORKSITE_ADDRESS1/2`, `WORKSITE_CITY`, `WORKSITE_COUNTY`, `WORKSITE_STATE`, `WORKSITE_POSTAL_CODE` | **First worksite — the geography this topic uses** (2-letter state incl. DC, PR, GU, VI, MP, PW; county name in mixed case; ZIP, ZIP+4 on <1%) |
| `WAGE_RATE_OF_PAY_FROM`, `WAGE_RATE_OF_PAY_TO`, `WAGE_UNIT_OF_PAY` | Offered wage (range; `TO` NULL on 68%) and its unit: `Year` 92%, `Hour` 7%, `Month`, `Week`, `Bi-Weekly` |
| `PREVAILING_WAGE`, `PW_UNIT_OF_PAY` | Prevailing wage for the first worksite and its unit |
| `PW_TRACKING_NUMBER` | DOL prevailing-wage determination id (99.8% NULL — almost all employers use OES) |
| `PW_WAGE_LEVEL` | OES wage level `I` / `II` / `III` / `IV` / `N/A` (8% NULL — when `PW_OTHER_SOURCE` is set) |
| `PW_OES_YEAR` | OES survey period, `7/1/2025 - 6/30/2026` (string; `''` when not OES) |
| `PW_OTHER_SOURCE`, `PW_OTHER_YEAR`, `PW_SURVEY_PUBLISHER`, `PW_SURVEY_NAME` | Non-OES prevailing-wage source (`Survey` 7%, `CBA` 2%, `SCA`, `DBA`) and its details |
| `TOTAL_WORKSITE_LOCATIONS` | Number of worksites on the LCA, 1–10 (`1` 59%, `2` 35%); rows per case in the worksites file |
| `AGREE_TO_LC_STATEMENT` | `Yes` (constant) |
| `H_1B_DEPENDENT` (spellings above) | `Yes` (25%) / `No` / `N/A` — employer is H-1B dependent (≥15% of its workforce on H-1B) |
| `WILLFUL_VIOLATOR` | `No` / `N/A` / `Yes` (40 rows in FY2025 Q4) |
| `SUPPORT_H1B`, `STATUTORY_BASIS` | Whether the LCA supports only exempt H-1B workers (`Yes` 25%, `No`, `N/A`) and the exemption basis (wage ≥ $60,000, master's degree, both) |
| `APPENDIX_A_ATTACHED` | `Yes` / `N/A` (99 rows `Yes` in FY2025 Q4) |
| `PUBLIC_DISCLOSURE` | Where the public-access file is kept: `Disclose Business` 96%, `Disclose Employment`, `Disclose Business and Employment`, `N/A` |
| `PREPARER_LAST_NAME`, `PREPARER_FIRST_NAME`, `PREPARER_MIDDLE_INITIAL`, `PREPARER_BUSINESS_NAME`, `PREPARER_EMAIL` | Preparer identity |

<!-- LCA_Disclosure_Data_FY2025_Q4.xlsx: 118,580 rows x 98 cols -->
#### Sample Data (LCA_Disclosure_Data_FY2025_Q4.xlsx, 5 rows, analytically relevant columns, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | I-200-25261-317190 | I-200-25252-297538 | I-200-25198-183601 | I-200-25227-244398 | I-200-25182-145714 |
| CASE_STATUS | Certified | Certified | Certified | Certified | Withdrawn |
| RECEIVED_DATE | 2025-09-18 | 2025-09-09 | 2025-07-17 | 2025-08-14 | 2025-07-01 |
| DECISION_DATE | 2025-09-25 | 2025-09-16 | 2025-07-24 | 2025-08-21 | 2025-07-02 |
| ORIGINAL_CERT_DATE |  |  |  |  |  |
| VISA_CLASS | H-1B | H-1B | H-1B | H-1B | H-1B |
| JOB_TITLE | Application Architect L1 | Controls Project Engineer | ELA-S Elementary Teacher | Staff Accountant | Application Developer |
| SOC_CODE | 15-1299.08 | 17-2071 | 25-2021.00 | 13-2011.00 | 15-1252.00 |
| SOC_TITLE | Computer Systems Engineers/Archite | Electrical Engineers | Elementary School Teachers, Except | Accountants and Auditors | Software Developers |
| FULL_TIME_POSITION | Y | Y | Y | N | Y |
| BEGIN_DATE | 2025-09-18 | 2026-02-13 | 2025-07-28 | 2025-10-01 | 2025-10-01 |
| END_DATE | 2028-09-17 | 2029-02-12 | 2028-07-27 | 2028-09-30 | 2028-09-30 |
| TOTAL_WORKER_POSITIONS | 3 | 1 | 1 | 1 | 1 |
| NEW_EMPLOYMENT | 0 | 0 | 1 | 0 | 0 |
| CONTINUED_EMPLOYMENT | 1 | 0 | 0 | 1 | 1 |
| CHANGE_PREVIOUS_EMPLOYMENT | 0 | 1 | 0 | 0 | 0 |
| NEW_CONCURRENT_EMPLOYMENT | 0 | 0 | 0 | 0 | 0 |
| CHANGE_EMPLOYER | 0 | 0 | 0 | 0 | 0 |
| AMENDED_PETITION | 2 | 0 | 0 | 0 | 0 |
| EMPLOYER_STATE | NJ | MI | CO | CA | TX |
| EMPLOYER_COUNTRY | UNITED STATES OF AMERICA | UNITED STATES OF AMERICA | UNITED STATES OF AMERICA | UNITED STATES OF AMERICA | UNITED STATES OF AMERICA |
| NAICS_CODE | 541511 | 333519 | 6111 | 221114 | 111199 |
| AGENT_REPRESENTING_EMPLOYER | No | Yes | Yes | Yes | Yes |
| WORKSITE_WORKERS | 3 | 1 | 1 | 1 | 1 |
| SECONDARY_ENTITY | Yes | No | No | No | No |
| WORKSITE_CITY | San Ramon | Holland | Denver | San Jose | Bryan |
| WORKSITE_COUNTY |  |  |  |  |  |
| WORKSITE_STATE | CA | MI | CO | CA | TX |
| WORKSITE_POSTAL_CODE | 94583 | 49424 | 80203 | 95131 | 77807 |
| WAGE_RATE_OF_PAY_FROM | 114795 | 110484 | 55257 | 50.4 | 75302 |
| WAGE_RATE_OF_PAY_TO |  | 115484 |  | 52 |  |
| WAGE_UNIT_OF_PAY | Year | Year | Year | Hour | Year |
| PREVAILING_WAGE | 114795 | 104686 | 55257 | 50.4 | 71178 |
| PW_UNIT_OF_PAY | Year | Year | Year | Hour | Year |
| PW_WAGE_LEVEL | II | III |  | II | I |
| PW_OES_YEAR | 7/1/2025 - 6/30/2026 | 7/1/2025 - 6/30/2026 |  | 7/1/2025 - 6/30/2026 | 7/1/2025 - 6/30/2026 |
| PW_OTHER_SOURCE |  |  | CBA |  |  |
| TOTAL_WORKSITE_LOCATIONS | 1 | 2 | 3 | 1 | 1 |
| WILLFUL_VIOLATOR | No | No | No | No | No |
| SUPPORT_H1B | Yes | N/A | N/A | N/A | N/A |
| STATUTORY_BASIS | $60,000 or higher annual wage |  |  |  |  |
| PUBLIC_DISCLOSURE | Disclose Business | Disclose Business | Disclose Business | Disclose Business | Disclose Business |

(The empty `WORKSITE_COUNTY` on every sampled row is the Q4 blackout, not a rendering
gap.)

#### Statistics (LCA_Disclosure_Data_FY2025_Q4.xlsx, metric and date columns)

| statistic | `TOTAL_WORKER_POSITIONS` | `WORKSITE_WORKERS` | `WAGE_RATE_OF_PAY_FROM` | `WAGE_RATE_OF_PAY_TO` | `PREVAILING_WAGE` | `TOTAL_WORKSITE_LOCATIONS` |
|---|---|---|---|---|---|---|
| count | 118,580 | 118,580 | 118,580 | 38,160 | 118,580 | 118,580 |
| min | 1 | 1 | 12 | 15 | 10 | 1 |
| median | 1 | 1 | 121,326 | 150,000 | 109,283 | 1 |
| mean | 1.54 | 1.54 | 128,104.13 | 160,448.04 | 110,055.95 | 1.50 |
| max | 143 | 143 | 15,498,100 | 18,910,798 | 9,740,600 | 10 |
| sum | 182,988 | 182,965 | 15,190,587,765 | 6,122,697,350 | 13,050,434,095 | 178,038 |
| non_numeric | 0 | 0 | 0 | 0 | 0 | 0 |

| date column | min | max | unparsed |
|---|---|---|---|
| `RECEIVED_DATE` | 2020-10-14 | 2025-09-30 | 0 |
| `DECISION_DATE` | 2025-07-01 | 2025-09-30 | 0 |
| `ORIGINAL_CERT_DATE` | 2020-10-21 | 2025-09-30 | 0 |
| `BEGIN_DATE` | 2020-11-10 | 2026-03-25 | 0 |
| `END_DATE` | 2023-03-24 | 2029-03-24 | 0 |

FY2026 Q3 for comparison: 437,496 rows; `TOTAL_WORKER_POSITIONS` max 400, mean 1.97
(cap season inflates the mean); `WAGE_RATE_OF_PAY_FROM` max 1,111,111,111 (a typo);
`DECISION_DATE` 2025-10-01 → 2026-06-30; `END_DATE` to 2029-12-29.

#### Null Counts (LCA_Disclosure_Data_FY2025_Q4.xlsx, key columns)

| Column | Nulls | Share |
|---|---|---|
| `CASE_NUMBER` | 0 | 0.0% |
| `CASE_STATUS` | 0 | 0.0% |
| `RECEIVED_DATE` | 0 | 0.0% |
| `DECISION_DATE` | 0 | 0.0% |
| `ORIGINAL_CERT_DATE` | 109,498 | 92.3% |
| `VISA_CLASS` | 0 | 0.0% |
| `JOB_TITLE` | 0 | 0.0% |
| `SOC_CODE` | 0 | 0.0% |
| `SOC_TITLE` | 0 | 0.0% |
| `FULL_TIME_POSITION` | 0 | 0.0% |
| `BEGIN_DATE` | 0 | 0.0% |
| `END_DATE` | 0 | 0.0% |
| `TOTAL_WORKER_POSITIONS` | 0 | 0.0% |
| `NEW_EMPLOYMENT` | 0 | 0.0% |
| `CONTINUED_EMPLOYMENT` | 0 | 0.0% |
| `CHANGE_PREVIOUS_EMPLOYMENT` | 0 | 0.0% |
| `NEW_CONCURRENT_EMPLOYMENT` | 0 | 0.0% |
| `CHANGE_EMPLOYER` | 0 | 0.0% |
| `AMENDED_PETITION` | 0 | 0.0% |
| `EMPLOYER_NAME` | 0 | 0.0% |
| `EMPLOYER_STATE` | 22 | 0.0% |
| `EMPLOYER_COUNTRY` | 0 | 0.0% |
| `EMPLOYER_FEIN` | 0 | 0.0% |
| `NAICS_CODE` | 0 | 0.0% |
| `AGENT_REPRESENTING_EMPLOYER` | 0 | 0.0% |
| `WORKSITE_WORKERS` | 0 | 0.0% |
| `SECONDARY_ENTITY` | 0 | 0.0% |
| `SECONDARY_ENTITY_BUSINESS_NAME` | 0 | 0.0% |
| `WORKSITE_ADDRESS1` | 0 | 0.0% |
| `WORKSITE_CITY` | 0 | 0.0% |
| `WORKSITE_COUNTY` | 98,769 | 83.3% |
| `WORKSITE_STATE` | 0 | 0.0% |
| `WORKSITE_POSTAL_CODE` | 0 | 0.0% |
| `WAGE_RATE_OF_PAY_FROM` | 0 | 0.0% |
| `WAGE_RATE_OF_PAY_TO` | 80,420 | 67.8% |
| `WAGE_UNIT_OF_PAY` | 0 | 0.0% |
| `PREVAILING_WAGE` | 0 | 0.0% |
| `PW_UNIT_OF_PAY` | 0 | 0.0% |
| `PW_TRACKING_NUMBER` | 118,390 | 99.8% |
| `PW_WAGE_LEVEL` | 9,995 | 8.4% |
| `PW_OES_YEAR` | 0 | 0.0% |
| `PW_OTHER_SOURCE` | 108,775 | 91.7% |
| `PW_OTHER_YEAR` | 108,775 | 91.7% |
| `PW_SURVEY_PUBLISHER` | 110,674 | 93.3% |
| `PW_SURVEY_NAME` | 110,675 | 93.3% |
| `TOTAL_WORKSITE_LOCATIONS` | 0 | 0.0% |
| `AGREE_TO_LC_STATEMENT` | 0 | 0.0% |
| `H_1B_DEPENDENT` | 0 | 0.0% |
| `WILLFUL_VIOLATOR` | 0 | 0.0% |
| `SUPPORT_H1B` | 0 | 0.0% |
| `STATUTORY_BASIS` | 89,255 | 75.3% |
| `APPENDIX_A_ATTACHED` | 0 | 0.0% |
| `PUBLIC_DISCLOSURE` | 0 | 0.0% |
| `PREPARER_BUSINESS_NAME` | 0 | 0.0% |

Full-file null rates worth knowing (FY2025 Q4): `WORKSITE_COUNTY` 83.3% (the blackout:
every NULL is dated 2025-07-01 → 09-30; FY2025 Q1–Q3 and FY2026 Q3 have **zero** NULL
counties nationally), `ORIGINAL_CERT_DATE` 92.3% (= every row that is not
`Certified - Withdrawn`), `WAGE_RATE_OF_PAY_TO` 67.8%, `STATUTORY_BASIS` 75.3%,
`PW_WAGE_LEVEL` 8.4%, `PW_OTHER_*` 91.7%, `PW_TRACKING_NUMBER` 99.8%. `WORKSITE_STATE`,
`WORKSITE_CITY`, `WORKSITE_POSTAL_CODE`, `TOTAL_WORKER_POSITIONS`, `DECISION_DATE`,
`CASE_STATUS` and `VISA_CLASS` are never NULL in any file.

#### Categorical Columns (FY2025 Q4; other eras noted above)

| Column | Distinct values (count) |
|---|---|
| `CASE_STATUS` | `Certified` 106,613, `Certified - Withdrawn` 9,082, `Withdrawn` 1,844, `Denied` 1,041 |
| `VISA_CLASS` | `H-1B` 114,826, `E-3 Australian` 2,831, `H-1B1 Chile` 519, `H-1B1 Singapore` 404 |
| `FULL_TIME_POSITION` | `Y` 116,243, `N` 2,337 |
| `WILLFUL_VIOLATOR` | `No` 114,855, `N/A` 3,685, `Yes` 40 |
| `PW_WAGE_LEVEL` | `II` 44,014, `III` 24,296, `IV` 21,249, `I` 18,563, `NULL` 9,995, `N/A` 463 |
| `WAGE_UNIT_OF_PAY` | `Year` 109,568, `Hour` 8,612, `Month` 252, `Week` 79, `Bi-Weekly` 69 |
| `PW_UNIT_OF_PAY` | `Year` 109,870, `Hour` 8,486, `Month` 186, `Bi-Weekly` 22, `Week` 16 |
| `PW_OTHER_SOURCE` | `NULL` 108,775, `Survey` 7,901, `CBA` 1,884, `SCA` 16, `DBA` 4 |
| `SUPPORT_H1B` | `N/A` 89,026, `Yes` 29,325, `No` 229 |
| `STATUTORY_BASIS` | `NULL` 89,255, `$60,000 or higher annual wage` 21,668, `Both $60,000 or higher in annual wage and Masters Degree or higher in related specialty` 7,558, `Masters Degree or higher in related specialty` 99 |
| `APPENDIX_A_ATTACHED` | `N/A` 118,481, `Yes` 99 |
| `PUBLIC_DISCLOSURE` | `Disclose Business` 114,327, `Disclose Employment` 2,201, `Disclose Business and Employment` 2,039, `N/A` 13 |
| `AGREE_TO_LC_STATEMENT` | `Yes` 118,580 |
| `SECONDARY_ENTITY` | `No` 93,517, `Yes` 25,063 |
| `AGENT_REPRESENTING_EMPLOYER` | `Yes` 85,420, `No` 33,160 |
| `TOTAL_WORKSITE_LOCATIONS` | `1` 70,442, `2` 41,412, `3` 4,835, `4` 867, `5` 374, `6` 254, `10` 127, `7` 109, `9` 92, `8` 68 |
| `NEW_EMPLOYMENT` | `0` 99,680, `1` 17,322, `2` 404, `10` 364, `5` 312, `4` 267, `100` 86, `3` 78, `20` 22, `15` 11, `6` 5, `35` 4 … (26 distinct) |
| `CONTINUED_EMPLOYMENT` | `0` 81,529, `1` 35,233, `10` 600, `2` 355, `5` 313, `4` 252, `3` 128, `20` 58, `15` 43, `25` 25, `50` 17, `6` 8 … (19 distinct) |
| `CHANGE_PREVIOUS_EMPLOYMENT` | `0` 106,187, `1` 11,019, `5` 423, `2` 269, `10` 249, `4` 247, `3` 89, `25` 38, `15` 14, `35` 14, `20` 14, `50` 8 … (19 distinct) |
| `NEW_CONCURRENT_EMPLOYMENT` | `0` 117,771, `1` 788, `10` 6, `2` 6, `3` 4, `5` 4, `20` 1 |
| `CHANGE_EMPLOYER` | `0` 91,742, `1` 25,246, `10` 448, `5` 309, `2` 287, `4` 255, `3` 124, `25` 109, `15` 24, `20` 18, `6` 10, `50` 7 … (13 distinct) |
| `AMENDED_PETITION` | `0` 90,044, `1` 25,684, `5` 1,076, `10` 560, `2` 503, `3` 383, `4` 246, `20` 55, `25` 15, `50` 7, `6` 4, `8` 2 … (13 distinct) |
| `EMPLOYER_COUNTRY` | `UNITED STATES OF AMERICA` 118,558, `GEORGIA` 13, `SOUTH KOREA` 2, `AUSTRALIA` 2, `SPAIN` 2, `CANADA` 2, `PHILIPPINES` 1 |
| `WORKSITE_STATE` | `CA` 20,935, `TX` 18,920, `NY` 9,615, `WA` 7,110, `NJ` 5,796, `NC` 4,839, `IL` 4,789, `GA` 4,341, `FL` 4,119, `MA` 4,087, `PA` 3,221, `VA` 3,180 … (55 distinct) |
| `PW_OES_YEAR` | `7/1/2025 - 6/30/2026` 90,101, `7/1/2024 - 6/30/2025` 14,383, `` 9,995, `7/1/2023 - 6/30/2024` 2,275, `7/1/2022 - 6/30/2023` 1,467, `7/1/2021 - 6/30/2022` 346, `7/1/2020 - 6/30/2021` 11, `10/08/2020 - 6/30/2021` 2 |

`H_1B_DEPENDENT` (FY2025 Q4): `No` 85,346, `Yes` 29,549, `N/A` 3,685. Across all 25
files the flag's values are `Y` / `N` / `N/A` / NULL (FY2020 Q1 – FY2021 Q1) and
`Yes` / `No` / `N/A` (FY2021 Q2 onward) under whichever of the three column spellings
the file uses.

#### High-cardinality columns (FY2025 Q4)

| Column | Distinct | Top values (count) |
|---|---|---|
| `SOC_CODE` | 662 | `15-1252.00` 36,411, `15-1299.08` 5,575, `15-1299.09` 4,720, `15-1253.00` 4,197, `15-2051.00` 3,720, `15-1251.00` 3,233, `11-3021.00` 3,107, `15-1211.00` 2,433, `15-2051.01` 2,262, `17-2141.00` 1,936 |
| `SOC_TITLE` | 598 | `Software Developers` 36,552, `Computer Systems Engineers/Architects` 5,578, `Information Technology Project Managers` 4,729, `Software Quality Assurance Analysts and ` 4,220, `Data Scientists` 3,741, `Computer Programmers` 3,238, `Computer and Information Systems Manager` 3,123, `Computer Systems Analysts` 2,642, `Business Intelligence Analysts` 2,268, `Mechanical Engineers` 1,955 |
| `NAICS_CODE` | 1,483 | `541511` 27,886, `611310` 8,971, `541512` 7,116, `513210` 3,339, `455219` 2,649, `622110` 2,374, `334111` 2,304, `54151` 2,056, `541330` 1,927, `518210` 1,858 |
| `JOB_TITLE` | 35,604 | `Software Engineer` 4,296, `Software Developer` 2,986, `Senior Software Engineer` 1,645, `Assistant Professor` 1,551, `Software Engineering` 1,159, `Manager JC50 - Computer Systems Engineer` 922, `Data Engineer` 766, `SOFTWARE DEVELOPER` 716, `Architect` 674, `Technology Consultant 2` 637 |
| `WORKSITE_COUNTY` | 794 | `NULL` 98,769, `SANTA CLARA` 1,237, `NEW YORK` 1,221, `KING` 850, `DALLAS` 627, `SAN FRANCISCO` 512, `COLLIN` 490, `COOK` 428, `LOS ANGELES` 421, `TRAVIS` 419 |
| `WORKSITE_CITY` | 5,856 | `New York` 6,248, `Seattle` 2,637, `Austin` 2,546, `San Francisco` 2,528, `San Jose` 1,929, `Sunnyvale` 1,817, `Plano` 1,763, `Chicago` 1,756, `Atlanta` 1,691, `Houston` 1,637 |
| `WORKSITE_POSTAL_CODE` | 8,484 | `98052` 1,644, `75024` 1,404, `98004` 979, `94105` 951, `75201` 949, `10001` 916, `94089` 912, `75039` 828, `95054` 824, `95014` 811 |
| `PW_SURVEY_PUBLISHER` | 403 | `NULL` 110,674, `Willis Towers Watson` 1,438, `Radford McLagan Compensation Database` 1,069, `AON` 707, `Willis Towers Watson Data Services, Inc.` 565, `Radford Global Compensation Database` 435, `Mercer LLC` 367, `Towers Watson` 257, `AON Hewitt` 247, `Willis Towers Watson Data Services` 194 |

`WORKSITE_COUNTY` names recur across states (`WASHINGTON`, `JEFFERSON`, `COOK`) —
always filter on `WORKSITE_STATE` first.

#### FY2026 Q3 (year to date) categoricals

| Column | Distinct values (count) |
|---|---|
| `CASE_STATUS` | `Certified` 401,412, `Certified - Withdrawn` 26,303, `Withdrawn` 7,224, `Denied` 2,557 |
| `VISA_CLASS` | `H-1B` 426,952, `E-3 Australian` 7,671, `H-1B1 Chile` 1,654, `H-1B1 Singapore` 1,219 |
| `FULL_TIME_POSITION` | `Y` 428,422, `N` 9,074 |
| `WILLFUL_VIOLATOR` | `No` 427,075, `N/A` 10,331, `Yes` 90 |
| `PW_WAGE_LEVEL` | `II` 156,789, `III` 80,756, `IV` 78,211, `I` 76,884, `NULL` 43,022, `N/A` 1,834 |
| `WAGE_UNIT_OF_PAY` | `Year` 403,531, `Hour` 32,839, `Month` 741, `Week` 206, `Bi-Weekly` 179 |
| `PW_UNIT_OF_PAY` | `Year` 403,996, `Hour` 32,640, `Month` 647, `Bi-Weekly` 120, `Week` 93 |
| `PW_OTHER_SOURCE` | `NULL` 395,006, `Survey` 36,748, `CBA` 5,675, `SCA` 42, `DBA` 25 |
| `SUPPORT_H1B` | `N/A` 339,752, `Yes` 97,179, `No` 565 |
| `STATUTORY_BASIS` | `NULL` 340,317, `$60,000 or higher annual wage` 68,648, `Both $60,000 or higher in annual wage and Masters Degree or higher in related specialty` 28,114, `Masters Degree or higher in related specialty` 417 |
| `APPENDIX_A_ATTACHED` | `N/A` 437,073, `Yes` 423 |
| `PUBLIC_DISCLOSURE` | `Disclose Business` 422,195, `Disclose Business and Employment` 8,496, `Disclose Employment` 6,712, `N/A` 93 |
| `AGREE_TO_LC_STATEMENT` | `Yes` 437,496 |
| `SECONDARY_ENTITY` | `No` 359,899, `Yes` 77,597 |
| `AGENT_REPRESENTING_EMPLOYER` | `Yes` 326,385, `No` 111,111 |
| `TOTAL_WORKSITE_LOCATIONS` | `1` 261,144, `2` 152,782, `3` 15,661, `4` 3,785, `5` 1,427, `6` 797, `10` 571, `7` 552, `9` 395, `8` 382 |
| `NEW_EMPLOYMENT` | `0` 279,407, `1` 148,494, `10` 3,224, `25` 1,299, `5` 1,207, `2` 1,204, `3` 717, `4` 478, `100` 367, `50` 364, `20` 206, `15` 182 … (41 distinct) |
| `CONTINUED_EMPLOYMENT` | `0` 326,083, `1` 102,980, `10` 4,462, `5` 1,002, `2` 974, `20` 628, `3` 442, `4` 435, `25` 157, `15` 69, `30` 39, `50` 38 … (32 distinct) |
| `CHANGE_PREVIOUS_EMPLOYMENT` | `0` 399,734, `1` 31,781, `10` 2,199, `5` 1,168, `25` 906, `2` 769, `4` 395, `3` 341, `20` 58, `50` 38, `15` 33, `30` 20 … (27 distinct) |
| `NEW_CONCURRENT_EMPLOYMENT` | `0` 435,420, `1` 1,925, `5` 106, `2` 30, `10` 6, `6` 2, `200` 2, `3` 2, `4` 2, `7` 1 |
| `CHANGE_EMPLOYER` | `0` 361,557, `1` 70,346, `25` 1,396, `10` 1,171, `5` 992, `2` 882, `4` 429, `3` 337, `20` 148, `30` 52, `50` 51, `100` 48 … (26 distinct) |
| `AMENDED_PETITION` | `0` 362,278, `1` 66,342, `10` 3,671, `5` 1,583, `3` 1,276, `25` 997, `2` 818, `4` 402, `20` 32, `50` 29, `6` 19, `100` 16 … (19 distinct) |
| `EMPLOYER_COUNTRY` | `UNITED STATES OF AMERICA` 437,383, `GEORGIA` 57, `AUSTRALIA` 14, `INDIA` 7, `ANDORRA` 5, `SPAIN` 3, `UNITED KINGDOM` 3, `BELGIUM` 3, `ANGUILLA` 3, `CANADA` 2, `CAMBODIA` 2, `VIETNAM` 2 … (23 distinct) |
| `WORKSITE_STATE` | `CA` 86,080, `TX` 64,008, `NY` 39,749, `WA` 28,569, `NJ` 19,139, `IL` 18,163, `NC` 16,181, `MA` 15,454, `GA` 15,406, `FL` 14,224, `PA` 11,487, `MI` 10,728 … (55 distinct) |
| `PW_OES_YEAR` | `7/1/2025 - 6/30/2026` 379,458, `` 43,022, `7/1/2024 - 6/30/2025` 7,268, `7/1/2023 - 6/30/2024` 4,970, `7/1/2022 - 6/30/2023` 2,396, `7/1/2021 - 6/30/2022` 321, `7/1/2020 - 6/30/2021` 61 |

Georgia `WORKSITE_COUNTY` in FY2026 Q3 (119 spellings, 0 NULL): `FULTON COUNTY` 7,903, `FORSYTH COUNTY` 1,380, `COBB COUNTY` 1,248, `DEKALB COUNTY` 1,200, `GWINNETT COUNTY` 1,045, `CHATHAM COUNTY` 346, `FULTON` 281, `CLARKE COUNTY` 167, `CHEROKEE COUNTY` 166, `RICHMOND COUNTY` 142, `MUSCOGEE COUNTY` 103, `DAWSON COUNTY` 92, `DEKALB` 90, `BIBB COUNTY` 89, `FAYETTE COUNTY` 87, `HENRY COUNTY` 74, `JACKSON COUNTY` 55, `CLAYTON COUNTY` 50, `HALL COUNTY` 46, `BARTOW COUNTY` 45, `NEWTON COUNTY` 44, `FORSYTH` 34, `WHITFIELD COUNTY` 34, `WALTON COUNTY` 28, `DOUGHERTY COUNTY` 28 …

## Georgia by fiscal year (quarter files unioned and deduplicated)

| Fiscal year | GA rows | Certified | Certified - Withdrawn | Withdrawn | Denied | **Positions certified (DOL rule)** | Σ positions, `Certified` only | Σ positions, `Certified` + all `Certified - Withdrawn` | Positions requested (DOL rule) | `WORKSITE_COUNTY` NULL | Distinct county spellings |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FY2020 | 19,614 | 18,626 | 531 | 352 | 105 | **24,849** | 24,334 | 24,991 | 25,390 | 1 | 103 |
| FY2021 | 18,349 | 17,299 | 651 | 328 | 71 | **26,770** | 26,046 | 27,101 | 27,251 | 0 | 99 |
| FY2022 | 23,441 | 21,781 | 1,079 | 452 | 129 | **31,395** | 30,916 | 32,187 | 32,073 | 0 | 99 |
| FY2023 | 21,223 | 19,580 | 1,107 | 434 | 102 | **25,259** | 24,881 | 26,005 | 25,853 | 0 | 98 |
| FY2024 | 22,646 | 20,925 | 1,178 | 392 | 151 | **25,706** | 25,305 | 26,505 | 26,282 | 0 | 105 |
| FY2025 | 22,251 | 20,797 | 997 | 360 | 97 | **26,301** | 25,262 | 26,963 | 26,831 | **3,673** (3,607 on certified rows, 4,282 positions) | 109 |
| FY2026 Q3 | 15,406 | 14,246 | 806 | 285 | 69 | **17,316** | 17,082 | 17,894 | 17,713 | 0 | 119 |

Georgia rows are identified by `WORKSITE_STATE = 'GA'` (never lower-case or padded).
The 256 raw Georgia county spellings across all files normalize to **137 of the 159
counties** through `src/utils/crosswalks.normalize_county_name_expr` +
`COUNTY_NAME_OVERRIDES` (lower-case, strip ` county`, `De Kalb` → `dekalb`); only
`FORSYTHE` (43 rows, all FY2020 Q1, = Forsyth) and `GEORGIA` (2 rows) fail. Spellings of
one county: `FULTON`, `Fulton`, `fulton`, `FULTON COUNTY`, `Fulton County`,
`Fulton COUNTY`; `DEKALB`, `Dekalb`, `DeKalb`, `De Kalb`, `DEKALB COUNTY`.

Georgia detail, FY2025 (positions are `Certified` + `Certified - Withdrawn` sums):

- **First-worksite county** (109 spellings, top): `FULTON` 10,060 rows / 13,716
  positions; NULL 3,607 / 4,282 (the Q4 blackout); `COBB` 1,547 / 2,029; `FORSYTH`
  1,600 / 1,649; `DEKALB` 1,341 / 1,390; `GWINNETT` 1,245 / 1,318; `CHATHAM` 315;
  `CLARKE` 224 / 249; `CHEROKEE` 171; `CLAYTON` 58 / 167 (airline pilots); `MUSCOGEE`
  153; `HENRY` 133; `RICHMOND` 119; `DAWSON` 105; `BIBB` 85 / 103. The five metro
  counties (Fulton, Cobb, Forsyth, DeKalb, Gwinnett) hold 87–93% of Georgia positions
  with a known county in every year, Fulton alone 57–67%.
- **Visa class**: `H-1B` 21,598 rows / 26,455 positions; `E-3 Australian` 142 / 385;
  `H-1B1 Chile` 43 / 112; `H-1B1 Singapore` 11 / 11.
- **Wage** (certified rows): `Year` 20,454 rows, median offered $109,000, median
  prevailing $101,962; `Hour` 1,288 rows, median $50.59 / $48.78; `Week` 22, `Month` 20,
  `Bi-Weekly` 10 (medians in FY2020 → FY2026: $89,393 → $110,000 offered). The medians
  by year: FY2020 $89,393; FY2021 $94,203; FY2022 $99,008; FY2023 $100,000; FY2024
  $103,000; FY2025 $109,000; FY2026 Q3 $110,000.
- **OES wage level** (certified rows): `II` 9,285; `III` 4,354; `I` 3,616; `IV` 3,462;
  NULL 986; `N/A` 91.
- **Full time**: `Y` 21,487 rows / 26,656 positions; `N` 307 / 307.
- **Worksites on the LCA**: 1 → 13,517 rows; 2 → 7,136; 3 → 759; 5 → 192; 4 → 88;
  10 → 50.
- **Top SOC** (positions): `15-1252.00` Software Developers 9,772 (7,515 rows);
  `15-1299.08` Computer Systems Engineers/Architects 1,775; `15-1299.09` IT Project
  Managers 1,421; `15-1253.00` Software QA Analysts and Testers 1,145; `15-2051.00` Data
  Scientists 850; `15-1211.00` Computer Systems Analysts 796; `11-3021.00` Computer and
  Information Systems Managers 767; `15-1251.00` Computer Programmers 761; `13-1111.00`
  Management Analysts 646; `15-2051.01` Business Intelligence Analysts 596.
- **Top NAICS** (positions): `541511` 7,637; `541512` 1,608; `513210` 1,455 (545 rows);
  `611310` 1,153; `5416` 1,000; `518210` 788; `54151` 689; `541211` 620.
- **Determinations by month** (Georgia rows): Oct 1,606; Nov 1,191; Dec 1,350; Jan
  1,374; Feb 1,539; Mar 1,823; Apr 2,411; May 3,120; Jun 3,496; Jul 1,538; Aug 1,386;
  Sep 1,417 — the April–June cap-season peak recurs every year.
- **Top cities** (first worksite, certified rows): Atlanta 1,671 + `ATLANTA` 112 rows in
  Q4 alone; Alpharetta, Cumming, Duluth, Johns Creek, Savannah, Athens, Suwanee,
  Marietta.

Corresponding FY2020 figures for the trend: `15-1132.00` Software Developers,
Applications 8,477 positions, `15-1121.00` Computer Systems Analysts 2,947; `FULTON`
15,856 positions of 24,991; `H-1B` 24,872 of 24,991; annual median offered wage
$89,393.

## `LCA_Worksites` files

One row per worksite listed on an LCA, **the first worksite included**: rows per case
equal `TOTAL_WORKSITE_LOCATIONS` for 99.98% of the cases matched to the disclosure
file (FY2020–FY2025), and the first worksite's city + ZIP matches one of the case's
rows for 100% (FY2021, FY2022), 95% (FY2020) and 89–90% (FY2023–FY2025; spelling and
ZIP+4 variants) of cases. Rows per case in FY2025: 1 → 364,194 cases, 2 → 207,396,
3 → 23,043, 4 → 4,152, 5 → 1,882, … 10 → 666 (the form's maximum).

| File | Rows | Cases | Disclosure cases of the year with rows | Cases not in the year's disclosure files | GA rows (`WORKSITE_STATE = 'GEORGIA'`) | GA cases | GA cases whose *first* worksite is not in Georgia | GA county NULL | GA Σ `WORKSITE_WORKERS` |
|---|---|---|---|---|---|---|---|---|---|
| `LCA_FY2020_Worksites.xlsx` | 685,327 | 549,531 | 549,531 of 577,334 (certified 536,602 of 545,621; Certified - Withdrawn 12,929 of 16,738; no Withdrawn/Denied) | 0 | 24,235 | 20,653 | 1,966 | 1 | 33,080 |
| `LCA_Worksites_FY2021.xlsx` | 785,881 | 523,692 | 519,871 of 528,902 | 3,821 | 27,475 | 21,381 | 3,111 | 0 | 37,959 |
| `LCA_Worksites_FY2022_Q4.xlsx` | 936,558 | 626,084 | 626,084 of 626,084 | 0 | 35,334 | 27,930 | 4,489 | 0 | 46,346 |
| `LCA_Worksites_FY2023_Q4.xlsx` | 803,849 | 543,572 | 543,572 of 543,580 | 0 | 31,323 | 24,741 | 3,518 | 0 | 37,893 |
| `LCA_Worksites_FY2024_Q4.xlsx` | 841,561 | 570,641 | 561,037 of 561,037 (every status) | 9,604 (all in the FY2025 disclosure) | 34,543 | 26,642 | 3,551 | 0 | 39,660 |
| `LCA_Worksites_FY2025_Q4.xlsx` | 897,289 | 603,693 | 594,821 of 594,821 (every status) | 8,872 (all in the FY2026 disclosure) | 34,345 | 26,025 | 3,368 | **6,159** | 40,464 |
| `LCA_Worksites_FY_2026_Q3.xlsx` | 444,064 | 336,023 | 336,023 of 437,496 (77%, evenly across months; certified 308,930 of 401,412) | 0 | 16,147 | 13,038 | 1,405 | 0 | 18,463 |

From FY2022 the annual worksites file covers every application of the year (all four
statuses from FY2024); the FY2024 and FY2025 files also carry the cases DOL's
disclosure files place in the *next* fiscal year (certified in year N, withdrawn in
N+1). **The FY2026 Q3 worksites file is an incomplete extract**: 82,262 certified
single-site cases have no row, and 76,121 cases have one row fewer than
`TOTAL_WORKSITE_LOCATIONS` (for 36,805 of them the missing row is the first worksite).
Do not use it for FY2026 until the Q4 file replaces it.

**What the worksites file adds**: the other worksites of a multi-site LCA, each with
its own `WORKSITE_COUNTY`, wage and prevailing wage — in particular the ~3,400 cases a
year whose first worksite is outside Georgia but which list a Georgia site. **What it
does not add**: a county for the FY2025 Q4 blackout (0 of the 3,673 NULL-county Georgia
disclosure rows have a county on their matching worksites row — the same extract gap),
and an additive worker count (`WORKSITE_WORKERS` sums to 39,058 over Georgia rows of
certified FY2025 cases against 26,301 positions certified, because a case's workers are
listed at each of its sites). County spellings are the disclosure file's (upper case,
no suffix, 110–119 distinct for Georgia).

**Era: one** — all seven files have the same 22 columns in the same order:
`CASE_NUMBER`, `WORKSITE_WORKERS`, `SECONDARY_ENTITY`, `SECONDARY_ENTITY_BUSINESS_NAME`,
`WORKSITE_ADDRESS1`, `WORKSITE_ADDRESS2`, `WORKSITE_CITY`, `WORKSITE_COUNTY`,
`WORKSITE_STATE`, `WORKSITE_POSTAL_CODE`, `WAGE_RATE_OF_PAY_FROM`, `WAGE_RATE_OF_PAY_TO`,
`WAGE_UNIT_OF_PAY`, `PREVAILING_WAGE`, `PW_UNIT_OF_PAY`, `PW_TRACKING_NUMBER`,
`PW_WAGE_LEVEL`, `PW_OES_YEAR`, `PW_OTHER_SOURCE`, `PW_OTHER_YEAR`, `PW_SURVEY_PUBLISHER`,
`PW_SURVEY_NAME` (the record layouts list the same 22 fields FY2020–FY2026). The state
is spelled out (`GEORGIA`, 55–56 distinct values incl. territories), `SECONDARY_ENTITY`
stays `Y` / `N` in every year (unlike the disclosure file), and ZIPs lose leading zeros
(`8844`). `WORKSITE_WORKERS`: FY2020 sum 1,074,612 (max 300); FY2025 sum 1,380,151
(max 1,325; 8 NULL); FY2026 Q3 sum 887,555 (max 400).

<!-- LCA_FY2020_Worksites.xlsx: 685,327 rows x 22 cols -->
#### Sample Data (LCA_FY2020_Worksites.xlsx, 5 rows, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | I-200-19304-119531 | I-200-20008-238896 | I-200-20171-667315 | I-200-20093-454150 | I-203-19354-209724 |
| WORKSITE_WORKERS | 1 | 1 | 1 | 1 | 1 |
| SECONDARY_ENTITY | N | N | N | N | N |
| WORKSITE_CITY | McKinney | Redmond | McLean | Austin | Cynthiana |
| WORKSITE_COUNTY | COLLIN | KING | FAIRFAX | TRAVIS | HARRISON |
| WORKSITE_STATE | TEXAS | WASHINGTON | VIRGINIA | TEXAS | KENTUCKY |
| WORKSITE_POSTAL_CODE | 75071 | 98052 | 22102 | 78701 | 41031 |
| WAGE_RATE_OF_PAY_FROM | 110 | 180900 | 170000 | 185000 | 112500 |
| WAGE_RATE_OF_PAY_TO |  |  | 191000 |  |  |
| WAGE_UNIT_OF_PAY | Hour | Year | Year | Year | Year |
| PREVAILING_WAGE | 103.08 | 133598 | 134597 | 91291 | 101795 |
| PW_UNIT_OF_PAY | Hour | Year | Year | Year | Year |
| PW_WAGE_LEVEL | III | III | IV | III | III |
| PW_OES_YEAR | 7/1/2019 - 6/30/2020 | 7/1/2019 - 6/30/2020 | 7/1/2019 - 6/30/2020 | 7/1/2019 - 6/30/2020 | 7/1/2019 - 6/30/2020 |
| PW_OTHER_SOURCE |  |  |  |  |  |

#### Null Counts (LCA_FY2020_Worksites.xlsx)

| Column | Nulls | Share |
|---|---|---|
| `CASE_NUMBER` | 0 | 0.0% |
| `WORKSITE_WORKERS` | 0 | 0.0% |
| `SECONDARY_ENTITY` | 0 | 0.0% |
| `SECONDARY_ENTITY_BUSINESS_NAME` | 467,405 | 68.2% |
| `WORKSITE_ADDRESS1` | 0 | 0.0% |
| `WORKSITE_ADDRESS2` | 477,797 | 69.7% |
| `WORKSITE_CITY` | 0 | 0.0% |
| `WORKSITE_COUNTY` | 212 | 0.0% |
| `WORKSITE_STATE` | 0 | 0.0% |
| `WORKSITE_POSTAL_CODE` | 3 | 0.0% |
| `WAGE_RATE_OF_PAY_FROM` | 0 | 0.0% |
| `WAGE_RATE_OF_PAY_TO` | 456,112 | 66.6% |
| `WAGE_UNIT_OF_PAY` | 0 | 0.0% |
| `PREVAILING_WAGE` | 0 | 0.0% |
| `PW_UNIT_OF_PAY` | 0 | 0.0% |
| `PW_TRACKING_NUMBER` | 683,715 | 99.8% |
| `PW_WAGE_LEVEL` | 32,699 | 4.8% |
| `PW_OES_YEAR` | 32,699 | 4.8% |
| `PW_OTHER_SOURCE` | 654,240 | 95.5% |
| `PW_OTHER_YEAR` | 654,245 | 95.5% |
| `PW_SURVEY_PUBLISHER` | 659,804 | 96.3% |
| `PW_SURVEY_NAME` | 659,805 | 96.3% |

#### Categorical Columns (LCA_FY2020_Worksites.xlsx)

- `SECONDARY_ENTITY`: `N` 467,405, `Y` 217,922
- `WAGE_UNIT_OF_PAY`: `Year` 641,847, `Hour` 42,436, `Month` 611, `Bi-Weekly` 232, `Week` 201
- `PW_UNIT_OF_PAY`: `Year` 641,847, `Hour` 42,436, `Month` 611, `Bi-Weekly` 232, `Week` 201
- `PW_WAGE_LEVEL`: `II` 316,890, `III` 147,270, `IV` 94,738, `I` 89,639, `NULL` 32,699, `N/A` 4,086, `Hour` 5
- `PW_OTHER_SOURCE`: `NULL` 654,240, `Survey` 25,521, `CBA` 5,514, `SCA` 32, `DBA` 20
- `WORKSITE_STATE`: `CALIFORNIA` 137,320, `TEXAS` 69,178, `NEW YORK` 52,348, `NEW JERSEY` 39,751, `WASHINGTON` 36,583, `ILLINOIS` 33,193, `MASSACHUSETTS` 27,799, `PENNSYLVANIA` 24,526, `NORTH CAROLINA` 24,506, `GEORGIA` 24,235 … (56 distinct)

<!-- LCA_Worksites_FY2025_Q4.xlsx: 897,289 rows x 22 cols -->
#### Sample Data (LCA_Worksites_FY2025_Q4.xlsx, 5 rows, transposed)

| column | row 1 | row 2 | row 3 | row 4 | row 5 |
|---|---|---|---|---|---|
| CASE_NUMBER | I-200-25083-799692 | I-200-25013-614522 | I-200-25157-064786 | I-200-25262-320798 | I-200-25162-080376 |
| WORKSITE_WORKERS | 1 | 1 | 1 | 1 | 1 |
| SECONDARY_ENTITY | N | Y | Y | Y | N |
| WORKSITE_CITY | Hillsborough | San Jose | Irving | Anna | Lake Hiawatha |
| WORKSITE_COUNTY | SOMERSET | SANTA CLARA | DALLAS |  | MORRIS |
| WORKSITE_STATE | NEW JERSEY | CALIFORNIA | TEXAS | TEXAS | NEW JERSEY |
| WORKSITE_POSTAL_CODE | 8844 | 95112 | 75038 | 75409 | 7034 |
| WAGE_RATE_OF_PAY_FROM | 170373 | 120360 | 86000 | 113818 | 130978 |
| WAGE_RATE_OF_PAY_TO |  |  |  | 113819 |  |
| WAGE_UNIT_OF_PAY | Year | Year | Year | Year | Year |
| PREVAILING_WAGE | 170373 | 92955 | 85530 | 113818 | 121514 |
| PW_UNIT_OF_PAY | Year | Year | Year | Year | Year |
| PW_WAGE_LEVEL | IV | I | II | II | III |
| PW_OES_YEAR | 7/1/2024 - 6/30/2025 | 7/1/2024 - 6/30/2025 | 7/1/2024 - 6/30/2025 | 7/1/2025 - 6/30/2026 | 7/1/2024 - 6/30/2025 |
| PW_OTHER_SOURCE |  |  |  |  |  |

#### Null Counts (LCA_Worksites_FY2025_Q4.xlsx)

| Column | Nulls | Share |
|---|---|---|
| `CASE_NUMBER` | 0 | 0.0% |
| `WORKSITE_WORKERS` | 8 | 0.0% |
| `SECONDARY_ENTITY` | 0 | 0.0% |
| `SECONDARY_ENTITY_BUSINESS_NAME` | 744,725 | 83.0% |
| `WORKSITE_ADDRESS1` | 0 | 0.0% |
| `WORKSITE_ADDRESS2` | 614,230 | 68.5% |
| `WORKSITE_CITY` | 0 | 0.0% |
| `WORKSITE_COUNTY` | 161,036 | 17.9% |
| `WORKSITE_STATE` | 0 | 0.0% |
| `WORKSITE_POSTAL_CODE` | 0 | 0.0% |
| `WAGE_RATE_OF_PAY_FROM` | 0 | 0.0% |
| `WAGE_RATE_OF_PAY_TO` | 603,699 | 67.3% |
| `WAGE_UNIT_OF_PAY` | 0 | 0.0% |
| `PREVAILING_WAGE` | 0 | 0.0% |
| `PW_UNIT_OF_PAY` | 0 | 0.0% |
| `PW_TRACKING_NUMBER` | 896,060 | 99.9% |
| `PW_WAGE_LEVEL` | 73,304 | 8.2% |
| `PW_OES_YEAR` | 73,304 | 8.2% |
| `PW_OTHER_SOURCE` | 825,214 | 92.0% |
| `PW_OTHER_YEAR` | 825,214 | 92.0% |
| `PW_SURVEY_PUBLISHER` | 837,491 | 93.3% |
| `PW_SURVEY_NAME` | 837,494 | 93.3% |

`WORKSITE_COUNTY` 17.9% NULL nationally is the Q4 blackout again (0.03% in FY2020,
0 in FY2021–FY2024 and FY2026 Q3).

#### Categorical Columns (LCA_Worksites_FY2025_Q4.xlsx)

- `SECONDARY_ENTITY`: `N` 744,725, `Y` 152,564
- `WAGE_UNIT_OF_PAY`: `Year` 834,842, `Hour` 59,766, `Month` 1,562, `Week` 647, `Bi-Weekly` 472
- `PW_UNIT_OF_PAY`: `Year` 834,842, `Hour` 59,766, `Month` 1,562, `Week` 647, `Bi-Weekly` 472
- `PW_WAGE_LEVEL`: `II` 336,844, `III` 175,415, `I` 158,275, `IV` 147,770, `NULL` 73,304, `N/A` 5,681
- `PW_OTHER_SOURCE`: `NULL` 825,214, `Survey` 59,782, `CBA` 12,115, `SCA` 99, `DBA` 79
- `WORKSITE_STATE`: `CALIFORNIA` 164,207, `TEXAS` 134,230, `NEW YORK` 70,506, `WASHINGTON` 51,632, `NEW JERSEY` 51,277, `ILLINOIS` 38,766, `GEORGIA` 34,345, `NORTH CAROLINA` 33,897, `MASSACHUSETTS` 33,173, `FLORIDA` 28,975 … (55 distinct)

## Record-layout and selected-statistics PDFs

All 21 PDFs are text-extractable (`pdftotext -layout`; 1–4 pages, no scans). The
disclosure record layouts (FY20, FY2021, FY2022_Q4 … FY2026_Q3) list every field with
its form item and valid values — 96 / 96 / 96 / 96 / 97 / 98 / 98 fields, matching the
workbook column counts — and state the "Reporting Period" that defines the fiscal year
on the determination date; they also say the attorney's FEIN and bar number are
withheld as PII. The seven worksites layouts list the same 22 fields and note that the
filing system accepts up to ten worksites per application. The selected-statistics PDFs
are one-page dashboards: applications received and processed by quarter (certified /
denied / withdrawn), positions requested and certified by quarter, "processed timely",
top-10 states of employment, top-10 occupations (SOC) and top-10 employers (by FEIN) by
positions certified, "Data as of September 30, YYYY" (June 30, 2026 for FY2026 Q3).
They are the audit source for the cross-check table and are otherwise not ETL inputs.

<!-- geocode:begin -->
## Census Geocoder worksite addresses (`census_geocoder_worksites.csv`)

Added 2026-09-24. **Not a DOL file**: the Census Bureau Geocoder's answer for every
distinct Georgia first-worksite address in the disclosure workbooks above, written by
`uv run python -m src.etl.immigration.dol_oflc.geocode_worksites h1b_lca_positions` (batch
endpoint `https://geocoding.geo.census.gov/geocoder/geographies/addressbatch`, benchmark
`Public_AR_Current`, vintage `Census2020_Current`). Only the street, city, state (`GA`)
and 5-digit ZIP were sent - no case number, employer or person field; the request id is
a hash of the address. A rerun sends only addresses not yet in the file and never
re-asks or changes an existing row.

- Rows: **32,919** (8.1 MB), one per distinct address key `STREET|CITY|ZIP5`
  (upper-cased, delimiters removed, whitespace collapsed); 32,385 geocoded on
  2026-09-24, 534 on 2026-09-26.
  Since 2026-09-26 the street in the key, and in the request, is
  `_oflc_shared.geocoder_street`: a line DOL wrote with a name, a unit block, a list
  marker or a run-in number before the house number (`HOME OFFICE: 123 MAIN ST`,
  `SUITE 200 1105 LAKEWOOD PARKWAY`, `#400 1725 WINDWARD CONCOURSE`,
  `1001WINDWARD CONCOURSE`) is sent from its house number on; every other line is sent
  as written. The earlier spellings' rows stay in the file, unused (1,251 rows).
- Match results: Match/Exact 18,565, Match/Non_Exact 8,978, No_Match 5,105, Tie 271.
- Columns: `address_key`, `geocode_id` (the request id), `street`, `city`, `zip5` (the
  request); `match`, `match_type`, `matched_address`, `coordinates` (lon,lat),
  `tiger_line_id`, `tiger_side`, `state_fips`, `county_fips3`, `tract`, `block` (the
  geocoder's response verbatim, blank after a No_Match or Tie); `benchmark`, `vintage`,
  `geocoded_on`. All strings.
- Use (`_oflc_shared.place_by_certain_address`): a match is **certain** when it is
  `Match`, the matched address carries the request's ZIP, it is `Exact` or its house
  number and street equal the request's after USPS abbreviation folding (the line
  read from its house number on - `read_street_line`, past a leading name or unit
  block, never a range or list of house numbers such as `13824-14982 SR 112`; unit
  designators, `APARTMENT` among them, parenthetical notes and trailing directionals
  set aside; highways
  written one way - `GA-52`, `SR 52`, `Hwy 52` match `STATE RTE 52`), and it lies in
  Georgia. A certain address county fills a blank DOL county, and replaces a different
  DOL county only when a second sign agrees DOL is wrong: DOL's county holds under 5%
  of the worksite ZIP's 2020 population, or the geocoded point lies at least 500 m
  from DOL's county (measured against `tl_2020_13_county20.zip`, below). A match whose
  trailing quadrant conflicts (DOL's `NW` for the geocoder's `SE`) counts only with
  the ZIP test. Addresses whose geocode independent records contradict are excluded
  (`ADDRESS_GEOCODE_EXCLUSIONS`). Otherwise DOL's county is kept (disputed). An
  address the geocoder cannot match (or matches in a county the records contradict)
  whose county the county's own tax-parcel or address-point records settle
  (`ADDRESS_COUNTY_PINS`, added 2026-09-26; 64 entries, parcel IDs in the code) takes
  that county whatever DOL wrote. So does a landmark site whose county parcel is not
  indexed under DOL's street text but was found by owner name or map location, with its
  parcel ID and the layer queried recorded and the county corroborated by an
  independent source (`ADDRESS_SITE_PINS`, added 2026-09-26; 10 entries: the Qcells
  plant in Bartow, CNN Center and its Omni hotel in Fulton, Emory University Hospital
  in DeKalb).
- Gold role: none directly. No column reaches gold; the address only decides
  `county_fips`. The transform fails if a Georgia address is missing from the file
  (new bronze must be geocoded first).

### County boundaries (`tl_2020_13_county20.zip`)

Added 2026-09-24. U.S. Census Bureau 2020 TIGER/Line county boundaries for Georgia
(the redistricting-data release, full resolution): a zipped ESRI shapefile, 159
polygons, `GEOID20` = 5-digit county FIPS, NAD83 (EPSG:4269). Source:
`https://www2.census.gov/geo/tiger/TIGER2020PL/STATE/13_GEORGIA/13/tl_2020_13_county20.zip`,
fetched once by `geocode_worksites.py`. The transform measures, with DuckDB spatial in
CONUS Albers (EPSG:5070), how far each geocoded point lies from DOL's stated county
(`_oflc_shared.geocode_county_distances`). Gold role: none.
<!-- geocode:end -->

## Detail levels

- **Georgia rows are identified by `WORKSITE_STATE = 'GA'`** on the disclosure file
  (the first worksite; DOL's state-of-employment statistic uses it, verified). The
  worksites files spell the state out (`GEORGIA`), so a Georgia filter there must use
  the full name.
- **State** grain: `WORKSITE_STATE` (2-letter; 55 values incl. DC and the territories
  PR, GU, VI, MP, PW; NULL on a few rows). **County** grain: `WORKSITE_COUNTY` — a county
  **name**, mixed case, with a ` COUNTY` suffix on most FY2026 Q3 rows and a few earlier
  ones, misspelled (`FORSYTHE`) or stray (`GEORGIA`) on 45 rows, and **NULL on 3,673 of
  4,341 Georgia rows in FY2025 Q4** (the whole July–September 2025 quarter; the FY2025
  year loses 16% of its Georgia positions at county grain without a fallback). Map to
  `county_fips` through `src/utils/crosswalks.add_county_fips()`; `WORKSITE_POSTAL_CODE`
  and `WORKSITE_CITY` are never NULL and are the fallback (ETL consideration 6).
- Multi-worksite applications (38% of Georgia certified rows in FY2025;
  `TOTAL_WORKSITE_LOCATIONS` 2–10)
  list further sites in the worksites file; an application is placed **once**, at its
  first worksite, so county rows never double-count. About 3,400 applications a year
  list a Georgia worksite behind a non-Georgia first worksite and are invisible to a
  first-worksite view; the worksites file can only say they exist.
- No aggregate/summary rows exist in any file; every row is one application or one
  worksite.

## Year representation

- Federal fiscal year and quarter from the filename token (`FY2020_Q1` …
  `FY2026_Q3`), defined on `DECISION_DATE` (verified per file). A finished year =
  union of its four quarter files, deduplicated by `CASE_NUMBER` (latest
  `DECISION_DATE`). No calendar-year or month grain is intended: the domain rule for
  work-visa topics is fiscal `year`, no `month`, and the contract must say `year` is a
  federal fiscal year (Oct 1 – Sep 30) so a user does not compare it with a
  calendar-year figure.
- FY2026 Q3 = decisions dated 2025-10-01 → 2026-06-30 in one cumulative file (only
  1,459 determinations in October 2025 because of the federal shutdown). It is a partial
  year and will be superseded by four quarter files, one under the same basename.
- `BEGIN_DATE` / `END_DATE` (the employment period, up to three years) and
  `RECEIVED_DATE` straddle years freely; the platform's year is the determination year,
  which is what DOL tabulates. `ORIGINAL_CERT_DATE` is used only to classify
  `Certified - Withdrawn` rows (Cross-check).

## ETL Considerations

1. **Union the quarter files per fiscal year and deduplicate by `CASE_NUMBER`, keeping
   the row with the latest `DECISION_DATE` (ties → the later quarter).** FY2021 Q2/Q3
   and FY2023 Q2 are cumulative year-to-date files, FY2025's slices repeat 1,731
   re-determined cases, and FY2020/FY2022/FY2024 are clean; the rule is the same for
   all and reproduces DOL's application counts. Log the union → distinct drop per year
   on the manifest (FY2021: 826,305 → 528,902). Read one file at a time — the transform
   must not hold several 100–400k-row workbooks at once.
2. **Positions certified — DOL's definition, verified every year**:
   `num_positions_certified = Σ TOTAL_WORKER_POSITIONS` over rows where
   `CASE_STATUS = 'Certified'`, plus rows where `CASE_STATUS = 'Certified - Withdrawn'`
   and `ORIGINAL_CERT_DATE` is inside the fiscal year. `num_positions_requested` = Σ over
   all rows except `Certified - Withdrawn` rows whose `ORIGINAL_CERT_DATE` precedes the
   fiscal year. `num_applications` / `num_applications_certified` count rows on the same
   bases. `share_certified` = certified / requested (`metric_component`
   numerator/denominator). A `case_status` categorical should carry DOL's four buckets
   (`certified`, `certified_withdrawn`, `withdrawn`, `denied`) with the `(Expired)`-style
   folding not needed; if a `certified_withdrawn` row is split by the original-cert rule,
   publish the *DOL* bucket (certified this year vs withdrawn) so the state total matches
   the PDF, and say so in `limitations`.
3. **Fiscal year from the filename**, not from `DECISION_DATE` per row (they agree, but
   the file is the unit of publication). Parse `FY(\d{4})_Q([1-4])` and reject a file
   without it.
4. **Georgia filter**: `WORKSITE_STATE = 'GA'` on the disclosure file; `'GEORGIA'` on
   the worksites file. Never derive geography from `EMPLOYER_*`, `EMPLOYER_POC_*`,
   `AGENT_ATTORNEY_*` or `PREPARER_*` addresses; `EMPLOYER_COUNTRY = 'GEORGIA'` is the
   country (462 rows across the files).
5. **County-name normalization**: upper-case, strip a trailing ` COUNTY` (FY2026 Q3:
   `FULTON COUNTY`; sporadic earlier), map `De Kalb` → DeKalb (already in
   `COUNTY_NAME_OVERRIDES`), and add a topic-local override `FORSYTHE` → Forsyth (43
   rows, FY2020 Q1). `GEORGIA` (2 rows) → NULL, logged. Unmatched names must fail
   loudly through `add_county_fips` (no silent NULLing of a Georgia county).
6. **The FY2025 Q4 county blackout**: `WORKSITE_COUNTY` is NULL on 3,673 of the 4,341
   Georgia rows decided 2025-07-01 → 09-30 (3,607 certified rows, 4,282 positions, 16% of
   the year); the worksites file has the same gap. City and ZIP are complete.
   Recommended: recover the county from `WORKSITE_POSTAL_CODE` through the repo's
   `data/gold/crosswalks/ga_census_crosswalk.parquet` (`zip` → `county`, 750 Georgia
   ZIPs), assigning each ZIP its population-dominant county (`population_2020`): 3,650
   of the 3,673 rows have a crosswalk ZIP (the 23 others carry out-of-state or invalid
   ZIPs and stay NULL); on FY2025 Q3 rows where both are present the ZIP-dominant county
   agrees with the stated county **93.6%** of the time (402 of the 750 ZIPs straddle a
   county line; 472 of the blackout rows sit in ZIPs where the dominant county holds
   under 80% of the ZIP's population). Log the recovered count on the manifest and state
   the ~6% misassignment risk in `limitations`; the alternative — publishing FY2025
   county rows 16% short — is worse. Re-check when DOL re-issues the FY2025 files.
7. **Column-name variants** (map to one gold name): `H-1B_DEPENDENT` /
   `H1B_DEPENDENT` / `H_1B_DEPENDENT`; `EMPLOYER_POC_ADDRESS1/2` /
   `EMPLOYER_POC_ADDRESS_1/_2`. `EMPLOYER_FEIN` (FY2024+) and `LAWFIRM_BUSINESS_FEIN`
   (FY2025 Q2+) are absent earlier. Use `detect_era_by_columns` and guard every
   expected column explicitly; normalize names by dropping `-`/`_` before matching the
   dependent flag.
8. **Value vocabularies change at FY2021 Q2**: `Y`/`N`/`N/A` → `Yes`/`No`/`N/A` on
   every attestation flag except `FULL_TIME_POSITION` (always `Y`/`N`) and the worksites
   file's `SECONDARY_ENTITY` (always `Y`/`N`); `STATUTORY_BASIS` `WAGE`/`BOTH`/`DEGREE`
   → `Wage`/`Both`/`Degree` (FY2021 Q1) → long phrases; `PW_OTHER_SOURCE` loses
   `OES`/`SURVEY`/`PWD` after FY2020 (`OES` = employer independently used OES, which
   later files express as a NULL source with a wage level); `PW_WAGE_LEVEL` `V` (21
   rows) → treat as unmapped/NULL. The manifest must enumerate every raw value.
9. **SOC vocabulary**: 2010 SOC codes through FY2022 (`15-1132.00` Software Developers,
   Applications; `15-1121.00`; `15-1133.00`; `15-1199.xx`), 2018 SOC from FY2022
   (`15-1252.00`, `15-1211.00`, `15-1299.08/09`, `15-1253.00`), both in the FY2022
   files; suffixes vary (`15-1132` vs `15-1132.00`; O*NET `.08`). A `soc_occupation`
   categorical needs a 2010→2018 crosswalk for the top codes (Software Developers,
   Applications + Systems Software → Software Developers; Computer Systems Analysts
   `15-1121` → `15-1211`) and titles from a lookup, not the file (598–879 title spellings
   per file). Recommended: a small `occupation_group` (software developers; other
   computer occupations; engineers; business/finance; education/health; other) + `all`.
10. **Numeric columns are typed inconsistently across files** (integers in some,
    floats or strings in others; `NEW_EMPLOYMENT`… are integer counts stored as text).
    Cast explicitly with `strict=False` and log non-numeric residue (none was found in
    the metric columns).
11. **Dates** are Excel serials in the workbook (`43739`), typed as datetimes by
    openpyxl/fastexcel; `RECEIVED_DATE` carries no time component. Convert
    `DECISION_DATE` to a date. No unparseable dates in any file.
12. **Reader quirks**: `#NAME?` error cells (1–5 per workbook, free-text columns only)
    make fastexcel raise `CalamineCellError`; force those columns to string
    (`read_options={"dtypes": {...: "string"}}`) or read everything as string. The
    `<dimension>` ranges of nine files include 0.4–0.9 M trailing empty rows — an
    openpyxl `iter_rows()` over `max_row` or a fastexcel load of the declared height
    yields hundreds of thousands of all-NULL rows; drop rows with NULL `CASE_NUMBER`.
    DuckDB's `read_xlsx(..., all_varchar=true)` (default `stop_at_empty=true`) streams a
    250 MB workbook in under 30 s within 0.6 GB and stops exactly at the data's end
    (verified with `stop_at_empty=false`); it is the recommended reader for these files
    — never `pl.read_excel` on the 250–290 MB workbooks (`FY2021_Q3`, `FY2026_Q3`).
13. **`PW_OES_YEAR` holds the empty string** `''` (not NULL) on 4–10% of rows in 14 of
    the 25 files (FY2020 Q2–Q4, FY2023 Q2 – FY2025 Q1, FY2025 Q3 – FY2026 Q3); the
    other files use NULL. Treat `''` as NULL everywhere.
14. **Wage outliers**: `WAGE_RATE_OF_PAY_FROM` reaches 15,498,100 (FY2025 Q4) and
    1,111,111,111 (FY2026 Q3) — typos; 105 hourly wages above $500 and a few annual
    wages below $20,000 in FY2025 Q4. A wage metric must filter `WAGE_UNIT_OF_PAY =
    'Year'`, use the median (or NULL implausible values per §4b: annual < $15,000 or >
    $2,000,000 → NULL, logged), and weight by positions if a mean is wanted. Wages are
    the first worksite's; `WAGE_RATE_OF_PAY_TO` is NULL on two thirds of rows.
15. **`TOTAL_WORKER_POSITIONS` versus `WORKSITE_WORKERS`**: equal on 99.98% of rows;
    use `TOTAL_WORKER_POSITIONS` (DOL's basis). Never sum the worksites file's
    `WORKSITE_WORKERS` (ETL consideration 17).
16. **Re-determined cases across years**: a case certified in FY N and withdrawn in FY
    N+1 appears in both years' files (8.6–13.2k cases a year). Publish each year's
    determination as DOL does (consideration 2); no cross-year dedup.
17. **Worksites files are optional inputs**: complete for FY2022–FY2025 (FY2020–FY2021
    cover certified cases only; FY2026 Q3 is incomplete), state spelled out, county
    present but with the FY2025 Q4 gap, ZIP leading zeros dropped. Use them, if at all,
    for a `has_secondary_georgia_worksite` flag or a future worksite-level topic; their
    FY2024/FY2025 files also contain next-year cases (9,604 / 8,872), which a join on
    `CASE_NUMBER` to the year's deduplicated disclosure set excludes naturally.
18. **PII and free text stay in bronze**: employer, point-of-contact, attorney, agent
    and preparer names, emails, phones, addresses and FEINs; job titles; survey names.
    None of it reaches gold (names/labels are forbidden fact columns).
19. **Disclosure control**: rows are applications, not people — the domain's
    person-level suppression does not apply. Add `h1b_lca_positions` to
    `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]` with the reason
    "DOL certified positions; rows are LCAs (job slots), employer-level public records".
    Small county counts are publishable.
20. **Georgia scale**: 18–23k applications and 25–31k certified positions a year;
    98–119 county spellings, ~100 distinct counties, per year; a complete county × year
    grid with zeros is the right county shape. Fulton alone is 57–67% of the positions with
    a known county; 68–81% of Georgia positions are SOC 15-xxxx computer occupations.
21. **FY2026 Q3 partial year**: publish only with the contract's partial-year limitation
    (and the shutdown gap in October 2025), or wait for Q4. When the Q4 release lands,
    `--force` the FY2026 files, delete the year-to-date file deliberately, and re-run
    this analysis; the freshness gate will flag the change.
22. **Selected statistics are audit inputs only** (PDFs); the transform does not read
    them, but the data review should re-run the Georgia total against the PDF for every
    year with the rule in consideration 2, as done above.
23. **An LCA is not a visa issuance**: the contract's `description`/`limitations` must
    say certified positions are employer attestations approved by DOL before a USCIS
    petition and the cap lottery, that one worker can generate several LCAs (job
    changes, amendments, extensions), and that DOL counts a `Certified - Withdrawn`
    case as certified in the year of its original certification.

## Gold Schema Classification

Single family (`h1b_lca_positions`). Grain: `year` (federal FY) × geography
(`county_fips`; state rows NULL) × `case_status` (optionally × `visa_class` and/or
`occupation_group`), with `all` totals.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename `FY####_Q#`) | fact_key | `year` | Federal fiscal year from the filename; quarter files unioned and deduplicated; equals the FY of `DECISION_DATE` |
| `WORKSITE_STATE` | fact_key (filter) | — | Rows kept where `= 'GA'`; not stored (state rows have NULL `county_fips`) |
| `WORKSITE_COUNTY` (+ `WORKSITE_POSTAL_CODE` as fallback) | fact_key | `county_fips` | Name → FIPS via `add_county_fips`; upper-case, strip ` COUNTY`, `FORSYTHE` override; ZIP-dominant county for the FY2025 Q4 NULLs |
| `CASE_STATUS` (+ `ORIGINAL_CERT_DATE`) | fact_categorical | `case_status` | `certified` / `certified_withdrawn` / `withdrawn` / `denied` (+ `all`), on DOL's original-certification rule |
| `VISA_CLASS` | fact_categorical | `visa_class` | `h1b` / `h1b1_chile` / `h1b1_singapore` / `e3_australia` (+ `all`); exact 1:1 with the `CASE_NUMBER` prefix |
| `SOC_CODE` | fact_categorical (candidate) | `occupation_group` | Small grouping over 2010 + 2018 SOC codes (+ `all`); title from a lookup, never from `SOC_TITLE` |
| `FULL_TIME_POSITION`, `H_1B_DEPENDENT`, `PW_WAGE_LEVEL`, `SECONDARY_ENTITY` | fact_categorical (deferred) | — | Within budget but not proposed for v1; bronze kept |
| `TOTAL_WORKER_POSITIONS` | fact_metric | `num_positions_certified` | **key metric**, `unit: count`; Σ over the DOL certified set (consideration 2) |
| `TOTAL_WORKER_POSITIONS` | fact_metric | `num_positions_requested` | `unit: count`; Σ over the DOL requested set; denominator of `share_certified` |
| (derived) | fact_metric | `share_certified` | certified / requested, `unit: proportion` |
| `CASE_NUMBER` | fact_metric (count) | `num_applications`, `num_applications_certified` | Row counts on the same bases; the id itself is not_in_gold |
| `NEW_EMPLOYMENT`, `CONTINUED_EMPLOYMENT`, `CHANGE_EMPLOYER`, `AMENDED_PETITION`, `CHANGE_PREVIOUS_EMPLOYMENT`, `NEW_CONCURRENT_EMPLOYMENT` | fact_metric (optional) | `num_positions_new_employment`, `num_positions_continued_employment`, `num_positions_change_employer`, … | Subset hierarchy of the certified positions, `unit: count`; or one `petition_basis` categorical instead |
| `WAGE_RATE_OF_PAY_FROM`, `WAGE_UNIT_OF_PAY` | not_in_gold here | — | A separate measure family (§2a): served by `h1b_wage_offers` as `median_annual_wage_offer` (projected by this topic's reader for that sibling; never aggregated here) |
| `PREVAILING_WAGE`, `PW_UNIT_OF_PAY` | not_in_gold | — | Read (projected) only for `h1b_wage_offers`' §4b test; not served |
| `WORKSITE_WORKERS` | not_in_gold | — | Equals the key metric on 99.98% of rows |
| `DECISION_DATE`, `RECEIVED_DATE`, `BEGIN_DATE`, `END_DATE` | not_in_gold | — | `DECISION_DATE` defines the year; no month grain for work-visa topics; could yield an average processing time later |
| `ORIGINAL_CERT_DATE` | not_in_gold (rule input) | — | Classifies `Certified - Withdrawn` rows |
| `TOTAL_WORKSITE_LOCATIONS` | not_in_gold (candidate) | — | Could become a `multi_worksite` flag |
| `EMPLOYER_NAME`, `TRADE_NAME_DBA`, `EMPLOYER_ADDRESS*`, `EMPLOYER_CITY/STATE/POSTAL_CODE/COUNTRY/PROVINCE/PHONE*`, `EMPLOYER_FEIN`, `NAICS_CODE` | not_in_gold | — | Employer identity/address (not a worksite); `NAICS_CODE` could become an `industry` categorical later |
| `EMPLOYER_POC_*`, `AGENT_REPRESENTING_EMPLOYER`, `AGENT_ATTORNEY_*`, `LAWFIRM_*`, `STATE_OF_HIGHEST_COURT`, `NAME_OF_HIGHEST_STATE_COURT`, `PREPARER_*` | not_in_gold | — | Personal/contact data and representation |
| `JOB_TITLE`, `SOC_TITLE`, `SECONDARY_ENTITY_BUSINESS_NAME`, `WORKSITE_ADDRESS1/2`, `WORKSITE_CITY`, `WORKSITE_POSTAL_CODE` | not_in_gold | — | Labels and street-level location (ZIP is the county fallback only) |
| `WAGE_RATE_OF_PAY_TO`, `PW_TRACKING_NUMBER`, `PW_OES_YEAR`, `PW_OTHER_SOURCE`, `PW_OTHER_YEAR`, `PW_SURVEY_PUBLISHER`, `PW_SURVEY_NAME` | not_in_gold | — | Prevailing-wage provenance |
| `AGREE_TO_LC_STATEMENT`, `WILLFUL_VIOLATOR`, `SUPPORT_H1B`, `STATUTORY_BASIS`, `APPENDIX_A_ATTACHED`, `PUBLIC_DISCLOSURE` | not_in_gold | — | Attestation flags; constant or near-constant (`WILLFUL_VIOLATOR = Yes` on 40–90 rows a file) |
| Worksites file (all columns) | not_in_gold | — | Not read here. The LCAs whose first worksite is outside Georgia but list a Georgia site are the sibling topic `h1b_lca_secondary_worksites` (2026-09-26); not additive |
| Record-layout and selected-statistics PDFs | not_in_gold | — | Documentation and audit references |
