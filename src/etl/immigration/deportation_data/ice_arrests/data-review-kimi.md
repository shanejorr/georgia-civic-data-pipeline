# Data Review: ice_arrests

**Date**: 2026-09-22
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 38 confirmed / 0 refuted / 0 unverifiable of 38 registered
**Must-fix count**: 0

## Summary

Every falsifiable claim the pipeline makes about itself survived independent
attack. The centerpiece is a wholesale shadow recomputation: the entire 6-dimension
state cube was rebuilt from the joined bronze parquet with freshly written maps
(my own criminality/method/gender/citizenship recodes, not the transform's) and
full-joined against gold — **0 of 78,000 cells differ on either count**, and
cell presence matches exactly. The 1.1.0 source-change reconciliation was
re-derived from both bronze files: the joined table's 27,567 Georgia arrests
match the arrest file's deduplicated 27,567 row for row on source-workbook keys
with identical date/criminality/method, gender differs on exactly 292 rows
(Unknown 215 → 55), citizenship on exactly 109, and the published cell-delta
bounds (≤101 / ≤8 / ≤32) reproduce to the arrest. No finding rises above the
level of a note.

## Universal Probes

- **P1 — Grain uniqueness.** Recomputed the contract grain (`year, month,
  county_fips, demographic, criminality, apprehension_method_group,
  citizenship_country`) over all gold partitions: `UNIQUE — grain holds`.
- **P2 — Vocabulary anti-joins.** (a) Gold distinct ⊄ contract enum: NONE for
  all five categoricals (month 13/13, demographic 3/3, criminality 4/4,
  method 5/5, citizenship 25/25, and reverse direction NONE). (b) Manifest
  `bronze_values_seen` ⊄ `map_used` keys: NONE for all four recorded
  categoricals (`unmapped_count=0` each); criminality's map carries the
  `'3 Other'` alias (4 keys / 3 seen) — seen in the arrest file's era sample,
  unused in the joined Georgia subset, harmless. (c) Contract enum ⊄
  `gold_values_produced`: NONE.
- **P3 — Marker / sentinel scan.** No `*`/`TFS`/`N/A`/`NA`/`ALL`/`Unknown`/
  `GEORGIA`/title-case survivors in any gold string column; no non-snake_case
  values; `county_fips` non-NULL rows: **0** (state-only, as claimed).
- **P4 — Reverse column lineage.** All 10 gold columns trace to bronze
  (`apprehension_date` → year/month; `apprehension_state_filled_in` → the
  Georgia filter + NULL `county_fips`; `gender`/`apprehension_criminality`/
  `apprehension_method_simple`/`citizenship_country` → the four categoricals;
  `has_detention_stay` → `num_arrests_detained`; derivations documented for
  `num_arrests` and the rate). Reverse: bronze columns the structure docs
  classify as fact candidates that are absent from gold (`apprehension_method`
  28-value, `ice_program`, `ice_field_office`, `case_category`, `case_status`,
  `threat_level`, `age_group`, `detention_state`, bond trio) each carry a
  standing documented exclusion (domain categorical budget — 3 topic
  categoricals + demographic, grid 3×4×5×25 = 1,500 ≤ ~3,000; deferred not
  lost; second measure family; degraded copies). No untraceable gold column,
  no unexplained bronze drop.
- **P5 — Ledger anchors.** `total_gold` manifest 78,000 == actual parquet
  78,000. `years_processed` 5 == gold years {2022..2026}. Gold rows/year
  {2022: 6000, 2023–2025: 19500, 2026: 13500} == manifest `by_year.gold`.
  Every one of the 52 (year, month) slots holds exactly 1,500 rows; 2022
  months = {10,11,12,all}, 2026 = {01..08,all} — the coverage window's shape.

## Shadow Recomputation

- **R1 — Row ledger.** Read the joined bronze directly: 886,369 national rows;
  Georgia filter yields 27,567; per-year Georgia counts (623 / 2,413 / 2,586 /
  11,163 / 10,782) MATCH manifest `by_year.bronze` and the structure doc. Grid
  prediction 52 slots × 1,500 = 78,000 MATCH actual gold.
- **R2 — Category tally.** Bronze Georgia distincts computed from the raw file:
  criminality 3 (0 NULLs), method_simple 4 (0 NULLs), gender 3 (0 NULLs),
  citizenship 125 (0 NULLs — matches manifest's 125 `bronze_values_seen`, i.e.
  the map was recorded post-Georgia-filter). Every value has a disposition in
  the manifest's effective map; my independently written maps (including
  `KOREA`/`SOUTH KOREA` → south_korea, `CHINA, PEOPLES REPUBLIC OF` → china,
  `STATELESS`/`UNKNOWN` → unknown, all else → other) reproduced every gold
  cell, so no bronze value is misassigned.
