# Data Review: naturalizations

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold is accurate. I rebuilt all 45 expected rows straight from the bronze workbook with openpyxl and the shared `served_country()` map, and every one matches gold (`mismatches []`). The 10 `all`×`all` totals are OHSS's published Table 23 Georgia values, not recomputed sums. DHS's earlier, unrounded Yearbook 2022 Table 22 corroborates them independently for FY2015–FY2022. Both categoricals map 100% of what bronze publishes (168/168 country labels, 7/7 regions), and the REGION block is never crossed with or mixed into `country_of_birth`. v1 parity: **N/A: no v1 baseline** (immigration postdates it). There are no Required Fixes. One LOW judgment call remains: gold's `china` means the People's Republic only, with Hong Kong and Taiwan in `other`, but the census domain's `china` slug includes both. This contract does not say so.

## Manifest Verification

Preconditions: FRESH. Transform mtime 03:04:09Z < manifest `generated_at` 03:04:19Z < validation 03:06:41Z (2026-09-24 UTC). `_validation.json` `passed: true`. `read_loss` events: 0. The section is absent because `record_read_loss` recorded parsed = openpyxl counts: 63 non-blank rows for `Table 23` and 187 for `NATZSuppTable1`. Both match my own openpyxl count: 189 sheet rows minus blank rows 2 and 5.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| `country_of_birth` | 168 | 168 (all COUNTRY-block labels in the structure doc, incl. `All other countries2`, `Unknown`) | 0 | PASS |
| `region_of_birth` | 7 | 7 (`Africa` … `Unknown`, the full REGION block) | 0 | PASS |

**2a Completeness.** PASS. The structure doc's 168-label COUNTRY list and 8-label REGION list (minus the two `Total` rows, which are cross-checks) equal `bronze_values_seen` exactly.

**2b Correctness.** Every entry reviewed.

`country_of_birth`, the 26 served countries (each a single OHSS cell; the transform asserts `ohss_cells == 1`):

