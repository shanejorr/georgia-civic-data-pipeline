# Data Review: premature_death_ypll_nchs_rankable

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Second-round review after the 2026-10-29 helper pass and the 2026-10-30 decision-3 race mask. The mask landed exactly as stated and nothing else moved:

- I rebuilt all 2,288,000 gold rows (26 years, Georgia and the counties) straight from the raw bronze responses, without the mask and independently of `_dtt` and `_ypll`.
- Every cell of `num_ypll_75`, `ypll_rate_per_100k` and `num_population_under_75` matches, except the mask's cells: 18,200 years-lost cells and 16,456 rate cells. These are exactly the seven race groups' rows in the 52 county-years whose all-cause deaths are more than 20% race_unknown.
- That set equals `deaths_by_cause_nchs_rankable`'s mask and the list the contract carries.
- Only the 2000-2006 county files differ from the pre-mask baselines.

The 2026-10-29 helper-pass items are in place:

- The `-3` reason now names deaths.
- The second dementia move (G31.1) is caveated after the cut.

Two LOW prose fixes, with no gold change:

- The served description of `county_populations_add_to_georgia` still promises that pooling the counties gives Georgia's rate, which is false for race groups in 2000-2006. This is the same fix as in the deaths topic, here in `_ypll.shared_quality_checks`.
- `usage` says the pooled formula equals the rate "on a single row", which rebuilds rates OASIS withholds on 1-4 deaths.

v1 parity: N/A.

## Manifest Verification

Preconditions:

- transform mtime 2026-10-30T05:30:12Z, before the manifest at 05:56:59Z; validation 05:57:00Z: FRESH.
- `_validation.json`: `passed: true`, 22 pass, 0 fail, 0 warning.
- `read_loss`: absent.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| cause | 49 | 49 | 0 | PASS (+ derived `all_other_causes`; enum 50) |
| demographic | 12 | 12 | 0 | PASS (11 gold values + derived `race_unknown`) |

Map review:

- Both maps are byte-for-byte the deaths topic's (`map_used` identical; the cause list is imported from `deaths_by_cause_nchs_rankable.transform`). Each of the 61 entries is semantically right, checked entry by entry in that topic's review.
- `Hispanic` → `hispanic` is the (All Races, Hispanic) cell; each race label → its `Not Hispanic` cell. The rebuild below reproduces every race row from those cells.

Row counts:

- bronze 467,705 decoded rows a year; gold 88,000 a year = 467,705 − 389,305 filtered + 9,600 derived (7,840 race_unknown, 1,760 all_other_causes).
- Parquet total 2,288,000 equals `total_gold`.
- `files_processed` 312 = 26 × (none + 10 race-eth + sex).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography | county_fips (Georgia → NULL) | MAPPED |
| request `Times` | year | MAPPED (`Times` = folder year in all 364 NCHS requests) |
| Race × Ethnicity, Sex | demographic | MAPPED |
| Cause (NCHS Rankable) | cause | MAPPED |
| Years of Potential Life Lost (YPLL) 75 | num_ypll_75 | MAPPED |
| YPLL Rate | ypll_rate_per_100k | MAPPED |
| Population, age-sex and age-race-eth, 17 groups under 75 | num_population_under_75 | MAPPED |
| Deaths | — (check-only: withheld-rate proof and the mask share) | CORRECTLY EXCLUDED (family 1) |
| Death Rate, Age-Adjusted Death Rate, SMR, percents | — | CORRECTLY EXCLUDED |

Contract prose fidelity: no contradiction with the bronze doc (years, codes, per-100,000 scale, race convention).

Mask-era prose:

- `limitations`: lead clause inside the cut, full sentence after it, and `COUNTIES_SENTENCE`.
- `usage`, the rate description, `null_meaning` on both masked columns, and the `demographic` description.
- `num_ypll_75`: "NULL only by the race mask".
- Exception: Fix 1.

## Value-Level Spot Checks

**Full raw rebuild** (`premature_death_ypll_nchs_rankable.r2.claude_rawrebuild.py`, logs `…_rawrebuild.log` and `…_rawrebuild_2007_2025.log`):

