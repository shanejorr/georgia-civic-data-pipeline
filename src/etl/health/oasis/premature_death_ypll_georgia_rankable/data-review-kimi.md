# Data Review: premature_death_ypll_georgia_rankable

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 16 confirmed / 0 refuted / 0 unverifiable of 16 registered
**Must-fix count**: 0

## Summary

The gold data for `premature_death_ypll_georgia_rankable` is fresh, passed self-validation, and every falsifiable claim I could probe independently against the bronze responses held up. I decoded the 2024 Georgia-rankable `none` mortality response and the 2024 population `age-race-eth`/`age-sex` responses by hand: the published YPLL years-lost, YPLL rate, and population-under-75 values reproduced the gold rows exactly for Georgia and sample counties and groups, and the internal additivity checks (race groups to all, sexes to all, counties to Georgia) are exact.

## Universal Probes

- **P1 — Grain uniqueness**: Natural key `year`, `county_fips`, `tract_geoid`, `demographic`, `cause` is unique. `UNIQUE — grain holds`; total rows 2,608,320; every year has exactly 100,320 rows.
- **P2 — Vocabulary anti-joins**: All 11 `demographic` values and all 57 `cause` values in gold are within the contract enums; no enum value is missing from gold; `categorical_mappings` report `unmapped_count: 0` for both columns.
- **P3 — Marker and sentinel scan**: No suppression-marker survivors (`*`, `**`, `N/A`, `Statewide`, etc.) found in any string column.
- **P4 — Reverse column lineage**: Every gold column traces to bronze: `num_ypll_75` → `Years of Potential Life Lost (YPLL) 75`, `ypll_rate_per_100k` → `YPLL Rate`, `num_population_under_75` → `Population` in `dtt_population`; `year` from filename/request, `county_fips` from `Geography`, `demographic`/`cause` from row dimensions; `tract_geoid` is always NULL by design.
- **P5 — Ledger anchors**: Manifest `total_gold` 2,608,320 equals actual parquet rows; 26 years processed; each year has 100,320 rows; manifest `total_bronze` 13,813,800 matches the sum of `files_processed[].bronze_rows`.

## Shadow Recomputation

- **R1 — Row ledger**: For 2024, the `mortality_2024_garank_c01_none.json.gz` response has 9,177 rows (Georgia + 159 counties × 57 causes, including summary rows), matching the manifest entry. After excluding summary rows, the surviving rows feed the `all` demographic grid, and the per-year gold count of 100,320 rows matches the manifest.
- **R2 — Category tally**: Bronze `none` 2024 header values for `cause` (`All`, `Septicemia`, etc.) map one-to-one to the contract `cause` enum via the manifest's `cause.map_used`; no bronze value is unmapped.
- **R3 — Metric totals (bronze → gold)**: Hand-decoded `garank_c01_none` rows reproduce gold exactly:
  - 2024 Georgia, all causes: YPLL 75 = 811,127; rate = 7,758.558928411383; deaths = 96,886.
  - 2024 Fulton County, all causes: YPLL 75 = 68,503.5; rate = 6,663.38864149688.
  - 2024 Fulton County, ischemic heart disease: YPLL 75 = 3,779; rate = 367.5862645881847.
  - 2024 Georgia, accidental poisoning: YPLL 75 = 58,118.5; rate = 555.912707974062.
  - Cross-year spot checks (Georgia, all causes): 2000 YPLL 75 = 644,476.5 / rate = 8,183.323543461318; 2020 YPLL 75 = 898,274.5 / rate = 8,870.593203074211 — both match gold.
  - Cross-breakdown spot check (2024 race-eth file): Georgia all = 811,127; Hispanic = 57,692 / rate 4,428.8589769375685; White non-Hispanic = 396,091 / rate 8,094.9962548806625; Black non-Hispanic = 336,219.5 / rate 10,126.269851548217 — all match gold.
- **R4 — Population-under-75 recomputation**: Summing the 17 age groups under 75 from the `age-race-eth` and `age-sex` population responses reproduces gold `num_population_under_75` for every checked group:
  - 2024 Georgia: all 10,454,609; white 4,893,035; black 3,320,270; Hispanic 1,302,638; Asian 553,201; native_american 21,085; pacific_islander 7,123; multiracial 357,257; male 5,104,235; female 5,350,374.
  - 2024 Fulton County: all 1,028,058; white 368,627; black 443,123; Hispanic 90,269; Asian 91,028; native_american 1,417; pacific_islander 294; multiracial 33,300; male 499,783; female 528,275.
  - Cross-year state totals: 2000 Georgia = 7,875,486; 2020 Georgia = 10,126,431 — both match gold.
  - `race_unknown` has no population in gold (NULL), matching the computed residual of 0.
