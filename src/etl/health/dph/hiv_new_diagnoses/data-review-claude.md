# Data Review: hiv_new_diagnoses

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are right. I parsed the six PDFs with my own regex, separately from `_hiv.py`, and all 954 county rows (159 counties × 6 years) match gold on both the count and the rate under the stated rule. The 6 Georgia rows match Table 1, and the 4 calculated Georgia rates (2019-2022) recompute exactly from each report's own population table. The 87 rate NULLs (86 printed on 5-11 cases in 2019-2021, plus Upson 2020 printed on a `<5` count) are exactly the cells the rule names. No residual or sum in gold reveals a `<5` cell. One MEDIUM prose fix: Data Talk never sees that Georgia's 2019-2022 rate is our calculation. The `limitations` cut ends before that sentence, and the key metric's `short_description` (the one line Data Talk sees on every result) calls every NULL a rate "DPH gives no", which is false for the 86 rates DPH printed in 2019-2021. v1 parity: N/A, no v1 baseline (health domain).

## Manifest Verification

Preconditions: transform mtime 2026-10-28T11:44:26Z, manifest generated 11:45:06Z, validation 11:46:36Z: FRESH. `_hiv.py` mtime 11:43:50Z also predates the manifest (the sibling `people_living_with_hiv` shares it; unchanged during this review). `_validation.json` `passed: true`, 22 pass / 0 fail / 0 warning. No `read_loss` section, so no events. Bronze freshness gate: `PASS: all 6 bronze file checksums match; no unanalyzed files`.

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---:|---:|---:|---|
| county_fips | 159 | 159 | 0 | PASS |

**county_fips (bronze county label with " County" / " Co." and the footnote digit stripped → FIPS), all 159 entries.** Each entry was checked against the global counties dimension (`data/gold/_dimensions/counties.parquet`, fips → name). Executed: `mismatches: [] entries 159 distinct fips 159`. `gold_values_produced` equals the dimension's 159 keys. I also checked 12 entries against Census FIPS from outside the dimension: Fulton 13121, DeKalb 13089, Decatur 13087, Butts 13035, Stewart 13259, Upson 13293, Webster 13307, Charlton 13049, McDuffie 13189, McIntosh 13191, Jeff Davis 13161, Ben Hill 13017. All are correct. The footnote-glued "Stewart County4" / "Stewart Co.4" maps to Stewart (13259). Every entry is correct:

