# h1b_lca_secondary_worksites — Bronze Data Structure

> **Shared bronze, plus one file of its own.** The topic reads the labor condition
> application (LCA) program - H-1B, H-1B1 (Chile, Singapore) and E-3 (Australia) -
> disclosure workbooks and `LCA_Worksites` workbooks archived in the sibling
> directory `../h1b_lca_positions/` (fetched by
> `src/etl/immigration/dol_oflc/download.py`), that topic's Census Geocoder answers
> and 2020 TIGER county boundaries, and **this directory's own
> `census_geocoder_worksites.csv`**: the Georgia secondary-worksite addresses the
> sibling's geocode file did not already hold. The checksum table below names every
> file read, the sibling's by relative path, so the freshness gate
> (`scripts/check_bronze_freshness.py immigration dol_oflc h1b_lca_secondary_worksites`)
> pins the exact bytes read here. The disclosure workbooks' layouts, eras, row counts,
> dedup rule and every other source quirk, and the worksites workbooks' layout and
> national profile, are documented once, in
> [`../h1b_lca_positions/bronze-data-structure.md`](../h1b_lca_positions/bronze-data-structure.md)
> (sections "Quarterly-file structure", "Eras" and "`LCA_Worksites` files"); this doc
> covers what this topic adds. The transform reads the disclosure workbooks THROUGH
> `h1b_lca_positions`' reader and rules (file profiles, union and dedup, DOL's counting
> rule, national pins), so every guard of that topic runs here unchanged.

## Overview

- Topic: `h1b_lca_secondary_worksites`
- Source: `dol_oflc` — U.S. Department of Labor, Employment and Training
  Administration, Office of Foreign Labor Certification (OFLC), LCA program disclosure
  data (Form ETA-9035/9035E; one row per application) and the annual LCA worksite
  files (one row per worksite listed on an application)
- Files read: 33 — 24 disclosure workbooks (FY2020-FY2025, four quarters each), 6
  `LCA_Worksites` workbooks (FY2020-FY2025), the sibling's geocode file and county
  boundaries (all in `../h1b_lca_positions/`), and this directory's geocode file
- Not read: the FY2026 Q3 disclosure workbook and `LCA_Worksites_FY_2026_Q3.xlsx`
  (below), the record-layout and selected-statistics PDFs
- Year representation: **federal fiscal year** of DOL's determination (from the
  disclosure filename, asserted on `DECISION_DATE`), FY2020-FY2025; the worksites file
  of the same fiscal year is joined on `CASE_NUMBER`
- Detail levels: **state** (by `occupation_group` x `visa_class`) and **county** (each
  Georgia county where the LCA lists a worksite)
- Percentage scale: none. Counts of LCAs and of positions
- Checksums generated: 2026-09-26

## Source Provenance

See [`../h1b_lca_positions/_provenance.md`](../h1b_lca_positions/_provenance.md) for
the DOL files (https://www.dol.gov/agencies/eta/foreign-labor/performance, retrieved
2026-09-23, scripted fetch) and [`_provenance.md`](_provenance.md) for this directory's
geocode file.

## File Checksums

Generated: 2026-09-26

