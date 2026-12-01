# Data Review: free_reduced_lunch

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold is a faithful 1:1 reproduction of bronze for all 14 fiscal years (2013-2026): 35,141 bronze data rows → 35,141 gold rows with zero filtered, every categorical mapping verified semantically against the source's own footer notice, all 16 traced values (extremes, ordinary, suppression markers) matching bronze exactly, and the bronze-published aggregate rows passing three provable feasibility screens (369 single-school district pairs with max |diff| = 0.000000; 1,456 all-reported multi-school district band checks with 0 violations). v1 parity: **MATCH — byte-identical with v1 gold**. The single open item is documentation, not accuracy: the FY2022 dip (state rate 0.5618 → 0.4534 → 0.5931) is verified source-real but the contract limitations do not warn consumers about it (Judgment Call 1).

## Manifest Verification

Categorical map summary (`reporting_status` — the only recoded categorical):

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| reporting_status | 3 | `#`, `*`, `NA` | 0 | PASS |

Full map review (2b — every entry verified semantically against the bronze footer's own marker definitions, quoted from `Free Reduced Lunch (FRL) Fiscal Year2024 District.csv`, last 4 lines):

| bronze → gold | correct? |
|---------------|----------|
| `*` → `suppressed_privacy_band` | YES — footer: `-"*" indicates Free and Reduced Lunch (FRL) percentage is either greater than 95% or less than 5%.` Dual-ended privacy band, exactly what the gold value name says. |
| `#` → `not_participating` | YES — bronze doc's suppression table: "`#` = entity does not participate in FRL program" (the marker the data actually uses for the notice's `NA` semantics). 622 cells observed. |
| `NA` → `not_participating` | YES — footer: `-"NA" indicates school does not participate in the FRL program.` 6 cells, FY2016 only (independently re-verified: 2 District + 4 School; zero `NA` cells in any of the other 26 files). |
| numeric → `reported` (derivation, not a lookup) | YES — 26,561 numeric cells; gold `reported` row count is exactly 26,561. |

- 2a completeness: independent re-scan of all 28 files confirms the rate-cell vocabulary is closed — `{numeric: 26561, '*': 7952, '#': 622, 'NA': 6}` (sums to 35,141), zero empty/missing cells. `bronze_values_seen` `["#", "*", "NA"]` covers the entire documented marker space.
- 2c contract cross-check: `gold_values_produced` `[not_participating, reported, suppressed_privacy_band]` equals the contract `enum` exactly.
- 2d unmapped: `unmapped_count: 0`.
- 2e Asian/PI conflation: **N/A** — no `demographic` column in gold, no `pct_asian` column, and `grep -iE 'pacific[ _-]?islander|native[ _-]?hawaiian|nhpi' bronze-data-structure.md` → `NO_NHPI_LABEL_IN_BRONZE` (the source publishes a single overall K-12 rate per entity).
- 2f mutual exclusivity: **N/A** — no demographic column; the single categorical (`reporting_status`) has no rollup/split key pair.
- Gold status counts tie bronze cell counts exactly: `reported 26,561` = numeric cells; `suppressed_privacy_band 7,952` = `*` cells; `not_participating 628` = 622 `#` + 6 `NA`.

Row-count reconciliation (3a/3b):

| year | bronze | gold | filtered | expansion |
|------|--------|------|----------|-----------|
| 2013-2026 (each of 14 years) | = gold | = bronze | 0 | 1.0 |

- `sum(by_year.bronze)` = 35,141 = `total_bronze`; `sum(by_year.gold)` = 35,141 = `total_gold`; `total_filtered` = 0.
- Actual parquet row count (all year partitions, hive-read): **35,141** = manifest `total_gold`.
- Per-file detail-level reconciliation (bronze data lines = total − 4 preamble − 1 header − 4 footer vs gold rows routed from that file): **28/28 OK** (e.g. 2013 District 199 = 199, 2026 School 2,312 = 2,312). Exactly 1 state row per year × 14.
- All 14 expected years (2013-2026) present, matching the structure doc.

## Column Coverage

