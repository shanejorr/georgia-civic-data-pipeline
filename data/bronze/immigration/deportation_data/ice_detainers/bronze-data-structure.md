# ice_detainers — Bronze Data Structure

## Overview

- Topic: ice_detainers
- Source: deportation_data — **original ICE release**, as ICE produced it under
  FOIA, with no Deportation Data Project processing
- Files: 4 Excel workbooks, one per federal fiscal year (FY2023–FY2026),
  740,601 rows x 44 columns in total, plus the archived DDP ICE codebook
- Unreadable files: none
- Year representation: **in the filename and the sheet banner, not a column.**
  Each workbook covers one federal fiscal year (`…_DPR_FY2023_…`), and the
  banner's fourth row repeats it (`ERO Detainers Prepared FY2023`). Gold `year`
  and `month` derive from the `Detainer Prepared Date` column, which is
  populated on every row.
- Filename-to-data year offset: the filename's `FY` label is a **fiscal** year
  (Oct–Sep); the calendar year in `Detainer Prepared Date` straddles two of
  them. The `2026-08-06` prefix on every filename is the release's coverage end
  date, not a data year.
- Detail levels: **state and county.** `State` and `City` give the location of
  the jail or prison that received the detainer, and `Detention Facility` names
  it — in Georgia these are county jails and sheriff's offices, so the county
  is recoverable from either.
- Percentage scale: no percentage columns. `Sentence Days` / `Months` / `Years`
  are durations.
- Checksums generated: 2026-09-06

## Source Provenance

- **Source URL**: https://deportationdata.org/data/ice.html (the **original
  data** page) → https://ucla.box.com/shared/static/867c2ituyijy15insi5kqxjkjn2tnpip.zip
