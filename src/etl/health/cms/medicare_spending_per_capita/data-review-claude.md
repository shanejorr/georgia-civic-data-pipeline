# Data Review: medicare_spending_per_capita

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold is faithful to bronze. An independent rebuild from the two bronze JSON files matched every published cell of all 33,858 gold rows exactly. The only gold cells that differ from bronze are the documented derived cells (other Part B per capita and share; the 'all' share = 1) and the documented §4b mask (129 per-user cells per column where users = 0), and those derived cells match CMS's formula exactly. All 2,025 CMS `*` cells per measure are NULL. Nothing is backed out of the total. v1 parity: N/A (health has no v1 baseline). There are two LOW fixes. The per-user columns don't say they cover only Original Medicare users, and no contract check keeps the per-user mask enforced. Three LOW judgment items concern the prose: what "standardized" removes, and two places where text exposes or invites residuals of CMS-suppressed cells.

Preconditions: the transform mtime (11:05:41Z) predates the manifest's `generated_at` (11:06:02Z). `_validation.json` (11:07:27Z) is newer and has `passed: true` (22 pass / 0 fail / 0 warning). The manifest has no `read_loss` section. The shared helper `_geographic_variation.py` was modified at 11:06:16Z, after this run, by the concurrent sibling. I rebuilt this topic in memory with the current helper and wrote nothing. The DataFrame equals the written gold, and `limitations`, `usage`, `purpose` and every column description equal the contract byte for byte. So the gold and contract are fresh.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| service | 19 | 19 (CMS column prefixes) | 0 | PASS |
| age_bracket | 3 | 3 | 0 | PASS |

`gold_values_produced` equals the contract `enum` for both (19 and 3 values). Note: the `service` side recorded as "bronze" is the prefix map reversed over the reshaped gold values, so it can't independently show that a prefix exists. That job falls to `gv.source_column`, which stops the run if any `<PREFIX>_<SUFFIX>` column is missing from the release headers. The independent rebuild (below) confirms every prefix was read from its own columns.

**service map, every entry checked against the 2014-2024 data dictionary and methods paper:**

| Bronze prefix | Gold value | Correct? (dictionary wording) |
|---|---|---|
| TOT | all | Yes: "Total Actual/Standardized Medicare Payment" |
| IP | inpatient | Yes: "IPPS, CAH, IPF services, and other inpatient Part A services" |
| OP | outpatient | Yes: "Hospital Outpatient department services ... OPPS and CAH outpatient department". Excludes dialysis facilities: without OP_DLYS the 18-way sum falls short by $267,761 to $445,280,723 |
| ASC | ambulatory_surgery_center | Yes |
| SNF | skilled_nursing_facility | Yes: "Post-acute care Skilled Nursing Facility" |
| IRF | inpatient_rehabilitation_facility | Yes |
| LTCH | long_term_care_hospital | Yes |
| HH | home_health | Yes |
| HOSPC | hospice | Yes |
| EM | evaluation_and_management | Yes: RBCS E&M |
| PRCDRS | procedures | Yes: RBCS Procedures; anesthesia included (methods footnote 15) |
| TESTS | tests | Yes |
| IMGNG | imaging | Yes |
| DME | durable_medical_equipment | Yes: incl. drugs through DME, nutrition (Appendix 2) |
| OP_DLYS | outpatient_dialysis_facility | Yes: "Outpatient Dialysis Facility services" |
| FQHC_RHC | fqhc_and_rural_health_clinic | Yes |
| AMBLNC | ambulance | Yes: methods footnote 16, ambulance is separate from "Other" |
| TRTMNTS | treatments | Yes: dialysis (physician), chemo, injections, radiation oncology, PT/OT/speech |
| PTB_OTHR_SRVCS | other_part_b_services | Yes: "Other Part B services"; RBCS Other = spinal manipulation; vision, hearing and speech |

**age_bracket:** All → all, <65 → under_65, >=65 → 65_plus. Correct per the dictionary ("All Beneficiaries, Beneficiaries under 65, or Beneficiaries 65 or older"). The methods paper confirms that under-65 means entitled by disability or ESRD.

