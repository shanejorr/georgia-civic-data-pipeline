# Data Review: enrollment_october_gender_race_ethnicity

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold faithfully reflects the bronze: all 9 categorical map entries are semantically correct (split Asian/Pacific Islander convention, verified by partition math against the published state total), every value-level trace (4 extreme rows, 2 ordinary entities, 4 suppression traces, 17 years of state-row twins) matches quoted bronze exactly, row counts reconcile in closed form ((bronze − bronze/3) × 7 − 238 = 599,760), and the parent-child feasibility screens find 0 violations across all years. v1 parity: DIFFERS — fully explained by the rebuild's metric-column rename `student_count` → `num_students` (parquet bytes change); per-year-per-level row counts and metric stats (non-null 261,187 / null 338,573 / min 15 / max 387,073) are identical to the v1 gold-data-structure artifact. One MEDIUM Required Fix: the contract's quality checks do not tie the aggregation levels together (the state-level 14-row partition check is authored, but no state↔district / district↔school count-feasibility check exists, and the per-geography 14-row completeness is unenforced below the state level).

## Manifest Verification

Categorical map summary:

| column | entries | bronze seen | unmapped | status |
|--------|--------:|------------|---------:|--------|
| gender | 2 | 2 | 0 | PASS |
| race | 7 | 7 | 0 | PASS |

Full map review — `gender` (2/2 correct):

| bronze → gold | correct? |
|---------------|----------|
| `Female` → `female` | ✓ |
| `Male` → `male` | ✓ |

The third documented bronze value `Total` does not appear in `bronze_values_seen` because it is deliberately dropped *before* the map applies (transform.py:301); the drop is recorded per file under `filtered_explicit` (`gender_total_rows_dropped_redundant_with_female_plus_male` = 42,857 = total_bronze/3 exactly). Deliberate, recorded, and justified — not a file-routing bug. Gold contains only `female`/`male` (executed: `distinct gold gender values: ['male', 'female']`).

Full map review — `race` (7/7 correct). Bronze keys are the seven wide count-column names (post-strip), mapped 1:1:

| bronze → gold | correct? |
|---------------|----------|
| `Ethnic Hispanic` → `hispanic` | ✓ non-overlapping ethnicity bucket; partition math below proves it is not an overlay |
| `Race AmericanIndian` → `native_american` | ✓ bronze doc line 70: "non-Hispanic American Indian / Alaska Native"; canonical race key |
| `Race Asian` → `asian` | ✓ Asian-only — bronze publishes a *separate* `Race Pacific Islander` column in every file |
| `Race Black` → `black` | ✓ |
| `Race Pacific Islander` → `pacific_islander` | ✓ bronze doc line 70: "non-Hispanic Native Hawaiian / Pacific Islander" |
| `Race White` → `white` | ✓ |
| `Two or more Races` → `multiracial` | ✓ canonical key for two-or-more-races |

All seven gold race values are category `race` in `DEMOGRAPHIC_CATEGORIES` and exist (with `female`/`male`) in `data/gold/_dimensions/demographics.parquet` (executed: 9/9 rows present). Contract cross-check (2c): `gold_values_produced` equals the contract `enum` for both columns exactly. Unmapped (2d): 0 for both.

**2e Asian/PI conflation — PASS (split convention, positive math).** `gold_values_produced` includes a separate `pacific_islander` bucket, and bronze publishes a separate `Race Pacific Islander` column (bronze doc lines 70, 96, 201). Executed positive evidence — gold 2026 state cells sum to the published statewide total exactly:

```
2e: state 2026 sum of 7 race x 2 gender cells = 1715031 (bronze published total 1,715,031)
asian 92,062; black 616,403; hispanic 335,934; multiracial 87,879;
native_american 4,294; pacific_islander 1,694; white 576,765
```

matching the bronze doc's quoted Total row (`4,294 + 92,062 + 616,403 + 1,694 + 576,765 + 87,879 (race) + 335,934 (Hispanic) = 1,715,031`, bronze doc line 74). A combined bucket would have made `pacific_islander` ≡ 0; instead the seven buckets partition total enrollment.

**2f Mutual exclusivity — PASS (single convention).** The split pair `asian`/`pacific_islander` exists with no `asian_pacific_islander` rollup anywhere; gender has no `total`. No natural-key group can mix conventions.

