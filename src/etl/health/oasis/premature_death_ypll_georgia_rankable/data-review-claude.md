# Data Review: premature_death_ypll_georgia_rankable

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Round 2, after the 2026-10-29 helper pass and decision 3's race mask
(2026-10-30). The mask landed exactly as stated, and nothing else moved. Only
the seven 2000-2006 county files differ from the pre-mask baseline
(`gold_sha_before.txt` = `gold_sha_after_decisions.txt` for this topic). There
is no pre-mask snapshot of this topic, so I rebuilt those seven files from
raw bronze with my own reader (697,851 rows: years lost, YPLL rate,
population under 75). They match gold with 0 mismatches on every column. The
only NULLs the mask added are the 20,748 years-lost and 18,328 rate cells on
the race groups' rows of the 52 county-years. That set, recomputed from
bronze deaths (race_unknown / all on cause All, strictly above 20%), equals
the contract's listed set and the deaths topic's.

Validation passes 22/22, with 28 of 28 contract checks. The contract is
exactly what the current code emits. There are three LOW prose fixes, the
same three as in `deaths_by_cause_georgia_rankable`; two of them sit in the
shared `_ypll` helper. v1 parity: N/A (health has no v1 baseline).

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Status |
|--------|-------------|--------------------|----------|--------|
| cause | 56 | 56 | 0 | PASS (plus computed `all_other_causes` = 57, the contract enum) |
| demographic | 12 | 12 | 0 | PASS (11 gold values) |

**cause**: the cause list is `deaths_by_cause_georgia_rankable`'s
(`deaths.CAUSES`, imported), so the map is identical entry for entry. I
checked all 56 entries in that topic's round-2 review: All -> all;
Septicemia -> septicemia; ...; Accidental Poisoning and Exposure to Noxious
Substances -> accidental_poisoning; Intentional Self-Harm (Suicide) ->
suicide; Assault (Homicide) -> homicide; Legal Intervention ->
legal_intervention. All 56 are correct. The manifest's `bronze_values_seen`
(56) equals the map keys.

**demographic**: All Races / All Sexes -> all; Hispanic -> hispanic (any
race); White, Black or African-American, Asian, American Indian or Alaska
Native, Native Hawaiian or Other Pacific Islander, Multiracial -> the six
non-Hispanic groups; Race Unknown -> race_unknown (computed); Male / Female.
All 12 are correct.

**2c**: produced values plus the derived residual equal the contract enums.
**2d**: `unmapped_count` is 0 on both columns.

**2e Asian/PI**: PASS, split convention. Printed: `race buckets present:
[... 'pacific_islander', 'white'] -> SPLIT`. Georgia 2025 years lost: all
781,334.5, seven groups 780,632.5, race_unknown 702.0 (0.9991).

**2f**: PASS, single convention.

**Row counts**: every year 531,300 bronze - 441,700 filtered (explicit) +
8,960 race_unknown + 1,760 residual = 100,320 gold (160 x 11 x 57).
Parquet: 2,608,320 = `total_gold`. The mask changes no row (the rebuild join
is 697,851 = gold = rebuild).

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| Geography | county_fips | MAPPED (Georgia -> NULL) |
| request `Times` | year | MAPPED |
| Race, Ethnicity, Sex | demographic | MAPPED |
| Cause | cause | MAPPED (+ computed all_other_causes) |
| Years of Potential Life Lost (YPLL) 75 | num_ypll_75 | MAPPED |
| YPLL Rate | ypll_rate_per_100k | MAPPED |
| Population, age groups under 75 (dtt_population age-sex, age-race-eth) | num_population_under_75 | MAPPED |
| Deaths | — | CORRECTLY EXCLUDED: family 1; decoded for the 1-4 check and the race-mask share only |
| Death Rate, Age-Adjusted Death Rate, SMR flag, both percents | — | CORRECTLY EXCLUDED |

Contract prose against the structure doc: no contradiction.

## Value-Level Spot Checks

**Full rebuild of the changed files**
(`premature_death_ypll_georgia_rankable.r2.claude_rebuild.py`). I used my
own JSON reader, none of `_dtt`, `_rate_topic` or `_ypll`:
- years lost from the none, sex and 12 race-eth responses (with the one-cause
  `c12` batch);
