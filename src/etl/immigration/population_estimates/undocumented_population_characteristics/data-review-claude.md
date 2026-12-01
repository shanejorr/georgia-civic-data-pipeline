# Data Review: undocumented_population_characteristics

**Date**: 2026-09-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are correct. All 55 cells match an independent re-derivation from `cms_undoc_2024.csv` + `cms_undoc_2024.json`: 0 mismatches, with none of the transform's maps used. Every categorical map entry is semantically right, and the design choices hold up under review: a separate sibling topic, never-crossed margins, and a constant `estimator = 'cms'`. The §2a verdict (one family, split for shape) is sound. v1 parity is N/A: there is no v1 baseline for immigration topics. The three required fixes are all in served prose and change no gold value. The MEDIUM one is the contract's claim that "only CMS publishes these breakdowns", which is false: MPI publishes state profiles with country and region of birth, years of U.S. residence and age. The two LOW ones are an internal inconsistency in the rounding-interval prose, and the sibling contract's "not included: CMS's demographic breakdowns", which this topic makes stale.

## Manifest Verification

Preconditions: artifacts present; FRESH (transform mtime 03:07:41.56 < manifest 03:07:42.52 < validation 03:07:42.72, UTC 2026-09-26); `_validation.json` `passed: true` (20 pass / 0 fail / 0 warning); `read_loss` absent (0 events). Bronze freshness gate: `PASS: all 3 bronze file checksums match; no unanalyzed files`. I recomputed the SHA-256 of all three shared files myself (`f426f151…` CSV, `889d4b11…` JSON, `7e0d7399…` HTML), and each matches the structure doc's checksum table.

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| demographic | 2 | 2 (Female, Male) | 0 | PASS |
| age_bracket | 8 | 8 | 0 | PASS |
| region_of_birth | 8 | 8 | 0 | PASS |
| country_of_birth | 31 | 31 | 0 | PASS |
| years_in_us | 5 | 5 | 0 | PASS |
| estimator | 1 | 1 (`cms_undoc_2024.csv`) | 0 | PASS |

Completeness (2a): every label in the structure doc's families table appears in `bronze_values_seen`. The JSON codebook labels match the transform's `BREAKDOWNS`/`TOTAL_CODES` for all 58 codes; I printed the codebook directly (e.g. `bpl_cat_ctryp16 => 'Korea'`, `bpl_tot => 'Total: All Countries'`, `yrsusa_catp1 => 'Less than 5 years'`). Contract cross-check (2c): each column's `gold_values_produced` plus `all` equals the contract `enum` (estimator: `['cms']`, no `all`). The unmapped count is 0 everywhere (2d).

**Full map review (2b):**

- demographic: `Female → female` ✓, `Male → male` ✓. Routed through `normalize_demographic_column`; the recorded map is the effective `DEMOGRAPHIC_ALIASES` slice.
- age_bracket: `Under 5 → under_5` ✓, `5 to 17 → 5_17` ✓, `18 to 20 → 18_20` ✓, `21 to 24 → 21_24` ✓, `25 to 34 → 25_34` ✓, `35 to 44 → 35_44` ✓, `45 to 64 → 45_64` ✓, `65 and over → 65_plus` ✓. `under_5`, `5_17`, `45_64` and `65_plus` reuse the tokens `census/population_by_age` uses for identical bands; the other bands are genuinely different, so they get distinct tokens. Correct.
- region_of_birth: `Africa → africa`, `Asia → asia`, `Caribbean → caribbean`, `Central America → central_america`, `Europe → europe`, `North America → north_america`, `Oceania → oceania`, `South America → south_america`. All ✓ literally. The one semantic trap is `north_america`, which I checked independently:
  - NATIONWIDE: North America 5,135,000 = Mexico 5,098,000 + Canada 37,000 exactly.
  - Across all 52 rows, max(North America − (Mexico + Canada)) = 1,000 (Virginia), and no row has North America < Mexico.
  - Central America is below Mexico in 29 rows, so Mexico is not in Central America.

  CMS's North America is therefore Mexico + Canada, as the contract says. The contract also flags the difference from OHSS `north_america` (naturalizations and new_permanent_residents, whose descriptions confirm "Canada, Mexico, Central America and the Caribbean").