Row-count reconciliation (3a): all 17 expected years (2010–2026) present, expansion factor ~4.6648 every year — the closed form `gold = (bronze − bronze/3) × 7 − 14` (drop 1/3 Total rows, ×7 unpivot, −14 state-twin dupes) reproduces every year exactly, e.g. 2010: 7,377 × 14/3 − 14 = 34,412 ✓; 2026: 7,665 × 14/3 − 14 = 35,756 ✓. Totals: (128,571 − 42,857) × 7 − 238 = 599,760 ✓. Filtered counts internally consistent: gender-Total 42,857 = 128,571/3; state dupes 238 = 17 × 14.

## Column Coverage

| bronze column | gold column | status |
|---------------|-------------|--------|
| filename `Fiscal YearYYYY-1` | `year` | MAPPED (filename regex + preamble cross-check, raises on mismatch) |
| `System ID` | `district_code` | MAPPED (`""` → NULL before zfill(3); 7-digit charters pass through) |
| `System Name` | — | CORRECTLY EXCLUDED (dimension attribute; star-schema check passed) |
| `School ID` code prefix | `school_code` | MAPPED (`^(\d{4})-` first-hyphen extract, zfill(4); `State-Wide` → NULL) |
| `School ID` name part | — | CORRECTLY EXCLUDED (dimension attribute) |
| `Gender` | `gender` | MAPPED (strict 2-value map; `Total` rows dropped + recorded) |
| 7 race/ethnicity count columns | `num_students` (via ×7 unpivot + `race`) | MAPPED (`*` → NULL at read, Int64 cast) |

No gold column lacks bronze lineage (`detail_level` is synthesized for routing and dropped at export). The structure doc's Gold Schema table named the metric `student_count`/`demographic`; its own Corrections section records the rename to `race`, and the rebuild renamed the metric to canonical `num_students` (the Corrections line still says `student_count` — a bronze-doc note slip only; the contract and validator agree on `num_students`).

