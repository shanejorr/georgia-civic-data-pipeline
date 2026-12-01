# Data Review: financial_efficiency_star_rating

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The FY2025 refresh preserves the published district and school rating outcomes and rolling inputs, with all new-year rows accounted for.

## Summary

- Review date: 2026-10-24
- Review mode: Contract-and-manifest-first, prioritizing the FY2025 district and school workbooks
- Scope: bronze → shared FESR reader → topic transform → ODCS contract → validator → gold
- Artifact freshness: FRESH — all 19 bronze checksums match the current bronze structure inventory; the 19 files match the manifest; the shared reader and topic transform predate the 2026-10-25 01:43 UTC manifest/contract/gold generation; passing validation followed at 01:47 UTC.

## Files Reviewed

- Transform: `src/etl/education/gosa/financial_efficiency_star_rating/transform.py`; shared reader: `src/etl/education/gosa/_fesr_shared.py`
- Contract: `contracts/education/financial_efficiency_star_rating.odcs.yaml`
- Bronze files: all 19 files under `data/bronze/education/gosa/financial_efficiency_star_rating/` read, inventoried and checksummed; both FY2025 `.xlsx` files inspected directly, with 2016, 2017, 2019 and 2024 examples from earlier eras
- Gold files: all 11 Parquet files under `data/gold/education/financial_efficiency_star_rating/year=*/`, including `year=2025/districts.parquet` and `year=2025/schools.parquet`
- Manifest: `data/gold/education/financial_efficiency_star_rating/_transform_manifest.json`
- Validation report: `data/gold/education/financial_efficiency_star_rating/_validation.json`
- Supporting docs: `data/bronze/education/gosa/financial_efficiency_star_rating/bronze-data-structure.md`, `docs/codex-review-contract.md`, ETL/domain standards and dimension contracts

## Contract Verification

- Schema/parquet column match: PASS — eight contract properties match Parquet names, order and types exactly.
- Column roles and grain: PASS — natural grain is `(year, district_code, school_code)`; district rows have a NULL school key, school rows have both keys, and all 12,232 gold keys are unique.
- Metric units and derived quality checks: PASS — PPE average is currency, CCRPI average is score with its documented 2019 school overshoot exception, percentile is integer percentile, and FESR is a 0.5–5 rating. The contract guards rating half steps, bounds, year structure and rating-input co-null rules.
- Categorical enums: N/A — the only categorical is the nullable Boolean is_non_compliant, with no recode map or enum. The empty manifest `categorical_mappings` is appropriate here; there are no unmapped values.
- Detail levels and layout metadata: PASS — districts/schools files in year partitions match `detail_levels`, `path_template`, `available_years` and `year_range: 2016-2025`; there are no 2020–2023 rating partitions.
- Foreign-key descriptors: PASS — district joins on district_code and school joins on the composite `(district_code, school_code)`; FY2025 had zero unmatched keys against dimension tables, whose own join keys are unique.
- Schema hash/version consistency: PASS — contract version remains 2.1.0 because FY2025 adds rows, not a column, enum or grain; emitted schema hash is `388fc5498ebc79a423c540b8a32ea8ff4fd6351d222cf2ef695e8f9f99d89fa1`. Contract generation followed the current source code, and the contract schema matches current Parquet.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; timestamp 2026-10-25 01:47:02 UTC is after the 01:43:41 UTC manifest.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all reported pass, including `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql`, `foreign_keys` and `canonical_vocabulary`; there are no failed checks.
- Validator warnings explained: PASS — `null_rate_spikes` flags the 2017 and 2018 school rows, whose source files do not publish rolling averages. Their district rows do; this explains the approximately 92.6% combined-year null rates.
- §15b quality-check coverage (cross-column invariants authored): PASS — the contract checks half-step ratings, compliance/rating exclusion, district and school year sets, school rolling-average availability, rating/input co-nullity, district percentile-only coverage, district outcome presence and 180 district rows per publication year.

## Manifest Verification

