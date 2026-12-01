# Data Review: school_zone_income

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 1,945 rows, all 11,670 metric cells, source selection and withholding reconcile independently. One numerical accuracy claim authored in the transform and emitted in the contract understates the current interpolation error.

## Summary

- Review date: 2026-10-04.
- Review mode: Contract-and-manifest-first, independent full reconciliation.
- Scope: All three bronze files -> transform.py -> contract text/schema -> validator -> current gold; the complete income section of docs/school-attendance-zones.md.
- Commit: 23f7111627e5b734ab26502852b0fa00d1ab45fe, staging; clean worktree at review start.
- Artifact freshness: FRESH — all three bronze checksums match profiling/provenance; the crosswalk checksum and validation timestamp match the manifest; current parquet matches the contract, manifest and independent derivation.
- The topic transform was not imported or run. Audit calculations used separate in-memory Python code, raw JSON, Polars, NumPy, Shapely and DuckDB. No temporary files were created.
- The initial report was written shortly after the requested ten-minute window; no prior Codex, Claude or Kimi review was read.

## Files Reviewed

- Transform: src/etl/education/school_zones/school_zone_income/transform.py (including the module docstring, read first).
- Download/input specification: src/etl/education/school_zones/school_zone_income/download.py.
- Contract: contracts/education/school_zone_income.odcs.yaml, including purpose, limitations, usage, every property description/null_meaning, enums, grain, FK descriptors, non_additive declarations and all quality SQL.
- Bronze: data/bronze/education/school_zones/school_zone_income/acs5_2024_block_groups_b1.json; acs5_2024_districts_b1.json; acs5_2024_counties_b1.json. All rows and numeric input columns inspected programmatically.
- Bronze documentation: data/bronze/education/school_zones/school_zone_income/bronze-data-structure.md and _provenance.md.
- Gold: data/gold/education/school_zone_income/year=2027/schools.parquet.
- Manifest: data/gold/education/school_zone_income/_transform_manifest.json.
- Validation report: data/gold/education/school_zone_income/_validation.json.
- Dependencies: data/gold/education/school_attendance_zone_block_groups/year=2027/schools.parquet and its validation; data/gold/education/_dimensions/{districts,schools}.parquet; data/gold/_dimensions/block_groups.parquet; district boundary reference layer; 2020 block attributes (projected read, without block polygon geometry).
- Supporting code: census/_readers.py, census/acs/_acs.py; the crosswalk's block_universe/block_owners logic; school_attendance_zones/_reference.py; build_geometry_layers.py; contract-emitter hash logic, shared transformation utilities and generic validator.
- Supporting docs: docs/school-attendance-zones.md, particularly “Zone household income”; docs/codex-review-contract.md; docs/contract-creation.md; repository/ETL/education instructions and the workflow/cleaning skills required by data-review-codex.

## Contract Verification

- Schema/parquet column match: PASS — all 12 names and their order match; year Int32, string identifiers and source/level, six Int64 metrics and one Boolean.
- Column roles and grain: PASS — (year, district_code, school_code, zone_level), with one median key metric. estimate_source and zone_differs_by_grade are derived attributes excluded from the grain.
- Metric units and derived quality checks: PASS — households and household margin are count; incomes and income margins are currency, in 2024 dollars. Currency range/co-null/floor/reliability checks are explicitly authored.
- Categorical enums: PASS — exactly elementary/middle/high and school_district/county/block_groups. No fallback category appears. The Boolean flag matches all independently rebuilt grade sets.
- Detail levels and layout metadata: PASS — schools only, year=2027, default_detail schools, correct local/R2 path templates and available_years/year_range. year denotes school year 2026-27, not ACS vintage.
- Foreign-key descriptors: PASS — district_code joins districts; school_code joins schools through the full composite (district_code, school_code).
- Schema hash/version consistency: PASS — independently rebuilding the canonical schema hash reproduces ead1d3d8f3fc692e7d3e78566cfd5eaf42399f9e0a6e6af3807fbb18e7f7569b. Version 1.0.0 matches this unapproved topic's current schema.
- Contract numerical/prose claims: FAIL — the “3.4% for nine in ten” interpolation statement is stale; see Fix 1. Other current-data numerical claims checked below match.

