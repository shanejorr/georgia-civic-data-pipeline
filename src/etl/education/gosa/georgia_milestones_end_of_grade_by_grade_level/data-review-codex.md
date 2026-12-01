# Data Review: georgia_milestones_end_of_grade_by_grade_level

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: The 2025 refresh preserves every source row and metric, but suppressed Foster Care distributions are served as genuine zero proficiency rates.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first; 2025 refresh prioritized
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all ten bronze SHA-256 values match the structure report. The manifest was generated 2026-10-25 02:29:07 UTC; passing validation followed at 02:32:39 UTC.

## Files Reviewed

- Transform: `src/etl/education/gosa/georgia_milestones_end_of_grade_by_grade_level/transform.py`
- Contract: `contracts/education/georgia_milestones_end_of_grade_by_grade_level.odcs.yaml`
- Bronze files: all ten `data/bronze/education/gosa/georgia_milestones_end_of_grade_by_grade_level/*_YYYY.csv` files, 2015–2019 and 2021–2025; direct row analysis focused on 2015, 2024, and 2025
- Gold files: all 30 year/detail Parquet files inventoried; direct row analysis focused on all detail files for 2015, 2024, and 2025
- Manifest: `data/gold/education/georgia_milestones_end_of_grade_by_grade_level/_transform_manifest.json`
- Validation report: `data/gold/education/georgia_milestones_end_of_grade_by_grade_level/_validation.json`
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, bronze structure report, education domain and data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — 17 properties match 2025 Parquet names, order, and physical types (year Int32, counts Int64, shares Float64, keys/categoricals strings).
- Column roles and grain: PASS — natural grain is year, district, school, demographic, grade, subject; direct 2025 duplicate-key count is zero.
- Metric units and derived quality checks: FAIL — count/proportion units and scale checks are correct, but the authored partition check exempts all Foster Care rows, including proven all-zero placeholders.
- Categorical enums: PASS — actual 2025 grades 03–08, five subjects, and 21 demographic values fit contract enums and manifest mappings; every `unmapped_count` is zero.
- Detail levels and layout metadata: PASS — schools/districts/states exist in each of ten year partitions; 2020 is correctly absent; path template and `year_range: 2015-2025` agree.
- Foreign-key descriptors: PASS — school uses composite `(district_code, school_code)`; validator reports FK pass.
- Schema hash/version consistency: PASS — contract version 1.1.0 and schema hash `692af1c294d3905d0aeceba72f51ac9e4ab6c34b14fd9c9eb4fff20a69a28c7f` are present; 2025 adds no schema or enum value.

## Validator Verification

- `_validation.json` fresh + passing: PASS — 02:32:39 UTC follows the 02:29:07 UTC manifest; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all listed checks pass; the placeholder condition is outside Foster Care-exempt quality SQL.
- Validator warnings explained: PASS — six null-rate warnings concern 2024–2025 tested/beginning/developing counts. In 2025, source `TFS` counts match gold null counts exactly (86,553; 153,536; 135,803).
- §15b quality-check coverage (cross-column invariants authored): FAIL — checks cover partition sums outside Foster Care, cumulative formulas, count bounds, and count/share agreement, but permit all-zero Foster Care distributions with suppressed level counts and a positive tested count.

## Manifest Verification

