# Data Review: georgia_alternate_assessment

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: The 2025 refresh preserves all 63,173 source rows and matches the published fields, but the transform treats systematic Active Duty suppression placeholders as real zero achievement shares in 2022-2025 and real zero band counts in 2022-2023.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first; exhaustive 2025 row and metric reconciliation, with checks of the earlier schema eras.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review.
- Artifact freshness: FRESH — all 17 bronze checksums match the bronze inventory; all files appear in the manifest. The validation timestamp (2026-10-25 02:53:49 UTC) follows manifest generation (02:50:29 UTC), and validation passed.

## Files Reviewed

- Transform: `src/etl/education/gosa/georgia_alternate_assessment/transform.py`
- Contract: `contracts/education/georgia_alternate_assessment.odcs.yaml`
- Bronze: all 17 files inventoried and checksum-verified; actual contents inspected for 2004, 2005, 2006, 2007, 2011, 2019, 2022, 2024, and 2025, with year, key, and category checks across all 13 achievement-era CSVs. The 2025 source is `data/bronze/education/gosa/georgia_alternate_assessment/georgia_alternate_assessment_gaa_2025.csv` (SHA-256 `fc8cd2863bb0ae3fe4c3b1ee15240ebc62d81280438c252e1ff472470e49036b`).
- Gold: all 39 year/detail Parquet files under `data/gold/education/georgia_alternate_assessment/`; every 2025 row and metric inspected.
- Manifest: `data/gold/education/georgia_alternate_assessment/_transform_manifest.json`
- Validation report: `data/gold/education/georgia_alternate_assessment/_validation.json`
- Supporting docs: `data/bronze/education/gosa/georgia_alternate_assessment/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, the data-cleaning standards, and the education ETL conventions. No earlier review report was used.

## Contract Verification

- Schema/parquet column match: PASS — the 16 property names and order match every gold file; the 2025 types are Int32 year, string keys/categories, Int64 counts, and Float64 shares.
- Column roles and grain: PASS — year, three dimension FKs, subject, and 11 metrics correspond to the natural grain `(year, district_code, school_code, demographic, subject)`; state/district geography is nulled correctly.
- Metric units and derived quality checks: PASS for declared ranges — five counts have `unit: count`, six shares have `unit: proportion`, and the contract has the derived SQL ranges. The source-zero interpretation defect below is outside these checks.
- Categorical enums: PASS — 22 demographic and four subject values agree with the manifest and gold; no unmapped values.
- Detail levels and layout metadata: PASS — schools, districts, and states files exist for each gold year; `year={year}/{detail}.parquet`, year range `2011-2025`, and latest-year example queries agree.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)` school, and demographic descriptors point to the correct dimensions.
- Schema hash/version consistency: PASS — contract hash `7bce7bd791672ea827cf6fad9e8ffe67b6fe9265854e2d16fc16823bcadbd619`, version `2.0.0`, and authored column declaration are coherent with the current files.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; 23 pass, zero fail, one warning.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all five pass, including composite school FK conformance.
- Validator warnings explained: PASS — 2024-2025 count null-rate spikes match source `TFS` counts: 53,356 of 63,173 2025 `NUM_TESTED_CNT` cells, for example.
- §15b quality-check coverage (cross-column invariants authored): FAIL — 28 SQL quality rules cover count/share ratios where counts are visible, partition bounds, era structure, and cumulatives, but `pcts_published_when_counts_suppressed_2024_on` incorrectly requires non-null beginning/developing/proficient shares on **every** 2024+ row. It fails to recognize the Active Duty pseudo-zero pattern and would prevent the needed nulling fix unless scoped to real published shares. No authored check guards against the 2022-2023 positive-tested/four-zero-band pattern.

## Manifest Verification

- Files processed coverage: PASS — the manifest lists all 17 current bronze files, including 2025 as Era 6. No current file is unaccounted for; no read-loss event requires acknowledgment.
- Categorical and recode coverage: PASS — the two manifest categories have `unmapped_count: 0`; actual 2025 labels are exactly the 22 demographic and four subject values recorded. Both Era 6 constants are `GAA` and `ALL GRADES` on every 2025 row, so excluding them loses no row-level fact.
- Row-count reconciliation: PASS — `311,652` bronze = `9,186` explicitly excluded participation-era rows + `302,466` gold. The 2025 source, manifest, and Parquet each have `63,173` rows: 86 state, 9,175 district, 53,912 school. The 2024 comparison is `63,689`: 86, 9,212, and 54,391.
- Metric stats sanity: FAIL on meaning, PASS on arithmetic — all 11 manifest 2025 metric null/non-null counts match final gold; all 2025 bronze metric values and derived cumulative shares match gold exactly. Active Duty zero shares in 2022-2025 and zero band counts in 2022-2023 are accurately counted but semantically invalid as real measurements (Fix 1).

## Row and Join Accounting

