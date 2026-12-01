# Data Review: mua_designations

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold is accurate against bronze. An independent rebuild from `MUA_DET.csv` and the
Census reference bronze reproduces every gold row exactly, all 4,293 of them: the
coverage status, both designation counts, `min_imu_score`, the 159 county populations,
and the covered-resident numerator on all 1,103 rows that are not whole-county. That
rebuild did not use `_shortage`: it built its own atoms from the block relationship
file and the P.L. block JSONs, and took subdivision coverage from the published CCD
populations.

All six design decisions the docstring flags (a–f) hold up against bronze. One LOW
fix: a `limitations` sentence about Georgia's pooled range is contradicted by the
gold at two decimals. Two judgment calls for Shane:

1. Six 2007–2009 whole-county designations are named "Low Inc"/"MUP" but HRSA codes
   them as MUA. Four counties' share of 1 rests on them alone.
2. Past-year IMU scores depart from the domain rule "scores current only".

v1 parity: N/A (health domain, no v1 baseline).

## Manifest Verification

The fact table has no recoded gold categorical. The manifest's two maps are internal
classifications that drive the derived `coverage_status` and the counts.

| Column (internal) | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| designation_kind | 4 | 4 | 0 | PASS |
| component_type | 3 | 3 | 0 | PASS |

**designation_kind** (keyed on `Designation Type`; code↔description pairs are pinned by `_check_pairs`):

| Bronze | Gold | Correct? |
|---|---|---|
| Medically Underserved Area | geographic | Yes |
| Medically Underserved Area-Governor's Exception | geographic | Yes (area designation: 00715 Southeast Gainesville, 9 tracts) |
| Medically Underserved Population | population | Yes, by HRSA's code. See Judgment Call 1 for 6 MUA-coded designations named "Low Inc"/"MUP" |
| Medically Underserved Population-Governor's Exception | population | Yes (00642 Gwinnett Governor, population type "Other") |

**component_type**:

| Bronze | Gold | Correct? |
|---|---|---|
| Single County | county | Yes (5-digit code = county FIPS) |
| Census Tract | tract | Yes (11-digit) |
| County Subdivision | county_subdivision | Yes (10-digit; all 22 HRSA `County Subdivision Name`s equal the 2020 CCD names for their codes, checked) |

- **2a completeness:** the structure doc lists MUA/MUP/MUA-GE/MUP-GE and CT/SCTY/CSD.
  All of them appear in `bronze_values_seen`.
- **2c:** `coverage_status`'s contract enum (`whole_county`,
  `whole_county_population_group`, `part_of_county`, `none`) equals the values gold
  produces, and all four occur.
- **2d:** `unmapped_count` is 0 for both maps.
- **2e Asian/PI:** N/A. There is no demographic column, and `_validation.json` reports
  "No demographic column (skipped)".
- **2f mutual exclusivity:** N/A for the same reason.

**Row-count reconciliation:**

| Item | Value |
|---|---|
| Bronze rows (national) | 20,152 (manifest `total_bronze`; file has 20,153 lines incl. header) |
| Filtered: component outside Georgia (other states) | 19,712 |
| Filtered: Georgia designation's component outside Georgia (00714 Russell Co., AL) | 1 |
| Georgia component rows used | 439 (190 designations) |
| Gold rows | 4,293 = 27 years × 159 counties (manifest `total_gold` 4,293; summed parquet 4,293) |
| Reclassified | 22 component rows = the 5 undated withdrawals (1+3+1+16+1) |

