# ice_detention_stints — Bronze Data Structure

## Overview

- Topic: ice_detention_stints
- Source: deportation_data (Deportation Data Project, processed ICE detentions
  at the **stint** level)
- Files: 1 data file (`ice_detention_stints_2026-08-06.parquet`, 3,202,317 rows
  x 53 columns), plus the archived DDP ICE codebook
- Unreadable files: none
- Year representation: **no year column.** `book_in_date_time` (Datetime, UTC)
  is the event date for a stint; `stay_book_in_date_time` is the start of the
  enclosing stay. Gold `year`/`month` derive from `book_in_date_time`.
- Filename-to-data year offset: n/a — `2026-08-06` is the release's coverage
  end date.
- Detail levels: **state and county.** Every row carries the detention
  facility's `state`, `county`, and `city`, geocoded by DDP from the facility's
  address. County is 10.6% null nationally.
- Percentage scale: no percentage columns. Two numeric measures are durations
  (`stint_length_days`, `stay_length_days`) and two are dollars
  (`bond_posted_amount`, `initial_bond_set_amount`).
- Checksums generated: 2026-09-06

## Source Provenance

- **Source URL**: https://deportationdata.org/data/processed/ice.html →
  https://github.com/deportationdata/ice/raw/refs/heads/main/data/detention-stints-latest.parquet
