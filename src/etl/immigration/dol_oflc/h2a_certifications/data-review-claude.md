# Data Review: h2a_certifications

**Date**: 2026-09-27
**Reviewer**: Claude (automated data review)
**Status**: PASS

> **Focused review.** This review covers only the 2026-09-26/27 address-placement
> change: the street-line parser in `_oflc_shared.py` (`read_street_line` /
> `street_parts` / `geocoder_street`), the 136 new H-2A geocodes it sent, and the
> re-pinned `EXPECTED_ADDRESS_PLACEMENT` / `EXPECTED_COUNTY_OVERRIDES` /
> `EXPECTED_ZIP_RECOVERY`. The previous full review (dated 2026-09-26) is in git
> history (last committed in 565ca9eb). Everything the change did not touch is
> carried over from it: the categorical maps, row counts, extreme-row traces,
> Asian/PI (N/A), suppression and v1 parity. The manifest's `files_processed`,
> `row_counts`, `categorical_mappings` and `metric_stats` are identical before and
> after the change.

## Summary

PASS. The change moved 12 county cells (7 applications at 4 addresses) and
nothing else. Statewide rows are identical to the approved gold, whose baseline
hash `0b4cb7a4...` matches the before snapshot, and every year's county sums are
unchanged. The three largest moves (Lowndes -> Echols, Liberty -> McIntosh,
Montgomery -> Toombs) and the Atkinson -> Coffee move are each borne out by
evidence outside the geocoder. That evidence is county-coded parcel records, the
named road lying wholly inside the new county, and, at two of the addresses,
DOL's own county on the other applications there.

In this topic's bronze, no range, list, field number or relational prefix yields
a certain match. The parser does misread a handful of such lines, but every
misread fails closed: No_Match, or a street that differs from the geocoder's
match. v1 parity: N/A (not an education topic).

## Manifest Verification

The categorical maps are unchanged by this change (`categorical_mappings`
byte-identical before and after); see the full review. What changed is the
address-placement bookkeeping.

**Address stage, before -> after** (4,787 Georgia applications; the evidence is
the stage snapshots `stage_base_` / `stage_final_h2a_certifications.parquet`;
`stage_parse_` equals `stage_final_`):

| status | before | after | change |
|---|---|---|---|
| confirmed | 2,241 | 2,410 | +169 |
| overridden | 98 | 108 | +10 |
| placed | 58 | 67 | +9 |
| disputed | 11 | 12 | +1 |
| uncertain | 2,379 | 2,190 | -189 |

All 189 changed rows go **from** `uncertain` (no certain -> uncertain
regressions). Per year this equals the re-pinned `EXPECTED_ADDRESS_PLACEMENT`
(for example FY2025 (10, 67, 394, 0, 396)). The manifest totals agree:
`certain` 2,597, `overridden_positions_certified` 8,112,
`placed_positions_certified` 3,187, `disputed_positions_certified` 466,
`excluded` 9 / 53 (unchanged), and `pinned` / `site_pinned` 0. No H-2A address
is pinned.

**County overrides** (impossible-county ZIP rule): 14 -> 11 applications,
1,620 -> 1,452 positions. The 3 removed are exactly the three the address now
settles first:

- Deal Farms FY2020 (50 positions), Colquitt -> Bulloch
- Nitram Farms FY2021 (99), Appling -> Irwin
- Dollar Farm FY2022 (19), Appling -> Decatur

50 + 99 + 19 = 168 = 1,620 - 1,452. `zip_rule_agreement` confirms that the
address and the ZIP rule agree on all three: `overridden` /
`address_agrees_with_zip_county` goes from 11 rows (1,010 positions) to 14
(1,178). Known conflicts are unchanged at 66 (5,231).

**FY2025 blank counties**: 132 = 67 by address + 64 by ZIP + 1 unplaced (was
58 + 73 + 1). Positions: 3,187 + 3,129 + 99 = 6,415. The 9 newly
address-placed applications hold 588 positions (2,599 + 588 = 3,187).
Straddling-ZIP recoveries fall from 44 to 41.

**ZIP-county agreement**: disagreements go from 348 to 355 of 4,605 (7.7%),
and straddling ones from 319 to 326. The +7 is exactly the 7 applications
moved away from their ZIP's dominant county: 3 Lake Park -> Echols, 2 Uvalda
-> Toombs, 1 Riceboro -> McIntosh, 1 Willacoochee -> Coffee.