| Bronze | Gold | Correct? |
|--------|------|----------|
| Afghanistan | afghanistan | yes |
| Bangladesh | bangladesh | yes |
| Brazil | brazil | yes |
| Burma | burma | yes (OHSS's name for Myanmar) |
| China, People's Republic | china | yes, mechanically. Scope is PRC only; see Judgment Call 1 |
| Colombia | colombia | yes |
| Cuba | cuba | yes |
| Dominican Republic | dominican_republic | yes |
| El Salvador | el_salvador | yes |
| Ethiopia | ethiopia | yes |
| Ghana | ghana | yes |
| Guatemala | guatemala | yes |
| Haiti | haiti | yes |
| Honduras | honduras | yes |
| India | india | yes |
| Iran | iran | yes |
| Jamaica | jamaica | yes |
| Kenya | kenya | yes |
| Korea, South | south_korea | yes (comma inversion; matches the enforcement vocabulary) |
| Mexico | mexico | yes |
| Nigeria | nigeria | yes |
| Pakistan | pakistan | yes |
| Philippines | philippines | yes |
| United Kingdom | united_kingdom | yes |
| Venezuela | venezuela | yes |
| Vietnam | vietnam | yes |
| Unknown | unknown | yes (country of birth not recorded) |

`country_of_birth` → `other` (141 labels; all correct, each a country outside the served 26 or OHSS's residual row):
Albania, Algeria, American Samoa, Angola, Antigua and Barbuda, Argentina, Armenia, Australia, Austria, Azerbaijan, Bahamas, Bahrain, Barbados, Belarus, Belgium, Belize, Benin, Bhutan, Bolivia, Bosnia and Herzegovina, Bulgaria, Burkina Faso, Burundi, Cabo Verde, Cambodia, Cameroon, Canada, Central African Republic, Chile, Congo, Democratic Republic, Congo, Republic, Costa Rica, Cote d'Ivoire, Croatia, Cyprus, Czechia, Czechoslovakia (former), Denmark, Djibouti, Dominica, Ecuador, Egypt, Eritrea, Estonia, Fiji, Finland, France, Gabon, Gambia, **Georgia (the country; correctly never the state)**, Germany, Greece, Grenada, Guinea, Guyana, Hong Kong, Hungary, Indonesia, Iraq, Ireland, Israel, Italy, Japan, Jordan, Kazakhstan, Kosovo, Kuwait, Kyrgyzstan, Laos, Latvia, Lebanon, Liberia, Libya, Lithuania, Malawi, Malaysia, Mali, Mauritania, Micronesia, Federated States, Moldova, Mongolia, Montenegro, Morocco, Nepal, Netherlands, New Zealand, Nicaragua, Niger, North Macedonia, Norway, Panama, Paraguay, Peru, Poland, Portugal, Qatar, Romania, Russia, Rwanda, Saint Kitts and Nevis, Saint Lucia, Saint Vincent and the Grenadines, Samoa, Saudi Arabia, Senegal, Serbia, Serbia and Montenegro (former), Sierra Leone, Singapore, Slovakia, Somalia, South Africa, South Sudan, Soviet Union (former), Spain, Sri Lanka, Sudan, Suriname, Sweden, Switzerland, Syria, Taiwan, Tajikistan, Tanzania, Thailand, Togo, Tonga, Trinidad and Tobago, Tunisia, Turkey, Turkmenistan, Uganda, Ukraine, United Arab Emirates, United States, Uruguay, Uzbekistan, Yemen, Zambia, Zimbabwe, `All other countries2` (OHSS residual, <100 nationally).

`region_of_birth`:

| Bronze | Gold | Correct? |
|--------|------|----------|
| Africa | africa | yes |
| Asia | asia | yes |
| Europe | europe | yes |
| North America | north_america | yes. Composition screen below confirms OHSS's North America includes Mexico, Central America and the Caribbean, so the slug stays distinct from census `northern_america` (Canada, Bermuda, Greenland, St. Pierre) on purpose |
| Oceania | oceania | yes |
| South America | south_america | yes |
| Unknown | unknown | yes (Georgia 290 = COUNTRY-block `Unknown` 290; national 7,970 = 7,970) |

Region composition screen: I assigned the 168 Georgia country cells to regions and compared the sums with the published REGION cells. Output: `North America … GA 7340 vs 7360 (diff 20)`, `South America … GA 2290 vs 2290 (diff 0)`, `Africa … GA 3700 vs 3740 (diff 40)`, `Oceania … GA 60 vs 70 (diff 10)`, `Europe … GA 1760 vs 1750 (diff -10)`, `Asia … GA 9310 vs 9290 (diff -20)`. Every region agrees within rounding and the unassignable residual row (70), so no region label is swapped. Nationally, `Canada national 11290 Mexico 107670` against a North America total of 284,400 confirms the North America composition claim in the contract.

**2c Contract cross-check.** PASS. `country_of_birth` `gold_values_produced` (28) plus `all` equals the contract enum (29). `region_of_birth` (7) plus `all` equals the enum (8).

**2d Unmapped.** PASS. Both `unmapped_count: 0`. The country map also fails closed (`country_slug` raises on an unseen label).

**2e Asian/PI.** N/A. There is no `demographic` column (`SKIP: no demographic column`; `NO_NHPI_LABEL_IN_BRONZE`).

**2f Mutual exclusivity.** N/A for demographics. The analogous partition rule holds. Named countries, `other` and `unknown` are disjoint: the transform asserts each named value is one cell, and `other` takes exactly the 141 remaining cells. Regions are OHSS's disjoint blocks. The two axes are never crossed (quality check `country_and_region_never_crossed`), so neither axis's parts are double-counted with the other's.

### Row-count reconciliation

| Year | Bronze | Filtered (explicit) | Gold | Explanation |
|------|--------|--------------------|------|-------------|
| 2015–2023 (each) | 56 | 55 | 1 | Table 23 column of 56 rows; the Georgia row is kept, and Total, Other1, Unknown and the 52 other states/territories are dropped with a reason |
| 2024 | 233 | 57 (+140 implicit) | 36 | 56 Table 23 rows + 177 Supp rows (8 REGION incl. Total + 169 COUNTRY incl. Total). Explicit drops: 55 Table 23 non-GA rows and 2 Supp `Total` cross-check rows. The remaining 140 is the `other` fold (141 cells → 1 row), documented on the manifest `notes.country_of_birth_served.other_bucket.cells = 141`. 1 + 7 regions + 28 countries = 36 |

Totals: bronze 737, gold 45. Expansion factors are identical across FY2015–FY2023. FY2024 differs only by the Supplemental Table 1 breakdown, as the structure doc describes. All 10 expected fiscal years are present.

**3b Actual parquet count.** 45 rows across the 10 `states.parquet` files equals manifest `total_gold` 45. PASS.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| Table 23 `State or territory of residence` (Georgia row) | detail level `state`, `county_fips` NULL | MAPPED |
| Table 23 `2015` … `2024` (unpivoted) | `year`, `num_naturalizations` | MAPPED |
| NATZSuppTable1 `Region and country of birth` (COUNTRY block) | `country_of_birth` | MAPPED |
| NATZSuppTable1 `Region and country of birth` (REGION block) | `region_of_birth` (optional per spec; added, never crossed) | MAPPED |
| NATZSuppTable1 `Georgia` column | `num_naturalizations` | MAPPED |
| NATZSuppTable1 `Total` column | read as parse cross-check only | CORRECTLY EXCLUDED (national) |
| NATZSuppTable1 other 55 state/territory columns | none | CORRECTLY EXCLUDED (non-Georgia) |
| Table 23 `Total`, `Other1`, `Unknown`, other states | none | CORRECTLY EXCLUDED (national/non-state) |
| Both blocks' `Total` rows | none | CORRECTLY EXCLUDED (the `all` row comes from Table 23; equal values asserted) |
| TOC, Tables 21/22/24/25, NATZSuppTable2/3 | none | CORRECTLY EXCLUDED (listed in manifest `sheets_not_read`) |

Gold columns are exactly `year, county_fips, country_of_birth, region_of_birth, num_naturalizations` (pyarrow schema of `year=2024/states.parquet`). Nothing is fabricated.

**Contract prose fidelity.** I found no contradictions with the bronze doc:
- The fiscal-year claim matches the Table 23 title "FISCAL YEARS 2015 TO 2024" and the Supp title "FISCAL YEAR 2024".
- The rounding and 0 = 0–4 statements match row 64: "To protect privacy, we round table cells to the nearest 10".
- The 18+ N-400 limitation matches row 64: "Based on N-400 data for persons aged 18 and over."
- There are no suppression markers, which matches `null_meaning` "Never NULL".
- The figures 24,820 vs 24,790, `other` 6,290 from 141 cells, 21 zero cells and `'All other countries' 70` all match executed values.
- The North America composition was verified above.
- The CBSA exclusion matches the structure doc (Table 24 includes Atlanta–Sandy Springs–Roswell).

The served-list claim ("union of Georgia's 20 leading countries … FY2024 naturalizations") holds for the naturalization ranking I can check here. Georgia's top 20 run India 2,520 … Honduras/Guatemala tied at 330, and all 20 map to served values. The two LPR rankings live in `new_permanent_residents` bronze and were not re-verified here.

## Value-Level Spot Checks

Bronze = `2026_0604_ohss_yearbook_naturalizations_fy2024.xlsx`. Sheet row numbers are Excel rows. The Georgia column of NATZSuppTable1 is index 12.

**4a Extreme rows (first)**

| Trace | Bronze (quoted) | Expected transform | Gold | Verdict |
|-------|-----------------|--------------------|------|---------|
| Global max | `Table 23` row 18: `('Georgia', 20790, 18870, 16460, 16590, 25860, 18690, 16480, 28440, 20900, 24790)`, col `2022` = 28440 | unpivot → year 2022, all/all | (2022, all, all) = 28,440 | MATCH |
| Global min | `NATZSuppTable1` row 13: `'Oceania' 4540 70` (national, Georgia) | REGION → oceania, year from title | (2024, all, oceania) = 70 | MATCH |
| FY2024 max / `all` rule | `Table 23` row 18 col `2024` = 24790. Supp row 8 `'Total' 818570 24790` and row 17 `'Total' 818570 24790` | `all` = Table 23 published total; Supp Totals are cross-checks | (2024, all, all) = 24,790. Country rows sum to 24,820 and are **not** substituted | MATCH |
| Earliest year | `Table 23` row 18 col `2015` = 20790 | year 2015 | (2015, all, all) = 20,790 | MATCH |

**4b Ordinary traces (one per source block)**

| Trace | Bronze (quoted) | Gold | Verdict |
|-------|-----------------|------|---------|
| Table 23 mid-series | row 18 col `2019` = 25860 | (2019, all, all) = 25,860 | MATCH |
| COUNTRY, comma label | row 51 `"China, People's Republic" 29200 580` | (2024, china, all) = 580 | MATCH |
| COUNTRY, comma inversion | row 101 `'Korea, South' 12760 880` | (2024, south_korea, all) = 880 | MATCH |
| COUNTRY, top value | row 89 `'India' 49700 2520` | (2024, india, all) = 2,520 | MATCH |
| COUNTRY, Burma | row 43 `'Burma' 7750 420` | (2024, burma, all) = 420 | MATCH |
| COUNTRY, state/country homonym | row 77 `'Georgia' 1230 20` | folded into `other` (manifest `born_in_country_of_georgia: 20`); never the state row | MATCH |
| COUNTRY, Unknown | row 185 `'Unknown' 7970 290` | (2024, unknown, all) = 290 | MATCH |
| COUNTRY, residual | row 184 `'All other countries2' 1450 70` | folded into `other` | MATCH |
| `other` (derived) | 141 cells, independently recomputed: `other cells 141 sum 6290` | (2024, other, all) = 6,290 | MATCH |
| REGION | row 10 `'Asia' 291930 9290`, row 12 `'North America' 284400 7360` | (2024, all, asia) = 9,290; (2024, all, north_america) = 7,360 | MATCH |

Full-table reconciliation: my independent rebuild of all 45 expected keys printed `expected rows 45` and `mismatches []`.

**4c Sentinel year-attribution.** PASS. The years come from Table 23's integer headers, which are asserted equal to the title span via `TABLE23_TITLE_YEARS`, and from the Supp title `FISCAL YEAR (\d{4})`. Trace: the Supp title "…REGION AND COUNTRY OF BIRTH: FISCAL YEAR 2024" gives all 35 breakdown rows `year = 2024`, and the Table 23 `2019` column gives gold year 2019 (25,860). The file's release stamp `2026_0604` is never used as a year.

**4d Aggregate-row reconciliation.** PASS.
- Derived aggregation: `other` is `pl.col("value").sum()` over 141 count cells, recomputed at 6,290. No `.mean()` anywhere.
- Published aggregates, feasibility screen:
  - The Supp Georgia Total (24,790) equals Table 23 FY2024 Georgia (24,790). The Supp national Total (818,570) equals the Table 23 national total.
  - Country partition: 24,820 vs 24,790 (gap 30, within the 169-cell rounding bound).
  - Region partition: 24,790 vs 24,790 (exact).
  - Each region reconciles to its countries' Georgia cells within ±40 (screen above).
  - Table 23 national rows minus the published Total: 0–50 per year (manifest `national_rows_sum_minus_total`).
- No impossibly-low parent: Asia 9,290 ≥ its served members' sum, and the same holds for every region.

**4e Dedup tie-break.** PASS. The FY2024 total is published in both sheets with identical values (24,790). The documented winner is Table 23 (`SOURCE_RANK` 2). `deduplicate_by_levels` keeps the higher `sort_col`, and `assert_no_natural_key_collisions` would raise first on any divergent duplicate. The transform asserts that dedup removes 0 rows. Only Table 23 emits the `(all, all)` key.

**4f Suppression semantics.** N/A for NULLs: no marker exists anywhere in the workbook (structure doc: "None. No `D`, `-`, `X`"). The rounded-zero semantics are handled correctly. For example, row 27 `'Austria' 170 0` folds into `other`. All 21 Georgia zero cells land in `other` (manifest `other_bucket.zero_cells: 21` = `georgia_country_zero_cells: 21`), so no served named-country row is a 0–4 cell. Contract `zero_is_real: false`, `suppressed_to_null: false`.

## Validation Cross-Read

`_validation.json`: passed, 20 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (all 13), `grain_uniqueness` (`['year','county_fips','country_of_birth','region_of_birth']`) and `foreign_keys` (`county_fips -> counties: no populated keys`) all pass. `disclosure_control` passes. The topic is also named in `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`, with the config comment "DHS OHSS Yearbook and county tables, already rounded/withheld by DHS".

Contract `schema_hash`: `e1d4799e39bb4084ba1bd663aba586027dba54c40e3d6d1d940d7a9d5467d0fc`.

**5b §4b masking audit.** N/A. There are no `_null_*` helpers (grep empty), no `masked_values` section, and every value is a non-negative published count or sum of counts (asserted by `assert_rounded_counts`).

**5c §15b coverage.** PASS. The authored checks cover every real cross-column invariant:
- `county_fips` always NULL
- the `all` series pinned to Table 23 (`all_totals_match_table23`)
- the axes never crossed
- the country and region sets complete together
- each partition reconciling to the total within the rounding bound
- `unknown` equal on both axes
- multiple-of-10
- never NULL

No obvious invariant is missing. The country tolerance (845) is the provable worst-case bound, loose by design; the transform's parse pins are the tight guard.

**5d v1 parity**, verbatim:
```
entry present: False
DIFFERS from v1
  v1:  None
  now: 58c6ed394cfcb1a64c4a340aa764072251d713b7d6796f00c40ac85370b05a89
```
The DIFFERS line only means there is no baseline: `docs/rebuild/v1-baseline.yaml` has no `immigration/dhs_ohss/naturalizations` entry, and the baseline predates the immigration domain. Verdict: **N/A: no v1 baseline**.

## Cross-Era Consistency

- **Overlap years:** FY2024 only. Table 23 and Supp Table 1 agree exactly: 24,790 for Georgia and 818,570 nationally.
- **3c NULL sweep:** no flags. No metric or categorical column is NULL in any year. `county_fips` is 100% NULL by design and is excluded as a key column.
- **3d Level continuity:** no >10x jump. The Georgia series swings 1.56x into FY2019 and 1.73x into FY2022, then falls back:

  | Transition | Georgia | U.S. |
  |------------|---------|------|
  | 2018→2019 | x1.559 | x1.107 |
  | 2019→2020 | x0.723 | x0.745 |
  | 2021→2022 | x1.726 | x1.191 |
  | 2022→2023 | x0.735 | x0.906 |

  Georgia's share of the U.S. total ranges from 2.0% to 3.1%. This looks like the cumulative-publication signature, but it is real source behavior:
  1. The values come from one table drawn from one System of Record snapshot ("March 2025"), not stitched editions.
  2. DHS's earlier, unrounded Yearbook 2022 Table 22 (ohss.dhs.gov/topics/immigration/yearbook/2022/table22) publishes Georgia `20,794 | 18,866 | 16,461 | 16,590 | 25,858 | 18,694 | 16,476 | 28,440` for FY2015–FY2022. These are exactly gold's rounded values.
  3. The FY2019 Naturalizations Annual Flow Report shows Georgia `16,590 2.2 25,858 3.1`, and the FY2024 flow report shows `Georgia | 28,440 | 2.9% | 20,900 | 2.4% | 24,790 | 3.0%`.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Only label, national Total (cross-check) and Georgia are read, by header name. Duplicate headers are asserted absent. The 55 other state columns are intentionally unread and logged |
| Era routing | PASS | One file. Two sheets addressed by name, headers located by column-A text, and the block membership (REGION/COUNTRY) is forward-filled and asserted contiguous |
| Filter logic logged + justified | PASS | 550 Table 23 non-GA rows and 2 Supp Total rows are recorded with reasons. The 140-row `other` fold is not a filter; it is documented on the manifest notes |
| Normalization map completeness | PASS | 168/168 country labels (fail-closed shared normalizer), 7/7 regions (strict map) |
| `strict=False` casts | PASS | `_to_count` uses `strict=False`, but `assert_rounded_counts` raises on any resulting NULL, negative or non-multiple-of-10 cell, and runs over every value cell of both sheets |
| Dedup keys + tie-break | PASS | Keys are `year, country_of_birth, region_of_birth` at state level. Higher `source_rank` wins (Table 23). Zero removals asserted |
| Year extraction | PASS | Integer headers are cross-checked to the title span, and the Supp year comes from the title (4c) |
| §4b masks (5b) | N/A | No masks |

## NEEDS_JUDGMENT

### Judgment Call 1: `china` means the People's Republic only (Hong Kong and Taiwan in `other`), unlike the census domain's `china`
- **Severity if confirmed**: LOW
- **Suspicion**: The mapping `"China, People's Republic"` → `china` is mechanically right, and it matches the immigration enforcement vocabulary (`deportation_data/_shared.py`: `"CHINA, PEOPLES REPUBLIC OF": "china"`). OHSS publishes Hong Kong and Taiwan as separate countries, and both fall into `other`. The census topic `foreign_born_by_country_of_birth`, however, serves a `china` slug that its contract says "includes Hong Kong and Taiwan". The bronze doc calls this topic "the flow counterpart to the ACS 'naturalized citizen' stock tables in the census domain", so users and Data Talk will compare the two. The naturalizations contract never says its `china` excludes Hong Kong and Taiwan.
- **Evidence available**: NATZSuppTable1 row 51 `"China, People's Republic" 29200 580`, row 87 `'Hong Kong' 1770 30`, row 162 `'Taiwan' 4770 80`. Gold `(2024, china, all) = 580`; the 110 Hong Kong + Taiwan naturalizations sit in `other` (6,290), about 19% of the `china` value. `contracts/census/foreign_born_by_country_of_birth.odcs.yaml` line 318: "china includes Hong Kong and Taiwan (their parts are on country_of_birth_detail)".
- **Why uncertain**: This contract says nothing false. "Country of birth as OHSS records it" is literally accurate, and the prose audit is limited to contradictions. The slug is a shared vocabulary decision in `dhs_ohss/_countries.py`, which also feeds `new_permanent_residents`. Whether to fix this per topic (documentation) or platform-wide (rename or align slugs across domains) is Shane's call. A smaller version of the same point may apply to `united_kingdom`: the census version includes the Crown Dependencies, while the shared normalizer carries Guernsey, Jersey and Isle of Man as separate labels. They are not in this FY2024 table, so any Crown Dependency naturalizations would fall in OHSS's residual row.
- **Location**: `_categorical_columns()` (country_of_birth `description`) and `build_limitations()` in `transform.py`; shared scope in `src/etl/immigration/dhs_ohss/_countries.py`
- **If confirmed, suggested fix**: Add one sentence to the `country_of_birth` description and `limitations`: "'china' is OHSS's 'China, People's Republic' (mainland only). OHSS reports Hong Kong and Taiwan separately, and both are in 'other', unlike the census topics' china, which includes them." Re-run the transform. This is prose only, outside `schema_hash`, with no version bump. Apply the same sentence to `new_permanent_residents`, which serves the same vocabulary.

## Notes

- `schema_hash` `e1d4799e39bb4084ba1bd663aba586027dba54c40e3d6d1d940d7a9d5467d0fc`; validation 20/0/0; 13/13 contract quality checks pass; gold sha256 `58c6ed394cfcb1a64c4a340aa764072251d713b7d6796f00c40ac85370b05a89`.
- Spec conformance (Shane 2026-09-23), all verified:
  - state grain only, with `county_fips` NULL in 45/45 rows
  - key metric `num_naturalizations`, `unit: count`
  - the `all` value is OHSS's published Total, never a sum
  - FY2015–FY2023 are `all` only, one row each
  - the REGION block is served as `region_of_birth`, never mixed into `country_of_birth`, and never crossed
  - `zero_is_real: false`, `suppressed_to_null: false`, `default_detail: states`
  - persons aged 18+ (N-400), stated in limitations and the column description
  - federal fiscal year with no `month`
  - disclosure-exempt by name
- Serving check: `recommended_query` pins every grain-contributor categorical that has a total to that total. The default therefore pins both `country_of_birth` and `region_of_birth` to `all` and returns only the total. Breaking out one axis with the other left at `all` returns a clean partition.
- Observation (non-blocking, not a data error): the emitter's auto-derived example query `SELECT * … WHERE country_of_birth = 'all' AND year = 2024` returns 8 rows: the total plus the 7 region parts. It is a `SELECT *` sample, not a sum, so it is not wrong. If the example ever misleads Data Talk, pin `region_of_birth = 'all'` too through an `example_queries=` override.
- The `other` bucket accumulates rounding error over 141 cells (its 6,290 is not an OHSS figure). The contract says so explicitly.
