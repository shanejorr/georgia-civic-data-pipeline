# Data Review: school_attendance_zone_block_groups

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent source parsing and full spatial recomputation reproduce all 139,190 gold rows and every metric exactly. The approved tract crosswalk is unchanged, and block-group populations reconcile to it with zero mismatches. The restored zone identity, corrected manifest bookkeeping, and new household-share quality check are present and pass.

## Summary

- Review date: 2026-10-04
- Review mode: Contract-and-manifest-first; final review of the staging working tree.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including household weights consumed by school_zone_income.
- Artifact freshness: FRESH — all 159 household bronze checksums match; all 162 dependencies checksummed by the tract profiling report match; current transform predates gold, contract, manifest, and validation. Validation timestamp is later than manifest generation.
- Independence: The transform module docstring was read first. No prior review report was read. Neither this topic's transform nor the tract transform was executed or called. Recomputations used separate inline Python with JSON, Polars, NumPy, Shapely, pyproj, and DuckDB; no transform assignment, aggregation, or validation helpers were used.
- No temporary files were created. The first report write took approximately 11 minutes, exceeding the requested 10-minute deadline.

## Files Reviewed

- Transform: `src/etl/education/school_zones/school_attendance_zone_block_groups/transform.py`, including `read_block_households`, `check_against_dimension`, `check_against_tract_crosswalk`, `build`, contract declarations, and `main`.
- Contract: `contracts/education/school_attendance_zone_block_groups.odcs.yaml`.
- Bronze files: all 159 `data/bronze/education/school_zones/school_attendance_zone_block_groups/dec_pl_2020_block_households_{county}.json` files; `bronze-data-structure.md` and provenance; all 159 `data/bronze/census/reference/blocks/dec_pl_2020_blocks_{county}.json` population files.
- Gold files: `data/gold/education/school_attendance_zone_block_groups/year=2027/schools.parquet`; approved `data/gold/education/school_attendance_zone_tracts/year=2027/schools.parquet`; `data/gold/education/school_attendance_zones/year=2027/zones.parquet`; district and block geometry layers under `data/gold/education/_geometries/`; global block_groups and education districts/schools dimensions.
- Manifest: `data/gold/education/school_attendance_zone_block_groups/_transform_manifest.json`.
- Validation report: `data/gold/education/school_attendance_zone_block_groups/_validation.json`; zones validation and its pinned timestamp.
- Supporting code: tract crosswalk transform; zones `_reference.py` and `_levels.py`; `build_geometry_layers.py`; household downloader; Census JSON reader; school_zone_income household-share selection; contract emitter/reader, metadata, manifest utilities, generic validator, and approval hash implementation.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/school-attendance-zones.md`, root and ETL/domain instructions, relevant pipeline skills and data-cleaning standards/checklist. Dimension contracts were inspected for actual primary keys.

## Contract Verification

- Schema/parquet column match: PASS — all 15 columns match in name, order, and physical type. Year is Int32; identifiers are strings; four counts are Int64; four shares are Float64; largest-zone flag is Boolean.
- Column roles and grain: PASS — unique natural grain `(year, district_code, school_code, grade_level, block_group_geoid)`. Zone level and largest-zone flag correctly do not extend the grain. No key NULLs or duplicate keys.
- Metric units and derived quality checks: PASS — all counts declare `count`; all shares declare `proportion`. Numerator/denominator and exactly one key metric are coherent. All shares are within [0,1]. Undefined denominators produce NULL, not a fabricated zero.
- Categorical enums: PASS — elementary/middle/high and k/01–12 exactly match actual output. Every grade's contract value_coverage count agrees with non-NULL key-metric rows.
- Detail levels and layout metadata: PASS — only schools detail and year=2027; local and S3 paths describe the actual partition. 2027 denotes school year 2026–27, while weights explicitly describe Census 2020.
- Foreign-key descriptors: PASS — districts use district_code; schools use the composite district_code/school_code key; block_groups use the 12-digit block_group_geoid. All match dimension contracts.
- Schema hash/version consistency: PASS — independently recomputed schema hash `58174ac48ecb9e3690fd18b0ed91a77df355be2469fcd64eead74aa8edfe53ce` matches. Version remains 1.0.0; quality SQL changes do not change schema shape.
- Downstream semantics: PASS — usage explicitly selects household shares for household data and population shares for person data. Non-additivity declarations cover repeated grades and repeated block-group denominators across schools/districts.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-04T15:30:56.993402+00:00`; validation timestamp `2026-10-04T15:30:57.109387+00:00`; passed=true, 20 passes, zero failures/warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all reported passing. Independently executed all 19 contract SQL queries against current gold; non_empty returns 139,190 and every other query returns zero violations.
- Validator warnings explained: N/A — no warnings.
- §15b quality-check coverage: PASS — eight authored checks enforce population/household partition sums, no over-assignment, zone population sums, both numerator/denominator identities including zero-denominator NULLs, zone_share_identity, household bounds, and exactly one largest zone. Each authored query matches the emitted contract. The household partition check has 89,575 positive-household fully assigned block-group/grade groups to exercise; the population counterpart has 89,379. The zone identity independently matches every row.
- The new household sum check is intentionally conditional on household counts fully covering the block group. It does not assert universal coverage: 1,581 represented block-group/grade groups assign fewer households than their denominator, consistent with documented gaps/coverage limits and the independent spatial reconstruction.