**Row counts**: gold parquet has 2,093 rows, which equals the manifest's
`total_gold`. There are 980 state rows and 1,113 county rows, the same count
as before.

## Column Coverage

Unchanged by this change. No column was added, renamed or dropped, and the
contract's `schema_hash` is unchanged. See the full review.

## Value-Level Spot Checks

### (a) The 19 county moves (10 overridden + 9 placed)

Only 4 addresses change gold; the other 12 moves land where the approved gold
already had them.

Gold county cells changed vs the approved gold (all 12; state rows identical):

| FY | from -> to | apps | positions certified | requested / workers needed |
|---|---|---|---|---|
| 2021 | Liberty 13179 -> McIntosh 13191 | 1 | 150 | 150 / 150 |
| 2023 | Montgomery 13209 -> Toombs 13279 | 1 | 80 | 80 / 80 |
| 2024 | Montgomery 13209 -> Toombs 13279 | 1 | 50 | 50 / 50 |
| 2025 | Atkinson 13003 -> Coffee 13069 | 1 | 0 | 130 / 130 |
| 2025 | Lowndes 13185 -> Echols 13101 | 2 | 96 (62 placed, previously ZIP-recovered to Lowndes, + 34 overridden) | 96 / 96 |
| 2026 | Lowndes 13185 -> Echols 13101 | 2 | 183 (110 + 73) | 183 / 183 |

**2214 J Frank Culpepper Rd, Lake Park 31636 -> Echols (4 applications, 279
positions).**

- Bronze: `LAKE PARK-CARROT HOUSE 2214 J FRANK CULPEPPER RD.` is now read
  from its house number on and sent as `2214 J FRANK CULPEPPER RD`. The
  geocoder returned `Match/Exact`, "2214 J FRANK CULPEPPER RD, LAKE PARK, GA,
  31636", county 101. The point is 576 m from Lowndes, and Lowndes holds
  75.6% of the ZIP. The reason is `exact_match`, corroborated by
  `distance_from_dol_county`.
- DOL itself: 13 other applications at 2214 carry DOL county Echols. 11
  use the same Carrot House spelling (FY2022-FY2025, all now `confirmed`),
  and 2 are spelled "2214 Frank J Culpepper Road". "Lorene Field: J Frank
  Culpepper Road" is also Echols. Only the three moved applications say
  Lowndes.
- The road lies in one county. TIGER 2020 edges have "J'Frank Culpepper Rd"
  only in Echols (24 edges), with none in Lowndes. OSM's 10 ways named
  "J'Frank Culpepper Road" (about 10.5 km) lie 100% inside the Echols
  polygon of the topic's own `tl_2020_13_county20.zip`. So no house-number
  interpolation error could put the address in Lowndes.
- Parcel: LoopNet's public-record ID for the 119.96-acre tract at 2214 J
  Frank Culpepper Rd is `13101-008058`, i.e. Echols' FIPS 13101 plus a parcel
  number.
- **Verdict: correct.**

**2984 Lecounte Road, Riceboro 31323 -> McIntosh (FY2021, 150 positions).**

- Bronze: `One Fail Swoop Farms, LLC - Fields / 2984 Lecounte Road /` is sent
  as `2984 LECOUNTE ROAD`. The geocoder returned `Match/Non_Exact`, "2984
  LECOUNTE RD NW, RICEBORO, GA, 31323", county 191. The point is 1,248 m
  from Liberty, and Liberty holds 84.6% of the ZIP. This is the only
  application at this address, so there is no DOL majority to lean on.
- The road lies in one county. TIGER 2020 has "Lecount Rd NW" only in
  McIntosh, with ranges up to 2998. Liberty's only similar name is "Lecount
  St" (501-599). OSM's "Lecounte Road" (3.4 km) lies 100% inside McIntosh.
- Parcels: every Lecounte Rd parcel found carries McIntosh's FIPS or a
  McIntosh postal name. LoopNet has `13191-0020A0001` (1253 Lecounte Rd NW),
  `13191-00200004003` and `13191-00320023`. Zillow shows parcel `0020
  0004003` under a Townsend address.
