# Data Review: medicare_er_visits

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Decision 9 landed as stated, and nothing else in the gold moved. Gold now has 1,782 rows: the 1,760 all-ages rows from before, plus Georgia's `under_65` and `65_plus` rows (11 each). An independent rebuild from both bronze JSON files matches every gold cell: 0 missing rows, 0 extra rows and 0 mismatches across the rate, `num_er_visits` and `num_om_beneficiaries`. No served cell is NULL, as the contract says. Checked from bronze, the brackets partition `all` exactly in visits and beneficiaries in all 11 years, and the `all` rate lies between the bracket rates every year. The new quality check `age_brackets_add_up_to_all` catches a one-visit perturbation and a swapped label in mutation tests. Apart from the age-bracket additions, the contract diff against the commit before decision 9 changes only one added auto-derived example query and `schema_hash`. The one LOW fix is that two docs still describe the old all-ages-only shape; it is shared with `medicare_service_utilization`. v1 parity: N/A (no v1 baseline for health).

## Manifest Verification

Preconditions: transform mtime 2026-10-30T02:53:13Z is before the manifest's `generated_at` (02:53:14.59Z); `_validation.json` (02:53:14.70Z) is newer; `passed: true` (22 pass, 0 fail, 0 warning). The manifest has no `read_loss` section. The shared helper `_geographic_variation.py` is unchanged since 2026-10-28. The contract and transform working trees match HEAD (`b002cbb3`).

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| age_bracket (new, the only categorical) | 3 | 3 (`All`, `<65`, `>=65`) | 0 | PASS |

Map review, checked against the data dictionary ("Age Level BENE_AGE_LVL: All Beneficiaries, Beneficiaries under 65, or Beneficiaries 65 or older") and the methods paper ("beneficiaries who were under the age of 65 and received Medicare because they were either disabled or had end-stage renal disease ... and beneficiaries aged 65 and older"):

