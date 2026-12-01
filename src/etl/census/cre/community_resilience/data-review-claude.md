# Data Review: community_resilience

**Date**: 2026-10-27
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are right. An independent re-derivation from the 18 bronze CSVs reproduces
all 15,411 gold rows and all 13 metric columns: 0 mismatches, 0 unmatched rows on either
side. The only differences are the 300 share cells deliberately NULLed on zero-population
tracts (60 per share/share-margin column). The transform author's claim holds: the bronze
doc is wrong about zero-population tracts. The 2019 tract file publishes nonzero modeled
rates on all 6 of its zero-population Georgia tracts, and the 2021 file does so on all 12.
The transform masks them correctly, and 2019 tracts are not served anyway. There are two
required fixes, both prose, with no value defects. (1) The served `limitations` leaves out
the Census Bureau's own warning to take care with the 2020 edition. It also leaves the
2020 edition out of the population-base sentence and calls the 2018 experimental product
the "experimental 2020 release". And the cross-edition caution falls outside the
~434-character prefix that Data Talk sees. (2) The bronze doc's zero-population statement
needs correcting. v1 parity: N/A (census domain, no v1 baseline).

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| (none) | 0 | — | 0 | N/A: `categorical_mappings` is `{}`. The topic has no categorical grain column (wide band columns, no `demographic`). |

- **2a–2d**: N/A. There are no recodes to verify. Each bronze measure column maps 1:1 to a
  gold column by name (the `BANDS` dict: `three_plus`→`PRED3`, `one_two`→`PRED12`,
  `zero`→`PRED0`). The layouts confirm each mapping semantically. 2024 layout: "PRED3_E
  Estimated number of individuals with three plus components of social vulnerability",
  "PRED12_… one-two components", "PRED0_… zero components", "_M" margins, "_PE" rate,
  "_PM" rate margin, all at 90%. The `BANDS` mapping is correct: no swapped band (the
  `band_shares_reproduce_from_counts` quality check would also catch a swap).
- **2e Asian/PI conflation**: N/A. There is no `demographic` column and no race columns
  (the script printed `SKIP: no demographic column`).
- **2f Mutual exclusivity**: N/A, for the same reason.

### Row-count reconciliation

| year | bronze (GA county + tract) | filtered | gold | notes |
|------|----------------------------|----------|------|-------|
| 2016 | 2,128 (159 + 1,969) | 1,969 | 159 | 2010-tract rows dropped (709 GEOIDs absent from the 2020 tracts dim) |
| 2017 | 2,128 | 1,969 | 159 | same |
| 2018 | 2,128 | 1,969 | 159 | same |
| 2019 | 2,123 (159 + 1,964) | 1,964 | 159 | same; 2019 lacks the 5 water tracts |
| 2020–2024 | 2,955 (159 + 2,796) each | 0 | 2,955 each | all 2,796 tract GEOIDs in the dim |

The bronze row counts match the structure doc exactly: national 3,142/3,143/3,144 county rows
and 73,056/72,739/84,414/84,415 tract rows, of which Georgia has 159 and
1,969/1,964/2,796. The only filter is the documented 2010-tract drop (7,871 rows, recorded
via `record_filtered`). The out-of-state drop is a `georgia_filter_*` manifest note.
**3b**: the parquet row sum is 15,411, which equals the manifest `total_gold` of 15,411.
There are 14 files: 9 `counties.parquet` plus 5 `tracts.parquet`.

## Column Coverage

| bronze column | gold column | status |
|---------------|-------------|--------|
| (file name `CRE_{yy}`) | year | MAPPED (2000+yy; the layouts confirm "estimates of social vulnerability for {year}") |
| GEO_ID | county_fips / tract_geoid | MAPPED (suffix; cross-checked against the zero-padded STATE/COUNTY/TRACT) |
| STATE, COUNTY, TRACT | — | CORRECTLY EXCLUDED (redundant; used only for the GEO_ID cross-check) |
| NAME | — | CORRECTLY EXCLUDED (dimension attribute: `county_name` / `tract_name`) |
| CBSA (2024) | — | CORRECTLY EXCLUDED (2024 only) |
| WATER_TRACT | — | CORRECTLY EXCLUDED (drives `check_water_tracts`; the 5 water tracts are in the tracts dim, FK passes) |
| POPUNI | num_population | MAPPED |
| PRED{3,12,0}_E | num_{three_plus,one_two,zero}_components | MAPPED |
| PRED{3,12,0}_M | num_*_components_moe | MAPPED (Float64; 2021/2022 publish one decimal) |
| PRED{3,12,0}_PE | pct_*_components | MAPPED (÷100, round 4) |
| PRED{3,12,0}_PM | pct_*_components_moe | MAPPED (÷100, round 4) |

