# Data Review: premature_death_ypll_nchs_rankable

**Status**: PASS

**Must-fix count**: 0

## Executive summary

The transform faithfully converts OASIS mortality and population-under-75 responses into the planned star-schema fact table. Every published YPLL rate reproduces exactly from `num_ypll_75 / num_population_under_75 * 100,000`, additivity holds for causes and demographics, suppression is handled correctly, and the 2024 source spot-checks match the bronze response byte-for-byte. Validation passed with 22/22 checks and no read-loss events. The only data anomaly is 18 rows across all years where OASIS reports years lost for a group whose population under 75 is zero; these are source-level `-2` cells that the transform correctly keeps as `NULL` rates, per its documented decision 6/7.

## Claim register and verdicts

| ID | Claim | Source | Probe | Verdict |
|----|-------|--------|-------|---------|
| C1 | Grain is `(year, county_fips, demographic, cause)`; 88,000 rows/year = 160 places × 50 causes × 11 demographics, split into `states.parquet` (Georgia) and `counties.parquet` | `transform.py` lines 48-50, contract `primaryKey` | P1 grain check | CONFIRMED |
| C2 | Coverage is calendar years 2000-2025 | `transform.py` line 156, contract `year_range` | P1 year list | CONFIRMED |
| C3 | 49 bronze NCHS cause labels map to 48 specific causes + `all`; no unmapped values; derived `all_other_causes` is the residual | manifest `categorical_mappings.cause` | P3 cause set | CONFIRMED |
| C4 | Demographic values are `all`, seven race/eth groups, `race_unknown`, `male`, `female`; `race_unknown` has no population denominator | contract column spec, `transform.py` decision 3 | P5 null population | CONFIRMED |
| C5 | `num_ypll_75` is OASIS YPLL 75 in half-years, non-negative, never NULL | contract, `transform.py` decision 5 | P8 value checks | CONFIRMED |
| C6 | `num_population_under_75` is the OASIS population under 75, constant across causes for a place-group-year, NULL only for `race_unknown` | contract, `_ypll.py` | P6 additivity, P5 | CONFIRMED |
| C7 | `ypll_rate_per_100k = num_ypll_75 / num_population_under_75 * 100,000` and matches the source YPLL Rate wherever published | contract `pooled_rates`, `_ypll.py` quality check | P2 rate proof, P3 source spot-check | CONFIRMED |
| C8 | Rates withheld by OASIS on 1-4 deaths (`-5`) become NULL | `transform.py` decision 5 | P4 suppression check | CONFIRMED |
| C9 | Rates are NULL when `num_population_under_75 = 0`; years lost are kept as published (0), except 18 source rows with years lost and zero population that keep OASIS's `-2` | `transform.py` decision 6, `_ypll.py` | P5 no-population mask | CONFIRMED |
| C10 | `race_unknown` and `all_other_causes` never carry a rate | contract null_meaning, `transform.py` | P5 | CONFIRMED |
| C11 | Cause additivity: `all` = sum of the 48 specific causes + `all_other_causes` | `_ypll.py` residual | P6 cause sums | CONFIRMED |
| C12 | Demographic additivity: `all` = sum of race groups (incl. `race_unknown`) and `male + female`; population sums likewise | `_ypll.py` | P6 demographic sums | CONFIRMED |
| C13 | `covid_19` years lost are zero before 2020 | `transform.py` quality check | P7 covid check | CONFIRMED |
| C14 | Pinned figures match source: Georgia 2024 all-causes YPLL 811,127, rate 7,758.56, population 10,454,609; top causes in order | `transform.py` `PINS` | P3 source spot-check, P9 | CONFIRMED |
| C15 | Generic validation passes; manifest/validation are fresh and no read-loss events are unacknowledged | `_validation.json`, `_transform_manifest.json` | P0 freshness | CONFIRMED |

## Probes performed

### P0 — Freshness and validation state

```text
transform mtime:        2026-10-28T16:53:57.533184+00:00
manifest generated_at:  2026-10-28T17:05:14.263729+00:00
validation timestamp:   2026-10-28T17:05:17.829659+00:00
validation passed:      true
checks:                 22 pass / 0 fail / 0 warning
read_loss events:       0 unacknowledged
```

Verdict: FRESH.

### P1 — Grain and row ledger

Loaded both `states.parquet` and `counties.parquet` for every year (one year at a time). Row counts per year:

```text
counties.parquet: 87,450 rows  (159 counties × 50 causes × 11 demographics)
states.parquet:      550 rows  (Georgia × 50 causes × 11 demographics)
total per year:    88,000 rows
```

Duplicate check on `(year, county_fips, demographic, cause)` across all 26 years: **0 duplicates**. `tract_geoid` is NULL on every row.

### P2 — Rate proof (shadow recomputation)

For every row with `num_population_under_75 > 0`, recomputed:

```python
recomputed = num_ypll_75 / num_population_under_75 * 100_000
```

and compared to `ypll_rate_per_100k` where the gold rate is non-NULL.

```text
rows checked:  2,046,850
exact matches: 2,046,850
max deviation: 0.0
```

The transform does not round OASIS's rate; it reproduces it exactly.

### P3 — Source spot-check (2024 NCHS none response)

Decoded one bronze response at a time. For `mortality_2024_nchs_c01_none.json.gz`:

