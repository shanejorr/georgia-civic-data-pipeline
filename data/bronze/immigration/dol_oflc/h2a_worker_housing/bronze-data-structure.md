# h2a_worker_housing — Bronze Data Structure

> **Shared bronze.** This directory holds documentation only. The topic reads
> 14 workbooks archived in the sibling directory `../h2a_certifications/`,
> which the `dol_oflc` downloader fetches: the seven H-2A main disclosure
> workbooks (for Section D, the primary housing site, and each application's
> case status and decision date) and the seven Addendum B Housing workbooks
> (one row per additional housing site). The checksum table below names them
> by relative path, so the freshness gate
> (`scripts/check_bronze_freshness.py immigration dol_oflc h2a_worker_housing`)
> pins exactly the bytes read here. Layouts, eras, case-status values and the
> FY2025 county blackout are documented once, in
> [`../h2a_certifications/bronze-data-structure.md`](../h2a_certifications/bronze-data-structure.md)
> (its "Measure-Family Assessment" family 2, "Addendum B — additional housing",
> and the main-file eras); this doc covers what the housing family adds. The
> Addendum B employment workbooks, the PDFs, the worksite geocodes and the
> TIGER county file in that directory are not read.

## Overview

- Topic: `h2a_worker_housing`
- Source: `dol_oflc` — U.S. Department of Labor, Employment and Training
  Administration, Office of Foreign Labor Certification (OFLC), H-2A program
  disclosure data (Form ETA-9142A with its ETA-790A job order, Section D
  "Housing Information", and the job order's Addendum B housing list)
- Files read: **14** (7 main disclosure workbooks, 14,063–24,526 rows; 7
  Addendum B Housing workbooks, 15,191–29,689 rows), FY2020–FY2026 Q3
- Unreadable files: none (read through `_oflc_shared.read_oflc_workbook`,
  all-string projection)
- Year representation: **federal fiscal year** of the application's final
  determination (`DECISION_DATE`, in the main file), from the filename token;
  addendum rows take their application's fiscal year (each addendum file pairs
  with the same-year main file; every addendum case is in it)
- Filename-to-data year offset: none. **FY2026 Q3 is a partial year**
  (decisions 2025-10-31 → 2026-06-30 nationally; the first on a job order with
  Georgia housing is 2025-11-03)
- Detail levels: **state and county of the housing site** — main file
  `HOUSING_STATE` (2-letter) / `HOUSING_COUNTY`; addendum
  `PHYSICAL_LOCATION_STATE` (spelled out) / `PHYSICAL_LOCATION_COUNTY`; plus
  city and ZIP on both
- Percentage scale: none; counts (units, occupancy capacity)
- Checksums generated: 2026-09-25

## Source Provenance

Copied from [`../h2a_certifications/_provenance.md`](../h2a_certifications/_provenance.md)
(written by `src/etl/immigration/dol_oflc/download.py`, retrieved 2026-09-23).

