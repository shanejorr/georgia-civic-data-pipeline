# Data Review: median_home_value

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a faithful carry of the ACS B25077 bronze: every traced value (global extremes, jam values, sentinel suppressions, ordinary rows at all four geography levels, and the SDU→district_code mapping) matches bronze exactly, and all sentinel/mask/filter accounting closes to the row. v1 parity: N/A — no v1 baseline (the baseline predates the census domain; script output below). Two LOW fixes: the structure doc's jam-value count is wrong by one (bronze has 7 × 9999, not 8 — gold correctly has 7), and two structural invariants documented in the contract itself (the 2000001 top-code bound; MOE-present ⟹ estimate-present) have no quality SQL enforcing them.

## Manifest Verification

`categorical_mappings` is `{}` — correct: the structure doc declares "Categorical Columns: None (no breakdown axis)" and gold carries no `demographic`/categorical column (verified gold columns: `year, county_fips, district_code, tract_geoid, median_home_value, median_home_value_moe`). Steps 2a–2d are N/A; `unmapped_count` is trivially 0.

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| (none) | 0 | n/a | 0 | N/A — no categoricals |

The only recoding in this topic is the SDU→`district_code` join (a dimension lookup, not a manifest categorical). Verified semantically in Step 4b below: bronze `school district (unified) = '00120'` ("Atlanta City School District, Georgia") → gold `district_code = '761'` (dim: "Atlanta Public Schools", `district_census_id='00120'`, standard) — correct; SDU `'02280'` ("Fulton County School District") → `'660'` ("Fulton County") — correct. The 2 dropped SDUs/year (`00003` Fort Stewart School District — a Census-only military district; `99999` Remainder of Georgia — a state-remainder pseudo-entry) have zero rows in the districts dimension (`dim rows for SDU 00003/99999: 0`), so dropping them is the documented, correct behavior.

Row-count reconciliation (manifest `row_counts` vs executed counts):

| year | bronze (manifest) | gold (manifest) | filtered | composition check | actual gold rows |
|------|-------------------|-----------------|----------|-------------------|------------------|
| 2020 | 3138 | 3136 | 2 | 159 counties + 182 districts + 1 state + 2796 tracts = 3138; −2 SDU drops = 3136 | 3136 |
| 2021 | 3138 | 3136 | 2 | same | 3136 |
| 2022 | 3138 | 3136 | 2 | same | 3136 |
| 2023 | 3138 | 3136 | 2 | same | 3136 |
| 2024 | 3138 | 3136 | 2 | same | 3136 |

Expansion factor 0.99936 uniform across years (the 2 dropped SDUs). All 5 expected vintages (2020–2024, per the structure doc and `_acs.VINTAGES`) are present; 20 bronze files on disk = 20 `files_processed`. Actual parquet total = **15,680 rows = manifest `total_gold`** (3b PASS). Filter reason recorded: `"SDU codes with no GCD standard district (documented): ['00003', '99999']": 10` (2/year × 5).

## Column Coverage

| bronze column | gold column | status |
|---------------|-------------|--------|
| (filename vintage) | `year` | MAPPED — Int32 2020–2024; structure doc: "No year column inside the files", vintage = filename |
| `state` + `county` | `county_fips` | MAPPED — e.g. `13`+`001` → `13001` (Appling trace below) |
| `school district (unified)` | `district_code` | MAPPED — via `sdu_to_district_code` (traces below) |
| `state` + `county` + `tract` | `tract_geoid` | MAPPED — e.g. `13`+`121`+`009410` → `13121009410` |
| `B25077_001E` | `median_home_value` | MAPPED — Int64, `unit: currency`, key metric |
| `B25077_001M` | `median_home_value_moe` | MAPPED — Int64, `unit: currency`; not swapped with E (state 2024: E=303300 → median, M=1171 → moe) |
| `NAME` | — (dimension attribute) | CORRECTLY EXCLUDED — names live in dims (counties: Hancock 13141; districts: Atlanta Public Schools 761; tracts FK lists `tract_name`) |
| `state` (alone) | — (not_in_gold) | CORRECTLY EXCLUDED — constant `"13"`; verified: 0 rows with `state != '13'` across all 20 files |

Every gold column traces back to bronze (filename or geography components or E/M cells); no fabrication. `detail_level` exists only in-pipeline and is correctly dropped at export (gold files split into `states/counties/districts/tracts.parquet`).

