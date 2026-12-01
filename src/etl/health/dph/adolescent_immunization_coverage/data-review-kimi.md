# Data Review: adolescent_immunization_coverage

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 32 confirmed / 0 refuted / 1 unverifiable of 33 registered
**Must-fix count**: 0

## Summary

The transform's claims survive independent recomputation. I parsed each 15 MB HTML report with `src/etl/health/dph/_immunization.py` (not by reading whole files into context), rebuilt the expected gold shape from bronze, and diffed it against the written gold. Row counts, Georgia cohort totals, partition sums, county-name-to-FIPS mapping, category vocabularies, metric ranges, and the insurance non-additive bounds all match. Validation passed with 22/22 checks. No required fixes.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips, tract_geoid, race, ethnicity, birth_year, insurance_type, vaccine]` has **0 duplicates** across 13,104 gold rows.

**P2 — Vocabulary anti-joins.** All gold categorical values are contained in the contract enums. Bronze values for race, ethnicity, insurance_type and birth_year are fully mapped (manifest `unmapped_count: 0` for every column). The contract enum values not produced in gold are benign era-coverage gaps (e.g., birth_year `2001` only appears in 2018).

**P3 — Marker and sentinel scan.** No suppression-marker survivors (`*`, `**`, `N/A`, `ALL`, `Statewide`, `UNKNOWN`) in any gold string column.

**P4 — Reverse column lineage.** Every gold column traces to bronze, filename metadata, or documented constants:
- `year` from filename; `county_fips` from County + crosswalk; `tract_geoid` constant NULL (health domain shape).
- `race`, `ethnicity`, `birth_year`, `insurance_type` from the four breakdown tables.
- `vaccine`, `pct_up_to_date`, `num_adolescents` from the nine vaccine columns / chart bars and the count columns.
- `is_population_mismatch` from the Flag column.
Bronze fact columns (all table metrics and labels) land in gold or carry a documented exclusion (District table, UNKNOWN county).

**P5 — Ledger anchors.**

| year | bronze_rows | expected_gold | actual_gold | chart_n | flagged_counties |
|------|-------------|---------------|-------------|---------|------------------|
| 2018 | 210 | 1,638 | 1,638 | 1,094,882 | 82 |
| 2019 | 210 | 1,638 | 1,638 | 1,111,064 | 75 |
| 2020 | 210 | 1,638 | 1,638 | 1,127,763 | 75 |
| 2021 | 210 | 1,638 | 1,638 | 1,133,110 | 82 |
| 2022 | 210 | 1,638 | 1,638 | 1,129,763 | 93 |
| 2023 | 210 | 1,638 | 1,638 | 1,121,935 | 105 |
| 2024 | 210 | 1,638 | 1,638 | 1,109,996 | 130 |
| 2025 | 210 | 1,638 | 1,638 | 1,014,890 | 135 |

(Bronze rows here are raw widget rows: 201 table rows + 9 chart bars. The manifest counts the chart as one logical row, giving 202 logical bronze rows per year. Filtered = 19 district + 1 UNKNOWN county; `(202 − 20) × 9 = 1,638` gold rows per year.)

## Shadow Recomputation

**R1 — Row ledger.** Independently predicted 1,638 gold rows per year; actual is 1,638 per year. The 20 filtered rows per year reconcile to the 19 district rows and 1 UNKNOWN county row documented in the manifest.

**R2 — Category tally.** Bronze → gold mappings are complete and lossless:
- Race: 7 bronze labels → 7 gold codes + `all`.
- Ethnicity: 3 bronze labels → 3 gold codes + `all`.
- Insurance: 7 bronze labels → 7 gold codes + `all`.
- Birth year: 12 distinct bronze years across all reports → 12 gold codes + `all`.
- Vaccine: 9 labels from tables + 9 labels from chart → 9 gold codes.

**R3 — Metric totals / Georgia N reconciliation.** Chart title N equals the gold Georgia all-row `num_adolescents` for every year:

```
2018: chart N=1094882, gold N=1094882, match=True
2019: chart N=1111064, gold N=1111064, match=True
2020: chart N=1127763, gold N=1127763, match=True
2021: chart N=1133110, gold N=1133110, match=True
2022: chart N=1129763, gold N=1129763, match=True
2023: chart N=1121935, gold N=1121935, match=True
2024: chart N=1109996, gold N=1109996, match=True
2025: chart N=1014890, gold N=1014890, match=True
```

Statewide partition sums for 2025 each equal N (race 1,014,890; ethnicity 1,014,890; birth_year 1,014,890; insurance excluding `any_public_insurance` 1,014,890).

**R4 — Extremes reachability.** Bronze global min/max percent per year are present in gold. For 2025: bronze min 4.1%, max 99.3%; gold min 4.1%, max 99.3%.

