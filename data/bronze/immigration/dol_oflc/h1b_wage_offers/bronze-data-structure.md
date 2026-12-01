# h1b_wage_offers — Bronze Data Structure

> **Shared bronze.** This directory holds documentation only. The topic reads
> the labor condition application (LCA) program - H-1B, H-1B1 (Chile, Singapore) and E-3 (Australia) disclosure workbooks archived in the sibling directory
> `../h1b_lca_positions/` (fetched by `src/etl/immigration/dol_oflc/download.py`), and -
> for the county placement it shares with `h1b_lca_positions` - that topic's Census
> Geocoder answers and 2020 TIGER county boundaries. The checksum table below
> names every file read by relative path, so the freshness gate
> (`scripts/check_bronze_freshness.py immigration dol_oflc h1b_wage_offers`) pins the
> exact bytes read here. The workbooks' layouts, eras, row counts, Georgia
> filter, dedup rule, county method and every other source quirk are documented
> once, in [`../h1b_lca_positions/bronze-data-structure.md`](../h1b_lca_positions/bronze-data-structure.md);
> this doc covers what the wage adds. The transform reads the Georgia
> applications THROUGH `h1b_lca_positions`'s `prepare_applications(..., extra_columns=...)`,
> so every guard and pin of that topic runs here unchanged.

## Overview

- Topic: `h1b_wage_offers`
- Source: `dol_oflc` — U.S. Department of Labor, Employment and Training
  Administration, Office of Foreign Labor Certification (OFLC), labor condition application (LCA) program - H-1B, H-1B1 (Chile, Singapore) and E-3 (Australia)
  disclosure data (Form ETA-9035/9035E; one row per application)
- Files read: 27 (listed below), all in `../h1b_lca_positions/`
- Year representation: **federal fiscal year** of DOL's determination (from the
  filename, asserted on `DECISION_DATE`), FY2020-FY2026 Q3 (FY2026 partial)
- Detail levels: **state** (by `occupation_group`) and **county** (the first worksite's
  county, placed as in `h1b_lca_positions`)
- Percentage scale: none. Dollar wages (yearly unit), counts of
  positions and applications
