# Data Review: health_center_sites

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

All registered claims survived independent probes. The shadow recomputation rebuilt the full 7,680-row county × program × location_type × setting cube directly from the bronze CSV and matched the published gold metrics exactly (0 mismatches). State totals reconcile to county sums, categorical maps cover the national vocabulary, personal data stays out of gold, and every authored quality check passes.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips, tract_geoid, program, location_type, setting]` is unique: `UNIQUE — grain holds` (0 duplicates).

**P2 — Vocabulary anti-joins.**
- (a) All gold categorical values are inside their contract enums.
- (b) All manifest `bronze_values_seen` are present in their `map_used` keys.
- (c) All contract enum values occur in gold (the settings never seen in Georgia—hospital, nursing_home, etc.—appear on `all` total rows and are enumerated).

**P3 — Marker and sentinel scan.** No `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', 'NA']` survivors in any gold string column.

**P4 — Reverse column lineage.** Every gold column traces to a bronze source or a documented constant: `year` from the filename/build date, `county_fips` from `State and County Federal Information Processing Standard Code`, the three categoricals from their HRSA label columns, counts from row counts by `Health Center Type Description`, and `site_hours_per_week` from `Operating Hours per Week`. `tract_geoid` is intentionally always NULL.

**P5 — Ledger anchors.** Manifest `total_gold` (7,680) equals actual Parquet rows (7,680); manifest year `{2026}` equals gold distinct years `{2026}`.

## Shadow Recomputation

**R1 — Row ledger.**
- Raw bronze rows: 19,476.
- Georgia rows (FIPS starts `13`): 467.
- Georgia rows by `Site State Abbreviation = GA`: 467.
- Independent full cube (159 counties + state × 48 cells): 7,680 rows.
- Match with gold: 7,680 rows, 0 metric mismatches.

**R2 — Category tally.**
- Bronze `Health Center Type` values: FQHC, FQHC Look-Alike → both mapped.
- Bronze `Health Center Location Type Description` values: Permanent, Mobile Van, Seasonal → all mapped (Unknown not seen).
- Bronze `Health Center Service Delivery Site Location Setting Description` values: All Other Clinic Types, School, Unknown → all mapped (other national values not in Georgia).
- Bronze `Health Center Type Description` values: Service Delivery Site, Administrative/Service Delivery Site, Administrative → all mapped.

**R3 — Metric totals (state all/all/all row).**
- Independent `num_service_delivery_sites`: 448; gold: 448.
- Independent `num_sites`: 467; gold: 467.
- Independent `site_hours_per_week`: 17,610.14; gold: 17,610.14.

**R4 — Extremes reachability.**
- Bronze site hours min/max: 0.75 / 88.0.
- Gold `site_hours_per_week` min/max: 0.0 / 17,610.14 (state total); no bronze extreme is masked or lost.