## Manifest Verification

- Files processed coverage: PASS — exactly 159 source files, with matching header lists and per-file raw/parsed row counts; these sum to 232,717. All JSON rows have the expected width. No read-loss events.
- Categorical and recode coverage: PASS — categorical_mappings is empty because this derivation applies no raw-label recodes. Zone levels and grade bands come from validated zone gold and the canonical grade sequence; the largest flag is computed. Exhaustive independent comparison verifies all resulting values; no unknown/default fallback is involved.
- Row-count reconciliation: PASS — actual total_gold and 2027 gold count are 139,190; filtered_explicit is 5,444, reproduced independently. sliver_households_dropped is zero. Generic total_bronze and years_processed are zero by the transform's documented choice not to equate Census block rows with crosswalk rows; they are not claims of missing source data. The real source ledger is given below.
- Metric stats sanity: PASS — independently recomputed all eight metrics' non-NULL counts, NULL counts/fractions, minima, maxima, and rounded means; zero manifest differences. Stats describe final output.

## Row and Join Accounting

| Stage/disposition | Independently verified accounting |
| --- | --- |
| Household files read | 159 files; 232,717 rows; zero malformed/omitted rows; 232,717 distinct 15-digit block keys |
| Household totals | 4,020,808 occupied units; 79,042 zero-household blocks; maximum 1,454 per block |
| Population lineage | All 232,717 block-layer populations equal independently parsed P1_001N bronze values |
| Household/block alignment | Full join has 232,717 rows; zero unmatched keys or NULLs; no multiplication |
| Block-group totals | 7,446 groups; every population and household total exactly equals the dimension |
| Zone input | 1,951 zone rows, 175 districts; 1,907 distinct district/school keys in output |
| Block ownership | No block interior point lies in multiple standard district outlines; no district universes overlap at a grade |
| Pre-filter crosswalk | 144,634 school/grade/block-group groups (139,190 retained + 5,444 slivers) |
| Sliver removal | 5,444 groups: zero people and less than 0.1% of block-group land; zero households removed |
| Final crosswalk | 139,190 rows; 7,257 distinct represented block groups; zero duplicate natural keys |

- Bronze file/year disposition: PASS — one Census 2020 schema era; all files consumed. Only the source headers are removed. Provenance/profiling markdown is intentionally not tabular input. Zones determine the single 2027 output partition.
- Filter accounting: PASS — independent spatial code reproduces the exact sliver count and zero household loss. Gap allocations intentionally remain outside school rows. Positive-population blocks with zero households and zero-population blocks with households are retained in allocation, rather than treating household counts as a proxy for population.
- Join accounting: PASS — block household join is one-to-one; block-group total joins are many-to-one with unique right keys and zero unmatched keys. All 139,190 repeated population/household denominators equal independent block sums. Dimension right keys are unique; all 175 districts, 1,907 composite schools, and 7,257 represented block groups resolve. The tract full join is also unique on its grouping key.
- Deduplication accounting: N/A — no keep-first/keep-last row deduplication. School polygons serving the same grade are intentionally unioned before allocation; independent code reproduces five extra polygon memberships merged across grades, and final grain has no collisions.
- Aggregation/unpivot accounting: PASS — independently expand zone grade bands, allocate whole people and households by largest remainder including the gap competitor, and sum constituent blocks by school/grade/block group. Every covered block's allocations, including gap, sum exactly to its source population and household counts. No tabular unpivot is needed.

Independent assignment-rule counts, measured as block × grade events (overlap_point is a diagnostic subset, not an additional allocation):

| Rule | Events |
| --- | ---: |
| Straddling schools | 108,883 |
| Straddling school/gap | 1,585 |
| Interior point to school | 2,613,512 |
| Interior point to gap | 4,162 |
| Edge fallback | 0 |
| Unassigned gap | 10,240 |
| Overlapping school interior points | 2,060 |

All counts match the manifest exactly.

## Reconciliation Checks

