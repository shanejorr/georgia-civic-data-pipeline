# Data Review: school_zone_income

**Date**: 2026-10-04
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This is the final full review at commit 23f71116 on `staging`. The served values are right. I rebuilt every row from the three bronze JSON files and the crosswalk gold with my own code (my own parser, weights, interpolation and margins), and it matches gold exactly:

- All 1,556 block-group zones match on all six metrics. The only difference is the one median this topic withholds on purpose (761/5066, 18,779 +/- 51,455).
- All 388 whole-district zones and the one whole-county zone match their published Census figures on all six metrics.

The whole-district test separates zones cleanly. Measured as a share of the district's published ACS households, whole-district zones run 0.94 to 1.06 and no block-group zone goes above 0.78. All 180 standard districts map to an ACS district whose name matches. Chattahoochee's Fort Benning area does fall in the ACS "Remainder of Georgia" (00003/99999 note below), so the county source is the right choice for its high-school zone.

Two LOW wording fixes in the contract `limitations`:

- One percentile is counted per district rather than per zone.
- One causal clause is not supported by the data.

v1 parity: N/A (a new topic, not in `docs/rebuild/v1-baseline.yaml`).

## Manifest Verification

Preconditions:

- **Fresh.** Transform mtime 14:42:36Z is before the manifest's `generated_at` of 14:43:08Z, and the validation ran at 14:43:08.13Z.
- **Validation passed**: 20 pass, 0 fail, 0 warning.
- **Read loss**: no `read_loss` section, so no events.
- **Inputs pinned.** The crosswalk's sha256 `b6659732...89a` matches the manifest, which I recomputed.

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| (none) | `categorical_mappings` is empty | n/a | 0 | PASS: no bronze recodes. `zone_level` comes from the crosswalk; `estimate_source` and `zone_differs_by_grade` are derived |

Semantic checks that take the place of a map review:

- **Bracket map** (`download.BRACKETS`, B19001 `_002`-`_017` to [lo, hi)): under $10k, then $10-15k, 15-20, 20-25, 25-30, 30-35, 35-40, 40-45, 45-50, 50-60, 60-75, 75-100, 100-125, 125-150 and 150-200k, then $200k or more (open). This matches the B19001 labels in the bronze doc. As an outside check, my own interpolation on 6,534 block groups against the published B19013 gives bias +0.18% and a typical absolute error of 2.98% (manifest: 0.0018 / 0.0298). A shifted bracket would move the bias by tens of percent. **PASS.**
- **ACS district to `district_code`**: all 180 standard districts (`district_type = standard`, non-null `district_census_id`) join the ACS file, and each dimension name shares a word with the ACS NAME (0 mismatches). `00003` (Fort Stewart School District, 2,186 households) and `99999` (Remainder of Georgia, 2,827) are left unused, as documented. **PASS.**
- **Enums vs contract**: gold `zone_level` = {elementary 1110, middle 466, high 368} and `estimate_source` = {block_groups 1556, school_district 388, county 1}, both equal to the contract enums. **PASS.**
- **2e Asian/PI**: N/A. There is no demographic column; all households only.
- **2f mutual exclusivity**: N/A, for the same reason.

Row counts. Bronze rows are geographies (7,446 block groups, 182 districts, 159 counties) and gold rows are zones, so there is no ledger, as the manifest notes. Gold has 1,945 parquet rows, equal to the manifest's `total_gold` and to its `zones.school_zones`. Every crosswalk zone has exactly one row.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| B19001_001E/M | num_households / _moe | MAPPED (published for whole areas; weighted sum otherwise) |
| B19001_002-017 E/M | (inputs to the median and its margin) | CORRECTLY EXCLUDED |
| B19025_001E/M | mean_household_income / _moe (numerator) | MAPPED |
| B19013_001E/M, district and county files | median_household_income / _moe (whole areas) | MAPPED |
| B19013_001E/M, block-group file | (check only) | CORRECTLY EXCLUDED |
| NAME, geography parts | — | CORRECTLY EXCLUDED (aggregated away) |
| crosswalk year, district_code, school_code, zone_level | same | MAPPED |
| (derived) | estimate_source, zone_differs_by_grade | MAPPED. My independent rebuild of `zone_differs_by_grade` from per-grade (block group:population) sets gives 16 true, matching gold row for row |

## Value-Level Spot Checks

Full recomputation (scratchpad `rollup.py`):

