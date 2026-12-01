# Data Review: low_income_low_access_tracts

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold is accurate. An independent re-read of the bronze zip reproduces all 23,608 gold rows exactly: 22,328 tract rows, 1,272 county rows and 8 state rows, for both counts and the share. That read decodes the CSVs as Latin-1 itself and does not import `_sram`. Every categorical mapping is semantically right against ERS's variable lookups and reference guide. The owner's spec is met:
- The share is sum(POP2020 where flag = 1) / sum(POP2020).
- The grain is `lila_definition` x `distance_method`, both with no total and both `non_additive`.
- `year` is 2025, with `year_meaning`.
- No `TractLOWI`-based count is in gold.
- Data Talk's 500-character cut of `limitations` (476 characters kept) says four things: the map measures distance to any SNAP store, it is not the supermarket-based food desert, it is not comparable with `food_access_2019` or older LILA maps, and a flagged tract counts its whole population.

v1 parity: N/A (no v1 baseline for the health domain). No Required Fixes. Three judgment items:
- Data Talk's significance tests would treat tract-clumped residents as independent trials, so its ranges would be roughly 65-70x too narrow.
- Data Explorer defaults to `driving` while MCP and Data Talk default to `straight_line`.
- The served prose calls straight-line "USDA's main measure", which ERS's guide does not say.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| lila_definition | 4 | 4 | 0 | PASS |
| distance_method | 2 | 2 | 0 | PASS |
| county_fips | 159 | 159 | 0 | PASS |

**lila_definition** (bronze = ERS LILA flag column, prefix stripped). The lookup LongNames and the reference guide's summary table were checked:

| Bronze | Gold | Correct? |
|--------|------|----------|
| `LILATracts_1And10` ("Low income and low access tract measured at 1 mile for urban areas and 10 miles for rural areas") | `1_mile_urban_10_miles_rural` | Yes |
| `LILATracts_halfAnd10` ("... 1/2 mile for urban areas and 10 miles for rural areas") | `half_mile_urban_10_miles_rural` | Yes |
| `LILATracts_1And20` ("... 1 mile for urban areas and 20 miles for rural areas") | `1_mile_urban_20_miles_rural` | Yes |
| `LILATracts_Vehicle` ("Low income and low access tract using vehicle access or low income and low access tract measured at 20 miles") | `no_vehicle_half_mile_or_20_miles` | Yes. The guide's summary row reads ">0.5 mile + no vehicle (regardless of urban status)" and ">20 miles (regardless of rural status)", "≥100 households no vehicle or ≥500 people/33 percent", so the contract's "urban or rural" is right. |

