# Data Review: state_charter_financial_performance

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 2,165 bronze observations and 337 derived indicator totals reconcile exactly to all 2,502 gold rows; framework maxima, categorical recodes, keys, and published designation cross-checks are correct.

## Summary

- Review date: 2026-10-27
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — current bronze SHA-256 matches profiling; transform and shared helper predate the manifest; validation is newer and passing. An in-memory replay of the current transform produces the exact gold DataFrame.
- Coverage: exhaustive source-record and gold-record comparison, both metrics on every row, all categorical mappings, all six years, all three framework eras, and all 337 total formulas. No source observations were filtered or deduplicated away.
- Independence: no prior topic review report was read. Only this report was written; the transform, validator, contract, bronze, and gold were not changed or regenerated.

## Files Reviewed

- Transform: `src/etl/education/scsc/state_charter_financial_performance/transform.py`.
- Shared topic helpers: `src/etl/education/scsc/_shared.py`.
- Contract: `contracts/education/state_charter_financial_performance.odcs.yaml`.
- Bronze files: `data/bronze/education/scsc/state_charter_financial_performance/scsc_financial_data.csv` (2,165 records), `bronze-data-structure.md`, and `_provenance.md` inventory. The CSV is the only input data file; the Markdown files are documentation.
- Gold files: all six `data/gold/education/state_charter_financial_performance/year=2020/districts.parquet` through `year=2025/districts.parquet`.
- Manifest: `data/gold/education/state_charter_financial_performance/_transform_manifest.json`.
- Validation report: `data/gold/education/state_charter_financial_performance/_validation.json`.
- Framework evidence: `data/bronze/education/scsc/_reference/scsc_cpf_framework_2019-20.pdf`, `scsc_cpf_framework_2020-21.pdf`, `scsc_cpf_framework_2021-22.pdf`, and `scsc_cpf_framework_2022-23.pdf` (financial tables, pp. 7–8); `scsc_cpf_framework_2023-24.pdf` (pp. 7–11); `scsc_cpf_framework_2024-25.pdf` (pp. 6–10). Text was extracted directly from the local PDFs without creating files.
- Additional source reconciliation: all 96 New/Old Method financial pages for 48 schools in `data/bronze/education/scsc/_reference/scsc_cpf_report_all_schools_2024-25.pdf`; all 240 rows of `data/bronze/education/scsc/state_charter_accountability_designations/scsc_school_summary_data.csv` for financial designation comparison.
- Dimensions: `data/gold/education/_dimensions/districts.parquet`, `schools.parquet`, and their contracts under `contracts/education/_dimensions/`.
- Supporting context: `CLAUDE.md` / its `AGENTS.md` symlink, `src/etl/CLAUDE.md`, `src/etl/education/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`; the data-cleaning standards and checklist and bronze, transform, review, fix-from-reviews, and full-pipeline workflow instructions; relevant shared reader, transformer, and contract-emitter code.

## Contract Verification

