# Data Review: median_income_by_nativity

**Date**: 2026-09-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are correct. An independent re-derivation of all 78,400 gold rows from the 20 B06011 `acs5_*.json` bronze files matched every median and every margin, with 0 mismatches and 0 missing or extra rows. The bronze also matches the live Census API on the 8,900 cells re-fetched (5,470 geographies across 6 pulls, including all 159 counties for 2024 and all 182 SDUs for 2021).

There are three required fixes, all in served prose or authored checks. None changes a value:

- **Fix 1 (MEDIUM).** The MOE description says tract margins "can exceed the median itself". That is false. None of the 59,109 published medians has a margin above it; the maximum MOE/median ratio is 0.99989. The Census's own `-666666666` annotation blanks any 5-year median whose margin is larger than the median. So the served NULL meaning, "too few sample cases", is also incomplete.
- **Fix 2 (LOW).** Author a check that enforces that margin-never-above-median rule at rest.
- **Fix 3 (LOW).** The catalog summary says "earns" and "abroad to American parents". B06011 measures income from all sources, and the native_born_abroad group includes people born in Puerto Rico.

v1 parity: N/A (census domain, no v1 baseline).

## Manifest Verification

Preconditions:

- Artifacts are FRESH:
  - transform mtime 2026-09-26T03:12:47Z
  - manifest generated 03:13:56Z
  - validation 03:13:58Z
- `_validation.json` passed: 26 pass / 0 fail / 0 warning.
- No `read_loss` section (0 events).
- Bronze freshness gate: `uv run python scripts/check_bronze_freshness.py census acs median_household_income_by_nativity` returned `PASS: all 30 bronze file checksums match; no unanalyzed files`.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| place_of_birth | 5 | 5 (B06011_001–005) | 0 | PASS |

Full map review (the categorical is the B06011 cell id). Labels were checked against the live `groups/B06011.json` for vintages 2020, 2022 and 2024, which are identical apart from the dollar year in the concept:

| Bronze cell | Census label (2024) | Gold value | Correct? |
|---|---|---|---|
| B06011_001 | `Estimate!!Median income in the past 12 months --!!Total:` | `all` | YES |
| B06011_002 | `…Total:!!Born in state of residence` | `born_in_state` | YES (state of residence = Georgia) |
| B06011_003 | `…Total:!!Born in other state of the United States` | `born_other_state` | YES |
| B06011_004 | `…Total:!!Native; born outside the United States` | `native_born_abroad` | YES |
| B06011_005 | `…Total:!!Foreign born` | `foreign_born` | YES |

Other categorical checks:

- **Universe.** Live `groups.json` gives "Population 15 years and over in the United States with income" (2024) and `POP_15_OVER_INCOME_US` (2020). This matches the contract's "persons 15 years and over with income".
- **2c.** `gold_values_produced` equals the contract `enum` (the 5 shared `_nativity.PLACE_OF_BIRTH_VALUES`).
- **2d.** `unmapped_count` is 0.
- **2e (Asian/PI).** N/A. The script printed `SKIP: no demographic column` and the grep printed `NO_NHPI_LABEL_IN_BRONZE`. The topic has no race axis.
- **2f (mutual exclusivity).** PASS, single convention. `place_of_birth` is a true partition of persons (medians, never summed), with no rollup-plus-split pair.

Row-count reconciliation (from the manifest, and confirmed by re-derivation):

| Year | Bronze geos (1+159+182+2,796) | SDUs dropped (00003 Fort Stewart, 99999 Remainder of GA) | Served geos | ×5 cells | Gold rows |
|---|---|---|---|---|---|
| 2020 | 3,138 | 2 | 3,136 | 5 | 15,680 |
| 2021 | 3,138 | 2 | 3,136 | 5 | 15,680 |
| 2022 | 3,138 | 2 | 3,136 | 5 | 15,680 |
| 2023 | 3,138 | 2 | 3,136 | 5 | 15,680 |
| 2024 | 3,138 | 2 | 3,136 | 5 | 15,680 |