- **Retrieved**: 2026-09-06
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.deportation_data.download` (URL read
  from the DDP page at run time; see `_provenance.md`)
- **Citation**: government data provided by ICE in response to a FOIA request
  (*Hausman v. ICE*), processed by the Deportation Data Project, and analyzed
  by Georgia Civic Data.

## File Checksums

Generated: 2026-09-06

| File | SHA-256 |
|------|---------|
| ice_detention_stints_2026-08-06.parquet | bb5a325eede44ac819a47ffd322a58f503b11019921e9d5e62607ec351ff0068 |
| ddp_ice_codebook.html | eb6a14fc6ee8c31acbc9bb07b46862250def865e0533d13c1e5eb83cee3af252 |

## Summary

One row per **book-in to a particular detention facility** — 3,202,317
nationally, **134,281 in Georgia**. A "stint" is time at one facility; a person
transferred between facilities has several stints inside one *stay* (see the
sibling `ice_detention_stays` topic). This is the **facility-level** table:
the substance is where people were held, how long (`stint_length_days`), why
they left (`detention_release_reason`, dominated by `Transferred`), and what
bond was set or posted. It is the only DDP table that resolves Georgia to
specific counties: Stewart, Charlton (Folkston), Fulton, Irwin, Clayton, Floyd,
Cobb, Hall, Chatham, Bryan, Telfair, and Bartow.

## Measure-Family Assessment

- **Families found**: 2
- **Verdict**: SPLIT REQUIRED into 2 topics *if both are published*

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A book-in to one detention facility | count of rows; `stint_length_days` | `stints` (count) or `avg_stint_length_days` | ice_detention_stints |
| 2 | A bond decision on a detained person | `initial_bond_set_amount`, `bond_posted_amount`, `bond_posted_date` | `avg_bond_posted_amount` | ice_detention_bonds |

The bond columns measure a **different event** from the book-in: a bond is set
or posted by an immigration judge or ICE, not by the act of being booked into a
facility, and the columns are 93–95.5% null because most stints have no bond at
all. Per `data-cleaning-standards` §2a that is a separate measure family at the
same grain, and choosing between "stints" and "average bond" as the headline
metric would be arbitrary — the §2a signal for a two-family source.

Simplest resolution: publish family 1 only, and leave bonds for a later topic
built on the same bronze. If both are published, each runs its own pipeline
against this shared bronze and the two reports cross-reference each other.

## Eras

One era — a single file with a single column set.

### Era 1: 2021-10-01 to 2026-08-06 (stint book-ins)

Grouped by role; 53 columns.

**Geography (DDP-derived from the facility address)**

| Column | Type | Description |
|--------|------|-------------|
| `state` | String | Two-letter state of the detention facility. 56 values. `GA` = 134,281. |
| `county` | String | County name of the facility, from lat/lon. 361 values, 10.6% null. |
| `city` | String | City of the facility. 434 values, 10.6% null. |
| `core_based_statistical_area` / `_code` / `_type` | String | CBSA name, 5-digit GEOID, and `Metro`/`Micro`. 26.0% null (facilities outside any CBSA). |
| `federal_court_district_of_confinement` | String | 93 values, 10.6% null. |
| `federal_court_circuit_of_confinement` | String | 13 values, 10.6% null. |

**Facility and stint**

| Column | Type | Description |
|--------|------|-------------|
| `detention_facility` | String | Facility name. **758 distinct.** |
| `detention_facility_code` | String | ICE DETLOC code. **740 distinct** — fewer than names (see ETL consideration 3). |
| `book_in_date_time` | Datetime (UTC) | Start of this stint. |
| `book_out_date_time` | Datetime (UTC) | End of this stint. 2.1% null = still held at extraction. |
| `stint_length_days` | Float64 | Duration in days, fractional. 2.1% null. |
| `detention_release_reason` | String | Why this stint ended. 29 values; `Transferred` dominates. |
| `stint_ID` | String | DDP row id. 3,191,351 distinct; 0.3% null. **Never reaches gold.** |

**Stay (the enclosing period of detention)**

| Column | Type | Description |
|--------|------|-------------|
| `stay_book_in_date_time` | Datetime (UTC) | Start of the whole stay. |
| `stay_book_out_date_time` | Datetime (UTC) | End of the stay. 6.0% null. |
| `stay_length_days` | Float64 | Stay duration in days. 6.0% null. |
| `stay_release_reason` | String | Why the stay ended. 29 values; `Removed` dominates. |
| `stay_ID` | String | 1,264,757 distinct — exactly the row count of `ice_detention_stays`. **Never reaches gold.** |

**Person and case**

| Column | Type | Description |
|--------|------|-------------|
| `unique_identifier` | String | Anonymized A-number. 1,174,421 distinct. **PII.** |
| `birth_year` | Int32 | 1886 – 2026. |
| `gender` | String | Male / Female / Unknown. |
| `ethnicity` | String | Hispanic-origin flag. 4 values, 45.4% null. |
| `marital_status` | String | 7 values, 0.5% null. |
| `religion` | String | 358 uncontrolled values, **97.8% null**. |
| `citizenship_country` / `departure_country` | String | 210 / 220 values. |
| `entry_status` | String | 60 values, 9.2% null. |
| `entry_date` | Date | 1916-12-26 – 2026-08-05, 43.4% null. |
| `book_in_criminality` | String | 3 values. |
| `case_threat_level` | String | `NA` / `1` / `2` / `3`. |
| `felon` | String | 5 values, 47.8% null. |
| `conviction` | String | DDP's UCR recode: `None` / `Nonviolent crime` / `Violent crime`. |
| `msc_charge` / `most_serious_conviction_code` | String | 430 / 425 values, 68.2% null. |
| `final_charge` | String | 190 values, 23.8% null. |
| `case_category` / `case_status` | String | 34 / 17 values. |
| `final_order_yes_no` / `final_order_date` | String / Date | 55.5% of order dates null. |
| `departed_date` | Date | 1923-09-14 – 2026-08-05, 26.0% null. |
| `final_program` | String | 31 values, 3.3% null. |
| `apprehension_final_program_group` | String | `ICE` (2,151,612) / `CBP` (945,405), 3.3% null. |

**Bond (see the measure-family split)**

| Column | Type | Description |
|--------|------|-------------|
| `initial_bond_set_amount` | **String** | Dollar amount stored as text. 164 values, **93.0% null**. |
| `bond_posted_amount` | Float64 | $50 – $750,000. **93.0% null**. |
| `bond_posted_date` | Date | 1981-01-16 – 2026-08-05. **95.5% null**. |

**Provenance / control**

`duplicate_likely`, `duplicate_likely_sameday`, `duplicate_drop_row` (Boolean),
`file_original` (5 values), `sheet_original` (3 values), `row_original` (Int32).

#### Statistics

| Column | Min | Max |
|--------|-----|-----|
| `book_in_date_time` | **2021-10-01 14:47 UTC** | 2026-08-06 00:48 UTC |
| `book_out_date_time` | 2022-10-01 01:25 UTC | 2026-08-06 00:05 UTC |
| `stay_book_in_date_time` | **2004-05-12 17:43 UTC** | 2026-08-06 00:48 UTC |
| `stint_length_days` | 0.0 | 1,639.2 |
| `stay_length_days` | 0.0 | **8,116.7** |
| `birth_year` | **1886** | **2026** |
| `entry_date` | **1916-12-26** | 2026-08-05 |
| `final_order_date` | **1919-07-12** | 2026-08-05 |
| `departed_date` | **1923-09-14** | 2026-08-05 |
| `bond_posted_amount` | 50.0 | 750,000.0 |

Rows per calendar year of `book_in_date_time` (national | Georgia):

| Year | National | Georgia |
|------|----------|---------|
| 2021 (Oct–Dec) | 189 | 31 |
| 2022 | 127,736 | 6,021 |
| 2023 | 528,925 | 20,976 |
| 2024 | 573,398 | 21,151 |
| 2025 | 1,115,539 | 42,134 |
| 2026 (through Aug 6) | 856,530 | 43,968 |

#### Null Counts

Highest first, of 3,202,317 rows:

| Column | Nulls | % |
|--------|-------|---|
| `religion` | 3,131,884 | 97.8% |
| `bond_posted_date` | 3,057,507 | 95.5% |
| `initial_bond_set_amount` | 2,978,477 | 93.0% |
| `bond_posted_amount` | 2,976,682 | 93.0% |
| `msc_charge` / `most_serious_conviction_code` | 2,183,532 | 68.2% |
| `final_order_date` | 1,777,339 | 55.5% |
| `felon` | 1,529,798 | 47.8% |
| `ethnicity` | 1,452,724 | 45.4% |
| `entry_date` | 1,390,041 | 43.4% |
| `departure_country` / `departed_date` | ~832,000 | 26.0% |
| `core_based_statistical_area` (+ code, type) | 832,672 | 26.0% |
| `final_charge` | 763,550 | 23.8% |
| `county` | 340,198 | 10.6% |
| `city`, `federal_court_*_of_confinement` | ~339,100 | 10.6% |
| `entry_status` | 296,034 | 9.2% |
| `stay_book_out_date_time` / `stay_release_reason` / `stay_length_days` | 192,082 | 6.0% |
| `final_program`, `apprehension_final_program_group` | 105,300 | 3.3% |
| `book_out_date_time` / `detention_release_reason` / `stint_length_days` | 65,894 | 2.1% |
| `case_category` / `case_status` / `case_threat_level` / `final_order_yes_no` | 17,140 | 0.5% |
| `marital_status` | 14,463 | 0.5% |
| `unique_identifier` / `stay_ID` / `stint_ID` / `duplicate_likely` | 10,918 | 0.3% |
| `state` | 5,642 | 0.2% |

#### Categorical Columns

| Column | Distinct | Values |
|--------|----------|--------|
| `book_in_criminality` | 3 | `3 Other Immigration Violator` (1,429,667), `1 Convicted Criminal` (1,011,930), `2 Pending Criminal Charges` (760,720) |
| `conviction` | 3 | `None` (2,183,554), `Nonviolent crime` (920,016), `Violent crime` (98,747) |
| `ethnicity` | 3 + null | `Hispanic Origin` (1,583,042), `Not of Hispanic Origin` (138,839), `Unknown` (27,712) |
| `gender` | 3 | `Male` (2,857,183), `Female` (344,395), `Unknown` (739) |
| `case_threat_level` | 4 | `NA` (2,166,367), `1` (435,626), `3` (338,652), `2` (244,532) |
| `apprehension_final_program_group` | 2 + null | `ICE` (2,151,612), `CBP` (945,405) |
| `core_based_statistical_area_type` | 2 + null | `Metro` (2,115,745), `Micro` (253,900) |
| `felon` | 4 + null | `Not an Aggravated Felon` (1,617,746), `Other` (33,982), `Drugs` (15,833), `Both (drug and other agg felon convictions)` (4,958) |
| `marital_status` | 6 | `Unknown` (1,438,470), `Single` (1,424,631), `Married` (280,616), `Divorced` (35,361), `Separated` (6,402), `Widowed` (2,374) |
| `detention_release_reason` | 29 | `Transferred` (1,947,094), `Removed` (768,885), `Paroled` (106,008), `Order of recognizance` (67,218), `Bonded Out - IJ` (51,968), `Paroled - Fear Found` (40,809), `U.S. Marshals or other agency` (31,755), `Paroled - Humanitarian` (19,927), `Voluntary departure` (13,626), `Voluntary Return` (13,204), `Court Ordered` (12,945), `Order of supervision` (12,535), `Processing Disposition Changed Locally` (12,273), `Order of Recognizance - Humanitarian` (10,672), `Bonded Out - Field Office` (9,986), `Relief Granted by IJ` (6,686), `Proceedings Terminated` (4,485), `Order of Supervision - No SLRRFF` (2,748), `Order of Supervision - Humanitarian` (1,577), `Paroled - Public Benefit` (959), `Order of Supervision - Re-Release` (504), `Withdrawal` (436), `Died` (49), `Escaped` (49), `ORR - Office of Refugee Resettlement` (12), `Title 42 Return` (9), `ORR-Runaway` (2), … |
| `stay_release_reason` | 29 | `Removed` (2,265,580), `Paroled` (157,100), `Bonded Out - IJ` (121,570), `Order of recognizance` (113,836), `Paroled - Fear Found` (62,895), `U.S. Marshals or other agency` (57,567), `Voluntary departure` (41,848), `Court Ordered` (37,970), `Paroled - Humanitarian` (32,457), `Order of supervision` (26,337), `Relief Granted by IJ` (15,781), `Voluntary Return` (14,781), `Bonded Out - Field Office` (14,262), `Transferred` (13,681), … `Died` (184), `Escaped` (108) |
| `final_program` | 31 | `ERO Criminal Alien Program` (1,348,994), `Border Patrol` (856,993), `Fugitive Operations` (378,146), `Non-Detained Docket Control` (142,013), `Alternatives to Detention` (75,489), `Inspections - Land` (70,737), `Detained Docket Control` (51,411), `Homeland Security Investigations` (44,770), `Detention and Deportation` (38,023), **`287G Program` (35,125)**, `Inspections - Air` (16,681), `Mobile Criminal Alien Team` (14,688), **`287g Task Force` (5,599)**, … |
| `entry_status` | 60 | `Not  Applicable` (1,933,602 — **note the double space**), `PWA Mexico` (809,982), `Other Applicant for Admission` (32,263), `No Documents` (31,735), `Non-Immigrant` (20,062), … |
| `state` | 56 | `TX` (919,014), `LA` (436,698), `AZ` (345,465), `FL` (281,900), `CA` (191,563), **`GA` (134,281)**, `MS` (73,679), … plus `PR`, `GU`, `VI`, `MP`, and `CU` (962 — Guantánamo Bay) |
| `county` | 361 | `Pinal` (245,647), `Rapides` (155,632), `Cameron` (146,771), `El Paso` (109,032), … `Stewart` (47,744), `Charlton` (42,583) |
| `religion` | 358 | Uncontrolled free text with heavy case and abbreviation variance: `CATHOLIC` (28,514), `Unknown` (7,665), `CATH` (6,263), `Catholic` (4,292), `Christian` (3,766), `UNKNOWN` (2,434), `CHRISTIAN` (2,325), `NTA` (2,165), `unknown` (1,178), `UNK` (726), `catholic` (301), `A01` (209) |

#### Georgia facilities

All 18 (facility, code, county) combinations with a Georgia `state`:

| Facility | DETLOC | County | Stints |
|----------|--------|--------|--------|
| STEWART DETENTION CENTER | STWRTGA | Stewart | 47,744 |
| ATLANTA DIST. HOLD RM | ATLHOLD | Fulton | 27,970 |
| FOLKSTON MAIN IPC | FIPCMGA | Charlton | 22,932 |
| FOLKSTON D RAY ICE PROCESSING CTR | FIPCDGA | Charlton | 11,112 |
| FOLKSTON ANNEX IPC | FIPCAGA | Charlton | 8,539 |
| IRWIN COUNTY DETENTION CENTER | IRWINGA | Irwin | 5,085 |
| ROBERT A DEYTON DETENTION FAC | RADDFGA | Clayton | 4,567 |
| ATLANTA U.S. PEN. | BOPATL | Fulton | 4,295 |
| SAVANNAH HOLD ROOM | SAVHOLD | **(null)** | 996 |
| FLOYD COUNTY JAIL | FLOYDGA | Floyd | 695 |
| COBB CO SHERIFFS OFC ADULT DET CTR | COBBJGA | Cobb | 272 |
| HALL CO JAIL | HALLJGA | Hall | 30 |
| CHATHAM COUNTY JAIL | CHTHMGA | Chatham | 22 |
| ATLANTA PRETRIAL DETN CTR | ATLANGA | Fulton | 11 |
| COBB COUNTY JAIL | **COBBJGA** | Cobb | 5 |
| BRYAN COUNTY JAIL | BRYANGA | Bryan | 4 |
| MCRAE CORRECTIONAL FACILITY, CCA | BOPRAE | Telfair | 1 |
| BARTOW CO JAIL | BARTOGA | Bartow | 1 |

#### Suppression Markers

**None** — FOIA record-level data, no suppression codes. Meaningful nulls and
sentinels:

| Column | Meaning |
|--------|---------|
| `case_threat_level = 'NA'` | ICE has no record of a criminal conviction (codebook). Information, not missingness. |
| `book_out_date_time` NULL | The person was **still held at that facility** when the data was extracted. Not missing data. |
| `stay_book_out_date_time` NULL | Still in ICE detention at extraction. |
| `entry_status = 'Not  Applicable'` | Literal value with a double space — 60% of rows. |

## ETL Considerations

1. **County is available but sparse, and 10.6% null.** Georgia resolves to just
   **12 named counties** out of 159, and `SAVANNAH HOLD ROOM` (996 stints) has
   a NULL county despite a GA state. A county-grain gold table here maps ICE
   detention capacity, not where Georgians live — say so in `limitations`, or
   readers will read Stewart County (population ~6,000) as having 47,744
   residents detained.

2. **A stint's county is the facility's, never the person's.** Nothing in this
   table says where the detained person is from. Do not label a county-grain
   metric "detentions of people from X County".

3. **Facility names and codes are not 1:1.** 758 names against 740 codes.
   In Georgia, `COBBJGA` appears as both `COBB CO SHERIFFS OFC ADULT DET CTR`
   (272) and `COBB COUNTY JAIL` (5). Key any facility grouping on the **code**,
   not the name, and record the name collisions on the manifest.

4. **The coverage window starts before the advertised one.** DDP advertises
   2022-10-01, but `book_in_date_time` reaches back to **2021-10-01** and
   `stay_book_in_date_time` to **2004-05-12**. These are stints and stays that
   began before the FOIA window and were still open inside it. **Correction
   (2026-09-06, found at transform time):** the pre-window residue is
   **24,974 rows nationally / 1,597 in Georgia** — every book-in from
   2021-10-01 through 2022-09-30 (ramping to 822 national rows in September
   2022), all with a book-out on or after 2022-10-03. An earlier version of
   this doc counted only calendar 2021 (189 / 31). The domain rule filters to
   the window; record the drop on the manifest.

5. **Known-bad values to NULL (§4b).** `stay_length_days` reaches **8,116.7
   days** (22 years) — not a real ICE stay, and a direct consequence of the
   2004 `stay_book_in_date_time`. `birth_year` runs **1886–2026**;
   `entry_date` starts 1916; `final_order_date` starts 1919; `departed_date`
   starts 1923. Set a plausibility window per column, NULL outside it, keep
   the row, log the masked count.

6. **`initial_bond_set_amount` is a String, `bond_posted_amount` is a Float64.**
   The same quantity in two types. Cast deliberately; do not assume the string
   column is clean (164 distinct values, all seen so far numeric).

7. **`religion` is uncontrolled free text and 97.8% null.** 358 values that are
   mostly case variants of the same handful (`CATHOLIC`/`CATH`/`Catholic`),
   plus junk codes (`NTA`, `A01`). Do not promote it to gold.

8. **Drop the fields the codebook cannot explain.** The ICE codebook says
   outright it does not know what `Entry Status`, `Lead Source`, and the
   `(Yes/no)` flag family mean. Per `src/etl/immigration/CLAUDE.md`, a field
   whose meaning the codebook cannot state does not reach gold; note the
   exclusion here rather than guessing.

9. **Counting stints is not counting people.** 3,202,317 stints belong to
   1,264,757 stays and 1,174,421 distinct people. Each is a different metric
   and therefore a different measure family. If the topic's headline is
   "detentions", say in `key_metric` which of the three it counts. For
   person-level questions use `ice_detention_stays` instead — DDP's own
   guidance is stints for facility analysis, stays for individual analysis.

10. **287(g) again appears under two labels** in `final_program`: `287G Program`
    (35,125) and `287g Task Force` (5,599). Same treatment as in
    `ice_arrests` — map deliberately and record both recodes.

11. **The first and last calendar years are partial**, and 2021 is a 189-row
    fragment. Name all three endpoints in `limitations`.

12. **Small cells are the binding constraint here.** `BARTOW CO JAIL` and
    `MCRAE CORRECTIONAL FACILITY` each have **one** Georgia stint;
    `BRYAN COUNTY JAIL` has four. Measured across the whole topic, county x
    year x month x citizenship is **39.4% one-person cells** — the
    measurement that produced the ban on that crossing. The domain's disclosure-control rule (settled 2026-09-06; `src/etl/immigration/CLAUDE.md`, enforced by `check_disclosure_control`) applies: **`month` at state level only, county counts below 5 NULLed, county never crossed with nationality or citizenship country**, plus complementary suppression and a complete county grid so a blanked cell is not recoverable by subtraction or by the row's mere existence.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `book_in_date_time` | fact_key | `year`, `month` | Calendar year (Int32) + `"01"`–`"12"` month |
| `state` | fact_key | `county_fips` | Filter to `GA`; NULL at state detail |
| `county` | fact_key | `county_fips` | Name → 5-digit FIPS via `add_county_fips()`; 10.6% null |
| `city` | not_in_gold | — | Facility city; belongs to a facility dimension if one is ever built |
| `detention_facility_code` | fact_categorical | `detention_facility_code` | Only if the topic reports by facility; key on the code, not the name |
| `detention_facility` | dimension_attribute | — | Facility name; needs a facility dimension, which the domain does not have |
| `core_based_statistical_area*`, `federal_court_*` | not_in_gold | — | Out of scope for a Georgia county/state product |
| `detention_release_reason` | fact_categorical | `release_reason` | 29 values; normalize to snake_case |
| `book_in_criminality` | fact_categorical | `criminality` | Strip the rank prefix |
| `conviction` | fact_categorical | `conviction_type` | DDP's UCR recode |
| `case_threat_level` | fact_categorical | `threat_level` | Keep `NA` as an explicit value |
| `citizenship_country` | fact_categorical | `citizenship_country` | 210 values |
| `gender` | fact_key | `demographic` | Agency-assigned |
| `birth_year` | fact_categorical | `age_group` | Derive a band; never publish the raw year |
| `final_program` | fact_categorical | `ice_program` | See consideration 10 |
| `apprehension_final_program_group` | fact_categorical | `arresting_agency_group` | `ICE` / `CBP` — the closest thing in this table to an arresting agency |
| `stint_length_days` | fact_metric | `avg_stint_length_days` | `unit: ratio`; NULL when still held |
| (derived) | fact_metric | `stints` | **Key metric candidate** — count of book-ins, `unit: count` |
| `stay_length_days`, `stay_release_reason`, `stay_book_*` | not_in_gold | — | Stay-level attributes repeated on every stint; use `ice_detention_stays` |
| `initial_bond_set_amount`, `bond_posted_amount`, `bond_posted_date` | not_in_gold | — | **Second measure family** — a separate topic if published |
| `unique_identifier`, `stay_ID`, `stint_ID` | not_in_gold | — | **PII / person keys.** Transform-time only |
| `ethnicity`, `marital_status`, `religion`, `entry_status`, `entry_date`, `felon`, `msc_charge`, `most_serious_conviction_code`, `final_charge` | not_in_gold | — | High null rates, uncontrolled vocabularies, or meanings the codebook cannot state |
| `case_category`, `case_status`, `final_order_yes_no`, `final_order_date`, `departed_date`, `departure_country` | not_in_gold | — | Case-lifecycle attributes, not properties of this book-in |
| `duplicate_likely`, `duplicate_likely_sameday`, `duplicate_drop_row` | not_in_gold | — | Transform-time dedup controls |
| `file_original`, `sheet_original`, `row_original` | not_in_gold | — | Source-workbook provenance |