- Schema/parquet column match: PASS — every partition has exactly `year`, `district_code`, `school_code`, `indicator`, `measure`, `points_earned`, `points_possible`, in that order.
- Column roles and grain: PASS — roles are year, district FK, school FK, two categoricals, and two metrics. The natural key is `(year, district_code, school_code, indicator, measure)`; there are no duplicate keys. `school_code` is explicitly nullable and NULL on every district-level row.
- Metric units and derived quality checks: PASS — both whole-number point fields are `Int64`, contract `integer`/`bigint`, `unit: score`, bounded 0–100. These are points, not ratios or percentages. `points_earned` is the sole key metric; `points_possible` contextualizes the same scoring event and is not a count component. All 2,502 rows satisfy earned <= possible.
- Categorical enums: PASS — the two indicator values and 13 measure values (12 source measures plus derived `all`) exactly equal actual gold distinct values. Both categoricals contribute to grain; only `measure` declares a total.
- Detail levels and layout metadata: PASS — `detail_levels: [districts]`, `default_detail: districts`, partition column `year`, years 2020–2025, and the year/detail path template match all six actual files. Local and S3 server descriptors are present; no unexpected or empty gold files exist.
- Foreign-key descriptors: PASS — district keys reference `districts.district_code`; the school descriptor correctly uses composite `(district_code, school_code)`, matching the school dimension contract. No populated school key requires resolution here.
- Schema hash/version consistency: PASS — version `1.0.0`, active contract `education.state_charter_financial_performance`, domain `education`, sub-topic `scsc`. Recomputing the emitter's schema hash yields `ea6346bea5592cb67e4b7ba3598f306506c5ba6c82c9dab2fa7c9708e688f98b`, exactly the stored hash. Capturing `_emit_contract()` arguments in memory confirms authored types, nullability, units, bounds, key metric, non-additivity, and series breaks agree with the current contract.
- API interpretation: PASS — `indicator` is explicitly non-additive across the two separate 100-point scores; `measure=all` is the within-indicator total. Series breaks at 2024 and 2025 explain changing measures, weights, and scoring methods. The contract explicitly distinguishes the 2025 New Method points here from SCSC's higher-of-two-methods published score.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-27T16:32:48.995356+00:00`; validation timestamp `2026-10-27T16:37:24.999739+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 20 checks pass, with zero failures and zero warnings. This includes `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql` (14 SQL checks), `foreign_keys`, `canonical_vocabulary`, geography nulling, data types, and suppression checks.
- Validator warnings explained: N/A — none reported. Neither metric has NULLs in any year.
- §15b quality-check coverage (cross-column invariants authored): PASS — nine authored checks enforce NULL school keys, exactly one reconciled total per indicator for each metric, 100 possible points per total, earned <= possible, consistent maxima within year/indicator/measure, the oversight start year, enrollment variance's era-dependent indicator, and complete measure-set counts. The other five SQL checks cover non-empty output, both enums, and both metric ranges. No missing applicable cross-column invariant was identified.

## Manifest Verification

- Files processed coverage: PASS — the single multi-year CSV is recorded once per data year, with correct six-column inventory and all 2,165 source records accounted for. Documentation files are not data inputs. No unacknowledged read-loss events exist; physical data lines, independent CSV records, and shared-reader records all equal 2,165.
- Categorical and recode coverage: PASS — every observed source indicator and cleaned measure is represented by its exact manifest map, with `unmapped_count: 0` for both. The manifest's measure mapping describes source rows before totals; the additional gold value `all` is explicitly explained by six `derived` events accounting for 337 rows, not an unmapped source value.
- Row-count reconciliation: PASS — manifest total 2,502 and every per-year count exactly match Parquet. All 337 extra rows are accounted for as indicator totals; recorded filtering is zero.
- Metric stats sanity: PASS — independently recalculated count, NULL count, minimum, maximum, and rounded mean match all 12 year/metric entries. Earned points range 0–100; possible points are exactly 10, 15, 20, 25, or 100. Every original earned value is preserved exactly.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one CSV, one column era, and three framework eras. Every record survives as one measure observation; the transformation appends totals without replacing source measures.
- Filter accounting: N/A — no source-record filter. Removed records: zero. The `-` category is a real source category, not a suppression instruction; all 582 such rows survive under fiscal management and oversight.
- Join accounting: PASS — the framework lookup has 52 unique `(year, indicator, measure)` keys (7 in each of 2020–2023, 12 in each of 2024–2025). Its validated many-to-one left join preserves 2,165 rows, has zero unmatched source keys, zero NULL maxima, zero unused framework keys, and no multiplication. The completeness-check join uses a six-row, one-row-per-year expected-count table against 240 school-year groups; all years match and no incomplete school-year is found. These are the transform's only joins. Dimensions are not joined during transformation.
- Deduplication accounting: PASS — source `(system_id, school_year, fin_measure_text)` keys and normalized natural keys are unique. Before/after dedup counts are 2,165/2,165. The collision guard precedes dedup, and the higher-points defensive tie-break is never exercised; no distinct observation is collapsed.
- Aggregation/unpivot accounting: PASS — source is already long, so no unpivot is needed. Aggregation creates 337 additional rows by `(year, district_code, school_code, detail_level, indicator)`; every earned total equals its source-points sum and every possible-points total equals 100. Original measure rows remain intact. No aggregation crosses indicators.

The complete ledger is below. All files are `scsc_financial_data.csv`; all output is `districts.parquet`. Read, normalized, joined, and post-dedup source-row counts are identical in each year.