Gold is a full year × county grid rebuilt from one snapshot, so per-year expansion
factors are not meaningful. The manifest records all bronze rows under 2026, which its
`row_derivation` note explains.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| (derived from Designation / Withdrawal dates + build date) | year | MAPPED |
| State and County FIPS Code (component county) | county_fips | MAPPED |
| (none: county rows only) | tract_geoid | MAPPED (always NULL, by design) |
| Designation Type Code + Component type | coverage_status | MAPPED (derived) |
| MUA/P Area Code, Component type, 2020 Census blocks | num_population_in_geographic_mua | MAPPED (our calculation) |
| 2020 Census block P1_001N | num_population | MAPPED |
| (derived) | pct_population_in_geographic_mua | MAPPED |
| MUA/P ID by kind | num_geographic_designations / num_population_designations | MAPPED |
| IMU Score + MUA/P Update Date | min_imu_score | MAPPED |
| Status, Designation/Update/Withdrawal dates (+ text copies) | (used for history; text copies checked equal) | CORRECTLY EXCLUDED |
| Population Type Code | (used by the whole-county-MUP guard) | CORRECTLY EXCLUDED |
| Designation Population, Total Resident Civilian Population | — | CORRECTLY EXCLUDED (not split by county; decision 4) |
| IMU inputs and component scores, Rural, Metro, border, labels, Common/Primary geography, build stamp | — | CORRECTLY EXCLUDED (pinned build stamp checked) |

The structure doc's Gold Schema Classification proposed designation-grain categoricals
and metrics. Shane's layout decision of 2026-10-27, recorded in the same doc,
supersedes it, so those exclusions hold. No gold column lacks a bronze source.

**Contract prose fidelity.** I checked the contract against the structure doc and
against gold. The structure doc contradicts nothing in the contract. One sentence
contradicts the gold (Fix 1). The other claims all verify:

- "130 of the 169 in effect in 2026 date from 1978 or 1994": 106 + 24 = 130 of 169.
- Early County is wholly designated through 2006: 2006 `whole_county`, 2007
  `whole_county_population_group`.
- A Chatham tract counts through 2004: 8,141 in 2004, 4,242 in 2005.
- Clayton's airport tract has 0 residents: the tracts dimension gives `population_2020`
  0 for 13063980000.
- "One designation, from 2026, uses 2020 tracts": 1136509211, designated 2026-07-17.
- The 2026 Georgia pooled share is 37.61% (37.614).
- The Georgia population is 10,711,908.

## Value-Level Spot Checks

All traces quote the bronze `MUA_DET.csv` line, then the gold row.

**Extremes first:**

1. **Global min `min_imu_score` (27.5)**, Quitman 13239, 2000–2026.
   - Bronze: `00684,13239,Quitman County,MUA,...,D,Designated,1999-03-31,1999-03-31,1999-03-31,1999-03-31,,,N,27.50,TRC,...,SCTY`.
   - Expected: a whole-county MUA designated and last updated 1999-03-31, so its score
     shows from 2000.
   - Gold 2000: `whole_county`, share 1.0, score 27.5. **MATCH.**
2. **Global max `min_imu_score` (62.0)**, Dade 13083.
   - Bronze: `00625,13083,Dade County,MUA,...,1978-11-01,1978-11-01,...,62.00,TRC,...,SCTY`.
   - Gold 2000 and 2026: `whole_county`, 62.0. **MATCH.**
   - Also Cobb 13067, 2010: `07769,13067031004,Low Income - Central Marietta,MUP,...,2010-11-22,2010-11-22,...,62.00,LI`.
     Gold: `part_of_county`, share 0, 1 population designation, score 62.0. **MATCH.**
3. **Highest partial share**, Coweta 13077 (0.9236). Bronze:
   - `00724,1307792724,Senoia/ Newman Service Area,MUA,...,D,...,1994-05-10` (Senoia CCD)
   - `00724,1307792154,...` (Newnan CCD)

   The published 2020 CCD populations are Newnan 112,608 and Senoia 22,389, so the
   expected numerator is 134,997 of 146,158. Gold: 134,997 / 146,158 = 0.92364.
   **MATCH**, independent of the TIGER interior-point assignment.
4. **Share 0 / `none`**, Dawson 13085.
   - Bronze: `00626,13085,Dawson County,MUA,...,W,Withdrawn,1978-11-01,...,2017-06-26,2017-06-26,...,47.90`.
   - Gold: 2016 `whole_county` 1.0 (score NULL, because the record was last updated
     2017-06-26); 2017 `none`, 0. **MATCH.**

