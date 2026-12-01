# ice_encounters — Bronze Data Structure

> **Resolved 2026-09-06: this topic is bronze-only and will not be
> transformed.** The geography blocker recorded below was decided against
> building it, and `topic-status.yaml` marks it `approved: false,
> retired: true`. The bronze stays collected, checksummed and documented so
> the work is done if ICE ever releases these records with a real location
> field. Two measurements taken after this report was first written settled
> it, and **ETL consideration 5 has been retracted** — see the ETL
> Considerations section.

## Overview

- Topic: ice_encounters
- Source: deportation_data — **original ICE release**, as ICE produced it under
  FOIA, with no Deportation Data Project processing
- Files: 4 Excel workbooks, one per federal fiscal year (FY2023–FY2026),
  3,077,523 rows x 22 columns in total, plus the archived DDP ICE codebook
- Unreadable files: none
- Year representation: **in the filename and the sheet banner, not a column.**
  Gold `year`/`month` derive from `Event Date`, which has **zero nulls**.
- Filename-to-data year offset: the `FY` label is a fiscal year (Oct–Sep); the
  calendar year in `Event Date` straddles two. The `2026-08-06` filename prefix
  is the release's coverage end date.
- Detail levels: **none that this platform can serve.** There is no state and
  no county column — see the Summary and ETL consideration 1. This is the
  blocking finding for the topic.
- Percentage scale: no percentage columns.
- Checksums generated: 2026-09-06

## Source Provenance

- **Source URL**: https://deportationdata.org/data/ice.html (the **original
  data** page) → https://ucla.box.com/shared/static/li3eje734jhnktgag0pz2vtksbyvbeei.zip