Every gold column traces to bronze, and no column is fabricated. `district_code` is the
domain key shape and is always NULL (quality check).

**Contract prose fidelity.** Checked against the bronze doc for year range, the
county/tract split, the 0–100 scale, no suppression, the universe, and the zero-population
tracts. The one contradiction is the zero-population tracts, and there the contract is
right and the bronze doc is wrong (Fix 2):

- Bronze doc: "carry 0 in every estimate, MOE and rate".
- Contract: "The Census publishes 0 there (in the 2021 edition a modeled rate)".

Other contract prose issues come from the publisher's documentation, not the bronze doc
(Fix 1).

## Value-Level Spot Checks

**Full re-derivation, every cell.** I read each bronze CSV independently (all-Utf8,
`utf8-lossy`, BOM stripped). I kept Georgia rows by GEO_ID prefix, used tracts only for
2020+, and compared every gold cell to bronze. Counts and count MOEs were compared exactly;
`pct_* = PE/100` and `pct_*_moe = PM/100` within 5e-9; shares were expected NULL where
POPUNI = 0. Output:
`expected rows 15411 joined 15411 unmatched exp 0 unmatched gold 0`, and every column has 0
mismatches: `{'num_population': 0, …, 'pct_zero_components_moe': 0}`. Every served PE/PM
deviates from two decimals by at most 9.1e-13, so the round(4) is lossless.

**Extreme rows (global max/min of each metric):**

| metric / extreme | bronze line (quoted) | expected | gold | verdict |
|------------------|----------------------|----------|------|---------|
| pct_three_plus max: 2021 tract 13215010606 | `CRE_21_Tract.csv`: `1400000US13215010606,…,339,1,8.4,0.29,2.48,47,43.1,13.86,12.71,291,43.7,85.84,12.89` | 0.8584, moe 0.1289, n 291 ±43.7, pop 339 | 0.8584 / 0.1289 / 291 / 43.7 / 339 | MATCH (also the pct_zero and pct_one_two min, and pct_zero_moe min) |
| pct_three_plus min / pct_one_two max: tract 13245010802 | `CRE_23_Tract.csv`: `…,6155,911,279,14.8,4.53,5216,324,84.74,5.26,28,175,0.45,2.84`; `CRE_20_Tract.csv`: `…,6411,84,368,1.31,5.74,6293,431,98.16,6.72,34,237,0.53,3.7` | 2023: 0.0045; 2020: one_two 0.9816 | 2023 0.0045; 2020 0.9816 / 0.0672 / 6293 / 431 | MATCH |
| num_population min / pct_*_moe large: 2020 tract 13121006801 | `CRE_20_Tract.csv`: `…,16,3,3,18.75,18.75,7,4,43.75,25,6,4,37.5,25` | pop 16, pct3 moe 0.25 | 16; pct_three_plus_moe 0.25 | MATCH |
| num_three_plus max: 2016 Fulton 13121 | `CRE_16_County.csv`: `0500000US13121,13,121,"Fulton County, Georgia",998783,399286,28900,39.98,2.89,378777,30125,37.92,3.02,220720,25243,22.1,2.53` | 220720 ±25243, 0.221 ±0.0253 | 220720 / 25243.0 / 0.221 / 0.0253 | MATCH |
| count-MOE maxima: 2019 Fulton (BOM file) | `CRE_19_County.csv`: `0500000US13121,…,1037719,429145,118794,41.35,11.45,419545,122668,40.43,11.82,189029,97517,18.22,9.40` | n3 moe 97517, n12 moe 122668, n0 moe 118794 | 97517.0 / 122668.0 / 118794.0; pct3 0.1822 ±0.094 | MATCH |
| num_one_two max / pct_*_moe min: 2024 Gwinnett 13135 | `CRE_24_County.csv`: `0500000US13135,13,135,12060,"Gwinnett County, Georgia",1000454,367628,27617,36.75,2.76,465082,28828,46.49,2.88,167744,22073,16.77,2.21` | 465082; pct3 moe 0.0221 | 465082; 0.0221; pct_one_two_moe 0.0288 | MATCH |
| num_zero max: 2023 Fulton | `CRE_23_County.csv`: `…,1053395,440640,30735,41.83,2.92,…` | 440640 | 440640 | MATCH |
| num_population max: 2024 Fulton | `CRE_24_County.csv`: `0500000US13121,13,121,12060,…,1066203,439014,…,177359,24408,16.63,2.29` | 1066203 | 1066203 | MATCH |
| num_three_plus min: 2022 tract 13053020206 | `CRE_22_Tract.csv`: `…,232,4,10,1.72,4.31,226,12.9,97.41,5.56,2,8.3,0.86,3.58` | 2 ±8.3 | 2 | MATCH |