**Requested county shares, recomputed independently** (own atoms; 2010-tract pieces by
`AREALAND_INT`/block land; my build covers exactly 10,711,908 residents):

| County | Gold 2026 numerator / population / share | Independent | Verdict |
|---|---|---|---|
| Fulton 13121 (00719 46 tracts + 07006 2 tracts, 2010 vintage) | 138,390 / 1,066,710 / 0.12974 | 138,390.03 | MATCH |
| Dougherty 13095 (00731, 00732, 00733, the ambiguous-vintage trio) | 32,497 / 85,790 / 0.37880 | 32,497.0 (14,936 + 5,564 + 11,997) | MATCH |
| Haralson 13143 (CSD 00726, Buchanan CCD) | 7,731 / 29,919 / 0.25840 | 7,731 (published CCD P1_001N) | MATCH |
| Jackson 13157 (CSD 00718: Jefferson, Maysville, West Jackson) | 59,127 / 75,907 / 0.77894 | 28,960 + 5,006 + 25,161 = 59,127 | MATCH |
| Baldwin 13009 (CSD 00738) | 30,708 / 43,799 / 0.70111 | 30,708 | MATCH |
| Chatham 13051, 2004 vs 2005 | 8,141 then 4,242 | 8,141 (00744 4,242 + 00746 3,899) then 4,242 | MATCH |

Across all years, the independent numerator differs from gold by less than 1 person on
all 1,103 rows that are not whole-county. Every `whole_county` row has share exactly 1.
`num_population` matches the block sums for every county.

**Ordinary traces / year attribution (4c):**

- Walker 13295: `1134792743,...Walker County,MUA,...,2018-05-04`. Gold 2017
  `part_of_county` 0.1497, 2018 `whole_county` with score 61.5. **MATCH.**
- Clayton 13063: `07910,13063980000,Low Income - Southwest Atlanta,MUP,...,2013-03-29`.
  Gold 2012 `none`, 2013 `part_of_county` with share 0. **MATCH.**
- The 2026 as-of is 2026-10-23. `1136509211,13153020108,Houston Service Area,MUP,...,2026-07-17,...,61.00,LI`
  counts in 2026. Houston 2026 has 1 population designation and score 57.17, the
  lowest across 00735, 07925 (57.3) and 1136509211 (61.0). **MATCH.**

**Governor's exceptions (no score):**

- `00715,13139001102,Med Ind - Southeast Gainesville Service Area,MUA-GE,...,0.00,TRC`.
  Hall: share 0.2562, score NULL in every year. **MATCH.**
- `00642,...,Gwinnett Governor,MUP-GE,...,0.00,Other`. Gwinnett: `part_of_county`,
  share 0, score NULL. **MATCH.**

**Design decisions a–f, checked against bronze:**

- **(a) Ambiguous vintage, 7 designations read as 2010: PASS.**
  - Against the tract relationship file (1,972 2010 GEOIDs, 2,796 2020 GEOIDs), all
    codes of 00731, 00732, 00733, 00737, 00744, 00745 and 00750 are valid in both
    vintages. Only 7 of their 23 codes have the same land area in both vintages; the
    rest differ slightly.
  - Every other designation naming a vintage-specific code (22 in the file, 20 of
    them in effect since 2000) names 2010-only codes, and none names a 2020-only code
    before 1136509211 (2026).
  - The same-day siblings carry 2010-only codes: 00719 Fulton and 00722 Clarke
    (1994-05-11), 00751 Ware (1994-05-27, same name and date as 00750).
  - HRSA re-coded even designations withdrawn in 2000 to 2010 tracts (00720 and 00730
    carry 2010-only codes).
  - My 2020 reading changes only 00737 (15,719.7 → 15,747.0, +27), which matches the
    pinned `AMBIGUOUS_READING_DIFFERENCE`.