- The NW quadrant suffix is McIntosh's addressing. The approved gold already
  moves 6 applications at 3982 Jones Rd NW, Riceboro, to McIntosh (5 from
  Liberty, 1 from Appling), and LoopNet shows 3261 Jones Rd NW as
  `13191-...`.
- No parcel record for 2984 itself was found. The only contrary signal is
  realtor.com filing the street page under "liberty-county/riceboro", which
  looks like it follows the postal city.
- **Verdict: correct.**

**2297 Hwy 56 W, Uvalda 30473 -> Toombs (FY2023 80 + FY2024 50).**

- Bronze: the Cedar Crossing Farm lines are sent as `2297 HWY 56 W`. The
  geocoder returned `Match/Non_Exact`, "2297 STATE RTE 56, UVALDA, GA,
  30473", county 279, TIGER line 4774616. The point is 5,892 m from
  Montgomery, and Montgomery holds 50.7% of the ZIP. The match is a
  bare-highway one: the directional is set aside and SR 56 is written one
  way.
- DOL itself: 16 applications spelled `2297 GA Highway 56 W` carry DOL
  county Toombs, as does 1 Jamie Beasley Farms one. The 5 that said
  Montgomery were already moved to Toombs in the approved gold by the plain
  spelling.
- Address ranges: Montgomery's SR 56 edges run 101-899 only. Toombs' run up
  to 4298, and edge 4774616 (the matched line) holds 2205-2299. House number
  2297 exists on SR 56 only in Toombs' numbering.
- Parcels: Ownerly records 2297 GA Hwy 56 W as parcel `C20017`, with 2305 as
  `C20-016`, 2298 as `C20C-019` and 2502 as `C20C-001`. That is Toombs' "C"
  map-sheet series. Whitepages names `C20C-023` (2400 GA Hwy 56 W, Uvalda) a
  Toombs County parcel, while Montgomery's LoopNet IDs are numeric (`055-048`,
  `031-039`, `U04-056`).
- Neighbouring Cedar Crossing Rd parcels carry the Lyons (Toombs) postal
  name.
- **Verdict: correct.**

**616 Oveda Fussell Rd, Willacoochee 31650 -> Coffee (FY2025, 0 certified /
130 requested).**

- Bronze: `McDonald Farms / 616 Oveda Fussell Rd.` The geocoder returned
  `Match/Exact`, county 069, 4,229 m from Atkinson.
- The road lies in one county. TIGER has "Oveda Fussell Rd" only in Coffee
  (ranges 101-1098); Atkinson has none. OSM's "Oveda Fussell Road" (1.6 km)
  lies 100% inside Coffee.
- **Verdict: correct.**

**The 12 moves that leave gold unchanged**:

| address | county | applications | evidence |
|---|---|---|---|
| 13487 Clito Rd, Statesboro | Colquitt -> Bulloch | 1 | DOL says Bulloch on 12 others there |
| 310 Cornflower Rd, Ocilla | Appling -> Irwin | 1 | Appling holds 0% of the ZIP |
| 1220 Hutchinson Ferry Rd, Bainbridge | Appling -> Decatur | 1 | DOL says Decatur on 30+ others |
| 1220 Hutchinson Ferry Rd, Bainbridge | blank -> Decatur | 5 | as above |
| 6322 Bradford Rd, Lake Park | blank -> Lowndes | 1 | plain spelling already confirmed Lowndes |
| 9850 River Rd, Byromville | blank -> Dooly | 1 | |
| 15 Riverside Dr, Hawkinsville | blank -> Pulaski | 1 | DOL says Pulaski on 7 others |
| 2214 J Frank Culpepper Rd | blank -> Echols | 1 | the 62-position row counted above |

Each lands in the county the approved gold already used, via the ZIP rule or
the impossible-county override. The one new `disputed` row (Brewer Pope Farms,
1099 E Main St, Barwick, FY2020, 0 certified; geocode in Thomas, 109 m from
Brooks, Brooks holds 38% of the ZIP) keeps DOL's Brooks, as the rule intends.

### (b) Parser never reads a range, list or relational prefix into a certain match

Every distinct Georgia street line in this topic (1,950) was run through
`read_street_line`. 227 are rewritten, and 279 read no house number.

