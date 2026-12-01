# Data Review: infant_deaths

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The two-event rule landed exactly as stated, and nothing else in gold moved.
- **Parity with the previous build:** a per-year shadow rebuild with the transform's own build functions, given the old rule again, reproduces the after-decisions baseline byte for byte (32 of 32 files in the 16 masked years). The other 36 files are untouched.
- **The new rule:** my own integer-exact version of it matches gold with 0 differing cells. The counts:
  - 182 place-years, 2000-2018, 57 counties, never Georgia;
  - 109 on deaths (72,485 cells) and 97 on births (64,505 cells; exactly the births topic's set), 24 both;
  - the 85 deaths-only place-years got their births back (56,525 cells, 47,495 births);
  - the 73 births-only place-years got their deaths back (48,545 cells; the brief doesn't mention this, and it follows from the rule);
  - the rate's NULLs are unchanged (77,056).
- **Earlier fixes:** both are in place: the births-half check bites, and the add-up prose is fixed in limitations, USAGE and the check descriptions.

Two MEDIUM fixes:
- the rate column's served description still gives the unqualified pooling formula, which for race groups now gives a different answer than USAGE's both-counts rule in 46 of 78 year-groups (up to 0.53 per 1,000);
- no check enforces the births half's converse: NULLing an unmasked county's race-group births and rates, or reverting to the overruled behaviour, passes every check.

Two LOW: the county race-break prose says Tift 2008 and Catoosa 2009's race groups are NULL, but their deaths are now served; and the county add-up checks give race groups no bound at all in 13-14 years.

v1 parity: N/A (health has no v1 baseline).

## Manifest Verification

Preconditions: transform mtime 2026-10-30T05:37:43Z, manifest `generated_at` 05:43:43Z, validation 05:43:45Z: FRESH. `_validation.json` `passed: true` (22 pass / 0 fail / 0 warning; 30 contract quality checks, up from 28). No `read_loss` section (0 events). Bronze: `check_bronze_freshness.py health oasis infant_deaths` PASS on all three directories (1,207 + 271 + 3,027 checksums; no unanalyzed files).

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| age_at_death | 5 | 5 | 0 | PASS (unchanged since the 2026-10-29 reviews) |
| cause | 19 | 19 | 0 | PASS (unchanged) |
| demographic | 12 | 12 (11 gold values) | 0 | PASS (unchanged) |

Map review: no map changed in this pass (only the mask, checks and prose). The 2026-10-29 post-decision review verified every entry:
- age_at_death: Infant -> all; Neonatal / Early Neonatal / Late Neonatal / Postneonatal -> their codes;
- cause: the 19 OASIS causes, from All Causes -> all and Fetal and Infant Conditions (P00-P96) -> perinatal_conditions to Assault (Homicide) -> homicide;
- demographic: the race x ethnicity pairs -> the platform's non-Hispanic groups plus hispanic, the computed race_unknown, and Male/Female.

`gold_values_produced` equal the contract enums, and 0 are unmapped. The shadow rebuild reads bronze through the same maps and reproduces the baseline byte for byte, so the maps' output is unchanged.
- **2e Asian/PI**: PASS, split convention (`pacific_islander` produced; bronze labels Native Hawaiian or Other Pacific Islander separately).
- **2f mutual exclusivity**: PASS, single convention.

Row counts: unchanged. Every year has 153,755 decoded rows and 167,200 gold rows. The parquet holds 4,347,200 rows (lazy count), equal to the manifest's `total_gold`. The mask changes values only.

## Column Coverage

No column changed. `schema_hash` is unchanged (df64e86b...), and the fix pass added two quality checks and rewrote prose. Same 9 columns: `year`, `county_fips`, `tract_geoid`, `demographic`, `cause`, `age_at_death`, `death_rate_per_1k_births`, `num_deaths`, `num_births`.

Contract prose fidelity (contradictions only):
- **New and true to gold:**
  - the in-cut clause "race-group deaths or births are NULL where over 20% of the place-year's lack race, rates with either (our mask)" (the cut is 493 characters);
  - the race-mask sentence (182 / 109 / 97 / 85 keep births / 73 keep deaths / 4 from 2013 / never Georgia);
  - the three `null_meaning`s (deaths 109, births 97 "those the births topic masks", rate 182);
  - the add-up sentence in limitations and USAGE's "For a race group, pool only rows that carry both counts".
- **Contradicted by gold:** the rate's description (Fix 1) and the county race-break sentence (Fix 3).

## Value-Level Spot Checks

**Nothing else moved** (`infant_deaths.r2.claude_shadow.py`, `.log`; peak 828 MB):
- 36 of 52 files are byte-identical to `gold_sha_after_decisions.txt`: every `states.parquet`, and `counties.parquet` for 2013-2015 and 2019-2025. The 16 that differ are `counties.parquet` for 2000-2012 and 2016-2018, the masked years.
- For those 16 years the probe ran `T.build_year` -> `attach_geography` -> `finish_year` -> `assert_pins` one year at a time. It then applied the old rule (union of both shares, all three columns, through `rt.mask_unknown_race`) and exported with `bh.export_by_year`: "hash_same": 32, "hash_diff": 0. Today's pre-mask build therefore equals the one the after-decisions gold came from.
- My integer-exact two-event rule:
  - deaths NULL where `5 * race_unknown > all` deaths;
  - births NULL where `5 * (all - seven groups) > all` births;
  - rate NULL with either.

  Diff against gold on all four value columns: "diff_new": 0 in every year.
- Gold vs the old-rule frame: "deaths_restored": 48,545, "births_restored": 56,525, "rate_changed": 0, "other_changed": 0.
- Place-years: "place-years 182 by_d 109 by_b 97 both 24 deaths_only 85 births_only 73 georgia 0 counties 57 years 2000 2018".
- The brief's figure: "deaths-only place-years' race-group births (cause all, age all): 47495". Gold serves the same (`infant_deaths.r2.claude_counties.log`).
- The births-share set equals the births topic's masked set: 97 = 97, both anti-joins empty.
- Boundary: 7 place-years sit at exactly 20% unknown deaths (2002-2008) and are not masked; 0 at exactly 20% births. `race_unknown` = all - seven groups on every place-year ("resid_bad": 0).

**Raw-bronze traces** (`infant_deaths.r2.claude_rawcheck.py`). It uses an independent gzip+json decode of `dtt_infantmortality/{Y}/infantmortality_{Y}_infantdeathc_c01_race-eth.json.gz` and `dtt_birth/{Y}/birth_{Y}_race-eth.json.gz`, gold at cause and age `all`.

| place-year | bronze deaths | bronze births | expected | gold | verdict |
|---|---|---|---|---|---|
| Forsyth 2005 (deaths-only) | all 4, white 2, black 1, unknown 1 (25%) | all 2,319; white 1,803, hispanic 341, asian 103, black 37; unknown 21 (0.9%) | deaths NULL, births kept, rate NULL | white None/1,803/None, hispanic None/341/None; all 4/2,319 | MATCH |
| Gordon 2017 (deaths-only, since 2013) | all 4, white 3, unknown 1 (25%) | all 648; white 478, hispanic 138; unknown 0 | deaths NULL, births kept | white None/478/None, hispanic None/138/None | MATCH |
| Tift 2008 (births-only) | all 7, black 5, white 2, unknown 0 | all 654; black 19, white 44, hispanic 131; unknown 459 (70.2%) | deaths kept, births NULL, rate NULL | black 5/None/None, white 2/None/None; all 7/654/10.70 | MATCH |
| Catoosa 2009 (births-only) | all 7, white 6, black 1, unknown 0 | all 810; white 191; unknown 593 (73.2%) | deaths kept, births NULL | white 6/None/None, black 1/None/None | MATCH |
| Walker 2007 (edge) | all 5, white 3, black 1, unknown 1 (exactly 20%) | all 888, unknown 0 | keep | white 3/825/None (-5), asian 0/6/0.0 | MATCH |

**Extremes**: unchanged.
- The highest rate of any county row is Gwinnett 2004 native_american, 333.33 (7 deaths, 21 births; unmasked).
- The highest all-groups county rate is 13065 in 2015, 58.25.
- The Georgia rows (all, race, sex) are byte-identical to the baseline.

**4c** PASS (request `Times`). **4d**: Georgia is OASIS's row. Under the mask, Georgia minus the unmasked counties lies within [0, the masked counties' known-race deaths] in all 9,310 skipped race-group death sums, and within [0, the masked counties' births] in all 8,645 skipped birth sums: 0 violations (Fix 4). **4e** N/A. **4f** unchanged: Walker 2007 white NH, 3 deaths, bronze rate `-5` -> NULL.

**Earlier review fixes in place**:
- Fix 1: `race_groups_masked_where_births_mostly_unknown` is in the contract and bites: restoring Tift 2008's race-group births from bronze makes it return 1.
- Fix 2: limitations, USAGE, the `demographic` description, the `_counties_add_up` descriptions and docstring decision 2 are qualified for the mask. The rate column's own pooling sentence was missed (Fix 1 below).
- Judgment 1 is resolved by the two-event rule.

## Validation Cross-Read

- `contract_parquet_schema`, `contract_quality_sql` (30), `grain_uniqueness` and `foreign_keys` all pass. `schema_hash` df64e86b0267b6c14d2e0319f9bc7197741af613c01b81b551d4c9fb6cc13803 (unchanged).
- §4b masking audit:
  - `masked_values` records, per half: deaths 72,485 cells with rate 47,663; births 64,505 cells with rate 29,393 (the rate total of 77,056 equals the pre-fix-pass total). The years are 2000-2018 and 2000-2012.
  - The `race_mask` note gives 182 / 109 / 97 / 24 / 85 / 73 / 57 counties. All of these are reproduced independently.
  - The rule is documented in all three `null_meaning`s and in limitations.
- Do the checks bite? (`infant_deaths.r2.claude_checkbite.py`, `.log`: every contract SQL in memory on one gold year)
  - gold 2005 and gold 2008: none;
  - C, Fulton 2005 race deaths NULLed: `deaths_null_only_where_deaths_mostly_unknown: 665`;
  - D, Tift 2008 race births restored: `race_groups_masked_where_births_mostly_unknown: 1` and `rate_published_unless_withheld: 357`;
  - A, Forsyth 2005 race births and rates NULLed (the overruled behaviour): none;
  - B, Fulton 2005 race births and rates NULLed (unmasked): none (Fix 2).
- §15b: the partition, hierarchy and age checks skip fully masked groups and fail on partial NULLs, as before. The two county checks skip any (year, group, cause, age) with a masked county, and nothing bounds those sums (Fix 4).
- 3c NULL sweep: rate 29.3%-41.8% a year, `num_deaths` 0-6.8%, `num_births` 27.3%-32.8%. No column ~100% NULL in any year.
- v1 parity: N/A, no v1 baseline (health domain). In its place: byte parity with the after-decisions baseline, above.

## Cross-Era Consistency

One request shape every year. The Georgia series is byte-identical to the baseline: no >10x jump, and the 2010 under-reporting dip (836) is pinned and caveated. The masked years (2000-2012 county race rows, and 4 deaths-only place-years in 2016-2018) are the only ones whose county files changed.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | old-rule shadow = baseline byte for byte; gold = independent two-event expectation cell for cell |
| era routing | N/A | one request shape |
| filter logic logged + justified | PASS | unchanged |
| normalization map completeness | PASS | 5 / 19 / 12 labels, 0 unmapped |
| `strict=False` casts | PASS | none on metric values |
| dedup keys + tie-break | PASS | no-op by construction |
| year extraction | PASS | request `Times` = folder |
| two-event threshold | PASS | strict `> 0.20` on each share; float (`race_unknown_shares`) and integer rules agree; exact-20% place-years kept |
| two-event scope | PASS | deaths by the deaths' share, births by the births' share only, rate with either; all, sex and race_unknown untouched; never Georgia |
| served pooling recipe | MEDIUM | rate description unqualified (Fix 1) |
| births half converse | MEDIUM | unenforced (Fix 2) |
| county race-break wording | LOW | Fix 3 |
| county add-up under the mask | LOW | Fix 4 |

## Required Fixes

### Fix 1: The rate's served description still gives the unqualified pooling formula
- **Severity**: MEDIUM
- **Issue**: The `death_rate_per_1k_births` description says "Combine places as SUM(num_deaths) * 1000 / SUM(num_births); never add or average it across rows." Under the old mask a race group's deaths and births were NULL in the same place-years, so that formula pooled consistently. Under the two-event rule, 85 place-years keep births with NULL deaths and 73 keep deaths with NULL births. A race group's SUM(num_deaths) and SUM(num_births) across counties therefore skip different counties, and the formula mixes them. USAGE was corrected ("pool only rows that carry both counts"), but the column description was not. It is served in the REST schema and MCP `describe_dataset`, and it grounds Data Talk. MCP `aggregate` and Data Talk's analysis pool only rows carrying both counts, so the platform's own figures are right; a reader following the description is not.
- **Evidence**: `infant_deaths.r2.claude_counties.log` (black, white and hispanic, cause and age `all`, counties pooled to the state): "year-groups where naive != both-only: 46 of 78".
  - black 2001: naive 12.44, both-only 12.97, Georgia 12.99;
  - white 2008: 8.03 vs 7.53 (Georgia 7.71);
  - hispanic 2002: 5.62 vs 6.07.
- **Location**: `column_specs()`, the `RATE` entry's `description`, in `src/etl/health/oasis/infant_deaths/transform.py`.
- **Suggested fix**: "Combine places as SUM(num_deaths) * 1000 / SUM(num_births) over rows where both are published (the race mask NULLs one or the other in some county-years)". `congenital_syphilis`'s rate description already says "over rows where both are published". `fetal_deaths` has the same unqualified sentence (contract line 422) under the same rule.

### Fix 2: No check enforces the births half's converse, so the overruled behaviour would pass
- **Severity**: MEDIUM
- **Issue**:
  - `births_null_exactly_on_sex_and_race_unknown` now allows a race group's births to be NULL anywhere.
  - `rate_published_unless_withheld` exempts race-group rows whose births are NULL.
  - `race_groups_masked_where_births_mostly_unknown` only tests place-years whose births are published.
  - `county_births_add_to_georgia` skips any group with a masked county.

  So NULLing every race group's births and rates in any place-year, masked or not, passes every contract check. That includes reverting to the behaviour this pass removed (births NULL on the deaths' share alone). The deaths half has its converse (`deaths_null_only_where_deaths_mostly_unknown`), and so do the births and pregnancies topics (`num_births_null_only_where_race_masked`, `num_pregnancies_null_only_where_race_masked`). The births' share can't be read back from masked rows, which is why the converse needs the masked set itself.
- **Evidence**: `infant_deaths.r2.claude_checkbite.py` (`.log`), all 30 contract checks on gold 2005 with mutations:
  - "A Forsyth 2005 births+rate NULL: non-zero checks {}" (a deaths-only place-year given the old rule);
  - "B Fulton 2005 births+rate NULL: non-zero checks {}" (an unmasked county);
  - by contrast, "C Fulton 2005 deaths+rate NULL: non-zero checks {'deaths_null_only_where_deaths_mostly_unknown': 665}".
- **Location**: `quality_checks()` (`births_null_exactly_on_sex_and_race_unknown`, `births_half_check`), `RaceMask.record`.
- **Suggested fix**: list the births-masked place-years in the contract, as `_ypll.race_mask_checks` lists YPLL's masked county-years. `RaceMask` already holds them (97, equal to the births topic's set). Then check that a race group's `num_births` is NULL only on a listed (year, county_fips) and on every listed one. A pinned count of place-years with NULL race-group births (97) is the minimum. `fetal_deaths` (same design: "the births half where denominators are published") likely has the same gap.

