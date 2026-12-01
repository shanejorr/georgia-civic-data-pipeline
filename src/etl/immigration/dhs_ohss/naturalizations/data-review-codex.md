# Data Review: naturalizations

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The current gold output faithfully preserves Georgia's FY2015-FY2024 OHSS naturalization totals and the FY2024 country- and region-of-birth breakdowns; exhaustive row accounting, categorical reconciliation, formula recomputation, and direct workbook-to-Parquet traces found no correctness defect.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the official bronze freshness gate passes for the sole workbook; its SHA-256 is `84e28f282ac7f6e373a8b87669cd6fb1b054e02139031c2d712fb4f2e5fcd6f6`. The transform mtime (`2026-09-24T03:04:09.827305+00:00`) precedes the manifest (`2026-09-24T03:04:19.974982+00:00`), the contract was emitted immediately afterward, and validation is newer (`2026-09-24T03:06:41.556504+00:00`).
- Outcome: all 45 gold rows are accounted for. The ledger is 737 modeled bronze observations - 550 non-Georgia Table 23 observations - 2 duplicate supplemental totals - 140 rows collapsed by the documented 168-country-to-28-served-value aggregation = 45 gold rows.

## Files Reviewed

- Transform: `src/etl/immigration/dhs_ohss/naturalizations/transform.py`
- Contract: `contracts/immigration/naturalizations.odcs.yaml`
- Bronze files: `data/bronze/immigration/dhs_ohss/naturalizations/2026_0604_ohss_yearbook_naturalizations_fy2024.xlsx` (all nine sheet names inventoried; `Table 23` and `NATZSuppTable1` inspected directly), plus `_provenance.md` and `bronze-data-structure.md`
- Gold files: 10 `states.parquet` files under `data/gold/immigration/naturalizations/year=2015/` through `year=2024/`
- Manifest: `data/gold/immigration/naturalizations/_transform_manifest.json`
- Validation report: `data/gold/immigration/naturalizations/_validation.json`
- Supporting code/docs: `src/etl/immigration/dhs_ohss/_countries.py`, `src/etl/immigration/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the required ETL/review standards skills

## Contract Verification

- Schema/parquet column match: PASS — every Parquet file has exactly `year` (Int32), `county_fips` (String), `country_of_birth` (String), `region_of_birth` (String), `num_naturalizations` (Int64), in contract order.
- Column roles and grain: PASS — roles are `year`, `fk_county`, two categoricals, and one metric; the declared grain `year, county_fips, country_of_birth, region_of_birth` has zero duplicate groups in the 45-row output.
- Metric units and derived quality checks: PASS — `num_naturalizations` is the sole key metric with `unit: count`; the derived non-negative check and authored never-NULL/rounded-to-ten checks match the OHSS count semantics.
- Categorical enums: PASS — contract enums exactly equal actual gold distinct values: 29 `country_of_birth` values including `all`, and 8 `region_of_birth` values including `all`. Manifest-produced non-total values exactly equal actual non-total gold values.
- Detail levels and layout metadata: PASS — `states` only, default `states`, partition column `year`, path `immigration/naturalizations/year={year}/{detail}.parquet`, and actual layout of one `states.parquet` per FY2015-FY2024 agree.
- Foreign-key descriptors: PASS — `county_fips` correctly targets the global counties dimension; it is NULL on all 45 statewide rows, as both the domain convention and an authored quality check require.
- Schema hash/version consistency: PASS — stored and independently recomputed schema hashes both equal `e1d4799e39bb4084ba1bd663aba586027dba54c40e3d6d1d940d7a9d5467d0fc`; version `1.0.0`, status `active`, year range `2015-2024`, and available years are coherent for this unapproved new topic.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-24T03:04:19.974982+00:00`; validation `2026-09-24T03:06:41.556504+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 20 checks pass, including `contract_parquet_schema`, `grain_uniqueness`, all 13 contract quality checks, `foreign_keys`, `canonical_vocabulary`, geography nulling, and disclosure control.
- Validator warnings explained: N/A — validation reports 20 passes, 0 failures, and 0 warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce statewide-only geography, non-crossing country/region axes, complete paired breakdowns, equality of `unknown` on both axes, multiples of ten, no NULL counts, exact Table 23 totals, and source-rounding-tolerant country/region reconciliation. No additional cross-column invariant is evident from the source shape.

## Manifest Verification

- Files processed coverage: PASS — the only non-document bronze file appears for both in-scope sheets. Table 23 covers FY2015-FY2024, Supplemental Table 1 covers FY2024, and all seven excluded workbook sheets have explicit out-of-scope dispositions (national, CBSA, or demographic tables).
- Categorical and recode coverage: PASS — `country_of_birth` records all 168 observed country labels with 168 map entries and zero unmapped values; `region_of_birth` records all 7 observed region labels with 7 map entries and zero unmapped values. Every meaningful named-country mapping is semantically correct, `Unknown -> unknown`, and all deliberately unserved countries (including the country Georgia and the United States) map to the documented `other` bucket.
- Row-count reconciliation: PASS — FY2015-FY2023 each have 56 Table 23 source observations, 55 documented non-Georgia filters, and 1 gold row. FY2024 has those 56 plus 177 supplemental Georgia cells; after 57 explicit filters and the 168-to-28 country grouping, it has 36 gold rows. Manifest `total_gold: 45` equals the actual Parquet count.
- Metric stats sanity: PASS — actual values and manifest stats agree: one non-NULL total in each FY2015-FY2023, 36 non-NULL values in FY2024, overall range 70-28,440, zero NULLs, no negatives, and every value is a multiple of 10.

## Row and Join Accounting

- Bronze file/year disposition: PASS — `Table 23` contributes Georgia's ten published fiscal-year totals. `NATZSuppTable1` contributes FY2024's 168 country cells and 7 region cells; its two `Total` cells are validation-only duplicates of Table 23. Non-Georgia state/territory cells, national totals, CBSA sheets, and demographic/national sheets are validly outside the Georgia statewide fact scope.
- Filter accounting: PASS — Table 23 removes exactly 55 non-Georgia rows for each of 10 fiscal years (550 modeled observations). Supplemental Table 1 removes exactly the REGION and COUNTRY `Total` rows (2); both contain 24,790 and are cross-checks of the Table 23 Georgia FY2024 total.
- Join accounting: N/A — the transform performs no merge or join, so there is no join cardinality or unmatched-key risk.
- Deduplication accounting: PASS — the assembled pre-dedup frame has 45 rows and zero duplicate natural-key groups; the explicit `source_rank` safety-net dedup retains all 45 rows.
- Aggregation/unpivot accounting: PASS — Table 23 unpivots 10 fiscal-year columns from the Georgia row into 10 rows. Supplemental country data collapse 168 source cells into 28 served values (27 single-cell named/unknown rows plus `other`, which combines 141 cells); 7 region cells pass through one-to-one. Independent recomputation gives `other = 6,290` from 141 cells, including 21 rounded zeros.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksum/inventory, gold partitions, manifest, contract, and validation form one current run.
- Contract freshness: PASS — contract mtime (`2026-09-24T03:04:20.022144+00:00`) follows the manifest and gold writes by milliseconds; schema/order/enums match Parquet and there is no `_metadata.json` dependency.
- Year coverage: PASS — FY2015-FY2024 are present with no gaps or unexpected years; country and region breakdowns correctly exist only in FY2024.
- Row preservation: PASS — the complete 737 -> 45 ledger reconciles exactly, with every loss attributable to a documented Georgia-scope filter, duplicate-total exclusion, or the explicit `other` aggregation.
- Column coverage: PASS — every classified fact field has lineage: `year` comes from Table 23 fiscal-year headers or the supplemental title; `county_fips` is the documented NULL statewide constant; `country_of_birth` and `region_of_birth` come from strict source-label maps or documented `all` constants; `num_naturalizations` comes from the Georgia cells, except `other`, which is the documented sum of source cells. No gold value lacks source or standards provenance.
- Recode accuracy: PASS — all 168 country mappings and all 7 region mappings were reviewed. The source's top 20 Georgia naturalization countries all remain individually served; comma-inverted labels such as `China, People's Republic -> china` and `Korea, South -> south_korea` preserve meaning.
- Asian-family demographic recodes (§5b): N/A — the topic has no demographic/race axis.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column or demographic normalization.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — `year`, `county_fips`, `country_of_birth`, `region_of_birth`, `num_naturalizations`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet; `detail_level` is encoded by `states.parquet`.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the sole count uses the canonical `num_naturalizations` form and the validator reports no vocabulary violation.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither `grade_level` nor `subject` exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — fiscal years were unpivoted; country and region are row categoricals.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): N/A — there are no populated FK values; `county_fips` is intentionally NULL for every statewide row, and the validator confirms no populated county key requires resolution.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — both axes are independently filterable and marked with `all` totals; the key metric is explicit; `usage` correctly instructs consumers to pin the unused axis to `all`; no country-region cross rows exist.
- Standards compliance (catch-all for §1-§16 items not enumerated above): PASS — one measure family, fiscal-year semantics, source rounding, zero semantics (`zero_is_real: false`), state-only geography, no source suppression, no §4b masks, strict mappings, explicit filter logs, and final manifest statistics all match the governing standards.