- **Certain matches from rewritten lines: 80 distinct keys (184 rows).** In
  every one the read house number equals the geocoder's matched house number,
  after a farm or organization name ("DEWITT FARMS, INC 7172 ADEL HWY",
  "NITRAM FARMS LLC: 310 CORNFLOWER ROAD", ...).
- **Ranges and lists**: every multi-number run in the bronze reads no house
  number (`read_street_line` -> None), including:
  - "13824-14982 SR 112", "1399-1685 Walker Rd"
  - "4333, 4408, 3474, 3475, 3236, 4516, Coffee Rd"
  - "IVY FARMS 11 & 60 IVEY LANE", "Farm #1- 30520 GA Hwy 23"
  - "900-1630 Albert Brady Rd", and 36 more

  All stay `uncertain`. Two ranges are read as house number + numbered street
  because MT and HWY are street types ("La Hacienda Sweets, LLC 1000-1098 Mt.
  Moriah Rd" -> `1000 1098 MT MORIAH RD`; "8201-8311 Hwy 178"). The second
  number stays in the street core, so no geocoder answer can equal it. Both
  are No_Match, `uncertain`.
- **Relational prefixes**: "T&R Blueberries Farm, Antioch RD. 10 miles south
  of Homerville", "Corner of ...", "Intersection of ...", "Behind Ronnie's
  House- ..." and "34.358727, -83.257135 located near ..." all read no house
  number. "441 Laramore Road (including fields/worksites within a 12-mile
  radius)" keeps its real house number; the note is parenthetical.
- **Misreads, all failing closed**: see Notes, observation 1.

### (c) State totals, manifest and contract

- State rows: `states.parquet` is identical to the approved gold in every
  year. County sums by year are unchanged for all four metrics (per-year
  delta 0).
- `dol_cells_moved.csv` lists 46 h2a_certifications cells (12 cells x 4
  metrics, less the 2 zero-delta certified cells of the FY2025
  Atkinson/Coffee move), which matches the recomputed diff.
- Contract figures, each matched to the manifest: matched 2,597 (54%),
  2,410 in DOL's county, 108 moved (8,112; FY2020 13, 2021 27, 2022 6,
  2023 11, 2024 18, 2025 10, 2026 23), 67 filled (3,187), 12 disputed (466),
  9 set aside (53), 11 ZIP overrides (1,452; 6 ZIPs, 5 wholly inside + 1
  >= 99%), 66 known conflicts (5,231), 67/64/1 blank split with 41
  straddling, 355/4,605 (7.7%; 326 straddling).
- The `county_fips` description (108 / 67 / 11 / 66) agrees. No pre-change
  figure survives in the contract or the structure doc.
- Bronze doc geocode section: 1,938 rows (1,802 dated 2026-09-24 + 136 dated
  2026-09-26), Match/Exact 716, Non_Exact 517, No_Match 699, Tie 6, and 215
  unused earlier spellings. All are recomputed from the CSV, and every
  current Georgia key (1,723) is in the file.

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning. This includes
  `contract_parquet_schema`, `contract_quality_sql` (partition and total
  checks), `grain_uniqueness` and `foreign_keys`.
- Freshness:

  | artifact | time (UTC, 2026-09-27) |
  |---|---|
  | transform.py mtime | 04:15:15 |
  | _oflc_shared.py mtime | 04:15:49 |
  | manifest `generated_at` | 04:19:32 |
  | validation `timestamp` | 04:19:33 |

  The artifacts are fresh, and there are no `read_loss` events.
  `_oflc_shared.py` was edited again at 04:26:14, after the gold run (a
  concurrent change). A read-only recompute of this topic's address stage
  with the current code gives per-year counts equal to
  `EXPECTED_ADDRESS_PLACEMENT`, and 0 of 4,787 rows differ in status or
  county from the gold run's stage. The gold stands.
- `schema_hash` `0463d8e6603d2a1e3420f590e88664facaceb24aed575379f49c0feea3ea9ed4`
  is unchanged, as is `version` 1.1.0. Only prose changed, which is
  unversioned by policy.
- §4b masking: no mask was touched by this change.
- §15b: the existing partition and total quality checks already cover the
  invariant this change could break (county sums = state totals less the
  unplaced gap), and they pass.
- v1 parity: N/A (no v1 baseline).

## Cross-Era Consistency

