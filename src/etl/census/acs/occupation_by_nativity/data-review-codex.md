# Data Review: occupation_by_nativity

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Fresh artifacts, exhaustive source-to-gold reconciliation, and direct row traces show that all 3,540 gold rows faithfully preserve the 20 bronze files; no transform correctness defects were found.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — transform mtime `2026-09-23T20:23:37.767169+00:00` precedes manifest generation `2026-09-23T20:25:35.454210+00:00`; validation timestamp `2026-09-23T20:26:39.813663+00:00` is newer than the manifest and reports `passed: true`.
- Independent ledger result: independently reconstructed all 3,540 expected rows from the raw JSON; gold had 0 missing keys, 0 extra keys, and 0 metric-value differences.

## Files Reviewed

- Transform: `src/etl/census/acs/occupation_by_nativity/transform.py`
- Contract: `contracts/census/occupation_by_nativity.odcs.yaml`
- Bronze files: all 20 `acs5subject_{2020..2024}_{counties,states}_b{1,2}.json` files (1,600 physical data rows across repeated request batches), plus `_provenance.md` and `bronze-data-structure.md`
- Gold files: all 10 Parquet files under `data/gold/census/occupation_by_nativity/year={2020..2024}/{counties,states}.parquet`
- Manifest: `data/gold/census/occupation_by_nativity/_transform_manifest.json`
- Validation report: `data/gold/census/occupation_by_nativity/_validation.json`
- Supporting docs: `docs/contract-creation.md`, `docs/codex-review-contract.md`, `.claude/skills/data-cleaning-standards/SKILL.md`, `.claude/skills/data-cleaning-standards/code-review-checklist.md`, `.claude/skills/bronze-data-structure/SKILL.md`, `.claude/skills/transform-topic/SKILL.md`, `.claude/skills/data-review-claude/SKILL.md`, `.claude/skills/fix-from-reviews/SKILL.md`, `.claude/skills/full-pipeline/SKILL.md`, `CLAUDE.md`/`AGENTS.md`, `src/etl/census/CLAUDE.md`, `src/etl/census/acs/_acs.py`, `src/etl/census/acs/_nativity.py`, and the topic `download.py`

## Contract Verification

- Schema/parquet column match: PASS — all 10 Parquet files, the transform declaration, and `schema[0].properties[]` have the same ordered 10 columns: `year`, the three Census geography FKs, two categoricals, and four metrics.
- Column roles and grain: PASS — roles are `year`, `fk_county`, `fk_district`, `fk_tract`, two categoricals, and four metrics; the natural grain is `year` + three geography keys + `citizenship_status` + `occupation`, with 0 duplicate grain tuples.
- Metric units and derived quality checks: PASS — the two person estimate/MOE columns are `count`; the two share estimate/MOE columns are `proportion`; all derived non-negative and unit-interval checks pass. `pct_of_civilian_employed` is the sole key metric and `num_civilian_employed` is its denominator component.
- Categorical enums: PASS — contract, manifest, and gold agree on all five `citizenship_status` values and all six `occupation` values. Each of the 11 explicit mappings was checked against the pinned S0501 labels and is semantically correct.
- Detail levels and layout metadata: PASS — `detail_levels = [counties, states]`, default `counties`, year partitioning, and `census/occupation_by_nativity/year={year}/{detail}.parquet` match the 10 files on disk.
- Foreign-key descriptors: PASS — county, district, and tract descriptors match the domain contracts; validation confirms all 25 populated county keys resolve, while district and tract keys are correctly unpopulated.
- Schema hash/version consistency: PASS — fresh contract is active at `1.0.0`, year range `2020-2024`, with schema hash `8e84efb0a9c5001855369997371c192add5605ded643f4900e625fd1905faa27`; its schema and grain match the current transform and Parquet.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-09-23T20:26:39.813663+00:00` is after manifest generation `2026-09-23T20:25:35.454210+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passes, 0 failures, 0 warnings; all 19 contract quality checks pass.
- Validator warnings explained: N/A — the report contains no warnings, including no NULL-rate spike or tidy-format warning.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce the five-share partition, the synthetic `occupation = all` identity, estimate/MOE completeness, constant repeated denominators, both citizenship hierarchy identities, six occupation rows per status, five statuses per geography, state presence, and always-NULL district/tract keys.

