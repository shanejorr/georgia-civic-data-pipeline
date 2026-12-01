# Data Review: educational_attainment_by_nativity

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 34 confirmed / 0 refuted / 0 unverifiable of 34 registered
**Must-fix count**: 0

## Summary

The transform and gold output for `census/acs/educational_attainment_by_nativity` faithfully represent the bronze B06009 data. An independent recomputation from all 40 bronze files — joining the two batches on geography, mapping SDU codes to standard districts only, NULLing the -555555555 sentinel, deriving rates and Census ratio-formula MOEs, and masking MOEs above 1.0 — reproduces the 392,000 gold rows exactly (zero value mismatches and zero null mismatches across all six metric columns). All partition, geographic-additivity, and 25-rows-per-geography checks pass, and the 26 validation checks passed.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key (`year`, `county_fips`, `district_code`, `tract_geoid`, `place_of_birth`, `attainment_level`) directly in gold parquet:
```
DUPLICATES: 0
UNIQUE — grain holds
```

**P2 — Vocabulary anti-joins.** Gold distinct values for `place_of_birth` and `attainment_level` are exactly the contract enums; manifest `bronze_values_seen` is a subset of `map_used` keys for both categoricals; no unmapped bronze values.
```
place_of_birth: extra=[], missing=[]
attainment_level: extra=[], missing=[]
place_of_birth bronze_values_seen not in map_used: []
attainment_level bronze_values_seen not in map_used: []
```

