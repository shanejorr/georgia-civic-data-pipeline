# Data Review: workers_by_citizenship

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 78,400 gold rows and both metric values reconcile exactly to the 20 current bronze files after the documented SDU exclusions and five-row citizenship unpivot; no accuracy defects were found.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 20 bronze checksums match `bronze-data-structure.md`; the latest bronze file predates the current transform, the transform predates the manifest (`2026-09-23T19:47:10.657601+00:00`), and the passing validation report postdates it (`2026-09-23T19:48:27.647052+00:00`).
- Independent accounting result: reconstructed 78,400 rows directly from raw JSON plus the standard-district dimension; gold had 78,400 rows, with 0 missing keys, 0 extra keys, and 0 estimate/MOE mismatches.

## Files Reviewed

- Transform: `src/etl/census/acs/workers_by_citizenship/transform.py`
- Contract: `contracts/census/workers_by_citizenship.odcs.yaml`
- Bronze files: all 20 `acs5_{2020..2024}_{states,counties,districts,tracts}_b1.json` files (15,690 source geography rows), plus `_provenance.md`
- Gold files: all 20 Parquet files under `data/gold/census/workers_by_citizenship/year=2020..2024/` (four detail files per year)
- Manifest: `data/gold/census/workers_by_citizenship/_transform_manifest.json`
- Validation report: `data/gold/census/workers_by_citizenship/_validation.json`
- Supporting docs: `data/bronze/census/acs/workers_by_citizenship/bronze-data-structure.md`, `src/etl/census/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the data-cleaning standards/checklist, and the shared ACS helpers in `src/etl/census/acs/_acs.py` and `_nativity.py`

## Contract Verification

- Schema/parquet column match: PASS — all 20 Parquet files have exactly `year, county_fips, district_code, tract_geoid, citizenship_status, workers_count, workers_count_moe` in contract order, with dtypes `Int32, String, String, String, String, Int64, Int64`.
- Column roles and grain: PASS — roles are `year`, three geography FKs, one categorical, and two metrics; the natural grain is `year + county_fips + district_code + tract_geoid + citizenship_status`, with 0 duplicate tuples.
- Metric units and derived quality checks: PASS — `workers_count` and its published 90% MOE both use count units and non-negative checks; `workers_count` is the sole key metric, correctly without rate/average components.
- Categorical enums: PASS — the contract enum, manifest output, and actual gold values all equal `{all, native, foreign_born, naturalized, noncitizen}`. The labels are an explicitly documented hierarchy, not a summable partition.
- Detail levels and layout metadata: PASS — states, counties, districts, and tracts exist for every vintage; `default_detail=counties`, `partition_columns=[year]`, and `census/workers_by_citizenship/year={year}/{detail}.parquet` match the files.
- Foreign-key descriptors: PASS — descriptors target counties, standard education districts, and tracts on their natural keys; validation resolved all 159 county, 180 district, and 2,796 tract keys.
- Schema hash/version consistency: PASS — independently recomputed hash `0451f993b73350744803d8ad870e6db416c8164907f33561063e3da92841a437` matches the contract; version `1.0.0`, year range `2020-2024`, and available years are coherent with this initial schema and current layout.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-09-23T19:48:27.647052+00:00` is later than manifest generation; `passed=true` with 26 passes, 0 failures, and 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema/order/types, grain uniqueness, all 11 contract SQL checks, all three FK families, canonical vocabulary, and geography nulling passed.
- Validator warnings explained: N/A — the report contains no warnings and both metrics are non-NULL in every year.
- §15b quality-check coverage (cross-column invariants authored): PASS — the contract enforces both citizenship hierarchy equations, five category rows per geography, estimate/MOE co-presence for this no-sentinel era, county-to-state and tract-to-state count reconciliation, and the one-geography-FK structural rule. This topic performs no derived metric aggregation; MOEs are published cell values.

## Manifest Verification

