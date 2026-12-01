# Data Review: disability_by_type

**Date**: 2026-10-27
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is accurate to bronze. An independent reconciliation compared 7,745,920 published bronze cells (B18102-B18107 and the sibling S1810 rows 019-069) with their gold cells and found 0 mismatches. Every one of the 111 per-geography row recipes (type x sex x age) was checked against the live Census labels; their label digests equal the pinned digests for 2020 and 2024. The two Required Fixes are contract prose only (one MEDIUM, one LOW). Neither touches gold values, and neither changes `schema_hash`. v1 parity: N/A, since the census domain has no v1 baseline.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| demographic | 3 | 3 (Total, Male, Female) | 0 | PASS |
| disability_type | 6 | 6 (B18102-B18107) | 0 | PASS |
| age_bracket | 7 | 7 | 0 | PASS |

The contract `enum` equals `gold_values_produced` for all three columns (step 2c).

**demographic** (the Census sex label maps to the shared demographics FK, gender category):
- Total → `all` | correct: the table total, which is both sexes. `sexes_sum_to_all` passes.
- Male → `male` | correct
- Female → `female` | correct

**disability_type** (table id → key):
- B18102 → `hearing` | correct. Live title: "Sex by Age by Hearing Difficulty"; cells "With a hearing difficulty".
- B18103 → `vision` | correct ("With a vision difficulty")
- B18104 → `cognitive` | correct ("With a cognitive difficulty"); universe is age 5+
- B18105 → `ambulatory` | correct ("With an ambulatory difficulty"); age 5+
- B18106 → `self_care` | correct ("With a self-care difficulty"); age 5+
- B18107 → `independent_living` | correct ("With an independent living difficulty"); age 18+

**age_bracket** (B-table band label → key):
- Total → `all` | correct. It is the type's universe: all ages for hearing and vision, 5+ for cognitive, ambulatory and self-care, 18+ for independent living. The contract documents this.
- Under 5 years → `under_5` | correct
- 5 to 17 years → `5_17` | correct
- 18 to 34 years → `18_34` | correct
- 35 to 64 years → `35_64` | correct
- 65 to 74 years → `65_74` | correct
- 75 years and over → `75_plus` | correct

**The real recode is cell id → (type, sex, age, measure).** The manifest's `notes.row_sources` lists 111 recipes. I fetched `groups/{B18102..B18107}.json` (2024) and `acs5/subject/groups/S1810.json` (2020 and 2024). Their label digests equal the pins in `download.py` (`9e0208cbb1ccd2a2`, `1a15d2b36ae1db9e`, `c0f498bf2834afcb`, `e7b7d0b9fa750689`, `05c391b62072f74e`, `9ca06b33ce921a63`; S1810 `83cc8ae51f7710e8`). I then checked every recipe programmatically against those labels:
- the universe cell label is `Total:!!{Sex}:!!{age}:`, or the sex or table total;
- each with-cell label is `...!!{age}:!!With a/an {type} difficulty`, from the right table;
- each S1810 row sits under `DISABILITY TYPE BY DETAILED AGE!!With a/an {type} difficulty`, and C01, C02 and C03 are Total, With a disability and Percent.

Result: **111 rows checked, 0 bad.**

One label quirk is defended. S1810 rows 040, 048 and 056 (cognitive, ambulatory, self-care) are labelled "Population under 18 years" but are served as `5_17`. Those questions start at age 5, the transform asserts C01 equals the B-table 5-17 cells, and bronze confirms it: tract 13121001901 (2022) has S1810_C01_040E=668 = B18104_003E 421 + B18104_019E 247.

**2e Asian/PI (Risk 1)**: N/A. `demographic` holds sex only (`{'female': 'gender', 'male': 'gender', 'all': 'aggregate'}`). The state 2024 slice has 0 race-bucket rows.
**2f Mutual exclusivity (Risk 6)**: PASS, single convention. male and female are exclusive, `all` is their exact sum (`sexes_sum_to_all` = 0 violations), and there is no rollup alongside them.

