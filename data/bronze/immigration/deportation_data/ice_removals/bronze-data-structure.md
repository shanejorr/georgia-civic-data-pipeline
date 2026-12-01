# ice_removals — Bronze Data Structure

## Overview

- Topic: ice_removals
- Source: deportation_data — **original ICE release**, as ICE produced it under
  FOIA, with no Deportation Data Project processing
- Files: 4 Excel workbooks, one per federal fiscal year (FY2023–FY2026),
  1,250,386 rows x 35 columns in total, plus the archived DDP ICE codebook
- Unreadable files: none
- Year representation: **in the filename and the sheet banner, not a column.**
  Gold `year`/`month` derive from `Departed Date`, the actual deportation date,
  which has **zero nulls**.
- Filename-to-data year offset: the `FY` label is a fiscal year (Oct–Sep); the
  calendar year in `Departed Date` straddles two. The `2026-08-06` filename
  prefix is the release's coverage end date.
- Detail levels: **state only, and thinly** — `Apprehension State` is **71.7%
  null** because two-thirds of removals begin with a CBP border arrest that has
  no interior apprehension state. Georgia resolves to 13,923 rows (1.11%).
  There is no county column; `Apprehension City` is free text, 72.1% null.
- Percentage scale: no percentage columns.
- Checksums generated: 2026-09-06

## Source Provenance

- **Source URL**: https://deportationdata.org/data/ice.html (the **original
  data** page) → https://ucla.box.com/shared/static/rihbivpt54zek3z3xtlax41ypjml2rs0.zip