| bronze → gold | bronze → gold | bronze → gold | bronze → gold |
|---|---|---|---|
| Appling → 13001 | Atkinson → 13003 | Bacon → 13005 | Baker → 13007 |
| Baldwin → 13009 | Banks → 13011 | Barrow → 13013 | Bartow → 13015 |
| Ben Hill → 13017 | Berrien → 13019 | Bibb → 13021 | Bleckley → 13023 |
| Brantley → 13025 | Brooks → 13027 | Bryan → 13029 | Bulloch → 13031 |
| Burke → 13033 | Butts → 13035 | Calhoun → 13037 | Camden → 13039 |
| Candler → 13043 | Carroll → 13045 | Catoosa → 13047 | Charlton → 13049 |
| Chatham → 13051 | Chattahoochee → 13053 | Chattooga → 13055 | Cherokee → 13057 |
| Clarke → 13059 | Clay → 13061 | Clayton → 13063 | Clinch → 13065 |
| Cobb → 13067 | Coffee → 13069 | Colquitt → 13071 | Columbia → 13073 |
| Cook → 13075 | Coweta → 13077 | Crawford → 13079 | Crisp → 13081 |
| Dade → 13083 | Dawson → 13085 | DeKalb → 13089 | Decatur → 13087 |
| Dodge → 13091 | Dooly → 13093 | Dougherty → 13095 | Douglas → 13097 |
| Early → 13099 | Echols → 13101 | Effingham → 13103 | Elbert → 13105 |
| Emanuel → 13107 | Evans → 13109 | Fannin → 13111 | Fayette → 13113 |
| Floyd → 13115 | Forsyth → 13117 | Franklin → 13119 | Fulton → 13121 |
| Gilmer → 13123 | Glascock → 13125 | Glynn → 13127 | Gordon → 13129 |
| Grady → 13131 | Greene → 13133 | Gwinnett → 13135 | Habersham → 13137 |
| Hall → 13139 | Hancock → 13141 | Haralson → 13143 | Harris → 13145 |
| Hart → 13147 | Heard → 13149 | Henry → 13151 | Houston → 13153 |
| Irwin → 13155 | Jackson → 13157 | Jasper → 13159 | Jeff Davis → 13161 |
| Jefferson → 13163 | Jenkins → 13165 | Johnson → 13167 | Jones → 13169 |
| Lamar → 13171 | Lanier → 13173 | Laurens → 13175 | Lee → 13177 |
| Liberty → 13179 | Lincoln → 13181 | Long → 13183 | Lowndes → 13185 |
| Lumpkin → 13187 | Macon → 13193 | Madison → 13195 | Marion → 13197 |
| McDuffie → 13189 | McIntosh → 13191 | Meriwether → 13199 | Miller → 13201 |
| Mitchell → 13205 | Monroe → 13207 | Montgomery → 13209 | Morgan → 13211 |
| Murray → 13213 | Muscogee → 13215 | Newton → 13217 | Oconee → 13219 |
| Oglethorpe → 13221 | Paulding → 13223 | Peach → 13225 | Pickens → 13227 |
| Pierce → 13229 | Pike → 13231 | Polk → 13233 | Pulaski → 13235 |
| Putnam → 13237 | Quitman → 13239 | Rabun → 13241 | Randolph → 13243 |
| Richmond → 13245 | Rockdale → 13247 | Schley → 13249 | Screven → 13251 |
| Seminole → 13253 | Spalding → 13255 | Stephens → 13257 | Stewart → 13259 |
| Sumter → 13261 | Talbot → 13263 | Taliaferro → 13265 | Tattnall → 13267 |
| Taylor → 13269 | Telfair → 13271 | Terrell → 13273 | Thomas → 13275 |
| Tift → 13277 | Toombs → 13279 | Towns → 13281 | Treutlen → 13283 |
| Troup → 13285 | Turner → 13287 | Twiggs → 13289 | Union → 13291 |
| Upson → 13293 | Walker → 13295 | Walton → 13297 | Ware → 13299 |
| Warren → 13301 | Washington → 13303 | Wayne → 13305 | Webster → 13307 |
| Wheeler → 13309 | White → 13311 | Whitfield → 13313 | Wilcox → 13315 |
| Wilkes → 13317 | Wilkinson → 13319 | Worth → 13321 |  |

- 2a: every county the structure doc lists ("all 159 Georgia counties once each, same set every year") was seen. DeKalb, McDuffie, McIntosh, Jeff Davis and Ben Hill all resolve.
- 2c: the contract has no enum for `county_fips` (it is an FK). The FK check resolves all 159 (`county_fips -> counties: all 159 keys resolve`).
- 2d: `unmapped_count` is 0.
- 2e Asian/PI conflation: N/A. There is no `demographic` column (`_validation.json`: "No demographic column (skipped)").
- 2f Mutual exclusivity: N/A, for the same reason.

**Row-count reconciliation** (manifest `row_counts`):

| Year | Bronze (county-table rows + Table 1 Total row) | Filtered | Gold | Notes |
|---|---:|---:|---:|---|
| 2019 | 178 (177 + 1) | 18 districts | 160 | 159 counties + Georgia |
| 2020 | 178 | 18 | 160 | |
| 2021 | 178 | 18 | 160 | |
| 2022 | 178 | 18 | 160 | |
| 2023 | 179 (178 + 1) | 18 districts + 1 "Georgia (Total)" | 160 | printed state row checked equal to Table 1, kept once |
| 2024 | 179 | 19 | 160 | same |

Total: 1,070 bronze, 110 filtered, 960 gold. The filter reasons are logged ("public health district rows: no key in gold (cross-checks only)" 108; "county-table Georgia (Total) row: equal to Table 1, kept once" 2). 3b: gold parquet rows = 960 = manifest `total_gold`. The 12 files are `year=YYYY/{counties,states}.parquet`.

