# Data Review: food_access

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

The gold is an exact copy of ERS's bronze. An independent read of the zip (not through `_sram.py`) matches every one of the 39,074 tract rows (count, population and share), all 2,226 county rows and all 14 state rows, with 0 mismatches. Every recode is semantically right. No v1 baseline exists for the health domain (N/A). There are no Required Fixes. One LOW judgment call remains: the served prose names "the Fort Moore army post", which the Army renamed Fort Benning in March 2025, three months before the June 2025 store list; two other health contracts use the same name.

## Manifest Verification

Preconditions: transform mtime 2026-10-28T12:56:03Z ≤ manifest `generated_at` 12:56:23Z ≤ `_validation.json` timestamp 12:58:10Z (FRESH; `_sram.py` mtime 12:36:42Z, also older). `_validation.json` `passed: true` (24 pass, 0 fail, 0 warning). `read_loss`: 0 events. `masked_values` / `reclassified`: absent (zero events). `scripts/check_bronze_freshness.py health usda food_access`: "PASS: all 2 bronze file checksums match; no unanalyzed files".

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| `county_fips` | 159 | 159 | 0 | PASS |
| `distance_method` | 2 | 2 | 0 | PASS |
| `distance_threshold` | 7 | 7 | 0 | PASS |

**`distance_method`** (member prefix → gold), checked against the variable lookups' long names:

| Bronze | Gold | Correct? |
|--------|------|----------|
| `SD_SRAM_` (lookup lead "Straight-line Distance, SNAP-authorized Retailer Access Map, …"; descriptions end "calculated using straight-line (Euclidean-based) distance") | `straight_line` | Yes |
| `DD_SRAM_` (lead "Driving Distance, SNAP-authorized Retailer Access Map, …"; "calculated using driving (network-based) distance") | `driving` | Yes |

**`distance_threshold`** (source column → gold). Each lookup description is quoted from the SD lookup; the DD lookup is identical except for its method:

| Bronze | Lookup description | Gold | Correct? |
|--------|--------------------|------|----------|
| `LAPOP1_10` | "Population count beyond 1 mile for urban areas or 10 miles for rural areas from SNAP-authorized foodstore" | `1_mile_urban_10_miles_rural` | Yes |
| `LAPOP05_10` | "…beyond 1/2 mile for urban areas or 10 miles for rural areas…" | `half_mile_urban_10_miles_rural` | Yes |
| `LAPOP1_20` | "…beyond 1 mile for urban areas or 20 miles for rural areas…" | `1_mile_urban_20_miles_rural` | Yes |
| `lapophalf` | "Population count beyond 1/2 mile from SNAP-authorized foodstore" | `all_tracts_half_mile` | Yes |
| `lapop1` | "…beyond 1 mile…" | `all_tracts_1_mile` | Yes |
| `lapop10` | "…beyond 10 miles…" | `all_tracts_10_miles` | Yes |
| `lapop20` | "…beyond 20 miles…" | `all_tracts_20_miles` | Yes |

I also re-checked the urban/rural reading on raw bronze, independently of the transform. On every one of the 2,791 tracts and both methods, `LAPOP1_10 = lapop1` if `Urban = 1`, else `lapop10`; `LAPOP05_10` = `lapophalf` / `lapop10`; and `LAPOP1_20` = `lapop1` / `lapop20`. That gave "SD urban-rule violations 0 | urban tracts 1893" and "DD urban-rule violations 0". So the three combined names describe ERS's rule exactly. The vocabulary and enum order are the same as `food_access_2019`'s.

**`county_fips`** (ERS `County20` name → GEOID prefix): all 159 entries checked by script against the counties dimension. `(county_name + " County") == County20` for the prefix FIPS gave "county name mismatches 0 counties 159". Spot quotes from `map_used`: "Chattahoochee County" → 13053, "Gwinnett County" → 13135, "Webster County" → 13307, "Fulton County" → 13121. All correct. The tracts dimension's `county_fips` equals the GEOID prefix on every SRAM tract ("county differs 0").

2c: `gold_values_produced` equals the contract enum for `distance_method` (2) and `distance_threshold` (7). `county_fips` is an FK; the validator's FK check resolves all 159. 2d: `unmapped_count` is 0 everywhere.

2e Asian/PI conflation: N/A. The script printed "SKIP: no demographic column". Race subgroup counts are not served; they are read only for the rounding evidence. 2f mutual exclusivity: N/A, no `demographic` column.

**Row-count reconciliation**

