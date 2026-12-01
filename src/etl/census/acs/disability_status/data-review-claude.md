# Data Review: disability_status

**Date**: 2026-10-27
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

The gold is accurate. I recomputed all of it from the 240 bronze JSON files, building the
row map from the Census `groups/{table}.json` labels rather than the transform's constants.
The recompute matches gold on every one of the 454,720 rows and every metric cell: counts,
published margins, the derived rate, both published and derived rate margins, and the
C18108 split with its zero-cell margin rule. There are no required fixes. Two LOW judgment
calls stay open, and both recommend no change to this topic: derived margins above 1.0 are
NULLed while the Census publishes 1.0 for the same case, and S1810 row 004 (White alone,
including Hispanic) is not served. v1 parity: N/A, since there is no v1 baseline for the
census domain.

## Manifest Verification

Preconditions: transform mtime `2026-10-28T02:36:16Z` < manifest `generated_at`
`2026-10-28T02:36:48Z` < `_validation.json` `2026-10-28T02:43:30Z`. FRESH. `passed: true`.
The manifest has no `read_loss` section, so 0 events.

| Column | Entries | Bronze seen | Unmapped | Gold values = contract enum | Status |
|--------|---------|-------------|----------|-----------------------------|--------|
| demographic | 29 | 29 | 0 | all, female, male = enum | PASS |
| age_bracket | 29 | 29 | 0 | all, under_5, 5_17, 18_34, 35_64, 65_74, 75_plus = enum | PASS |
| race_iteration | 29 | 29 | 0 | all + 8 §6a keys = enum | PASS |

The manifest key for each row is `{population cell}+{with-a-disability cell}`. I checked
every entry against the Census 2024 `groups/*.json` labels. The 2020 labels are identical
for all 39 B18101 cells, all 13 C18108 cells and all 54 S1810 rows 001–018 E cells, which
I fetched and compared.

| Bronze key (Census label) | demographic / age_bracket / race_iteration | Correct? |
|---|---|---|
| B18101_003+004 (Male: Under 5 years / With a disability) | male / under_5 / all | yes |
| B18101_006+007 (Male: 5 to 17) | male / 5_17 / all | yes |
| B18101_009+010 (Male: 18 to 34) | male / 18_34 / all | yes |
| B18101_012+013 (Male: 35 to 64) | male / 35_64 / all | yes |
| B18101_015+016 (Male: 65 to 74) | male / 65_74 / all | yes |
| B18101_018+019 (Male: 75 years and over) | male / 75_plus / all | yes |
| B18101_022+023 (Female: Under 5) | female / under_5 / all | yes |
| B18101_025+026 (Female: 5 to 17) | female / 5_17 / all | yes |
| B18101_028+029 (Female: 18 to 34) | female / 18_34 / all | yes |
| B18101_031+032 (Female: 35 to 64) | female / 35_64 / all | yes |
| B18101_034+035 (Female: 65 to 74) | female / 65_74 / all | yes |
| B18101_037+038 (Female: 75 and over) | female / 75_plus / all | yes |
| S1810_C01/C02_001 (Total civilian noninstitutionalized population) | all / all / all | yes |
| S1810_…_002 (SEX!!Male) | male / all / all | yes |
| S1810_…_003 (SEX!!Female) | female / all / all | yes |
| S1810_…_005 (Black or African American alone) | all / all / black | yes |
| S1810_…_006 (American Indian and Alaska Native alone) | all / all / native_american | yes |
| S1810_…_007 (Asian alone) | all / all / asian | yes |
| S1810_…_008 (Native Hawaiian and Other Pacific Islander alone) | all / all / pacific_islander | yes |
| S1810_…_009 (Some other race alone) | all / all / other | yes |
| S1810_…_010 (Two or more races) | all / all / multiracial | yes |
| S1810_…_011 (White alone, not Hispanic or Latino) | all / all / white | yes (matches the poverty / MHI §6a convention, iteration H) |
| S1810_…_012 (Hispanic or Latino (of any race)) | all / all / hispanic | yes |
| S1810_…_013 (AGE!!Under 5 years) | all / under_5 / all | yes |
| S1810_…_014 (AGE!!5 to 17 years) | all / 5_17 / all | yes |
| S1810_…_015 (AGE!!18 to 34 years) | all / 18_34 / all | yes |
| S1810_…_016 (AGE!!35 to 64 years) | all / 35_64 / all | yes |
| S1810_…_017 (AGE!!65 to 74 years) | all / 65_74 / all | yes |
| S1810_…_018 (AGE!!75 years and over) | all / 75_plus / all | yes |