## Manifest Verification

- Files processed coverage: PASS — the manifest lists exactly the current 20 JSON files; all file row counts and ordered headers match the raw payloads, all checksums match `bronze-data-structure.md`, and there are no unanalyzed files.
- Categorical and recode coverage: PASS — `unmapped_count = 0` for both categoricals. `C01..C05` map to `all`, `native`, `foreign_born`, `naturalized`, `noncitizen`; rows `056`, `061..065` map to `all` plus the five published occupation groups. Manifest values equal actual gold values and contract enums.
- Row-count reconciliation: PASS — manifest gold counts equal Parquet exactly: 690, 630, 720, 750, and 750 rows for 2020-2024 (3,540 total). The transform note accounts for each two-batch join, unpublished-geography filter, and 30-row unpivot.
- Metric stats sanity: PASS — recomputed every per-year metric statistic from Parquet with 0 mismatches. Counts are non-negative; shares are on the 0-1 scale; the only metric NULLs are the expected 590 synthetic `occupation = all` share-MOE cells.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every year has two 159-row county batches and two one-row state batches (320 physical rows/year). No source file is skipped. All 60 requested estimate/MOE variables are accounted for.
- Filter accounting: PASS — after 1:1 batch assembly, the transform drops exactly 137, 139, 136, 135, and 135 all-NULL county geographies in 2020-2024 (682 total), matching the manifest. Direct inspection found 0 partially NULL geographies. The manifest records joined geographies once, while its 320-row bronze count records both repeated batches; `row_flow_by_vintage` makes that distinction explicit.
- Join accounting: PASS — all 10 `(vintage, level)` two-batch joins are 1:1 on `NAME` plus geography components, with unique keys, identical left/right key sets, 0 unmatched rows, and no row multiplication.
- Deduplication accounting: PASS — the independently constructed pre-dedup natural keys were already unique; gold has 0 duplicate keys, so dedup removed no observation and its explicit tie-break is a no-op.
- Aggregation/unpivot accounting: PASS — no bronze observations are collapsed or aggregated. Each published geography expands deterministically to 5 citizenship statuses × 6 occupation rows = 30 rows. Published geography counts including the state are 23, 21, 24, 25, and 25, yielding the exact gold totals above.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksums, inventory, manifest, contract, validation, and gold all describe the same run and source inventory.
- Contract freshness: PASS — the contract was emitted after the current transform and matches current gold without any `_metadata.json` dependency.
- Year coverage: PASS — all and only ACS 5-year vintage end years 2020-2024 appear, with state and county files in every year.
- Row preservation: PASS — exhaustive independent reconstruction found 0 missing rows, 0 extra rows, and 0 metric differences across all 3,540 gold rows. All 682 excluded geographies had all 60 value cells NULL and therefore are valid unpublished-record exclusions.
- Column coverage: PASS — filename vintage feeds `year`; state/county components feed `county_fips`; pinned S0501 column and row IDs feed both categoricals; every estimate/MOE cell feeds its declared metric. `NAME` is correctly excluded as a dimension attribute; district and tract keys are documented NULL constants.
- Recode accuracy: PASS — the five S0501 column meanings and six row meanings match the source labels. Across all 118 published year-geography observations, raw counts satisfy `C01 = C02 + C03` and `C03 = C04 + C05` with 0 mismatches, confirming the documented citizenship hierarchy.
- Asian-family demographic recodes (§5b): N/A — this topic has no race/Asian-family axis and no `demographic` column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — there is no demographic FK. `citizenship_status` is deliberately a topic-specific hierarchy with a documented `foreign_born` subtotal; the contract and quality checks explicitly prevent treating its five values as a summable partition.
- Demographic collision aggregation before dedup (§5): N/A — there is no demographic normalization or alias collision.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is year, three Census geography FKs, `citizenship_status`, `occupation`, then four metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no forbidden field is present in any Parquet file; `NAME` and `detail_level` are absent.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — `num_civilian_employed` and `pct_of_civilian_employed` follow the universal count/share conventions; validator vocabulary check passes.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — there is no grade, subject, or shared demographic axis.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — column and row block IDs are unpivoted into `citizenship_status` and `occupation`; no source-axis columns remain.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 25 populated `county_fips` values resolve in the global counties dimension; district and tract FKs are intentionally NULL at the two served levels.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — both categoricals are independent filterable grain contributors with explicit totals, county joining is declared, default detail is counties, and the key metric/component metadata matches the table's meaning.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — one measure family, correct types, no ACS sentinels, no read loss, no impossible-value masks, no out-of-range values, correct geography nulling, and documented ACS period/MOE/coverage semantics.