| Place | Bronze YPLL 75 | Bronze YPLL Rate | Bronze Deaths | Gold YPLL 75 | Gold Rate | Gold Pop <75 |
|-------|---------------:|-----------------:|--------------:|-------------:|----------:|-------------:|
| Georgia | 811,127 | 7,758.558928411383 | 96,886 | 811,127.0 | 7,758.558928411383 | 10,454,609 |
| Fulton | 68,503.5 | 6,663.38864149688 | 7,120 | 68,503.5 | 6,663.38864149688 | 1,028,058 |
| Appling | 2,284.5 | 13,271.174625304984 | 263 | 2,284.5 | 13,271.174625304984 | 17,214 |

Gold values equal the bronze response values.

Cause set in gold (2024): 50 values = 48 specific NCHS causes + `all` + `all_other_causes`. Manifest `cause.unmapped_count` = 0.

### P4 — Suppression on 1-4 deaths

Sampled rows where `ypll_rate_per_100k` is NULL, `num_ypll_75 > 0`, `num_population_under_75 > 0`, and the row is not `race_unknown`/`all_other_causes`. From the 2024 bronze `nchs_c01_none` response:

| Cause | Deaths | Source YPLL Rate |
|-------|-------:|-----------------:|
| Meningococcal Infection | 3 | -5 |
| Salmonella Infections | 2 | -5 |
| Syphilis | 2 | -5 |

All sampled NULL rates correspond to OASIS `-5` (suppressed on 1-4 deaths).

### P5 — No-population mask and `race_unknown`/`all_other_causes`

Across all years:

```text
num_population_under_75 = 0 and num_ypll_75 = 0, rate NULL:  33,132 rows
num_population_under_75 = 0 and num_ypll_75 > 0, rate NULL:      18 rows
race_unknown or all_other_causes with a non-NULL rate:            0 rows
```

The 33,132 masked cells match the sum of the per-year `masked_values` entries in the manifest (excluding `all_other_causes`, the residual). The 18 anomalous rows are the `no_population_under_75_rows_with_years_lost` note in the manifest:

```text
2007: 2, 2011: 2, 2013: 2, 2016: 2, 2020: 4, 2021: 4, 2025: 2
```

All 18 are small `asian` or `pacific_islander` groups in single counties. OASIS codes their rate as `-2` (no rate: population denominator zero); the transform keeps the years lost and NULLs the rate, exactly as documented.

### P6 — Additivity checks

For every place-year-demographic, summed `num_ypll_75` across all causes except `all` and compared to the `all` row; including `all_other_causes`, mismatches = **0**.

For every place-year-cause, summed `num_ypll_75` across:
- the eight race groups (including `race_unknown`) and compared to `demographic == 'all'`; mismatches = **0**.
- `male` + `female` and compared to `demographic == 'all'`; mismatches = **0**.

Same population-sum checks across race groups and sexes: mismatches = **0**. Population is constant across causes for a given place-group-year.

### P7 — COVID-19 pre-2020

```text
rows with cause = 'covid_19', year < 2020, num_ypll_75 != 0: 0
```

### P8 — Value sanity

```text
negative num_ypll_75:             0
negative num_population_under_75: 0
negative ypll_rate_per_100k:      0
values not ending in .0 or .5:    0
```

### P9 — Pinned figures / top causes

Georgia 2024 all-cause YPLL = 811,127.0, rate = 7,758.56, population = 10,454,609. Top three specific causes of years lost in 2024 are `unintentional_injuries`, `diseases_of_heart`, `malignant_neoplasms`, matching the pinned order in `transform.py`. Highest key metric in the dataset: 2004, county `13135`, `native_american`, `all`, rate 80,841.12, years lost 1,038.0 — identical to the manifest's `prose_facts.highest_key_metric`.

## Required fixes

None.

## Observations (not must-fix)

1. **Zero-population, non-zero YPLL rows.** Eighteen rows have `num_population_under_75 = 0` but `num_ypll_75 > 0`. This is an OASIS source inconsistency (the mortality module reports deaths for a race group that the population module estimates has zero residents under 75). The transform handles it exactly as its documented decision 6/7: rate is NULL, years lost are preserved. No code change is required, but consumers should be aware that these rows exist and are flagged by the `no_population_under_75_rows_with_years_lost` manifest note.

2. **Rate suppression is death-driven, not year-driven.** A row can have hundreds of years lost and still have a NULL rate if the underlying death count is 1-4. This matches OASIS's `-5` rule and is correctly described in the contract's `null_meaning`.

## Phase 5 — code audit

The transform (`src/etl/health/oasis/premature_death_ypll_nchs_rankable/transform.py`) delegates decoding, residual calculation, population joins, and validation to the shared helpers `_rate_topic.py` and `_ypll.py`. No per-topic silent-failure constructs were found:

- `_dtt.decode` raises if the value count does not equal `rows × measures`.
- `_ypll.mask_no_population_rate` explicitly raises if a zero-population row carries a published non-zero rate.
- `_ypll.check_ypll_rate` (used by the quality check) proves the rate formula on every published row.
- `facts()` re-derives the prose figures from the gold frame and raises on mismatch.
- The transform runs `validate_output` and `run_topic_validation`; the latter produced 22 passing checks.

The only mutation made by this review is the creation of this report file.
