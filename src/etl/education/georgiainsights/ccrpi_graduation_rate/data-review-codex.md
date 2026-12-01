# Data Review: ccrpi_graduation_rate

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All six graduation-rate source families have a traceable disposition; auxiliary sheet joins and cross-family precedence fully explain the 223,258-to-169,958 row reduction, cohort years align, and sampled rates, counts, targets, flags, suppression, and geography keys reconcile to bronze.

## Summary

This topic combines three explicitly distinguished measures: federal adjusted 4-year cohort rates, same-cohort 5-year rates, and SB 431 on-time rates. The transform preserves those meanings through `rate_type`, rekeys older CCRPI 5-year releases to the cohort year, merges overlapping releases per metric rather than discarding useful count fields, and retains source suppression as NULL. The current output has no unexplained row loss, duplicate grain, unmapped categorical, invalid count relationship, or cross-methodology value blending.

## Files Reviewed

- `src/etl/education/georgiainsights/ccrpi_graduation_rate/transform.py`
- All 27 bronze files and `data/bronze/education/georgiainsights/ccrpi_graduation_rate/bronze-data-structure.md`
- All 40 Parquet outputs under `data/gold/education/ccrpi_graduation_rate/`
- The current `_transform_manifest.json`, `_validation.json`, and `contracts/education/ccrpi_graduation_rate.odcs.yaml`

All 27 bronze checksums match the profile. The manifest was generated at `2026-09-05T23:51:48.013908+00:00`; the passing validator output is newer (`2026-09-05T23:51:48.131512+00:00`).

## Contract Verification

- Contract `education.ccrpi_graduation_rate`, version `1.2.0`, years 2012-2025, has schema hash `cf373e5d8659c44afb7259a01d4ee2a163cca28d3b0665bc3675780b73b39e37`.
- Its ten ordered properties exactly match the actual Parquet schema. Grain is `(year, district_code, school_code, demographic, rate_type)`; `ccrpi_flag` is correctly a derived row attribute rather than a grain contributor.
- `graduation_rate` is the single key metric and a proportion. `num_graduates`/`num_cohort` are the numerator/denominator counts where published; `indicator_target` is a within-topic proportion. Descriptions accurately limit count coverage and warn that the 4-year count pair and rate may come from different release cutoffs.
- The contract correctly limits on-time rows to schools, five-year counts to NULL, CCRPI target/flag coverage to the relevant workbook slices, and race to the single combined `asian_pacific_islander` bucket.
- Detail levels, path template, aggregate geography nulling, and district/composite-school/demographic relationships match the current files.

## Validator Verification

The generic validator reports 21 passes, 0 failures, and 0 warnings. All 40 Parquet files match the contract, the full natural grain is unique, all 17 contract quality checks pass, and every FK resolves (230 district codes, 589 school keys, and all 18 demographics). All three geography-nulling checks pass.

## Manifest Verification

- The manifest lists all 26 machine-readable source files: Families A-F across 2012-2025. The remaining bronze file is the 125-page 2023 standalone PDF, explicitly superseded in code by the 2023 CCRPI workbook for rate/target/flag and the GOSA CSV for numerator/denominator.
- Categorical provenance is exhaustive. All observed demographic, rate-type, and flag literals are represented; `unmapped_count` is zero for all three. `G/Y/R` correctly map to `green/yellow/red`; label drift for Native American and English learners folds to stable canonical values.
- Actual gold contains exactly the contract's 18 demographics and three rate types. Only the combined `asian_pacific_islander` race value exists; no split `asian` or `pacific_islander` row is mixed into the topic.
- No unacknowledged read-loss event or undocumented value mask appears. Source suppression is parsed to NULL rather than fabricated as zero.

## Row and Join Accounting

The manifest's 223,258 source-row ledger decomposes as follows:

- Family A, CCRPI workbooks: 94,370 standardized rows.
- Family B, legacy 2012-2014: 18,320 rows.
- Family C, standalone 4-year: 66,000 subgroup-rate rows plus 6,630 All-Students auxiliary count rows.
- Family D, standalone 5-year: 6,683 subgroup rows.
- Family E, on-time: 18,180 rows.
- Family F, 2023 GOSA CSV: 13,075 rows.

The 6,630 Family C auxiliary rows are not independent fact rows: each is keyed by geography and supplies counts to the corresponding `all` subgroup row. Every Family C count-sheet key is unique, every subgroup entity has a count-sheet match, and nine of ten files have identical entity sets. The 2018 release has 30 count-sheet-only entities; direct inspection confirms all three of their count/rate fields are suppressed, so the subgroup-base join loses no published value.

After the auxiliary join, 216,628 standardized source rows remain. Cross-family merge removes exactly 46,670 overlapping rows: 40,070 A+C key overlaps and 6,600 A+F overlaps. Together, 6,630 auxiliary rows + 46,670 overlaps explain the manifest's entire 53,300-row reduction and yield 169,958 gold rows. Precedence is applied per metric, allowing CCRPI rate/target/flag and standalone/GOSA counts to coexist on one key.

Family D's separate 669-row All-Students sheet is intentionally skipped: its 669 keys are a strict subset of the subgroup sheet's 671 `all` keys and their rates are byte-identical. The skipped PDF and this redundant sheet therefore have code-backed, value-preserving dispositions. Final gold has zero duplicate grain tuples.

## Reconciliation Checks

- Re-ran the 5-year same-cohort alignment test on every year with both rates. Violations of `5_year >= 4_year - 0.005` range from 0.2% to 1.6% across 2017-2024, safely below the 5% hard-stop and far below the 25-37% signature of a one-year miskey.
- All 8,548 published on-time rows reconcile to `num_graduates / num_cohort`; maximum absolute difference is `0.00005`, the source rounding bound. There are zero partially suppressed on-time triples.
- There are zero rows with graduates greater than cohort, zero five-year rows carrying counts, zero flags lacking both rate and target, and zero rates outside `[0, 1]`.
- 2023's wider GOSA demographic set appears only in that source year as documented. The merge retains the source's additional entity/demographic keys while CCRPI wins on overlapping published rate values.

## Spot Checks

1. Legacy Family B, Appling district 2012: bronze 4-year rate `72.2` becomes `0.722`; unavailable counts, target, and flag remain NULL.
2. Standalone Family C, Appling district 2015: All-Students and subgroup sheets both publish rate `86.989`, while the count sheet publishes cohort `269` and graduates `234`. Gold contains `0.86989`, `269`, and `234` on one `4_year/all` row.
3. CCRPI Family A, Appling district: the 2018 workbook labels its 5-year row `School Year=2018` with rate `83.55`, target `87.96`, flag `R`. Gold correctly keys that cohort to 2017 and stores `0.8355`, `0.8796`, and `red`.
4. Standalone Family D, Appling district: the December 2021 release's `93.18` five-year value is correctly keyed to the 2020 cohort and stored as `0.9318`, with counts/target/flag NULL.
5. On-time Family E, Appling County High School (`601`/`0103`), 2021: bronze enrolled `211`, graduated `190`, rate `90.05` becomes `211`, `190`, and `0.9005`.
6. Family A+F merge, Georgia state 2023: CCRPI publishes rate `84.36`, target `84.24`, flag `G`; GOSA publishes cohort `134,822` and graduates `113,735` (and the same rate). Gold combines them as `0.8436`, `0.8424`, `green`, `134822`, and `113735` without duplicating the key.

## Notes

No transform change is required. The older prose in the bronze profile is explicitly corrected by its September 2026 correction section for the 5-year cohort-year semantics; the current transform and contract follow the corrected evidence.