- **(b) 5 undated withdrawals dated by their update date: PASS (well supported).**
  - Nationally, all 487 dated withdrawals have update date equal to withdrawal date,
    and so do all 16 Georgia ones.
  - New evidence: dated withdrawals start on **2007-04-25** nationally, and all 238
    undated withdrawals have update years up to 2007. HRSA began recording withdrawal
    dates in 2007, so an undated record is a pre-2007 withdrawal.
  - All 5 Georgia undated records were updated after designation:
    | ID | Designated | Last update |
    |---|---|---|
    | 00630 | 1978-11-01 | 2007-03-12 |
    | 00720 | 1994-05-10 | 2000-08-17 |
    | 00721 | 1994-05-10 | 2000-08-17 |
    | 00730 | 1994-05-11 | 2000-09-13 |
    | 00746 | 1994-05-11 | 2005-01-11 |

    Nationally, 40 undated records have update date = designation date, where the rule
    would not apply. None of them is in Georgia, and the pin stops the run if one
    appears.
  - Early's history reads coherently: `00630` whole-county MUA, then `07560` Low Inc
    MUP (2007-02-27 to 2012-02-16), then `07852` MUA (2012-02-16).
  - The HPSA rule (drop undated withdrawals) would make Early `none` for 2000–2006
    although it had been designated since 1978. The MUA choice is better.
  - "Rockdale Service Area" (00746) is a Chatham tract: Savannah has Rockdale Ave and
    Rockdale St (ZIP 31405), so this is not a stray.
- **(c) No stray components; 07910 kept: PASS.**
  - Among the 187 designations in effect since 2000, exactly one spans two counties:
    07910 (MUP), with 13063980000 and 13121980000, both airport 98xxxx tracts.
  - No designation mixes component types, and no county is fully covered by parts
    (manifest note empty).
  - The 2020 population of 13063980000 is 0 (tracts dimension). The tract's 2010
    pieces carry 0.2 weighted residents, and since it is an MUP it adds nothing to the
    share either way.
  - Keeping it matches HPSA's adjacent-pair exemption and is stated in
    `coverage_status` and `limitations`.
- **(d) `whole_county_population_group` label: PASS.**
  - All 87 county-years with this status rest on LI MUPs (82: Glynn, Habersham, Floyd,
    Bibb, Gordon, Tift, Seminole) or on 07560 "Low Inc - Early County" (5, 2007–2011,
    typed TRC).
  - The description "in Georgia always low-income residents" holds. HPSA's "low
    income" label would have been wrong by type for 07560, 07567 and 07599, so the
    neutral label is right.
- **(e) Score only when every scored designation behind the status was updated on or
  before the as-of date: PASS mechanically** (independent recompute: 0 mismatches on
  4,293 rows; non-NULL counts 93 → 148 by year as documented). It departs from a
  recorded domain rule (Judgment Call 2).
  - The rule is conservative. 07925's update on 2026-07-17 (its proposal for
    withdrawal, IMU 57.3) blanks Houston's score for 2013–2025.
- **(f) Alabama component of 00714 dropped: PASS.**
  - The row lists `01113030800`, Complete County Name "Russell County", Census Tract
    `030800`. Its State FIPS Code field says "13", a mislabel, which is why the
    structure doc counts 440 "GA" rows against 439 Georgia-county rows.
  - `13215030800` is not a Georgia tract in either vintage, so this is not a mistyped
    Muscogee code.
  - Recorded as filtered (1) and pinned.

**Data Talk cut** (`_truncate_at_sentence(limitations, 500)`, 484 chars):

> "Our calculation, not an HRSA figure: the share of a county's residents (2020 Census)
> in a geographic Medically Underserved Area (MUA), rebuilt yearly from HRSA's
> designation and withdrawal dates. It counts geographic designations only
> (population-group MUPs show in coverage_status) and is not a count of designations.
> MUAs are designated once on an Index of Medical Underservice (IMU) score of 62 or
> less and rarely re-scored: 130 of the 169 in effect in 2026 date from 1978 or 1994."

