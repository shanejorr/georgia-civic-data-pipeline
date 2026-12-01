# Data Review: h1b_lca_secondary_worksites

**Date**: 2026-09-26
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold is arithmetically faithful to the bronze. An independent DuckDB rebuild from the cached projections reproduces every pinned yearly total exactly: certified LCAs nationally, worksite coverage, Georgia secondary LCAs, positions and Georgia rows for all six years. It also reproduces 142 of 144 state leaf cells; the other 2 differ only by the sibling's correct Excel-date SOC repair (`409743` = serial of 1 Nov 3021 = SOC `11-3021`). All 954 county rows re-derive from the transform's own row-level placement, and the county-minus-state gap arithmetic holds. The load-bearing finding is a **FY2020 comparability break** that the contract calls "slightly low". DOL's FY2020 filings list a second worksite on only ~10% of LCAs decided October 2019 to March 2020. From October 2020 on the share is 38-48%. Georgia secondary LCAs per 10,000 certified are 27.1 in FY2020 H1 against 56.2-62.4 in FY2021, so the FY2020 to FY2021 jump (+55%) is mostly a filing-practice artifact (MEDIUM, Fix 1). The rest is LOW. Data Talk's 500-character limitations cut hides the non-additivity caveat (Fix 2). One heavily used office address is misplaced (Fix 3). Manifest bookkeeping omits the worksites rows (Fix 4). v1 parity: N/A (no v1 baseline for immigration).

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| occupation_group | 244 | 244 | 0 | PASS |
| visa_class | 4 | 4 | 0 | PASS |

**occupation_group (all 244 entries verified programmatically against the SOC rule).** Every hyphenated key maps as follows:

| Rule | Group |
|---|---|
| 2018 `15-1252` and its 2010 predecessors `15-1132` / `15-1133` (any `.00` / `.00.00` rendering) | `software_developers` (BLS 2010-to-2018 crosswalk) |
| Other SOC 15 | `other_computer_mathematical` |
| SOC 17 | `architecture_engineering` |
| SOC 11 and 13 | `management_business_finance` |
| SOC 25, 29 and 31 | `education_health` |
| Any other major group | `other` |

A script re-derived the expected group for every key; 0 disagree. The single non-standard key, `409743` -> `management_business_finance`, is the sibling's `SOC_CODE_REPAIRS` entry. I checked it: `date(3021,11,1) - date(1899,12,30)` = **409743** days, so the cell is "11-3021" auto-converted to an Excel date. SOC 11-3021 is Computer and Information Systems Managers (major group 11), so the entry is correct. It affects exactly one LCA here (I-200-22238-441318, FY2022).

**visa_class**: `H-1B -> h1b`, `H-1B1 Chile -> h1b1_chile`, `H-1B1 Singapore -> h1b1_singapore`, `E-3 Australian -> e3_australia`. All four are correct.

The raw values across the 19,140 LCAs are H-1B 18,875, E-3 228, H-1B1 Chile 33 and H-1B1 Singapore 4, matching the bronze doc. `gold_values_produced` plus the cube's `all` equals the contract enum for both columns (2c PASS).

**2e (Asian/PI conflation) and 2f (mutual exclusivity):** N/A, because the topic has no demographic column.

**Row-count reconciliation.** This is an aggregating topic (LCAs roll up to cells), so bronze minus filtered cannot equal gold.

| FY | disclosure rows (manifest `bronze`) | worksites rows (not in manifest `bronze`) | Georgia worksite rows | secondary LCAs | gold rows |
|---|---|---|---|---|---|
| 2020 | 577,334 | 685,327 | 24,235 | 1,966 | 194 |
| 2021 | 826,305 | 785,881 | 27,475 | 3,040 | 194 |
| 2022 | 626,084 | 936,558 | 35,334 | 4,297 | 194 |
| 2023 | 644,607 | 803,849 | 31,323 | 3,294 | 194 |
| 2024 | 561,037 | 841,561 | 34,543 | 3,347 | 194 |
| 2025 | 596,552 | 897,289 | 34,345 | 3,196 | 194 |

Each year has 194 gold rows: 35 state rows (7 x 5) plus 159 county rows. The parquet total is 1,164 rows, which equals manifest `total_gold` (3b PASS).

