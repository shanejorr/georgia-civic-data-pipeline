# Data Review: fetal_deaths

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The data is right, and the two-event rule landed exactly as stated. I rebuilt the pre-mask gold with the transform's own reader (`T.build_gold`). Exported to a scratch shadow, it is byte-identical to the pre-decision baseline on 52 of 52 files (`gold_sha_before.txt`), so nothing upstream of the mask moved. An independent integer-exact two-event mask (5 × unknown > total on each event) applied to that rebuild gives 0 cell differences against current gold in every column.

That mask covers 399 place-years:
- 328 on the fetal-death share and 97 on the live-birth share, 26 of them on both;
- 71 masked on births alone, which keep their fetal deaths (28 of them with none);
- 122 counties, 2000-2025, never Georgia.

The 97 equal the births topic's masked county-years exactly (0 differences either way). Against the previous rule ("all three NULL where either share"), only 497 cells changed: `num_fetal_deaths` on the 71 births-only place-years × 7 groups, 2000-2012. That restores 134 fetal deaths and 435 zeros. No denominator or rate cell changed.

Both earlier Claude fixes are in place: the births-half check, and the qualified add-up and pooling prose. Three LOW fixes remain:
- the county add-up checks test race groups in only 7 of 182 group-years;
- the rate's pooling formula is unqualified, and the two-event rule makes naive pooling wrong;
- USAGE still says the pooled formula "equals the rate on a single row", which invites rebuilding withheld 1-4 rates.

v1 parity: N/A (health domain).

## Manifest Verification

Preconditions:
- Transform mtime 2026-10-30T05:26:37Z ≤ manifest `generated_at` 05:27:03.97Z ≤ validation 05:27:04.18Z: FRESH.
- `_validation.json` `passed: true`; all 22 checks pass, no warnings.
- `read_loss`: section absent (0 events).
- Bronze freshness: PASS on both directories (219 + 271 checksums, no unanalyzed files).

| column | entries | bronze seen | unmapped | status |
|--------|--------:|------------:|---------:|--------|
| demographic | 9 | 9 | 0 | PASS |
| mother_age | 10 | 10 | 0 | PASS |

**demographic** (race × ethnicity cells; re-verified in the raw traces below):