- Built from every `mortality_{y}_nchs_c*_{none,race-eth,sex}` response and the `population_{y}_age-sex` / `age-race-eth` responses, with my own decoder:
  - `null` = 0, negative codes → NULL;
  - race_unknown = all − 7 groups; all_other_causes = all − 48;
  - population under 75 = the 17 age groups summed;
  - rate NULL where the population under 75 is 0.
- Joined to gold on the grain with NULL-aware comparison: 0 unmatched rows in all 26 years.
- 2000-2006: the only differing cells are 18,200 `num_ypll_75` and 16,456 `ypll_rate_per_100k` cells. Every one is a bronze value that gold holds as NULL, on a known race group's row of a masked county-year. `num_population_under_75` differs on 0 cells, and is present on all 18,200 masked rows.
- 2007-2025: 0 differing cells in any column.

Named traces (`…_rawtrace.log`):

| # | Trace | Bronze | Gold | Verdict |
|---|---|---|---|---|
| 1 | Global max key metric | `mortality_2004_nchs_c01_race-eth`, (Gwinnett, American Indian or Alaska Native, All NCHS Rankable Causes, Not Hispanic): YPLL 1038, YPLL Rate 80841.121; 36 deaths | 13135 2004 native_american all: 1038.0 / 80841.121 / pop<75 1,284 (1038/1284 × 1e5 = 80,841.1) | MATCH |
| 2 | Global max years lost | `mortality_2021_nchs_c01_none`, (Georgia, All NCHS…): 1,049,324 / 10,319.758 | Georgia 2021 all: 1,049,324.0 / 10,319.758 / 10,168,107. Black 428,301, white 538,190, hispanic 60,963, male 646,049, female 403,275 all match; race_unknown 487.5 | MATCH |
| 3 | Masked county-year (Dade 2001: 56 of 135 deaths unknown, 41.5%) | white 799.5 years / 5610.53; hispanic 8.5 (rate −5); black 6.5 (−5); rest null (0) | all 7 race groups NULL years and rate, pop<75 kept (14,250 / 175 / 100 / 62 / 65 / 4 / 103); all 1,360 / 9214.72, male 861, female 499, race_unknown 545.5 kept | MATCH (mask as specified) |
| 4 | Ordinary 2024 (Fulton, unintentional injuries) | none 11,479.5 / 1116.62; c10 race-eth black 7,099, white 3,071, hispanic 542, asian 507; sex 7,488.5 / 3,991 | identical; all pop<75 1,028,058 (the pin); race_unknown 37.5 | MATCH |

4c, year attribution: `Times` = folder year in all 364 NCHS requests; the helper raises otherwise. PASS.

4d, aggregates: none derived. Georgia is OASIS's row; County Summary equals Georgia on 75,530 checks.

4e, dedup: N/A.

4f, codes: `-5` (229,634 rows, all on 1-4 deaths per `deaths_checks`), `-2` (17) and `-3` (2) → NULL. They are reproduced by the rebuild, which NULLs every negative code.

## Validation Cross-Read

`_validation.json` shows all 22 checks passing, including `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys`. `schema_hash` is `4c3d7f1253b3def3fcb4b061eb394ec567a357ba751ccc30ebee90555e27eac4`; version 1.0.0.

**The mask, verified:**

- Shares:
  - The rebuild measures race_unknown / all on all-cause deaths from the same responses. More than 20% in exactly 52 county-years, all 2000-2006, never Georgia.
  - The 52 pairs listed in the contract's `race_groups_masked_where_race_mostly_unknown` query equal `deaths_by_cause_nchs_rankable`'s NULL-count set exactly (`True`), as `limitations` says ("the death topics' own").
- Cells:
  - The manifest's `masked_values` (num_ypll_75 18,200; ypll_rate 16,456; years 2000-2006) and the `unknown_race_mask` note (52 county-years, 10 counties, 7/9/6/10/7/5/8 by year) equal the rebuild's differences.
  - Years lost NULLs by year: 2,450 / 3,150 / 2,100 / 3,500 / 2,450 / 1,750 / 2,800 for 2000-2006, then 0.
  - The mask hides 70,975 race-group years lost on cause `all`.