The `disability_rate_moe` source per row is listed in the manifest note `rate_moe_source`.
Each served C03 margin comes from the same S1810 row as that row's C01/C02 cells, for
example `all/all/asian <- S1810_C03_007M`. The 12 sex × age rows are the ones with a
derived margin. **2a completeness:** the structure doc lists B18101 sex × 6 ages and S1810
rows 001–018. All are in `bronze_values_seen` except row 004 (White alone), which is
deliberately unserved and listed under the manifest note `unserved_s1810_rows`; see
Judgment Call 2. The C18108 bands are summed into two metric columns, not mapped to a
categorical.

**2e Asian/PI.** The skill script prints `Race buckets present: []` and `SKIP: no summable
count metric`, because `demographic` carries sex only. Race lives on `race_iteration` as a
**split convention**: `asian` = "Asian alone" (row 007) and `pacific_islander` = "NHPI
alone" (row 008), with no combined bucket. Positive evidence comes from Georgia 2024 C01
rows 004–010 (White alone 5,483,243 + Black 3,321,363 + AIAN 43,382 + Asian 493,374 +
NHPI 7,284 + Other 499,298 + Two or more 898,504), which sum to 10,746,448, exactly the
total. Asian is 4.6% of the total, so it is not conflated. **PASS — split convention.**

**2f mutual exclusivity.** `demographic` publishes male and female plus `all`, and the
`sex_partition_sums_to_all` check passes. `race_iteration` deliberately overlaps
(race-alone groups include Hispanic members). It is off the demographic FK and declared
`non_additive`, and no rollup is published beside its split keys. **PASS — single
convention.**

### Row-count reconciliation

| Year | Bronze geographies | SDU drops (00003 Fort Stewart, 99999 Remainder of Georgia) | Gold rows | Factor |
|------|------|---|------|------|
| 2020–2024 (each) | 3,138 (1 + 159 + 182 + 2,796) | 2 | 90,944 = 3,136 × 29 | 28.98 |
| Total | 15,690 | 10 | 454,720 | |

Summing the gold parquet gives 454,720 rows, which equals the manifest `total_gold`
(**3b PASS**). All 5 vintages are present at all 4 levels.

## Column Coverage

| Bronze column (structure doc) | Gold column | Verdict |
|---|---|---|
| state / county / tract | county_fips / tract_geoid | MAPPED (assembled) |
| school district (unified) | district_code | MAPPED (SDU → standard district; 2 SDUs dropped) |
| NAME | — | CORRECTLY EXCLUDED (dimension attribute) |
| B18101 cell ids (sex × age) | demographic (sex), age_bracket | MAPPED. The doc proposed `sex` / `age_group`. Gold puts sex on the demographic FK and uses `age_bracket`, matching `population_by_age`. |
| B18101 with / total | num_with_disability, num_population | MAPPED |
| (derived) | disability_rate | MAPPED (key metric) |
| C18108 one / two+ | num_one_disability, num_two_plus_disabilities | MAPPED (total row only) |
| S1810 C03 rows 001–018 margin | disability_rate_moe (published rows) | MAPPED |
| S1810 rows 005–012 | race_iteration | MAPPED. Row 004 is CORRECTLY EXCLUDED under the nine-key vocabulary (JC 2). |
| S1810 rows 019–069 | — | CORRECTLY EXCLUDED (disability_by_type) |
| all `*M` | `{metric}_moe` | MAPPED |
| B18101 / C18108 "No disability" cells | — | CORRECTLY EXCLUDED (= total − with, an identity the transform asserts) |

No gold column is fabricated. Each traces to a bronze cell, a sum of cells, or the ratio of
two served columns.

**Contract prose fidelity.** I checked year range, universe, question-by-age coverage,
suppression and sentinel semantics, percent scale, race convention, the SDU drops, the AW
values (18 for 2020, 19 for 2021–2024) and the null_meaning claim "model margin exceeds
1.0 only on a universe of 12 people or fewer". The structure doc or bronze refutes none of
them. The last claim is verified: the largest population among masked boundary rows is
12. The "capped by the Census at 100 points" claim is also verified. All 5,665 published
margins equal to 1.0 sit on rows where the ratio formula gives more than 1.0 (largest
universe 12).