## Validator Verification

- _validation.json fresh + passing: PASS — manifest generated 2026-10-04T14:43:08.049703+00:00; validation 2026-10-04T14:43:08.132070+00:00, passed=true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 20 passes, zero failures/warnings. Independently executed every one of the 11 SQL checks against current gold: non_empty=1,945 and all ten violation queries=0.
- Validator warnings explained: N/A — no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — served margins cannot exceed estimates; mean and mean margin co-null; no margin on a NULL median or top-coded median; households/margin required; floor and source-dependent median range enforced; published district rows consistent. Bronze bracket totals, lookup completeness and universe overcoverage are additionally checked before export.

## Manifest Verification

- Files processed coverage: PASS — block groups 7,446, districts 182 and counties 159, all assigned to the documented ACS 2020-2024 era and zone year 2027.
- Categorical and recode coverage: PASS for actual values — categorical_mappings is empty because no bronze categorical recode is performed. zone_level is inherited from the crosswalk; source and variation are derived. Their complete values and derivations were checked independently rather than treating an empty mapping object as proof.
- Row-count reconciliation: PASS — total_gold=1,945. The generic bronze row ledger intentionally records zero because source geography rows are not zone rows; files_processed carries the actual counts. The full independent ledger below supplies the missing cross-grain accounting.
- Metric stats sanity: PASS — all six metrics' counts, null counts, minima, maxima and means match final parquet statistics. No read_loss event is present; every raw JSON row has the expected width.
- Masking: PASS — block-group aggregate and aggregate margin each have 22 annotation sentinels; published median has 667, and its margin 757. The additional 16 aggregate/margin JSON NULLs are preserved as missing, not zero-filled into a served complete mean.
- Input pin: PASS — crosswalk SHA-256 b6659732b64bd7d74855c0172b7cfd7727aef77eaef024c60030e3d162fef89a; last passing validation 2026-10-04T04:10:59.987154+00:00, after its parquet write.

## Row and Join Accounting

| Input/stage | Rows or keys | Disposition |
|---|---:|---|
| Block-group bronze | 7,446 | Unique 12-digit GEOIDs; all 16 brackets sum exactly to households |
| District bronze | 182 | Unique Census district IDs; 180 map 1:1 to standard districts |
| County bronze | 159 | Unique county FIPS; all available for published lookup |
| Household universe in each bronze file | 4,074,366 | Identical state total across the three geography levels |
| Crosswalk rows | 139,190 | Unique year/school/level/grade/block-group keys |
| Zone/grade groups | 9,036 | Used to establish each zone's grade count and population tests |
| Zone/block-group weights | 32,855 | Collapse grades, including missing-grade zero contributions |
| Referenced block groups | 7,257 | Every key matches bronze; 189 outside collected crosswalk coverage |
| Final school zones | 1,945 | One row per natural key; 1,907 distinct schools, 175 districts |
| Elementary / middle / high | 1,111 / 466 / 368 | Only 2027 school-detail parquet |
| District / county / block-group source | 388 / 1 / 1,556 | Independently classified, exactly matching gold |

