# Data Review: food_access_2019

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 1,120 gold rows and 3,360 metric values exactly match an independent bronze recomputation. One served-metadata defect remains: source estimates can round to zero, but the transform declares every zero a true absence.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both bronze checksums match profiling; current transform predates the manifest; validation follows the manifest; the complete contract reproduces exactly in memory from the current transform and gold.
- Method: independently parsed the complete national CSV with Python's CSV reader, reconstructed all county/state counts and proportions without using transform aggregation functions, and compared every natural key and metric against both Parquet files. Supplemented this with exhaustive recode, field-disposition, join, NULL-evidence, schema, and metric-stat reconciliation.
- Finding severity: one MEDIUM issue concerning zero semantics; no numeric, row-coverage, geography, recode, or scale mismatch.

## Files Reviewed

- Transform: `src/etl/health/usda/food_access_2019/transform.py`.
- Contract: `contracts/health/food_access_2019.odcs.yaml`.
- Bronze archive: `data/bronze/health/usda/food_access_2019/2019_Food_Access_Research_Atlas_Data.zip`, including all three members: `Food Access Research Atlas.csv`, `VariableLookup.csv`, and `ReadMe.csv`.
- Bronze definitions: `data/bronze/health/usda/food_access_2019/lram_reference_guide_2026-10-24.html`, `_provenance.md`, and `bronze-data-structure.md` in the same directory.
- Gold: `data/gold/health/food_access_2019/year=2019/counties.parquet` and `data/gold/health/food_access_2019/year=2019/states.parquet`.
- Manifest: `data/gold/health/food_access_2019/_transform_manifest.json`.
- Validation report: `data/gold/health/food_access_2019/_validation.json`.
- Supplementary source evidence: `data/bronze/health/usda/food_environment_atlas/2025-food-environment-atlas-data.zip`, members `StateAndCountyData.csv` and `VariableList.csv`; the archive's checksum also matches its own bronze structure report. This archive corroborates interpretation; it is not a transform input.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `contracts/_dimensions/counties.odcs.yaml`, and `contracts/_dimensions/tracts.odcs.yaml`.
- Supporting context: `CLAUDE.md` / its `AGENTS.md` symlink, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/health-data-sources.md` G3, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the workflow/standards skills required by the Codex audit skill. Examined relevant reader, manifest, harmonization, deduplication, export, contract-emitter/reader, and validator code. Inspected `src/datatalk/answerer.py:_zeros_line` to establish the zero metadata's consumer impact.

## Contract Verification

- Schema/parquet column match: PASS — both files have exactly seven columns in declared order: `year`, `county_fips`, `tract_geoid`, `distance_threshold`, `num_population_low_access`, `num_population`, `pct_population_low_access`. Physical types are respectively Int32, String, String, String, Int64, Int64, Float64, matching the contract-derived type specification.
- Column roles and grain: PASS — roles are year, county FK, tract FK, categorical, and three metrics. Logical grain is `(year, county_fips, tract_geoid, distance_threshold)`; all 1,120 tuples are unique. Nullable geography supports the state rows and the unused tract key.
- Metric units and derived quality checks: PASS — counts are `count`, headline is `proportion`, and numerator/denominator components are correctly designated. All counts are nonnegative; proportions range from 0 to 1. The zero interpretation is separately FAIL under Required Fix 1; it does not change these units or values.
- Categorical enums: PASS — all seven authored thresholds equal the manifest map, bronze source-column meanings, actual gold values, and contract enum. Every value has 160 rows in 2019, as `value_coverage` declares; there is no total threshold.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition `year`, year range 2019–2019, available years `[2019]`, no gaps, and path template `health/food_access_2019/year={year}/{detail}.parquet` all match disk. Local and S3 server paths identify this topic.
- Foreign-key descriptors: PASS — county and tract targets use their dimension contracts' natural primary keys. All 159 populated county keys resolve; tract keys are intentionally all NULL.
- Schema hash/version consistency: PASS — version 1.0.0; independently projected current declarations produce the saved hash `7ec2e12494bc15b0c0fc6383971744a23b3d0544477b5e5aa30bfa0af5fc75a9`. Capturing the current `emit_contract()` arguments and calling only the in-memory builder reproduces the entire saved contract, including prose and coverage.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `generated_at` is `2026-10-28T07:20:44.898662+00:00`; validation timestamp is `2026-10-28T07:27:16.124148+00:00`, with `passed: true`, 22 passes, zero failures, and zero warnings. Transform mtime is `2026-10-28T07:20:36.834845+00:00`; gold writes precede the manifest and contract emission follows it.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — each required check is recorded passing, including all 14 contract SQL checks. No per-topic validator exists or is needed.
- Validator warnings explained: N/A — none recorded. Always-NULL `tract_geoid` and state `county_fips` are intentional geography structure, not failed joins.
- §15b quality-check coverage (cross-column invariants authored): PASS — nine authored checks enforce the ratio formula, threshold nesting, identical denominators across thresholds, county/state reconciliation, 159 counties plus one state row per threshold and seven thresholds, the 2010 state population, non-NULL metrics, year 2019, and all-NULL tract keys. Five additional generated checks cover nonempty data, enum membership, count bounds, and the unit interval. The semantic zero defect passes these structural checks.

## Manifest Verification

- Files processed coverage: PASS — data member recorded as 72,531 rows × 147 columns, lookup as 147 rows × 3 columns. Actual headers match both manifest inventories. `ReadMe.csv` is release-history prose; the HTML guide supplies definitions; both markdown files are documentation. Every current file/member has an explicit disposition.
- Categorical and recode coverage: PASS — verified every one of the 159 county-name/FIPS entries against actual tract prefixes and the dimension, and every one of the seven threshold mappings against `VariableLookup.csv`. Bronze distinct sets and gold produced sets match exactly; both categorical `unmapped_count` values are zero. No fallback category is introduced.
- Row-count reconciliation: PASS — 72,531 national tracts − 70,574 non-Georgia tracts = 1,957 Georgia tracts; aggregation produces 160 places; seven thresholds produce 1,120 rows. Manifest `total_filtered=71,411` is the generic bronze-minus-gold difference, not the explicit filter count. The remaining difference of 837 is fully explained by aggregation/unpivot, with a dedicated `tract_aggregation` note.
- Metric stats sanity: PASS — independently recomputed all three metrics' counts, NULL rates, extrema, and means at the manifest's four-decimal precision. Every statistic matches the final Parquet union. Each metric has 1,120 non-NULL observations; numerator range 0–8,002,291, denominator range 1,717–9,687,653, proportion range 0–1.
- Read loss: PASS — no events. Independent logical CSV counts and physical nonblank data-line counts both equal 72,531 and 147 for the two tabular members.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one release and schema era, `lram_2019`. All source population observations are 2010-vintage; 2019 labels the store list, explicitly explained by `year_meaning`. No later-year files or unexpected gold partitions exist.
- Filter accounting: PASS — only `State == "Georgia"`; removes 70,574 rows representing the other 49 states and DC. Name-based membership and zero-padded tract prefix `13` agree on every national row. Georgia has 1,319 urban and 638 rural tracts; all survive.
- Join accounting: PASS — left side 1,957 tract rows, right side 159 county rows with 159 unique keys; after left join 1,957 rows. Zero unmatched left keys, zero unmatched right county keys, zero county-name disagreements, zero multiplication. The anti-join checking missing counties returns zero rows. No other data merge exists.
- Deduplication accounting: PASS — Georgia source tract IDs have no duplicates. Aggregation constructs one row per place/threshold. Before and after dedup there are 1,120 rows and zero duplicate natural keys; the explicit population tie-break changes no values.
- Aggregation/unpivot accounting: PASS — 1,957 source tracts become 159 county records and one independently summed state record. Seven numerator columns unpivot 160 wide place records to 1,120 long records; harmonization/geography nulling retain 1,120; export splits 1,113 county rows and seven state rows. There is no averaging of tract shares, synthetic geographic crosswalk, or residual allocation.

| Stage | Rows | Disposition |
|---|---:|---|
| Data CSV read, release 2019 | 72,531 | Entire national member parsed |
| Georgia filter | 1,957 | 70,574 out-of-state rows excluded |
| NULL normalization and county join | 1,957 | 5,614 literal NULL count cells read as zero; no rows removed |
| County aggregation | 159 | Every Georgia county represented |
| Independent state aggregation | 1 | Same 1,957 source tracts |
| Concatenated wide places | 160 | Counties plus Georgia |
| Seven-threshold unpivot | 1,120 | Exactly seven rows per place |
| Collision guard / dedup / geography nulling | 1,120 | No duplicate groups or metric changes |
| `year=2019/counties.parquet` | 1,113 | 159 counties × seven thresholds |
| `year=2019/states.parquet` | 7 | Georgia × seven thresholds |

Each threshold has 159 county rows and one state row. The following independent source sums exactly equal the state gold; the denominator is 9,687,653 for every row.

| Bronze numerator | Gold threshold | Source NULL tracts | State numerator | Gold proportion |
|---|---|---:|---:|---:|
| `LAPOP1_10` | `1_mile_urban_10_miles_rural` | 570 | 2,992,914 | 0.308941082014395 |
| `LAPOP05_10` | `half_mile_urban_10_miles_rural` | 384 | 5,404,018 | 0.557825306088069 |
| `LAPOP1_20` | `1_mile_urban_20_miles_rural` | 829 | 2,889,302 | 0.2982458186724896 |
| `lapophalf` | `all_tracts_half_mile` | 9 | 8,002,291 | 0.8260298959923523 |
| `lapop1` | `all_tracts_1_mile` | 195 | 5,306,219 | 0.5477300848822723 |
| `lapop10` | `all_tracts_10_miles` | 1,674 | 105,355 | 0.01087518308097947 |
| `lapop20` | `all_tracts_20_miles` | 1,953 | 452 | 0.000046657327631367475 |

### NULL-count interpretation

Independently reconstructed all 30 manifest evidence tests: zero violations and exact agreement with the saved manifest. NULL counts never accompany the matching low-access flag; NULLs remain NULL at farther distances; each combined count equals its applicable urban/rural single-distance count including NULL; source share/count NULL positions agree; counts are within tract population; single distances nest after zero filling. All seven per-column NULL/urban/rural/explicit-zero tallies also match.

USDA's separate Food Environment Atlas independently corroborates using the whole county population and summing these source counts: all 159 county comparisons match within 3.65581 people and 0.021260 percentage points. Inferring each nonzero Atlas denominator from its published count and share reproduces the full tract population sum within 0.024 person. Dropping NULL-count tracts would inflate Pickens County's share by 60.3748 percentage points. These observations support the existing NULL-to-zero aggregation; they do not establish that every explicitly published zero is exact. Marion County provides the counterexample in Required Fix 1.

### Field-level lineage and exclusions

| Gold field | Source and operation |
|---|---|
| `year` | Constant 2019 from the release/store-list identity; `ReadMe.csv` dates publication April 2021, not the data year |
| `county_fips` | First five characters of zero-padded `CensusTract`; checked against `County` and the dimension; NULL for the derived state row |
| `tract_geoid` | Documented NULL constant; 2010 source tracts are not mislabeled as 2020 dimension keys |
| `distance_threshold` | Exact seven-entry mapping from numerator column names, shown above |
| `num_population_low_access` | Sum the matching integer source numerator over all county/state tracts, literal NULL counted as zero |
| `num_population` | Sum `Pop2010` over the same complete tract set; repeats across thresholds |
| `pct_population_low_access` | Divide the summed numerator by the summed population; no use of rounded source shares or average-of-shares |

Accounted for all 147 bronze columns with no unclassified field:

| Source-field group | Columns | Disposition |
|---|---:|---|
| `CensusTract`, `State`, `County`, `Urban`, `Pop2010`, seven numerator columns | 12 | Keys, state filtering, source-definition checks, and gold metrics |
| Seven matching low-access flags, four `lapop*share` fields, `NUMGQTRS`, `GroupQuartersFlag` | 13 | NULL-evidence and documented-context checks; no flags or context stored as metrics |
| `LALOWI*` and `la{lowi,kids,seniors,white,black,asian,nhopi,aian,omultir,hisp}{half,1,10,20}` | 43 | Explicitly excluded optional subgroup counts, as permitted by bronze classification and documented in transform/contract |
| Shares corresponding to those ten subgroups | 40 | Excluded alongside subgroup counts |
| `la{hunv,snap}{half,1,10,20}` and shares, `OHU2010`, `TractHUNV`, `TractSNAP` | 19 | Household unit, outside the resident-access family served here |
| Ten `Tract*` resident subgroup totals | 10 | Denominators for excluded subgroups |
| Four `LILATracts_*`, `HUNVFlag`, `LowIncomeTracts`, `LATractsVehicle_20` | 7 | Other tract designations, explicitly excluded |
| `PovertyRate`, `MedianFamilyIncome`, `PCTGQTRS` | 3 | Excluded tract context |

Subgroup omission is an explicit, disclosed scope choice, not an accidental missing mapping. No demographic rows are synthesized. The resident numerator, its denominator, and all seven distance variants classified for the main family are preserved.

## Reconciliation Checks

- Artifact freshness: PASS — primary checksums are `6a56bb6ab1f35874b850257f0d3f3657e335af1d2d12bf6a64b4868e5e54465d` (ZIP) and `398d9061dad55e6a0b7907c7a54f5a890662bdd4ef073fac781bf7db71bb21c8` (guide); inventory and runtime timestamps agree.
- Contract freshness: PASS — exact in-memory regeneration from current transform/gold; no legacy metadata dependency.
- Year coverage: PASS — 2019 only, with store-list/population-year distinction grounded in source definitions.
- Row preservation: PASS — complete ledger above; zero missing or extra expected gold keys; exact equality for all 3,360 metric cells.
- Column coverage: PASS — all seven gold fields have source/constant lineage, and all 147 source fields have dispositions.
- Recode accuracy: PASS — exhaustive 159 county and seven threshold maps agree with actual source values and definitions.
- Asian-family demographic recodes (§5b): N/A — no demographic output. Bronze separately identifies Asian and NHOPI; both subgroup families are excluded without conflation.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no subgroup rows.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order matches both declarations and contract.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the health domain's required geography FKs are present; source 2010 tract IDs and geography names are excluded.
- Canonical column vocabulary (§16): PASS — `num_*` counts, `pct_*` proportion, and standard health geography names; saved vocabulary check passes.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject columns.
- Tidy long format (§9): PASS — distances are categorical rows rather than metric-column families.
- FK keys present in dimension tables (§13): PASS — all 159 county keys resolve with one-to-one dimension cardinality; no populated tract or demographic FK.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — grain, threshold filtering, components, `non_additive`, and FK joins are correct, but `null_semantics.zero_is_real: true` incorrectly suppresses the consumer's rounded-zero caveat.
- Standards compliance (catch-all for §1–§16): FAIL — zero semantics in Required Fix 1. All examined values, types, geography nulling, suppression-marker handling, count ranges, measure-family scope, source-year meaning, manifest statistics, and partition layout otherwise conform. There are no impossible values requiring masks.

## Spot Checks

CSV row numbers below count the header as row 1. All source rows are in `Food Access Research Atlas.csv` inside the primary bronze ZIP; all gold rows use `year=2019` and `tract_geoid=NULL`.

### Check 1 — One-tract county and seven-distance reshape

- Bronze: row 20,008, tract `13265010200`, Taliaferro County, rural, population 1,717. Numerators in the threshold-table order are 1,569; 1,569; NULL; 1,717; 1,717; 1,569; NULL.
- Transform path: `resolve_null_counts` lines 958–1005, `add_county_fips` lines 1008–1052, `aggregate` lines 1055–1112.
- Gold: county `13265` has all seven rows; corresponding counts are 1,569; 1,569; 0; 1,717; 1,717; 1,569; 0. Main share is `1569 / 1717 = 0.9138031450203844`; half-mile and one-mile shares are 1.0.
- Result: MATCH — valid reshape, NULL handling, threshold mapping, and scale.

### Check 2 — McDuffie aggregation keeps NULL tracts in the denominator

- Bronze: rows 19,715–19,719, five rural tracts `13189950100`–`13189950500`. Main numerator values are `173, NULL, NULL, NULL, NULL`; populations are `2253, 5382, 3175, 5805, 5260`. In particular row 19,717 has `lapop1=1542` but `lapop10=NULL`, correctly giving no main-threshold contribution for this rural tract.
- Transform path: NULL evidence/fill at lines 915–1005; county group-by and division at lines 1061–1112.
- Gold: county `13189`, main threshold: `num_population_low_access=173`, `num_population=21875`, `pct_population_low_access=173/21875=0.007908571428571428`.
- Result: MATCH — concrete collapsed-row formula verified; all five populations survive. The independent Atlas count is 172.9189494 and share 0.790486634%, consistent with integer source rounding.

### Check 3 — Mixed urban/rural Appling aggregation

- Bronze: rows 18,222–18,226, five Appling tracts. Rural main contributions are `1004, 923, 487`; urban contributions are `3185, 3110`. Populations are `3190, 4530, 5176, 1476, 3864`.
- Transform path: combined/source definition checks at lines 938–944; aggregation and unpivot at lines 1055–1112.
- Gold: county `13001`, main threshold: `(1004+3185+3110+923+487)/(3190+4530+5176+1476+3864) = 8709/18236 = 0.47757183592893176`.
- Result: MATCH — urban one-mile and rural ten-mile observations contribute to the correct combined threshold.

### Check 4 — Large-county aggregation

- Bronze: Fulton has 202 tracts, including row 19,272, tract `13121010209`, urban, `Pop2010=5007`, `LAPOP1_10=lapop1=714`, `LAPOP05_10=4565`. Across all 202 tracts, 66 main numerators are NULL; source integer numerators sum to 271,723 and all populations sum to 920,581.
- Transform path: `read_tracts`, `resolve_null_counts`, and `aggregate`, lines 834–1112.
- Gold: county `13121`, main threshold: `271723 / 920581 = 0.2951646840419257`; the selected tract's 714-person contribution and its full population are retained.
- Result: MATCH — source row is correctly included in a fully reconciled aggregate.

### Check 5 — Rare twenty-mile observations and state rollup

- Bronze: only three Georgia tracts have positive `lapop20`: row 18,417, `13049010100` (Charlton), 6; row 18,608, `13065970200` (Clinch), 431; row 19,020, `13101880100` (Echols), 15. Another tract has an explicit zero and 1,953 have NULL.
- Transform path: zero normalization followed by state sum/unpivot, lines 958–1112.
- Gold: state `all_tracts_20_miles` numerator `6+431+15=452`; denominator 9,687,653; share `0.000046657327631367475`. All 159 county rows exist, including 156 zero-count rows.
- Result: MATCH — rare positive observations survive, and absent distance counts do not remove counties or population.

### Check 6 — Out-of-state negative/disposition trace

- Bronze: row 2, tract `1001020100`, Alabama, Autauga County, population 1,912, main count 1,896. Padding yields `01001020100`, county `01001`.
- Transform path: `State == "Georgia"` at line 868, GEOID cross-check and explicit filter accounting at lines 869–884.
- Gold: no county `01001`; none of its population or numerator enters the independently reconciled Georgia totals.
- Result: MATCH — valid exclusion, included in the 70,574-row filter ledger.

### Check 7 — Rounded zero incorrectly described as exact absence

- Bronze: row 19,734, tract `13197920200`, Marion County, rural, `Pop2010=4219`, `LAPOP1_10=lapop10=0` but `lapop10share=0.01` (percentage points). Row 19,733, Marion's other tract, has population 4,523 and NULL main/ten-mile counts. Across Georgia there are eight single-distance cells with an explicit count of zero and a positive published share.
- Transform path: count sums and division at lines 1055–1112 preserve the published integers; `LIMITATIONS` line 573 says a zero means nobody lives beyond the distance, and `emit_contract` line 1261 sets `zero_is_real=True`.
- Gold: county `13197`, main and all-tracts-ten-mile rows both have numerator 0, denominator 8,742, and proportion 0.0. The separate USDA Atlas publishes Marion `LACCESS_POP19=0.475243951` and `PCT_LACCESS_POP19=0.00543633`, corroborating a positive estimate rounded to zero in the integer tract count.
- Result: MISMATCH — the numeric aggregation is faithful, but the emitted true-zero guarantee contradicts the source's positive shares and unrounded estimate.

## Required Fixes

### Fix 1: Declare that a published zero can be a rounded small estimate

- **Severity**: MEDIUM
- **Issue**: The transform emits `null_semantics.zero_is_real: true` and states that zero means nobody lives beyond the distance. USDA's integer tract estimates demonstrably round small positive estimates to zero. This produces a false user-visible guarantee on actual zero-valued gold rows; Data Talk's `_zeros_line` returns without a rounded-zero caveat when this flag is true.
- **Evidence**: Bronze `data/bronze/health/usda/food_access_2019/2019_Food_Access_Research_Atlas_Data.zip:Food Access Research Atlas.csv`, row 19,734, tract `13197920200`, has `lapop10=0`, `lapop10share=0.01`, `LAPOP1_10=0`, `Pop2010=4219`. Marion's other tract has NULL counts and population 4,523. Gold `data/gold/health/food_access_2019/year=2019/counties.parquet`, county `13197`, year 2019, thresholds `1_mile_urban_10_miles_rural` and `all_tracts_10_miles`, consequently has `num_population_low_access=0`, `num_population=8742`, and `pct_population_low_access=0.0`. The contract nevertheless declares every zero real and says it means nobody. Eight source single-distance cells have zero counts with positive shares; USDA's separate Food Environment Atlas independently reports Marion's positive unrounded count, 0.475243951. This is a rounding-semantic defect, not suppressed data or a faulty sum.
- **Location**: `src/etl/health/usda/food_access_2019/transform.py:1259-1261` (`emit_contract`), with the contradictory authored limitation at line 573 and docstring explanation at lines 80–82.
- **Suggested fix**: Pass `zero_is_real=False` from `emit_contract`, keep `suppressed_to_null=False`, and revise the authored zero wording to explain that integer source estimates can round a small positive count to zero; county sums and their recomputed shares inherit that limitation. Preserve the published integer counts, current NULL-to-zero aggregation, and denominator coverage. Regenerate through the transform and its validator so the contract and consumers receive the corrected zero metadata. Verification should retain Marion's current numeric rows while changing the contract's zero flag to false and removing the exact-absence claim. No schema or version change is needed.

## Notes

- Only this review report was written. No transform, source, gold, contract, validation output, documentation, or shared utility was modified; no write-producing transform/validator run was invoked.
- No prior Claude or Codex review report was read. Findings were established independently before writing this report.
- The saved validator is fresh and passing; its structural checks cannot prove zero semantics. No early-stop condition was triggered, and the complete audit was performed.
- The supplementary Atlas comparison supports the existing aggregation while exposing rounding at zero. It is not a reason to replace the source integers with inferred fractions or treat their zero values as NULL.
