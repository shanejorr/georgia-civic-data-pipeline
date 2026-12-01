# Data Review: h2a_wage_offers

**Date**: 2026-09-26
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are accurate. I re-read the seven H-2A disclosure workbooks independently (fastexcel, Georgia rows only) and recomputed all 49 state rows with exact decimal arithmetic. Every average, position count (N) and application count matches gold. Recomputing the 679 populated county cells from the sibling-placed applications matches 677 exactly. The other 2 are exact half-cent ties (17.065 and 15.205) published half-to-even; this is a rounding-convention question, logged as a LOW judgment call. The two Required Fixes are LOW contract-prose issues. The county_fips description cites h2a_certifications' re-placement counts (98 / 58 / 14 / 66, over all 4,787 Georgia applications) as if they described this table's 4,524 averaged applications. The limitations call one $16.00 "monthly" offer "the AEWR". v1 parity: N/A (no v1 baseline for an immigration topic).

## Manifest Verification

Preconditions: all artifacts present. transform mtime 2026-09-26T03:46:28Z <= manifest generated_at 03:47:18Z <= validation timestamp 03:55:36Z (FRESH). `_validation.json` `passed: true` (22 pass / 0 fail / 0 warning). `read_loss` absent (0 events). The 9 bronze checksums in `bronze-data-structure.md` match `sha256sum` of `../h2a_certifications/` byte for byte.

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| soc_occupation | 35 | 35 | 0 | PASS |

`case_status` and `labor_contractor` are the sibling's categoricals. They are used only as filters here, are not published, and were moved to `notes.sibling_categoricals_not_published` by `demote_unpublished_categoricals`. That is correct: gold has neither column.

**soc_occupation, full map review.** The rule is: normalize SOC_CODE to 7 characters, then map the five named codes and send everything else to `other`.

| bronze → gold | correct? |
|---|---|
| 45-2092, 45-2092.00, 45-2092.01 (O*NET Nursery Workers), 45-2092.02 (Farmworkers and Laborers, Crop) → crop_nursery_greenhouse_farmworkers | yes (all within SOC 45-2092) |
| 45-2091, 45-2091.00 → agricultural_equipment_operators | yes |
| 45-2093.00 → farm_ranch_animal_farmworkers | yes |
| 13-1074.00 → farm_labor_contractors | yes |
| 53-3032.00 → heavy_tractor_trailer_truck_drivers | yes |
| 11-9013.00 (farm managers), 19-1013.00 (soil/plant scientists), 35-2012.00 (institutional cooks), 35-2021.00 (food prep), 37-3011.00 (landscaping), 43-5071.00 (shipping clerks), 45-1011, 45-1011.00, 45-1011.07 (first-line supervisors of farm workers), 45-2011.00 (ag inspectors), 45-2021.00 (animal breeders), 45-2041.00 (graders/sorters), 45-2099.00 (ag workers, all other), 47-1011.00 (construction supervisors), 47-2061.00 (construction laborers), 49-3041, 49-3041.00 (farm equipment mechanics), 49-3093.00 (tire repairers), 49-9098, 49-9098.00 (maintenance helpers), 51-9199.00 (production, all other), 53-3033.00 (light truck drivers), 53-3052.00 (bus drivers), 53-3053, 53-3053.00 (shuttle drivers), 53-7064.00 (hand packers) → other | yes: none is one of the five named SOCs |

- 2a: the sibling doc's documented top SOC values (45-2092.00, 45-2091.00, 45-2093.00, 53-3032.00, 53-3053.00, 47-2061.00, 49-3041.00, 45-1011.00, 45-2041.00, 53-3033.00) all appear in `bronze_values_seen`.
- 2b: the top-five choice matches `sibling_soc_distribution`: 45-2092 253,656; 45-2091 4,084; 45-2093 1,660; 13-1074 433; 53-3032 312. The next code is 53-3053 at 235.
- 2c: `gold_values_produced` (6) plus the cube's `all` equals the 7-value contract enum.
- 2d: unmapped = 0.
- 2e (Asian/PI conflation): N/A. There is no `demographic` column and no race metric.
- 2f (mutual exclusivity): N/A. There is no demographic column. `soc_occupation` is a partition, and the `soc_occupation_counts_sum_to_all` check passes.