- race_unknown and residual by subtraction;
- the rate as published (codes to NULL; NULL where population under 75 is 0
  and years lost 0);
- population under 75 summed from the 17 age groups under 75.

The output:
`num_ypll_75: mismatches 0`, `ypll_rate_per_100k: mismatches 0`,
`num_population_under_75: mismatches 0` over 697,851 rows. Masked race rows:
20,748 = 52 x 7 x 57. Before the mask they held 20,748 years-lost and 18,328
rate values; gold has 0 of each, with population present on all 20,748.

**Raw traces** (`premature_death_ypll_georgia_rankable.r2.claude_rawtrace.py`;
bronze tuple is deaths, YPLL 75, YPLL Rate):
- **Highest key metric**, Gwinnett 2004 native_american, All. Bronze `(36,
  1038, 80841.12149532711)`, gold 1,038.0 and 80,841.121... MATCH. The
  contract quotes 80,841.1; it is also the served maximum.
- **Georgia 2024 all causes**. Bronze all `(96886, 811127,
  7758.558928411383)`, male 505,678, female 305,449, black 336,219.5, white
  396,091. Gold identical, matching the pins 811,127 and 7,758.6. MATCH.
- **Georgia 2024 accidental poisoning**. Bronze `(1944, 58118.5,
  555.91...)`, gold identical; it is the pinned top cause. MATCH.
- **Masked: Quitman 2006, All**. Bronze deaths 27, white 10, black 6, so
  race_unknown deaths = 11 and the share is 0.4074. Bronze years: white 65,
  black 119.5. Gold race rows are NULL; all 327, race_unknown 142.5, male
  170.5 and female 156.5 are unchanged. MATCH.
- **Masked, another cause: Walker 2006 accidental poisoning**. Bronze all 4
  deaths, 167 years, rate `-5`; white the same. Gold has all 167.0 with a
  NULL rate, white NULL (the mask covers every cause, even one whose own
  unknown share is 0), and race_unknown 0.0. MATCH.
- **Boundary, kept: Camden 2000**. Deaths 39 / 195 = 0.2000. Gold race rows
  equal bronze (white 1,267.5 and 4,022.79; black 763.5 and 8,900.68). MATCH.
- **Ordinary: Fulton 2015 accidental poisoning**. All 4,326.5 and 450.68,
  black 1,483.5, white 2,790. Hispanic 53 years with bronze rate `-5`, gold
  NULL. MATCH.

**4c**: N/A (year from the request `Times`).
**4d**: Georgia is OASIS's own row. The derived race_unknown and residual
match the rebuild exactly; county sums are below.
**4e**: N/A (documented no-op dedup).
**4f**: `-5` goes to NULL (Walker 2006, Fulton 2015). `-2` and `-3` are
counted in the null_meaning (17 and 2 rows).

Outside 2000-2006 counties: the state files and every year from 2007 are
byte-identical to the baseline the round-1 reviews checked.

## Validation Cross-Read

`_validation.json`: passed, 22 / 0 / 0; `contract_parquet_schema`,
`contract_quality_sql` (28/28), `grain_uniqueness` and `foreign_keys` all
pass. Freshness: transform 05:31Z, then manifest 06:03:10Z, then validation
06:03:11Z. No `read_loss`.

**Contract equals current code**
(`premature_death_ypll_georgia_rankable.r2.claude_prose_regen.py`):
limitations, usage, purpose, every column description and null_meaning, and
all 22 authored checks are identical.

**Decision 3**
- Manifest `masked_values`: `num_ypll_75` 20,748 and `ypll_rate_per_100k`
  18,328, years 2000-2006.
- Note `unknown_race_mask`: 52 county-years (7/9/6/10/7/5/8), 10 counties,
  "measured_on" OASIS's all-cause deaths. The note's list equals the set
  rebuilt from bronze deaths and equals the deaths topic's NULL-count set
  (`equal to the contract-listed set: True`, `equal to the deaths topic's
  masked set: True`).