- **Retrieved**: 2026-09-06
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.deportation_data.download` (URL read
  from the DDP page at run time). The source ships as one ZIP; the downloader
  extracts the four workbooks, prefixes each with the release date, and deletes
  the archive. The ZIP's SHA-256 is recorded in `_provenance.md`.
- **Coverage (per the source page)**: 2022-10-01 to 2026-08-06; DDP states 2.60M
  records, the workbooks hold **3,077,523 rows** (see ETL consideration 3).
- **DDP extract stamp**: `Deportation Data Project - Hausman - 08/07/2026`.
- **Citation**: government data provided by ICE in response to a FOIA request
  (*Hausman v. ICE*), released without processing, and analyzed by Georgia
  Civic Data.

## File Checksums

Generated: 2026-09-06

| File | SHA-256 |
|------|---------|
| 2026-08-06_Hausman_ENC_FY2023_LESA-STU_FINAL Highlighted.xlsx | 03627de94c4474228453bf2491ef3df5fe409c088aefe095dc2af8ff2ce67658 |
| 2026-08-06_Hausman_ENC_FY2024_LESA-STU_FINAL Highlighted.xlsx | 1e21bd5b11c1ce3570a0a31160af938e6220a96829620102c2dfbb70dde2389f |
| 2026-08-06_Hausman_ENC_FY2025_LESA-STU_FINAL Highlighted.xlsx | 1eadd9057a78127918e9067c0b5046fb3cfaa3bb98829331188e6a8c1acb74fb |
| 2026-08-06_Hausman_ENC_FY2026_LESA-STU_FINAL Highlighted.xlsx | dbc43afbd48a8dafe746d4bb4a79f9d360cd5ec815f58a5841e77b961708bda5 |
| ddp_ice_codebook.html | eb6a14fc6ee8c31acbc9bb07b46862250def865e0533d13c1e5eb83cee3af252 |

## Excel Sheet Structure

| File(s) | Sheets | Notes |
|---------|--------|-------|
| All four FY workbooks | `Details` (Data) — the only sheet | Identical 22-column layout in all four; no metadata or legend sheet |

**Four-row banner above the header**, identical in structure to the other two
original-release topics; the real column header is on **row 5** (0-based index
4) and data starts on row 6:

| Row | Content |
|-----|---------|
| 0 | `ERO LESA Statistical Tracking Unit` |
| 1 | `For Official Use Only (FOUO)/Pre-decisional` |
| 2 | `Deportation Data Project - Hausman - 08/07/2026` |
| 3 | `ERO Encounters FY2023` — FY2026 reads `ERO Encounters FY2026 (10/01/2025 - 08/05/2026)` |
| 4 | The column header |

`read_options={"header_row": 4}` does **not** land on row 4. Read with
`header_row: None`, lift row 4 as the header, slice from row 5. See
`ice_detainers`'s report for the same warning.

The four files must be concatenated; the column sets are identical.

## Summary

Every time ICE Enforcement and Removal Operations *considered* taking action
against someone between 2022-10-01 and 2026-08-06 — 3,077,523 records, the
largest and sparsest table in the sub_topic. An encounter need not be physical:
the codebook notes that every match between FBI jail book-in data and ICE's own
database is logged here, which is why `CAP Local` alone accounts for 1,632,224
records.

Its distinctive content is the **referral chain**: `Lead Source` names who
tipped ICE off — `LEA Referral (Local Enforcement Agency)` (205,299),
`Priority Enforcement Program` (146,751), `BOP Referral` (15,378),
`USMS Referral` (5,991), down to `Anonymous Complaint` (642) and
`Private Citizen` (257) — and `Lead Event Type` flags 45,619 leads originating
in `287(g) Program Activities`.

**It carries no geography this platform can use.** There is no state column, no
county column, and no city column. The only location-bearing fields are the ICE
office responsible for the record (`Responsible Site`, `Responsible AOR`) and a
free-text `Event Landmark` that is 56.6% null.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC — but see the geography blocker below

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One ICE encounter | count of rows | `encounters` (count) | ice_encounters |

Every column is an attribute of the same encounter. `Lead Source` and
`Lead Event Type` describe how *that* encounter arose, so they are grain
categoricals within the one family, not a second event.

**Blocker, not a family question**: with no state or county column this bronze
cannot produce a row that satisfies `IMMIGRATION_DOMAIN_CONFIG`'s geography
rules without an inference step. **Resolved 2026-09-06: the topic stays
bronze-only**, so the single family above is never built. See ETL
consideration 1.

## Eras

One era — all four fiscal-year workbooks share the same 22 columns.

### Era 1: FY2023–FY2026 (2022-10-01 to 2026-08-06)

| Column | Description |
|--------|-------------|
| `Event Date` | Date/time of the encounter. **Zero nulls.** 1,323,501 distinct. |
| `Event Type` | What kind of encounter. 47 values. |
| `Encounter Criminality` | Conviction status. 3 values, zero nulls. |
| `Event Landmark` | Free-text location or ICE division. 7,811 values, **56.6% null**. |
| `Responsible AOR` | ICE Area of Responsibility. 27 values, 3.8% null. |
| `Responsible Site` | The ICE office responsible for the record. 740 values, zero nulls. |
| `Lead Event Type` | How the lead arose. 12 values, zero nulls. |
| `Lead Source` | Who referred it. 45 values, **86.7% null**. |
| `Final Program` | ICE program. 14 values, zero nulls. |
| `Final Program Group` | Constant `ICE`. |
| `Processing Disposition` | What ICE did. 55 values, 0.1% null. |
| `Case Category` / `Case Status` | 34 / 17 values, 49.9% null. |
| `Final Order Yes No` / `Final Order Date` | 49.9% / 75.4% null. |
| `Departed Date` / `Departure Country` | 75.6% / 75.7% null. |
| `Citizenship Country` | 230 values, zero nulls. |
| `Birth Year` | 140 distinct, 0.1% null. |
| `Gender` | **`M` / `F` / `U`** — single letters, unlike every other topic. |
| `Alien File Number` | **Redacted** — one literal value. |
| `Anonymized Unique Identifier` | 1,848,580 distinct, 10.4% null. **PII.** |

#### Sample Data

Five rows at scattered offsets:

```
Event Date:           2022-12-31 12:23 | 2024-07-02 15:02 | 2024-10-02 15:19 | 2026-07-27 00:00 | 2026-07-10 11:57
Event Type:           CAP Local | ERO Reprocessed | CAP Local | Unknown | CAP Local
Encounter Criminality: 3 Other Immigration Violator | 3 Other | 3 Other | 3 Other | 2 Pending Criminal Charges
Citizenship Country:  INDIA | ECUADOR | MEXICO | CHINA, PEOPLES REPUBLIC OF | HONDURAS
Gender:               M | F | M | M | M
Responsible AOR:      San Antonio | San Antonio | Denver | (null) | Chicago
Responsible Site:     ERO - San Antonio, TX Field Office | ERO - San Antonio, TX Field Office | ERO - Frederick, CO, Sub office | UNKNOWN - used for interface records and others | CHICAGO, IL, DOCKET CONTROL OFFICE
Lead Event Type:      Not applicable | Non-Detained Docket Control | Not applicable | Unknown | Not applicable
Lead Source:          (null) | Other Agency Referral | (null) | (null) | (null)
Alien File Number:    (null) | (b)(6), (b)(7)(c) | (b)(6), (b)(7)(c) | (b)(6), (b)(7)(c) | (b)(6), (b)(7)(c)
```

#### Statistics

Rows per fiscal-year workbook:

| Workbook | Rows |
|----------|------|
| FY2023 | 571,410 |
| FY2024 | 679,385 |
| FY2025 | 868,050 |
| FY2026 (Oct 1 2025 – Aug 5 2026) | 958,678 |
| **Total** | **3,077,523** |

**Exact duplicate rows across all four files: 12,760.**

| Column | Min | Max |
|--------|-----|-----|
| `Event Date` | 2022-10-01 00:09 | 2026-08-06 10:40 |
| `Departed Date` | **1923-09-14** | 2026-08-05 |
| `Final Order Date` | **1919-07-12** | **2026-09-03** |

#### Null Counts

Of 3,077,523 rows:

| Column | Nulls | % |
|--------|-------|---|
| `Lead Source` | 2,668,165 | 86.7% |
| `Departure Country` | 2,328,700 | 75.7% |
| `Departed Date` | 2,327,319 | 75.6% |
| `Final Order Date` | 2,320,598 | 75.4% |
| `Event Landmark` | 1,741,826 | 56.6% |
| `Case Category` / `Case Status` / `Final Order Yes No` | 1,534,262 | 49.9% |
| `Alien File Number` / `Anonymized Unique Identifier` | 320,687 | 10.4% |
| `Responsible AOR` | 117,536 | 3.8% |
| `Birth Year` | 4,081 | 0.1% |
| `Processing Disposition` | 3,417 | 0.1% |
| `Gender` | 215 | 0.0% |

`Event Date`, `Event Type`, `Encounter Criminality`, `Citizenship Country`,
`Final Program`, `Final Program Group`, `Lead Event Type` and
`Responsible Site` have **zero nulls**.

#### Categorical Columns

| Column | Distinct | Values |
|--------|----------|--------|
| `Encounter Criminality` | 3 | `3 Other Immigration Violator` (1,971,992), `2 Pending Criminal Charges` (710,585), `1 Convicted Criminal` (394,946) |
| `Gender` | 3 + null | **`M` (2,366,243), `F` (473,333), `U` (237,732)** |
| `Final Order Yes No` | 2 + null | `NO` (786,601), `YES` (756,660) |
| `Final Program Group` | 1 | `ICE` (3,077,523) — constant, drop |
| `Lead Event Type` | 12 | `Not applicable` (2,611,677), `CAP Local` (200,642), `Unknown` (117,087), **`287(g) Program Activities (Lead)` (45,619)**, `Non-Detained Docket Control` (28,728), `Fugitive Operations (Lead)` (26,266), `CAP Federal` (25,223), `CAP State` (12,952), `Alternatives to Detention` (6,380), `ERO Criminal Prosecutions` (2,244), `Detained Docket Control` (407), `Joint Criminal Alien Response Team` (298) |
| `Final Program` | 14 | `ERO Criminal Alien Program` (2,217,170), `Fugitive Operations` (248,845), `Non-Detained Docket Control` (235,083), `Detention and Deportation` (149,286), `Alternatives to Detention` (84,284), `Detained Docket Control` (70,210), **`287G Program` (47,503)**, `Mobile Criminal Alien Team` (10,245), **`287g Task Force` (6,324)**, `Juvenile` (3,163), `Law Enforcement Area Response Units` (2,520), `ERO Criminal Prosecutions` (2,127), `Violent Criminal Alien Section` (479), `Joint Criminal Alien Response Team` (284) |
| `Event Type` | 47 | `CAP Local` (1,632,224), `ERO Criminal Alien Program` (326,745), `Administrative Non-Criminal Individual` (216,192), `Non-Detained Docket Control` (177,087), `Administrative Criminal Alien` (165,645), `Fugitive Operations (Event)` (158,489), `Unknown` (117,380), **`287(g) Program Activities` (109,792)**, `Alternatives to Detention` (40,407), `CAP Federal` (37,412), `ERO Reprocessed` (26,091), `CAP State` (19,827), … down to `Sanctions` (9) |
| `Lead Source` | 45 | **`LEA Referral (Local Enforcement Agency)` (205,299)**, `Priority Enforcement Program` (146,751), `Other Lead` (17,806), `BOP Referral (Bureau of Prisons)` (15,378), `Other Agency Referral` (11,506), `USMS Referral (US Marshals Service)` (5,991), `Inspections Referral` (957), `DEA Referral` (716), `Follow-up Investigation` (669), `Deportations Referral` (668), `Anonymous Complaint` (642), `FBI Referral` (640), `Joint Effort` (556), `CIS Criminal Referral to ERO` (292), `Private Citizen` (257), `National Security Referral` (210), … down to single-digit values |
| `Processing Disposition` | 55 | `Other` (612,539), `Warrant of Arrest/Notice to Appear` (515,345), `Not in Custody` (445,278), `Detainer` (387,418), `Not Amenable to Removal` (368,569), `Prosecutorial Discretion` (201,847), `REINSTATEMENT OF DEPORT ORDER I-871` (127,118), `Notice to Appear Released (I-862)` (119,974), `Bag and Baggage` (103,147), … **mixed casing** |
| `Case Status` | 16 + null | `ACTIVE` (715,771), `8-Excluded/Removed - Inadmissibility` (241,535), `8-Excluded/Deported/Removed` (216,909), `3-Voluntary Departure Confirmed` (141,233), `6-Deported/Removed - Deportability` (114,044), … |
| `Case Category` | 34 + null | `[8C] Excludable / Inadmissible - Administrative Final Order Issued` (382,960), `[8B] … Under Adjudication by IJ` (323,250), `[16] Reinstated Final Order` (238,355), … |
| `Responsible AOR` | 26 + null | **`HQ Area of Responsibility` (575,723)**, Miami (308,660), New York City (195,451), Chicago (164,670), **Atlanta (163,157)**, Dallas (157,067), New Orleans (139,032), … |
| `Responsible Site` | 740 | **`ERO - Pacific Enforcement Response Center` (559,600)**, `UNKNOWN - used for interface records and others` (117,089), `VARRICK, NY, SERVICE PROCESSING CENTER` (92,894), `DALLAS, TX, DOCKET CONTROL OFFICE` (91,438), `ERO - Montgomery County, TX Sub Office` (79,938), `ERO - San Antonio, TX Field Office` (75,778), **`ATLANTA, GA, DOCKET CONTROL OFFICE` (69,939)**, … |
| `Citizenship Country` | 230 | Mexico (1,007,005), Guatemala (284,556), Honduras (240,465), Venezuela (174,238), Nicaragua (130,242), Cuba (123,597), … `UNKNOWN` (43,576) |
| `Event Landmark` | 7,811 | `TOD GENERAL AREA, NON-SPECIFIC` (154,417), `SC INTEROPERABILITY LAFO` (40,563), `MTG GENERAL AREA, NON-SPECIFIC` (30,191), `DALLAS COUNTY GENERAL AREA` (29,765), `HARRIS COUNTY JAIL, HOUSTON, TX` (15,610), `CAP - MARICOPA COUNTY SHERIFFS OFFICE JAIL` (10,139), … |
| `Alien File Number` | **1 real value** | `(b)(6), (b)(7)(c)` (2,756,836) — the FOIA exemption marker, **not data** |

#### Georgia geography — what is recoverable

| Approach | Rows | Share | Problem |
|----------|------|-------|---------|
| `Responsible Site` naming GA | 84,786 | 2.76% | The responsible **ICE office**, not where the encounter happened |
| `Responsible AOR = Atlanta` | 163,157 | 5.30% | The Atlanta AOR spans GA + NC + SC |
| `Event Landmark` naming GA | 16,881 | 0.55% | 56.6% of the column is null |

Georgia `Responsible Site` values: `ATLANTA, GA, DOCKET CONTROL OFFICE`
(69,939), `ERO - Savannah, GA Sub-Office` (8,702), `ERO - Stewart, GA Sub
Office` (3,865), `Georgia Department of Correcti…` (1,946), `ATLANTA, GA,
DEFER INSP` (100), and a tail of single-digit values.

Only **36.7%** of `Responsible Site` values follow the parseable
`CITY, ST, TYPE` pattern at all; the rest are `ERO - <City>, <ST> <Office>`
forms or non-geographic buckets — the largest single value,
`ERO - Pacific Enforcement Response Center` (559,600, 18.2%), is a national
call center with no location meaning, and `HQ Area of Responsibility`
(575,723, 18.7%) is likewise non-geographic.

#### Suppression Markers

No statistical suppression, but redaction:

| Column | Marker | Meaning |
|--------|--------|---------|
| `Alien File Number` | `(b)(6), (b)(7)(c)` | FOIA exemptions for personal privacy. Every non-null value is this literal string; the column holds **no data** and must be dropped. |
| `Lead Source` NULL (86.7%) | — | No referral was recorded. Since `Lead Event Type` reads `Not applicable` for 2,611,677 rows, the two agree: most encounters have no lead. |
| `Event Landmark` NULL (56.6%) | — | No location recorded. |

## ETL Considerations

1. **This topic has no geography, and that is a blocking question, not a
   detail.** There is no `State`, `County`, or `City` column. Every route to
   Georgia is an inference from the ICE office that owns the record:
   `Responsible Site` (2.76% of rows name Georgia), `Responsible AOR`
   (5.30%, but the Atlanta AOR is three states), or `Event Landmark` (0.55%,
   56.6% null). None of them says where the encounter took place, and the
   single largest `Responsible Site` value is a national call center.

   **Decided 2026-09-06: option one.** The options considered were:
   - **Keep the topic bronze-only** and serve nothing. `topic-status.yaml`
     already tracks it; a `retired`-style entry or simply never running
     `/transform-topic` costs nothing.
   - Publish **state-level only**, defined explicitly as "encounters handled by
     an ICE office in Georgia", with that phrasing in the `key_metric`
     description and `limitations`. Never call it "encounters in Georgia".
   - Do not publish a county grain from this source under any definition.

   **What settled it**, measured after this report was first written: 82.5% of
   the 84,786 Georgia-attributed rows carry the single value
   `ATLANTA, GA, DOCKET CONTROL OFFICE`, an office that administers a case
   rather than a place where anything happened. And the series does not
   behave: Georgia-office encounters divided by Georgia arrests (which have
   real state geography) runs 7.29, **7.54**, 2.20, **1.71** across 2023-2026.
   A 4.4x swing in two years is either a real change in how often encounters
   become arrests or cases being routed through different offices, and nothing
   in the data distinguishes them. A figure whose movement cannot be
   attributed must not be published.

2. **Read the four-row banner correctly** — see Excel Sheet Structure.

3. **The workbooks hold 3,077,523 rows; DDP's page advertises 2.60M.** The
   12,760 exact duplicates do not explain the gap. Treat the observed count as
   authoritative and note the discrepancy in `limitations`.

4. **`Gender` uses single letters here** (`M`/`F`/`U`) where every other topic
   in the sub_topic uses `Male`/`Female`/`Unknown`. A shared recode map across
   the sub_topic will silently produce 100% unmapped values on this topic — and
   the manifest's `unmapped_count > 0` gate will (correctly) halt the
   transform. Map it explicitly.

5. ~~**`Lead Source` is the reason to keep this topic.**~~ **Retracted
   2026-09-06.** The original claim was that `LEA Referral (Local Enforcement
   Agency)` (205,299 nationally) and the 287(g) lead flag (45,619) made a
   state-level "encounters by referral source" series worth building. Measured
   on the Georgia subset it does not hold: `Lead Source` is **15.0%
   populated** there (12,760 of 84,786 rows), and **95.2% of those are one
   value** — `LEA Referral`, 12,152 rows, with second place at 396. It is not
   a distribution, it is a single value plus noise, and it cannot carry a
   topic. The national figures that made it look promising are diluted by
   states whose reporting differs from Georgia's.

6. **Known-bad dates (§4b).** `Final Order Date` runs **1919-07-12** to
   **2026-09-03** — after the 2026-08-06 coverage end — and `Departed Date`
   starts **1923-09-14**. NULL outside a plausibility window, keep the row,
   log it.

7. **`Alien File Number` is a redaction marker, not a value.** Drop it.

8. **`Final Program Group` is constant** (`ICE`). Drop it.

9. **`Event Type` and `Processing Disposition` have long tails** — 47 and 55
   values, many in single digits nationally. Group the tail or accept that
   most cells will be suppressed under the domain's disclosure-control
   rule. The domain's disclosure-control rule (settled 2026-09-06; `src/etl/immigration/CLAUDE.md`, enforced by `check_disclosure_control`) applies: **`month` at state level only, county counts below 5 NULLed, county never crossed with nationality or citizenship country**, plus complementary suppression and a complete county grid so a blanked cell is not recoverable by subtraction or by the row's mere existence.

10. **287(g) appears in three columns with three spellings**: `Event Type`
    `287(g) Program Activities` (109,792), `Lead Event Type`
    `287(g) Program Activities (Lead)` (45,619), and `Final Program`
    `287G Program` (47,503) + `287g Task Force` (6,324). These describe
    different things (the encounter, its lead, and the owning program). Map
    each deliberately; record all recodes on the manifest.

11. **Deduplicate before counting** — 12,760 exact duplicates across the four
    files.

12. **Fiscal-vs-calendar year.** Derive `year`/`month` from `Event Date` (zero
    nulls); the filename FY is provenance only. October–December 2022 and
    January–August 2026 are partial calendar years.

13. **Columns the codebook cannot explain** — `Lead Source` and
    `Lead Event Type` are documented as "Unknown" in the DDP codebook even
    though their values are self-describing. Consideration 5 argues for keeping
    `Lead Source` anyway on the strength of its own value labels; if it is
    kept, say in `limitations` that ICE has not documented the field.

## Gold Schema Classification

**Not built.** Retained only as a record of what a state-level-only topic
would have looked like, should the decision ever be revisited on a future
release with real geography. Nothing below is implemented.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `Event Date` | fact_key | `year`, `month` | Calendar year (Int32) + `"01"`–`"12"` month; zero nulls |
| `Responsible Site` | fact_key | `county_fips` | NULL at state detail; used only to select the Georgia subset, never to assign a county |
| (derived) | fact_metric | `encounters` | **Key metric** — count of rows, `unit: count` |
| `Encounter Criminality` | fact_categorical | `criminality` | Strip the rank prefix |
| `Event Type` | fact_categorical | `encounter_type` | 47 values; group the tail |
| `Lead Source` | fact_categorical | `lead_source` | 45 values, 86.7% null — the topic's distinctive column |
| `Lead Event Type` | fact_categorical | `lead_type` | 12 values |
| `Final Program` | fact_categorical | `ice_program` | See consideration 10 |
| `Processing Disposition` | fact_categorical | `processing_disposition` | 55 values; normalize the casing |
| `Citizenship Country` | fact_categorical | `citizenship_country` | 230 values |
| `Gender` | fact_key | `demographic` | **`M`/`F`/`U` — needs its own recode map** |
| `Birth Year` | fact_categorical | `age_group` | Derive a band |
| `Responsible AOR` | fact_categorical | `ice_field_office` | Multi-state; never a Georgia filter |
| `Alien File Number` | not_in_gold | — | **Redaction marker only** |
| `Anonymized Unique Identifier` | not_in_gold | — | **PII.** Transform-time dedup only |
| `Final Program Group` | not_in_gold | — | Constant `ICE` |
| `Event Landmark` | not_in_gold | — | 7,811 free-text values, 56.6% null |
| `Case Category`, `Case Status`, `Final Order Yes No`, `Final Order Date`, `Departed Date`, `Departure Country` | not_in_gold | — | Case-lifecycle attributes, 49.9–75.7% null |
