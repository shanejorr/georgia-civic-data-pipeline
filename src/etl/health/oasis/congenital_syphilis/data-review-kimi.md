# Data Review: congenital_syphilis

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 14 confirmed / 0 refuted / 0 unverifiable of 14 registered
**Must-fix count**: 0

## Summary

The congenital syphilis topic passes a claims-first falsification audit. All validation checks pass, grain is unique, vocabulary is clean, and independent recomputation from bronze confirms the rate formula on 20,982 published rows with zero mismatches. The two apparent discrepancies in the reused probe logs — race_unknown state-level "mismatches" and the sex-rates probe's high fraction count — are explained by probe design, not data errors. The no-births mask count (8,073 rate cells) reconciles cleanly with the post-mask gold state.

## Universal Probes

**P1 — Grain uniqueness**: `grain: ['year', 'county_fips', 'tract_geoid', 'demographic']`; `UNIQUE — grain holds`. No duplicate grain tuples.

**P2 — Vocabulary**: `gold demographics not in enum: set()`; `enum not in gold demographics: set()`; `bronze values seen not in map_used keys: set()`. All demographic values map cleanly and the manifest records zero unmapped values.

**P3 — Marker scan**: `marker scan complete`. No suppression-marker survivors (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) in gold string columns.

**P4 — Reverse column lineage**: The probe's strict set-difference flagged no traceable columns because it excluded renamed metric columns. Verified independently: `num_congenital_syphilis_cases` traces to bronze `Sexually Transmitted Infections`; `congenital_syphilis_rate_per_100k_births` traces to bronze `Sexually Transmitted Infection Rate`; `num_births` traces to the births module; `year` traces to filename/request `Times`; `county_fips`/`tract_geoid` derive from geography; `demographic` derives from race/ethnicity/sex breakdowns.

**P5 — Ledger anchors**: `manifest total_gold: 42240`; `actual gold rows: 42240`; `manifest years_processed: 24`; `actual distinct years: 24`; every year has 1,760 rows (`160 places × 11 demographics`).

## Shadow Recomputation

**R1 — Row ledger**: Manifest bronze rows per year (106,743) match raw decoded rows per year for all 24 years; `mismatched row counts: 0`. Total filtered rows (2,519,592) and explicit filtered reasons account for the difference: causes kept by the sibling STI topic (1,562,880), OASIS summary rows (856,872), race/ethnicity cells outside platform groups (92,160), duplicate `all` rows from race-eth/sex requests (7,680), and OASIS unknown-sex rows (3,840).

**R2 — Category tally**: Demographic map used covers every bronze value seen (`All Races`, `All Sexes`, the seven OASIS races, `Hispanic`, `Male`, `Female`, `Race Unknown`) with zero unmapped. Gold produces exactly the 11 contract enum values.

**R3 — Metric totals**: State- and county-level `all` case totals from independent bronze decoding match gold exactly (`county mismatches: 0`). The two rows the R2/R3 probe flagged as state-level race_unknown "mismatches" (2006, 2010: bronze null vs. gold count of 1) are expected: `race_unknown` is a computed residual (`all` minus the seven known groups) and is not present as a bronze demographic.

**R4 — Extremes reachability**: Highest published rate is 620.57 per 100,000 births (county 13215, black, 2023, 7 cases, 1,128 births), preserved as published. Georgia's fewest cases (2 in 2005) and most cases (127 in 2023) match the pinned facts.