**distance_method** (bronze = the member's column prefix):

| Bronze | Gold | Correct? |
|--------|------|----------|
| `SD_SRAM_` (lookup lead "Straight-line Distance, ...", "calculated using straight-line (Euclidean-based) distance") | `straight_line` | Yes |
| `DD_SRAM_` (lookup lead "Driving Distance, ...", "calculated using driving (network-based) distance") | `driving` | Yes |

**county_fips** (ERS `County20` name -> FIPS from the GEOID prefix): I compared all 159 entries independently against `data/gold/_dimensions/counties.parquet` (`county_name + " County"`). Mismatches: `[]`. All 159 FIPS values are unique.

- **2a Completeness:** the structure doc lists four SD and four DD `LILATracts_*` flags, two members and 159 county names. All are in `bronze_values_seen`. PASS.
- **2c Contract cross-check:** `gold_values_produced` equals the contract enum for `lila_definition` (4) and `distance_method` (2). PASS.
- **2d Unmapped:** 0 everywhere. PASS.
- **2e Asian/PI conflation:** N/A. There is no `demographic` column; subgroups stay in bronze.
- **2f Mutual exclusivity:** N/A (no demographic column).

**Row-count reconciliation**

| Stage | Rows | Notes |
|-------|-----:|-------|
| Bronze (SD + DD national rows) | 168,238 | 2 x 84,119. The General file is a denominator source and is not counted as bronze (`record_bronze=False`). |
| Filtered `state_not_georgia` | 162,656 | 2 x 81,328 (84,119 - 2,791) |
| Georgia tract x method | 5,582 | 2 x 2,791 |
| Tract rows (x 4 definitions) | 22,328 | |
| County rows | 1,272 | 159 x 8 |
| State rows | 8 | 1 x 8 |
| Gold | 23,608 | = manifest `total_gold` = parquet row count (my read: 23,608) |

The manifest's implicit `filtered` (144,630 = bronze - gold) differs from `filtered_explicit` (162,656) only because the reshape and aggregation expand Georgia rows (`tract_aggregation` note). This is consistent and not a loss. `read_loss`: no events, and every member's read loss is blocking in `_sram.read_member`.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| CensusTract20 (zero-padded) | tract_geoid | MAPPED |
| (GEOID prefix; County20 checked against the counties dim) | county_fips | MAPPED (county rows) |
| (SD vs DD member) | distance_method | MAPPED |
| {SD,DD}_SRAM_LILATracts_1And10 / halfAnd10 / 1And20 / Vehicle | lila_definition + num_population_in_lila_tracts (POP2020 x flag) | MAPPED |
| POP2020 (General file) | num_population | MAPPED |
| (derived) | pct_population_in_lila_tracts | MAPPED (our calculation) |
| LowIncomeTracts, LA1and10, LAhalfand10, LA1and20, LATractsVehicle_20, HUNVFlag, LATracts20, lapop20, lapop20share | not in gold | CORRECTLY EXCLUDED. Read only to verify the LILA flags (`lila_flag_evidence`); the structure doc classifies them not_in_gold / input. |
| TractLOWI, {SD,DD}_SRAM_LALOWI*, lalowi* | not in gold | CORRECTLY EXCLUDED. Never selected: `read_general` types only Urban, POP2020, OHU2020, LowIncomeTracts, GroupQuartersFlag and NUMGQTRS, and the distance read keeps only `FLAG_COLUMNS` + lapop20/lapop20share. This is the owner decision. |
| State, County20, County24 | not in gold | CORRECTLY EXCLUDED (identity checks only) |
| All other access counts, subgroups, shares, housing-unit fields | not in gold | CORRECTLY EXCLUDED (family 1 is `food_access`; the rest is context) |

No gold column lacks a bronze source.

**Contract prose fidelity.** I checked against the structure doc, the variable lookups, `SRAM Read Me.txt` and the reference guide, and found no contradictions:
- year 2025 = the June 2025 STARS store list, 2020 Census population, ACS 2020-24 income test, released July 2026: all confirmed;
- "ERS suppresses nothing": confirmed (structure doc: "No small-cell suppression");
- the 0-1 scale;
- the seven `98xxxx` zero-population tracts and the five water `99xxxx` tracts absent from the file;
- low-income tract rule (guide: poverty ≥20%, or MFI ≤80% of the state or metro MFI) and 1,245 low-income tracts (structure doc: "LowIncomeTracts | 1: 1,245");
- the ≥500 people / ≥33% rule;
- LandScan USA 2020;
- urban = population-weighted centroid in an urban area of ≥5,000 people / 2,000 housing units;
- the "not served" claims.

One claim is unsupported, though not contradicted: straight-line as "USDA's main measure" (Judgment Call 3).

## Value-Level Spot Checks

All bronze values below were read from the zip members by my own Latin-1 read (independent of `_sram`).

**Full independent recomputation (supersedes sampling):**
- Tract rows: 22,328 joined 1:1, 0 count mismatches, 0 share mismatches, 56 NULL shares (= 7 zero-population tracts x 8).
- County rows: 1,272 joined, 0 mismatches on numerator, denominator or share (tolerance 1e-12).
- State rows: all 8 match.

| Method | Definition | Flagged tracts | Numerator | Share |
|--------|------------|---------------:|----------:|------:|
| straight_line | 1_mile_urban_10_miles_rural | 138 | 612,409 | 0.057171 |
| straight_line | half_mile_urban_10_miles_rural | 511 | 2,110,845 | 0.197056 |
| straight_line | 1_mile_urban_20_miles_rural | 138 | 612,409 | 0.057171 |
| straight_line | no_vehicle_half_mile_or_20_miles | 139 | 597,612 | 0.055790 |
| driving | 1_mile_urban_10_miles_rural | 379 | 1,606,439 | 0.149968 |
| driving | half_mile_urban_10_miles_rural | 693 | **2,727,243** (global max of the numerator) | 0.254599 |
| driving | 1_mile_urban_20_miles_rural | 376 | 1,596,752 | 0.149063 |
| driving | no_vehicle_half_mile_or_20_miles | 257 | 1,082,527 | 0.101058 |

The denominator is 10,711,908 on all eight rows, equal to the bronze POP2020 sum and to the tracts dimension (0 tract population differences; dimension-only tracts are exactly the five `99xxxx`). The contract's quoted state figures and flagged-tract counts all match the table above, as do the 1,245 low-income tracts and the 99/87 zero counties (manifest `documented_figures`).

**Extreme rows:**
- **Global max `num_population` tract.** 13073030403 (Columbia): GEN `Urban='1' POP2020='12356' LowIncomeTracts='0'`; SD and DD `LA1and10='1'`, all four `LILATracts_*='0'`. Expected: not low-income, so not LILA despite low access; numerator 0, share 0. Gold: all 8 rows `0 / 12356 / 0.0`. MATCH. This also shows the income test is applied.
- **Global min (0 / 0, NULL share).** 13121980000 (Fulton): GEN `POP2020='0' LowIncomeTracts='0'`; SD and DD LILA flags `'0'`, `LA1and10=None` (blank). Expected: counts 0, share NULL. Gold: 8 rows `0 / 0 / None`. MATCH.
- **Key metric max = 1.0, county level (vehicle).**
  - Quitman 13239 has one tract, 13239960300: GEN `Urban='0' POP2020='2235' LowIncomeTracts='1'`; SD and DD `LILATracts_Vehicle='1' HUNVFlag='1' LATracts20='0'`, other LILA `'0'`. Gold tract and county veh rows `2235 / 2235 / 1.0` for both methods; other definitions 0. MATCH.
  - Stewart 13259 (13259950100 pop 1,846; 13259950400 pop 3,468; both LowIncomeTracts='1'). SD Vehicle flags `'0'` and `'1'`; DD `'1'` and `'1'` (SD HUNVFlag='0' on 950100, DD '1'). Gold county driving veh `5314 / 5314 / 1.0`, straight_line veh `3468 / 5314 / 0.6526`. MATCH.
- **Highest county at the main definition, straight-line.** Chattahoochee 13053. Bronze (tract, POP2020, LowIncome, SD 1/10, DD 1/10): `020100 2578 1 0 0`, `020201 2183 0 0 0`, `020203 2076 1 1 1`, `020205 2493 1 1 1`, `020206 235 0 0 0`. Expected 4,569 / 9,565 = 0.47768 for both methods. Gold: `4569 / 9565 / 0.477679` for both. MATCH.
- **Highest county by driving.** Ben Hill 13017: SD-flagged tracts 960300 (4,037) and 960502 (4,076) give 8,113; DD adds 960400 (3,656), giving 11,769, of 17,194. Gold: straight_line `8113 / 17194 / 0.471851`, driving `11769 / 17194 / 0.684483`. MATCH.

**Ordinary trace (urban).** 13121007703 (Fulton): GEN `Urban='1' POP2020='3869' LowIncomeTracts='1'`. SD: `1And10='1' halfAnd10='1' 1And20='1' Vehicle='0' HUNVFlag='0'`. DD: all four `'1'`, `HUNVFlag='1'`. Gold: straight_line veh `0 / 3869 / 0.0`; every other row `3869 / 3869 / 1.0`. MATCH. It also appears in contract example query 3, which returns 6 Fulton tracts. All 3 example queries run and return rows (1, 159, 6).

**LILA flag identity, independent.** For both methods, each LILA flag equals `LowIncomeTracts AND` its LA flag (0 violations x 4 definitions), and `LATractsVehicle_20 = HUNVFlag OR LATracts20` (0 violations). `LATracts20 == 1` on 0 tracts. The vehicle definition overlaps the main one: SL 29 tracts in both, 110 vehicle only, 109 main only; DD 104 / 153 / 275. This confirms "the vehicle definition overlaps them". Blank `LATractsVehicle_20` occurs only on 13029980000, 13183980000 and 13191980000, all POP2020 0.

- **4c Sentinel year attribution:** N/A. No year is parsed from strings; `year` is the release pin `_sram.YEAR` = 2025 (grep for year-parsing code: none).
- **4d Aggregate reconciliation:** the transform derives the county and state rows. My independent sums match all 1,280 aggregate rows exactly. No `.mean()` anywhere in the transform or `_sram` (grep). PASS.
- **4e Dedup tie-break:** N/A. One release, no overlap years; the collision guard and grain uniqueness pass.
- **4f Suppression:** ERS suppresses nothing. The only NULL cells are the 56 zero-population shares (0/0), traced above, with a matching `null_meaning`.

## Validation Cross-Read

- `_validation.json`: passed, 24 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (19 checks), `grain_uniqueness` and `foreign_keys` (159 counties, 2,791 tracts) all pass. No null-rate warning.
- Freshness: transform mtime 12:51:38Z < manifest 12:51:43Z < validation 12:53:30Z, so FRESH. `check_bronze_freshness.py`: "PASS: all 2 bronze file checksums match; no unanalyzed files".
- `schema_hash`: `415291844c0fae3319a6d5a0c646658a5e667daa13b5554a535893e91f666456`.
- **§4b masking audit:** no `_null_*` helpers and no `masked_values` section. None is needed: flags are strictly cast and checked to 0/1, and counts are whole numbers from 0 to the tract's population. Range guards are present (non-negative counts, proportion in [0,1]). PASS.
- **§15b coverage:** the 13 authored checks cover every real invariant:
  - share = numerator / denominator, NULL exactly at 0 population;
  - tract rows all-or-none;
  - the NULL share set;
  - counts never NULL;
  - one population per place across definitions and methods;
  - tract-to-county and county-to-state sums;
  - the three urban/rural definitions nest;
  - driving ≥ straight-line;
  - the full row cube;
  - state population = 2020 Census;
  - at most one geography key;
  - year 2025.

  Population = tracts dimension and the LILA identities are enforced at run time in `_sram` / `check_flags`, which is appropriate because contract SQL cannot read the dimension or the source flags. No missing invariant.
- **v1 parity:** `entry present: False` / `DIFFERS from v1  v1: None  now: f8f3930e65e67bc784a993f0ba3270ff5983f3c01da7a9dc9789e32dbd4d3d56`. This is N/A, not a mismatch: the health domain has no v1 baseline.

## Cross-Era Consistency

There is one release and one era (`sram_2025`), so there are no overlap years and no era boundaries. Cross-year NULL sweep:
- `lila_definition`, `distance_method`, `num_population_in_lila_tracts` and `num_population` have 0 NULLs.
- `pct_population_in_lila_tracts` has 56 of 23,608 NULL (0.24%), all on the zero-population tracts.

There are no FLAG or INVESTIGATE lines. 3d (year-over-year continuity): N/A, single year.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Explicit selects. `_sram` pins the member column counts (27/135/135), the lookups document every column, the long names of every flag read are pinned (`LOOKUP_PINS`), and SD/DD column lists must be identical. |
| Era / member routing | PASS | One era. The method comes from the member read (`_sram.METHOD_MEMBERS`) and matches the lookup leads. |
| Filter logic | PASS | Only `state_not_georgia` (162,656, logged per member). State name and the `13` prefix must agree, and Georgia has exactly 2,791 unique tracts. |
| Normalization map completeness | PASS | 4/4 definitions, 2/2 methods, 159/159 counties. `replace_strict` is used for definitions. |
| `strict=False` casts | PASS | None. `to_flag` / `to_int` and the lapop20 casts are `strict=True`. `fill_null(False)` appears only inside the check expressions, never on gold values. |
| Dedup keys + tie-break | PASS | Per-level keys; a no-op by construction (collision guard first). |
| Year extraction | PASS | Constant 2025 from the release pin. `year_meaning` names the store list, the 2020 population and the ACS 2020-24 income test. |
| §4b masks | N/A | None needed (see Validation Cross-Read). |
| Shared `_sram.py` use | PASS | Latin-1 lossy read with a U+FFFD check on Georgia rows, GEOID padding before the join, a 1:1 General join with county-name agreement, POP2020 pinned to the Census count and the tracts dimension, county names checked against the counties dimension. I found nothing to change in `_sram.py`. |

## NEEDS_JUDGMENT

### Judgment Call 1: Data Talk's significance tests would treat tract-clumped residents as independent trials
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The key metric's two counts are tagged `metric_component` numerator and denominator (owner decision), so Data Talk dispatches the count-weighted binomial family (`analysis/catalog.model_family`: proportion + both counts). Group comparisons then use Wilson/Newcombe intervals on the pooled people counts, with no overdispersion adjustment (`analysis/stats.py`: "per-group intervals are computed directly (Wilson score)"). But ERS assigns the outcome per tract: every resident of a flagged tract counts and nobody in an unflagged one does. The real unit of variation is the tract (mean 3,838 people; Fulton's 6 flagged tracts of 326 decide its share). This is the same reasoning as the owner's YPLL rule in `src/etl/health/CLAUDE.md` ("Data Talk's Poisson comparison would treat each lost year as an independent event; years come in clumps").
- **Evidence available**: 95% half-widths at the main definition, straight-line, binomial vs a tract-clustered ratio estimator (computed from gold tract rows):

  | County | Share | Binomial | Clustered | Ratio |
  |--------|------:|---------:|----------:|------:|
  | Fulton | 2.64% | ±0.03 pp | ±2.11 pp | 69x |
  | DeKalb | 3.38% | ±0.04 pp | ±2.58 pp | 64x |
  | Clayton | 16.04% | ±0.13 pp | ±9.38 pp | 71x |
  | Chatham | 3.19% | ±0.06 pp | ±4.37 pp | 69x |

  Any two counties whose shares differ by at least the 1-point practical floor would get a "real difference" verdict, though that difference can rest on one or two tracts.
