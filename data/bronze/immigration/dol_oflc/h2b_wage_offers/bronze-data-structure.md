# h2b_wage_offers — Bronze Data Structure

> **Shared bronze.** This directory holds documentation only. The topic reads
> the H-2B temporary non-agricultural labor certification disclosure workbooks archived in the sibling directory
> `../h2b_certifications/` (fetched by `src/etl/immigration/dol_oflc/download.py`), and -
> for the county placement it shares with `h2b_certifications` - that topic's Census
> Geocoder answers and 2020 TIGER county boundaries. The checksum table below
> names every file read by relative path, so the freshness gate
> (`scripts/check_bronze_freshness.py immigration dol_oflc h2b_wage_offers`) pins the
> exact bytes read here. The workbooks' layouts, eras, row counts, Georgia
> filter, dedup rule, county method and every other source quirk are documented
> once, in [`../h2b_certifications/bronze-data-structure.md`](../h2b_certifications/bronze-data-structure.md);
> this doc covers what the wage adds. The transform reads the Georgia
> applications THROUGH `h2b_certifications`'s `prepare_applications(..., extra_columns=...)`,
> so every guard and pin of that topic runs here unchanged.

## Overview

- Topic: `h2b_wage_offers`
- Source: `dol_oflc` — U.S. Department of Labor, Employment and Training
  Administration, Office of Foreign Labor Certification (OFLC), H-2B temporary non-agricultural labor certification
  disclosure data (Form ETA-9142B; one row per application)
- Files read: 9 (listed below), all in `../h2b_certifications/`
- Year representation: **federal fiscal year** of DOL's determination (from the
  filename, asserted on `DECISION_DATE`), FY2020-FY2026 Q3 (FY2026 partial)
- Detail levels: **state** (by `soc_occupation`) and **county** (the first worksite's
  county, placed as in `h2b_certifications`)
- Percentage scale: none. Dollar wages (hourly unit), counts of
  positions and applications