## Value-Level Spot Checks

**Full-table recompute.** A throwaway script (not committed) builds the map from the
Census labels, not the transform. A full outer join on the 7 grain columns gives 454,720 rows, with 0 rows
only in gold and 0 rows only in the recompute. Mismatches per column: num_with_disability
0, num_with_disability_moe 0, num_population 0, num_population_moe 0, disability_rate 0
(tolerance 1e-12), num_one_disability 0, its margin 0 (1e-9), num_two_plus_disabilities 0,
its margin 0. Published rate margins on 266,560 rows: 0 mismatches. Derived rate margins on
188,160 rows: 0 mismatches. Exactly 2,162 derived margins exceed 1.0, which equals the
manifest mask total.

### Extreme rows (4a)

| Metric extreme | Bronze (quoted) | Expected | Gold | Verdict |
|---|---|---|---|---|
| disability_rate max 1.0: 2024 tract "Census Tract 9503.05; Greene County", male 75_plus | `acs5_2024_tracts_b1.json` B18101_018E `'21'` ±`'34'`, B18101_019E `'21'` ±`'34'` | 21/21 = 1.0; boundary MOE 1.645·√(0.5·0.5·19/21) = 0.78235 | 1.0 / 0.7823535539 | MATCH |
| disability_rate min 0.0: 2024 tract "9506; Worth County", male under_5 | B18101_003E `'38'` ±`'40'`, 004E `'0'` ±`'14'` | 0.0; 1.645·√(0.25·19/38) = 0.58160 | 0.0 / 0.5815953 | MATCH |
| disability_rate_moe max 1.0: 2024 tract "9501; Ware County", black | `acs5subject_2024_tracts_b1/b4/b6`: C01_005 `'6'` ±`'11'`, C02_005 `'0'` ±`'14'`, C03_005E `'0.0'`, C03_005M `'100.0'` | rate 0/6, published MOE 100/100 | 0.0 / 1.0 | MATCH |
| disability_rate_moe min, num_with_disability max, num_population max, num_one/two max: 2024 state | C01_001E `'10746448'` ±`'2162'`, C02_001E `'1409891'` ±`'11079'`, C03_001M `'0.1'`. C18108_003/007/011 `'95032'`/`'413496'`/`'255724'` (±3211/5141/3655), 004/008/012 `'33253'`/`'319869'`/`'292517'` (±1948/5879/4645) | rate 0.131196, MOE 0.001. One 764,252, √(3211²+5141²+3655²) = 7078.09. Two+ 645,639, √(1948²+5879²+4645²) = 7741.66 | 0.131196 / 0.001; 764252 / 7078.094871; 645639 / 7741.66455 | MATCH |
| num_one_disability_moe max: 2021 state | C18108_003M `'3014'`, 007M `'6413'`, 011M `'3794'` | √(3014²+6413²+3794²) = 8037.736 | 8037.7360619 | MATCH |
| num_with_disability_moe max: 2021 state | C02_001E `'1297020'` ±`'11856'` | 11856 | 11856 | MATCH |
| num_population_moe max: 2024 state multiracial | C01_010E `'898504'` ±`'14556'`, C02_010 `'93471'` ±`'3591'`, C03_010M `'0.3'` | 898504 ±14556, MOE 0.003 | same | MATCH |
| num_population min 0 (zero universe, sentinel): 2024 tract "93.01; Fulton County", pacific_islander | C01_008 `'0'` ±`'14'`, C02_008 `'0'` ±`'14'`, C03_008E `'-666666666.0'`, C03_008M `'-222222222.0'` | counts 0 ±14, rate NULL, MOE NULL | 0/14, 0/14, NULL, NULL | MATCH |
| num_one / num_two_plus_moe min 14.0: 2024 tract "9900; Glynn County" (zero-population tract) | C18108_003/004/007/008/011/012 all `'0'` ±`'14'`; C01_001 `'0'` ±`'14'`; C03_001 `'-666666666.0'`/`'-222222222.0'` | zero-cell rule: only the largest zero margin enters, giving 14.0; rate NULL | 14.0 / 14.0, rate NULL | MATCH |
| num_two_plus min 0: 2024 tract "15.02; Fulton County" | C18108_004/008/012 `'0'` ±`'14'` each; 003/007/011 `'77'`/`'98'`/`'12'`; C02_001 `'187'` | two+ = 0; one = 187 = with | 0; one 187 | MATCH |
| num_with_disability_moe min 1: 2024 tract "234.40; DeKalb County", white | C01_011 `'202'` ±`'164'`, C02_011 `'1'` ±`'1'`, C03_011M `'0.8'` | 1 ±1, MOE 0.008 | 1/1, 0.008 | MATCH |