**2e Asian/PI conflation:** N/A. There is no `demographic` column.
**2f Mutual exclusivity:** N/A for demographics. The analogous partitions hold. On the state rows, under_65 + 65_plus = all exactly for `num_om_beneficiaries` and within $1 for both amounts (209 cells; manifest `age_brackets_add_to_all`). The 18 services partition 'all' (below).

**Row-count reconciliation**

| Year | Bronze rows | GA-UNKNOWN dropped | Kept place-brackets | × 19 services | Gold |
|---|---|---|---|---|---|
| each of 2014-2024 | 163 (160 county + 3 state) | 1 | 162 (159 counties + 3 state brackets) | 3,078 | 3,078 |
| Total | 1,793 | 11 | 1,782 | | 33,858 |

The gold parquet holds 33,858 rows, equal to the manifest `total_gold`. All 11 years are present (2014-2024), each with `counties.parquet` and `states.parquet`. The expansion factor is 18.88 every year. GA-UNKNOWN is `*`/`NA` on every cell (asserted by the helper) and recorded as `unknown_county_13000`.

## Column Coverage

All 246 release columns are accounted for once (`check_source_columns`; manifest `source_columns_not_in_gold`): 5 + 12 + 1 + 4 + 136 + 2 + 17 + 40 + 2 + 3 + 2 + 22 = 246.

| Bronze column | Gold column | Status |
|---|---|---|
| YEAR | year | MAPPED (strict Int32 cast) |
| BENE_GEO_CD | county_fips | MAPPED (NULL on state rows; 13000 dropped) |
| BENE_GEO_LVL, BENE_GEO_DESC | (detail_level; names checked against the counties dim) | CORRECTLY EXCLUDED |
| BENE_AGE_LVL | age_bracket | MAPPED (the structure doc offered "leave out or keep state-only"; kept) |
| BENES_OM_CNT | num_om_beneficiaries | MAPPED |
| TOT_MDCR_PYMT_AMT / _PC, TOT_MDCR_STDZD_PYMT_AMT / _PC | 4 payment columns on service='all' | MAPPED |
| <SVC>_MDCR_(STDZD_)PYMT_AMT / _PCT / _PC / _PER_USER (17 × 8) | 8 payment columns × service | MAPPED (incl. FQHC_RHC_MDCR_STDZD_PYMT_PU) |
| PTB_OTHR_SRVCS_MDCR_PYMT_AMT, PTB_OTHR_SRVCS_MDCR_STDZD_PYMT | the two amounts on other_part_b_services | MAPPED |
| BENES_<SVC>_CNT (17) | (read only for the per-user mask) | CORRECTLY EXCLUDED (family 2, sibling topic) |
| BENES_<SVC>_PCT (17), *_PER_1000_BENES (23) | — | CORRECTLY EXCLUDED (family 2) |
| ACUTE_HOSP_READMSN_CNT / _PCT | — | CORRECTLY EXCLUDED (family 3) |
| BENES_ER_VISITS_CNT / _PCT, ER_VISITS_PER_1000_BENES | — | CORRECTLY EXCLUDED (family 4) |
| BENES_TOTAL_CNT, BENES_WTH_PTAPTB_CNT, BENES_MA_CNT, MA_PRTCPTN_RATE, BENE_AVG_AGE, BENE_*_PCT (12) | — | CORRECTLY EXCLUDED (context; feeds the MA sentence) |
| TOT_PBPMT_RDCTN_AMT / _PCC | — | CORRECTLY EXCLUDED (verified below) |
| PQI03…PQI16 (22) | — | CORRECTLY EXCLUDED (`NA` everywhere) |

No gold column is fabricated: each traces to a CMS column or to a documented derivation from published CMS amounts.

**PBP reduction (scrutiny item 9).** The methods paper ("4. Payment Reduction") says: "for these years, actual payment is the sum of the provider payments and the value code/ other applied payments made to ACOs or PBP program". So the amount is already inside actual payment. Bronze: Georgia `TOT_PBPMT_RDCTN_AMT` is `NA` 2014-2016, then $5,897.54 (2017) rising to $14,717,886.62 (2024, 0.161% of actual). The county maximum is 1.79% (Emanuel 2024). That matches the transform's "0.16%" and "at most 1.8%". The 2016→2017 definitional change in actual payment is negligible for Georgia ($5,898 in 2017). Leaving it out is PASS.