| File | SHA-256 |
|------|---------|
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2020_Q1.xlsx | 81eadae9c98270ff7ad805f5c18e8bf1f701c89f724d692814f6d9857ac97669 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2020_Q2.xlsx | b6f48f0a34f79cc88d4eab399d88089c8fc96f860bfd5f86efc4f8e4d61877f1 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2020_Q3.xlsx | 7cbe8a317254bbff2a3e50b2895cd0fdf84c0fb082289b9355999ef95ea74030 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2020_Q4.xlsx | a2226a54a083884d640ce203d78e5abd78ecbbdac69002e762816b3324eb4112 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2021_Q1.xlsx | 2c78f5c51a66e92aa32be81e5e8d2b55680cc9e7324ac384f8198ff7398f54ca |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2021_Q2.xlsx | b8d00413afb250e2a9a500ce438c68f4636d50bbf39016174a1dadc9050f5b5a |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2021_Q3.xlsx | 8831a35fd26e02f24442fd256d5ad5b73d136549c151e1fa19ddf3b4f0944c4c |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2021_Q4.xlsx | 02bc4e046a251ce61b6f0790d2f4ff1dc07758ec3a39bee0c6b5d58003840051 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2022_Q1.xlsx | 4bf41232b0fff6805675d11d5504b5cbbc99ce10ae5d5efaa6f603041b670dc5 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2022_Q2.xlsx | fe1b5fa2e7559388df25dc3d1c3d97d8cd80753cd9e4ac9c23791fa15caf9256 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2022_Q3.xlsx | d1b82f549d772d71254933490a573e4bbd6d767245f290b4d4decd1ab6a0a120 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2022_Q4.xlsx | 4b6ee1656fc7f59fb6f4314f3e7a31439c971d06994554b16307bbd96a35618e |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2023_Q1.xlsx | ddd9ef471d50c98c17c9582ecd9206c0145d6b71dcfb94d0c2f01bebf114a5d5 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2023_Q2.xlsx | e97120dbd5f721bf3f200689d652830b8aa11fb37c36ab64423bde5678d3b9c5 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2023_Q3.xlsx | ab4c36b9808c5f594dd5df56f16b59a1da62a2926436c5190d2d62902bb832eb |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2023_Q4.xlsx | a070600b44add357335c159109bd1747e6a683b95acb985e464f0fefbbb5561c |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2024_Q1.xlsx | 7071a06025f54bf639c0fa6a899e2560e5789e9d6ba0ace63372e8c902f32303 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2024_Q2.xlsx | 30546d3b5367534e82912691aaea0b0d0cde34f081a517857f6fd3518040ea24 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2024_Q3.xlsx | bb61afdac6e1f68dba752d3ec39f6cc587de40fcf6326a18b1b8f13083067334 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2024_Q4.xlsx | 23bc116e679e7ff10b9ac947dc4faf7942ae59ef1c3ffb5a10be61c4ae31ba30 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2025_Q1.xlsx | 17c08eccf8b2d543f502553f502b8165d85e3e93d86de6f7dbaed3e87c86911d |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2025_Q2.xlsx | bc5aaf90fa89ee2666757fe8b065ae95a8b40dde785df04adba226b4fb388d30 |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2025_Q3.xlsx | fcabedf38c8cc3036334b7d38981878d29afb3d8ad7455ec12f127ed091a0d5e |
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2025_Q4.xlsx | 81ebf97d471014b91ae685cb7eb505369d7c80af2de67944ddd7531814976370 |
| ../h1b_lca_positions/LCA_FY2020_Worksites.xlsx | 7c7f45589f848f850b20d401c37b6c2c98c92ba1750dbcab4eb5b66baadba18b |
| ../h1b_lca_positions/LCA_Worksites_FY2021.xlsx | 5dc9aa73bee826bcb9e272b8c2ece5b2ba2d9c885f3f7a1da9d1607a580f5870 |
| ../h1b_lca_positions/LCA_Worksites_FY2022_Q4.xlsx | 4041fd43347832dcac96c93b6ef3290a2428a69a65b41b378e6ba389db4cc992 |
| ../h1b_lca_positions/LCA_Worksites_FY2023_Q4.xlsx | d84e9ea0453771eda1c5161f9d5cb0c4ceae08694c5646efd263567def6aa012 |
| ../h1b_lca_positions/LCA_Worksites_FY2024_Q4.xlsx | 1c1466d5dff5c5c94b0b2b5fc66b3254a83d16518f06c0a0ba60b20b6da763d2 |
| ../h1b_lca_positions/LCA_Worksites_FY2025_Q4.xlsx | 87f012902dbadbd14c98be65d498e3ca9ea66490d35b865d171228e538b153d8 |
| ../h1b_lca_positions/census_geocoder_worksites.csv | f6e4b8dd236805c379fcdf0e63b04aab49171b91fabf6148786bb10f2d10f39e |
| ../h1b_lca_positions/tl_2020_13_county20.zip | e73f04b4b56abc2fe8b780994725524000c725ae486a0a7befb7fa087232aaee |
| census_geocoder_worksites.csv | 27e7d346c0b356a7b859559728934bf97973abdcdce51173e8de505af3ec6b67 |