**R5 — Aggregate reconciliation.**
- State row equals sum of 159 counties for `num_service_delivery_sites`, `num_sites`, and `site_hours_per_week`: all True.
- Categorical `all` totals partition their detail values for all three breakdowns: verified by independent cube and by contract quality checks.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One measure family: site counts and hours are same-event variants of a health center site in scope on the snapshot date. | Structure doc Measure-Family Assessment + transform routing | CONFIRMED | Structure doc lists 1 family; counts and hours derive from the same site list. |
| C2 | docstring | Grain is `program` × `location_type` × `setting`, each with an `all` total, as a full cube; 48 cells × 160 places = 7,680 rows/year. | P1 + R1 independent cube | CONFIRMED | Grain unique; independent cube = 7,680 rows; gold = 7,680 rows. |
| C3 | docstring | Zeros are real and zero-filled across the whole cube; all 159 counties have rows. | R1 full cube using counties dimension | CONFIRMED | 137 counties with sites, 22 with zero sites; all 159 present; no missing cells. |
| C4 | docstring | `num_service_delivery_sites` counts Service Delivery + Administrative/Service Delivery sites; administrative-only offices are in `num_sites` only. | Bronze site-type tally + R3 | CONFIRMED | 418 Service Delivery + 30 Admin/Service Delivery = 448; 19 Administrative-only; gold state row 448 / 467. |
| C5 | docstring | State row (both FKs NULL) equals the sum of the 159 counties. | R5 | CONFIRMED | `sd_match=True`, `ns_match=True`, `hours_match=True`. |
| C6 | docstring | `site_hours_per_week` sums HRSA's Operating Hours per Week over service delivery sites only. | R3 independent sum | CONFIRMED | Independent state hours 17,610.14 = gold 17,610.14. |
| C7 | docstring | All 10 Georgia sites with no hours are administrative-only. | Bronze hours nulls by site type | CONFIRMED | Administrative sites: 19 total, 10 null hours; Service Delivery: 0 null hours. |
| C8 | docstring | `year` = calendar year of the snapshot's build date; latest snapshot of each year is used. | Filename/build date check | CONFIRMED | Build date 2026-10-23 → year 2026; only one snapshot; manifest `used` lists it. |
| C9 | docstring | Build date is HRSA's `Data Warehouse Record Create Date`, one value per file, never after retrieval date. | Bronze distinct values | CONFIRMED | Unique build date `'10/23/2026'`; retrieval `2026-10-24`; built ≤ retrieved. |
| C10 | docstring | Georgia filter by county FIPS starting `13` selects exactly rows with `Site State Abbreviation = GA` and `State FIPS Code = 13` (467 rows). | R1 | CONFIRMED | 467 rows by FIPS prefix; 467 rows by state abbr; `FIPS-start-13 == State-GA: True`. |
| C11 | docstring | Each Georgia FIPS is in the counties dimension and HRSA's `County Equivalent Name` equals the dimension's name. | County name join | CONFIRMED | 0 county name mismatches. |
| C12 | docstring | Each site (`BPHC Assigned Number`) appears once and is Active. | Bronze distinct count + status scan | CONFIRMED | 467 unique BPHC numbers; only status is `Active`. |
| C13 | docstring | Categorical maps carry HRSA's whole vocabulary; a new value maps and an unknown label stops the run. | National bronze distinct values + manifest unmapped_count | CONFIRMED | Maps include all national values plus Tribal; manifest `unmapped_count=0` for all maps. |
| C14 | docstring | `read_bronze_file(..., infer_schema_length=0, return_loss=True)`; any read loss stops the run. | Manifest read_loss | CONFIRMED | `read_loss: 0 events`; transform asserts `parsed_rows == raw_rows`. |
| C15 | docstring | Hours are cast with `strict=True`; a non-numeric value stops the run. | Bronze hours cast + gold hours range | CONFIRMED | All 457 non-null hours cast successfully; range 0.75–88.0 within 0–168. |
| C16 | docstring | No §4b masks; counts and hours within valid ranges. | Manifest + validation + range checks | CONFIRMED | No `masked_values`; quality checks `hours_at_most_a_week_per_site` and `service_delivery_sites_within_all_sites` pass. |
| C17 | docstring | Personal data (names, addresses, IDs, coordinates, officials) stays in bronze; only county FIPS and four categoricals pass through. | Gold column scan | CONFIRMED | Gold columns: `year`, `county_fips`, `tract_geoid`, `program`, `location_type`, `setting`, `num_service_delivery_sites`, `num_sites`, `site_hours_per_week`. |
| C18 | contract | `year_range` is 2026–2026; `key_metric` is `num_service_delivery_sites`; `zero_is_real` is true; counts never NULL. | P5 + gold scan + validation | CONFIRMED | Gold years {2026}; contract `key_metric: num_service_delivery_sites`; `counts_never_null` quality check passes; `zero_is_real: true`. |
| C19 | contract/quality | All authored quality checks pass. | `_validation.json` | CONFIRMED | `_validation.json`: `"passed": true`. |
| C20 | contract | Settings with no Georgia site (hospital, nursing_home, etc.) have no rows but are enumerated so consumers know count is 0. | P2c + contract enum | CONFIRMED | Contract `setting` enum includes all values; gold distinct setting values are `all`, `other_clinic`, `school`, `unknown`. |

## Code Findings

The implementation was audited after probes were complete. No refutations required explanation. Silent-failure constructs were inspected and found safe for this bronze:

- **`replace_strict(..., default=None)` in `_map_categorical`**: unknown labels become NULL and immediately raise. Verified safe because all bronze values are mapped (manifest `unmapped_count=0`).
- **Hours cast `strict=True`**: a non-numeric hour value would raise. Verified safe because all 457 non-null hours parse as floats.
- **Left join to counties dimension in `_check_counties`**: unmatched FIPS or mismatched names raise. Verified safe: 0 mismatches.
- **`scaffold.join(totals, ..., how="left", nulls_equal=True)` in `build_cube`**: the scaffold is built from the counties dimension and the cube vocabulary, then left-joined to the aggregated site totals. A mismatch count (`matched != totals.height`) raises. State rows with NULL `county_fips` match correctly because `nulls_equal=True`. Verified safe: no mismatch raised and the final cube has 7,680 rows.
- **Hours NULL/0 logic in `build_cube`**: `pl.when(ALL_SITES is null).then(0.0).when(_hours_missing > 0).then(None).otherwise(_hours)`. This serves a 0 only when no site exists, and NULL only when a service delivery site is missing hours. Verified safe: 0 service-delivery sites missing hours, and 0 cells violate `hours_zero_without_service_delivery_sites`.
- **`null_aggregate_geography`**: sets `county_fips` and `tract_geoid` to NULL on state/detail rows per `HEALTH_DOMAIN_CONFIG`. Verified safe: `tract_geoid_always_null` check passes.
- **`deduplicate_by_levels(..., sort_col=ALL_SITES)`**: documented no-op because each cube cell is aggregated once per year; if a key ever repeated, the larger count would win. Verified safe: grain uniqueness holds with 0 duplicates.
- **`select_snapshots` overwrite semantics**: when multiple snapshots fall in the same build year, the later-built (then later-retrieved) snapshot overwrites the earlier. Verified safe for the current single-snapshot case; the manifest `snapshots_superseded` is empty.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Schema hash (contract): `7a209515a9efa1e13c19c5a58386ac2a7536ec1a5983d9e6579fd82867faeedc`.
- Validation: `_validation.json` reports `"passed": true` at `2026-10-28T07:29:07.277786`.
- Transform, manifest, and validation are fresh (transform mtime ≤ manifest `generated_at`; validation timestamp ≥ manifest `generated_at`).
- Probe coverage: one year only (2026), consistent with HRSA publishing no historical snapshots. The snapshot-selection logic was inspected but exercised on a single snapshot; multi-snapshot/year behavior is asserted by code review, not by data.