- **Weights.** For each crosswalk row, the share is `pct_of_block_group_households` where the block group had 2020 households, else `pct_of_block_group_population`. The weight is the sum of shares over the zone's grades divided by its number of grades.
- **Sums.** Households and brackets are weighted sums. Margins are the root sum of squares of the weighted MOEs with the zero-cell rule.
- **Median.** Linear interpolation of the cumulative share. The margin is SE(p) from the bracket variances: proportion form, falling back to the addition form when the radicand is below 0.25 of the addition form; the interval ends are interpolated.
- **Mean.** Aggregate over households, across block groups with a published aggregate. It is NULL where withheld block groups hold more than 1% of the zone's households.

Result over the 1,556 `block_groups` rows, after rounding: 0 mismatches on households, households MOE, mean and mean MOE. There is 1 mismatch each on median and median MOE: 761/5066 elementary, where gold is NULL and mine is 18,779 / 51,455. That is the intended withholding (margin > estimate).

Extreme rows:

| trace | bronze evidence | expected | gold | verdict |
|---|---|---|---|---|
| min median: 721/0104 Wilkinson Gardens ES | 19 bgs. The weighted brackets interpolate to 20,731. Bg `132450104002`: `{'NAME': 'Block Group 2; Census Tract 104; Richmond County; Georgia', 'B19001_001E': '93', 'B19025_001E': None, 'B19013_001E': '2499'}` with weight 1.0 | median 20,731 +/- 8,999. Withheld share 93/2,643 = 3.5% > 1%, so the mean is NULL | 20731 / 8999, mean NULL | MATCH |
| min mean (2nd lowest median): 706/0191 Hannan ES, by hand | 8 bgs, e.g. `132150014001` (381 hh, agg 8,767,900, median 15,394, w 1.0) and `132150112002` (254 hh, agg 8,049,200, w 0.994). Weighted hh 1,267.77. Brackets [309.9, 114.5, 170.8, 95.4, ...]. Cumulative 0.4695 to 0.5447 in the $20-25k bracket | median 20000 + (0.5-0.4695)/(0.5447-0.4695)·5000 = 22,029.12. Mean 35,982.29 | hh 1268, median 22029, mean 35982 | MATCH |
| min mean overall: 611/2060 Hartley ES | full recomputation | 32,545 | 32545 | MATCH |
| max mean: 660/0100 Summit Hill ES | full recomputation (median falls in the open bracket) | median top-coded 200001, margin NULL; mean 388,148 +/- 86,223 | same | MATCH |
| top-coded medians (6) | full recomputation: the median falls in bracket 16 | 200001, margin NULL | Tritt, Timber Ridge (Cobb); Summit Hill, Cambridge HS, Crabapple Crossing, Birmingham Falls (Fulton) | MATCH |
| max households: 761/4560 Midtown HS | full recomputation | 67,137 +/- 2,311 | 67137 / 2311 | MATCH |
| min households: 731 Taliaferro (3 zones, school_district) | district `04680`: `B19001_001E 588, _001M 101, B19013_001E 52500, _001M 12871, B19025_001E 38656400, _001M 7068736` | hh 588 +/- 101. Median 52,500 +/- 12,871. Mean 38,656,400/588 = 65,742. MOE sqrt(7068736² + 65742²·101²)/588 = 16,494 | 588/101/52500/12871/65742/16494 | MATCH |
| county row: 626/0206 high (Chattahoochee) | county `13053`: hh 1,866, B19013 61,042. The ACS row "Chattahoochee County School District": hh 911. The crosswalk high zone holds 9,565 people and 2,625 households in 13053, equal to the whole county in the `block_groups` dimension (9,565 / 2,625) | county figures: 1866/284/61042/5340/72316/16636 | same | MATCH |
| withheld median: 761/5066 Obama Academy ES | 5 bgs. Bgs with no published median hold 93.8% of the zone's households | 18,779 +/- 51,455, so withheld | median and MOE NULL; mean 77,223 +/- 39,134 kept (MOE < mean) | MATCH |

Whole areas: all 388 `school_district` rows equal their district's published hh, hh MOE, median, median MOE, round(aggregate/hh), and ratio-formula mean MOE, with 0 mismatches on each of the six columns. These are 132 districts. The Fort Benning check holds: Chattahoochee county minus district = 1,866 − 911 = 955, and Muscogee county minus district = 81,415 − 79,543 = 1,872. 955 + 1,872 = 2,827, exactly the "Remainder of Georgia" households. So the ACS district does exclude Fort Benning, as the transform states.

Whole-district classification, outside check: the ratio of block-group roll-up households to the district's published ACS households is 0.940-1.064 for every `school_district` zone and at most 0.781 for every `block_groups` zone. No zone is missed and none is misclassified. Running the transform's own `district_universe` read-only, the smallest share over sole-zone grades is Dalton, 0.99387. That confirms the docstring's "Dalton, 0.61%", and no sole zone falls under 99%.

