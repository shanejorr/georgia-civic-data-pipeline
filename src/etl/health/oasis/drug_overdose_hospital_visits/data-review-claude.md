# Data Review: drug_overdose_hospital_visits

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The data are correct, and decisions 1 and 3 and the helper pass landed exactly as stated.

**Nothing else moved.** A shadow rebuild used the transform's own reading code (`_hospital.build_gold` per setting) with no drop rules, plus the old fentanyl NULL mask. It is **byte-identical to all 20 files in `gold_sha_before.txt`**. From that pre-decision frame, two steps reproduce current gold cell for cell on all 184,800 rows and four metrics (0 differences, 0 missing, 0 extra):
- dropping fentanyl 2016-2020 (26,400 rows, every one 0 with no rate other than 0);
- an independent integer-exact race mask (5 x race_unknown > all, on drug_type and setting `all`): 145 county-years, 55 counties, 9,891 rows, never Georgia.

**One MEDIUM required fix**, the same one the sibling hospital topics got. The served prose still says "Counties add up to Georgia" and offers SUM(num_visits) * 100000 / SUM(num_population) as the pooled rate "of places or groups". The race mask NULLs county race counts but keeps their populations, so county race visits fall short of Georgia's in 341 of 1,155 slices. The offered formula then understates a race group's rate: white 2016, all counties, gives 208.8 per 100,000 against Georgia's 236.3.

One LOW judgment call is carried from the prior review (fentanyl code adoption). v1 parity: N/A (health domain).

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Gold values | Status |
|---|---|---|---|---|---|
| demographic | 12 | 12 | 0 | 11 = contract enum | PASS |
| drug_type (helper `cause`, renamed) | 4 | 4 (plus `Selected Causes Total`, a summary row) | 0 | 4 = enum (`fentanyl` from 2021, `value_coverage`) | PASS |
| setting | 3 (measure triples) | 3 | 0 | 3 = enum | PASS |

**2b, every entry.**
- **demographic:**
  - All Races -> all; Hispanic (All Races x Hispanic) -> hispanic;
  - White, Black or African-American, Asian, American Indian or Alaska Native, Native Hawaiian or Other Pacific Islander and Multiracial (each x Not Hispanic) -> white, black, asian, native_american, pacific_islander and multiracial;
  - Race Unknown -> race_unknown (derived: all minus the seven groups; `race_unknown_residual_mismatch: 0`; equal to All Races x Unknown ethnicity, Camden 2018: 109 = 109);
  - All Sexes -> all, Male -> male, Female -> female.

  All correct, and the traces below confirm the race x ethnicity crossing.
- **drug_type:** any drug overdose -> all; any opioid -> any_opioid; heroin -> heroin; Fentanyl -> fentanyl. All correct, per DefDERDrug.html (the glosses in the contract).
- **setting:** ER-Inpatient Visits -> all, ER Visits -> er, Inpatient Visits -> inpatient. Correct: all = er + inpatient on every decoded row (`check_bronze`) and every gold group.

**2c/2d:** produced values equal the contract enums, and unmapped is 0 everywhere. **2e Asian/PI:** PASS, split convention. `pacific_islander` is its own bucket, and the race buckets are exhaustive through `race_unknown`. **2f:** PASS, single convention (no `asian_pacific_islander`).

### Decisions 1 and 3, and "nothing else moved"

Script: `data/_scratch/health/decisions/reviews/drug_overdose_hospital_visits.claude_shadow_probe.py` (29 s, 448 MB). Output (`.json` / `.log`), verbatim:

```
fentanyl_pre_rows 26400  fentanyl_pre_rows_nonzero_count 0  fentanyl_pre_rows_nonzero_rate 0
old_rows 211200  baseline_files 20  shadow_files 20  shadow_files_identical_to_baseline 20  shadow_files_differing []
race_unknown_residual_mismatch 0
masked_place_years 145  masked_counties 55
masked_by_year {'2016': 36, '2017': 32, '2018': 17, '2019': 13, '2020': 11, '2021': 11, '2022': 8, '2023': 5, '2024': 4, '2025': 8}
edge_exactly_20pct [[2019,'13133',35,7], [2016,'13235',30,6], [2018,'13259',5,1], [2018,'13265',5,1], [2021,'13007',10,2], [2017,'13195',100,20], [2022,'13099',20,4], [2021,'13099',10,2]]
georgia_max_unknown_share 0.16510826771653545
expected_masked_rows 9891  gold_rows 184800  expected_rows 184800  missing_in_gold 0  only_in_gold 0
diff_num_visits 0  diff_visit_rate_per_100k 0  diff_age_adjusted_visit_rate_per_100k 0  diff_num_population 0
```

