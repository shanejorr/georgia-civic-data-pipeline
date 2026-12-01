# Data Review: pregnancies

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Decision 3's race mask landed as stated, and nothing else in gold moved. A shadow rebuild with the transform's own build functions, before the mask, is byte-identical to the after-decisions baseline on all 52 files. Current gold differs from it in exactly 693 rows: the 7 race groups of 99 county-years (2000-2012, 20 counties, never Georgia), count and rate NULLed and nothing else. An independent raw-JSON rebuild with my own masks (codes, no residents, nobody aged 10-59, and an integer-exact 20% rule) matches every one of the 149,760 gold cells. The earlier review's two fixes are in place (191-row 10-59 mask; both converse checks), and the new mask checks bite in both directions. Two LOW fixes remain. First, the served race-break prose still quotes Tift's 2011 black pregnancies (33), which gold now NULLs, and the transform docstring says the mask touches none of the quoted figures. Second, the county check skips all 91 race group-years of 2000-2012 with no upper bound. v1 parity: N/A (health has no v1 baseline).

## Manifest Verification

Preconditions: transform mtime 2026-10-30T05:28:42Z, manifest `generated_at` 05:45:04Z, validation 05:45:05Z: FRESH. `_validation.json` `passed: true` (22 pass / 0 fail / 0 warning). No `read_loss` section (0 events). Bronze: `check_bronze_freshness.py health oasis pregnancies` PASS (167 + 271 checksums, no unanalyzed files).

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| demographic | 9 | 9 | 0 | PASS (unchanged since the 2026-10-29 review) |
| mother_age | 10 | 10 | 0 | PASS (unchanged) |

Map review: unchanged since the 2026-10-29 review, which verified every entry. demographic (OASIS race x ethnicity pairs): All Races|All Ethnicities -> all; All Races|Hispanic -> hispanic; White / Black or African-American / Asian / American Indian or Alaska Native / Native Hawaiian or Other Pacific Islander / Multiracial, each Not Hispanic -> white / black / asian / native_american / pacific_islander / multiracial; computed residual -> race_unknown. All correct. mother_age: All Mothers Reproductive -> all; 10 - 14 ... 40 - 44 -> 10_14 ... 40_44; 45 - 55 -> 45_55. All correct. My raw rebuild uses its own copy of these maps and reproduces every gold key (below). `gold_values_produced` equal the contract enums (9 and 10).

- **2e Asian/PI**: `2e race buckets: ['all', 'asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white']`. PASS, split convention: bronze has its own "Native Hawaiian or Other Pacific Islander" race.
- **2f mutual exclusivity**: PASS, single convention (no `asian_pacific_islander`).

Row counts: unchanged. Every year has 9,234 decoded rows and 2,880 gold rows. The manifest gives 74,880 `total_gold`, and the parquet holds 74,880. The race mask NULLs values only and changes no row count (shadow `pre` 74,880 = gold 74,880).

## Column Coverage

No column was added, removed or renamed. The one schema change: `num_pregnancies` went from `required: true` to `required: false` because the mask NULLs it. That moves `schema_hash` from 8c0592de... to 24e3c417.... The version stays 1.0.0, which is right for an unapproved, never-served topic. The bronze-to-gold column coverage verified on 2026-10-29 still holds: Pregnancies -> num_pregnancies, Pregnancy Rate -> pregnancy_rate_per_1k_females, and first/repeat pregnancies correctly excluded.

