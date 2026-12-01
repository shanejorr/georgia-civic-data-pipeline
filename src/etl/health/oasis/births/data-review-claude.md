# Data Review: births

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The data is right, and the 2026-10-29 decisions landed as stated. Nothing else moved.

- **Nothing else moved.** A pre-decision rebuild (the transform's own reading, with decision 5b's 10-59 mask made a no-op and no race mask) is byte-identical to the pre-decision baseline on all 52 files.
- **Decision 5b, re-derived from the raw population module with my own decoder**, gives exactly the 195 cells per rate that changed. All went from 0 to NULL; births were kept (0).
- **Decision 3, by an independent integer-exact rule**, reproduces 97 place-years: 2000-2012, 19 counties, never Georgia, with 679 / 480 / 480 cells. It gives 0 cell differences against gold.

Precondition 2 is nominally STALE: `transform.py` (mtime 03:30:07Z) is newer than the manifest (03:23:12Z). I did not halt, because I re-ran the committed transform in full into a scratch shadow, and its output is byte-identical to what is served:
- gold: 52/52 parquet files;
- manifest: identical bar `generated_at`;
- contract: 0 diff lines.

So the edit after the build changed no output. Kimi stopped BLOCKED on this; Fix 1 clears it.

Three fixes:
- two MEDIUM:
  - served prose says counties and race groups add up, which the mask breaks for race groups in 2000-2012, and names "sex" rows that births does not have;
  - the contract no longer bounds where `num_births` may be NULL;
- one LOW: re-run the transform to refresh the artifacts.

v1 parity: N/A (health).

## Manifest Verification

Preconditions:
- Freshness: transform mtime 2026-10-30T03:30:07Z is newer than manifest `generated_at` 03:23:12.74Z: **STALE by mtime**. Validation 03:23:13.02Z is not older than the manifest. Proved cosmetic by the shadow re-run (Summary; Fix 1).
- `_validation.json` `passed: true`, every check pass.
- `read_loss`: 0 events.

| column | entries | bronze seen | unmapped | status |
|--------|--------:|------------:|---------:|--------|
| demographic | 9 | 9 | 0 | PASS |
| mother_age | 10 | 10 | 0 | PASS |

**demographic**: the same race × ethnicity reading as the other births-family topics.

| bronze | gold | correct? |
|---|---|---|
| All Races | all | yes: All × All, equal to the `none` request (Georgia 2000 132,286) |
| Hispanic | hispanic | yes: All Races × Hispanic, any race |
| White / Black or African-American / Asian | white / black / asian | yes: × Not Hispanic |
| American Indian or Alaska Native | native_american | yes |
| Native Hawaiian or Other Pacific Islander | pacific_islander | yes: separate from Asian |
| Multiracial | multiracial | yes |
| Race Unknown | race_unknown | yes: our residual, all minus the seven; recomputed in the raw traces |

**mother_age**: "All Mothers Reproductive" maps to `all`, and "10 - 14" … "45 - 55" map to `10_14` … `45_55`. All correct; 45_55 runs to 55 inclusive.

Contract enums equal `gold_values_produced`. 2e: **PASS (split convention)**. 2f: **PASS (single convention)**.

**Row counts.** Bronze 238,602 decoded, gold 74,880, filtered 163,722. Every year has 9,177 decoded rows and 2,880 gold rows (160 × 18), with the same expansion factor in all 26 years. The parquet holds 74,880 rows, equal to `total_gold`. Neither mask drops a row.

## Column Coverage