## Column Coverage

| Bronze column (structure doc Gold Schema Classification) | Gold column | Status |
|---|---|---|
| data year (file name / table title) | year | MAPPED (explicit `HIV_REPORTS` map, plus a title assertion) |
| county row label | county_fips | MAPPED |
| district row label | — | CORRECTLY EXCLUDED (district-only rows have no key; used for cross-checks) |
| "Georgia (Total)" row (2023-24) / Table 1 Total | state row (county_fips NULL) | MAPPED (Table 1 every year) |
| HIV Diagnoses N | num_hiv_diagnoses | MAPPED |
| HIV Diagnoses Rate/100,000 | hiv_diagnoses_per_100k | MAPPED (key metric) |
| PWH/PLWH N | — | CORRECTLY EXCLUDED (sibling topic `people_living_with_hiv`) |
| PWH/PLWH Rate/100,000 | — | CORRECTLY EXCLUDED (sibling topic) |
| Stewart footnote digit | — | CORRECTLY EXCLUDED (in `limitations`: "in Stewart County many cases are associated with a federal immigration detention facility") |
| State/district demographic tables, late and stage 3 diagnoses | — | CORRECTLY EXCLUDED (state/district grain, no rates; listed in `notes.not_in_gold`) |
| population table Total (T30/31/37) | — (used only as the 2019-2022 Georgia-rate denominator) | Not a gold column. Correct: no derived denominator column is emitted |

`tract_geoid` is the domain's standard key shape and is always NULL (quality check `tract_geoid_always_null`). No gold column lacks a bronze source.

**Contract prose fidelity** (against `bronze-data-structure.md`): year range, `<5` censoring, the rate markers, the correctional-facility and Stewart caveats, the 2020 COVID caution, the "Georgia (Total) = Table 1" claim, county-of-residence-at-diagnosis, "later reports not used to revise", and the "assigned to no county (DPH does not say why)" gap all agree with bronze. One contradiction, in served text: the key metric's `short_description` says "NULL where DPH gives no rate (under 12 diagnoses)". The structure doc says "**The '<12' footnote is not applied in this era**: rates are printed on counts of 5–11 (diagnoses: 32, 23 and 31 counties)". So 86 NULL cells are rates DPH did give (see Fix 1). The column's `null_meaning` and `limitations` are accurate on this point.

## Value-Level Spot Checks

All bronze lines are quoted from `pdftotext -layout` of the PDFs (whitespace collapsed). **A full-coverage independent parse** (my own regex, separate from `_hiv.py`) found 159 county rows per year and joined them to gold by FIPS: `count mismatches: 0`; rate mismatches against the rule "printed rate unless count is `<5` or 1-11": `0`; printed rates NULLed in gold by year `[(2019, 32), (2020, 24), (2021, 31)]`, of which on a censored count `[(2020, 'Upson', '<5', '3.8')]`. The masked counts range from 5 to 11. Counts ≥ 12 with no printed rate: none. Printed rates on counts of 1-11 in 2022+: 0.

**Extreme rows (first)**

| Trace | Bronze (file, line) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max rate | 2022 PDF l.1676 `Butts Co. 30 112.6 192 720.5` | 30 / 112.6 | 13035 2022: 30 / 112.6 | MATCH |
| 2019 max rate | 2019 l.1996 `Charlton County 12 89.6 75 560.0` | 12 is ≥ 12, so kept: 12 / 89.6 | 13049 2019: 12 / 89.6 | MATCH (rule boundary) |
| 2024 max rate | 2024 l.2283 `Butts Co. 26 95.8 184 678.3` | 26 / 95.8 | 26 / 95.8 | MATCH |
| 2023 max rate | 2023 l.2296 `Butts Co. 21 78.1 183 680.6` | 21 / 78.1 | 21 / 78.1 | MATCH |
| Max county count | 2019 l.1874 `Fulton County 557 52.4 16120 1515.1` | 557 / 52.4 | 13121 2019: 557 / 52.4 | MATCH |
| Max count overall | 2022 Table 1 `Total 2,575 100.0 592 ...` | 2575 | state 2022: 2575 | MATCH |
| Min positive rate | 2020 l.1866 `Cherokee County 12 4.5 403 151.9` | 12 / 4.5 | 13057 2020: 12 / 4.5 | MATCH |
| Min rate (zero) | 2019 l.1953 `Webster County 0 0.0 <5 -` | 0 / 0.0 (real zero) | 13307 2019: 0 / 0.0 | MATCH |
| 2021 Fulton (comma rate in PWH) | 2021 l.2001 `Fulton County 537 50.4 16,667 1,564.5` | 537 / 50.4 | 537 / 50.4 | MATCH |

