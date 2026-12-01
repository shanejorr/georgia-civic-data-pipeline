# Data Review: overdose_deaths

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 26 confirmed / 0 refuted / 0 unverifiable of 26 registered
**Must-fix count**: 0

## Summary

All registered claims survived independent probes. The shadow recomputation rebuilt the 954 annual Drug_OD rows directly from the shared bronze CSV, matched the manifest's row ledger, category tally, metric totals and extremes, and confirmed every quality invariant the contract asserts. No silent-failure construct in the transform or shared `_miov.py` has a dangerous input present in bronze that would pass unchecked.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year`, `county_fips`, `tract_geoid`: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** `rate_modeled` values in gold are `[False, True]` (boolean, no enum declared). `tract_geoid` is non-null on 0 rows; `county_fips` is null on 0 rows; all 159 `county_fips` values are 5-digit strings starting with `13`. No bronze `rate_m` value outside `{0.000000000000000, 1.000000000000000}` was seen.

**P3 — Marker and sentinel scan.** No surviving `'*'`, `'**'`, `'TFS'`, `'N/A'`, `'ALL'`, `'Statewide'`, `'-999'`, or `'1-9'` markers were found in any gold string column.

**P4 — Reverse column lineage.** Every gold column traces to bronze: `year` ← `period`, `county_fips` ← `geoid`, `tract_geoid` ← constant NULL, `death_rate_per_100k` ← `rate`, `death_rate_per_100k_ci_lower/upper` ← `rate_m_ci` split, `num_deaths` ← `count_sup`, `rate_modeled` ← `rate_m`.

**P5 — Ledger anchors.** Actual gold rows: `954`; manifest `total_gold`: `954`. Years in gold: `[2019, 2020, 2021, 2022, 2023, 2024]`; 159 rows per year, matching the manifest's `by_year` and the bronze county count.

## Shadow Recomputation

**R1 — Row ledger.** Reading bronze `miov_county_psx4-wq38_2026-10-24.csv` and keeping only `intent == 'Drug_OD'` and `period != 'TTM'` yields exactly 159 rows per calendar year for 6 years (`954` total). Gold has the same 159 rows per year. MATCH.

```
bronze_rows: [159, 159, 159, 159, 159, 159]
gold_rows:   [159, 159, 159, 159, 159, 159]
years:       [2019, 2020, 2021, 2022, 2023, 2024]
```

**R2 — Category tally.** Bronze `rate_m` values are only `0.000000000000000` (370 rows) and `1.000000000000000` (584 rows). Gold `rate_modeled` is `False` on 370 rows and `True` on 584 rows. No unmapped bronze value exists.

**R3 — Metric totals.** For non-suppressed (`count_sup != '1-9'`) Drug_OD annual rows, the bronze count sum per year equals the gold `num_deaths` sum per year exactly:

```
year  bronze_sum_count  gold_sum_count
2019  967               967
2020  1438              1438
2021  2016              2016
2022  2201              2201
2023  2086              2086
2024  1583              1583
```

Bronze non-null rates (excluding `-999`) rows: `924`; gold non-null `death_rate_per_100k` rows: `924`. Zero rate diffs > `1e-9`. The 554 modeled-interval rows in bronze (`rate_m_ci` `lo-hi`) split into `death_rate_per_100k_ci_lower/upper` with zero diffs > `1e-9`.

**R4 — Extremes reachability.** Bronze maximum rate (excluding `-999`) is `76.4`; gold maximum is `76.4`. Bronze maximum count is `302`; gold maximum is `302`. Bronze zero-count rows: `99`; gold zero-count rows: `99`. Bronze `-999` rate rows: `30`; gold `death_rate_per_100k` NULL rows: `30`.

Documented spot values also match: Fulton County (`13121`) 2024 — bronze `count_sup=222`, `rate=20.60000000000000`; gold `num_deaths=222`, `death_rate_per_100k=20.6`. Crisp County (`13081`) 2023 — bronze `count_sup=15`, `rate=76.40000000000001`; gold `num_deaths=15`, `death_rate_per_100k=76.4`.