- Files processed coverage: PASS — the 20 manifest entries exactly match the 20 current data JSON files; recorded rows and columns match the files, with no missing or extra source file.
- Categorical and recode coverage: PASS — all five pinned variable ids are seen and mapped semantically: `001 -> all`, `002 -> native`, `003 -> foreign_born`, `004 -> naturalized`, and `005 -> noncitizen`; `unmapped_count=0` and actual gold has only those five values.
- Row-count reconciliation: PASS — each year has 3,138 raw geography rows; two unmatched SDU rows are explicitly filtered, leaving 3,136 geographies, then the five citizenship cells expand exactly to 15,680 gold rows. Across five years this is 15,690 bronze rows, 10 explicitly filtered source rows, and 78,400 gold rows.
- Metric stats sanity: PASS — manifest statistics exactly match current Parquet. `workers_count` ranges from 0 to 5,149,633; `workers_count_moe` ranges from 1 to 15,850; neither metric has NULLs or negative values, and no era-scale discontinuity appears.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every data JSON is processed once. `_provenance.md` and `bronze-data-structure.md` are documentation and are correctly outside the `*.json` ingestion glob.
- Filter accounting: PASS — every district file contains 182 unique SDUs; `00003` (Fort Stewart) and `99999` (Remainder of Georgia) lack GCD standard-district keys and are deliberately removed before unpivot. The manifest records 2 removals per year, 10 total.
- Join accounting: PASS — the standard-district lookup has 180 rows, 180 unique Census SDUs, and 180 unique GCD district codes. Each annual left side has 182 unique SDUs: 180 match once, exactly the two documented codes are unmatched, and no row multiplies. There are no other data joins.
- Deduplication accounting: PASS — independent reconstruction found no duplicate natural key before dedup, gold has no duplicate grain tuple, and the explicit dedup safety step removes no row.
- Aggregation/unpivot accounting: PASS — no bronze rows collapse and no metric is derived. Each retained geography row becomes exactly five category rows. Both published hierarchy formulas hold for all 15,680 year-geography groups (0 mismatches), and county/tract sums match state values for every year/status pair.

| Detail level | Bronze rows/year | Intentional filters/year | Retained geographies/year | Gold rows/year |
|---|---:|---:|---:|---:|
| State | 1 | 0 | 1 | 5 |
| County | 159 | 0 | 159 | 795 |
| District | 182 | 2 | 180 | 900 |
| Tract | 2,796 | 0 | 2,796 | 13,980 |
| **Total** | **3,138** | **2** | **3,136** | **15,680** |

## Reconciliation Checks

- Artifact freshness: PASS — bronze inventory/checksums, transform mtime, contract, manifest, validation report, and gold partitions are mutually current.
- Contract freshness: PASS — the contract postdates the manifest by the expected emit interval, matches `_contract_columns()` and all Parquet schemas, and has no `_metadata.json` dependency.
- Year coverage: PASS — exactly vintages 2020, 2021, 2022, 2023, and 2024 occur at all four detail levels; there are no gaps or unexpected years.
- Row preservation: PASS — exhaustive independent source-to-gold comparison found 78,400 expected and actual rows, with 0 missing, 0 extra, and 0 metric-value mismatches after the 10 documented source-row filters.
- Column coverage: PASS — filename vintage feeds `year`; geography components feed the correct single FK; all ten B08111 estimate/MOE columns feed the two metrics across five statuses; `NAME` is correctly excluded as a dimension attribute and raw geography components are not duplicated in the fact table.
- Recode accuracy: PASS — every map entry agrees with the pinned Census B08111 label, and the retained `foreign_born` subtotal is faithfully identified as a hierarchy node rather than presented as an exclusive category.
- Asian-family demographic recodes (§5b): N/A — there is no race or demographic axis.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — `citizenship_status` is a topic categorical with a source-published hierarchy, explicitly documented and quality-checked; it is not the shared demographic FK.
- Demographic collision aggregation before dedup (§5): N/A — there is no demographic normalization or alias collision.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is year, the three Census geography FKs, `citizenship_status`, then the two metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in any Parquet file.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the contract-driven vocabulary validator passed; no forbidden variant is present.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — the topic has neither grade nor subject.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — the five source cell pairs are unpivoted into one `citizenship_status` column plus estimate/MOE metrics.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all populated county, district, and tract keys resolve; no school or demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — `workers_count` is the key metric, `citizenship_status` is the filterable grain contributor with total `all`, county is the safe default detail, and all joins derive from contract FKs.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs retain leading zeros, source zeros remain real values, no suppression sentinel survives, counts are typed and non-negative, one measure family is present, and current gold is fully traceable to bronze.

## Spot Checks

### Check 1: Global maximum count and hierarchy formula