**Georgia (state) rows**: Table 1 `Total` and population-table `Total`

| Year | Table 1 Total (quoted) | Population Total (quoted) | count×1e5/pop | Gold | Verdict |
|---|---|---|---|---|---|
| 2019 | `Total 2,504 100 498 ...` | T30 `Total 10,617,423` | 23.584 → 23.6 | 2504 / 23.6 | MATCH (our calculation) |
| 2020 | `Total 2,016 100 460 ...` | T30 `Total 10,710,017` | 18.823 → 18.8 | 2016 / 18.8 | MATCH (our calculation) |
| 2021 | `Total 2,412 100.0 567 ...` | T30 `Total 10,799,566` | 22.334 → 22.3 | 2412 / 22.3 | MATCH (our calculation) |
| 2022 | `Total 2,575 100.0 592 ...` | T31 `Total 10,912,876 100.0%` | 23.596 → 23.6 | 2575 / 23.6 | MATCH (our calculation) |
| 2023 | `Total 2,442 100.0 532 ...`; T35 `Georgia (Total) 2,442 22.1 65,195 591.1` | T37 `Total 11,029,227` | 22.141 → 22.1 = printed | 2442 / 22.1 | MATCH (printed) |
| 2024 | `Total 2,485 100.0 531 ...`; T35 `Georgia (Total) 2,485 22.2 66,898 598.3` | T37 `Total 11,180,878` | 22.225 → 22.2 = printed | 2485 / 22.2 | MATCH (printed) |

On its own, the 2023/2024 reproduction is a weak test at 0.1 precision: any population from about 11.02 M to 11.07 M gives 22.1. The strong evidence is the population the 18 district PWH rows imply, which agrees with the population table within 6e-06 to 2.7e-05 in every year (manifest `cross_checks`). The 2019 methods page also says "Denominators for population rates are based on the 2019 estimates of the Georgia resident population retrieved from ... (OHIP)". No 2019-2022 rate lies near a rounding boundary (23.584, 18.823, 22.334, 23.596). No 2019-2022 report prints a Georgia diagnosis rate anywhere (grep for state/total rows with figures found only population totals). The decision is correct.

**Ordinary traces (one or more per era)**

| Era | Bronze | Gold | Verdict |
|---|---|---|---|
| 1 (2019, `-`) | l.1839 `Bartow County 7 6.5 213 197.7` | 13015: 7 / NULL (rate on 5-11 NULLed) | MATCH |
| 1 (2019) | l.1868 `Union County 5 20.4 33 134.6` | 13291: 5 / NULL | MATCH (masked 5-11) |
| 1 (2020, `--`) | l.1896 `Newton County 22 19.4 417 368.1` | 13217: 22 / 19.4 | MATCH |
| 1 (2020) | l.1912 `Upson County <5 3.8 68 256.3` | 13293: NULL / NULL | MATCH (rate on censored count NULLed) |
| 1 (2021) | l.1954 `Cherokee County 10 3.6 418 152.2` | 13057: 10 / NULL | MATCH (masked 5-11) |
| 1 (2021) | l.1932 `Bartow County 12 10.8 241 217.4` | 13015: 12 / 10.8 | MATCH (boundary kept) |
| 2 (2022, `---`, "Co.") | l.1800 `Tattnall Co. 9 --- 114 473.7` | 13267: 9 / NULL | MATCH |
| 2 (2022) | l.1645 `Banks Co. 0 0.0 15 77.6` | 13011: 0 / 0.0 | MATCH |
| 3 (2023) | l.2381 `Stewart Co.4 9 --- 148 3,166.5` | 13259: 9 / NULL | MATCH (footnote digit stripped) |
| 3 (2024) | l.2273 `Fulton Co. 481 44.1 17,441 1599.6` | 13121: 481 / 44.1 | MATCH (contract example) |
| 3 (2024) | l.2278 `Newton Co. 11 --- 481 387.9` | 13217: 11 / NULL | MATCH |