**Row-count reconciliation**

| Year | Bronze geo rows | Filtered (explicit) | Gold geos | Rows/geo | Gold rows |
|---|---|---|---|---|---|
| 2020 | 3,138 | 2 (SDU 00003, 99999) | 3,136 | 111 | 348,096 |
| 2021 | 3,138 | 2 | 3,136 | 111 | 348,096 |
| 2022 | 3,138 | 2 | 3,136 | 111 | 348,096 |
| 2023 | 3,138 | 2 | 3,136 | 111 | 348,096 |
| 2024 | 3,138 | 2 | 3,136 | 111 | 348,096 |

- Bronze geography rows: 1 state + 159 counties + 182 SDUs + 2,796 tracts = 3,138.
- Rows per geography: 111 = hearing 21 + vision 21 + cognitive 18 + ambulatory 18 + self_care 18 + independent_living 15. Each type has (bands + 1) rows for each of male, female and all.
- Manifest `total_gold` 1,740,480 equals the actual parquet row sum of 1,740,480 (step 3b).
- The expansion factor (110.93) is identical every year.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| state / county / tract | county_fips / tract_geoid (state = all FKs NULL) | MAPPED |
| school district (unified) | district_code (via `sdu_to_district_code`) | MAPPED |
| NAME | — | CORRECTLY EXCLUDED (dimension_attribute; used only for the B↔S1810 join guard) |
| table id B18102-B18107 | disability_type | MAPPED |
| sex cell ids | demographic | MAPPED (the doc proposed `sex`; the transform docstring justifies the shared FK on exclusivity, per census CLAUDE.md) |
| age cell ids | age_bracket | MAPPED (the doc proposed `age_group`; renamed to match sibling `disability_status`) |
| with-difficulty cells (`*E`) | num_with_difficulty | MAPPED |
| group-total cells (`*E`) | num_population | MAPPED |
| (derived) | difficulty_rate | MAPPED (key metric) |
| no-difficulty cells | — | CORRECTLY EXCLUDED (not_in_gold; = total − with) |
| all `*M` | `*_moe` | MAPPED |
| S1810 rows 019-069 C01/C02/C03 (sibling bronze) | margins on `demographic='all'` rows | MAPPED (the `bronze:` field lists both dirs; freshness gate PASS on both, 240 + 240 files) |

No gold column lacks a bronze source.

## Value-Level Spot Checks

All bronze values below are quoted from raw JSON, read without transform code.

**Full reconciliation (beyond spot checks).** I mapped every published bronze cell to its gold cell through the label-verified recipes and compared them directly:
- 7,745,920 cells compared; **0 exact-metric mismatches**; 0 bronze cells without a gold row.
- num_population and num_population_moe: all 1,740,480 rows.
- num_with_difficulty and num_with_difficulty_moe: 1,552,320 rows. The remaining 188,160 are the male/female x `all` sums, checked by sample below and by `age_brackets_sum_to_all`.
- difficulty_rate_moe: all 580,160 `demographic='all'` rows equal S1810 C03 M / 100.
- S1810 C03E percent against 100 x the gold rate: 573,912 equal at one decimal, 502 differ by exactly 0.1, and 5,746 are both NULL. There are 0 presence mismatches. The 0.1 cases are half-way ties: for example Gwinnett 2021 vision `all` has gold 1.25 against published 1.3.

**4a Extreme rows**