**Contract prose fidelity** — audited `purpose`/`limitations`/`null_semantics` + column descriptions against the bronze doc, contradictions only: year range 2010–2026 ✓ (doc: "34 files spanning 2010-2026"); suppression scheme `*` → NULL, per-cell not per-row ✓ (doc line 207); "every non-null value is >= 15" ✓ (doc line 173: "the `min` of every race column is exactly **15**", and manifest min_val = 15.0 all 17 years); split Asian/PI convention ✓ (doc: separate columns); Hispanic non-overlapping ✓ (doc's 1,715,031 partition math, re-executed above); gender `Total` drop ✓ (doc lines 357, 381-389); year semantics "2026 = October 2025" ✓ (doc: collected "October 7, 2025"). No contradictions found.

## Value-Level Spot Checks

**4a extreme rows (all MATCH).** Global max: gold `2010, state, white, male = 387,073` — bronze 2010 District-file state row: `System ID="" System Name="State-Wide" Gender=Male … Race White=387073` ✓ (and identical in the School file). District-level max: gold `2010, 644, black, male = 36,494` — bronze: `System ID="644" System Name="DeKalb County" Gender=Male … 'Race Black': '36494'` (full row quoted: Hispanic 5721, AI 125, Asian 2271, Black 36494, PI 49, White 5608, Two 737 — all 7 gold cells match) ✓. School-level max: gold `2014, 7820110/0110, white, female = 4,018` — bronze: `'State Charter Schools- Odyssey Charter School', '0110-Odyssey Charter School', Female … 'Race White': '4018'` (other 6 cells match, incl. `Two or more Races: None` → NULL) ✓. Global min (15; 5,959 rows): traced `2010, 602, multiracial, female = 15` — bronze: `System ID="602" System Name="Atkinson County" Gender=Female … 'Two or more Races': '15'` with AI/Asian/PI = `*` → gold NULL ✓.

**4b ordinary traces (all MATCH).** 2026 district 675 Henry County — bronze Female `(2751, 64, 548, 13545, 16, 2601, 1171)` / Male `(2775, 61, 622, 13817, 21, 2774, 1184)` (Hispanic, AI, Asian, Black, PI, White, Two) = gold's 14 cells exactly; bronze `Total` row correctly absent from gold ✓. 2010 state 14 rows match the quoted bronze state rows cell-for-cell (e.g. hispanic F 91,797; AI F 2,154; black F 308,178; PI M 743; multiracial F 23,290 / M 23,095) ✓. `Total == Female + Male` independently spot-verified on the Henry County 2026 row: 2751+2775=5526, 64+61=125, 548+622=1170, 13545+13817=27362, 16+21=37, 2601+2774=5375, 1171+1184=2355 — all seven equal bronze's published Total row ✓.

**4c sentinel year-attribution — N/A.** No year exists in any data row (bronze doc: "There is no year column inside the data"). `year` comes from the filename regex only; the preamble pattern `Fiscal Year (\d{4})-1` is used solely as a cross-check that raises on disagreement (transform.py:217-222). Grep for year literals in transform.py finds only the two regexes, comments, and contract text.

**4d aggregate-row reconciliation (aggregates COME FROM BRONZE → feasibility screen, 0 violations).** Executed across all years × race × gender: (a) state cell < sum of published district cells: **0 violations** (min coverage ratio 0.6026, median 0.9914 — the lowest ratios are all `pacific_islander`, expected given ~92% district-level PI suppression; suppressed cells only add); state < max district cell: 0. (b) district cell < sum of published school cells: **0 violations**; district < max school cell: 0. (c) gold Female+Male at state level reconstructs the bronze Total rows exactly (2010: black 623,586 / hispanic 188,411 / AI 4,445 / multiracial 46,385; 2026: 616,403 / 335,934 / 4,294 / 87,879 — matching bronze quoted values).

**4e dedup tie-break — PASS.** The only overlap is the state-row twins (each year's District and School files both publish the 3 state rows). Executed: twin frames value-identical for **all 17 years** (`all 17 years state twins identical: True`); the collision guard runs before `deduplicate_by_detail_level`, and gold equals the twin value (e.g. 387,073 trace above). Manifest records 238 = 17 × 14 removals.

**4f suppression semantics — PASS.** `*` is the only marker (bronze doc verified; reader registers `null_values=["*"]`). Traces: 2026 school `737/3052-Northeast Middle School, Male` bronze `Hispanic=86 AI=* Asian=* Black=127 PI=* White=128 Two=*` → gold 86 / NULL / NULL / 127 / NULL / 128 / NULL ✓; 2026 school `644/3056, Male` bronze `Black=178`, all others `*` → gold 178 + 6 NULLs ✓; 2010 district `602, Female` (3 `*` cells → NULL) ✓; 2014 school `7820110/0110, Female` (`Two=*` → NULL) ✓. Suppression is per-cell, and the suppressed row is preserved with NULL — matching the contract's `null_meaning`.

## Validation Cross-Read

`_validation.json`: **passed: true, 21 pass / 0 fail / 0 warning** — including `contract_parquet_schema` (51 files), `contract_quality_sql` (7 checks), `grain_uniqueness` (`['year','district_code','school_code','race','gender']`), `foreign_keys` (district_code: 256 keys resolve; school_code: 2,720 keys resolve), geography nulling ×3. `schema_hash`: `ed137f9d5a165e37f018c7a89234153a59494127b5d164105adc5cf4ce6628f2`.

**Freshness gate (orchestrator override applied).** Mechanical check prints STALE (transform mtime 2026-07-18T17:12:06.891889+00:00 > manifest `generated_at` 2026-07-17T01:09:23.679982+00:00) — the documented 2026-07-18 bulk git working-tree refresh. Override conditions verified: (a) `git status --porcelain -- transform.py` is **empty**; (b) `git log -1` = `aadf24f6` at 2026-07-16T21:19:19-04:00 (~10 min after `generated_at`), whose diff to transform.py is exactly one line — `+        version="1.1.0"` in `write_data_dictionary(...)` (contract-emission metadata only; commit message documents "then re-ran all 43 transforms (self-validating)… gold parquet is byte-identical"), and the on-disk contract carries `version: 1.1.0`, which only the post-edit code could have emitted; (c) `_validation.json` `passed: true`, `timestamp` 2026-07-17T01:09:23.794210 ≥ `generated_at`. Orchestrator corroboration: `scripts/check_approved_topics.py` reports all 56 approved topics + 4 dimensions match stored baselines. **Verdict: STALE (mtime-only false positive from the 2026-07-18 bulk git refresh; override conditions verified)** — full review proceeded. `read_loss`: 0 events (manifest omits the section) — nothing to acknowledge.

**5b §4b masking audit — N/A.** transform.py contains no `_null_*` helpers and declares "No section 4b masks" (counts non-negative by construction); the manifest has no `masked_values` section. Consistent.

**5c §15b coverage judgment — GAP (Required Fix 1).** The contract's 7 quality checks cover non-emptiness, enum conformity (race, gender), non-negativity, the suppression floor, state-never-suppressed, and the state-level 14-row partition. Missing: any check tying the aggregation levels together (the "partition sums" class) — `state ≥ sum of published district cells` and `district ≥ sum of published school cells` per (year, race, gender) — and the per-geography 14-row (2 genders × 7 races) completeness below the state level. I executed both invariants against current gold and they hold universally (0 violations; 0 of 42,840 geography groups deviate from 14 rows / 2 genders / 7 races), so they are authorable today and would guard every future re-run against garbling the way the act_scores swap was caught.

**5d v1 parity — DIFFERS (explained).** Executed output:

```
v1 baseline entry present: True
DIFFERS from v1
  v1:  e3ad1be5b8a96cf8b48e1828daca3a9a61fa3c8a9d395aa069c99f68d1766882
  now: 8e1bad7b76208808f2521383986a8f096e340d3f8477a42437d38d5094f052e3
```

Explanation: the rebuild renamed the metric column `student_count` → `num_students` (v1 transform step 6: "a single `student_count` metric"; current STANDARD_COLUMNS/contract use `num_students`), which changes parquet bytes and therefore the hash. Value parity verified against the v1 tag's gold-data-structure.md: per-year per-level row counts identical for all 51 partitions (executed: `per-year per-level row counts identical to v1 gold-data-structure.md: True`, total 599,760 = v1's 599,760), and manifest metric-stat sums equal v1's exactly (non-null 261,187; null 338,573; min 15.00; max 387,073.00 — executed `match: True`). Same grain, same 7 race + 2 gender values, same Total-drop and dedup semantics in v1's own doc.

## Cross-Era Consistency

Single era (`era_1_2010_2026_fte_cycle1`, all 34 files share one post-strip column set) — no era boundaries, no overlap years beyond the state-row twins (Step 4e). Cross-year NULL sweep (3c): `num_students` NULL rate declines smoothly 60.2% (2010) → 53.2% (2026) — the documented multiracial-growth suppression decline; no year ≥95% NULL. Risk-2 variant, per-race per-year NULL rates: stable for every bucket (black ~12.5–13.9%, white ~17.5–23.2%, hispanic ~42.2%→19.2% declining, asian ~76–79.5%, multiracial ~72.1%→43.5% declining, native_american ~98.3–98.7%, pacific_islander ~99.2–99.4%); 0 race-years ≥99.9% NULL — no era-localized mapping gap. All 7 race values have non-null coverage from 2010 (contract `value_coverage` first_year = 2010 for all). Year-over-year state totals (3d): ratios 0.977–1.012 across all 16 adjacent pairs — no >10x jumps, no ~1.5–2x spike-and-revert (the 2020→2021 −2.2% dip is the COVID enrollment year; 2025→2026 −1.7% continues the post-2023 plateau).

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| silent column drops | PASS | `require_race_columns` + `base_required` guards raise on any missing bronze column (transform.py:260-269) |
| era routing correctness | PASS | single era; `FILENAME_PATTERN` raises on unexpected filenames; preamble title + year cross-checks raise on mismatch |
| filter logic logged+justified | PASS | gender-`Total` drop logged + `record_filtered` per file; state-twin removal computed and recorded before dedup erases evidence |
| normalization map completeness | PASS | 7 race columns + 2 genders = the full documented bronze vocabulary; strict maps with `99999999` sentinel; unmapped_count = 0 |
| `strict=False` casts | PASS | Int64 cast on the 7 count columns only, after `null_values=["*"]` at read — belt-and-braces, justified (transform.py:347-352) |
| dedup keys + tie-break | PASS | collision guard proves state twins value-identical (all 17 years re-verified) before `deduplicate_by_detail_level`; `sort_col` tie-break irrelevant for identical twins but explicit |
| year extraction | PASS | filename-only, cross-checked against preamble with loud failure |
| §4b masks | N/A | none present, none recorded — consistent (Step 5b) |
| contract quality coverage | **MEDIUM** | no state↔district / district↔school partition-feasibility check; per-geography 14-row completeness unenforced below state level (Required Fix 1) |

## Required Fixes

### Fix 1: Author quality checks tying the aggregation levels together (partition feasibility + per-geography completeness)
- **Severity**: MEDIUM
- **Issue**: The contract's quality checks never relate the three detail levels to each other and do not enforce the row-completeness structural fact below the state level. Gold state/district/school rows are all bronze-published, and the verified invariants — (a) per (year, race, gender), the state cell ≥ the sum of published district cells and ≥ every district cell; (b) per (year, district, race, gender), the district cell ≥ the sum of published school cells and ≥ every school cell; (c) every (year, geography) group has exactly 14 rows (2 genders × 7 races) — are unenforced forever. A future re-run that garbles one level (a column swap at one detail level, a missed file, a bronze gender-row gap) would pass all 7 current checks.
- **Evidence**: Executed against current gold: `state < sum(published district cells): 0 violations`; `state < max(district cell): 0 violations`; `district < sum(published school cells): 0 violations`; `district < max(school cell): 0 violations`; `geography groups with !=14 rows or !=2 genders or !=7 races: 0 of 42840`. The state-level subset of (c) is already authored (`state_race_gender_partition_complete`), proving the pattern is in-scope for this contract; the district/school generalization and both cross-level feasibility directions are missing.
- **Location**: `_emit_contract_and_readme` (`quality_checks=` list) in `src/etl/education/georgiainsights/enrollment_october_gender_race_ethnicity/transform.py`
- **Suggested fix**: Add quality SQL entries, e.g. (a) `SELECT COUNT(*) FROM (SELECT year, race, gender, MAX(CASE WHEN district_code IS NULL THEN num_students END) AS s, SUM(CASE WHEN district_code IS NOT NULL AND school_code IS NULL THEN num_students END) AS d FROM {object} GROUP BY year, race, gender HAVING s < d) t` mustBe 0; (b) the analogous district-vs-school-sum form grouped by (year, district_code, race, gender); (c) `SELECT COUNT(*) FROM (SELECT year, district_code, school_code FROM {object} GROUP BY year, district_code, school_code HAVING COUNT(*) <> 14) t` mustBe 0. All three are one-sided/suppression-robust (suppressed child cells only lower the published-child sums), hold universally on current gold (evidence above), and would remain enforceable on every future transform run.

## Notes

- Contract `schema_hash`: `ed137f9d5a165e37f018c7a89234153a59494127b5d164105adc5cf4ce6628f2`; contract version 1.1.0 (the aadf24f6 `value_coverage` regeneration — see freshness verdict above).
- Validation summary: 21 pass / 0 fail / 0 warning; manifest `generated_at` 2026-07-17T01:09:23.679982+00:00; `read_loss` section absent (0 events) — raw == parsed for all 34 files.
- Freshness verdict: STALE (mtime-only false positive from the 2026-07-18 bulk git refresh; override conditions verified) — evidence quoted in Validation Cross-Read.
- Bronze-doc caveat (not a gold defect): the Corrections section's "Actual gold column order" line still names the metric `student_count`; the served contract and parquet use the canonical `num_students` (the rename is the sole cause of the v1 hash difference; values verified identical).
- All 7 risk hypotheses dispositioned: (1) Asian/PI conflation — ruled out, split convention with positive partition math (1,715,031); (2) column-rename typo — ruled out, stable per-race NULL rates, single era; (3) sentinel year-attribution — N/A, no year in data rows; (4) derived-row aggregation error — ruled out, aggregates are bronze-published and pass both feasibility directions; (5) dedup tie-break inversion — ruled out, twins value-identical all 17 years; (6) mutual-exclusivity violation — ruled out, single convention both axes; (7) semantically wrong mapping — ruled out, 9/9 entries verified.
