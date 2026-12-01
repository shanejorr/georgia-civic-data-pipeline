# Data Review: free_reduced_lunch

**Date**: 2026-09-03
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold data is a faithful, lossless transcription of bronze: all 35,141 gold rows were matched one-to-one against the 28 bronze CSVs (rate value and `reporting_status` both agree on every row, zero mismatches), per-file row and marker counts reconcile exactly, and the v1 parity check is **MATCH — byte-identical with v1 gold** (sha `f24b8510…428a1c`, which is also the `approved_gold_sha256` in `topic-status.yaml`). The single categorical (`reporting_status`, 3 map entries) is semantically correct, the 4d feasibility screen finds 0 of 1,456 fully-reported districts outside their school-rate envelope, and the state row lies inside the district range every year. The one Required Fix is prose, not data: the served contract text claims `#`/`not_participating` is carried by "many high-poverty schools" under CEP, but the marker is in fact carried mostly by low-poverty metro-Atlanta schools (335 of 420 classifiable `#` rows publish <20% in other years), Department of Juvenile Justice sites, and state-charter systems — a grounded-but-wrong explanation Data Talk would cite. One judgment call: the un-caveated FY2021–FY2022 statewide dip (0.5618 → 0.4534 → 0.5931) and FY2022 `#` spike, which are accurate transcriptions of a source-level artifact.

## Manifest Verification

### Categorical maps

| Column | Entries | Bronze values seen | Unmapped | Status |
|--------|---------|--------------------|----------|--------|
| `reporting_status` | 3 (`*`, `#`, `NA`) + numeric → `reported` derivation | `#`, `*`, `NA` (all 3 documented markers; bronze-data-structure.md documents exactly these three plus numeric) | 0 | PASS |