| Gold year | Source rows / post-dedup rows | Schools | Fiscal viability source rows | Oversight source rows | Derived totals | Gold rows | Removed |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2020 | 210 | 30 | 210 | 0 | 30 | 240 | 0 |
| 2021 | 245 | 35 | 245 | 0 | 35 | 280 | 0 |
| 2022 | 259 | 37 | 259 | 0 | 37 | 296 | 0 |
| 2023 | 287 | 41 | 287 | 0 | 41 | 328 | 0 |
| 2024 | 588 | 49 | 294 | 294 | 98 | 686 | 0 |
| 2025 | 576 | 48 | 288 | 288 | 96 | 672 | 0 |
| Total | 2,165 | 240 school-years | 1,583 | 582 | 337 | 2,502 | 0 |

There are 51 distinct charter district codes across the six years. Expansion is exactly 8/7 through 2023 and 14/12 thereafter. As an additional accounting checksum, sums of original earned points and sums of the corresponding derived totals both equal 2,435, 3,210, 3,190, 3,530, 7,710, and 7,715 by year. These sums are reconciliation checks, not a recommendation to pool different schools or indicators.

## Reconciliation Checks

- Artifact freshness: PASS — bronze CSV SHA-256 `e4ac68e43783604794dc7406afb0d62e888f05a34d4016f396282b0ea50d23ee` matches profiling. Transform mtime `2026-10-27T16:32:10.648239+00:00` and helper mtime `2026-10-27T16:27:20.549975+00:00` predate the manifest. The in-memory transform, dedup, and total-generation replay exactly equals the sorted gold DataFrame, including schema.
- Contract freshness: PASS — contract mtime `2026-10-27T16:32:49.057379+00:00` follows manifest generation and precedes validation; its declaration, enums, layout, and hash agree with current transform/gold. No `_metadata.json` dependency was used.
- Year coverage: PASS — six consecutive ending years 2020–2025, correctly derived from `2019-2020` through `2024-2025`; no fabricated or missing year.
- Row preservation: PASS — independent reconstruction using Python's CSV reader and independently specified framework constants yields exactly 2,502 natural-key/value pairs: zero missing, zero additional, and zero differing metric pairs compared with Parquet.
- Column coverage: PASS — every source key, categorical, and metric has an explicit disposition, as recorded below; `school_name` is correctly excluded as a dimension attribute.
- Recode accuracy: PASS — all three raw categories and all 12 source measure labels were checked exhaustively. Category counts are Near Term 1,103; Sustainability 480; dash 582. Curly-apostrophe/trailing-space normalization affects the 97 own-policies observations and preserves their meaning. No fallback category reaches gold.
- Asian-family demographic recodes (§5b): N/A — no demographic source field or gold column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic breakdown.
- Demographic collision aggregation before dedup (§5): N/A — no demographics or recode collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual seven-column order matches contract and authored declaration.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in any gold partition.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — no forbidden variant; topic-specific point names express the actual metrics.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — indicator and measure are row categoricals, not metric-column suffixes.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 51 district keys resolve uniquely, comprising 40 commission charters and 11 state charters. Each has exactly one school in the school dimension. School keys are NULL throughout; the composite school FK descriptor remains correct. Unrelated dimension rows are expected and do not participate in any transform join.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — correct headline points metric, independent indicator/measure filters, documented indicator non-additivity, `all` total semantics, and explicit series breaks. No raw financial ratio is mislabeled as a point score or vice versa.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — natural string IDs retain all seven digits; year is Int32; whole-number point scores are Int64 as explicitly declared and validated; no suppression residue or impossible score survives. Shared harmonization, geography nulling, NULL-spike checks, pre-export validation, and final contract-driven validation are called in the expected order.
- Published financial designations: PASS — applying the documented 80/70 thresholds to one indicator through 2023 and both indicators from 2024 reproduces the sibling source CSV's financial designation for all 240 school-years, with zero unmatched keys or disagreements. This is an independent cross-check, not an extra gold metric.

### Field-level lineage

| Gold field / source field | Source and transformation | Disposition |
|---|---|---|
| `year` | `school_year`, checked consecutive four-digit years; ending year -> Int32 (`_shared.add_year_and_record_file`) | All six years preserved |
| `district_code` | `system_id`, checked seven-digit 782/783 code; string padding does not truncate (`_shared.add_district_keys`) | All 51 keys preserved |
| `school_code` | Explicit NULL constant for district detail | Valid domain-standard key shape |
| `indicator` | `fin_measure_category`: Near Term/Sustainability -> `fiscal_viability`; dash -> `fiscal_management_and_oversight` | All 2,165 observations preserved; old 70/30 categories deliberately combined into their rated 100-point score |
| `measure` | `fin_measure_text`, apostrophe normalization, trim, exact strict map; `all` only on derived totals | 12 source codes plus one documented derived code |
| `points_earned` | `measure_value` -> checked integer; indicator totals sum these source values | Exact preservation plus 337 recomputed totals |
| `points_possible` | Governing framework's year/indicator/measure maximum, joined many-to-one; totals sum maxima | All 52 lookup entries verified against PDF financial tables; each indicator totals 100 |
| `school_name` | Dimension attribute; not selected into fact output | Correct intentional field exclusion; no row excluded |

