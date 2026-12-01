# ice_arrests — Bronze Data Structure

> **SOURCE CHANGED (contract 1.1.0, 2026-09-22).** The `ice_arrests` gold is
> now built from the sibling bronze file
> `../ice_arrests_with_detention_stays/ice_arrests_with_detention_stays_2026-08-06.parquet`
> (DDP's arrests joined to detention stays), documented in
> `data/bronze/immigration/deportation_data/ice_arrests_with_detention_stays/bronze-data-structure.md`.
> The retired topic `ice_arrests_with_detention_stays` was merged into this
> one (§2a: detained arrests are a subset of arrests), adding
> `num_arrests_detained` and `detention_rate_after_arrest`. **The file in this
> directory, `ice_arrests_2026-08-06.parquet`, is no longer read by any
> transform.** It stays collected and checksummed: it is the arrest file the
> joined table was built from, and this report's figures (896,393 national
> rows, 28,220 Georgia rows, 653 dropped by DDP's duplicate flag) still
> describe it. Matched row for row on DDP's source-workbook keys, the joined
> table's 27,567 Georgia arrests are exactly this file's 27,567 after the
> duplicate flag, with identical dates, criminality and apprehension method;
> gender differs on 292 and citizenship on 109 of them, all detained arrests,
> where the joined record carries DDP's detention-side value. Because the
> freshness gate only checks this directory, check the file the transform
> actually reads with `uv run python scripts/check_bronze_freshness.py
> immigration deportation_data ice_arrests_with_detention_stays`.

## Overview

- Topic: ice_arrests
- Source: deportation_data (Deportation Data Project, processed ICE arrests)
- Files: 1 data file (`ice_arrests_2026-08-06.parquet`, 896,393 rows x 30 columns)
  covering 2022-10-01 through 2026-08-06, plus the archived DDP ICE codebook
- Unreadable files: none
- Year representation: **no year column.** Every row carries
  `apprehension_date` (Date) and `apprehension_date_time` (Datetime, UTC). Gold
  `year` and `month` derive from `apprehension_date`.
- Filename-to-data year offset: n/a — the filename date (`2026-08-06`) is the
  release's **coverage end date**, not a data year.
- Detail levels: **state only.** There is no county column (see ETL
  Considerations). Rows carry `apprehension_state_filled_in` /
  `apprehension_state_original` plus a free-text `apprehension_city`.
- Percentage scale: no percentage columns. Bronze is one row per arrest; every
  gold metric will be a count of rows.
- Checksums generated: 2026-09-06

## Source Provenance

- **Source URL**: https://deportationdata.org/data/processed/ice.html →
  https://github.com/deportationdata/ice/raw/refs/heads/main/data/arrests-latest.parquet
- **Retrieved**: 2026-09-06
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.deportation_data.download`
  (see `_provenance.md`; the download URL is read from the DDP page at run
  time, never hardcoded)
- **Citation**: government data provided by ICE in response to a FOIA request
  (*Hausman v. ICE*), processed by the Deportation Data Project, and analyzed
  by Georgia Civic Data.

The bronze filename carries `2026-08-06`, the coverage end date of this
release. DDP overwrites `arrests-latest.parquet` in place on every release, so
an undated name would silently change content under a fixed checksum.

## File Checksums

Generated: 2026-09-06

| File | SHA-256 |
|------|---------|
| ice_arrests_2026-08-06.parquet | 5889fe43ddbcd21473bcc237fc78c379beee2f3547ab5b5b57c0012d6a771695 |
| ddp_ice_codebook.html | eb6a14fc6ee8c31acbc9bb07b46862250def865e0533d13c1e5eb83cee3af252 |

## Summary

Every administrative arrest ICE made between 2022-10-01 and 2026-08-06 —
896,393 of them nationally, **28,220 in Georgia** — one row per arrest, whether
or not it led to detention. The analytic substance is *how* and *why* people
were arrested: `apprehension_method` (custodial jail-and-prison arrests vs
at-large street arrests vs the 287(g) program), `final_program` (the ICE
program that produced the arrest, including 287(g) and the Criminal Alien
Program), and `apprehension_criminality` (convicted / charges pending / no
charges). Georgia arrests jumped from 2,623 in calendar 2024 to 11,514 in 2025
and 10,992 in the first seven months of 2026.

## Measure-Family Assessment

Bronze is record-level: there are no metric columns, and every gold metric is a
count of rows over a single observed event.

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One ICE administrative arrest | none in bronze; gold counts rows | `arrests` (count of arrest rows) | ice_arrests |

Every retained column is either a grain contributor (year, month, state,
categoricals) or an attribute of the same arrest event, so the §2a "same event"
criterion covers the whole table. `ice_arrests_with_detention_stays` is a
**separate bronze file** over the same arrests joined to their downstream
detention stay. Decided 2026-09-22: the detention outcome is a subset of the
same arrest family, so the two were merged into one gold table, `ice_arrests`,
built from the joined file alone (see the banner above); that file serves the
arrest count as well as the detention columns.

## Eras

One era — a single file with a single column set.

### Era 1: 2022-10-01 to 2026-08-06

| Column | Type | Description |
|--------|------|-------------|
| `apprehension_date` | Date | Date of arrest. The gold `year`/`month` source. |
| `apprehension_date_time` | Datetime (UTC) | Same event with a time component. |
| `apprehension_state_filled_in` | String | State of arrest, with missing values back-filled by DDP from `event_landmark`. **Use this one** (4.6% null vs 12.1%). |
| `apprehension_state_original` | String | ICE's own state field, unfilled. |
| `apprehension_city` | String | Free-text city of arrest, manually keyed. 18,513 distinct values, 12.4% null. |
| `apprehension_aor` | String | ICE Area of Responsibility (field office) that made the arrest. 26 values. **Not a Georgia proxy** — see ETL Considerations. |
| `event_landmark` | String | Location or ICE division associated with the arrest. 6,749 distinct, 22.4% null. |
| `apprehension_method` | String | How the arrest happened. 28 values. |
| `apprehension_method_simple` | String | DDP's 4-way recode of the above. |
| `apprehension_criminality` | String | Conviction status at arrest. 3 values. |
| `final_program` | String | ICE program behind the arrest. 14 values. |
| `final_program_group` | String | Constant `ICE` for all 896,393 rows. |
| `case_category` | String | Combined case type + status, bracketed codes. 35 values. |
| `case_status` | String | Case status at extraction. 17 values. |
| `case_threat_level` | String | Conviction-based threat level 1/2/3, or the string `NA`. |
| `citizenship_country` | String | Country of citizenship. 207 values. |
| `departure_country` | String | Country deported to, when departed. 214 values. |
| `departed_date` | Date | Actual departure/deportation date. 35.1% null. |
| `final_order_yes_no` | String | Whether a final removal order exists. |
| `final_order_date` | Date | Date of that order. 44.3% null. |
| `birth_year` | Int32 | Year of birth. |
| `gender` | String | ICE's determination: Male / Female / Unknown. |
| `unique_identifier` | String | Anonymized A-number hash. 812,824 distinct; 2.2% null. **PII — never reaches gold.** |
| `duplicate_episode_identifier` | Int32 | Sequence within a 24-hour arrest episode. |
| `duplicate_episode_first` | Boolean | True for the first arrest in an episode. |
| `duplicate_likely` | Boolean | DDP's likely-duplicate flag. |
| `duplicate_drop_row` | Boolean | DDP's recommended drop flag. |
| `file_original` | String | Source workbook (4 values, one per fiscal year). |
| `sheet_original` | String | Constant `Details`. |
| `row_original` | Int32 | Row number in the source workbook. |

#### Sample Data

Five rows at scattered offsets (columns shown vertically; a 30-column table
does not fit a page):

```
apprehension_aor:      Miami AOR | Washington AOR | Boston AOR | San Antonio AOR | Houston AOR
apprehension_criminality: 3 Other Immigration Violator | 2 Pending Criminal Charges | 3 Other | 1 Convicted Criminal | 3 Other
apprehension_date:     2025-11-09 | 2026-06-03 | 2026-05-08 | 2026-04-10 | 2023-07-17
apprehension_method:   Non-Custodial Arrest | Custodial Arrest | Non-Custodial Arrest | Custodial Arrest | Inspections
apprehension_state_filled_in: FLORIDA | DISTRICT OF COLUMBIA | MASSACHUSETTS | TEXAS | TEXAS
apprehension_city:     JACKSONVILLE | Washington | CHELSEA | Fredericksburg | (null)
citizenship_country:   GUATEMALA | CAMEROON | HONDURAS | MEXICO | UNKNOWN
final_program:         ERO Criminal Alien Program | ERO CAP | Fugitive Operations | ERO CAP | Fugitive Operations
gender:                Male | Male | Male | Female | Male
case_threat_level:     NA | NA | NA | 1 | (null)
```

#### Statistics

| Column | Min | Max |
|--------|-----|-----|
| `apprehension_date` | 2022-10-01 | 2026-08-06 |
| `apprehension_date_time` | 2022-10-01 01:10 UTC | 2026-08-06 00:19 UTC |
| `birth_year` | 1900 | **2026** |
| `departed_date` | **1923-09-14** | 2026-08-05 |
| `final_order_date` | **1919-07-12** | **2026-09-02** |
| `duplicate_episode_identifier` | 1 | 8 |
| `row_original` | 8 | 896,400 |

Rows per calendar year of `apprehension_date` (national | Georgia):

| Year | National | Georgia |
|------|----------|---------|
| 2022 (Oct–Dec only) | 48,512 | 633 |
| 2023 | 153,085 | 2,458 |
| 2024 | 111,049 | 2,623 |
| 2025 | 320,979 | 11,514 |
| 2026 (through Aug 6) | 262,768 | 10,992 |

#### Null Counts

| Column | Nulls | % |
|--------|-------|---|
| `final_order_date` | 396,938 | 44.3% |
| `departure_country` | 314,442 | 35.1% |
| `departed_date` | 314,226 | 35.1% |
| `event_landmark` | 201,073 | 22.4% |
| `apprehension_city` | 110,901 | 12.4% |
| `apprehension_state_original` | 108,903 | 12.1% |
| `apprehension_state_filled_in` | 41,059 | 4.6% |
| `case_category` / `case_status` / `case_threat_level` / `final_order_yes_no` | 25,133 | 2.8% |
| `unique_identifier` / `duplicate_likely` | 19,719 | 2.2% |
| `apprehension_aor` | 9,852 | 1.1% |

All other columns have zero nulls.

#### Categorical Columns

| Column | Distinct | Values |
|--------|----------|--------|
| `apprehension_criminality` | 3 | `3 Other Immigration Violator` (365,093), `1 Convicted Criminal` (309,919), `2 Pending Criminal Charges` (221,381) |
| `apprehension_method_simple` | 4 | `At-Large Arrest` (408,055), `Custodial Arrest` (389,386), `287(g) Program` (53,219), `Other` (45,733) |
| `case_threat_level` | 4 + null | `NA` (558,181), `1` (133,832), `3` (103,144), `2` (76,103) |
| `gender` | 3 | `Male` (762,895), `Female` (130,718), `Unknown` (2,780) |
| `final_order_yes_no` | 2 + null | `YES` (499,262), `NO` (371,998) |
| `final_program_group` | 1 | `ICE` (896,393) — constant, drop |
| `sheet_original` | 1 | `Details` — constant, drop |
| `apprehension_method` | 28 | `Non-Custodial Arrest` (358,535), `Custodial Arrest` (175,712), `CAP Local Incarceration` (161,352), `287(g) Program` (53,219), `Located` (43,210), `CAP Federal Incarceration` (36,312), `Other efforts` (17,101), `ERO Reprocessed Arrest` (16,899), `CAP State Incarceration` (15,990), `Probation and Parole` (5,857), `Inspections` (5,573), `Patrol Border` (2,215), `Law Enforcement Agency Response Unit` (1,386), `Other Agency (turned over to INS)` (918), `Other Task Force` (795), `Worksite Enforcement` (453), `Foreign Fugitive` (183), `Anti-Smuggling` (176), `Patrol Interior` (168), `Traffic Check` (132), `Organized Crime Drug Enforcement Task Force` (73), `Boat Patrol` (47), `Crewman/Stowaway` (36), `Criminal Alien Program` (20), `Transportation Check Aircraft` (19), `Transportation Check Bus` (6), `Transportation Check Passenger Train` (5), `Presented During Inspection` (1) |
| `final_program` | 14 | `ERO Criminal Alien Program` (523,841), `Fugitive Operations` (141,999), `Non-Detained Docket Control` (115,294), `Alternatives to Detention` (45,015), `Detained Docket Control` (28,588), `Detention and Deportation` (16,695), **`287G Program` (12,470)**, `Mobile Criminal Alien Team` (5,977), **`287g Task Force` (2,246)**, `Juvenile` (1,752), `Law Enforcement Area Response Units` (1,708), `ERO Criminal Prosecutions` (636), `Joint Criminal Alien Response Team` (116), `Violent Criminal Alien Section` (56) |
| `apprehension_aor` | 26 | Miami (86,631), New Orleans (72,387), Dallas (71,846), Houston (64,821), **Atlanta (55,818)**, Chicago (54,734), San Antonio (49,132), Harlingen (44,300), Los Angeles (38,419), Newark (33,840), Phoenix (29,653), Boston (27,192), New York City (26,794), Salt Lake City (24,884), Washington (24,497), Philadelphia (23,336), St. Paul (22,518), El Paso (21,293), San Diego (20,607), Detroit (20,218), Denver (18,071), San Francisco (17,577), Seattle (15,777), Baltimore (12,064), Buffalo (9,137), HQ (995) |
| `case_status` | 17 | `ACTIVE` (256,632), `8-Excluded/Removed - Inadmissibility` (181,189), `8-Excluded/Deported/Removed` (160,609), `3-Voluntary Departure Confirmed` (121,942), `6-Deported/Removed - Deportability` (85,369), `9-VR Witnessed` (31,218), `A-Proceedings Terminated` (18,530), `E-Charging Document Canceled by ICE` (7,496), `B-Relief Granted` (5,435), `0-Withdrawal Permitted - I-275 Issued` (1,531), `L-Legalization - Permanent Residence Granted` (723), `7-Died` (216), `D-IJ/BIA Dismissed` (201), `5-Title 50 Expulsion` (94), `Z-SAW - Permanent Residence Granted` (63), `10-USC Prosecution Case Closed` (12) |
| `case_category` | 35 | Bracketed INA case codes; largest are `[8C] Excludable / Inadmissible - Administrative Final Order Issued` (268,352), `[8B] … Under Adjudication by IJ` (160,213), `[16] Reinstated Final Order` (155,405), `[1A] Voluntary Departure` (54,695), `[3] Deportable - Administratively Final Order` (38,044). 13 values have fewer than 350 rows nationally. |
| `apprehension_state_filled_in` | 64 | All 50 states plus DC, territories, Armed Forces codes, and 4 stray non-US values (`CHIAPAS` 2, `TAMAULIPAS` 1, `MEXICO` 1, `OTHER` 3). `GEORGIA` = 28,220. |
| `citizenship_country` | 207 | Mexico (332,924), Guatemala (107,839), Honduras (88,922), Venezuela (60,075), Nicaragua (49,217), … |
| `departure_country` | 214 | Mexico (276,227), Guatemala (83,059), Honduras (68,745), … |
| `apprehension_city` | 18,513 | Free text with case variants — `Dallas` (19,188) and `DALLAS` (6,762) are the same city, as are `CONROE` (15,085) and `Conroe` (14,595). |
| `event_landmark` | 6,749 | e.g. `MTG GENERAL AREA, NON-SPECIFIC` (26,928), `HARRIS COUNTY JAIL, HOUSTON, TX` (10,169), `CAP - MARICOPA COUNTY SHERIFFS OFFICE JAIL` (4,692), `ATLANTA, GA` (4,635). |

#### Suppression Markers

**None.** This is FOIA record-level data, not a published aggregate. Missing
values are absent, not starred or coded. Two nulls are nonetheless *meaningful*
rather than absent:

| Column | Meaning of NULL / sentinel |
|--------|---------------------------|
| `case_threat_level` | The string `NA` (558,181 rows) means ICE has **no record of a criminal conviction**, per the codebook. It is information, not missingness, and must not be dropped or converted to NULL silently. |
| `final_order_date` | NULL means no final removal order has been issued — consistent with `final_order_yes_no = NO`. |

## ETL Considerations

1. **There is no county column.** The DDP codebook documents an
   "Apprehension County" field, but it is **not present in this release**. The
   only sub-state geography is `apprehension_city`, free text with 18,513
   distinct values and inconsistent casing. Two consequences:
   - This topic can only be published at `detail_level = "state"` unless a
     city→county crosswalk is built first. A county-grain gold table would need
     one, and the source's own caveat ("values appear to be entered manually,
     with variations… look for the names of cities, towns, counties, and
     boroughs") says how noisy that would be.
   - Publishing state-only means `county_fips` is NULL on every row, which is
     exactly what `IMMIGRATION_DOMAIN_CONFIG`'s `states` rule expects.

2. **`apprehension_aor` is not Georgia.** The Atlanta Area of Responsibility
   (55,818 arrests) covers Georgia, North Carolina, and South Carolina. Georgia
   by `apprehension_state_filled_in` is 28,220. Never use the AOR as a state
   filter; keep it as a categorical if it is kept at all.

3. **Use `apprehension_state_filled_in`, not `apprehension_state_original`.**
   DDP back-fills missing states from `event_landmark`; the filled column is
   4.6% null against 12.1%, and yields 28,220 Georgia rows against 26,822.
   Document that ~1,400 Georgia arrests are attributed by DDP inference, not by
   ICE's own state field.

4. **Deduplicate before counting.** ICE records the same arrest more than once
   for administrative reasons. DDP flags them: `duplicate_episode_first` is
   TRUE for the first arrest in each 24-hour episode, and `duplicate_drop_row`
   is DDP's recommended drop flag. Decide one rule, apply it, and record the
   dropped-row count on the manifest. An undeduplicated count overstates
   arrests.

5. **Known-bad dates and years (§4b: NULL the cell, keep the row, log it).**
   - `final_order_date` reaches **2026-09-02**, after the 2026-08-06 data
     cutoff. A future-dated order is impossible.
   - `departed_date` starts **1923-09-14** and `final_order_date`
     **1919-07-12**; `birth_year` runs **1900 to 2026**. A birth year equal to
     the arrest year, or a departure predating ICE's existence, is not a real
     value.
   - Set an explicit plausibility window per column and mask outside it.

6. **`287(g)` appears under two spellings** in `final_program`: `287G Program`
   (12,470) and `287g Task Force` (2,246) — and again as `287(g) Program`
   (53,219) in `apprehension_method`. These are three different facts, not
   three spellings of one: the method field flags any 287(g) arrest, the
   program field distinguishes the jail-model program from the task-force
   model. Map deliberately and record both recodes on the manifest; do **not**
   collapse them into one bucket without saying so.

7. **The first and last calendar years are partial.** 2022 covers October
   through December only (the FOIA window opens on the FY2023 boundary) and
   2026 stops on August 6. Both must be named in the contract `limitations`,
   or every chart will show a spurious dip at each end.

8. **`case_category`, `case_status` and `apprehension_method` have long tails.**
   13 `case_category` values have under 350 rows nationally; several
   `apprehension_method` values have under 50. At Georgia + county + month grain
   these become one- and two-person cells. The domain's disclosure-control rule (settled 2026-09-06; `src/etl/immigration/CLAUDE.md`, enforced by `check_disclosure_control`) applies: **`month` at state level only, county counts below 5 NULLed, county never crossed with nationality or citizenship country**, plus complementary suppression and a complete county grid so a blanked cell is not recoverable by subtraction or by the row's mere existence. This topic has no county
   column, so it publishes at state grain and may carry `month`.

9. **`unique_identifier` is a person key and never reaches gold.** It is in
   `forbidden_fact_columns`, so the validator fails the transform if it
   survives. It is useful *during* the transform for deduplication and for
   distinguishing arrests from people arrested — 896,393 arrests involve
   812,824 distinct identifiers, so a "people arrested" metric is not the same
   number as an "arrests" metric. If both are published they are two measure
   families and therefore two topics.

10. **`final_program_group` and `sheet_original` are constants** (`ICE` and
    `Details`); `file_original` and `row_original` are provenance into the
    source workbook. None belongs in gold.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `apprehension_date` | fact_key | `year`, `month` | Calendar year (Int32) + `"01"`–`"12"` string month |
| `apprehension_state_filled_in` | fact_key | `county_fips` | Filter to Georgia; `county_fips` is NULL at state detail |
| `apprehension_state_original` | not_in_gold | — | Superseded by the filled-in column; higher null rate |
| `apprehension_city` | not_in_gold | — | Free text, 18,513 variants; revisit only if a city→county crosswalk is built |
| `apprehension_aor` | fact_categorical | `ice_field_office` | Multi-state; keep only if the topic reports by field office |
| `apprehension_method` | fact_categorical | `apprehension_method` | 28 values; normalize to snake_case |
| `apprehension_method_simple` | fact_categorical | `apprehension_method_group` | DDP's 4-way recode; prefer this as the primary breakdown |
| `apprehension_criminality` | fact_categorical | `criminality` | Strip the leading `1 `/`2 `/`3 ` rank prefix |
| `final_program` | fact_categorical | `ice_program` | See consideration 6 on 287(g) |
| `case_category` | fact_categorical | `case_category` | Long tail; consider grouping |
| `case_status` | fact_categorical | `case_status` | Long tail |
| `case_threat_level` | fact_categorical | `threat_level` | Keep `NA` as an explicit value, not NULL |
| `citizenship_country` | fact_categorical | `citizenship_country` | 207 values; not a demographics-dimension FK |
| `gender` | fact_key | `demographic` | Agency-assigned, not self-reported — say so in `limitations` |
| `birth_year` | fact_categorical | `age_group` | Derive an age band at arrest; do not publish the raw year |
| `final_order_yes_no` | fact_categorical | `has_final_order` | |
| `departure_country` | fact_categorical | `departure_country` | Only populated for departed cases (35.1% null) |
| `departed_date` / `final_order_date` | not_in_gold | — | Downstream events, not properties of the arrest |
| `event_landmark` | not_in_gold | — | 6,749 free-text values, 22.4% null |
| `unique_identifier` | not_in_gold | — | **PII.** Transform-time use only (dedup / distinct-people counts) |
| `duplicate_episode_identifier`, `duplicate_episode_first`, `duplicate_likely`, `duplicate_drop_row` | not_in_gold | — | Transform-time dedup controls; record the applied rule on the manifest |
| `final_program_group`, `sheet_original` | not_in_gold | — | Constants |
| `file_original`, `row_original` | not_in_gold | — | Source-workbook provenance |
| (derived) | fact_metric | `arrests` | **Key metric** — count of arrest rows at the grain, `unit: count` |
