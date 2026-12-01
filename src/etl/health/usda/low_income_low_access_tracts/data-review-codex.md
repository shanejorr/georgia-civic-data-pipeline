# Data Review: low_income_low_access_tracts

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction from all Georgia SRAM tract records exactly matches all 23,608 gold rows and all three metrics, including county/state rollups and zero-population NULLs. No transformation accuracy defect was found.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, restricted to this shared source's LILA-tract population family.
- Artifact freshness: FRESH — both profiled bronze checksums match, all six processed data/lookup members are accounted for, current code/schema match gold, and validation follows the manifest.
- Method: Read the actual archive without extracting files. Used Polars `scan_csv(..., infer_schema_length=0, encoding="utf8-lossy")`, projected 7/27 General columns and 16/135 columns per distance member, and filtered `State == "Georgia"` before collection. Optimized plans showed both `PROJECT` and `SELECTION` inside each CSV scan. All 2,791 Georgia records in each member were reconciled; this was not a sample-only audit.
- Initial report written: 2026-10-28 at 12:59:13 UTC, about five minutes after the audit began; refined afterwards.

## Files Reviewed

- Transform: `src/etl/health/usda/low_income_low_access_tracts/transform.py`
- Shared reading/join logic: `src/etl/health/usda/_sram.py`
- Contract: `contracts/health/low_income_low_access_tracts.odcs.yaml`
- Bronze directory: `data/bronze/health/usda/food_access_sram/`, resolved through this topic's `bronze:` tracker entry.
- Actual bronze archive: `data/bronze/health/usda/food_access_sram/2025-sram-fara-data.zip`: General Tract Characteristics, Straight Line Distance and Driving Distance CSVs; their three Variable Lookup CSVs; `SRAM Read Me.txt`.
- Source documentation: `data/bronze/health/usda/food_access_sram/sram_reference_guide_2026-10-24.html`, `_provenance.md`, and `bronze-data-structure.md` in that directory.
- Gold: `data/gold/health/low_income_low_access_tracts/year=2025/{tracts,counties,states}.parquet` (all three files).
- Manifest: `data/gold/health/low_income_low_access_tracts/_transform_manifest.json`
- Validation report: `data/gold/health/low_income_low_access_tracts/_validation.json`
- Supporting standards/workflow: root `CLAUDE.md` / `AGENTS.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` G3, cleaning standards/checklist and bronze/transform/review/fix/full-pipeline skill instructions. Inspected relevant reader, transformer, contract emitter/reader and validator utilities and the counties/tracts dimensions.

## Contract Verification

