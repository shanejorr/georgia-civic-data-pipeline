# Data Review: foreign_born_by_country_of_birth

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The two era-specific B05006 cell maps, 1:1 batch joins, documented exclusions, geography mapping, metrics, contract, validator, manifest, and 2,712,640 served rows reconcile to the current bronze data with no accuracy defect found.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 152 current bronze JSON checksums match `bronze-data-structure.md`; the manifest was generated at 2026-09-23T23:09:36.956576+00:00 and the passing validation report followed at 2026-09-23T23:10:39.612904+00:00.
- Scan discipline: gold checks used lazy Parquet scans with column projection and partition predicates; raw Census array-JSON checks used lazy DuckDB JSON relations that projected only required fields and applied `state = '13'` in the scan query before fetching rows.

## Files Reviewed

- Transform: `src/etl/census/acs/foreign_born_by_country_of_birth/transform.py`
- Shared ACS geography/join logic: `src/etl/census/acs/_acs.py`
- Contract: `contracts/census/foreign_born_by_country_of_birth.odcs.yaml`
- Bronze files: all 152 `acs5_2020_*.json` through `acs5_2024_*.json` files (7 batches per level in 2020–2021; 8 in 2022–2024), plus `_provenance.md` and `bronze-data-structure.md`
- Gold files: all 20 year/detail files, covering 2020–2024 and `states`, `counties`, `districts`, and `tracts`
- Manifest: `data/gold/census/foreign_born_by_country_of_birth/_transform_manifest.json`
- Validation report: `data/gold/census/foreign_born_by_country_of_birth/_validation.json`
- Supporting docs: `docs/contract-creation.md`, `docs/codex-review-contract.md`, `.claude/skills/data-cleaning-standards/code-review-checklist.md`, `AGENTS.md`, `CLAUDE.md`, and `src/etl/census/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — every one of the 20 Parquet files has, in order, `year`, the three Census geography FKs, four birthplace categoricals, `population_count`, and `population_count_moe`; the contract declares that exact sequence.
- Column roles and grain: PASS — year, nullable detail-specific geography FKs, four non-null categorical PK components, and two Int64 metrics agree across transform, contract, and Parquet. The natural grain has zero duplicate groups.
- Metric units and derived quality checks: PASS — both published values are non-negative count units; `population_count` is the sole key metric and `population_count_moe` is its same-cell uncertainty variant. Actual ranges are 0–1,222,749 and 1–12,758 with zero NULLs.
- Categorical enums: PASS — contract/manifest/gold agree on 7 region, 18 sub-region, 147 country (including `all`), and 8 country-detail values. All four manifest mappings have `unmapped_count: 0`.
- Detail levels and layout metadata: PASS — four observed detail filenames and five year partitions agree with `detail_levels`, `default_detail: counties`, `partition_columns: [year]`, and the path template.
- Foreign-key descriptors: PASS — descriptors target districts, counties, and tracts correctly; generic validation resolves all 180 district, 159 county, and 2,796 tract keys.
- Schema hash/version consistency: PASS — current contract version is 1.0.0 with schema hash `be44c147f2191c299bfd3ea5557e5d3dc272ac2ffa9dc5295699c3cc308c735a`; it was emitted in the current transform run and matches current Parquet.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-09-23T23:10:39.612904+00:00 is later than the manifest timestamp; `passed` is true with 26 pass, 0 fail, and 0 warning.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, grain uniqueness, all 21 contract quality checks, all three FK families, and canonical vocabulary passed.
- Validator warnings explained: N/A — the validation report contains no warnings, and the final data has no metric NULLs or null-rate spikes.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce region, country, sub-region, UK/China detail, Azores subset, hierarchy shape/parentage, era additions, rows per geography, metric completeness, county/tract additivity, and geography-FK exclusivity.

## Manifest Verification

- Files processed coverage: PASS — 152 current JSON files exactly equal the 152 manifest entries; all checksums pass and there are no unanalyzed files. Each year has the expected 1 state, 159 county, 182 SDU, and 2,796 tract source rows in every batch.
- Categorical and recode coverage: PASS — the manifest records all 286 distinct era-qualified source cell/label keys (167 old-era served cells plus 177 new-era served cells), with complete maps on all four categorical axes and no fallback/unmapped values.
- Row-count reconciliation: PASS — each year begins with 3,138 geography rows. Two unmatched SDUs are explicitly removed, leaving 3,136 geographies; these expand to 523,712 rows (`3,136 x 167`) in 2020–2021 and 555,072 (`3,136 x 177`) in 2022–2024, totaling exactly 2,712,640 actual and manifested gold rows.
- Metric stats sanity: PASS — actual lazy-scan ranges and null counts equal the manifest statistics; both metrics are non-negative Int64 values and every output value is a directly published estimate or MOE.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 152 source files are processed. The only cell excluded from each geography is the redundant B05006 Americas subtotal; all other 167/177 cells are served. No unexpected JSON file is ignored.
- Filter accounting: PASS — `filtered_explicit` accounts for 15,680 Americas cells (one for every retained geography across five years) plus 10 district source rows (SDUs `00003` and `99999`, two per year). The Americas count is reproducible from its two served children; the SDUs are outside the standard Georgia district dimension.
- Join accounting: PASS — projected Georgia-only scans found identical key sets and `NAME` values across every batch in all 20 year/level groups, matching the transform's 1:1 validated inner joins. The district lookup has 180 rows unique on both `district_census_id` and `district_code`; the 182 source SDUs have exactly two documented unmatched keys: Fort Stewart (`00003`) and Remainder of Georgia (`99999`). The sibling B05002 comparison covers all 3,138 source geographies per year before the district exclusion and reports only the documented born-at-sea chain in 2023–2024.
- Deduplication accounting: PASS — the pre-dedup collision assertion covers the full natural key, the source batches contain one row per geography key, and actual gold contains zero duplicate natural-key groups; the dedup safety net therefore collapses no observations.
- Aggregation/unpivot accounting: PASS — no source rows are aggregated and no metric is recomputed. Each retained wide geography row expands deterministically to 167 or 177 published estimate/MOE pairs. China and UK detail cells remain separate published cells; Portugal/Azores remains a documented parent/subset relationship.

## Reconciliation Checks

- Artifact freshness: PASS — all bronze checksums pass; manifest, contract, gold, and validation are from the same current run.
- Contract freshness: PASS — the emitted ODCS contract matches current transform output and gold and has no `_metadata.json` dependency.
- Year coverage: PASS — bronze, manifest, contract, and gold all cover 2020–2024 with no gap or extra year.
- Row preservation: PASS — the full row ledger balances: 3,138 geography rows/year, two documented SDU exclusions/year, one documented redundant cell exclusion per retained geography, then exact 167/177-cell expansion.
- Column coverage: PASS — filename year, all three geography key paths, every served B05006 estimate/MOE pair, and every hierarchy level have lineage; `NAME`, raw API geography components, and source cell IDs are correctly excluded as dimension/display or reshaping fields.
- Recode accuracy: PASS — cell IDs are resolved through the correct era-specific label map. The shifted India cell (`_059` before 2022, `_060` after), added Bhutan cell (`_059` from 2022), Burma relabel, `georgia_country`, residuals, and nested detail slugs agree with bronze labels and gold values.
- Asian-family demographic recodes (§5b): N/A — this is place of birth, not racial demographics.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — there is no demographic column. Birthplace hierarchy overlap is confined to explicit `all` totals; UK/China components are on a separate detail axis and Azores is documented as a subset.
- Demographic collision aggregation before dedup (§5): N/A — no demographic aliases or collisions exist.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, county/district/tract FKs, four categoricals, and two metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appear in Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the applicable Census names (`population_count`, geography FKs, and birthplace categoricals) are canonical and descriptive.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — B05006 cells are rows on four categorical axes, not columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 180 served district codes, 159 counties, and 2,796 tracts resolve; no school or demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — primary-key positions, categorical enums/totals, dependent-filter notes, key metric, and FK descriptors match the served sparse hierarchy.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — identifiers retain leading zeros; year/metrics/categoricals have correct types; state and aggregate geography keys are NULLed correctly; no sentinel/suppression value survives; one measure family is served; and export is year-partitioned with only non-empty files.

## Spot Checks

### Check 1

- Bronze: `acs5_2020_states_b3.json`, Georgia `B05006_059E/M` = 100,385 / 3,501, whose old-era pinned label is India.
- Transform path: `transform.py:952-984`, `transform.py:1039-1099`, and `transform.py:1102-1124` detect `era_2020`, map by the pinned label rather than reused cell ID, and unpivot the paired estimate/MOE.
- Gold: 2020 state row `(asia, all, india, all)` = 100,385 / 3,501.
- Result: MATCH

### Check 2

- Bronze: `acs5_2022_states_b3.json`, Georgia `B05006_059E/M` = 2,325 / 665 (new Bhutan) and `B05006_060E/M` = 103,325 / 3,295 (shifted India).
- Transform path: `transform.py:252-290` and `transform.py:1039-1099` select the 2022 label map and map the two reused/shifted IDs independently.
- Gold: 2022 state rows `(asia, all, bhutan, all)` = 2,325 / 665 and `(asia, all, india, all)` = 103,325 / 3,295.
- Result: MATCH

### Check 3

- Bronze: `acs5_2024_states_b4.json`, Georgia `B05006_082E/M` = 472 / 186, labeled the nation Georgia under Western Asia.
- Transform path: `transform.py:309-330` applies the explicit `Georgia -> georgia_country` slug override, then `transform.py:1039-1099` maps the label to the hierarchy.
- Gold: 2024 state row `(asia, all, georgia_country, all)` = 472 / 186; no bare `georgia` category exists.
- Result: MATCH

### Check 4

- Bronze: `acs5_2024_states_b3.json`, China parent and components are 52,085, 43,238, 2,677, and 6,170; the components sum to 52,085.
- Transform path: `transform.py:333-367` routes the parent to `country_of_birth = china, detail = all` and the three published children to `country_of_birth_detail`; no aggregation or MOE derivation occurs.
- Gold: the four 2024 state rows preserve the four counts exactly, and 43,238 + 2,677 + 6,170 = 52,085; the authored partition check passes across all geographies.
- Result: MATCH

### Check 5

- Bronze: 2024 Georgia Americas subtotal `B05006_138E/M` = 623,011 / 8,836; its published child region estimates are Latin America `B05006_139E` = 603,370 and Northern America `B05006_176E` = 19,641.
- Transform path: `transform.py:1049-1062` explicitly excludes the redundant Americas subtotal and records the exclusion; the two child rows are promoted to the six-region axis.
- Gold: no `americas` categorical row exists; the two served 2024 state rows are 603,370 and 19,641, summing exactly to 623,011. Manifest filter accounting includes this one-row-per-geography disposition.
- Result: MATCH

## Notes

- No collapsed-row formula is used in this transform: estimates and MOEs are published B05006 cells. The China component sum above verifies the source hierarchy rather than a transform-computed aggregate.
- The 2023/2024 B05006 total is respectively 32/29 below sibling B05002 only along the documented Cobb tract/county/district/state chain; manifest cross-check notes and contract limitations preserve this universe distinction.
