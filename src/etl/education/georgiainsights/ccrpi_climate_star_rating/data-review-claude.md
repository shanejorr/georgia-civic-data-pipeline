# Data Review: ccrpi_climate_star_rating

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Refresh review (adds `2025 School Climate Star Ratings.xlsx`). The 2025 gold matches bronze exactly: an independent raw-cell read (openpyxl) of all 2,302 rows joins 1:1 to gold with 0 value mismatches. The 17 quarter-star values are kept unrounded, all 89 `NA` cells are NULL, and `Comparison Group = 'Exempt'` marks exactly those 89 rows (0 mismatches). Every 2025 district code (234) and school key (2,302) is in the rebuilt dimensions. Earlier years did not change: the 2014-2019 and 2024 parquet files are byte-identical to the pre-refresh snapshot, and hashing current gold without `year=2025` gives the approved baseline `a80a2327…` exactly. An independent all-year reconciliation (18,195 bronze rows − 1 documented duplicate = 18,194 gold rows) finds 0 mismatches. v1 parity: **DIFFERS**, fully explained: the v1 gold (`f0647a7d…`) still had `ccrpi_single_score`, which contract v2.0.0 dropped (approved as `a80a2327…`), and the current hash `713b39ef…` is that approved gold plus the new 2025 partition. Contract stays 2.0.0 with an unchanged `schema_hash`. No Required Fixes. There are three judgment calls. The new one is that GaDOE's "do not compare 2024-25 with previous years" caveat is prose only: the topic summary that Data Explorer and Data Talk's `about:` line show leaves it out, and the Explorer draws 2024→2025 as one connected line. The other two carry over from the 2026-09-03 review: the "suppressed" wording, which is now plainly wrong for 2025's exempt schools, and the single-score overlap (re-verified).

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| (none) | 0 | — | 0 | N/A: `categorical_mappings` is `{}`; the topic has no categorical or demographic column and recodes nothing |

**2a-2d**: N/A (no map entries; the contract declares no `enum`). The closest analogue is the rating value distribution. The 2025 distribution in the structure doc ("1.0 (1), 1.25 (8), 1.5 (12), 1.75 (23), 2.0 (33), 2.25 (37), 2.5 (59), 2.75 (94), 3.0 (113), 3.25 (135), 3.5 (173), 3.75 (187), 4.0 (237), 4.25 (221), 4.5 (256), 4.75 (235), 5.0 (389), `NA` (89)") matches both the raw-cell read and gold exactly. Gold's `group_by` gives `(None, 89), (1.0, 1), (1.25, 8), … (4.75, 235), (5.0, 389)`. Raw rating cell types in 2025 are `float: 1440, int: 773, str: 89` (all 89 strings are `'NA'`). Every cell has number format `0.00`. Off-grid values (`v*4` not whole): 0.

**2e Asian/PI**: N/A (no `demographic` column, no race metrics). **2f mutual exclusivity**: N/A.

**Row-count reconciliation** (manifest `row_counts.by_year`):

| year | file | era | bronze | filtered | gold | note |
|---|---|---|---|---|---|---|
| 2014 | `CCRPI Score and School Climate Star Rating 04.14.15.xlsx` | era_1 | 2,261 | 0 | 2,261 | publication-date filename; in-file year 2014 |
| 2015 | `2015 School Climate Star Ratings and CCRPI scores.xlsx` | era_1 | 2,271 | 1 | 2,270 | documented byte-identical duplicate 705/1052 |
| 2016 | `2016 Star Rating_CCRP 1.26.17I.xlsx` | era_1 | 2,269 | 0 | 2,269 | |
| 2017 | `2017 CCRPI School Climate Star Rating 11.2.17.xlsx` | era_1 | 2,235 | 0 | 2,235 | |
| 2018 | `2018 CCRPI School Climate Star Rating_10_29_18.xlsx` | era_1 | 2,278 | 0 | 2,278 | |
| 2019 | `2019 School Climate Star Rating_11_26_19.xls` | era_2 | 2,279 | 0 | 2,279 | |
| 2024 | `2024 School Climate Star Rating.xlsx` | era_3 | 2,300 | 0 | 2,300 | |
| **2025** | `2025 School Climate Star Ratings.xlsx` | **era_4_district_code_ids** | **2,302** | 0 | **2,302** | new; 2,302 distinct keys |

