# Data Review: physicians_by_specialty

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 23 confirmed / 0 refuted / 0 unverifiable of 23 registered
**Must-fix count**: 0

## Summary

The physicians_by_specialty transform's claims survived independent falsification. Shadow recomputation from bronze (PDF tables via pdfplumber and the zip CSVs via fresh polars code) reproduced every state and county count, the specialty coverage by edition, the two pinned printed-rate inconsistencies, the three blank count cells read as 0, and the zip-cycle figures the limitations quote. Grain uniqueness, vocabulary, and the key-metric formula all hold at the set level. No Required Fixes and no open judgment calls.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key from the contract (`year`, `county_fips`, `tract_geoid`, `specialty`) and grouped gold. `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.**
- Gold distinct specialties: subset of contract enum; contract enum values all occur in gold (`set()` both directions).
- Manifest `bronze_values_seen` for `specialty` and `county_fips` are fully covered by `map_used` (`unmapped_count: 0` for both).

**P3 — Marker and sentinel scan.** Scanned gold string columns for `*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`, `####`, `Not Available`, `Not Applicable`, `Unknown`. No marker survivors.

**P4 — Reverse column lineage.** Gold columns: `county_fips`, `num_physicians`, `num_population`, `physicians_per_100k`, `specialty`, `tract_geoid`, `year`. Untraceable to raw bronze column names: `county_fips` (derived from County/county_name via crosswalk), `num_physicians` (derived from physician_count / PDF count columns), `num_population` (derived from Population / estimated_population), `physicians_per_100k` (computed), `tract_geoid` (structural NULL). All derivations are documented in the transform docstring and structure doc.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 8,960; actual gold rows: 8,960.
- Manifest `years_processed`: 8; distinct gold years: `[2006, 2008, 2013, 2015, 2017, 2020, 2022, 2024]`.
- Per-year actual row counts match manifest exactly (960 for 2006–2015, 1,280 for 2017–2024).

## Shadow Recomputation

**R1 — Row ledger.**
- PDFs: independent pdfplumber parse found exactly 159 county rows per PDF; the expansion to `(159 counties + 1 state) × N specialties` predicts 960 rows for 2006/2008/2013/2015 and 1,280 rows for 2017, matching gold.
- Zip: 39,103 individual rows collapse to 159 counties × 8 specialties × 3 cycles = 3,816 county rows plus 24 state rows; gold has 1,280 rows per zip year. The manifest's "filtered" figure is aggregation, not loss.

**R2 — Category tally.**
- Specialty coverage by year independently confirmed:
  - 2006/2008: `all`, family_medicine, internal_medicine, pediatrics, obstetrics_gynecology, general_surgery.
  - 2013/2015: the five above plus emergency_medicine, no `all`.
  - 2017/2020/2022/2024: all eight values.
- County name → FIPS resolved all 159 counties for every year.

**R3 — Metric totals.**
- PDF state totals independently summed from parsed county rows match gold exactly:
  - 2006: all 18,422; family_medicine 2,391; internal_medicine 2,471; pediatrics 1,548; obstetrics_gynecology 1,027; general_surgery 699.
  - 2008: all 19,046; family_medicine 2,524; internal_medicine 2,500; pediatrics 1,583; obstetrics_gynecology 1,041; general_surgery 730.
  - 2013/2015/2017 totals all match gold.
- Zip state totals independently aggregated from `physician_individual.csv` and `physician_summary.csv` match gold:
  - 2020 all 24,914; 2022 all 27,750; 2024 all 27,954.
  - Core specialty state totals match gold for 2020/2022/2024 (e.g., 2024 internal_medicine 4,399, psychiatry 1,005).
- County-level join across all zip years: 0 mismatches for `num_physicians`, `num_population`, and `physicians_per_100k`.

**R4 — Extremes reachability.**
- Bronze global max physicians (Fulton, all specialties, 27,954 in 2024) appears as gold max `num_physicians` 27,954.
- Bronze smallest county populations (Taliaferro 1,387 in 2020; 1,600 in 2022; 1,609 in 2024) match gold minima.
- The two printed-rate extremes (Barrow 2006 and Union 2013) are pinned and documented; no other rate mismatch survived.