| bronze column | gold column | verdict |
|---------------|-------------|---------|
| `System ID` | `district_code` | MAPPED (zfill(3), whitespace state sentinel → NULL before zfill; non-blank IDs verified 3- or 7-digit only, across all 28 files) |
| ` System Name` | — (district_name lives in districts dim) | CORRECTLY EXCLUDED (dimension attribute per star schema; `State-Wide Total` value used only to route the state row) |
| `School ID - School Name` | `school_code` (+ school_name → schools dim) | MAPPED (anchored `^\s*(\d{4}) - ` extract; name correctly excluded from fact) |
| `KK-12 % FRL` | `free_reduced_lunch_rate` | MAPPED (0-100 → 0-1 rescale verified cell-exact; structure doc suggested `pct_frl` — the gold name follows the canonical key-metric naming instead; naming-only divergence, not a defect) |
| (filename year) | `year` | MAPPED (filename regex + preamble cross-check) |
| (derived) | `detail_level` | MAPPED (carried through pipeline, split into schools/districts/states parquet, dropped at export per domain convention) |
| (derived from rate cell) | `reporting_status` | MAPPED (the companion suppression-code column the structure doc's ETL Considerations explicitly ask for) |

No gold column is fabricated: `year`, `district_code`, `school_code`, `reporting_status`, `free_reduced_lunch_rate` all trace to bronze.

**Contract prose fidelity** — every checkable assertion in `purpose` / `limitations` / `null_semantics` / column descriptions was re-verified against bronze and holds: year range 2013-2026 (28 files, gold years 2013-2026); "every published rate falls within [0.05, 0.95]" (bronze global published min/max independently recomputed: **5.0 / 95.0**); marker semantics (footer notice quoted above); "`NA`, FY2016 only (2 district + 4 school cells)" (verified exactly, none elsewhere); "State rows come exclusively from the District CSV's `State-Wide Total` row; School files carry no state aggregate" (all 14 District files: exactly 1 blank-System-ID row = the State-Wide Total; all 14 School files: 0); "School-level `*` jumps … to 896 (FY2025) and 966 (FY2026)" (gold counts: 896 / 966; FY2013 194 and FY2024 453 also match the structure doc); "Every footer-stripped bronze data row maps 1:1 to one gold row" (28/28 file reconciliation OK). No contradictions found.

## Value-Level Spot Checks

All traces executed against the bronze CSVs (footer-stripped parse identical to the transform's reader) and the gold parquet. **16/16 MATCH.**

4a extreme-row traces (global band edges — bronze publishes the boundary values 5 and 95 as numbers; `*` suppresses strictly outside):

| gold row | bronze evidence | verdict |
|----------|-----------------|---------|
| MIN 2017 `633/0281` 0.05 | `633`, Cobb County, ` 0281 - Dickerson Middle School`, `KK-12 % FRL='5'` | MATCH |
| MIN 2017 `644/0314` 0.05 | `644`, DeKalb County, ` 0314 - GLOBE Academy Charter School I`, `'5'` | MATCH |
| MIN 2022 `656/0199` 0.05 | `656`, Fayette County, ` 0199 - Peeples Elementary School`, `'5'` | MATCH |
| MAX 2015 `741/5052` 0.95 | `741`, Troup County, ` 5052 - Berta Weathersbee Elementary School`, `'95'` | MATCH |
| MAX 2018 `635/3050` 0.95 | `635`, Colquitt County, ` 3050 - Stringfellow Elementary School`, `'95'` | MATCH |
| MAX 2021 `761/0605` 0.95 | `761`, Atlanta Public Schools, ` 0605 - KIPP WAYS Academy Charter School`, `'95'` | MATCH |
| MAX 2026 `601/5050` 0.95 | `601`, Appling County, ` 5050 - Fourth District Elementary School`, `'95'` | MATCH |
| MAX 2026 `699/4050` 0.95 | `699`, Meriwether County, ` 4050 - Manchester High School`, `'95'` | MATCH |

4b ordinary traces (single era — first and last years):

| gold row | bronze evidence | verdict |
|----------|-----------------|---------|
| 2013 district `601` 0.695 | FY2013 District: `601,Appling County,69.5` → 69.5/100 = 0.695 | MATCH |
| 2026 school `601/0277` NULL | FY2026 School: ` 0277 - Appling County Primary…`, `'*'` → NULL + `suppressed_privacy_band` | MATCH |

4f suppression traces (one per marker type + all six `NA` cells):

| bronze cell | gold | verdict |
|-------------|------|---------|
| 2024 School `706/4070` (` 4070 - Wynnton Elementary School`) `'*'` | rate NULL, `suppressed_privacy_band` | MATCH |
| 2024 District `7830618` (SAIL Charter Academy) `'#'` | rate NULL, `not_participating` | MATCH |
| 2016 District `7820613` (Foothills Regional High School) `'NA'` | rate NULL, `not_participating` | MATCH |
| 2016 District `7820616` (GA School for Innovation and the Classics) `'NA'` | rate NULL, `not_participating` | MATCH |
| 2016 School `658/0219` (Forsyth Virtual Academy) `'NA'` | rate NULL, `not_participating` | MATCH |
| 2016 School `703/0114` (Z - Montgomery Academy) `'NA'` | rate NULL, `not_participating` | MATCH |
| 2016 School `7820613/0613` (Foothills Regional High School) `'NA'` | rate NULL, `not_participating` | MATCH |
| 2016 School `7820616/0616` (GA School for Innovation and the Classics) `'NA'` | rate NULL, `not_participating` | MATCH |

State-row trace (all 14 years, bronze `State-Wide Total` → gold state row): e.g. 2013 `'59.59'` → 0.5959; 2022 `'45.34'` → 0.4534; 2026 `'68.6'` → 0.686 — 14/14 MATCH, all `reported`.

## Validation Cross-Read

- `_validation.json`: **passed: true, 21 pass / 0 fail / 0 warning**. `contract_parquet_schema` (42 parquet files match), `contract_quality_sql` (all 9 checks), `grain_uniqueness` (grain `['year','district_code','school_code','reporting_status']`), and `foreign_keys` ("district_code -> districts: all 250 keys resolve", "school_code -> schools: all 2568 keys resolve") all pass — precondition 3 confirmed.
- Contract `schema_hash`: `3a1e4394f33288dc91c72a06d9977bce94215412ce53a5277dab6094a4047f42`.
- §4b masking audit: **N/A — no masks exist.** transform.py contains no `_null_*` helpers; the manifest has no `masked_values` section (absent = zero events); bronze global published range [5.0, 95.0] means nothing is impossible after the /100 rescale. The contract's band quality check keeps this enforceable.
- §15b coverage judgment: **adequate.** The contract's 9 quality checks cover this topic's real invariants: status↔rate co-null in both directions (3 checks), `reporting_status` never NULL, enum conformance, [0,1] unit interval, [0.05,0.95] publication band, exactly-one-state-row-per-year, and non-emptiness. Geography nulling and grain uniqueness are validator-enforced (passing). No obvious un-authored invariant.
- v1 parity (5d), verbatim: `MATCH — byte-identical with v1 gold` (baseline entry `education/georgiainsights/free_reduced_lunch` present in `docs/rebuild/v1-baseline.yaml`).
- Freshness verdict: **STALE (mtime-only false positive from the 2026-07-18 bulk git refresh; override conditions verified)**. Evidence:
  a. `git status --porcelain -- src/etl/education/georgiainsights/free_reduced_lunch/transform.py` → EMPTY (no uncommitted changes).
  b. `git log -1 --format=%cI` → `2026-07-16T21:19:19-04:00` (= 2026-07-17T01:19:19Z), ~10 min after the manifest's `generated_at` `2026-07-17T01:09:28.484359+00:00`. `git show aadf24f -- transform.py` shows the commit's only change to this file is one line: `+        version="1.1.0",` (contract-emission metadata; commit message: "One-line version= minor bump … then re-ran all 43 transforms (self-validating) … gold parquet is byte-identical"). The on-disk contract carries `version: 1.1.0` — the post-commit version, which only the post-edit code could have emitted. The documented sequence (bump → re-run → commit) holds; condition (b) is satisfied in substance.
  c. `_validation.json` `"passed": true`, `timestamp` `2026-07-17T01:09:28.561221+00:00` ≥ manifest `generated_at` (same run, 77 ms later).
- Read loss: precondition script reports `read_loss events: 0 (0 unacknowledged)` — the manifest omits the section, i.e. zero events. Independently confirmed plausible: raw == parsed for all 28 files (per-file reconciliation above).

## Cross-Era Consistency

- Single era (`era_1_2013_2026_kk12_pct_frl`); no overlap years → dedup tie-break (Risk 5) N/A. The collision guard + dedup are no-ops by construction (zero duplicate entity keys in bronze; status counts and 1:1 row counts confirm).
- Cross-year NULL sweep (3c): `OK reporting_status: max null share 0.0000`; `OK free_reduced_lunch_rate: max null share 0.4209` — no column ~100% NULL in any year subset (Risk 2 PASS). The elevated 2025/2026 NULL shares (0.3904 / 0.4209) are the documented CEP-era `*` elevation: gold school-level `*` counts 896 (FY2025) / 966 (FY2026), matching the docstring and structure doc; bronze-side counts agree (FY2025 District exactly 81 `*` / 8 `#` per doc correction #4 — re-verified).
- YoY level continuity (3d): no >10x jumps anywhere; state-level rate path 0.5959 → 0.6196 → 0.6218 → 0.6229 → 0.6171 → 0.6058 → 0.6009 → 0.5945 → 0.5618 → **0.4534** → 0.5931 → 0.6369 → 0.6755 → 0.686. The FY2022 single-year drop-and-revert is **verified source-real, not a transform artifact**: bronze per-year means of published rates equal gold means ×100 for all 14 years (e.g. 2022: bronze 43.0942 vs gold 0.4309; 2021: 55.0610 vs 0.5506; 2023: 57.3400 vs 0.5734), and the bronze FY2022 District file itself publishes `State-Wide Total,45.34`. See Judgment Call 1.
- Sentinel year-attribution (4c, Risk 3): year exists only in the filename/preamble — no year-bearing strings inside data rows. `FILENAME_PATTERN` + `PREAMBLE_YEAR_PATTERN` with a hard equality check; executed across all 28 files: `filename-vs-preamble year mismatches: NONE`. N/A as a risk; the guard itself verified.

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | `_require_columns` raises on any missing expected bronze column per file; explicit `.select(STANDARD_COLUMNS)` |
| Era routing correctness | PASS | Single era; dispatcher keys on the filename suffix and raises on any unexpected filename; District/School routing verified by 28/28 row reconciliation |
| Filter logic logged+justified | PASS | No filters exist (`total_filtered: 0`, expansion 1.0 every year); footer stripping is shape-verified, not heuristic (raises if the 4-line footer shape drifts) |
| Normalization map completeness | PASS | `FRL_STATUS_MAP` covers the entire non-numeric marker space (independent re-scan: vocabulary closed at {numeric, `*`, `#`, `NA`}); unknown future markers → NULL status + unmapped-categorical failure + `reporting_status_never_null` quality check — triple-netted |
| `strict=False` casts | PASS | `cast(pl.Float64, strict=False)` on the rate is required (markers share the column); cast failures cannot leak silently because status is derived from the same cell and NULL status fails validation |
| Dedup keys + tie-break | PASS | `assert_no_natural_key_collisions` (with `reporting_status` riding as a divergence-checked metric) runs before `deduplicate_by_detail_level`; dedup is a documented no-op (zero duplicate keys), tie-break prefers a reported rate over a NULL twin |
| Year extraction | PASS | Filename regex + preamble cross-check, raises on disagreement; 28/28 agree |
| §4b masks recorded (5b) | N/A | No masks exist; nothing unrecorded or undocumented |

## NEEDS_JUDGMENT

### Judgment Call 1: FY2022 rate dip is source-real but undocumented — add a contract comparability caveat?
- **Severity if confirmed**: LOW
- **Suspicion**: A consumer comparing years sees the state rate 0.5618 (2021) → 0.4534 (2022) → 0.5931 (2023) — and the mean of published rates 0.5506 → 0.4309 → 0.5734 — and may narrate a real one-year poverty collapse and rebound. The dip is a source-side artifact of the COVID-era universal-meals period (USDA waivers in SY2021-22 let schools serve free meals without FRL applications, depressing measured eligibility), not a real population swing and not a transform defect. The contract's `limitations` document CEP-era `#` semantics and FY2025-26 `*` elevation but are silent on FY2022.
- **Evidence available**: the dip is in raw bronze — FY2022 District file publishes ` ,State-Wide Total,45.34` → gold 0.4534; bronze per-year means equal gold means ×100 for all 14 years (2022: 43.0942 vs 0.4309). Gold is provably faithful; every artifact agrees.
- **Why uncertain**: the data itself is accurate — there is nothing to fix in the transform or gold. Whether the FY2022 comparability break warrants a `limitations` sentence is a documentation-completeness judgment for the maintainer. The external cause (USDA Seamless Summer Option waivers, SY2021-22) is well documented nationally but is stated in no repo artifact, so this review does not assert it as fact — only that the source published the dip.
- **Location**: `_emit_contract_and_readme` (`limitations=`) in `src/etl/education/georgiainsights/free_reduced_lunch/transform.py`.
- **If confirmed, suggested fix**: add one `limitations` sentence, e.g. "FY2022 (SY2021-22) rates dip sharply (state 0.4534 vs ~0.56-0.59 in adjacent years) because COVID-era universal-meal waivers depressed FRL application collection — treat cross-year comparisons spanning FY2022 with caution."

## Notes

- Contract `schema_hash`: `3a1e4394f33288dc91c72a06d9977bce94215412ce53a5277dab6094a4047f42`; contract `version: 1.1.0`.
- Validation summary: 21 pass / 0 fail / 0 warning (`_validation.json` timestamp `2026-07-17T01:09:28.561221+00:00`).
- Freshness: STALE (mtime-only false positive from the 2026-07-18 bulk git refresh; override conditions verified — see Validation Cross-Read for the quoted evidence).
- v1 parity: MATCH — byte-identical with v1 gold.
- Reviewer independence: all findings derived from primary artifacts (transform.py, bronze-data-structure.md, the ODCS contract, `_transform_manifest.json`, `_validation.json`, the 28 bronze CSVs, the gold parquet, and `src/etl/education/CLAUDE.md`); the pre-existing Claude/Codex review files for this topic were not read.
- Caveat: the FY2025/FY2026 `*` elevation and the FY2022 dip are both source-published phenomena carried faithfully into gold; both are interpretation caveats for consumers, not data defects (the former is already documented in the contract; the latter is Judgment Call 1).