The moves are spread over FY2020-FY2026, and each year's county sum is
unchanged. There are no new NULL-county rows. The unplaced FY2025 Uvalda 30472
application (99 positions, state row only) is unchanged. It is also "JAMIE
BEASLEY FARMS, 2297 HWY 56W", now read but matched to ZIP 30473, so
`matched_zip_differs` and still uncertain.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Parser reads a non-house number as the house number | PASS (this topic) | All such reads fail closed here; see observation 1 |
| Certain -> uncertain regressions from the new parser | PASS | 0; all 189 changed rows were `uncertain` before |
| Re-pinned constants | PASS | `EXPECTED_ADDRESS_PLACEMENT` / `_COUNTY_OVERRIDES` / `_ZIP_RECOVERY` equal the recomputed stage counts |
| Geocode bronze integrity | PASS | Old rows untouched; 136 new rows dated 2026-09-26; checksum updated in the structure doc and `_provenance.md` |
| Silent column drops / era routing / dedup / year extraction | N/A | Untouched by this change |

## Required Fixes

None.

## Notes

- Evidence sources for (a):
  - Parcel identifiers are public-record aggregator pages (LoopNet property
    IDs prefixed by county FIPS; Ownerly and Whitepages APNs), not the
    counties' own qPublic pages, which have no open REST layer.
  - OSM road geometry in rural Georgia descends largely from the TIGER 2005
    import, so it corroborates TIGER's road-in-county geometry rather than
    being fully independent.
  - No Nominatim house-number result was used.
  - Web requests were spaced at least 3 s apart; Overpass was busy and was
    retried after a back-off.
- **Non-blocking observations**:
  1. The parser takes a few non-house-number tokens as the house number.
     Every case below produced No_Match or a street-differs match in this
     topic, so none affects gold:
     - A field number: "Field 1: Radford Road, Quitman ..." -> `1 RADFORD
       ROAD ...`; "Field 1- Hwy 376 E and Carter Rd."
     - A shed/pasture list: "SHED 6285, PASTURE 6021, DANNY'S 600".
     - "Moody Altman Field 20 Acres Lat: ..." -> `20 ACRES LAT`.
     - A ZIP: "Big Lake Planting Inc 31730 9422 Mt Olive Rd", where the MT
       street-type rule makes 9422 part of the street; also "Two Oaks Farms
       LLC264 ... 31634Clinch County ...".
     - A route number: "Georgia 133 N (Gay N Field)" -> `133 N`, because
       GEORGIA is not a route word.
     - Dotted DMS coordinates, which are not cut: "31.10.18N 82.43.15W".

     The ranges are safe by construction (the second number stays in the
     street core). The single field number is not: "FIELD 1: RADFORD ROAD"
     could earn a certain match if a future geocode interpolated "1 Radford
     Rd". Consider adding FIELD / SHED / PASTURE / ACRES / LAT to the words
     that stop a leading name, and GEORGIA to `_ROUTE_WORDS`. "Two Oaks
     Farms" was previously a street-differs match to the right road in DOL's
     county and is now No_Match; its status is `uncertain` either way.
  2. A dated comment in `transform.py` (`EXPECTED_ADDRESS_PLACEMENT`) says
     most moves put a farm-prefixed spelling "where the plain spelling of
     the same address already was", citing 2214 J Frank Culpepper Rd, 2984
     Lecounte Rd and 2297 Hwy 56 W.
     - That holds for 10 of the 19 moves: Hwy 56 W x2, Clito Rd, Hutchinson
       Ferry Rd x6, Bradford Rd.
     - It does not hold for two of the cited examples. 2984 Lecounte Road
       appears on only this one application, and its plain key was first
       geocoded 2026-09-26. At 2214 J Frank Culpepper Rd, no application had
       a certain match before today; the other 13 sat in Echols by DOL's own
       county.

     Code comment only, not served text.
  3. Pre-existing, outside this change:
     - "754 Oveda Russell Rd" (FY2024, 0 certified) stays in Atkinson
       because Russell differs from the geocoder's Fussell, though Oveda
       Fussell Rd lies wholly in Coffee.
     - "2214 Frank J Culpepper Road" (FY2025 x2) stays uncertain, but DOL's
       Echols is right.
- Out of scope: the sibling `h2a_wage_offers` cell moves were not reviewed
  here; `h2a_worker_housing` gold is reported unchanged.

## Fixes applied after this review (2026-09-27)