## Spot Checks

### Check 1

- Bronze: `Table 23!B18` (Georgia, FY2015) = 20,790.
- Transform path: `read_table23()` / wide-to-long unpivot at `src/etl/immigration/dhs_ohss/naturalizations/transform.py:476`.
- Gold: `year=2015, county_fips=NULL, country_of_birth=all, region_of_birth=all, num_naturalizations=20790`.
- Result: MATCH

### Check 2

- Bronze: `NATZSuppTable1!M89` (India, Georgia column, FY2024) = 2,520.
- Transform path: strict country mapping and grouping in `serve_countries()` at `src/etl/immigration/dhs_ohss/naturalizations/transform.py:640`.
- Gold: `year=2024, country_of_birth=india, region_of_birth=all, num_naturalizations=2520`.
- Result: MATCH

### Check 3

- Bronze: `NATZSuppTable1!M12` (North America region, Georgia column, FY2024) = 7,360.
- Transform path: strict region mapping in `serve_regions()` at `src/etl/immigration/dhs_ohss/naturalizations/transform.py:703`.
- Gold: `year=2024, country_of_birth=all, region_of_birth=north_america, num_naturalizations=7360`.
- Result: MATCH

### Check 4

- Bronze: all 141 country cells mapped to `other` sum to 6,290; they include `NATZSuppTable1!M77` (country Georgia) = 20, `M176` (United States) = 20, and `M184` (`All other countries2`) = 70. Twenty-one contributing cells are rounded zeroes.
- Transform path: `served_country_map()` followed by `group_by("country_of_birth").sum()` in `serve_countries()` at `src/etl/immigration/dhs_ohss/naturalizations/transform.py:640`.
- Gold: `year=2024, country_of_birth=other, region_of_birth=all, num_naturalizations=6290`.
- Result: MATCH

