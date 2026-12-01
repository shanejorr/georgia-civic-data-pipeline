# Data Review: employment

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 20 ACS B23025 inputs, district crosswalk, derived unemployment rate and margin of error, gold partitions, manifest, contract, and passing validator output reconcile without unexplained loss or fabrication.

## Summary

This review traced all four source geographies for ACS 5-year vintages 2020-2024. The transform preserves the published civilian-labor-force and unemployed estimates and margins, derives `unemployment_rate` from the cleaned count pair, derives its 90% margin with the Census ratio formula, and represents aggregate geography with mutually exclusive nullable foreign keys. The only row loss is the documented exclusion of two Census school-district summary levels that have no standard GOSA district counterpart. The only value mask beyond source sentinels is two degenerate derived rate margins greater than 1.0.

## Files Reviewed

- `src/etl/census/acs/employment/transform.py` and the shared ACS helpers in `src/etl/census/acs/_acs.py`
- All 20 JSON inputs under `data/bronze/census/acs/employment/` and their checksum/profile inventory
- All 20 current Parquet outputs under `data/gold/census/employment/`
- `data/gold/census/employment/_transform_manifest.json`
- `data/gold/census/employment/_validation.json`
- `contracts/census/employment.odcs.yaml`

The bronze freshness check passed for all 20 inputs. The manifest was generated at `2026-09-05T23:34:33.555767+00:00`; the passing validation artifact is newer (`2026-09-05T23:34:33.621504+00:00`).

## Contract Verification

- Contract identity and layout are coherent: `census.employment`, version `1.0.0`, years 2020-2024, detail levels `districts`, `counties`, `tracts`, and `states`, and schema hash `610c57ed3696dfed469817863de3074db050460914acc58a89261b949b64b7c1`.
- The ten contract properties exactly match Parquet order and types: four grain/geography fields followed by the unemployment rate, rate MOE, two component counts, and their published MOEs.
- Grain is `(year, county_fips, district_code, tract_geoid)`. Nullable geography keys correctly encode higher or alternate geography levels; the contract check requiring at most one populated geography FK is consistent with the actual layout.
- `unemployment_rate` and `unemployment_rate_moe` are proportions; the four published estimates/MOEs are counts. `num_unemployed` and `num_civilian_labor_force` are correctly identified as numerator and denominator, and `unemployment_rate` is the sole key metric.
- The contract accurately states the universe (civilian labor force, age 16+), the overlapping ACS 5-year-vintage semantics, and the distinction from BLS LAUS estimates.

## Validator Verification

The current generic validation artifact reports 22 passes, 0 failures, and 0 warnings. It confirms all 20 Parquet files match the contract, the natural grain is unique, all 11 contract quality queries pass, and every foreign key resolves: 180 district codes, 159 county FIPS codes, and 2,796 tract GEOIDs. All four geography-nulling checks pass.

## Manifest Verification

- All 20 expected source files are present: five vintages times four source geography levels. Each vintage contributes 3,138 source rows.
- There are no categorical recodes for this topic and no unmapped values.
- No unacknowledged read-loss event is present.
- The manifest records two `unemployment_rate_moe` masks in 2021 with the precise reason that the derived proportion MOE exceeds 1.0 in degenerate small-sample cells.
- Metric extrema and null profiles agree with the actual Parquet data. Component estimates and published component MOEs are retained; 70 rate cells are NULL because their labor-force denominator is zero, and rate MOE has those same 70 NULLs plus the two documented masks.

## Row and Join Accounting

Each year begins with 3,138 rows: 159 counties + 182 Census unified-school-district summaries + 1 state + 2,796 tracts. The district crosswalk contains one unique mapping for each of the 180 standard districts. Exactly two source SDU codes per vintage do not map: `00003` (Fort Stewart) and `99999` (Remainder of Georgia). They are explicitly filtered and named in the manifest and contract limitations.

The resulting per-year gold ledger is therefore 159 counties + 180 districts + 1 state + 2,796 tracts = 3,136 rows. Across five vintages, 15,690 bronze rows become 15,680 gold rows, with all ten removed rows accounted for as the two nonstandard SDUs per year. No other join, filter, aggregation, or row multiplication occurs. The final natural key has zero duplicates and every partition year matches its row-level year.

## Reconciliation Checks

- Recomputed `num_unemployed / num_civilian_labor_force` for every eligible gold row; there were zero deviations from `unemployment_rate` at the contract tolerance.
- Found zero rows where unemployed exceeds the civilian labor force and zero rows with more than one geography FK populated.
- Verified rate NULLs occur exactly when the denominator is zero/NULL or the numerator is NULL.
- Recomputed the rate-MOE path for sampled ordinary and fallback cells and confirmed the two over-1.0 results are NULLed without altering their published component values.
- Confirmed the district mapping is one-to-one for the 180 retained SDUs and that the two unmatched source codes are stable in every vintage.

## Spot Checks

1. Georgia state, 2020: bronze civilian labor force `5,201,775 ± 11,822` and unemployed `291,506 ± 5,161` become rate `0.05603971721191324` and derived MOE `0.0009839529278307792` in gold.
2. Georgia state, 2024: bronze `5,496,061 ± 12,815` and `282,204 ± 5,251` become rate `0.051346591677203` and MOE `0.000947880533359958`.
3. Appling County, 2024: bronze labor force `7,892 ± 522` and unemployed `248 ± 144` become county FIPS `13001`, rate `0.031424227065382664`, and MOE `0.01812755548450194`.
4. Tract `13029980000`, 2020: both estimates are zero while their published MOEs are 14. Gold preserves the four component values and correctly leaves the rate and rate MOE NULL because the denominator is zero.
5. Tract `13121003700`, 2021: bronze unemployed `0 ± 14` and labor force `7 ± 11` produce rate `0`; the derived MOE is 2.0 and is correctly masked. Tract `13121006801` independently exercises the covariance-fallback branch (`1 ± 3` over `1 ± 3`) and likewise retains rate `1` while masking its over-1 MOE.

## Notes

No transform change is required. This was a read-only audit; only this report was overwritten.