- **R3 — Metric totals.** Full-cube rebuild from bronze (32 rollup passes over
  year × month × demographic × criminality × method × citizenship, Unknown-gender
  arrests included in the `all` marginal only), full-joined to gold:
  **num_arrests: 0 mismatched cells of 78,000; num_arrests_detained: 0
  mismatched cells; 0 non-zero gold cells without a shadow counterpart and
  vice versa.** Bronze detained totals per year (330 / 1,526 / 2,075 / 9,591 /
  10,072) MATCH gold's annual `all` cells (23,594 of 27,567 = 85.6%).
- **R4 — Extremes reachability.** Gold per-year maxima of both counts equal the
  bronze per-year totals exactly (e.g. 2025: 11,163 / 9,591) — the annual `all`
  cell carries the year total, so every bronze extreme is reachable. Gold rate
  range [0.0, 1.0], both endpoints real cells.
- **R5 — Aggregate reconciliation.** The exact-partition claims were attacked
  by recomputation, not by re-running the contract SQL: every marginal in the
  rebuilt cube derives from bronze row counts, so the 0-cell diff confirms
  months→year, parts→`all` for all four categoricals, and both counts at once.
  Gender asymmetry verified separately: gold `all − (male+female)` per year =
  {2023: (8,6), 2024: (10,10), 2025: (23,15), 2026: (14,7)} == bronze
  Unknown-gender arrests per year, total 55.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Bronze = DDP joined table, 886,369 rows, 2022-10-01→2026-08-06 | national scan | CONFIRMED | `(886369, 702661, …, date(2022,10,1), date(2026,8,6))` |