**4c Sentinel year-attribution**: PASS. The year comes from the explicit `HIV_REPORTS` map in `download.py` (`2023: ("HIV Surveillance Summary Report, Georgia, 2023_updated on 3.13.26_ally.pdf", ...)`), never from a file-name regex. The 2019 name carries "12072023" and the 2023 name "3.13.26", and neither leaks. Each run also asserts that the county-table title, Table 1 title and population-table title name the year.

**4d Aggregate-row reconciliation**: aggregates come from bronze (Table 1). I parsed the districts independently: every one of the 18 districts equals its counties' sum where no county is censored, and lies within [k, 4k] above it where k counties are `<5`, in all six years (`bad {}` every year). Feasibility of the state row against counties: state ≥ district sum ≥ visible county sum every year (2019: 2504 ≥ 2493 ≥ 2351 with 67 `<5`; 2020: 2016 ≥ 2010 ≥ 1877 / 70; 2021: 2412 ≥ 2393 ≥ 2212 / 81; 2022: 2575 ≥ 2567 ≥ 2403 / 79; 2023: 2442 ≥ 2441 ≥ 2280 / 69; 2024: 2485 ≥ 2479 ≥ 2335 / 67). These sums match the structure doc's statistics. Nothing is derived by aggregation and no `.mean()` is taken: PASS. Disclosure: the only residual the gold allows is Georgia minus the visible county sum, which spreads over 67-81 censored counties plus the unassigned cases, so no single `<5` cell is revealed. District rows, which would allow a per-district residual, are not in gold, and `check_district_sums` records pass counts only.

**4e Dedup tie-break**: N/A. One report per year, no overlap years. `assert_no_natural_key_collisions` runs, and the dedup is a no-op.

**4f Suppression semantics**: `<5` → NULL count + NULL rate (2019 l.1840 `Catoosa County <5 - 70 103.6` → 13047: NULL/NULL). `-` (2019), `--` (2020-21) and `---` (2022+) → NULL rate (Tattnall 2022 `9 ---` → 9/NULL). A printed `0` with `0.0` → a real zero (`zero_is_real: true`). A rate printed on `<5` → NULL (Upson 2020). All MATCH.

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning. Passing: `contract_parquet_schema` ("All 12 parquet file(s) match the contract"), `contract_quality_sql` ("All 11 contract quality checks pass"), `grain_uniqueness`, `foreign_keys` (county_fips 159/159; tract_geoid none populated), `geography_nulling` (counties, states), `null_rate_spikes`.
- `schema_hash`: `d3775c93c7985052da8ba83e6f752e6f4aff514ad412756ab9039ce8891df142`. Contract version 1.0.0.
- **§4b / masking audit** (`_hiv.null_rates_under_rule`, called through `_null_rates_under_rule`):
  - Recorded in manifest `masked_values`: hiv_diagnoses_per_100k, 1, "rate printed on a censored count (<5) ...", [2020]; and 86, "rate printed on a count of 5-11 ...", [2019, 2020, 2021]. Per year in `notes.rate_rule_masks`: 32 / 23 / 31.
  - These counts match my independent parse: 32, 24 (23 + Upson) and 31.
  - Pinned in `EXPECTED_SMALL_COUNT_RATES` / `EXPECTED_CENSORED_COUNT_RATES`, so a re-pull that moves them stops the run.
  - Documented in the column's `null_meaning`: "The 2019-2021 rates DPH printed on 5 to 11 are NULL here too", plus the censored case.
  - Kept enforceable by the quality check `rate_exactly_where_count_zero_or_12_plus`.
  - The masks are a harmonization to DPH's stated footnote, not §4b impossibilities, and are recorded the same way. PASS. The `short_description` wording is the one gap (Fix 1).