Assessment: bronze − filtered = gold in every year. The 2025 file routed to the new era 4, not to era 3: the era 4 signature is listed first, and `detect_era_by_columns` takes the first match. The 2025 bronze count equals the structure doc's "2,302 data rows" (openpyxl: `A1:G2303`, header in row 1, 0 empty, merged or hidden rows). Parquet total 18,194 = manifest `total_gold`. All 8 expected years are present, and 2020-2023 are absent as documented.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `Year` (2014-2018) / `School Year` (2019, 2024, 2025) | `year` (Int32) | MAPPED; in-file year (2025 file: `School Year` = 2025 on all 2,302 rows) |
| `System ID` (2014-2024) / **`District Code` (2025)** | `district_code` | MAPPED; era 4 has its own rename map; 2025 codes are text, 2,250 three-digit and 52 seven-digit, so `zfill(3)` is a no-op |
| `School ID` (2014-2024) / **`School Code` (2025)** | `school_code` | MAPPED; 2025 codes are all 4-character text, so `zfill(4)` is a no-op |
| `System Name` / `District Name`, `School Name` | — | CORRECTLY EXCLUDED (dimension attributes) |
| `CCRPI Single Score` (2014-2019) | — | CORRECTLY EXCLUDED (contract v2.0.0; see Judgment Call 3) |
| **`Comparison Group` (2025 only)** | — | CORRECTLY EXCLUDED. `Exempt` matches NULL ratings 89/89 with 0 mismatches. The other labels can mostly be recovered from the schools dimension's `school_level`: `Elem`→elementary 1,161/1,163, `Middle`→middle 461/462, `High`→high 385/388, `Primary`→elementary (grade_high ≤ 02) 66/66. Only the mixed bands (`Elem-Middle`, `K12-Middle-High`) lose detail. Carrying it would add a 2025-only column (contract minor bump). |
| `School Climate Star Rating` | `school_climate_star_rating` (Float64, unit `rating`, [1, 5]) | MAPPED; 2025 quarter stars exact |

No gold column lacks a bronze source. The era 4 rename map (`District Code`, `School Code`, `School Climate Star Rating`) has no typos, and the rename-coverage guard would raise if any of the three were missing.