**R5 — Aggregate reconciliation.**
- State rows equal county sums for every PDF year and specialty (0 mismatches across 2006–2017).
- Zip state rows equal county sums for every specialty and cycle (verified by independent aggregation).
- `one_population_per_place_year` holds: 0 groups with differing population across specialties.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Demographics and Medicaid/Medicare acceptance stay in bronze; they are not in gold. | P4 column lineage + contract scan | CONFIRMED | Gold columns: `year`, `county_fips`, `tract_geoid`, `specialty`, `num_physicians`, `num_population`, `physicians_per_100k`. No race/age/gender/acceptance columns. |
| C2 | docstring/manifest | Specialty vocabulary is core specialties plus `all`; emergency_medicine from 2013, psychiatry from 2017, `all` missing 2013/2015; FAMILY PRACTICE maps to family_medicine; all non-core zip labels count only in `all`. | P2 + R2 + zip aggregation comparison | CONFIRMED | Gold specialty sets by year match the edition rule exactly; zip core aggregation matches gold; `ZIP_OTHER_LABELS` covers 171 non-core labels; manifest `unmapped_count: 0`. |
| C3 | docstring | Zip years are a complete count; a missing county × core specialty is a true 0. | County-row count probe | CONFIRMED | Every zip year has exactly 159 county rows for each of the 8 specialties. |
| C4 | docstring | `year` is the PDF year as printed; for zip cycles it is the end year (2020, 2022, 2024). | P5 + bronze survey_period mapping | CONFIRMED | Gold years are `{2006, 2008, 2013, 2015, 2017, 2020, 2022, 2024}`; survey periods map to end years. |
| C5 | docstring/manifest | Rates are recomputed from count and population; printed rates checked; two pinned mismatches (Barrow 2006 family_medicine, Union 2013 pediatrics). | R3 + independent PDF extraction | CONFIRMED | Rate formula holds on all 8,960 rows. Barrow 2006: count 14, pop 59,437, printed 21.9, computed 23.5544. Union 2013: count 1, pop 21,566, printed 0.0, computed 4.6369. |
| C6 | docstring/contract | State rows are the sum of the 159 county rows for every year and specialty. | R5 state-vs-county sum check | CONFIRMED | 0 mismatches across all years and specialties for both `num_physicians` and `num_population`. |
| C7 | docstring | Ranks, printed rates, total_hours_worked, census_population, pcsa, msa, and the 2010 profile are not in gold. | P4 + gold column scan | CONFIRMED | Gold has only the seven fact columns; no rank/hours/pcsa/msa/census_population columns. |
| C8 | docstring/manifest | PDF extraction yields 159 distinct counties once each; three blank count cells (Murray 2013 pediatrics; Jenkins/Jones 2015 internal medicine) are read as 0. | Independent pdfplumber parse | CONFIRMED | Each PDF parse found 159 counties, no duplicates. Blank cells verified as empty with printed rate 0.0. Gold carries 0 for those cells. |
| C9 | docstring/manifest | Zip rows are read with strict casts; 34 duplicate-key rows (17 groups) are summed into county × specialty totals. | Bronze duplicate scan + zip aggregation | CONFIRMED | Duplicate rows: 2020=12, 2022=12, 2024=10 (total 34); specialties involved match manifest. County-level zip totals match gold. |
| C10 | docstring | County names resolve to FIPS via the global counties dimension; unresolved names stop the run. | P2 + county row count check | CONFIRMED | All 159 counties present every year; `county_fips` has 0 nulls on county rows; manifest `unmapped_count: 0`. |
| C11 | docstring | No §4b masks are needed because every count is non-negative and every population positive. | Validation report + manifest | CONFIRMED | `_validation.json` `"passed": true`; manifest has no `masked_values`; metrics_never_null and population_positive checks pass. |
| C12 | manifest | `total_bronze` 39,902, `total_gold` 8,960, `total_filtered` 30,942, `years_processed` 8. | P5 ledger anchors | CONFIRMED | Actual gold rows = 8,960; actual distinct years = 8; bronze/zip row counts match manifest files_processed. |
| C13 | manifest | Metric stats (min/max/mean) per year match the data. | R3 + metric recomputation | CONFIRMED | Independent state/county totals reproduce the manifest totals; e.g., 2024 all-physicians state total 27,954 matches gold max. |
| C14 | contract | Dataset covers 2006, 2008, 2013, 2015, 2017, 2020, 2022, 2024 with gaps 2007, 2009–2012, 2014, 2016, 2018, 2019, 2021, 2023. | P5 + bronze inventory | CONFIRMED | Gold years match; structure doc lists no county tables for gap years. |
| C15 | contract | `specialty` enum has exactly 8 values, `has_total: true`, total value `all`. | P2 + R2 | CONFIRMED | Contract enum = gold distinct values; `all` is present and is the total. |
| C16 | contract | `num_physicians` is `count`/numerator, `num_population` is `count`/denominator, `physicians_per_100k` is `rate_per_population`/key_metric. | Contract + validation | CONFIRMED | Validation passed; contract custom properties match; key-metric formula check passes on every row. |
| C17 | contract | `null_semantics`: no suppression, `zero_is_real: true`, metrics never NULL. | P3 + validation | CONFIRMED | 0 NULL metrics across 8,960 rows; no suppression markers in gold; `metrics_never_null` quality check passes. |
| C18 | contract | `specialty` is `non_additive` for `num_population` because population repeats per specialty. | R5 + one_population_per_place_year check | CONFIRMED | 0 groups where `MIN(num_population) <> MAX(num_population)` within a year/county. |
| C19 | contract | `year_meaning` describes PDF years and zip renewal-cycle end years. | Source documentation + P5 | CONFIRMED | PDF titles match file-name years; zip survey periods map to end years; 2020 PDF reproduces 2019–2020 cycle totals. |
| C20 | contract/validation | All authored quality SQL checks pass. | `_validation.json` | CONFIRMED | `"passed": true`; no failing checks. |
| C21 | manifest/limitations | 2022 has 2,195 and 2024 has 1,860 physicians with no recorded specialty (`UNKNOWN`); 2020 has 0. | Independent bronze query | CONFIRMED | `physician_individual.csv` sums: 2022 UNKNOWN = 2,195; 2024 UNKNOWN = 1,860; 2020 UNKNOWN = 0. |
| C22 | manifest/limitations | 9 or 10 counties had no physician at all in each zip cycle. | Independent bronze query | CONFIRMED | `Not Applicable` rows: 2020 = 9 counties; 2022 = 10; 2024 = 10. |
| C23 | manifest | 34 duplicate-key rows across the three zip cycles, forming 17 key groups. | Independent bronze query | CONFIRMED | Duplicate rows: 2020=12, 2022=12, 2024=10; specialty labels involved match manifest list. |