- The contract lists the masked county-years in
  `race_groups_masked_where_race_mostly_unknown` and
  `years_lost_null_only_where_race_mostly_unknown`, because the share's
  deaths are not in this table. Both hold, and the list is right.

**§4b masking audit**
- No-population rate mask: recorded, 37,111 in total; in the null_meaning and
  limitations; enforced by `no_rate_without_population`.
- Race mask: recorded, documented in all three places plus inside the cut,
  and enforced both ways.
- One stale count is under Fix 3.

**§15b coverage**
- `counties_add_to_georgia` skips the 2,793 (year, race group, cause) groups
  with a masked county.
- `race_group_counties_bounded_by_georgia` tests exactly those. My
  recomputation (`premature_death_ypll_georgia_rankable.r2.claude_served.py`)
  finds 0 violations. The gap is 0 in 2,261 groups and equals the masked
  known-race years in 673. Summed over the seven groups, it equals the masked
  counties' known-race years exactly in 399 of 399 year-causes.
- The partition checks skip only masked rows or county-years. No check skips
  a race group untested.

**Data Talk cut** (496 characters) contains "Race groups are NULL in 52
county-years (2000-2006) with over 20% unknown race"; `check_limitations_cut`
holds it.

**Served facts after the mask**:
- "58% of rows with years lost have no rate" is 314,947 of 547,586 served
  (57.5%).
- The highest rate, 80,841.1, is the served maximum.
- The race-break and top-cause figures are Georgia rows, never masked.

**schema_hash**: `96e521cf...` (was `581aa09b...`: `num_ypll_75` became
nullable, and three checks were added). Version 1.0.0; the topic is
unapproved. **v1 parity**: N/A.

## Cross-Era Consistency

There is one layout for every year, with no overlap years.

**3c**: no column is about 100% NULL in any year. `num_ypll_75` is NULL only
in 2000-2006, on exactly the mask's cells (2,793 / 3,591 / 2,394 / 3,990 /
2,793 / 1,995 / 3,192). Population under 75 is NULL on 9.1% of rows every
year (race_unknown).

**3d**: Georgia all-cause years lost and the rate move smoothly (ratios
0.88-1.17; 2021 COVID). The one-year spikes and dips above 1.5x both
neighbours are all small, lumpy causes where a few young deaths swing the
total (largest level 3,567 years: smoke/fire 2012), or real events (covid_19
2021 at 148,302.5; influenza 2021). The >10x drops to 0 years are rare causes
(meningococcal infection, influenza 2001). The rebuild and the round-1
reviews verified these values against bronze; there is no scale signature.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Decoder stops on a value-count mismatch; rebuild agrees |
| Era routing | PASS | One layout; `c12` one-cause batch handled (rebuild agrees) |
| Filter logic | PASS | Every filtered row logged with its reason |
| Normalization completeness | PASS | Shared cause list, 56/56; 12/12 demographics |
| `strict=False` casts | PASS | None affecting values |
| Dedup keys + tie-break | PASS | No-op, collision guard first |
| Year extraction | PASS | Request `Times` |
| Mask order (pins, NCHS cross-check, no-population proof, mask, served facts) | PASS with Fix 3 | The no-population count predates the mask |
| §4b masks recorded + documented + enforced | PASS | Both masks |

## Required Fixes

### Fix 1: county_populations_add_to_georgia still says the pooled county rate is Georgia's
- **Severity**: LOW
- **Issue**: The served check description reads "County populations under 75 add up to Georgia's for every group but race_unknown, so the pooled rate of all counties is Georgia's." In 2000-2006 the race mask NULLs a race group's years lost in the masked counties while their populations stay. A pooled county YPLL rate of a race group in those years leaves those counties out, so it is not Georgia's. USAGE, the rate description, limitations and the demographic description all carry the exception; this one does not.
- **Evidence**: White 2003, all causes. Georgia has 360,732 years on 4,944,962 people, rate 7,294.9. County populations sum to 4,944,962, but pooled over rows with years lost the counties give 350,561.5 / 4,769,625 = 7,349.9 (`premature_death_ypll_georgia_rankable.r2.claude_served.log`). In 2010 the pool equals Georgia's 7,418.4.
- **Location**: `_ypll.shared_quality_checks`, the `county_populations_add_to_georgia` `_sum_check`. It is shared with `premature_death_ypll_nchs_rankable`.
- **Suggested fix**: Qualify the clause, e.g. "..., so the pooled rate of all counties is Georgia's, except for a race group in a year the race mask NULLs some county rows". Or drop the pooled-rate clause.