- Checksums generated: 2026-09-25 (identical to the sibling doc's)

## Source Provenance

See [`../h1b_lca_positions/_provenance.md`](../h1b_lca_positions/_provenance.md) (the downloader's
record: https://www.dol.gov/agencies/eta/foreign-labor/performance, retrieved
2026-09-23, scripted fetch).

## File Checksums

Generated: 2026-09-25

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
| ../h1b_lca_positions/LCA_Disclosure_Data_FY2026_Q3.xlsx | f8ca8448a528671f784d3692923775a13741c99caec2816b2fe30c8885bd28b3 |
| ../h1b_lca_positions/census_geocoder_worksites.csv | f6e4b8dd236805c379fcdf0e63b04aab49171b91fabf6148786bb10f2d10f39e |
| ../h1b_lca_positions/tl_2020_13_county20.zip | e73f04b4b56abc2fe8b780994725524000c725ae486a0a7befb7fa087232aaee |

## The wage fields

- `WAGE_RATE_OF_PAY_FROM` - The wage rate the employer will pay, or the bottom of the range (WAGE_RATE_OF_PAY_TO tops a range on about a third of LCAs; not read).
- `WAGE_UNIT_OF_PAY` - Unit of pay: Year (91-93% of Georgia certified positions a year), Hour, Month, Week, Bi-Weekly.
- `PREVAILING_WAGE` - The prevailing wage for the first worksite; read only for the §4b test.
- `PW_UNIT_OF_PAY` - Its unit.

Not read: `WAGE_RATE_OF_PAY_TO`, `PW_WAGE_LEVEL`, `PW_OTHER_SOURCE`, the `LCA_Worksites` files' per-site wages.

The employer must pay at least the higher of its actual wage and the prevailing wage (20 CFR 655.731). An LCA is not a visa: many certified positions are never filled, and one worker can appear on several LCAs.

## Georgia profile (measured by the transform)

Every Georgia application with at least one certified position, per fiscal
year: the positions `h1b_lca_positions` counts as certified, the applications / positions
excluded because the wage is stated per another unit than `Year`, those
masked under §4b, and the position-weighted median over the rest.

| Year | Certified positions | Other unit (apps / positions) | §4b masked (apps / positions) | Positions in statistic | Applications | median_annual_wage_offer |
|---|---|---|---|---|---|---|
| FY2020 | 24,849 | 976 / 1,724 | 0 / 0 | 23,125 | 18,044 | $87,194 |
| FY2021 | 26,770 | 983 / 1,916 | 1 / 1 | 24,853 | 16,724 | $90,000 |
| FY2022 | 31,395 | 1334 / 2,577 | 0 / 0 | 28,818 | 20,910 | $94,203 |
| FY2023 | 25,259 | 985 / 1,707 | 0 / 0 | 23,552 | 18,973 | $100,000 |
| FY2024 | 25,706 | 1179 / 2,177 | 0 / 0 | 23,529 | 20,127 | $103,000 |
| FY2025 | 26,301 | 1315 / 2,320 | 0 / 0 | 23,981 | 19,826 | $106,000 |
| FY2026 | 17,316 | 964 / 1,513 | 0 / 0 | 15,803 | 13,516 | $112,000 |

Hourly, monthly, weekly and bi-weekly offers (7-9% of certified positions a year) are excluded, not annualized: the LCA does not state the hours, and part-time positions exist.

By `occupation_group` (state rows):

| occupation_group | FY2020 | FY2021 | FY2022 | FY2023 | FY2024 | FY2025 | FY2026 |
|---|---|---|---|---|---|---|---|
| all | $87,194 | $90,000 | $94,203 | $100,000 | $103,000 | $106,000 | $112,000 |
| architecture_engineering | $75,171 | $81,203 | $87,838 | $91,144 | $97,032 | $92,400 | $104,998 |
| education_health | $68,519 | $67,297 | $67,537 | $67,687 | $69,000 | $74,240 | $84,531 |
| management_business_finance | $100,270 | $114,050 | $111,675 | $118,477 | $120,000 | $118,061 | $126,000 |
| other | $60,000 | $62,000 | $65,156 | $66,685 | $70,592 | $70,000 | $72,939 |
| other_computer_mathematical | $78,208 | $78,388 | $91,166 | $92,144 | $97,469 | $101,962 | $108,514 |
| software_developers | $94,938 | $103,000 | $105,000 | $102,900 | $115,000 | $120,649 | $130,707 |

County rows (159-county grid, `occupation_group` = `all`): counties with at least one
position in the statistic, and the range of county values.

| Year | Counties | Lowest | Highest |
|---|---|---|---|
| FY2020 | 84 | $43,490 | $350,000 |
| FY2021 | 90 | $47,070 | $229,649 |
| FY2022 | 90 | $23,046 | $300,000 |
| FY2023 | 88 | $37,523 | $294,840 |
| FY2024 | 93 | $43,440 | $680,000 |
| FY2025 | 101 | $45,950 | $450,000 |
| FY2026 | 89 | $42,770 | $236,196 |

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC (`h1b_wage_offers`)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | The wage offered on the positions DOL certified (a price attached to each certified job slot) | `median_annual_wage_offer` (key), `num_positions_with_wage` (its N, `metric_component: denominator`), `num_applications_with_wage` (the applications behind it) | `median_annual_wage_offer` | `h1b_wage_offers` (this topic) |

Why the wage is not a column of `h1b_lca_positions` (data-cleaning-standards §2a, decided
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

- state: `county_fips` NULL; one row per `occupation_group` value plus `all`
- county: the complete 159-county grid, `occupation_group` = `all`

Applications with no placeable county count at state grain only (as in
`h1b_lca_positions`).

## Year representation

Federal fiscal year (October 1 - September 30) of the determination, from the
sibling's reader. FY2026 is the partial Q3 file.

## ETL Considerations

1. Read through `h1b_lca_positions.prepare_applications(extra_columns=...)`; never
   re-implement the reader, dedup or county placement.
2. Keep applications with certified positions > 0; keep `Year` offers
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
| (sibling's `occupation_group`) | fact_categorical | `occupation_group` | Same values as `h1b_lca_positions` |
| `WAGE_RATE_OF_PAY_FROM` (+ its unit) | fact_metric | `median_annual_wage_offer` | `unit: currency`, key metric; position-weighted median, rounded to the cent |
| (positions certified in the statistic) | fact_metric | `num_positions_with_wage` | `unit: count`, `metric_component: denominator` |
| (distinct applications in the statistic) | fact_metric | `num_applications_with_wage` | `unit: count` |
| every other column | not_in_gold | — | Documented in the sibling doc |