- Files processed coverage: PASS — 10 district files (FY2016–FY2025) and nine school files (FY2017–FY2025), including both new `era_2025` files, match the bronze inventory and its SHA-256 table. Independent reads of all 19 first worksheets reproduce every manifest file-row count, with zero duplicate entity keys within each file.
- Categorical and recode coverage: PASS — no free-text topic categorical is emitted. FY2025 school `note` has one non-null value, an explanation of a missing rating on 63 rows; it is correctly not mapped to non-compliance. The FY2025 FESR column contains numeric half-step ratings or NULL only.
- Row-count reconciliation: PASS — manifest `total_bronze=40,170`, `total_gold=12,232`, `total_filtered=27,938`, with `filtered_explicit=27,938`; actual Parquet has 12,232 rows. The large reduction is accounted for by annual-panel years omitted from this report-year rating topic and by same-fiscal-year blocks repeated in later workbooks. In FY2025 specifically, 180 + 2,276 source rows become 180 + 2,239 gold rows; all 37 removed school rows have no FESR, PPE_Avg or SS_Avg.
- Metric stats sanity: PASS — FY2025 gold FESR is 0.5–5, CCRPI average 12.9–99.9, percentile 1–100, and PPE average $3,057.06–$237,664.29. Manifest non-null counts match directly read Parquet: 2,393 ratings and CCRPI averages, 2,419 PPE averages, and 180 district percentiles.
- Read-loss ledger: PASS — four dropped-column events have explanatory `note` fields and zero lost rows. The FY2025 district excluded-expenditure fields belong to the sibling annual spending family and await an owner schema decision there; the FY2025 school federal/state-local split of PPE_Avg is documented as an accepted exclusion from this rating topic.

## Row and Join Accounting

| FY2025 step | District | School | Disposition |
| --- | ---: | ---: | --- |
| Workbook data rows and unique entity keys | 180 | 2,276 | Both first worksheets parsed with no read loss or duplicate keys. |
| Report-year overlay left join | 180 → 180 | 2,276 → 2,276 | Right-side entity keys are unique; every left key is represented, so no loss or multiplication. |
| Rating-family rows retained | 180 | 2,239 | School: 2,213 rated plus 26 with PPE_Avg only. |
| Rows removed from this topic | 0 | 37 | All three rating-family source values are NULL; the annual spending observation belongs in `per_pupil_expenditure`. |

- Bronze file/year disposition: PASS — each workbook maps to its declared era. FY2025's FY23/FY24/FY25 blocks expand into fiscal-year rows; FY2025 rating fields attach only to FY2025. The FY23/FY24 back-window blocks are repetitions for the annual-panel topic and do not generate extra rating years.
- Filter accounting: PASS — the FY2025 37-row omission is evidenced by source nulls and `no_rating_family_facts_row_lives_in_per_pupil_expenditure` in the manifest. The 26 school rows with PPE_Avg but no rating remain. FY2020–FY2023 annual-panel rows are excluded by the explicit report-year filter.
- Join accounting: PASS — FY2025 overlay right keys have 180 distinct district keys and 2,276 distinct school composite keys; corresponding left frames have the same keys and counts. The shared district overlap merge joins two one-row-per-key grouped frames on `(year, district_code)` and preserves one row per key. The school merge uses unique fiscal-year source keys as its base universe, a semi/anti partition for repeated or restated keys, and first non-null values in publication order. FY2025-to-FY2024 school PPE republication has 2,255 shared populated keys, zero value mismatches, zero later-file-only populated keys and 21 new-school empty back-window cells.
- Deduplication accounting: PASS — the shared code rejects within-publication natural-key collisions before merging. Final gold has zero duplicate natural keys. No FY2025 report-year row requires deduplication against an older publication because FY2025 is the only report-year source for that year.
- Aggregation/unpivot accounting: PASS — each source row expands into three annual blocks in the shared reader, then overlapping prior-year blocks collapse by fiscal-year key. Report-year rating inputs are copied from source, not recomputed by the transform. As a formula cross-check, FY2025 district 601's three PPE values average $13,537.1033 versus published/gold $13,537.10, and its scores average 74.0 versus published/gold 74.0; FY2025 school 601/0103's PPE values average $12,385.7801 versus $12,385.78 and its scores average 75.5333 versus published/gold 75.5. These published rolling values are preserved through the overlap merge.

## Reconciliation Checks

- Artifact freshness: PASS — current file names and checksums match the bronze profile and manifest; gold output and contract were emitted after both transform modules were last modified.
- Contract freshness: PASS — the ODCS contract matches the current eight-column output and 2025 year coverage; no legacy metadata artifact was used.
- Year coverage: PASS — district 2016–2019, 2024–2025; school 2017–2019, 2024–2025, exactly as declared.
- Row preservation: PASS — direct FY2025 source-to-gold full-key reconciliation found 0 missing or extra retained keys, 0 null-pattern mismatches and 0 numeric mismatches for FESR, PPE_Avg, SS_Avg and the district PPE percentile.
- Column coverage: PASS — all rating-family source fields have lineage to the four metrics or the documented compliance Boolean. Source name columns and annual spending fields are excluded from this rating fact; the latter are assigned to the sibling topic.
- Recode accuracy: PASS — FY2025 district codes remain three characters; school codes are padded to four, with seven-character charter district codes preserved where present. The numeric-era school files produce NULL compliance status as described by the contract.
- Asian-family demographic recodes (§5b): N/A — no demographic column or demographic source breakdown.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): FAIL — the actual Parquet and contract put categorical `is_non_compliant` after the metrics. This is a pre-existing presentation-order deviation with no value, key or join effect; see Needs Follow-up.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appear in the eight gold columns.
- Canonical column vocabulary (§16): PASS — rating and rolling metric names match their contract definitions; no grade, subject or rate naming applies.
- Shared categorical utilities applied (§10a): N/A — no grade_level or subject column.
- Tidy long format (§9): PASS — years and school/district levels are rows/partitions, not metric columns.
- FK keys present in dimension tables (§13): PASS — FY2025 had zero unmatched district or composite school keys; dimension primary keys have zero duplicates.
- Contract-driven API semantics: PASS — natural grain, detail from school_code nullity, rating units and composite school FK are coherent with the served schema.
- Standards compliance: PASS — year is Int32, keys are strings, percentile is Int64, other numeric metrics Float64, and rating and score values satisfy their domain checks. Published null ratings stay NULL and the FY2025 note is not misrepresented as non-compliance.

