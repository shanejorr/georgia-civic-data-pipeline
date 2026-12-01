# Data Review: medicare_service_utilization

**Date**: 2026-10-30
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 28 confirmed / 0 refuted / 0 unverifiable of 28 registered
**Must-fix count**: 0

## Summary

The `medicare_service_utilization` transform faithfully converts the shared CMS Geographic Variation bronze into a long-format fact table of Original Medicare service volume per 1,000 beneficiaries. Independent recomputation from bronze confirms the row ledger, the 23 service×unit pairs, the suppression mapping, the age-bracket partition, and every prose figure in the contract. No claim survived refutation; the only silent-failure constructs found are guarded by hard stops or validated inputs.

## Universal Probes

- **P1 — Grain uniqueness**: Recomputed natural key `['year', 'county_fips', 'tract_geoid', 'age_bracket', 'service', 'volume_unit']`; `DUPLICATES: 0`.
- **P2 — Vocabulary anti-joins**: Gold distinct values for `age_bracket` (3/3), `service` (17/17), and `volume_unit` (5/5) match the contract enum exactly; no gold values outside the contract, no missing contract values.
- **P3 — Marker/sentinel scan**: No `*`, `NA`, `N/A`, `13000`, or other sentinels survive in gold string columns; `num_om_beneficiaries < 11`: 0; `num_om_beneficiaries == 0`: 0.
- **P4 — Reverse column lineage**: All 8 gold columns trace to bronze columns/constants: `year`→`YEAR`, `county_fips`→`BENE_GEO_CD`, `tract_geoid`→always NULL, `age_bracket`→`BENE_AGE_LVL`, `service`/`volume_unit`→derived from bronze `*_PER_1000_BENES` column names, `volume_per_1000_beneficiaries`→the bronze rate column, `num_om_beneficiaries`→`BENES_OM_CNT`.
- **P5 — Ledger anchors**: Manifest `total_gold` 40,986 == actual 40,986; `years_processed` 11 == distinct gold years 11; every year has 3,726 rows.

## Shadow Recomputation

- **R1 — Row ledger**: Bronze has 3 state age rows + 160 county rows per year, minus 1 GA-UNKNOWN county row. Predicted gold rows per year = 3×23 + 159×23 = 3,726. Actual per year: 3,726 for every year 2014–2024.
  ```
  2014: predicted=3726, actual=3726, match=True
  ...
  2024: predicted=3726, actual=3726, match=True
  ```
- **R2 — Category tally**: Bronze age levels `All`, `<65`, `>=65` map to gold `all`, `under_65`, `65_plus`. Bronze `*_PER_1000_BENES` columns produce exactly the 23 expected service:unit pairs; no unexpected or missing pairs.
  ```
  gold service:unit pairs: ['ambulance:events', ..., 'treatments:events']
  unexpected pairs: set()
  missing pairs: set()
  ```