**Prose fidelity (contradictions only).** Years (2014-2024), the suppression rule ("fewer than 11 beneficiaries or users → `*`"), the 0-1 share scale, the population definition, PBP, and the age-bracket definitions all agree with the dictionary and methods paper. The two text points that need a decision are in the judgment section (standardization scope; residual prose). The structure doc's loose phrase "`OP_DLYS_` (dialysis within OP)" is refuted by the data (above). The contract's "outpatient dialysis facilities are their own category" is correct.

## Value-Level Spot Checks

The full reconstruction (independent wide→long reshape of both bronze files, `*`/`NA` → NULL, joined on year × county_fips × age_bracket × service) matched every gold row (0 unmatched either side). Per measure:

| Gold column | Cells equal to bronze | Diffs | Gold-only (derived) | Bronze-only (masked) |
|---|---|---|---|---|
| standardized_payment_per_capita | 30,051 | 0 | 1,782 (other_part_b) | 0 |
| actual_payment_per_capita | 30,051 | 0 | 1,782 (other_part_b) | 0 |
| standardized_payment_amount | 31,833 | 0 | 0 | 0 |
| actual_payment_amount | 31,833 | 0 | 0 | 0 |
| pct_of_total_standardized_payment | 28,269 | 0 | 3,564 (all + other_part_b) | 0 |
| pct_of_total_actual_payment | 28,269 | 0 | 3,564 | 0 |
| standardized_payment_per_user | 28,140 | 0 | 0 | 129 (all users = 0) |
| actual_payment_per_user | 28,140 | 0 | 0 | 129 (all users = 0) |
| num_om_beneficiaries | 33,858 | 0 | 0 | 0 |

**4a Extreme rows (bronze value quoted → gold):**

| Metric | Row | Bronze | Gold | Verdict |
|---|---|---|---|---|
| std per capita MAX | 2024 Miller 13201, all | TOT_MDCR_STDZD_PYMT_PC "29853.49" | 29853.49 | MATCH. Real: rises steadily 14,702 (2019) → 27,129 (2023) → 29,853 as OM falls 840 → 559 |
| std per capita MIN | 2014 Baker 13007, IRF | "0" (0 users) | 0.0 | MATCH (real zero) |
| actual per capita MAX | 2024 Miller, all | "29067.88" | 29067.88 | MATCH |
| std / actual amount MAX | 2019 Georgia, all | "9777100356" / "9777616042" | same | MATCH |
| std / actual share MAX | 2022 Treutlen 13283, inpatient | "0.6246" / "0.645" | same | MATCH (the structure doc gives IP_PYMT_PCT max 0.645) |
| std per user MAX | 2023 Henry 13151, LTCH | "129671.21" | 129671.21 | MATCH |
| std per user MIN | 2016 Heard 13149, FQHC/RHC | "165.04" | 165.04 | MATCH |
| actual per user MIN | 2015 Effingham 13103, FQHC/RHC | "136.94" | 136.94 | MATCH |
| OM MAX / MIN | 2014 Georgia / 2024 Taliaferro 13265 | "948452" / "137" | same | MATCH |

**4b Ordinary traces (all columns):**
- 2024 Fulton (13121) inpatient: OM 53,672, users 7,238. Bronze PC 2911.46 / 4021.75, AMT 156263866 / 215855538, PCT 0.2329 / 0.2946, PER_USER 21589.37 / 29822.54. Gold has identical values in all 8 columns. MATCH.
- 2017 Georgia under_65 hospice: OM 165,477. Bronze 169.1 / 152.82 / 27981595 / 25288647 / 0.0141 / 0.0131 / 13413.9957 / 12123.03. Gold identical. MATCH.

**Derived cells (scrutiny item 6).** Over all 1,782 rows, other_part_b per capita = round(amount / OM, 2) and share = round(amount / 'all' amount, 4) with a maximum absolute difference of 0.0 for both standardized and actual. Other Part B amounts are never suppressed (0 NULL), so no derived cell rests on a suppressed input. Shares run 0.0016-0.0439. Column descriptions and `limitations` say "our calculation". PASS.

