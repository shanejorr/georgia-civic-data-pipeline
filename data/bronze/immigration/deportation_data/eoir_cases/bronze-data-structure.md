# eoir_cases — Bronze Data Structure

> **TOPIC ID RETIRED (§2a split, 2026-09-06).** This bronze source holds four
> measure families and is retained under the parent id; `topic-status.yaml`
> marks `eoir_cases` `approved: false, retired: true`. Gold is built per
> family, each transform reading this directory directly:
> `eoir_case_outcomes` (family 1 — built:
> `src/etl/immigration/deportation_data/eoir_case_outcomes/transform.py`,
> key metric `removal_order_rate`), and the later builds
> `eoir_representation` (family 2), `eoir_bond_decisions` (family 3) and
> `eoir_asylum_decisions` (family 4). Do NOT author a transform under the id
> `eoir_cases`; never delete its tracker entry (its presence stops
> `sync_topic_status.py` re-adding the id). The freshness gate runs against
> this parent id: `uv run python scripts/check_bronze_freshness.py immigration
> deportation_data eoir_cases`.

## Overview

- Topic: eoir_cases
- Source: deportation_data (Deportation Data Project, processed EOIR immigration
  court Case database)
- Files: 1 data file (`eoir_cases_2026-08-01.parquet`, 10,853,283 rows x 119
  columns), plus the archived DDP EOIR codebook
- Unreadable files: none
- Year representation: **no year column.** Several candidate event dates exist;
  `nta_date` (the Notice to Appear that opens the case) is the natural gold
  `year`/`month` source. `ij_or_bia_completion_date_last` is the alternative if
  the topic is about *decisions* rather than *filings*.
- Filename-to-data year offset: n/a — `2026-08-01` is the release's coverage
  end date.
- Detail levels: **state and county.** Uniquely among the DDP sources this
  table ships ready-made `state_fips_code` (2-char) and `county_fips_code`
  (5-char, zero-padded) — no name-to-FIPS crosswalk needed. Georgia resolves to
  **155 distinct county FIPS codes** with **zero nulls** inside the Georgia
  subset.
- Percentage scale: no percentage columns. Nine `*_days` columns are durations
  and six `*bond_amount*` columns are dollars.
- Checksums generated: 2026-09-06

## Source Provenance

- **Source URL**: https://deportationdata.org/data/processed/eoir.html →
  https://github.com/deportationdata/eoir/raw/refs/heads/main/data/cases.parquet