- Schema/parquet column match: PASS — all three files match the eight contract properties in name, order and physical type. Order is `year`, `county_fips`, `tract_geoid`, `lila_definition`, `distance_method`, `num_population_in_lila_tracts`, `num_population`, `pct_population_in_lila_tracts`.
- Column roles and grain: PASS — year, two geography FKs, two categoricals and three metrics; primary-key positions describe `(year, county_fips, tract_geoid, lila_definition, distance_method)`. All natural keys are unique with NULL geography values treated as equal.
- Metric units and derived quality checks: PASS — numerator and denominator are Int64 `count` components; the sole headline metric is Float64 `proportion`. Nonnegative/range checks are emitted as SQL; shares are recomputed from counts on the 0–1 scale.
- Categorical enums: PASS — all four definitions and both methods exactly match transform declarations, manifest maps and actual gold. Both categoricals have no total and are declared `non_additive`, preventing their overlapping resident populations from being presented as additive categories.
- Detail levels and layout metadata: PASS — `counties`, `tracts`, `states`; default `counties`; only `year=2025`; year partitioning and `health/low_income_low_access_tracts/year={year}/{detail}.parquet` agree with disk and the `local_gold` layout. Only the row's geography key is populated; state rows have both NULL.
- Foreign-key descriptors: PASS — `county_fips -> counties.county_fips` and `tract_geoid -> tracts.tract_geoid` match dimensions with unique keys. No school/demographic FK applies.
- Schema hash/version consistency: PASS — independently projected `transform.COLUMNS` through the pure property/grain/hash functions; hash `415291844c0fae3319a6d5a0c646658a5e667daa13b5554a535893e91f666456` matches the contract. Contract ID `health.low_income_low_access_tracts`, version `1.0.0`, sub-topic `usda`, year range `2025-2025`.
- Source meaning: PASS — stored reference guide and lookup descriptions support the four definitions, straight-line/network methods, 2020 Census population, June 2025 stores and ACS 2020–24 income test. `year_meaning`, limitations and metric descriptions distinguish those vintages and explain that flagged tracts count every resident, and access is to any SNAP-authorized store rather than only supermarkets.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; timestamp `2026-10-28T12:54:58.560864+00:00` follows manifest `generated_at` `2026-10-28T12:54:58.350716+00:00`. Current topic/shared code predates these artifacts.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passing checks, 0 failures, 0 warnings. Independently re-executed the contract's 19 SQL assertions against current gold through the read-only quality-check function; all pass. Did not rerun the transform or rewrite validation artifacts.
- Validator warnings explained: N/A — none. Exactly 56 NULL shares are expected: seven zero-population tracts times four definitions times two methods.
- §15b quality-check coverage (cross-column invariants authored): PASS — authored checks cover numerator/denominator calculation, all-or-none tract numerators, NULL/count rules, constant place populations, tract-to-county and county-to-state sums, nested distance definitions, driving dominance, complete place/category coverage, state population, geography shape and release year. Source flags are additionally checked before reshaping.

## Manifest Verification

- Files processed coverage: PASS — three data members, each 84,119 rows, plus lookups of 27/135/135 fields match archive headers and manifest inventories. The reference guide and Read Me are documentation, not omitted fact inputs.
- Categorical and recode coverage: PASS — inspected all four definition mappings and both method mappings; independently verified all 159 county-name/FIPS pairs against the counties dimension. Every manifest categorical has `unmapped_count: 0`; observed gold values equal the manifest's produced values and contract enums.
- Row-count reconciliation: PASS — `total_gold: 23608` equals actual output. Two national distance members contribute 168,238 recorded bronze rows; 162,656 explicit out-of-Georgia exclusions leave 5,582 tract/method observations. Four definitions expand these to 22,328 tract rows; 1,272 county and eight state rows yield 23,608.
- Metric stats sanity: PASS — independently recomputed non-NULL/NULL counts, minima, maxima and rounded means; all match. Both counts have no NULLs. Population range 0–10,711,908; numerator 0–2,727,243; share 0–1 with 56 NULLs. No `read_loss` events are present.
- Accounting nuance: the shared tracker's legacy `total_filtered: 144630` is `168238 - 23608`, not the number of geographical exclusions. The explicit `state_not_georgia: 162656` and the reshape/aggregation ledger below give the actual flow; this difference does not indicate lost observations.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one 2025 snapshot and one schema era. Each of the three national data members contains 84,119 records; each retains exactly 2,791 Georgia tracts and excludes 81,328 other-state/DC records. The General table provides population and classification lookup data, so it is correctly recorded in `files_processed` without adding a third national observation population to `total_bronze`.
- Filter accounting: PASS — the only data-row exclusion is outside Georgia. The source state-name test and zero-padded GEOID prefix agree on every national record in all three members. No Georgia row is filtered. Seven zero-population tracts remain; five water-only dimension tracts have no source observations and are not fabricated into gold.
- Join accounting: PASS — General-to-distance keys are unique on both sides: each 2,791-by-2,791 join produces 2,791 rows, with zero left/right unmatched keys and zero county-name disagreements. The General-to-tract-dimension audit matches all 2,791 source tracts and every `POP2020`; the dimension has 2,796 unique keys, leaving exactly the five documented water-only keys. County matching is many-to-one against 159 unique dimension keys, retains 2,791 rows, has no unmatched or incorrectly named counties, and covers all 159 counties.
- Deduplication accounting: PASS — source tract keys have zero duplicates in each member; independently reconstructed final keys and actual gold both have zero duplicate groups. No observations require deduplication; `deduplicate_by_levels(..., sort_col="num_population")` is a no-op for this release, after the collision guard.
- Aggregation/unpivot accounting: PASS — one row per tract/method becomes four definition rows. County/state numerators sum flagged tracts' whole populations; denominators sum all tract populations, then shares are calculated. No row shares are averaged. All 1,272 county and eight state aggregates match independent bronze calculations exactly.