It covers "our calculation", the 2020 Census basis, geographic-only and old
designations. The "today's lists for past years" and "2026 is partial" caveats reach
the narrator through `year_meaning`. PASS.

**4d aggregates:** N/A. There are no state rows; Georgia pools through `pooled_rates`.

**4e dedup:** N/A. One snapshot; the grid is built once and grain uniqueness passes.

**4f suppression:** N/A. HRSA marks no suppression (structure doc: "Suppression
Markers: None"). The governor's-exception IMU 0.00 becomes NULL as traced above.

## Validation Cross-Read

- `_validation.json`: passed, 19 pass / 0 fail / 1 warning. `contract_parquet_schema`,
  `contract_quality_sql` (19 checks), `grain_uniqueness` and `foreign_keys` (159 county
  keys; `tract_geoid` unpopulated) all pass.
- The warning is `null_rate_spikes` on `min_imu_score`, 2000–2006 (41.5% / 40.9%).
  It is explained: designations later withdrawn or updated (the 1978 county MUAs
  replaced in 2007–2012, the 2016–2018 withdrawals) have no score for earlier years,
  per decision 8. The manifest's `score_null_behind_a_status` counts 50 rows in 2000,
  falling to 2 in 2026 (Hall and Gwinnett, governor's exceptions).
- `schema_hash`: `4592c43a9dcc5a9a50fcabed368e33ff602a0e42d7f76b4bd28ab174c0130afe`.
- Freshness: transform mtime 14:47:20 < manifest 14:47:30 < validation 14:48:23 (UTC),
  FRESH. `read_loss` events: 0. `check_bronze_freshness.py`: "PASS: 4 bronze
  directories checked".
- **§4b masking audit:** the transform has no `_null_*` helper and no mask. The manifest
  has no `masked_values` section, and the docstring says "§4b masks: none". The IMU is
  range-checked at read (governor's exceptions exactly 0, others in (0, 62]), and the
  contract carries `value_min` 0 / `value_max` 100 plus `score_only_behind_a_status`.
  PASS.
- **§15b coverage:** the authored checks cover share = numerator / denominator, never
  NULL, whole county ⇒ share 1, each status's implied counts, a positive share needing
  a geographic designation, covered ≤ population, one population per county summing to
  10,711,908, the complete grid, score only behind a status, `tract_geoid` NULL, and
  counts never NULL. No obvious invariant is missing. PASS.
- **v1 parity:** the baseline lookup printed `entry: None`. **N/A — no v1 baseline**
  (health domain).

## Cross-Era Consistency

- One snapshot, one era, so there are no overlap years.
- Cross-year NULL sweep (skill 3c script): no column is ~100% NULL in any year (no
  FLAG/INVESTIGATE output).
- Year-to-year continuity: Georgia's pooled share runs 37.16%–37.74%, with no jump.
  Covered residents stay between 3.98 M and 4.04 M every year. Status counts move by
  at most 2 a year, and each traced move corresponds to a dated
  designation or withdrawal: 2016 Bibb withdrawals, 2017 Dawson, 2018 Walker MUA and the
  Omega/Ty Ty withdrawal.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Header pinned exactly (63 columns); NULL guard on every used column; date text copies checked equal |
| Era routing | N/A | Single snapshot; build stamp pinned |
| Filter logic logged and justified | PASS | 19,712 other-state + 1 Alabama component, both on the manifest; the Georgia filter uses the component county FIPS, as docs C1 requires |
| Normalization map completeness | PASS | All bronze type and component values mapped; code↔description pairs pinned |
| `strict=False` casts | PASS | None; dates parsed `strict=True`, IMU cast strictly |
| Dedup keys + tie-break | PASS | No-op by construction; collision guard and grain uniqueness pass |
| Year extraction | PASS | As-of Dec 31 / build date; in effect = start ≤ D < end; the status-vs-dates check reproduces HRSA's current list (168 D + 1 P in effect, 21 W) |
| Designation-kind semantics (6 "Low Inc"-named MUAs) | MEDIUM if confirmed | Judgment Call 1 |
| §4b masks | PASS | None needed |

## Required Fixes

### Fix 1: "Georgia's pooled share stays between 37.2% and 37.7% in every year" is contradicted by the gold
- **Severity**: LOW
- **Issue**: The served `limitations` gives the pooled range rounded to one decimal.
  The gold's actual extremes fall outside the stated range: 2017 is below 37.2% and
  2013–2015 are above 37.7%. The same contract quotes the 2026 figure to two decimals
  (37.61%), so a Data Talk or MCP user who pools 2017 gets 37.16% and finds the
  contract saying the share never goes below 37.2%.
- **Evidence**: SUM(numerator) / SUM(population) by year from gold, in percent:
  2000–2004 37.411; 2005–2006 37.374; 2007 37.273; 2008 37.377; 2009–2011 37.494;
  2012 37.595; 2013–2015 **37.737**; 2016 37.409; 2017 **37.158**; 2018–2026 37.614.
  `GEORGIA_RANGE = (37.2, 37.7)` comes from `round(min, 1)` / `round(max, 1)` in
  `check_documented_figures`.
- **Location**: `transform.py`, `GEORGIA_RANGE`, `check_documented_figures`
  (`georgia_range`), and the `LIMITATIONS` sentence "Georgia's pooled share stays
  between …".
- **Suggested fix**: bound outward, flooring the minimum and ceiling the maximum to one
  decimal (37.1%–37.8%), or quote two decimals (37.16%–37.74%). Re-pin and re-run.

## NEEDS_JUDGMENT

### Judgment Call 1: Six whole-county designations named "Low Inc"/"MUP" are coded MUA, and four counties' share of 1 rests on them alone
- **Severity if confirmed**: MEDIUM
- **Suspicion**: These may be low-income population-group designations (MUPs) that
  HRSA's file codes as areas. If so, their counties should be
  `whole_county_population_group` with share 0, not `whole_county` with share 1.
- **Evidence available**:
  - Bronze rows, all `Designation Type Code` MUA and `Population Type Code` TRC, all
    SCTY, status D:
    | ID | Name | Designated | IMU |
    |---|---|---|---|
    | 07568 | Candler County MUP | 2007-04-05 | 55.6 |
    | 07570 | Low Inc - Grady | 2007-04-05 | 59.3 |
    | 07571 | Low Inc - Cook | 2007-04-05 | 58.8 |
    | 07572 | Low Inc - Crisp | 2007-04-05 | 56.2 |
    | 07588 | Low Inc - Brooks County | 2007-05-30 | 61.7 |
    | 07725 | Low Income - Towns | 2009-09-29 | 52.5 |
  - In gold, the only whole-county geographic designation behind `whole_county` is
    one of these in four counties, 74 county-years in all:
    | County | Years | Designation |
    |---|---|---|
    | Brooks 13027 | 2007–2026 | 07588 |
    | Grady 13131 | 2008–2026 | 07570 |
    | Crisp 13081 | 2010–2026 | 07572 |
    | Towns 13281 | 2009–2026 | 07725 |

    The four counties' 75,158 residents make up 0.70 points of the 2026 Georgia pooled
    share of 37.61%.
  - The pattern matches the 2007 replacements HRSA coded as MUP. Brooks 00607 (1978
    MUA) was withdrawn on 2007-05-30, the day 07588 was designated. Grady 00640 and
    Crisp 00624 were withdrawn after their "Low Inc" designations. Early (07560),
    Charlton (07567) and Jenkins (07599) got the same kind of 2007 replacement, coded
    MUP.
  - HRSA's `Total Resident Civilian Population` for these designations is 25–53% of
    the county's 2020 population: Towns 0.25, Grady 0.43, Cook 0.45, Candler 0.48,
    Brooks 0.50, Crisp 0.53. That is the low-income share of a county, not the whole
    county.
- **Why uncertain**: Both of HRSA's coded fields (type MUA, population type TRC) say
  area. The same 2007 batch also has MUPs coded with the area population type (07560,
  07567, 07599), so the coding in this batch is unreliable both ways. Other 2007–2009
  whole-county MUAs with plain county names also show low resident ratios (Hart 07569
  0.32, Bacon 07669 0.42, Jefferson 07610 0.54), so the population ratio is suggestive,
  not proof. A web search turned up no public HRSA page for these IDs, and HRSA's MUA
  Find tool would display the coded type.
- **Location**: `transform.py`, `KIND_MAP` / `type_components`. The transform currently
  follows `Designation Type` exactly.
- **If confirmed, suggested fix**: add a pinned `KIND_OVERRIDES` (ID → population),
  recorded on the manifest as reclassified, and say it in `limitations`. If Shane keeps
  HRSA's code (a defensible default), still pin the six IDs, add a manifest note, and
  add a limitations sentence naming Brooks, Crisp, Grady and Towns, so a re-pull that
  changes them stops the run.

### Judgment Call 2: Past-year IMU scores depart from the recorded "scores current only" rule
- **Severity if confirmed**: LOW
- **Suspicion**: The MUA topic serves `min_imu_score` for past years. The domain rule
  for both shortage topics says past years carry no score.
- **Evidence available**:
  - `src/etl/health/CLAUDE.md` ("Shortage areas"), decided by Shane on 2026-10-27:
    "History from dates; scores current only … The files hold only today's scores and
    component lists, so past years carry no score." docs C1 says the same, and the
    domain file adds "MUA takes the same approach".
  - The MUA transform (decision 8) shows a score in any year on or after every
    designation's `MUA/P Update Date`: 93 rows in 2000 rising to 148 in 2026, against
    HPSA's latest year only.
  - The reasoning is sound for MUA (IMU is set at designation; 127 of the 169 in effect
    were never updated), and my recompute matches it exactly.
  - It rests on the update date capturing every change to the IMU, which HRSA does not
    document.
- **Why uncertain**: This is an intentional, documented deviation from a Shane decision
  and is better grounded than the HPSA case. Approval belongs to Shane.
- **Location**: `transform.py` `county_flags` (`_later_*`), `build_grid`; the
  domain-file sentence "History from dates; scores current only".
- **If confirmed, suggested fix**: if Shane wants HPSA parity, NULL `min_imu_score`
  before `LATEST_YEAR`. If he accepts the deviation, update the domain-file bullet and
  docs C1 to say MUA scores show from each designation's last update.

## Notes

- **Status**: the schema_hash and validation results are given under Validation
  Cross-Read. The review was read-only: the only file written is this report.
- **Docstring nit, not served:** decision 5 says the vintage-specific designations made
  before 2026 number "21". The file has 22 (00720 and 00730 included), 20 of them in
  effect since 2000 (manifest `2010|2010_only_code`: 20).
- **Structure-doc inaccuracies, no gold or contract impact:**
  - Its Statistics table lists Designation Population and Total Resident Civilian
    Population as non-null on 440 rows, and Null Counts says "No other nulls". They
    are NULL on 321 and 338 Georgia rows.
  - "Georgia rows (State Abbreviation = GA): 440" includes the Alabama component, whose
    State fields wrongly say Georgia.

  Neither column enters gold.
- **Tift 2017** is the only row with `whole_county_population_group` and a positive
  share (0.2110): the Omega/Ty Ty CSD MUA ran until 2018-07-02, alongside the 2017
  LI-Tift MUP. The `coverage_status` description ("first that applies") covers it. The
  purpose's "whole county for a population group only" reads slightly loosely there.
  Cosmetic.
- **Dropped atoms:** the 14 residents of 00733's 2010 tract 13095010401 in a Lee County
  2020 block are left out of every county. Lee is `whole_county` in every year, so
  there is no effect.
- **Helper change:** the uncommitted `_shortage.py` diff only adds `facilities=False` /
  `facility=None` options; the defaults keep HPSA's behavior.
- Scratch work: `data/_scratch/mua_review/` (independent atoms and rebuild).