### Exhaustive measure recode evidence

Each of the first seven source labels occurs 240 times; each remaining label occurs 97 times. All mapped observations match gold at the appropriate year/district/indicator key.

| Bronze label after documented punctuation/space cleanup | Gold measure |
|---|---|
| Current Ratio | `current_ratio` |
| Unrestricted Days Cash | `unrestricted_days_cash` |
| Enrollment Variance | `enrollment_variance` |
| Annual Debt to Income (DTI) | `annual_debt_to_income` |
| Default | `default` |
| Efficiency Margin | `efficiency_margin` |
| Debt to Asset Ratio | `debt_to_asset_ratio` |
| Adherence to GAAP Standards | `adherence_to_gaap_standards` |
| Adherence to Federal Financial Requirements | `adherence_to_federal_financial_requirements` |
| Adherence to the Local Units of Administration Manual | `adherence_to_the_local_units_of_administration_manual` |
| Adherence to the School's Own Financial Policies and Procedures | `adherence_to_the_schools_own_financial_policies_and_procedures` |
| Timely Audit Submission | `timely_audit_submission` |

Framework maxima independently agree with the transform: through 2023 the seven viability maxima are 15,15,15,15,10,15,15; in 2024 viability is current ratio 15, cash 20, debt/income 20, default 10, efficiency 15, debt/assets 20; in 2025 debt/income becomes 25 (20 plus 5 building-related-debt points), debt/assets becomes 15. Oversight maxima from 2024 are 20,15,15,20,10,20 in framework measure order. Enrollment variance moves to oversight and falls from 15 to 10 available points in 2024.

## Spot Checks

Source line numbers below include the CSV header. All source rows refer to `data/bronze/education/scsc/state_charter_financial_performance/scsc_financial_data.csv`; gold rows refer to the corresponding `year=YYYY/districts.parquet` under the topic gold directory. `school_code` is NULL in every trace.

### Check 1: Earliest framework and derived total

- Bronze: line 85, Atlanta Heights Charter School `7830410`, `2019-2020`, Near Term / Current Ratio / 15. Its seven earned measure points are 15 + 15 + 10 + 15 + 10 + 10 + 10.
- Transform path: `transform.py:464–516` reads/maps/keys the record; `:376–427` attaches maxima; `:430–456` derives its indicator total.
- Gold: `(2020, 7830410, fiscal_viability, current_ratio)` = earned 15, possible 15; `measure=all` = earned 85, possible 100. Independently, 15+15+10+15+10+10+10 = 85 and framework maxima sum to 100.
- Result: MATCH — original observation preserved, total correctly aggregated; source categories were intentionally combined into the rated financial score.

### Check 2: COVID enrollment-variance scoring

- Bronze: line 941, Georgia Cyber Academy `7820120`, `2020-2021`, Near Term / Enrollment Variance / 15. All 35 enrollment-variance records in that year carry 15.
- Transform path: `transform.py:490–508`, year derivation, strict measure/category maps, and year-specific framework lookup.
- Gold: `(2021, 7820120, fiscal_viability, enrollment_variance)` = 15 earned / 15 possible; its total is 100 / 100.
- Result: MATCH — the points are published source values, not filled defaults. The full-credit COVID rule is independently stated in the 2020-21 framework, p. 7.

### Check 3: Dash category and genuine zero in the 2024 framework

- Bronze: line 114, Atlanta Heights `7830410`, `2023-2024`, category `-`, Adherence to Federal Financial Requirements / 0.
- Transform path: `_restore_dash_category`, `transform.py:323–354`, reverses the shared reader's dash-to-NULL treatment before strict mapping; `:495–508` maps to the new oversight indicator and attaches its maximum.
- Gold: `(2024, 7830410, fiscal_management_and_oversight, adherence_to_federal_financial_requirements)` = 0 earned / 15 possible, not a NULL score. Its oversight total is 20+0+10+10+10+20 = 70 / 100; viability separately totals 15+20+20+10+15+0 = 80 / 100.
- Result: MATCH — both the real zero and the real dash-category observation survive. The two separate totals correctly imply Approaches, matching the published designation.