- **Why uncertain**: The owner chose the tagging deliberately (it also gives MCP `aggregate(weighted_rate)` and Data Talk pooling for free). Whether a full-coverage classification should get significance tests at all is a product call. The topic has one year, so no trend test exists, but group comparisons and analysis offers still do.
- **Location**: `COLUMNS` (NUMERATOR / DENOMINATOR `metric_component`) in `transform.py`; behavior in `src/datatalk/analysis/`.
- **If confirmed, suggested fix**: Either:
  - (a) follow the YPLL / age-adjusted precedent: drop both `metric_component` tags and declare `pooled_rates=[{"column": "pct_population_in_lila_tracts", "numerator": "num_population_in_lila_tracts", "denominator": "num_population"}]`. The emitter accepts a proportion rate column. Pooling keeps working through `aggregate(weighted_rate, metric=...)`, and Data Talk compares values without a binomial verdict. Or
  - (b) keep the tags and teach Data Talk's analysis a contract-declared clustering, which is a broader change.

  The sibling `food_access` (people counts by grid cell, not all-or-none) has a weaker form of the same issue.

### Judgment Call 2: Data Explorer opens on `driving`, MCP and Data Talk on `straight_line`
- **Severity if confirmed**: LOW
- **Suspicion**: The Explorer picks required single-select defaults from `/values` combinations. The query is `ORDER BY count DESC, <columns>` (`src/api/router_factory.py`), and `combos.bestCombo` keeps the first among equal counts. All eight definition x method combinations have 2,951 rows, so the alphabetical tie-break gives `driving` (d < s) and `1_mile_urban_10_miles_rural` (digits first). MCP `recommended_query` (executed on this contract) suggests `lila_definition='1_mile_urban_10_miles_rural'`, `distance_method='straight_line'`. Georgia's headline is therefore 15.00% in the Explorer but 5.72% in MCP and Data Talk. The transform docstring (decision 4) already reports this.
- **Evidence available**: `recommended_query` output: `"suggested_default": "straight_line"`; `web/src/lib/dashboard/combos.ts` `PREFERRED` holds no `straight_line`; contract `value_coverage` gives 11,776 rows per method.
- **Why uncertain**: Both methods are valid ERS measures and the Explorer labels its selection. Fixing it needs a `web/` change or different value names.
- **Location**: `web/src/lib/dashboard/combos.ts` (`PREFERRED`) and `deriveControls.ts` (`pickDefault`), not this transform.
- **If confirmed, suggested fix**: Add `straight_line` to the Explorer's preferred-default lists, which also fixes the sibling `food_access`. Or accept and say in `usage` that the Explorer opens on driving.