- Bronze file/year disposition: PASS — all files read. District IDs 00003 (Fort Stewart DoDEA) and 99999 (Remainder of Georgia) lack a standard district and are intentionally excluded from the district lookup; neither is a zone district. All other source geographies have a traceable lookup/check/roll-up role.
- Filter accounting: PASS — no crosswalk zone is removed. Missing income stays NULL on an existing row. Unreferenced block groups are outside crosswalk coverage, not dropped zone observations.
- Join accounting: PASS — bronze geography keys and standard-district mapping are unique; standard district IDs map in both directions 1:1. All 32,855 weighted zone/block-group keys match ACS; every published-area key matches its file. Variation and classification each have exactly one row per zone. No join loses or multiplies zone rows. All gold district and composite school keys resolve to dimensions.
- Deduplication accounting: PASS — no duplicate natural-key groups exist before final output; deduplication is the documented no-op after the collision guard.
- Aggregation/unpivot accounting: PASS — 139,190 grade/block-group rows become 32,855 grade-averaged weighted contributions, then 1,945 zone observations. Distribution brackets and aggregate income are intermediate inputs, not unrelated omitted metrics. No demographic unpivot is applicable.
- Weight bases: PASS — 7,245 referenced block groups use households, containing 3,970,512 ACS households; two population-basis and ten no-basis groups each contain zero ACS households. Thus the fallback loses no ACS households.

## Reconciliation Checks

- Artifact freshness: PASS — bronze profiling hashes and dependency pin match current inputs.
- Contract freshness: PASS for schema/data — independently matches authored columns/current parquet; no _metadata.json dependency. One stale prose statistic is a Required Fix.
- Year coverage: PASS — only zone year 2027 with ACS 2020-2024 income.
- Row preservation: PASS — every crosswalk zone produces exactly one gold row.
- Column coverage: PASS — year and school/level keys from crosswalk; households/margins from B19001; district/county median/margin from B19013; block-group median/margin from all 16 B19001 bracket estimates/margins; mean/margin from B19025 and the corresponding household denominator/margin; source from classification; variation from per-grade block-group population sets.
- Recode accuracy: PASS — no demographic/name normalization, default unknown/other, or untraceable category.
- Asian-family demographic recodes (§5b): N/A — all households; no race output or race inputs.
- Demographic mutual exclusivity (§5a): N/A — demographic omitted entirely.
- Demographic collision aggregation before dedup (§5): N/A — no demographic mapping.
- Fact-table column order (§1): PASS for required geography prefix and exact declared contract order. Source/Boolean attributes follow the metrics in both authored schema and parquet; this does not alter accuracy or joins.
- Forbidden columns absent (§11/§12): PASS — no names, census IDs, block-group GEOIDs, topic or detail_level in served facts.
- Canonical column vocabulary (§16): PASS — descriptive snake_case, num_households, zone_level and household_income statistics; education test vocabulary is inapplicable.
- Shared categorical utilities (§10a): N/A — no output grade_level or academic subject. Crosswalk grades are already canonical.
- Tidy long format (§9): PASS — one observation per zone, no year/demographic/component columns.
- FK keys present in dimensions (§13): PASS — all 175 district and 1,907 composite school keys resolve.
- Contract-driven API semantics: PASS — zone_level is the grain contributor; source is independently filterable without splitting the observation grain; declared FKs and non_additive warnings match actual overlapping zones.
- Standards compliance: PASS for values/types/suppression/layout and guarded transforms; metadata accuracy exception in Fix 1.

### Independent formula reconciliation

Every metric was calculated from raw JSON and independently rebuilt crosswalk weights, without calling the topic's calculation helpers:

1. Average household shares over each zone's grades, with absent block groups contributing zero.
2. Sum weighted households and 16 bracket counts; for each margin square weighted MOEs, including only the largest zero-estimate contribution.
3. Locate the median bracket using the cumulative distribution; interpolate linearly, with lower bound $0 and open-ended top code 200001.
4. Compute the fractional below-median bracket variance; apply the zero-cell rule again across brackets, the 25% radicand fallback, percentile endpoints and 1.645 conversion.
5. Compute aggregate/households over only block groups with a published aggregate, withhold above 1% missing household share, and compute the ratio margin.
6. Independently choose district/county substitution from all grades' population tests, apply the 50-household floor and margin-greater-than-estimate withholding, then round once.