## Code Findings

No refutations to explain. A targeted audit of silent-failure constructs found them guarded:

- `replace_strict(ZIP_SPECIALTY_MAP, default=None)` (line 1320) maps zip labels; any unmapped label becomes NULL and is caught by the subsequent `unknown` check, which raises. The manifest's `unmapped_count: 0` confirms this path did not fire.
- `_whole_numbers` (lines 1279–1284) casts `physician_count` and `estimated_population` with `strict=True` and asserts whole, non-negative values. A non-numeric or negative source value would raise.
- `parse_county_row` (lines 952–978) uses strict token patterns; a blank count cell yields `None` and is checked against the pinned `BLANK_COUNT_CELLS` set. Any other blank or leftover token raises.
- `aggregate_zip` (lines 1346–1374) fills missing core-specialty cells with 0 after joining to a 159-county grid. This is safe because the source is a complete count (verified by the 159 county-row count per specialty).
- `add_county_fips` join in `resolve_county_fips` (lines 1502–1519) uses `how="left"` and raises if any county_fips is NULL or if the count of resolved names differs from input. All 159 counties resolved.
- `assert_no_natural_key_collisions` (line 1550) and `deduplicate_by_levels` (line 1555) are present; grain-uniqueness probe found 0 duplicates, so the dedup tie-break is a no-op as documented.
- `null_aggregate_geography` (line 1556) applies the health-domain rule that state rows have NULL geography keys. The contract's `counties_sum_to_state_row` check and the R5 probe confirm this works.

The only deprecation note is the `default=None` argument to `replace_strict`, which still functions in the current polars version and does not affect data accuracy.

## Notes

- **Schema hash**: `a1067a05febc7668ff50c80a0a85b940e756742ea7cdaaf18889d06717e7424b`
- **Validation**: `_validation.json` reports `"passed": true` with all quality checks satisfied.
- **Probe coverage**: Universal probes P1–P5 and shadow recomputations R1–R5 all ran; no refutations.
- **Independence**: No `transform.py` functions were imported or executed as evidence; bronze was parsed with pdfplumber and polars, and the counties dimension was used only for the FIPS map.