- **Retrieved**: 2026-09-06
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.deportation_data.download` (URL read
  from the DDP page at run time). The source ships as one ZIP; the downloader
  extracts the four workbooks, prefixes each with the release date, and deletes
  the archive. The ZIP's SHA-256 is recorded in `_provenance.md`.
- **Coverage (per the source page)**: 2022-10-01 to 2026-08-06; DDP states
  1.05M records, the workbooks hold **1,250,386 rows** (see ETL consideration
  4).
- **DDP extract stamp**: `Deportation Data Project - Hausman - 08/07/2026`.
- **Citation**: government data provided by ICE in response to a FOIA request
  (*Hausman v. ICE*), released without processing, and analyzed by Georgia
  Civic Data.

**Reliability caveat from the source.** DDP states on its processed-ICE page
that it "continue[s] to have questions about the reliability of the removals
data", and that the recent releases differ from the late-July-2025 release it
believes was most reliable. This bronze is that later, questioned vintage.
Carry the caveat into `limitations` verbatim.

## File Checksums

Generated: 2026-09-06

| File | SHA-256 |
|------|---------|
| 2026-08-06_Hausman_REM_FY2023_LESA-STU_FINAL Highlighted.xlsx | f6d9f0cdc43e7c431efc0634c4bee2c95f46c4a55bec73d97e977d6096ebb87a |
| 2026-08-06_Hausman_REM_FY2024_LESA-STU_FINAL Highlighted.xlsx | 45790e8e2ca44d65fd1f57d319711066e64a1e780cf686728c2bd4577a3d786c |
| 2026-08-06_Hausman_REM_FY2025_LESA-STU_FINAL Highlighted.xlsx | 672defaa005970249b8049fbbda5ab3fe75265157ddea2cfd00867ba2f962197 |
| 2026-08-06_Hausman_REM_FY2026_LESA-STU_FINAL Highlighted.xlsx | f33e1001630e28d7e62cec4753916ecab161f879e354d578c4fba8571d476ca5 |
| ddp_ice_codebook.html | eb6a14fc6ee8c31acbc9bb07b46862250def865e0533d13c1e5eb83cee3af252 |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| All four FY workbooks | `Details` (Data) — the only sheet | Identical 35-column layout in all four; no metadata or legend sheet |

**Four-row banner above the header**; the real column header is on **row 5**
(0-based index 4) and data starts on row 6:

| Row | Content |
|-----|---------|
| 0 | `ERO LESA Statistical Tracking Unit` |
| 1 | `For Official Use Only (FOUO)/Pre-decisional` |
| 2 | `Deportation Data Project - Hausman - 08/07/2026` |
| 3 | `ICE Removals FY2023` — FY2026 reads `ICE Removals FY2026YTD (10/01/2025 - 08/05/2026)` |
| 4 | The column header |

`read_options={"header_row": 4}` does **not** land on row 4. Read with
`header_row: None`, lift row 4 as the header, slice from row 5. See
`ice_detainers`'s report for the same warning.

The four files must be concatenated; the column sets are identical.

## Summary

Every deportation ICE carried out between 2022-10-01 and 2026-08-06 —
1,250,386 of them. This is the source most people mean by "deportations", and
its single most important column is **`Arresting Agency`**: `CBP` (832,219,
66.6%) versus `ICE` (418,167, 33.4%). Two-thirds of ICE removals originate in
a border arrest by Customs and Border Protection, not in interior enforcement,
and any Georgia story built on this table has to separate the two.

It also carries `Prior Deport Yes No` (380,976 removals, 30.5%, of people
previously deported), the `Port of Departure` (336 values —
`HARTSFIELD INTERNATIONAL AIRPORT, ATLANTA, GA, POE` handled 17,429), and
`Case Threat Level`, whose `NA` value (914,542, 73.1%) means ICE has no record
of a criminal conviction.

Georgia is thin here: only 13,923 removals (1.11%) carry `GEORGIA` as their
apprehension state, because 896,039 rows (71.7%) have no apprehension state at
all.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One removal (deportation) from the United States | count of rows | `removals` (count) | ice_removals |

Every column is an attribute of the same departure. `Arresting Agency`,
`Prior Deport Yes No`, `Case Criminality` and `Case Threat Level` are grain
categoricals within that family, not separate events. The `MSC *` group
describes a prior state-court conviction, an event outside this table, but at
73.1% null it is too sparse to carry a topic of its own — exclude it rather
than split.

## Eras

One era — all four fiscal-year workbooks share the same 35 columns.

### Era 1: FY2023–FY2026 (2022-10-01 to 2026-08-06)

| Column | Description |
|--------|-------------|
| `Departed Date` | Actual date of deportation. **Zero nulls.** 1,405 distinct. |
| `Departure Country` | Country deported to. 226 values, 1 null. |
| `Port of Departure` | Where the person left from. 336 values, zero nulls. |
| **`Arresting Agency`** | **`CBP` / `ICE`.** Zero nulls. |
| `Apprehension State` | State of the originating arrest. 66 values, **71.7% null**. |
| `Apprehension City` | Free-text city. 13,444 values, **72.1% null**. |
| `Apprehension Date` | Date of the originating arrest. 1.0% null. |
| `Docket AOR` | ICE Area of Responsibility. 26 values, zero nulls. |
| `Case Category` / `TOA Case Category` | 32 / 28 values; `TOA` 94.1% null. |
| `Case Status` | 8 values, zero nulls. |
| `Case Criminality` | 3 values, zero nulls. |
| `Case Threat Level` | `NA`/`1`/`2`/`3`, zero nulls. |
| `Citizenship Country` | 204 values, 5 nulls. |
| `Birth Year` | 99 distinct, 4 nulls. |
| `Gender` | `Male` / `Female` / `Unknown`. |
| `Entry Status` / `Entry Date` | 62 values / 23.5% null. |
| `Final Charge Code` / `Final Charge Section` | 154 / 121 values, zero nulls. |
| `Final Order Yes No` / `Final Order Date` | Zero / 21.1% null. |
| `Final Program` / `Final Program Code` | 33 values each — **the two are swapped**, see ETL consideration 1. |
| `Latest Apprehension Program` / `Latest Apprehension Program Code` | 33 values each — **not** swapped (label in `…Program`, code in `…Code`; corrected 2026-09-06 at transform time). 1.0% null. |
| `MSC Charge` / `MSC Charge Code` / `MSC Charge Date` / `MSC Conviction Date` / `MSC Criminal Charge Status` | Most serious conviction. 73.1–74.0% null. |
| `Prior Deport Yes No` | `YES` / `NO`, zero nulls. |
| `Progrocessing Disposition` | **Typo in the source column name** (for "Processing"). 61 values, 191 nulls. |
| `Alien File Number` | **Redacted** — one literal value. |
| `Anonymized Unique Identifier` | 1,132,984 distinct, 1.0% null. **PII.** |

#### Sample Data

Five rows at scattered offsets:

```
Departed Date:       2023-09-30 | 2024-02-15 | 2024-10-02 | 2026-03-16 | 2026-03-17
Departure Country:   MEXICO | PERU | GUATEMALA | HONDURAS | GUATEMALA
Arresting Agency:    ICE | CBP | CBP | ICE | CBP
Apprehension State:  (null) | (null) | (null) | NEW JERSEY | (null)
Apprehension City:   (null) | (null) | (null) | Mt. Laurel | (null)
Case Criminality:    2 Pending Criminal Charges | 3 Other | 1 Convicted Criminal | 3 Other | 3 Other
Case Threat Level:   NA | NA | 2 | NA | NA
Final Program:       CAP | BP | BP | CAP | BP          <- holds the CODE
Final Program Code:  ERO Criminal Alien Program | Border Patrol | Border Patrol | ERO CAP | Border Patrol   <- holds the LABEL
Prior Deport Yes No: NO | NO | YES | NO | NO
Port of Departure:   BROWNSVILLE, TX, POE | ALEXANDRIA INTERNATIONAL AIRPORT, POE | EL PASO, TX, POE | EL PASO, TX, POE | HARLINGEN, TX, POE
Alien File Number:   (null) | (b)(6), (b)(7)(c) | (b)(6), (b)(7)(c) | (b)(6), (b)(7)(c) | (b)(6), (b)(7)(c)
```

#### Statistics

Rows per fiscal-year workbook:

| Workbook | Rows |
|----------|------|
| FY2023 | 156,423 |
| FY2024 | 346,296 |
| FY2025 | 373,118 |
| FY2026 (Oct 1 2025 – Aug 5 2026) | 374,549 |
| **Total** | **1,250,386** |

**Exact duplicate rows across all four files: 870** — far cleaner than the
sibling original-release topics (9,355 in detainers, 12,760 in encounters).

| Column | Min | Max |
|--------|-----|-----|
| `Departed Date` | 2022-10-01 | 2026-08-05 |
| `Apprehension Date` | **0001-09-10** | 2026-08-05 |
| `Entry Date` | 1900-01-01 | **8017-01-15** |
| `Final Order Date` | **1919-07-12** | 2026-08-05 |
| `MSC Charge Date` | **0002-01-27** | 2026-07-30 |
| `MSC Conviction Date` | **0004-09-22** | 2026-07-30 |

#### Null Counts

Of 1,250,386 rows:

| Column | Nulls | % |
|--------|-------|---|
| `TOA Case Category` | 1,176,996 | 94.1% |
| `MSC Charge Date` | 925,633 | 74.0% |
| `MSC Charge` / `MSC Charge Code` / `MSC Conviction Date` / `MSC Criminal Charge Status` | 914,556 | 73.1% |
| `Apprehension City` | 901,692 | 72.1% |
| **`Apprehension State`** | 896,039 | **71.7%** |
| `Entry Date` | 293,663 | 23.5% |
| `Final Order Date` | 264,314 | 21.1% |
| `Entry Status` | 49,007 | 3.9% |
| `Alien File Number` / `Anonymized Unique Identifier` | 12,943 | 1.0% |
| `Apprehension Date` / `Latest Apprehension Program` (+ code) | 12,083 | 1.0% |
| `Progrocessing Disposition` | 191 | 0.0% |
| `Citizenship Country` | 5 | 0.0% |
| `Birth Year` | 4 | 0.0% |
| `Departure Country` | 1 | 0.0% |

`Departed Date`, `Arresting Agency`, `Case Status`, `Case Criminality`,
`Case Threat Level`, `Docket AOR`, `Port of Departure`, `Gender`,
`Final Order Yes No`, `Final Charge Code`, `Final Charge Section`,
`Final Program` (+ code), `Case Category` and `Prior Deport Yes No` have
**zero nulls**.

#### Categorical Columns

| Column | Distinct | Values |
|--------|----------|--------|
| **`Arresting Agency`** | 2 | **`CBP` (832,219), `ICE` (418,167)** |
| `Prior Deport Yes No` | 2 | `NO` (869,410), `YES` (380,976) |
| `Final Order Yes No` | 2 | `YES` (986,187), `NO` (264,199) |
| `Case Criminality` | 3 | `3 Other Immigration Violator` (711,406), `1 Convicted Criminal` (336,047), `2 Pending Criminal Charges` (202,933) |
| `Gender` | 3 | `Male` (1,019,154), `Female` (230,916), `Unknown` (316) |
| `MSC Criminal Charge Status` | 2 + null | `Convicted` (335,820), `Pending` (10) |
| `Case Threat Level` | 4 | `NA` (914,542), `1` (130,703), `3` (122,727), `2` (82,414) |
| `Case Status` | 8 | `8-Excluded/Removed - Inadmissibility` (521,605), `8-Excluded/Deported/Removed` (370,628), `6-Deported/Removed - Deportability` (168,557), `3-Voluntary Departure Confirmed` (153,880), `9-VR Witnessed` (31,489), `0-Withdrawal Permitted - I-275 Issued` (4,072), `5-Title 50 Expulsion` (154), `X-Section 250 Removal` (1) |
| `Case Category` | 32 | `[8C] Excludable / Inadmissible - Administrative Final Order Issued` (353,055), `[16] Reinstated Final Order` (293,687), `[8F] Expedited Removal` (216,993), `[8G] Expedited Removal - Credible Fear Referral` (113,607), `[1A] Voluntary Departure` (57,410), `[8A] … Hearing Not Commenced` (53,060), `[8B] … Under Adjudication by IJ` (46,026), `[3] Deportable - Administratively Final Order` (40,323), `[9] VR Under Safeguards` (32,640), … |
| `Latest Apprehension Program` (holds the **label**; the `…Code` twin holds the code — this pair is *not* swapped) | 33 | `Border Patrol` (602,182), `ERO Criminal Alien Program` (376,609), `Fugitive Operations` (93,023), `Inspections - Land` (39,834), `Non-Detained Docket Control` (33,021), `Alternatives to Detention` (22,123), `Detained Docket Control` (17,493), `Detention and Deportation` (14,033), `Homeland Security Investigations` (11,501), **`287G Program` (8,340)**, `Inspections - Air` (8,112), `Mobile Criminal Alien Team` (3,417), … **`287g Task Force` (1,076)**, … `Default program area for interface records` (344) |
| `Final Program` (holds the **code**) | 33 | `BP` (765,211), `CAP` (261,751), `FUG` (67,249), `ISL` (57,928), `DDP` (21,529), **`287` (11,376)**, `ISA` (8,381), `HSI` (6,455), `ATD` (6,276), `MCT` (3,678), … |
| `Docket AOR` | 26 | Harlingen (186,498), **HQ (125,379)**, El Paso (105,290), New Orleans (89,312), Phoenix (85,231), San Antonio (82,759), Miami (72,616), Houston (70,162), **Atlanta (54,710)**, Dallas (47,386), … |
| `Apprehension State` | 66 | `TEXAS` (89,843), `FLORIDA` (54,038), `CALIFORNIA` (21,830), **`GEORGIA` (13,923)**, `ARIZONA` (10,577), `TENNESSEE` (10,147), … plus non-US values: `OTHER - FOR COUNTRIES OTHER THAN US, MEXICO, AND CANADA` (6,966) and Mexican states such as `PUEBLA` (4,666) |
| `Entry Status` | 62 | `PWA Mexico` (755,480), `Not  Applicable` (334,770 — **double space**), `Other Applicant for Admission` (21,700), `No Documents` (21,507), `Non-Immigrant` (15,741), `Asylum` (9,977), … |
| `Final Charge Section` | 121 | `212a6Ai` (443,038), `212a7AiI` (442,555), `212a9Aii` (181,627), `212a9CiII` (55,191), `237a1B` (40,740), … **INA sections without punctuation**, unlike EOIR's `212(a)(6)(A)(i)` form |
| `Port of Departure` | 336 | `ALEXANDRIA INTERNATIONAL AIRPORT, POE` (279,174), `HARLINGEN, TX, POE` (173,374), `EL PASO, TX, POE` (88,664), `LAREDO, TX, POE` (59,391), `NOGALES, AZ, POE` (55,966), … **`HARTSFIELD INTERNATIONAL AIRPORT, ATLANTA, GA, POE` (17,429)** |
| `Progrocessing Disposition` | 61 | Mixed casing, as in the sibling topics |
| `Alien File Number` | **1 real value** | `(b)(6), (b)(7)(c)` — the FOIA exemption marker, **not data** |

#### Georgia geography

13,923 removals carry `Apprehension State = GEORGIA` (1.11% of the table, but
4.0% of the 354,347 rows that have any apprehension state at all). Top
apprehension cities, with the source's case inconsistency intact:

| City | Removals |
|------|----------|
| Atlanta | 2,027 |
| Lumpkin | 1,004 |
| ATLANTA | 903 |
| Lawrenceville | 593 |
| Marietta | 579 |
| Dalton | 466 |
| Gainesville | 266 |
| GAINESVILLE | 260 |
| Ellabell | 258 |
| Jonesboro | 238 |

`Lumpkin` is the town containing Stewart Detention Center — some
"apprehension" cities are in fact detention locations, not arrest locations.

#### Suppression Markers

No statistical suppression, but redaction and meaningful sentinels:

| Column | Marker | Meaning |
|--------|--------|---------|
| `Alien File Number` | `(b)(6), (b)(7)(c)` | FOIA exemptions for personal privacy. The column holds **no data**; drop it. |
| `Case Threat Level` | `NA` (914,542, 73.1%) | ICE has no record of a criminal conviction. Information, not missingness. |
| `Apprehension State` NULL (71.7%) | — | No interior apprehension state was recorded. Strongly associated with `Arresting Agency = CBP` (a border arrest). Not a suppressed value. |
| `Entry Status` | `Not  Applicable` (double space) | A literal value, 26.8% of rows. |

## ETL Considerations

1. **`Final Program` and `Final Program Code` are swapped in the source.**
   The column named `Final Program` holds short codes (`BP`, `CAP`, `FUG`,
   `287`, `TFM`) and the column named `Final Program Code` holds the long
   labels (`Border Patrol`, `ERO Criminal Alien Program`). Confirmed on every
   row of all four workbooks (a 33↔33 code/label bijection). Read them by
   **content**, not by name, and rename in the transform with a comment
   pointing here — a mapping table copied from `ice_arrests` (where
   `final_program` correctly holds the label) will silently invert.
   **Correction (2026-09-06, found at transform time):** the
   `Latest Apprehension Program` / `…Code` pair is **not** swapped — the
   label sits in `Latest Apprehension Program` and the code in its `…Code`
   twin. An earlier version of this doc said both pairs were swapped.

2. **`Arresting Agency` is the column that makes this topic worth publishing
   nationally**, and it is the one thing none of the other seven topics has.
   `CBP` (66.6%) versus `ICE` (33.4%) separates border removals from interior
   enforcement, and any headline "removals" number that does not split on it
   will be read as interior enforcement when two-thirds of it is not.
   **Correction (2026-09-06, settled at transform time):** it is *not* a
   grain categorical in gold. Because a Georgia row needs a recorded
   `Apprehension State` and 99.7% of CBP removals carry none, Georgia's split
   is **13,913 ICE / 10 CBP** — a partition empty in 99.9% of cells. The
   categorical slot went to `ice_program` (from the label column of the
   swapped Final-program pair; CAP 58%, Fugitive Operations 19%, 287(g) jail
   program 8.5%, …) and the CBP/ICE fact is stated in the contract's
   `limitations` instead.

3. **Georgia geography is weak.** `Apprehension State` is 71.7% null, which is
   not random — it is concentrated in CBP arrests. So Georgia's 13,923 rows are
   1.11% of the whole table but 4.0% of the rows that have any state, and the
   two shares mean different things. State-level is the only defensible grain;
   `Apprehension City` (72.1% null, case-inconsistent, and contaminated with
   detention towns like Lumpkin) will not support a county map. Say in
   `limitations` that the Georgia figure covers only removals whose originating
   arrest was recorded in Georgia.

4. **The workbooks hold 1,250,386 rows; DDP's page advertises 1.05M.** The 870
   exact duplicates do not explain the gap. Treat the observed count as
   authoritative and note the discrepancy in `limitations`.

5. **Carry DDP's own reliability warning into `limitations`.** DDP says it
   "continue[s] to have questions about the reliability of the removals data"
   and that this vintage differs from the July 2025 release it trusts most.
   This is the only topic in the sub_topic with a publisher-stated reliability
   concern, and a civic-data product must repeat it.

6. **Known-bad dates (§4b), the worst in the sub_topic.** `Apprehension Date`
   reaches back to **0001-09-10**, `MSC Charge Date` to **0002-01-27**,
   `MSC Conviction Date` to **0004-09-22**, and `Entry Date` forward to
   **8017-01-15**. `Final Order Date` starts 1919. NULL every impossible value,
   keep the row, log the masked count.

7. **`Progrocessing Disposition` is misspelled in the source.** Do not "fix" it
   in bronze; rename it to `processing_disposition` in gold and note the source
   spelling here so the mapping is traceable.

8. **`Apprehension State` is not a US-state vocabulary.** It contains Mexican
   states (`PUEBLA`, 4,666) and the bucket
   `OTHER - FOR COUNTRIES OTHER THAN US, MEXICO, AND CANADA` (6,966). Filter to
   Georgia by exact match; never assume every value is a US state.

9. **`Final Charge Section` uses a different notation from EOIR.** Here it is
   `212a6Ai`; EOIR writes `212(a)(6)(A)(i)`. If these two sources are ever
   compared on charge, the notation must be normalized on one side.

10. **287(g) again**: within the *Final* program pair the code `287` ↔ label
    `287G Program` is exactly 11,376 ↔ 11,376 and code `TFM` ↔ label
    `287g Task Force` is 1,939 ↔ 1,939 — there is **no** code/label
    discrepancy. (An earlier version of this doc compared Final-program codes
    with *Latest Apprehension Program* labels — 8,340 / 1,076 — which is a
    different field; corrected 2026-09-06.) Consequence for mapping: the bare
    code `287` is the jail-enforcement 287(g) program alone, not the union of
    both 287(g) models; the task-force model has its own code `TFM`.

11. **Read the four-row banner correctly** — see Excel Sheet Structure.

12. **Fiscal-vs-calendar year.** Derive `year`/`month` from `Departed Date`
    (zero nulls); the filename FY is provenance only. October–December 2022 and
    January–August 2026 are partial calendar years.

13. **Deduplicate** the 870 exact duplicates and log the count.

14. **Small cells.** Georgia's apprehension-city tail falls to single removals,
    and `Case Status` has values with 1 and 154 rows nationally.
    The domain's disclosure-control rule (settled 2026-09-06; `src/etl/immigration/CLAUDE.md`, enforced by `check_disclosure_control`) applies: **`month` at state level only, county counts below 5 NULLed, county never crossed with nationality or citizenship country**, plus complementary suppression and a complete county grid so a blanked cell is not recoverable by subtraction or by the row's mere existence. This topic is state-grain only, so the county clauses do not
    bite; the `month` key is available to it because state rows are not
    disclosive.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `Departed Date` | fact_key | `year`, `month` | Calendar year (Int32) + `"01"`–`"12"` month; zero nulls |
| `Apprehension State` | fact_key | `county_fips` | Filter to `GEORGIA`; NULL at state detail (no county in this source) |
| (derived) | fact_metric | `removals` | **Key metric** — count of rows, `unit: count` |
| **`Arresting Agency`** | not_in_gold (limitations prose) | — | **`CBP`/`ICE`** — Georgia 13,913 / 10; see consideration 2 correction |
| `Case Criminality` | fact_categorical | `criminality` | Strip the rank prefix |
| `Case Threat Level` | fact_categorical | `threat_level` | Keep `NA` as an explicit value |
| `Prior Deport Yes No` | fact_categorical | `prior_removal` | Boolean-like; zero nulls |
| `Case Category` | fact_categorical | `case_category` | 32 values; group the tail |
| `Case Status` | fact_categorical | `case_status` | 8 values |
| `Citizenship Country` | fact_categorical | `citizenship_country` | 204 values |
| `Departure Country` | fact_categorical | `departure_country` | 226 values; zero nulls, unlike every sibling topic |
| `Gender` | fact_key | `demographic` | Agency-assigned; `Male`/`Female`/`Unknown` |
| `Birth Year` | fact_categorical | `age_group` | Derive a band; NULL the impossible tails first |
| `Final Program Code` (the **label** column) | fact_categorical | `ice_program` | **Published** (took the third categorical slot); see considerations 1, 2 and 10 |
| `Progrocessing Disposition` | fact_categorical | `processing_disposition` | Rename; normalize the casing |
| `Docket AOR` | fact_categorical | `ice_field_office` | Multi-state; never a Georgia filter |
| `Port of Departure` | fact_categorical | `port_of_departure` | 336 values; group the tail, or drop |
| `Final Program` (the **code** column) | not_in_gold | — | Redundant with the label once consideration 1 is applied |
| `Latest Apprehension Program` (+ code) | not_in_gold | — | Redundant with `Final Program`; 1.0% null |
| `Apprehension City` | not_in_gold | — | 72.1% null, case-inconsistent, contaminated with detention towns |
| `Apprehension Date` | not_in_gold | — | The originating arrest is `ice_arrests`'s event, not this one |
| `Alien File Number` | not_in_gold | — | **Redaction marker only** |
| `Anonymized Unique Identifier` | not_in_gold | — | **PII.** Transform-time dedup only |
| `MSC Charge`, `MSC Charge Code`, `MSC Charge Date`, `MSC Conviction Date`, `MSC Criminal Charge Status` | not_in_gold | — | 73.1–74.0% null; corrupt dates |
| `Entry Status`, `Entry Date` | not_in_gold | — | Meaning unstated by the codebook / 23.5% null |
| `Final Charge Code`, `Final Charge Section` | not_in_gold | — | 154 / 121 INA codes; notation incompatible with EOIR |
| `TOA Case Category`, `Final Order Yes No`, `Final Order Date` | not_in_gold | — | 94.1% / 21.1% null case-lifecycle attributes |