**Row-count reconciliation.** Per year, the manifest's bronze − filtered_explicit equals the averaged applications, which equal the gold state `all` num_applications_with_wage:

| FY | national rows | filtered_explicit | apps averaged | gold apps (state all) | gold rows |
|---|---|---|---|---|---|
| 2020 | 14,063 | 13,687 | 376 | 376 | 166 |
| 2021 | 16,334 | 15,831 | 503 | 503 | 166 |
| 2022 | 19,088 | 18,509 | 579 | 579 | 166 |
| 2023 | 20,881 | 20,193 | 688 | 688 | 166 |
| 2024 | 22,621 | 21,807 | 814 | 814 | 166 |
| 2025 | 24,526 | 23,687 | 839 | 839 | 166 |
| 2026 | 20,638 | 19,913 | 725 | 725 | 166 |

Reason totals reconcile:
- Outside Georgia: 133,358 = 138,151 − 6 duplicate rows − 4,787 Georgia rows.
- No certified position: 243 = 4,787 − 4,544 certified.
- Other unit: 20.
- Kept: 4,524 = 4,544 − 20.

Gold has 166 rows a year (7 state + 159 county). The parquet row count is 1,162, which equals the manifest's `total_gold` of 1,162. The Georgia rows per file from my independent read (417 / 563 / 614 / 723 / 851 / 867 / 752) equal the sibling's pinned `EXPECTED_FILE_PROFILE`.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| (sibling fiscal year from filename, asserted on DECISION_DATE) | year | MAPPED |
| WORKSITE_COUNTY (+ sibling address/ZIP placement) | county_fips | MAPPED |
| SOC_CODE | soc_occupation | MAPPED |
| WAGE_OFFER (where PER = 'Hour') | avg_hourly_wage_offer | MAPPED (position-weighted mean) |
| TOTAL_WORKERS_H2A_CERTIFIED | num_positions_with_wage | MAPPED (sum over averaged apps) |
| CASE_NUMBER | num_applications_with_wage | MAPPED (n_unique) |
| PER | (filter only) | CORRECTLY EXCLUDED: all 20 non-hourly Georgia rows are 'Month' |
| PIECE_RATE_OFFER / PIECE_RATE_UNIT | — | CORRECTLY EXCLUDED: not part of the hourly offer (documented) |
| every other column | — | CORRECTLY EXCLUDED (sibling doc) |

No fabricated columns. Gold columns are exactly the contract's 6 (detail_level becomes the file name).

## Value-Level Spot Checks

All bronze values below come from my own fastexcel read of `../h2a_certifications/H-2A_Disclosure_Data_FY*.xlsx`.

**Full state recompute (49 rows).** I averaged WAGE_OFFER over all Georgia rows with TOTAL_WORKERS_H2A_CERTIFIED > 0 and PER = 'Hour', weighted by certified positions, in exact decimals rounded half-up. Every average, N and application count matches gold (0 mismatches). Examples:
- FY2025 all: exact mean 16.013293 → gold 16.01; N 42,681; apps 839.
- FY2026 all: exact 12.746398 → gold 12.75; N 39,018; apps 725.
- FY2022 all: exact 11.998709 → gold 12.00.

**Extreme rows (4a).**