**R5 — Aggregate reconciliation.** County-row sums are below the Georgia total every year (e.g., 2025 county sum 455,902 vs state N 1,014,890, ratio 0.4492), confirming the UNKNOWN county adolescents stay in statewide rows only. Insurance bounds hold: `only_public <= any_public_insurance <= only_public + multiple_insurance_types` for all years.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One HTML report per year, 2018–2025, pinned to downloader's YEARS | file listing + `_expected_files` logic | CONFIRMED | 8 files present, none missing or extra |
| C2 | docstring | Each report contains Georgia Totals chart + Race/Ethnicity/Birth Year/Insurance/District/County tables | parse all 8 reports | CONFIRMED | all 6 expected tables and 1 chart found every year |
| C3 | docstring | Key metric `pct_up_to_date` is DPH percent ÷ 100, proportion unit | metric stats + unit check | CONFIRMED | contract unit `proportion`; values in [0.041, 0.994] |
| C4 | docstring | `num_adolescents` is the published denominator, unit count | reconciliation | CONFIRMED | N matches chart title for every year |
| C5 | docstring | Nine vaccine columns unpivoted to `vaccine` categorical | category tally | CONFIRMED | 9 vaccine codes produced; every group has 9 rows |
| C6 | docstring | Statewide rows have one-way breakdowns (at most one of race/ethnicity/birth_year/insurance off `all`) | one_breakdown_per_row quality check + probe | CONFIRMED | 0 rows violate the rule |
| C7 | docstring | County rows are all-adolescents only (all four breakdowns at `all`) | filter county rows | CONFIRMED | all 159×8 county rows have race=ethnicity=birth_year=insurance_type=`all` |
| C8 | docstring | Race and ethnicity are topic-specific categoricals, not shared `demographic` FK | contract schema | CONFIRMED | no `demographic` column; race/ethnicity are topic categoricals |
| C9 | docstring | Asian / Pacific Islander published as split pair, no combined bucket | category tally + race enum | CONFIRMED | `asian` and `pacific_islander` present; no `asian_pacific_islander` |
| C10 | docstring | `any_public_insurance` overlaps `only_public` and `multiple_insurance_types` | insurance bounds check | CONFIRMED | holds for every year |
| C11 | docstring | UNKNOWN county (no Georgia address) excluded from county rows, counted in statewide rows | county sum vs state N | CONFIRMED | county sum < state N every year |
| C12 | docstring | `is_population_mismatch` boolean from Flag column, NULL on statewide rows | flag_on_county_rows_only check + value scan | CONFIRMED | 0 statewide rows carry the flag; county rows are true/false |
| C13 | docstring | County flag note matches adolescent population (template error carried from child report) | DPH population data not in bronze | UNVERIFIABLE | J1: DPH's internal population source is not in bronze; we can only confirm the flags exist and the manifest's counts match the published asterisks |
| C14 | docstring | Reconciliation: partitions sum to N and count-weighted shares match chart within 0.1 point | partition sums + manifest `max_weighted_share_deviation` | CONFIRMED | all deviations < 0.001; partition sums equal N |
| C15 | docstring | District table read only for reconciliation, then left out | filtered_explicit_by_reason | CONFIRMED | 152 district rows filtered (19 per year × 8 years) |
| C16 | docstring | No suppression; strict casts; non-numeric cell stops run | marker scan + metric null check | CONFIRMED | 0 NULL metrics; 0 suppression markers |
| C17 | manifest | `total_bronze` = 1,616; `total_gold` = 13,104 | row ledger | CONFIRMED | 8 × 202 logical bronze rows = 1,616; 8 × 1,638 = 13,104 |
| C18 | manifest | 8 years processed, 2018–2025 | gold distinct years | CONFIRMED | gold years = [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025] |
| C19 | manifest | 1,638 gold rows per year | actual count per year | CONFIRMED | 1,638 every year |
| C20 | manifest | 20 filtered per year (19 district + 1 UNKNOWN county) | filtered_explicit_by_reason | CONFIRMED | `district_table_not_a_geography_level` 152; `county_unknown_no_georgia_address` 8 |
| C21 | manifest | Every categorical mapping has `unmapped_count = 0` | category tally | CONFIRMED | race, ethnicity, birth_year, insurance_type, county_fips, is_population_mismatch, vaccine all 0 unmapped |
| C22 | manifest | `metric_stats.num_adolescents.min_val` reaches 44 in 2025 | extremes scan | CONFIRMED | bronze min county count 44 in 2025; gold min 44 |
| C23 | manifest | `state_reconciliation` notes include N, unknown county share, flagged counties | cross-check against gold | CONFIRMED | 2025 N=1,014,890; unknown share 0.5508; 135 flagged counties match gold |
| C24 | contract | `year_range` is 2018–2025 | gold distinct years | CONFIRMED | min 2018, max 2025 |
| C25 | contract | `pct_up_to_date` is proportion bounded [0, 1] | quality check + metric stats | CONFIRMED | 0 rows outside [0,1]; min 0.041, max 0.994 |
| C26 | contract | `num_adolescents` is count >= 0 | quality check + metric stats | CONFIRMED | 0 negative; min 44 |
| C27 | contract | `non_additive` declared for `insurance_type` and `vaccine` | contract schema + insurance bounds | CONFIRMED | both declarations present; bounds hold |
| C28 | contract | `county_fips` FK resolves to counties dimension | validation FK check | CONFIRMED | "All 159 keys resolve" |
| C29 | contract | All 22 contract quality checks pass | `_validation.json` | CONFIRMED | passed: 22, fail: 0 |
| C30 | bronze structure | 8 HTML reports, ~15 MB each, DT htmlwidgets embedded as JSON | file sizes + parse test | CONFIRMED | 8 files, 14.9–15.0 MB each; all parse successfully |
| C31 | bronze structure | Percentage scale 0–100 strings with `%` | percent_to_proportion probe | CONFIRMED | all percent cells parse to [0,1] |
| C32 | bronze structure | No suppression markers | marker scan | CONFIRMED | no `*`, `N/A`, etc. survive in gold string columns |
| C33 | bronze structure | Birth years shift with report year (year−17 to year−13) | birth_years_within_cohort check + probe | CONFIRMED | 2025 birth years 2008–2012; 2018 birth years 2001–2005 |