- Files processed coverage: PASS — all ten CSV files and expected years appear; 2025 has Era 2's 18 columns, `#ASSMT_CD=EOG_by_GRADE`, and `LONG_SCHOOL_YEAR=2024-25`.
- Categorical and recode coverage: PASS — 2025 source distincts are six grades, five subjects, and 21 subgroups. Asian and Native Hawaiian/Pacific Islander are separate source rows.
- Row-count reconciliation: PASS — manifest total bronze/gold is 2,274,031/2,274,031. In 2025, 278,769 source rows equal 55,726 district + 222,676 school + 367 state gold rows. Exact natural-key join: zero unmatched or duplicate rows on either side.
- Metric stats sanity: FAIL — all nine source metrics and two derived cumulatives have zero arithmetic/null mismatches against a full 2025 recomputation, but all-zero placeholders are misrepresented as measured achievement shares.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one CSV per gold year; 2020 has neither source nor gold; no unaccounted CSV or Parquet file.
- Filter accounting: N/A — no source rows are filtered. `#ASSMT_CD` is validated as constant and removed; names and school-year text are intentionally excluded as non-fact fields.
- Join accounting: N/A — no joins/lookups in the transform. Validator checks dimension keys; 2025 bronze has 230 districts and 1,816 school pairs.
- Deduplication accounting: PASS — zero duplicate natural keys before and after dedup in directly inspected 2015, 2024, and 2025 files; manifest records no row loss in any year.
- Aggregation/unpivot accounting: N/A — each bronze row maps to one gold row. No rows collapse; the two cumulative shares are calculated within each row.

## Reconciliation Checks

- Artifact freshness: PASS — checksum inventory, years, schema, and 2025 manifest/gold counts agree.
- Contract freshness: PASS — contract properties match current Parquet and transform declaration; no legacy metadata dependency.
- Year coverage: PASS — 2015–2019 and 2021–2025 only.
- Row preservation: PASS — 2015, 2024, and 2025 have 1:1 bronze/gold key matches; 2025 has 278,769 matches and zero unmatched keys.
- Column coverage: PASS — every fact key, categorical, and source metric is mapped; excluded fields have valid dispositions.
- Recode accuracy: PASS — grade, subject, and demographic mappings match source distincts and contract enums.
- Asian-family demographic recodes (§5b): PASS — Asian and Native Hawaiian/Pacific Islander are separate in bronze and gold.
- Demographic mutual exclusivity (§5a): PASS — no synthesized combined Asian/Pacific Islander row; military labels occur in separate years.
- Demographic collision aggregation before dedup (§5): N/A — no 2025 key or same-year alias collisions.
- Fact-table column order (§1): PASS — year, geography, demographic, grade, subject, metrics.
- Forbidden columns absent (§11/§12): PASS — no topic, detail_level, names, or census IDs in Parquet.
- Canonical column vocabulary (§16): PASS — `num_tested`, padded `grade_level`, `subject`, and proficiency-band names.
- Shared categorical utilities applied (§10a): PASS — grade and subject shared normalizers are called.
- Tidy long format (§9): PASS — grade, subject, and demographic are row values.
- FK keys present in dimension tables (§13): PASS — composite-aware validator FK check passes.
- Contract-driven API semantics: FAIL — `pct_proficient_learner_or_above` is the headline metric; 4,909 placeholder rows in 2025 can be served/charted as measured zero proficiency. Contract `null_semantics.zero_is_real: true` reinforces that reading.
- Standards compliance (§1–§16 catch-all): FAIL — an impossible all-zero achievement distribution with tested students remains as measured zeros instead of NULL (§4b). Other inspected type, scale, suppression, geography, and layout rules pass.

## Spot Checks

### Check 1: 2025 state total

- Bronze: 2025 CSV, state/grade 03/All Students/English Language Arts: 127,195 tested; `PROFICIENT_PCT=23.8`, `DISTINGUISHED_PCT=11.3`.
- Transform path: `_resolve_year`, `_transform_era` lines 405–514, then geography nulling/export.
- Gold: `year=2025/states.parquet`, `all`/`03`/`english_language_arts`: `num_tested=127195`, proficient-or-above `0.351`.
- Result: MATCH — source shares scaled and added correctly.

### Check 2: 2025 suppressed Foster Care placeholder