| gold row | bronze | expected | gold | verdict |
|---|---|---|---|---|
| max wage: FY2025 state heavy_tractor_trailer_truck_drivers | 18 hourly certified SOC 53-3032 apps: WAGE_OFFER '26.8' on 63 positions (12 apps), '27.49' on 19 positions (6 apps) | (26.8·63 + 27.49·19)/82 = 26.9599 → 26.96, N 82, apps 18 | 26.96 / 82 / 18 | MATCH |
| max county wage: FY2026 Cherokee 13057 | H-300-25321-413733, SOC 45-1011, certified '1', WAGE_OFFER '22.65', PER 'Hour', WORKSITE_COUNTY 'CHEROKEE COUNTY' | 22.65 / 1 / 1 | 22.65 / 1 / 1 | MATCH |
| min county wage: FY2020 Camden 13039 | H-300-19324-157983, SOC 45-2092.02, certified '49', WAGE_OFFER '11.13', 'Hour', 'CAMDEN' | 11.13 / 49 / 1 | 11.13 / 49 / 1 | MATCH |
| min state wage: FY2020 farm_ranch_animal_farmworkers | 9 apps, 82 positions | exact 11.575366 → 11.58 | 11.58 / 82 / 9 | MATCH |
| max N / apps: FY2025 state all | 839 hourly certified apps, Σ certified 42,681 | 42,681 / 839 | 42,681 / 839 | MATCH |
| min N: 434 county cells with 0 | no averaged app placed there | N 0, apps 0, wage NULL | N 0, apps 0, wage NULL (0 empty cells carry a wage) | MATCH |

Bronze extremes of individual offers:
- Highest: $34.69 on SOC 45-1011.00 supervisors (e.g. FY2025 H-300-25169-108805 "Farm Supervisor", 13 positions, 'Hour').
- Lowest: $10.52 (FY2026 H-300-25322-415454, 45-2092.00, 6 positions, the post-IFR rate) and $11.13 (FY2020, the 2019 AEWR).

No unit or scale errors.

**Ordinary county traces, one per era.** For each, I recomputed from raw WORKSITE_COUNTY mapped by name, then reconciled the applications the sibling re-placed.

| FY / era | county | raw-county recompute (avg, N, apps) | gold | explanation | verdict |
|---|---|---|---|---|---|
| 2020 era1 | Appling 13001 | 11.44, 671, 15 | 11.47, 771, 16 | +1 app H-300-19352-205782 (raw 'PIERCE', city Bristol, ZIP 31518, 100 × 11.71) re-placed to Appling by the sibling | MATCH after placement |
| 2021 era2 | Bacon 13005 | 11.78, 2,985, 27 | 11.78, 2,750, 24 | 4 out (e.g. H-300-20353-970053 'BACON' → Pierce), 1 in (H-300-20352-966752 'APPLING', Alma 31510 → Bacon) | MATCH after placement |
| 2022 era3 | Colquitt 13071 | 11.98, 3,916, 57 | 11.98, 4,071, 58 | +1 H-300-22010-818325 (raw 'APPLING', city Moultrie 31788, the Appling form default) | MATCH after placement |
| 2023 era3 | Toombs 13279 | 13.55, 1,847, 31 | 13.55, 1,847, 31 | none | MATCH |
| 2024 era4 | Coffee 13069 | 14.61, 4,365, 49 | 14.56, 3,623, 46 | address re-placements, e.g. H-300-23365-600535 'COFFEE', Denton 31532 → Jeff Davis | MATCH after placement |
| 2025 era5 | Brooks 13027 | 16.03, 683, 14 | 16.04, 914, 17 | +3 blank-county FY2025 apps, city Quitman, ZIP 31643 (ZIP recovery) | MATCH after placement |
| 2026 era5 | Coffee 13069 | 12.72, 2,174, 37 | 12.52, 1,736, 34 | 3 Nicholls 31554 apps → Bacon by address | MATCH after placement |

**County recompute.** I aggregated the sibling-placed applications (`prepare_wage_applications`, read-only) in exact decimals. 677 of the 679 populated county cells match. The 2 exceptions are exact half-cent ties (Judgment Call 1).