- country_of_birth: all 31 are literal snake_case, each ✓: argentina, brazil, canada, china, colombia, dominican_republic, ecuador, el_salvador, ethiopia, bangladesh, guatemala, haiti, honduras, india, jamaica, korea, mexico, nicaragua, nigeria, pakistan, peru, philippines, poland, venezuela, vietnam, nepal, afghanistan, ukraine, russia, ghana, chile.
  - `Korea → korea` rather than `south_korea` is right: the CMS label is unsplit. It matches the census `foreign_born_by_country_of_birth` convention for the ACS "Korea".
  - `china` is caveated in the limitations (whether Hong Kong and Taiwan are included is unknown).
  - COUNTRY_REGION: I re-derived it with my own geographic assignment. Max(countries − region) by region over all 52 rows is africa 0, asia 1,000, caribbean 0, central_america 1,000, europe 0, north_america 1,000, oceania −1,000, south_america 1,000, identical to the manifest's `country_region_check`.
- years_in_us: `Less than 5 years → under_5` ✓, `5 to 9 years → 5_9` ✓, `10 to 14 years → 10_14` ✓, `15 to 19 years → 15_19` ✓, `20 years and over → 20_plus` ✓. The semantics check against CMS's own `yrimmig` family for Georgia, at a 2024 reference:

  | years_in_us band | Value | yrimmig equivalent |
  |---|---|---|
  | under_5 | 184,000 | "2020 onward" 184,000 |
  | 5_9 + 10_14 | 160,000 | "2010 to 2019" 159,000 |
  | 15_19 | 40,000 | "2005 to 2009" 40,000 |
  | 20_plus | 118,000 | pre-2005 bands 7+14+32+66 = 119,000 |
- estimator: `cms_undoc_2024.csv → cms` ✓. This is the sibling's vocabulary, and the sibling gold's CMS row is `2024 | null | cms | 502000 | null`.

