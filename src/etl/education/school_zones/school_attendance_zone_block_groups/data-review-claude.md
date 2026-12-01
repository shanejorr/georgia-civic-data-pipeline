# Data Review: school_attendance_zone_block_groups

**Date**: 2026-10-04
**Reviewer**: Claude (automated data review, final round, staging working tree)
**Status**: PASS

## Summary

Gold is correct. I rebuilt all 139,190 rows from bronze with my own code, and every column of every row matches gold: 0 rows only on one side, 0 count mismatches, 0 null-pattern differences, and a largest float difference of 3.3e-16. The one input I captured from the shared tract `build` was the per-block zone weights (577 calls). I wrote everything else myself: the parse of the 159 household files and 159 P1 files, block alignment, largest-remainder apportionment, block-group sums, the sliver rule, all four shares and the largest-zone flag.

Both earlier fixes landed:
- The `zone_share_identity` check is back in the contract, and swapping two shares in a test copy makes it fail with 2 violations.
- The manifest now shows `total_bronze` 0 and the 5,444 sliver rows as the explicit drop.

The new `block_group_household_shares_sum_to_one` check passes and fires on a perturbed copy. The new household and housing-unit total checks on the `block_groups` dimension pass and trace exactly to the P.L. bronze.

v1 parity: N/A (no v1 baseline).

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| (none) | 0 | — | 0 | N/A |

`categorical_mappings` is `{}`. Bronze carries only `H1_002N` and the parts of the GEOID, so nothing is recoded. `zone_level` and `grade_level` come from the zones gold. My `zone_level` per (school, grade) equals the tract crosswalk gold's on every key, with 0 differences and 0 one-sided keys. Every value is in the contract enums (the quality SQL `*_in_allowed_values` returns 0).

- 2e Asian/PI conflation: N/A, because there is no demographic column.
- 2f Mutual exclusivity: N/A, for the same reason.

Row-count reconciliation (manifest):

| year | bronze | gold | filtered | filtered_explicit | reason |
|---|---|---|---|---|---|
| 2027 | 0 (blocks are a different grain; see `row_ledger` note) | 139,190 | 0 | 5,444 | "sliver rows: no 2020 residents, under 0.1% of the block group's land" |