- Bronze file/year disposition: PASS — 2004-2007 participation-only files (2,358 + 2,239 + 2,266 + 2,323 rows) are explicitly excluded as a different measure family. Every row of the 13 achievement-era files is represented once in gold. No source files exist for 2008-2010 or 2020-2021.
- Filter accounting: PASS — the only filter is the documented pre-2011 exclusion, totaling 9,186 rows. No achievement-era row is filtered.
- Join accounting: N/A in the transform — it performs no merge or lookup. Separately, the 2025 gold has zero unmatched district, composite school, or demographic FK keys; all three dimension key sets are unique.
- Deduplication accounting: PASS — every 2011-2025 source has zero duplicate raw natural keys, and gold has zero duplicate natural keys. The safety-net deduplication therefore removes zero achievement rows; there is no surviving-row choice to adjudicate.
- Aggregation/unpivot accounting: N/A — achievement-era files are already tidy and remain one source row to one gold row. The `_or_above` columns are per-row formulas, with null propagation; no bronze rows are collapsed.

## Reconciliation Checks

- Artifact freshness: PASS — all 17 current files match the inventory checksums, and manifest source coverage matches the disk. Gold years and the emitted contract match the current transform.
- Contract freshness: PASS — property order and types match Parquet, with no `_metadata.json` dependency.
- Year coverage: PASS — `2011-2019` and `2022-2025` only, with `LONG_SCHOOL_YEAR = 2024-25` throughout the new file.
- Row preservation: PASS — a full null-aware 2025 join on the natural key produced exactly 63,173 matches, with no missing or multiplied key. All five direct counts, four direct shares, and two derived shares had zero value mismatches.
- Column coverage: PASS — all achievement-era fact keys, subject, and metric fields have explicit lineage. Source names are dimension attributes; Era 6 constants are topic/grade metadata; the empty Era 3 `THUROUGH` tier is correctly null in gold.
- Recode accuracy: PASS for categorical labels and suppression markers — 2025 `TFS` counts become null at matching frequencies; subject and demographic maps are exhaustive. Fix 1 concerns interpreting published zeros, not a category map.
- Asian-family demographic recodes (§5b): PASS — the 2025 source has separate `Asian` (1,132 rows) and `Native Hawaiian or Other Pacific Islander` (62) labels, mapping to separate gold values. In 2011, no NHPI row is published, but state ELA race counts are seven below the overall tested count; the small gap supports omitted/suppressed NHPI rather than a combined Asian bucket.
- Demographic mutual exclusivity (§5a): PASS — no `asian_pacific_islander` rollup appears beside split rows. The overlapping `active_duty`/`military_connected` relationship is declared `non_additive` in the contract.
- Demographic collision aggregation before dedup (§5): N/A — all 22 observed raw demographic labels map to distinct canonical values; no collision exists.
- Fact-table column order (§1): PASS — year, district, school, demographic, subject, then metrics.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, names, or census IDs appear in fact Parquet.
- Canonical column vocabulary (§16): PASS — `num_tested`, `subject`, learner-band counts/shares, and `_or_above` cumulative names are canonical.
- Shared categorical utilities (§10a): PASS — the subject passes through the shared normalizer; there is no `grade_level` column.
- Tidy long format (§9): PASS — subject and demographic are row values, not columns.
- FK keys present in dimension tables (§13): PASS — zero unmatched 2025 keys and zero duplicate dimension keys, including the composite school key.
- Contract-driven API semantics: PASS for grain and FK/filter descriptors; FAIL for zero semantics — the contract's `zero_is_real: true` makes the Active Duty source placeholders look like actual 0% results and, in 2022-2023, actual zero students in every band.
- Standards compliance: FAIL — §4b requires known-bad or suppression-like source values to become null, with the row preserved (Fix 1). Other checked structure, typing, scale, and provenance rules pass.

## Spot Checks

### Check 1 — 2025 state All Students, ELA

- Bronze: `georgia_alternate_assessment_gaa_2025.csv`, `ALL/ALL`, All Students, English Language Arts: tested 12,662; band counts 384/3,782/5,832/2,664; shares 3.0/29.9/46.1/21.0.
- Transform path: `_transform_era36` maps subject and bands, divides shares by 100, and sums the cumulative shares.
- Gold: 2025 `states.parquet`, `all`/`english_language_arts`: the same counts, shares 0.030/0.299/0.461/0.210, developing-or-above 0.970, proficient-or-above 0.671. Counts sum to 12,662.
- Result: MATCH; preserved plus correct per-row formulas.

### Check 2 — 2025 state Homeless, ELA

- Bronze: `ALL/ALL`, Homeless, ELA: tested 844; bands 13/93/180/136 (sum 422); shares 1.5/11.0/21.3/16.1 (sum 49.9).
- Transform path: direct numeric mapping and `/100`; cumulatives use published shares, with no source repair.
- Gold: 13/93/180/136 and 0.015/0.110/0.213/0.161; developing-or-above 0.484 and proficient-or-above 0.374.
- Result: MATCH. The source's half-denominator anomaly is preserved and disclosed; it is not an ETL discrepancy.