| Metric | Gold row | Bronze | Expected → gold | Verdict |
|---|---|---|---|---|
| difficulty_rate max 1.0 | tract 13121001901, 2022, male cognitive 5_17 | B18104_003E=421 M=50; B18104_004E=421 M=50 | 421/421 = 1.0; boundary model N=421, AW=19 → 0.10659; gold 1.0 / 0.106587 | MATCH (extreme but source-published; S1810_C02_040E=421 of C01 668, C03 63.0) |
| difficulty_rate min 0 | district 660 (Fulton Co SD), 2024, all hearing under_5 | B18102_004E=0, _023E=0 (M 34, 34); S1810_C01_021E=36187 M=1427; C02_021M=34; C03_021E=0.0 M=0.1 | 0/36,187; moe 0.001 | MATCH |
| difficulty_rate_moe max 1.0 | tract 13021013702, 2020, all hearing under_5 | S1810_C01_021E=12 M=24; C02_021E=0 M=14; C03_021E=0.0 M=100.0 | 100/100 = 1.0 | MATCH |
| difficulty_rate_moe min | district 638 (Coweta), 2024, female self_care 18_34 | B18106_022E=15794 M=159; _023E=2 M=5 | subtraction form √(25 − p²·159²)/15794 = 0.00031657 | MATCH |
| num_with_difficulty max | state 2024 ambulatory all/all | S1810_C02_047E=676576 M=7962; sum of 10 B18105 with-cells = 676576; B18105_001E=10110238 M=2378; C03_047M=0.1 | 676576 ±7962, pop 10110238 ±2378, rate moe 0.001 | MATCH |
| num_with_difficulty_moe max | state 2020 ambulatory all/all | S1810_C02_047E=666249 M=8489 | 8489 | MATCH |
| num_with_difficulty_moe min 1 | tract 13121001002, 2020, all hearing all | S1810_C02_019E=10 M=1; B18102_013E=10 M=1 (the other 11 cells 0 ±20) | 10 ±1 as published | MATCH (source quirk; the B cell carries ±1 too) |
| num_population max | state 2024 vision all/all | B18103_001E=10746448 M=2162; C02_029E=285161 M=6193 | as published | MATCH |
| num_population min 0 | tract 13007960200, 2020, female hearing under_5 | zero cell | 0, rate NULL | MATCH |
| num_population_moe max | tract 13135050556, 2020, all hearing all | B18102_001E=9379 M=5676; S1810_C02_019E=111 M=112; C03_019M=1.5 | 9379 ±5676; rate moe 0.015 | MATCH |
| num_population_moe min 1 | county 13249 (Schley), 2020, all hearing all | B18102_001E=5215 M=1; C02_019E=213 M=87; C03_019M=1.7 | 5215 ±1; 213 ±87; 0.017 | MATCH |

**4b Ordinary traces (one or more per vintage and level)**

| Trace | Bronze | Gold | Verdict |
|---|---|---|---|
| Appling 13001, 2024, male hearing 75_plus | B18102_018E=555 M=57; _019E=132 M=75 (structure doc sample "132 ±75") | rate 0.237838, moe 0.132909 (subtraction form) | MATCH |
| Appling 2024, male ambulatory 75_plus | B18105_015E=555 M=57; _016E=151 M=81 | 0.272072 / 0.143246 | MATCH |
| Appling 2024, all independent_living all | B18107_001E=13676 M=49; with-cells 48+252+42+79+31+218+38+147 = 855; S1810_C02_063E=855 M=228; C03_063E=6.3 M=1.7 | 855 ±228 / 13676 ±49 / 0.0625 ±0.017 | MATCH |
| Appling 2024, all ambulatory 65_74 | B18105_012E=1003 + _028E=1040 = 2043; S1810_C01_053E=2043 M=83; C02_053E=219 M=97; C03_053M=4.8 | 219 ±97 / 2043 ±83 / moe 0.048 | MATCH |
| state 2021, female self_care 35_64 | B18106_025E=2117884 M=1744; _026E=47751 M=1846 | 0.022547 ±0.000871 | MATCH |
| tract 13001950100, 2023, all vision 18_34 | B18103_009E=539 + _028E=158 = 697 = S1810_C01_034E (M 247); C02_034E=7 M=12; C03_034M=1.9 | 7 ±12 / 697 ±247 / moe 0.019 | MATCH |
| district 660, 2020, all cognitive all | B18104_001E=555411 M=1483; 10 with-cells sum 20785 = S1810_C02_039E (M 1860); C03_039M=0.3 | 20785 ±1860 / 555411 ±1483 / 0.003 | MATCH |
| Chatham 13051, 2022, all independent_living 35_64 | B18107_006E 48689 + _019E 55878 = 104567 = S1810_C01_066E (M 302); C02_066E=5062 M=649; C03_066M=0.6 | MATCH | MATCH |