**4c Sentinel year attribution:** N/A. `year` comes from the `YEAR` column (strict cast). The only year literal in the transform is the pinned (2024, 13303) exception.
**4d Aggregate rows:** CMS publishes the state rows (not derived). State minus the sum of 159 counties ('all' service, 'all' age): beneficiaries 0-3 a year, standardized -$5 to $4,554, actual -$4 to $4,231. These match the manifest `state_minus_counties_*` and the `limitations` sentence. The parent is never below its children.
**4e Dedup:** N/A. The helper asserts (YEAR, BENE_GEO_CD, BENE_AGE_LVL) unique, and there are no overlap years.
**4f Suppression (scrutiny item 1):** every one of the 2,025 `*` cells in each of the 8 payment measures is NULL in gold. All are on county rows: LTCH 1,167, IRF 524, dialysis 202, SNF 53, hospice 52, FQHC/RHC 14, HH 9, ASC 3, ambulance 1. Example: Treutlen 2020 LTCH, bronze `*` → gold NULL. `NA` occurs in no column read (0 cells). The users count is suppressed exactly when payment is (0 mismatches), and no users value of 1-10 is published. Nothing is backed out: the only computed cells use published amounts. PASS.

**Partition (scrutiny item 4).** There are 503 place-year-brackets with all 18 categories published. Gap = 'all' minus the 18-sum:

| Years | Actual gap | Standardized gap |
|---|---|---|
| 2014-2023 | -$3 to +$3 | -$3.10 to +$2.82 |
| 2024 (23 place-years) | +$7 to +$11 | +$5 to +$10, plus Washington +$42,494 |

The 2024 components run $5-$11 *under* the total, consistent with truncation. The docstring's "2024 runs $7-$11 over" means the total runs over the components; the code comment states it correctly. **Washington County 2024:** bronze TOT_MDCR_STDZD_PYMT_AMT "18170311", 18-sum 18,127,817 (gap 42,494), shares sum 0.9978. TOT per capita 12496.78 × 1,454 = 18,170,318, consistent with the total. Each service's amount, per capita and share are mutually consistent. Std/actual ratios by service (inpatient 0.7246 vs 0.76-0.78 in 2021-2023; FQHC/RHC 1.05 vs 1.13-1.18) don't point to a single culprit. Serving both sides as published, pinning the case and naming it in `limitations` is correct.

## Validation Cross-Read

- `_validation.json`: 22 pass, 0 fail, 0 warning. `contract_parquet_schema` (22 files), `contract_quality_sql` (28 checks), `grain_uniqueness` (year, county_fips, tract_geoid, age_bracket, service) and `foreign_keys` (159 county keys resolve; tract none) all pass. No warnings to explain.
- `schema_hash`: `d89ae00c201b95ca0773106b219f78a4030bae90920219cb74b825b38dea69d6`.
- **§4b masking audit (scrutiny item 7):** there is one helper, `_null_per_user_without_users`. It is recorded in manifest `masked_values` (standardized_payment_per_user 129, actual_payment_per_user 129, years 2014-2024, reason given), which equals the independently counted 129 bronze cells with users = 0 (LTCH 119, IRF 7, dialysis 3; raw per-user "0" in each). Documented: yes, in both column descriptions, both `null_meaning`s and `limitations`. The amounts and per-capita zeros on those rows are kept, which is right: every zero actual amount (129 rows) has users = 0. Range guard: missing. CMS's placeholder is a 0, which passes `payments_non_negative` and `per_user_at_least_per_capita` (per capita is also 0 there). So no contract check would catch the mask being undone. See Fix 2.
- **§15b coverage:** strong. Services add to 'all' (both; Washington pinned out of the standardized pair), shares add to 1, share = amount / total, per capita = amount / OM, per user ≥ per capita, 'all' share = 1, per-user NULL on all/other, co-suppression, total never NULL, non-negative, one OM per place-year on 19 rows, and age brackets add to 'all'. Shared checks: years, tract NULL, 159 counties a year, state rows per bracket, brackets state-only. The one gap is the mask guard (Fix 2).
- **Pooled rates and `metric_component` (scrutiny item 5):** `pooled_rates` declares both per-capita columns over `num_om_beneficiaries`. The per-capita figure equals amount / OM within a cent plus $1/OM on 30,051 published rows (manifest max excess -0.005), so a pooled SUM(amount)/SUM(OM) is exact. Tagging `num_om_beneficiaries` as the denominator beside a currency key metric is right for this platform:
  - Data Talk's `catalog.model_family("currency", has_num=False, has_den=True)` gives WLS. The engine weights by the denominator, and the relationship analysis takes `weight_col` from it, so places are weighted by beneficiaries.
  - MCP `aggregate(weighted_rate)` defaults `metric` to the key metric and takes its `pooled_rates` pair. `additivity.summed_metrics` then includes OM, so the `service` `non_additive` declaration (metrics [OM]) correctly flags a pooled rate across services.
  - Same pattern as `per_pupil_expenditure` (fte_enrollment), `certified_personnel_compensation` (fte_positions) and the h1b/h2a/h2b wage-offer topics.
  - Leaving the numerator untagged (currency, not a count) is consistent with them. PASS.
