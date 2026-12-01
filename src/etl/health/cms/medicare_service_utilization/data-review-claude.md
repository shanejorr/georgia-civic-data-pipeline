# Data Review: medicare_service_utilization

**Date**: 2026-10-29
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Decision 9 landed as stated, and nothing else in the gold moved. Gold now has 40,986 rows: the 40,480 all-ages rows from before, plus 506 Georgia `under_65` / `65_plus` rows (253 each). An independent rebuild from both bronze JSON files matches every gold cell: 0 missing rows, 0 extra rows, 0 rate mismatches and 0 `num_om_beneficiaries` mismatches. The 3,830 `*` cells are all NULL, and all of them are on county `all` rows. Checked against bronze independently, the brackets partition `all`: beneficiaries add up exactly in 11 of 11 years; implied volume adds up exactly in 253 of 253 year × service × unit cells once each bracket is rounded to a whole count (largest unrounded gap 0.076); and the `all` rate lies between the two bracket rates in all 253 cells. The new quality check `age_brackets_add_up_to_all` catches a perturbed bracket rate and a swapped label in mutation tests. Apart from the age-bracket additions, the contract diff against the commit before decision 9 changes only `value_coverage` row counts, one auto-derived example query and `schema_hash`. The one LOW fix is that two docs still describe the old all-ages-only shape. v1 parity: N/A (no v1 baseline for health).

## Manifest Verification

Preconditions: transform mtime 2026-10-30T02:53:02Z is before the manifest's `generated_at` (02:53:16Z); `_validation.json` (02:53:16.18Z) is newer; `passed: true` (22 pass, 0 fail, 0 warning). The manifest has no `read_loss` section. The shared helper `_geographic_variation.py` is unchanged since 692f36d8 (2026-10-28) and is clean in the working tree. The contract working tree matches HEAD (`b002cbb3`).

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| age_bracket (new) | 3 | 3 (`All`, `<65`, `>=65`) | 0 | PASS |
| service | 23 (source column -> service) | 23 | 0 | PASS |
| volume_unit | 23 (source column -> unit) | 23 | 0 | PASS |

**age_bracket** (all three entries checked against the data dictionary, "Age Level BENE_AGE_LVL: All Beneficiaries, Beneficiaries under 65, or Beneficiaries 65 or older", and the methods paper, "beneficiaries who were under the age of 65 and received Medicare because they were either disabled or had end-stage renal disease ... and beneficiaries aged 65 and older"):