- **Retrieved**: 2026-09-06
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.deportation_data.download` (URL read
  from the DDP page at run time). The source ships as one ZIP
  (`Hausman_DPR_FY2023-FY2026.zip`, 172,650,481 bytes, SHA-256
  `recorded in _provenance.md`); the downloader extracts the four workbooks,
  prefixes each with the release date, and deletes the archive.
- **Coverage (per the source page)**: 2022-10-01 to 2026-08-06; DDP states
  610K records, but the workbooks hold **740,601 rows** (see ETL consideration
  1).
- **DDP extract stamp**: `Deportation Data Project - Hausman - 08/07/2026`
  (banner row 3 of every sheet).
- **Citation**: government data provided by ICE in response to a FOIA request
  (*Hausman v. ICE*), released without processing, and analyzed by Georgia
  Civic Data.

## File Checksums

Generated: 2026-09-06

| File | SHA-256 |
|------|---------|
| 2026-08-06_Hausman_DPR_FY2023_LESA-STU_FINAL Highlighted.xlsx | 7cc3e243fe1b5ad6f5d8295b59747cfe42a49e986dbe2a13c541159fdf060bc4 |
| 2026-08-06_Hausman_DPR_FY2024_LESA-STU_FINAL Highlighted.xlsx | dc5d27c25e7e05af1fb5b7d04374656be345761e252bd15add9fdc10e7f0e46a |
| 2026-08-06_Hausman_DPR_FY2025_LESA-STU_FINAL Highlighted.xlsx | 7d69afe3a3ac5d78f6f2a5792f7fcba575c8344370ad5cb969b7a11c382218ac |
| 2026-08-06_Hausman_DPR_FY2026_LESA-STU_FINAL Highlighted.xlsx | 20ec7f24ed6913bd15d417536625c9379ae7e80e5546902caa99c919132d7b56 |
| ddp_ice_codebook.html | eb6a14fc6ee8c31acbc9bb07b46862250def865e0533d13c1e5eb83cee3af252 |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| All four FY workbooks | `Details` (Data) — the only sheet | Identical 44-column layout in all four; no metadata or legend sheet |

**Every workbook carries a four-row banner above the header.** The real column
header is on **row 5** (0-based index 4); data starts on row 6:

| Row | Content |
|-----|---------|
| 0 | `ERO LESA Statistical Tracking Unit` |
| 1 | `For Official Use Only (FOUO)/Pre-decisional` |
| 2 | `Deportation Data Project - Hausman - 08/07/2026` |
| 3 | `ERO Detainers Prepared FY2023` — and for FY2026, `ERO Detainers Prepared FY2026YTD (10/01/2025 - 08/05/2026)`, which states the partial-year window exactly |
| 4 | The column header |

`pl.read_excel(..., read_options={"header_row": 4})` does **not** land on row 4
— calamine counts differently and leaves the banner in the data under
`__UNNAMED__` names. Read with `header_row: None`, lift row 4 as the header,
and slice from row 5. The transform must do this for all four files; getting it
wrong silently shifts every value by two rows and renames every column.

The four files must be **concatenated** during transform; the column sets are
identical, so no era handling is needed.

## Summary

Every detainer ICE issued to a state, county, or municipal jail between
2022-10-01 and 2026-08-06 — 740,601 nationally, **34,887 in Georgia**. A
detainer is a request that a jail hold someone up to 48 hours past their
release so ICE can take custody.

This is the only source in the sub_topic that **names the local law enforcement
agency**: `Detention Facility` is the jail or sheriff's office that received
the request, and Georgia's top recipients are Gwinnett County Jail (4,801),
DeKalb County Jail (2,524), Cobb County Sheriff's Office (2,000), Georgia
Department of Corrections (1,524), Clayton County Jail (1,438), Chatham County
Jail (1,425), Hall County Jail (1,347), Cherokee County Jail (1,174), Whitfield
County Jail (1,051), and Fulton County Jail (1,020).

It also carries the outcome: `Detainer Lift Reason` records
**`Detainer Declined by LEA`** — 83,735 declines nationally — which makes this
the one source that can answer "which Georgia sheriffs honor ICE detainers?".

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One detainer request issued to a jail | count of rows; `Detainer Lift Reason` outcome split | `detainer_honored_rate` (proportion), or `detainers` (count) | ice_detainers |

`Detainer Lift Reason` describes what happened to *that* detainer — a
same-event variant, not a second event — so the honored/declined split and the
detainer count are one family. `Detainer Type`, `Detainer Prepared Criminality`
and `Detainer Prepared Threat Level` are attributes of the same request.

Note the `Sentence Days` / `Months` / `Years` trio (91.6–93.9% null) describes
the respondent's prior **criminal sentence**, an event in state court, not the
detainer. Exclude it rather than treating it as a second family — it is far too
sparse to support a topic.

## Eras

One era — all four fiscal-year workbooks share the same 44 columns.

### Era 1: FY2023–FY2026 (2022-10-01 to 2026-08-06)

| Column | Description |
|--------|-------------|
| `Detainer Prepared Date` | Date the detainer was issued. **Zero nulls** — the reliable event date. |
| `Detainer Type` | Which form was issued. 8 values. |
| `Detainer Lift Reason` | What happened to the detainer. 16 values, 27.1% null. |
| `Detainer Prepared Criminality` | Conviction status at issuance. 3 values. |
| `Detainer Prepared Threat Level` | `1`/`2`/`3`/`NA`. 9.1% null. |
| `Detention Facility` | **The jail or prison receiving the detainer.** 4,946 distinct names. |
| `Detention Facility Code` | ICE facility code. **5,464 distinct — more codes than names.** |
| `State` | State of that facility. 57 values, 0.1% null. |
| `City` | City of that facility. 3,141 values, 0.1% null. |
| `AOR` | ICE Area of Responsibility for the facility. 26 values, 18.0% null. |
| `Apprehension Date` / `Apprehension Method` | The related arrest, when there was one. **74.0% null.** |
| `Case Category` / `Case Status` | 35 / 18 values, 48.3% null. |
| `Processing Disposition` | 40 values. |
| `TOD Final Program` | ICE program at time of detainer. 14 values. |
| `Citizenship Country` / `Birth Country` | 211 / 230 values. |
| `Birth Year` | 104 distinct. |
| `Gender` | Male / Female / Unknown. |
| `Entry Status` / `Entry Date` | 41 values / 86.7% null. |
| `Felon` | 4 values — but see ETL consideration 6. |
| `MSC Charge` / `MSC Charge Code` / `MSC Charge Date` / `MSC Conviction Date` | Most serious conviction. 73.6% null. |
| `Sentence Days` / `Months` / `Years` | 91.6–93.9% null. |
| `Final Order Yes No` / `Final Order Date` | 48.3% / 67.5% null. |
| `Departed Date` / `Departure Country` / `Port Of Departure` | 67.5% null. |
| `Deportation Ordered Yes No`, `Biometric Match Yes No`, `Order to Show Cause Served Yes No`, `Statements Made Yes No`, `Resume Custody Yes No` | Flag family. The codebook says it does not know what several of these mean. |
| `TOA Case Category` / `TOA Case Category Code` | 30 values, 85.4% null. |
| `Alien File Number` | **Redacted** — see below. |
| `Anonymized Unique Identifier` | 487,183 distinct, 12.0% null. **PII.** |

#### Sample Data

Five rows at scattered offsets:

```
Apprehension Date:    (null) | (null) | 2025-05-29 18:47:00 | (null) | 2025-10-16 05:33:00
Apprehension Method:  (null) | (null) | CAP Local Incarceration | (null) | Custodial Arrest
Biometric Match:      YES | NO | YES | YES | YES
Birth Country:        AFGHANISTAN | MEXICO | GUATEMALA | BAHAMAS | MEXICO
Birth Year:           1993 | 1975 | 1998 | 1999 | 1987
Case Category:        (null) | (null) | [16] Reinstated Final Order | [2A] Deportable - Under Adjudication by IJ | [3] Deportable - Administratively Final Order
Citizenship Country:  NICARAGUA | MEXICO | GUATEMALA | BAHAMAS | MEXICO
```

#### Statistics

Rows per fiscal-year workbook:

| Workbook | Rows |
|----------|------|
| FY2023 | 122,355 |
| FY2024 | 147,009 |
| FY2025 | 226,680 |
| FY2026 (Oct 1 2025 – Aug 5 2026) | 244,557 |
| **Total** | **740,601** |

**Exact duplicate rows across all four files: 9,355.**

Date ranges (all values are ISO `YYYY-MM-DD HH:MM:SS` strings except where
noted):

| Column | Min | Max |
|--------|-----|-----|
| `Detainer Prepared Date` | 2022-10-01 | **2026-09-04** |
| `Apprehension Date` | **`06/14/0002 03:10 PM`** (1 row, text-formatted) | 2026-08-05 |
| `Departed Date` | **1923-09-14** | 2026-08-05 |
| `Entry Date` | **1921-03-15** | 2026-08-05 |
| `Final Order Date` | **1919-07-12** | **2026-09-02** |
| `MSC Charge Date` | **0002-04-22** | 2026-08-04 |
| `MSC Conviction Date` | (see removals; same family of corrupt years) | 2026-07-30 |

#### Null Counts

Of 740,601 rows:

| Column | Nulls | % |
|--------|-------|---|
| `Sentence Months` | 695,542 | 93.9% |
| `Sentence Years` | 693,923 | 93.7% |
| `Sentence Days` | 678,386 | 91.6% |
| `Entry Date` | 641,869 | 86.7% |
| `TOA Case Category` (+ code) | 632,300 | 85.4% |
| `Apprehension Date` / `Apprehension Method` | 548,019 | 74.0% |
| `MSC Charge` / `MSC Charge Code` / `MSC Conviction Date` | 545,280 | 73.6% |
| `MSC Charge Date` | 545,304 | 73.6% |
| `Departure Country` / `Port Of Departure` | 500,214 | 67.5% |
| `Final Order Date` | 500,098 | 67.5% |
| `Departed Date` | 499,941 | 67.5% |
| `Case Category` / `Case Status` / `Final Order Yes No` | 357,445 | 48.3% |
| `Detainer Lift Reason` | 200,871 | 27.1% |
| `Entry Status` | 188,788 | 25.5% |
| `Biometric Match` / `Deportation Ordered` / `Order to Show Cause Served` / `Statements Made` | 137,581 | 18.6% |
| `AOR` | 133,022 | 18.0% |
| `Alien File Number` / `Anonymized Unique Identifier` | 88,836 | 12.0% |
| `Detainer Prepared Threat Level` | 67,697 | 9.1% |
| `Felon` | 1,116 | 0.2% |
| `City` / `State` | 591 | 0.1% |
| `Processing Disposition` | 61 | 0.0% |
| `Detention Facility` (+ code) | 38 | 0.0% |
| `Birth Year` | 17 | 0.0% |

`Detainer Prepared Date`, `Detainer Type`, `Detainer Prepared Criminality`,
`Citizenship Country`, `Birth Country`, `Gender`, `TOD Final Program` and
`Resume Custody Yes No` have **zero nulls**.

#### Categorical Columns

| Column | Distinct | Values |
|--------|----------|--------|
| `Detainer Type` | 8 | `I247A - Immigration Detainer - Immigration Detainer - Notice of Action` (318,864), `I247A - Immigration Detainer - Notice of Action (as of May 2025)` (284,123), `I247G - Request for Advance Notification of Release` (137,576), `I247D - Immigration Detainer - Request for Action` (29), `I247N - Immigration Advisal - Request for Notification` (4), `I247X - Immigration Detainer - Request for Voluntary Transfer` (3), `I247 - … (prior to March 2013)` (1), `I247X - Immigration Advisal - Request for Voluntary Transfer` (1) |
| `Detainer Lift Reason` | 15 + null | **`Booked into Detention` (382,364)**, **`Detainer Declined by LEA` (83,735)**, `No longer in State, Local, or Federal Custody` (24,746), `Prosecutorial Discretion` (13,442), `Superseding - New Form Issued` (12,730), `Duplicate` (6,734), `Not Amenable to Removal` (3,581), `Early Release` (3,082), `Insufficient Notice to ICE` (2,557), `ICE Temporary Resource Constraint` (2,457), `Case Closed` (2,266), `USC or Presumptive Claim to US Citizenship` (867), `Judicial Review` (481), `Noncitizen Not Amenable to Removal` (481), `Died` (207) |
| `Detainer Prepared Criminality` | 3 | `2 Pending Criminal Charges` (477,543), `1 Convicted Criminal` (195,321), `3 Other Immigration Violator` (67,737) |
| `Detainer Prepared Threat Level` | 4 | `1` (281,611), `3` (255,699), `2` (132,622), `NA` (2,972) |
| `Gender` | 3 | `Male` (666,324), `Female` (58,483), `Unknown` (15,794) |
| `Biometric Match Yes No` | 2 + null | `YES` (368,428), `NO` (234,592) |
| `Felon` | 3 + null | `Not an Aggravated Felon` (739,476), `Other` (8), `Both (drug and other agg felon convictions)` (1) |
| `TOD Final Program` | 14 | `ERO Criminal Alien Program` (641,375), `Fugitive Operations` (33,610), **`287G Program` (20,866)**, `Detained Docket Control` (20,296), `Non-Detained Docket Control` (8,511), `Detention and Deportation` (7,195), `Alternatives to Detention` (2,437), `Mobile Criminal Alien Team` (1,918), **`287g Task Force` (1,756)**, `ERO Criminal Prosecutions` (1,549), `Law Enforcement Area Response Units` (511), `Violent Criminal Alien Section` (389), `Juvenile` (117), `Joint Criminal Alien Response Team` (71) |
| `Processing Disposition` | 40 | `Detainer` (371,298), `Other` (170,470), `Warrant of Arrest/Notice to Appear` (90,762), `REINSTATEMENT OF DEPORT ORDER I-871` (39,829), `Bag and Baggage` (22,977), `Voluntary Departure` (15,319), … **note the mixed casing** |
| `State` | 57 | `CALIFORNIA` (144,838), `TEXAS` (134,936), `FLORIDA` (71,944), **`GEORGIA` (34,887)**, `NEW YORK` (28,642), `TENNESSEE` (20,831), … |
| `Detention Facility` | 4,946 | County jails, sheriff's offices, state prisons, federal facilities |
| `Alien File Number` | **1 real value** | `(b)(6), (b)(7)(c)` (651,765) — the FOIA exemption marker, **not data** |

#### Georgia recipients

34,887 Georgia detainers, all but 682 in the Atlanta Area of Responsibility.
Top receiving facilities:

| Facility | Detainers | City |
|----------|-----------|------|
| GWINNETT COUNTY JAIL | 4,801 | Lawrenceville |
| DEKALB COUNTY JAIL | 2,524 | Decatur |
| COBB CO SHERIFFS OFC ADULT DET CTR | 2,000 | Marietta |
| GEORGIA DEPT OF CORRECTIO | 1,524 | — |
| CLAYTON COUNTY JAIL | 1,438 | Jonesboro |
| CHATHAM COUNTY JAIL | 1,425 | Savannah |
| HALL COUNTY JAIL | 1,347 | Gainesville |
| CHEROKEE CO JAIL GA | 1,174 | Canton |
| WHITFIELD COUNTY JAIL | 1,051 | Dalton |
| FULTON COUNTY JAIL | 1,020 | Atlanta |
| COWETA COUNTY SHERIFF | 658 | Newnan |
| FORSYTH COUNTY SHERIFF'S OFFICE | 579 | Cumming |
| FLOYD COUNTY JAIL | 454 | Rome |
| BARTOW CO JAIL | 449 | Cartersville |
| USM N DIST GEORGIA | 433 | — |
| GLYNN COUNTY DETENTION CENTER | 389 | Brunswick |
| HOUSTON COUNTY DETENTION CENTER | 376 | Warner Robins |
| DOUGLAS COUNTY SHERIFF | 359 | Douglasville |
| FAYETTE COUNTY SHERIFF'S OFFICE | 352 | Fayetteville |
| HENRY COUNTY SHERIFF | 338 | McDonough |

#### Suppression Markers

There are no statistical suppression codes, but there **is** redaction:

| Column | Marker | Meaning |
|--------|--------|---------|
| `Alien File Number` | `(b)(6), (b)(7)(c)` | The FOIA exemptions for personal privacy and law-enforcement personal information. Every non-null value is this literal string — the column carries **no data at all** and must be dropped, not parsed. |
| `Detainer Prepared Threat Level` | `NA` | ICE has no record of a criminal conviction (per the codebook). Information, not missingness. |
| `Detainer Lift Reason` NULL (27.1%) | — | The detainer is still outstanding, not missing. |

## ETL Considerations

1. **The workbooks hold 740,601 rows; DDP's page advertises 610K.** The gap is
   larger than the 9,355 exact duplicates explain. Treat the observed count as
   authoritative for this bronze, note the discrepancy in the topic's
   `limitations`, and do not reconcile to the page figure by dropping rows.

2. **Read the four-row banner correctly** — see Excel Sheet Structure. This is
   the highest-risk mechanical step in the topic.

3. **Deduplicate before counting.** 9,355 rows are exact duplicates across the
   concatenated files, and `Detainer Lift Reason` has its own `Duplicate` value
   (6,734) flagging administratively duplicated requests. Decide one rule,
   apply it, record the dropped count on the manifest.

4. **The geography is the receiving jail, not the person.** `State`/`City`/
   `Detention Facility` locate the agency ICE asked to hold someone. In Georgia
   the facility names carry the county directly (Gwinnett County Jail, DeKalb
   County Jail, …) and `City` resolves the rest, so `county_fips` is derivable
   — but a name-based mapping needs an explicit lookup, because
   `GEORGIA DEPT OF CORRECTIO` (truncated in the source) and
   `USM N DIST GEORGIA` are statewide, not county, entities.

5. **`Detention Facility Code` has more distinct values than
   `Detention Facility`** (5,464 vs 4,946) — the opposite of the detention
   topics, where names outnumber codes. Neither is a clean key. Any
   facility-level grouping needs a deliberate mapping with the collisions
   recorded on the manifest.

6. **`Felon` is effectively constant.** 739,476 of 740,601 rows read
   `Not an Aggravated Felon`, with 8 `Other` and 1 `Both`. It carries no
   information; drop it.

7. **`Alien File Number` is a redaction marker, not a value.** Drop it. Do not
   count `(b)(6), (b)(7)(c)` as a distinct A-number.

8. **Known-bad dates (§4b).** `MSC Charge Date` reaches back to **year 0002**;
   one `Apprehension Date` is the text `06/14/0002 03:10 PM` (the only non-ISO
   date value in the entire topic — Excel could not store an impossible year as
   a date, so it fell back to text); `Final Order Date` runs 1919 to
   **2026-09-02** and `Detainer Prepared Date` to **2026-09-04**, both after the
   2026-08-06 coverage end. NULL every impossible value, keep the row, log it.

9. **287(g) appears under two labels again** in `TOD Final Program`:
   `287G Program` (20,866) and `287g Task Force` (1,756). Same treatment as
   the other topics.

10. **`Processing Disposition` mixes casing** — `REINSTATEMENT OF DEPORT ORDER
    I-871` and `ADMINISTRATIVE DEPORTATION I-851/I-851A` are shouted while the
    rest are title case. Normalize deliberately.

11. **`Apprehension Date` is 74.0% null**, so it cannot be the year source; use
    `Detainer Prepared Date`, which has zero nulls.

12. **Fiscal-vs-calendar year.** The files are fiscal-year cuts but the domain
    publishes calendar years, so FY2023's rows split across calendar 2022 and
    2023. Derive `year`/`month` from `Detainer Prepared Date` and ignore the
    filename's FY label except as provenance. October–December 2022 and
    January–August 2026 are partial calendar years.

13. **The columns the codebook cannot explain** — `Biometric Match Yes No`,
    `Resume Custody Yes No`, `Statements Made Yes No`, `Entry Status` — do not
    reach gold, per `src/etl/immigration/CLAUDE.md`.

14. **Small cells.** Georgia's facility tail falls to single detainers, and
    several `Detainer Type` and `Detainer Lift Reason` values have fewer than
    500 rows nationally. The domain's disclosure-control rule (settled 2026-09-06; `src/etl/immigration/CLAUDE.md`, enforced by `check_disclosure_control`) applies: **`month` at state level only, county counts below 5 NULLed, county never crossed with nationality or citizenship country**, plus complementary suppression and a complete county grid so a blanked cell is not recoverable by subtraction or by the row's mere existence. A per-jail breakdown is a county-grain
    crossing in practice, since Georgia jail names carry their county —
    apply the threshold to it.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `Detainer Prepared Date` | fact_key | `year`, `month` | Calendar year (Int32) + `"01"`–`"12"` month; zero nulls |
| `State` | fact_key | `county_fips` | Filter to `GEORGIA`; NULL at state detail |
| `Detention Facility` + `City` | fact_key | `county_fips` | Derive the county of the receiving jail via an explicit lookup; statewide entities stay at state detail |
| `Detainer Lift Reason` | fact_metric source | `detainers_declined` / `detainers_honored` | `Detainer Declined by LEA` vs `Booked into Detention`; `metric_component` counts |
| (derived) | fact_metric | `num_detainers` | **Key metric**, `unit: count` (no `metric_component` markers — a count key metric has none); excludes `Duplicate` and `Superseding - New Form Issued` lift reasons |
| (derived) | fact_metric | `detainer_decline_rate` | `unit: proportion`, `[0,1]` — a same-event variant; **the key metric is `num_detainers`** (settled 2026-09-06: Georgia agencies declined only 93 detainers in the window, so the rate publishes in 5 county-years) |
| `Detainer Type` | fact_categorical | `detainer_type` | 8 values; collapse the two `I247A` spellings deliberately |
| `Detainer Prepared Criminality` | fact_categorical | `criminality` | Strip the rank prefix |
| `Detainer Prepared Threat Level` | fact_categorical | `threat_level` | Keep `NA` as an explicit value |
| `TOD Final Program` | fact_categorical | `ice_program` | See consideration 9 |
| `Citizenship Country` | fact_categorical | `citizenship_country` | 211 values |
| `Gender` | fact_key | `demographic` | Agency-assigned |
| `Birth Year` | fact_categorical | `age_group` | Derive a band |
| `AOR` | fact_categorical | `ice_field_office` | Multi-state; never a Georgia filter |
| `Detention Facility Code` | not_in_gold | — | 5,464 values, no clean key relationship to the name |
| `Alien File Number` | not_in_gold | — | **Redaction marker only** |
| `Anonymized Unique Identifier` | not_in_gold | — | **PII.** Transform-time dedup only |
| `Felon` | not_in_gold | — | Effectively constant |
| `Apprehension Date`, `Apprehension Method` | not_in_gold | — | 74.0% null |
| `Sentence Days` / `Months` / `Years` | not_in_gold | — | 91.6–93.9% null |
| `MSC Charge`, `MSC Charge Code`, `MSC Charge Date`, `MSC Conviction Date` | not_in_gold | — | 73.6% null; corrupt dates |
| `Entry Status`, `Entry Date` | not_in_gold | — | 86.7% null / meaning unstated by the codebook |
| `Case Category`, `Case Status`, `Final Order Yes No`, `Final Order Date`, `Departed Date`, `Departure Country`, `Port Of Departure`, `TOA Case Category` (+ code) | not_in_gold | — | Case-lifecycle attributes, 48–85% null |
| `Biometric Match Yes No`, `Deportation Ordered Yes No`, `Order to Show Cause Served Yes No`, `Statements Made Yes No`, `Resume Custody Yes No` | not_in_gold | — | Meanings the codebook cannot state |
| `Processing Disposition` | fact_categorical | `processing_disposition` | 40 values; normalize the casing, or drop if the topic does not need it |
| `Birth Country` | not_in_gold | — | Redundant with `Citizenship Country` in all but a few rows |