- **Source URL**: https://www.dol.gov/agencies/eta/foreign-labor/performance
  (OFLC "Performance Data"; per-file URLs in the sibling's `_provenance.md`)
- **Retrieved**: 2026-09-23 (UTC)
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.dol_oflc.download --topics h2a_certifications`
- **Cumulative rule**: each data set is cumulative for its fiscal year, so
  only the newest quarter per fiscal year is kept (Q4 for finished years;
  FY2020/FY2021 are annual files; FY2026 is Q3).
- **Record layouts** (the sibling's PDFs): `TOTAL_UNITS` = "the total number
  of housing units available to house workers at the listed housing
  location"; `TOTAL_OCCUPANCY` = "the total occupancy capacity for all of the
  housing units identified in total units of the listed housing location"
  (main file Section D items 7–8; Addendum B items 4–5);
  `TOTAL_HOUSING_RECORDS` = "total number of row record entries listed on the
  Form ETA-790A, Addendum B".

## File Checksums

Generated: 2026-09-25 (identical to the sibling doc's 2026-09-23 checksums)

| File | SHA-256 |
|------|---------|
| ../h2a_certifications/H-2A_Addendum_B_Housing_FY2021.xlsx | b2bc605ebb0b535ee5e850354ceb340f73ec5e64fd154a451cd9c1c2f99c22ee |
| ../h2a_certifications/H-2A_Addendum_B_Housing_FY2022_Q4.xlsx | e59f607d679fa78894447d6dc5cf86d33eb60b26272cb4488a7e867b059bdd06 |
| ../h2a_certifications/H-2A_Addendum_B_Housing_FY2023_Q4.xlsx | 7db3ad99872e5494b51534fb9bdc923594fb234f830a88c712c6bd5c880bbcdb |
| ../h2a_certifications/H-2A_Addendum_B_Housing_FY2024_Q4.xlsx | 827a5a0e9a86944ff32391307361216c692504203b78c5b45eb29f0b557b9ab3 |
| ../h2a_certifications/H-2A_Addendum_B_Housing_FY2025_Q4.xlsx | 30fbc29c04d8b73bae56de1ebe3c3086482fc5bded63db8fc82eb1b6e4815df5 |
| ../h2a_certifications/H-2A_Addendum_B_Housing_FY2026_Q3.xlsx | 5fb32293614068dd8d10f12f54846b35bf472563535e03791f89081fd58b3473 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2020.xlsx | e6827dd0501e53273945d226af06bd00d643f83158bd8287709ca7425a207c31 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2021.xlsx | 1a5d9aa27dfb79130749d8e544399f4177ce7ea063733d70ec7d2fbdcf17c939 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2022_Q4.xlsx | 80460dca450e21fc32736c46594224c3bf718a970c294f38f95dff2df93fb166 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2023_Q4.xlsx | af7e9aff923fc347721e4e511bb0ff06080cefc7235273d1f85f30375b04cfbc |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2024_Q4.xlsx | f4cd4871f2fad343bdebbc1389a7fc2c73132bd2f1f1ff142b25508d8d10d438 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2025_Q4.xlsx | 06cd52cb585b858d3c816506df483370f97e6edb2a254fe2735ced832d988dd8 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2026_Q3.xlsx | 1d65712d003b19ad6b6c0f83248c3e0af7887e648cf67ea461e12c8ce0169fdd |
| ../h2a_certifications/H-2A_FY2020_AddendumB_Housing.xlsx | 208b4d616b802fab75c211f65f69ce31b317323a6ef57f68d6b7cfda694d484b |

## Excel Sheet Structure

One data sheet per workbook, one header row, read by position (sheet 0). Sheet
names and dimensions are in the sibling doc ("Excel Sheet Structure").

| Workbook family | Rows (FY2020 … FY2026 Q3) | Columns projected |
|---|---|---|
| Main disclosure | 14,063 / 16,334 / 19,088 / 20,881 / 22,621 / 24,526 / 20,638 | `CASE_NUMBER`, `CASE_STATUS`, `RECEIVED_DATE`, `DECISION_DATE`, `WORKSITE_STATE`, `HOUSING_ADDRESS_LOCATION`, `HOUSING_CITY`, `HOUSING_STATE`, `HOUSING_POSTAL_CODE`, `HOUSING_COUNTY`, `TOTAL_UNITS`, `TOTAL_OCCUPANCY`, `TOTAL_HOUSING_RECORDS` |
| Addendum B Housing | 15,191 / 19,212 / 22,299 / 22,716 / 26,998 / 29,689 / 24,200 | `CASE_NUMBER`, `PHYSICAL_LOCATION_ADDRESS1`/`_ADDRESS_1`, `PHYSICAL_LOCATION_ADDRESS2`/`_ADDRESS_2`, `PHYSICAL_LOCATION_CITY`, `PHYSICAL_LOCATION_STATE`, `PHYSICAL_LOCATION_POSTAL_CODE`, `PHYSICAL_LOCATION_COUNTY`, `TOTAL_UNITS`, `TOTAL_OCCUPANCY` |

Every declared sheet row is read (no blank rows, no read loss).

## Summary

Every H-2A job order must describe the housing the employer provides. The main
file's Section D gives the **primary housing site** (address, city, state,
ZIP, county, `TOTAL_UNITS`, `TOTAL_OCCUPANCY`); Addendum B Housing gives one
row per **additional site** with the same fields. A Georgia housing site is a
main-file primary site with `HOUSING_STATE = 'GA'` or an addendum row with
`PHYSICAL_LOCATION_STATE = 'GEORGIA'`. Georgia sites per fiscal year, and the
totals on certified and partially certified job orders:

| FY | Main GA sites (all / certified) | Addendum GA sites (all / certified) | Beds (Σ occupancy) | Units | Sites | Certified job orders | GA positions certified (sibling) |
|---|---|---|---:|---:|---:|---:|---:|
| 2020 | 400 / 365 | 580 / 580 | 40,036 | 4,189 | 945 | 375 | 27,614 |
| 2021 | 567 / 508 | 859 / 813 | 50,206 | 5,849 | 1,321 | 521 | 35,205 |
| 2022 | 626 / 591 | 813 / 789 | 51,931 | 5,549 | 1,380 | 609 | 34,974 |
| 2023 | 730 / 695 | 797 / 777 | 54,493 | 5,897 | 1,472 | 701 | 37,536 |
| 2024 | 854 / 823 | 1,013 / 982 | 66,485 | 7,552 | 1,805 | 827 | 43,436 |
| 2025 | 872 / 847 | 1,046 / 1,019 | 71,648 | 8,166 | 1,866 | 851 | 42,723 |
| 2026 Q3 | 751 / 731 | 875 / 862 | 62,105 | 7,265 | 1,593 | 739 | 39,586 |

Listed beds run 1.43–1.68x the positions certified at Georgia worksites: beds
are capacity listed on job orders, and a camp listed on several job orders in
a year (successive seasons, or several employers) counts once per job order.

## Measure-Family Assessment

- **Families found**: 1 (family 2 of the shared source)
- **Verdict**: SINGLE TOPIC — worker housing, split from `h2a_certifications`
  (family 1, certified positions) under §2a (orchestrator verdict,
  2026-09-25)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 2 | Housing capacity an employer listed on a certified H-2A job order (per housing site) | `TOTAL_OCCUPANCY` (key), `TOTAL_UNITS` (same listings), the count of sites (same listings), the count of job orders listing them | `num_housing_beds` | `h2a_worker_housing` (this topic) |

§2a litmus: the event noun is housing capacity listed on a job order, not a
certified job slot; choosing between beds and positions as one key metric
would be arbitrary (both headline-worthy, neither a component, subset or
variant of the other); and the coverage differs — rows are housing sites
placed by the housing's own address (about half the job orders list several,
across counties and sometimes states), not applications placed at their first
worksite. Units and sites are same-event variants of the same listings, so
they stay here.

## Eras

- **Main file**: the housing fields carry the same names in all five of the
  sibling's eras (FY2024+ adds `HOUSING_COMPLIANCE_SWA/OTHER` flags, not
  read). FY2026 Q3 appends ` COUNTY` to `HOUSING_COUNTY` values.
- **Addendum B Housing**: Era A (FY2020, 15 columns: `PHYSICAL_LOCATION_ADDRESS_1/_2`,
  `HOUSING_STANDARD_*`), Era B (FY2021–FY2023, 15: `PHYSICAL_LOCATION_ADDRESS1/2`,
  `HOUSING_STANDARDS_*`), Era C (FY2024–FY2026 Q3, 18: `INSP_ENTITY_*`
  inspection flags). The projected columns resolve in every era (the address
  columns through an alias).

## Findings that shape the transform

1. **Georgia filters are clean.** `HOUSING_STATE` is exactly `GA` and
   `PHYSICAL_LOCATION_STATE` exactly `GEORGIA` on every Georgia row; no padded,
   lower-case or alternative spelling in any file (the transform stops on
   one). 98 addendum rows nationally have no state; none has a Georgia ZIP.
2. **Every addendum case is in its year's main file** (0 orphans in all seven
   years), so each additional site gets its application's status and decision
   date.
3. **Units and occupancy are complete on Georgia sites**: no blank, fractional
   or negative `TOTAL_UNITS` / `TOTAL_OCCUPANCY` on any Georgia site (main or
   addendum, any status). 11 certified sites list 0 beds (FY2020 6, FY2021 1,
   FY2022 2, FY2025 1, FY2026 1 — never the only site in a county-year) and
   one lists 0 units with beds (FY2022: 0 units / 74 beds, "barrack style").
   Largest listing: 420 beds (Omega, Tift County; FY2024–FY2026).
4. **FY2020 older form**: 624 applications nationally (18 with a Georgia
   first worksite, 13 of them certified) leave every housing field blank and
   list no addendum rows — their housing is unknown. One FY2026 application
   (no worksite state either) is blank the same way.
5. **Duplicated case numbers** (FY2020 4, FY2021 2 in the main file): none
   lists Georgia housing, in the main file or the addendum.
6. **`TOTAL_HOUSING_RECORDS` does not follow its definition.** The layout says
   it counts the Addendum B rows; nationally it equals the addendum rows + 1
   (the primary site counted too) on ~94% of applications, the addendum rows
   alone on ~3%, and neither on the rest. On certified job orders with Georgia
   housing, FY2020: 359 / 10 / 6 (plus-1 / equal / fewer). Checked against
   exact repeats: an "equal" job order does not usually repeat its primary
   site in the addendum (365 of 3,494 nationally do), so the field is a
   filer-reported count, not a signal of double listing. Not used.
7. **Exact repeats.** Some listings repeat another listing of the same job
   order exactly (same street, city, ZIP, units and beds): Georgia certified,
   FY2020–FY2026: 21 / 10 / 10 / 11 / 28 / 31 / 15 extra listings (520 / 326 /
   674 / 775 / 1,480 / 1,384 / 724 beds), mostly an addendum row repeating the
   primary site. DOL's record cannot tell a second identical building from a
   double entry; counted as listed and disclosed.
8. **Georgia by housing, both directions.** Certified sites in Georgia on job
   orders whose first worksite is elsewhere (FL, SC, AR, AL, VT): 8–45 sites a
   year (1,333 beds in FY2020, 178 in FY2026). Certified job orders with a
   Georgia first worksite but no Georgia housing: FY2020 15 (13 blank-housing,
   2 housed in Florida), then 0–4 a year (housed in Florida or South Carolina,
   and one FY2021 site in Preston, Webster County, whose state field says `LA`).
9. **State field vs ZIP.** A few non-Georgia rows carry a Georgia ZIP (mostly
   a mistyped ZIP: `DONA ANA` county, New Mexico, with 31510 (Alma, Bacon County; the rows' city says Baxley); Elkhart,
   Indiana with 31015). Only the FY2021 Preston row (3 beds) has a Georgia ZIP
   and a Georgia county. The state field decides membership; the rows are
   listed on the manifest.
10. **County fields.**
    - `HOUSING_COUNTY` is blank on 133 FY2025 Georgia primary sites (130
      certified), `PHYSICAL_LOCATION_COUNTY` on 196 FY2025 Georgia addendum
      rows (191 certified) — the FY2025 blackout the sibling documents (321
      certified sites; most decided from July 2025) — and on a handful of
      addendum rows in other years.
    - **FY2026 Q3 Addendum B gives one county per job order**, copied onto
      every site row: among job orders listing sites in 3+ ZIP codes of one
      state, 100% carry a single county in FY2026, against 16–25% in
      FY2020–FY2025, and no FY2026 job order nationally lists two counties.
      The copied value equals the main file's housing county on 63% of rows,
      its worksite county on 57%. 18% of FY2026 Georgia addendum rows name a
      county with no population in their ZIP, against 1–2% in other years. It
      is not the site's county; the transform treats it as blank (ZIP
      fallback).
    - Other names: `HAMPDEN` (Massachusetts) on one FY2021 Waycross row;
      `HORRY COUNTY`, `BRUNSWICK COUNTY`, `HAMILTON COUNTY` on FY2026 Georgia
      rows (the copy defect above).
    - Where DOL names a county, the housing ZIP's population-dominant county
      disagrees with it on 7.0% of Georgia sites (almost all in ZIP codes that
      straddle a county line).

## Detail levels

- **State**: Georgia (no `county_fips`), by the housing site's own state
  field, whatever the application's first worksite.
- **County**: DOL's housing county name → FIPS; a county impossible for the
  housing ZIP is replaced only when certain (the sibling topics' ZIP + city
  rule); a blank or unusable county takes the ZIP's population-dominant
  county; a site with no usable ZIP counts at state grain only. Housing street
  addresses are not geocoded (there is no geocoder bronze for them).
- No aggregate rows in any file: each row is one application or one site.

## Year representation

Federal fiscal year of `DECISION_DATE` (the main file's filename token,
asserted row by row). No month. A job order re-determined in a later year is
counted again in that year (no cross-year dedup), as DOL counts.

## ETL Considerations

1. Read one workbook at a time (main, then its addendum) and release it; the
   main workbooks are 74–77 MB of Excel styling.
2. Filter each family by its own state spelling; guard variants.
3. Join addendum rows to the same-year main file on `CASE_NUMBER` (0
   orphans); keep certified and partially certified job orders (DOL's
   "(Expired)" certifications included); record the dropped withdrawn/denied
   sites.
4. Parse units/occupancy strictly; a blank on a Georgia site stops the run.
5. County: blank the FY2026 addendum county (per-job-order copy) and
   `HAMPDEN`; resolve the rest fail-closed; certain-only override; ZIP
   fallback; never hand-map.
6. Aggregate to state and the complete 159-county grid; beds, units and
   sites add across counties, job orders do not (a job order with housing in
   two counties counts in each).
7. Disclosure control: rows are housing sites on job orders, not people —
   exempt (`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename `FY####`) | fact_key | `year` | Federal fiscal year of the determination |