## Why this topic exists

`h1b_lca_positions` counts each LCA once, at its **first** worksite - DOL's own
"state of employment" basis, the basis of DOL's published state figures. An LCA
filed for a job whose first worksite is in, say, Texas but which also lists a client
site in Alpharetta is therefore absent from Georgia's count. The `LCA_Worksites`
files are the only place those Georgia sites are visible. This topic counts them:
**DOL-certified LCAs whose first worksite is outside Georgia and that list at least
one Georgia worksite** - 1,966 to 4,297 a year. Its LCAs and `h1b_lca_positions`'
never overlap.

## The worksites workbooks, as read here

Layout (one era, 22 columns, identical in every file; the sibling doc lists them and
profiles each file). The transform asserts the header equals the 22-column list and
projects eight columns - `CASE_NUMBER`, `WORKSITE_WORKERS`, `SECONDARY_ENTITY`,
`WORKSITE_ADDRESS1`, `WORKSITE_CITY`, `WORKSITE_COUNTY`, `WORKSITE_STATE`,
`WORKSITE_POSTAL_CODE` - through DuckDB `read_xlsx(all_varchar, stop_at_empty)` into a
cached parquet (about 10 s a file). The secondary entity's business name, the second
address line and every wage field are never projected.

| File | Rows | Cases | GA rows (`WORKSITE_STATE = 'GEORGIA'`) | GA cases |
|---|---|---|---|---|
| `LCA_FY2020_Worksites.xlsx` | 685,327 | 549,531 | 24,235 | 20,653 |
| `LCA_Worksites_FY2021.xlsx` | 785,881 | 523,692 | 27,475 | 21,381 |
| `LCA_Worksites_FY2022_Q4.xlsx` | 936,558 | 626,084 | 35,334 | 27,930 |
| `LCA_Worksites_FY2023_Q4.xlsx` | 803,849 | 543,572 | 31,323 | 24,741 |
| `LCA_Worksites_FY2024_Q4.xlsx` | 841,561 | 570,641 | 34,543 | 26,642 |
| `LCA_Worksites_FY2025_Q4.xlsx` | 897,289 | 603,693 | 34,345 | 26,025 |

(Pinned in `EXPECTED_WORKSITES_PROFILE`; every row has a `CASE_NUMBER`; the state is
always spelled `GEORGIA` - no padded or abbreviated variant.)

**Coverage of certified LCAs.** Each fiscal year's certified LCAs (DOL's rule, from
the deduplicated disclosure files) joined to the same year's worksites file:

| FY | DOL-certified LCAs (national) | with worksites rows | missing |
|---|---|---|---|
| 2020 | 558,626 | 549,531 | 9,095 (1.6%) |
| 2021 | 507,235 | 507,235 | 0 |
| 2022 | 590,326 | 590,326 | 0 |
| 2023 | 508,103 | 508,095 | 8 |
| 2024 | 524,612 | 524,612 | 0 |
| 2025 | 561,507 | 561,507 | 0 |

A Georgia secondary site on one of FY2020's 9,095 cannot be seen. The FY2020 file also
carries no withdrawn or denied cases, and
FY2021's only some, which is why the topic counts certified LCAs only. The FY2024 and
FY2025 files also carry cases DOL decided in the next fiscal year (445 and 406 of their
Georgia-listing cases); joined by year, those count in the year DOL decided them.

**FY2020 is not comparable with later years (multi-worksite filings).** A Georgia
secondary worksite exists only on an LCA listing two or more worksites, and DOL's FY2020
filings list them far less often - the file is complete for what was filed (the raw
FY2020 Q1 `TOTAL_WORKSITE_LOCATIONS` is `1` on 88,105 cases, and worksites rows equal the
declared count), so this is filing practice, not a gap in the extract. Pinned in
`EXPECTED_MULTI_SITE`:

