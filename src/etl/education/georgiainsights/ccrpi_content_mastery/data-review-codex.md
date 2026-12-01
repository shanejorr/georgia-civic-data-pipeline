# Data Review: ccrpi_content_mastery

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 1,707,230 bronze observations are accounted for one-to-one in gold; the five era routes, score/rate scaling, categorical recodes, suppression, and documented top-cap repairs match direct bronze traces.

## Summary

- Review date: 2026-09-04
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 13 profiled bronze checksums pass; manifest generated 2026-09-05T00:40:36.666920+00:00 from a transform last modified 2026-07-18; validation followed at 2026-09-05T00:40:37.016475+00:00 and passed.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/ccrpi_content_mastery/transform.py`
- Contract: `contracts/education/ccrpi_content_mastery.odcs.yaml`
- Bronze files: 13 Excel workbooks for 2012-2019 and 2021-2025 (all current files listed in the manifest; 2020 is the documented COVID gap)
- Gold files: 35 Parquet files across 13 year partitions (school only in 2012-2013; state, district, and school thereafter)
- Manifest: `data/gold/education/ccrpi_content_mastery/_transform_manifest.json`
- Validation report: `data/gold/education/ccrpi_content_mastery/_validation.json`
- Supporting docs: `bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, data-cleaning standards/checklist, and education domain conventions

## Contract Verification

- Schema/parquet column match: PASS — all 35 files have the contract's 17 columns in order and matching physical types.
- Column roles and grain: PASS — logical grain is `year, district_code, school_code, demographic, grade_cluster, subject`; nullable geography correctly supports state/district rows, while functionally determined `assessment_type` and `ccrpi_flag` are excluded.
- Metric units and derived quality checks: PASS — participation is a decimal `ratio`; learner bands/cumulatives are `proportion`; indicator score/target are `score`; derived range checks and topic-specific era/partition/co-null checks are present.
- Categorical enums: PASS — demographic (10), grade cluster (3), assessment type (4), subject (15), and CCRPI flag (4) enums exactly match both manifest output and actual gold distinct values.
- Detail levels and layout metadata: PASS — 2012-2013 correctly contain schools only; 2014-2025 contain states/districts/schools; partitions and the 2020 gap agree with source coverage.
- Foreign-key descriptors: PASS — district, composite school, and demographic descriptors agree with dimension contracts.
- Schema hash/version consistency: PASS — contract version 2.1.0 and schema hash `f8e9597e6cc0a0dc077c31b89d6bd3916db8ce038727fce0d8b670b651a8134e` describe the current gold schema/grain.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-09-05T00:40:37.016475+00:00 is later than the manifest; 21 pass, 0 fail, 0 warning.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks passed, including 26 contract quality checks and composite school-key validation.
- Validator warnings explained: N/A — no validator warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover learner-band partition budgets by year, cumulative formulas, co-suppression/co-null behavior, era-only fields, 2024 math target/flag nulling, and score/rate ceilings.

## Manifest Verification

- Files processed coverage: PASS — all 13 current workbooks occur once, with the correct filename year and detected era.
- Categorical and recode coverage: PASS — every observed value is represented; all mappings are semantically correct and every `unmapped_count` is 0.
- Row-count reconciliation: PASS — bronze 1,707,230; filtered 0; gold 1,707,230. Every year has expansion factor 1.0.
- Metric stats sanity: PASS — participation is consistently rescaled (max 1.084); score ranges match each source era (up to 146.154 for weighted proficiency and 150.0 for reconstructed 2021 caps); learner bands populate only 2021-2022; target populates only its published eras.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every file and all source rows have a manifest disposition; no ignored or unprocessed data file exists.
- Filter accounting: N/A — no rows are filtered.
- Join accounting: N/A — the transform performs no joins or lookups.
- Deduplication accounting: PASS — each year has one file and source natural keys are unique; the defensive collision guard/dedup changes no row counts.
- Aggregation/unpivot accounting: N/A — source publishes its state/district aggregates directly and the transform neither collapses nor expands rows.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksum gate, manifest/gold inventory, and validation timestamps agree.
- Contract freshness: PASS — current Parquet schema matches the emitted contract with no `_metadata.json` dependency.
- Year coverage: PASS — 2012-2019 and 2021-2025 present; documented 2020 gap only.
- Row preservation: PASS — exact one-to-one counts per year and in total; state/district/school file totals reconcile to each year's manifest gold count.
- Column coverage: PASS — all profiled fact keys, metrics, and categoricals are mapped; names remain dimension-only; every gold value is source-derived or an explicitly documented cumulative/top-cap repair.
- Recode accuracy: PASS — E/M/H, CRCT/EOCT/EOG/EOC, 16 source subject labels, and G/G*/Y/R all map to their intended canonical meanings.
- Asian-family demographic recodes (§5b): PASS — bronze explicitly publishes only `Asian/Pacific Islander`; gold emits only `asian_pacific_islander`.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — no `asian` or `pacific_islander` split rows coexist with the combined bucket.
- Demographic collision aggregation before dedup (§5): N/A — spelling variants occur across eras, not within a file/key group; source natural keys are unique and the collision guard verifies this.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): PASS — subject receives the shared normalization pass; no grade-level column exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — validator resolved 247 district keys, 2,584 composite school keys, and all 10 demographics.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — the served grain excludes nullable era attributes that would otherwise suppress 2018+ rows and retains all true disaggregation axes.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs retain padding (including `RTC`), suppression becomes NULL, score/rate scales are correct, and geography sentinels are nulled by level.