- **Non-blocking observation 1: hardened.**
  - A farm label closed by punctuation (`Field 1:`, `SHED 6285,`) is dropped, while `Home Field: 201 ...`, `field-764 Lawson Road` and `Fields 2984 ...` still read.
  - A number followed by `ACRES`/`LAT` is not a house number, and neither is a leading `GEORGIA <n>`.
  - Dotted DMS coordinates cut the line.
  - MT, route words and the like no longer make a numbered street (`1000-1098 Mt. Moriah Rd` reads nothing), and a ZIP before the house number now reads (`31730 9422 Mt Olive Rd` -> 9422 MT OLIVE RD).
  - Two new geocodes result: `9422 MT OLIVE RD` and `239 BROOKFIELD LENOX ROAD`.
  - Three more applications are settled: `Big Lake Planting` FY2024 confirmed and FY2025 placed in Mitchell, and `Field 1: 239 Brookfield-Lenox Road` FY2025 confirmed in Tift.
  - No gold cell changes (the cell diff is identical to the reviewed state). `EXPECTED_ADDRESS_PLACEMENT` (FY2024, FY2025) and `EXPECTED_ZIP_RECOVERY` (FY2025 68 / 63 / 1) are re-pinned.
- **Non-blocking observation 2: fixed.** The `EXPECTED_ADDRESS_PLACEMENT` comment now states that 13 of the 20 moved or placed applications land where the approved gold already had them, and names the 4 gold-moving addresses with the outside evidence this review found.
- **Observation 3 (754 Oveda Russell Rd):** left for a later round. It predates this change.

## Fixes applied (2026-09-27): 754 Oveda Russell Rd pinned to Coffee

- **Observation 3: settled.** `ADDRESS_COUNTY_PINS` now puts "754 Oveda Russell Rd", ZIP 31650, in Coffee, under the address-pin standard. "Russell" is DOL's misspelling of "Fussell", and the evidence below shows it.
  - **DOL's own filing:** the same case's Addendum B employment record (FY2024) gives the place of employment as `754 OVEDA FUSSELL RD, WILLACOOCHEE 31650`. The employer, a labor contractor, has no other H-2A filing.
  - **Coffee's records:** Coffee's address point 754 Oveda Fussell Rd, Willacoochee, sits on Coffee tax parcel `0001 002`. That parcel's site address is 754 Oveda Fussell Rd, ZIP 31650 (147 ac, zoned AG). Both come from Coffee's layers on the Southern Georgia Regional Commission GIS (sgrcmaps.com `Coffee/CoffeeMainLayers/MapServer/0`, `CoffeeBackgroundLayers/MapServer/2`).
  - **Location:** the point is 4.26 km inside Coffee by the TIGER polygons.
  - **No Oveda Russell road exists:** TIGERweb Local Roads has only one Oveda road in a Georgia-wide query, `Oveda Fussell Rd`. OSM (Photon) returns only way 9132486, Oveda Fussell Road, in Coffee.
  - **Atkinson's records:** Atkinson's address points, tax parcels and roads (sgrcmaps.com `Atkinson/*`) carry no Oveda road. Its Russell Rd (Axson 31624) has no 754, and its only 754 is 754 Highway 221, Pearson.
  - **Berrien:** Berrien is 1.25 km away but holds none of ZIP 31650. The SGRC regional address layer has no Oveda address in Berrien, and Berrien has no open parcel layer.
- **Effect.** The FY2024 application (denied; 74 requested, 0 certified) moves from DOL's Atkinson to Coffee, and `EXPECTED_ADDRESS_PLACEMENT` FY2024 is now (19, 0, 457, 3, 372).
- **Gold.** 6 cells change, all in the FY2024 county `all` rows:
  - Atkinson (13003): applications 5 -> 4, requested 394 -> 320, workers needed 394 -> 320.
  - Coffee (13069): applications 48 -> 49, requested 4,043 -> 4,117, workers needed 4,231 -> 4,305.
  - No state row changes. `h2a_wage_offers` is cell-identical: the application was denied, so it has no certified wage. `h2a_worker_housing` places housing by its own county, not the worksite, and is untouched. This topic needs re-approval.
- **Served text.** The contract now carries its first pin sentence. The shared prose now agrees in number: "1 application ... takes that county: 1 ... moves".