| Stage / source | Input rows | Kept / output rows | Disposition |
|---|---:|---:|---|
| General CSV | 84,119 | 2,791 | 81,328 outside Georgia; population/classification lookup |
| Straight Line CSV | 84,119 | 2,791 | 81,328 outside Georgia |
| Driving CSV | 84,119 | 2,791 | 81,328 outside Georgia |
| General enrichment, each method | 2,791 | 2,791 | 1:1; no unmatched or multiplication |
| Both methods concatenated | 5,582 | 5,582 | No overlap in method identity |
| Four LILA flags reshaped | 5,582 | 22,328 | Exactly four rows per tract/method |
| County aggregates | 22,328 | 1,272 additional | 159 counties × four definitions × two methods |
| State aggregates | 22,328 | 8 additional | One state × four definitions × two methods |
| Harmonize/deduplicate/null geography/export | 23,608 | 23,608 | No removals or metric changes |

The five source-absent dimension tracts are `13039990000`, `13051990000`, `13127990000`, `13179990000`, `13191990000`.

## Reconciliation Checks

- Artifact freshness: PASS — `check_bronze_freshness.py health usda low_income_low_access_tracts` reports both checksums matching and no unanalyzed files. ZIP SHA-256 `8e8ccda55aa478dd5907050249c28157d445568d242db8b5f85231b82c8afdbf`; guide SHA-256 `4f068d1dfeff68ae0e69fc0057da6ebae692284ce60ca64ae0f049f573f59f4f`.
- Contract freshness: PASS — authored schema hash matches, all current files match contract types/order, and validation follows emission. No `_metadata.json` dependency.
- Year coverage: PASS — only the 2025 store-list snapshot is present, as documented; no unsupported historical series or other partitions.
- Row preservation: PASS — null-safe full-key comparison of independently reconstructed expected data to gold found 0 missing keys, 0 extra keys and 0 duplicates. All 23,608 rows matched exactly for each of the three metrics, including NULL equality.
- Column coverage: PASS — every field in this topic's measure family has traceable disposition; see lineage table. Other shared-bronze metric families, household/subgroup data and the explicitly excluded `TractLOWI`-based counts are outside this topic and are not silently discarded LILA observations.
- Recode accuracy: PASS — four explicit flag-to-definition mappings, two member-prefix-to-method mappings and all 159 county mappings are correct. All eight LILA flag/method combinations contain only 0/1, never blank; each equals `LowIncomeTracts AND corresponding low-access flag` on every Georgia tract.
- Asian-family demographic recodes (§5b): N/A — no demographic values or race-specific measures are emitted by this topic.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic breakdown.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recodes/collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — exact eight-column order verified in every file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no labels, context fields or helper columns; `tract_geoid` is the required natural geography FK.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable health/count/share names conform; education-specific names do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject occurs.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — definitions and distance methods are row categoricals; the three metric columns are one measure family and its components.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — applicable county/tract FKs resolve; no education/demographic keys occur.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — separate geography keys, both categorical filters, metric-component roles, non-additivity and year meaning agree with actual rows. No live API or UI was exercised.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — correct string IDs/Int32 year/Int64 counts/Float64 share, real zero semantics, documented 0/0 NULLs, shared geography nulling, pre-export validation/null-spike check, post-dedup manifest statistics and final contract-driven validation. Source data contain no suppression markers requiring conversion in this family.

