# Data Review: enrollment_demographic_shares

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 (2024-25 school year) source reconciles to every 2025 gold key, share, and NULL; no transformation accuracy defect was found.

## Summary

- Review date: 2026-10-24
- Review mode: Contract-and-manifest-first
- Scope: shared `enrollment_by_subgroup_programs` bronze -> transform and shared reader -> contract -> validator -> gold
- Artifact freshness: FRESH — all 22 bronze SHA-256 values match the bronze profile; the manifest was generated at 2026-10-25 01:20:30 UTC and passing validation followed at 01:21:55 UTC. Transform and shared reader predate both artifacts.
- Refresh emphasis: Independently unpivoted and compared every 2025 demographic source cell with gold, including suppressed and blank cells. Repeated this for the revised 2024 file.

## Files Reviewed

- Transform: `src/etl/education/gosa/enrollment_demographic_shares/transform.py`
- Shared bronze reader: `src/etl/education/gosa/_enrollment_subgroup_programs_shared.py`
- Contract: `contracts/education/enrollment_demographic_shares.odcs.yaml`
- Bronze files: all 22 files in `data/bronze/education/gosa/enrollment_by_subgroup_programs/` (2004-2025); inspected actual CSV rows from 2004, 2011, 2023, 2024, 2025 and workbook sheets for 2005-2007, 2009-2010, 2012
- Gold files: all 64 Parquet files in `data/gold/education/enrollment_demographic_shares/year=*/`, with full cell reconciliation of 2024 and 2025
- Manifest: `data/gold/education/enrollment_demographic_shares/_transform_manifest.json`
- Validation report: `data/gold/education/enrollment_demographic_shares/_validation.json`
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, the data-cleaning standards and code-review checklist, ETL workflow skills, `AGENTS.md`, `src/etl/education/CLAUDE.md`, and the shared bronze `bronze-data-structure.md`

## Contract Verification