- Artifact freshness: PASS — household gold SHA-256 is `b6659732b64bd7d74855c0172b7cfd7727aef77eaef024c60030e3d162fef89a`, matching the supplied reviewed-build prefix. Zones hash is `63bb09d05392853d4a0534f7e0e4702390c354a9b58cfdf28169a106fabf04f6`, matching manifest provenance; passing zones validation follows their file write.
- Approved tract gold unchanged: PASS — independently applied the approval hash algorithm over sorted relative Parquet paths and bytes. Current tract directory hash is `ed94d49449d828883a16e960449b2700068be33322b623c9f9e9bb151ae388b6`, exactly the 2026-10-03 approved_gold_sha256 in topic-status.yaml. Its schools.parquet byte hash is `dd1a3906e8f48e53e87c62664cec3cdf22d6767c3e2b51cda6ca1b2650a28740`.
- Block groups sum to approved tracts: PASS — aggregate num_population using block_group_geoid[:11] by district, school, grade, tract. 67,762 block-group-derived keys versus 66,888 tract rows; full union 67,762; zero population mismatches with missing rows treated as zero. There are 874 block-group-only keys, all with zero population, and no tract-only keys. This is the documented difference between sliver filtering at block-group and tract scales, not lost population.
- Contract freshness: PASS — current declaration, emitted contract, and actual output agree; no legacy metadata dependency. Contract mtime follows gold and manifest and precedes validation.
- Year coverage: PASS — only 2027, for all 13 zoned grades; no pre-K or stale partitions.
- Row preservation: PASS — independent full reconstruction has exactly the same 139,190 natural keys, zero duplicates, and no missing/extra keys.
- Column coverage: PASS — all 15 columns have traced lineage, detailed below.
- Recode accuracy: PASS — grade-band expansion and inherited zone levels match exhaustively; Boolean ranking matches exhaustively.
- Asian-family demographic recodes (§5b): N/A — no demographic data.
- Demographic mutual exclusivity (§5a): N/A — no demographic data.
- Demographic collision aggregation before dedup (§5): N/A — no demographic data or deduplication.
- Fact-table column order (§1): PASS for the education year/district/school prefix and exact authored/contract order. The block-group FK and Boolean flag follow the sibling crosswalk layout; their placement does not change values or joins.
- Forbidden columns absent (§11/§12): PASS — no topic/detail_level, names, district Census linkage attributes, or block GEOIDs. block_group_geoid is the contracted natural geography FK, not a descriptive crosswalk attribute.
- Canonical column vocabulary (§16): PASS — canonical grade codes and pct_of_denominator names; count/share units agree with the tract sibling.
- Shared categorical utilities (§10a): N/A to raw-grade normalization — grades are generated directly from canonical `_levels.GRADES` and validated zone bounds; no raw grade aliases or academic subject labels are recoded. Exhaustive output vocabulary is correct.
- Tidy long format (§9): PASS — one school/grade/block-group row; no grade/year columns encoding categories.
- FK keys present in dimension tables (§13): PASS — zero unmatched keys, including composite school keys.
- Contract-driven API semantics: PASS — natural grain, independently filterable grade/level categories, composite school joins, block-group join, key metric, and non-additive denominator/grade warnings are coherent. Topic is still unapproved and explorer=false; this audit does not approve or publish it.
- Standards compliance: PASS for accuracy — types, identifier widths, zeros, suppression absence, NULL meanings, layout, source preservation, quality gates, and accounting agree. Generic pre-export helper calls are not used here; the end-of-run contract validator enforces the relevant checks with no warnings. No accuracy defect results from that implementation choice.

Every value comparison below is exact, including floating values and NULL positions; no tolerance was needed in the observed result:

| Reconstructed field | Result across all gold rows |
| --- | --- |
| zone_level | 0 mismatches |
| num_population / num_block_group_population | 0 mismatches; maximum absolute difference 0 |
| num_households / num_block_group_households | 0 mismatches; maximum absolute difference 0 |
| pct_of_block_group_population | 0 mismatches; maximum absolute difference 0 |
| pct_of_block_group_households | 0 mismatches; maximum absolute difference 0 |
| pct_of_block_group_area | 0 mismatches; maximum absolute difference 0 |
| pct_of_zone_population | 0 mismatches; maximum absolute difference 0 |
| is_largest_zone_for_block_group | 0 mismatches |

Gold NULL counts are 185 population shares, 217 household shares, and 43 land shares, exactly matching zero population/household/land denominators. Counts and zone shares have no NULLs. All 91,303 represented block-group/grade groups have exactly one largest-zone flag, reproduced using population, allocated land, then ascending district and school codes.

### Field-level lineage