### Fix 2: USAGE says the pooled formula equals the rate "on a single row"
- **Severity**: LOW
- **Issue**: USAGE: "SUM(num_ypll_75) * 100000 / SUM(num_population_under_75) over rows where num_ypll_75 is not NULL is their YPLL rate (pooled_rates), equal to ypll_rate_per_100k on a single row." On the 416,559 rows where OASIS withholds the rate (`-5`, 1-4 deaths), the single-row formula rebuilds the withheld rate. The rate's null_meaning ends "Never recompute a withheld rate from the years", and the limitations say the platform "never recomputes a withheld rate". The same claim was ruled a fix in congenital_syphilis and fetal_deaths (2026-10-30).
- **Evidence**: Contract null_meaning: "(code -5, 416,559 rows, ...)". Example: Appling 2000, all, accidental_smoke_fire_and_flames: 128.5 years, population under 75 16,477, rate NULL (withheld); the single-row formula gives 779.9.
- **Location**: `USAGE` in `transform.py`.
- **Suggested fix**: "..., equal to ypll_rate_per_100k on a single row where OASIS publishes it (never rebuild a withheld rate)", or drop the single-row clause.

### Fix 3: no-population figures predate the race mask
- **Severity**: LOW
- **Issue**: The rate's null_meaning quotes "no residents under 75 in the group (population under 75 of 0) and no year lost ... (our mask, 37,111 rows)". The limitations' `NO_POPULATION_SENTENCE` says "(our mask; the years lost stay 0)". `facts()` counts these before the race mask. After it, 672 of them are race rows in masked county-years whose `num_ypll_75` is NULL, not 0.
- **Evidence**: `served rows population under 75 = 0 and years lost 0 (non-residual): 36439; with years lost NULL (race mask): 672; sum 37111` (`premature_death_ypll_georgia_rankable.r2.claude_served.log`). The rebuild log gives the same 672.
- **Location**: `facts()` (the proof) and `rate_null_meaning()` in `transform.py`. The wording comes from `_ypll.ypll_rate_null_meaning` and `_ypll.NO_POPULATION_SENTENCE`.
- **Suggested fix**: Word the served clause so it holds after the mask, e.g. "(our mask, 37,111 rows; 672 of them race rows the race mask also NULLs, whose years lost are NULL)", and "the years lost stay 0 unless the race mask NULLs them".

## Notes

- **schema_hash**: `96e521cfd729e2ecedd68972e250f5a554019f959e9811d858d08c04890060c6`.
- **Validation**: 22 pass, 0 fail, 0 warnings; 28 contract checks.
- **Coincidence, explained**: the masked rate cells (18,328) equal the deaths
  topic's per rate. In both topics 2,420 masked race rows had no rate before
  the mask. OASIS's `-5` on 1-4 deaths falls on the same rows in both, and
  both topics have 672 population-0 race rows in these county-years (deaths:
  population of all ages; YPLL: population under 75). The rebuild shows the
  18,328 pre-mask rates directly.
- **Optional, not a fix**: an exact seven-group check
  (`_hospital.race_counties_exact_check` in form) holds on all 399
  year-causes and would make the masked-county test exact.
- **Nits**:
  - The cut's "with over 20% unknown race" is shorthand for race or ethnicity
    unknown, mostly unknown ethnicity in 2000-2006; the null_meanings and the
    full sentence say so.
  - `WITHHELD_SENTENCE`'s "the platform adds no suppression of its own" stands
    beside two platform masks, each labelled "our mask"; it is true of
    small-cell suppression.
- **Platform item, not per-topic**: the `pooled_rates` per-N scale
  (`fix-weighted-rate-scale`).
- **Scratch evidence**: `data/_scratch/health/decisions/reviews/premature_death_ypll_georgia_rankable.r2.claude_*`
  (rebuild, prose_regen, checks, served, rawtrace: `.py` + `.log`).
