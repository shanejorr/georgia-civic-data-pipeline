# h2a_wage_offers — Bronze Data Structure

> **Shared bronze.** This directory holds documentation only. The topic reads
> the H-2A temporary agricultural labor certification disclosure workbooks archived in the sibling directory
> `../h2a_certifications/` (fetched by `src/etl/immigration/dol_oflc/download.py`), and -
> for the county placement it shares with `h2a_certifications` - that topic's Census
> Geocoder answers and 2020 TIGER county boundaries. The checksum table below
> names every file read by relative path, so the freshness gate
> (`scripts/check_bronze_freshness.py immigration dol_oflc h2a_wage_offers`) pins the
> exact bytes read here. The workbooks' layouts, eras, row counts, Georgia
> filter, dedup rule, county method and every other source quirk are documented
> once, in [`../h2a_certifications/bronze-data-structure.md`](../h2a_certifications/bronze-data-structure.md);
> this doc covers what the wage adds. The transform reads the Georgia
> applications THROUGH `h2a_certifications`'s `prepare_applications(..., extra_columns=...)`,
> so every guard and pin of that topic runs here unchanged.

## Overview

- Topic: `h2a_wage_offers`
- Source: `dol_oflc` — U.S. Department of Labor, Employment and Training
  Administration, Office of Foreign Labor Certification (OFLC), H-2A temporary agricultural labor certification
  disclosure data (Form ETA-9142A with its ETA-790A job order; one row per application)
- Files read: 9 (listed below), all in `../h2a_certifications/`
- Year representation: **federal fiscal year** of DOL's determination (from the
  filename, asserted on `DECISION_DATE`), FY2020-FY2026 Q3 (FY2026 partial)
- Detail levels: **state** (by `soc_occupation`) and **county** (the first worksite's
  county, placed as in `h2a_certifications`)
- Percentage scale: none. Dollar wages (hourly unit), counts of
  positions and applications