Per-county N = h2a_certifications `num_positions_certified` minus the monthly positions placed there, checked against the sibling's gold for all 1,120 `all` rows. Every non-zero difference is a 'Month' job order: FY2024 Bacon 469 = 425 + 44, Coffee 300, Colquitt 81, Wayne 7, Bartow 6. The contract's N description holds at every grain.

**4c Sentinel year attribution.** N/A beyond the filename FY. My independent check found 0 Georgia rows whose DECISION_DATE fiscal year differs from the file's FY, and 0 null decision dates.

**4d Derived aggregates.** State rows are built from positions, not by summing counties. There is no `.mean()` of percentages or of averages: the `all` cell is recomputed from the pooled positions and verified above. The county → state reconciliation holds: FY2025 state − Σcounty = 99 positions / 1 application, which is H-300-25223-234348 (Uvalda, ZIP 30472, unplaced).

**4e Dedup tie-break.** No overlapping files, and no duplicate CASE_NUMBER within a Georgia file. Two Georgia cases appear in two FY files. Neither is double-counted, because only one file carries certified positions:
- H-300-23226-260606: FY2023 Denied, certified blank; FY2024 Partial Certification, 103.
- H-300-23223-257787: FY2023 Certification, 100; FY2024 Withdrawn, blank.

Both FY totals equal DOL's published Georgia certified figures.

**4f Suppression.** N/A: DOL does not suppress, and there are no markers. A blank TOTAL_WORKERS_H2A_CERTIFIED (withdrawn/denied) counts as 0 and falls out of the average.

**Monthly exclusions.** All 20 Georgia 'Month' rows are certified:
- 6 are SOC 45-2093.00 at $1,682.33–$2,058.31 a month (genuine range livestock, as the contract states).
- 14 (FY2024+, 1,463 positions) are at $14.68 / $16.08 / $12.27, plus one at $16.00 (H-300-26138-920783, FY2026, 12 positions).

Counting the 14 slips as hourly would leave every Georgia average unchanged to the cent (FY2024 14.632, FY2025 16.0134, FY2026 12.7455). The exclusion changes only N, and it is pinned and documented. PASS.

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning. `contract_parquet_schema` (14 files), `contract_quality_sql` (14 checks), `grain_uniqueness`, `foreign_keys` (159 county keys resolve), `geography_nulling` and `disclosure_control` (topic exempt) all pass.
- schema_hash: `2f5462491a59e63fb7e7983a0326d2810cb476be4f59fad8e71cb909f90d1247`.
- §4b masking audit: there are no `_null_*` helpers. The only §4b rule is the $7.25 federal-minimum floor. It works as an application exclusion (via `record_filtered`, pinned in `EXPECTED_EXCLUDED`, 0 hits every year) and is documented in the limitations. The contract's `wage_within_plausible_range` [7.25, 100] check keeps it enforceable. `masked_values` is absent, correctly (0 events). PASS.
- §15b coverage: the quality list covers:
  - complete grids and no year gaps
  - counts never NULL
  - wage NULL iff N = 0, and apps ≤ N
  - the wage range
  - occupation parts summing to `all` (N and apps)
  - the `all` wage consistent with the weighted parts
  - county → state reconciliation up to the pinned unplaced positions
  - per-year Georgia pins (wage, N, apps)

  No obvious invariant is missing. The N + excluded = DOL-published total is asserted in-run and implied by the N pins. PASS.
- v1 parity output: `entry present: False` / `DIFFERS from v1` / `v1: None` / `now: 5342417a89ffe962f676f6e7e41a7c444e008ba680cae4f7cf1587a11728bf5c`. This means N/A (no v1 baseline for immigration topics), not a real difference.

## Cross-Era Consistency