| `HOUSING_STATE` / `PHYSICAL_LOCATION_STATE` | fact_key (filter) | — | `'GA'` / `'GEORGIA'`; state rows have NULL `county_fips` |
| `HOUSING_COUNTY` / `PHYSICAL_LOCATION_COUNTY` (+ ZIP, city) | fact_key | `county_fips` | Name → FIPS; certain-only override; ZIP fallback |
| `TOTAL_OCCUPANCY` | fact_metric | `num_housing_beds` | **key metric**, `unit: count` |
| `TOTAL_UNITS` | fact_metric | `num_housing_units` | `unit: count` |
| (rows) | fact_metric | `num_housing_sites` | one per primary site + addendum row |
| `CASE_NUMBER` | fact_metric (count) | `num_applications` | distinct certified job orders; the id itself is not_in_gold |
| `CASE_STATUS` | not_in_gold (filter) | — | certified / partially certified kept |
| `DECISION_DATE`, `RECEIVED_DATE` | not_in_gold | — | fiscal year window, dedup tie-break |
| `WORKSITE_STATE` | not_in_gold | — | manifest facts only (both-directions counts) |
| `HOUSING_ADDRESS_LOCATION`, `PHYSICAL_LOCATION_ADDRESS1/2`, `HOUSING_CITY`, `PHYSICAL_LOCATION_CITY`, ZIPs | not_in_gold | — | read for county placement and repeat detection only |
| `TOTAL_HOUSING_RECORDS` | not_in_gold | — | inconsistent with its definition (finding 6) |
| `TYPE_OF_HOUSING`, `HOUSING_COMPLIANCE_*`, `HOUSING_STANDARD(S)_*`, `INSP_ENTITY_*`, `ADDITIONAL_HOUSING_INFORMATION`, `ADDENDUM_B_HOUSING_ATTACHED` | not_in_gold | — | free text before FY2024 / inspection flags that change by era; deferred |
| Everything else in the main file | not_in_gold | — | family 1 (`h2a_certifications`) or identity/contact data |