**Male/female all-ages rows (summed count, `moe_sum` with the zero-estimate rule, `moe_ratio`), recomputed independently from bronze:**

| Row | Independent result | Gold | Verdict |
|---|---|---|---|
| tract 13121001002 2020 male hearing | with 10, moe √(20² + 1²) = 20.024984 (only the largest zero-cell margin enters); pop 4535 ±431; rate moe 0.004410677 | equal | MATCH |
| Appling 2024 male hearing | 735 ±205.248630; 9104 ±214; 0.022464871 | equal | MATCH |
| Fulton 13121 2022 female independent_living | 20718 ±1369.885762; 430771 ±326; 0.003179871 | equal | MATCH |
| district 660 2021 female cognitive | 10940 ±1119.537851; 293219 ±2725; 0.003802318 | equal | MATCH |

**4c Sentinel year-attribution (Risk 3)**: N/A. `year` is the filename vintage. Every `20[0-2][0-9]` hit in transform.py is in prose or an example (lines 8, 1134, 1136, 1165, 1258-1259, 1332, 1347).

**4d Aggregate reconciliation (Risk 4)**: PASS.
- The transform derives both-sexes and all-ages rows by NULL-propagating sums with no `.mean()`. It asserts them equal to S1810, and my full reconciliation confirms them.
- Aggregates come from bronze, so the feasibility screen applies. County→state and tract→county exactness are contract checks and pass.
- District screen: the 180 district rows sum to 0.9938-1.0000 of the state universe and 0.9807-1.0000 of the state with-count, with 0 groups over the state. The shortfall is the dropped Fort Stewart SDU 00003 and remainder SDU 99999.
- No county, district or tract child exceeds the state row.

**4e Dedup tie-break (Risk 5)**: N/A. Each (vintage, level) has one pinned pull, and `assert_no_natural_key_collisions` passed.

**4f Suppression semantics**: PASS. Tract 13121001002, 2020, all hearing under_5 has S1810_C03_021E=-666666666.0, C03_021M=-222222222.0 and C01_021E=0 ±20. Gold has difficulty_rate NULL, difficulty_rate_moe NULL, counts 0 ±20 and num_population 0 ±20. The B tables carry no sentinels.

## Validation Cross-Read

- `_validation.json`: passed=true, 26 pass / 0 fail / 0 warning. `contract_parquet_schema` (20 files), `grain_uniqueness`, `contract_quality_sql` (28 checks) and `foreign_keys` (180 districts, 159 counties, 2,796 tracts, 3 demographics) all pass.
- Freshness: transform mtime 02:40:10Z ≤ manifest 02:40:56Z ≤ validation 02:41:53Z. FRESH, with 0 read-loss events.
- Contract `schema_hash`: `3a04454cf59745dac8700f5269ead3b2f94f2938f043c0de9801bf3d67162919`.

**§4b masking audit (5b)**
- `_acs.null_sentinels` (S1810 C03 on zero universes): the manifest records 5,770 C03E + 5,770 C03M. My independent count over the 37 rows read is 5,746 on kept geographies plus 24 on the dropped SDUs = 5,770. The 5,746 kept equals the 5,746 gold `all` rows with num_population = 0 and a NULL rate.
  - Documented in difficulty_rate `null_meaning` and the limitations.
  - The header-row C01 cells (-888888888, 94,080 kept) are never read because they are excluded from `SUBJECT_VARIABLES`.