Result: **11,670/11,670 metric cells match exactly**, including every NULL and integer rounding result. All source labels and 16 variation flags also match.

## Contract and Documentation Claim Audit

- Whole districts: independently assigned 2020 block interior points to unified TIGER outlines, combined these with the Block Assignment File and grade-scoped extensions, and rebuilt every district/grade population universe. All 388 selected zones are the sole school at every served grade, have no applicable extension and meet the 99% rule.
- Minimum district share: 99.3871801574%, Dalton zone 772/0377/middle, matching manifest 0.9939 and the docstring's approximately 0.61% uncovered population. The slack is implemented as documented.
- County exception: only 626/0206/high qualifies for county source, county FIPS 13053, and is excluded from district source because the Fort Benning extension applies. District preference where both tests pass is correct.
- Crosswalk weights: household shares, population fallback and averaging over served grades match the text. All 16 zone_differs_by_grade flags agree with rebuilt grade signatures.
- Median accuracy on individual block groups: 6,534 eligible interior published medians, mean signed error +0.1756%, median absolute error 2.9831%, p95 10.7893%. The “about 3% for half” claim and manifest agree.
- Median margin comparison: 6,270 eligible block groups; median derived/published MOE ratio 1.0603855, quartiles 0.8331274/1.3719045, p05/p95 0.5860334/2.3342601. The contract's 1.06 claim agrees.
- Radicand fallback: 21 of 1,945 zone roll-ups (1.08%) use the addition form, supporting “about 1%.” This is an authored stabilization choice, explicitly disclosed as an approximation.
- Whole-area comparison: independently reproduced all 389 comparisons; mean signed median error +0.4529%, median absolute error 1.0293%, maximum 12.5955%; household median absolute error 0%, maximum 6.3830%. The documentation's “typical median gap 1%” agrees. The contract's p90 claim does not; see Fix 1.
- Reliability and NULLs: zero zones below 50 households; minimum 588. Exactly one median/margin withheld for excessive margin (761/5066/elementary), no means withheld by that rule. Six top-coded medians and twelve other medians with upper endpoints in the open top bracket explain the other eighteen NULL median margins. Nineteen median margins are NULL in total.
- Missing aggregate rule: exactly 15 means and mean margins are NULL because the missing-aggregate household share exceeds 1%; all these rows retain households and medians. Mean/MOE co-null everywhere.
- Remaining uncertainty: exactly eight served median margins exceed half their median, and three mean margins exceed half their mean, matching limitations. Across the eleven distinct affected zones, eight contain households weighted from block groups with no published median, supporting the qualified “mostly” statement. Obama Academy's weighted household share from such groups is 93.8292%. The approximation does not include household-placement uncertainty, as disclosed.
- Tract comparison in the module docstring: separately inspected data/bronze/census/acs/median_household_income/acs5_2024_tracts_b1.json (2,796 tracts). For the 6,664 block groups with uncoded, comparable medians/margins and uncoded tract medians, 1,232 (18.4874%) differ from the tract median by more than their own published margin, confirming the stated 18.5%. The tract file does not contain B19001 brackets; the historical exact bracket-to-tract reconciliation is not independently repeated from that supplemental file.
- Usage: non-additivity across levels and schools with split grade spans is consistent with the crosswalk, and published district figures repeat consistently across its qualifying rows. Interval-non-overlap advice is conservative guidance, not a claim that overlap proves equality.
- Field null_meaning: observed reasons match every metric's declaration, including median uncertainty withholding, open-top-interval margins and missing-aggregate means.
- Scope/vintage: facts contain all-household income only, school-year 2027 and 2024-dollar ACS 2020-2024 income. They describe residents rather than enrollment/families of enrolled pupils. Coverage and boundary/placement limitations are stated.
- The income section of docs/school-attendance-zones.md correctly describes current source selection, 388 district zones, county exception, formulas, reliability floor, single withheld median, dependency checks and refresh process. Its build command was read, not executed.