- **State-only age_bracket (scrutiny item 8):** kept with `has_total` 'all'. Value coverage is 209 rows each for under_65 and 65_plus (11 years × 19 services). Quality checks pin them to state rows and to adding up to 'all'. The difference is real: 2024 standardized per capita is $13,091.58 under 65 and $12,321.58 at 65 and over. PASS. The Data Explorer will still offer the brackets at county level, where they return no rows (same as the immunization precedent).
- **Data Talk `limitations` cut:** `_truncate_at_sentence(limitations, 500)` keeps 493 characters: the Original Medicare lead, the MA share (35%; 20-49%; MA up to 76%, Clayton), "Standardized figures remove geographic price differences; actual is what Medicare paid." and "Figures on under 11 users are suppressed (NULL)." PASS.
- **Prose facts:** statewide $9,281 (2014) / $12,393 (2024), actual $12,789, and counties $9,393 (Echols 13101) to $29,853 (Miller) all equal gold. MA facts: OM share 0.3518 state, 0.2025-0.4938 counties, MA max 0.7558 Clayton. PASS.
- **v1 parity:** `docs/rebuild/v1-baseline.yaml` has no `health/cms/medicare_spending_per_capita` entry → `N/A — no v1 baseline`.

## Cross-Era Consistency

One schema (246 columns) for every year, with no overlap years. The cross-year NULL sweep printed no FLAG or INVESTIGATE lines. State level, year over year: standardized per capita ×0.968-1.059 (2020 is the only decline, COVID), actual amount ×0.949-1.041, OM ×0.931-1.000. There are no >10x jumps and no spike-and-revert at state level, and no state service-level change outside ×0.67-1.5. County level has 5 all-service changes outside ×0.67-1.5. Two spike-and-revert cases are CMS figures, internally consistent and preserved:
- Treutlen 2022: $20,038.89 vs $9,190.71 (2021) and $12,022.44 (2023). Inpatient per user is $77,726.97 for 76 users among 472 FFS beneficiaries.
- Taliaferro 2015: ×1.41, then ×0.74.

Neither breaks an invariant.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Every release column is read or left out by exactly one rule; a new or renamed column stops the run |
| Era routing | N/A | One schema; headers checked against `dataset_meta.json` on every row |
| Filter logic | PASS | Only GA-UNKNOWN is dropped (11 rows, recorded, asserted fully suppressed) |
| Normalization map completeness | PASS | 19 prefixes = 17 services + other + TOT; `COLUMN_EXCEPTIONS` covers FQHC `_PU` and other-Part-B `_STDZD_PYMT` |
| `strict=False` casts | PASS | None. Markers become NULL, then a strict cast; any other non-number stops the run |
| Dedup keys + tie-break | PASS | Documented no-op; source key uniqueness asserted |
| Year extraction | PASS | `YEAR` strict Int32 |
| §4b mask | LOW (Fix 2) | Recorded and documented; no contract guard |
| Shared-helper drift | PASS | Helper changed after this run; in-memory rebuild with the current helper reproduces gold and contract prose exactly |

## Required Fixes