- **Decision 1:** 26,400 = 5 years x 160 places x 11 groups x 3 settings. Every row had 0 visits and no non-zero rate. The manifest records the same 26,400 as filtered (`code_began_2020_10_01`).
- **Decision 3:** the eight county-years at exactly 20% keep their race rows ("above 20%"). Madison 2017 (100 visits, 20 unknown) is kept, and Rockdale 2025 (179, 36: 20.1%) is masked; see the traces. Georgia peaks at 16.5% (2016), so it is never masked.
- **Masked-cell counts.** The manifest's `masked_values` and `unknown_race_mask` (visits 9,891, crude 8,595, age-adjusted 4,916) equal the non-NULL pre-mask cells of the masked rows: executed 9,891 / 8,595 / 4,916, with 19,898 visits hidden.
- **`null_meaning` code counts** are post-drop, as stated:
  - age-adjusted `-2` fell from 47,618 to 41,402, because the dropped fentanyl rows carried 6,216 of them;
  - the shadow's NULL age-adjusted rates on non-race_unknown rows total 70,128 = 41,402 + 70 + 28,656;
  - its NULL crude rates total 31,826 = 2 + 29,501 + 2,323 (no-population mask).
- **The contract diff against the pre-decision snapshot** is the fentanyl wording, the race-mask sentences, the `demographic` description's mask clause, `value_coverage` row counts, and the 43% figure (was 44%). The `schema_hash` is unchanged (`8de4e661...`; no column, type or enum change).

### Row-count reconciliation

| Years | Bronze rows (5 breakdowns) | Gold | Per year |
|---|---|---|---|
| 2016-2020 | 53,130 each | 15,840 each | 160 x 11 x 3 drug types x 3 settings |
| 2021-2025 | 53,130 each | 21,120 each | 160 x 11 x 4 x 3 |
| Total | 531,300 | **184,800** | parquet sums to 184,800 = `total_gold` (20 files) |

Explicit filters: payer 72,450, SES 56,350, summary rows 172,100, race x ethnicity cells that are not platform groups 153,600, duplicate `all` rows 12,800, and fentanyl 26,400 (493,700 in all).

The explicit total exceeds bronze minus gold (346,500) by design. The er and inpatient settings are read from the same responses as `all`, and the fentanyl drop is recorded for all three settings. The full identity: 531,300 - 493,700 + 19,200 derived race_unknown rows (3 settings x 6,400) + 128,000 er and inpatient rows read from the same bronze = 184,800. That reconciles exactly.

## Column Coverage