- Bronze: `acs5_2024_states_b1.json`, first data row, Georgia: `B08111_001E=5,149,633`, `002E=4,387,650`, `003E=761,983`, `004E=380,769`, `005E=381,214`; both `4,387,650 + 761,983 = 5,149,633` and `380,769 + 381,214 = 761,983`.
- Transform path: `transform_file()` and `CITIZENSHIP_BY_CELL`, `transform.py:139-160,350-393`.
- Gold: `year=2024/states.parquet` has `citizenship_status=all`, `workers_count=5,149,633`, `workers_count_moe=15,028`, with all four child rows matching source.
- Result: MATCH

### Check 2: Ordinary latest-era county row

- Bronze: `acs5_2024_counties_b1.json`, data row 67, Gwinnett County (`state=13`, `county=135`): `B08111_003E=165,270`, `B08111_003M=4,097`.
- Transform path: county FIPS assembly plus cell `003 -> foreign_born`, `transform.py:350-393`.
- Gold: `year=2024/counties.parquet`, `county_fips=13135`, `citizenship_status=foreign_born`: `workers_count=165,270`, `workers_count_moe=4,097`.
- Result: MATCH

### Check 3: Published zero retained, not suppressed

- Bronze: `acs5_2024_counties_b1.json`, data row 24, Charlton County (`13049`): `B08111_003E=0`, `B08111_003M=23`.
- Transform path: strict numeric cast, ACS sentinel threshold gate, and unpivot, `transform.py:350-393`; zero does not meet the negative annotation threshold.
- Gold: `year=2024/counties.parquet`, `county_fips=13049`, `citizenship_status=foreign_born`: `workers_count=0`, `workers_count_moe=23`.
- Result: MATCH

### Check 4: Tract GEOID and metric preservation

- Bronze: `acs5_2022_tracts_b1.json`, data row 1, Appling tract components `13 + 001 + 950100`; `B08111_004E=40`, `B08111_004M=39`.
- Transform path: tract GEOID assembly plus cell `004 -> naturalized`, `transform.py:350-393`.
- Gold: `year=2022/tracts.parquet`, `tract_geoid=13001950100`, `citizenship_status=naturalized`: `workers_count=40`, `workers_count_moe=39`.
- Result: MATCH

### Check 5: District lookup enrichment

- Bronze: `acs5_2023_districts_b1.json`, data row 1, Troup County School District, SDU `00001`: `B08111_005E=1,202`, `B08111_005M=264`.
- Transform path: standard-district mapping at `transform.py:365-367`, then cell `005 -> noncitizen` at `transform.py:369-393`.
- Gold: `year=2023/districts.parquet`, mapped `district_code=741`, `citizenship_status=noncitizen`: `workers_count=1,202`, `workers_count_moe=264`.
- Result: MATCH

### Check 6: Intentional filter disposition

- Bronze: `acs5_2024_districts_b1.json` contains Fort Stewart SDU `00003` (`B08111_001E=4,940`) and Remainder of Georgia SDU `99999` (`B08111_001E=9,192`); neither has a standard GCD district key. The same two codes occur once in every vintage.
- Transform path: `transform.py:365-367` invokes the uniqueness-checked standard-district lookup, which logs and records unmatched SDUs before unpivot.
- Gold: neither source-only SDU can appear as a `district_code`; the manifest records exactly two filtered source rows per year, and all 180 mapped districts remain.
- Result: MATCH

### Check 7: MOE extrema

- Bronze: `acs5_2023_states_b1.json`, Georgia native workers (`B08111_002M=15,850`, global maximum MOE); `acs5_2023_tracts_b1.json`, data row 2,110, Laurens tract `13175950100` (`B08111_003M=1`, global minimum MOE).
- Transform path: published integer MOEs are cast, sentinel-checked, and carried without formula or aggregation at `transform.py:350-393`.
- Gold: the corresponding state `native` and tract `foreign_born` rows retain MOEs 15,850 and 1 respectively; exhaustive comparison found no MOE mismatch anywhere.
- Result: MATCH

## Notes

- The bronze structure report proposed dropping the published `foreign_born` subtotal and using four exclusive values. The transform deliberately follows the shared Census nativity vocabulary instead, retaining all five published B08111 cells as a documented two-level hierarchy. This is accurate because both source identities hold in every geography and the contract explicitly warns consumers not to sum the axis.
- Manifest `total_filtered=0` is expected for an expanding transform because gold rows outnumber bronze rows. The additive provenance fields carry the meaningful value: `total_filtered_explicit=10`, representing two pre-unpivot SDU rows in each of five years.
- There are no collapsed-row formulas to recompute: every estimate and MOE is published directly. The applicable formula checks are the source hierarchy identities and geographic additivity; both were exhaustively verified with zero mismatches.