- No overlapping years: one workbook per FY (era1 FY2020, era2 FY2021, era3 FY2022–23, era4 FY2024, era5 FY2025–26). The projected columns (WAGE_OFFER, PER, TOTAL_WORKERS_H2A_CERTIFIED, SOC_CODE, WORKSITE_*) carry the same names in every era, and all were found in every header.
- Georgia `all` averages: 11.66 → 11.76 → 12.00 → 13.52 → 14.63 → 16.01 → 12.75. Each year's bronze median offer equals that year's Georgia AEWR (11.71, 11.71, 11.99, 13.67, 14.68, 16.08). There is no >10x jump and no one-year jump that reverses.
- The FY2026 drop is real: 34,070 of 39,018 FY2026 positions carry WAGE_OFFER 12.27, versus 38,283 of 42,681 at 16.08 in FY2025. That fits the October 2, 2025 AEWR interim final rule, and the limitations document it along with the partial year.
- N: 27,608 / 35,199 / 34,968 / 37,532 / 42,573 / 42,681 / 39,018 (FY2026 partial). Smooth.
- Cross-year NULL sweep: `soc_occupation`, `num_positions_with_wage` and `num_applications_with_wage` are 0% NULL every year. `avg_hourly_wage_offer` is NULL on 51.8% / 42.8% / 38.0% / 36.7% / 33.1% / 30.1% / 31.9% of rows, exactly the N = 0 cells: empty counties plus farm_labor_contractors in FY2021, FY2022, FY2025 and FY2026, and heavy truck drivers in FY2020. No era-localized NULL block.
- The bronze doc's county table (74 / 89 / 97 / 98 / 104 / 110 / 107 counties; lows and highs) and its state-by-occupation table match gold exactly.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Only WAGE_OFFER, PER and CASE_NUMBER are added to the sibling projection. All are aggregated away. |
| Era routing | PASS | The era is a label and guard only. The projected names are identical across eras. |
| Filter logic logged + justified | PASS | Each exclusion goes through `record_filtered`, and the counts are pinned in `EXPECTED_EXCLUDED` and reconciled to DOL's published certified totals per year. |
| Normalization map completeness | PASS | 35/35 SOC values mapped, 0 unmapped. |
| `strict=False` casts | PASS | `_parse_wage` uses `strict=False`, but a certified in-unit row that parses to NULL stops the run. Georgia PER values are only 'Hour' (4,767) and 'Month' (20). |
| Dedup keys + tie-break | PASS | National duplicates are all outside Georgia (asserted). The two cross-file Georgia cases do not double-count (see 4e). |
| Year extraction | PASS | The filename FY is asserted on the decision window. Independent check: 0 mismatches. |
| §4b masking (5b) | PASS | The floor exclusion is pinned (0 hits), documented and range-guarded. |
| Rounding at exact half-cent ties | LOW (judgment) | See Judgment Call 1. |

## Required Fixes

### Fix 1: county_fips description cites h2a_certifications' application counts as this table's
- **Severity**: LOW
- **Issue**: The served `county_fips` description says the address "replaces DOL's (98 applications); it also fills 58 counties DOL left blank … (14 applications); 66 applications that fail the test keep DOL's county (see limitations)". These counts come from `facts["address_placement"]` / `facts["county_overrides"]`, i.e. the sibling's 4,787 Georgia applications. Those include withdrawn and denied applications and the monthly-paid ones. This table averages 4,524 applications, and fewer of them were re-placed. The trailing "(see limitations)" also points at this topic's limitations, which do not carry these counts: they say "see that topic's limitations for the counts and risks". A Data Talk or MCP answer grounded in this description would cite 98 corrected applications for the wage table.
- **Evidence**:
  - Contract counts: 12+25+5+10+17+8+21 = 98 address overrides; 1+3+3+3+2+1+1 = 14 ZIP overrides; 9+3+5+11+6+16+16 = 66 known conflicts (sibling manifest notes).
  - Among the 4,524 averaged applications, gold county ≠ raw WORKSITE_COUNTY on 223. Of those, 127 were blank-county fills (stated: 58 + 73 = 131) and 96 were non-blank corrections (stated: 98 + 14 = 112).