## Spot Checks

### Check 1: Published district figures — Appling

- Bronze: acs5_2024_districts_b1.json, Census district 00060, Appling County School District: households 7,178 ±297, median $46,651 ±$6,244, aggregate $462,546,700 ±$36,007,732.
- Transform path: read_districts; classify_zones; published_estimates/area_estimates (lines 905–993); to_gold.
- Gold: 2027/601/0103/high: 7,178 ±297 households, $46,651 ±$6,244 median, $64,439 ±$5,681 mean, school_district.
- Result: MATCH — independently computed mean 462546700/7178 = 64439.495681 and ratio margin 5680.960779; rounded correctly.

### Check 2: County preference exception — Chattahoochee

- Bronze: acs5_2024_counties_b1.json, county 13053: households 1,866 ±284, median $61,042 ±$5,340; B19025 aggregate used for mean.
- Transform path: classify_zones excludes grade 09–12 from district substitution because of the Fort Benning extension; two-way county population test succeeds; area_estimates.
- Gold: 2027/626/0206/high: 1,866 ±284 households, $61,042 ±$5,340 median, $72,316 ±$16,636 mean, county.
- Result: MATCH — independent unrounded mean 72315.702036 and margin 16635.834015.

### Check 3: Uncertain median withheld without deleting the observation

- Bronze: acs5_2024_block_groups_b1.json, the five block groups attached through the crosswalk to 761/5066/elementary. Their GEOIDs/weights/ACS households are 131210053002/0.040909090909/503, 131210055011/0.114754098361/637, 131210055012/0.998392282958/689, 131210120001/0.839916839917/889 and 131210120002/0.003424657534/196. The third and fourth groups' published median/margin are annotation sentinels; their B19001 brackets/margins are complete and enter the independent distribution. All five published aggregates are available.
- Transform path: household_shares/zone_weights/zone_estimates; withhold_uncertain (lines 996–1019); to_gold.
- Gold: 2027/761/5066/elementary: 1,529 ±593 households; median and median margin both NULL; mean $77,223 ±$39,134; block_groups.
- Result: MATCH — independent pre-withholding median 18778.776567, margin 51454.950796; margin exceeds estimate. Row and valid mean preserved.

### Check 4: Grade averaging — Chatham

- Bronze: block-group JSON and 625/0199/middle's grade 06–08 crosswalk, 29 block groups. Example 130510105023 has ACS households 370, aggregate $45,826,100 and averaged weight 0.144404332130; 130510105044 has households 725, aggregate $40,705,100 and weight 0.638698630137. Missing-grade contributions count zero.
- Transform path: grade_variation/zone_weights; zone_estimates; to_gold.
- Gold: 2027/625/0199/middle: 13,908 ±844 households; median $92,283 ±$7,987; mean $111,713 ±$11,265; block_groups, variation=true.
- Result: MATCH — independently collapsed the full distribution: median 92282.681555, margin 7986.995303, mean 111713.319896, margin 11264.953225.

### Check 5: Withheld aggregate is excluded from mean, not converted to income zero

- Bronze: block group 130630404174 has 128 households and aggregate JSON NULL, with 72 households in $45,000–49,999 and 56 in $50,000–59,999. It enters 631/0106/middle with weight 1.
- Transform path: zone_estimates excludes this aggregate and its household denominator from the candidate mean and tests its share against 1%.
- Gold: 2027/631/0106/middle: 9,196 ±853 households, median $51,942 ±$5,111; mean and margin both NULL.
- Result: MATCH — omitted aggregate represents 1.3919% of zone households; median still derives from the complete brackets. This is a metric disposition, not row filtering.

### Check 6: Open-ended median