| C2 | docstring | Gold = state cube: year × month × demographic × criminality × method × citizenship, full cross on complete time grid | R1+R3 | CONFIRMED | 52 slots × 1,500; cube diff `0 mismatched cells of 78000` |
| C3 | docstring | Joined table's 27,567 GA rows == arrest file's deduplicated 27,567; same date/criminality/method per row | workbook-key join | CONFIRMED | `rows both sides: 27567; arrest-file-only: 0; joined-only: 0; same date/criminality/method: 27567/27567` |
| C4 | docstring | Gender differs on 292 (Unknown 215→55), citizenship on 109, all on detained arrests | arrest-file diff | CONFIRMED | `gender differs on: 292; citizenship differs on: 109; arrest-file Unknown: 215; joined Unknown: 55; gender-diff rows detained: 292 of 292; citizenship-diff rows detained: 109 of 109` |
| C5 | docstring | Georgia = `apprehension_state_filled_in == 'GEORGIA'` | R1 + code | CONFIRMED | 27,567 rows; code: the only state filter |
| C6 | docstring | Atlanta AOR covers GA+NC+SC, not used as filter; no-state arrests named | national scan + code | CONFIRMED | code: AOR read only in `no_state_plan`; figures in `limitations` |
| C7 | docstring | `duplicate_drop_row` uniformly false on all 886,369 rows | national scan | CONFIRMED | `dup_true: 0` (NULL count also 0; transform raises otherwise) |
| C8 | docstring | No dedup on `unique_identifier` (never read) | code audit | CONFIRMED | absent from `BRONZE_COLUMNS` projection |
| C9 | docstring | `apprehension_date`: no NULLs; GA range 2022-10-02→2026-08-05; coverage filter drops nothing | R1 | CONFIRMED | `date nulls: 0 range: 2022-10-02 -> 2026-08-05`; manifest `total_filtered: 0` |
| C10 | docstring | `has_detention_stay=false` rows kept (3,973 of 27,567, 14.4%); no NULL flags | R1 | CONFIRMED | `detained flag nulls: 0 false: 3973 true: 23594` |
| C11 | docstring | §4b: no value masks | code audit + R3 | CONFIRMED | no mask calls in `main()`; only clean columns promoted; 0-cell cube diff |
| C12 | docstring | State-only: no suppression; zeros real; rate NULL only where num_arrests=0 | P3 + C30 probe | CONFIRMED | rate NULL pattern exact: `(rate IS NULL) == (num_arrests == 0)` on all 78,000 rows |
| C13 | docstring | gender `Unknown` → `all` only; male+female ≤ all | R5 | CONFIRMED | gold gap == bronze Unknown counts per year exactly |
| C14 | manifest | 1 file, 886,369 rows, era `ddp_release_2026-08-06` | P5 + scan | CONFIRMED | filename matches `BRONZE_FILE_RE`; row count matches |
| C15 | manifest | `total_bronze` 27,567; `total_gold` 78,000; filtered 0; by-year bronze/gold | R1 | CONFIRMED | both sides quoted in P5/R1; all equal |
| C16 | manifest | All four categorical maps complete (`unmapped_count` 0) | P2b + R2 | CONFIRMED | `seen-not-mapped=NONE` ×4; independent maps reproduce gold |
| C17 | manifest | `metric_stats` for both counts (maxima = year totals, 0% NULL) | recompute from gold | CONFIRMED | all 10 year-blocks `match=True` |
| C18 | manifest | `metric_stats` rate null_pcts (0.7493…0.5803), range [0,1] | recompute from gold | CONFIRMED | all 5 year-blocks `match=True`; NULLs = zero-arrest cells |
| C19 | manifest | notes: national_detained 702,661; no_state 40,845; Atlanta 2,018 / 1,101 | national scan | CONFIRMED | `(886369, 702661, 0, 0, 40845, …)`; `(2018, 1101)` |
| C20 | contract | Coverage 2022-10-01→2026-08-06; 2022 = Oct–Dec; 2026 through Aug 6 | P5 + scan | CONFIRMED | slot months {10,11,12,all} / {01..08,all}; national date bounds exact |
| C21 | contract | Arrest file: 28,220 GA rows; flag drops 653 → 27,567; 942 back-filled | arrest-file scan | CONFIRMED | `pre-flag: 28220; dropped: 653 -> remaining: 27567; back-filled: 942` |
| C22 | contract | 40,845 no-state nationally (2,018 Atlanta AOR); Atlanta no-state detention rate ≈55% → GA figures a floor | national scan | CONFIRMED | `no_state: 40845`; `(2018, 1101) rate= 0.5456` → "55%" |
| C23 | contract | 23,594 of 27,567 (85.6%) matched to a stay | R1 | CONFIRMED | `true: 23594`; 23594/27567 = 85.59% |
| C24 | contract | 52 (year, month) slots × 1,500 rows | P5 | CONFIRMED | `distinct slot sizes: [1500] slots: 52` |
| C25 | contract | month `all` = calendar-year total; months sum exactly | R3/R5 | CONFIRMED | subsumed by 0-cell cube diff |
| C26 | contract | 55 Unknown-gender arrests count toward `all` only | R5 | CONFIRMED | `total: 55`; per-year gaps match bronze |
| C27 | contract | 22 named countries ≈97% of GA arrests; other/unknown buckets | recompute | CONFIRMED | `named: 26765 (97.0907%); unknown: 5; other: 797` → "about 97%" |
| C28 | contract | `county_fips` NULL on every row | P3 | CONFIRMED | `non-null rows: 0` |
| C29 | contract | `num_arrests_detained` ≤ `num_arrests` every cell | R3 | CONFIRMED | both counts from same rows; 0-cell diff; rate max = 1.0 reachable only at detained==arrests |
| C30 | contract | rate = detained/arrests (1e-6); NULL exactly when arrests=0 | recompute | CONFIRMED | `rate recompute mismatches: 0; rate NULL pattern mismatches: 0` |
| C31 | contract | Exact partitions (criminality/method/citizenship/months, both counts) | R3/R5 | CONFIRMED | subsumed by 0-cell cube diff |
| C32 | contract | v1.1.0 deltas: gender cells ≤101 (2025 male), citizenship ≤8, ≤32 with gender | arrest-file diff | CONFIRMED | `gender annual cells: max |delta| = 101 (2025 Male +101); citizenship annual: max |delta| = 8; citizenship x gender: max |delta| = 32` |
| C33 | contract | year_range 2022-2026; available_years [2022..2026]; no gaps | P5 | CONFIRMED | gold years {2022,2023,2024,2025,2026} |
| C34 | contract | key_metric = num_arrests; units count/count/proportion | contract + code | CONFIRMED | exactly one `key_metric: True` (num_arrests); schema pointer `num_arrests`; count key metric → no `metric_component` flags (correct per §4c) |
| C35 | contract | demographic = ICE's determination; enum {all, female, male} | P2a | CONFIRMED | gold distinct == enum == 3 |
| C36 | structure doc | Joined bronze GA per-year: 623/2,413/2,586/11,163/10,782 | R1 | CONFIRMED | exact; national per-year (48,248/151,884/109,936/316,304/259,997) also matches doc |
| C37 | structure doc | gender/citizenship populated on both sides; 0 NULLs among GA arrests | R2 | CONFIRMED | `nulls: 0` for all four promoted categoricals (and detained flag) |
| C38 | contract | no-state gap "proportionally largest before 2025" | national scan | CONFIRMED | shares: 2022 12.72%, 2023 11.31%, 2024 8.00% vs 2025 2.22%, 2026 0.66% |