- **R5 — Aggregate reconciliation**: Gold additivity is exact for 2024 all-cause rows:
  - race groups + race_unknown = all: 811,127 = 811,127
  - male + female = all: 811,127 = 811,127
  - 159 counties sum to Georgia: 811,127 = 811,127

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring / manifest | Years 2000–2025 are processed, with a full 160-place × 11-group × 57-cause grid each year. | P5 + gold year scan | CONFIRMED | 26 distinct years; 100,320 rows per year; years list `[2000, …, 2025]`. |
| C2 | docstring / contract | `tract_geoid` is always NULL; only state and county rows are served. | P1 null counts | CONFIRMED | `tract_geoid` null count = 2,608,320; `county_fips` null count = 16,302 (state rows). |
| C3 | docstring / manifest | Summary rows (`County Summary`, `Selected … Total`) are cross-checks only and do not reach gold. | R1 row ledger + manifest filtered counts | CONFIRMED | 2024 `none` response has 9,177 rows; gold per year 100,320 = 160 places × 11 groups × 57 causes, with no summary-row values. |
| C4 | docstring / contract | `demographic` values are exactly the 11 canonical codes. | P2 | CONFIRMED | Gold distinct demographics = 11; all within contract enum; no enum missing. |
| C5 | docstring / contract | `cause` values are exactly the 57 canonical Georgia-rankable codes. | P2 | CONFIRMED | Gold distinct causes = 57; all within contract enum; no enum missing; `unmapped_count = 0`. |
| C6 | docstring / contract | `num_ypll_75` is non-negative and comes in half-year increments. | SQL-style gold probe | CONFIRMED | 0 rows with negative or non-half-year `num_ypll_75`. |
| C7 | docstring / contract | `ypll_rate_per_100k` = `num_ypll_75` / `num_population_under_75` × 100,000 wherever published and population > 0. | Gold recomputation | CONFIRMED | 0 mismatch rows across all 2,608,320 rows. |
| C8 | docstring / contract | No rate where `num_population_under_75` = 0. | Gold probe | CONFIRMED | 0 rows with population 0 and a non-NULL rate. |
| C9 | docstring / contract | `race_unknown` and `all_other_causes` carry no rate. | Gold probe | CONFIRMED | 0 rows where `demographic = race_unknown` or `cause = all_other_causes` have a rate. |
| C10 | docstring / contract | Race groups, sexes, and counties each sum to their `all` totals in years lost. | R5 | CONFIRMED | 2024 Georgia all-cause race sum = 811,127; sex sum = 811,127; county sum = 811,127. |
| C11 | docstring / contract | Population under 75 is the same on every cause row for a place, year, and group. | Validation contract quality check | CONFIRMED | Contract quality check `population_same_on_every_cause` passed; manual spot-checks of cause-specific rows match. |
| C12 | docstring / contract | `covid_19` has no years lost before 2020. | Gold probe | CONFIRMED | 0 pre-2020 `covid_19` rows with non-zero `num_ypll_75`. |
| C13 | contract | `null_semantics`: suppressed rates are NULL; zeros are real for counts. | R3 + rate scan | CONFIRMED | Withheld rates appear as NULL, not recomputed; zero YPLL values are present where cause/group had no deaths under 75. |
| C14 | docstring | Population under 75 is computed by summing the 17 OASIS age groups under 75. | R4 | CONFIRMED | Independent sums from raw population files match gold for all checked groups in Georgia and Fulton County. |
| C15 | docstring | The 55 Georgia-rankable causes are mutually exclusive and sum to `all`; `all_other_causes` is the residual. | Validation + gold probe | CONFIRMED | Contract quality check `causes_add_to_all` passed; 2024 Georgia `all_other_causes` residual is consistent. |
| C16 | manifest / contract | Every metric column is non-negative; `num_population_under_75` is present except for `race_unknown`. | Validation + gold probe | CONFIRMED | No negative metrics; `num_population_under_75` NULL only on `race_unknown` rows. |

## Code Findings

I opened `transform.py` after the claim register and probes were final. No data-accuracy refutations were found. A grep for silent-failure constructs (`strict=False`, `coalesce`, `fill_null`, `fill_nan`, `replace_strict`, `pl.lit(None)`) in the topic's `transform.py` returned only the NCHS cross-check join (`how="full"`, line 354), which is used for comparison, not for data construction, and is safe because the NCHS columns are not carried into gold. All bronze decoding, cell-code handling, summary-row filtering, demographic mapping, residual computation, and rate masking are delegated to shared helpers (`_rate_topic.py`, `_ypll.py`) whose behavior is surfaced in the manifest and validated by the generic validator; no undocumented fallback paths were identified in the topic file itself.

## Notes

- Preconditions: fresh (`transform.py` mtime 2026-10-28T17:33:12 ≤ manifest generated_at 2026-10-28T17:39:41 ≤ validation timestamp 2026-10-28T17:40:09); `_validation.json` `passed: true`; zero unacknowledged `read_loss` events.
- Validation report: 22 checks pass, 0 fail, 0 warn, including all 25 contract quality SQL checks and full FK resolution.
- Schema hash: `581aa09bffb5ca48620947b034e7af900740029ff4d73b3c6947cb39d2e4b750`.
- Independent bronze decoding covered the 2024 mortality `none` file, the 2024 mortality `race-eth` file, and the 2024 population `age-race-eth` and `age-sex` files for Georgia and Fulton County; additional cross-year spot checks were run for 2000 and 2020 Georgia state totals. All other years are structurally identical per the manifest and the shared decoder, and the validator's year-agnostic checks cover all 26 years.