The manifest's per-year `bronze` counts only the disclosure rows (e.g. FY2020 112,017 + 157,173 + 190,749 + 117,395 = 577,334). The worksites workbooks are recorded in `files_processed` but never passed to `record_bronze`. Yet `filtered_explicit` includes 4,763,210 worksites rows outside Georgia, so FY2020 shows `filtered_explicit` 701,953 > `bronze` 577,334 (Fix 4, LOW).

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| disclosure file fiscal year (filename, decision-date window asserted) | `year` | MAPPED |
| worksites `WORKSITE_COUNTY` + `WORKSITE_ADDRESS1` + `WORKSITE_CITY` + `WORKSITE_POSTAL_CODE` | `county_fips` | MAPPED (placement chain) |
| disclosure `SOC_CODE` | `occupation_group` | MAPPED |
| disclosure `VISA_CLASS` | `visa_class` | MAPPED |
| disclosure `CASE_NUMBER` (distinct certified LCAs) | `num_applications` | MAPPED |
| disclosure `TOTAL_WORKER_POSITIONS` (DOL certified rule) | `num_positions_certified` | MAPPED |
| disclosure `CASE_STATUS`, `ORIGINAL_CERT_DATE` | (filter) | CORRECTLY EXCLUDED: certified + certified-in-year withdrawn only |
| worksites `WORKSITE_STATE` | (filter `== 'GEORGIA'`) | CORRECTLY EXCLUDED; no variant spellings exist (asserted) |
| worksites `WORKSITE_WORKERS`, `SECONDARY_ENTITY` | - | CORRECTLY EXCLUDED (documentation facts only) |
| worksites business name, address 2, wage and PW fields | - | CORRECTLY EXCLUDED (never projected) |

No gold column lacks a bronze source.

Contract prose facts I re-derived independently all match:

| Claim | Independent result |
|---|---|
| First-worksite states | TX 2,883, CA 2,495, IL 1,751, NC 1,103, NJ 1,019 |
| Georgia rows per LCA | 18,450 one-row / 649 / 33 / 7 / 1 |
| Single-site LCAs where WORKSITE_WORKERS equals positions | 18,415 of 18,450 (99.8%) |
| One-position LCAs; largest LCA | 18,271 one-position; largest 70 |
| `SECONDARY_ENTITY = Y` | 4,177 |
| LCAs in 2+ Georgia counties | 416 of 19,140 |

The only prose contradiction is FY2020's "slightly low" (Fix 1).

## Value-Level Spot Checks