- Baselines: `gold_sha_before.txt` = `gold_sha_after_decisions.txt` for this topic (52 files). The current gold differs from them only in `year=2000…2006/counties.parquet`; the states files and all 2007-2025 files are byte-identical.

**Checks after the mask** (`…_checks.log`):

- `counties_add_to_georgia` tests 6,650 race-group × year × cause groups exactly (2007-2025) and skips 2,450 (2000-2006). `race_group_counties_bounded_by_georgia` covers those 2,450 with 0 violations (1,267 with real slack) and is exact on the other 6,650. No check skips every race group.
- `race_groups_add_to_all` tests 205,400 place-year-cause groups and skips 2,600 (52 × 50).
- The two mask checks hold the mask both ways against the listed county-years.
- The table has no deaths, so the list is the run's; the run measures it on OASIS's deaths, documented in the check description.

**Served facts and the cut:**

- `served_facts` runs after the mask: "48% of rows with years lost have no rate", and the highest key metric 80,841.1 (Gwinnett 2004, not masked; no tie at the max).
- Pins (Georgia, Fulton, Appling 2024), top causes, residual spikes, the dementia pins and the race-break and multiracial figures are Georgia rows, which the mask never touches.
- `_truncate_at_sentence(limitations, 500)` returns 487 characters ending "Race groups are NULL in 52 county-years (2000-2006) with over 20% unknown race; small groups' series break before 2015, not trends."

**Helper pass (2026-10-29):**

- `null_meaning` for `-3`: "the group's deaths in the cause exceed its population under 75, the rate's denominator", which names deaths, not years.
- `limitations` carries the G31.1 move: "Few of these deaths were before 75, so years lost barely show it (alzheimers_disease: 2,155.5 years in 2018, 2,302 in 2025)…".

§4b masking audit:

- No-population-under-75 mask: 32,470 rate cells, per year on the manifest, in `null_meaning`.
- Race mask: as above, documented on both columns and in `limitations`.

§15b coverage: complete (rate = years / pop<75, no-population, zero years → rate 0, half-years, residual/race_unknown no rate, populations, causes, races, sexes and counties add up, bounded counties, mask both ways, grid, covid before 2020). The 1-4-deaths rule is proved in the run (`deaths_checks`), since deaths are not in the table.

v1 parity: `N/A — no v1 baseline` (health domain).

## Cross-Era Consistency

There is one request shape per breakdown and no overlap years. The cross-year NULL sweep flags no column.

Georgia's all-cause years lost change smoothly:

- +18.4% in 2020 and +16.8% in 2021 (the COVID years), then −11.8%, −7.1%, −5.7% and −3.7% through 2025.
- No >10× step.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | decoder raises unless values = rows × measures |
| Era routing | PASS | one shape per breakdown; 312 responses |
| Filter logic | PASS | summary / non-platform / duplicate rows recorded with reasons |
| Normalization completeness | PASS | identical maps to the deaths topic, 0 unmapped |
| `strict=False` casts | PASS | none affecting values |
| Dedup | PASS | documented no-op, collision guard first |
| Year extraction | PASS | request `Times` checked against the folder |
| Race mask (decision 3) | PASS | measured on deaths, same 52 county-years as the deaths topics, exact cells |
| Served prose | FLAG | Fix 1 (check description), Fix 2 (`usage` single-row claim) |

## Required Fixes

### Fix 1: `county_populations_add_to_georgia` still says pooling the counties gives Georgia's rate
- **Severity**: LOW
- **Issue**: The served description reads "County populations under 75 add up to Georgia's for every group but race_unknown, so the pooled rate of all counties is Georgia's." Under the race mask, a race group's county years lost are NULL in 52 county-years of 2000-2006 while the populations under 75 stay. A race group's YPLL rate pooled over the counties is then not Georgia's in those years, whether pooled over the rows with years lost (as `usage` and `pooled_rates` instruct) or naively. The hospital topics already limit the same clause to all, male and female.
- **Evidence**: 2003, cause `all` (executed, `premature_death_ypll_nchs_rankable.r2.claude_checks.log`):
  - white: Georgia 7,294.94 per 100k under 75; pooled over county rows with years lost 7,349.88; naive 7,089.27.
  - black: 10,843.22 / 10,878.48 / 10,757.87.
  - all: 8,298.94 in every form.