- `_acs.null_moe_over_one` (derived margin > 1.0): the manifest records 9,789, equal to the 9,789 male/female rows that have a rate but a NULL margin.
  - 9,377 are boundary rows (max N = 12, matching the contract's "12 people or fewer"); 412 are interior rows (max N = 126).
  - By level: 9,755 tract, 18 district, 16 county.
  - Documented in difficulty_rate_moe `null_meaning`. The range guard is `difficulty_rate_moe_within_unit_interval` [0, 1].
- Published S1810 margins equal to 1.0: 1,660 `all` rows, all with boundary rates and universes of 1-12. They are not masked, because the mask is strictly > 1.0, and they are served as published, as documented.
- Verdict: PASS. Every mask is recorded, documented and range-guarded.

**§15b coverage (5c)**: PASS. The authored checks cover:
- rate = components, plus the co-null rule in both directions;
- the subset bound;
- margin positivity, co-null and presence;
- the male/female `moe_ratio` reconciliation, including the boundary model;
- whole-tenth published margins and whole published count margins;
- age and sex partitions;
- shared universes across types;
- type x age structural coverage and six types per entity;
- county→state and tract→county additivity;
- one geography FK per row.

Nesting of universe floors (hearing all = sum of bands including under_5; cognitive all = 5+ bands; band universes equal across types) follows transitively from `age_brackets_sum_to_all` and `universe_shared_across_types`. I see no missing obvious invariant.

**v1 parity (5d)** — script output verbatim:
```
entry present: False
DIFFERS from v1
  v1:  None
  now: 3176d55b0c61a2749dc24b2555106008cd2ec55fb4e4c301241cdb6271023714
```
N/A: no v1 baseline. The census domain postdates `docs/rebuild/v1-baseline.yaml`, so "DIFFERS" here only reflects the missing entry.

## Cross-Era Consistency

- Single era: a pinned API pull with label digests identical 2020-2024 (verified against the live groups JSON for 2020 and 2024). There are no overlap years.
- **3c cross-year NULL sweep**: no column is about 100% NULL in any year, and none is NULL in every year.
- **3d continuity (state rows, all adjacent pairs)**:
  - Year-over-year ratios: difficulty_rate 0.686-1.372; num_with_difficulty 0.681-1.353; num_population 0.982-1.066; count margins 0.70-1.48; difficulty_rate_moe 0.667-2.000.
  - No jump of 10x or more, and no shift that reverts the following year.
  - Every rate swing above 15% is an under_5 hearing or vision cell with a relative margin of about 25-30% (for example 2024 male vision under_5: 859 ±272).
  - The rate-margin 2.0x is 0.1 → 0.2 point rounding of published S1810 margins.
- State all/all series are smooth. Ambulatory runs 6.89% → 6.69%; cognitive rises 5.12% → 5.60%; the 2024 values match the structure doc (6.7%, 5.6%, 5.8%, 3.3%, 2.7%, 2.5%).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns` on all 408 B variables and on SUBJECT_VARIABLES; `expected_batches` 12 + 9; 1:1 joins with a NAME guard |
| Era routing | PASS | single era; filename regexes raise on an unknown file or level |
| Filter logic | PASS | only SDUs 00003 and 99999 are dropped (2 per year, recorded under `filtered_explicit_by_reason`, documented in limitations) |
| Normalization map completeness | PASS | 6 tables x 3 sex labels x 7 age labels cover every band in the structure doc; `replace_strict` everywhere |
| `strict=False` casts | PASS | none; all casts `strict=True`; S1810 counts proven whole before the Int64 cast |
| Dedup keys + tie-break | PASS | collision guard plus a moot dedup (one row per key per pull) |
| Year extraction | PASS | vintage from the filename; `year` literal per (vintage, level) group |
| §4b masks (5b) | PASS | see the audit above |
| Contract prose fidelity | FLAG | limitations and purpose misattribute the all-ages universe margin to S1810 (Fix 1); fabricated `num_population` example (Fix 2) |

## Required Fixes

### Fix 1: Limitations misattribute the all-ages universe margin to S1810
- **Severity**: MEDIUM
- **Issue**: The served `limitations` says "on demographic 'all' rows every margin is the Census's own, from subject table S1810", and `purpose` says "with subject table S1810's published margins for both-sexes figures". On the `demographic='all'` x `age_bracket='all'` rows (6 per geography; 94,080 rows), `num_population_moe` is the B-table total cell margin (`B1810x_001M`), not an S1810 value. S1810 publishes no universe for a type's all-ages header row.
- **Evidence**: The sibling `bronze-data-structure.md` (disability_status), Suppression Markers, says: "`S1810_C01_019E/M, 029, 039, 047, 055, 063` | `-888888888` (not applicable) in every file at every level: the C01 'total' column has no value on a disability-type header row". My cell reconciliation matched gold state 2024 ambulatory all/all `num_population_moe` 2378 to `B18105_001M=2378`. The transform's own docstring (lines 64-65) and the `num_population_moe` column description state the correct source ("the all x all universe is the table's own published total 001").
- **Location**: `LIMITATIONS` (the "Margins:" sentence) and the `description=` passed to `write_data_dictionary` in `_emit_contract()`, in transform.py
- **Suggested fix**: Reword the limitations to say that on demographic 'all' rows every margin is the Census's own published margin: S1810's for the with-difficulty count, the rate and the age-band universes, and the B-table total cell's for the all-ages universe. Adjust `purpose` the same way, or drop "for both-sexes figures". This is prose outside `schema_hash`, so there is no version bump. Re-run the transform to re-emit the contract.

### Fix 2: Contract example values are not real gold values
- **Severity**: LOW
- **Issue**: The `num_population` example `10071520` appears in no gold row. It and the `difficulty_rate` example `0.0672` form an invented pair with the real `num_with_difficulty` example `676576`: 676,576 / 10,071,520 = 0.0672. The real Georgia 2024 ambulatory all/all row is 676,576 / 10,110,238 = 0.06692. Examples are served grounding context (schema endpoint and MCP `describe_dataset`).
- **Evidence**: The gold query `num_population == 10071520` returns 0 rows. State 2024 universes are ambulatory, cognitive and self_care 10,110,238; hearing and vision 10,746,448; independent_living 8,207,480. The structure doc says "ambulatory 676,576 (6.7% of universe)".
- **Location**: `_contract_columns()` `example` entries for `difficulty_rate` and `num_population`, in transform.py
- **Suggested fix**: Use the real row, `difficulty_rate` 0.0669 and `num_population` 10110238, keeping `num_with_difficulty` 676576. This is outside `schema_hash`.

## Notes

- The 111 recipes and the full 7.7M-cell reconciliation make this review value-complete for every published cell. Derived cells (male/female all-ages counts, their `moe_sum`, and male/female `moe_ratio` margins) are covered by contract checks plus 4 independent recomputations, all exact.
- Extreme-but-real source values are preserved correctly. Some tract cells show 100% rates on large universes, all published by the Census in both the B and S tables. Examples:
  - tract 13121001901, 2022: male 5-17 cognitive 421 of 421, with female 0 of 247;
  - tract 13089023435, 2021: ambulatory 65-74 320 of 320.
  These are ACS small-sample weighting artifacts. The limitations already say tract margins can be large.
- Optional prose tightening, not a fix: the `difficulty_rate_moe` description says "a universe of about 12 people or fewer carries 1.0 there". Every 1.0 is indeed at N ≤ 12, but only on boundary (0% or 100%) rates. 145 `all` rows with 0 < N ≤ 12 and interior rates carry smaller published margins (for example 0.5, 0.545).
- Code comment only, not served: the transform docstring says `age_bracket` "values match `population_by_age`". population_by_age uses 18_24, 25_44, 45_64 and 65_plus, so only under_5, 5_17 and all are shared. The column name matches; the bands match `disability_status`.
- Live label files were fetched to the session scratchpad for verification. Nothing in the repo was changed except this report.