| Bronze | Gold | Correct? |
|--------|------|----------|
| All | all | Yes |
| <65 | under_65 | Yes (the contract's "entitled by disability or end-stage renal disease" matches the methods paper) |
| >=65 | 65_plus | Yes |

**service / volume_unit**: the 23 entries are unchanged from the 2026-10-28 review, and each one fits the dictionary label and the methods paper's "Utilization Measures" units:

- IP / SNF / IRF / LTCH / HOSPC `_CVRD_STAYS_` -> `stays`; `_CVRD_DAYS_` -> `days`.
- `HH_EPISODES` -> home_health `episodes`; `HH_VISITS` -> `visits`.
- `OP_VISITS` -> outpatient `visits`; `OP_DLYS_VISITS` -> outpatient_dialysis_facility `visits`; `FQHC_RHC_VISITS` -> fqhc_and_rural_health_clinic `visits`.
- The `events` columns map to their services: ASC -> ambulatory_surgery_center, EM -> evaluation_and_management, `PRCDR_EVNTS` (CMS's irregular name) -> procedures, TESTS, IMGNG -> imaging, DME -> durable_medical_equipment, AMBLNC -> ambulance, TRTMNTS -> treatments.

The rebuild found 24 `*_PER_1000_BENES` columns in bronze: the 23 mapped here plus `ER_VISITS_PER_1000_BENES`, which belongs to the sibling topic.

- **2c**: `gold_values_produced` equals each contract enum: 3, 17 and 5 values.
- **2e** (Asian/PI): N/A, no `demographic` column.
- **2f**: PASS, single convention. `age_bracket` has one total (`all`) and two splits that partition it, with no second rollup. County rows are `all` only (quality check `age_brackets_state_only`).

Row-count reconciliation:

| Year | Bronze | Filtered | Kept rows | × 23 series | Gold |
|------|--------|----------|-----------|-------------|------|
| each of 2014–2024 | 163 | 1 (`unknown_county_13000`) | 162 (159 counties + Georgia All, <65, >=65) | 3,726 | 3,726 |
| Total | 1,793 | 11 | 1,782 | — | 40,986 |

The expansion factor is 22.86 in every year. The parquet row count (40,986) equals the manifest `total_gold`. The filter `state_age_bracket_rows_not_served` (22 rows) is gone, as decision 9 intends. All 11 years are present.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| YEAR | year | MAPPED |
| BENE_GEO_CD | county_fips (NULL on state rows; 13000 dropped) | MAPPED |
| BENE_AGE_LVL | age_bracket | MAPPED (new, decision 9; the shared structure doc still says `not_in_gold (filter to All)`, see Fix 1) |
| 23 `<SVC>_..._PER_1000_BENES` | service × volume_unit × volume_per_1000_beneficiaries | MAPPED |
| BENES_OM_CNT | num_om_beneficiaries | MAPPED |
| ER_VISITS_*, ACUTE_HOSP_READMSN_*, payment, enrollment, mix, PQI, users `BENES_<SVC>_CNT/_PCT` | — | CORRECTLY EXCLUDED (siblings or other families, listed by family in manifest `source_columns_not_in_gold`; an unknown column stops the run) |
| — | tract_geoid | Structural key, always NULL (0 non-NULL) |

Contract prose fidelity: no contradictions with the bronze doc. Years 2014–2024, `*` → NULL with 0 `NA` in these columns, rates per 1,000 (not a percentage), and the age vocabulary all match bronze. The new `age_bracket` description and limitations sentence are true to the data (checked below).

## Value-Level Spot Checks

**Full reconciliation** (`data/_scratch/health/decisions/reviews/medicare_service_utilization.claude_rebuild.py`): all 1,782 kept bronze rows × 23 columns were rebuilt and joined to gold on (year, county_fips, age_bracket, service, volume_unit). Result: 40,986 rows on both sides; "rows only in bronze-rebuild: 0 only in gold: 0"; "rate mismatches: 0 om mismatches: 0". Bracket rows: `under_65` 253 and `65_plus` 253, each with 0 NULL rates; `all` 40,480 rows with 3,830 NULL rates.

Extremes first:

| Trace | Bronze | Gold | Verdict |
|-------|--------|------|---------|
| Global max | `gv_county_ga.json` 2024 GA-Twiggs 13289 All: `EM_EVNTS_PER_1000_BENES=21062.4093`, `BENES_OM_CNT=689` (implied 14,512.0000 events; 627 E&M users) | 2024 13289 all evaluation_and_management events 21062.4093, 689 | MATCH |
| Smallest non-zero | 2021 GA-Cherokee 13057: `LTCH_CVRD_STAYS_PER_1000_BENES=0.5178`, OM 23175 (implied 12.000015 = `BENES_LTCH_CNT=12`) | 0.5178, 23175 | MATCH |
| Zero | 2014 GA-Atkinson 13003: `LTCH_CVRD_STAYS=0`, `LTCH_CVRD_DAYS=0`, `BENES_LTCH_CNT=0` | 0.0 / 0.0 (a real 0; all 255 zero cells are county `all` rows) | MATCH |
| Smallest denominator | 2024 GA-Taliaferro 13265: OM 137, `AMBLNC_EVNTS=284.6715` (implied 38.9999955) | 137, 284.6715 | MATCH |
| Largest denominator | `gv_state_ga.json` 2014 All: OM 948452, `TRTMNTS_EVNTS=2858.4915` | 2014 state all treatments events 2858.4915, 948452 | MATCH |
| under_65 max | 2019 state `<65`: `EM_EVNTS_PER_1000_BENES=15165.767`, OM 141910 | 2019 under_65 E&M events 15165.767, 141910 | MATCH |
| under_65 min | 2024 state `<65`: `LTCH_CVRD_STAYS=2.6319` (`BENES_LTCH_CNT=164`) | 2.6319, 66491 | MATCH |
| 65_plus max / min | 2024 state `>=65`: `EM_EVNTS=15885.7061`; `LTCH_CVRD_STAYS=1.0853` | 15885.7061 / 1.0853, 649597 | MATCH |

Bracket rows (new):

| Bronze (`gv_state_ga.json`) | Gold | Verdict |
|-----------------------------|------|---------|
| 2024 `<65` OM 66491, `IP_CVRD_STAYS_PER_1000_BENES=262.622`; `>=65` OM 649597, 220.1103; All OM 716088, 224.0577 | under_65 262.622 / 66491; 65_plus 220.1103 / 649597; all 224.0577 / 716088 | MATCH (66,491 + 649,597 = 716,088; implied stays 17,462 + 142,983 = 160,445, raw gap 0.040) |
| 2014 `<65` OM 185914, `HH_EPISODES_PER_1000_BENES=108.604` | under_65 home_health episodes 108.604, 185914 | MATCH |
| 2019 `>=65` OM 766244, `LTCH_CVRD_DAYS_PER_1000_BENES=51.4027` | 65_plus long_term_care_hospital days 51.4027, 766244 | MATCH |
| 2021 `<65` OM 106018, `OP_DLYS_VISITS_PER_1000_BENES=8112.9997` | under_65 dialysis visits 8112.9997, 106018 | MATCH |

Ordinary county traces, one per part of the decade (all `all`):

- 2014 Appling 13001 (OM 2526: IP stays 325.4157, LTCH stays 5.5424, HH episodes 135.3919, E&M 11396.2787, dialysis 2456.8488): all MATCH.
- 2020 Fulton 13121 (OM 60346: 230.9018, 1.8891, 213.8336, 13242.5844, 3373.5127): all MATCH.
- 2024 Seminole 13253 (OM 913: IP stays 261.7744, HH 428.2585, E&M 12760.1314; LTCH `*` and dialysis `*`): the published values MATCH, and both LTCH rows and the dialysis row are NULL. This is the suppression trace (4f).

- **4c** Sentinel year: N/A. `year` comes from `YEAR` by strict cast, and no year-bearing string is parsed.
- **4d** Aggregates come from bronze (state vs counties). On the `all` rows, Georgia's implied volume minus the sum of the counties' runs from −0.047 to +8.03 in the 253 cells with no suppressed county. This is inside the quality check's tolerance of 1, and the minimum is rounding. Beneficiary gap 0–3 (manifest). No feasibility violation.
- **4e** Dedup: N/A. There is one era, and (YEAR, BENE_GEO_CD, BENE_AGE_LVL) is asserted unique. `gv.dedup_keys(True, ...)` keys state rows on (year, age_bracket), so the brackets do not collapse; the 40,986 count proves it.

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` pass ("county_fips -> counties: all 159 keys resolve").
- Contract `version: 1.0.0` (unapproved topic, no bump needed), `schema_hash` 0870c5205bdab185fc494ca90d6483b5d0cd96edd28ee0c19c41473481f7ada5 (was a94bdac2… before decision 9). Adding an `age_bracket` grain categorical whose `all` total carries every pre-existing row is the minor grain change the repo policy allows.
- **New check `age_brackets_add_up_to_all`.** Run directly in DuckDB, the as-built gold returns 0. Two mutations on copies:
  - +0.05 on the 2024 under_65 inpatient stays rate returns 1.
  - Swapping the `all` and `under_65` labels on Georgia's 2020 rows returns 23.

  A missing or NULL bracket row would turn the partition comparison NULL and slip past this check, but `every_year_has_every_service_unit` (states = 69) and `state_rates_never_suppressed` catch it. The run-time twin `check_age_partition` recorded `{"year_service_units": 253, "not_adding_up": 0, "all_rate_outside_brackets": 0}`.
- Independent partition from bronze (`medicare_service_utilization.claude_checks.py`, step 1) matches the transform's own check: "cells: 253 raw gap abs max: 0.0757 rounded gap nonzero: 0 bene gap nonzero: 0", "all rate outside bracket rates: 0".
- Every per-group check the decision touched now groups by `age_bracket`: `days_at_least_stays`, `service_units_suppressed_together` and `num_om_beneficiaries_same_on_every_row_of_a_place`. `state_at_least_published_counties` now compares the `all` row only. Without that, the bracket rows would have joined three state rows to one county sum and passed vacuously for the brackets. The `all`-only comparison is correct.
- Data-derived prose filters to `all`: `state_facts`, `home_health_pdgm_facts`, `dialysis_facts`, `note_state_vs_counties` (helper) and `medicare_advantage_facts` (helper, `BENE_AGE_LVL == "All"`). The description's 276 → 224 inpatient stays and the dialysis sentence (2,660 → 1,223, 138.6 → 130.3 visits per user) are the `all` figures.
- Data Talk cut (`_truncate_at_sentence(limitations, 500)`) still ends after the three lead sentences: the denominator, the Medicare Advantage share and the never-add-across-units warning.
- §4b masking audit: no `_null_*` helpers and no masks, which the module docstring states. The `*` → NULL cast stops the run on any non-number.
- §15b coverage: the decision's invariant (brackets partition `all`) is authored as a quality check and enforced at run time. No missing invariant found.
- v1 parity: N/A, no v1 baseline for health.

## Cross-Era Consistency

There is one era (2014–2024, 246 columns) and no overlap years. Cross-year NULL sweep: no column is ≥95% NULL in any year (the key metric's maximum NULL share is 0.108, in 2024). Year-over-year sweep on Georgia's rows, all three brackets: 0 jumps over 10x, and 0 shifts of 1.5x that revert the next year. Shifts over 1.4x:

- home health episodes 2020, in every bracket (×1.60–1.73): the PDGM break, already in limitations.
- `all` dialysis 2021 (×0.71): the ESRD Medicare Advantage change, already in limitations.
- treatments 2021, `all` and `65_plus` (×1.44–1.48): the judgment item from the 2026-10-28 review.

Within each bracket, dialysis falls after 2020 (65_plus 1,241 → 734, under_65 11,120 → 6,009), so the limitations' explanation also holds within each bracket.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `volume_sources` requires exactly the 23 non-ER per-1,000 columns; `source_columns_not_in_gold` stops the run on an unknown column |
| Era routing | N/A | One schema |
| Filter logic | PASS | Only GA-UNKNOWN is dropped (11 rows, recorded); the bracket filter is gone |
| Normalization map completeness | PASS | All 3 `BENE_AGE_LVL` values and all 23 source columns mapped |
| `strict=False` casts | PASS | None; markers are removed, then a strict cast runs |
| Dedup keys + tie-break | PASS | State dedup key includes `age_bracket`; documented no-op |
| Year extraction | PASS | `YEAR` strict cast |
| Age partition (decision 9) | PASS | Run-time check + contract check, both non-vacuous |
| §4b masks | PASS | None declared, none needed |

## Required Fixes

### Fix 1: Docs still describe the all-ages-only shape that decision 9 replaced
- **Severity**: LOW
- **Issue**: Two docs disagree with the gold and contract now served by the transform. Readers and agents who use them will expect no `age_bracket` and the old row count. The shared bronze doc's Gold Schema Classification still says the age level is filtered to All (the spending and readmissions siblings already kept the brackets, so it was stale for them too). The C4 catalog entry still gives the pre-decision row count.
- **Evidence**:
  - `data/bronze/health/cms/geographic_variation/bronze-data-structure.md`, Gold Schema Classification: "| BENE_AGE_LVL | not_in_gold (filter to All) | — | <65 / >=65 state-only |". Its ETL Considerations section reads "use only `BENE_AGE_LVL = All` for the county-comparable state row ... probably leave them out or keep as state-only rows".
  - `docs/health-data-sources.md` C4 "Built 2026-10-28": "`medicare_service_utilization` (40,480 rows; use per 1,000 by service × unit)".
  - Gold now has 40,986 rows with `age_bracket` in the grain, and the manifest maps `{"All": "all", "<65": "under_65", ">=65": "65_plus"}`.
- **Location**: `data/bronze/health/cms/geographic_variation/bronze-data-structure.md` (Gold Schema Classification, ETL Considerations); `docs/health-data-sources.md` (C4 "Built" paragraph)
- **Suggested fix**: Add a "Corrected 2026-10-29 (decision 9)" note to the bronze doc. Change the `BENE_AGE_LVL` row to `fact_categorical` → `age_bracket` (state rows `all` / `under_65` / `65_plus`; county rows `all`; kept by all four C4 topics). This is prose only, so the checksums are unchanged. Update the C4 paragraph to 40,986 rows with Georgia by age bracket, and do the same for `medicare_er_visits`.

## NEEDS_JUDGMENT

### Judgment Call 1: No age-mix caveat for all-ages Georgia trends, unlike the ER visits and readmissions siblings
- **Severity if confirmed**: LOW
- **Suspicion**: Georgia's all-ages trend for a service partly reflects a shrinking under-65 group whose use differs a lot from the 65-and-over group. The limitations do not say so. The ER visits and readmissions siblings both do.
- **Evidence available**:
  - Georgia's under-65 share of `num_om_beneficiaries` fell from 0.196 (185,914 of 948,452, 2014) to 0.093 (66,491 of 716,088, 2024).
  - 2024 rates by bracket: dialysis 6,008.57 vs 733.63; inpatient stays 262.62 vs 220.11; home health visits 1,122.66 vs 1,822.96.
  - `medicare_er_visits` limitations: "Trends also reflect who stays in Original Medicare: beneficiaries under 65 ... fell from 20% to 9% of Georgia's Original Medicare beneficiaries between 2014 and ...".
  - `medicare_readmissions` has a similar sentence. This contract has only the dialysis-specific "who stays in Original Medicare" sentence.
- **Why uncertain**: Nothing in the contract is false. The brackets are now served, so a user can see the mix. The effect is large only for some services (dialysis, long-term care hospital) and small or reversed for others (E&M, home health).
- **Location**: `build_limitations()` in transform.py
- **If confirmed, suggested fix**: Add one data-derived sentence after the dialysis sentence, worded as in `medicare_er_visits`. Read the 2014 and last-year under-65 shares from the bracket rows. Say that all-ages Georgia trends mix a shrinking under-65 group whose use differs by service, and that the `under_65` / `65_plus` rows show each group's own trend.

## Notes

- `schema_hash` 0870c5205bdab185fc494ca90d6483b5d0cd96edd28ee0c19c41473481f7ada5; validation 22/22 pass; gold 40,986 rows (759 Georgia rows: 253 per bracket; 40,227 county rows).
- Manifest notes: `per_1000_denominator_check` (37,156 cells, max distance 0.084447, 0 over tolerance); `unit_consistency` (0 days below stays, 0 split suppression); `users_cross_check` (30,042 cells, 0 breaches).
- `usage` still ends its pooling sentence with "for Georgia use the state row". With three Georgia rows this relies on the earlier "Pin age_bracket = 'all' to compare places". That is not a contradiction, and Data Talk and MCP pin the `all` total (`has_total: true`) anyway.
- The 2026-10-28 review's judgment items are unaffected by this change (users family, treatments 2021 / E&M 2024 shifts, Data Explorer `dependent_filter`).
- Scratch: `data/_scratch/health/decisions/reviews/medicare_service_utilization.claude_rebuild.py`, `medicare_service_utilization.claude_checks.py`, `medicare_service_utilization.contract_before.yaml`.