- Checksums generated: 2026-09-25 (identical to the sibling doc's)

## Source Provenance

See [`../h2a_certifications/_provenance.md`](../h2a_certifications/_provenance.md) (the downloader's
record: https://www.dol.gov/agencies/eta/foreign-labor/performance, retrieved
2026-09-23, scripted fetch).

## File Checksums

Generated: 2026-09-25

| File | SHA-256 |
|------|---------|
| ../h2a_certifications/H-2A_Disclosure_Data_FY2020.xlsx | e6827dd0501e53273945d226af06bd00d643f83158bd8287709ca7425a207c31 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2021.xlsx | 1a5d9aa27dfb79130749d8e544399f4177ce7ea063733d70ec7d2fbdcf17c939 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2022_Q4.xlsx | 80460dca450e21fc32736c46594224c3bf718a970c294f38f95dff2df93fb166 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2023_Q4.xlsx | af7e9aff923fc347721e4e511bb0ff06080cefc7235273d1f85f30375b04cfbc |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2024_Q4.xlsx | f4cd4871f2fad343bdebbc1389a7fc2c73132bd2f1f1ff142b25508d8d10d438 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2025_Q4.xlsx | 06cd52cb585b858d3c816506df483370f97e6edb2a254fe2735ced832d988dd8 |
| ../h2a_certifications/H-2A_Disclosure_Data_FY2026_Q3.xlsx | 1d65712d003b19ad6b6c0f83248c3e0af7887e648cf67ea461e12c8ce0169fdd |
| ../h2a_certifications/census_geocoder_worksites.csv | 3f767936822550c023378fefefbcfe1d05f32bf2810de0dace92fa385c2200be |
| ../h2a_certifications/tl_2020_13_county20.zip | e73f04b4b56abc2fe8b780994725524000c725ae486a0a7befb7fa087232aaee |

## The wage fields

- `WAGE_OFFER` - Wage paid to workers subject to the temporary labor certification. Form ETA-790A, Section A, Item 8b.
- `PER` - Unit of Pay for wage offer. Valid values are “Hour” or “Month”. Form ETA-790A, Section A, Item 8c.

Not read: `PIECE_RATE_OFFER` / `PIECE_RATE_UNIT` / `PIECE_RATE_ADDITIONAL_INFO` (piece rates or special pay on top of the hourly offer; free text in part).

The offer must be at least the Adverse Effect Wage Rate (AEWR) for the occupation and state, so Georgia's offers cluster on the AEWR ($11.71 FY2021, $11.99 FY2022, $13.67 FY2023, $14.68 FY2024, $16.08 FY2025). DOL's October 2, 2025 interim final rule replaced the AEWR methodology for job orders filed from that date (occupation- and skill-level rates from BLS OEWS; Congressional Research Service, https://www.congress.gov/crs-product/IF12408), which is why FY2026 offers include lower rates ($10.52-$12.27 for field workers).

## Georgia profile (measured by the transform)

Every Georgia application with at least one certified position, per fiscal
year: the positions `h2a_certifications` counts as certified, the applications / positions
excluded because the wage is stated per another unit than `Hour`, those
masked under §4b, and the position-weighted average over the rest.

| Year | Certified positions | Other unit (apps / positions) | §4b masked (apps / positions) | Positions in statistic | Applications | avg_hourly_wage_offer |
|---|---|---|---|---|---|---|
| FY2020 | 27,614 | 1 / 6 | 0 / 0 | 27,608 | 376 | $11.66 |
| FY2021 | 35,205 | 1 / 6 | 0 / 0 | 35,199 | 503 | $11.76 |
| FY2022 | 34,974 | 1 / 6 | 0 / 0 | 34,968 | 579 | $12.00 |
| FY2023 | 37,536 | 1 / 4 | 0 / 0 | 37,532 | 688 | $13.52 |
| FY2024 | 43,436 | 6 / 863 | 0 / 0 | 42,573 | 814 | $14.63 |
| FY2025 | 42,723 | 3 / 42 | 0 / 0 | 42,681 | 839 | $16.01 |
| FY2026 | 39,586 | 7 / 568 | 0 / 0 | 39,018 | 725 | $12.75 |

`PER = 'Month'` on 20 certified Georgia applications FY2020-FY2026 Q3: 6 livestock job orders (SOC 45-2093) with a genuine monthly wage ($1,682.33-$2,058.31) and 14 (1,463 positions, FY2024 on) whose "monthly" wage is an hourly rate at or near the AEWR ($12.27-$16.08: 13 exactly an AEWR, one FY2026 order at $16.00) - a unit slip, excluded rather than reinterpreted.

By `soc_occupation` (state rows):

| soc_occupation | FY2020 | FY2021 | FY2022 | FY2023 | FY2024 | FY2025 | FY2026 |
|---|---|---|---|---|---|---|---|
| agricultural_equipment_operators | $11.60 | $11.95 | $12.06 | $13.37 | $14.35 | $15.91 | $15.03 |
| all | $11.66 | $11.76 | $12.00 | $13.52 | $14.63 | $16.01 | $12.75 |
| crop_nursery_greenhouse_farmworkers | $11.66 | $11.76 | $12.00 | $13.51 | $14.59 | $15.98 | $12.66 |
| farm_labor_contractors | $11.71 | NULL | NULL | $13.67 | $14.68 | NULL | NULL |
| farm_ranch_animal_farmworkers | $11.58 | $11.72 | $11.88 | $13.31 | $14.18 | $15.05 | $14.81 |
| heavy_tractor_trailer_truck_drivers | NULL | $16.00 | $14.25 | $19.24 | $25.60 | $26.96 | $21.74 |
| other | $11.71 | $11.74 | $12.23 | $16.59 | $17.90 | $19.82 | $17.39 |

County rows (159-county grid, `soc_occupation` = `all`): counties with at least one
position in the statistic, and the range of county values.

| Year | Counties | Lowest | Highest |
|---|---|---|---|
| FY2020 | 74 | $11.13 | $11.88 |
| FY2021 | 89 | $11.71 | $15.00 |
| FY2022 | 97 | $11.81 | $15.00 |
| FY2023 | 98 | $11.99 | $17.49 |
| FY2024 | 104 | $13.67 | $19.03 |
| FY2025 | 110 | $14.68 | $18.84 |
| FY2026 | 107 | $12.27 | $22.65 |

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`h2a_wage_offers`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | The wage offered on the positions DOL certified (a price attached to each certified job slot) | `avg_hourly_wage_offer` (key), `num_positions_with_wage` (its N, `metric_component: denominator`), `num_applications_with_wage` (the applications behind it) | `avg_hourly_wage_offer` | `h2a_wage_offers` (this topic) |

Why the wage is not a column of `h2a_certifications` (data-cleaning-standards §2a, decided
2026-09-25): the sibling's key metric is a count of certified job slots; a wage
is a price. The key-metric test fails (choosing between positions certified
and the wage as the one headline is arbitrary - neither explains the other);
the summary test fails ("positions certified *and* the wage offered"); the
coverage test fails (the wage covers only certified positions paid in one
unit, is NULL where there are none, and does not sum across a breakdown); and
a second headline metric in the count table could never be charted, defaulted
or ranked by the serving surfaces. The sibling's structure doc had classified
the wage as a same-event statistic of family 1; that classification is
superseded here. Inside this topic the N and the application count are the
statistic's own components, so they stay with it.

## Detail levels

- state: `county_fips` NULL; one row per `soc_occupation` value plus `all`
- county: the complete 159-county grid, `soc_occupation` = `all`

Applications with no placeable county count at state grain only (as in
`h2a_certifications`).

## Year representation

Federal fiscal year (October 1 - September 30) of the determination, from the
sibling's reader. FY2026 is the partial Q3 file.

## ETL Considerations

1. Read through `h2a_certifications.prepare_applications(extra_columns=...)`; never
   re-implement the reader, dedup or county placement.
2. Keep applications with certified positions > 0; keep `Hour` offers
   only; pin the excluded counts per year; §4b-mask impossible offers (pinned).
3. Weight by positions certified (expand to one row per position), so the
   statistic is per job slot, not per employer.
4. Reconcile: positions in the statistic + positions excluded = the sibling's
   Georgia positions certified, every year.
5. Rows are applications, not people, and DOL publishes each offer with the
   employer's name: exempt from the domain's disclosure rule (in
   `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (sibling's fiscal year) | fact_key | `year` | Federal fiscal year |
| (sibling's county placement) | fact_key | `county_fips` | First worksite; NULL on state rows |
| (sibling's `soc_occupation`) | fact_categorical | `soc_occupation` | Same values as `h2a_certifications` |
| `WAGE_OFFER` (+ its unit) | fact_metric | `avg_hourly_wage_offer` | `unit: currency`, key metric; position-weighted average, rounded to the cent |
| (positions certified in the statistic) | fact_metric | `num_positions_with_wage` | `unit: count`, `metric_component: denominator` |
| (distinct applications in the statistic) | fact_metric | `num_applications_with_wage` | `unit: count` |
| every other column | not_in_gold | — | Documented in the sibling doc |