Contract prose fidelity (contradictions only):
- New, and true to gold: the race-mask sentence (99 place-years, 2000-2012, 20 counties, never Georgia, 693 race-group rows); the in-cut clause "NULL where over 20% lack race (our mask)" (inside Data Talk's 500-character cut); the `num_pregnancies` and rate `null_meaning`s; and the add-up rewording in limitations, USAGE, the `demographic` description and `bh.RACE_SENTENCE`.
- One quoted figure is now contradicted by gold. See Fix 1.

## Value-Level Spot Checks

**Nothing else moved** (`pregnancies.r2.claude_shadow.py`):
- 39 of 52 current files are byte-identical to `gold_sha_after_decisions.txt`: every `states.parquet`, and `counties.parquet` for 2013-2025. The 13 that differ are `counties.parquet` for 2000-2012, exactly the masked years.
- The shadow pre-mask rebuild uses `T.build_gold` and `bh.export_by_year` into a scratch dir: "shadow pre-mask vs after-decisions baseline: 52 same, 0 differ, 52 baseline files".
- Diff of current gold vs that pre-mask build:
  - "changed rows: 693", 99 for each of the 7 race groups;
  - "count cells nulled: 693", "rate cells nulled: 497";
  - "changed on Georgia rows: 0", "changed on mother_age != all: 0";
  - "place-years changed: 99 years 2000 - 2012 counties 20";
  - "place-years with != 7 groups changed: 0".

**Independent rebuild** (`pregnancies.r2.claude_rebuild.py` + `pregnancies.r2.claude_expected.py`):
- Method:
  - a plain gzip+json decoder (no `_dtt`/`_rate_topic`);
  - my own population decode of `population_{y}_age-race-eth` (All Detailed Ages, and both sexes 10-14 ... 55-59);
  - expected rate NULL on codes, no residents, or nobody 10-59;
  - expected count and rate NULL on race groups where `5 * race_unknown > all` (mother_age `all`).
- Result: "count mismatches: 0  rate mismatches: 0" over 74,880 rows.
- Mask set: "place-years > 20%: 99 Georgia: 0 years 2000 2012 counties 20 share range 0.2006 0.7333"; "exactly 20%: 0"; Georgia's highest share is 0.0708 (2011).
- Seven unmasked county-years lie in (18%, 20%], for example Hart 2006 (56/283 = 19.79%) and Towns 2001 (19/98). The rule's edge is exercised and correct.

**Raw-bronze traces** (`pregnancies.r2.claude_trace.py`, `dtt_pregnancy/{Y}/pregnancy_{Y}_{none,race-eth}.json.gz`):

| place-year | bronze | unknown share | expected | gold | verdict |
|---|---|---|---|---|---|
| Tift 2011 | `['Tift'] 618`; `['Tift','All Races','Unknown'] 420`; `['Tift','Unknown','Not Hispanic'] None`; `['Tift','Black or African-American','Not Hispanic'] 33 7.43` | 420/618 = 68.0% | mask | all 618 / 46.81; asian, black, ... NULL | MATCH |
| Coweta 2009 (lowest masked share) | `['Coweta'] 1969`; `All Races,Unknown 376`; `Unknown,Not Hispanic 19` | 395/1,969 = 20.06% | mask | all 1,969 / 47.75; race groups NULL | MATCH |
| Hart 2006 (highest unmasked) | `['Hart'] 283`; `All Races,Unknown 56`; `Unknown,Not Hispanic None`; `Black,Not Hispanic 32 21.05` | 56/283 = 19.79% | keep | black 32, asian 2 (rate NULL, -5) | MATCH |

**Extremes**: unchanged and still served. The highest rate is Turner 2019 asian, 1,000.0 on 5 pregnancies (2019 is unmasked). The highest multiracial rate is Chatham 2008, 966.56 on 1,156 (Chatham 2008 is unmasked). The max count is Georgia 2007, 185,771. All are in the manifest `prose_facts` and match gold.

**4c sentinel year**: PASS (request `Times` = folder year; unchanged).
**4d aggregates**: Georgia is OASIS's row. Counties add up through 2022 where all 159 are published; the `georgia_minus_counties_is_unknown_county` check passes. Under the mask (`pregnancies.r2.claude_checks.py`), Georgia minus the unmasked counties equals the masked counties' pre-mask sum in all 91 skipped race group-years ("resid == pre-mask sum of masked counties: 0 mismatches"; "bound 0 <= resid <= masked known-race: 0 violations"). No year masks a single county (4-14 a year), so no one county's masked count can be read back.
**4e dedup**: N/A (each key built once).
**4f suppression**: unchanged. The raw rebuild's NULL reasons account for every rate NULL: codes 12,025 and race mask 693 (my classification precedence; rows overlap), 5a 597 and 5b 190. -5 rows: Tift 2011 asian NH, 3 pregnancies, `-5` -> NULL.

**Earlier review fixes in place**:
- Fix 1 (nobody aged 10-59): `_births.mask_no_residents_10_59` NULLs 191 rates. The manifest "no residents aged 10-59" events sum to 191, reproduced independently. Limitations now says bronze (not OASIS) lacks female population by race.
- Fix 2 (converse invariants): `positive_count_has_nonzero_rate` and `totals_and_ages_rate_null_only_on_1_to_4` are in the contract and pass.

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (23 checks), `grain_uniqueness`, `foreign_keys` and `geography_nulling` all pass. `schema_hash` 24e3c41793b919b4779392f3b16fb798f9ad2f461dc8c4cf95904b1bb95ce716.
- §4b masking audit:
  - The race mask is recorded in `masked_values`: num_pregnancies 693 and rate 497, years 2000-2012. The `unknown_race_masked_place_years` note sums to 99 by year (6, 6, 5, 5, 4, 4, 6, 4, 14, 12, 10, 12, 11). All of these are reproduced independently.
  - It is documented in both `null_meaning`s and in limitations.
  - It is enforced both ways: `race_groups_masked_where_race_mostly_unknown` (forward) and `num_pregnancies_null_only_where_race_masked` (converse, integer-exact).
  - The 5a (589) and 5b (191) masks are recorded and documented.
- Do the checks bite? (`pregnancies.r2.claude_checkbite.py`, all contract SQL in memory)
  - gold: none non-zero;
  - the pre-mask shadow: `race_groups_masked_where_race_mostly_unknown: 693`;
  - gold with one extra NULL (Hart 2006 black, unmasked): `num_pregnancies_null_only_where_race_masked: 1`.
- §15b coverage: the partition checks skip masked place-years but still fail on partial NULLs (`k = n`). The county check skips any race group-year with a masked county. All seven groups in every year 2000-2012 (91 of the 161 race group-years through 2022) are tested only by `counties_never_exceed_georgia` (the lower bound). See Fix 2.
- v1 parity: N/A, no v1 baseline (health domain). In its place: byte parity with the after-decisions baseline, above.

## Cross-Era Consistency

One request shape every year. Cross-year NULL sweep (3c): the rate's NULL share is 22.3%-25.2% a year; `num_pregnancies` 0-3.4% (the mask, 2000-2012 only); no column ~100% NULL in any year. State continuity (3d, Georgia rows, which the mask never touches) is unchanged:
- `all` year over year 0.96-1.04;
- multiracial up to 4.07x (the 2007-2008 break, caveated);
- native_american 0.51-1.51 and pacific_islander 0.69-1.64 (small groups);
- race_unknown up to 1.93x (2018, carried Judgment 2).

No >10x jump.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | shadow pre-mask = baseline byte for byte; gold = independent expectation cell for cell |
| era routing | N/A | one request shape |
| filter logic logged + justified | PASS | unchanged; manifest filter reasons reconcile |
| normalization map completeness | PASS | 9 / 10 labels, 0 unmapped |
| `strict=False` casts | PASS | none on metric values |
| dedup keys + tie-break | PASS | no-op by construction |
| year extraction | PASS | request `Times` = folder |
| race mask threshold | PASS | strict `> 0.20`; float rule (`rt.mask_unknown_race`) and integer contract rule agree; no place-year at exactly 20% |
| race mask scope | PASS | 7 groups x mother_age `all` only; all, mother's age and race_unknown rows untouched; never Georgia; pins checked before the mask |
| served prose after the mask | LOW | a quoted race-group figure is now NULL in gold (Fix 1) |
| county add-up under the mask | LOW | 91 race group-years only lower-bounded (Fix 2) |

## Required Fixes

### Fix 1: The race-break prose quotes a figure the mask NULLs, and the docstring says it can't
- **Severity**: LOW
- **Issue**:
  - The served `limitations` still says "so those counties' race groups run far low (Tift: 420 of its pregnancies in 2011 had no recorded race or ethnicity, and its black pregnancies were 33 in 2011 and 193 in 2013)".
  - Tift 2007-2012 is masked, so gold's Tift black 2011 is NULL. All 82 county-years the sentence counts (over 25% unknown) are among the 99 masked ones, so in gold their race groups are NULL, not "far low".
  - The text never links the two: the race-mask sentence follows, but nothing says the county-years just described are the ones NULLed.
  - The transform's decision-8 docstring says "the break's figures are Georgia's and the all / race_unknown rows, which the mask never touches". That is false for the pinned `(TIFT, "black") 2011: 33`.
  - The births sibling, which quotes the same kind of figure, adds the bridge: "The county-years among them with more than 20% of births of unknown race have their race groups NULL here (our mask)."
- **Evidence**:
  - Gold: Tift (13277) black 2007-2012 `num_pregnancies None`, 2013 `193`.
  - Bronze: `pregnancy_2011_race-eth`, `['Tift', 'Black or African-American', 'Not Hispanic'] 33`; `['Tift', 'All Races', 'Unknown'] 420` of `['Tift'] 618` (68.0%).
  - `pregnancies.r2.claude_over.csv` lists Tift 2007-2012 among the 99 masked county-years.
  - The quoted Sumter, Walton and Macon Hispanic figures are unmasked (all three counties are under 20% in 2007-2010) and stay true.
- **Location**: `race_break_prose()` and the module docstring, decision 8, in `src/etl/health/oasis/pregnancies/transform.py`.
- **Suggested fix**:
  - Add the births topic's bridging sentence after "Compare a county's race groups over time from 2013 only ..." (those county-years' race groups are NULL here, our mask). Optionally say Tift's 33 is "as OASIS publishes it".
  - Correct the docstring: the county race-break pins include a masked race-group cell, checked before the mask.

### Fix 2: County add-up for race groups is untested in every masked year
- **Severity**: LOW
- **Issue**: `counties_add_to_georgia_before_unknown_county` now skips any (year, demographic, mother_age) with fewer than 159 published counties (`k = 159`). Every year 2000-2012 masks 4-14 counties. So all seven race groups in all 13 years (91 of the 161 race group-years through 2022) get no upper-bound check; `counties_never_exceed_georgia` gives only the lower one. The death topics carry the bounded form (`race_group_counties_bounded_by_georgia`: Georgia minus the unmasked counties lies between 0 and the masked counties' known-race events). The same LOW was accepted for the hospital, dementia and ACSC topics.
- **Evidence**: `pregnancies.r2.claude_checks.py`:
  - "race group-years with a masked county (skipped by counties_add_to_georgia_before_unknown_county): 91 of 161";
  - "bound 0 <= resid <= masked known-race: 0 violations";
  - "resid == pre-mask sum of masked counties: 0 mismatches".
  - So the bounded check holds today. For example, 2000 black: Georgia 60,551, unmasked counties 60,431, residual 120, bound 1,381.
- **Location**: `quality_checks()` (`counties_add_to_georgia_before_unknown_county`, `_state_vs_counties`).
- **Suggested fix**: add a check per (year < 2023, race group): `0 <= Georgia - SUM(unmasked counties) <= SUM over masked counties of (all - race_unknown)` at mother_age `all`, exact (`= 0`) where no county is masked. Use the death topics' helper if it fits the column names.

## NEEDS_JUDGMENT

### Judgment Call 1: Carried from 2026-10-29 (unchanged): Florida-border counties' pregnancies fall below their live births
- **Severity if confirmed**: MEDIUM
- **Suspicion**: terminations of residents in other states (and, in 2010, some out-of-state deliveries) appear to be missing for Camden, Charlton, Echols, Seminole and nearby counties.
- **Evidence available**: as reported on 2026-10-29 (33 county-years with pregnancies < births in 9 counties; Camden 2010: 699 pregnancies vs 802 births). Gold for 2013-2025 and all `all` rows is byte-identical to that build, so the evidence stands.
- **Why uncertain**: OASIS documents neither; no ruling in the ledger or the decisions page.
- **Location**: `TERMINATIONS_SENTENCE`, PINS.
- **If confirmed, suggested fix**: pin the county-years and add one sentence after the cut; don't mask.

### Judgment Call 2: Carried (unchanged): race recording bumps inside "compare from 2010"
- **Severity if confirmed**: LOW
- **Suspicion**: Hispanic 2010-2011 and race_unknown/black 2018 are recording bumps inside the window the cut calls comparable.
- **Evidence available**: Georgia rows, untouched by the mask; race_unknown 3,866 / 7,453 / 4,805 (2017-2019), the 1.93x jump in 3d above.
- **Why uncertain**: real shifts can't be ruled out.
- **Location**: `RACE_SETTLED_FROM`, `race_break_prose`.
- **If confirmed, suggested fix**: name both bumps after the cut with pinned figures.

### Judgment Call 3: Carried (unchanged): the 2024-2025 Hispanic shortfall may reach county rows
- **Severity if confirmed**: LOW
- **Suspicion**: the unknown county records no Hispanic pregnancies in 2024-2025, and counties' Hispanic non-birth pregnancies also fall 42% (2023-2025).
- **Evidence available**: as reported on 2026-10-29. The decisions page now carries a DPH ask on how ethnicity is recorded on termination reports.
- **Why uncertain**: it waits on DPH.
- **Location**: `limitations_text` (the Hispanic sentence).
- **If confirmed, suggested fix**: widen the sentence to counties.

## Notes

- `schema_hash` 24e3c41793b919b4779392f3b16fb798f9ad2f461dc8c4cf95904b1bb95ce716 (was 8c0592de...: `num_pregnancies` became nullable); version 1.0.0; validation 22/0/0; 23 contract quality checks.
- The earlier Judgment 4 ("no female population by race" described OASIS rather than bronze) is resolved: limitations now says "our bronze holds no female population by race".
- The race mask NULLs 247 zero counts in masked county-years. That is consistent with decision 3: a recorded 0 there is a lower bound too. The two-event rule's "0s stay" applies to place-years with no events, and every masked place-year here has pregnancies.
- Codex (r2) is PASS, 0 must-fix, and reproduces the same mask figures (99 county-years, 693 count cells, 497 rate cells).
- Probes (read-only; scratch only) are in `data/_scratch/health/decisions/reviews/`:
  - `pregnancies.r2.claude_shadow.py`, with outputs `pregnancies.r2.claude_shadow_premask/` and `.parquet`, and `pregnancies.r2.claude_changed.parquet`;
  - `pregnancies.r2.claude_rebuild.py`, with output `pregnancies.r2.claude_independent.parquet`;
  - `pregnancies.r2.claude_expected.py`, with output `pregnancies.r2.claude_over.csv`;
  - `pregnancies.r2.claude_checks.py`;
  - `pregnancies.r2.claude_checkbite.py`;
  - `pregnancies.r2.claude_trace.py`;
  - `pregnancies.r2.claude_sha_current.txt`.