## Code Findings

I inspected `transform.py` for silent-failure constructs after the probes were complete. The implementation is deliberately strict:

- `replace_strict` is used without a `default` fallback for every label map (`VACCINE_MAP`, `CHART_VACCINE_MAP`, `RACE_MAP`, `ETHNICITY_MAP`, `INSURANCE_MAP`, `FLAG_MAP`). An unmapped bronze value would raise rather than silently become NULL or a wrong code. The manifest confirms `unmapped_count = 0` for every mapping.
- `percent_to_proportion` and `count_from_display` default to `strict=True`; a non-numeric percent or count would stop the run. This matches the contract claim that DPH suppresses nothing.
- `add_county_fips` is called in `resolve_county_fips`, followed by an explicit check for unresolved names (`unresolved.len()`) that raises if any county fails to map. All 159 counties mapped successfully.
- The `_table` helper asserts each table's header exactly matches `EXPECTED_HEADERS[section]`, so an unexpected column name or order stops the run before unpivoting.
- `read_state_total` asserts the chart text percentage equals the plotted numeric value (`value / 100`) within `FLOAT_EPS`, catching a mismatch between visible labels and underlying data.
- `reconcile` raises if any partition's counts do not sum to the Georgia N or if any weighted share deviates by more than `ROUNDING_TOLERANCE + FLOAT_EPS`.
- `deduplicate_by_levels` is documented as a no-op because the natural key is unique; the grain-uniqueness probe confirmed zero duplicates.
- `null_aggregate_geography` is applied after harmonization; the validation's geography-nulling check passed for both detail levels.

No silent-failure construct was found whose dangerous input exists in bronze and whose effect is not already covered by a claim or validation check.

## NEEDS_JUDGMENT

### Judgment Call 1: County flag population comparison
- **Severity if confirmed**: LOW
- **Suspicion**: The transform docstring claims DPH's flag note text ("children aged 19 through 35 months") is a template error and that the flags actually fit the adolescent population. This is a semantic interpretation of DPH's intent, not a verifiable data transformation.
- **Evidence available**: The manifest records flagged-count counts that match the published asterisks; the contract mentions the template-error interpretation.
- **Why uncertain**: DPH's OASIS population extract used for the flag is not in bronze, so the adolescent-population comparison cannot be independently reproduced from the files in this repo.
- **Location**: `transform.py` docstring and contract `limitations`.
- **If confirmed, suggested fix**: Keep the current wording as a documented interpretation; no code change needed. If DPH ever clarifies the note, update `limitations_text` and the docstring.

## Notes

- Schema hash: `376cb774a2324d764d4cd2a5b1e77365e440a5de610d581508581eef09cb1311`.
- Validation: 22 pass / 0 fail / 0 warning; `passed: true`.
- This review did not read `data-review-claude.md` or `data-review-codex.md` before the claim register and probes were final.
- Bronze extraction used `src/etl/health/dph/_immunization.py` for HTML-widget parsing only; all recomputation, mapping, filtering and comparison logic was written independently for this review.