- **4c sentinel year**: N/A. The only year literal is `VINTAGE`; `year` comes from the crosswalk, 2027.
- **4d aggregate reconciliation**: the block-group roll-up against the published district figures for 389 zones. Bias is +0.45% and the median absolute gap 1.03%. The worst median gap is Chickamauga City, −12.6% (1,209 households). The worst household gap is Bremen City, +6.4% (2,600 vs 2,444). Both serve the published figure, so the gap shows the method's noise only.
- **4e dedup**: N/A. One row per key is guaranteed by the collision guard.
- **4f suppression**: the bronze sentinel counts I tallied match the manifest's `masked_values`:
  - B19013_001E: −666666666 on 667 block groups
  - B19013_001M: −222222222 on 667, −333333333 on 90 (757 in total)
  - B19025: −666666666 / −222222222 on 22, plus JSON null on 16

  The Wilkinson Gardens trace above shows a withheld aggregate turning the mean into NULL.

## Validation Cross-Read

- **Validation summary.** `_validation.json`: passed, 20/0/0. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` all pass; the foreign keys resolve 175 districts and 1,907 schools.
- **schema_hash**: `ead1d3d8f3fc692e7d3e78566cfd5eaf42399f9e0a6e6af3807fbb18e7f7569b`.
- **5b masking audit.** The ACS sentinel masks are recorded in `masked_values` with counts I confirmed. The topic's own withholding is listed in the manifest notes: `withheld_uncertain` (1 median), `income_coverage` (15 means NULL from withheld aggregates, 6 top-coded, 12 open-bracket NULL margins) and the floor (0 below 50). Each is covered by a `null_meaning`. Guards `served_estimates_exceed_margins`, `income_null_below_floor` and `margins_follow_estimates` keep them enforceable. PASS.
- **5c invariant coverage.** The quality checks cover:
  - published-median range and top code (`median_in_published_range`);
  - identical figures across a whole district (`published_figures_whole`);
  - the floor;
  - margin > estimate;
  - co-nullness of margins;
  - non-negative values.

  No obvious invariant is missing. PASS.
- **5d v1 parity**: `grep -c school_zone_income docs/rebuild/v1-baseline.yaml` → 0, so N/A (no v1 baseline).

Prose claims checked against data:

| claim (where) | data | verdict |
|---|---|---|
| bg interpolation "within about 3% ... for half" (limitations, median description) | 2.98% over 6,534 bgs, recomputed | OK |
| whole-district "within about 1% ... for half of them and 3.4% for nine in ten" (limitations) | per zone (388): median 1.03%, p90 **4.08%**. Per district (132): 0.93%, p90 3.36% | **Fix 1** |
| "8 medians' margins exceed half the median, 3 means' half the mean" | 8 and 3 | OK |
| "mostly where the zone's block groups are ones the Census itself publishes no median for" | share of households in no-median bgs, for the 8 medians: 9%, 13%, 41%, 60%, 0%, 16%, 0%, 0%. For the 3 means: 94%, 2%, 45% | **Fix 2** |
| "one median, Atlanta's Obama Academy" | 761/5066, Barack and Michelle Obama Academy, 18,779 +/- 51,455 (docstring); 93.8% of households in no-median bgs | OK |
| "388 zones", "typical median gap 1%" (doc) | 388; 1.03% | OK |
| "widens about 1% of margins" (median_moe description) | 1.24% of block-group zones with a margin use the addition form | OK |
| "about 1.06 times the published margin" | manifest `bg_median_moe_check.median_ratio` 1.06. The function is identical to the one my zone recomputation matched exactly | OK |
| "every 2027 zone" is over the 50-household floor | min households 588 | OK |
| school_code non-additive "two to four times" | up to 4 schools hold the same block group at one level (district 736: 18 bgs) | OK |
| "Chattahoochee's high zone, which adds Fort Benning" (usage, estimate_source) | see the county trace | OK |
| mean "at least 99% of the zone's households wherever a mean is shown" | true by construction (withheld share ≤ 0.01) | OK |
| median_moe null_meaning: open-bracket NULLs are "block-group medians only" | 19 NULL margins: 1 withheld, 6 top-coded, 12 open-bracket with medians 186,068-198,186, all `block_groups` | OK |

## Cross-Era Consistency

- Single era (ACS 2020-2024) and a single gold year (2027). There are no overlap years and no year-over-year step to check.
- 3c null sweep:
  - `num_households` and its MOE: 0% NULL
  - median: 0.05% NULL (1 withheld)
  - median MOE: 0.98%
  - mean and mean MOE: 0.77%

  No column is near 100% NULL.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | `_acs.require_columns` on NAME, geography and all 39 variables per file |
| era routing | N/A | one vintage |
| filter logic | PASS | none. The anti-join hard-fails on missing districts and on crosswalk bgs missing from bronze |
| normalization completeness | PASS | brackets add to households in every row of all three files (asserted; re-verified independently) |
| `strict=False` casts | PASS | none (strict Float64) |
| dedup keys / tie-break | PASS | collision guard. Dedup is a no-op |
| year extraction | PASS | crosswalk year (single, asserted) |
| whole-area classification | PASS | the outside household-ratio check separates the classes cleanly (≤0.78 vs ≥0.94) |
| §4b masking (5b) | PASS | see Validation Cross-Read |

## Required Fixes

### Fix 1: Whole-district interpolation-accuracy figure counts districts, not zones
- **Severity**: LOW
- **Issue**: `limitations` says the method, "applied to the whole-district zones, [lands] within about 1% of the district's for half of them and 3.4% for nine in ten". Over the 388 whole-district zones the 90th percentile is 4.1%; 3.4% is the 90th percentile over the 132 distinct districts.
- **Evidence**: my recomputation printed `district388 ... median|.| 0.0103 p90 0.0408` and `per-district (132): median 0.0093 p90 0.0336`. The manifest's `whole_area_check` reports the per-zone median 0.0103 but no p90.
- **Location**: `LIMITATIONS` in transform.py
- **Suggested fix**: say "applied to the whole districts (132), within about 1% of the published median for half of them and 3.4% for nine in ten". Or keep "zones" and use 4.1%. Optionally add the p90 to `whole_area_check` so the number is traceable.

### Fix 2: "mostly where the zone's block groups are ones the Census itself publishes no median for" is not borne out
- **Severity**: LOW
- **Issue**: the served `limitations` attributes the very uncertain figures to block groups without a published median. That holds for the withheld Obama Academy median (93.8% of its households) but not for most of the zones the sentence counts. Data Talk could relay the wrong reason for a specific zone.
- **Evidence**: share of zone households in block groups whose B19013 is the −666666666 sentinel:
  - the 8 medians with margin > half the median: Union ES (611/0705) 9%, Campbell ES (660/2070) 13%, Peyton Forest (761/3065) 41%, Fox ES (706/0102) 60%, Joseph Martin (689/0189) 0%, Cleveland Ave (761/4056) 16%, Gracewood (721/4054) 0%, Joseph Humphries (761/5562) 0%
  - the 3 means: Obama 94%, Beecher Hills 2%, Stilson 45%

  Only 2 of the 10 distinct zones are majority no-median. The baseline over all zones averages 6%, so these zones are over-represented but not "mostly" made of such block groups.
- **Location**: `LIMITATIONS` in transform.py
- **Suggested fix**: reword to something like "often small zones whose block-group samples are thin (some include block groups the Census publishes no median for)". Or drop the causal clause and keep "read every figure with its margin". Re-run the transform so the contract is re-emitted.

## Notes

- **schema_hash** `ead1d3d8f3fc692e7d3e78566cfd5eaf42399f9e0a6e6af3807fbb18e7f7569b`. Contract `version` 1.0.0. Neither fix touches the schema, so no version bump.
- **Validation**: 20 pass, 0 fail, 0 warning. Gold has 1,945 rows: 388 school_district, 1 county, 1,556 block_groups.
- **Recomputation scripts** are in the session scratchpad (`load.py`, `rollup.py`), not the repo. To repeat the classification check I called `transform.district_universe` read-only to read the reference layers. I did not run the transform and edited nothing except this report.
- **Margin sizes**: the median relative margin is 13.5% for block-group zones and 11.9% for whole-district zones. Whole-district medians can carry large published margins (Chattahoochee district 56,211 +/- 19,382), and they are rightly subject to the same margin > estimate rule; none trips it.
- **Mixed sources**: the high zone of Chattahoochee is a county figure while its elementary and middle zones are district figures (911 vs 1,866 households). This is correct, and `usage` and `estimate_source` document it.
- **Approval status**: `topic-status.yaml` has `approved: false` for this topic, so it is not served yet.
- **Wiki flag**: approving it adds a served surface (zone income) that changes what the product claims. Flag the org-wiki positioning note on approval.

## Fixes applied (2026-10-04, after review)

The limitations text is now built from each run's own figures (`limitations(facts)`, `contract_facts`), so it cannot go stale on a refresh. It now reads "within 1.0% of the published median for half of them and 4.1% for nine in ten" (zones, from the manifest's new `median_p90_abs_relative_error`). The unsupported "mostly where the zone's block groups are ones the Census publishes no median for" clause is dropped. Gold values are unchanged (byte-identical to the reviewed build); validation 20/20.
