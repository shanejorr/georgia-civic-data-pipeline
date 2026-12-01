# Data Review: h1b_lca_positions

> **Focused review of the 2026-09-26/27 address-placement change only.** In scope: the street-line parser (`read_street_line`, `street_parts`, `geocoder_street`) and the 534 new geocode rows it needed; the second pin standard `ADDRESS_SITE_PINS` (Qcells, CNN Center, Omni at CNN Center, Emory University Hospital); the new landmark `ADDRESS_COUNTY_PINS` (6655 Town Square, 2900 Westside Pkwy, 1001 Garden View Dr NE, 40 Technology Pkwy S, 1932 Wynnton Rd); the re-pinned `EXPECTED_*` constants; and the manifest and contract bookkeeping that goes with them. The previous full and focused reviews are in git history (`git log -- src/etl/immigration/dol_oflc/h1b_lca_positions/data-review-claude.md`) and are not repeated here.

**Date**: 2026-09-27
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES (1 LOW, wording in `transform.py` only; no data fix, the gold is correct)

## Summary

The gold is correct. Compared with the approved gold (`eb34294f…`, the `topic-status.yaml` baseline), 44 county-year rows changed and nothing else did. No state row changed, no row was added or removed, and `schema_hash` is unchanged. DOL's published Georgia totals are still met exactly, and FY2025's county rows now sum to 15 applications and 78 positions fewer than the state row (before: 19 and 82). I rebuilt the gold in memory from the current code and it matches the parquet in every cell. I also re-derived all 44 changed cells from the 211 LCAs whose final county moved, with 0 mismatches.

The newly certain matches hold up:

- **Parser moves.** All 150 parser-driven county moves read the right house number.
- **Distance-only moves.** 66 of the moves rest on distance alone. I checked 40 of those rows (11 of 33 addresses) against the destination county's own address points or parcels, and every one confirms. The rest are corroborated by ZIP population share or by property records.
- **Ranges, lists and prefixes.** The parser never produced a certain match from a range, a list, a bare suite, or a line with a relational prefix (C/O, NEAR, OFF, PO BOX…).
- **Pins.** The site pins and new address pins move exactly the rows the change describes. Their manifest bookkeeping (`site_pinned*`, the `evidence` field of `pinned_by_year_county`) reconciles by year.
- **Served text.** Every number in the served `limitations` and `county_fips` description matches the manifest.

One LOW fix: in `transform.py`, the `zip_county_agreement` "truth" string and the module docstring still describe only `ADDRESS_COUNTY_PINS` (Fix 1). There are also some non-blocking notes on latent parser misreads that affect no row today. v1 parity: N/A (immigration has no v1 baseline).

## Manifest Verification

**Preconditions.**