This matches the tract sibling, which also reports `total_bronze` 0. My recompute agrees on the sliver drop: 144,634 rows before slivers, 5,444 slivers, 0 households in them (the manifest has `sliver_households_dropped` 0). The parquet has 139,190 rows, equal to `total_gold`. There is no `read_loss`, `masked_values` or `reclassified` section, so 0 events.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| H1_002N (block households, this topic's bronze) | num_households (zone part), num_block_group_households (sum over the block group), pct_of_block_group_households | MAPPED |
| state+county+tract+block | block_group_geoid (first 12 digits) | MAPPED; the block GEOID itself is CORRECTLY EXCLUDED |
| P1_001N (census/reference/blocks bronze, via the block layer) | num_population, num_block_group_population, pct_of_block_group_population, pct_of_zone_population | MAPPED |
| block layer land_area_m2 | pct_of_block_group_area | MAPPED |
| zones gold district_code, school_code, zone_level, grade bands | district_code, school_code, zone_level, grade_level | MAPPED |
| (derived) | is_largest_zone_for_block_group | MAPPED |

No gold column lacks a source. I checked the contract prose against the bronze doc and found no contradictions:
- The households sum (4,020,808) is confirmed by my own parse.
- "Split by area, assuming its people and households are spread evenly over its land" describes exactly what the straddle traces below show.
- `null_semantics.zero_is_real: true` is right, because P.L. counts carry no suppression.
- Each share column's `null_meaning` matches its null rows exactly (see Cross-Era Consistency).

## Value-Level Spot Checks

**Full recompute: all rows, MATCH.**

My bronze parses:
- Households: 232,717 blocks, sum 4,020,808, 0 duplicates.
- P1: 232,717 blocks, sum 10,711,908.
- Joined to the block layer: 0 blocks without a household count, 0 without a P1 count, and 0 differences between layer population and bronze P1.

The captured stats equal the manifest: `straddling 108883, straddling_gap 1585, interior_point 2613512, gap_point 4162, edge 0, gap 10240, overlap_point 2060, zone_rows 1951, sliver_rows_dropped 5444`.

Comparison with gold on (district, school, grade, block group):
- `num_population`, `num_households`, `num_block_group_population`, `num_block_group_households`, `zone_level` and `is_largest_zone_for_block_group`: 0 mismatches each.
- `pct_of_block_group_population`, `pct_of_block_group_households` and `pct_of_zone_population`: max |diff| 0.0, 0 null-pattern differences.
- `pct_of_block_group_area`: max |diff| 3.3e-16.

**Independent geometry, extreme straddle (my own EPSG:5070 overlay):** block group 131210114291, grade 01, Atlanta (660). Bronze:

| block | P1_001N | H1_002N | interior point in | area covered |
|---|---|---|---|---|
| 131210114291000 | 631 | 262 | 0197 | 0187 0.7328, 0197 0.2668, 0202 0.0004 |
| 131210114291001 | 29 | 0 | 0187 | 0187 1.0 |
| 131210114291002 | 93 | 35 | 0197 | 0197 1.0 |

Expected result: block 1000 straddles, and 0202 (under 1%) is excluded from the split. That gives 0187 631 × 0.7331 = 462.6, rounded to 463 people, plus 29, for 492 people; and 262 × 0.7331 = 192.07, rounded to 192 households. 0197 gets 168 + 93 = 261 people and 70 + 35 = 105 households.

Gold: 0187 has 492 people and 192 households (0.646465, largest); 0197 has 261 people and 105 households (0.353535). **MATCH.**

This is the largest gap between gold's household shares and a pure interior-point assignment (0.65). It comes from the documented area split, not a defect. See Notes.

**Extreme rows (bronze quoted):**
- **Max `num_households`**: 638/0395, grade 06, block group 130771703072, 2,475 of 2,475 households and 5,519 of 5,519 people. Bronze has 61 H1 blocks summing to H1_002N 2475 and 61 P1 blocks summing to 5519. The largest blocks are `['983','13','077','170307','2025']` and `['389','13','077','170307','2048']`. **MATCH.** At grade 01 the same block group splits three ways: 0189 has 1,196 households, 0192 has 977, and 0195 has 302. These add to 2,475, so the shares sum to 1. **MATCH.**
- **Max `num_population`**: 721/4060, grade 09, block group 132450108021, 6,161 of 6,177 people and 261 of 263 households. The other rows are 2056 (9 people, 1 household) and 2574 (7 people, 1 household). Bronze has 191 blocks, P1 sum 6177 and H1 sum 263; the top households block is `['158','13','245','010802','1110']`. This is a group-quarters block group: the household weight (0.9924) differs from the person weight (0.9974), as intended. **MATCH.**
- **Min positive `pct_of_block_group_households`**: 689/0197, grade 06, block group 131790102051, 1 of 1,821 households (0.000549) and 3 of 4,911 people. The other row is 0195 with 1,820 households and 4,908 people. Bronze has 72 blocks, H1 sum 1821 and P1 sum 4911. **MATCH.**

**Tract roll-up (own code).** I summed gold `num_population` to (school, grade, tract) and compared with the approved tract crosswalk gold:
- 67,762 keys, 0 mismatches.
- 874 keys exist only on the block-group side, and all hold 0 people. They are slivers at tract scale but kept at block-group scale.
- 0 keys exist only on the tract side.

**Sentinels:**
- 4c sentinel year attribution: N/A. `year` is the literal `xw.YEAR` (2027); no year is parsed from strings.
- 4d derived aggregates: the block-group totals are derived from blocks. My block sums equal the dimension and the P.L. block-group bronze on all 7,446 block groups (see below).
- 4e dedup: N/A. There is a single era.
- 4f suppression: N/A. There are no markers.

## Validation Cross-Read

`_validation.json` reports passed: 20 pass, 0 fail, 0 warning.
- `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql` (19 checks) and `foreign_keys` all pass. The FKs: district_code 175, school_code 1,907 and block_group_geoid 7,257 keys all resolve.
- Freshness: the transform mtime (15:11:27Z) is earlier than manifest `generated_at` (15:30:56.99Z), which is earlier than validation (15:30:57.11Z).
- `check_bronze_freshness.py`: "PASS: all 321 bronze file checksums match; no unanalyzed files".

**Contract quality SQL (run independently in DuckDB on gold).** All 19 checks return their `mustBe` value, including `block_group_household_shares_sum_to_one` 0, `zone_share_identity` 0 and `share_identities` 0.

Controls, each on an in-memory copy (gold untouched):
- Swapping `pct_of_zone_population` between 761/1664 k block groups 131210092021 (0.143399) and 131210001005 (0.120553) gives `zone_share_identity` 2. No other check fires. This confirms the restored check closes the earlier gap.
- Scaling one household share (605/0300, block group with 240 of 316 households) by 0.9 gives `block_group_household_shares_sum_to_one` 1 and `share_identities` 1.

**New check's reach:**
- It is exercised on 89,575 of 91,303 (block group, grade) groups (households fully held), 36,462 of them with more than one row.
- Given `share_identities` and integer counts it is algebraically implied, but it states the property `school_zone_income` relies on, so it is worth keeping.
- 6 groups hold all the people but not all the households: block group 130859701012 at grades k–05, 484 of 485 households. A 0-person, 1-household block (census noise) lies in no zone.
- 228 groups hold all the households but not all the people.

**`block_groups` dimension, new total checks:**
- Bronze `census/reference/block_groups/dec_pl_2020_block_groups.json` has 7,446 rows: P1_001N sum 10,711,908, H1_001N 4,410,956 and H1_002N 4,020,808.
- Joined to the dimension: 0 housing-unit and 0 household mismatches, with 0 one-sided rows.
- All 10 dimension contract quality checks pass on the parquet (`housing_units_2020_sums_to_ga_total` 4410956, `households_2020_sums_to_ga_total` 4020808, `households_within_housing_units` 0).
- `_assert_health` now enforces the same totals.
- `check_contracts.py`: "Fast checks: 103 fact contracts + 6 dimension contracts | lint+type-guard PASS".
- `tests/test_school_zone_block_groups.py` and `tests/test_dimension_contracts.py`: 13 passed.

**Other audit items:**
- **§4b masking:** there are no `_null_*` helpers or masks. The H1 cast is `strict=True`, and duplicate or negative blocks raise. N/A.
- **§15b coverage:**
  - The authored invariants cover block-group population and household shares summing to one, no over-assignment (people and households), zone shares summing to one, both block-group share identities, the zone share identity, households within the block group, and one largest zone per (block group, grade).
  - The cross-object gates are hard-fail in the transform: block-group totals equal the dimension, and the tract roll-up equals the tract gold.
  - No obvious invariant is missing.
- **v1 parity:** `docs/rebuild/v1-baseline.yaml` has 0 entries for this topic, so N/A (no v1 baseline).

## Cross-Era Consistency

There is a single year (2027) and a single era: no overlap years, no year-over-year checks (3d N/A). The NULL sweep finds nulls only in three share columns, each exactly where its `null_meaning` says:
- `pct_of_block_group_population`: 185 rows, all in block groups with 0 people.
- `pct_of_block_group_area`: 43 rows, all in water-only block groups 130399900000, 131919900000, 130519900000 and 131799900000, which hold 0 people and 0 households.
- `pct_of_block_group_households`: 217 rows, all in block groups with 0 households.

No column is null in every row.

Coverage by grade:

| grades | households | people |
|---|---|---|
| k–05 | ~3.686M of 4.021M | ~9.81M |
| 09–12 | 3,908,706 | 10,403,216 |

The difference reflects districts without zones at some levels and gaps, as the contract's limitations state.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Only `H1_002N` and the GEOID parts are read; `require_columns` guards them. |
| Era routing | N/A | Single era. |
| Filter logic logged and justified | PASS | The sliver drop (5,444 rows, 0 people, 0 households) is now recorded via `record_filtered` with its reason. |
| Normalization map completeness | N/A | No categorical recodes. |
| `strict=False` casts | PASS | None; the cast is `strict=True`. |
| Dedup keys and tie-break | PASS | Duplicate blocks raise. The largest-zone tie-break (people, land, district, school) is reproduced exactly by my code. |
| Year extraction | PASS | Literal `xw.YEAR`. |
| Household alignment to block layer | PASS | Left join on `block_geoid` with `maintain_order="left"`. My independent alignment reproduces every count. |
| §5b masking | N/A | No masks. |

## Notes

- **schema_hash and version.** `58174ac48ecb9e3690fd18b0ed91a77df355be2469fcd64eead74aa8edfe53ce`, version 1.0.0. The new quality check is outside the hash, so there is no bump. Gold sha256 is `b6659732b64bd7d74855c0172b7cfd7727aef77eaef024c60030e3d162fef89a`. The topic is unapproved (`approved: false`, `explorer: false`). The `block_groups` dimension contract `schema_hash` is unchanged at `107a4860…`.
- **Validation.** 20 pass, 0 fail, 0 warning; 19 contract quality checks.
- **Method sensitivity (informational; documented in limitations).** I compared gold with a pure interior-point assignment from my own geometry code:
  - At grade k, the absolute household differences across rows total 254,858 of 3,686,413, so about 3.5% of households sit in a different zone than their block's interior point would give.
  - The extreme is the Atlanta block traced above: one 631-person, 262-household block, with its interior point in 0197 but 73% of its area in 0187.
  - This is the approved tract crosswalk's area-split rule ("assuming its people and households are spread evenly over its land"), not a defect.
  - It does bear on `school_zone_income`, which weights block groups by these shares. A large straddling block can move a block group's weight substantially between neighbouring zones.
- **`block_group_household_shares_sum_to_one` is implied.** Given `share_identities` and integer counts that add to the total, it follows algebraically. It is still a useful explicit guard for the `school_zone_income` weights.
- **Manifest by_year.** `filtered` is 0 while `filtered_explicit` is 5,444. That is how the manifest framework reports when no bronze row count is recorded, and the `row_ledger` note explains it. Cosmetic only.
- **Methodology.** `xw.build` was run once, in memory, with `block_universe` and `_apportion` wrapped to capture the sparse per-block weights. I did not run the transform, and I modified no repo file other than this report. My scratch files (scripts and two parquet files) were deleted.