**Contract prose fidelity** (contradictions-only audit): no contradictions found. "vintages 2020-2024" matches the files; "roughly 3 percent of tract/district medians" NULL matches the executed tract NULL rate (433/13,980 tract-rows = 3.10% across 2020–2024; gold county/state NULLs = 0, matching "county and state medians publish everywhere"); jam-value semantics match bronze reality (7 × 9999 present, 0 × 2000001 — bronze doc's "no 2000001 top-codes observed" verified). One nuance, not a contradiction: limitations say to *expect* NULLs in "tract- and district-level rows", but district-level NULLs never occur in this data (0/900 district rows NULL — the only district-grain sentinels were on the two dropped SDU rows); the sentence is conditional ("rows with thin owner-occupied markets"), so it stays accurate, if slightly over-broad.

## Value-Level Spot Checks

Extremes first (manifest per-year max/min rows), then ordinary rows per level (single era).

**Global max, `median_home_value`** — 2024 tract `13121009410` (Fulton):
- Bronze `acs5_2024_tracts_b1.json`: `{'NAME': 'Census Tract 94.10; Fulton County; Georgia', 'B25077_001E': '1760600', 'B25077_001M': '1488615', 'state': '13', 'county': '121', 'tract': '009410'}`
- Gold: `(2024, tract, 13121009410, 1760600, 1488615)` → **MATCH** (MOE is 85% of the estimate — wild-but-real, straight from bronze; limitations already warn "tract-level margins can be large relative to the estimate")

**Global max, `median_home_value_moe`** — 2022 same tract:
- Bronze: `{'B25077_001E': '1724100', 'B25077_001M': '1723303', ... 'tract': '009410'}` → Gold `(2022, 1724100, 1723303)` → **MATCH**

**Global min (jam value), all 7 rows** — e.g. 2020 tract `13051010504`:
- Bronze `acs5_2020_tracts_b1.json`: `{'NAME': 'Census Tract 105.04, Chatham County, Georgia', 'B25077_001E': '9999', 'B25077_001M': '-333333333', 'state': '13', 'county': '051', 'tract': '010504'}`
- Gold: `(2020, tract, 13051010504, 9999, NULL)` → **MATCH** (bottom-code preserved per the jam-value rule; `−333333333` "margin not appropriate" → MOE NULL)
- Executed census: bronze holds exactly 7 × `9999` (2020×3, 2021×3, 2023×1, all tract grain); gold holds exactly the same 7 GEOIDs/years, and these are precisely the 7 gold rows with median present + MOE NULL (`med_present_moe_null`: 3+3+0+1+0 = 7). Zero `2000001` in bronze and gold.

**Suppression trace (4f)** — 2024 tract `13001950202`:
- Bronze `acs5_2024_tracts_b1.json`: `{'NAME': 'Census Tract 9502.02; Appling County; Georgia', 'B25077_001E': '-666666666', 'B25077_001M': '-222222222', ...}` (78 such E sentinels in the 2024 tracts file)
- Gold: `(2024, NULL, NULL, '13001950202', NULL, NULL)` → **MATCH** — row preserved, both cells NULL

**Ordinary rows (4b)** — one per level, single era:
- State 2024 — bronze `{'NAME': 'Georgia', 'B25077_001E': '303300', 'B25077_001M': '1171', 'state': '13'}` → gold `(2024, NULL, NULL, NULL, 303300, 1171)` → **MATCH** (also matches the structure doc's stated value)
- County 2024 — bronze `{'NAME': 'Appling County, Georgia', 'B25077_001E': '76700', 'B25077_001M': '8626', 'state': '13', 'county': '001'}` → gold `(2024, '13001', 76700, 8626)` → **MATCH**
- County 2020 — bronze `{'NAME': 'Fulton County, Georgia', 'B25077_001E': '326700', 'B25077_001M': '6443', ...}` → gold `(2020, '13121', 326700, 6443)` → **MATCH**
- District 2024 — bronze `{'NAME': 'Atlanta City School District, Georgia', 'B25077_001E': '439600', 'B25077_001M': '10671', 'school district (unified)': '00120'}` → gold `(2024, district_code='761', 439600, 10671)` → **MATCH**
- District 2024 (contract example `660`) — bronze `{'NAME': 'Fulton County School District, Georgia', 'B25077_001E': '482400', 'B25077_001M': '7691', 'school district (unified)': '02280'}` → gold `(2024, '660', 482400, 7691)` → **MATCH**

**Dropped-row trace** — bronze 2024 districts: `{'NAME': 'Fort Stewart School District, Georgia', 'B25077_001E': '-666666666', 'B25077_001M': '-222222222', 'school district (unified)': '00003'}` and `{'NAME': 'Remainder of Georgia, Georgia', ..., '99999'}` → correctly absent from gold (gold has exactly 180 district rows/year = the 180 standard districts; FK check resolves all 180).

**4c sentinel year-attribution**: N/A — no year-bearing strings in bronze (structure doc: "No year column inside the files"); `grep -nE '20[0-2][0-9]|FY[0-2][0-9]' transform.py` hits only docstrings/prose/source URLs; `year` is `pl.lit(vintage)` from the filename regex.

**4d aggregate feasibility screen** (aggregates come from bronze; medians never sum, so containment screens): state median within the county [min, max] envelope all years — `2020: 190200 ∈ [44100, 362300] OK; 2021: 206700 ∈ [48400, 385600] OK; 2022: 245900 ∈ [65300, 451100] OK; 2023: 272900 ∈ [53000, 493800] OK; 2024: 303300 ∈ [65100, 550400] OK`. County-within-own-tracts screen: 1 of 795 county-years outside the observed envelope — Hancock County (13141) 2022: county 93,500 vs only non-NULL tract 87,600. Investigated and cleared: Hancock has 2 tracts; bronze shows tract 4803 suppressed (`'B25077_001E': '-666666666'`) and tract 4804 = 87,600, while the county's own published estimate is `{'NAME': 'Hancock County, Georgia', 'B25077_001E': '93500', 'B25077_001M': '7192'}` → gold 93,500 ± 7,192 = bronze exactly. The out-of-envelope flag is an artifact of tract suppression, not a defect. No `.mean()`/aggregation of medians exists anywhere in the transform.

**4e dedup tie-break**: N/A — one bronze file per (vintage, level); no overlap years; the collision guard precedes the documented moot dedup, and `grain_uniqueness` passes.

## Validation Cross-Read

`_validation.json`: **22 pass / 0 fail / 0 warning**; `passed: true`. `contract_parquet_schema` ("All 20 parquet file(s) match the contract"), `contract_quality_sql` ("All 4 contract quality checks pass"), `grain_uniqueness` (`['year','county_fips','district_code','tract_geoid']`), and `foreign_keys` ("district_code -> districts: all 180 keys resolve; county_fips -> counties: all 159 keys resolve; tract_geoid -> tracts: all 2796 keys resolve") all pass (5a PASS). Contract `schema_hash`: `1fbc1229f45859a6a007279b512374aebc9b5b25432bfea407aa983243e75547`.

**§4b masking audit (5b)**: one mask helper (`_acs.null_sentinels`, threshold ≤ −222,222,222). Manifest `masked_values` has 10 entries (E and M × 5 years), each with count + reason + years. Counts verified against an independent bronze sentinel census: E sentinels in tracts files = 89/95/88/83/78 (2020–2024) — exactly the manifest E counts; M masked = E + the `−333333333` rows (3/3/0/1/0) = 92/98/88/84/78 — exactly the manifest M counts. Bronze totals (443 E, 450 M) reconcile fully once the 10 sentinel-bearing dropped SDU rows (2/year, correctly recorded as *filtered*, not masked) are added. Mask handling is documented in the contract: the median column description says "NULL when the source could not compute a median" and MOE carries `null_meaning` ("The source published no margin (annotation sentinel)..."). Range guards keeping the mask enforceable: `median_home_value_positive` (> 0) and `median_home_value_moe_non_negative` (≥ 0) — the all-negative sentinel family can never re-enter at rest. PASS.

**§15b coverage judgment (5c)**: the 4 authored checks cover non-empty, positivity, MOE non-negativity, and the one-FK-per-row structural fact. Two further invariants are documented in the contract itself but unenforced — the structural top-code (contract `jam_values`: 2000001 = "$2,000,000 or more", so no non-NULL value can exceed 2000001) and the MOE-implies-estimate co-null (executed: `med_null_moe_present = 0` in every year). See Fix 2.

**v1 parity (5d)** — script output verbatim:

```
DIFFERS from v1
  v1:  None
  now: d5588b332414d9f274b369f48ae92cfbb34769b814d6538824025fa0a3015770
baseline has any census keys: False
```

N/A — no v1 baseline (the baseline predates every non-education domain; no `census/` keys exist).

## Cross-Era Consistency

Single era (pinned-variable API pull, vintages 2020–2024) — no era boundaries, no overlap years. Cross-year NULL sweep (3c): `median_home_value` null pcts 2020:0.0284, 2021:0.0303, 2022:0.0281, 2023:0.0265, 2024:0.0249; `median_home_value_moe` 0.0293/0.0312/0.0281/0.0268/0.0249 — stable, monotone-decreasing, identical to the manifest `metric_stats`; no ~100%-NULL year on any column (Risk 2 PASS). Year-over-year level continuity (3d): state series 190,200 → 206,700 → 245,900 → 272,900 → 303,300 (ratios 1.087 / 1.190 / 1.110 / 1.111 — monotone, smooth, consistent with 2020–2024 housing appreciation; no >10x jump, no 1.5–2x spike-and-revert); county means 133.9k → 141.5k → 165.6k → 180.8k → 197.9k, same shape. All NULL medians sit at tract grain only (89/95/88/83/78 per year), matching the structure doc's "zero sentinels at county/state grain".

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | `require_columns(["B25077_001E","B25077_001M"])` hard-fails on schema drift; `NAME` drop is deliberate (names in dims); geography components explicitly assembled |
| Era routing correctness | PASS | Single era; `FILE_RE` + `LEVEL_TO_DETAIL` raise on any unexpected file/level |
| Filter logic logged + justified | PASS | SDU drops logged and recorded on the manifest with the exact codes (`['00003','99999']` ×10); both verified unmappable (0 dim rows) |
| Normalization map completeness vs structure doc | N/A | No categorical columns |
| `strict=False` casts | PASS | None — both metric casts are `strict=True`; premise verified: 0 JSON nulls and 0 non-integer-string cells in E/M across all 20 files |
| Dedup keys + tie-break | PASS | Per-level `GEO_KEYS_BY_DETAIL`; collision guard precedes the (documented moot) dedup; grain uniqueness validated |
| Year extraction | PASS | From filename regex only; no in-file year strings exist to mis-attribute |
| §4b masking recorded + documented | PASS | All 10 masked entries tie out to an independent bronze sentinel census (see 5b) |
| Quality-coverage gap (top-code bound, MOE⟹estimate co-null unenforced) | LOW | Contract documents both structural facts; no quality SQL enforces them — Fix 2 |
| Structure-doc jam-value count wrong (8 vs actual 7) | LOW | Bronze holds 7 × 9999; gold correctly has 7; doc says 8 — Fix 1 |

## Required Fixes

### Fix 1: bronze-data-structure.md overcounts the 9999 jam values (8 → 7)
- **Severity**: LOW
- **Issue**: The suppression-marker table in `bronze-data-structure.md` states `9999 × 8 ("$9,999 or less" bottom-code, all at tract grain)`. An executed census of all 20 bronze files finds exactly **7** occurrences of `B25077_001E = 9999` (2020×3, 2021×3, 2023×1, all in tracts files). Gold faithfully preserves all 7 — the doc, not the data, is wrong. The phantom 8th count will mislead future reconciliation (e.g., the manifest-vs-bronze sentinel tie-out in 5b).
- **Evidence**: Executed output: `9999 sightings in bronze: 7` — `('acs5_2020_tracts_b1.json', 'Census Tract 406.17, Clayton County, Georgia')`, `('acs5_2020_tracts_b1.json', 'Census Tract 105.04, Chatham County, Georgia')`, `('acs5_2020_tracts_b1.json', 'Census Tract 1.01, Dougherty County, Georgia')`, `('acs5_2021_tracts_b1.json', 'Census Tract 105.04, Chatham County, Georgia')`, `('acs5_2021_tracts_b1.json', 'Census Tract 406.17, Clayton County, Georgia')`, `('acs5_2021_tracts_b1.json', 'Census Tract 76.03, Fulton County, Georgia')`, `('acs5_2023_tracts_b1.json', 'Census Tract 406.17; Clayton County; Georgia')`. Gold `median==9999 rows: 7` with the same year/GEOID pairs. The doc line: `| B25077_001E jam values | 9999 × 8 ...` in `data/bronze/census/acs/median_home_value/bronze-data-structure.md`.
- **Location**: `data/bronze/census/acs/median_home_value/bronze-data-structure.md`, "Suppression Markers" table (not transform.py — gold is correct)
- **Suggested fix**: Change `9999 × 8` to `9999 × 7` in the suppression table (and re-derive the count if the doc is ever regenerated).

### Fix 2: Author quality SQL for the contract's own structural invariants (top-code bound; MOE ⟹ estimate)
- **Severity**: LOW
- **Issue**: Two structural facts about B25077 are documented in the contract but have no enforcing quality check, so a regression could silently violate them at rest: (a) the median is top-coded at 2000001 (the contract's `jam_values` declares 2000001 = "$2,000,000 or more"), so `median_home_value > 2000001` is structurally impossible — only the lower bound (`> 0`) is currently checked; (b) a published MOE always accompanies a published estimate — executed gold shows `med_null_moe_present = 0` in every year (the reverse does not hold: the 7 jam rows legitimately have median present + MOE NULL). Un-authored invariants are unenforced forever (§15b). Severity held at LOW rather than the §15b-default MEDIUM because the failure mode is remote (the `strict=True` cast already hard-fails non-numeric drift, and the sibling `median_household_income` contract follows the identical checks-only-lower-bound convention).
- **Evidence**: Contract `jam_values` block: `- value: 2000001 meaning: $2,000,000 or more (top-coded)` with no corresponding quality entry (`quality` names executed from the contract: `['non_empty', 'median_home_value_positive', 'median_home_value_moe_non_negative', 'at_most_one_geography_fk_per_row']`). Executed co-null table: per-year `med_null_moe_present` = 0, 0, 0, 0, 0 (2020–2024). Sibling parity: `median_household_income -> ['non_empty', 'demographic_in_allowed_values', 'median_household_income_positive', 'median_household_income_moe_non_negative', 'at_most_one_geography_fk_per_row']` (also no top-code check for its 250001 jam value).
- **Location**: `QUALITY_CHECKS` in `src/etl/census/acs/median_home_value/transform.py`
- **Suggested fix**: Add two quality checks: `median_home_value_top_coded` — `SELECT COUNT(*) FROM {object} WHERE median_home_value IS NOT NULL AND median_home_value > 2000001` (mustBe 0); and `moe_implies_estimate` — `SELECT COUNT(*) FROM {object} WHERE median_home_value IS NULL AND median_home_value_moe IS NOT NULL` (mustBe 0). Re-run the transform to re-emit the contract and re-validate.

## Notes

- `schema_hash`: `1fbc1229f45859a6a007279b512374aebc9b5b25432bfea407aa983243e75547`; contract version 1.0.0; `available_years` 2020–2024, `year_gaps: []` — all match gold.
- Preconditions: FRESH (transform mtime 2026-08-04T13:32:30Z ≤ manifest generated_at 2026-08-04T13:34:40Z ≤ validation timestamp 2026-08-04T13:34:40Z), `passed: true`, 0 `read_loss` events.
- Validation summary: 22 pass / 0 fail / 0 warning; the four load-bearing checks (schema↔parquet, quality SQL, grain, FKs) all pass.
- Sentinel family fully reconciled: bronze 443 × `−666666666` (E) = 433 tract masked + 10 on dropped SDU rows (filtered); bronze 450 × M sentinels = 443 × `−222222222` + 7 × `−333333333` (the jam rows' "margin not appropriate"); manifest masked totals 433 (E) / 440 (M) match exactly after accounting for the 10 filtered rows.
- Caveat: the 2022–2024 max-MOE rows (tract 13121009410, Fulton) carry MOEs of 85–100% of the estimate; verified as bronze-faithful, and the limitations prose already warns about large tract-level margins.
- Non-finding noted for the record: contract limitations tell consumers to *expect* NULL medians in "tract- and district-level rows"; in the served 2020–2024 data district-level NULLs never occur (the only district-grain sentinels were on the two dropped SDUs). Conditional prose, not a contradiction — no fix.