### Fix 1: Per-user payment descriptions don't name the Original Medicare population
- **Severity**: LOW
- **Issue**: Every other currency column says "per Original Medicare beneficiary with Parts A and B all year (num_om_beneficiaries), not per Medicare enrollee or resident" (per capita) or "the place's Original Medicare beneficiaries' care" (amounts). The two per-user columns say only "Medicare payment per beneficiary who used the service". The users are Original Medicare beneficiaries only; Medicare Advantage enrollees who used the service are not counted. Read on its own (MCP `describe_dataset`, a Data Talk card), "per hospice patient" reads as every Medicare hospice patient.
- **Evidence**: The dictionary defines `IP_MDCR_PYMT_PER_USER` as "Actual per user Original Medicare payment for Hospital Inpatient services". The contract's `standardized_payment_per_user.description` begins "Medicare payment per beneficiary who used the service, in dollars, standardized: ...". `actual_payment_per_user` begins the same way.
- **Location**: `_per_user_and_count_columns()` in transform.py.
- **Suggested fix**: Start both descriptions with "Medicare payment per Original Medicare (fee-for-service) beneficiary who used the service (not Medicare Advantage enrollees)". Prose only, outside `schema_hash`, so no version bump. Optionally make the per-capita labels "... per Fee-for-Service Beneficiary" so Data Explorer axes carry the population too.

### Fix 2: No contract check keeps the per-user §4b mask enforced
- **Severity**: LOW
- **Issue**: The mask replaces CMS's placeholder 0 per user (over zero users) with NULL. The placeholder is in range: 0 ≥ 0 passes `payments_non_negative`, and 0 ≥ per capita (also 0 on those rows) passes `*_per_user_at_least_per_capita`. If the mask were removed or bypassed, validation would still pass, and the users count isn't in gold to test against.
- **Evidence**: In gold, no published per-user value is 0. The minimums are 165.04 (standardized) and 136.94 (actual). Every per-user 0 in bronze (129 per column) has users = 0, and no row with users > 0 has a 0 per user. So "a published per-user figure is positive" holds and enforces the mask.
- **Location**: `_structural_checks()` in transform.py.
- **Suggested fix**: Add a check such as `per_user_positive_where_published`: `SELECT COUNT(*) FROM {object} WHERE standardized_payment_per_user <= 0 OR actual_payment_per_user <= 0`, `mustBe: 0`. The description should say CMS's 0 over zero users is NULLed (§4b). Re-run the transform.

## NEEDS_JUDGMENT

### Judgment Call 1: What "standardized" removes (prices only, but not only geographic prices)
- **Severity if confirmed**: LOW
- **Suspicion**:
  - The served prose says "Standardized figures adjust for prices only ... so places with sicker or older beneficiaries still spend more per capita". CMS's methods paper (bronze PDF, section 3) says: "By standardizing payment amounts and adjusting for differences in beneficiaries' health status, these data provide a more accurate picture...".
  - Separately, `_STD` explains standardization as removing "geographic differences in Medicare's payment rates (local wages and other input prices)". CMS's methodology also drops facility-specific add-ons such as indirect medical education (IME) and disproportionate share (DSH) payments.
- **Evidence available**:
  - (a) The "prices only" reading is well supported. The dictionary defines every `*_STDZD_*` column as "adjusted for geographic differences in payment rates". The methods paper's next paragraph says it uses "the same methodology that CMS uses to calculate its Medicare spending per beneficiary (MSPB) metric" (price standardization). The file has no risk-adjusted column. Empirically, Georgia's standardized/actual ratio is nearly identical for under-65 (disability/ESRD, much sicker) and 65-plus beneficiaries every year (2024: 0.9756 vs 0.9683; 2014: 1.0095 vs 1.0134). A health-status adjustment would separate them. So the methods paper's health-status clause looks like legacy wording, and the transform's reading is right.
  - (b) CMS's payment standardization paper (Medicare & Medicaid Research Review 2013, "Standardizing Medicare Payment Information...", cms.gov/mmrr) says the IPPS standardized payment uses no wage index "and the IME and DSH payments are not included". In this data, Fulton 2024 inpatient standardized/actual = 156,263,866 / 215,855,538 = 0.72, a gap far larger than Atlanta's wage index alone would explain.
- **Why uncertain**: (b) rests on external CMS documentation, not the bronze dictionary. The current prose isn't false, only incomplete.
- **Location**: `_STD` and `build_limitations()` in transform.py.
- **If confirmed, suggested fix**: Keep "prices only (not health status)". Extend `_STD` to "CMS removes geographic differences in Medicare's payment rates (local wages and other input prices) and the extra payments teaching and safety-net hospitals receive". Optionally note in the docstring that the methods paper's health-status clause conflicts with its dictionary and the data. Prose only; no version bump.