**Independent rebuild (DuckDB over the cached projections, not the transform's code).** The rebuild applied these rules:

1. Union each fiscal year's four quarter files and keep the latest `DECISION_DATE` per `CASE_NUMBER`, ties to the later quarter.
2. Keep certified LCAs: `CASE_STATUS = 'Certified'`, or `'Certified - Withdrawn'` with an `ORIGINAL_CERT_DATE` serial on or after 1 October of the fiscal year.
3. Join to the same year's worksites rows with `WORKSITE_STATE = 'GEORGIA'`, keeping LCAs whose first `WORKSITE_STATE <> 'GA'`.

| FY | certified (pin) | with worksites rows (pin) | LCAs | positions | GA rows | blank first state |
|---|---|---|---|---|---|---|
| 2020 | 558,626 = | 549,531 = | 1,966 = | 4,068 = | 2,082 = | 0 |
| 2021 | 507,235 = | 507,235 = | 3,040 = | 3,833 = | 3,120 = | 0 |
| 2022 | 590,326 = | 590,326 = | 4,297 = | 5,274 = | 4,459 = | 0 |
| 2023 | 508,103 = | 508,095 = | 3,294 = | 4,122 = | 3,400 = | 0 |
| 2024 | 524,612 = | 524,612 = | 3,347 = | 3,600 = | 3,478 = | 0 |
| 2025 | 561,507 = | 561,507 = | 3,196 = | 3,494 = | 3,341 = | 0 |

The `=` columns equal the transform's pins and the gold state totals (all/all rows) exactly. Every LCA in the topic also carries at least one non-Georgia row in the worksites file (19,140 of 19,140), so no "secondary" Georgia row is a mis-recorded first worksite.

**State leaf cells:** 144 compared; 142 match exactly. The 2 mismatches are FY2022 management_business_finance x h1b (gold 284 LCAs / 400 positions vs my 283 / 399) and other x h1b (gold 51 / 51 vs my 52 / 52). Both come from the one `409743` LCA, which my naive parser read as SOC "40-9743"; gold's placement is the correct one (see above).

**Extreme rows (4a):**
- **Global max `num_applications` / `num_positions_certified`**: state all/all FY2022, **4,297 / 5,274**. Reproduced above.
- **Largest single LCA (70 positions)**: I-200-20086-436873. The FY2020 Q3 disclosure row reads `Certified`, `15-1121.00`, `TOTAL_WORKER_POSITIONS` `70`, `WORKSITE_CITY` `Oaks`, `WORKSITE_STATE` `PA`. Its FY2020 worksites rows are `('70','Atlanta','DEKALB','GEORGIA','30338')` and `('70','Oaks','MONTGOMERY','PENNSYLVANIA','19456')`.
  - Expected: one LCA in DeKalb with 70 positions, occupation other_computer_mathematical (15-1121), visa h1b.
  - Gold: DeKalb FY2020 = 387 LCAs / 1,413 positions, including this LCA's 70; the placed row reads county 13089, `_certified` 70. MATCH.
  - The row shows `WORKSITE_WORKERS` repeating the full 70 at both sites, which is the basis of the upper-bound claim.
- **Global min**: 110-130 county rows a year are 0/0 (real zeros; no suppression). This is consistent with `metrics_never_null` and `positions_at_least_lcas` passing.
- **Largest county growth (Newton, FY2024-FY2025)**: 1,230 of Newton's 1,253 rows are `13230 LOCHRIDGE BLVD` Covington 30014 (DOL `NEWTON`, or blank and address-placed in FY2025). LoopNet gives parcel ID `13217-C081000000027A00` "from Newton County tax records" (13217 = Newton). MATCH.
  - The FY2024-FY2025 rise in architecture_engineering LCAs (90 to 419 to 554) is almost entirely this address: 306 and 473 of those LCAs, with first states CA 829 / IL 325 / MI 72.
  - This is one employer's real filing surge, not a scale error.

**Raw-workbook trace (read_xlsx on `LCA_Worksites_FY2025_Q4.xlsx`, a multi-county LCA).** I-200-25133-971729 has these raw rows:

| City | County | State | ZIP |
|---|---|---|---|
| Atlanta | DEKALB | GEORGIA | 30346 |
| Union City | FULTON | GEORGIA | 30291 |
| High Point | GUILFORD | NORTH CAROLINA | 27265 |
| Lithia Springs | DOUGLAS | GEORGIA | 30122 |
| Lithia Springs | DOUGLAS | GEORGIA | 30122 |

The FY2025 Q3 disclosure row reads `Certified`, `11-3071.04`, 1 position, `NC`. Expected: counted once statewide (management_business_finance x h1b) and once each in DeKalb, Fulton and Douglas, with the duplicate Douglas row collapsed. Placed rows are 13089, 13121, 13097 and 13097, all confirmed. MATCH.

The same raw read gives Georgia `%LOCHRIDGE%` rows of `NEWTON` 685 and blank 119. That agrees with the cache: this topic's FY2025 Newton rows are 775, of which 112 were blank and address-placed, and the raw total also includes the sibling's first-worksite-in-Georgia LCAs.

**County placement (design decision 4).** I captured the address-rule statuses in-process; the run wrote only to scratch. Moves per year are 93 / 185 / 216 / 180 / 136 / 98, equal to address overrides 91 / 184 / 215 / 179 / 134 / 96 plus ZIP overrides 2 / 1 / 1 / 1 / 2 / 2. FY2025 has 532 blanks: 529 filled and 3 unplaced (ZIP 30320 airport ×2, 31999). All match the pins.

Independent location checks (street, city and ZIP only; commercial addresses only):

| Address | Rows | Gold | Evidence | Verdict |
|---|---|---|---|---|
| 13230 Lochridge Blvd, Covington 30014 | 1,230 | Newton (DOL, confirmed) | LoopNet parcel 13217-..., Newton tax records | MATCH |
| 6655 Town Square, Alpharetta 30005 | 28 | Fulton -> **Forsyth** (address override) | ZoomProspector "County: Forsyth County"; CompStak "County: Forsyth ... Halcyon" | MATCH |
| 3325 Paddocks Pkwy, Suwanee 30024 | 15 | Gwinnett -> **Forsyth** | ZoomProspector "County · Forsyth County"; MapQuest "Georgia › Forsyth County › Suwanee" | MATCH |
| 4080 McGinnis Ferry Rd, Alpharetta 30005 | 16 | Fulton -> **Forsyth** | Realtor.com "Area · 221 - Forsyth County ; Parcel Number · 044-267"; also in `ADDRESS_GEOCODE_CONFIRMATIONS` | MATCH |
| 6110 McFarland Station Dr, Alpharetta 30004 | 243 | Forsyth 238, **Fulton 5** | Compass/GAMLS/Realtor.com "County: Forsyth"; Crye-Leike "Fips Code 13117" | 5 rows MISMATCH (DOL's Fulton kept, geocoder no match) |
| 5400 Laurel Springs Pkwy, Suwanee 30024 | 50 | Forsyth 25, **Gwinnett 17** (7 = FY2025 ZIP recovery), **Fulton 8** | Zillow "located in Suwanee in Forsyth County"; Redfin "Forsyth County School District"; Realtor.com "Forsyth County"; Bagley Commercial "South Forsyth County – The Gates at Laurel Springs" | 25 rows MISMATCH (Fix 3) |

The 9 certain-only ZIP overrides are all semantically right:

| Stated county | New county | City and ZIP |
|---|---|---|
| Harris | Muscogee | Columbus 31904 |
| Fulton | Forsyth | Cumming 30041 |
| Barrow | DeKalb | Atlanta 30346 |
| Fulton | Cobb | Marietta 30067 |
| DeKalb | Fulton | Sandy Springs 30342 |
| Decatur County | DeKalb | city of Decatur 30033 |

The remaining 3 rows follow the same rule (ZIP wholly in the new county, city confirms).

ZIP-recovered FY2025 blanks were spot-read:

- 3455 Peachtree Rd NE 30326 -> Fulton, 900 Battery Ave SE 30339 -> Cobb, 1701 N Patterson St Valdosta 31601 -> Lowndes, 5565 Glenridge Connector 30342 -> Fulton: plausible and consistent with each ZIP.
- **5400 Laurel Springs Pkwy -> Gwinnett**: wrong (above).
- 11029 Ellsworth Cove, city "Johns Creek", ZIP 30024 -> Gwinnett: likely Fulton, since Johns Creek lies in Fulton. It is residential, so not web-checked; it is a single row.

**Placement robustness sweeps:**

- **Other spellings of the same address.** Only 165 placed rows sit at a (street core, ZIP) whose certain geocode elsewhere points to another county, and all 165 are the documented `disputed` rows (DOL kept within 500 m).
- **Unmatched addresses.** Where no spelling has a certain geocode, 29 addresses fall in more than one county, with **80 minority rows** (0.5% of 17,031 placed rows). 5400 Laurel Springs Pkwy is 25 of them.
- **Multi-county artifacts.** Of the 416 multi-county LCAs, **0** owe their second county to two spellings of one address.

**4c sentinel year-attribution**: PASS. `year` is the disclosure filename's fiscal year, and the sibling asserts the decision-date window. Worksites files join only to the same year's certified LCAs, so the FY2024 and FY2025 files' next-year cases join to nothing in the wrong year.

**4d derived aggregates**: PASS. The state cube reproduces independently (above). County rows re-derive 954/954 from the placed rows.

Gap arithmetic, as county sum minus state:

| | FY2020 | FY2021 | FY2022 | FY2023 | FY2024 | FY2025 |
|---|---|---|---|---|---|---|
| Extra LCA-county pairs | 65 | 50 | 87 | 63 | 81 | 84 |
| Unplaced LCAs | 0 | 0 | 0 | 0 | 0 | 3 |
| **LCA gap** (pairs minus unplaced) | **+65** | **+50** | **+87** | **+63** | **+81** | **+81** |
| **Positions gap** | +89 | +62 | +98 | +73 | +87 | **+92** (95 - 3) |

The gaps match gold and the pinned quality check exactly. There is no `.mean()` on any percentage (the table has only counts).

**4e dedup tie-break**: PASS. My rebuild applied the documented rule independently (latest decision date, then later quarter) and hit the national pins exactly.

**4f suppression**: N/A. No suppression markers; every zero is real.

## Validation Cross-Read

`_validation.json`: **passed = true, 22 pass / 0 fail / 0 warning** (timestamp 2026-09-26T07:24:38Z). `contract_parquet_schema`, `contract_quality_sql` (15 checks), `grain_uniqueness` and `foreign_keys` (159 county keys) all pass. The artifacts are FRESH: transform mtime 07:23:49 < manifest 07:24:37 < validation 07:24:38. There are no `read_loss` events.

- **schema_hash**: `9178df3c9eec81222a50e7f28d78dbec6a1ee51b8d3f6e9c49da6fc61b7cdcab`
- **§4b masking audit**: there are no `_null_*` helpers, no `masked_values` section and nothing to mask (counts only; positions are parse-guarded integers >= 1 in the sibling). PASS. Every county move is on the manifest as `reclassified` events: 899 address overrides, 415 address fills, 9 ZIP overrides and 114 ZIP recoveries.
- **§15b coverage judgment**: PASS. The quality list covers:
  - pinned state totals (both metrics)
  - part sums per axis for both metrics
  - the pinned county-minus-state gap per year and metric
  - complete grids (35 + 159)
  - county categoricals `all`
  - no year gaps
  - metrics never NULL
  - positions >= LCAs, with zero LCAs implying zero positions
  - no county above the state total

  The one invariant I would add is Fix 1's pinned per-year multi-worksite share, which is a documentation fact rather than a gold check.
- **v1 parity**: N/A (no v1 baseline). The baseline predates the immigration domain.

## Cross-Era Consistency

- **One worksites layout** (22 columns, asserted). Disclosure eras are the sibling's (layout_96 / 97 / 98), read through its guarded reader.
- **Cross-year NULL sweep (3c)**: no flags. `county_fips` is NULL only on state rows, by design.
- **Year-over-year levels (3d)**:

  | | FY2020 | FY2021 | FY2022 | FY2023 | FY2024 | FY2025 |
  |---|---|---|---|---|---|---|
  | LCAs | 1,966 | 3,040 | 4,297 | 3,294 | 3,347 | 3,196 |
  | Positions | 4,068 | 3,833 | 5,274 | 4,122 | 3,600 | 3,494 |

  There are no >10x jumps and no reverting spikes. The **FY2020 to FY2021 +55% LCA step is a structural break in DOL's filings** (Fix 1).
  - The FY2020 worksites file has 2+ rows on 19.7% of cases, against 43.6%, 42.6%, 40.2%, 39.4% and 39.7% in FY2021-FY2025.
  - By decision month, FY2020 runs 10.4% / 11.0% / 10.5% / 10.8% / 10.6% / 9.3% for October to March, then 16.6% / 22.3% / 24.6% / 33.3% / 39.3% / 41.3% for April to September. Every FY2021 month is 37.8-47.8%.
  - The raw FY2020 Q1 disclosure agrees: `TOTAL_WORKSITE_LOCATIONS` is `1` on 88,105 cases against `2` 7,869 and `3` 2,043. The worksites file rows equal the declared count on certified cases: 85,036 declared-1 cases average 1.00 rows, and 7,550 declared-2 cases average 1.996. So this is what employers filed, not a truncated extract.
  - FY2020 positions per LCA (2.07) are also out of line with later years (1.1-1.3), driven by a few 50-70-position LCAs.
- **FY2024 to FY2025 architecture_engineering surge**: explained by one Newton County address (above). It is real.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | Worksites header asserted to the 22-column list; 8 projected; disclosure columns via the sibling's resolver |
| era routing | PASS | Disclosure eras through `sibling.profile_file`; worksites single-era, asserted |
| filter logic logged and justified | PASS | Certified filter, outside-Georgia rows and first-worksite-in-GA rows are all `record_filtered`; FY2026 skip logged |
| normalization map completeness | PASS | 244/244 SOC, 4/4 visa; county keys fail-closed (`add_georgia_county_fips`) |
| `strict=False` casts | PASS | None in this transform; positions parsed by the sibling's guarded parser |
| dedup keys and tie-break | PASS | The sibling's rule, reproduced independently; totals pinned |
| year extraction | PASS | Filename fiscal year plus the decision-date window assert |
| county placement (shared chain) | LOW | Unmatched addresses keep DOL's county, and blanks take the ZIP's dominant county even when DOL's own filings and records name another; 80 minority rows, 25 at one address (Fix 3) |
| manifest bronze bookkeeping | LOW | Worksites rows are missing from `row_counts.bronze` (Fix 4) |
| §4b masks | PASS | None needed |

## Required Fixes

### Fix 1: FY2020 is materially, not "slightly", low — disclose the multi-worksite filing break
- **Severity**: MEDIUM
- **Issue**:
  - The contract says "The FY2020 file has no rows for 9,095 of the year's 558,626 certified LCAs nationally (1.6%), so FY2020 may be slightly low; the other years are complete". The bronze doc says the same ("FY2020 is therefore a slight undercount").
  - The larger FY2020 shortfall is in DOL's filings themselves: LCAs decided October 2019 to March 2020 list a second worksite on only ~10% of cases, against 38-48% in every month from October 2020.
  - Georgia secondary worksites, which only exist on multi-site LCAs, are therefore systematically under-listed for most of FY2020.
  - The served FY2020 to FY2021 change (1,966 to 3,040 LCAs, +55%) is largely this artifact. Data Talk or MCP will state it as growth, with a citation.
- **Evidence**:
  - The worksites-file share of cases with 2+ rows is FY2020 19.7% against FY2021-FY2025 43.6 / 42.6 / 40.2 / 39.4 / 39.7%.
  - By FY2020 decision month: October-March 9.3-11.0%, then April 16.6%, May 22.3%, June 24.6%, July 33.3%, August 39.3%, September 41.3%.
  - Raw `LCA_Disclosure_Data_FY2020_Q1.xlsx`: `TOTAL_WORKSITE_LOCATIONS` `1` = 88,105 against `2` = 7,869 and `3` = 2,043. For certified cases the worksites rows equal the declared count (1.00 and 1.996 rows), so the extract is complete; the filings list fewer sites.
  - Georgia secondary LCAs per 10,000 certified LCAs: FY2020 H1 **27.1** (700 / 258,639), FY2020 H2 **42.2** (1,266 / 299,987), FY2021 H1 **56.2** (1,128 / 200,756), FY2021 H2 **62.4** (1,912 / 306,479).
  - The timing is consistent with a change in DOL's LCA form or filing system during FY2020. That cause is my speculation; the data show the timing, not the cause.
- **Location**: `transform.py` `_coverage_prose()`, the `year` column description in `build_columns()`, and `new_facts()` / `record_site_facts()` (no per-year multi-site share is recorded). Also `bronze-data-structure.md` "Coverage of certified LCAs".
- **Suggested fix**:
  - Record per year, from the worksites file (national), the share of cases with 2+ worksite rows, and pin it (e.g. `EXPECTED_MULTI_SITE_SHARE`).
  - Rewrite the FY2020 coverage sentence from those facts. For example: "DOL's FY2020 filings list additional worksites far less often (19.7% of LCAs, and about 10% of those decided October 2019 to March 2020, against about 40% from FY2021), so FY2020 counts are not comparable with later years and understate secondary Georgia worksites; do not read FY2020 to FY2021 as growth."
  - Put the same caveat in the `year` column description and the bronze doc.
  - Whether to also drop FY2020 is Judgment Call 1.

### Fix 2: The caveats that make this topic different never reach Data Talk
- **Severity**: LOW
- **Issue**:
  - Data Talk's narrator receives only `_truncate_at_sentence(limitations, 500)` (`src/datatalk/answerer.py`, `_LIMITATIONS_MAX_CHARS = 500`). It gets neither `usage` nor the `county_fips` description.
  - This topic's limitations run 6,095 characters. The first 490 cover only scope.
  - The county non-additivity caveat ("not additive" at char 2,474; "never a sum of counties" at 2,902), the positions upper-bound caveat (char 1,914) and the FY2020 caveat (char 1,265) are all cut.
  - REST and MCP consumers do get them, through `describe_dataset` limitations and usage and the `county_fips` description. So disclosure there is adequate.
  - A Data Talk regional question ("H-1B secondary worksites in Fulton and Forsyth") can silently double-count LCAs listing both. That overlap is 145 LCAs over six years for that pair, about 2%. Small, but uncaveated.
- **Evidence**: The truncated text the narrator sees ends at "...plus this topic's num_applications are every certified LCA that lists a Georgia worksite." (490 chars). Measured offsets: `not additive` 2474, `UPPER BOUND` 1914, `FY2020` 1265.
- **Location**: `transform.py` `build_limitations()` (sentence order).
- **Suggested fix**: Reorder `build_limitations()` so the first ~500 characters carry the three topic-specific caveats in short form:
  1. County rows count an LCA in every Georgia county it lists, so never sum counties.
  2. Positions are an upper bound.
  3. FY2020 is not comparable (Fix 1).

  Then follow with the scope paragraph and the rest unchanged. Keep each lead sentence short so `_truncate_at_sentence` cuts after a full sentence.

### Fix 3: Records-backed county for high-volume addresses the geocoder cannot match (5400 Laurel Springs Pkwy)
- **Severity**: LOW
- **Issue**:
  - When the Census geocoder returns no certain match, DOL's county stands, and a blank county takes the ZIP's population-dominant county.
  - The office complex at 5400 Laurel Springs Pkwy, Suwanee 30024 gets no match for any spelling (15+ `No_Match` keys in the sibling's geocode file; one `LAUREL OAK DR` false match). Its DOL counties are inconsistent: Forsyth, Gwinnett and Fulton on its Georgia rows here.
  - Gold therefore puts 25 of its 50 rows outside Forsyth: Gwinnett 17 (including all **7 FY2025 blank-county rows placed by the ZIP rule**) and Fulton 8.
  - The same pattern puts 5 rows of 6110 McFarland Station Dr, Alpharetta 30004 in Fulton (238 in Forsyth).
- **Evidence**:
  - Gold placement for `5400 Laurel Springs` rows is FY2021 FULTON ×5 / FORSYTH ×1; FY2022 FULTON ×1; FY2023 FORSYTH ×9 / GWINNETT ×4; FY2024 GWINNETT ×5 / FORSYTH ×3; FY2025 blank to 13135 ×7, FORSYTH ×12, GWINNETT ×1, FULTON ×2.
  - Listings: Zillow "located in Suwanee in Forsyth County zip code 30024"; Redfin "Forsyth County School District"; Realtor.com "Forsyth County · Suwanee · 30024"; Bagley Commercial "South Forsyth County – The Gates at Laurel Springs".
  - DOL's own filings: disclosure rows at the address (all fiscal years) are FORSYTH 79 + FORSYTH COUNTY 6, against GWINNETT 66 + 8 and FULTON 55 + 4 (COBB 36).
  - 6110 McFarland Station Dr: Compass / GAMLS / Realtor.com "County: Forsyth"; Crye-Leike "Fips Code 13117".
  - Across the topic, unmatched addresses leave 80 rows in a minority county for their own address.
- **Location**: `_oflc_shared.place_by_certain_address` / `recover_county_from_zip` (shared chain), or a topic-local step in `place_counties()`.
- **Suggested fix**:
  - Add a records-backed pin for addresses the geocoder cannot match, e.g. `ADDRESS_COUNTY_RECORDS: {(street, zip5): (county_fips, evidence)}` keyed by `street_core`. It would replace DOL's county and fill blanks before the ZIP override and recovery.
  - Seed it with 5400 Laurel Springs Pkwy / 30024 -> 13117 and 6110 McFarland Station Dr / 30004 -> 13117, after confirming each with a parcel APN or an address-tagged OSM building, per the shared module's evidence standard.
  - Record the moves as `reclassified` and re-pin `EXPECTED_ADDRESS_PLACEMENT` / `EXPECTED_ZIP_RECOVERY` / `EXPECTED_MULTI_COUNTY`.
  - If done in `_oflc_shared`, it also moves the approved sibling `h1b_lca_positions`'s rows at these addresses, so re-approve it. If the sibling must stay frozen, apply the pin topic-locally.

### Fix 4: Manifest `row_counts.bronze` omits the worksites workbooks
- **Severity**: LOW
- **Issue**: `read_worksites()` records each worksites file in `files_processed` and `record_read_loss`, but never calls `manifest.record_bronze`. The per-year `bronze` is therefore disclosure rows only, while `filtered_explicit` includes 4,763,210 dropped worksites rows. The artifact is internally inconsistent: FY2020 `filtered_explicit` 701,953 > `bronze` 577,334. That defeats Step 3a reconciliation for any reader.
- **Evidence**: The manifest `by_year.2020.bronze` = 577,334 = 112,017 + 157,173 + 190,749 + 117,395, the four FY2020 disclosure files. `LCA_FY2020_Worksites.xlsx` has `bronze_rows` 685,327 in `files_processed` but is absent from `bronze`.
- **Location**: `read_worksites()`.
- **Suggested fix**: Call `manifest.record_bronze(sheet.year, with_case)` next to `record_file`. Optionally add a note that gold rows are aggregated cells (194 a year), so bronze minus filtered is not expected to equal gold.

## NEEDS_JUDGMENT

### Judgment Call 1: Keep FY2020 (with the Fix 1 caveat) or start the series at FY2021
- **Severity if confirmed**: MEDIUM
- **Suspicion**: Even with the caveat, the Data Explorer charts FY2020 on the same line. Data Talk's trend analysis will test FY2020 to FY2021 as a real change, and there is no machine-readable per-year comparability flag. FY2020 H1 filings list additional worksites at a quarter of the later rate. FY2020 H2 is transitional (16.6% rising to 41.3%).
- **Evidence available**: The per-month multi-site shares and per-10k rates in Fix 1.
- **Why uncertain**: FY2020 is still a faithful count of what DOL published, and dropping it loses a year. The platform precedent (FY2026 excluded for an incomplete extract) is a different failure: incompleteness, not a filing-practice change.
- **Location**: `FISCAL_YEARS` in `transform.py`.
- **If confirmed, suggested fix**: Drop 2020 from `FISCAL_YEARS` (as with `EXCLUDED_YEAR`), keep the FY2020 facts in the manifest and bronze doc, and state the reason in `year` / limitations. My recommendation is to keep FY2020 with the caveat, unless Shane wants every served trend in this topic to be comparable.

### Judgment Call 2: No machine-readable signal that county rows overlap
- **Severity if confirmed**: LOW
- **Suspicion**: MCP `aggregate(agg='sum', detail='counties')` or a Data Talk regional sum silently double-counts multi-county LCAs. The platform has a `demographic_non_additive` advisory but no geographic equivalent. This topic appears to be the first whose county rows overlap by design.
- **Evidence available**:
  - Statewide excess is +50 to +87 LCAs a year (1.9-2.2% of the state total).
  - The most frequent pair is Fulton + Forsyth: 145 LCAs over six years.
  - Prose disclosure is present in `usage`, limitations and the `county_fips` description.
- **Why uncertain**: The magnitude is small and bounded. A new contract property or advisory is a platform change outside this topic's transform.
- **Location**: `src/mcp/advisories.py`, `src/utils/contract_emitter.py` (platform).
- **If confirmed, suggested fix**: Add a contract custom property (e.g. `geography_non_additive: [counties]`) emitted by the transform. MCP `aggregate` would then attach an advisory when it sums that detail level.

## Notes

- **Design decision 1 (key metric)**: AGREE. `num_positions_certified` passes §2a criterion 4: the same certification event measured in positions. The key-metric choice is not arbitrary, because LCAs are exact and positions are a demonstrated upper bound (`WORKSITE_WORKERS` repeats the full count at every site on 18,415 of 18,450 single-site LCAs; the 70-position trace shows 70 at both sites). §4c: a `count` key metric has no `metric_component`, which is correct. The headline differs from the sibling's (`num_positions_certified`). The limitations name the right combination (sibling certified applications + this topic's `num_applications`), and the positions column says it is an upper bound, so the two positions columns should not be summed.
- **Design decision 2 (county rows, one count per listed county)**: the choice and the arithmetic are right. No ordering exists (first row = disclosure first worksite on only 52-58% of multi-site cases, per the bronze doc). The gaps +65 / +50 / +87 / +63 / +81 / +81 LCAs and +89 / +62 / +98 / +73 / +87 / +92 positions reproduce exactly. None of the 416 multi-county LCAs is a spelling artifact. Disclosure is adequate for REST and MCP, not for Data Talk (Fix 2; Judgment Call 2).
- **Design decision 3 (FY2026 excluded, certified only)**: AGREE. FY2026 Q3 worksites covers 77% of cases. The FY2020 worksites file lists no withdrawn or denied cases (sibling doc: "no Withdrawn/Denied"). The 406 Georgia-listing FY2025-file cases decided in FY2026 join to nothing now and will count when FY2026 is added.
- **Design decision 4 (placement)**: sound, and the audited moves are correct (table above). Residual error concentrates at geocoder-unmatched addresses, where DOL's county, or the ZIP's for blanks, stands (Fix 3). The 166 `disputed` rows (DOL kept within 500 m) are mostly residential addresses near the Fulton/Forsyth and Fulton/DeKalb lines; the limitations disclose them ("some are DOL errors and some geocoder errors").
- **Privacy note (no fix, for awareness)**: the geocode CSVs are gitignored (`data/bronze/**`). They contain DOL street strings verbatim, including employer names and worker home-office addresses, e.g. "EMPLOYEE'S HOME OFFICE LOCATION: ...". Nothing reaches gold.
- **Reproduction scratch**: `<scratchpad>/review2/` (`repro.py`, `state_cube.py`, `placed.py`, `addr.py`, `county.py`, `propagate.py`, `multi.py`). Two raw workbooks were read with `read_xlsx`: `LCA_Worksites_FY2025_Q4.xlsx` and `LCA_Disclosure_Data_FY2020_Q1.xlsx`. There were 8 web lookups (street, city and ZIP only), and no Nominatim.
- **Risk hypotheses**:

  | # | Hypothesis | Verdict |
  |---|---|---|
  | 1 | Asian/PI conflation | N/A |
  | 2 | Column-rename typo | PASS (no NULL-era flags) |
  | 3 | Sentinel year-attribution | PASS (filename fiscal year + same-year join) |
  | 4 | Derived-row aggregation error | PASS (independent cube; gap arithmetic) |
  | 5 | Dedup tie-break inversion | PASS (independent dedup hits the pins) |
  | 6 | Demographic mutual exclusivity | N/A |
  | 7 | Semantically wrong mapping | PASS (248/248 map entries) |