**2e Asian/PI conflation:** N/A. Gold `demographic` holds only `all`/`female`/`male` (categories aggregate/gender), and the race-bucket script printed `Race buckets present: []`. The bronze grep hits only the exclusion reason (`race` (CMS does not say whether Pacific Islanders fall in "Asian…`). Race was deliberately not served, which is the correct §5b call.

**2f Mutual exclusivity:** PASS, single convention (sex only; no rollup key).

**Row counts:**

| Year | Bronze rows | Filtered (explicit) | Gold rows | Notes |
|---|---|---|---|---|
| 2024 | 52 (51 states + NATIONWIDE) | 51 ("other states and the NATIONWIDE row (Georgia only)") | 55 | The 1 Georgia row unpivots to 1 total + 2 + 8 + 8 + 31 + 5 = 55 |

The actual parquet row count is 55 (`year=2024/states.parquet`), equal to the manifest `total_gold` of 55. The JSON codebook is recorded as 153 "rows" (keys), which matches the 153 keys I printed.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `statefips`/`statename` | (`county_fips` NULL, state rows) | MAPPED (Georgia `13` only) |
| filename `_2024` | `year` = 2024 | MAPPED |
| (source) | `estimator` = `cms` | MAPPED |
| `sex_catp1`/`p2` | `demographic` | MAPPED |
| `age_catp1`–`p8` | `age_bracket` | MAPPED |
| `bpl_cat_contp1`–`p8` | `region_of_birth` | MAPPED |
| `bpl_cat_ctryp1`–`p31` | `country_of_birth` | MAPPED |
| `yrsusa_catp1`–`p5` | `years_in_us` | MAPPED |
| `yrsusa_tot` (= `age_tot` = `sex_tot` = `bpl_tot`) | `estimated_population` on the all-`all` row | MAPPED. All four totals are equal in all 52 rows (script: `rows where 4 totals differ: []`) |
| `entry_*` | — | CORRECTLY EXCLUDED. `entry_tot` 130,000 ≠ 502,000; the bands (45+36+31+15+2 = 129,000) are an undefined universe |
| `race_*` | — | CORRECTLY EXCLUDED (§5b: Asian vs Other non-Hispanic PI placement is unknown) |
| `lim_*` | — | CORRECTLY EXCLUDED. The parts 19+43+39+5+18+129 = 253,000 exceed `lim_tot` 193,000, so the categories overlap |
| `yrimmig_*` | — | CORRECTLY EXCLUDED (re-banding of `yrsusa`, verified above) |
| socio-economic families, `famsize`, `inctot16a` | — | CORRECTLY EXCLUDED (sub-universe denominators, or undefined floats) |
| NATIONWIDE and other states | — | CORRECTLY EXCLUDED (used in the region-mapping check) |

No gold column is fabricated. The rename maps are keyed on codebook codes and asserted against the JSON labels before the CSV is read, and a missing CSV column raises.

**Contract prose fidelity:** I checked the prose against the structure doc, the about page and the bronze.

- The year range, the `--` → NULL scheme, the no-percentage scale, the sex-only demographic convention and every `not_in_gold` claim agree. I verified each figure: 253,000 vs 193,000; age 501,000; countries 472,000; ±16,000 = 32 × 500; the method description against the about page ("logical edits", "population controls, for 145 countries or areas", "adjustments … to account for undercount"; Robert Warren 2021).
- Two contradictions remain: Fix 1 ("only CMS publishes these breakdowns") and Fix 2 (the rounding-interval example).

## Value-Level Spot Checks

**Full-coverage trace:** I rebuilt every expected cell from the raw CSV Georgia row and the JSON codebook with my own token function, not the transform's maps, and compared all 55 against gold. Result: `expected cells 55`, `mismatches: []`.

Extreme rows (4a):

| Trace | Bronze (Georgia row, `cms_undoc_2024.csv`) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max | `yrsusa_tot '502000'` (`age_tot`, `sex_tot`, `bpl_tot` all `'502000'`) | all-`all` row = 502,000 | 502,000 | MATCH |
| Global min (region) | `bpl_cat_contp7 '1000'` (Oceania) | region_of_birth=oceania → 1,000 | 1,000 | MATCH |
| Global min (country) | `bpl_cat_ctryp27 '1000'` (Afghanistan); also p1, p3, p7, p20, p23, p26, p29 = `'1000'` | 1,000 each | 1,000 each | MATCH (9 Georgia cells equal 1,000, all on birthplace rows) |
| Largest breakdown cell | `bpl_cat_contp6 '169000'` (North America), `bpl_cat_ctryp17 '168000'` (Mexico) | 169,000 / 168,000 | 169,000 / 168,000 | MATCH |

Ordinary traces (4b):

| Breakdown | Bronze value | Gold | Verdict |
|---|---|---|---|
| Sex | `sex_catp1 '223000'`, `sex_catp2 '279000'` | female 223,000 / male 279,000 | MATCH |
| Age | `age_catp8 '4000'` | age_bracket=65_plus: 4,000 | MATCH |
| Years in U.S. | `yrsusa_catp5 '118000'` | years_in_us=20_plus: 118,000 | MATCH |
| Country | `bpl_cat_ctryp24 '51000'` (Venezuela) | 51,000 | MATCH |

- **4c Sentinel year-attribution:** N/A. Year comes from the `DATA_YEAR = 2024` constant tied to the pinned filename `cms_undoc_2024.csv`; no year is parsed from strings.
- **4d Aggregate reconciliation:** the aggregates come from bronze, so I ran the feasibility screen on every family and all 52 rows, excluding rows with `--`:

  | Family | Rows tested | Parts − total range | Over tolerance |
  |---|---|---|---|
  | years in U.S. | 52 | −2,000 (North Dakota) … +1,000 (Vermont) | none |
  | age | 52 | −2,000 (Minnesota) … +2,000 (Tennessee) | none |
  | sex | 52 | −1,000 … +1,000 | none |
  | region | 11 | largest gap −15,000 (NATIONWIDE) | NATIONWIDE only |

  Georgia's gaps are 0 / −1,000 / 0 / 0 against tolerances of 3,000 / 4,500 / 1,500 / 4,500. Every parent is at least its largest child (502,000 ≥ 184,000; each region ≥ its countries within rounding). The NATIONWIDE region gap is an observation, not a Georgia defect (see Notes).
- **4e Dedup tie-break:** N/A. There is one file and one year, and each gold cell is one bronze cell. The collision guard runs, and the dedup safety net must remove 0 rows.
- **4f Suppression:** Georgia has no `--` cell. I checked the transform's parsing on Alabama's row, which has 16 `--` cells: `row_values` returned `None` for `bpl_cat_ctryp1`, `p3`, `p6`, … A `--` injected into `age_catp1` raises ``test age_catp1: `--` outside the birthplace columns``. Marker counts match the structure doc: 730 in the country columns, 85 in the region columns, 0 elsewhere.

## Validation Cross-Read

- `_validation.json`: 20 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` ("All 20 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` (`demographic -> demographics: all 3 keys resolve`; county_fips has no populated keys) all pass. `disclosure_control` passes; the topic is in `exempt_topics` (`src/utils/validators.py`, the working-tree diff adds it).
- `schema_hash`: `8bef27a49d9fbd3708ec8dcf02d72163335f8e2c64cb2114fd347f5bd529d22d`.
- **§4b masking audit:** no `_null_*` helpers, no `strict=False` casts and no `masked_values` section. There are no masks, and that is correct: every value is a non-negative published count, and a non-integer or non-numeric cell raises.
- **§15b coverage judgment:** complete. The 12 authored checks cover:
  - state-only rows
  - never crossed
  - exactly one total row per estimator-year
  - every breakdown complete (2/8/31/5/8)
  - four partition reconciliations with per-cell rounding tolerance, skipped when a part is withheld
  - countries ≤ total + 16,000
  - countries within their region
  - multiples of 1,000
  - NULL only on birthplace rows

  I found no unauthored obvious invariant.
- **v1 parity:** `docs/rebuild/v1-baseline.yaml` has no entry for `immigration/population_estimates/undocumented_population_characteristics` (`entry: None`), so `N/A — no v1 baseline`.
- **Sibling invariance:** the sibling `undocumented_population_estimates` gold hash is `a360d956216b52f6151c59b1f54343db924d5f3043ce1f3114ac8ebcad8cedd1`, a MATCH with its approved baseline. The "served sibling stays byte-identical" claim holds. The sibling reads the same headline cell (`CMS_HEADLINE = "yrsusa_tot"`).

**§2a / shape verdict (critical review):** PASS.

- **One family:** every category count partitions the CMS stock (countries are a subset), and `estimated_population` is the only metric and the key metric.
- **Split for shape:** the split rests on the §2a coverage test. Put into the sibling, the breakdown columns would be `all` on 52 of 53 rows, and every breakdown filter under pew/mpi/dhs_ohss would return nothing. That is structurally different coverage, which is the rule's signal of two datasets.
- **"Do not over-split" does not bite:** this topic carries its own total, so shares and partition checks stay within one table; the §15b reconciliations above prove that. The shared 502,000 total is disclosed in both directions in this topic's `limitations`, and in the sibling's once Fix 3 lands.
- **Never-crossed margins:** this has precedent (`naturalizations`/`new_permanent_residents` `country_and_region_never_crossed`, `deportation_detainers` `breakdowns_never_crossed`) and faithfully reflects that CMS publishes no crosses. The `usage` text states the one-breakdown-at-a-time rule.
- **Constant `estimator = 'cms'`:** keeping it is justified, more than the transform claims. MPI does publish state profiles (see Fix 1), so a later estimator's profile is a realistic additive enum value. It keeps `link_query` joins to the sibling on `(estimator, year)` trivial. Its only cost is a one-option required single-select in the Data Explorer.
- **Residual risk (not a fix):** Data Talk may route a bare "how many undocumented immigrants in Georgia" question here and answer with CMS's 502,000 alone, the highest of the four estimates (340,000–502,000). The limitations point to the sibling; worth an eval case.

## Cross-Era Consistency

There is a single era and a single year (2024), so there are no overlap years and no era boundaries, and 3d continuity is not applicable. The cross-year NULL sweep printed no FLAG or INVESTIGATE lines: the metric is 0% NULL (manifest `null_count: 0`) and no categorical is NULL. The year label is consistent with `years_in_us` at a 2024 reference; the `yrsusa`/`yrimmig` alignment under Manifest Verification is the evidence.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Every needed code is asserted present in the CSV and in the codebook. Unread families are listed in the manifest `notes.georgia.not_read` with reasons |
| Era routing | N/A | One file, one layout |
| Filter logic logged and justified | PASS | 51 rows filtered with reason (`filtered_explicit_by_reason`); a Georgia row count other than 1, or a name other than "Georgia", raises |
| Normalization map completeness | PASS | 55 codes (4 totals + 2 + 8 + 8 + 31 + 5) cover every family in the structure doc's families table |
| `strict=False` casts | PASS | None. `_cell` raises on non-numeric, negative or non-integer cells; `--` is allowed only in `SUPPRESSIBLE` columns |
| Dedup keys and tie-break | PASS | Keys are `STATE_KEYS` = the full grain minus county. The safety net asserts 0 rows removed |
| Year extraction | PASS | `DATA_YEAR = 2024`, the constant paired with the pinned `CSV_NAME`. A new release also fails `EXPECTED_GEORGIA` |
| §4b masks (Step 5b) | N/A | None needed or present |
| Hard-coded expected cells | PASS (note) | `EXPECTED_GEORGIA` pins all 55 cells. They agree with bronze by independent trace, so the pin is a parse assertion, not a substitute for reading |

## Required Fixes

### Fix 1: Served prose falsely says only CMS publishes these breakdowns
- **Severity**: MEDIUM
- **Issue**: The contract makes a factual claim about other publishers that is false, in text Data Talk and MCP `describe_dataset` ground on. `limitations` says "only CMS publishes these breakdowns, so this topic has CMS alone". The `estimator` description says CMS is "the only one of the four estimators in undocumented_population_estimates that publishes state breakdowns". A user asking "does MPI break down Georgia's unauthorized population by country of birth?" would get a grounded "no".
- **Evidence**:
  - The structure doc scopes the claim to the archived file: "CMS is the only one of the four estimators whose state file carries these breakdowns".
  - MPI's data hub publishes per-state "Profile of the Unauthorized Population" pages, e.g. `migrationpolicy.org/data/unauthorized-immigrant-population/state/NY`. They list "Top Countries of Birth", "Regions of Birth", "Years of U.S. Residence" (Less than 5 / 5 to 9 / 10 to 14 / 15 to 19 / 20 or more) and "Age".
  - MPI's fact sheet says its tool "offers detailed sociodemographic profiles for the United States, 41 states (plus the District of Columbia)". Georgia (479,000, 6th largest) is among them.
  - DHS OHSS also publishes country-of-birth and age/sex tables, though they are national only; the sibling contract itself says "DHS's country-of-birth and age/sex tables".
- **Location**: `build_limitations()` (sentence 2) and `contract_columns()` → `estimator` description in transform.py; also the module docstring ("Only CMS publishes breakdowns").
- **Suggested fix**: Scope the claim to what is collected. For example: "only CMS's released state file carries these breakdowns among the four estimators' files collected here; MPI publishes state profiles with differently banded breakdowns on its website, which are not collected". In the estimator description: "the only estimator whose collected state file includes breakdowns". Re-run the transform; gold and `schema_hash` are unchanged (prose only).

### Fix 2: Rounding-interval example contradicts the stated birthplace withholding rule
- **Severity**: LOW
- **Issue**: `limitations` says every value "is within 500 of CMS's unrounded estimate (a published 1,000 means 500-1,499)". In the same text: "CMS does not show a country or region with fewer than 1,000 undocumented residents in a state". The `null_meaning` also says "fewer than 1,000 people". If birthplace values under 1,000 are withheld, a published birthplace 1,000 means 1,000–1,499, not 500–1,499. All 9 of Georgia's published 1,000s are birthplace cells (`bpl_cat_contp7`, `bpl_cat_ctryp1/3/7/20/23/26/27/29`), so the example applies exactly where it conflicts.
- **Evidence**:
  - The sibling structure doc reads `--` as "NULL-suppressed (a value 1–999)", citing the site's statement that countries "with fewer than 1,000 estimated undocumented residents" are not shown.
  - Bronze birthplace columns contain 815 `--`, 317 `1000` and 0 zeros. Non-birthplace columns contain 457 zeros, which is consistent with plain nearest-1,000 rounding there.
  - Whether CMS applies the under-1,000 rule before or after rounding is not stated. The two sentences cannot both hold for a birthplace 1,000.
- **Location**: `build_limitations()` (the rounding sentence) in transform.py.
- **Suggested fix**: Qualify the example, e.g. "(a published 1,000 means 500–1,499 on sex, age and years-in-U.S. rows; on birthplace rows, where CMS says it withholds values under 1,000, a published 1,000 is at least 1,000)". Alternatively, drop the numeric example and keep "within 500". Prose only.

### Fix 3: Sibling contract still says CMS's breakdowns are "not included"
- **Severity**: LOW
- **Issue**: Once this topic is served, the approved sibling's `limitations` sentence "Also not included: CMS's demographic breakdowns of its estimate …" becomes misleading. The breakdowns are on the platform, in this topic, and the sibling's served text neither says so nor names this topic. Data Talk, grounded on the sibling, would tell users the breakdowns are unavailable.
- **Evidence**: `contracts/immigration/undocumented_population_estimates.odcs.yaml:100` reads "Also not included: CMS''s demographic breakdowns". `grep undocumented_population_characteristics` over the sibling transform and contract finds no pointer. This topic's `limitations` does point back ("the same CMS figure served as estimator = 'cms', year = 2024 in undocumented_population_estimates").
- **Location**: the sibling's `src/etl/immigration/population_estimates/undocumented_population_estimates/transform.py` (limitations builder, around line 1555; docstring line 67 "deferred"). That file is currently being edited in the working tree by another change, so coordinate.
- **Suggested fix**: Change the sentence to point here, e.g. "CMS's breakdowns of its 2024 estimate (sex, age, region and country of birth, years in the U.S.) are served in undocumented_population_characteristics; its race, liminal-status and socio-economic tables are not included". Re-emit the sibling contract (prose only: no `schema_hash` or `version` change, and the gold stays byte-identical to `a360d956…`). Land it with, or after, this topic's approval.

## Notes

- `schema_hash`: `8bef27a49d9fbd3708ec8dcf02d72163335f8e2c64cb2114fd347f5bd529d22d`; version 1.0.0; 55 rows in one partition `year=2024/states.parquet`; the metric has 0 NULLs, min 1,000, max 502,000.
- Validation: 20/0/0; contract quality SQL 20/20. Bronze freshness PASS (3/3 checksums, recomputed independently).
- **CMS regions are not quite exhaustive nationally.** NATIONWIDE regions sum to 14,596,000 against a total of 14,611,000 (−15,000, beyond the 4,500 rounding tolerance), so about 0.1% of the national stock sits in no CMS region. Georgia's regions sum exactly to 502,000, so the served `region_of_birth_parts_reconcile_to_total` check is true for Georgia today. A future release where Georgia's unassigned share passes 4,500 would hard-fail the transform, which is the correct fail-loud behavior. No action needed.
- **`years_in_us` reference year:** the `yrsusa`↔`yrimmig` equalities (see Manifest Verification) support the contract's "years since arrival at the data year (2024)". The excluded `entry` family's first band is labeled "2020 to 2022", but it is an undefined 130,000-person universe and does not bear on the served columns.
- **Hard-coded Georgia figures in prose:** 501,000; 253,000 vs 193,000; 184,000. They are correct against the pinned bronze and guarded by `EXPECTED_GEORGIA` and the checksums. A new release would need the prose revisited along with the pins.
- Positioning: this topic adds a new public surface (CMS characteristics of the undocumented population). Flag Shane to update the wiki positioning note on coverage after approval.