- **Retrieved**: 2026-09-06
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.deportation_data.download` (URL read
  from the DDP page at run time; see `_provenance.md`)
- **Licence**: CC-0 (no rights reserved), per the DDP page.
- **Citation**: data posted by the Executive Office for Immigration Review,
  processed by the Deportation Data Project, and analyzed by Georgia Civic
  Data.

Unlike the ICE sources this is **not** FOIA-obtained: EOIR posts its Case
database monthly to its own FOIA Library. DDP flattens the linked tables
(`A_TblCase`, `B_TblProceeding`, `tblAppeal`, `D_TblAssociatedBond`,
`tbl_CustodyHistory`, `tbl_Court_Appln`, plus lookup tables) into one row per
case, decoding every code column into a matching label column.

## File Checksums

Generated: 2026-09-06

| File | SHA-256 |
|------|---------|
| eoir_cases_2026-08-01.parquet | f1f759e696680c7b1372ef04253cff3d0e8db0b84683362ea7d7e45e3c4a17e4 |
| ddp_eoir_codebook.html | e5a9e861a8937ae8f385363c380b3a7c6d65d589f71b6426afa811c7432e85ea |

## Summary

Every immigration court case since October 1997 — 10,853,283 nationally,
**384,027 with a Georgia address of record** — one row per case, carrying its
outcome (`case_outcome`), whether the respondent had a lawyer (`represented`),
whether the hearing happened in absentia (`in_absentia`), the asylum and
related relief decisions, the bond decisions, the custody status, and how long
everything took. This is by far the deepest of the immigration sources: it
spans 29 years against the ICE tables' four, and it is the only one that
reaches **155 of Georgia's 159 counties** rather than the dozen that hold a
detention facility.

Georgia's two immigration courts dominate its caseload: Atlanta (`ATL` 221,141
plus `ATD` 40,794) and Lumpkin (`SDC` 100,643), the court inside Stewart
Detention Center.

## Measure-Family Assessment

- **Families found**: 4
- **Verdict**: SPLIT REQUIRED into up to 4 topics

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | An immigration court case and how it ended | count of rows; `case_outcome`; `in_absentia`; `nta_date_to_ij_*_days` | `removal_order_rate` (proportion) | eoir_case_outcomes |
| 2 | Whether the respondent had counsel | `represented`, `e28_date` | `represented_rate` (proportion) | eoir_representation |
| 3 | A bond proceeding | `bond_decision_*`, `initial_bond_amount_*`, `new_bond_amount_*`, `bond_*_date_*` | `avg_bond_amount` | eoir_bond_decisions |
| 4 | An application for relief and its decision | `asylum_decision_last`, `withholding_decision_last`, `cat_decision_last`, `adjustment_decision_last`, `*_cancellation_decision_last` | `asylum_grant_rate` (proportion) | eoir_asylum_decisions |

Applying the §2a litmus tests: choosing one headline metric across "share of
cases ending in a removal order", "share of respondents with a lawyer",
"average bond set", and "share of asylum applications granted" is plainly
arbitrary; a one-sentence summary needs three "and"s; and the four groups have
structurally different coverage (bond columns are 89.6–99.9% null, asylum
decisions exist for the 22% of cases with an application, representation is
defined for every case). Four events, four families.

Each proposed topic runs its own pipeline against this shared bronze, and the
sibling reports must cross-reference each other. Family 1 is the natural first
topic.

## Eras

One era — a single file with a single column set. Note that the *data* spans
29 years and EOIR's own recording practices changed over that period (see ETL
Considerations), but the column set does not.

### Era 1: 1997-10-01 to 2026-08-01 (by `nta_date`)

**Identity and geography**

| Column | Type | Description |
|--------|------|-------------|
| `idncase` | Int32 | EOIR case id. 2,046,920 – 15,683,797. **Never reaches gold.** |
| `state` / `state_fips_code` | String | Respondent's state of record. **2-char zero-padded FIPS.** 4.8% null. |
| `county` / `county_fips_code` | String | Respondent's county of record. **5-char zero-padded FIPS.** 4.8% null. |
| `place` / `place_fips_code` | String | City/town of record. 18.1% null. |

All four geography fields are **derived by DDP** from the respondent's ZIP code
via the Missouri Census Data Center crosswalk — they are not EOIR fields.

**Respondent**

| Column | Type | Description |
|--------|------|-------------|
| `sex` / `sex_code` | String | 37.1% null. `Male` 4,078,392 / `Female` 2,747,223. |
| `birth_year` | Int32 | **1770 – 2089.** 37.3% null. |
| `nationality` / `nationality_code` | String | 247 values. |
| `language` / `language_code` | String | 547 values. |
| `entry_date` | Date | **1900-01-01 – 5015-07-25.** 35.7% null. |

**Case and proceeding**

| Column | Type | Description |
|--------|------|-------------|
| `case_type` / `case_type_code` | String | `Removal` (10,811,159) / `Withholding Only` (42,124). |
| `case_priority` / `case_priority_code` | String | 6 values. |
| `nta_date` | Date | Notice to Appear date. **1997-10-01 – 2029-02-09.** |
| `charge_section_1` … `_4` | String | Up to four INA charge sections. 158 values on `_1`; `_2` 66.3% null, `_3` 89.9%, `_4` 95.0%. |
| `court_first` / `court_last` (+ codes) | String | Base city as `"Name (CODE)"`. |
| `hearing_location_first` / `_last` (+ codes) | String | EOIR hearing-location codes. |
| `judge_first` / `judge_last` (+ codes) | String | **Named individual judges.** Never reaches gold. |
| `in_absentia` | Boolean | Most recent proceeding heard in absentia. |
| `represented` | Boolean | An attorney filed a form E-28 at least once. |
| `e28_date` | Date | 58.3% null. |
| `custody` / `custody_code` | String | `Never Detained` (7,477,163) / `Detained Throughout` (2,187,299) / `Released` (1,188,796). |
| `detention_start_1..4` / `detention_end_1..4` | Date | Up to four EOIR custody spells. `_1` 82.3% null; `_4` 100.0% null. |
| `deported_1` / `_2` (+ codes) | String | Countries of ordered removal. 55.6% / 98.9% null. |
| `ij_completion_date_last` | Date | **1988-07-06** – 2026-08-01. 28.9% null (case still pending). |
| `ij_or_bia_completion_date_last` | Date | Same, updated to the BIA decision when later. |
| `case_outcome` | String | 28 values. 31% null = still pending. |

**Bond** — `bond_court_*`, `bond_hearing_location_*`, `bond_judge_*`,
`bond_hearing_request_date_*`, `bond_completion_date_*`, `bond_decision_*`,
`initial_bond_amount_*`, `new_bond_amount_*`, in `first` / `second` / `last`
flavors. 89.6% null at best, 99.9% at worst.

**Relief applications** — `asylum_claim_type` (+ code),
`asylum_decision_last`, `withholding_decision_last`, `cat_decision_last`,
`adjustment_decision_last`, `non_lpr_cancellation_decision_last`,
`lpr_cancellation_decision_last`. Each reads `No Application` rather than NULL
when none was filed.

**Appeal** — `appeal_type` (+ code), `appeal_filed_by` (+ code),
`appeal_filed_date`, `e27_date`, `custody_at_appeal` (+ code), `bia_decision`
(+ code), `bia_decision_type` (+ code), `bia_decision_date`. 93–95% null.

**DDP-derived durations** — nine `*_days` Float64 columns measuring intervals
between the dates above.

#### Statistics

| Column | Min | Max |
|--------|-----|-----|
| `nta_date` | 1997-10-01 | **2029-02-09** |
| `ij_completion_date_last` | **1988-07-06** | 2026-08-01 |
| `birth_year` | **1770** | **2089** |
| `entry_date` | 1900-01-01 | **5015-07-25** |
| `e27_date` | 1997-11-04 | **8199-11-20** |
| `bond_hearing_request_date_first` | **1950-01-21** | **2039-12-22** |
| `bond_completion_date_last` | 1900-01-01 | **2026-12-18** |
| `nta_date_to_ij_completion_date_last_days` | **-11,656.0** | 10,480.0 |
| `nta_date_to_bond_completion_date_last_days` | **-39,862.0** | 10,337.0 |
| `bond_hearing_request_date_first_to_bond_completion_date_first_days` | **-40,036.0** | 20,460.0 |
| `appeal_filed_date_to_bia_decision_date_days` | **-617.0** | 5,369.0 |
| `idncase` | 2,046,920 | 15,683,797 |

Cases per calendar year of `nta_date` (national | Georgia):

| Year | National | Georgia | | Year | National | Georgia |
|------|----------|---------|-|------|----------|---------|
| 1997 (Oct–Dec) | 45,372 | 536 | | 2012 | 206,041 | 12,667 |
| 1998 | 182,190 | 3,555 | | 2013 | 205,703 | 10,043 |
| 1999 | 159,309 | 3,152 | | 2014 | 252,574 | 10,719 |
| 2000 | 161,676 | 3,154 | | 2015 | 207,380 | 9,002 |
| 2001 | 173,689 | 2,829 | | 2016 | 293,170 | 10,158 |
| 2002 | 181,916 | 2,446 | | 2017 | 245,202 | 13,449 |
| 2003 | 194,206 | 3,947 | | 2018 | 393,024 | 18,770 |
| 2004 | 214,700 | 4,483 | | 2019 | 636,768 | 23,954 |
| 2005 | 286,518 | 5,638 | | 2020 | 148,180 | 8,256 |
| 2006 | 218,685 | 5,251 | | 2021 | 475,126 | 13,750 |
| 2007 | 216,790 | 9,061 | | 2022 | 830,733 | 20,992 |
| 2008 | 233,222 | 11,148 | | 2023 | 1,873,211 | 61,971 |
| 2009 | 252,959 | 10,243 | | 2024 | 1,328,483 | 42,006 |
| 2010 | 242,207 | 11,974 | | 2025 | 435,361 | 19,566 |
| 2011 | 234,759 | 14,764 | | 2026 (to Aug 1) | 324,128 | 16,543 |
| | | | | **2029** | **1** | **0** |

#### Null Counts

Selected, of 10,853,283 rows:

| Column | Nulls | % |
|--------|-------|---|
| `detention_start_4` / `detention_end_4` | ~10,852,500 | 100.0% |
| `detention_start_3` / `detention_end_3` | ~10,842,700 | 99.9% |
| `initial_bond_amount_second` | 10,845,430 | 99.9% |
| `deported_2` (+ code) | 10,729,833 | 98.9% |
| `initial_bond_amount_first` | 10,702,177 | 98.6% |
| `bond_court_second` (+ related) | ~10,671,540 | 98.3% |
| `new_bond_amount_first` | 10,405,202 | 95.9% |
| `charge_section_4` | 10,315,188 | 95.0% |
| `bond_judge_first` | 9,846,911 | 90.7% |
| `detention_end_1` | 9,860,300 | 90.9% |
| `charge_section_3` | 9,751,983 | 89.9% |
| `bond_completion_date_first` / `bond_decision_first` | 9,731,424 | 89.7% |
| `bond_court_first` (+ related) | 9,727,405 | 89.6% |
| `detention_start_1` | 8,934,464 | 82.3% |
| `charge_section_2` | 7,192,039 | 66.3% |
| `e28_date` | 6,323,388 | 58.3% |
| `deported_1` (+ code) | 6,029,089 | 55.6% |
| `birth_year` | 4,045,441 | 37.3% |
| `sex` / `sex_code` | ~4,027,500 | 37.1% |
| `entry_date` | 3,872,474 | 35.7% |
| `ij_completion_date_last` / `ij_or_bia_completion_date_last` | 3,132,257 | 28.9% |
| `place` / `place_fips_code` | 1,962,894 | 18.1% |
| **`state` / `state_fips_code` / `county` / `county_fips_code`** | 523,932 | **4.8%** |
| `charge_section_1` | 45,462 | 0.4% |
| `hearing_location_first` / `_last` | ~43,100 | 0.4% |
| `judge_last` | 88,510 | 0.8% |
| `custody` | 25 | 0.0% |
| `court_last` | 10 | 0.0% |

#### Categorical Columns

| Column | Distinct | Values |
|--------|----------|--------|
| `case_type` | 2 | `Removal` (10,811,159), `Withholding Only` (42,124) |
| `sex` | 2 + null | `Male` (4,078,392), `Female` (2,747,223) |
| `custody` | 3 + null | `Never Detained` (7,477,163), `Detained Throughout` (2,187,299), `Released` (1,188,796) |
| `in_absentia` / `represented` | Boolean | |
| `asylum_claim_type` | 3 | `Defensive` (3,618,301), `Affirmative` (949,137), `J` (131,148 — undecoded) |
| `case_priority` | 6 | `Not Applicable` (10,683,331), `Adults With Children-Release On Atd` (105,354), `Unaccompanied Children` (25,803), `Recent Border Crossers-Detained` (16,242), `Custody Review` (15,760), `Adults With Children-Detained` (6,792) |
| `appeal_type` | 9 | `Case Appeal` (661,623), `Mtr BIA` (111,789), `Appeal Of IJ Mtr` (39,570), `Bond Appeal` (24,521), `Circuit Court Remand` (17,515), `Interlocutory Appeal` (5,532), `Bond Mtr Reconsider` (141), `Bond Mtr Reopen` (73), `Bond Mtr Reinstate` (20) |
| `bond_decision_last` | 14 | `Bond Granted-Amount Decreased` (460,601), `Bond Denied-Moot` (219,907), `Bond Denied- No Change (No Bond Set By DHS)` (145,432), `Bond Denied- No Change (DHS Bond Amount Unchanged)` (116,566), `Bond Denied-No Jurisdiction` (84,958), `Bond Request Withdrawn` (30,276), `Amelioration Granted` (24,109), `Bond Amount Increased` (12,393), `Amelioration Denied` (12,075), `Bond Granted-Own Recognizance` (10,572), `Amelioration Denied-No Jurisdiction` (3,073), `Flores - Release` (145), `Other` (23), `Flores - No Release` (15) |
| `asylum_decision_last` | 15 | `No Application` (8,419,077), `Deny` (688,215), `Not Adjudicated` (577,780), `Grant` (386,815), `Withdrawn` (289,555), `Abandonment` (286,090), `Other` (159,831), `Admin Closure` (40,629), `Cov/Transfer` (2,760), `Full Grant` (1,477), `In Court Stipulated Grant` (521), `Conditional Grant` (296), `Paper Stipulated Grant` (162), `Grant WCAT` (73), `Reserved` (2) |
| `case_outcome` | 28 | `Remove` (4,312,772), `Terminated` (768,076), `Relief Granted` (730,272), `Dismissed By IJ` (648,176), `Voluntary Departure` (579,064), `Failure To Prosecute (DHS Cases Only)` (423,543), `Administrative Closing - Other` (129,680), `Prosecutorial Discretion - Admin Close` (38,538), `Deny` (20,988), `Other` (15,000), `Administrative Closure` (14,756), `Withdraw` (7,290), `Remove-INA Withholding Granted` (7,088), `Grant` (4,364), `Remove-CAT Withholding Granted` (3,645), `Transfer` (3,366), `Other Administrative Completion` (2,526), `Withdrawn` (2,314), `In Court Prosecutorial Discretion - Admin Closure` (2,150), `Temporary Protected Status` (2,142), `Abandonment` (1,950), `Remove-CAT Deferral Granted` (1,604), `Haitian` (496), `Grant-CAT Withholding` (429), `Grant-CAT Deferral` (336), `Change Of Venue` (240), `Jurisdiction Transferred To The BIA` (181), `Zero Bond` (27). **31% null = still pending.** |
| `charge_section_1` | 158 | `212(a)(6)(A)(i)` (6,750,099), `212(a)(7)(A)(i)(I)` (2,281,689), `237(a)(1)(B)` (849,178), `237(a)(2)(A)(iii)` (197,093), … |
| `nationality` | 247 | Mexico (2,551,638), Guatemala (1,181,855), Honduras (1,117,988), Venezuela (806,084), El Salvador (775,366), … |
| `language` | 547 | Spanish (8,130,130), English (822,546), Creole (288,259), Portuguese (235,330), Mandarin (220,983), … |
| `court_last` | ~70 | Miami (731,920), New York NYC (680,284), Chicago (456,266), Orlando (448,966), Dallas (410,497), Newark (404,443), Los Angeles WLA (397,106), San Francisco (359,195), **Atlanta ATL (300,183)**, San Antonio (298,292), … **Lumpkin SDC (102,404)** |

#### Georgia geography

384,027 Georgia cases, **155 distinct county FIPS codes, zero nulls**. By raw
county the top values are dominated by detention facilities:

| County | Cases | Detained Throughout | Share detained |
|--------|-------|--------------------|----------------|
| Stewart | 79,587 | 79,058 | **99.3%** |
| Gwinnett | 61,446 | 420 | 0.7% |
| Fulton | 44,193 | 23,512 | 53.2% |
| DeKalb | 36,435 | 339 | 0.9% |
| Cobb | 28,644 | 199 | 0.7% |
| Charlton | 15,942 | 15,726 | **98.6%** |
| Hall | 12,813 | — | — |
| Irwin | 9,410 | 9,253 | **98.3%** |
| Chatham | 8,839 | — | — |
| Clayton | 8,054 | — | — |

Restricted to `custody = 'Never Detained'` the county map becomes a plausible
**residence** distribution: Gwinnett (53,943), DeKalb (31,626), Cobb (24,604),
Fulton (18,595), Hall (10,222), Chatham (8,287), Clayton (7,097), Cherokee
(5,879), Whitfield (4,198), Clarke (2,647).

Georgia courts: Atlanta `ATL` (221,141), Lumpkin `SDC` (100,643 — the court
inside Stewart Detention Center), Atlanta `ATD` (40,794).

#### Suppression Markers

**None** — EOIR posts the raw Case database; there are no suppression codes.
Meaningful nulls and sentinels:

| Column | Meaning |
|--------|---------|
| `case_outcome` NULL (31%) | The case is **still pending**, not missing. Same for `ij_or_bia_completion_date_last` (28.9%). |
| `asylum_decision_last` = `No Application` | No asylum application was filed — an explicit value, not a NULL. Same pattern on the other five relief-decision columns. |
| `e28_date` NULL | No attorney entered an appearance. `represented` encodes the same fact as a Boolean. |
| `bond_*` NULL (89.6%+) | No bond proceeding took place. |
| `detention_start_1` NULL (82.3%) | No EOIR custody spell recorded. The codebook warns EOIR custody records are unreliable — prefer `custody`. |
| `asylum_claim_type` = `J` | An undecoded code (131,148 rows) DDP's lookup did not resolve. |

## ETL Considerations

1. **The county is the address of record, and for detained respondents that is
   the detention center.** Stewart County (99.3% "Detained Throughout"),
   Charlton (98.6%) and Irwin (98.3%) are Georgia's detention facilities, not
   places where 100,000 people live — Stewart County's civilian population is
   under 6,000. Any county-grain gold table built from this source **must**
   either restrict to `custody = 'Never Detained'` or publish `custody` as a
   grain-contributing categorical and say plainly in `limitations` that
   detained rows are located at the facility. Publishing raw county counts
   without one of those is the single most misleading thing this bronze can
   produce.

2. **`county_fips_code` needs no crosswalk.** It is already a 5-character
   zero-padded FIPS string, and `state_fips_code` a 2-character one, matching
   `IMMIGRATION_DOMAIN_CONFIG`'s `id_rules`. Read them as `pl.Utf8` and do not
   cast through an integer at any point, or the leading zeros are lost.

3. **This source alone gives Georgia real county coverage** — 155 of 159
   counties, against the 12 that hold an ICE facility. It is the right basis
   for any county-level immigration map on the platform.

4. **Pick the event date deliberately.** `nta_date` dates the *filing*;
   `ij_or_bia_completion_date_last` dates the *decision*, and is 28.9% null
   because pending cases have none. A "case outcomes by year" topic keyed on
   `nta_date` mixes decided and pending cases in the same year and its
   outcome shares will drift as pending cases resolve. State which date the
   `year` is, and why, in `limitations`.

5. **Known-bad dates and years are extensive here (§4b).** This is a 29-year
   administrative database and the tails are absurd: `birth_year` **1770 to
   2089**, `entry_date` to **5015-07-25**, `e27_date` to **8199-11-20**,
   `nta_date` to **2029-02-09** (one row), `bond_completion_date_last` to
   2026-12-18, and `ij_completion_date_last` back to **1988** — nine years
   before the database's own start. The nine DDP-derived `*_days` columns
   inherit all of it and go deeply negative
   (`bond_hearing_request_date_first_to_bond_completion_date_first_days` min
   **-40,036**, i.e. a bond hearing completed 110 years before it was
   requested). NULL every impossible value, keep the row, log the masked
   counts. A negative duration is never real.

6. **The 29-year span is not a uniform series.** Coverage swings from 148,180
   cases in 2020 (courts closed for COVID) to 1,873,211 in 2023. EOIR's own
   recording practice also changed over the period — several fields the
   codebook documents are sparse in the early years. Do not present 1997 and
   2024 as commensurable without saying so.

7. **1997 and 2026 are partial years**, as the database opens on 1997-10-01
   (a fiscal-year boundary) and this release stops on 2026-08-01.

8. **Judge names are individual people.** `judge_first`, `judge_last`,
   `bond_judge_*` name real immigration judges. They are in
   `forbidden_fact_columns` and never reach gold. Publishing outcome rates by
   named judge would be a decision about individuals, not about Georgia
   geography — out of scope for this platform.

9. **`idncase` is a case identifier and never reaches gold**, along with the
   court, hearing-location and judge label columns.

10. **`case_outcome` has a 28-value long tail** with 12 values under 3,000
    nationally. At Georgia county x month grain these are one-case cells.
    The domain's disclosure-control rule (settled 2026-09-06; `src/etl/immigration/CLAUDE.md`, enforced by `check_disclosure_control`) applies: **`month` at state level only, county counts below 5 NULLed, county never crossed with nationality or citizenship country**, plus complementary suppression and a complete county grid so a blanked cell is not recoverable by subtraction or by the row's mere existence.

11. **Every coded field ships twice**, as `<field>_code` and `<field>`. Keep the
    decoded label and drop the code, except where the code is the stable key
    (`state_fips_code`, `county_fips_code`, `place_fips_code`).

12. **Four measure families** — see the Measure-Family Assessment. Do not
    build one topic that publishes outcomes, representation, bonds and asylum
    grants together.

## Gold Schema Classification

Roles below are for **family 1** (`eoir_case_outcomes`), the recommended first
topic. The other three families reuse the same keys with their own metrics.

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `nta_date` | fact_key | `year`, `month` | Calendar year (Int32) + `"01"`–`"12"` month; see consideration 4 |
| `county_fips_code` | fact_key | `county_fips` | Already 5-char zero-padded; read as Utf8 |
| `state_fips_code` | fact_key | — | Filter to `13`; `county_fips` NULL at state detail |
| `custody` | fact_categorical | `custody_status` | **Grain contributor** — required to make the county reading honest (consideration 1) |
| `case_outcome` | fact_categorical | `case_outcome` | 28 values; consider grouping the tail |
| `in_absentia` | fact_categorical | `in_absentia` | Boolean → `yes`/`no` |
| `case_type` | fact_categorical | `case_type` | 2 values |
| `nationality` | fact_categorical | `nationality` | 247 values; not a demographics FK |
| `sex` | fact_key | `demographic` | 37.1% null; agency-recorded |
| `birth_year` | fact_categorical | `age_group` | Derive a band; NULL the 1770/2089 tails first |
| `case_priority` | fact_categorical | `case_priority` | 6 values |
| `nta_date_to_ij_or_bia_completion_date_last_days` | fact_metric | `avg_days_to_decision` | `unit: ratio`; NULL the negatives first |
| (derived) | fact_metric | `cases` | `metric_component: denominator`, `unit: count` |
| (derived) | fact_metric | `cases_ordered_removed` | `metric_component: numerator`, `unit: count` |
| (derived) | fact_metric | `removal_order_rate` | **Key metric**, `unit: proportion`, `[0,1]` |
| `represented`, `e28_date` | not_in_gold | — | **Family 2** |
| `bond_*` (all 30 columns) | not_in_gold | — | **Family 3** |
| `asylum_*`, `withholding_decision_last`, `cat_decision_last`, `adjustment_decision_last`, `*_cancellation_decision_last` | not_in_gold | — | **Family 4** |
| `idncase` | not_in_gold | — | Case identifier |
| `judge_first`, `judge_last`, `bond_judge_*` (+ codes) | not_in_gold | — | **Named individuals.** In `forbidden_fact_columns` |
| `court_first`, `court_last`, `hearing_location_*` (+ codes) | not_in_gold | — | Court labels; no court dimension exists. Keep `court_last` only if a court-grain topic is built |
| `place`, `place_fips_code` | not_in_gold | — | Sub-county geography the domain does not serve; 18.1% null |
| `county`, `state` | dimension_attribute | — | Names live in the counties dimension |
| `charge_section_1..4` | not_in_gold | — | 158 INA sections, deeply sparse past `_1` |
| `detention_start_1..4`, `detention_end_1..4` | not_in_gold | — | 82.3–100% null; the codebook warns EOIR custody records are unreliable — use `custody` |
| `deported_1`, `deported_2` (+ codes) | not_in_gold | — | Ordered destination, 55.6% / 98.9% null |
| `appeal_*`, `bia_*`, `e27_date`, `custody_at_appeal` | not_in_gold | — | 93–95% null; a fifth topic at best |
| `entry_date`, `language` (+ codes) | not_in_gold | — | 35.7% null / 547 uncontrolled values |
| every `*_code` twin of a decoded label | not_in_gold | — | Keep the label; see consideration 11 |