- Checksums generated: 2026-09-25 (identical to the sibling doc's)

## Source Provenance

See [`../h2b_certifications/_provenance.md`](../h2b_certifications/_provenance.md) (the downloader's
record: https://www.dol.gov/agencies/eta/foreign-labor/performance, retrieved
2026-09-23, scripted fetch).

## File Checksums

Generated: 2026-09-25

| File | SHA-256 |
|------|---------|
| ../h2b_certifications/H-2B_Disclosure_Data_FY2021.xlsx | 324ddfbc8d464d39f80b4c1baaf6f23f7e8d0b787f692e268dd6a4a02a0cfb8f |
| ../h2b_certifications/H-2B_Disclosure_Data_FY2022_Q4.xlsx | bdeda22e2c864420a4bc728858e83e36a1a4ad7c75dbf2e825c4de3703251f0f |
| ../h2b_certifications/H-2B_Disclosure_Data_FY2023_Q4.xlsx | 93b4c9390d62fb29f6c7132c0a0abf0e09670d7efe59c2ed08361eaff317fb10 |
| ../h2b_certifications/H-2B_Disclosure_Data_FY2025_Q4.xlsx | 505d8dd5c35623f86afde82f123891fd5030b568ddffdfc2d656d9f64351e436 |
| ../h2b_certifications/H-2B_Disclosure_Data_FY2026_Q3.xlsx | 66f8f95fcc4f04eca06c6f379636b20c13edd092ecef5ef59f7dd22fbc5e1d6d |
| ../h2b_certifications/H-2B_Disclosure_FY2024_Q4.xlsx | fbda2de31530ccf332a8af47afe02af0e0272beeed194f61262c320be35d0961 |
| ../h2b_certifications/H2B_Disclosure_Data_FY2020.xlsx | 72a484e084ae27bb8385850515f7e5419a8416585e1a096ef0d3883434b9c59d |
| ../h2b_certifications/census_geocoder_worksites.csv | 1311241579e93ab5d883e5ee1dc7858ca0d745d14abc1fbbb56acfd0792e2420 |
| ../h2b_certifications/tl_2020_13_county20.zip | e73f04b4b56abc2fe8b780994725524000c725ae486a0a7befb7fa087232aaee |

## The wage fields

- `BASIC_WAGE_RATE_FROM` - The offered wage, or the bottom of the offered range (record layout: basic wage rate offered, from).
- `BASIC_WAGE_RATE_TO` - The top of the offered range, where one is given (34% of the averaged positions); read only to measure how much the bottom understates.
- `PER` - Unit of pay: Hour, Week, Bi-Weekly, Month, Year, Piece Rate.

Not read: `OVERTIME_RATE_FROM` / `OVERTIME_RATE_TO`, `ADDITIONAL_WAGE_CONDITIONS` (free text; FY2023/FY2024 carry `#NAME?` formula errors), `DEDUCTIONS_FROM_PAY`.

The offer must be at least the prevailing wage DOL determined for the occupation and area of employment. Certifications DOL marks '(Returned)' - returned to DOL unused, most often because the visa cap was reached (DOL's H-2B FAQs, https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/H-2B_Visa-Cap_FAQs_03.06.2020.pdf) - are included, as h2b_certifications and DOL count them.

## Georgia profile (measured by the transform)

Every Georgia application with at least one certified position, per fiscal
year: the positions `h2b_certifications` counts as certified, the applications / positions
excluded because the wage is stated per another unit than `Hour`, those
masked under §4b, and the position-weighted average over the rest.

| Year | Certified positions | Other unit (apps / positions) | §4b masked (apps / positions) | Positions in statistic | Applications | avg_hourly_wage_offer |
|---|---|---|---|---|---|---|
| FY2020 | 3,958 | 5 / 115 | 0 / 0 | 3,843 | 135 | $13.05 |
| FY2021 | 3,745 | 0 / 0 | 0 / 0 | 3,745 | 143 | $13.29 |
| FY2022 | 5,870 | 0 / 0 | 0 / 0 | 5,870 | 232 | $13.85 |
| FY2023 | 5,744 | 1 / 60 | 0 / 0 | 5,684 | 216 | $14.85 |
| FY2024 | 6,271 | 1 / 15 | 0 / 0 | 6,256 | 247 | $15.59 |
| FY2025 | 6,289 | 2 / 19 | 0 / 0 | 6,270 | 241 | $16.76 |
| FY2026 | 5,993 | 0 / 0 | 0 / 0 | 5,993 | 237 | $17.82 |

Units other than `Hour` on 9 certified Georgia applications FY2020-FY2026 Q3 (209 positions): 4 FY2020 applications with a genuine weekly wage ($342.00-$393.20) and 5 whose weekly / bi-weekly / yearly wage is an hourly figure ($8.50-$18.33) - a unit slip, excluded rather than reinterpreted.

By `soc_occupation` (state rows):

| soc_occupation | FY2020 | FY2021 | FY2022 | FY2023 | FY2024 | FY2025 | FY2026 |
|---|---|---|---|---|---|---|---|
| all | $13.05 | $13.29 | $13.85 | $14.85 | $15.59 | $16.76 | $17.82 |
| forest_conservation_workers | $10.93 | $10.13 | $9.97 | $12.29 | $12.45 | $14.16 | $17.36 |
| hand_packers_packagers | NULL | $12.13 | $13.12 | $13.56 | $13.75 | $14.84 | $14.66 |
| landscaping_groundskeeping_workers | $13.91 | $14.64 | $14.88 | $15.65 | $16.40 | $17.48 | $18.12 |
| maids_housekeeping_cleaners | $12.00 | $12.23 | $12.67 | $13.61 | $14.48 | $14.82 | $15.44 |
| meat_poultry_fish_cutters_trimmers | $11.48 | $13.24 | $14.03 | $13.48 | $15.40 | $16.67 | NULL |
| other | $13.39 | $13.12 | $14.54 | $15.09 | $16.03 | $17.01 | $17.61 |

County rows (159-county grid, `soc_occupation` = `all`): counties with at least one
position in the statistic, and the range of county values.

| Year | Counties | Lowest | Highest |
|---|---|---|---|
| FY2020 | 38 | $10.57 | $16.26 |
| FY2021 | 45 | $8.63 | $19.83 |
| FY2022 | 62 | $8.93 | $27.92 |
| FY2023 | 58 | $8.84 | $22.59 |
| FY2024 | 59 | $10.06 | $17.68 |
| FY2025 | 63 | $11.01 | $26.03 |
| FY2026 | 48 | $11.67 | $24.48 |

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`h2b_wage_offers`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | The wage offered on the positions DOL certified (a price attached to each certified job slot) | `avg_hourly_wage_offer` (key), `num_positions_with_wage` (its N, `metric_component: denominator`), `num_applications_with_wage` (the applications behind it) | `avg_hourly_wage_offer` | `h2b_wage_offers` (this topic) |

Why the wage is not a column of `h2b_certifications` (data-cleaning-standards §2a, decided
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
`h2b_certifications`).

## Year representation

Federal fiscal year (October 1 - September 30) of the determination, from the
sibling's reader. FY2026 is the partial Q3 file.

## ETL Considerations

1. Read through `h2b_certifications.prepare_applications(extra_columns=...)`; never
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
| (sibling's `soc_occupation`) | fact_categorical | `soc_occupation` | Same values as `h2b_certifications` |
| `BASIC_WAGE_RATE_FROM` (+ its unit) | fact_metric | `avg_hourly_wage_offer` | `unit: currency`, key metric; position-weighted average, rounded to the cent |
| (positions certified in the statistic) | fact_metric | `num_positions_with_wage` | `unit: count`, `metric_component: denominator` |
| (distinct applications in the statistic) | fact_metric | `num_applications_with_wage` | `unit: count` |
| every other column | not_in_gold | — | Documented in the sibling doc |