- Schema/parquet column match: PASS — all 64 files have the seven contract columns in order: `year`, `district_code`, `school_code`, `demographic`, `met_ayp`, `improvement_status`, `enrollment_ratio`; all have one common schema.
- Column roles and grain: PASS — year and three FKs form the natural grain; AYP fields are entity-year attributes excluded from grain. Observed 2025 keys are unique at all three detail levels.
- Metric units and derived quality checks: PASS — `enrollment_ratio` has `unit: ratio`; source 0-100 values are divided by 100. The contract checks non-negativity and an authored 1.5 upper guard, race and sex partitions, era gaps, AYP behavior, and the 12-row demographic grid.
- Categorical enums: PASS — 12 observed demographic keys, two AYP values, and five improvement-status values match contract and manifest. Every manifest `unmapped_count` is zero.
- Detail levels and layout metadata: PASS — `schools`, `districts`, `states`; year partitions span 2004-2025. No state files exist in 2009-2010 because those source files lack state rows.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)` school, and demographic descriptors are present; validation resolves all 255 district, 2,953 school, and 12 demographic keys.
- Schema hash/version consistency: PASS — `version: 2.0.0` matches the transform's grain declaration; contract hash is `722d179db8baebdb238b7d106216caf5bd9fe11d9f3f9ff1f8f35a5caccb37c3`. Contract includes 2025 in year range and available years, and was emitted with the current manifest/gold run.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, 24 passes, zero failures, zero warnings; timestamp follows the manifest by about 85 seconds.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, grain, all 13 contract quality SQL checks, FKs, and canonical vocabulary pass.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — race and male/female sums, AYP constancy and retirement, era-gap NULLs, and the 12-demographic grid have authored checks.

## Manifest Verification

- Files processed coverage: PASS — manifest lists exactly the 22 current source filenames; 2025 is `era_c_2023_2025`, 2,532 bronze rows, with the same 38-column layout as 2024. All 22 source hashes match the bronze profile.
- Categorical and recode coverage: PASS — wide Asian becomes `asian_pacific_islander`; the other 11 demographic columns, AYP yes/no, and five improvement codes map to observed gold values. No unmapped values.
- Row-count reconciliation: PASS — manifest says 53,896 bronze and 645,384 gold rows across 22 years; actual gold has 645,384 rows. Every year's count matches. In 2025, 2,532 × 12 = 30,384, with zero filtered rows.
- Metric stats sanity: PASS — 2025 has 24,652 populated shares, 5,732 NULLs, minimum 0.001 and maximum 1.0, matching direct gold inspection. Source `TFS` and blanks account for NULLs; no other nonnumeric source token was found in 2025 demographic cells.

## Row and Join Accounting

- Bronze file/year disposition: PASS — each year has one source file and gold partition. Multi-sheet 2005-2008 workbooks include school, system, and state sheets; the 2006 `.csv` is an XLS by content. The 2009/2010 workbooks have no state data; empty 2009 placeholder sheets carry no observations. Program count/rate fields feed the sibling topic; name/grade fields are dimension attributes.
- Filter accounting: PASS — 2004's malformed `ID='2'` row has no other values and is explicitly filtered. No 2025 source rows are filtered. Manifest records one malformed-row removal and 1,356 long-row dedup removals (109 × 12 in 2004, 4 × 12 in 2009).
- Join accounting: N/A — neither shared reader nor topic transform joins a lookup/dimension table. Direct key formatting is followed by generic FK validation.
- Deduplication accounting: PASS — 2004 has 109 repeated source IDs; 2009 has four. The 2009 `768:ALL` and `770:ALL` pairs differ only in name/grades, and the others are identical; fact-bearing values agree. A pre-dedup guard checks shares and both AYP fields. The retained 2004 `781:ALL` row has source Asian 2 and ED 61, yielding one gold row each at 0.02 and 0.61.
- Aggregation/unpivot accounting: PASS — each surviving wide entity row emits exactly 12 demographic rows; no share is averaged or summed. In 2025, source levels are 208 district, 2,323 school, one state; gold levels are 2,496, 27,876, 12 rows respectively.

## Reconciliation Checks

- Artifact freshness: PASS — source inventory/hashes match bronze profile and manifest; gold totals match manifest.
- Contract freshness: PASS — seven columns and order match every gold file; 2025 coverage is present. There is no `_metadata.json` dependency.
- Year coverage: PASS — 2004-2025 without gaps; no unexpected year or gold file.
- Row preservation: PASS — independent 2025 keyed full join gives 30,384 matched rows, zero missing/extra keys, zero value mismatches, zero NULL-status disagreements. Revised 2024 similarly gives 30,276 matched rows and zero discrepancies.
- Column coverage: PASS — all 12 source demographic shares enter `enrollment_ratio`; IDs and source year enter keys; AYP columns are retained where published. Program metrics belong to the sibling derived topic.
- Recode accuracy: PASS — actual early and late source values follow explicit maps; AYP sentinels become NULL and observed real codes map without fallback loss.
- Asian-family demographic recodes (§5b): PASS — all source eras publish one Asian column and no Pacific Islander column; gold uses only combined `asian_pacific_islander`.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — no `asian` or `pacific_islander` rows accompany the combined bucket; no subgroup rollup is synthesized.
- Demographic collision aggregation before dedup (§5): N/A — each source demographic is a distinct wide column and the 12 column-to-key mappings are one-to-one. Repeated entity rows agree on fact values.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified in all 64 Parquet files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — absent from all gold schemas.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable enrollment ratio and key names agree with contract; other listed concepts do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when gold has those columns): N/A — neither grade nor subject is a gold column.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one `demographic` and one `enrollment_ratio` column.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — validator resolves all keys, including composite school key.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain excludes denormalized AYP values, enums are present, and FK descriptors include composite school join.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs retain string padding; suppression becomes NULL; published 2025 values stay on 0-1 scale; states/districts have NULL lower geography keys.

## Spot Checks

### Check 1

- Bronze: 2025 CSV, district `601`, `INSTN_NUMBER=ALL`: Asian 1, ED 99, female 49.
- Transform path: shared era-C rename, `/100` scaling and `ALL` nulling (shared reader lines 630-729); demographic unpivot and normalization in topic transform lines 221-281.
- Gold: `year=2025/districts.parquet`, district `601`, school NULL: combined Asian 0.01, ED 0.99, female 0.49.
- Result: MATCH — preserved as 12 long demographic rows.

### Check 2

- Bronze: 2025 CSV, school `891:1898` (Aaron Cohn Regional Youth Detention Center): ED 100, Asian and female blank.
- Transform path: shared era-C casts/scaling (lines 700-729), then uniform 12-column unpivot.
- Gold: `year=2025/schools.parquet`, `891:1898`: ED 1.0, combined Asian NULL, female NULL.
- Result: MATCH — published and missing values preserved.

### Check 3

- Bronze: 2025 CSV, `State`, `ALL:ALL`: Asian 5, ED 68, female 49.
- Transform path: shared `ALL` geography nulling and `/100` scaling, followed by unpivot.
- Gold: `year=2025/states.parquet`, both keys NULL: 0.05, 0.68, 0.49 for those demographics.
- Result: MATCH — source state aggregate preserved without synthesis.

### Check 4

- Bronze: 2004 CSV, `601:1050`: Asian 0, ED 41, `Met AYP=Yes`, `Improvement Status=ADEQ`; separate `ID='2'` row has all other cells NULL.
- Transform path: era-A rename/AYP recode (shared reader lines 509-623), malformed-ID filter (lines 535-549), unpivot/dedup (topic transform lines 293-343).
- Gold: `year=2004/schools.parquet`, `601:1050`: combined Asian 0, ED 0.41, `met_ayp=yes`, `improvement_status=adeq`; no row from `ID='2'`.
- Result: MATCH — valid row preserved, malformed row filtered.

### Check 5

- Bronze: 2011 CSV, `601:0103`: Asian 1, ED 59, LEP blank, male 55, female 45.
- Transform path: era-B rename/cast/scale (shared reader lines 630-729); AYP explicitly NULL from 2011; demographic unpivot.
- Gold: `year=2011/schools.parquet`, `601:0103`: combined Asian 0.01, ED 0.59, English learners NULL, male 0.55, female 0.45; AYP NULL.
- Result: MATCH — suppression and demographic mappings preserved.

## Notes

- The 2025 economically disadvantaged share rises from 2024 in the source; the contract documents uncertain comparability. This review establishes faithful transformation, not the publisher's reason for that change.
- No source rows are aggregated into a new share. The only many-to-one case is removal of matching duplicate entity rows, illustrated by the 2004 `781:ALL` recomputation above.