### Check 3 — 2025 state Active Duty, ELA

- Bronze: `ALL/ALL`, Active Duty, ELA: tested 134; all four band counts `TFS`; first three shares `0`, fourth share `TFS`. This exact first-three-zero/fourth-suppressed pattern occurs on all 422 Active Duty rows in 2025, 430 in 2024, 12 in 2023, and 11 in 2022. The 2022-2023 files additionally use `0` for all four band counts on those rows even though tested counts are positive.
- Transform path: lines 483-489 divide each literal `0` by 100 and store it as 0.0; only `TFS` becomes null. The cumulative shares null-propagate from the fourth share. In 2022-2023, lines 478-482 also cast the four literal count zeros to real counts.
- Gold: 2025 state ELA tested 134; all four band counts null; first three shares 0.0; fourth and both cumulatives null. The 2022 Camden County ELA row has tested 12, four band counts 0, and the first three shares 0.0 in gold.
- Result: MISMATCH in **meaning** — the gold presents withheld/unavailable achievement shares as true zero results (Fix 1).

### Check 4 — earlier schema eras

- Bronze: 2011 state All Students mathematics has tested 8,967, LIMITED/PARTIAL/ADEQUATE counts 745/4,750/3,472 and shares 8.3/53.0/38.7; `THUROUGH_CNT` is 0 and `THUROUGH_PERCENT` blank. 2019 Appling school `601/103` All Students ELA has tested 1 and suppressed band cells. 2022 state Homeless ELA has tested 660 and band shares 2.7/9.4/21.5/16.4.
- Transform path: Era 3 omits the absent fourth tier; Era 4 pads the school key to `0103`; Era 5 maps `THOROUGH` and preserves the source share anomaly.
- Gold: 2011 state count values and 0.083/0.530/0.387, fourth tier null, cumulatives 0.917/0.387; 2019 school `601/0103` tested 1 with null bands; 2022 state Homeless shares 0.027/0.094/0.215/0.164 and cumulatives 0.473/0.379.
- Result: MATCH for these three schema-era traces. The 2004-2007 participation rows are filtered as documented; they have no achievement-level or subject fields and cannot populate this fact grain.

## Required Fixes

### Fix 1: Null Active Duty pseudo-zero achievement results in 2022-2025

- **Severity**: HIGH
- **Issue**: The transform treats systematic `0` values in the first three Active Duty share fields as actual 0% achievement for 2022-2025. The 2022-2023 files also encode all four Active Duty band counts as `0`, which gold serves as true zero counts even when `num_tested` is positive. The fourth share is `TFS` throughout. These zeros are unavailable/suppressed achievement results, not measured zero performance; serving them misstates the data and contradicts the contract's `zero_is_real` interpretation.
- **Evidence**: In 2025 bronze, all 422 `Active Duty` rows have `BEGIN_PCT = DEVELOPING_PCT = PROFICIENT_PCT = "0"`, `DISTINGUISHED_PCT = "TFS"`, and all four counts `TFS`; 14 still report `NUM_TESTED_CNT` (10-134). The 2025 state ELA row reports 134 tested, yet gold serves 0.0 for the first three bands. The same pattern affects all 430 Active Duty rows in 2024 (state ELA tested 142). In 2022 and 2023, every Active Duty row (11 and 12) also has the first three shares `0`, the fourth `TFS`, and **all four band counts `0`** despite positive tested counts (up to 126 and 145); for example, the 2022 Camden County ELA row has 12 tested but gold reports four zero band counts and three 0.0 shares. No other 2022-2025 subgroup has this exact zero-share/`TFS` pattern, and every non-Homeless 2025 row with all four shares present partitions near 100%. The Active Duty zeros are therefore suppression placeholders, not usable measurements. `_transform_era36` casts the 2022-2023 zeros to counts at lines 478-482 and all four years' share zeros to 0.0 at lines 483-489; the 2024+ completeness SQL at lines 1287-1304 enforces the latter erroneous interpretation.
- **Location**: `src/etl/education/gosa/georgia_alternate_assessment/transform.py:478` and `src/etl/education/gosa/georgia_alternate_assessment/transform.py:1287`
- **Suggested fix**: After demographic mapping and before export, convert the first three share fields to null for `demographic == "active_duty"` in 2022-2025, and convert all four band counts to null for those rows in 2022-2023. Retain every row and any published `num_tested`; keep legitimate zeros for other subgroups. Scope the 2024+ share-completeness SQL to exclude Active Duty, add a contract quality check for the corrected Active Duty null semantics, and correct the emitted column/contract descriptions so these source zeros are documented as withheld. Re-run the transform and generic validation.

## Notes

- The interpretation of Active Duty zeros is inferred from the exhaustive source pattern and the assessment's four-tier partition behavior; a publisher codebook explicitly explaining this zero convention was not included in the local artifacts. The source-to-gold numeric transfer itself was exact.
- No row aggregation occurs, so no collapsed-row recomputation applies. The per-row derived cumulative formulas were recomputed for all 63,173 new-year rows.