## Spot Checks

### Check 1

- Bronze: `2012 Content Mastery By Subgroups for Public Release.xls`, system 601/school 0103, All Students, high, EOCT, 9th Grade Literature: participation `99.7`, Meets & Exceeds `83`.
- Transform path: `_transform_common` -> `_derive_keys` / `_normalize_categoricals` / `_transform_scores` (lines 841-860, 601-774).
- Gold: 2012 schools row `601/0103`, `all`, `high`, `eoct`, `9th_grade_literature_and_composition`, participation `0.997`, indicator score `83.0`.
- Result: MATCH

### Check 2

- Bronze: `2018 CCRPI Content Mastery Scores, Targets, Flags by Subgroup 12_14_18.xlsx`, system 601/school 0103, All Students/high/ELA: participation `1`, score `61.79`, target `60.95`, flag `G`.
- Transform path: era-3 mapping plus `_transform_scores` and `_transform_bands_target_flag` (lines 703-838).
- Gold: participation `1.0`, score `61.79`, target `60.95`, flag `green`; nonpublished assessment/band fields are NULL.
- Result: MATCH

### Check 3

- Bronze: `2021 Content Mastery by Subgroup 12.08.21.xlsx`, district 605 aggregate, Asian/Pacific Islander, elementary mathematics: participation `93.75`, score sentinel `100.00+`, bands `20.00/6.67/26.67/46.67`.
- Transform path: district sentinel nulling and 2021 reconstruction `0.5*developing + proficient + 1.5*distinguished` (lines 735-756), followed by band scaling/cumulatives (lines 791-810).
- Gold: district `605`, school NULL, `asian_pacific_islander`, participation `0.9375`, reconstructed score `100.01`, bands `0.2/0.0667/0.2667/0.4667`, cumulatives `0.8001/0.7334`.
- Result: MATCH

### Check 4

- Bronze: `2013 Content Mastery By Subgroups for Public Release.xls`, Telfair 734/0101, Asian/Pacific Islander, middle CRCT mathematics has suppressed participation and score (read as NULL from `Too Few Students`).
- Transform path: suppression-aware workbook read plus strict-false metric casts (lines 524-569 and 703-774).
- Gold: the same key is preserved with both metrics NULL.
- Result: MATCH

### Check 5

- Bronze: `2025 CCRPI Content Mastery Scores, Targets, and Flags by Student Group.xlsx`, system 601/school `103`, All Students/high/ELA: participation `1`, score `57.36`, target `53.29`, flag `G`.
- Transform path: era-3 mapping, ID zero-padding, direct 0-1 participation path, and flag recode.
- Gold: school `0103`, participation `1.0`, score `57.36`, target `53.29`, flag `green`.
- Result: MATCH

## Notes

- The structure report's original 2021-only top-cap note is superseded by its Corrections section. The transform correctly handles 1,772 such rows in 2021 by formula reconstruction and 2,683 in 2023 by a documented lower-bound cap; both dispositions are recorded in the manifest.
- No collapsed-row formula case exists. The only formula-derived values are the 2021 capped-score reconstruction and 2021-2022 cumulative learner bands; Check 3 independently recomputes both.