**2a Completeness** — bronze-data-structure.md lists the rate-cell vocabulary as closed: numeric, `*`, `#`, `NA` ("Rate-cell vocabulary is closed", Corrections #6). `bronze_values_seen` = [`#`, `*`, `NA`]. No documented value is missing; my own per-file scan found `other = 0` non-numeric/non-marker cells in every file (table below). `NA` occurs only in the two FY2016 files (`grep -l ',NA$' *.csv` → FY2016 District, FY2016 School only), matching Corrections #1.

**2b Correctness — every entry reviewed:**

| Bronze → Gold | Correct? | Grounding |
|---|---|---|
| `*` → `suppressed_privacy_band` | YES | Bronze footer (every file, e.g. FY2013 District last-2 line): `-"*" indicates Free and Reduced Lunch (FRL) percentage is either greater than 95% or less than 5%.` — a dual-ended privacy band, not a small-cell suppression; the gold value name preserves that. |
| `#` → `not_participating` | YES | bronze-data-structure.md: "`#` = entity does not participate in FRL program". In-data marker for the footer's "does not participate" semantics (e.g. FY2024 School L18 `761,Atlanta Public Schools, 2564 - Mary Lin Elementary School,#`). |
| `NA` → `not_participating` | YES | Bronze footer: `-"NA" indicates school does not participate in the FRL program.` Same semantics as `#`; 6 cells, FY2016 only (2 District: `7820613,…Foothills Regional High School,NA`, `7820616,…Georgia School for Innovation and the Classics,NA`; 4 School). |
| numeric string → `reported` (+ value/100) | YES | Derivation, not lookup; every numeric cell in [5.0, 95.0] (Script B global min `5` → 0.05, max `95` → 0.95). |

**2c Contract cross-check** — `gold_values_produced` = [`not_participating`, `reported`, `suppressed_privacy_band`] = contract `enum` for `reporting_status`. PASS.
**2d Unmapped** — `unmapped_count: 0`. PASS.
**2e Asian/PI conflation** — snippet output: `SKIP: no demographic column`. **N/A** (single overall K-12 rate per entity; no race buckets exist in bronze).
**2f Mutual exclusivity** — **N/A** (no demographic column).

### Row-count reconciliation (manifest `row_counts` vs actual)

| Year | Bronze (District + School) | Gold | Filtered | Factor |
|------|---------------------------|------|----------|--------|
| 2013 | 2,472 (199 + 2,273) | 2,472 | 0 | 1.0 |
| 2014 | 2,459 (199 + 2,260) | 2,459 | 0 | 1.0 |
| 2015 | 2,463 (199 + 2,264) | 2,463 | 0 | 1.0 |
| 2016 | 2,466 (204 + 2,262) | 2,466 | 0 | 1.0 |
| 2017 | 2,498 (208 + 2,290) | 2,498 | 0 | 1.0 |
| 2018 | 2,511 (214 + 2,297) | 2,511 | 0 | 1.0 |
| 2019 | 2,512 (214 + 2,298) | 2,512 | 0 | 1.0 |
| 2020 | 2,512 (216 + 2,296) | 2,512 | 0 | 1.0 |
| 2021 | 2,524 (222 + 2,302) | 2,524 | 0 | 1.0 |
| 2022 | 2,531 (223 + 2,308) | 2,531 | 0 | 1.0 |
| 2023 | 2,537 (227 + 2,310) | 2,537 | 0 | 1.0 |
| 2024 | 2,553 (235 + 2,318) | 2,553 | 0 | 1.0 |
| 2025 | 2,554 (235 + 2,319) | 2,554 | 0 | 1.0 |
| 2026 | 2,549 (237 + 2,312) | 2,549 | 0 | 1.0 |
| **Total** | **35,141** | **35,141** | **0** | 1.0 |

**3a** All 14 fiscal years FY2013–FY2026 present (structure doc: 14 years × 2 files); factor 1.0 every year (1 bronze data row → 1 gold row; no unpivot, no filter, no dedup loss). Independent per-file check (my own parse: `len(lines) − 4 preamble − 1 header − 4 footer`): `lines-9` == manifest `bronze_rows` == parsed rows == gold rows for **all 28 files**, and per-file marker counts equal gold status counts — e.g. FY2016 School: 1688 numeric / 545 `*` / 25 `#` / 4 `NA` → gold 1688 reported / 545 suppressed / 29 not_participating; FY2026 School: 1336 / 966 / 10 / 0 → 1336 / 966 / 10. `files with any mismatch: 0`. The structure doc's row counts ("236", "2,319") were off by the footer spacer line; Corrections #3 already fixed that and the manifest agrees with the corrected figures (235 / 2,318).
**3b** `gold total rows = 35141 | manifest total_gold = 35141`. PASS.
**3c** Cross-year NULL sweep (snippet, adapted only to print a summary line): `flags: 0` — no column is ~100% NULL in a subset of years, none is NULL in every year. PASS.
**3d** State-level continuity (Script D): adjacent-year ratios 2013→2014 1.040, 2014→2015 1.004, 2015→2016 1.002, 2016→2017 0.991, 2017→2018 0.982, 2018→2019 0.992, 2019→2020 0.989, 2020→2021 0.945, **2021→2022 0.807, 2022→2023 1.308**, 2023→2024 1.074, 2024→2025 1.061, 2025→2026 1.016. No >10x jumps (no scale error). The FY2022 single-year dip that reverts is a level-shift signature — traced to bronze (faithful; see Judgment Call 1), not a transform artifact.

## Column Coverage

| Bronze column | Gold column | Status | Notes |
|---|---|---|---|
| `System ID` | `district_code` | MAPPED | strip → NULL on the `State-Wide Total` row (before zfill, so no phantom `000`) → `zfill(3)`. Gold lengths: 34,165 rows 3-char, 962 rows 7-char, nothing else. FK: all 250 keys resolve. |
| ` System Name` (leading space) | — | CORRECTLY EXCLUDED | `district_name` lives in the districts dimension; only used as the state-row sentinel (`State-Wide Total`). |
| `School ID - School Name` | `school_code` | MAPPED | `^\s*(\d{4}) - ` extract → `zfill(4)`; 32,109 school rows, all 4-char; all 2,568 (district, school) keys resolve in the schools dim. School name → CORRECTLY EXCLUDED (schools dimension). |
| `KK-12 % FRL` | `free_reduced_lunch_rate` | MAPPED | numeric/100 → `unit: proportion`. Structure doc proposed `pct_frl`; the gold name follows the domain rule (`…_rate` for 0–1 scale, no `pct_` on a rescaled column). |
| `KK-12 % FRL` markers | `reporting_status` | MAPPED (derived) | Companion status column the structure doc asks for ("retain a companion suppression flag/code column"). Not fabricated — 1:1 from the cell. |
| filename `Fiscal Year(\d{4})` | `year` | MAPPED | cross-checked against preamble line 3 in every file. |
| (file type + sentinel row) | `detail_level` | CORRECTLY EXCLUDED from parquet columns | Encoded in the file split `states.parquet` / `districts.parquet` / `schools.parquet` per the education convention. |
| — | `demographic` | CORRECTLY OMITTED | Single overall rate per entity; structure doc: "omit the column rather than carry a constant". |

Every gold column traces to bronze; no bronze fact column is missing. Transform rename maps: there are none per se (single era; columns addressed by stripped header constants `BRONZE_SYSTEM_ID`/`BRONZE_SYSTEM_NAME`/`BRONZE_SCHOOL_COMPOSITE`/`BRONZE_RATE`, each guarded by `_require_columns`). Header line 5 verified: `System ID, System Name,KK-12 % FRL` (District) and `System ID, System Name,School ID - School Name,KK-12 % FRL` (School) — the leading space on ` System Name` is stripped by the reader's `c.strip()` rename.

**Contract prose fidelity (contradictions only):** year range 2013–2026 ✓; suppression scheme `*`/`#`/`NA` with `NA` FY2016-only ✓ (verified by grep); 0–1 scale, bronze 0–100 ✓; publication band [0.05, 0.95] ✓ (global min 0.05 / max 0.95, 9 ties at 95 and 3 at 5 traced); "State rows come exclusively from the District CSV's State-Wide Total row; School files carry no state aggregate" ✓ (lookup built from bronze has exactly 35,141 distinct keys = gold rows; the transform raises on any blank System ID in a School file); no demographic convention to check ✓. **One contradiction found** — the CEP / "many high-poverty schools show `#`" claim in `limitations` and the `reporting_status` description is refuted by the data (Fix 1).

## Value-Level Spot Checks

All traces resolve the gold key from bronze `(year, file type, System ID, school id)`; state rows have NULL geography in gold.

**4a Extreme-row traces (every year's max and min, plus global ties) — 14 + 14 + 12 rows, all MATCH.** Selected quotes (Script B; each line names the bronze file):

| Trace | Bronze (file, entity, raw cell) | Expected | Gold (`rate`, `reporting_status`) | Verdict |
|---|---|---|---|---|
| 2013 max | FY2013 School, 789/3052 Thomasville City / Scott Elementary School, `94.97` | 0.9497 | 0.9497, reported | MATCH |
| 2015 max (global tie) | FY2015 School, 741/5052 Troup County / Berta Weathersbee ES, `95` | 0.95 | 0.9500000000000001, reported | MATCH (float repr of 95/100; contract band check carries 1e-6 tolerance) |
| 2023 max | FY2023 **District**, 703 Montgomery County, `94.98` | 0.9498 | 0.9498, reported | MATCH |
| 2025 max | FY2025 **District**, 618 Butts County, `94.95` | 0.9495 | 0.9495, reported | MATCH |
| 2026 max (global tie) | FY2026 School, 601/5050 Appling County / Fourth District ES, `95` | 0.95 | 0.95, reported | MATCH |
| 2013 min | FY2013 School, 658/0211 Forsyth County / Brookwood Elementary, `5.09` | 0.0509 | 0.0509, reported | MATCH |
| 2017 min (global) | FY2017 School, 633/0281 Cobb County / Dickerson MS, `5` | 0.05 | 0.05, reported | MATCH |
| 2017 min (global tie) | FY2017 School, 644/0314 DeKalb / GLOBE Academy Charter School I, `5` | 0.05 | 0.05, reported | MATCH |
| 2022 min (global tie) | FY2022 School, 656/0199 Fayette County / Peeples ES, `5` | 0.05 | 0.05, reported | MATCH |
| 2024 min | FY2024 School, 644/0175 DeKalb / Austin Elementary School, `5.29` | 0.0529 | 0.0529, reported | MATCH |
| 2025 min | FY2025 School, 644/0175 DeKalb / Austin Elementary School, `5.08` | 0.0508 | 0.050800000000000005, reported | MATCH |
| 2026 min | FY2026 School, 644/0288 DeKalb / Kittredge Magnet School, `5.34` | 0.0534 | 0.0534, reported | MATCH |

All 9 global-max rows (bronze `95`) and all 3 global-min rows (bronze `5`) are school rows; every other per-year extreme also MATCHed (2014 `94.97`/`5.01`, 2016 `94.98`/`5.34`, 2018 `95`/`5.12`, 2019 `94.99`/`5.06`, 2020 `95`/`5.11`, 2021 `95`/`5.05`, 2022 `94.94`, 2023 `5.19`, 2024 `94.99`). No unit, scale, or column-swap error at either extreme.

**Full-population check (beyond spot checks):** every gold row looked up in a bronze-derived dictionary: `gold rows=35141 checked=35141 missing_in_bronze_lut=0 value/status mismatches=0 | bronze lut size=35141`.

**4b Ordinary traces — one era, so one entity per detail level across early / NA-year / latest files:**

| Trace | Bronze line (file:line) | Gold | Verdict |
|---|---|---|---|
| State FY2013 | FY2013 District L204 `,State-Wide Total,59.59` | year=2013, district_code=NULL, school_code=NULL, reported, 0.5959 (states.parquet) | MATCH |
| State FY2022 | FY2022 District L228 `,State-Wide Total,45.34` | 2022, NULL, NULL, reported, 0.4534 | MATCH (source-level dip; see Judgment Call 1) |
| State FY2026 | FY2026 District L242 `,State-Wide Total,68.6` | 2026, NULL, NULL, reported, 0.686 | MATCH |
| District 601 FY2013 | FY2013 District L6 `601,Appling County,69.5` | 601, NULL, reported, 0.695 | MATCH |
| District 601 FY2016 | FY2016 District L6 `601,Appling County,72.15` | 601, NULL, reported, 0.7215 | MATCH |
| District 601 FY2026 | FY2026 District L6 `601,Appling County,*` | 601, NULL, suppressed_privacy_band, NULL | MATCH |
| 7-digit district FY2024 | FY2024 District L180 `7830615,State Specialty Schools II- Genesis Innovation Academy for Boys,81.79` | 7830615 (no zfill damage), NULL, reported, 0.8179; dim: `commission_charter` | MATCH |
| School 601/0277 FY2013 | FY2013 School L6 `601,Appling County, 0277 - Appling County Primary School,83.42` | 601, 0277, reported, 0.8342 | MATCH |
| School 601/0195 FY2016 | FY2016 School L7 `601,Appling County, 0195 - Appling County Middle School,71.41` | 601, 0195, reported, 0.7141 (row present in the 2016 601 set) | MATCH |
| School 601/1050 FY2026 | FY2026 School L7 `601,Appling County, 1050 - Altamaha Elementary School,*` | 601, 1050, suppressed_privacy_band, NULL | MATCH |

**4c Sentinel year-attribution:** transform.py's only year-bearing code is `FILENAME_PATTERN = r"Fiscal Year(\d{4}) (District|School)\.csv$"` and `PREAMBLE_YEAR_PATTERN = r"Fiscal Year (\d{4}) Data Report"` (lines 121/123); there is no year inside any data string. Trace: FY2013 District preamble line 3 = `Free and Reduced Lunch (FRL) - Fiscal Year 2013 Data Report`, filename year 2013, gold `year=2013`; FY2026 School line 3 = `… Fiscal Year 2026 Data Report`, gold `year=2026`. The reader raises on any filename/preamble disagreement (all 28 pass). Gold `year` column equals the `year=` partition directory for every row. **PASS** (no sentinel to mis-attribute).

**4d Aggregate reconciliation — aggregates COME FROM BRONZE (state = `State-Wide Total` row; district = its own row), so the feasibility screen applies:** for every (year, district) whose district row and all ≥2 school rows are `reported`, the district rate must lie in `[min school rate, max school rate]` (n counts unavailable → envelope test). Result: `districts w/ all schools reported (>=2 schools) and district reported: 1456; outside [min,max] of schools: 0`. `district rows with no school rows in the same year: 0`. `district * but every school reported (>=2 schools): 0`. State vs district range: state inside `[d_min, d_max]` every year (e.g. 2013 0.5959 ∈ [0.1674, 0.9399]; 2022 0.4534 ∈ [0.0555, 0.9467]; 2026 0.686 ∈ [0.0563, 0.9488]). Three districts are `reported` while every school row is non-reported — all three are feasible under the dual-ended band: FY2015 Montgomery County `703,Montgomery County,35.05` with schools `0114 - Z - Montgomery Academy,#`, `0201 … High School,*`, `0101 … Middle School,*`, `0107 … Elementary School,*`; FY2018 Wheeler County `753,Wheeler County,45.28` with `1052 … Elementary School,*`, `1053 … Middle School,#`, `3052 … High School,#`; FY2025 Jenkins County `682,Jenkins County,64.52` with `0201 … High School,*`, `1050 … Elementary School,*`, `0202 - Virtual Preparatory Academy of GA @ Jenkins,#`, `0101 … Middle School,*` (a mid-band district rate with all schools out-of-band requires some schools >95% and others <5% or non-participating — consistent with `*` being dual-ended, not a contradiction). **PASS — no provable violation, no systematic pattern.**

**4e Dedup tie-break:** `files_processed` shows exactly one District and one School file per year, a single era, and the state row exists only in District files; the bronze-derived key dictionary has 35,141 distinct keys = gold rows, so no entity appears twice for a year. `deduplicate_by_detail_level` is a no-op (collision guard ran first). **N/A — no overlap years.**

**4f Suppression semantics — one trace per marker type:**
- `*` → FY2013 District L10 `604,Baker County,*` → gold 2013/604: `free_reduced_lunch_rate=NULL`, `reporting_status='suppressed_privacy_band'`. MATCH. (Also FY2026 School L6 `601,Appling County, 0277 - Appling County Primary School,*` → NULL / suppressed_privacy_band.)
- `#` → FY2024 School L18 `761,Atlanta Public Schools, 2564 - Mary Lin Elementary School,#` and L184 `611,Bibb County, 1311 - VIP Academy (Virtual),#` → NULL / `not_participating`. MATCH (per-file `#` count == gold not_participating count in all 28 files).
- `NA` → FY2016 District L154 `7820613,State Specialty Schools I- Foothills Regional High School,NA`, L157 `7820616,…Georgia School for Innovation and the Classics,NA`; FY2016 School L1024 `658,Forsyth County, 0219 - Forsyth Virtual Academy,NA`, L1678 `703,Montgomery County, 0114 - Z - Montgomery Academy,NA`, L2027 (7820613/0613), L2030 (7820616/0616) → all six gold rows: NULL / `not_participating` (2016; districts 7820613, 7820616; schools 658/0219, 703/0114, 7820613/0613, 7820616/0616). MATCH — 6 of 6.
- Empty cells: none exist (per-file `other = 0`), so `reporting_status` is never NULL (contract check `reporting_status_never_null` passes).

## Validation Cross-Read

- `_validation.json` (2026-07-17T01:09:28Z): **passed=true, 21 pass / 0 fail / 0 warning.** `contract_parquet_schema` pass (42 parquet files), `contract_quality_sql` pass (all 9 checks), `grain_uniqueness` pass (`['year','district_code','school_code','reporting_status']`), `foreign_keys` pass (`district_code -> districts: all 250 keys resolve`, `school_code -> schools: all 2568 keys resolve`), `geography_nulling` pass for districts/schools/states, `null_rate_spikes` pass, `percentage_scale` pass.
- Contract `schema_hash`: `3a1e4394f33288dc91c72a06d9977bce94215412ce53a5277dab6094a4047f42` (contract `version: 1.1.0`).
- **5b §4b masking audit:** no `_null_*` helper exists in transform.py (`grep -c '_null_'` hits are only `null_aggregate_geography`, `check_null_rate_spikes`, and two quality-check names); the manifest has no `masked_values`, `reclassified`, or `read_loss` section (top-level keys: generated_at, topic, files_processed, row_counts, categorical_mappings, metric_stats). Bronze global range [5.0, 95.0] leaves nothing impossible to mask. **PASS — nothing to record.**
- **5c §15b coverage judgment:** the contract's 9 quality checks cover the topic's real cross-column invariants — status↔rate co-null in both directions (`reported_status_has_rate`, `suppressed_privacy_band_has_null_rate`, `not_participating_has_null_rate`), `reporting_status_never_null` (closed vocabulary), the source publication band (`free_reduced_lunch_rate_within_publication_band`, [0.05−1e-6, 0.95+1e-6]), unit interval, enum conformity, and the structural fact `one_state_row_per_year`. Geography nulling and grain uniqueness are enforced by the generic validator. I find no missing obvious invariant. **PASS.**
- **5d v1 parity (verbatim):**
  ```
  MATCH — byte-identical with v1 gold
  current sha: f24b85108b73abad743b0f345c4aae7db649d04af14bc34abe0c92bbf1428a1c
  ```
  The same sha is the `approved_gold_sha256` in `topic-status.yaml` (approved 2026-06-12) and in `docs/rebuild/v1-baseline.yaml` (2026-05-24).

## Cross-Era Consistency

- **Eras:** one (`era_1_2013_2026_kk12_pct_frl`) — all 28 files share the same header (District: 3 columns; School: 4 columns), verified in the manifest's `bronze_columns` for every file. No era boundaries, no overlap years, no dedup winners to check.
- **Cross-year NULL sweep:** clean (3c: 0 flags). NULL rates rise in FY2025 (0.3904) and FY2026 (0.4209) because `*` counts jump (School: 453 → 896 → 966; District: 19 → 81 → 89) — these are real bronze markers (per-file counts reconcile), not parse loss.
- **Level continuity:** state rate 0.5959 (2013) → ~0.62 (2014–2017) → ~0.60 (2018–2020) → 0.5618 (2021) → **0.4534 (2022)** → 0.5931 (2023) → 0.6369 → 0.6755 → 0.686 (2026). The 2022 dip reverts fully in 2023 and is present in bronze (`,State-Wide Total,45.34`) and across the district distribution (published-district p10/p50 0.170/0.449 in 2022 vs 0.318/0.594 in 2021 and 0.312/0.616 in 2023). School-level `#` also spikes to 144 in FY2022 (47 in FY2021, 30 in FY2023). Faithful to source; un-caveated in the contract → Judgment Call 1.
- **Entity churn:** District rows grow 198 → 236 and school rows 2,273 → 2,312 across the years (new state-charter systems), matching the structure doc's corrected growth figures (199 → 237 incl. the state row; 2,273 → 2,312).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` raises on any missing bronze column; the final `.select(STANDARD_COLUMNS)` drops only `System Name` / the school composite (dimension attributes). No gold column is fabricated. |
| Era routing correctness | PASS | Single era; dispatch is on the filename's `District`/`School` token; 14 + 14 files routed, state row only from District files (guarded: exactly one `State-Wide Total` and exactly one blank System ID per District file; zero blank System IDs in School files). |
| Filter logic logged + justified | N/A | `total_filtered: 0`; no rows dropped. Preamble/footer stripping verifies exact shapes and raises on drift (footer verified: ` `, `Notice: `, `-"*" …`, `-"NA" …`). |
| Normalization map completeness vs structure doc | PASS | 3 markers documented, 3 seen, 3 mapped; numeric → `reported`. An unknown marker would produce NULL status AND an unmapped categorical → manifest write fails (loud). |
| `strict=False` casts | PASS | One cast (`KK-12 % FRL` → Float64); its NULL fallthrough is fully explained by `reporting_status` (checked: per-file numeric count == gold `reported` count in all 28 files; `reporting_status_never_null` quality check guards the residue). |
| Dedup keys + tie-break | PASS | `assert_no_natural_key_collisions` on `[year, district_code, school_code, detail_level]` with `reporting_status` as a divergence metric; dedup is a proven no-op (35,141 distinct bronze keys). |
| Year extraction | PASS | Filename regex + preamble cross-check on every file; gold `year` == partition dir for all rows. |
| §4b masks (5b) | PASS | None needed, none present, manifest has no masked_values section. |
| Contract prose (Step 6) | FLAG | CEP / "many high-poverty schools show `#`" claim contradicted by the data → Fix 1. FY2021–22 dip un-caveated → Judgment Call 1. |

## Required Fixes

### Fix 1: Contract prose misattributes `not_participating` (`#`) to high-poverty CEP schools
- **Severity**: MEDIUM
- **Issue**: The served contract text — `limitations` ("under the Community Eligibility Provision (CEP), many high-poverty schools show `#` because meals are universal rather than means-tested, so a `#` does NOT imply low poverty") and the `reporting_status` column `description` (same sentence) — states as fact a population claim the data refutes. In this dataset the `#`/`NA` marker is carried overwhelmingly by low-poverty metro-Atlanta schools, Department of Juvenile Justice sites, and state-charter systems, not by high-poverty CEP schools. Because this prose grounds the REST schema endpoint, MCP `describe_dataset`, and Data Talk, a question like "why is Austin Elementary's rate missing?" would be answered with a wrong cause and a citation. The gold values themselves are correct; this is a documentation-fidelity defect.
- **Evidence**: (executed, Script H) 561 school-level `not_participating` rows; 420 belong to schools that publish a numeric rate in at least one other year, and their own median published rate is **<20% for 335 rows** (60% of all `#` rows; 80% of classifiable ones) vs **≥60% for only 40 rows**; 141 rows are schools that never publish (DJJ, virtual academies, state charters). Excluding the FY2022 spike the split is 239 (<20%) vs 30 (≥60%). Top `#` carriers: Fulton `1210 - Birmingham Falls Elementary School` (13 years), DeKalb `0175 - Austin Elementary School` (12 years — and the statewide MIN row when it does publish: FY2024 `5.29`, FY2025 `5.08`), Cobb `0278 - Mount Bethel Elementary School` and `0491 - Timber Ridge Elementary School` (11), Fulton `0193 - Crabapple Crossing Elementary School` / `0100 - Summit Hill Elementary` (11), Forsyth `0104 - Sharon Elementary School` / `0598 - South Forsyth Middle School` (10). District-level `#` (67 rows) are exclusively `State Specialty Schools I/II-…` charter systems and `Department of Juvenile Justice` (FY2024 District: `7830618,State Specialty Schools II- SAIL Charter Academy - School for Arts-Infused Learning,#`, `7820614,State Specialty Schools I- International Charter School of Atlanta,#`, …). The bronze doc attributes the CEP effect to `*`, not `#`: "Suppression rates rise sharply in FY2025 / FY2026 — presumably because Community Eligibility Provision (CEP) coverage pushes more entities above the 95% threshold", and only hedges on `#`: "some schools/districts that appear to 'not participate' **may** actually be CEP-covered under a different mechanism". The footer defines the marker neutrally: `-"NA" indicates school does not participate in the FRL program.`
- **Location**: `_emit_contract_and_readme()` in `src/etl/education/georgiainsights/free_reduced_lunch/transform.py` — the `limitations=` string and the `reporting_status` column `"description"`; the module docstring repeats the sentence (`**reporting_status preserves the suppression semantics**` bullet).
- **Suggested fix**: Replace the CEP/high-poverty sentence in both served strings with what the data supports, e.g.: "`not_participating` — bronze `#` (or `NA`, FY2016 only): the entity does not participate in the FRL program, so no rate exists. In FY2013–FY2026 this marker is carried mainly by state-charter systems and Department of Juvenile Justice sites (which never publish a rate) and by a set of low-poverty metro-Atlanta schools that publish rates near the 5% floor in other years; it is not a poverty signal in either direction and must never be read as 0%." Keep the `*` dual-ended-band prose (correct). This is a description-only change — `_schema_hash` excludes descriptions ("A description-only change does NOT alter the hash"), so re-running the transform re-emits the contract while gold parquet stays byte-identical (v1 parity and `approved_gold_sha256` preserved).

## NEEDS_JUDGMENT

### Judgment Call 1: FY2021–FY2022 statewide dip and FY2022 `#` spike are accurate but un-caveated in the contract
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The served `limitations` text explains the FY2025–26 `*` surge but says nothing about FY2022, where the statewide rate falls to 0.4534 from 0.5618 (FY2021) and rebounds to 0.5931 (FY2023) — a −19% / +31% adjacent-year swing while every other adjacent pair is within 0.945–1.074 — and school-level `#` jumps to 144 (47 in FY2021, 30 in FY2023), concentrated in Fulton 660 (29 schools, own median other-years 8%), DJJ 891 (25), Forsyth 658 (22, 8.4%), Cobb 633 (20, 8%), APS 761 (19). FY2021 is also depressed (0.5618 vs 0.5945 in FY2020). This coincides with the USDA nationwide pandemic waivers (SY2020-21 and SY2021-22) under which all students received free meals and FRL application collection collapsed, so the dip is almost certainly a measurement artifact, not a change in poverty. A Data Explorer trend chart or a Data Talk "how has FRL changed over time" answer would present the 2022 dip as real.
- **Evidence available**: bronze FY2022 District L228 `,State-Wide Total,45.34` (gold 0.4534, MATCH); FY2021 L227 `,State-Wide Total,56.18`; FY2023 L232 `,State-Wide Total,59.31`. Published-district quantiles (Script H): 2022 p10/p50/p90 = 0.170/0.449/0.876 vs 2021 0.318/0.594/… and 2023 0.312/0.616/0.863. School means 0.5464 (2021), 0.4246 (2022), 0.5698 (2023).
- **Why uncertain**: The transcription is exact, so this is not a data defect. The cause cannot be proven from bronze (the files carry no methodology note) and the bronze doc does not discuss FY2021/FY2022; whether to caveat it is an editorial decision about served prose. Likewise, the contract's causal attribution of the FY2025–26 `*` surge to "expanded CEP coverage" is stated as fact where the bronze doc says "presumably".
- **Location**: `_emit_contract_and_readme()` `limitations=` (and optionally a `notes=` entry) in transform.py.
- **If confirmed, suggested fix**: Add one limitations sentence: "FY2021 and especially FY2022 rates are depressed statewide (56.2% and 45.3% vs 59–60% in adjacent years) and FY2022 carries a one-year spike of `#` markers (144 schools, mostly low-poverty metro districts); this coincides with pandemic-era universal free-meal waivers that reduced FRL application collection, so the 2021–2022 dip should not be read as a change in poverty." While there, hedge the FY2025–26 CEP attribution ("likely reflecting expanded CEP coverage") to match the bronze doc. Description-only; hash-neutral; gold unchanged.

## Notes

- **Freshness (content-based, per orchestrator rule):** the mtime snippet printed `STALE` (transform mtime 2026-07-18T17:12:06Z > manifest 2026-07-17T01:09:28Z), but mtime staleness is a checkout artifact: `git status --porcelain -- src/etl/education/georgiainsights/free_reduced_lunch/` is empty (clean tree), and the last commit touching transform.py is `2026-07-16T21:19:19-04:00 aadf24f6 chore(contracts): regenerate 43 contracts with value_coverage` = 01:19:19Z, 10 minutes AFTER `generated_at` (run-then-commit). That commit's entire diff to transform.py is one line, `+        version="1.1.0",`, which the on-disk contract already carries (`version: 1.1.0`). Gold parquet mtimes (Jul 16 21:09 local) match the manifest. Treated as **FRESH**. `_validation.json` timestamp (01:09:28.56Z) ≥ manifest generated_at ✓.
- **Approved-gold evidence:** topic is `approved: true` (2026-06-12) with `approved_gold_sha256: f24b8510…428a1c`; the orchestrator's read-only `scripts/check_approved_topics.py` run on 2026-09-03 reported all 56 approved topics (and all 4 dimension baselines) matching, and my 5d run recomputed the same sha from disk — the gold reviewed here is the approved gold and is byte-identical to v1.
- **Validation summary:** 21 pass / 0 fail / 0 warning; `read_loss events: 0 (0 unacknowledged)`; no `masked_values` / `reclassified` sections (none needed).
- **schema_hash:** `3a1e4394f33288dc91c72a06d9977bce94215412ce53a5277dab6094a4047f42`; contract `version: 1.1.0`.
- **Companion-topic reference:** the prose cites `direct_certification` as the categorical-eligibility subset; `contracts/education/direct_certification.odcs.yaml` exists.
- **Observation (not a finding):** `reporting_status` is a grain column (`key_metric_grain_contributor: true`, `has_total: false`) because it is a declared categorical, although it is functionally determined by the entity-year. Downstream, Data Explorer will treat it as a required single-select and `value_coverage` lists only `reported` (the correct default pin). This is emitter behavior shared with sibling topics (e.g. `enrollment_demographic_shares.improvement_status`), not a data-accuracy issue; flagged only so the fix loop does not "correct" it.
- **Float representation:** bronze `95` → gold `0.9500000000000001` and `5.08` → `0.050800000000000005` are IEEE-754 artifacts of `/100.0`; the contract's publication-band check carries a 1e-6 tolerance for exactly this. Not a defect.
- Scripts used in this review were run read-only against bronze CSVs and gold parquet; nothing under `data/`, `contracts/`, or `src/` (other than this report) was modified.