- **R3 — Metric totals**: For every place/year/age bracket, gold `num_om_beneficiaries` equals bronze `BENES_OM_CNT` (0 mismatches). Gold county sums repeat the denominator 23× per county/year, as expected; the distinct place/year values match bronze exactly. Gold state OM counts match bronze state `All`: 2014 948,452; 2024 716,088.
- **R4 — Extremes reachability**: Bronze `BENES_OM_CNT` min/max (county) = 137 / 65,809; gold `num_om_beneficiaries` min/max = 137 / 948,452 (state). Bronze volume min/max = 0.0 / 21,062.4093; gold volume min/max = 0.0 / 21,062.4093. Suppressed bronze cells (`*`) map to gold NULLs exactly (3,830 county cells).
- **R5 — Aggregate reconciliation**: Georgia's `under_65` + `65_plus` = `all` for both `num_om_beneficiaries` and implied volume (`rate × beneficiaries / 1,000`, rounded), and the `all` rate lies between the bracket rates: 0 mismatches across all 11 years × 23 service-unit pairs. State implied volume is never below the sum of published counties (within CMS rounding).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | manifest | Reads only `gv_state_ga.json` and `gv_county_ga.json` from the shared bronze. | P4 / manifest | CONFIRMED | `files_processed` lists exactly those two files; no other bronze files appear. |
| C2 | manifest | Each bronze file has 246 columns in the `gv_puf` era. | P4 / bronze read | CONFIRMED | `bronze_columns` length 246 for both files. |
| C3 | manifest/contract | Source is the 2014–2024 CMS Original Medicare Geographic Variation PUF (CSV modified 2026-04-29). | manifest note | CONFIRMED | `notes.release.file_name`: "2014-2024 Original Medicare Geographic Variation Public Use File.csv", `csv_modified_utc`: "2026-04-29". |
| C4 | manifest | Total bronze rows = 1,793 (33 state + 1,760 county). | bronze read | CONFIRMED | state rows 33, county rows 1,760. |
| C5 | manifest | GA-UNKNOWN (`13000`) is dropped; 11 rows total, one per year. | bronze read / manifest | CONFIRMED | `filtered_explicit_by_reason.unknown_county_13000` = 11; county `BENE_GEO_CD == '13000'` count = 11. |
| C6 | manifest | Each year has 163 bronze rows and produces 3,726 gold rows. | R1 | CONFIRMED | `by_year` shows bronze=163, gold=3,726 for every year. |
| C7 | manifest/docstring | Gold expansion factor is 23 service×unit pairs per bronze row. | R1 | CONFIRMED | 3 state age rows × 23 + 159 counties × 23 = 3,726. |
| C8 | contract | County rows have `age_bracket='all'` only; state rows have all three values. | probes3 | CONFIRMED | `county rows with age_bracket <> 'all'`: 0; state rows per year = 69 = 3 age brackets × 23 pairs. |
| C9 | contract | Exactly 23 service:volume_unit pairs, matching the dependent_filter list. | R2 | CONFIRMED | Gold has exactly the 23 pairs; unexpected and missing sets are empty. |
| C10 | manifest | `age_bracket` maps `All→all`, `<65→under_65`, `>=65→65_plus`. | P2 / manifest | CONFIRMED | `categorical_mappings.age_bracket.map_used` shows the mapping; gold distinct values match. |
| C11 | docstring | `service` and `volume_unit` derive from bronze `*_PER_1000_BENES` column prefix/suffix. | P4 / code audit | CONFIRMED | `VOLUME_COLUMNS` maps prefixes to services and suffixes to units; `volume_sources` verifies exact coverage. |
| C12 | contract/R3 | `num_om_beneficiaries` equals bronze `BENES_OM_CNT` for each place/year/age bracket. | R3b | CONFIRMED | 0 mismatches across all place/year/age groups. |
| C13 | contract/R4 | `volume_per_1000_beneficiaries` equals bronze `*_PER_1000_BENES` values; suppressed (`*`) becomes NULL. | trace / R4 | CONFIRMED | Coffee 2017 inpatient stays: bronze 292.6556, gold 292.6556; Bacon 2014 LTCH stays: bronze `*`, gold `null`. |
| C14 | contract | 3,830 county cells are suppressed (NULL). | P3 / probes | CONFIRMED | `volume_per_1000_beneficiaries` null on county rows = 3,830. |
| C15 | contract | Georgia rows are never suppressed. | probes3 | CONFIRMED | `state rows with null volume`: 0. |
| C16 | contract/quality | A service's units are suppressed together (all NULL or all published). | probes3 | CONFIRMED | `Service-unit groups with mixed suppression`: 0. |
| C17 | quality checks | For stay services, days per 1,000 ≥ stays per 1,000. | probes3 | CONFIRMED | `Mismatches where days < stays`: 0. |
| C18 | contract/quality | Georgia's `under_65` + `65_plus` = `all` for beneficiaries and implied volume; `all` rate between brackets. | R5 / probes3b | CONFIRMED | `Age bracket partition mismatches`: 0. |
| C19 | manifest | State `num_om_beneficiaries` exceeds county sum by 0–3 per year (GA-UNKNOWN). | probes2 | CONFIRMED | Gaps by year: 1,3,2,1,0,0,1,1,1,1,1; max 3. |
| C20 | contract | Counties need not add up to Georgia (GA-UNKNOWN suppressed). | probes2 / contract | CONFIRMED | `state_minus_counties_num_om_beneficiaries.max`: 3.0. |
| C21 | contract/limitations | Original Medicare only; 2024 state OM share ≈35%, county MA up to 76% (Clayton). | prose_facts | CONFIRMED | State OM share 35.2%; Clayton MA rate 75.6%. |
| C22 | contract | `zero_is_real=true`; a 0 rate is real. | P3 / bronze check | CONFIRMED | No `num_om_beneficiaries` < 11; bronze 0 rates map to gold 0.0. |
| C23 | manifest | Non-utilization columns (payment, users, readmissions, ER, PQI, enrollment context) are left out. | source_cols2 | CONFIRMED | All 217 non-used, non-ID bronze columns classified into sibling families; 0 unclassified. |
| C24 | manifest | `rate × num_om_beneficiaries / 1,000` is a whole number within 4-decimal precision. | probes2 | CONFIRMED | `max_distance_from_whole_number`: 0.084447; `cells_over_tolerance`: 0. |
| C25 | contract | `volume_per_1000_beneficiaries` is the key metric; `num_om_beneficiaries` is its denominator `metric_component`. | contract | CONFIRMED | `schema[0].customProperties.key_metric`: `volume_per_1000_beneficiaries`; `num_om_beneficiaries` has `metric_component: denominator`. |
| C26 | contract | `service` and `volume_unit` are `non_additive`. | contract | CONFIRMED | `customProperties.non_additive` lists both columns with reasons. |
| C27 | contract/quality | Topic covers 2014–2024 only. | P5 / quality | CONFIRMED | Distinct years: [2014,…,2024]; `years_within_release` check passes. |
| C28 | docstring/limitations | Prose facts are data-derived: IP stays 276 (2014) → 224 (2024); home health visits/episode ~16→8.9 in 2020; dialysis visits per 1k ~2,660 (2020) → ~1,223 (2024); 3,830 suppressed cells. | prose_facts / manifest | CONFIRMED | IP stays 276.1637→224.0577; home health visits/episode 16.31→8.85; dialysis 2,660.05→1,223.42; suppressed 3,830. |

