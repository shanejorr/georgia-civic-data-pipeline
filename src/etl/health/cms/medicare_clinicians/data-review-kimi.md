# Data Review: medicare_clinicians

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 22 confirmed / 0 refuted / 0 unverifiable of 22 registered
**Must-fix count**: 0

## Summary

The transform’s claims all survived independent recomputation from bronze. A lazy, projected scan of the 866 MB national CSV filtered to Georgia reproduced the manifest’s row counts; re-deriving county placement, specialty grouping and the state/county cube from the raw geocoder responses and the ZCTA population table matched the gold parquet exactly (800 rows, 0 cube diffs). No suppression markers, vocabulary leaks, or silent-failure paths were found.

## Universal Probes

**P1 — Grain uniqueness.** Grain `[year, county_fips, tract_geoid, specialty_group]`; `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** Gold `specialty_group` values are exactly `['all', 'behavioral_health', 'np_pa', 'ob_gyn', 'primary_care']`, matching the contract enum. Bronze has 89 distinct `pri_spec` values; all are keys in the manifest map; `unmapped_count: 0`.

**P3 — Marker and sentinel scan.** No marker survivors (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) in any gold string column.

**P4 — Reverse column lineage.** Gold columns are `year`, `county_fips`, `tract_geoid`, `specialty_group`, `num_clinicians`. All trace to documented sources: `year` from the snapshot filename/date, `county_fips` from geocoder/ZIP-rule placement, `specialty_group` from `pri_spec`, `num_clinicians` a distinct-NPI count, `tract_geoid` explicitly NULL. No personal names, NPI, phone, coordinates, tract or block columns are written.

**P5 — Ledger anchors.** Manifest `total_gold = 800`; actual gold rows = 800. Manifest `years_processed = 1`; distinct gold years = `[2026]`.

## Shadow Recomputation

**R1 — Row ledger.** Lazy scan of `DAC_NationalDownloadableFile_2026-10-24.csv` returned `3,630,233` parsed rows, matching the manifest `bronze_rows`. Georgia rows (`State = GA`) = `100,548`. After the documented exclusions, the predicted gold cube is `160 places × 5 groups = 800` rows; actual gold = 800.

**R2 — Category tally.** Bronze Georgia `pri_spec` has exactly 89 distinct values. A manual specialty map (the four group lists + everything else to `all`) covers all 89; no bronze value is unmapped. Gold distinct `specialty_group` values = 5, equal to the contract enum.

**R3 — Metric totals.** Independently recomputed state/county cells were zero-filled to the full cube and compared to gold:

| specialty_group | recomputed Georgia | gold Georgia |
|-----------------|-------------------:|-------------:|
| all             | 48,845 | 48,845 |
| primary_care    | 6,673  | 6,673  |
| ob_gyn          | 1,101  | 1,101  |
| behavioral_health | 3,552 | 3,552 |
| np_pa           | 13,751 | 13,751 |

County `all` sum = 69,915 on both sides; full cube diff = 0 rows.

**R4 — Extremes reachability.** Gold/recomputed `num_clinicians` min = 0 (2 counties have no clinician), max = 48,845 (Georgia `all`). The 0 rows are supported by the complete-cube claim; the max is the statewide distinct-NPI count.

**R5 — Aggregate reconciliation.** Recomputed placement-method tallies match the manifest `per_year.by_method` exactly:

| method | rows (recomputed) | rows (manifest) |
|--------|------------------:|----------------:|
| geocoded_exact | 62,196 | 62,196 |
| geocoded_non_exact | 25,198 | 25,198 |
| zip_rule_after_no_match | 10,900 | 10,900 |
| zip_rule_after_tie | 477 | 477 |
| zip_rule_no_street | 371 | 371 |
| georgia_unplaced | 1,392 | 1,392 |
| matched_outside_georgia | 5 | 5 |
| not_georgia_zip | 9 | 9 |

Geocoded-county-vs-ZIP-rule: 8,336 addresses compared, 334 differ; 87,329 rows compared, 2,814 differ (manifest matches). Georgia row = 48,845 distinct clinicians; county rows sum to 69,915 because 15,092 clinicians list addresses in two or more counties. One clinician appears in two specialty groups.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | `year` is the calendar year of the snapshot pull date; the latest snapshot of each year is used. | manifest `snapshot_selection.used` + gold years | CONFIRMED | used `{2026: "DAC_NationalDownloadableFile_2026-10-24.csv"}`, gold years `[2026]` |
| C2 | docstring / contract | Grain is `year × county_fips × specialty_group` (`tract_geoid` always NULL). | P1 + P4 | CONFIRMED | grain `[year, county_fips, tract_geoid, specialty_group]`, duplicates 0; tract_geoid null count 800/800 |
| C3 | docstring / manifest | Gold is a zero-filled cube: 159 counties + Georgia row × 5 groups = 800 rows/year. | P5 | CONFIRMED | actual gold rows 800; complete_cube check passed |
| C4 | docstring | `num_clinicians` is a count of distinct NPIs per place × group. | R3 | CONFIRMED | cube diff 0; e.g. Georgia `all` = 48,845 distinct NPIs |
| C5 | docstring / contract | `specialty_group` values are exactly `all`, `primary_care`, `ob_gyn`, `behavioral_health`, `np_pa`. | P2 | CONFIRMED | gold values = contract enum = 5 values |
| C6 | docstring / manifest | All 89 Georgia `pri_spec` values are pinned; any unmapped value stops the run. | R2 | CONFIRMED | bronze distinct 89; all 89 are keys in the manifest `map_used`; `unmapped_count` 0 |
| C7 | docstring | Group specialties map: primary care (family practice, internal medicine, general practice, pediatric medicine, geriatric medicine), ob_gyn (OB/GYN), behavioral health (psychiatry + related mental-health specialties), np_pa (NPs and PAs). | R2 + R3 | CONFIRMED | manual map reproduced the same Georgia group totals as gold |
| C8 | docstring | Groups are a selection, not a partition; a clinician may count in two groups. | R3 + multi_group probe | CONFIRMED | 1 clinician in two groups; group totals match |
| C9 | docstring | A clinician may count in multiple counties; county rows do not sum to Georgia. | R3 + multi_county probe | CONFIRMED | 15,092 clinicians in 2+ counties; county sum 69,915 vs Georgia 48,845 |
| C10 | docstring | Placement: geocoded exact/non-exact in Georgia → geocoded county; match outside Georgia → excluded; no match/tie/no street → ZIP-rule county; still no county → Georgia unplaced if Georgia ZIP, else excluded. | R5 | CONFIRMED | method tallies match manifest exactly; 5 outside-Georgia + 9 not-Georgia-ZIP exclusions |
| C11 | docstring / contract | ZIP rule uses the Georgia county holding most of the ZCTA’s 2020 residents, not HRSA crosswalk. | manifest `zip_county_allocation` + R5 | CONFIRMED | 752 Georgia ZCTAs built from 2020 blocks; county-vs-ZIP diff 334 addresses |
| C12 | docstring / structure doc | 9,435 distinct Georgia practice addresses sent to the Geocoder. | geocoder response load | CONFIRMED | 9,435 response rows covering 9,435 unique `address_id`s |
| C13 | structure doc / manifest | Match rates by address: exact 6,576, non-exact 1,781, no match 1,000, tie 78 (before outside-Georgia exclusions). | geocoder `match` counts | CONFIRMED | Match 8,357, No_Match 1,000, Tie 78; exact/non-exact split reproduces group-specialty pins |
| C14 | manifest / PINNED_FACTS | Group specialty row/NPI pins (e.g., NURSE PRACTITIONER 17,344 rows / 9,595 NPIs). | Bronze `pri_spec` × NPI counts | CONFIRMED | all 16 pinned specialties reproduced exactly |
| C15 | contract / limitations | 86.9% of Georgia listings geocoded in 2026; 61.9% matched exactly. | R5 percentages | CONFIRMED | `(62,196 + 25,198) / 100,534 = 86.9%`; `62,196 / 100,534 = 61.9%` |
| C16 | contract / limitations | 1,392 listings (1.4%) are Georgia-unplaced; 1,139 clinicians are counted only in the Georgia row. | R5 + multi_county probe | CONFIRMED | georgia_unplaced rows 1,392; clinicians_only_in_state_row 1,139 |
| C17 | contract / limitations | 14 listings recorded as Georgia but matched/placed outside Georgia are left out. | R5 | CONFIRMED | matched_outside_georgia 5 + not_georgia_zip 9 = 14 |
| C18 | contract | `num_clinicians` is `unit: count`, never NULL, zero is real. | P3 + P5 + metric stats | CONFIRMED | null count 0; min 0; max 48,845; validation `counts_never_null` passed |
| C19 | contract | `county_fips` and `specialty_group` are `non_additive`. | R3 + P5 | CONFIRMED | multi-county/multi-group clinicians exist; cube totals verified |
| C20 | docstring | Personal data (names, NPI, addresses, coordinates, tract/block) stay out of gold. | P4 | CONFIRMED | gold columns contain only year, geography keys, specialty_group and the count |
| C21 | manifest / validation | All contract quality checks and FK integrity pass. | `_validation.json` | CONFIRMED | `passed: true`, 22 pass / 0 fail / 0 warn; all 159 county FKs resolve |
| C22 | manifest | Read-loss and filtered-row events are acknowledged; no unanalyzed loss. | Phase 0 preconditions | CONFIRMED | `read_loss: 0`; filtered reasons documented in manifest |

## Code Findings

No claims were refuted, so this section covers only the silent-failure constructs required by Phase 5.

- **`bad_npi` regex with `fill_null(False)`** (`read_georgia_rows`): if `NPI` were NULL it would not be flagged as bad, but the combined error condition also checks `pri_spec` nulls and the bronze has no NULL NPIs. Verified safe for this release; no action needed.
- **`replace_strict(SPECIALTY_MAP)`** (`map_specialty`): no `default` argument, so an unknown specialty would raise. The code explicitly computes `unknown` values first and raises if any exist. All 89 Georgia values are present in the map. Verified safe.
- **Left joins in `place_rows`** (`rows.join(geo, how="left")` then `join(by_zip, how="left")`): both joins preserve all Georgia rows. The function immediately checks for rows with a street but no geocode and raises if any exist. Key types are both Utf8. Verified safe.
- **`fill_null(0)` in `build_cube`** applied to `num_clinicians`: correct because the contract declares `zero_is_real=True` and CMS suppresses nothing; a missing cell means zero clinicians in that county/group.
- **`replace_strict(order)` in sort**: `order` is built from `GROUP_VALUES`, so every group has a mapping. Verified safe.
- **No `strict=False` casts, `coalesce` defaults, or `pl.lit(None)` conditional fallbacks** appear in the transform outside shared utilities that the validator already checked.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Schema hash: `76cbfb0504b250d0cff4f0228714782573069613a1d83a232cca2bd8c12187ce`.
- `_validation.json`: 22 checks passed, 0 failed, 0 warnings.
- The 866 MB national CSV was read with a lazy `scan_csv` selecting only `NPI`, `pri_spec`, `State`, `ZIP Code`, `adr_ln_1` and `City/Town`, with the `State = GA` filter pushed down.
- One malformed ZIP (`3033830ND`) normalizes to NULL and is correctly excluded by the Georgia-ZIP test, consistent with the manifest’s `not_georgia_zip` count.
- No other review files were read before this report was finalized.