| Bronze | Gold | Status |
|---|---|---|
| Geography | county_fips (NULL on Georgia's row) | MAPPED |
| request `Times` | year | MAPPED (checked by `decode_file`) |
| Race x Ethnicity; Sex | demographic | MAPPED (platform groups; race-only and ethnicity-only cells filtered) |
| Cause | drug_type | MAPPED |
| measure triple per setting | setting | MAPPED |
| `<setting>` Visits / Visit Rate / Age-Adjusted Visit Rate | num_visits / visit_rate_per_100k / age_adjusted_visit_rate_per_100k | MAPPED |
| Population module | num_population | MAPPED (crude rate reproduced on every published row; the contract check passes) |
| Payor, SES rows | - | CORRECTLY EXCLUDED (decision 9; invalid "rates") |
| (none) | tract_geoid | always NULL |

**Contract prose fidelity.** These statements hold:
- the 2016 start;
- the fentanyl definition and "no rows before 2021";
- "OASIS publishes every count" (no coded count; bronze doc);
- the case definition;
- the unknown-ethnicity range 6.3%-16.5%;
- "27 remain" (executed: 167 all-unknown slices, 27 with race rows kept);
- the pins.

The contradiction is Fix 1.

The Data Talk cut (496 characters) includes "Race-group rates run low: ethnicity is often unknown (NULL above 20%)" and the fentanyl clause.

## Value-Level Spot Checks

Bronze is quoted from `{year}/erinpatientdrugoverdoses_{year}_drugoverdose_c01_race-eth.json.gz`, the nine measures in request order: ER-Inpatient Visits, Rate, Age-Adjusted; ER ...; Inpatient .... Script: `drug_overdose_hospital_visits.claude_trace.py` (+ `.log`).

### Extreme rows first

| Trace | Bronze (verbatim) | Gold | Verdict |
|---|---|---|---|
| Max age-adjusted: Washington (13303) 2020 asian, all/all | `[Washington, Asian, Not Hispanic] -> [13, 16883.116883116883, 19096.709731199997, 13, ..., None, 0, 0]` | 13 / 16883.12 / 19096.71, pop 77 | MATCH. The description's "19,096.7 ... 13 visits, 77 residents" holds |
| Max crude: Johnson 2019 asian | `[Johnson, Asian, Not Hispanic] -> [11, 61111.11111111112, -3, 11, 61111.11111111112, -3, None, 0, -2]` | 11 / 61111.11 / NULL (`-3`), pop 18 | MATCH. The limitations' "61,111 ... 11 visits of 18" holds |
| Masked: Camden 2018 (96.5% unknown) | `all -> [113, 211.68, 217.54, 87, ..., 26, ...]`; `hispanic -> [1, -5, -5, ...]`; `white -> [2, -5, -5, ...]`; `unknown_eth -> [109, -2, -3, 84, -2, -3, 25, -2, -3]` | all 113/211.68/217.54; race groups NULL/NULL/NULL with populations kept (white 37,053); race_unknown 109/84/25 | MATCH |
| Threshold kept: Madison 2017 (20/100) | `white -> [71, 300.20, 296.82, 40, ..., 31, ...]`; `unknown_eth -> [20, -2, -3, ...]` | white 71/300.20/296.82 kept | MATCH ("above 20%") |
| Threshold masked: Rockdale 2025 (36/179) | `black -> [88, 144.79, 153.08, 62, ...]` | black NULL (all settings); race_unknown 36/28/8 | MATCH |

### Ordinary traces

| Trace | Bronze | Gold | Verdict |
|---|---|---|---|
| Georgia 2024 all/all (pins) | `all -> [25738, 229.717, 230.854, 16547, 147.686, 152.783, 9191, 82.032, 78.055]`; `black -> [8715, 250.056, 245.607, ...]` | 25738/229.717/230.854; er 16547; inpatient 9191; black 8715/245.607 | MATCH |
| Georgia fentanyl 2020 (dropped) | `all -> [None, 0, 0, None, 0, 0, None, 0, 0]` | no row | MATCH (decision 1) |
| Georgia fentanyl 2021 (first year) | `all -> [518, 4.799, 4.992, 336, 3.113, 3.272, 182, 1.686, 1.734]`; `asian -> [2, -5, -5, ...]` | 518/336/182; asian 2 with rates NULL (`-5`) | MATCH |

- **4c Sentinel year attribution:** N/A. The year comes from the request `Times`, checked against the folder.
- **4d Aggregates:** N/A as a derivation. Georgia is OASIS's own row. Counties add to it except the race groups in masked years (Fix 1).
- **4e Dedup:** N/A (no overlaps).
- **4f Suppression:** `-5` -> NULL (Johnson black er, 2 visits). The no-population mask: crude NULL on population 0 with 0 visits (2,323 rows, `facts` and the shadow agree). `null` -> 0 (Washington hispanic).

## Validation Cross-Read

- `_validation.json`: passed. 22 pass, 0 fail, 0 warning; `contract_parquet_schema` (20 files), `contract_quality_sql` (30 checks), `grain_uniqueness`, `foreign_keys` (counties and demographics).
- `schema_hash` `8de4e66147ca1dcb419ee752bcfaa52c9f59df3939f10e2133c0b2d574e97212`, unchanged from before the decisions.
- **5b masking audit:**
  - no-population mask: recorded per year, `null_meaning` "our mask, 2,323 rows", enforced by `no_rate_without_population`;
  - race mask: recorded (`masked_values`, `unknown_race_mask`), in every metric's `null_meaning`, and enforced both ways (`race_groups_masked_where_race_mostly_unknown`, `counts_null_only_where_race_mostly_unknown`).

  Both PASS.
- **5c quality coverage:** PASS. The checks cover:
  - the crude rate formula; rates withheld on 1-4 visits; zero -> 0; no rate without population;
  - race_unknown with no population or rate; population present and constant;
  - all = er + inpatient; no fentanyl before 2021; the drug subset checks;
  - the race, sex and population partitions; counties add to Georgia (skipping masked groups); county populations;
  - the full grid, the mask both ways, tract NULL and year.
- **5d v1 parity:** N/A (no v1 baseline; `v1 entry: None`).
- **`pooled_rates`** declares `visit_rate_per_100k` = `num_visits` / `num_population` with no x100,000. This is the known platform item (`fix-weighted-rate-scale`, merged before serving), not a per-topic fix.

## Cross-Era Consistency

- No overlap years. Fentanyl's boundary: rows start in 2021 (518 visits), with no 2016-2020 rows.
- **NULL sweep:** no column is ~100% NULL in any year (no output).
- **Continuity:** Georgia's visits run 24,225-27,470 a year (all/all/all), and the crude rate 223.6-254.5. The 2021 jump (24,225 -> 27,470) and the any_opioid peak (7,556 in 2021) are pinned and caveated (OASIS's 2023 and 2025 revisions). Heroin's fall (2,350 -> 173) and fentanyl's rise (518 -> 1,861 -> 1,367) are pinned (Judgment Call 1).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | measure triples projected by name; `decode_file` stops if one is missing |
| Era routing | PASS | one response per breakdown and year; race every year from 2016 (`race_from` 2016) |
| Filter logic logged and justified | PASS | six reasons; reconciled above |
| Map completeness | PASS | 12 + 4 + 3 entries; drug tree pinned to the page |
| `strict=False` casts | PASS | none found |
| Dedup keys and tie-break | PASS | no-op; guard on the full key with setting |
| Year extraction | PASS | request `Times` |
| §4b masks | PASS | both recorded, documented and enforced |
| Served prose vs masked gold | FLAG | Fix 1 |