- `transform.py` mtime 04:15:40Z is older than the manifest `generated_at` 04:17:45.18Z, and `_validation.json` (04:17:45.50Z) is not older.
- `_validation.json` shows `passed: true`, 22/22 pass, 0 warnings.
- No `read_loss` section.
- `_oflc_shared.py` was modified at 04:26:14Z, after the run. I diffed it against the version the run used: the change is a `ruff format` re-wrap of two expressions (`_read_block`'s `all(...)` and the `_SITE_PIN_COUNTY` comprehension), with no semantic change. My reproduction ran on the pre-format code, and its gold equals the parquet.

**What changed in the manifest.** `categorical_mappings` (unmapped 0 for `case_status`, `occupation_group`, `visa_class`), `row_counts` and `files_processed` are identical to the pre-change manifest, so Steps 2a–2f carry over unchanged. The only differences are:

- `metric_stats`: the FY2025 means only, from 4 more LCAs in county rows.
- `reclassified`.
- The notes `address_placement`, `county_overrides`, `zip_recovery`, `zip_county_agreement` and `unplaced_state_only`.

**`address_placement.totals`, before → after:**

| Field | Before | After | Explained by | Status |
|---|---|---|---|---|
| `certain` | 102,453 | 105,122 | +2,584 parser rows made certain, +76 formerly pinned rows (now `exact_match`), +9 formerly pin-confirmed rows (now `exact_match`) | PASS |
| `overridden` | 9,362 | 9,589 | +150 parser, +77 pins (74 at new pin keys, 3 at old keys now reached, below) | PASS |
| `placed` | 2,690 | 2,838 | +42 parser, +106 pins | PASS |
| `confirmed` | 95,373 | 99,817 | +2,381 parser, +2,063 pins | PASS |
| `disputed` | 566 | 577 | +11 parser (all kept DOL's county) | PASS |
| `uncertain` | 34,939 | 30,109 | −4,830 | PASS |
| `pinned` (moved / filled / agrees) | 5,526 (2,036 / 93 / 3,397) | 7,687 (2,037 / 199 / 5,451) | moved 2,036 − 76 now geocoded + 77; agrees 3,397 − 9 + 2,063; filled 93 + 106 | PASS |
| `site_pinned` (moved / filled / agrees) | n/a | 370 (26 / 5 / 339) | Qcells 70, CNN / Omni 32, Emory 268 | PASS |
| `overridden_by_corroboration` | pin 2,036; records 871; distance 4,002; zip 192; both 2,261 | pin 2,011; site 26; records 878; distance 4,144; zip 195; both 2,335 | pin 2,036 − 76 + 48 + 3 = 2,011; records +7 (4080 McGinnis Ferry parser rows); geocoded buckets +150 parser and +76 ex-pins | PASS |
| `disputed_far_but_zip_rules_out_address_county` | 0 | 2 | "1465B Sullivan Road", 30337 (FY2020, FY2025): the geocode is in Clayton, 1,981 m from Fulton, but Clayton holds none of 30337 | PASS |

**Status transitions**, from the stage frames (pre-change `stage_base`, current-code reproduction `stage_now`). Status and reason agree row for row with `stage_final`.

- Pre-change → current: uncertain → confirmed 4,444, → overridden 227, → placed 148, → disputed 11. No other status changed.
- Rows that kept their status but changed reason (76 pinned→exact, 64 verified→exact, and others) all kept the same county. The pin-drift stop did not fire, so every re-geocoded pin address agrees with its pin.

**Attribution check.** The transform comment says the parser settled 2,584 LCAs (2,381 / 150 / 42 / 11) and the pins 2,246 (2,063 / 106 / 77). Both totals reproduce, but 3 of the 77 pin moves and 1 of the 2,063 pin confirmations are at pre-existing pins that the parser newly reaches:

- "5445 McGinnis village Pl, Ste106" (glued suite now cut).
- "910 Deerfield Crossing Dr, Apartment 11309" and "910, Deerfield Crossing Drive, Apartment 8107" (APARTMENT is now a unit word).
- "Cox Communications - 6205-B Peachtree Dunwoody Rd" (a confirmation).

The new pin keys account for 74 moves, 106 placements and 2,062 confirmations.

This is cosmetic (see Notes).

**`by_year` vs `EXPECTED_ADDRESS_PLACEMENT` / `EXPECTED_COUNTY_OVERRIDES` / `EXPECTED_ZIP_RECOVERY`.** The reproduction passed all three asserts:

- Address placement: FY2020 (1,227, 1, 14,271, 56, 4,059) … FY2026 (823, 0, 10,974, 69, 3,540).
- ZIP overrides and known conflicts: 88 / 388.
- FY2025 ZIP recovery: (3,673, 2,837, 821, 15).

The 23 ZIP overrides that dropped out are all now address-settled to the same county the ZIP rule gave (19 `exact_match`, 4 verified), which is independent agreement. The 55 known conflicts that dropped out are all now address-settled, and 0 were added. One of them is a site-pin confirmation: DOL's DeKalb for a "1364 Clifton Rd NE" row with a ZIP typo.

**`pinned_by_year_county`.** It sums to 7,687 rows (address_records 7,317, site_parcel 370) and 9,513 positions. For every year, the rows equal `pinned` and `site_pinned`, the rows with a stated county different from the pinned one equal `pinned_moved`, and the rows with a NULL stated county equal `pinned_filled`.

**`reclassified`.** The non-pin geocoder overrides per year are 1,002 / 888 / 1,334 / 1,263 / 1,415 / 970 / 680, summing to 7,552 as served. The pin reason text now names both standards.

**New pins, row by row (this topic):**

| Pin (standard) | Moved | Placed | Confirmed | Note |
|---|---|---|---|---|
| 100 Qcells Pkwy 30184 + 2 spellings (site) | 14 (White 13311 → Bartow, FY2025) | 1 | 55 | White County holds none of 30184; the city of White is in Bartow |
| 1 CNN Center 30303 (site) | 6 (Cobb → Fulton, FY2021) | 0 | 24 | |
| 100 CNN Center 30303 / 30313 (site) | 0 | 0 | 2 | |
| 1364 Clifton Rd NE 30322 + 3 ZIP typos (site) | 6 (Fulton → DeKalb) | 4 | 258 | |
| 6655 Town Square 30005 + ZIP typos 30004 / 30009 / 30055 + 3 spellings (address) | 23 (Fulton → Forsyth) | 0 | 3 | Every ZIP-typo row's city is Alpharetta; 1,090 other rows already geocode certain to Forsyth |
| 2900 Westside Pkwy 30004 (+30008 typo, 6 spellings) (address) | 5 (3 Forsyth, 1 Douglas, 1 Cobb → Fulton) | 97 (FY2025) | 1,573 | Every row's city is Alpharetta |
| 1001 Garden View Dr NE 30319 (address) | 11 (DeKalb → Fulton) | 0 | 7 | Plus 2 in secondary worksites = the 13 in the brief |
| 40 Technology Pkwy S / Park S 30092 (address) | 9 ("40 Technology Park", Fulton → Gwinnett) | 0 | 36 | A certain "40 Technology Pkwy" geocode is in Gwinnett too |
| 1932 Wynnton Rd 31999 (+ "Wynton") (address) | 0 | 4 (FY2025, previously unplaceable) | 104 | |

Totals: 74 moved, 106 placed, 2,062 confirmed. The transform comment's placement split is exact: 97 at Westside, 4 at Wynnton, 4 at Clifton, 1 at Qcells.

**Row counts.** `total_gold` is 2,583 (369 per year), equal to the parquet row count and unchanged.

## Column Coverage

No column was added, removed or renamed. `schema_hash` is `6341ee75503f52d3c05c2818ecbb4ceb4000dcb82cf205853bc30bae173b4128` (unchanged), and `version` is 1.0.0 (correct: only prose and quality-check values changed). The geocode file still reaches gold only through `county_fips`.

Contract prose fidelity, checked against the manifest. Every served number matches:

- 105,122 certain (74%); 94,366 confirm DOL.
- 7,552 geocoder overrides (11,053 positions; 1,002 / 888 / 1,334 / 1,263 / 1,415 / 970 / 680).
- 878 records-confirmed overrides and 12 quadrant overrides.
- 2,639 blanks filled (3,063 positions).
- 577 disputed (595 positions), including the 2 far rows.
- 6 excluded (5 positions).
- 7,687 pinned (9,513 positions): 370 site; 2,037 moved (2,934 positions), 199 filled, 5,451 confirmed.
- 88 ZIP overrides (95 positions) in 30 ZIPs (25 wholly inside the new county, 5 at 99% or more).
- 388 known conflicts (444 positions): 79 split ZIP, 137 city does not match the ZIP, 172 city on both sides.
- 3,676 LCAs with no usable county: 2,838 placed by address, 823 by ZIP (305 in straddling ZIPs).
- ZIP-agreement rates 91.6% / 90.2% / 91.2%.
- 15 unplaced (78 / 78 positions), with the 9-ZIP list (31999 correctly dropped).

The FY2025 value in the contract quality check is (78, 78, 15), and the check passes. The bronze doc's geocode-file claims also hold:

- 32,919 rows (32,385 geocoded 2026-09-24, 534 geocoded 2026-09-26).
- 1,251 old rows unused.
- Match counts Exact 18,565 / Non_Exact 8,978 / No_Match 5,105 / Tie 271.
- 64 `ADDRESS_COUNTY_PINS` and 10 `ADDRESS_SITE_PINS` entries.
- The file's SHA-256 `f6e4b8dd…` equals the checksum row in both the structure doc and `_provenance.md`.

## Value-Level Spot Checks

**Parser: house-number selection** (`read_street_line` over all 37,628 distinct H-1B Georgia worksite lines):

- **Skipped leading numbers.** 128 lines read a house number that is not the line's first number, apart from a unit letter such as "1365B". I read every one. Where the status changed, each is an organization or site code with a digit, a unit block, a list marker or a ZIP prefix, and the number read is the real house number. Examples: "OMA4 LLC 2450 ATLANTA HWY" → 2450 (54 LCAs), "JVW1, 1505 Windward Concourse" → 1505, "A-1 Consulting, Inc., 11950 Jones Bridge Road" → 11950, "Suite 100, 3 Ravinia Drive Northeast" → 3, " 7th & 8th Floor, 100 Galleria Pkwy SE" → 100, "Paine College 1235 15 st" → 1235 on 15 ST. Only one line in the whole bronze reads wrongly: "ATL20 21 1435 Hwy 54 W" → 21. It stays uncertain (Notes).
- **Ranges and lists.** 72 lines open with a range or list:
  - Every "-", "&", "/" and comma form (for example "300-700 NORTH POINT PKWY", "1 & 3 Edison Drive", "1110 - 400 Galleria Pkwy SE", "2900-2950 WESTSIDE PKWY", "6305/6325 PEACHTREE DUNWOODY RD") reads no house number.
  - The "AND" form (for example "1525 and 1505 Windward Concourse", 994 LCAs) reads 1525 with the street "AND 1505 WINDWARD CONCOURSE". That street can never equal a matched street, so every one stays `matched_street_differs` / `matched_zip_differs`. They are sent to the geocoder unchanged, and none changed status.
- **Relational prefixes.** 29 lines have C/O, NEAR, OFF, BOX, MILES and the like before the first digit. None reads a house number. "Wework c/o Edifecs 3280 Peachtree Rd NE" and "P.O. BOX 7230622997 COBB PKWY" both stay uncertain. The only one certain today, "C/o 1430 Marvin Griffin Road", was already an exact geocode before the change.
- **Second number in the street.** Among the rows that became certain, one line has a second bare number inside the street core: "Paine College 1235 15 st", a numbered street, which is correct.

**Parser-driven county moves (150 LCAs, 80 addresses).** By corroboration: 74 zip + distance, 66 distance only, 7 property records (4080 McGinnis Ferry Rd, an existing confirmation), 3 zip only. I checked the distance-only moves in the destination county's own records (request log in Notes):

| Address (moves) | DOL → address county, distance | County record | Verdict |
|---|---|---|---|
| 1740 Grassland Pkwy 30004 (13) | Fulton → Forsyth, 842 m | Forsyth address points 1740 Grassland Pkwy BLDG 100–400 (PIN 018 362 / 344 / 356 / 349); no 1740 Grassland in Fulton's parcels | MATCH |
| 5975 Shiloh Rd 30005 (11) | Fulton → Forsyth, 2,288 m | Forsyth 5975 Shiloh Rd STE 104–109 (PIN 087 600–604) | MATCH |
| 3965 Johns Creek Ct 30024 (5) | Gwinnett → Forsyth, 3,834 m | Forsyth 3965 Johns Creek Ct (PIN 140 046) | MATCH |
| 1055 Poppy Pointe 30004 (2) | Fulton → Forsyth, 685 m | Forsyth 1055 Poppy Pte (PIN 021 941) | MATCH |
| 8650 Halford Way 30107 (2) | Cherokee → Forsyth, 3,016 m | Forsyth 8650 Halford Way (PIN 026 342) | MATCH |
| 1815 Brushfoot Trl 30024 (2) | Gwinnett → Forsyth, 1,602 m | Forsyth 1815 Brushfoot Trl (PIN 204 332) | MATCH |
| 440 Walden Glen Ln 30004 (1) | Fulton → Forsyth, 571 m | Forsyth 440 Walden Glen Ln (PIN 021 811) | MATCH |
| 50 Venue Way 30005 (1) | Fulton → Forsyth, 1,257 m | Forsyth 50 Venue Way (PIN 043 085) | MATCH |
| 6005 State Bridge Rd 30097 (2) | Gwinnett → Fulton, 647 m | Fulton parcel 11 094003300225 (6005 State Bridge Rd) | MATCH |
| 6115 Abbotts Bridge Rd 30097 (1) | Gwinnett → Fulton, 2,674 m | Fulton parcel 11 090003210240 | MATCH |
| 115 Addison Ln 30005 (1) | Forsyth → Fulton, 2,905 m | Fulton parcel 22 331110780205 ("115 Addison Ct"); no 115 Addison in Forsyth's address points | MATCH |

That covers 40 of the 66 distance-only rows. I also checked "4599 Salmo Dr NE" 30075 (Fulton → Cobb, 1,046 m), for which Fulton's parcels hold no Salmo street at all.

The ZIP-corroborated moves are the expected kinds:

- Cumberland/Galleria 30339 (Fulton → Cobb; Fulton holds 2.9% of the ZIP).
- Perimeter/Hammond 30346 (Fulton → DeKalb; 0%).
- Cumming 30040/30041 (Fulton → Forsyth; 0%).
- Midtown lines with an impossible county: "740W Peachtree St NW" (Gwinnett or Forsyth → Fulton), "Pershing Point Plaza 1375 Peachtree St NE" (Forsyth → Fulton).
- "189A SAMS STREET" 30030 (Decatur County → DeKalb, 300 km).

**Parser-driven placements (42 FY2025 blanks)** are all exact or street-verified matches that make sense on the map. Examples: GSU's Park Place / Decatur St lines → Fulton, "1365B Clifton Rd NE" → DeKalb, "235Greencastle Rd" Tyrone → Fayette, "Augusta University, 1120 15th Street" → Richmond.

**Pin evidence, re-read today in county records:**

- Fulton address point "1001 Garden View Dr NE", Atlanta 30319, is on parcel `17 0009  LL0121` (1020 Lenox Park Blvd NE, owner Post Apartment Homes). Fulton has no Garden View parcel address. The geocoder puts the "Garden View Dr NE and Lenox Park Blvd NE" intersection in Fulton.
- Fulton address point "2900 Westside Pkwy", Alpharetta 30004, is on parcel `22 529011850338` (12525 Innovation Way, Development Authority of Alpharetta).

Both match the pin comments. I did not re-query the site pins' parcels: Emory University Hospital in DeKalb, CNN Center / Omni in Fulton and the Qcells Cartersville plant in Bartow are well established. Each also carries a manifest-level independent source, and its ZIP rules out DOL's county (White, Cobb, Fulton) for 30184, 30303 and 30322 (all flagged as known conflicts in the previous review).

**New disputed rows (11).** Nine lie within 500 m of DOL's county. Examples: "Home Office, 1106 Bendleton Trace" 30004 (Forsyth, 236 m), and "S2 IT Group LLC, 1111 Alderman Dr" 30005, where DOL says Forsyth and the address is 375 m into Fulton. The other two are the far "1465B Sullivan Road" rows, where Clayton holds none of 30337. DOL's county is kept on all 11, per the rule.

**4c sentinel year / 4d aggregation / 4e dedup / 4f suppression.** N/A for this change: year extraction, dedup and categoricals are untouched. The county-to-state reconciliation is enforced by the contract check, which passes at (78, 78, 15).

## Validation Cross-Read

- `_validation.json`: 22 pass, 0 fail, 0 warning, including `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys`.
- `schema_hash` is unchanged.
- §4b masking: no masks (wages are not read); unchanged.
- §15b: `county_rows_reconcile_to_state_rows` carries the new FY2025 gap. No new invariant is needed, because county moves cannot change state rows and the state totals are asserted against DOL.
- v1 parity: `N/A — no v1 baseline` (immigration).
- Gold hash: now `c53fb5f291b928b7059a6a9dacb4a0b79a334ef3b40b90c3211db9cdb691a83c`; the approved one is `eb34294f3b6aea84bfbf22c46bf87bbf02c808bae1a01670f60fea2c220c75ca`. The drift is expected and needs re-approval.
- `tests/test_dol_oflc_shared.py`: 206 passed, including the new parser and site-pin tests.

## Cross-Era Consistency

**County deltas (FY2020–FY2026).** Applications moved per year, as changed county-year rows:

| FY | Changed county-year rows | Main flows |
|---|---|---|
| 2020 | 5 | Fulton −28 |
| 2021 | 5 | Forsyth +16 |
| 2022 | 6 | Fulton −26 |
| 2023 | 5 | Forsyth +9 |
| 2024 | 7 | Forsyth +16 |
| 2025 | 11 | White −14, Bartow +14, Muscogee +4 |
| 2026 | 5 | Forsyth +11 |

The largest single-cell move is Fulton FY2020 at −28 of about 15,000 positions.

**Cross-year NULL sweep.** Unaffected: metrics are non-null in every year (`null_rate_spikes` passes).

**FY2025 blank-county recovery.** 148 more blanks are placed by address and 144 fewer by ZIP. ZIP recoveries in straddling ZIPs fall from 414 to 305, and those where the dominant county holds under 80% of the ZIP fall from 158 to 58, mostly the 97 Westside Pkwy rows in 30004 (Fulton 73.7%).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Parser reads a suite/range/list as the house number | PASS | Read-back of every distinct line (above). No certain row rests on a misread. |
| Parser reads past a relational prefix | PASS | 29 such lines, 0 read. |
| Rewritten lines re-keyed in the geocode file | PASS | All 534 new keys are used. The 1,251 old keys are unused, but still classified by `classify_geocodes` (harmless). The transform stops on any missing key. |
| Site pins vs address pins | PASS | Disjoint keys, enforced by `_check_records_lists`. Reason, corroboration, `site_pinned*` and the `evidence` field are all consistent. |
| Pin drift (a pinned address that geocodes certain elsewhere) | PASS | 6655 Town Sq (1,090 certain rows) and 40 Technology Pkwy (1) geocode into the pinned county. The 76 + 9 formerly pinned rows that now geocode keep their pinned county. |
| ZIP-typo pin keys | PASS | Every ZIP-typo row's city is the pinned site's city (Alpharetta, Atlanta, Columbus). |
| `zip_county_agreement` truth label | LOW (Fix 1) | The truth set includes the 370 site-pinned rows, but the label names only `ADDRESS_COUNTY_PINS`. |
| Silent drops / era routing / filters / casts / dedup / year extraction | N/A | Untouched. `row_counts`, `files_processed` and the categorical maps are identical. |

## Required Fixes

### Fix 1: transform.py still describes only one pin standard (manifest "truth" label, module docstring)
- **Severity**: LOW
- **Issue**: The manifest's `zip_county_agreement.truth` reads "the county of a certain street-address geocode, or of a property-records pin (ADDRESS_COUNTY_PINS)". But its truth set (`_address_county`, which is `address_geocode_fips`) also holds the 370 `ADDRESS_SITE_PINS` rows. The module docstring still says pins are "`ADDRESS_COUNTY_PINS`: 45 entries". It names neither the second standard nor the street-line parser that now decides which addresses are certain. Data and served prose are correct; the manifest label and the code docs understate the evidence set.
- **Evidence**:
  - `len(ADDRESS_COUNTY_PINS)` = 64 and `len(ADDRESS_SITE_PINS)` = 10.
  - Manifest `address_placement.totals.site_pinned` = 370. Those rows carry a non-NULL `address_geocode_fips`, so `zip_county_agreement` counts them (`compared` 112,430).
  - `transform.py` line 146: "``ADDRESS_COUNTY_PINS``: 45 entries, mostly office complexes".
- **Location**: `src/etl/immigration/dol_oflc/h1b_lca_positions/transform.py`: `zip_county_agreement` (the `"truth"` string) and the module docstring's County paragraph (around lines 137–150).
- **Suggested fix**:
  - Change the truth string to "the county of a certain street-address geocode, or of a pin (ADDRESS_COUNTY_PINS or ADDRESS_SITE_PINS)".
  - In the docstring, name both standards and the parser, without a hard-coded entry count.
  - Re-running the transform rewrites only the manifest: gold parquet and `schema_hash` stay the same.

## Notes

- **Non-blocking: latent parser misreads (0 rows affected; all uncertain today).** Each misread line is sent to the geocoder as rewritten:
  - "16OO  Peachtree Street, NW" (30309) is read as house 16 (`_GLUED_NUMBER` splits a letter-O typo of 1600). The geocoder returned "16 PEACHTREE ST NW, 30303", and only the ZIP test kept it uncertain. "1OO TECHNOLOGY DRIVE" is read as house 1.
  - "ATL20 21 1435 Hwy 54 W" is read as house 21 on "1435 HWY 54 W". The numbered-street exception accepts HWY as a street type after a bare number.
  - "Atlanta Concourse 2 - Hub, 2 Concourse Pkwy NE" is read as "2 HUB 2 CONCOURSE PKWY NE".

  Suggested hardening, not needed for this gold: do not split a glued run of letter O's (or read O as 0), and exclude route words from the numbered-street exception.
- **Non-blocking: the "AND" list form.** "1525 and 1505 Windward Concourse" (994 LCAs), "170 and 200 17th Street NW" (21) and "1 AND 3 EDISON DRIVE" are read as house 1525 / 170 / 1 with "AND …" in the street. This is harmless, because the core never equals a matched street, and these lines were sent as written before and after. Strictly, though, it contradicts `src/etl/immigration/CLAUDE.md`'s "never read a bare run of numbers as a house number". Returning None for `<number> AND <number>` would make the code match the doc.
- **Cosmetic, transform comments.**
  - The `EXPECTED_ADDRESS_PLACEMENT` comment says "geocoder_street sent 533 rewritten lines". The geocode file gained 534 keys (530 distinct streets), and the bronze doc says 534.
  - The same comment's "77 moved" and "2,063 confirmed" by the new pins include 3 moves and 1 confirmation at pre-existing pins (McGinnis Village "Ste106", Deerfield Crossing "Apartment", "Cox Communications - 6205-B Peachtree Dunwoody Rd") that the parser newly reaches.
  - The served `county_fips` description has two parentheticals back to back ("…(for landmark sites, … independent source) (7,687 LCAs: …)").
- **Residual disputed far rows.** "1465B Sullivan Road", 30337 (2 LCAs): the geocode is in Clayton, and DOL's Fulton is kept because the ZIP rules Clayton out. A pin would settle it if Clayton's or Fulton's parcels show the site. It is not investigated here.
- **Downstream.** The gold hash drifted (`eb34294f…` → `c53fb5f2…`), so this topic needs `/approve-topic` and a scoped `rclone copy data/gold/immigration/h1b_lca_positions r2:georgia-data-gold/immigration/h1b_lca_positions`. `h1b_wage_offers` and `h1b_lca_secondary_worksites` also changed (the cell-diff file lists 98 and 30 cells); I did not review them.
- **Scope, method and hygiene.**
  - The only repo file I wrote is this report. I edited no code, contract, bronze or gold, and made no commit, push, R2 copy or approval.
  - I ran `prepare_applications` once in memory, from a scratch script whose manifest pointed at the scratchpad and was never written. Its output is in the scratchpad `review_h1b/`: `stage_now`, the rebuilt gold, the transitions, the parser audit and the delta reconciliation.
  - Web requests went to Forsyth's `Public/Site_Addresses/MapServer/2` (geo.forsythco.com) and Fulton's `PropertyMapViewer/MapServer/8` and `/11` (gismaps.fultoncountyga.gov). They were spaced at least 3 s apart, sent only house-number/street terms and parcel IDs, and requested no owner-address fields. There were no 429s. I made no Nominatim or Tavily calls.

## Fixes applied after this review (2026-09-27)

- **Fix 1 (LOW): applied.** The manifest's `zip_county_agreement.truth` now reads "the county of a certain street-address geocode, or of a pin (ADDRESS_COUNTY_PINS or ADDRESS_SITE_PINS)". The module docstring's County paragraph names the street-line parser and both pin standards, with no hard-coded entry count.
- **Non-blocking parser notes: hardened.** None of these changes any H-1B row's status or county, and the gold is cell-identical to the reviewed state.
  - A glued letter-O typo is no longer split (`16OO PEACHTREE`, `1OO TECHNOLOGY`).
  - Route words, MT and the like no longer make a numbered street (`ATL20 21 1435 HWY 54 W`).
  - `<number> AND/TO/THRU <number>` is read as a list, which is ambiguous, so the code now matches `src/etl/immigration/CLAUDE.md`.
  - Closed farm labels (`FIELD 1:`) are dropped, and measures after a number (`20 ACRES`), a leading `GEORGIA <n>` route and dotted DMS coordinates are not read.
  - The `Atlanta Concourse 2 - Hub` misread stays as it was (it fails closed); a label-word rule that fixed it also cost correct readings.
- **Cosmetic: fixed.**
  - The `EXPECTED_ADDRESS_PLACEMENT` comment now says 534 new geocode rows and names the 4 rows at older pins that the parser now reaches.
  - The served `county_fips` description now has one parenthetical.

## Fixes applied (2026-09-27): 1465 Sullivan Road pinned to Clayton

- **Residual disputed far rows: settled.** `ADDRESS_COUNTY_PINS` now puts 1465 Sullivan Rd, ZIP 30337, in Clayton, under the address-pin standard. Two keys cover every spelling: `1465B Sullivan Road`, and `1465-B Sullivan Road`, which also covers `1465 B Sullivan Rd/Road`.
- **Evidence.**
  - Clayton's address point 1465 Sullivan Rd (Tyler_Basemap FeatureServer/14, ID 288186, county CLAYTON) lies on Clayton tax parcel `13009 009001A`. That parcel is City of Atlanta airport land, site 4300 S Cargo Dr 30337 (FeatureServer/17).
  - The point is 2.06 km inside Clayton by the TIGER polygons. Its ZIP field reads 30303, but the parcel's site ZIP is 30337. The same parcel also holds 1475 and 1475B Sullivan Rd.
  - Fulton's Sullivan Rd tax parcels and address points (PropertyMapViewer MapServer/11 and /8) run from 2144 to 2888, with no 1465. No county record carries DOL's B suffix.
  - DOL itself names Clayton on one FY2020 filing at this address.
- **Effect: 16 LCAs change status.**
  - The 2 `1465B` LCAs (FY2020, FY2025) were disputed. They now take the certain Clayton geocode, which the pin confirms.
  - The 14 `1465-B` / `1465 B` LCAs were uncertain and are now pinned. 13 move from DOL's Fulton to Clayton, and 1 (FY2020) confirms DOL's Clayton. That FY2020 LCA was also a known conflict, so `EXPECTED_COUNTY_OVERRIDES` FY2020 is now (15, 58).
  - `EXPECTED_ADDRESS_PLACEMENT` is re-pinned: 15 more moved, 1 more confirmed, 2 fewer disputed, 14 fewer uncertain. The `disputed_far_but_zip_rules_out_address_county` bucket is now 0.
- **Gold.** 15 LCAs move from Fulton (13121) to Clayton (13063) in the county `all` rows: FY2020 +2, FY2021 +2, FY2023 +2, FY2025 +5, FY2026 +4. That is 30 cells, and no state row changes. `h1b_wage_offers` moves the same LCAs (22 cells). `h1b_lca_secondary_worksites` is cell-identical. Both changed topics need re-approval.
- 1485 Sullivan Road (FY2026, 1 LCA, no geocoder match) is not pinned. Neither Clayton's nor Fulton's records carry a 1485.