### Judgment Call 3: "USDA's main measure" for straight-line is not in ERS's documentation
- **Severity if confirmed**: LOW
- **Suspicion**: The served prose calls `straight_line` "USDA's main measure" in several places:
  - the `distance_method` description and short_description;
  - `limitations` ("distance_method straight_line (USDA's main measure)");
  - `usage` ("1_mile_urban_10_miles_rural with straight_line is USDA's main definition");
  - an example query description.

  ERS's reference guide (`sram_reference_guide_2026-10-24.html`) presents the two side by side: its summary table's "Distance type" column reads "Euclidean or network" for every measure, and the words primary / main / default / preferred do not occur in it. The sibling `food_access` contract says "straight_line is the default". MCP describe_dataset and the REST schema serve this claim, so a user asking which distance USDA uses could get a grounded-but-unsupported answer.
- **Evidence available**: Guide text search: `primary 0`, `main` (only "Skip to main content"), `default 0`, `preferred 0`. `docs/health-data-sources.md` G3 says "Default pins: 1/10 miles, straight-line, USDA's main definition". There "USDA's main definition" plainly attaches to 1/10 miles, which is the long-standing original LILA measure.
- **Why uncertain**: ERS's earlier LRAM atlas measured straight-line distance only, so "main" may be defensible historically. A source page outside bronze (the map's own default view) might call it the primary measure.
- **Location**: `COLUMNS` (distance_method `description` / `short_description`), `LIMITATIONS`, `USAGE` and `EXAMPLE_QUERIES` in `transform.py`.
- **If confirmed, suggested fix**: Reword to "straight_line (the default here; ERS's earlier atlas used straight-line distance only)", or simply "the default", matching `food_access`. Keep "USDA's main definition" for `1_mile_urban_10_miles_rural`. Prose only: it is outside `schema_hash` and needs no version bump.