| Gold field | Bronze lineage / derivation | Disposition |
|---|---|---|
| `year` | Release/store-list year 2025, independently supported by archive/guide | Documented constant; distinct population/income vintages disclosed |
| `county_fips` | First five digits of `CensusTract20`, checked against `County20` and counties dimension | County aggregate key; NULL on tract/state rows |
| `tract_geoid` | `CensusTract20`, padded to 11 characters | Tract key preserved; NULL on county/state rows |
| `lila_definition` | The four `{SD,DD}_SRAM_LILATracts_*` column names | Explicit long-format definition mapping |
| `distance_method` | Straight Line / Driving archive member and `SD_SRAM_` / `DD_SRAM_` prefix | `straight_line` / `driving` |
| `num_population_in_lila_tracts` | General `POP2020` × the corresponding binary LILA flag | Whole tract population or zero; summed for county/state |
| `num_population` | General `POP2020` | Preserved on tracts; summed for county/state |
| `pct_population_in_lila_tracts` | Numerator / denominator after aggregation | Exact Float64 proportion; NULL when population is zero |

### State reconciliation by definition and method

Each state denominator is 10,711,908. Flag counts and population sums below were recomputed from actual bronze; all state metrics match gold exactly.

| Definition | Straight-line flagged tracts | Straight-line numerator | Driving flagged tracts | Driving numerator |
|---|---:|---:|---:|---:|
| `1_mile_urban_10_miles_rural` | 138 | 612,409 | 379 | 1,606,439 |
| `half_mile_urban_10_miles_rural` | 511 | 2,110,845 | 693 | 2,727,243 |
| `1_mile_urban_20_miles_rural` | 138 | 612,409 | 376 | 1,596,752 |
| `no_vehicle_half_mile_or_20_miles` | 139 | 597,612 | 257 | 1,082,527 |

The vehicle flag equals `LowIncomeTracts AND (HUNVFlag OR LATracts20)` on every Georgia row. No Georgia tract is flagged at 20 miles; driving maxima are 219 people and 15.73%, below 500 people or 33%. Thus the contract's explanation that only the no-vehicle component flags Georgia tracts is source-backed. Source low-access NULLs occur only on zero-population tracts: seven per mixed-distance flag, three per vehicle/20-mile flag; these checks do not replace the non-NULL published LILA flags with fabricated values.

## Spot Checks

### Check 1: Flagged tract and distance-method difference

- Bronze: General `CensusTract20=13007960200` (Baker), `POP2020=940`, `LowIncomeTracts=1`; Driving `LILATracts_1And10=1`, `LILATracts_1And20=0`; Straight Line main-definition flag is 0.
- Transform path: `read_tracts` (lines 884–917), `tract_rows` (1033–1076), `_with_share` (1023–1030), geography nulling (1138–1142).
- Gold: `tracts.parquet`, year 2025: driving main definition `(940, 940, 1.0)`; driving 1/20 `(0, 940, 0.0)`; straight-line main `(0, 940, 0.0)`; county key NULL.
- Result: MATCH — preserved and reshaped; neither method nor definition is conflated.

### Check 2: Vehicle-specific classification

- Bronze: General `13009970201` (Baldwin), `POP2020=3744`, `LowIncomeTracts=1`. Driving vehicle/HUNV flags are 1; straight-line vehicle/HUNV flags are 0. Both main-definition LILA flags are 1.
- Transform path: flag identities (920–955), definition mapping and population multiplication (1039–1075).
- Gold: vehicle-definition rows are `(3744, 3744, 1.0)` driving and `(0, 3744, 0.0)` straight-line. Main-definition rows are `(3744, 3744, 1.0)` for both methods.
- Result: MATCH — all four relevant rows retain the source distinctions.