The extremes are extreme-but-real. 13215010606 (Muscogee) has a 3+ share of 0.72–0.86 in
every year 2020–2024. 13245010802 (Richmond) has a 1–2 share of 0.85–0.98 every year,
consistent with the 2024 techdoc's group-quarters rule: military-barracks residents are
assigned the crowding component. These are stable source features, not unit or column
errors.

**Ordinary traces, one per era** (all columns, every one a MATCH):
- **Era `county`, 2016**: Fulton, quoted above.
- **Era `county`, 2019** (BOM, unquoted, CRLF): Fulton, quoted above. The 2019 share margin
  is 0.094 vs 97517/1037719 = 0.09397, the documented 2019 margin computation.
- **Era `county_cbsa`, 2024**: Gwinnett, quoted above. The CBSA field `12060` is
  correctly ignored.
- **Era `tract_water_flag`, 2022**: 13001950100. Bronze
  `…,3001,532,358.9,17.73,11.96,1392,374.5,46.38,12.48,1077,309.8,35.89,10.32` gives gold
  pop 3001, n0 532 ±358.9, pct0 0.1773 ±0.1196, n12 1392 ±374.5, pct12 0.4638 ±0.1248,
  n3 1077 ±309.8, pct3 0.3589 ±0.1032 (one-decimal count MOE kept).
- **Era `tract_cbsa`, 2024**: 13001950100. Bronze
  `…,3004,898,374,29.89,12.45,1398,389,46.54,12.95,708,314,23.57,10.45` gives gold 3004 /
  898 / 374.0 / 0.2989 / 0.1245 / 1398 / 389.0 / 0.4654 / 0.1295 / 708 / 314.0 / 0.2357 /
  0.1045.