- The expansion factor is a constant 4.9968 (15,680 / 3,138). Totals are 15,690 bronze and 78,400 gold.
- The parquet row sum is 78,400, which equals `total_gold`.
- All five vintages 2020–2024 are present at all four levels.
- The dropped SDUs carry no sentinels. For example, Fort Stewart 2024 has `B06011_001E` "31982", and Remainder of GA 2024 has "32260". So the mask counts recorded before the drop equal the served counts.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename vintage (`acs5_{v}_…`) | year | MAPPED (pinned loop over `_acs.VINTAGES`; 20/20 files' year = filename vintage) |
| state + county | county_fips | MAPPED (county level only) |
| state + `school district (unified)` → dim `district_census_id` (standard only) | district_code | MAPPED (180 of 182; 00003/99999 dropped + recorded) |
| state + county + tract | tract_geoid | MAPPED (tract level only) |
| cell id 001–005 | place_of_birth | MAPPED |
| B06011_00xE | median_income | MAPPED (Int64 whole dollars, sentinels → NULL) |
| B06011_00xM | median_income_moe | MAPPED (Int64, sentinels → NULL) |
| NAME | — | CORRECTLY EXCLUDED (dimension attribute) |
| state (alone) | — | CORRECTLY EXCLUDED (constant "13") |

- No gold column is fabricated. The structure doc's "B06011 — ETL Considerations" points 1–7 are all honored.
- **Contract prose fidelity.** One real contradiction, in the MOE `description` and NULL semantics (Fix 1). The other claims hold:
  - year range and dollar year
  - universe
  - censoring codes 2499/250001
  - the -333333333 open-interval meaning (not a controlled estimate)
  - the NULL-rate figures in `limitations`. Verified from gold: native_born_abroad NULL in 81.8% of tract rows (11,429/13,980), 36.6% of county rows (291/795) and 38.6% of district rows (347/900). foreign_born NULL in 36.7% of tract rows (5,135/13,980), 10.9% of county rows and 13.2% of district rows. The "all" median is NULL only at 95 tract cells.
  - the SDU drop wording.

## Value-Level Spot Checks

Beyond these traces, a full-coverage re-derivation (bronze JSON → sentinel NULLing → SDU map via the districts dim → unpivot) joined to gold on the natural key gave:

```
expected rows 78400 dropped SDUs ['00003', '99999']
anti exp->gold: 0
anti gold->exp: 0
median mismatches: 0  moe mismatches: 0
```

Live Census API vs bronze gave 0 diffs on every pull:

- state 2020 and 2024 (10 cells each)
- counties 2024 (1,590 cells)
- districts 2021 (1,820 cells)
- Fulton tracts 2022 (3,270 cells)
- Gwinnett tracts 2023 (2,200 cells)

The four traced extreme and sentinel geographies below were also re-fetched live and matched.

Extreme rows first:

| Trace | Bronze (file: row) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global MOE max | `acs5_2023_tracts_b1.json`: `["Census Tract 9203.05; Bryan County; Georgia", …, "225569", "221867", …, "029", "920305"]` (004E/004M) | 225,569 / 221,867 | 2023, 13029920305, native_born_abroad: 225569 / 221867 | MATCH (live API identical) |
| Global MOE min | `acs5_2024_tracts_b1.json`: `["Census Tract 303.53; Cobb County; Georgia", "70559", "13392", "-666666666", "-222222222", "70680", "12151", "103750", "50", …]` | 004: 103,750 / 50; 002: NULL/NULL | 2024, 13067030353, native_born_abroad: 103750 / 50 | MATCH (live API identical; a source oddity, see Notes) |
| Max non-jam median | `acs5_2021_tracts_b1.json`: `["Census Tract 12.06, Fulton County, Georgia", …, "248292", "101291", …]` | 248,292 / 101,291 | 2021, 13121001206, native_born_abroad: 248292 / 101291 | MATCH |
| Min non-jam median, with a 2499 jam beside it | `acs5_2021_tracts_b1.json`: `["Census Tract 19.01, Fulton County, Georgia", "2579", "1735", "2499", "-333333333", "2660", "2579", "-666666666", "-222222222", "-666666666", "-222222222", …]` | all 2579/1735; born_in_state 2499/NULL; born_other_state 2660/2579; nba NULL/NULL; fb NULL/NULL | identical (full-join match) | MATCH |
| Top-code 250001, county | `acs5_2024_counties_b1.json`: `["Montgomery County, Georgia", "27135", "3125", "26360", "3624", "29063", "6925", "250001", "-333333333", "16563", "15095", "13", "209"]` | nba 250001 / NULL | 2024, 13209, native_born_abroad: 250001 / null | MATCH |
| Top-code 250001, district | `acs5_2024_districts_b1.json`: `["Montgomery County School District, Georgia", …, "250001", "-333333333", "16641", "15124", "13", "03750"]` (SDU 03750 → dim `703`) | 250001 / NULL | 2024, district 703, native_born_abroad: 250001 / null | MATCH |
| Bottom-code 2499, county | `acs5_2020_counties_b1.json`: `["Schley County, Georgia", …, "92989", "48684", "2499", "-333333333", "13", "249"]` | fb 2499 / NULL; nba 92,989 / 48,684 | 2020, 13249, foreign_born: 2499 / null | MATCH (live API identical) |

Ordinary traces (single era; one entity per level across vintages):

| Trace | Bronze | Gold | Verdict |
|---|---|---|---|
| State 2020 | `["Georgia", "30916", "117", "26329", "157", "37304", "284", "35254", "1032", "30720", "260", "13"]` | all 30916/117; born_in_state 26329/157; born_other_state 37304/284; nba 35254/1032; fb 30720/260 | MATCH |
| State 2024 | `["Georgia", "39297", "224", "33679", "271", "46496", "324", "44862", "1166", "40319", "463", "13"]` | all 39297/224 … fb 40319/463 | MATCH (also matches the structure doc's state table) |
| District 2022 | `["Gwinnett County School District, Georgia", "39488", "658", "34465", "1188", "47150", "1112", "41663", "6005", "35098", "660", "13", "02550"]` | district 667: all 39488/658; born_in_state 34465/1188; born_other_state 47150/1112; nba 41663/6005; fb 35098/660 | MATCH (SDU 02550 → 667 Gwinnett County, standard) |

- **4c Sentinel year-attribution.** N/A. The only year-bearing literals in transform.py are prose, the contract example 2024 and the source URL. `year` comes from the pinned vintage loop, and all 20 `files_processed` entries have year = filename vintage.
- **4d Aggregate feasibility.** Aggregates come from bronze (the Census publishes each level), so the median-bracketing variant of the screen applies:
  - State vs counties: the state median lies within [min, max] of the non-NULL county medians for all 25 year × place groups.
  - County vs tracts: the county median lies within [min, max] of its tracts' medians wherever every tract is computable. That gave 1,901 tests (all 738, born_in_state 669, born_other_state 454, foreign_born 37, nba 3) with **0 violations**.
- **4e Dedup tie-break.** N/A. There is one era and no overlapping years; `assert_no_natural_key_collisions` runs before a no-op dedup.
- **4f Suppression semantics.** PASS; every marker type was traced:
  - `-666666666/-222222222` (Atkinson 2024 `B06011_004E/M`) → gold NULL / NULL.
  - `-333333333` beside `250001` (Montgomery 2024) → 250001 / NULL.
  - `-333333333` beside `2499` (Schley 2020 fb) → 2499 / NULL.
  - Pairing over all 78,400 served cells, both directions:
    ```
    E=-666 & M!=-222: 0
    M=-222 & E!=-666: 0
    M=-333 & E not jam: 0
    E jam & M != -333: 0
    other negative E: 0
    other negative M: 0
    E zero: 0  M zero: 0
    ```
  - Sentinel totals over all 20 files equal the manifest `masked_values` totals exactly: 001E 95, 002E 784, 003E 741, 004E 12,067, 005E 5,341; 001M 101, 002M 795, 003M 750, 004M 12,226, 005M 5,419. These also match the structure doc's sentinel table.

## Validation Cross-Read

- `_validation.json`: passed, 26 pass / 0 fail / 0 warning. `contract_parquet_schema` (20 files), `contract_quality_sql` (all 11 pass), `grain_uniqueness`, `foreign_keys` (district 180, county 159, tract 2,796 keys resolve), and `null_rate_spikes` all pass.
- `schema_hash`: `b78cf0f41e43405ce164b68b53b2d841b18550538550b05c4c123ec56f1827a2`.
- **§4b masking audit.**
  - `_acs.null_sentinels`: 98 manifest entries whose totals equal the bronze sentinel census (above), with the two NULL meanings documented in each metric's `null_meaning`.
  - `_null_impossible_values` (median outside [2499, 250001], negative MOE): 0 hits, so no manifest entry. It is documented in the `median_income` description ("would be NULLed and recorded as a mask (none in 2020-2024)"), and range guards keep it enforceable: `median_income_within_censoring_window` and `median_income_moe_non_negative`.
  - PASS.
- **Quality checks: correct and non-vacuous.** A mutation test against gold:
  - Swapping `all` ↔ `born_in_state` fails `all_median_within_place_of_birth_medians` (1,309).
  - Swapping `all` ↔ `foreign_born` fails bracketing (1,262) and `total_median_present_above_tract` (206).
  - A full E/M swap fails the censoring window (5,033), co-null (263) and bracketing (1,383).
  - `moe_null_iff_jam_value` has a live population: 263 jam rows (6 county, 6 district, 251 tract).
  - Bracketing is tested on 2,739 fully computable groups; I recounted it independently.
  - The math behind bracketing holds: the union's CDF is a weighted mean of the group CDFs, so its median lies between the group medians.
- **§15b coverage.** The authored set covers the real invariants: censoring window, co-null, jam-iff-NULL-MOE, bracketing, shape, completeness, and FK exclusivity. One source-rule invariant is missing: margin ≤ median (Fix 2). It holds on 59,109 of 59,109 published margins, and it is the at-rest guard for the corrected Fix 1 prose.
- **`suppressed_to_null=True`**: PASS, correct choice. A NULL median here is the Census withholding a median. The `-666666666` annotation covers both too few sample observations and "for a 5-year median estimate, the margin of error associated with a median was larger than the median itself" (Census, *Notes on ACS Estimate and Annotation Values*). That is reliability suppression by the source, so "suppressed cells are NULL (not zero)" (REST NULL-handling note, MCP `null_semantics`) is accurate, and it matches the B19013 precedent (`median_household_income`: `suppressed_to_null: true`). The sibling S0501 topic's `false` is not a precedent: it drops its unpublished rows instead of serving them as NULL. The column `null_meaning` ("no value is suppressed by the platform") is consistent with source-side suppression.
- **v1 parity.** N/A, no v1 baseline (census domain, created after the v1 baseline).
- **§2a family verdict.** PASS, single topic. There is one statistic (the median of a person's own income over persons 15+ with income) with its MOE as a same-event variant.
  - The S0501 sibling `median_household_income_by_nativity` measures a different event: universe households, not persons; the quantity is pooled household income; its axis is householder citizenship (`citizenship_status`, with naturalized/noncitizen), not `place_of_birth`; it covers state and county only. Choosing a headline between the two would be arbitrary, so keeping them as separate topics is right.
  - No other contract serves B06011 (only this contract mentions it).

## Cross-Era Consistency

- Single era (`acs5`, 20 files). Cell ids and labels are identical 2020–2024, and schema drift hard-fails via `require_columns`.
- State series ratios between adjacent vintages range 1.033–1.108, with no >10× jumps and no reverting 1.5–2× shift:

| Year | all | born_in_state | born_other_state | foreign_born | native_born_abroad |
|---|---|---|---|---|---|
| 2020 | 30,916 | 26,329 | 37,304 | 30,720 | 35,254 |
| 2021 | 32,657 (1.056) | 27,892 (1.059) | 39,558 (1.060) | 33,047 (1.076) | 37,567 (1.066) |
| 2022 | 35,753 (1.095) | 30,541 (1.095) | 42,984 (1.087) | 36,608 (1.108) | 41,278 (1.099) |
| 2023 | 37,610 (1.052) | 32,255 (1.056) | 45,015 (1.047) | 38,561 (1.053) | 42,881 (1.039) |
| 2024 | 39,297 (1.045) | 33,679 (1.044) | 46,496 (1.033) | 40,319 (1.046) | 44,862 (1.046) |

- The county mean rises smoothly: 27,797 → 29,171 → 31,881 → 33,879 → 35,891.
- Cross-year NULL sweep (3c): no column is ~100% NULL in any year. `median_income` NULL rates are 24.8/25.2/24.4/23.7/23.4%, and `median_income_moe` 25.1/25.5/24.7/24.1/23.6% (MOE runs higher by exactly the jam rows).
- Per-level NULL rates are stable year to year. For example, tract nba runs 83.5 → 80.1%, and county fb 7.5 → 12.6%, a plausible sample-driven drift.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only `NAME` and the consumed geography components are dropped; `require_columns` pins the 10 value columns |
| Era routing | PASS | Single era; the inventory check hard-fails on unexpected or missing files and skips exactly the 10 sibling `acs5subject_*` files by pinned name |
| Filter logic | PASS | The only filter is the SDU drop (00003, 99999), logged and recorded (`filtered_explicit` 2/yr), with a hard-fail cap of 5 |
| Normalization map completeness | PASS | 5 pinned cells ↔ 5 shared enum values, asserted at import |
| `strict=False` casts | PASS | Pre-guard refuses JSON nulls; post-guard hard-fails on any parse loss |
| Dedup keys + tie-break | PASS | Collision assertion precedes a documented no-op dedup |
| Year extraction | PASS | Pinned vintage loop; 20/20 files map to their filename vintage |
| §4b masks (Step 5b) | PASS | Sentinel masks recorded with counts equal to bronze; the impossible-value helper had 0 hits and is documented and range-guarded |
| Served prose: MOE vs median | MEDIUM | See Fix 1 |

## Required Fixes

### Fix 1: MOE description and NULL meaning contradict the Census `-666666666` rule
- **Severity**: MEDIUM
- **Issue**: The contract's `median_income_moe` description says "Tract-level margins on the small groups can exceed the median itself." The gold data and the source definition both refute this. The Census `-666666666` annotation reads: "The estimate could not be computed because there were an insufficient number of sample observations. … For a 5-year median estimate, the margin of error associated with a median was larger than the median itself." So a median whose margin would exceed it is never published: it is served as a NULL median. As a result, the served NULL explanation is incomplete in four places:
  - `median_income` `null_meaning` ("too few sample observations")
  - `limitations` ("A NULL median means the Census had too few sample cases to compute one")
  - the `moe_null_when_median_null` check description ("-666666666, too few sample observations")
  - the `median_income_moe` `null_meaning` ("could not be computed")

  Data Talk and MCP ground on these texts, so they would tell a user that tract margins can exceed the median and understate why medians are missing.
- **Evidence**: Executed over gold: `moe > median: (0,)  published non-jam medians: (59109,)`. The MOE/median quantiles [p50, p90, p99, max] are `[0.260, 0.649, 0.949, 0.99989]`, so the ratio stops just below 1, as the blanking rule predicts. Annotation text comes from census.gov, "Notes on ACS Estimate and Annotation Values". The bronze doc's sentinel row ("`-666666666` — estimate could not be computed because there were an insufficient number of sample observations") carries the same omission.
- **Location**: `_contract_columns()` (`median_income` `null_meaning`, `median_income_moe` `description` + `null_meaning`), `LIMITATIONS`, `QUALITY_CHECKS["moe_null_when_median_null"].description` in `src/etl/census/acs/median_income_by_nativity/transform.py`; optionally the module docstring and the sibling `bronze-data-structure.md` sentinel row.
- **Suggested fix**: Delete the "can exceed the median itself" sentence from the MOE description. Instead say that no published margin exceeds its median, because the Census blanks such medians. Reword the NULL meaning to cover both causes, for example: "Median not published by the Census (annotation -666666666): too few sample observations in the group, or, for these 5-year medians, a margin of error larger than the median itself (an unreliable estimate); the margin is NULL too." Keep the `limitations` sentence short so the 500-character Data Talk prefix still carries the universe and never-sum caveats. Then re-run the transform to re-emit the contract.

### Fix 2: Author the margin-not-above-median invariant
- **Severity**: LOW
- **Issue**: The Census never publishes a 5-year median whose MOE exceeds it (Fix 1). This is an exact, source-guaranteed invariant at rest, and it is the check that would enforce the corrected Fix 1 prose, but no authored check covers it. The existing checks already catch a whole-table E/M swap, so this is extra protection, not a gap currently letting bad data through (hence LOW).
- **Evidence**: `SELECT COUNT(*) FROM g WHERE median_income_moe > median_income` returns 0 over 59,109 published margins. Under a single-cell E/M swap mutation (`native_born_abroad` only) it returns 3,454, where the existing censoring-window check catches 425.
- **Location**: `QUALITY_CHECKS` in `transform.py`
- **Suggested fix**: Add `{"name": "moe_not_above_median", "dimension": "accuracy", "query": "SELECT COUNT(*) FROM {object} WHERE median_income_moe IS NOT NULL AND median_income IS NOT NULL AND median_income_moe > median_income", "mustBe": 0}`, with a description citing the Census `-666666666` rule for 5-year medians.

### Fix 3: Catalog summary says "earns" and describes native_born_abroad as only "abroad to American parents"
- **Severity**: LOW
- **Issue**: The served `summary` reads: "What a typical Georgia resident with income earns, by whether they were born in Georgia, another state, abroad to American parents, or in another country". This has two problems:
  - B06011 is median **income** from all sources (wages, self-employment, Social Security, retirement, public assistance, interest, and so on), not earnings. The Census publishes earnings separately, so "earns" invites a grounded-but-wrong "foreign-born Georgians earn $40,319".
  - Cell 004 is "Native; born outside the United States", which also covers people born in Puerto Rico or a U.S. Island Area. The contract's own `limitations` and enum prose say so; the summary drops it.
- **Evidence**: Contract `customProperties.summary` (quoted above) vs the Census label `B06011_004E` "Native; born outside the United States" and `limitations`: "native_born_abroad (Puerto Rico, a U.S. Island Area, or abroad to a U.S.-citizen parent)".
- **Location**: `write_data_dictionary(summary=...)` in `main()`
- **Suggested fix**: For example: "The median personal income (from all sources) of Georgia residents with income, by whether they were born in Georgia, another state, outside the U.S. as a U.S. citizen (Puerto Rico, a U.S. Island Area, or to American parents), or in another country - ACS 5-year medians down to the census tract."

## Notes

- **schema_hash**: `b78cf0f41e43405ce164b68b53b2d841b18550538550b05c4c123ec56f1827a2`. Validation: 26 pass / 0 fail / 0 warning. 11 contract quality checks, all passing and all non-vacuous (mutation-tested).
- **Not a data defect: no `topic-status.yaml` entry.** `census/acs/median_income_by_nativity` has none because `sync_topic_status.py` cannot discover a topic without its own bronze dir; it needs a hand-added entry (orchestrator). The sibling `census/acs/median_household_income_by_nativity` is approved (2026-09-24).
- **Shared bronze.** Reading only the 20 `acs5_*` files is correct: `check_bronze_inventory` pins both families by name, and `notes.shared_bronze.skipped_sibling_files` is 10.
- **Stale sibling provenance (non-blocking).** The sibling's `_provenance.md` (downloader-generated, 2026-09-23) still says "The B06011 files are collected, not transformed (Shane, 2026-09-23)." That is superseded by this topic. The fix is to update the provenance text in `median_household_income_by_nativity/download.py` and regenerate it; this is a doc-only change, and `_provenance.md` is excluded from checksums.
- **Structure-doc slip (non-blocking).** The sibling's `bronze-data-structure.md` sentinel table says "Montgomery County `004` in 2021–2024" for `-333333333`. Bronze has Montgomery `004` = `-666666666`/`-222222222` in 2020–2023 and `250001`/`-333333333` only in 2024. Gold is correct either way.
- **Source oddity (as published, not a transform issue).** Cobb tract 303.53 (2024) serves native_born_abroad 103,750 ±50, a tiny margin for a small-group tract median. The live API returns the identical cell, so gold correctly preserves it.
- **Manifest wording (internal only).** The `masked_values` reason string is the shared generic "ACS annotation sentinel (suppressed/inapplicable/controlled)". For this table, the masked codes mean "not computable/unreliable" (-666/-222) and "open-ended interval" (-333). The counts are correct and the served `null_meaning` is what consumers see.