| Gold fields | Source and disposition |
| --- | --- |
| year | Documented 2027 zone-school-year constant; Census counts remain explicitly 2020 weights |
| district_code, school_code | Validated zones keys, preserved; same-school polygons unioned at the grade |
| zone_level | Level of contributing zone rows, lower level if needed; independently reproduced |
| grade_level | Inclusive canonical expansion of each zone's grade_low/grade_high |
| block_group_geoid | First 12 characters of state+county+tract+block; preserved leading zeros |
| num_population | Bronze P1_001N through the verified block layer, apportioned in whole persons and aggregated |
| num_block_group_population | P1_001N summed over every block of the group; agrees with dimension |
| num_households | Bronze H1_002N apportioned independently with the same block weights in whole households |
| num_block_group_households | H1_002N summed over every block of the group; agrees with dimension |
| pct_of_block_group_population / households | Allocated numerator divided by matching full block-group denominator; NULL at denominator zero |
| pct_of_block_group_area | Block land_area_m2 × allocation weights summed, divided by full block-group land; NULL at zero land |
| pct_of_zone_population | Allocated population divided by the school's total at that grade |
| is_largest_zone_for_block_group | Deterministic rank within block group/grade by population, land, district, school |

## Spot Checks

### Check 1: Split-block household allocation and block-group collapse

- Bronze: `data/bronze/education/school_zones/school_attendance_zone_block_groups/dec_pl_2020_block_households_009.json`, block `130099701011004`, H1_002N=100. Population bronze P1_001N=229. Independently intersected zones for district 605, grade k, schools 0302/0303 give allocation weights 0.05924011835273947 and 0.9407598816472605.
- Transform path: household reader and block alignment -> tract sibling district_rows / largest-remainder apportionment -> block-group aggregation -> household total join and share formula.
- Gold: block allocations are 14/215 persons and 6/94 households, each exactly conserving its source total. After aggregation, block group `130099701011` has 0302: 23 persons, 6 households, and 0303: 1,423 persons, 550 households. Full group totals are 1,446 people and 556 households. Household shares are 6/556=0.01079136690647482 and 550/556=0.9892086330935251; they sum to 1. Population shares sum to 1. The independent aggregation and every final value match.
- Result: MATCH — split and aggregated; illustrates why household rather than population shares weight household income.

### Check 2: Full block group preserved in a zone

- Bronze: county 009 household JSON, all blocks in group `130099701022`, sums to 325 households; independent P1_001N sum is 725 people. Their independently assigned zone is district 605 / school 0302 / grade k.
- Transform path: point/split assignment followed by block-group aggregation and total joins.
- Gold: num_population=725, num_block_group_population=725; num_households=325, num_block_group_households=325; population, household, and area shares all 1.0; pct_of_zone_population=0.027483983471700973; largest flag true.
- Result: MATCH — aggregated from source blocks without loss.

### Check 3: People with no households remain people-only contributions

- Bronze: county 001 household JSON, block `130019501001000`, H1_002N=0; population source=12. Independent spatial assignment gives district 601 / school 0195 / grade 06 the 12 people and zero households.
- Transform path: independently apportioned extra household count follows the same weights as population; no household-derived population default.
- Gold: group `130019501001` aggregates to 1,133 people and 470 households, matching complete independent constituent-block sums; both group shares are 1.0. This particular block contributes 12 and 0 to those totals.
- Result: MATCH — zero household count does not discard residents or fabricate households.

### Check 4: Deliberately unzoned gap

- Bronze: county 009 household JSON, block `130099704005013`, 13 households and 23 source people. At district 605 / grade k its interior point is in the reconstructed substantive gap; independent gap weight=1.0.
- Transform path: substantive-gap competitor participates in allocation; its column is excluded from school aggregation.
- Gold: these 23 people and 13 households contribute to no school row at this grade. Independent gap allocation and the exhaustive final-output reconciliation confirm the disposition.
- Result: MATCH — intentional exclusion, consistent with documented incomplete zone coverage.

### Check 5: Sliver filter

- Bronze/input: county 013 household source and block/zone geometry produce district 607 / school 0189 / grade k / group `130131801071` with zero people, zero households, and 6,543.963993771732 allocated square metres out of 9,969,528 block-group land square metres.
- Transform path: sibling build's zero-population plus land-share<0.001 filter.
- Gold: absent; independently computed land share=0.0006563965710083498. Counts are zero, so removal loses neither people nor households. This is one of exactly 5,444 reproduced removals.
- Result: MATCH — justified filtered group.

## Notes

- No required transform fixes and no unresolved accuracy findings.
- The household weights consumed by school_zone_income are verified end to end. Its household_shares function selects pct_of_block_group_households when the 2020 household denominator is positive and explicitly falls back to population share for zero-household groups. NULL household shares in those groups are intentional. This report does not independently audit ACS income estimates.
- Boundary accuracy, incomplete district coverage, Census disclosure-avoidance noise, area-uniform allocation assumptions, and post-2020 growth remain documented source/model limitations. This audit verifies faithful implementation and output using the validated zone and reference inputs; it does not re-research every district's original zone publication.
- Only this review report was written. Gold, bronze, transform, contracts, validation output, approval state, and approved tract output were not modified.