### Ordinary rows (4b): one entity per level; single era

- **County: Appling (13001), 2024.** The structure doc's sample is
  `acs5subject_2024_counties_b1/b3/b6` C01_001 `'18154'` ±`'51'`, C02_001 `'2891'`
  ±`'397'`, C03_001M `'2.2'`. Gold has 18154/51, 2891/397, rate 0.159249, MOE 0.022.
  MATCH.
  - Male 75_plus: B18101_018 `'555'` ±`'57'` and 019 `'363'` ±`'75'` give p = 0.654054 and
    MOE √(75² − p²·57²)/555 = 0.117258. Gold is 0.654054 / 0.117257. MATCH (subtraction
    form).
  - Female under_5: 022 `'610'` ±`'92'`, 023 `'0'` ±`'23'`. The boundary model gives
    R = 2.3·19/610 = 0.07164 and MOE 0.074872. Gold is 0.0 / 0.074871. MATCH.
  - C18108 one: 003/007/011 = `'101'`/`'734'`/`'828'` (±106/212/169) sum to 1,663, with
    MOE √84741 = 291.103. Two+: 004/008/012 = `'0'`/`'634'`/`'594'` (±23/198/153) sum to
    1,228. Under the zero-cell rule the MOE is √(198²+153²+23²) = 251.281. Gold is 1663 /
    291.103075 and 1228 / 251.28072. MATCH.
  - Asian: C01_007 `'68'` ±`'88'`, C02_007 `'0'` ±`'23'`, C03_007M `'43.5'`. Gold is 0.0 /
    0.435. MATCH.
  - Pacific Islander: C01_008 `'0'`, C03_008M `'-222222222.0'`. Gold rate and MOE are
    NULL. MATCH.
- **District: 601 Appling County (SDU `00060`), 2022.** Female 35_64 comes from
  `acs5_2022_districts_b2.json` B18101_031 `'3519'` ±`'109'` and 032 `'479'` ±`'156'`:
  rate 0.136118, MOE √(156² − 0.136118²·109²)/3519 = 0.044130. Gold is 0.136118 /
  0.04413. MATCH. Hispanic: C01_012 `'1877'` ±`'24'`, C02_012 `'59'` ±`'46'`, C03_012M
  `'2.4'`. Gold is 0.031433 / 0.024 with 59/46 and 1877/24. MATCH.
- **State and tract:** covered in the extreme-row traces above.

### Other step 4 checks

- **4c sentinel year-attribution:** N/A. Year literals in transform.py appear only in prose.
  `year` is the filename vintage (`FILE_RE`), and the full recompute keyed on year matched
  every row.
- **4d aggregate reconciliation:** the aggregates come from bronze (S1810). The transform
  hard-fails unless each S1810 C01/C02 aggregate equals its B18101 sum. The only derived
  aggregation is the C18108 three-band sum, verified exact above, and nothing applies
  `.mean()` to a percentage. The county and tract rollups sum exactly to the state (both
  contract checks pass). In 2024 the 159 county total rows sum to pop 10,746,448, with
  1,409,891, one 764,252 and two+ 645,639, equal to the state row. The 180 district rows
  sum to 10,732,970, which is the state minus the dropped Fort Stewart (6,079) and
  Remainder of Georgia (7,399). In bronze, all 182 SDUs sum exactly to the state, so
  nothing else is lost. PASS.
- **4e dedup tie-break:** N/A. There is a single era and one merged frame per (vintage,
  level). The collision guard passes.
- **4f suppression semantics:** traced above. `-666666666.0` / `-222222222.0` produce a
  NULL rate and MOE (Fulton 93.01 and Appling NHPI). An independent bronze count finds
  36,011 sentinel cells in the served C03 margins (rows 001–003 and 005–018), all beside a
  C01 universe of 0, equal to the manifest's 36,011. There are 0 sentinels in any B18101,
  C18108 or S1810 C01/C02 cell.

## Validation Cross-Read