### Check 3: Zero population with blank low-access fields

- Bronze: General `13029980000` (Bryan), `POP2020=0`; four LILA flags are 0; straight-line `LA1and10`, `LAhalfand10`, `LA1and20`, `LATractsVehicle_20`, `LATracts20` are blank.
- Transform path: strict nullable flag casts (902–913), flag checks (920–955), multiplication (1074–1075), denominator guard (1025–1029).
- Gold: all eight tract rows are retained with numerator 0, denominator 0, share NULL; seven such source tracts produce the full 56 expected NULLs.
- Result: MATCH — undefined proportions remain NULL; no zero-population observation or published LILA flag is lost.

### Check 4: Unflagged rural tract

- Bronze: `13163960300` (Jefferson), `POP2020=5808`, `Urban=0`; all four LILA flags are 0 in both distance members.
- Transform path: strict explicit mappings (1039–1053) and flag × population (1074–1075).
- Gold: all eight rows remain `(0, 5808, 0.0)`.
- Result: MATCH — a valid zero is preserved, not treated as missing or filtered.

### Check 5: County aggregation formula from six source tracts

- Bronze: Ben Hill (`13017`) tract populations are `2375 + 1600 + 4037 + 3656 + 1450 + 4076 = 17194`. Straight-line main flags select `13017960300` (4,037) and `13017960502` (4,076): numerator `8113`. Driving additionally flags `13017960400` (3,656): numerator `11769`.
- Transform path: `aggregate` (1079–1120), summing counts by county/definition/method before `_with_share`.
- Gold: county `13017`, main definition: straight-line `8113 / 17194 = 0.47185064557403744`; driving `11769 / 17194 = 0.6844829591718041`.
- Result: MATCH — concrete collapsed-row recomputation confirms count-weighted population shares, not the average of six tract flags.

### Check 6: Georgia aggregation

- Bronze: all 2,791 General populations sum to 10,711,908. Straight-line main-definition flagged populations sum to 612,409 (138 flagged tracts).
- Transform path: state `group_by`/sum (1092–1099), followed by share calculation (1101).
- Gold: `states.parquet`, main definition/straight-line: numerator 612,409, denominator 10,711,908, share `0.057170860690737825`; both geography keys NULL.
- Result: MATCH — all-state formula and geography handling are correct.

### Check 7: Negative trace for deliberately filtered source records

- Bronze: first national row in every data member is Alabama/Autauga County. General ID `1001020100` and distance-file ID `01001020100` identify the same tract after zero-padding.
- Transform path: `_sram.georgia_rows` (`src/etl/health/usda/_sram.py:344–408`) pads IDs, verifies state/prefix agreement and filters `State == "Georgia"`.
- Gold: tract `01001020100` is absent; all emitted tract keys begin `13`. This belongs to the 81,328 out-of-Georgia exclusions per data member.
- Result: MATCH — intentional geographical exclusion, with no Georgia row dropped.

## Notes

- Independent findings were formed without reading any Claude, Kimi or previous Codex review report.
- The artifacts were regenerated by concurrent work during the initial inspection (12:54:58 UTC), before the independent bronze-to-gold reconstruction. Final checks use that fresh generation; code, schema, counts and current gold reconcile. Recorded validation/manifest timestamps above refer to that generation.
- Only this report was created/updated. No transform, shared helper, contract, bronze, gold or validation artifact was edited or regenerated; no scratch extraction was used for the audit.
- This verdict addresses fidelity to the current, profiled USDA release. It does not certify the publisher's upstream modeling or the excluded `TractLOWI` family. No source-independent fact was substituted for published flags.
- The transform documents differing method defaults in consumers (enum-first straight-line versus alphabetical driving). Both methods are explicitly labeled, supported by bronze, and reconciled here; that presentation choice does not change stored values.