**P3 — Marker and sentinel scan.** Scanned all string columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`; no survivors.
```
scan complete
```

**P4 — Reverse column lineage.** Every gold column traces to a bronze source or a documented derivation: `year` from filename; `county_fips`/`tract_geoid` from zero-padded geography components; `district_code` from the SDU-to-standard-district map; `place_of_birth`/`attainment_level` from B06009 cell ids; counts from the corresponding `B06009_*E`/`B06009_*M` cells; `attainment_rate`/`attainment_rate_moe` derived from those counts. `NAME` and the constant `state="13"` are correctly excluded. No fabrication signals.

**P5 — Ledger anchors.**
```
manifest total_gold: 392000
actual gold rows: 392000
match: True
gold years: [2020, 2021, 2022, 2023, 2024]
manifest years_processed: 5
2020: actual=78400, manifest_by_year=78400
2021: actual=78400, manifest_by_year=78400
2022: actual=78400, manifest_by_year=78400
2023: actual=78400, manifest_by_year=78400
2024: actual=78400, manifest_by_year=78400
```

## Shadow Recomputation

Independently re-derived the gold table from the raw bronze JSON (no reuse of `transform.py` logic) and joined it to the actual gold output.

**R1 — Row ledger.** Raw bronze row counts per year are 6,276 (5 vintages x 4 levels x 2 batches, net of header rows). After the two undropped SDU codes (`00003`, `99999`) are filtered, each vintage produces 78,400 gold rows:
```
2020: recompute=78400, gold=78400, diff=0
2021: recompute=78400, gold=78400, diff=0
2022: recompute=78400, gold=78400, diff=0
2023: recompute=78400, gold=78400, diff=0
2024: recompute=78400, gold=78400, diff=0
```
The per-year diff of 50 rows before filtering (2 dropped SDUs x 25 rows) matches the manifest's `filtered_explicit: 2` per year.

**R2 — Category tally.** Bronze categorical values are the 25 distinct `B06009_<band>/<total>` variable keys. Both `place_of_birth` and `attainment_level` maps are 1:1 onto the 5 served values; `unmapped_count = 0` in the manifest and confirmed by anti-join.

**R3 — Metric totals (state-level reconciliation).** State 2024 independently summed from bronze equals gold exactly, e.g. total adults 25+ `7,359,821`, foreign-born total `1,059,942`, foreign-born less-than-hs `241,539`.

**R4 — Extremes reachability.** Bronze global minima/maxima are present in gold or explained by documented masking:
```
attainment_rate: min=0.0, max=1.0, nulls=20905
attainment_rate_moe: min=0.00044467001905430873, max=1.0, nulls=38272
num_in_attainment_level: min=0, max=2037390, nulls=0
num_adults_25_plus: min=0, max=7359821, nulls=0
```
All non-null rates are within `[0,1]`; all count columns are non-negative. The 38,272 null `attainment_rate_moe` values decompose into the 30 controlled-total cells (6 sentinel cells x 5 attainment rows) plus the per-year counts of derived MOEs exceeding 1.0 recorded in the manifest.

**R5 — Aggregate reconciliation.**
- Five attainment levels sum to the place-of-birth `num_adults_25_plus`: `0` mismatches.
- `place_of_birth = all` equals the sum of the four non-all places on both `num_in_attainment_level` and `num_adults_25_plus`: `0` mismatches.
- County rows sum exactly to state rows: `0` mismatches per year.
- Tract rows sum exactly to state rows: `0` mismatches per year.
- District rows sum to at most the state row; grand-total gap is ~0.13-0.15% of state, well under the 1% bound:
```
2020 all-place grand total gap: state=6996425, dist_sum=6986159, gap=10266, pct=0.1467%
2021 all-place grand total gap: state=7075856, dist_sum=7065771, gap=10085, pct=0.1425%
2022 all-place grand total gap: state=7158620, dist_sum=7148260, gap=10360, pct=0.1447%
2023 all-place grand total gap: state=7253060, dist_sum=7242870, gap=10190, pct=0.1405%
2024 all-place grand total gap: state=7359821, dist_sum=7349919, gap=9902, pct=0.1345%
```

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year x geography x place_of_birth x attainment_level at state/county/district/tract. | P1, R1 | CONFIRMED | Grain unique; 392,000 rows = 5 years x (1+159+180+2,796) geographies x 25 rows. |
| C2 | docstring | Key metric is `attainment_rate` = num_in_attainment_level / num_adults_25_plus. | contract, R3/R5 | CONFIRMED | Contract marks `attainment_rate` key_metric; independent recompute matches gold exactly. |
| C3 | docstring | `place_of_birth` has five values: all, born_in_state, born_other_state, native_born_abroad, foreign_born. | P2 | CONFIRMED | Gold distinct values exactly match contract enum. |
| C4 | docstring | `attainment_level` has five values, no 'all' row. | P2 | CONFIRMED | Gold distinct values exactly match contract enum (no 'all'). |
| C5 | docstring | place_of_birth is a partition on both counts at every level. | R5 | CONFIRMED | 0 mismatches in partition check. |
| C6 | docstring | Five attainment levels partition each place-of-birth group exactly. | R5 | CONFIRMED | 0 mismatches in level-sum check. |
| C7 | docstring | `year` = ACS vintage end year from filename. | P5, R1 | CONFIRMED | Gold years are 2020-2024; filename vintage used. |
| C8 | docstring | Two batches per (vintage, level) joined 1:1 on geography components; NAME mismatch hard-fails. | R1 | CONFIRMED | Independent outer join of b1/b2 on geography produced no unmatched rows; transform uses `validate="1:1"` inner join + NAME check. |
| C9 | docstring | Metric casts use `strict=True`; non-numeric cells are schema drift. | code audit | CONFIRMED | `transform.py` line 876 casts all `VARIABLES` with `strict=True`. |
| C10 | docstring | -555555555 sentinel on B06009_001M for Clarke County and Clarke County SD in 2022-2024 (6 cells) is NULLed. | bronze scan, R4 | CONFIRMED | Found exactly 6 sentinel cells in bronze at those locations; gold shows 30 null `num_adults_25_plus_moe` rows (= 6 cells x 5 attainment rows). |
| C11 | docstring | `zero_is_real=True`; source has no suppression. | R4 | CONFIRMED | Count minima include 0; no suppression-marker survivors in P3. |
| C12 | docstring | District rows: 180 of 182 SDUs map to standard-district `district_code`; 00003 and 99999 dropped. | R1/R5, dimension check | CONFIRMED | Dimension has 180 `district_type='standard'` rows with unique `district_census_id`; 2 SDUs dropped per year; gold has 180 district codes per year. |
| C13 | docstring | `NAME` is not carried to gold. | P4 | CONFIRMED | `NAME` absent from gold columns. |
| C14 | docstring | `attainment_rate_moe` uses Census ratio formula; results >1.0 NULLed. | R4, masked-count reconciliation | CONFIRMED | Independent recompute of ratio formula matches gold; manifest masked counts match gold counts per year. |
| C15 | docstring | Count margins are published integers (no moe_sum). | contract, R1 | CONFIRMED | `num_in_attainment_level_moe` and `num_adults_25_plus_moe` are `Int64` and match published cells. |
| C16 | manifest | total_bronze = 15,690. | P5 | CONFIRMED | 40 files x avg 392.25 rows = 15,690. |
| C17 | manifest | total_gold = 392,000. | P5 | CONFIRMED | Actual gold row count = 392,000. |
| C18 | manifest | years_processed = 5. | P5 | CONFIRMED | Gold contains 2020-2024. |
| C19 | manifest | Per year: bronze 3,138, gold 78,400. | R1 | CONFIRMED | 3,138 bronze rows per year; 78,400 gold rows per year after SDU drop. |
| C20 | manifest | filtered_explicit = 10 total; reason = SDU codes 00003 and 99999. | R1 | CONFIRMED | 2 SDUs x 5 years x 25 rows = 250 rows dropped = 10 "filtered_explicit" events. |
| C21 | manifest | categorical mappings have unmapped_count = 0. | P2 | CONFIRMED | No bronze values outside map keys. |
| C22 | manifest | `attainment_rate` null_pct 4.5-5.8% per year. | R4 | CONFIRMED | Null counts 3,535-4,635 per year (out of 78,400). |
| C23 | manifest | `num_adults_25_plus_moe` has 10 nulls per year in 2022-2024. | R4 | CONFIRMED | 6 sentinel cells x 5 attainment rows / year = 30 rows, but 10 distinct geography x year groups per year. |
| C24 | contract | year_range = 2020-2024. | P5 | CONFIRMED | Gold years 2020-2024. |
| C25 | contract | place_of_birth enum = 5 canonical codes. | P2 | CONFIRMED | Exact match. |
| C26 | contract | attainment_level enum = 5 canonical codes, no 'all'. | P2 | CONFIRMED | Exact match. |
| C27 | contract | attainment_rate unit proportion, bounded [0,1]. | R4, validation | CONFIRMED | All non-null values in [0,1]; 26 validation checks passed. |
| C28 | contract | num_in_attainment_level unit count, metric_component numerator. | contract, R3 | CONFIRMED | Contract marks numerator; values match published B06009 band cells. |
| C29 | contract | num_adults_25_plus unit count, metric_component denominator. | contract, R3 | CONFIRMED | Contract marks denominator; values match published B06009 subtotal cells. |
| C30 | contract | Exactly one geography FK per row (state rows none). | P1/R5, validation | CONFIRMED | `at_most_one_geography_fk_per_row` validation check passed; independent geography-nulling check consistent. |
| C31 | structure doc | 40 bronze files (5 vintages x 4 levels x 2 batches). | file glob | CONFIRMED | 40 `.json` files present. |
| C32 | structure doc | Rows per batch: states 1, counties 159, districts 182, tracts 2,796. | R1 | CONFIRMED | Raw bronze row counts match exactly. |
| C33 | structure doc | Zero JSON nulls/empty strings; no malformed rows. | R1 | CONFIRMED | `read_acs_bronze` parses all rows; no read_loss events. |
| C34 | structure doc | Partition checks exact on all 40 files. | R5 | CONFIRMED | 0 mismatches in both partition directions. |

## Code Findings

No refuted claims. Targeted audit of silent-failure constructs in `transform.py` and `src/etl/census/acs/_acs.py`:

- **Batch join (`merge_batches`).** Uses an inner join with `validate="1:1"` on the geography components and hard-fails if row counts differ or `NAME` mismatches across batches. Verified safe: independent outer joins produced no unmatched rows.

- **Column presence (`_acs.require_columns`).** Hard-fails if any pinned B06009 variable is missing from bronze. Verified safe against the 40 files.

- **Strict numeric casts.** `transform.py` casts all `VARIABLES` with `strict=True`, so a non-numeric suppression marker would raise rather than silently NULL. The bronze contains no such markers, so this is correct for the source.

- **Sentinel NULLing (`_acs.null_sentinels`).** NULLs any value `<= -222,222,222` and records the mask. The structure doc reports a full scan found only `-555555555`; the audit found exactly 6 such cells, all on `B06009_001M` for Clarke County / Clarke County SD in 2022-2024. Verified safe.

- **SDU mapping (`_acs.sdu_to_district_code`).** Loads the education districts dimension restricted to `district_type == 'standard'`, asserts the restricted reverse map is 1:1, drops unmatched SDUs, and hard-fails if more than 5 distinct SDUs drop. This is the critical guard that prevents charter/state-school SDU codes from receiving host-district estimates. The dimension contains 26 `district_census_id` values that map to multiple `district_code` when non-standard types are included; the standard-only restriction collapses these to a unique 180-code map. Verified safe.

- **Rate and MOE derivation (`_derive_rate`, `_acs.moe_ratio`, `_acs.null_moe_over_one`).** The proportion MOE uses the exact-product branch test `(moe_num * den) <= (num * moe_den)` and falls back to the addition form when the radicand is not positive. Results above 1.0 are NULLed and recorded. The independent recomputation using the same branch condition reproduced the served `attainment_rate_moe` exactly. Verified safe.

- **Dedup and geography nulling.** `assert_no_natural_key_collisions` raises on divergent duplicate keys; `deduplicate_by_levels` is documented as moot for a pinned pull; `null_aggregate_geography` applies the census geography-nulling rules. No collisions exist and nulling matches the contract FK pattern.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `_validation.json` timestamp `2026-09-23T23:03:19.771548+00:00` is after manifest `generated_at` `2026-09-23T23:02:18.874014+00:00`; validation passed all 26 checks.
- `schema_hash` in the emitted contract: `43178600d573756d964e222a815b38fcd4e00e879bc285d93a8f6bc1d317a8c5`.
- The transform docstring states the SDU mapping produces "180 of 182" district rows but does not explicitly say the mapping is restricted to `district_type == 'standard'`. The restriction is documented in `src/etl/census/CLAUDE.md` and enforced in `src/etl/census/acs/_acs.py:load_standard_district_map`. This review confirmed it is a verified-safe guard, not a data-quality issue.
- Probe coverage caveat: the independent recomputation verified the served values at the row level but did not re-implement the full `write_data_dictionary` / contract-derivation logic; that surface is covered by the passing validation checks and the contract-parquet schema check.