- **Location**: `shared_quality_checks()` in `src/etl/health/oasis/_ypll.py` (the `_sum_check("county_populations_add_to_georgia", …)` call), which both YPLL topics share.
- **Suggested fix**: "County populations under 75 add up to Georgia's for every group but race_unknown (the race mask keeps them), so the pooled rate of all counties is Georgia's for all, male and female." No gold change. One edit covers `premature_death_ypll_georgia_rankable` too.

### Fix 2: `usage` says the pooled formula equals the YPLL rate "on a single row", which rebuilds rates OASIS withholds
- **Severity**: LOW
- **Issue**: `usage` says "SUM(num_ypll_75) * 100000 / SUM(num_population_under_75) over rows where num_ypll_75 is not NULL is their YPLL rate (pooled_rates), equal to ypll_rate_per_100k on a single row." OASIS withholds the rate wherever the place and group had 1-4 deaths in the cause, and gold keeps it NULL. Applied to that one row, the formula produces the withheld rate. That contradicts the same contract's `null_meaning` ("Never recompute a withheld rate from the years") and `limitations` ("never recomputes a withheld rate"). The orchestrator ruled the same way on congenital_syphilis (drop the single-row claim; pooling across places stays legitimate). Codex's Fix 1 raises the same eligibility point, together with the scale.
- **Evidence**:
  - 161,775 rows of published groups and causes have years lost, a population under 75 and a NULL rate (executed).
  - Example, Columbia (13073) 2013 black septicemia: 76.5 years, population under 75 20,449. Bronze `YPLL Rate` is −5 and gold's is NULL, but the formula on that row returns 374.1.
- **Location**: `USAGE` in `src/etl/health/oasis/premature_death_ypll_nchs_rankable/transform.py`.
- **Suggested fix**: Drop ", equal to ypll_rate_per_100k on a single row", or say "equal to ypll_rate_per_100k wherever OASIS publishes it; never use it to fill a rate OASIS withholds". Prose only, no gold change. The same sentence is in `premature_death_ypll_georgia_rankable`. The MCP `weighted_rate` guard against pooling a single withheld row is the separate platform item.

## NEEDS_JUDGMENT

### Judgment Call 1: "the platform adds no suppression of its own" beside a mask that NULLs years lost
- **Severity if confirmed**: LOW
- **Suspicion**: `yp.WITHHELD_SENTENCE` in `limitations` says OASIS publishes every YPLL figure, and that "the platform adds no suppression of its own". The race mask now NULLs 18,200 years-lost cells.
- **Evidence available**:
  - The same `limitations` names the race mask "our mask" inside the cut and after it.
  - `num_ypll_75`'s description says "NULL only by the race mask".
  - OASIS codes no YPLL value, so a NULL value has one meaning.
- **Why uncertain**: "suppression" reads as small-cell disclosure control, which the mask is not; the deaths topic carries the same sentence through `rt.SUPPRESSION_SENTENCE`.
- **Location**: `WITHHELD_SENTENCE` in `src/etl/health/oasis/_ypll.py`.
- **If confirmed, suggested fix**: "adds no small-cell suppression of its own (its masks are named below)", in both YPLL topics.

## Notes

- schema_hash `4c3d7f1253b3def3fcb4b061eb394ec567a357ba751ccc30ebee90555e27eac4`; validation 22 pass, 0 fail, 0 warning; 2,288,000 rows.
- No pre-mask YPLL snapshot exists. The raw rebuild stands in for it, and is stronger: every cell checked against bronze, in all 26 years.
- Sibling lessons:
  - "Counties add up to Georgia" is qualified in `limitations` (`COUNTIES_SENTENCE`), the `demographic` description and `usage`; the only exception is Fix 1.
  - Served facts follow the mask.
  - No check skips every race group.
- Nits: `served_facts` sorts the highest rate without a tie-break (no tie today); `files_processed` omits the population responses (lineage only).
- Known platform item, not a topic fix: unscaled `pooled_rates` per-N (`fix-weighted-rate-scale`).
- Scratch: `data/_scratch/health/decisions/reviews/premature_death_ypll_nchs_rankable.r2.claude_*`.
