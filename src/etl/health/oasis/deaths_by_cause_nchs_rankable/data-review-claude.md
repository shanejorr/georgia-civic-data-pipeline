# Data Review: deaths_by_cause_nchs_rankable

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Second-round review after the 2026-10-29 helper pass and the 2026-10-30 decision-3 race mask. The mask landed exactly as stated and nothing else moved:

- Against the pre-mask snapshot, which is byte-identical to `gold_sha_before.txt` and `gold_sha_after_decisions.txt` (those two baselines are equal for this topic), only the seven 2000-2006 county files differ.
- Every change in those files is a non-NULL to NULL change on a known race group's row in one of the 52 county-years.
- The 52 county-years equal the set recomputed from raw bronze, with Georgia never masked.
- Populations, the `all`, sex and `race_unknown` rows, Georgia, and every 2007-2025 file are unchanged.

The value traces from bronze to gold all match, including extremes, a masked county-year, the exact-20% boundary and the rate codes. The data-talk cut carries the mask clause. Two LOW prose fixes remain, with no gold change:

- A served quality-check description still promises that pooling the counties gives Georgia's crude rate, which is false for race groups in 2000-2006.
- `usage` says the pooled formula equals the crude rate "on a single row", which rebuilds rates OASIS withholds on 1-4 deaths.

v1 parity: N/A, no v1 baseline for health.

## Manifest Verification

Preconditions:

- transform mtime 2026-10-30T05:21:37Z, before the manifest at 05:37:14Z; validation 05:37:14.86Z: FRESH.
- `_validation.json`: `passed: true`, 22 pass, 0 fail, 0 warning.
- `read_loss`: absent (0 events).

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| cause | 49 | 49 | 0 | PASS (+ derived `all_other_causes`; contract enum 50 = 49 + residual) |
| demographic | 12 | 12 | 0 | PASS (11 gold values + derived `race_unknown`) |