### Fix 3: The county race-break sentence says Tift 2008's and Catoosa 2009's race groups are NULL; their deaths are served
- **Severity**: LOW
- **Issue**:
  - Limitations says "Tift's black rate in 2008 is 263.2 (5 deaths on 19 births ...), and Catoosa's white rate in 2009 is 31.4 (6 deaths, 191 births), as OASIS publishes them; those county-years' race groups are NULL here (our mask, below)". Both are births-only place-years, so under the two-event rule their race-group deaths are served (Tift black 5, Catoosa white 6) and only births and rates are NULL.
  - The docstring has two stale lines:
    - Decision 12 says the mask is applied "before the county race break's facts are read". `build_gold` reads `totals_before` before `race_mask.apply`, correctly, since the facts need the race groups' births.
    - Decision 7 still calls the no-births mask "The one §4b mask".
- **Evidence**: gold 2008 Tift (13277), cause and age `all`: `('black', 5, None, None)`, `('white', 2, None, None)`. Gold 2009 Catoosa (13047): `('white', 6, None, None)`. Bronze deaths: Tift all 7, unknown 0; Catoosa all 7, unknown 0. Births unknown: 70.2% and 73.2%.
- **Location**: `_county_race_break_prose()`; module docstring decisions 7 and 12.
- **Suggested fix**: "those county-years' race-group births and rates are NULL here (our mask, below)"; fix the two docstring lines.