| Bronze | Gold | Correct? |
|--------|------|----------|
| All | all | Yes |
| <65 | under_65 | Yes (the contract's "entitled by disability or end-stage renal disease" matches) |
| >=65 | 65_plus | Yes |

- **2c**: `gold_values_produced` equals the contract enum `['all', 'under_65', '65_plus']`.
- **2e** (Asian/PI): N/A, no `demographic` column.
- **2f**: PASS, single convention. Two brackets partition `all`; county rows are `all` only (`age_brackets_state_only`).

Row-count reconciliation:

| Year | Bronze | Filtered | Gold |
|------|--------|----------|------|
| each of 2014–2024 | 163 (160 county + 3 state) | 1 (`unknown_county_13000`) | 162 (159 counties + Georgia all, under_65, 65_plus) |
| Total | 1,793 | 11 | 1,782 |

The parquet row count equals the manifest `total_gold` (1,782). The filter `state_age_bracket_rows_not_served` is gone. All 11 years are present.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| YEAR | year | MAPPED |
| BENE_GEO_CD | county_fips (NULL on state rows; 13000 dropped) | MAPPED |
| BENE_AGE_LVL | age_bracket | MAPPED (new, decision 9; the shared structure doc still says `not_in_gold (filter to All)`, see Fix 1) |
| ER_VISITS_PER_1000_BENES | er_visits_per_1000_beneficiaries | MAPPED |
| BENES_ER_VISITS_CNT | num_er_visits | MAPPED (dictionary: "Total count of inpatient or hospital outpatient Emergency Room (ER) visits") |
| BENES_OM_CNT | num_om_beneficiaries | MAPPED |
| BENES_ER_VISITS_PCT | — | CORRECTLY EXCLUDED (dictionary: "Percentage of Original Medicare beneficiaries who had at least one Emergency Room (ER) visit during the year": people, a second family. `er_share_cross_check` found the share never above visits per beneficiary on 1,782 rows, gap 0.13–0.94) |
| All other columns | — | CORRECTLY EXCLUDED (siblings or other families in manifest `source_columns_not_in_gold`; the release's ER columns must be exactly these three) |

Contract prose fidelity: no contradictions with the bronze doc. The new sentences are true:

- "The two brackets' visits and beneficiaries add up to 'all' exactly" (below).
- "whose rate is higher (862 vs 533 per 1,000 at 65 and over in 2024; higher in every year)": bronze 2024 `<65` 862.4024 vs `>=65` 533.3815, and under-65 is higher in all 11 years.
- "fell from 20% to 9%": 185,914 / 948,452 = 0.196 in 2014, and 66,491 / 716,088 = 0.0929 in 2024.

## Value-Level Spot Checks

**Full reconciliation** (`data/_scratch/health/decisions/reviews/medicare_er_visits.claude_rebuild.py`): all 1,782 kept bronze rows were rebuilt and joined on (year, county_fips, age_bracket). Result: "joined 1782 only bronze 0 only gold 0", "value mismatches: 0". Markers on kept rows: 0 in each of the three columns. Every `*` is on GA-UNKNOWN (11 rows; rate, visits and beneficiaries all `*`).

| Trace | Bronze | Gold | Verdict |
|-------|--------|------|---------|
| Global max rate | `gv_county_ga.json` 2015 GA-Clinch All: `ER_VISITS_PER_1000_BENES=1394.3809`, `BENES_ER_VISITS_CNT=1340`, `BENES_OM_CNT=961` | 2015 13065 all 1394.3809 / 1340 / 961 | MATCH |
| Global min rate | 2022 GA-Liberty All: 315.2896, 1328, 4212 | 2022 13179 all 315.2896 / 1328 / 4212 | MATCH |
| Largest county counts | 2014 Fulton 13121: rate 714.8262, visits 47042, OM 65809 | same | MATCH |
| Smallest counts | 2024 Taliaferro 13265: 503.6496, 69, 137 | same | MATCH |
| Bracket rows 2024 | `gv_state_ga.json` 2024 `<65`: 862.4024, 57342, 66491; `>=65`: 533.3815, 346483, 649597; All: 563.9321, 403825, 716088 | under_65 / 65_plus / all identical | MATCH (57,342 + 346,483 = 403,825; 66,491 + 649,597 = 716,088) |
| Bracket rows 2014 | `<65` 1252.2995, 232820, 185914; `>=65` 576.7385, 439785, 762538; All 709.1608, 672605, 948452 | identical | MATCH (sums exact) |
| Ordinary 2014 | Appling 13001: 752.9691, 1902, 2526 | same | MATCH |
| Ordinary 2019 | Fulton 13121: 655.2989, 40390, 61636 | same | MATCH |
| Ordinary 2024 | Chatham 13051: 548.1268, 11617, 21194 | same | MATCH |

- **4c** Sentinel year: N/A (`YEAR` strict cast).
- **4d** Aggregates come from bronze. On the `all` rows, Georgia minus the sum of its counties is 0–2 visits and 0–3 beneficiaries per year. Never negative; this is GA-UNKNOWN's suppressed residue, and it is not printed in served prose.
- **4e** Dedup: N/A. One era; (YEAR, BENE_GEO_CD, BENE_AGE_LVL) is asserted unique, and the state dedup key includes `age_bracket` (1,782 rows out).
- **4f** Suppression: no served cell is suppressed. The traced `*` cells (GA-UNKNOWN, all 11 years) are dropped with the row. `null_meaning` says "none on a served row in this release", which is true.

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` pass.
- Contract `version: 1.0.0` (unapproved), `schema_hash` 070f9032c0a1465350f3a8b30cc6e3a597e7d9d5dee0a5f08c0895b93c2b7a14 (was 2013e7c7… before decision 9). Adding an `age_bracket` grain categorical with an `all` total that carries every pre-existing row is the allowed minor grain change.
- **New check `age_brackets_add_up_to_all`.** All 17 contract SQL checks were re-run in DuckDB; none fails. Two mutations on copies:
  - +1 visit on 2024 under_65 returns 1.
  - Swapping the `all` and `65_plus` labels on Georgia's 2018 rows returns 1.

  A missing bracket row would make the comparison NULL, but `every_year_has_state_rows_for_each_age_bracket` and `state_row_never_suppressed` cover that. The run-time twin is `trend_facts`, which stops the run if visits or beneficiaries do not partition.
- `state_at_least_published_counties` now compares the `all` row only (correct). `rate_is_visits_per_1000_beneficiaries` holds on all 1,782 rows, bracket rows included (manifest: max gap 0.03079 visits, half the rate's last digit).
- Data-derived prose: `trend_facts` reads the three age levels from raw (unchanged logic). `county_facts` and `medicare_advantage_facts` use county or `All` rows. The description's "709 ... in 2014 and 564 in 2024" and the pandemic sentence (687 → 551, −20%) are the `all` figures.
- Data Talk cut still ends after the four lead sentences: Original Medicare scope, MA share, visits not people, and Georgia not a sum of its counties.
- §4b masking audit: no `_null_*` helpers and no masks, which the docstring states.
- §15b coverage: the decision's invariant is authored. Rate arithmetic, co-null and the state ≥ counties checks were already present. No missing invariant.
- v1 parity: N/A, no v1 baseline for health.

## Cross-Era Consistency

One era (2014–2024), no overlap years. No NULLs in any metric in any year. Year-over-year on Georgia's rows: the only shift over 1.25x is 2020 in every bracket (×0.81 all, ×0.81 65_plus, ×0.83 under_65), the pandemic drop that limitations states. under_65 keeps falling to 2024 (×0.94–1.00 a year), while 65_plus recovers (533 in 2024 vs 592 in 2019). Both fit the limitations' "still below its 2019 level".

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `check_sources` requires the three served columns, and the ER columns must be exactly three; unknown columns stop the run |
| Era routing | N/A | One schema |
| Filter logic | PASS | Only GA-UNKNOWN is dropped (11 rows, recorded) |
| Normalization map completeness | PASS | 3 of 3 `BENE_AGE_LVL` values |
| `strict=False` casts | PASS | None |
| Dedup keys + tie-break | PASS | `gv.dedup_keys(True)`; documented no-op |
| Year extraction | PASS | Strict cast of `YEAR` |
| Age partition (decision 9) | PASS | Run-time (`trend_facts`) and contract check, both non-vacuous |
| §4b masks | PASS | None |

## Required Fixes

### Fix 1: Docs still describe the all-ages-only shape that decision 9 replaced
- **Severity**: LOW
- **Issue**: Two docs disagree with the gold and contract now served by the transform. Readers and agents who use them will expect no `age_bracket` and 1,760 rows. Shared with `medicare_service_utilization`'s Fix 1.
- **Evidence**:
  - `data/bronze/health/cms/geographic_variation/bronze-data-structure.md`, Gold Schema Classification: "| BENE_AGE_LVL | not_in_gold (filter to All) | — | <65 / >=65 state-only |".
  - `docs/health-data-sources.md` C4: "`medicare_er_visits` (1,760 rows; 709 visits per 1,000 statewide in 2014, 564 in 2024)".
  - Gold has 1,782 rows with `age_bracket` in the grain.
- **Location**: `data/bronze/health/cms/geographic_variation/bronze-data-structure.md` (Gold Schema Classification, ETL Considerations); `docs/health-data-sources.md` (C4 "Built" paragraph)
- **Suggested fix**: Add a "Corrected 2026-10-29 (decision 9)" note to the bronze doc. Change `BENE_AGE_LVL` to `fact_categorical` → `age_bracket` (state rows `all` / `under_65` / `65_plus`, county rows `all`, all four C4 topics). This is prose only, so checksums are unchanged. Update the C4 paragraph to 1,782 rows with Georgia by age bracket.

## Notes

- `schema_hash` 070f9032c0a1465350f3a8b30cc6e3a597e7d9d5dee0a5f08c0895b93c2b7a14; validation 22/22; gold 1,782 rows (33 Georgia: 11 per bracket; 1,749 county).
- `usage` still says "Counts add across counties" and "for Georgia use the state row". With three Georgia rows these rely on the earlier "Pin age_bracket = 'all' to compare places". That is not a contradiction: `num_er_visits` and `num_om_beneficiaries` add across counties (all `all`), and the brackets add to `all`, so the only wrong sum is `all` plus a bracket. That sum is excluded by the pin, and by MCP and Data Talk pinning the `has_total` value.
- The docstring's 2026-10-28 overlap check (ER rate equal to a utilization series in 2 of 40,480 all-ages pairs) is still correct for the all-ages rows, and the docstring now says "all-ages".
- Scratch: `data/_scratch/health/decisions/reviews/medicare_er_visits.claude_rebuild.py`, `medicare_er_visits.contract_before.yaml`.