## Notes

- `schema_hash` `415291844c0fae3319a6d5a0c646658a5e667daa13b5554a535893e91f666456`. Validation: 24 pass / 0 fail / 0 warning, 19 contract quality checks. Gold sha256 (approve-topic function) `f8f3930e65e67bc784a993f0ba3270ff5983f3c01da7a9dc9789e32dbd4d3d56`.
- Data Talk's `limitations` cut (`_truncate_at_sentence(limitations, 500)`, 476 characters) reads: "USDA's low-income and low-access (LILA) tracts are often called food deserts, but this map measures distance to any SNAP-authorized store, convenience and dollar stores included: it is not the classic supermarket-based food desert and not comparable with food_access_2019 or USDA's older LILA maps. A flagged tract counts its whole population, not only its low-income residents or those far from a store. The share is our calculation from summed 2020 Census tract populations."
- Extreme but real, kept as published: Chattahoochee (Fort Moore) tops the main straight-line ranking at 47.8%. Its two flagged tracts are not group-quarters tracts (PCTGQTRS 18.55 and 3.33), so this is ERS's flag, not a barracks artifact.
- `_sram.py` (owned by `health/usda/food_access`): no issues found. Its guards held on this run (no read loss, no U+FFFD in Georgia rows, POP2020 = 10,711,908 = the tracts dimension on every tract).
- Outside this review's scope, for the approval step:
  - `src/etl/health/CLAUDE.md` has no section for the SRAM topics yet; other built health topics each have one.
  - The new public surface (people in USDA LILA tracts) should be flagged for the org-wiki positioning note.
- Scratch scripts for the independent recomputation are in the session scratchpad, not the repo.