### Judgment Call 2: The limitations sentence prints the GA-UNKNOWN residual CMS suppressed
- **Severity if confirmed**: LOW
- **Suspicion**: `gv.state_gap_sentence` writes "it differs from the 159 counties' total by 0 to 3 beneficiaries a year and by -$5 to $4,554 of payment". Those figures are Georgia minus its counties, i.e. CMS's fully suppressed GA-UNKNOWN row (`*` on every cell: fewer than 11 beneficiaries). The 2015 maximum reveals about 3 beneficiaries and $4,554. The domain rule says: "never undo a publisher's suppression: no residual, sum or rate that reveals a suppressed cell". The transform docstring also cites "at most $4,554".
- **Evidence available**: Independently computed state minus counties: 2015 = 3 beneficiaries, $4,554 standardized / $4,231 actual; 2024 = 1 beneficiary, $840. The figures can be derived from CMS's own published state and county rows, so nothing beyond the publisher is exposed, and nothing is stored as a row. The sibling `medicare_service_utilization` review recommended this same absolute form for consistency across C4.
- **Why uncertain**: The rule's examples concern stored rows and cells. Whether a prose range counts is Shane's call, and the two reviews pull in opposite directions.
- **Location**: `build_limitations()` (`gv.state_gap_sentence(om_gap, dollar_gap)`) and the module docstring.
- **If confirmed, suggested fix**: Use a relative bound rounded up (e.g. "by less than 0.001%") or "a handful of beneficiaries placed in no county" with no dollar figure. Apply the same wording to all four C4 topics.

### Judgment Call 3: A lone suppressed service equals 'all' minus the other 17, and the usage text states the identity
- **Severity if confirmed**: LOW
- **Suspicion**: CMS's suppression is not complementary. In 754 of 1,782 place-year-brackets, exactly one service is suppressed (mostly LTCH). Because the 18 services add to 'all' within $18, that service's amount is 'all' minus the 17 published, all of them CMS's own published figures. `usage` says "The 18 services other than 'all' add up to 'all' (amounts and per capita)", and the service description says the same. That invites the subtraction for the suppressed cell (fewer than 11 users).
- **Evidence available**: Counts of suppressed services per place-year: 0 → 503, 1 → 754, 2 → 384, 3+ → 141. Gold stores no residual, so it complies with the letter of the domain rule.
- **Why uncertain**: The exposure is CMS's, and the identity is needed to explain shares and sums correctly.
- **Location**: `build_usage()` and `_service_description()`.
- **If confirmed, suggested fix**: Add one sentence to `usage` and the `null_meaning`: "A suppressed service is never filled in as 'all' minus the other services: CMS withholds it because fewer than 11 beneficiaries used it". Prose only.

## Notes

- schema_hash `d89ae00c201b95ca0773106b219f78a4030bae90920219cb74b825b38dea69d6`; contract version 1.0.0; validation 22/0/0; 28 contract quality checks pass.
- Bacon County 2014 LTCH: CMS publishes 0 users and $0 actual but a $9,441 standardized amount ($10.30 per capita). Kept as published and noted on the manifest (`standardized_amount_with_zero_users`). Its per-user cells are masked like the other zero-user rows. The `_PU_MASK` phrase "the amount and per-capita zeros there are kept" doesn't cover this one nonzero standardized amount. Not worth a fix.
- Small-county volatility (Treutlen 2022, Taliaferro 2015, Miller's rise to $29,853 on 559 beneficiaries) is real CMS data. An optional `limitations` caveat that per-capita figures for counties with a few hundred FFS beneficiaries swing with a few costly stays would help readers. Not required.
- The structure doc's Summary says "19 service categories". There are 17 categories plus other Part B plus TOT, as the methods paper and gold have it. Its phrase "OP_DLYS_ (dialysis within OP)" refers to the column prefix only; dialysis facilities are separate from hospital outpatient.
- The service categorical's "bronze_values_seen" is synthesized from the reshape. The protection against a missing prefix is `gv.source_column`'s hard stop, which held (100% cell match).
- Scratch artifacts: `data/_scratch/review_msp/` (dictionary and methods text, joined reconstruction). Safe to delete.