| FY | certified LCAs with worksites rows | listing 2+ worksites | share |
|---|---|---|---|
| 2020 | 549,531 | 108,347 | 19.7% |
| 2021 | 507,235 | 221,716 | 43.7% |
| 2022 | 590,326 | 253,482 | 42.9% |
| 2023 | 508,095 | 205,202 | 40.4% |
| 2024 | 524,612 | 207,835 | 39.6% |
| 2025 | 561,507 | 223,586 | 39.8% |

By FY2020 decision month the share is 9.3-11.0% October 2019 - March 2020, then 16.6%
(April), 22.3%, 24.6%, 33.3%, 39.3% and 41.3% (September); every FY2021 month is 38-48%.
Georgia secondary LCAs per 10,000 certified LCAs nationally: FY2020 35.2, FY2021 59.9,
FY2022 72.8, FY2023 64.8, FY2024 63.8, FY2025 56.9. The FY2020 to FY2021 rise is
therefore mostly this filing change; the contract says so in its first sentences. (Why
the filings changed is not in the data; a change in DOL's form or filing system during
FY2020 is a guess.)

**Row order is not the listing order.** Rows of one case are contiguous in FY2020-FY2024
(not in FY2025), but the first row is the disclosure file's first worksite on only
52-58% of multi-site cases - no better than chance for a two-site case. There is no
recoverable "first Georgia worksite".

**Workers per site repeat the LCA's total.** `WORKSITE_WORKERS` on the Georgia row of
an LCA with one Georgia site equals the LCA's `TOTAL_WORKER_POSITIONS` on 18,415 of
18,450 such LCAs (99.8%): DOL lists the full position count at every site. The Georgia
share of an LCA's positions cannot be separated.

**FY2026 is not read.** `LCA_Worksites_FY_2026_Q3.xlsx` holds rows for 336,023 of the
437,496 FY2026 Q3 cases (77%); 82,262 certified single-site cases have no row and 36,805
cases lack their first worksite (sibling doc). Neither it nor the FY2026 Q3 disclosure
workbook is read; FY2026 waits for DOL's full-year files.

## Georgia secondary worksites, by fiscal year (measured by the transform)

Certified LCAs whose first worksite (disclosure `WORKSITE_STATE`) is not `GA` and that
have at least one `GEORGIA` row in the same year's worksites file. No such LCA has a
blank first-worksite state.