### Check 4: Curly apostrophe and trailing whitespace

- Bronze: line 116, same 2024 Atlanta Heights school-year; raw label `Adherence to the School’s Own Financial Policies and Procedures `, category `-`, earned 10.
- Transform path: `transform.py:499–504` straightens U+2019; shared `map_categorical` strips whitespace and uses the explicit measure mapping.
- Gold: `(2024, 7830410, fiscal_management_and_oversight, adherence_to_the_schools_own_financial_policies_and_procedures)` = 10 / 20.
- Result: MATCH — deterministic, meaning-preserving normalization; all 97 observations with this raw spelling reconcile, without collision or dropped rows.

### Check 5: Latest framework, changed maximum, and New/Old Method distinction

- Bronze: line 980, Georgia Cyber Academy `7820120`, `2024-2025`, Near Term / Annual Debt to Income (DTI) / 20. Its viability measure points sum to 15+20+20+10+15+15 = 95.
- Transform path: `transform.py:212–217` defines the 2025 25-point debt/income maximum; `:376–427` attaches it; `:430–456` adds the indicator total.
- Gold: `(2025, 7820120, fiscal_viability, annual_debt_to_income)` = 20 / 25 and `measure=all` = 95 / 100. The local 2024-25 report explicitly shows New Method 95 (p. 162), Old Method 100 (p. 163), and published higher score 100 (p. 159).
- Result: MATCH — gold faithfully preserves the download's New Method points and does not fabricate Old Method values. The contract expressly explains why the published higher score differs.

### Check 6: Latest-era zero and lower total

- Bronze: line 1657, Rocky Creek Charter Academy `7830649`, `2024-2025`, Near Term / Unrestricted Days Cash / 0.
- Transform path: `transform.py:357–428` preserves integer zero and supplies the framework maximum; total derivation remains within its indicator.
- Gold: `(2025, 7830649, fiscal_viability, unrestricted_days_cash)` = 0 / 20; viability total = 15+0+20+10+15+15 = 75 / 100. Report pp. 283–284 show New 75 / Old 80, consistent with preserving 75 here.
- Result: MATCH — a valid zero is not suppressed, omitted, or replaced with the higher published method.

### Check 7: Full 2025 method and designation reconciliation

- Bronze: all 48 school-years in the latest financial CSV; financial designation comparison uses the sibling original summary CSV.
- Transform path: source points preserved by `transform_file`; within-indicator sums by `_add_indicator_totals`; method limitations authored by `_emit_contract`.
- Gold: every 2025 viability total equals its report's New Method total; all 48 New/Old pairs were parsed directly. The methods tie for 23 schools, New is higher for 8, and Old is higher for 17. Separately, the threshold rule on gold totals reproduces all 240 financial designations across every year, not just 2025.
- Result: MATCH — no source-to-gold or designation discrepancy. The optional prose precision noted below does not change any observation.

## Needs Follow-up

- Optional prose precision: the transform's description/limitations say the 17 higher Old Method scores exceed this table by “5 to 15” points (`transform.py:831–833`, `:977–981`, `:1024–1026`). Parsing all 96 financial method pages finds exactly 5 points for each of those 17 schools; no observed difference is 10 or 15. Tightening that wording to “5 points” would state the observed difference more precisely. The stated broader interval contains the actual differences, the method caveat is already explicit, and all bronze/gold values and designations reconcile; this is not a required data correction.

## Notes

- No early-stop condition occurred. Exhaustive row/value reconciliation and all framework-era checks were completed.
- The current 2025 gold represents the download's New Method scores. It should not be substituted for the report's higher-of-two-methods published viability score; the contract already communicates this distinction.
- No filtered-record trace applies because no source record is intentionally filtered. The negative/disposition check is instead complete source-row preservation plus the correct exclusion of the `school_name` field from fact output.
- The audit did not run `main()`, export data, emit a contract, or rerun the validator because those operations write artifacts. Current functions were replayed only in memory, with contract emission intercepted to inspect arguments; the existing fresh validation output was read.
- Findings apply to the local artifacts reviewed. No remote R2 parity claim is made.