## Code Findings

No refuted claims, so no causal code locations to report.

**Silent-failure constructs audited:**

- `cast_values` (`_geographic_variation.py:754`) casts Utf8 columns with `strict=True` after first raising on any value that is not `*`, `NA`, or a plain number. This prevents a parse failure from silently becoming NULL.
- `replace_strict` mappings for `age_bracket` (`_geographic_variation.py:647`) and `_source`→service|unit (`transform.py:418`) have no default; an unexpected input raises rather than silently mapping to NULL.
- `source_columns_not_in_gold` (`transform.py:370`) uses ordered regex family rules and raises on any unknown column. Verified that all 217 non-used, non-id bronze columns are classified; 0 unclassified.
- `unpivot_services` (`_geographic_variation.py:667`) emits NULL only for explicit `None` source entries; this topic has no `None` sources.
- `check_denominator`, `check_units`, `check_age_partition`, `dialysis_facts`, and `state_row_sentence` all raise `ValueError` on breaches, so the manifest facts and prose are guarded.
- Left joins in `check_users` (`transform.py:508`) are followed by a row-count assertion, preventing silent row drops.

All dangerous inputs are either provably absent in bronze or caught by hard checks.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Validation: `_validation.json` passed with 22/22 checks on 2026-10-30T02:53:16.
- `schema_hash`: `0870c5205bdab185fc494ca90d6483b5d0cd96edd28ee0c19c41473481f7ada5`.
- `files_processed` records the release year (2024) for both bronze files because each JSON file spans the entire 2014–2024 release; per-year bronze counts are in `row_counts.by_year`.
- The topic deliberately leaves the users/share family in bronze; the manifest classifies those columns as `service_users_second_family`.