## Required Fixes

### Fix 1: Served prose says counties add up to Georgia and offers a pooled formula that the race mask now breaks
- **Severity**: MEDIUM
- **Issue**: The race mask NULLs the race groups' `num_visits` and rates in 145 county-years but keeps their `num_population`. The served text still says, or implies, that county race figures sum or pool to Georgia's:
  - `limitations`: "Counties add up to Georgia." (unqualified);
  - `usage`: "To combine places or groups, add the counts within one drug_type and setting: SUM(num_visits) * 100000 / SUM(num_population) is their crude visit rate";
  - the `visit_rate_per_100k` description: "Combine places or groups as SUM(num_visits) * 100000 / SUM(num_population)";
  - the `county_populations_add_to_georgia` description: "so the pooled crude rate of all counties is Georgia's";
  - the `demographic` description: "The race groups add up to all", which the following sentence only partly qualifies.

  A consumer or Data Talk following this text for a race group sums counts that skip the masked counties, over populations that include them.
- **Evidence**: executed on gold (drug_type all, setting all):
  - county visits differ from Georgia's in 51 of 110 year x group slices, and in 341 of 1,155 slices overall. Every one is a race group (asian, black, hispanic, multiracial, native_american, pacific_islander, white). Sex and `all` always add up;
  - white 2016: Georgia 12,877 visits, counties 11,381 (36 masked counties). SUM(num_visits) * 100000 / SUM(num_population) over all counties = **208.8**, against Georgia's published 236.3;
  - hispanic 2016: 61.3 against 64.6; black 2016: 181.9 against 195.6;
  - pooling only over rows with a count gives 258.0 / 75.6 / 209.6. That is also not Georgia's rate: it leaves out the masked counties. This is what MCP `aggregate(agg='weighted_rate')` returns: it filters `WHERE num IS NOT NULL AND den IS NOT NULL` (`src/mcp/tools.py`) and says nothing about the mask.

  The contract's own `counties_add_to_georgia` check already skips these groups ("groups the race mask NULLs left out"), so the prose contradicts the check that guards it. This is the same finding as the sibling `hospital_discharges_by_cause` and `er_visits_by_cause` reviews.