**R5 — Aggregate reconciliation.** Not applicable: this topic has no derived aggregate rows (no Georgia total or summed subgroup).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Topic covers unintentional/undetermined drug overdose deaths in Georgia's 159 counties, 2019-2024. | P5 + R1 | CONFIRMED | Gold: 6 years × 159 rows; all `county_fips` start with `13`. |
| C2 | docstring | Only `intent == "Drug_OD"` rows are kept; other intents feed sibling topics. | R1 + bronze scan | CONFIRMED | 954 Drug_OD annual rows kept; 5,565 non-Drug_OD rows exist in bronze. |
| C3 | docstring | Trailing 12-month (`TTM`) rows are not served; Drug_OD TTM window is April 2025 to March 2026. | Bronze scan + manifest | CONFIRMED | Bronze TTM window for Drug_OD is `"April, 2025 to March, 2026"`; gold contains no TTM rows; manifest records 159 filtered under `trailing_12_months_provisional_not_served`. |
| C4 | docstring | `count_sup == "1-9"` becomes `num_deaths` NULL. | Gold crosstab | CONFIRMED | `num_deaths` is NULL on exactly the 584 rows where `rate_modeled` is true. |
| C5 | docstring | `zero_is_real = true`: published 0 is a real zero with observed rate 0.0. | Gold crosstab | CONFIRMED | 99 rows have `num_deaths=0` and `death_rate_per_100k=0.0`; no row has one without the other. |
| C6 | docstring | `-999` sentinel in rate and interval becomes NULL. | R4 + gold null tally | CONFIRMED | Bronze has 30 Drug_OD annual `-999` rate rows; gold has 30 NULL `death_rate_per_100k` rows, all with `rate_modeled=true`. |
| C7 | docstring | `rate_m` float string `0`/`1` becomes boolean `rate_modeled`. | R2 | CONFIRMED | Bronze `rate_m` values map to gold `[False, True]` with matching counts 370/584. |
| C8 | docstring | Credible interval split into `death_rate_per_100k_ci_lower`/`_upper`. | R3 CI split | CONFIRMED | 554 modeled-interval bronze rows split to 554 gold rows with lower/upper matching to `1e-9`. |
| C9 | docstring | Rates are as published, rounded to 0.1 after float-noise check. | R3 rate diff | CONFIRMED | 924 non-null rates match bronze to `1e-9`; manifest `rate_float_noise_rounded.rows = 0`. |
| C10 | docstring | Rates are crude per 100,000 over one population; cross-intent implied-population check agrees. | Independent recompute | CONFIRMED | 261 calendar county-years have 2+ observed intents; 0 disagree. |
| C11 | docstring | No Georgia total row is built by summing counties. | P1 + P5 | CONFIRMED | Grain is county-level; 159 rows per year, no state FIPS row. |
| C12 | docstring | Fulton 2024 MIOV count is 222 (vs OASIS 229). | Documented-value check | CONFIRMED | Gold `county_fips=13121, year=2024` has `num_deaths=222`, `death_rate_per_100k=20.6`. |
| C13 | docstring | Highest rate is Crisp County 2023: 76.4 per 100,000, 15 deaths. | Documented-value check | CONFIRMED | Gold `county_fips=13081, year=2023` has `death_rate_per_100k=76.4`, `num_deaths=15`. |
| C14 | docstring/manifest | Snapshot pinned to 2026-10-24; annual data as of 2026-05-14; TTM as of 2026-10-13. | Bronze scan | CONFIRMED | File name `miov_county_psx4-wq38_2026-10-24.csv`; annual `data_as_of` all `2026-05-14T00:00:00.000`; TTM `data_as_of` `2026-10-13T00:00:00.000`. |
| C15 | manifest | One file processed, 6,678 bronze rows, 12 columns. | Bronze read | CONFIRMED | `bronze.shape = (6678, 12)`; columns match manifest list. |
| C16 | manifest | `total_gold=954`, `total_filtered=5724`, 7 years processed, 159 gold rows per year. | P5 + R1 | CONFIRMED | Gold has 954 rows; 6 calendar years × 159 + 0 TTM = 954; manifest by_year shows 159 gold rows for 2019-2024 and 0 for 2026. |
| C17 | manifest | Filter reasons: `intent_of_another_miov_topic=5565`, `trailing_12_months_provisional_not_served=159`. | Bronze scan | CONFIRMED | Non-Drug_OD rows = 5,565; Drug_OD TTM rows = 159. |
| C18 | manifest | `rate_modeled` mapping has 0 unmapped values. | R2 | CONFIRMED | Bronze `rate_m` only has the two expected values; gold counts match. |
| C19 | manifest | Metric stats (min/max/mean/null_pct) per year. | Gold recompute | CONFIRMED | Recomputed min/max/mean/null counts match manifest figures (e.g., 2023 rate max 76.4, mean 20.9694, null_pct 0.0126). |
| C20 | manifest | `source_nulls` counts for 1-9, -999 rate, -999 CI, observed-rate-no-CI per year. | Bronze scan + gold tally | CONFIRMED | e.g., 2019: 103 `1-9`, 13 `-999` rate, 56 observed-rate-no-CI rows; matches manifest. |
| C21 | manifest | `rate_float_noise_rounded.rows = 0`. | Bronze rate diff | CONFIRMED | No rate or interval bound required rounding beyond `1e-9` tolerance. |
| C22 | manifest | Coverage: 954 rows, 584 modeled, 30 no_rate, 61% modeled. | Gold recompute | CONFIRMED | `rate_modeled` true on 584 rows; `rate_modeled` true and rate NULL on 30 rows; `round(100*584/954) = 61`. |
| C23 | manifest | `implied_population_consistency`: 261 county-years with 2+ observed intents, 0 disagree. | Independent recompute | CONFIRMED | Recomputed 261 county-years; 0 have non-overlapping implied-population intervals. |
| C24 | manifest | `trailing_12_months_not_served`: Drug_OD TTM window April 2025-March 2026, recorded under 2026, 107 `1-9` rows. | Bronze scan | CONFIRMED | Drug_OD TTM label is `"April, 2025 to March, 2026"`; 159 rows; 107 have `count_sup='1-9'`. |
| C25 | manifest | Snapshot note: file name, retrieved date, empty superseded list, data_as_of by period. | File system + bronze scan | CONFIRMED | Only one snapshot CSV exists; superseded list empty; data_as_of values match. |
| C26 | contract | Year range 2019-2024; `death_rate_per_100k` is key metric; no metric_component/pooled_rates; `null_semantics` and quality checks hold. | P1-P5 + validation | CONFIRMED | `_validation.json` passed all 13 contract quality checks; schema hash `60815cc0b3fff72f6c09a94ecdd6e46c83e862ba271741fc3df4af38826bde22`. |

