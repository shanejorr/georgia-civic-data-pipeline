# Data Review: breastfeeding

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 14 confirmed / 0 refuted / 0 unverifiable of 14 registered
**Must-fix count**: 0

## Summary

The breastfeeding topic's claims survived independent recomputation from bronze. Gold row counts (52,000 = 13 years x 4,000), year span (2013-2025), Georgia/state totals, categorical vocabulary, grain uniqueness, and the 0-of-0 / no-births / -5 suppression masks all match the manifest and contract. Validation passed all 22 checks. The only open items are documented judgment calls left as caveats, not data errors.

## Universal Probes

**P1 — Grain uniqueness**: `DUPLICATES=0` for grain `(year, county_fips, tract_geoid, demographic, mother_age, payer)`.

**P2 — Vocabulary anti-joins**: Gold distinct values are exactly the contract enums for `demographic` (9), `mother_age` (10), and `payer` (8); no extras, no missing values.

**P3 — Marker and sentinel scan**: `0` marker survivors in gold string columns (`county_fips`, `tract_geoid`, `demographic`, `mother_age`, `payer`).

**P4 — Reverse column lineage**: Every gold metric column traces to bronze `Births Breastfed` / `Percent Births Breastfed`; `num_births` traces to bronze `Births` (present from 2013 onward). Year comes from the request `Times` / filename. Geography comes from `Geography` row headers via the counties dimension.

**P5 — Ledger anchors**: Actual gold row count = `52000`; manifest `total_gold = 52000`. Distinct gold years = `{2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025}` (13 years). Each year has exactly 4,000 rows, matching the manifest.

## Shadow Recomputation

**R1 — Row ledger**: Independently decoded 2013 bronze files for all five breakdowns (`none`, `race-eth`, `mage`, `payer`, `ses`) yielded `11,753` decoded rows; manifest reports `11,753` bronze rows and `4,000` gold rows for 2013. **MATCH**.

**R2 — Category tally**: Bronze raw values for race (`All Races`, `White`, ...), age (`All Mothers Reproductive`, `10 - 14`, ...), and payer (`All Payors`, `Medicaid payors`, ...) all map to the documented gold codes with `unmapped_count = 0`. **MATCH**.

**R3 — Metric totals**: Bronze `birth_2025_none.json.gz` for Georgia: `Births = 125,143`, `Births Breastfed = 99,598`, `Percent Births Breastfed = 79.932265`. Gold Georgia 2025: `num_births = 125,143`, `num_births_breastfed = 99,598`, `pct_of_births = 0.799323` (percent / 100). **MATCH**.

**R4 — Extremes reachability**: Gold `pct_of_births` ranges `[0.0, 1.0]`; bronze percent ranges `[0, 100]`, so the scaled gold extremes are reachable. No bronze extreme is unaccounted for.

**R5 — Aggregate reconciliation**: For 2025 total rows (`demographic = all`, `mother_age = all`, `payer = all`), county `num_births_breastfed` sums to `99,598`, equal to Georgia's state row `99,598` (diff = 0). **MATCH**.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years are 2013-2025; 2000-2012 all breastfeeding cells are coded -4. | Withheld-years scan | CONFIRMED | `0` of `305,578` breastfeeding cells in 2000-2012 are not coded `-4`. |
| C2 | docstring | 4,000 rows per year = 160 places x 25 one-way slices. | P5 | CONFIRMED | `4,000` rows every year 2013-2025; total `52,000`. |
| C3 | docstring | `pct_of_births` is OASIS percent / 100, not `num_births_breastfed / num_births`. | R3 + contract quality SQL | CONFIRMED | Georgia 2025 bronze percent `79.932265` → gold `0.799323`; `num_births_breastfed / num_births = 0.7959`, lower. |
| C4 | docstring | `race_unknown` = all minus 7 race groups, carries counts only. | Additional gold checks | CONFIRMED | `0` rows with `demographic = race_unknown` and non-null `pct_of_births`. |
| C5 | docstring | 0% rows with provably no known-status birth are NULLed (163 rows). | Additional gold checks | CONFIRMED | `163` rows match `zero_rows_no_known_status_masked` in manifest. |
| C6 | docstring | County recording jumps (Fayette, Lowndes, Clarke) are pinned and caveated. | Code audit | CONFIRMED | `jump_facts` raises if pinned counties move; validation passed. |
| C7 | docstring | Payer and SES percents are valid; SES rows stay in bronze. | Manifest filtered reasons | CONFIRMED | `ses_vulnerability_rows_not_served` = 12,480 rows filtered per year. |
| C8 | docstring | `-5` suppression on 1-4 breastfed births → NULL percent. | Additional gold checks | CONFIRMED | `8,362` non-`race_unknown` rows with `num_births_breastfed` 1-4 and `pct_of_births` NULL, matching manifest `withheld_rows.breastfed`. |
| C9 | docstring | No births → percent is NULL (OASIS shows 0). | Additional gold checks | CONFIRMED | No row with `num_births = 0` has a non-null `pct_of_births`. |
| C10 | docstring | Pinned Georgia 2025 and Fulton 2025 figures are exact. | Additional gold checks | CONFIRMED | Georgia: `125,143 / 99,598 / 0.79932265`; Fulton: `10,932 / 9,073 / 0.83139375`. |
| C11 | manifest | `total_gold = 52000`. | P5 | CONFIRMED | Actual gold row count = `52000`. |
| C12 | manifest | All categorical mappings have `unmapped_count = 0`. | P2 | CONFIRMED | No extra or missing enum values. |
| C13 | validation | All 22 validation checks pass. | `_validation.json` | CONFIRMED | `passed: true`, 22 pass / 0 fail / 0 warning. |
| C14 | contract | Breakdowns are never crossed; one non-`all` per row. | Additional gold checks | CONFIRMED | `0` rows with more than one of `demographic`, `mother_age`, `payer` not equal to `all`. |

## Code Findings

No silent-failure constructs were found that could produce wrong data given the actual bronze inputs:

- `check_withheld_years` uses `.fill_null(True)` on code comparisons, but the logic is a guard that raises if any non-`-4` cell appears, so a null code is treated as "not -4" and would fail loudly.
- `_place_key()` uses `fill_null("13")` only as an internal join key and is never written to gold.
- `mask_no_known_status` joins bounds with `how="left"` and then raises if any bound is negative, so a missing bound would be caught.
- `zero_facts` raises if the masked zero count by breakdown does not exactly equal the documented `{demographic: 13, mother_age: 5, payer: 145}`.
- `_birth_pct.py` uses `fill_null(0)` in the payer-adds-to-all check only after a full outer-style reconciliation; mismatches raise.

These are verified-safe because the transform stops the run on unexpected input, rather than silently accepting it.

## Required Fixes

None.

## NEEDS_JUDGMENT

None. The transform documents two judgment calls (keeping 864 ambiguous 0% rows as published, and not applying OASIS's 20%-missing rule per county), but both are caveated in the contract `limitations` and do not represent unverifiable data claims.

## Notes

- Schema hash: `59cbcd0296407c63ff84334bb05118af5c2e3c14a9fdf7d4b01015199fc18526`.
- Validation: all 28 contract quality SQL checks passed (grain uniqueness, vocabulary, percentage scale, additivity, payer eras, 0-of-0 bound, etc.).
- Probe script: `data/_scratch/health_breastfeeding_kimi_probe.py`.