- **Location**: `limitations_text()` ("Counties add up to Georgia."), `USAGE`, `column_specs()` (`visit_rate_per_100k` and `demographic` descriptions), `quality_checks()` (`county_populations_add_to_georgia` description). These sentences are topic-local, not from the helper.
- **Suggested fix**: Reword as the siblings will:
  - "Counties add up to Georgia, except the race groups in years with masked counties (the mask NULLs those counties' race counts, not Georgia's)."
  - In `usage` and the crude-rate description: pool a race group only over rows with a count (`WHERE num_visits IS NOT NULL`), and say such a pool leaves out the masked counties and is not Georgia's rate. For Georgia, read its own row.
  - Qualify "the race groups add up to all" with "except where the mask NULLs them".
  - Drop "so the pooled crude rate of all counties is Georgia's", or limit it to `all` and the sexes.

  These are prose edits only; gold is unchanged.

## NEEDS_JUDGMENT

### Judgment Call 1: Part of fentanyl's 2021-2023 rise may be hospitals adopting the new T40.41 code (carried from the 2026-10-29 review; not addressed by the decisions)
- **Severity if confirmed**: LOW
- **Suspicion**: The prose quotes "fentanyl 518 in 2021, 1,861 in 2023 and 1,367 in 2025". It explains that T40.41 began 2020-10-01, but not that coders may have taken time to adopt it. A narrator could say fentanyl visits more than tripled.
- **Evidence available**: The prior review found fentanyl's share of Georgia's any_opioid visits climbing 6.9% (2021) -> 16.1% -> 26.0% -> 29.8% -> 30.3%, while the stable T40.4 share of opioid deaths moved only 80.3% -> 86.9%. Gold pins: 518, 1,201, 1,861, 1,678, 1,367.
- **Why uncertain**: The definitions differ, and supply did shift. OASIS says nothing about adoption; this is our reading. Decision 1 dropped the pre-2021 rows but did not address the ramp.
- **Location**: `opioid_sentence()` / `limitations_text()` (after the cut).
- **If confirmed, suggested fix**: one sentence after the cut: "T40.41 is a new code: part of fentanyl's rise from 2021 to 2023 may be hospitals adopting it (our reading)."

## Notes

- Freshness: transform mtime 03:31:41Z <= manifest 04:21:39Z <= validation 04:21:40Z (FRESH). `read_loss` 0. The helpers (`_hospital.py` 04:00:47Z, `_overdose.py` 03:26Z, `_rate_topic.py` 02:54Z) predate the run.
- Nits, not fixes:
  - The `emit_contract()` comment still says NULL can mean "our fentanyl mask" (now dropped rows).
  - The shared `rt.UNKNOWN_RACE_SENTENCE` says "of a place-year's visits (race_unknown / all)". The next sentence correctly narrows it to drug_type and setting `all`.
- Prior review items:
  - Fix 1 (all-unknown slices): landed.
  - Judgment Call 1 (mask the all-unknown slices): resolved by decision 3; 140 of 167 slices are masked, and 27 remain, caveated.
  - Judgment Call 2: carried above.
- Scratch (not checked in), all under `data/_scratch/health/decisions/reviews/`:
  - `drug_overdose_hospital_visits.claude_shadow_probe.py` (+ `.json`, `.log`);
  - `drug_overdose_hospital_visits.claude_shadow_predecision/` (the old-gold rebuild);
  - `drug_overdose_hospital_visits.claude_trace.py` (+ `.log`).
- Risk hypotheses:
  1. Asian/PI conflation: PASS (split convention).
  2. Column-rename typo: none (NULL sweep clean).
  3. Sentinel year: N/A.
  4. Derived aggregation: N/A (OASIS rows); race_unknown residual exact.
  5. Dedup: N/A.
  6. Mutual exclusivity: PASS.
  7. Semantic mapping: all 19 entries correct.
