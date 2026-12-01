# Data Review: medicare_spending_per_capita

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 33,858 gold rows and 304,722 metric cells reconcile to bronze or explicitly documented calculations and masks. No spending transformation defect was found. A nonblocking shared-source documentation error concerning a different measure family is recorded below.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, limited to the Medicare payment family of the shared geographic-variation source.
- Artifact freshness: FRESH — all five bronze checksums match, the current transform predates the manifest, and validation is later and passing. An additional in-memory replay of the current transform and shared helper exactly reproduces every stored gold value; a pure projection of the current contract declaration reproduces the complete stored contract.
- Independent reconstruction: directly parsed both source JSON arrays, independently enumerated the 19 service mappings, and compared all nine metrics at every expected key. There were zero missing keys, extra keys, metric mismatches, or duplicate natural keys. Other-Part-B calculations were independently recomputed with decimal arithmetic and rounding to two/four places.
- No early termination. No transform, source, contract, validator output, or gold data was edited or regenerated on disk.

## Files Reviewed

- Transform: `src/etl/health/cms/medicare_spending_per_capita/transform.py`
- Shared reader and mappings: `src/etl/health/cms/_geographic_variation.py`
- Contract: `contracts/health/medicare_spending_per_capita.odcs.yaml`
- Bronze directory: `data/bronze/health/cms/geographic_variation/`, resolved from this topic's `bronze:` entry in `topic-status.yaml`.
- Bronze data: `gv_state_ga.json` (33 rows), `gv_county_ga.json` (1,760 rows), and `dataset_meta.json` (release metadata and 246-column inventory).
- Source documentation, inspected directly: `2014-2024 Original Medicare Geographic Variation Data Dictionary.pdf` and `Original Medicare Geographic Variation Public Use File Methods Paper.pdf` in that bronze directory. PDF text was extracted to stdout without creating files.
- Bronze profile and provenance: `bronze-data-structure.md` and `_provenance.md` in that directory. The profile was checked against actual files, not treated as authoritative where it disagreed with them.
- Gold: all 22 Parquet files under `data/gold/health/medicare_spending_per_capita/year=2014/` through `year=2024/`, comprising `counties.parquet` and `states.parquet` in each partition.
- Manifest: `data/gold/health/medicare_spending_per_capita/_transform_manifest.json`
- Validation report: `data/gold/health/medicare_spending_per_capita/_validation.json`
- Dimensions: `data/gold/_dimensions/counties.parquet`; `contracts/_dimensions/counties.odcs.yaml` and `contracts/_dimensions/tracts.odcs.yaml`.
- Supporting standards and workflow: root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, the C4 entry in `docs/health-data-sources.md`, and the data-cleaning-standards/checklist, bronze-data-structure, transform-topic, data-review-claude, fix-from-reviews and full-pipeline skill instructions. Relevant metadata, contract emission/reading, transformer and validator utility implementations were also inspected.
- Independence: no prior review report was read.

## Contract Verification