| bronze | gold | correct? |
|---|---|---|
| All Races × All Ethnicities | all | yes (Georgia 2002: 1,296 = the `none` request's 1,296) |
| All Races × Hispanic | hispanic | yes (any race) |
| White × Not Hispanic | white | yes |
| Black or African-American × Not Hispanic | black | yes |
| Asian × Not Hispanic | asian | yes (split; NHPI has its own row) |
| American Indian or Alaska Native × Not Hispanic | native_american | yes |
| Native Hawaiian or Other Pacific Islander × Not Hispanic | pacific_islander | yes |
| Multiracial × Not Hispanic | multiracial | yes |
| (residual) | race_unknown | yes: all minus the seven (Georgia 2002: 132 = 1,296 − 1,164) |

**mother_age**:
- All Mothers Reproductive → all;
- 10 - 14 … 40 - 44 → 10_14 … 40_44;
- 45 - 55 → 45_55.

All correct. `gold_values_produced` equals the contract enums.

**2e Asian/PI: PASS (split convention).** `pacific_islander` is produced from bronze's own "Native Hawaiian or Other Pacific Islander" row. **2f: PASS (single convention)**: there is no `asian_pacific_islander`.

**Row counts.** Manifest: bronze 238,602 decoded rows, gold 74,880, `total_filtered` 163,722. Every year has 9,177 decoded rows and 2,880 gold rows (160 places × 18), the same expansion in all 26 years. The explicit filtered reasons are:
- summary rows: 59,722;
- race × ethnicity cells that are not platform groups: 99,840;
- `all` rows duplicating the `none` request: 8,320.

They total 167,882. Bronze 238,602 − 167,882 + 4,160 derived `race_unknown` rows (160 × 26) = 74,880. The actual parquet rows are 74,880, equal to `total_gold`.

## Column Coverage

| bronze | gold | status |
|---|---|---|
| request `Times` | year | MAPPED |
| Geography | county_fips (Georgia → NULL) | MAPPED |
| Race × Ethnicity | demographic | MAPPED |
| Age (mother's) | mother_age | MAPPED |
| Fetal Deaths >= 20 Weeks Gestation | num_fetal_deaths | MAPPED |
| Fetal Mortality Rate | fetal_death_rate_per_1k | MAPPED |
| dtt_birth Births + fetal deaths | num_live_births_and_fetal_deaths | MAPPED (our sum; reproduces every published rate) |
| SES Vulnerability | — | CORRECTLY EXCLUDED (no SES category) |

**Contract prose fidelity** (current contract, after the fix pass):
- The lead inside Data Talk's cut is 495 characters (`_truncate_at_sentence`) and now names both events: "race-group rates are NULL where over 20% of fetal deaths or births lack it (our mask)". The "OASIS withholds rates on 1-4 fetal deaths" sentence still fits inside the cut.
- The mask sentence's figures were re-derived independently: 399, 2000-2025, 122 counties, 44 from 2013, never Georgia, 328 / 97 / 71.
- Null meanings: fetal deaths "328 place-years"; denominator and rate "399 place-years". The add-up sentences are qualified in `limitations`, `bh.RACE_SENTENCE`, the `demographic` description and the county-denominator check description.
- "78% of rows with at least one fetal death have no rate": 14,457 of 18,449. The parenthetical "(1-4 fetal deaths …)" now also covers 5 rows with 5+ fetal deaths whose rate the births mask NULLs (for example Coweta 2009 white, 8). That is a nit, in Notes.
- The pooling prose has two LOW gaps (Fixes 2 and 3).

## Value-Level Spot Checks

All traces use the independent raw decoder (`gzip` + `json`, my own label map; `fetal_deaths.r2.claude_rawcheck.py`).

**Extremes** (unchanged by the mask; rate cells are equal to the r1-rule reconstruction on every row):
- Highest rate of any row, Appling 2002 30_34: bronze fd `6`, den 38, rate cell `157.89473684210526`; gold 6 / 38 / 157.894737. MATCH.
- Highest count, Georgia 2002 all: bronze `1296`, rate `9.629888320045177`, den 134,581; gold equal. Georgia 2002's race rows (black 609 / 42,275 / 14.405677; race_unknown 132) also MATCH.

**The two-event rule, from raw bronze:**

| place-year | fetal-death share | live-birth share | expected | gold |
|---|---|---|---|---|
| Coweta 2009 (births only) | 2/15 = 13.3% | 376/1,708 = 22.0% | race groups keep fd; den and rate NULL | white fd 8, den NULL, rate NULL (bronze 8 / 940 / 8.5106); black 4 / NULL / NULL. MATCH |
| Tift 2009 (births only) | 0/6 | 492/660 = 74.5% | same | black fd 4, den NULL; hispanic 1, white 1. MATCH |
| Quitman 2000 (births only, no fetal deaths) | none (0/0) | 13/49 = 26.5% | zeros stay; den NULL | every group fd 0, den NULL, rate NULL. MATCH |
| Gwinnett 2004 (fetal deaths only) | 28/122 = 23.0% | 313/12,971 = 2.4% | all three NULL | black was 32 / 2,457 / 13.024; gold NULL / NULL / NULL. MATCH |
| Berrien 2011 (both) | 3/3 | 90/212 = 42.5% | all three NULL | every group NULL (bronze zeros). MATCH |
| Gwinnett 2008 (edge) | 16/80 = exactly 20.0% | 477/13,695 = 3.5% | kept (rule is "above 20%") | black 25 / 2,313 / 10.808474. MATCH |

Every trace keeps its all, race_unknown and mother's-age rows (for example Coweta 2009: all 15 / 1,723 / 8.7057; 20_24 5 / 441 / 11.3379). Across gold, 34 place-years sit at exactly 20% on fetal deaths and all are kept; 0 sit at exactly 20% on births.

**Suppression (4f).** `-5` → NULL: Coweta 2009 18_19, bronze fd `3`, rate `-5`; gold 3 / 112 / NULL. The no-deliveries mask: Quitman 2000 10_14, den 0, bronze rate `0`; gold 0 / 0 / NULL. MATCH.

4c sentinel year: N/A (the year comes from the request `Times`). 4d aggregates: see Fix 1 (the bounded form holds on every group-year). 4e dedup: N/A (each key is built once).

## Validation Cross-Read

- `_validation.json`: passed. `contract_parquet_schema`, `contract_quality_sql` (28 checks), `grain_uniqueness` and `foreign_keys` pass (159 counties and 9 demographics resolve).
- `schema_hash` is `ea6c4884cee1384f86b19acae4306db98b890e162170025c706d495413d81f87`, unchanged from before the fix pass (`c26f535f^`). The version stays 1.0.0. The only contract additions are the quality checks `fetal_deaths_null_only_where_mostly_unknown` and `race_groups_masked_where_births_mostly_unknown`.

**§4b masking audit.**
- No-deliveries mask: recorded per year (14,576 total), stated in the rate's `null_meaning`, and enforced by `no_rate_without_deliveries`.
- Race mask, five manifest events:
  - fetal-death share: fd 2,296, den 2,296 and rate 1,282;
  - births share: den 497 and rate 255.
  - These total fd 2,296, den 2,793 and rate 1,537, equal to my independent expected counts.
  - `race_mask` note: 399 / 328 / 97 / 26 / 71 / 28, 122 counties, `georgia_years` [].
- Enforcement:
  - The fetal-death half both ways: `race_groups_masked_where_race_mostly_unknown` and its converse `fetal_deaths_null_only_where_mostly_unknown`.
  - The births half: `race_groups_masked_where_births_mostly_unknown`. It has teeth: 8 unmasked place-years sit at a births share in (18%, 20%].
  - All-or-none: `race_groups_masked_together`, which also enforces fd NULL only with the denominator and the rate NULL with it.
  - The converse of the births half (a denominator NULL only where births are over 20% unknown) cannot be tested on gold, because the masked groups' births are gone. All-or-none is the available bound. Acceptable.

**§15b coverage.** Fix 1: the county add-up checks are nearly vacuous for race groups.

**v1 parity**: N/A, no v1 baseline (health).

**Nothing else moved.**
- Current gold vs the after-decisions baseline: identical on 39 of 52 files. The 13 that differ are exactly the county files of 2000-2012, the births-only years.
- vs the pre-decision baseline: only the 2000-2023 and 2025 county files differ (no state file, and not 2024, which has no masked place-year).
- Cell level: pre-mask rebuild + independent rule = gold (0 diffs).

## Cross-Era Consistency

There are no overlap years. Georgia's all-ages rate changes by at most 15% between adjacent years; the largest fall is 2008, the pinned gestational-age break (8.49 → 7.37). The cross-year NULL sweep flags no column. The mask lies in 2000-2012 (355 place-years) plus 0-7 a year since (none in 2024). The births-share part is 2000-2012 only.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | both measures and the births are carried; SES documented |
| era routing | PASS | pre-mask rebuild byte-identical to the baseline |
| filter logic | PASS | every filtered row is reasoned on the manifest |
| normalization maps | PASS | 9 + 10 entries, 0 unmapped |
| `strict=False` casts | PASS | counts proved whole before the cast |
| dedup | N/A | each key is built once |
| year extraction | PASS | `Times` |
| shares computed once, before either mask | PASS | `race_unknown_shares` runs on unmasked gold; the births mask cannot read fd-masked rows |
| float threshold (`> 0.20`) | PASS | equals the integer rule on every place-year (0 cell diffs) |
| race-group county add-up checks nearly vacuous | LOW | Fix 1 |
| pooling prose | LOW | Fixes 2 and 3 |

## Required Fixes

### Fix 1: The county add-up checks test race groups in only 7 of 182 group-years
- **Severity**: LOW
- **Issue**: `counties_add_to_georgia` (fetal deaths) and `county_denominators_add_to_georgia` skip a (year, demographic) group whenever any county's value is NULL. The race mask NULLs some county in every year but 2024, so only 2024's seven race groups are tested exactly. A county-level race error in 2000-2023 or 2025 would pass both checks. The death topics already carry the bounded form (`race_group_counties_bounded_by_georgia`).
- **Evidence**: race group-years: 182. Tested exactly with no masked county: 7, for both fetal deaths and the denominator, with 0 failures. The bounded form for fetal deaths is 0 ≤ Georgia − unmasked counties ≤ the masked counties' known-race fetal deaths (all − race_unknown, both kept). It holds on all 175 other group-years (0 failures). For the denominator, Georgia − unmasked counties ≥ 0 on all 182.
- **Location**: `_counties_add_up` and its two uses in `quality_checks()`, `src/etl/health/oasis/fetal_deaths/transform.py`.
- **Suggested fix**: author a `race_group_counties_bounded_by_georgia` check on `num_fetal_deaths` with the bound above, mirroring the death topics. Optionally add a lower-bound check (≥ 0) on the denominator.

### Fix 2: The rate's pooling formula omits "over rows where both counts are published"; since the two-event rule, naive pooling overstates race-group rates
- **Severity**: LOW
- **Issue**: the `fetal_death_rate_per_1k` description says "Combine places as SUM(num_fetal_deaths) * 1000 / SUM(num_live_births_and_fetal_deaths)". Since the two-event rule, 497 race-group rows (the 71 births-only place-years) carry fetal deaths (134 in all) but no denominator. A SUM over a race group's counties therefore adds fetal deaths to the numerator whose births are missing from the denominator. USAGE does say "For a race group pool only rows with a denominator", and MCP `weighted_rate` pools only rows carrying both parts. The served column description, read alone, gives the wrong recipe.
- **Evidence**: across all counties, mother_age = 'all', naive vs both-published pooling: 2009 black 12.20 vs 11.77 per 1,000 (+16 fetal deaths); 2009 white 5.26 vs 4.84 (+19); 2008 white 4.76 vs 4.43; 2008 black 12.02 vs 11.70.
- **Location**: `column_specs()` (the `RATE` description), `src/etl/health/oasis/fetal_deaths/transform.py`.
- **Suggested fix**: "Combine places as SUM(num_fetal_deaths) * 1000 / SUM(num_live_births_and_fetal_deaths) over rows where both are published (the race mask NULLs a race group's denominator, and sometimes its fetal deaths)."

### Fix 3: USAGE says the pooled formula "equals the rate on a single row"
- **Severity**: LOW
- **Issue**: USAGE reads "SUM(num_fetal_deaths) * 1000 / SUM(num_live_births_and_fetal_deaths) within one group, which equals fetal_death_rate_per_1k on a single row". On the 14,837 rows where OASIS withholds the rate (`-5`, 1-4 fetal deaths), that formula rebuilds the withheld rate. The rate's `null_meaning` says "Never recompute a withheld rate from the counts", and `limitations` says the platform never does. In the sibling `congenital_syphilis` topic, the same claim was ruled a fix and dropped (Codex MEDIUM, 2026-10-30). The hospital siblings say "where OASIS publishes it".
- **Evidence**: contract `description.usage`, quoted above; rate `null_meaning` "(code -5, 14,837 rows) … Never recompute a withheld rate from the counts."
- **Location**: `USAGE`, `src/etl/health/oasis/fetal_deaths/transform.py`.
- **Suggested fix**: drop "which equals fetal_death_rate_per_1k on a single row", or say "equal to it on a single row where OASIS publishes it; never for a withheld rate".

## Notes

- **Nits (optional)**:
  - The `limitations` parenthetical "(1-4 fetal deaths in small counties and groups)" after "78% … have no rate" now also covers 5 rows with 5+ fetal deaths whose rate the births mask NULLs.
  - "the platform adds no suppression of its own" could say "no disclosure suppression" as `congenital_syphilis` now does, since the race mask NULLs 2,296 published counts (it is our mask, described as such elsewhere).
- **The earlier review's fixes are in place**:
  - Fix 1: `race_groups_masked_where_births_mostly_unknown`.
  - Fix 2: the qualified add-up prose in `limitations`, `bh.RACE_SENTENCE`, the `demographic` description, USAGE and the check descriptions, and a lead that names both events within the cut.
  - The earlier Codex and Kimi reviews had no fixes.
- **Ledger rulings checked**:
  - Two-event rule: fd by its own share, zeros kept, births by the births topic's share, the denominator by either, the rate with the denominator. Verified cell-exact.
  - Fetal's denominator NULL when either share triggers: verified.
- **Probe files**, under `data/_scratch/health/decisions/reviews/`:
  - `fetal_deaths.r2.claude_probe.py` and `.log`: pre-mask rebuild, shadow hash (deleted after), independent rule, cell diff, births-topic set comparison, r1→r2 delta;
  - `fetal_deaths.r2.claude_rawcheck.py` and `.log`: raw traces;
  - `fetal_deaths.r2.claude_over.csv`: the 399 place-years with both shares;
  - `fetal_deaths.r2.claude_sha_current.txt`: current gold hashes.
- schema_hash `ea6c4884cee1384f86b19acae4306db98b890e162170025c706d495413d81f87`; contract version 1.0.0; 74,880 rows; validation all pass.