| Stage | Rows | Evidence |
|-------|-----:|----------|
| Bronze (SD + DD members, national) | 168,238 | 2 × 84,119 (`row_counts.total_bronze`); the General member supplies denominators and is not counted as bronze rows |
| Filtered `state_not_georgia` | 162,656 | 2 × (84,119 − 2,791) = 2 × 81,328 (`filtered_explicit_by_reason`) |
| Georgia tract × method rows | 5,582 | 2 × 2,791 (`row_build.georgia_tract_method_rows`) |
| Gold tract rows | 39,074 | 5,582 × 7 thresholds; `tracts.parquet` 39,074 |
| Gold county rows | 2,226 | 159 × 2 × 7; `counties.parquet` 2,226 |
| Gold state rows | 14 | 2 × 7; `states.parquet` 14 |
| Gold total | 41,314 | parquet sum 14 + 2,226 + 39,074 = 41,314 = manifest `total_gold` |

The manifest's `filtered` (126,924) is just bronze minus gold. The unpivot (× 7) and the derived county and state rows make it smaller than `filtered_explicit` (162,656). This is expected, not a loss. One release, so all expected years are present (2025).

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| `CensusTract20` (zero-padded) | `tract_geoid` | MAPPED |
| GEOID prefix (checked against `County20` and both dimensions) | `county_fips` (county rows) | MAPPED (derived) |
| SD vs DD member | `distance_method` | MAPPED |
| threshold in field name | `distance_threshold` | MAPPED |
| `{SD,DD}_SRAM_LAPOP1_10`, `LAPOP05_10`, `LAPOP1_20`, `lapop{half,1,10,20}` | `num_population_low_access` | MAPPED |
| `POP2020` (General) | `num_population` | MAPPED |
| (derived) | `pct_population_low_access` | MAPPED (count / `POP2020`) |
| `State`, `County20`, `County24` | — | CORRECTLY EXCLUDED (dimension attributes) |
| `*share` | — | CORRECTLY EXCLUDED (recomputable; checked within 0.005 by the transform) |
| `la{kids,seniors,white,…,veteran}{d}` and the `Tract*` subgroup totals | — | CORRECTLY EXCLUDED (Shane's decision; race counts used only for rounding evidence) |
| `lahunv*`, `lasnap*`, `OHU2020`, `TractHUNV`, `TractSNAP` | — | CORRECTLY EXCLUDED (housing units, a different unit) |
| `LILATracts_*`, `LA*`, `LATracts*`, `HUNVFlag`, `LowIncomeTracts` | — | CORRECTLY EXCLUDED (tract flags; family 2 is the sibling topic) |
| `LALOWI*`, `lalowi*`, `TractLOWI` | — | CORRECTLY EXCLUDED (suspect TractLOWI; the bronze doc's decision) |
| `Urban`, `PovertyRate`, `MedianFamilyIncome`, `GroupQuartersFlag`, `NUMGQTRS`, `PCTGQTRS`, `TractTribalArea` | — | CORRECTLY EXCLUDED (context; `Urban` and group quarters read for checks only) |

Every gold column traces to bronze; nothing is fabricated. Missing-column guards: `detect_era_by_columns` against `REQUIRED_COLUMNS`, the helper's pinned column counts (27/135/135), and the lookup long-name pins.

**Contract prose fidelity** (checked against `bronze-data-structure.md`, the SRAM Read Me and the reference guide). No contradictions found:

- Store list as of June 2025: guide, "authorized to accept SNAP benefits as of June 2025".
- Released July 2026: Read Me, "Initial release: July 2026".
- ERS suppresses nothing: bronze doc, "No small-cell suppression".
- Urban means the population-weighted centroid lies in an area of ≥5,000 people or 2,000 housing units: guide, "urban areas are areas with at least 5,000 people or 2,000 housing units".
- LandScan placement: guide, "LandScan USA 2020 population density patterns".
- The five water tracts and seven special-use tracts match the bronze doc.
- Georgia figures match the bronze doc's statewide table: 12.85% → 12.8%, 28.18% → 28.2%, 1,182 and 21,827 beyond 10 miles. Forsyth 37.0% and Fayette 35.5% match its county list.
- 255,178 group-quarters residents and 15 flagged tracts: independent `NUMGQTRS` sum 255,178; `GroupQuartersFlag == "1"` on 15 tracts.
- Chattahoochee 23%: 2,198 / 9,565 = 22.98%.
- "one Gwinnett tract … 3 fewer people beyond half a mile by road": independent check finds exactly 13135050570, `LAPOP05_10` and `lapophalf`, 4,038 straight-line vs 4,035 driving.
- The rounding evidence (1,176 SD and 1,212 DD half-mile tracts differ, max 2) reproduces exactly.

`_truncate_at_sentence(limitations, 500)` returns 460 characters ending "…or with USDA's low-income and low-access (LILA) tract designation. County and state rows are our sums of ERS's tract counts." The non-comparability with `food_access_2019` and with LILA is inside the cut, as required. The wording is "low access to any SNAP-authorized store"; "food desert" appears only as "Not a 'food desert' measure".

## Value-Level Spot Checks

I compared all 39,074 tract rows to an independent read of the zip: `read_bronze_file(zip_member=…, infer_schema_length=0, encoding="utf8-lossy")`, filtered to `State == "Georgia"`, giving 2,791 rows in each member. Results: "tract count/pop mismatches: 0", "tract key metric mismatches: 0" (tolerance 1e-12), "zero-pop key metric nonnull: 0". County rows recomputed as sums of bronze tracts by GEOID prefix: "county rows 2226 joined 2226 mismatch 0", "county key metric mismatches 0". All 14 state rows equal the bronze sums, for example straight_line `1_mile_urban_10_miles_rural` 1,376,441 / 10,711,908 and driving `all_tracts_half_mile` 8,157,044 / 10,711,908. `POP2020` equals the tracts dimension's `population_2020` on all 2,791 tracts ("pop differs 0").

Extreme rows first (from the manifest metric stats and `ranges_by_level_method_threshold`):

| Trace | Bronze (quoted) | Expected | Gold | Verdict |
|-------|-----------------|----------|------|---------|
| Global max `num_population` and `num_population_low_access`: state, driving, `all_tracts_half_mile` | Sum of `DD_SRAM_lapophalf` over 2,791 GA tracts = 8,157,044; sum of `POP2020` = 10,711,908 | 8,157,044 / 10,711,908 = 0.761 | 8,157,044 / 10,711,908 (max_val 8157044, 10711908) | MATCH |
| Max `pct_population_low_access` = 1.0 (403 tract rows, 114 tracts), largest: 13057090807 Cherokee | General: `13057090807,Georgia,Cherokee County,Cherokee County,1,7593,…`; DD: `…,0,0,0,0,0,1,1,1,1,1,0,0,0,7593,7593,7593,…` (`LAPOP1_10`, `LAPOP05_10`, `LAPOP1_20`); SD `LAPOP1_10` = 7583, `lapop1share` 99.87 | driving 7593/7593 = 1.0; straight_line 7583/7593 | driving `1_mile_urban_10_miles_rural` 7593, 7593, 1.0; straight_line 7583, 7593, 0.99868 | MATCH (urban tract, rule = 1 mile) |
| Max at `all_tracts_10_miles` driving: 13007960200 Baker (rural) | General `13007960200,Georgia,Baker County,Baker County,0,940,…`; DD `…,467,467,0,…` (`LAPOP1_10`, `LAPOP05_10`, `LAPOP1_20`), `lapop10` 467 / share 49.68; SD `LAPOP1_10` 158, `lapophalf` 940 / share 100 | rural: 1_10 = `lapop10`; 467/940 = 0.4968 | driving `all_tracts_10_miles` 467/940 = 0.49681; straight_line half and 1 mile 940/940 = 1.0; straight_line 1_10 158 | MATCH |
| Max at `all_tracts_20_miles` driving: 13039010602 Camden (rural) | `POP2020` 1214; SD (1_10, 05_10, 1_20, half, 1, 10, 20) = ('0','0','0','1214','1214','0','0'); DD = ('191','191','191','1214','1214','191','191') | 191/1214 = 0.1573 | driving `all_tracts_20_miles` 191, 1214, 0.15733; straight_line `all_tracts_20_miles` 0 | MATCH (beyond 20 mi by road, 0 straight-line: a place with no road link) |
| Largest tract (`POP2020` max 12,356): 13073030403 Columbia (urban) | SD = ('7499','10744','7499','10744','7499','0','0'); DD = ('10178','11961','10178','11961','10178','0','0') | 1_10 = `lapop1` | straight_line 1_10 7499/12356 = 0.60691; driving half 11961/12356 = 0.96803 | MATCH |
| Max county share: Chattahoochee 13053, driving `all_tracts_half_mile` | Sum of the county's tracts | 9,425 / 9,565 | 9425, 9565, 0.98536; driving 1_10 6518 (0.68144); straight_line 1_10 5365 (0.56090) | MATCH (= documented 68.1% / 56.1%) |
| Min county share at `all_tracts_half_mile`: Dougherty 13095, straight_line | Sum of the county's tracts | 31,841 / 85,790 | 0.37115 | MATCH (= manifest county min 0.3712) |
| Global min `num_population` 0 and key metric NULL: 13121980000 Fulton special-use | General `13121980000,Georgia,Fulton County,Fulton County,1,0,0,,0,,…`; SD `…,0,0,0,0,0,,,,,,0,0,0,0,0,0,0,0,0,0,,0,,…` (counts 0, shares blank) | counts 0, pop 0, share NULL (0/0) | 14 rows: 0, 0, NULL | MATCH |

Ordinary trace (single era): 13117130304 Forsyth, urban.

- Bronze General: `13117130304,Georgia,Forsyth County,Forsyth County,1,6811,…`.
- SD: `…,0,0,0,0,0,1,1,1,1,1,0,0,0,3187,5774,3187,…`, with `lapophalf` 5774 (share 84.77) and `lapop1` 3187 (share 46.79).
- DD: (1_10, 05_10, 1_20, half, 1, 10, 20) = (5006, 6622, 5006, 6622, 5006, 0, 0), `lapop1share` 73.5.
- Gold: straight_line 1_10 3187/6811 = 0.46792 (ERS 46.79); half 5774/6811 = 0.84775; driving 1_10 5006/6811 = 0.73499 (ERS 73.5); half 6622/6811 = 0.97225; 10 and 20 miles 0. All 14 rows MATCH.

The contract's examples are real rows: Forsyth county, straight_line, main threshold, 92896 / 251283 = 0.36969.

- **4c Sentinel year-attribution:** N/A. `year` is the constant `_sram.YEAR = 2025` (the store list, per the guide's "as of June 2025"); no year is parsed from a string.
- **4d Aggregate rows:** derived by summing. As above, county and state rows equal the bronze tract sums for both counts on every method × threshold, and the share is summed count / summed population. There is no `.mean()` in `transform.py` or `_sram.py` (grep). PASS.
- **4e Dedup tie-break:** N/A (one era, no overlap years; `grain_uniqueness` passes).
- **4f Suppression:** ERS suppresses nothing. The only blanks are the shares on the 7 zero-population tracts. Traced above: those become key metric NULL with counts 0.

## Validation Cross-Read

- `_validation.json`: passed, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` pass ("All 3 parquet file(s) match the contract"), `contract_quality_sql` pass ("All 18 contract quality checks pass"), `grain_uniqueness` pass, `foreign_keys` pass ("county_fips -> counties: all 159 keys resolve", "tract_geoid -> tracts: all 2791 keys resolve"), geography nulling pass at all three levels, `null_rate_spikes` pass.
- `schema_hash`: `f9a57b0379da8bc97eaafd586d54d0314cad9251306e3db1c0fa57a60bb1a936`.
- §4b masking audit: no `_null_*` helper in `transform.py` or `_sram.py` (grep), and no `masked_values` section. None is needed. The transform hard-fails unless every count is a whole number in [0, `POP2020`] (`tract_count_checks`, all 0). `low_access_at_most_population` and the unit-interval range check keep that enforceable in the contract. PASS.
- §15b coverage: 12 authored checks cover every real invariant:
  - the key metric as numerator / denominator, NULL exactly on population 0;
  - threshold nesting per place × method;
  - the per-tract urban/rural rule;
  - one population per place;
  - tract → county and county → state sums for both counts;
  - the completeness grid (2,791 / 159 / 1 per pair, 14 pairs);
  - zero population only on the 98xxxx tracts;
  - the state population equal to the 2020 Census count;
  - counts never NULL;
  - year 2025.
  The one tempting omission, driving ≥ straight-line, is deliberately not authored because of the pinned Gwinnett exception (documented in the docstring, the manifest's `driving_below_straight_line` and the prose). PASS.
- v1 parity, verbatim output: "entry present: False / DIFFERS from v1 / v1: None / now: 86b3fefb2aeda51ca36615dab4896fbaf67f991c5f5181f44fed3896ba206822". This is N/A, no v1 baseline: the baseline predates the health domain.

## Cross-Era Consistency

One release (year 2025), so there are no overlap years or era boundaries, and the 3d year-over-year check is N/A. Cross-year NULL sweep: no column is ~100% NULL. `pct_population_low_access` is 98 / 41,314 NULL (0.24%): exactly 7 zero-population tracts × 2 methods × 7 thresholds, as `row_build.key_metric_null_rows` records. Every other column is 0% NULL.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `REQUIRED_COLUMNS` era signature plus the helper's pinned column counts and lookup long names; a missing column stops the run |
| Era routing | N/A | One release, one layout (`sram_2025`) |
| Filter logic logged and justified | PASS | Only `state_not_georgia` (162,656 = 2 × 81,328), recorded; the state name and the `13` prefix are checked to agree |
| Normalization map completeness | PASS | All 7 thresholds the Gold Schema Classification lists ("half_10, 1_10, 1_20, (half, 1, 10, 20)") are mapped; `replace_strict` would fail on an unknown column |
| `strict=False` casts | PASS | None; all casts are strict (`_sram.to_int`/`to_flag`, `cast(pl.Float64, strict=True)`); the one `strict=False` is a `zip()` |
| Dedup keys and tie-break | PASS | Documented no-op; the collision guard runs first; grain uniqueness passes |
| Year extraction | N/A | Constant 2025 from the helper |
| §4b masks (Step 5b) | PASS | None needed; bounds enforced in the transform and the contract |
| Encoding | PASS | `utf8-lossy` with a U+FFFD check on Georgia rows (Georgia rows are pure ASCII per the bronze doc); the independent read agrees row for row |

## NEEDS_JUDGMENT

### Judgment Call 1: "Fort Moore" is the post's former name
- **Severity if confirmed**: LOW
- **Suspicion**: The served prose names "the Fort Moore army post" twice: in `limitations` ("after Chattahoochee County (mostly the Fort Moore army post)") and in the key metric's description ("Chattahoochee County, mostly the Fort Moore army post"). The Army renamed the post Fort Benning on March 3, 2025, before the June 2025 store list this topic measures. A Data Talk user who asks about "Fort Benning" gets prose naming a post that no longer goes by that name. This is not a data error.
- **Evidence available**: army.mil, "Hegseth restores Fort Moore to Fort Benning in honor of WWI Soldier" (March 5, 2025): "Defense Secretary Pete Hegseth signed a memorandum March 3, 2025, directing Fort Moore, Georgia, to be renamed Fort Benning." CBS News (March 3, 2025) reports the same. The bronze doc itself says "Chattahoochee 56.1% (Fort Moore)", so this is not a contradiction with bronze. `contracts/health/physicians_by_specialty.odcs.yaml` and `contracts/health/chronic_conditions.odcs.yaml` use the same name (grep).
- **Why uncertain**: The platform names the post Fort Moore across several topics, so the fix is a platform naming decision. It is not a defect specific to this topic.
- **Location**: `transform.py` `LIMITATIONS`, the `COLUMNS` entry for `pct_population_low_access`, and the module docstring (§4b paragraph).
- **If confirmed, suggested fix**: Write "Fort Benning (named Fort Moore 2023–2025)" or "Fort Benning" in the prose, re-run the transform (prose is outside `schema_hash`, so no version bump), and make the same change in the other two contracts.

## Notes

- `schema_hash` `f9a57b0379da8bc97eaafd586d54d0314cad9251306e3db1c0fa57a60bb1a936`; contract `version` 1.0.0; validation 24/0/0; 18 contract quality checks pass.
- Shane's decisions were not re-litigated, and the data supports each one: the key metric and denominator `POP2020` (ERS's own shares equal count / `POP2020` × 100 within 0.005 on every tract); the two non-additive grain columns with no total; tract, county and state rows; the subgroups and LALOWI left out; year 2025 with `year_meaning`; the wording.
- Wording nit, not a finding: `limitations` says "60 counties have nobody low-access by that definition straight-line, 2 by road". The same text also says a tract 0 "can be less than one person rather than nobody". A county total of 0 is a sum of rounded zeros, so "show 0 people low-access" would be the more exact phrasing. Data Talk's `zeros:` line already tells the narrator a 0 may be a few.
- Platform wording, not this topic's: with `zero_is_real=False`, the REST schema's NULL-handling note (`router_factory`) reads "a published zero may be a suppressed cell, not a real value". Here the reason is rounding (ERS suppresses nothing), as in `food_access_2019`. A generic "may be a rounded or suppressed small count" would fit both.
- Plausibility of the 1.0 tract shares (403 rows, 114 tracts): these are tracts whose whole population ERS places beyond the distance, mostly at half a mile and 1 mile (for example Cherokee 13057090807, an urban tract where every resident is more than a mile from a SNAP store by road). Bronze publishes `lapophalfshare` 100 for these, so they are as published. The bronze also shows the excluded TractLOWI defect on that tract (`LALOWI` 8,448 > `POP2020` 7,593), which confirms the decision to leave LALOWI out.
- My scratch reads lived in `data/_scratch/review_food_access/` and were deleted after the review.