- Bronze: the 13 contributing block groups of 633/0181/elementary, including 130670303352 with 387 households (212 in the $200,000+ bracket), and 130670303354 with 504 (272 in that bracket, weight 0.768774703557).
- Transform path: zone_estimates interpolates the weighted distribution; open top bracket becomes TOP_CODE and its margin stays NULL.
- Gold: 2027/633/0181/elementary: 3,156 ±254 households, median 200001, median margin NULL, mean $232,110 ±$34,020.
- Result: MATCH — top-code is explicitly documented rather than interpreted as a precise dollar estimate.

### Check 7: Population-sliver tolerance — Dalton

- Bronze: district 01620, Dalton City: households 12,399 ±457, median $63,577 ±$5,546, aggregate $1,118,827,200 ±$98,063,980.
- Transform path: classify_zones recognizes 772/0377/middle as sole at grades 06–07 with no extension and 99.38718% universe coverage, then substitutes published district figures.
- Gold: 2027/772/0377/middle: 12,399 ±457 households, median $63,577 ±$5,546, mean $90,235 ±$8,580, school_district.
- Result: MATCH — tolerance does not silently substitute a substantially incomplete district.

## Required Fixes

### Fix 1: Correct the contract's whole-district interpolation accuracy claim

- **Severity**: LOW
- **Issue**: LIMITATIONS says the block-group roll-up of whole-district zones is within “3.4% for nine in ten” of the published district median. Current inputs and qualifying zones do not support this stated accuracy; it understates the approximation error in the served metadata.
- **Evidence**: Independently rolled up every whole-district zone from acs5_2024_block_groups_b1.json plus the pinned crosswalk and compared with B19013_001E from acs5_2024_districts_b1.json. The 388 keys independently match gold's estimate_source=school_district rows, whose median equals the published district median. Absolute relative error = abs(rollup_median - gold_median)/gold_median. Its 90th percentile is 0.04078798 (4.0788%); only 342/388 (88.1443%) are within 3.4%. The median error is 1.0293%, so the separate “about 1% for half” statement is correct. The emitted contracts/education/school_zone_income.odcs.yaml limitations reproduces the stale 3.4% claim verbatim.
- **Location**: src/etl/education/school_zones/school_zone_income/transform.py:1156–1157 (LIMITATIONS).
- **Suggested fix**: Change the claim to approximately 4.1% for nine in ten for the current whole-district zone population, or remove the fixed p90 claim. Prefer deriving any retained numerical comparison from the current run's comparison population so changed qualifying zones cannot leave stale precision claims. Re-emit the contract through the normal transform/validation workflow after fixing the authored text; no metric or source-selection change is needed.

## Notes

- The single Required Fix concerns user-visible numerical accuracy metadata; it does not identify incorrect parquet metric values.
- The manifest has no actual bronze-to-zone row ledger or categorical mapping entries; complete independent accounting above establishes accuracy despite those provenance limitations.
- The report structure and whitespace checks pass. Other reviewers concurrently changed their own review files; this audit changed only data-review-codex.md and did not read their reports.
- This audit treats the approved crosswalk assignment/apportionment as its supplied dependency and does not redigitize source attendance boundaries. District population-universe tests were rebuilt independently using current reference attributes and polygons.
- Current geometry has 1,946 distinct school/level keys, whereas the crosswalk/income has 1,945; 625/4052/middle is absent from the supplied crosswalk. Income preserves all supplied crosswalk keys, and the contract explicitly scopes coverage to the crosswalk. This is not an income-transform loss.
- No transform, contract, documentation, bronze, gold, validation output or dependency was edited.

## Fixes applied (2026-10-04, after review)

The limitations text is now built from each run's own figures (`limitations(facts)`, `contract_facts`), so it cannot go stale on a refresh. It now reads "within 1.0% of the published median for half of them and 4.1% for nine in ten" (zones, from the manifest's new `median_p90_abs_relative_error`). The unsupported "mostly where the zone's block groups are ones the Census publishes no median for" clause is dropped. Gold values are unchanged (byte-identical to the reviewed build); validation 20/20.