| bronze | gold | status |
|---|---|---|
| request `Times` | year | MAPPED (130 birth and 130 population requests: `Times` = folder year) |
| Geography | county_fips | MAPPED |
| Race × Ethnicity | demographic | MAPPED |
| Age (mother's) | mother_age | MAPPED |
| Births | num_births | MAPPED |
| Birth Rate | birth_rate_per_1k_females | MAPPED |
| General Fertility Rate | general_fertility_rate_per_1k | MAPPED (all-ages rows; NULL on mother's age rows, decision 3) |
| population age-sex, females 15-44 | num_females_15_44 | MAPPED (totals only) |
| other measures (families 2-6), payer, SES | — | CORRECTLY EXCLUDED (other topics / bronze only) |

**Contract prose fidelity.** The contradictions are Fix 2. Everything else re-derived holds:
- the 84 county-years over 25% unknown are all among the 97 masked ("The county-years among them … NULL here");
- the highest birth rate, 964.0 (multiracial, Chatham 13051, 2008), and the highest fertility rate, 960.0 (Hispanic, Macon 13193, 2008), are not masked: their places are 1.5% and 3.1% unknown;
- the Data Talk cut (491 characters) ends with the mask clause "NULL where over 20% of a place-year's births lack race (our mask)", which is accurate for this one-event mask.

## Value-Level Spot Checks

The traces use an independent raw decoder: `gzip` + `json` and my own label map, with no `_dtt`/`_rate_topic`/`_births` code (`data/_scratch/health/decisions/reviews/births.claude_rawcheck.py`). Births come from race-eth and mage (two copies; first read), females 15-44 from population age-sex.

**Extremes.**
- Max birth rate. Chatham 2008 multiracial: bronze births `1153`, Birth Rate `964.0468227424749`, GFR `-3`. Gold 1,153 / 964.046823 / NULL. MATCH (`-3` → NULL).
- Max GFR. Macon 2008 hispanic: bronze `72`, `666.6666666666666`, GFR `960`. Gold 72 / 666.666667 / 960.0. MATCH.
- Max count. Georgia 2000 all: `132286`, `47.11857077776666`, `69.4370593783807`, females 1,905,121. Gold equal. MATCH.

**Ordinary.**
- Fulton 2025, all 18 rows: all `10932` / 29.696838 / 42.537793 / 256,995; 15_17 `93` / 4.953659 / GFR dropped. MATCH.
- Georgia 2000 and Chatham 2008, all 18 rows each: MATCH. The GFR on mother's age rows is published in bronze (e.g. Chatham 15_17 `2.483212087297146`) and NULL in gold, per decision 3.

**Codes.**
- `-5`: Chatham 2008 native_american `4`, `-5` → NULL.
- `-2`: Macon 2008 pacific_islander `1`, `-2` → NULL.
- `-3`: as above. MATCH.

**Decision 3.** Tift 2011: race_unknown `414/578` = 71.6%. MASK. Bronze black `16` / `3.6036036036036037` / `5.308560053085601` and hispanic `101`; gold NULL in all three columns. The all row (578 / 43.777929 / 66.682049), race_unknown (414) and every mother's age row are kept. MATCH.

**Decision 5b.**
- From the raw population `age-race-eth` responses (rows `[Geography, Race, Age, Ethnicity]`, 3 measures), 201 group-years have residents (All Detailed Ages > 0) but 0 people in the eleven age rows 10-14 … 55-59: pacific_islander 162, native_american 24, asian 15.
- 6 of them have births; OASIS codes those rates itself (`-2`), and they are counted on the manifest note.
- The other 195 had rates of 0 with 0 births. Exactly those 195 cells per rate changed between the pre-decision rebuild and the post-5b frame: 0 unexpected, 0 missed, every one 0 → NULL, births unchanged.

4c: N/A (`Times` = folder year everywhere). 4d: counties add up to Georgia on every unmasked group (quality check passes); the masked race groups are Fix 2. 4e: N/A (each key built once).

## Validation Cross-Read

- `_validation.json`: passed. The schema, quality SQL, grain and FK checks pass (159 counties, 9 demographics).
- `schema_hash` `23d16b5045a3aab4f1776901496b30b44baf09a215d9598272982bdb19b40047`. It changed because `num_births` went from `required: true` to `false`. Version 1.0.0 (unapproved).

**§4b masking audit.**
- 5a: 592 per rate (unchanged).
- 5b: 195 per rate, one event per column and year, with a `null_meaning` on both rates ("195 rows").
- Race mask:
  - events `num_births` 679, both rates 480 each, years 2000-2012;
  - `null_meaning` on all three columns ("97 place-years");
  - enforced by `race_groups_masked_where_race_mostly_unknown`.
- All counts match my independent derivations.
- **The converse is not enforced: Fix 3.**

**§15b**: Fix 3.

**v1 parity**: N/A, no v1 baseline.

## Cross-Era Consistency

There are no overlap years. Georgia's year-on-year ratios are 0.95-1.05 for births, 0.94-1.03 for the birth rate, 0.95-1.04 for the GFR and 1.00-1.02 for females 15-44. The NULL sweep flags no column. The race mask sits entirely in 2000-2012, peaking at 14 place-years in 2008. 10 unmasked place-years sit in (18%, 20%], and none is at exactly 20%.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | three measures + females carried |
| era routing | PASS | pre-decision rebuild byte-identical to baseline |
| filter logic | PASS | reasons on the manifest |
| normalization maps | PASS | 0 unmapped |
| `strict=False` casts | PASS | counts proved whole first (`finish_year`) |
| dedup | N/A | each key built once |
| year extraction | PASS | 260/260 requests |
| pins before mask | PASS | `assert_pins` runs before `mask_race`; `race_break_facts` reads only all, race_unknown and Georgia rows, which the mask never touches |
| artifacts stale by mtime | LOW | Fix 1 |
| served prose on adding up / "sex" rows | MEDIUM | Fix 2 |
| NULL births unbounded | MEDIUM | Fix 3 |

## Required Fixes

### Fix 1: Gold artifacts are older than transform.py
- **Severity**: LOW
- **Issue**: `transform.py` was saved at 2026-10-30T03:30:07Z, after the run that wrote the manifest (03:23:12Z) and `_validation.json` (03:23:13Z). The data is unaffected: a full re-run of the committed transform into a scratch shadow reproduces the served gold (52/52 parquet byte-identical), the manifest (identical bar `generated_at`) and the contract (0 diff lines). But the freshness gates fail. Kimi's review stopped `BLOCKED` on it, and `/approve-topic` and the next data reviews will refuse it too.
- **Evidence**: `transform mtime 2026-10-30T03:30:07.566292+00:00 | manifest 2026-10-30T03:23:12.739877+00:00`. Probe: `[1] current transform -> shadow vs served gold: 52/52 parquet byte-identical`; `diff contracts/health/births.odcs.yaml <shadow>/contracts/births.odcs.yaml | wc -l` → 0.
- **Location**: the gold artifacts (`data/gold/health/births/`), not the code.
- **Suggested fix**: re-run `uv run python -m src.etl.health.oasis.births.transform`. It rewrites identical gold and refreshes the manifest and validation timestamps; any Fix 2/3 edit triggers the re-run anyway. Then re-run Kimi.

### Fix 2: Served prose says the race groups and counties add up, and names sex rows births does not have
- **Severity**: MEDIUM
- **Issue**: Since the race mask, a race group's rows are NULL in 97 county-years of 2000-2012. Several served texts are now wrong:
  - `limitations` says "Counties add up to Georgia." and "race_unknown is our calculation … so the race groups add up to all".
  - The `demographic` description says "The race groups add up to all".
  - USAGE says "Births add up across counties, across the race groups (with race_unknown) and across mother's ages".
  - The `counties_add_to_georgia` description says "County births add up to Georgia's row for every group and age", though its SQL now skips masked race groups.

  For race groups in those years, the counties do not sum to Georgia and the groups do not sum to all. A user who adds counties gets a silent undercount.

  Separately, the mask sentence (the shared `rt.UNKNOWN_RACE_SENTENCE`) says "The all, sex and race_unknown rows are kept". Births has no sex rows (the births page has no sex list), and the rows kept are the all, mother's age and race_unknown rows. `fetal_deaths` words its own sentence correctly.
- **Evidence**:
  - Gold, mother_age = all, Georgia against the sum of counties:
    - 2008 white: 57,568 against 55,283 (14 counties masked);
    - 2008 black: 44,690 against 44,171;
    - 2011 white: 57,219 against 56,196 (12 masked);
    - 2013 (no mask): black 42,705 = 42,705.
  - 82 of 182 race-group year-groups differ.
  - Contract line 44: "The all, sex and race_unknown rows are kept, so the unknown share stays visible."
- **Location**: in `src/etl/health/oasis/births/transform.py`:
  - `limitations_text()` ("Counties add up to Georgia."; the shared race sentence's "so the race groups add up to all" via `bh.RACE_SENTENCE`);
  - `race_mask_sentence()` (uses `rt.UNKNOWN_RACE_SENTENCE`);
  - `column_specs()` (the `demographic` description);
  - `USAGE`;
  - the `counties_add_to_georgia` description in `quality_checks()`;
  - docstring decision 2.
- **Suggested fix**:
  - Qualify each adding-up claim: race groups add up to all, and counties to Georgia, except in the place-years the race mask NULLs (2000-2012). All, race_unknown and mother's age rows always add up.
  - Tell USAGE readers that a race group's SUM across places skips masked county-years.
  - Give births its own mask sentence naming "the all, mother's age and race_unknown rows", or parameterise the kept rows in `rt.UNKNOWN_RACE_SENTENCE`.
  - Fix `bh.RACE_SENTENCE` in the family pass, since the sibling births topics share it.
  - This is the same gap as `infant_deaths` and `fetal_deaths` Fix 2.

### Fix 3: Nothing bounds where num_births may be NULL now that it is nullable
- **Severity**: MEDIUM
- **Issue**: Before the mask, `num_births` was `required: true`, so no NULL count could ship. The decision made it nullable, but no check replaced it.
  - The mask's own check (`race_groups_masked_where_race_mostly_unknown`) enforces one direction only: no race figure above 20% unknown.
  - The partition check skips any place-year with a NULL group (`k = n`), and the county check skips a race group with fewer than 159 county values.
  - So a regression that NULLed race-group births where race is well recorded (a wrong threshold, a join slip) would pass every check and silently drop published births.
  - `validate_output(required_non_null=[…, COUNT])` still lists the count, but it only logs (it warns "679 null values" every run).
- **Evidence**: this SQL returns 0 on current gold, so it is safe to add: `SELECT COUNT(*) FROM {object} f LEFT JOIN (SELECT year, county_fips, MAX(CASE WHEN demographic='all' THEN num_births END) t_all, MAX(CASE WHEN demographic='race_unknown' THEN num_births END) t_unk FROM {object} WHERE mother_age='all' GROUP BY year, county_fips) t ON f.year=t.year AND f.county_fips IS NOT DISTINCT FROM t.county_fips WHERE f.num_births IS NULL AND NOT (f.demographic IN (<seven groups>) AND f.mother_age='all' AND t.t_all > 0 AND t.t_unk * 5 > t.t_all)`.
- **Location**: `quality_checks()` and `main()` (`validate_output`'s `required_non_null`) in `src/etl/health/oasis/births/transform.py`.
- **Suggested fix**: author `num_births_null_only_where_race_masked` with the SQL above, and drop `COUNT` from `required_non_null`. The single-event shape makes the converse checkable here; in `fetal_deaths` it is not, because a masked place-year's births share cannot be read back from gold.

## Notes

- Probes (read-only for gold), under `data/_scratch/health/decisions/reviews/`:
  - `births.claude_probe_shadow.py` (current-transform shadow incl. contract; pre-decision rebuild vs baseline; log `births.claude_probe_shadow.log`);
  - `births.claude_masks.py` (independent 5b from raw population, integer-exact race mask, cell diffs);
  - `births.claude_rawcheck.py` (raw traces);
  - `births.claude_over.csv` (the 97 place-years);
  - `births.claude_shadow/` (the scratch shadow, deleted after the comparison).
  - The shadow wrote its contract under the scratch folder (patched `contract_path_for`); nothing outside it was written.
- 5b uses both sexes 10-59. A group with residents of those ages but no females 10-55 keeps OASIS's 0, which `limitations` states.
- schema_hash `23d16b5045a3aab4f1776901496b30b44baf09a215d9598272982bdb19b40047`; contract version 1.0.0; 74,880 rows; validation all pass.