## Spot Checks

### Check 1: Earliest-vintage state scaling

- Bronze: `acs5subject_2020_states_b1.json`, Georgia, `C01`/row `061`: universe estimate/MOE `4,910,269 / 11,947`; occupation share/MOE `38.5 / 0.3` percent.
- Transform path: `transform.py:509-528` divides the share and margin by 100; `transform.py:607-648` maps `C01 -> all` and `061 -> management_business_science_arts`.
- Gold: year 2020 state row, `citizenship_status=all`, `occupation=management_business_science_arts`: `4,910,269`, `11,947`, `0.385`, `0.003`.
- Result: MATCH

### Check 2: Latest-vintage noncitizen state row

- Bronze: `acs5subject_2024_states_b2.json`, Georgia, `C05`/row `064`: universe estimate/MOE `397,722 / 6,426`; occupation share/MOE `21.9 / 0.8` percent.
- Transform path: `transform.py:509-528` scales values; `transform.py:607-648` maps `C05 -> noncitizen` and `064 -> natural_resources_construction_maintenance`.
- Gold: year 2024 state row with those categoricals: `397,722`, `6,426`, `0.219`, `0.008`.
- Result: MATCH

### Check 3: County batch join and scaling

- Bronze: joined `acs5subject_2024_counties_b1.json`/`b2.json`, Gwinnett County (`state=13`, `county=135`), `C03`/row `061`: universe estimate/MOE `178,596 / 3,951`; share/MOE `32.6 / 1.1` percent.
- Transform path: `transform.py:531-562` performs the validated 1:1 batch join; `transform.py:607-648` maps geography/category values and carries the denominator.
- Gold: `county_fips=13135`, `citizenship_status=foreign_born`, `occupation=management_business_science_arts`: `178,596`, `3,951`, `0.326`, `0.011`.
- Result: MATCH

### Check 4: Documented synthetic total row

- Bronze: S0501 row `056` publishes the civilian-employed universe count but no occupation share. Across every published source row, the five occupation shares total 99.8-100.1 percent because of one-decimal rounding.
- Transform path: `transform.py:516-520` assigns the mathematical identity `share=1.0` and `share_moe=NULL` only to `occupation=all`; the authored quality check enforces it.
- Gold: all 590 `occupation=all` rows have `pct_of_civilian_employed=1.0`, and all 590 have NULL share MOE; no other share is NULL.
- Result: MATCH

### Check 5: Intentional unpublished-geography filter

- Bronze: joined 2024 Appling County (`13001`) has NULL in all 60 requested value cells.
- Transform path: `transform.py:565-604` identifies all-NULL geographies as unpublished, records the filter, and rejects any partially NULL geography.
- Gold: year 2024 contains 0 rows for `county_fips=13001`.
- Result: MATCH

## Notes

- The structure report's preliminary four-value partition proposal was explicitly superseded by the shared five-value `citizenship_status` hierarchy. This review independently verified both hierarchy identities across all 118 published year-geography observations; the contract repeatedly warns consumers not to sum the axis.
- There is no collapsed-row formula to recompute: the only shape change is a deterministic 30-row unpivot per published geography. The exhaustive 3,540-row reconstruction verifies the unpivot, scaling, repeated denominator, margins, categoricals, and synthetic total more strongly than sampled aggregation checks would.
- No prior `data-review-claude.md`, `data-review-kimi.md`, or `data-review-codex.md` was read before completing these findings.