`_validation.json` reports 26 pass, 0 fail and 0 warning, including
`contract_parquet_schema` (20 files), `contract_quality_sql` (34 checks),
`grain_uniqueness`, `foreign_keys` (180 districts, 159 counties, 2,796 tracts, 3
demographics) and `geography_nulling` at all 4 levels. Contract `schema_hash` is
`647d06822af8af310d93337b586725600c6e638f369a704ae2c28b66bb89fd9b`, version 1.0.0.

**5b §4b masking audit.**

| Mask | Manifest record | Contract documentation | Range guard |
|---|---|---|---|
| `_acs.null_sentinels` on served cells | 36,011 cells, C03_001M–018M (no 004), 2020–2024, reason "ACS annotation sentinel". Includes 9 cells on the two dropped SDU rows, masked before the drop. | `disability_rate_moe` null_meaning "rate is NULL (zero universe)"; limitations | `disability_rate_moe_within_unit_interval` |
| `_acs.null_moe_over_one` (derived MOE > 1.0) | 2,162 (405 / 419 / 462 / 450 / 426 by year; equals NULL rate_moe − NULL rate per year). Independent recompute: 2,162, of which 2,024 are boundary rows with N ≤ 12 and 138 are interior addition-form rows. | null_meaning and description "derived margin above 1.0 is set to NULL as known-bad" | `[0,1]` unit check, plus `derived_rate_moe_reconciles_with_components` allows a NULL only where the recomputed value exceeds 1.0 |

PASS.

**5c §15b coverage.** The contract's checks cover:
- rate equals components, co-null in both directions, and with ≤ population
- rate-margin NULL when the rate is NULL, margins positive, published margins present and
  on the 0.001 grid, and derived margins recomputed with the exact branch rule
- count margins present beside estimates
- sex and age exact partitions, and one + two+ = with
- the split appears only on the total row, and race rows only at all/all
- 29 rows per geography, and race iterations within the total (white + hispanic ≤ total)
- county and tract rows sum to the state
- one geography FK per row

I find no obvious invariant missing. The S1810-equals-B18101 identities are checked at
transform time against bronze cells that gold does not keep. PASS.

**5d v1 parity:** the script printed
```
entry present: False
DIFFERS from v1
  v1:  None
  now: 4805472c14fe2c8ad1010bf4326946f8cde6715d1582a7eb87023b963b37d9fc
```
The topic has no v1 baseline entry, so this is N/A (census domain).

## Cross-Era Consistency

There is a single era (pinned API pull, labels identical 2020–2024) and no overlapping
years.

- **3c NULL sweep:** no column is NULL in one year only. `num_one_disability`,
  `num_two_plus_disabilities` and their margins print "INVESTIGATE 100% NULL in every year"
  (87,808 of 90,944 rows each year). The 3,136 non-NULL rows per year are exactly one
  total row per geography, which is the design: C18108 has no sex or race split and its
  age bands differ. The `number_of_disabilities_only_on_total_row` check enforces it in
  both directions. This is explained, not a finding.