## Code Findings

`transform.py` was opened only after all probes above were final. Every probe
outcome was already explained by data; the code audit covered the
silent-failure constructs:

- **`fill_null(False)` on `duplicate_drop_row` / `has_detention_stay`**
  (`read_georgia_arrests`): the default could hide NULLs, but both are
  guarded — the dedup guard raises on `flagged>0 OR flag_null>0`, and
  `prepare_arrests` raises on any NULL detained flag. Bronze verdict: 0 true,
  0 NULL, 0 flag NULLs → verified-safe.
- **`replace_strict` with no default** on gender/criminality/method: raises on
  any unmapped label — no silent NULL path. Gender's `Unknown → None` is the
  deliberate `all`-only rule, verified quantitatively (C13/C26).
- **`citizenship_key_expr` `default=None` → `other`**: a mis-spelled country
  would silently bucket to `other` by design; the effective per-value map is
  recorded on the manifest (125/125 seen values mapped), and my independent
  map reproduced every gold cell → verified-safe.
- **NULL cube-column handling in `cube_aggregate`** (rows NULL on a kept dim
  count toward `all` only): dangerous if criminality/method/citizenship ever
  carried NULLs — but all four raw columns are 0-NULL among Georgia rows
  (probe C37), and a slip would fail the exact-partition quality SQL
  (`parts <> total`) → doubly guarded.
- **`filter_to_coverage`** uses inclusive-both `is_between` against
  (2022-10-01, 2026-08-06); drops nothing on this bronze (min 2022-10-02, max
  2026-08-05 in Georgia) → claim C9 holds; the guard is correct for future
  releases.
- **`fill_grid` anti-join guard**: raises if an aggregated cell falls outside
  the declared grid — a vocabulary slip cannot vanish silently. Good
  construct; not triggered (cube ⊂ grid by the 0-cell diff).
- **Join `how=` audit**: the only joins are the grid left-join (guarded),
  `assert_no_natural_key_collisions` + `deduplicate_by_levels` (formalities
  behind the grid guarantee; P1 confirms uniqueness independently), and
  `null_aggregate_geography` (state → NULL `county_fips`; P3 confirms).
- **Self-referential check**: `_grid_completeness_check()` enumerates slots
  from the same `state_time_frame(ICE_COVERAGE)` that builds the grid, so it
  cannot catch a wrong coverage constant — but the window was verified
  independently against bronze dates and the release's `_provenance.md`
  (C20), so this is noted, not flagged.
- **`_validation.json` warnings**: none (20 pass / 0 fail / 0 warning). The
  rate's per-year NULL share (up to 74.9% in 2022) is the zero-arrest-cell
  pattern, not data loss — code comment says this, and the co-null probe
  proves it.

## Notes

- **schema_hash**: `3f5e953567dc78a8babbdd795facc1a2fd921c697cba4f9def64d31b449c294b`;
  validation 20/20 pass at 2026-09-23T02:46:57Z; transform fresh (mtime ≤
  manifest `generated_at` ≤ validation timestamp); 0 `read_loss` events.
- **Probe self-correction (honesty note)**: the first shadow-cube build
  wrongly excluded Unknown-gender arrests from the demographic `all`
  marginal, producing 511 apparent mismatches (2023–2026 only, all
  `demographic='all'` cells — the signature of the probe bug). After fixing
  the probe to include them in the `all` rollup, the diff is 0 of 78,000. The
  corrected cube's 24,897 non-zero cells equal the manifest's summed rate
  non-null counts (1,504+4,735+4,987+8,005+5,666 = 24,897) — an independent
  cross-check that the fix is right.
- **Source-of-truth caveat**: gold is built solely from the sibling bronze
  dir `ice_arrests_with_detention_stays/` (the retired topic's file); the
  `ice_arrests/` bronze file is no longer read but was used here to verify
  the 1.0.0↔1.1.0 reconciliation claims (C3/C4/C21/C32) — all reproduced.
- **Coverage of this review**: wholesale (not sampled) — every gold cell,
  every bronze row, every categorical value, and the full arrest-file join
  were recomputed. Nothing was left to spot-checking.