- Schema/parquet column match: PASS — all 22 files contain precisely the same 14 columns in contract order, with `year: Int32`, string geography/category columns, eight `Float64` payment/share metrics, and `num_om_beneficiaries: Int64`. Every row's year matches its partition directory.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_tract`, two categoricals and nine metrics are correctly classified. Grain is `(year, county_fips, tract_geoid, age_bracket, service)`, with geography NULL at state level; all 33,858 keys are unique. Exactly one headline metric is declared: `standardized_payment_per_capita`. The beneficiary count is its published denominator; currency amounts are correctly not marked as count components.
- Metric units and derived quality checks: PASS — six dollar-valued metrics are `currency`, both already-decimal spending shares are `proportion`, and the denominator is `count`. Shares have unit-interval checks; beneficiaries have a nonnegative check; an authored check enforces nonnegative payment values. Dollar figures are not incorrectly divided by 100.
- Categorical enums: PASS — the three age values and 19 services exactly match source semantics, manifest mappings, actual gold values and contract enums. Every contract value-coverage entry was checked against non-NULL headline observations.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition column `year`, year range and available years 2014–2024, local/S3 paths and path template all agree with disk. The health-standard `tract_geoid` column is always NULL.
- Foreign-key descriptors: PASS — county and tract FKs target the corresponding global dimensions and their declared natural primary keys. All 159 populated county keys resolve; no tract key is populated.
- Schema hash/version consistency: PASS — version `1.0.0`; stored schema, current authored schema and independently recomputed hash all agree on `d89ae00c201b95ca0773106b219f78a4030bae90920219cb74b825b38dea69d6`. The entire current contract projection also equals the stored YAML document, including prose, checks, coverage and pooling declarations.
- Consumer semantics: PASS — the contract distinguishes Original Medicare from all Medicare enrollment, standardized from actual spending, state-only age brackets, suppressed cells, calculated other-Part-B values and undefined per-user averages. `pooled_rates` declares amount/beneficiaries for both per-capita variants. `non_additive` correctly prevents adding the repeated beneficiary denominator across services and adding standardized to actual variants. Standardization is described as price adjustment, without a claim of risk adjustment.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T11:06:02.662756+00:00`; validation timestamp `2026-10-28T11:07:27.680873+00:00`; `passed: true`, 22 passing checks, zero failures and zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all appear as passing in the runtime report. A read-only execution of the 28 current contract SQL checks also passed without rewriting `_validation.json`.
- Validator warnings explained: N/A — none reported. The gradual increase in suppressed service rows is present in bronze and reproduced exactly, rather than caused by casting or an era boundary.
- §15b quality-check coverage (cross-column invariants authored): PASS — 17 topic checks and five shared checks supplement six emitter checks. They cover service amounts and shares versus totals, amount/count and amount/total formulas, per-user bounds, co-suppression, total completeness, repeated beneficiaries, age partition sums, valid years, no tracts, complete county coverage and state-only age detail. The Washington 2024 standardized-sum exception is explicitly pinned during transformation and disclosed in the contract; the actual-payment checks retain it normally.

## Manifest Verification

- Files processed coverage: PASS — the two observation files are both listed, with actual row counts 33/1,760 and all 246 source headers in their actual order. Their manifest year `2024` labels the multi-year release; actual row accounting covers every year from 2014 through 2024. Metadata is read for release/schema information; the two PDFs are documentation rather than observation files.
- Categorical and recode coverage: PASS — every age mapping and all 19 service-prefix mappings were verified against actual source values/headers and gold. Both `unmapped_count` values are zero. No unknown/other fallback swallows a real service.
- Row-count reconciliation: PASS — 1,793 source rows minus 11 explicitly filtered unknown-county rows = 1,782 retained rows; each expands to 19 services, yielding 33,858 gold rows. The manifest's derived `total_filtered: 0` reflects expansion; its explicit filter ledger correctly records 11 removals, one per year.
- Metric stats sanity: PASS — all 99 metric/year summaries reconcile to current Parquet counts, null proportions, minima, maxima and rounded means. Source-marker accounting also agrees in all 81 nonzero groups, totaling 18,225 suppressed cells including temporary users used for masking. No `NA` occurs in this topic's selected payment/denominator/user fields after excluding GA-UNKNOWN.
- Read loss and masking: PASS — JSON input/output row counts match exactly, with no read-loss events. Each per-user metric has exactly 129 documented zero-user masks: IRF 7, LTCH 119 and outpatient dialysis 3. Counts and all other values on these rows remain intact.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one 246-column schema in both files and all 11 years; no header rows, sheets, overlapping releases or silently skipped files. Every source value is a string, and every source key is unique before filtering.
- Filter accounting: PASS — only `BENE_GEO_CD = '13000'` is removed (`_geographic_variation.py:592-609`, called at `transform.py:1259`). All 11 rows are explicitly named GA-UNKNOWN, and their 2,651 non-key cells consist of 2,403 `*` and 248 `NA` markers. They are not county observations and carry no published figure. Both state age brackets are retained.
- Join accounting: PASS — the county-name assertion uses 159 distinct source county/name pairs and a dimension containing 159 unique FIPS keys. Its left join returns 159 rows, with zero unmatched keys on either side and zero name mismatches after case folding. This assertion does not attach dimension columns to facts. The state-versus-county diagnostic joins have one state row and one aggregated county row per year: 11 keys on each side, zero unmatched keys and 11 results for each metric. Those diagnostics never replace CMS's state figures. No observation-producing merge exists.
- Deduplication accounting: PASS — zero duplicate `(YEAR, BENE_GEO_CD, BENE_AGE_LVL)` source keys; zero duplicate projected gold grain keys before or after the documented beneficiary-count tie-break. The collision guard and deduplication at `transform.py:1287-1300` therefore remove zero rows. Only the expected `state`/`county` levels reach this step.
- Aggregation/unpivot accounting: PASS — all retained source rows expand exactly 19-fold at `transform.py:1263`; each service receives its own source payment block. No source observations collapse into a synthesized gold total. Group/window operations provide the all-services denominator or diagnostic sums, preserving all rows. Concrete service-sum, age-sum and calculated-value recomputations appear below.

### Ledger by year and detail

Every year has 160 county source rows (159 counties plus GA-UNKNOWN) and three state source rows. Each retained county contributes 19 rows; each retained state bracket contributes 19 rows.

| Year | Bronze rows | GA-UNKNOWN removed | County gold | State gold | Suppressed service rows | Zero-user rows masked per per-user metric |
|---|---:|---:|---:|---:|---:|---:|
| 2014 | 163 | 1 | 3,021 | 57 | 158 | 10 |
| 2015 | 163 | 1 | 3,021 | 57 | 159 | 2 |
| 2016 | 163 | 1 | 3,021 | 57 | 162 | 3 |
| 2017 | 163 | 1 | 3,021 | 57 | 161 | 5 |
| 2018 | 163 | 1 | 3,021 | 57 | 165 | 6 |
| 2019 | 163 | 1 | 3,021 | 57 | 171 | 2 |
| 2020 | 163 | 1 | 3,021 | 57 | 183 | 8 |
| 2021 | 163 | 1 | 3,021 | 57 | 202 | 12 |
| 2022 | 163 | 1 | 3,021 | 57 | 217 | 15 |
| 2023 | 163 | 1 | 3,021 | 57 | 218 | 29 |
| 2024 | 163 | 1 | 3,021 | 57 | 229 | 37 |
| **Total** | **1,793** | **11** | **33,231** | **627** | **2,025** | **129** |

Suppressed service rows retain their beneficiary count and have all eight payment/share fields NULL. All 2,025 such rows are counties. Additional NULLs in each per-user metric are 3,564 structurally unpublished all/other-Part-B figures and 129 zero-user masks: `2,025 + 3,564 + 129 = 5,718`.

### Ledger by service

Each service has exactly 1,782 rows, comprising 1,749 county rows and 33 state rows. Prefixes below exhaust the spending blocks in the source.

| CMS prefix | Gold service | Suppressed rows | Additional zero-user masks per per-user metric |
|---|---|---:|---:|
| TOT | all | 0 | N/A; per-user not published |
| IP | inpatient | 0 | 0 |
| OP | outpatient | 0 | 0 |
| ASC | ambulatory_surgery_center | 3 | 0 |
| SNF | skilled_nursing_facility | 53 | 0 |
| IRF | inpatient_rehabilitation_facility | 524 | 7 |
| LTCH | long_term_care_hospital | 1,167 | 119 |
| HH | home_health | 9 | 0 |
| HOSPC | hospice | 52 | 0 |
| EM | evaluation_and_management | 0 | 0 |
| PRCDRS | procedures | 0 | 0 |
| TESTS | tests | 0 | 0 |
| IMGNG | imaging | 0 | 0 |
| DME | durable_medical_equipment | 0 | 0 |
| OP_DLYS | outpatient_dialysis_facility | 202 | 3 |
| FQHC_RHC | fqhc_and_rural_health_clinic | 14 | 0 |
| AMBLNC | ambulance | 1 | 0 |
| TRTMNTS | treatments | 0 | 0 |
| PTB_OTHR_SRVCS | other_part_b_services | 0 | N/A; per-user not published |

### Field-level lineage and source-column disposition

For the 17 ordinary services, `<P>` is the exact prefix in the table above. Total rows read the four corresponding `TOT_MDCR_*` columns. Source shares already use 0–1 scale.

| Gold field | Bronze input or documented derivation | Transform path |
|---|---|---|
| year | `YEAR`, calendar year, strict Int32 cast | shared `add_keys`, invoked at line 1259 |
| county_fips | `BENE_GEO_CD` unchanged on counties; NULL on state rows | shared `add_keys`; geography nulling at lines 1301–1305 |
| tract_geoid | NULL string constant; source has no tract grain | shared `add_keys` |
| age_bracket | `All -> all`, `<65 -> under_65`, `>=65 -> 65_plus` | shared `add_keys` and manifest mapping |
| service | exact payment-column prefix mapping in the preceding table | lines 309–339 and 1263–1272 |
| standardized_payment_per_capita | `<P>_MDCR_STDZD_PYMT_PC`; other Part B = standardized amount / `BENES_OM_CNT`, rounded to cents | lines 309–339 and 408–445 |
| actual_payment_per_capita | `<P>_MDCR_PYMT_PC`; other Part B = actual amount / `BENES_OM_CNT`, rounded to cents | same |
| standardized_payment_amount | `<P>_MDCR_STDZD_PYMT_AMT`; other Part B uses `PTB_OTHR_SRVCS_MDCR_STDZD_PYMT` | lines 309–339; shared column-name exceptions |
| actual_payment_amount | `<P>_MDCR_PYMT_AMT`, including the published other-Part-B amount | lines 309–339 |
| pct_of_total_standardized_payment | `<P>_MDCR_STDZD_PYMT_PCT`; total = 1; other Part B = amount / standardized total, rounded to four decimals | lines 309–339 and 408–445 |
| pct_of_total_actual_payment | `<P>_MDCR_PYMT_PCT`; total = 1; other Part B = amount / actual total, rounded to four decimals | same |
| standardized_payment_per_user | `<P>_MDCR_STDZD_PYMT_PER_USER`, including FQHC/RHC's `_PU` exception; structurally NULL for total/other; NULL for zero users | lines 309–339 and 587–619 |
| actual_payment_per_user | `<P>_MDCR_PYMT_PER_USER`, with the same structural and zero-user NULL rules | same |
| num_om_beneficiaries | `BENES_OM_CNT`, Int64, repeated unchanged on all 19 services | lines 338 and 370–390 |

The source's 246 columns are fully accounted for: 165 read (five identifiers, 142 payment fields, 17 temporary user counts and the Original Medicare denominator), plus 81 excluded. Exclusions are 40 other utilization fields, two readmission fields, three ER fields, 12 enrollment/mix fields, two Population-Based Payment routing fields and 22 PQI fields. User counts are read only to establish undefined per-user averages, then excluded from the spending fact. Other event families remain outside this topic. Population-Based Payment is already included in actual payment according to the source methods paper, so omitting its routing breakdown does not subtract spending. The PQI exclusion's stated rationale needs the documentation follow-up below, but exclusion from a spending-only table is appropriate.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate passes for all five files with no unanalyzed input. Transform mtime `11:05:41.369420 UTC` predates the manifest. The shared helper's `11:06:16.147113 UTC` mtime is later than the manifest; this was investigated by replaying its current behavior in memory, which reproduces all stored rows exactly. No current-code/output mismatch was found.
- Contract freshness: PASS — contract mtime `11:06:02.774200 UTC`; complete current pure projection equals stored contract. No legacy metadata artifact was used.
- Year coverage: PASS — every source and gold year 2014–2024 is accounted for; no missing or extra partitions.
- Row preservation: PASS — 1,782 retained observations each generate all 19 expected rows; zero unexpected rows, missing keys or duplicate keys. Every expected metric cell reconciles.
- Column coverage: PASS — all in-scope payment metrics, service categories, geography/year keys and the denominator are retained or explicitly calculated; every excluded source column has an accounted-for disposition.
- Recode accuracy: PASS — all three age values, 19 payment prefixes, geography sentinels and exceptional source column names are explicitly handled, without fallback fabrication.
- Asian-family demographic recodes (§5b): N/A — no race demographic or Asian-family metric is served in this payment family.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic FK. State age brackets partition their all-age total and are separately checked.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recoding or collision; dedup removes no rows.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is year, county_fips, tract_geoid, age_bracket, service, then the nine metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only natural FKs, year, categories and metrics are stored; geography labels and temporary users do not leak into facts.
- Canonical column vocabulary (§16): PASS — snake_case names, `num_` beneficiary count and `pct_` spending-share names agree with their meanings; no forbidden education-specific or redundant-rate names.
- Shared categorical utilities applied (§10a): N/A — no academic subject or grade field. Source age and service dictionaries are exact and fully recorded.
- Tidy long format (§9): PASS — service and state age detail are rows, not metric names; years are a single column.
- FK keys present in dimension tables (§13): PASS — all 159 county FIPS resolve uniquely with correct source names; no tract values; no school/district/demographic keys apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — geography and both categorical grain contributors are correctly exposed; total pins, state-only age coverage, repeated-denominator additivity and per-capita pooling are represented.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — suppression is inherited without filling suppressed figures, 258 undefined per-user cells are explicitly masked and documented, actual amounts and genuine zero values survive, validation and null-spike checks precede export, and the final manifest describes post-dedup data. No impossible metric value survives in this output.

### Formula and aggregate reconciliations

- Every source-published per-capita figure (30,051 cells in each variant) agrees with amount / Original Medicare beneficiaries within the source's cent/dollar rounding allowance. Every published positive-user per-user figure (28,140 in each variant) agrees with amount / users within the same allowance adjusted for its denominator. Every published service share (28,269 in each variant) agrees with amount / total within approximately 0.0000501. Independent reconstruction confirms the source values themselves are retained exactly.
- All 1,782 other-Part-B rows have four correctly calculated per-capita/share cells (7,128 derived cells); all 1,782 total rows have their two shares set to 1 (3,564 definition-based cells).
- Of 503 place/year/bracket groups with all 18 service amounts published, all actual-payment sums are within $11 of their source total. Standardized sums have one disclosed exception; the remaining 502 are within $10 in absolute value. Suppressed components are never filled in to force a total.
- State age counts reconcile exactly in all 209 year/service cells; actual and standardized age amounts reconcile within $1. For 2024 all services, `66,491 + 649,597 = 716,088` beneficiaries; `$870,472,066 + $8,004,061,439 = $8,874,533,505` standardized payment; `$892,206,480 + $8,265,713,626 = $9,157,920,106` actual payment. These are exactly CMS's all-age gold figures.
- CMS's all-age state rows differ from the 159 counties by 0–3 beneficiaries, -$5 to $4,554 standardized payment, and -$4 to $4,231 actual payment across the 11 years. These comparisons are diagnostic; no residual county or state total is fabricated.

## Spot Checks

JSON array indices below are zero-based. Source files are under `data/bronze/health/cms/geographic_variation/`; the destination is `data/gold/health/medicare_spending_per_capita/year=YYYY/{states|counties}.parquet`.

### Check 1: Earliest-year statewide total

- Bronze: `gv_state_ga.json[0]`, 2014, GA, All: `BENES_OM_CNT = 948452`, standardized amount `8802401161`, actual amount `8693567150`, per capita `9280.81` / `9166.06`.
- Transform path: `service_column_maps` lines 322–325, `cast_long` lines 370–390, `add_derived` lines 424–431, pipeline lines 1254–1305.
- Gold: `year=2014/states.parquet`, NULL geography, age_bracket/service `all`: all five numeric inputs preserved; shares 1 and both per-user metrics NULL. All 18 service amounts independently sum to `$8,802,401,161.50` standardized and `$8,693,567,152` actual, versus the published totals `$8,802,401,161` / `$8,693,567,150`.
- Result: MATCH — preserved and reshaped; the component differences are source rounding, not transformation loss.

### Check 2: Latest-year county payment block

- Bronze: `gv_county_ga.json[1659]`, Fulton (`13121`), 2024, All: inpatient standardized/actual amounts `156263866` / `215855538`; per capita `2911.46` / `4021.75`; shares `0.2329` / `0.2946`; per user `21589.37` / `29822.54`; beneficiaries `53672`.
- Transform path: ordinary-service mapping lines 326–327 and 333–338; cast/reshape lines 1263–1274.
- Gold: `year=2024/counties.parquet`, county_fips `13121`, age `all`, service `inpatient`: every listed value is preserved exactly.
- Result: MATCH — reshaped with correct currency, proportion scale and denominator.

### Check 3: State-only age detail

- Bronze: `gv_state_ga.json[31]`, 2024, GA, `<65`: beneficiaries `66491`, standardized amount `870472066`, standardized per capita `13091.58`.
- Transform path: shared `add_keys` age map (`_geographic_variation.py:628-639`), called at `transform.py:1259`; age reconciliation lines 563–584.
- Gold: `year=2024/states.parquet`, NULL geography, `under_65`, service `all`: `66491`, `870472066.0`, `13091.58` respectively. Both state age brackets remain separate and sum to the published total as shown above.
- Result: MATCH — recoded and preserved; not silently filtered or confused with total enrollment `251056`.

### Check 4: Exceptional FQHC/RHC source column spelling

- Bronze: `gv_county_ga.json[1659]`, Fulton 2024: `FQHC_RHC_MDCR_STDZD_PYMT_PU = 525.72`, actual per user `503.09`.
- Transform path: shared `COLUMN_EXCEPTIONS` at `_geographic_variation.py:337-340`, used by `service_column_maps` lines 318–327.
- Gold: `year=2024/counties.parquet`, service `fqhc_and_rural_health_clinic`: standardized/actual per user `525.72` / `503.09`.
- Result: MATCH — exceptional suffix handled; valid values do not become NULL through a missing rename.

### Check 5: Suppressed service retained as NULLs

- Bronze: `gv_county_ga.json[1600]`, Appling (`13001`) 2024: `BENES_OM_CNT = 1431`; LTCH users and all eight LTCH payment/share fields are `*`.
- Transform path: `cast_long` lines 370–390 through shared marker casting; co-suppression check lines 546–560.
- Gold: `year=2024/counties.parquet`, service `long_term_care_hospital`: the row remains with 1,431 beneficiaries and all eight payment/share fields NULL.
- Result: MATCH — suppression preserved without residual reconstruction or row loss.

### Check 6: Zero-user mask without altering a published amount

- Bronze: `gv_county_ga.json[1]`, Atkinson (`13003`) 2014: LTCH users `0`; actual amount `0`; standardized amount `9441`; standardized per capita `10.3`; both per-user figures `0`.
- Transform path: `note_zero_user_standardized` lines 622–631 and `_null_per_user_without_users` lines 587–619.
- Gold: `year=2014/counties.parquet`, service `long_term_care_hospital`: actual amount `0.0`, standardized amount `9441.0`, standardized per capita `10.3`, and both per-user figures NULL.
- Result: MATCH — undefined per-user averages are masked, the row and other source values survive. The unusual standardized amount is source-published and specifically noted in the manifest; it was not introduced by a default or residual calculation.

### Check 7: Independently calculated other-Part-B figures

- Bronze: `gv_county_ga.json[1659]`, Fulton 2024: standardized other-Part-B amount `10700081`, actual `10751070`, beneficiaries `53672`, standardized total `670834506`, actual total `732827727`.
- Transform path: exceptional source amount naming in `service_column_maps`, then `add_derived` lines 408–445.
- Gold: `year=2024/counties.parquet`, service `other_part_b_services`: standardized per capita `round(10700081 / 53672, 2) = 199.36`; actual `round(10751070 / 53672, 2) = 200.31`; standardized share `round(10700081 / 670834506, 4) = 0.0160`; actual share `round(10751070 / 732827727, 4) = 0.0147`. Both amounts are unchanged and per-user values are NULL.
- Result: MATCH — formulas and rounding independently reproduce all four calculated figures.

### Check 8: Intentionally excluded unknown county

- Bronze: `gv_county_ga.json[1743]`, 2024 GA-UNKNOWN (`13000`), All: beneficiary count, total amount and standardized per capita are all `*`; all other non-key values are `*` or `NA`.
- Transform path: shared `add_keys`, `_geographic_variation.py:592-609`, invoked at `transform.py:1259`.
- Gold: no row with county_fips `13000` in 2024 or any other year; the explicit manifest filter ledger records one removed source row for each year.
- Result: MATCH — valid negative/disposition trace for a suppressed non-county identifier.

### Check 9: Pinned source discrepancy is preserved

- Bronze: 2024 Washington (`13303`), All: independently summed standardized amounts across the 18 services are `$18,127,817`, versus CMS's total `$18,170,311`, a `$42,494` gap. The actual amounts sum to `$18,882,860`, versus total `$18,882,867`, a $7 rounding gap.
- Transform path: `KNOWN_SUM_EXCEPTIONS` lines 273–278 and `check_partition` lines 459–498; consumer disclosure lines 678–685; SQL exception scoping lines 968–1015.
- Gold: all source amounts remain unchanged; the standardized share sum is `0.9978`. The actual-payment checks apply normally. The standardized discrepancy is pinned to this specific county/year and disclosed.
- Result: MATCH — the source inconsistency is neither hidden through redistribution nor treated as newly fabricated spending. No source rows collapse in this transform; these recomputed rollups are audit comparisons, not synthesized gold observations.

## Needs Follow-up

- The shared bronze profile incorrectly says the PQI columns are unproduced on every state row, and the shared helper documentation and `NOT_IN_GOLD_RULES` label repeat that explanation. Actual `gv_state_ga.json` contains **482 numeric PQI cells**, two suppressed cells and 242 `NA` cells; county PQI cells are all `NA`. For example, state JSON index 0, 2014, All, has `PQI03_DBTS_AGE_LT_65 = 787`, `PQI03_DBTS_AGE_65_74 = 188` and `PQI03_DBTS_AGE_GE_75 = 231`. These are preventive-admission rates, a separate event family from spending. Their exclusion from this fact table is appropriate and does not change the PASS verdict. Recommended follow-up: correct the shared source documentation/provenance explanation and assess these statewide rates as a separate topic; do not add them to this spending table. Those files and another topic are outside this audit's permitted edits.

## Notes

- This is an audit of the local bronze/gold snapshot, not a check for a newer CMS release or a re-fetch from CMS/R2.
- The normal write-producing transform entry point and validator command were not run. Current-code reproduction and all 28 SQL checks ran in memory/read-only; only this report was written.
- The manifest's Washington discrepancy is a disclosed source inconsistency, not evidence that transformation changed the values. CMS's routing-payment breakdown and all other excluded event families were considered in the column ledger.
- No fixes to this topic's transformation are required on the reviewed snapshot. Approval/serving status was not changed.