- Bronze: 2025 CSV row 12,433, district 611/grade 03/Foster Care/Science: 13 tested; all four achievement counts `TFS`; all four percentages `0`.
- Transform path: lines 483–514 cast counts to NULL, pass the zero percentages through, and sum them into cumulative shares.
- Gold: `year=2025/districts.parquet`, district 611/`foster_care`/`03`/`science`: 13 tested, all level counts NULL, all four shares 0.0, headline proficient-or-above 0.0.
- Result: MISMATCH — four zero shares are a suppression placeholder, not measured zero achievement among 13 tested students.

### Check 3: 2025 valid Foster Care shortfall

- Bronze: 2025 CSV, state/grade 03/Foster Care/English Language Arts: 732 tested; level counts 414+202+89+21=726; proficient/distinguished percentages 12.2 and 2.9.
- Transform path: lines 483–514 preserve the published counts/shares and derive the cumulative.
- Gold: `year=2025/states.parquet`: 732 tested, proficient-or-above 0.151; six tested students have no published achievement level.
- Result: MATCH — valid documented source shortfall is preserved.

### Check 4: Earlier era and suppression

- Bronze: 2015 CSV, district 732/school 101/grade 8/Economically Disadvantaged/Mathematics: 102 tested, 26 proficient, distinguished count `TFS`, percentages 25.5 and 3.9.
- Transform path: school code padded to `0101`, grade to `08`, count suppression to NULL, shares divided by 100.
- Gold: `year=2015/schools.parquet`: same keys, 102 tested, distinguished count NULL, proficient-or-above 0.294.
- Result: MATCH — source row preserved, normalized, and correctly derived.

### Check 5: Era 2 continuity

- Bronze: 2024 CSV, state/grade 03/All Students/English Language Arts: `#ASSMT_CD=EOG_by_GRADE`, 123,635 tested, proficient/distinguished percentages 25 and 13.7.
- Transform path: constant checked and removed; shared Era 2 transform scales percentages.
- Gold: `year=2024/states.parquet`: 123,635 tested; proficient-or-above 0.387.
- Result: MATCH — same schema path as 2025.

## Required Fixes

### Fix 1: Null suppressed all-zero Foster Care distributions

- **Severity**: HIGH
- **Issue**: All four reported zero achievement percentages on Foster Care rows with all four level counts suppressed are placeholders. Gold treats them as genuine zero shares and derives a zero headline proficiency rate. This affects 4,909 rows in 2025 (4,723 with tested count `TFS`, 186 with a positive published tested count), and the pattern also exists in 2022–2024.
- **Evidence**: Bronze `data/bronze/education/gosa/georgia_milestones_end_of_grade_by_grade_level/georgia_milestones_end_of_grade_eog_assessment_by_grade_2025.csv` row 12,433 says 13 tested, four `TFS` level counts, and four zero percentages. Gold `data/gold/education/georgia_milestones_end_of_grade_by_grade_level/year=2025/districts.parquet` serves district 611/grade 03/`foster_care`/`science` with all level counts NULL but four zero shares and proficient-or-above 0.0. Transform lines 483–514 null the counts but preserve and sum the zeros. Four achievement levels cannot all have zero students when 13 were tested; the bronze structure report identifies this pattern as a placeholder.
- **Location**: `src/etl/education/gosa/georgia_milestones_end_of_grade_by_grade_level/transform.py:483`
- **Suggested fix**: Identify Foster Care rows with all four level counts suppressed and all four published percentages zero; set the four percentage metrics to NULL before deriving both cumulative shares, while preserving the row and tested count. Add an authored quality check that rejects this impossible measured distribution, then re-emit the contract and rerun the transform/validator. Make the emitted null/zero semantics accurate for any remaining source placeholders.

## Notes

- The full 2025 natural-key join matched all 278,769 source rows, nine directly sourced metrics, and both derived metrics with zero numeric/null differences. The finding concerns interpreting source placeholders as measured zeros.
- No rows collapse into one gold row; a multirow aggregate recomputation is not applicable. Both within-row cumulative formulas were recomputed for every 2025 row.
- Only this review report was overwritten; existing worktree changes elsewhere were left untouched.