- **Location**: `build_columns()` in `transform.py`: `address_column_prose(facts["address_placement"])` + `county_override_column_prose(facts["county_overrides"])`.
- **Suggested fix**: Scope the prose to its source, e.g. "…placed as in h2a_certifications; across that topic's Georgia applications the address replaced DOL's county on 98 and filled 58 blanks…". Point the reference at h2a_certifications' limitations. Alternatively, drop the counts and keep only the rule, or recompute the counts on the kept rows.

### Fix 2: Limitations call every monthly unit slip "the AEWR", but one is $16.00
- **Severity**: LOW
- **Issue**: The limitations say the 14 hourly-looking 'Month' job orders "state an hourly rate ($12.27-$16.08, the AEWR)". The transform docstring says "equals the hourly AEWR ($14.68, $16.08, $12.27)". One of the 14 is $16.00, which is not a Georgia AEWR in any year covered. The exclusion is still right ($16 a month is plainly an hourly rate). Only the label is inexact.
- **Evidence**: bronze FY2026 `H-300-26138-920783`, SOC 45-2092.00, "Farmworker/Laborer", TOTAL_WORKERS_H2A_CERTIFIED '12', WAGE_OFFER '16', PER 'Month', DAWSON COUNTY. The other 13 are exactly 14.68 (5), 16.08 (3) or 12.27 (5).
- **Location**: `_unit_split_prose()` (and the module docstring) in `transform.py`.
- **Suggested fix**: Say "an hourly rate ($12.27-$16.08, at or near the AEWR)", or "13 at the AEWR and one at $16.00".

## NEEDS_JUDGMENT

### Judgment Call 1: Exact half-cent ties are published rounded down (1 cent below half-up)
- **Severity if confirmed**: LOW
- **Suspicion**: Two county averages sit exactly on a half cent, and gold publishes the lower cent. The contract says only "rounded to the cent", so both results are defensible. Exact banker's rounding gives gold's values; conventional currency (half-up) rounding would give one cent more.
- **Evidence available**: Two FY2025 county cells.
  - Franklin 13119: 34.33×2 + 16.08×6 + 14.68×12 = 341.30 over 20 positions = 17.065 exactly. Gold has 17.06.
  - Webster 13307: 16.08×3 + 14.68×5 = 121.64 over 8 = 15.205 exactly. Gold has 15.20.

  `pl.Series(values).mean()` gives 17.065000000000005 (which rounds to 17.07). The group-by mean over exploded positions evidently accumulates to just below the tie. So the result depends on float summation order and polars' default `round(mode='half_to_even')`, not on a declared convention. All 49 state rows and the other 677 county cells are unaffected. The state pins do not move.
- **Why uncertain**: The contract does not specify a tie rule, and half-to-even is a legitimate convention. The same code (`_wage_shared.wage_aggs`) serves h2b_wage_offers and h1b_wage_offers, so a change is a cross-topic convention decision.
- **Location**: `src/etl/immigration/dol_oflc/_wage_shared.py` → `wage_aggs()` (`pl.col(wage_col).mean().round(2)`).
- **If confirmed, suggested fix**: Compute the mean in integer cents: sum `round(wage*100)` × positions as Int64, divide by N, and round half-up (e.g. `(num * 2 + den) // (2 * den)`) before dividing by 100. This makes ties deterministic and half-up. Then re-run all three wage topics and confirm the state pins are unchanged.

## Notes

- schema_hash `2f5462491a59e63fb7e7983a0326d2810cb476be4f59fad8e71cb909f90d1247`; contract version 1.0.0; validation 22/0/0.
- Shared bronze is verified byte for byte against the checksum table. `bronze-data-structure.md` was edited (23:51 local) after the run (23:47), but its Georgia profile, state and county tables match gold exactly.
- The county placement itself (the address geocode and the certain-only ZIP overrides) belongs to h2a_certifications and was not re-litigated here. The re-placements seen in the traces are consistent with that topic's documented rules.
- My independent bronze extracts are in a private scratch subfolder. No repository file other than this report was written.