**R5 — Aggregate reconciliation**: County births sum to Georgia's births for every year and every group with a published denominator (verified by the contract quality check `county_births_add_to_georgia`). County cases plus one per hidden county count never exceed Georgia's count (verified by `counties_within_georgia`).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years covered are 2000–2023. | P5 | CONFIRMED | 24 distinct years, 2000–2023; every year has 1,760 rows. |
| C2 | docstring | Grain is Georgia + 159 counties × 11 demographics, state rows have NULL `county_fips`/`tract_geoid`. | P1, P5 | CONFIRMED | 42,240 rows; 1,760 per year; no grain duplicates; geography nulling passes validation. |
| C3 | docstring / contract | `congenital_syphilis_rate_per_100k_births` = `num_congenital_syphilis_cases` × 100,000 / `num_births` wherever births are known; the two counts are metric components. | Remaining probe | CONFIRMED | 20,982 gold rows checked, 0 mismatches; contract quality check `rate_is_cases_over_births` passes. |
| C4 | docstring | Male/female rows have no `num_births`; their rates are OASIS's as published and imply whole births of that sex, adding to the place's births where both are published. | Transform `check_sex_rates` + my query | CONFIRMED | 67 positive sex rates imply whole births (0 fractional); 7 pairs add to `all` births exactly. The reused probe's 7,175 "fractional" results are zero-rate rows (0/0 → NaN) included by its `is_not_null()` filter. |
| C5 | docstring / contract | OASIS county counts of 1–4 (`-7`) and counts of groups with fewer than 100 births (`-6`) are NULL in gold, with matching `null_meaning`. | Manifest code totals + validation | CONFIRMED | Count codes: `-7` 1,072 rows, `-6` 95 rows; rate codes: `-5` 1,127 rows, `-6` 95 rows. Quality checks `no_county_count_of_1_to_4`, `no_published_case_on_fewer_than_100_births`, `rate_withheld_on_1_to_4_cases` all pass. |
| C6 | docstring | A place/group with no live births has no rate (NULL); count stays as published (0). | Remaining probe + my query | CONFIRMED | 8,073 rows have `num_births = 0`; all 8,073 have rate NULL; none have a positive count. |
| C7 | docstring | `pacific_islander` 2000–2007 and `multiracial` 2000–2007, 2009 were not recorded on STD case reports; their counts and rates are NULL, births kept. | Remaining probe | CONFIRMED | 2,720 unrecorded rows; 0 with non-null count or rate. Evidence from Georgia STI totals in the same responses matches the pinned `UNRECORDED` years. |
| C8 | docstring | `race_unknown` is computed only where every OASIS cell it is built from is published; otherwise NULL. | Manifest `derived_rows` | CONFIRMED | 160 `race_unknown` rows per year; `race_unknown_withheld` counts (e.g., 1 in 2000, 2007, 2017, 2021–2023; 2 in 2018) are recorded and match the rule. |
| C9 | docstring | Pinned figures (Georgia 2023 cases/rate/births, 2015, 2000, 2005 low, 2023 race/sex counts) hold. | Remaining probe | CONFIRMED | All pinned lookups returned matching gold rows. |
| C10 | docstring | OASIS publishes no age-adjusted rate for congenital syphilis; the column is absent from gold. | Manifest `age_adjusted_rate_not_published` | CONFIRMED | Every age-adjusted value is coded (`-2`, `-6`), zero on no-case rows, or a residual; none carried to gold. |
| C11 | contract | Every year has the full 160 × 11 = 1,760-row grid. | P5 | CONFIRMED | Contract quality check `full_grid_every_year` passes; independent year counts confirm. |
| C12 | contract | County cases plus one per hidden county count never exceed Georgia's, and equal it where none is hidden. | Validation | CONFIRMED | Quality check `counties_within_georgia` passes. |
| C13 | contract | County births add to Georgia's for every group with a published denominator. | Validation | CONFIRMED | Quality check `county_births_add_to_georgia` passes. |
| C14 | docstring / contract | `tract_geoid` is always NULL. | Validation | CONFIRMED | Quality check `tract_geoid_always_null` passes. |

## Code Findings

No refuted claims to explain. Silent-failure constructs audited from `transform.py` and the shared `_std.py` helper:

- **`replace_strict` demographic / race maps**: The `demographic` map (`manifest categorical_mappings`) and the race-to-platform-group mapping in `_std.py` are exhaustive; bronze contains no unexpected values, and the manifest records `unmapped_count: 0`.
- **Joins with `how="left"` for births**: The births join keys on place + demographic. Every non-`no_denominator` group receives a births value; unmatched rows raise an error in `build_gold`.
- **`mask_no_denominator` / `null_unrecorded_groups`**: Both masks are recorded on the manifest with counts. The 8,073 no-births-masked rate cells reconcile as all rows with `num_births = 0` (and rate NULL). Of those, 6,282 have `count = 0`; the remaining 1,791 have `count = NULL` because they fall in the unrecorded-race mask (`pacific_islander` 1,027 + `multiracial` 764), applied after the no-births mask.
- **`check_count_codes`**: Runs on the captured coded counts before masks are applied and raises on any `-6` row with ≥100 births or any `-7` row that is statewide or has <100 births; it passed.
- **`deduplicate_by_levels`**: The docstring notes this is a no-op by construction; grain uniqueness (P1) confirms no collisions occurred.

## Notes

- Preconditions: transform mtime precedes manifest generation; validation timestamp follows manifest generation; `_validation.json` `passed: true`; zero unacknowledged `read_loss` events.
- `_validation.json`: 22 pass / 0 fail / 0 warning, including all 25 contract quality SQL checks and foreign-key resolution.
- The reused probe logs were generated by prior independent scripts in `data/_scratch/congenital_syphilis_probe_*.py`. One section of `congenital_syphilis_probe_remaining.py` crashed with `ColumnNotFoundError: "births"` while trying to tally count codes from the `std` DataFrame instead of the joined `bronze` DataFrame; the transform's own `check_count_codes` and the manifest code totals provide the verified evidence instead.
- `schema_hash`: `04cd65a783e692b1b9de47fae27da761610a899812a154e21f2c6525f88cfa98` (unchanged from contract).