- **§15b coverage**: the authored checks cover rows per year (160, 1 state), count never 1-4, zero count ↔ zero rate, state never censored, county sum ≤ state, year floor, tract always NULL, and the rate rule. No obvious invariant is missing: there are no categoricals, partitions or published denominator. PASS.
- **metric_component**: `num_hiv_diagnoses` is tagged `numerator` only, with no denominator (none is published, and no population column is derived). This matches data-cleaning-standards §4c ("a per-100k rate whose population denominator is unpublished flags the numerator alone"). `catalog.model_family` then routes to WLS (`rate_per_population` without a denominator → `FAMILY_WLS`), so the per-N Poisson platform bug cannot fire. No derived denominator is tagged: PASS.
- **v1 parity** (verbatim): `entry present: False` / `DIFFERS from v1` / `v1: None` / `now: 2decb981e382421ff5b2536280fd28d67ee799f8461b6cd4527cfffc22c7f209`. That means N/A: `docs/rebuild/v1-baseline.yaml` has no health entries (the baseline predates the domain).

## Cross-Era Consistency

- Eras: Table 29 "County" names (2019-21), Table 29 "Co." (2022) and Table 35 with the state row (2023-24). All three parse to 159 counties per year, and my independent parse agrees on every row. No overlap years.
- 3c cross-year NULL sweep: no `FLAG` or `INVESTIGATE` lines. NULL counts per year: num_hiv_diagnoses 67/70/81/79/69/67 (= the structure doc's `<5` counts exactly); hiv_diagnoses_per_100k 99/93/112/107/98/97 of 160.
- 3d continuity: Georgia counts 2504 → 2016 (×0.81, the documented COVID-19 testing drop) → 2412 → 2575 → 2442 → 2485. Visible county sums 2351/1877/2212/2403/2280/2335. Mean published county rate 13.1/8.1/13.0/16.1/13.0/12.5. There is no >10x jump and no 1.5-2x shift that reverts.
- The rate rule makes the eras comparable: counties with a published rate are 60/66/47 (2019-21, after masking) against 52/61/62 (2022-24). Without the masks 2019-21 would show 92/90/78, a jump at 2022 caused only by DPH's change of practice.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only the PWH columns are dropped (sibling topic), deliberately. `_typed_rows` keeps all four measures. |
| Era routing correctness | PASS | `REPORT_LAYOUT` pins table number and state-row presence per year. The row count is asserted (177/178), and any unparsed four-value line inside the table block stops the run. |
| Filter logic logged and justified | PASS | 108 district rows + 2 duplicate state rows, with reasons, in the manifest. |
| Normalization map completeness | PASS | 159/159 counties, unmapped 0. Stewart's footnote digit is stripped. |
| `strict=False` casts | PASS | `_typed_rows` casts `strict=True` after regex validation. The independent parse shows no value loss. |
| Dedup keys and tie-break | PASS (no-op) | Collision guard first. `deduplicate_by_levels` with keys per level never sees a duplicate. |
| Year extraction | PASS | Explicit map plus title assertions (4c). |
| Georgia 2019-2022 rate calculation | PASS | Verified from both printed totals. The denominator is confirmed by district-implied populations. |
| 2019-2021 rate-rule masks (86) + Upson 2020 (1) | PASS | Exactly the cells the rule names. Recorded, pinned, documented and enforced by a quality check. |
| Small-cell rule (inherit DPH, never undo) | PASS | No residual stored. The Upson 2020 rate that revealed a `<5` count is NULL. |
| Data Talk `limitations` cut (500) | MEDIUM | The kept text is 467 chars and ends after the correctional sentence: the "our calculation" Georgia rate and the rate-rule NULLs are cut (Fix 1). |
| Step 5b masking audit | PASS (prose gap in Fix 1) | |

## Required Fixes

### Fix 1: Data Talk never learns that Georgia's 2019-2022 rate is our calculation, and its key-metric line misstates the 2019-2021 NULLs as DPH's
- **Severity**: MEDIUM
- **Issue**: The health domain rule says computed figures say "our calculation" where readers see them. Its "Data Talk reads only the start of `limitations`" rule says a must-see caveat sits in a sentence ending before character 500. Data Talk's narrator gets two pieces of text: (a) `limitations` cut at the last full stop before 500, which ends after the correctional-facility sentence and drops the `STATE_ROW_SENTENCE` ("...for 2019-2022, when DPH printed no state rate, it is our calculation...") and the `RATE_RULE_SENTENCE`; and (b) the key metric's `short_description` on every result. Neither says the Georgia 2019-2022 rate is ours. Four of the six statewide rates (23.6, 18.8, 22.3, 23.6) would be narrated as DPH's, under a DPH-only Sources footer. Second, the `short_description` "NULL where DPH gives no rate (under 12 diagnoses)" is false for 86 cells: DPH printed rates on 5-11 diagnoses in 2019-2021, and the platform removed them. A user asking for Union County 2019 would be told DPH gives no rate, while the PDF prints 20.4.
- **Evidence**: `_truncate_at_sentence(limitations, 500)` returns 467 chars ending "...in Stewart County many cases are associated with a federal immigration detention facility." (full `limitations` is 1,868 chars). Contract `short_description`: "New HIV diagnoses per 100,000 residents in the year (crude); NULL where DPH gives no rate (under 12 diagnoses)." 2019 PDF l.1868 `Union County 5 20.4 33 134.6` → gold 13291 2019: 5 / NULL. The structure doc: "The '<12' footnote is not applied in this era: rates are printed on counts of 5–11". The precedent is commit 63b1b6e2 ("Data Talk now sees that rates are estimates"), which moved the MIOV estimate wording inside the cut for this reason.
- **Location**: `transform.py`, the `KEY_METRIC` column's `short_description` in `COLUMNS`, and the order and length of `LIMITATIONS` (`LEAD_SENTENCE`, `RATE_RULE_SENTENCE`, `STATE_ROW_SENTENCE`).
- **Suggested fix**: The simplest fix is to rewrite the key metric's `short_description`, which rides every result, e.g. "New HIV diagnoses per 100,000 residents (crude). NULL under 12 diagnoses (DPH's rule; the rates its 2019-2021 reports printed on 5-11 are removed). Georgia 2019-2022: our calculation from DPH's count and population." Optionally also move a short "Georgia's 2019-2022 rate is our calculation (DPH printed none)." sentence inside the first 500 chars of `limitations`. The current lead, censoring and correctional sentences already take 467 chars, and a 64-char state-rate sentence brings the four to 519. So the topic-local `LEAD_SENTENCE` must be shortened, or the correctional sentence made topic-local and shorter, before it fits. Do not edit the shared `_hiv` sentences without the sibling's agreement. After the change, check `_truncate_at_sentence(limitations, 500)` again. This is prose only: gold and `schema_hash` are unchanged.

## Notes

- schema_hash `d3775c93c7985052da8ba83e6f752e6f4aff514ad412756ab9039ce8891df142`. Validation 22/0/0. Gold sha256 (approve-topic method) `2decb981e382421ff5b2536280fd28d67ee799f8461b6cd4527cfffc22c7f209`.
- I reviewed against `_hiv.py` as of 2026-10-28 11:43:50Z, the version the current gold was built with. The sibling `people_living_with_hiv` edits the same module. A later change to its shared sentences (`CENSORING_SENTENCE`, `CORRECTIONAL_SENTENCE`, `COUNTY_GAP_SENTENCE`) or to `null_rates_under_rule` changes this contract on the next run.
- The independent-parse PDF text extractions were written to `data/_scratch/hivreview/` and removed after the review. No project file was edited.
- The 2019-2021 harmonization to DPH's stated `<12` rule makes the platform stricter than what DPH printed in those years. Per the batch instructions this is a design decision to check, not re-litigate: it is implemented correctly, disclosed in `null_meaning`, `limitations` and `usage`, and recorded on the manifest. Its served one-line description is the only gap (Fix 1).