### Check 5

- Bronze: `Table 23!K8` (Alabama, FY2024) = 3,100 and `Table 23!K7` (national Total, FY2024) = 818,570 are outside Georgia's state-level scope.
- Transform path: the `label == Georgia` filter and 55-row-per-year manifest accounting in `read_table23()` at `src/etl/immigration/dhs_ohss/naturalizations/transform.py:506`.
- Gold: neither source geography is emitted; the only FY2024 `all/all` row is Georgia's `Table 23!K18` value 24,790.
- Result: MATCH

### Check 6

- Bronze: Supplemental REGION `Total` (`NATZSuppTable1!M8`) and COUNTRY `Total` (`NATZSuppTable1!M17`) both equal 24,790; Table 23 Georgia FY2024 (`Table 23!K18`) also equals 24,790.
- Transform path: totals are asserted and explicitly filtered in `read_supp_table1()` at `src/etl/immigration/dhs_ohss/naturalizations/transform.py:730`; Table 23 remains the series of record.
- Gold: exactly one `year=2024, country_of_birth=all, region_of_birth=all` row with 24,790.
- Result: MATCH

## Notes

- This source has one workbook/schema era, no joins, no demographic axis, no suppression markers, and no known-bad-value masks. The one collapsed-row formula (`other`) was independently recomputed from all 141 contributing bronze cells.
- Existing peer-review reports were deliberately not read; this report is an independent audit.