| FY | Georgia-listing cases in the file | certified this FY | first worksite in GA (sibling's) | **first worksite elsewhere (this topic)** | positions certified on them | their Georgia rows | in 2+ GA counties |
|---|---|---|---|---|---|---|---|
| 2020 | 20,653 | 20,653 | 18,687 | **1,966** | 4,068 | 2,082 | 61 |
| 2021 | 21,381 | 20,748 | 17,708 | **3,040** | 3,833 | 3,120 | 49 |
| 2022 | 27,930 | 26,541 | 22,244 | **4,297** | 5,274 | 4,459 | 87 |
| 2023 | 24,741 | 23,252 | 19,958 | **3,294** | 4,122 | 3,400 | 61 |
| 2024 | 26,642 | 24,653 | 21,306 | **3,347** | 3,600 | 3,478 | 81 |
| 2025 | 26,025 | 24,337 | 21,141 | **3,196** | 3,494 | 3,341 | 77 |

(Counties after placement; `EXPECTED_SECONDARY` and `EXPECTED_MULTI_COUNTY` pin them.)
Across the six years: 19,140 LCAs; 18,450 list one Georgia row, 649 two, 33 three, 7
four, 1 five; 18,271 are for one position and the largest for 70. 4,177 place their
Georgia workers with a secondary entity (`SECONDARY_ENTITY = Y`, a client's site).
First worksites: Texas 2,883, California 2,495, Illinois 1,751, North Carolina 1,103,
New Jersey 1,019, Minnesota 939, Florida 878, Washington 841, Virginia 788,
Pennsylvania 738. Occupation (all years): software developers 10,191, other computer
and mathematical 5,627, architecture and engineering 1,359 (419 in FY2024 and 554 in
FY2025, up from 46-144), management/business/finance 1,570, other 355, education and
health 38. Visa program: H-1B 18,875, E-3 228, H-1B1 Chile 33, H-1B1 Singapore 4.

The largest counties by LCA-county pairs (all years): Fulton 9,567, Forsyth 3,498,
DeKalb 1,456, Gwinnett 1,377, Newton 1,253 (almost all Covington 30014, DOL-stated
and confirmed by the geocoder), Cobb 1,238, Cherokee 174, Clayton 131.

## County of each Georgia worksite

The sibling's chain, applied to every Georgia worksite row: `WORKSITE_COUNTY` (upper
case, no suffix; 82 distinct keys, all resolving - no `FORSYTHE` / `GEORGIA`
spellings) -> `add_georgia_county_fips` -> the street-address rule
(`place_by_certain_address`, over the sibling's and this directory's geocode files,
distances against the sibling's TIGER boundaries; an address the geocoder cannot match
whose county the county's own tax-parcel records settle - `ADDRESS_COUNTY_PINS`, added
2026-09-26, or for a landmark site a parcel found by owner name or map location -
`ADDRESS_SITE_PINS` - takes that county) -> the certain-only ZIP override for rows the address
did not settle -> for a blank county, the ZIP's population-dominant county.

| FY | address overrode DOL | address placed a blank | confirmed | disputed (DOL kept) | uncertain | ZIP override / known conflicts |
|---|---|---|---|---|---|---|
| 2020 | 97 | 0 | 1,668 | 14 | 303 | 2 / 9 |
| 2021 | 218 | 0 | 2,386 | 45 | 471 | 0 / 4 |
| 2022 | 256 | 0 | 3,517 | 28 | 658 | 1 / 6 |
| 2023 | 200 | 0 | 2,698 | 23 | 479 | 1 / 6 |
| 2024 | 164 | 0 | 2,891 | 34 | 389 | 2 / 5 |
| 2025 | 110 | 438 | 2,266 | 24 | 503 | 2 / 4 |

The first three columns include the 580 rows the pins settle (130 moved from DOL's
county, 18 blanks filled, 432 DOL counties confirmed), at 5400 Laurel Springs Pkwy,
6110 McFarland Station Dr, the other pinned office complexes and (2026-09-26) the
landmark sites. The 2026-09-26 street parser (`read_street_line`) settled 185 more
formerly uncertain rows (162 confirmed, 15 moved, 5 placed, 3 disputed).

DOL left the county blank on 532 FY2025 Georgia rows (its fourth-quarter blackout):
438 are placed by their street address (18 of them by a pin), 92 from the ZIP (36 in
ZIPs that straddle a county line), and 2 cannot be placed (ZIP 30320 - the airport's
unique ZIP, not a ZCTA); those 2 LCAs count at state grain only. The row with ZIP 31999
(Aflac's own ZIP, not a ZCTA) is pinned to Muscogee at 1932 Wynnton Rd. The 2026-09-26
sweep for certain geocodes whose county holds none of the worksite ZIP's population
finds one row here (4849 Massachusetts Blvd, ZIP 30337: disputed, DOL's Fulton kept).

<!-- geocode:begin -->
## Census Geocoder worksite addresses (`census_geocoder_worksites.csv`)

Added 2026-09-26. **Not a DOL file**: the Census Bureau Geocoder's answer for every
distinct Georgia secondary-worksite address of this topic that the sibling's
`../h1b_lca_positions/census_geocoder_worksites.csv` does not already hold, written by
`uv run python -m src.etl.immigration.dol_oflc.geocode_worksites h1b_lca_secondary_worksites`
(batch endpoint `https://geocoding.geo.census.gov/geocoder/geographies/addressbatch`,
benchmark `Public_AR_Current`, vintage `Census2020_Current`). Only the street, city,
state (`GA`) and 5-digit ZIP were sent - no case number, employer or person field; the
request id is a hash of the address. `geocode_worksites.GEOCODE_SIBLINGS` makes the
script skip every address in either file, so an address is in exactly one of them (the
transform stops otherwise).

- Rows: **5,804** (1.4 MB), one per distinct address key `STREET|CITY|ZIP5`, the
  addresses the sibling's file does not hold; geocoded on 2026-09-26 (5,743, then 93
  rewritten lines; 32 rows dropped when the sibling's file gained the same address
  with the same answer).
  Since 2026-09-26 the street in the key, and in the request, is
  `_oflc_shared.geocoder_street`: a line DOL wrote with a name, a unit block, a list
  marker or a run-in number before the house number (`HOME OFFICE: 123 MAIN ST`,
  `SUITE 200 1105 LAKEWOOD PARKWAY`, `#400 1725 WINDWARD CONCOURSE`,
  `1001WINDWARD CONCOURSE`) is sent from its house number on; every other line is sent
  as written. The earlier spellings' rows stay in the file, unused (173 rows).
- Match results: Match/Exact 3,789, Match/Non_Exact 1,352, No_Match 633, Tie 30.
- Columns: identical to the sibling's file (its structure doc lists them).
- Use: identical to the sibling's (`_oflc_shared.place_by_certain_address`). No
  column reaches gold; the address only decides `county_fips`.
- The county boundaries are the sibling's `tl_2020_13_county20.zip`; none is kept here.
<!-- geocode:end -->

## Measure-Family Assessment

**SINGLE TOPIC.** One event: DOL certifying an LCA that lists a Georgia worksite
beyond its first. `num_applications` (LCAs) is the key metric because it is exact;
`num_positions_certified` (the positions on those LCAs, DOL's counting rule) is a
same-event variant and an upper bound on the positions that may work in Georgia
(above). Not merged into `h1b_lca_positions`: adding these LCAs to that table would
change its `all` total (DOL's published first-worksite figure, pinned to DOL's
statistics) and mix two geographic bases.

## Detail levels

- **State** (`county_fips` NULL): `year` x `occupation_group` (6 + `all`) x
  `visa_class` (4 + `all`) = 35 cells a year, full cross product; an LCA counts once.
- **County**: the 159-county grid, categoricals `all`; an LCA counts once in **each**
  Georgia county where it lists a worksite, so county rows are not additive (the
  county sum exceeds the state row by the extra LCA-county pairs - FY2020 65, FY2021
  50, FY2022 87, FY2023 63, FY2024 81, FY2025 84 - less the 3 unplaced FY2025 LCAs).

## Gold Schema Classification

| Bronze column | Role | Gold column | Notes |
|---|---|---|---|
| (disclosure) fiscal year from filename | time | `year` | the sibling's rule |
| (worksites) `WORKSITE_COUNTY` + address + ZIP | geography | `county_fips` | the sibling's placement chain, per Georgia row |
| (disclosure) `SOC_CODE` | categorical | `occupation_group` | the sibling's map |
| (disclosure) `VISA_CLASS` | categorical | `visa_class` | the sibling's map |
| (disclosure) `CASE_NUMBER` | count | `num_applications` | distinct certified LCAs (key metric) |
| (disclosure) `TOTAL_WORKER_POSITIONS` | count | `num_positions_certified` | DOL's certified rule, per LCA |
| (disclosure) `CASE_STATUS`, `ORIGINAL_CERT_DATE` | filter | — | DOL-certified LCAs only |
| (worksites) `WORKSITE_STATE` | filter | — | `GEORGIA` exactly |
| (worksites) `WORKSITE_WORKERS`, `SECONDARY_ENTITY` | not_in_gold | — | profiled for documentation only |
| (worksites) business name, address line 2, wages, PW fields | not_in_gold | — | never projected |

## ETL Considerations

1. Read the disclosure workbooks only through `h1b_lca_positions`' functions
   (`list_disclosure_files`, `load_sheet`, `profile_file`, `dedup_fiscal_year`,
   `classify_year`, `national_check`), so its pins guard this topic's inputs too.
2. Join each worksites file to the SAME fiscal year's certified LCAs by `CASE_NUMBER`;
   coverage is pinned per year.
3. An LCA whose first worksite is in Georgia belongs to the sibling and is dropped
   here; a blank or variant first-worksite state stops the run.
4. Place every Georgia row, then count an LCA once per distinct placed county; the
   state row counts it once.
5. New bronze: re-run `geocode_worksites.py h1b_lca_secondary_worksites` after the
   sibling's own geocoding, then update this file's checksum rows.
6. Add FY2026 only when DOL posts complete FY2026 worksites and disclosure files.