- **3d continuity:** state totals rise smoothly. Population goes 10,321,846 → 10,438,528 →
  10,531,900 → 10,627,519 → 10,746,448, the rate 0.1246 → 0.1243 → 0.1269 → 0.1294 →
  0.1312, and one / two+ grow monotonically. No jump exceeds 10x and no level shift
  reverts.
  - County median rate 0.167 (2024) matches the structure doc's "median 16.7". Tract
    median 0.131 matches "median 13.1".
  - Pacific Islander (0.111 → 0.076 → 0.097 → 0.103 → 0.120) and Native American swing
    the most. Both are small-n groups (NHPI is 7,284 people statewide), so this is
    sampling noise, not scale.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns(INT_VARIABLES + FLOAT_VARIABLES)` on the merged frame; batch counts pinned (3 / 9); 1:1 joins with NAME checks |
| Era routing | PASS | Single era; the expected (vintage, level) set is pinned and an unexpected file hard-fails |
| Filter logic | PASS | Only the SDU drop (00003, 99999), 10 rows, recorded with a reason in the manifest |
| Normalization map completeness | PASS | 29 of 29 served rows; all entries correct against the Census labels |
| `strict=False` casts | PASS | None. All casts are `strict=True` (Int64 counts, Float64 C03) |
| Dedup keys / tie-break | PASS | Moot; the collision guard proves one row per key |
| Year extraction | PASS | Filename vintage; verified row-for-row |
| §4b masks (5b) | PASS | Both masks recorded, documented and range-guarded |

## NEEDS_JUDGMENT

### Judgment Call 1: derived rate margins above 1.0 are NULLed while the Census publishes 1.0 for the same case
- **Severity if confirmed**: LOW
- **Suspicion**: The same kind of cell is treated two ways in one topic. On the 17
  published rows (total, sex, age, race) the Census's capped margin of 1.0 is served. On
  the 12 derived sex × age rows a margin above 1.0 is NULLed. A geography's
  `all/under_5` row can show a margin of 1.0 while its `male/under_5` row shows NULL, for
  the same situation (a 0% or 100% rate on a universe of 12 or fewer).
- **Evidence available**:
  - 5,665 published S1810 C03 margins equal 100.0 (served as 1.0). On every one of them
    the ratio or boundary formula gives more than 1.0 (5,665 of 5,665; universe ≤ 12).
  - The Ware tract 9501 black row (C01 `'6'`, C02 `'0'`, C03_005M `'100.0'`) is an
    example.
  - 2,162 derived margins are NULLed. 2,024 of them are boundary rows with N ≤ 12; 138 are
    interior addition-form rows with population up to 321 (Muscogee tract 3, female 35_64,
    2023: pop 321 ±971).
  - On published rows with interior rates, the derived formula reproduces the Census
    margins with median ratio 0.995 for counties, 0.994 for districts and 0.959 for tracts,
    and 1.000 on boundary rows. The formula itself is sound.
- **Why uncertain**: NULL-above-1.0 is the census domain convention (`src/etl/census/CLAUDE.md`:
  "a computed rate MOE > 1 is NULLed as known-bad"). The contract's `null_meaning`
  documents it accurately. Capping at 1.0 would match Census practice, but it is a
  decision for the whole domain, not this topic.
- **Location**: `_acs.null_moe_over_one`, called from `to_long()`
- **If confirmed, suggested fix**: no change for this topic alone. If Shane prefers the
  Census practice, clip derived proportion margins at 1.0 in `_acs.null_moe_over_one` for
  every census topic in one change, and update the domain CLAUDE.md and each null_meaning.
  Recommendation: keep it as is (documented and consistent across the domain).

### Judgment Call 2: S1810 row 004 (White alone, including Hispanic) is not served
- **Severity if confirmed**: LOW
- **Suspicion**: Users get the six race-alone groups and White alone not Hispanic, but not
  White alone. The transform docstring itself calls this a "judgment item".
- **Evidence available**: Row 004 C01 is 5,483,243 against row 011 (`white`) 5,287,274
  (Georgia 2024). The difference, 195,969, is White Hispanic. The census vocabulary
  (`src/etl/census/CLAUDE.md`: "same nine keys"; `white` = iteration H) has no key for
  White alone, and poverty and median household income likewise leave iteration A
  unserved.
- **Why uncertain**: This is a vocabulary choice made for the whole domain, not an error.
  Serving row 004 would need a new key (for example `white_alone`) beside `white`, which
  invites confusion.
- **Location**: `S1810_RACE_ROWS` / `S1810_WHITE_ALONE_ROW` in transform.py
- **If confirmed, suggested fix**: add a domain-wide key and serve row 004 as an additive
  minor version. Recommendation: keep it unserved, consistent with poverty and MHI.

## Notes

- Schema hash `647d06822af8af310d93337b586725600c6e638f369a704ae2c28b66bb89fd9b`. Validation:
  26 pass, 0 fail, 0 warning; all 34 contract quality checks pass.
- The independent recompute used Census `groups/*.json` labels fetched on 2026-10-27
  (2020 and 2024 identical for every cell used). The AW constants (18 / 19) come from the
  shared `_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA` and were not re-derived from the Census VRE
  files.
- The manifest's sentinel-mask count (36,011) includes 9 cells on the two dropped SDU rows,
  masked before the SDU drop. This is cosmetic and has no gold effect.
- The 99999 "Remainder of Georgia" pseudo-SDU holds about 7–9k people (7,399 in 2024). It
  is dropped with Fort Stewart by the shared helper. The shared limitations prose ("its few
  Census-only districts (e.g. the Fort Stewart military district) ... are dropped") covers
  it only implicitly. This is shared prose for every census topic, not a fix for this one.