## Spot Checks

### Check 1 — FY2025 district, rolling formula

- Bronze: `financial_efficiency_star_rating_fesr_district_2025.xlsx`, system_id 601: PPE_Avg 13537.1, SS_Avg 74, PPE_pctl 57, FESR 3; FY23/FY24/FY25 PPE 12888.6103515625 / 13680.51953125 / 14042.18.
- Transform path: shared district `era_2025` mapping and `_district_attach_rolling`, then topic report-year selection.
- Gold: 2025 district 601 has 13537.1, 74, 57 and 3 in the corresponding rating columns; is_non_compliant is false. The source PPE components average 13537.1033, rounded to the published average.
- Result: MATCH — one source entity becomes one rating row.

### Check 2 — FY2025 rated school

- Bronze: `financial_efficiency_star_rating_fesr_school_2025.xlsx`, 601/103: PPE_Avg 12385.78, SS_Avg 75.5, FESR 3.5, no note.
- Transform path: `_school_era_2025_map`, `_school_attach_report_year_metrics`, topic report-year selection.
- Gold: 2025 school 601/0103 has PPE average 12385.78, CCRPI average 75.5, FESR 3.5 and NULL is_non_compliant.
- Result: MATCH — school ID padding and metric values are correct.

### Check 3 — FY2025 unrated school retained

- Bronze: the same school workbook, 604/183: PPE_Avg 27282.60, SS_Avg NULL, FESR NULL, with the missing-rating note.
- Transform path: `_school_era_2025` classifies the note; topic `FACT_COLUMNS` filter retains the PPE average.
- Gold: 2025 school 604/0183 has PPE average 27282.60; CCRPI average, FESR and compliance status are NULL.
- Result: MATCH — a published rating input is preserved without fabricating a rating or status.

### Check 4 — FY2025 school row excluded

- Bronze: the same school workbook, 604/102: FESR, PPE_Avg and SS_Avg all NULL; FY25 Sch_PPE_25 is 16426.11 and the note explains missing rating inputs.
- Transform path: `transform.py:212-229` filters rows with no rating-family fact after the shared reader; annual PPE belongs in the sibling spending topic.
- Gold: no 2025 school 604/0102 row in this rating topic.
- Result: MATCH — explicit, ledgered exclusion, not lost rating data.

### Check 5 — earlier schema eras and sentinel

- Bronze: 2016 district 601 has PPE_AVG 8744.77, SS_AVG 70.2, PPE_PCTL 66, FESR 2.5; 2017 school 601/277 has `FESR='.'`; 2019 school 601/103 has PPE_Avg 9001.15, SS_Avg 80.5, FESR 4; 2024 school 7820110/110 has 14159.04, 74, 2.5.
- Transform path: corresponding shared era handlers; 2017 sentinel mask; topic report-year selection.
- Gold: all numeric examples match exactly, and 2017 school 601/0277 has NULL rating and false compliance flag.
- Result: MATCH — representative earlier-era values remain coherent with the refreshed output.

## Needs Follow-up

- If the fact-column ordering convention is enforced on a future schema refresh, move `is_non_compliant` before the four metrics in the transform column declaration and re-emit the contract. Current values and joins are unaffected.
- The FY2025 district workbook newly publishes `District_Excluded_Amt_23/24/25` (180 populated cells each). The shared reader deliberately ledgers but does not serve them pending an owner decision for the sibling annual spending topic. This is outside the rating-family output reviewed here; the decision should be resolved in the `per_pupil_expenditure` schema review.

## Notes

- This was an independent review: prior Claude, Codex and Kimi review reports were not read.
- The report-year gold has no multi-source aggregation of FESR values. The shared overlap collapse applies to repeated annual spending blocks; the FY2025 back-window check and formula traces above test the refresh's principal loss/duplication risk.
