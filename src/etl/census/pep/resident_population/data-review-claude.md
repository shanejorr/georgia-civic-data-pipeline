# Data Review: resident_population

**Date**: 2026-11-13
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a faithful copy of bronze: an independent rebuild of all 18,118 expected rows from the three PEP city and town files matched gold row for row and value for value (0 missing, 0 extra, 0 mismatches). The 2010 overlap takes the 2010s series as designed, the consolidated balances (Athens-Clarke, Augusta-Richmond) reconcile exactly to their counties, and the places dimension rows the topic depends on (names, place_type, consolidated governments, successors, first_year/last_year, Gazetteer attributes) all check out against bronze. v1 parity: N/A (no v1 baseline; census domain). The two Required Fixes are LOW served-prose fixes; the main judgment item is that Data Talk's 500-character limitations cut drops every city-specific caveat.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| detail_level (from SUMLEV) | 3 | `040`, `050`, `162` | 0 | PASS |

Full map review:

| Bronze SUMLEV | Gold | Correct? |
|---|---|---|
| `040` | `state` | Yes: the state summary level |
| `050` | `county` | Yes: county |
| `162` | `place` | Yes: incorporated place. In the 2010s and V2025 files the two 162 rows with FUNCSTAT `F` are the consolidated balances (the user's decision) |

Dropped levels are recorded as filtered rows, not mapped: `157` (19,404 = 744×10 + 747×10 + 749×6), `170` (32 = 2×16), `172` (96 = 6×16). These match the structure doc's per-file counts exactly; the 2000s file has no 170/172 rows, as documented.

- 2a completeness: every SUMLEV in the structure doc is either mapped or recorded as filtered. PASS.
- 2c: `gold_values_produced` {county, place, state} equals the contract `detail_levels` {counties, places, states}. PASS.
- 2d: `unmapped_count` 0. PASS.
- 2e Asian/PI conflation: N/A (no demographic column).
- 2f mutual exclusivity: N/A (no demographic column).

Row-count reconciliation (Georgia rows, per year):

| Series | Years | Bronze | Filtered (157/170/172) | Gold (state + counties + places) | Bronze − filtered = gold |
|---|---|---:|---:|---:|---|
| 2000s intercensal | 2000-2009 | 1,439 | 744 (744/0/0) | 695 (1 + 159 + 535) | Yes |
| 2010s intercensal | 2010-2019 | 1,453 | 755 (747/2/6) | 698 (1 + 159 + 538) | Yes |
| Vintage 2025 | 2020-2025 | 1,455 | 757 (749/2/6) | 698 (1 + 159 + 538) | Yes |

Total 37,650 − 19,532 = 18,118, equal to the manifest's `total_gold` and to the summed parquet rows (18,118). All 26 years are present. The place count change is explained by the structure doc: 535 − 5 (in the 2000s file only) + 8 (new in the 2010s file) = 538; 538 − 2 (Ranger, Sunny Side) + 2 (Mableton, Mulberry) = 538; 545 distinct place codes in all (`foreign_keys`: "place_fips -> places: all 545 keys resolve").

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| SUMLEV | (detail level, file split) | CORRECTLY EXCLUDED |
| STATE | prefix of county_fips / place_fips | CORRECTLY EXCLUDED |
| COUNTY | county_fips (`13` + COUNTY, county rows only) | MAPPED |
| PLACE | place_fips (`13` + PLACE, place rows only) | MAPPED |
| COUSUB, CONCIT, PRIMGEO_FLAG, STNAME | none | CORRECTLY EXCLUDED (constant, or only identify dropped levels) |
| FUNCSTAT | none | CORRECTLY EXCLUDED (see Notes: the builder does not actually read it) |
| NAME | places.place_name / place_type | MAPPED (dimension) |
| POPESTIMATE{YYYY} | population | MAPPED |
| ESTIMATESBASE*, CENSUS*POP, 2000s POPESTIMATE2010 | none | CORRECTLY EXCLUDED (April 1 values; superseded July 1, 2010) |

No gold column lacks a bronze source. The topic has no `district_code` / `tract_geoid` columns, by the user's decision.

Contract prose fidelity (served text vs bronze), checked by executing each claim:

- "64 of 530 cities differ by more than 5% between the two series' July 1, 2010 figures (Chamblee 9,907 vs 27,000)": verified (530 common places, 64 over 5%, 31 over 10%; Chamblee 9,907 vs 27,000).
- "Tucker, incorporated 2016, has figures from 2010": verified (`Tucker city` POPESTIMATE2010 = 33416 in `sub-est2020int.csv`).
- "Macon city through 2009, Macon-Bibb County from 2010": verified (places dim 1349000 2000-2009, 1349008 2010-2025).
- "the 159 counties add up exactly to the state in every year": verified (quality check `counties_sum_to_state` passes, and every 157 part set, balances included, sums exactly to its county in all 26 years).
- "Atlanta is in Fulton and DeKalb": verified (bridge 13121 0.918089, 13089 0.081911).
- Balance claim ("leaves out ... Winterville, part of Bogart, Blythe, Hephzibah"): true except that Blythe also lies only partly in Richmond County (Fix 2).
- No contradiction found in `purpose`, `usage`, `null_semantics` or the column descriptions.

## Value-Level Spot Checks

Full comparison first: an independent rebuild (SUMLEV 040/050/162, Georgia, `POPESTIMATE{y}` from the one file serving each year) gave expected rows 18,118, gold 18,118, missing 0, extra 0, value mismatches 0.

Extreme rows:

| Trace | Bronze (file:line, quoted) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max: state 2025 | `sub-est2025_13.csv:2: 040,13,000,00000,00000,00000,0,A,Georgia,Georgia,10713861,10732595,...,11204208,11302748` | 11,302,748 | 11,302,748 | MATCH |
| Max place: Atlanta 2025 | `sub-est2025_13.csv:30: 162,13,000,04000,...,Atlanta city,Georgia,498805,500086,493261,500528,513206,520760,529110` | 529,110 | 529,110 | MATCH |
| Global min: Aldora 2019 | `sub-est2020int.csv:6011: 162,13,000,01248,...,Aldora town,Georgia,103,100,88,77,66,56,45,34,28,16,6,0` | 6 (POPESTIMATE2019); CENSUS2020POP 0 not served | 6 | MATCH (see Fix 1) |
| Min county: Taliaferro 2019 | `sub-est2020int.csv:6678: 050,13,265,...,Taliaferro County,Georgia,1717,1703,...,1612,1552,1559` | 1,552 | 1,552 | MATCH |
| Aldora 2020 | `sub-est2025_13.csv:12: 162,13,000,01248,...,Aldora town,Georgia,165,167,172,177,187,189,192` | 167 (not the 165 base) | 167 | MATCH |

Ordinary traces, one entity per series (all columns):

| Entity | Bronze (quoted) | Gold | Verdict |
|---|---|---|---|
| Kite city, 2000s | `sub-est00int.csv:6245: 162,13,000,43892,00000,Kite city,Georgia,231,231,234,...,240,239,240,241,241` (base 231; 2000 = 231; 2009 = 240) | year 2000 231, 2009 240; county_fips NULL, place_fips 1343892 | MATCH |
| Kite city, 2010s | `sub-est2020int.csv:6269: ...,Kite city,Georgia,241,239,234,...,167,161` | 2010 239 (not the 2000s file's 241), 2019 167 | MATCH |
| Kite city, V2025 | `sub-est2025_13.csv:270: ...,Kite city,Georgia,160,160,158,160,158,156,156` | 2020 160, 2025 156 | MATCH |
| Fulton County, all series | `sub-est00int.csv:6848: ...,815579,816190,...,905511,920581,926197`; `sub-est2020int.csv:6607: ...,920393,925415,...,1057353,1066709`; `sub-est2025_13.csv:887: ...,1066559,1069457,...,1098791` | 2000 816,190; 2009 905,511; 2010 925,415; 2019 1,057,353; 2020 1,069,457; 2025 1,098,791; county_fips 13121, place_fips NULL | MATCH |

- 4c sentinel year attribution: N/A. `year` comes only from the `POPESTIMATE{YYYY}` column names via `pop.SERIES[*].years`, and the full comparison confirms every year.
- 4d aggregate rows: all aggregates come from bronze. Feasibility screen across all 26 years: 0 of 19,404 place parts exceed their county; every county equals the sum of its 157 parts (balances included) and every place equals the sum of its parts. State = sum of counties is enforced by the contract. The consolidated balances reconcile exactly, for example Clarke 2025: county 129,921 = balance 128,612 + Bogart (pt.) 106 + Winterville 1,203; Richmond 2025: 206,559 = 201,999 + Blythe (pt.) 745 + Hephzibah 3,815; the same holds in 2000, 2009 and 2010.
- 4e dedup tie-break (July 1, 2010 is in two files): gold takes the 2010s series. Atlanta 2010 gold 429,094 = `sub-est2020int.csv` POPESTIMATE2010, not the 2000s file's 422,334; Fulton 925,415, not 926,197. PASS.
- 4f suppression: N/A. Bronze has no markers and no NULLs; gold `population` has 0 NULLs.

Places dimension (the rows this topic's FK depends on):

- 545 rows (538 active = Vintage 2025's 162 rows). place_type: 434 city, 104 town, 7 consolidated_government. The active rows agree with the 2025 Gazetteer's LSAD codes one for one (25 city 429, 43 town 102, CG/UG/00 7; 0 mismatches). Land area and internal point equal the Gazetteer values on every active row (0 mismatches); every Gazetteer name starts with the dimension's place_name.
- Codes are never reused across files. The only name change for an existing code is `65296` Rincon town → Rincon city (latest name used, type city).
- The consolidated governments are correct: Athens-Clarke 1303440 → 13059, Augusta-Richmond 1304204 → 13245, Columbus 1319000 → 13215, Cusseta-Chattahoochee → 13053, Echols → 13101, Georgetown-Quitman → 13239, Macon-Bibb → 13021, Webster → 13307. Columbus, Cusseta-Chattahoochee, Georgetown-Quitman, Macon-Bibb (from 2010), Webster and Echols (from 2010) equal their county exactly in gold.
- Successors check out. Macon city 2009 91,660 + Payne 215 → Macon-Bibb 2010 155,986 (= Bibb County 2010). Helena 2,880 + McRae 5,574 = 8,454 → McRae-Helena 2010 8,583. Riverside, Ranger and Sunny Side have no successor; the 2025 Gazetteer lists "Ranger CDP" and "Sunny Side CDP", which is consistent with dissolution.
- first_year/last_year: 528 places 2000-2025; 8 places 2010-2025 (Brookhaven, Echols, Macon-Bibb, McRae-Helena, Peachtree Corners, South Fulton, Stonecrest, Tucker); 2 places 2020-2025 (Mableton, Mulberry); 5 places 2000-2009; 2 places 2000-2019. The transform's `check_against_places_dimension` asserts that gold's years are exactly first_year..last_year with no holes.
- Bridge (607 rows): Atlanta 2025 `sub-est2025_13.csv:889` Fulton part 485,770 and `:790` DeKalb part 43,340 → shares 0.918089 / 0.081911, as stored. Macon 2009 `sub-est00int.csv:6567` Bibb part 91,188 + `:7013` Jones part 472 = 91,660 → 0.994851 / 0.005149, as stored. There are 7 zero-share parts (documented), 0 NaN, and each place's primary county equals places.county_fips.

## Validation Cross-Read

- `_validation.json`: passed, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` (78 files), `contract_quality_sql` (8 checks), `grain_uniqueness` (year, county_fips, place_fips) and `foreign_keys` (counties 159, places 545) all pass. Geography nulling passes for states, counties and places.
- schema_hash: `91d07ceae7b7bb21385ff517e4bb7fd46a4a60bb7ba18218d010f955b3500d9a`.
- §4b masking audit: there are no `_null_*` helpers or `record_masked` calls, and no `strict=False` casts. Correct: every value is a positive integer with no suppression. PASS.
- §15b coverage: the quality list covers the real invariants: exact county→state partition with 159 counties, one state row, place counts per series, one geography column per row, places between 1 and the state, never NULL. The place-parts and balance reconciliations need the 157 rows or the bridge (outside `{object}`); the transform and dimension builder enforce them at build. The cross-topic total check with `resident_population_by_age_sex_race` ran (manifest note: pass, 4,160 rows, 0 differences). PASS.
- v1 parity: `docs/rebuild/v1-baseline.yaml` has no `census/pep/resident_population` entry (no census entries at all). Verdict: N/A — no v1 baseline.

## Cross-Era Consistency

- Overlap year: only July 1, 2010 (2000s file's POPESTIMATE2010 vs the 2010s file); the 2010s series wins (4e).
- State level is smooth across both hand-overs: 2009 9,620,846 → 2010 9,712,616 (+0.95%), 2019 10,643,103 → 2020 10,732,595 (+0.84%). No >10x jump anywhere and no revert-next-year shifts.
- Place steps at the hand-overs are the documented boundary steps (2010: Morgan 336 → 1,858, Chamblee 9,856 → 27,000, Lumpkin 2,633 → 1,114; 2020: Alamo 978 → 3,147, Chester 610 → 1,461, Aldora 6 → 167). The sum of places rises 10.6% at 2010 because 8 new places enter, which is why the contract forbids adding cities.
- County steps at the hand-overs are small except Tattnall County at 2020 (+5.8%, about 7 points above its neighbors' years); see Fix 1. Liberty (-6.3%) and Chattahoochee (-6.7%) at 2010 are inside the 2000s series' own July 2010 value (military counties), not stitch artifacts: only Charlton differs by more than 5% between the two series' 2010 values.
- Within-series large moves (served as published): Aldora 2010-2019 (100 → 6), Davisboro 2004-2006 (1,753 → 1,054 → 1,594), Emerson 2023-2024 (1,441 → 2,206).
- Cross-year NULL sweep: `OK population 0`. Geography columns are NULL by design per level, and geography nulling passes.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns` guards SUMLEV/STATE/COUNTY/PLACE and every served POPESTIMATE column; the dropped columns are the documented April 1 / superseded ones |
| Era routing | PASS | `SERIES_FILES` pins one file per series; full comparison confirms every year comes from its series |
| Filter logic logged + justified | PASS | 157/170/172 recorded per year with reasons; the Georgia filter is noted per file; an unknown SUMLEV raises |
| Normalization map completeness | PASS | Only `SUMLEV_LEVEL`; complete vs the structure doc |
| `strict=False` casts | PASS | None; `cast(pl.Int64, strict=True)` |
| Dedup keys + tie-break | PASS | Documented no-op; the collision guard passes |
| Year extraction | PASS | From column names |
| §4b masks | N/A | None needed |
| Read loss / encoding | PASS | No `read_loss` events; `utf8-lossy` produced no U+FFFD in any Georgia name |

## Required Fixes

### Fix 1: Series hand-over steps are explained only as city boundary changes; the 2020 re-base also steps counties and towns
- **Severity**: LOW
- **Issue**: The limitations say "City and town figures can step up or down at 2010 and 2020 because of boundaries, not growth" and "Counties keep their boundaries", which implies county changes across 2019-2020 are safe to read as growth. They are not always: the Vintage 2025 April 2020 base revises the 2020 census count that the 2010s series closes on. A served answer like "Tattnall County grew 5.8% from 2019 to 2020" would be grounded but wrong.
- **Evidence**: Tattnall County: `sub-est2020int.csv` CENSUS2020POP 22,842 and POPESTIMATE2019 22,994; `sub-est2025_13.csv` ESTIMATESBASE2020 24,285 and POPESTIMATE2020 24,328. Gold 2019 → 2020 is 22,994 → 24,328 (+5.8%, versus -1.3% average for its neighbouring years). Tattnall is the only county where base and census differ by more than 5%, and only 11 of 159 counties have base = census. Glennville city (Tattnall) shows the same base jump: census 3,823 vs base 5,277. Aldora's 2010s series runs down to a 2020 census count of 0 (`...,16,6,0`), then V2025 starts at a 165 base; that is a re-base step at least as much as a boundary step.
- **Location**: `LIMITATIONS` in `transform.py`, or better `SERIES_LIMITATIONS` in `src/etl/census/pep/_population.py`, which the sibling topic shares (it serves the same Tattnall values).
- **Suggested fix**: Add one sentence to `SERIES_LIMITATIONS`: figures can step at 2010 and 2020, where one series hands over to the next. For cities that is mostly boundaries; for any geography it can be the new series' starting base, which revises the census count (Tattnall County +5.8% from 2019 to 2020). So do not read a 2009-2010 or 2019-2020 change as growth without checking. Keep it inside the first 500 characters if possible (see Judgment Call 1). No version bump: prose sits outside `schema_hash`.

### Fix 2: Blythe lies only partly in Richmond County; fix a "2020 on on" typo
- **Severity**: LOW
- **Issue**: The served text lists the towns the consolidated balances leave out as "Winterville, part of Bogart, Blythe, Hephzibah", but like Bogart, only part of Blythe lies in the consolidated county (6.6% of its people are in Burke County). Anyone rebuilding Richmond County from the city plus "Blythe" would be off by Blythe's Burke part. The same limitations string also reads "2020 on on January 1, 2025 boundaries".
- **Evidence**: Bronze labels the Richmond row "Blythe city (pt.)" (2000: 686 of Blythe's 710). Bridge 2025: 1309040 → 13245 share 0.933584, → 13033 share 0.066416.
- **Location**: `LIMITATIONS` in `transform.py`; the `consolidated_county_fips` description in `src/utils/dimension_contract_emitter.py` (places contract).
- **Suggested fix**: Say "part of Blythe" in both places (e.g. "Winterville and part of Bogart; Hephzibah and part of Blythe"), and change "2020 on on" to "2020 on, on". Re-emit the topic contract and the dimension contracts.

## NEEDS_JUDGMENT

### Judgment Call 1: Data Talk's narrator never sees the city-specific caveats
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The caveats that matter most for the new place rows are past Data Talk's 500-character limitations cut. These are the 2010/2020 boundary steps (Morgan +453%, Chamblee +174% across 2009-2010), the consolidated balances, Macon being two places, and "do not add cities to get a county". Data Talk could then narrate a boundary step as growth, or sum cities.
- **Evidence available**: `src/datatalk/answerer.py` `_truncate_at_sentence(spec.limitations, 500)` returns only the series sentence for this contract, ending "...(a new vintage replaces every year from 2020 on, so never mix vintages)." Everything after it (1,857 characters in all) is cut. Data Talk does not read `usage`, where "Never add cities" also sits.
- **Why uncertain**: The series-first order was a deliberate choice in `_population.py` ("Data Talk grounds on a 500-character prefix, so the series caveats come first"), and the 500 characters are shared with the sibling topic, which has no cities. The alternatives each cost something. Declaring `series_breaks` at 2010 and 2020 would make MCP, the Data Explorer and Data Talk break trends structurally, but it is topic-wide. That would also break the state and county trends, which are continuous (state +0.95% and +0.84% at the hand-overs).
- **Location**: `LIMITATIONS` / `pop.SERIES_LIMITATIONS` ordering; or a `series_breaks=` kwarg on `write_data_dictionary()`.
- **If confirmed, suggested fix**: Give this topic its own opening that fits within 500 characters. For example, lead with a shortened series sentence plus "City figures step at 2010 and 2020 (new boundaries), so do not read those changes as growth, and never add cities to get a county." Keep the sibling's `SERIES_LIMITATIONS` as is. Prefer this over `series_breaks` unless the platform gains detail-level-scoped breaks.

### Judgment Call 2: The balance places' names read as the whole consolidated government
- **Severity if confirmed**: LOW
- **Suspicion**: The builder strips " (balance)", so the place rows are named "Athens-Clarke County unified government" and "Augusta-Richmond County consolidated government". That is also the name of the whole government, while the value is the balance: 128,612 versus Clarke County's 129,921 in 2025, and 201,999 versus Richmond's 206,559. `place_name` is the only attribute joined into fact output, so a reader sees the name without the balance caveat (which Data Talk also does not see; Judgment Call 1).
- **Evidence available**: Bronze `NAME` is "Athens-Clarke County unified government (balance)" / "Augusta-Richmond County consolidated government (balance)" (2025 Gazetteer, LSAD 00, FUNCSTAT F). `_name_and_type` does `base = name.removesuffix(" (balance)")`. The places contract description says consolidated governments "keep their full name".
- **Why uncertain**: The user decided the balance is the city, and the contract documents both the naming and the balance. Whether the served name should signal the balance ("Athens-Clarke County (balance)") or the city ("Athens-Clarke County") is a naming preference, not a data error.
- **Location**: `_name_and_type` in `src/etl/build_places_dimension.py`; the `place_name` description in the places contract emitter.
- **If confirmed, suggested fix**: Pick one convention. Either keep "(balance)" in `place_name` for the two `F` rows, or name them "Athens-Clarke County" / "Augusta-Richmond County" with a short note in `place_name`'s description. Rebuild the dimension and re-run `scripts/check_referential_integrity.py`.

## Notes

- schema_hash `91d07ceae7b7bb21385ff517e4bb7fd46a4a60bb7ba18218d010f955b3500d9a`; validation 24 pass / 0 fail / 0 warning; manifest generated 2026-11-13T20:22:12Z, after the transform's mtime (20:18:31Z), so the artifacts are fresh. `read_loss` absent (zero events).
- Risk hypotheses: 1 (Asian/PI) N/A; 2 (rename typo) PASS, NULL sweep clean; 3 (sentinel year) N/A; 4 (derived aggregation) N/A, all aggregates published and reconciled; 5 (dedup inversion) PASS, 2010 from the 2010s series; 6 (demographic exclusivity) N/A; 7 (semantic mapping) PASS.
- Places dimension contract and bridge contract quality checks pass at build. The 7 inactive places' bridge shares are for their last year (2009 or 2019), as the bridge contract says.
- A place that dissolved part-way through a series gets no figures for any of that series' years, even years when it still existed. Ranger and Sunny Side, absent from V2025's January 1, 2025 boundaries, end in 2019; Macon, Payne, Helena and McRae end in 2009 although they lasted to 2014-2015. This mirrors the documented pre-incorporation behavior and is accurate as published; the limitations could say so in the same sentence.
- Doc nit, no data effect: the structure doc classifies FUNCSTAT as "read by the places dimension builder", but `build_places_dimension.py` identifies the balances by name and pinned codes and never reads FUNCSTAT.
- Product flag for Shane (root CLAUDE.md, "Product positioning lives in the org wiki"): this topic adds a new served geography level, cities and towns (the global `places` dimension and the `place_counties` lookup). That is a coverage change the wiki positioning note should pick up when the topic is approved.
- Echols County consolidated government has no 2000-2009 rows although the county has them: it is absent from the 2000s file. Served as published; I did not verify why the Census Bureau left it out of the 2000s series.