### Fix 4: Race groups' county sums have no bound in the masked years
- **Severity**: LOW
- **Issue**: `counties_add_to_georgia` and `county_births_add_to_georgia` skip any (year, demographic, cause, age) with a masked county. Unlike pregnancies and the death topics, there is no `counties_never_exceed_georgia` or bounded check. So race groups' county deaths are unchecked against Georgia in 14 years, and births in 13 years. The death topics carry the bounded form (`race_group_counties_bounded_by_georgia`). The same LOW was accepted for the hospital, dementia and ACSC topics.
- **Evidence**: `infant_deaths.r2.claude_counties.log`:
  - deaths: "deaths sums skipped ... (race groups): 9310 years [2000, ..., 2006, 2008, 2009, 2011, 2012, 2016, 2017, 2018]", "bounded 0 <= GA - unmasked <= masked known-race deaths, violations: 0";
  - births: "births sums skipped ... 8645 years [2000, ..., 2012]", "bounded 0 <= GA - unmasked <= masked all-births, violations: 0".

  The bounds hold today.
- **Location**: `quality_checks()` (`_counties_add_up`).
- **Suggested fix**: add the bounded form for both counts, per (year, race group, cause, age):
  - deaths: 0 <= Georgia - SUM(unmasked counties) <= SUM over deaths-masked counties of (all - race_unknown) at the same cause and age;
  - births: 0 <= ... <= SUM over births-masked counties of all's births;
  - exact (= 0) where no county is masked.

## Notes

- `schema_hash` df64e86b0267b6c14d2e0319f9bc7197741af613c01b81b551d4c9fb6cc13803; version 1.0.0; validation 22/0/0; 30 contract quality checks.
- The rate `null_meaning` says "infant deaths or live births are more than 20% race_unknown". race_unknown carries no births, so "of unknown race" reads better for births. Wording only.
- 63 of the 73 births-only place-years serve race-group deaths (178 deaths at cause and age `all`) beside NULL births and rates. This follows the two-event rule (the deaths' race is known there).
- Probes (read-only; scratch only) are in `data/_scratch/health/decisions/reviews/`:
  - `infant_deaths.r2.claude_shadow.py`, with outputs `.log`, `infant_deaths.r2.claude_shares.parquet`, `infant_deaths.r2.claude_over.csv` and `infant_deaths.r2.claude_shadow_oldrule/`;
  - `infant_deaths.r2.claude_rawcheck.py`;
  - `infant_deaths.r2.claude_counties.py`, with output `.log`;
  - `infant_deaths.r2.claude_checkbite.py`, with output `.log`;
  - `infant_deaths.r2.claude_sha_current.txt`.