## Code Findings

No refuted claims to explain. The targeted silent-failure audit found the following constructs; in each case the dangerous input either does not occur in bronze or is caught by a hard failure before the construct could silently misbehave:

- `_add_years` (`_miov.py:414`) uses `pl.col("period").cast(pl.Int32, strict=False)`. A malformed non-year period would silently NULL, but `_check_snapshot_shape` (`_miov.py:384-389`) already rejects any `period` that is not `TTM` or a 4-digit year. **Verified safe.**
- `replace_strict(..., default=None)` (`_miov.py:408`) maps intent to TTM window end year. An intent without a window mapping would default to NULL, but `_fail_on` (`_miov.py:418-423`) then raises on NULL or pre-2000 year. **Verified safe.**
- `_fail_on` itself uses `condition.fill_null(True)`, a conservative default that treats uncertain rows as failures. **Verified safe.**
- `parse_values` casts `count_sup` to `Int64` only after a `when/otherwise` that routes `'1-9'` to NULL; `_stage_values` (`_miov.py:648-653`) already hard-fails any `count_sup` that is neither `'1-9'` nor digits. **Verified safe.**
- `rate_m_ci` is split with `str.extract(_CI, 1/2)`; `_fail_on` (`_miov.py:666-671`) hard-fails any non-null, non-`-999` interval that does not match the `lo-hi` pattern. **Verified safe.**
- Rates and interval bounds are `round(1)` after `_noise` is checked against `FLOAT_NOISE = 1e-9`; a value with real extra precision hard-fails. **Verified safe.**
- Snapshot pins (`check_snapshot_pins`) and documented-value pins (`check_documented_values`) raise `ValueError` if the source changes. **Verified safe.**

## Notes

- `schema_hash`: `60815cc0b3fff72f6c09a94ecdd6e46c83e862ba271741fc3df4af38826bde22`.
- Validation: `_validation.json` passed all 20 checks (13 contract quality SQL checks plus schema/grain/FK/geography checks) at `2026-10-28T08:54:45.166726+00:00`.
- The shared bronze directory is `data/bronze/health/cdc_miov/miov_county/`; this review read only the single snapshot `miov_county_psx4-wq38_2026-10-24.csv` and its generated documentation.
- No geometry, demographic, or aggregate-row claims apply; all such sections are N/A.