**Contract prose fidelity** (checked for contradictions with the structure doc and with GaDOE's School Climate page, read via WebFetch on 2026-10-25):
- Hold Harmless claim: confirmed. The page says "The 2024–2025 school year serves as a statewide Hold Harmless year" and "Results should not be used for accountability decisions, consequences, or comparisons to previous years." Its NA legend: "Not Applicable – School is exempt".
- "published 2014-2019 and 2024-2025", `available_years`, `year_gaps` 2020-2023: correct.
- null_meaning: "11-89 NULLs per year" is correct (17/28/35/11/42/42/60/89). "2025: all 89 NULLs are schools GaDOE marks exempt" is correct.
- school_code: "the 2025 file ships 4-digit text codes" is correct.
- Quality check description: "verified 2025: 17 distinct values 1.00-5.00, 0 off-grid" is correct.
- No contradictions. One omission, in `summary`, is Judgment Call 1, and the generic `limitations` line is Judgment Call 2.

## Value-Level Spot Checks

All bronze values below are raw cells quoted from `2025 School Climate Star Ratings.xlsx` (sheet `Star Rating`, openpyxl, `data_only=True`) as `School Year | District Code | District Name | School Code | School Name | Comparison Group | rating (cell type)`.

**4a Extreme rows (2025)**

| trace | Excel row | bronze | expected | gold | verdict |
|---|---|---|---|---|---|
| MIN (only 1.0) | 1918 | `2025 \| '718' \| 'Quitman County' \| '0110' \| 'Quitman County High School' \| 'High' \| 1 (int)` | 1.0 | (2025,718,0110) → 1.0 | MATCH |
| MAX first | 14 | `2025 \| '761' \| 'Atlanta Public Schools' \| '0415' \| 'Atlanta Classical Academy' \| 'K12-Middle-High' \| 5 (int)` | 5.0 | (2025,761,0415) → 5.0 | MATCH |
| MAX last | 2295 | `2025 \| '758' \| 'Wilkinson County' \| '0275' \| 'Wilkinson County Middle School' \| 'Middle' \| 5 (int)` | 5.0 | (2025,758,0275) → 5.0 | MATCH |
| lowest fractional (1.25) | 171 | `2025 \| '611' \| 'Bibb County' \| '0109' \| 'Bruce Elementary School' \| 'Elem' \| 1.25 (float)` | 1.25 (unrounded) | (2025,611,0109) → 1.25 | MATCH |
| highest fractional (4.75), 7-digit | 2 | `2025 \| '7830623' \| 'Academy For Classical Education' \| '0623' \| … \| 'K12-Middle-High' \| 4.75 (float)` | 4.75 | (2025,7830623,0623) → 4.75 | MATCH |
| int-typed cell | 9 | `2025 \| '602' \| 'Atkinson County' \| '0103' \| 'Atkinson County High School' \| 'High' \| 4 (int)` | 4.0 | (2025,602,0103) → 4.0 | MATCH |

**4b Ordinary traces (2025; every sample row in the structure doc, plus charters and changed schools)**

| Excel row | bronze | gold | verdict |
|---|---|---|---|
| 129 | `'607' \| 'Barrow County' \| '0105' \| 'County Line Elementary School' \| 'Elem' \| 4.75` | (2025,607,0105) → 4.75 | MATCH (doc sample) |
| 397 | `'773' \| 'City Schools of Decatur' \| '0405' \| 'Winnona Park Elementary School' \| 'Primary' \| 5 (int)` | → 5.0 | MATCH (doc sample) |
| 1652 | `'691' \| 'Long County' \| '0288' \| 'Long County Middle School' \| 'Middle' \| 3.5` | → 3.5 | MATCH (doc sample) |
| 985 | `'656' \| 'Fayette County' \| '0491' \| 'Flat Rock Middle School' \| 'Middle' \| 4.5` | → 4.5 | MATCH (doc sample) |
| 2220 | `'747' \| 'Walton County' \| '0291' \| 'Loganville Middle School' \| 'Middle' \| 3.75` | → 3.75 | MATCH (doc sample) |
| 1996 | `'7830649' \| 'Rocky Creek Charter Academy' \| '0649' \| … \| 'Elem' \| 4.25` | (2025,7830649,0649) → 4.25 | MATCH (new 2025 charter, 7-digit kept) |
| 108 | `'604' \| 'Baker County' \| '0102' \| 'Baker County Elementary' \| 'Elem' \| 4.5` | → 4.5 | MATCH (new 2025 key) |
| 1931 | `'721' \| 'Richmond County' \| '0394' \| 'Belair Elementary School' \| 'Elem' \| 4 (int)` | → 4.0 | MATCH (code was "Belair K-8 School" in 2019/2024) |
| 823 | `'644' \| 'DeKalb County' \| '0190' \| 'Pine Ridge Elementary School' \| 'Elem' \| 3.75` | → 3.75 | MATCH (dimension names this code differently; see Notes) |

Earlier eras: every 2014-2019 and 2024 value was re-checked by the independent pandas read (`dtype=str`, `keep_default_na=False`) of all 8 files: 0 mismatches over 18,194 joined rows, 0 raw-only and 0 gold-only keys. Examples from the same read: 718/0110 Quitman County High `2014 3.0 … 2019 3.0, 2024 1.0, 2025 1.0`; 607/0105 County Line Elementary `2014 5.0 … 2024 3.0, 2025 4.75`. The pre-refresh review's 21 extreme and 14 ordinary traces for those years still hold, because those partitions are byte-identical.

**4c Sentinel year attribution**: PASS. Year literals in `transform.py` appear only in comments, prose and the year-scoped quality SQL. The year comes from the in-file `School Year` (2025 on all 2,302 rows), and `extract_year_from_filename` on `2025 School Climate Star Ratings.xlsx` gives 2025 (an agreeing cross-check; it raises on disagreement).

**4d Aggregate rows**: N/A. Rows are school-level only (no NULL or `ALL` IDs in 2025; the transform guard would raise), and nothing is derived.

**4e Dedup tie-break**: N/A. No year is covered by two files, and 2025 has 2,302 distinct keys in 2,302 rows. The only duplicate source-wide is still the documented byte-identical 2015 pair.

**4f Suppression / `NA` semantics**: every 2025 `NA` maps to NULL, 89/89. Traced: row 47 `'761' | '0403' | 'Hank Aaron New Beginnings Academy' | 'Exempt' | 'NA' (str)` → NULL; row 2297 `'759' | '0197' | 'Worth County Achievement Center' | 'Exempt' | 'NA'` → NULL; row 861 `'891' | 'Department of Juvenile Justice' | '0104' | 'Atlanta Youth Development Campus' | 'Exempt' | 'NA'` → NULL; row 1732 `'7820108' | 'Mountain Education High School' | '0108' | 'Exempt' | 'NA'` → NULL; row 2116 `'736' | 'Thomas County' | '0100' | 'Bishop Hall' | 'Exempt' | 'NA'` → NULL. Blank rating cells in any file: 0. Non-`NA`, non-numeric rating strings in any file: none.

**Dimension check (2025 keys)**: all 234 district codes are in `data/gold/education/_dimensions/districts.parquet` (rebuilt 2026-10-24 19:06). By type: 180 standard, 1 state_agency (`891`), 1 state_school (`799`), 39 commission_charter, 13 state_charter. All 2,302 `(district_code, school_code)` pairs are in `schools.parquet`. Of the 52 seven-digit codes, 49 are shared with 2024 under renamed district names, e.g. `7820618` "State Charter Schools- Coastal Plains High School" (2024) → "Coastal Plains High School" (2025). The other 3 are new (`7820620`, `7830648`, `7830649`). The validator's FK check agrees ("district_code -> districts: all 245 keys resolve", "school_code -> schools: all 2501 keys resolve").

## Validation Cross-Read

- `_validation.json`: `passed: true`, 20 pass / 0 fail / 0 warning, timestamp 2026-10-25T15:49:26Z, after manifest `generated_at` 2026-10-25T15:48:27Z and transform mtime 15:39:05Z, so fresh. `contract_parquet_schema` (8 files), `contract_quality_sql` ("All 5 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` all pass. Read loss: none (no `read_loss` section). `check_bronze_freshness.py`: "PASS: all 8 bronze file checksums match; no unanalyzed files". The 2025 SHA-256 `fce57b5c…6971` matches the structure doc, and its size (119,498 bytes) equals the publisher blob's `Content-Length`.
- `schema_hash`: `6688f79cce941b9180fa824ee3d2cccc4fba2c44eeb61e785b8dbd3549d5879d`, unchanged from the pre-refresh contract. `version` stays 2.0.0, which is right: no new column or enum value. The contract diff touches only prose, `example_queries` (2024→2025), `year_range` (2014-2025), `available_years`, and the whole-star SQL scope plus the new quarter-star check. All of these sit outside the hash.
- **§4b masking audit**: no `_null_*` helpers and no `masked_values` section. Nothing to mask: 0 out-of-range values and 0 off-grid values in any year.
- **§15b coverage**: adequate. The checks are the [1, 5] range, whole star for `year <= 2024`, quarter star for `year >= 2025`, school-level-only, and non-empty. The scoping is right: an unscoped whole-star check would fail on 2025's 1,440 float cells, most of them fractional, and a future off-grid step would fail the quarter-star check loudly. The `Exempt` ⇔ NULL invariant cannot be a gold check (the column is not carried), so the transform enforces it at read (`_check_exempt_matches_null_rating`). I confirmed it independently: 0 mismatches.
- **v1 parity** (output verbatim):

```
DIFFERS from v1
  v1:  f0647a7d59c28b46ede82517041aa53b928f8a3a77fdc8d9fb3465454245cdf7
  now: 713b39ef6f899a1dcead0968984fe04f4307b4840ec6d7126a01b6f1957f9b12
```

  Explained. The v1 baseline (approved 2026-05-30) carried `ccrpi_single_score`, which was dropped in contract v2.0.0. The v2 gold was approved 2026-06-23 as `a80a2327…` (topic-status). The pre-refresh snapshot hashes to `a80a23278947b9432752a95e477bf1840a1250b62674ba3cb9c6381da8643489`, and current gold with `year=2025` excluded hashes to the same value. So the only change since approval is the added 2025 partition.

## Cross-Era Consistency

- **Regression vs pre-refresh gold** (`gold_before` snapshot): for each of 2014-2019 and 2024, row counts are identical (2,261 / 2,270 / 2,269 / 2,235 / 2,278 / 2,279 / 2,300), the parquet schemas are equal, the file bytes are equal, no keys were added or removed, and a `(year, district_code, school_code)` value diff finds 0 differences.
- **Cross-year NULL sweep (3c)**: `school_climate_star_rating` NULL share per year is 0.75% / 1.23% / 1.54% / 0.49% / 1.84% / 1.84% / 2.61% / 3.87%. No era-localized ~100% NULL column.
- **Level continuity (3d)**: per-year mean rating is 3.4996 / 3.5045 / 3.5233 / 3.6619 / 3.8721 / 3.9253 / 3.6562 / 3.9808. No >10x jump. The +0.32 move from 2024 to 2025 is the method change GaDOE flags, not a scale error. Among the 2,193 schools rated in both years: mean diff +0.312, median +0.25, range -2.75 to +4.0, correlation 0.565, all as the structure doc states. Six-plus schools changed configuration under the same code (e.g. Richmond County 721/0394 "Belair K-8 School" → "Belair Elementary School", 721/0397 "Richmond Hill K-8" → "Richmond Hill Middle School", 604/0105 "Baker County K12 School" → "Baker County High School"). For these the 2024→2025 change is between different school configurations as well as different methods. This is source behavior.
- **Key churn 2024→2025**: 2,280 keys in both years, 22 new (10 `Exempt`), 20 dropped, as the structure doc states.
- Era boundaries: 2019→2024 (pre-existing, unchanged) and 2024→2025 (new era 4) both reconcile 1:1 to bronze.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Rename-coverage guard per era; `Comparison Group` and `District Name` are deliberate drops (Column Coverage) |
| Era routing | PASS | `era_4_district_code_ids` is listed before `era_3_climate_only`, whose signature the 2025 columns also satisfy; manifest records era_4 for the 2025 file; no earlier file has `District Code` |
| Filter logic | PASS | Only filter is the logged 2015 duplicate drop (`filtered_explicit_by_reason`) |
| Normalization map completeness | N/A | No recodes |
| `strict=False` casts | PASS | 0 non-numeric, non-`NA` rating values in any file, so the casts NULL nothing beyond the `NA` markers; quarter values cast exactly |
| Dedup keys + tie-break | PASS | Keys `(year, district_code, school_code)`; 2025 has no duplicates |
| Year extraction | PASS | In-file year with filename cross-check |
| Exempt ⇔ NULL guard | PASS | Runs whenever `Comparison Group` is present (it is not renamed); raises on any disagreement; independent check 0 mismatches |
| §4b masks (5b) | N/A | None needed |

## NEEDS_JUDGMENT

### Judgment Call 1: GaDOE's "do not compare 2024-25 with previous years" reaches consumers as prose only; the summary and the Explorer chart leave it out
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The refresh puts two rating methods in one column. GaDOE says 2024-25 results "should not be used for … comparisons to previous years". The contract states this in `purpose`, in the `year` and metric descriptions, and in the metric `short_description`, which reaches Data Talk's `key_metric:` line. But `summary` ("Georgia public schools' 1-5 School Climate Star Rating (a CCRPI component), school-level, 2014-2019 and 2024-2025.") does not mention it. The summary is what Data Explorer shows in its topic header (`TopicSummaryCard.tsx` renders `meta.summary`) and what Data Talk gives the narrator as `about:`. Data Explorer draws a multi-year topic as a line that breaks only at year gaps. So a school's 2024 and 2025 points are joined with no on-screen caveat: Data Explorer uses `short_description` only for categorical-control glosses (`deriveControls.ts`), and the platform has no structured method-break field (nothing like `year_meaning` for a series break). Data Talk's analysis toolkit also treats a `rating` key metric as WLS-inferential for `trend` (`catalog.supports_kind`), with no awareness of the break.
- **Evidence available**: GaDOE School Climate page, as quoted in Column Coverage. 2024→2025 correlation 0.565 and mean shift +0.31 across the 2,193 schools rated in both years. The `summary` text in `transform.py` `_emit_contract_and_readme()`.
- **Why uncertain**: Nothing in gold is wrong, and the caveat is served in several fields. Whether the summary needs it, or the platform needs a structured break marker, is a product call. The caller expected one column and no version bump, which this keeps.
- **Location**: `_emit_contract_and_readme()` in `transform.py`, the `summary=` kwarg. Platform-level: Data Explorer chart rules and the `src/datatalk/analysis` trend dispatch.
- **If confirmed, suggested fix**: Topic level (cheap, no schema change): add a clause to `summary`, e.g. "…, 2014-2019 and 2024-2025; 2025 uses GaDOE's revised quarter-star method and is not comparable with earlier years." Re-run the transform; gold bytes and `schema_hash` stay unchanged. Platform level (flag to Shane, out of this topic's scope): a contract field marking a method break year, which Data Explorer would show as a chart note and the analysis engine would not fit a trend across.

### Judgment Call 2: "Suppressed cells are NULL" wording (carried from the 2026-09-03 review; now plainly wrong for 2025's exempt schools)
- **Severity if confirmed**: LOW
- **Suspicion**: The emitter's default `limitations: Suppressed cells are NULL (not zero).` and `null_semantics.suppressed_to_null: true` are served everywhere. In 2025 all 89 NULLs are schools GaDOE marks "Not Applicable – School is exempt" (`Comparison Group = 'Exempt'`, 89/89), not suppressed cells. Because `suppressed_to_null` is true, the Data Talk card shows "Some values are withheld by the source, usually because the group is too small to report." (`cardNotes.ts` + `strings.ts`), and the narrator rules suggest "withheld to protect privacy". Either would mis-describe, for example, Atlanta Area School for the Deaf (799/1893) or the DJJ campuses in 2025.
- **Evidence available**: Raw-cell census: every NULL in every year is a literal `NA` (17/28/35/11/42/42/60/89), with 0 blank cells. GaDOE legend: "Not Applicable – School is exempt". The column `null_meaning` is already accurate and does reach the Excel "Blank cells" row.
- **Why uncertain**: For 2014-2024, `NA` includes "very small enrollments", which may reflect an n-size rule. `suppressed_to_null=False` derives "This source has no suppression…", which could overclaim for those years. The line is the generic default, and the precise `null_meaning` is served next to it.
- **Location**: `_emit_contract_and_readme()` in `transform.py`, the `write_data_dictionary(...)` call (no `limitations=` kwarg, `suppressed_to_null` defaulted).
- **If confirmed, suggested fix**: Pass `limitations=` with source-accurate text, e.g. "NULL ratings are schools GaDOE did not rate (a literal `NA` in the source: new schools, special-purpose facilities, very small enrollments; in 2025, schools GaDOE marks exempt); 2020-2023 are absent; no district or state rows." Also set `suppressed_to_null=False` if Shane judges that no `NA` is privacy suppression, so the card says "Blank cells have no published value". Contract-only change; gold and `schema_hash` stay unchanged.

### Judgment Call 3: "Fully duplicated / strict superset" justification for dropping `CCRPI Single Score` is overstated by 5 values (carried; re-verified 2026-10-25, unaffected by this refresh)
- **Severity if confirmed**: LOW
- **Suspicion**: The module docstring says `ccrpi_scoring_by_component.ccrpi_single_score` is "a strict superset" / "fully duplicated". Coverage is complete, but 5 values from this bronze appear nowhere in gold.
- **Evidence available**: Re-run today against `data/gold/education/ccrpi_scoring_by_component/`: 13,160 non-`NA` bronze scores, 0 with no sibling score, 5 where no sibling row agrees: 2015 `761/0206` 69.0 vs 72.7; 2015 `761/0605` 83.1 vs 85.9; 2015 `891/0405` 36.3 vs 36.6; 2018 `625/0512` 81.2 vs 59.9; 2018 `625/4068` 71.7 vs 62.1. These are the same 5 the 2026-09-03 review found.
- **Why uncertain**: Bronze cannot show which GaDOE release is authoritative. The served `purpose` says only that the score "lives in the `ccrpi_scoring_by_component` topic", which holds for every school-year; the "strict superset" wording sits in the unserved docstring.
- **Location**: module docstring of `transform.py` (the `notes` list is not emitted into the contract).
- **If confirmed, suggested fix**: Soften the docstring to "covered for every school-year with a published score; 5 school-years (2015 ×3, 2018 ×2) differ between the two releases". Optionally note the 5 in the sibling contract. No gold change.

## Notes

- **Re-approval needed**: `topic-status.yaml` holds `approved_gold_sha256: a80a2327…` (2026-06-23). Current gold is `713b39ef…`, so `check_approved_topics.py` will report drift until `/approve-topic` is re-run for the 2025 refresh. That drift is the 2025 partition alone; the other partitions are verified unchanged.
- **Coverage change to flag**: this adds a year (2025) and a method break to a served topic. Per the root CLAUDE.md, flag Shane in case the org-wiki positioning note lists this topic's years.
- **Dimension label differences (not this topic's defect)**: 31 of 2,302 2025 school names differ from the rebuilt `schools.parquet` (normalized compare), and 6 of 234 district names differ. Most are truncation or prefix differences (e.g. `7830644` "The Anchor School" vs dim "State Specialty Schools II- The Anchor School"; 644/0610 dim "Arabia Mountain High School - Acade") or the documented override (659/1052 Royston → "South Franklin Elementary School"). A few look like different names for the same code: 644/0190 "Pine Ridge Elementary School" (the name in every year 2014-2025 of this source) vs dim "Stephenson Elementary School"; 660/5052 "Conley Hills Elementary School" (every year) vs dim "Briar Hills Elementary School"; 736/0100 "Bishop Hall" vs dim "Thomas County Academy"; 707/0123 "Newton County Theme School at Ficquett" vs dim "Newton County STEAM Academy". These are probably newer names in GOSA's bronze under the latest-name rule, but that is not verified. Worth a look by whoever owns `build_dimensions.py`. FKs resolve either way.
- **State-school code change (pre-existing, source-driven)**: the three state schools (Atlanta Area School for the Deaf 1893, Georgia Academy for the Blind 1894, Georgia School for the Deaf 1895) are under district codes `7991893`/`7991894`/`7991895` in 2014-2019 and under `799` in 2024-2025. A per-school series therefore splits across two keys. This was already in the approved 2024 data. The dimension carries both codes (`799` as state_school, active true; the 7991xxx codes active NULL).
- **Structure doc staleness (not a gold defect)**: Era 1's "Suppression Markers (2018): None … true nulls (blank cells)" and the ETL bullet "Star Rating nulls are real data … (42-60 per year …) have blank star ratings" are superseded by the doc's own Corrections #2-#4 (0 blank cells; 11-89 `NA` per year). The Era 3 section carries a "Superseded" pointer, but Era 1 does not.
- **Validation summary**: 20 pass / 0 fail / 0 warning; `schema_hash` `6688f79cce941b9180fa824ee3d2cccc4fba2c44eeb61e785b8dbd3549d5879d`; version 2.0.0. `scripts/check_contracts.py` was not run: it fails locally on every contract because the installed datacontract-cli predates apiVersion v3.2.0, an environment issue.
- **Risk hypotheses**: (1) Asian/PI: N/A, no demographic. (2) Column-rename typo: PASS; era 4 map checked, 3c clean. (3) Sentinel year: PASS. (4) Derived-row aggregation: N/A. (5) Dedup tie-break: N/A, no overlap years. (6) Mutual exclusivity: N/A. (7) Semantically wrong mapping: N/A, no recodes; the closest analogue, keeping 2025 quarter stars unrounded in the same column, is correct per bronze and is the subject of Judgment Call 1 only for how it is presented.
- **Known issues not flagged, per instructions**: no 2020-2023 releases held; the second 2014-2019 file variant GaDOE lists is not held.
- Review scripts (outside bronze, run with `python -I`) are in `<scratchpad>/review_ccsr/`.