**cause** (all 49 entries checked against OASIS's NCHS list):

- Each OASIS label maps to its own short NCHS name: `All NCHS Rankable Causes` → `all`, `Septicemia` → `septicemia`, … `Legal Intervention` → `legal_intervention`.
- Glossed codes are correct. `Intentional Self-Harm (Suicide)` → `suicide`, `Assault (Homicide)` → `homicide`, `Certain Conditions Originating in the Perinatal Period` → `perinatal_conditions`, `In Situ Neoplasms, Benign Neoplasms and Neoplasms of Uncertain or Unknown Behavior` → `in_situ_benign_and_uncertain_neoplasms`, `Essential (Primary) Hypertension and Hypertensive Renal Disease` → `hypertension_and_hypertensive_renal_disease`.
- No entry is semantically wrong.

**demographic** (all 12 checked):

- `All Races`/`All Sexes` → `all`; `Hispanic` → `hispanic`, the (All Races, Hispanic) cell; `Male` → `male`; `Female` → `female`.
- `White` / `Black or African-American` / `Asian` / `American Indian or Alaska Native` / `Native Hawaiian or Other Pacific Islander` / `Multiracial` → the non-Hispanic groups.
- `Race Unknown` → `race_unknown`, our residual.
- Traces below confirm each race label is read from its `Not Hispanic` cell, for example (`Walker`, `White`, …, `Not Hispanic`) → `white`.

Row counts:

- bronze 467,705 decoded rows a year; gold 88,000 a year = 160 places × 11 groups × 50 causes.
- 389,305 explicitly filtered rows a year: summary rows, non-platform race × ethnicity cells, duplicate totals.
- 9,600 derived rows a year: 7,840 `race_unknown` and 1,760 `all_other_causes`. 467,705 − 389,305 + 9,600 = 88,000 in all 26 years.
- Parquet total 2,288,000 equals the manifest's `total_gold`.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography | county_fips (Georgia → NULL) | MAPPED |
| request `Times` | year | MAPPED (364 NCHS requests: `Times` = folder year in all) |
| Race × Ethnicity, Sex | demographic | MAPPED |
| Cause (NCHS Rankable) | cause | MAPPED |
| Deaths | num_deaths | MAPPED |
| Death Rate | death_rate_per_100k | MAPPED |
| Age-Adjusted Death Rate | age_adjusted_death_rate_per_100k | MAPPED |
| Population (dtt_population) | num_population | MAPPED |
| YPLL 75, YPLL Rate | (premature_death_ypll_* topics) | CORRECTLY EXCLUDED (family 2) |
| SMR Significance, Percent by Cause, Percent Within State | — | CORRECTLY EXCLUDED (flag / computable) |
| SES Vulnerability, Age | — | CORRECTLY EXCLUDED (decided 2026-10-27) |

Contract prose fidelity: no contradiction with the bronze doc on year range, codes, rate scale or race convention. The doc lists 0 coded `Deaths` cells, which backs "OASIS publishes every count".

Mask-era prose:

- `limitations` (inside and after the cut), `usage`, the crude-rate description, `null_meaning` on all three metrics and the `demographic` description all carry the mask exception.
- Exception, Fix 1: the description of `county_populations_add_to_georgia`.

## Value-Level Spot Checks

All traces decode raw `*.json.gz` with their `*.request.json` independently of `_dtt` (`deaths_by_cause_nchs_rankable.r2.claude_rawtrace.py`; log beside it).

| # | Trace | Bronze (file, row, value) | Gold | Verdict |
|---|---|---|---|---|
| 1 | Global max key metric | `mortality_2008_nchs_c01_race-eth`, (Tattnall, Multiracial, All NCHS Rankable Causes, Not Hispanic): Deaths 8, Death Rate 4040.40, AA 7871.982; pop 198 | 13267 2008 multiracial all: 8 / 4040.40 / 7871.982 / 198 | MATCH |
| 2 | Global max crude rate | `mortality_2020_nchs_c01_race-eth`, (Glascock, Black…, Not Hispanic): 8 / 4081.63 / 3432.35; pop 196 | 13125 2020 black: same | MATCH |
| 3 | Global max count | `mortality_2021_nchs_c01_none`, (Georgia, All NCHS Rankable Causes): 112,353 / 1040.98 / 969.62; pop 10,793,038 | Georgia 2021 all all: same. Black 33,273, white 73,945, hispanic 3,119, race_unknown 28, male 58,800, female 53,553: all match | MATCH |
| 4 | Masked county-year (Walker 2002, all causes) | none: 684. race-eth: white 517, black 23, asian 1, hispanic/NA/PI/multiracial null (0). Residual 684 − 541 = 143 (20.9%) | all 684 kept; race_unknown 143 kept; male 322 and female 362 kept with rates; all seven race groups NULL count and both rates; populations 58,766 / 2,485 / 223 / 675 / 176 / 11 / 505 kept | MATCH (mask as specified) |
| 4b | Walker 2002, diseases_of_heart | c06 race-eth: white 178, black 14; all 230; residual 38 | race groups NULL; all 230, race_unknown 38, male 107 kept | MATCH |
| 5 | Exact-20% boundary (Camden 2000) | all 195, residual 39 (20.0%, not above) | white 113 / 351.74 / 788.49, black 43, zeros for the rest: published | MATCH (kept, rule is "above 20%") |
| 6 | Ordinary 2024 (Cobb, heart) | none 982 / 124.48 / 118.22; hispanic 38, white 709, black 209, asian 19, NA 2 (rates −5), PI null, multiracial 5; male 518, female 464 | identical; NA 2 deaths rates NULL; PI 0 / 0.0 / 0.0 (pop 333) | MATCH |
| 7 | Ordinary 2013 (Columbia, septicemia) | all 21; white 17; black 4 (rates −5); hispanic null | identical; black 4 rates NULL; hispanic 0 / 0.0 / 0.0 | MATCH |
| 8 | Code −2 on AA, crude published | 2024 (Camden, Asian, all, Not Hispanic): Deaths 6, Death Rate 619.195, AA −2 | 6 / 619.195 / NULL, pop 969 | MATCH |
| 9 | Code −3 on AA | 2015 (Clayton, American Indian…, all, Not Hispanic): Deaths 2, rate −5, AA −3 | 2 / NULL / NULL, pop 581 | MATCH |

Risk 3, sentinel year attribution: year comes from the request's `Times`, which the helper checks equals the folder year (`_rate_topic` line 579). All 364 NCHS requests agree. PASS.

Risk 4, derived aggregates: none derived. The state row is OASIS's own `Georgia` row; County Summary equals Georgia on 75,530 checks (manifest `summary_row_checks`).

Risk 5, dedup tie-break: N/A, as each key is built once.

4f, suppression: `-5` (traces 6 and 7), `-2` (8) and `-3` (9) each become NULL.

## Validation Cross-Read

`_validation.json` shows all 22 checks passing, including `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` (159 counties and 11 demographics resolve). `schema_hash` is `bc57cdc8648a8c2ecfecb056f01c13b160292dee2eed75281286da243fc44694`, unchanged by the mask commit: only `required: true → false` on `num_deaths` moved.

**The mask, verified** (`deaths_by_cause_nchs_rankable.r2.claude_maskdiff.py`, `…_rawshares.py`):

- Current vs pre-mask gold, 2000-2006 counties, 612,150 rows each, all keys matched:
  - `num_deaths` changed on 18,200 rows (52 × 7 × 50).
  - Each rate changed on 16,456 rows: the race rows that had a rate; `all_other_causes` never has one.
  - Every change is non-NULL to NULL, on a known race group, in one of the 52 county-years.
  - `num_population` changed on 0 rows. The all, sex and race_unknown rows of masked county-years changed on 0 rows.
- The 52 county-years:
  - Recomputed from raw bronze (`race_unknown` = All Races/All Ethnicities − Hispanic − six non-Hispanic races on `All NCHS Rankable Causes`), 26 years × 160 places, they equal gold's NULL set exactly.
  - They are 10 counties (Camden, Catoosa, Charlton, Clay, Dade, Early, Echols, Quitman, Seminole, Walker), 2000-2006, and never Georgia.
  - Georgia's own share is at most 3.0%; the highest share since 2007 is 8.0% (Charlton 2011).
  - Lowest masked share: 20.4% (Seminole 2003, 22/108). Highest kept: exactly 20.0% (Camden 2000, 39/195).
  - Smallest masked total: 26 deaths (Echols 2003).
- The mask hides 8,620 race-group deaths on cause `all` in those county-years.
- The manifest records it: `masked_values` num_deaths 18,200 and each rate 16,456, years 2000-2006, with reason; `unknown_race_mask` note 52 / 10 counties / by year 7, 9, 6, 10, 7, 5, 8. These match the diff exactly.
- Range guard: rates `>= 0`, counts `>= 0`.

**Checks after the mask** (DuckDB over gold, `…_checks.py`):

- `counties_add_to_georgia` tests 6,650 race-group × year × cause groups (2007-2025) exactly and skips 2,450 (2000-2006). `race_group_counties_bounded_by_georgia` covers all 2,450 with 0 violations, with real slack in 1,477 of them, and is exact on the other 6,650. No check skips every race group.
- `race_groups_add_to_all` tests 205,400 place-year-cause groups and skips 2,600 (52 × 50).
- `causes_add_to_all` runs on the rows with a count: a masked race group drops out whole, and a partial mask would fail `n <> 49`.
- The two mask checks hold the mask both ways: no race figure above 20%, and `num_deaths` NULL nowhere else.
- The populations checks are untouched and still exact.

**Served facts and the cut:**

- `served_facts` runs after the mask: the 56% "no age-adjusted rate" share, and the highest key metric 7,872.0 (Tattnall 2008, not masked, and no tie at the max).
- The pins (Georgia, Cobb) and the race-break figures are Georgia rows, which the mask never touches.
- `_truncate_at_sentence(limitations, 500)` returns 486 characters ending "Race groups are NULL in 52 county-years (2000-2006) with over 20% unknown race; small groups' series break before 2015, not trends." The mask is inside the cut.

§4b masking audit:

- No-population mask: 29,922 cells per rate, by year, documented in `null_meaning`.
- Race mask: as above, documented in all three `null_meaning`s and in `limitations`.
- Both are recorded on the manifest.

§15b coverage: complete for the topic's invariants (crude = count/pop, 1-4 withheld, zero→0, no-population, residual/race_unknown no rate, population same on every cause, causes, races and sexes add to all, population partitions, counties add up and bounded, both mask directions, full grid, covid before 2020).

v1 parity: `N/A — no v1 baseline` (health domain).

## Cross-Era Consistency

There is one request shape per breakdown and no overlap years. The cross-year NULL sweep flags no column (no ~100%-NULL year).

`num_deaths` NULLs by year are 2,450 / 3,150 / 2,100 / 3,500 / 2,450 / 1,750 / 2,800 for 2000-2006 (= 350 × masked county-years) and 0 from 2007.

Georgia's all-cause deaths change smoothly year to year:

- +20.4% in 2020 and +9.0% in 2021 (COVID), then −8.8% in 2022 and −5.6% in 2023.
- No >10× step, and no revert pattern outside those years.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | decoder raises unless values = rows × measures; measures checked |
| Era routing | PASS | one shape per breakdown; files_processed 312 = 26 × (none + 10 race-eth + sex) |
| Filter logic | PASS | summary / non-platform / duplicate rows recorded as filtered, reasons on manifest |
| Normalization completeness | PASS | 49 + 12 entries, 0 unmapped |
| `strict=False` casts | PASS | none affecting values (negative-value guard after decode) |
| Dedup | PASS | documented no-op, collision guard first |
| Year extraction | PASS | request `Times`, checked against folder |
| Race mask (decision 3) | PASS | exact set, exact cells, applied after pins and before served facts |
| Served prose | FLAG | Fix 1 (check description), Fix 2 (`usage` single-row claim) |

## Required Fixes

### Fix 1: `county_populations_add_to_georgia` still says pooling the counties gives Georgia's crude rate
- **Severity**: LOW
- **Issue**: The served description of the quality check `county_populations_add_to_georgia` reads "County populations add up to Georgia's for every group but race_unknown, so the pooled crude rate of all counties is Georgia's". Under the race mask, race groups' county deaths are NULL in 52 county-years of 2000-2006 while their populations stay. The pooled crude rate of all counties is then not Georgia's for any race group in those years, whether the pool runs over the rows with a count (as `usage` and `pooled_rates` instruct) or naively. The sibling hospital topics already limit this clause (0d2a2f20).
- **Evidence**: 2003, cause `all` (executed, `deaths_by_cause_nchs_rankable.r2.claude_checks.log`):
  - white: Georgia 874.60 per 100k; pooled over county rows with a count 882.20; naive SUM/SUM over all county rows 850.97.
  - black: 697.95 / 699.17 / 691.31.
  - all: 769.32 in every form.
  - The contract text (contracts/health/deaths_by_cause_nchs_rankable.odcs.yaml, quality `county_populations_add_to_georgia`): "…so the pooled crude rate of all counties is Georgia's."
- **Location**: `quality_checks()` in `src/etl/health/oasis/deaths_by_cause_nchs_rankable/transform.py` (the `county_populations_add_to_georgia` dict, line ~960).
- **Suggested fix**: Word it as `hospital_discharges_by_cause` does: "County populations add up to Georgia's for every group but race_unknown (the race mask keeps them), so the pooled crude rate of all counties is Georgia's for all, male and female." No gold change. The same unqualified clause is in `deaths_by_cause_georgia_rankable`, `deaths_by_cause_detailed`, `dementia_deaths` and `drug_overdose_deaths`.

### Fix 2: `usage` says the pooled formula equals the crude rate "on a single row", which rebuilds rates OASIS withholds
- **Severity**: LOW
- **Issue**: `usage` says "SUM(num_deaths) * 100000 / SUM(num_population) over rows where num_deaths is not NULL is their crude death rate (pooled_rates), equal to death_rate_per_100k on a single row." On a row with 1-4 deaths OASIS withholds the rate, and gold keeps it NULL. Applied to that one row, the formula produces the rate OASIS withholds. That contradicts the same contract's `null_meaning` ("Never recompute a withheld rate from the counts") and `limitations` ("never recomputes a withheld rate"). The orchestrator ruled the same way on congenital_syphilis (drop the single-row claim; pooling across places stays legitimate).
- **Evidence**:
  - 233,374 rows have 1-4 deaths, a population and a NULL crude rate (executed).
  - Example, Columbia (13073) 2013 black septicemia: 4 deaths, population 20,949. Bronze `Death Rate` is −5 and gold's is NULL (trace 7), but the formula on that row returns 19.09.
- **Location**: `USAGE` in `src/etl/health/oasis/deaths_by_cause_nchs_rankable/transform.py` (and the matching sentence in the `death_rate_per_100k` description, which is fine as it stands: "Combine places or groups…").
- **Suggested fix**: Drop ", equal to death_rate_per_100k on a single row", or say "equal to death_rate_per_100k wherever OASIS publishes it; never use it to fill a rate OASIS withholds". Prose only, no gold change. The sibling death topics carry the same sentence. The MCP `weighted_rate` guard against pooling a single withheld row is the separate platform item.

## NEEDS_JUDGMENT

### Judgment Call 1: "the platform adds no suppression of its own" beside a mask that NULLs counts
- **Severity if confirmed**: LOW
- **Suspicion**: `rt.SUPPRESSION_SENTENCE` in `limitations` says OASIS publishes every count, and that "the platform adds no suppression of its own". The race mask now NULLs 18,200 counts.
- **Evidence available**:
  - The same `limitations` names the race mask "our mask" twice (inside the cut and after it).
  - `num_deaths`' description says "NULL only by the race mask".
  - OASIS codes no death count (bronze doc: 0 coded `Deaths` cells), so a NULL count has one meaning.
- **Why uncertain**: "suppression" reads as small-cell disclosure control, which the race mask is not; a careful reader is not misled. The congenital_syphilis review treated the same sentence as a fix, but there OASIS also hides counts.
- **Location**: `rt.SUPPRESSION_SENTENCE` (`src/etl/health/oasis/_rate_topic.py`), used in `limitations_text`.
- **If confirmed, suggested fix**: At the next helper pass, "adds no small-cell suppression of its own (its masks are named below)".

## Notes

- schema_hash `bc57cdc8648a8c2ecfecb056f01c13b160292dee2eed75281286da243fc44694`; validation 22 pass, 0 fail, 0 warning; gold 2,288,000 rows, 26 years.
- Baselines: `gold_sha_before.txt` = `gold_sha_after_decisions.txt` for this topic (52 files each). The current gold differs from them in exactly `year=2000…2006/counties.parquet`. The pre-mask snapshot `data/_scratch/oasis_rate_helper_consolidation/before/deaths_by_cause_nchs_rankable` matches the baseline in all 52 files and was the diff base.
- Sibling lessons:
  - "Counties add up to Georgia" is qualified everywhere except the check description in Fix 1.
  - Served facts follow the mask.
  - No check skips every race group: the bounded check covers 2000-2006.
- Nits, no fix needed:
  - `served_facts` sorts the highest key metric without a tie-break (no tie today; `hosp.top_row` would make it robust).
  - Docstring decision 7 still says race breaks are "caveated, not masked", next to decision 11.
  - `files_processed` lists the 312 mortality responses but not the population responses (lineage only).
- Known platform item, not a topic fix: unscaled `pooled_rates` per-N (`fix-weighted-rate-scale`).
- Scratch: `data/_scratch/health/decisions/reviews/deaths_by_cause_nchs_rankable.r2.claude_*`.