**4c Sentinel year attribution**: N/A. The year comes only from the file name
(`FILE_PATTERN` `CRE_(\d{2})_`), and no year-bearing strings sit in the data. The file
name → edition mapping is confirmed by each layout PDF ("2016 Community Resilience
Estimates … estimates of social vulnerability for 2016"; the 2024 layout says "for 2024").

**4d Aggregate reconciliation**: no derived rows. County rows come from bronze, and the
feasibility check is the strict partition. Tract counts sum exactly to the county row for
POPUNI and all three bands in every edition. The build-time `reconcile_tracts_to_counties`
covers all 9 editions, including the dropped 2010-tract ones (manifest
`counties_reconciled: 159`). For 2020–2024 the contract quality check
`tract_counts_sum_to_county_row` enforces it on gold. Statewide county sums equal the
bronze doc's Statistics (2024 POPUNI 11,002,936; PRED3 2,079,363). PASS.

**4e Dedup tie-break**: N/A. There are no overlap years: one county file and one tract file
per edition. The collision guard ran, and `sort_col` is a documented no-op.

**4f Suppression / mask semantics**: the source has no suppression markers, and the bronze
doc and the transform's strict casts both confirm it. Two §4b mask traces:
- **2020, published 0**: `CRE_20_Tract.csv`
  `1400000US13039990000,…,"Census Tract 9900, Camden County, Georgia",1,0,0,0,0,0,0,0,0,0,0,0,0,0`.
  Gold has all six share/share-margin cells NULL and counts and count MOEs 0. MATCH.
- **2021, published nonzero modeled rate**: `CRE_21_Tract.csv`
  `1400000US13029980000,…,"Census Tract 9800, Bryan County, Georgia",,0,0,0,39.92,9.93,0,0,45.14,10.11,0,0,14.94,7.72`.
  Gold has `pct_zero_components` NULL (not 0.3992) and `pct_three_plus_components` NULL,
  with counts 0. MATCH.
- In gold, every year 2020–2024 has 12 zero-population tract rows, each with 12/12 NULLs
  in each of the six share columns.

**Verifying the transform author's claim that the bronze doc is wrong about zero-population
tracts.** I scanned every edition's Georgia tract rows with POPUNI = 0:

```
2016: zero-pop GA tracts=11, with any nonzero PRED*=0
2017: 11, 0   2018: 11, 0
2019: zero-pop GA tracts=6, with any nonzero PRED*=6   (e.g. 13029980000: PRED0_PE 41.669998, PRED0_PM 9.9499998, PRED3_PE 17.280001)
2020: 12, 0
2021: zero-pop GA tracts=12, with any nonzero PRED*=12 (e.g. 13029980000: PRED0_PE 39.92, PRED0_PM 9.93, PRED3_PE 14.94)
2022: 12, 0   2023: 12, 0   2024: 12, 0
```

The claim is **confirmed**. All zero-population tracts in 2019 and 2021 carry nonzero
modeled rates and rate margins, with counts and count margins at 0. The publisher says so
too. The 2021 layout reads: "Modeled estimates are still outputted for these tracts"; the
2022/2023 layouts read: "Modeled estimates are set to equal zero for these tracts and any
other tracts where there are no populations residing". The served contract wording, "The
Census publishes 0 there (in the 2021 edition a modeled rate)", is correct for the served
years. 2019 tracts are not served.

## Validation Cross-Read

- `_validation.json`: passed. 22 pass, 0 fail, 0 warning. `contract_parquet_schema` (14
  files), `contract_quality_sql` (24 checks), `grain_uniqueness`, and `foreign_keys` (159
  counties and 2,796 tracts resolve; no district keys) all pass, and so do null-rate spikes
  and geography nulling for counties and tracts.
- `schema_hash`: `657c579e7ddcc95ca3b45a557f4d29fd0a99cfb0eceed3a589fb22c44b55d00a`. Contract
  `version` 1.0.0.
- **§4b masking audit**: `_null_rates_over_zero_population` is the only `_null_*` helper.
  - Manifest `masked_values`: 6 entries, count 60 each, years 2020–2024. That is 12 tracts
    × 5 editions, which I verified in gold. Each reason states "12 here, years [2021]" for
    the nonzero modeled values, which matches bronze (12/12 in 2021).
  - Handling is documented in each share column's `description` and `null_meaning`.
  - The mask stays enforceable through the [0,1] proportion bounds and the co-null contract
    check `shares_null_iff_zero_population`. PASS.
- **§15b coverage**: the authored checks cover:
  - the band partition (exact);
  - band shares summing to 1 (±0.000101);
  - shares reproducing from counts (±5.01e-05);
  - share margins reproducing from count margins (2019 ±0.0003; measured 2019 county max
    deviation 0.000255, every other year 0.00005);
  - co-null on zero population;
  - zero-population rows carrying zero counts;
  - counts never NULL;
  - tract→county exact sums;
  - the 159 / 2,796 shape per year;
  - `district_code` NULL.

  I see no missing obvious invariant. PASS.
- **Known platform bug (per-N rate + derived denominator)**: N/A here. The key metric is a
  `proportion`, not `rate_per_population`. Its denominator `num_population` is the
  published POPUNI, not a derived count, and its numerator is the published PRED3_E. The
  `metric_component` tags are correct, and MCP `aggregate(weighted_rate)` gives the right
  pooled share, SUM(num_three_plus)/SUM(num_population).
- **"Estimate" + MOE requirements**: `limitations` opens "These are MODEL-BASED ESTIMATES,
  not counts", and `usage` says "Every figure is a model-based estimate - quote it with its
  margin of error". All six published 90% margins are `_moe` siblings, none is a
  `key_metric`, and the counts have no `metric_component`. PASS. The universe `num_population`
  has no MOE because the Census publishes none ("treated as exact"; 2024 techdoc: "POPUNI_t
  is considered constant").
- **v1 parity** (script output verbatim):
  ```
  has v1 entry: False False
  DIFFERS from v1
    v1:  None
    now: 18cf680be38698728c037bd4fe176ab2f97ef20ccdb6c8bb02088c17116da08a
  ```
  N/A: no v1 baseline (census domain). The "DIFFERS" line is the script comparing against
  `None`.

## Cross-Era Consistency

- **Overlap years**: none.
- **3c cross-year NULL sweep**: no `FLAG` or `INVESTIGATE` lines. No column is ~100% NULL
  in any year.
- **3d continuity** (statewide sums of county rows):
  - POPUNI grows 0.8–1.4% a year: 10,126,102 in 2016 to 11,002,936 in 2024.
  - The statewide 3+ share falls smoothly: 0.2384, 0.2282, 0.2218, 0.2118, 0.2072, 0.2070,
    0.1956, 0.1936, 0.1890.
  - The 3+ count changes by 0.956–1.008× year over year.
  - There are no >10× jumps and no reverting level shifts in point estimates.
- **County count margins**: these do shift and revert. The median county 3+ MOE/estimate
  runs 0.185, 0.191, 0.187, **0.374**, 0.222, **0.335**, **0.263**, 0.201, 0.205 for
  2016–2024. Fulton's 3+ margin is 25,168 in 2018, 97,517 in 2019 and 27,132 in 2020.
  This is the Census variance method, not a defect. The 2024 techdoc says "ρ = .4 for
  2018-2021 and ρ = .2 for 2022 … County-level margins of error are consistently smaller
  than those seen in the CRE for 2018-2019 and 2021-2022". The served limitations and MOE
  descriptions document it.
- **Tract median 3+ MOE/estimate**: 0.69 / 0.57 / 0.55 / 0.55 / 0.57 for 2020–2024, which
  matches the "55-69 percent" in `limitations`.
- **2010 → 2020 tract boundary**: tracts are served only from 2020. The
  `check_tract_vintage` gate verified 709 absent GEOIDs in each of 2016–2019 and 0 absent
  in each of 2020–2024.

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | `require_columns(df, SOURCE_MEASURES, …)` on every file; `cast_measures` hard-fails on any NULL |
| Era routing | PASS | Signatures put tract eras first and correctly assign all 18 files (manifest: `county`, `county_cbsa` 2024, `tract_water_flag`, `tract_no_water_flag` 2019, `tract_cbsa` 2024). Era drives only the WATER_TRACT check |
| Filter logic logged + justified | PASS | The Georgia filter is noted per file. The 2010-tract drop goes through `record_filtered` with a reason and is gated both ways by `check_tract_vintage` |
| Normalization map vs structure doc | N/A | No categoricals |
| `strict=False` casts | PASS | `strict=True` throughout (census convention, justified in the docstring) |
| Dedup keys + tie-break | PASS | Collision guard plus a no-op dedup, one row per (year, geography) |
| Year extraction | PASS | From the file name, confirmed by the layouts |
| §4b mask (5b) | PASS | Recorded, documented, enforced by a co-null check |
| Served limitations completeness | MEDIUM | Fix 1 |
| Bronze doc zero-population claim | LOW | Fix 2 |

## Required Fixes

### Fix 1: Served `limitations` omits the Census's 2020-edition caution, misstates the edition history, and the cross-edition caution never reaches Data Talk
- **Severity**: MEDIUM
- **Issue**: The served `limitations` (REST schema, MCP `describe_dataset`, Data Talk) has
  four problems:
  - **(a)** It does not carry the publisher's explicit warning about the 2020 edition.
  - **(b)** It says "The population base changed from the 2010 Census (2019 edition) to the
    2020 Census (2021 on)". That leaves out the 2020 edition, which is on the 2020 Census,
    and leaves the 2016–2018 base unstated.
  - **(c)** It calls the experimental product "the experimental 2020 release" ("2019 (the
    first edition after the experimental 2020 release was redesigned)"). A grounded answer
    can easily misread that as "the 2020 edition is experimental", because the topic has
    `year = 2020` rows. The experimental product was the 2018 CRE, released in 2020. The
    served 2018 and 2020 editions are the new, non-experimental historical series.
  - **(d)** The transform comment says the opening "Leads with what most misleads (Data
    Talk grounds on a ~500-char prefix): modeled estimates, the tract years, and
    edition-to-edition comparability". Data Talk's `_truncate_at_sentence(limitations, 500)`
    returns only the first 434 characters (the model-based sentence and the tract-years
    sentence). The "compare years with care" sentence is cut, so Data Talk narrates
    year-to-year change with no comparability caveat.

  Also minor: "versus 19-22 percent" should be 18–22. The 2016 median is 0.185, per the
  manifest note `moe_scale_by_edition`.
- **Evidence**:
  - Census `cre_quick_guide_2020.pdf`, §4 "Notes on 2020 CRE Methodology": "The 2020 CRE
    data are part of the historical CRE data series (2016-2018, 2020). Estimates were
    released after the 2024 CRE vintage (January 29, 2026) and mostly mirror the same small
    area estimation methodology of that production year. However, there were numerous
    methodological challenges that needed to be addressed due to the COVID-19 pandemic and
    its impact on the ACS … Due to the ACS 1-year experimental weights producing low
    variances, we adapted methods from the Small Area Income and Poverty Estimates program
    … we urge the reader to exercise caution when using CRE 2020 estimates and comparing
    them to CRE estimates from other years."
  - The same guide, §1: "2020 American Community Survey (ACS) 1-year data, 2020 estimates of
    the population … and 2020 Decennial Census data".
  - The 2016, 2017 and 2018 quick guides each say "… and 2010 Census data" and "mostly
    mirror the same small area estimation methodology of that production year".
  - Census tip sheet TP26-10 (May 15, 2026): "will publish never released data for the
    years 2016, 2017, 2018 (nonexperimental) and 2020".
  - Executed:
    `_truncate_at_sentence(LIMITATIONS, 500)` → 434 chars, ending "…served for counties
    only."
- **Location**: `LIMITATIONS` constant in `transform.py`. Optionally also the `year` column
  description and the module docstring's "Method eras" bullet, which still says the base of
  the May 2026 editions "was not verified".
- **Suggested fix**:
  - Reword the edition-history sentences, for example: "The population base is the 2010
    Census for 2016-2019 and the 2020 Census from 2020 on. The 2016-2018 and 2020 editions
    are a historical series first published in May 2026 with the 2024 edition's method;
    2019 (released 2021, the first edition after the experimental CRE of 2018 data was
    redesigned) and 2021-2023 are earlier releases. The Census urges particular caution
    with the 2020 edition: the pandemic disrupted 2020 ACS collection, its 1-year weights
    were experimental and its variance method was adapted, so compare 2020 with other years
    with extra care."
  - Restructure the opening so that, within the first 500 characters (check with
    `src.datatalk.answerer._truncate_at_sentence`), it says each year is a separately
    modeled edition to compare with care, including the 2020 caution. Trim the first two
    sentences if needed.
  - Change "19-22" to "18-22".
  - All of this is prose outside `schema_hash`, so no version bump.
  - Re-run the transform.
  - Flag Shane for the wiki positioning note only if coverage claims change (they should
    not).

### Fix 2: `bronze-data-structure.md` misstates the zero-population tracts
- **Severity**: LOW
- **Issue**: The bronze doc says zero-population tracts "carry 0 in every estimate, MOE and
  rate — a rate of 0 there means 'no universe', not 0%". Its Statistics section says "PE
  bands sum to 100 (±0.01) except zero-population tracts (all 0)". Both are false for 2019
  and 2021. Gold is unaffected: the transform masks on POPUNI = 0 whatever the published
  value is. But this is the persistent engineering reference, and a future transform
  that trusted it, for example by masking only all-zero rows, would serve the 2021 modeled
  rates.
- **Evidence**: The executed scan shows 2019 with 6/6 zero-population GA tracts carrying
  nonzero PRED*_PE/PM (e.g. `1400000US13029980000,…,0,0,0,41.669998,9.9499998,…,17.280001,8.6099997`).
  2021 has 12/12 (e.g. `1400000US13029980000,…,,0,0,0,39.92,9.93,0,0,45.14,10.11,0,0,14.94,7.72`).
  2016–2018, 2020 and 2022–2024 have 0. The 2021 layout reads: "Modeled estimates are still
  outputted for these tracts".
- **Location**: `data/bronze/census/cre/community_resilience/bronze-data-structure.md`, in
  "Suppression Markers" and "Statistics" ("Checks"), plus ETL Consideration 3.
- **Suggested fix**: State that in the 2019 and 2021 editions zero-population tracts carry 0
  counts and count MOEs but nonzero modeled rates and rate MOEs. 2021 has all 12 GA
  zero-population tracts; 2019 has all 6, which are unserved 2010 tracts. Say that the
  2022+ layouts set them to 0, and that the rate mask must key on POPUNI = 0, not on
  all-zero rows. This is a prose edit only: the checksum table is unchanged.
  Optionally, the transform docstring's §4b bullet can also mention 2019; it is cosmetic,
  since 2019 tracts are not served.

## NEEDS_JUDGMENT

### Judgment Call 1: Data Talk's statistical check would treat these modeled counts as binomial samples and ignore the published margins
- **Severity if confirmed**: MEDIUM. This is a platform issue, not a transform defect.
- **Suspicion**: The topic correctly tags `num_three_plus_components` (numerator) and
  `num_population` (denominator) on a `proportion` key metric. That makes it eligible for
  Data Talk's count-weighted logistic analysis and its comparison/trend offer chips.
  `src/datatalk/analysis/` never reads `_moe` columns: grep finds no `moe`/`margin` usage.
  With one row per place, the quasi-scale floors at 1, so the intervals are binomial on
  population-sized counts.
- **Evidence available**: Fulton 2024 has a 3+ count of 177,359 with a published 90% MOE of
  24,408, so SE ≈ 14,838 (8.4% relative). The binomial SE is
  √(1,066,203 × 0.1663 × 0.8337) ≈ 385, about 38× narrower. Two counties whose 3+ shares
  differ by 2–3 points with overlapping published margins (county pct3 MOE is about
  0.022–0.10) would be reported as a "real" difference. CRE is annual, not an overlapping
  5-year series, so trend tests are also offered across editions with documented method
  changes: the variance method (ρ), the 2020 pandemic weights, and the 2010→2020 base.
- **Why uncertain**: The same binomial treatment already applies to every approved ACS
  topic with tagged components. That is an accepted platform convention outside this
  topic's control, and the magnitude is worse here because CRE estimates are modeled.
- **Location**: `src/datatalk/analysis/` (catalog/engine), not `transform.py`.
- **If confirmed, suggested fix**: Platform-level. When the key metric and its components
  have `_moe` siblings, have the analysis use the published margins (SE = MOE/1.645) in
  place of binomial variance, or degrade such topics to descriptive with a "compare the
  published margins" caution. Do not remove the `metric_component` tags: they drive the
  correct pooled share in MCP `aggregate(weighted_rate)`.

## Notes

- `schema_hash` `657c579e7ddcc95ca3b45a557f4d29fd0a99cfb0eceed3a589fb22c44b55d00a`. Validation
  22 pass / 0 fail / 0 warning. The manifest has 0 read-loss events, 0 categorical maps, 6
  mask entries of 60 each, and 7,871 filtered rows. The artifacts are fresh (transform
  mtime 03:51:50Z, manifest 03:51:51Z, validation 03:52:41Z).
- **The zero-population wording follows the source, not the domain's ACS rule.**
  `src/etl/census/CLAUDE.md` asks that "no in-universe residents" style prose be avoided
  for sample-based zero universes. CRE's POPUNI is not an ACS sample estimate: it is the
  Census's population estimate, treated as a constant, and the layouts say no populations
  reside in these tracts. So the contract's wording is accurate here.
- **"Ten components"**: this matches the current Census description (2025 CRE webinar: "The
  CRE defines ten components"). The 2018 experimental product used 11 risk factors,
  including health conditions, but it is not part of this series.
- **Layout release dates**: 2016, 2017, 2018 and 2020 are dated May 28, 2026; 2019 August
  10, 2021; 2021 June 2023; 2022 January 2024; 2023 January 2025; 2024 January 29, 2026.
  These agree with the contract's release narrative.
- **Publisher documents** (quick guides 2016/2017/2018/2020, 2023 and 2024 techdocs, tip
  sheet TP26-10) were read from census.gov during this review. They are not in bronze.
  Pulling the quick guides into bronze, with a checksum regeneration, would let a future
  review cite them locally.
