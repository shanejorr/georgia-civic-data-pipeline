# population_by_age — Bronze Data Structure

## Overview

- Topic: population_by_age
- Source: acs (U.S. Census Bureau data API, ACS 5-year detailed table B01001)
- Files: 40 files spanning vintages 2020–2024 (5 vintages × 4
  geography levels × 2 request batches — states, counties,
  districts, tracts)
- Unreadable files: none
- Year representation: ACS vintage in the filename
  (`acs5_{vintage}_{level}_b{1,2}.json`); the vintage is the 5-year period's
  END year (2024 = 2020–2024 pooled). No year column inside the files.
- Filename-to-data year offset: same (filename vintage = gold `year`)
- Detail levels: state, county, district (Census unified school
  district), tract
- Percentage scale: n/a — all values are population counts (estimates + MOEs)
- Checksums generated: 2026-08-03

## Source Provenance

- **Source URL**: `https://api.census.gov/data/{vintage}/acs/acs5`
  (`get=NAME,B01001_003E,...&for={level}` per `_api.LEVEL_GEOGRAPHY`; 94
  pinned value variables split across two ≤48-variable requests)
- **Retrieved**: 2026-08-03 (UTC)
- **Method**: scripted fetch — `uv run python -m
  src.etl.census.acs.population_by_age.download` (idempotent skip-existing;
  authenticated with `CENSUS_API_KEY` from the gitignored `.env`; see
  `_provenance.md`)
- **License**: U.S. public domain (U.S. Census Bureau)

## File Checksums

Generated: 2026-08-03

| File | SHA-256 |
|------|---------|
| acs5_2020_counties_b1.json | 54b22bb6007247563d69ad928ddb5610b29f03d99982723cfdb30bdfaad93fee |
| acs5_2020_counties_b2.json | 85bb725ade1d03e849252fce257ecb9c59eb658bdb00cdb1ee8af576093d1739 |
| acs5_2020_districts_b1.json | b783ac738f5a381e58f1f3e6923b4f5951ccfdf278cb1b9c94dd4139c8d449e8 |
| acs5_2020_districts_b2.json | 816bf361a97fce4e864331c5ed85970b22764cc98eecdce02a0f3dbdaba6c1ad |
| acs5_2020_states_b1.json | b845baddb66dc14e9144a27044cf5e6cfe38baca7280a77a1a6bf26323321c8c |
| acs5_2020_states_b2.json | 34280b5e71b4f3aedbd49d4580185910d5db8f6c964673a7f9c1eeca553d084f |
| acs5_2020_tracts_b1.json | a2268538b2624e9a8cfdaccefaadbd15e6908f25aef42c57e1630ed3ffcabbae |
| acs5_2020_tracts_b2.json | 7cad4e6844a60c41e04589e220247e05861fa77d6e0ae599bc399f8f26780cb9 |
| acs5_2021_counties_b1.json | 6b04856dc35163d8694c59489d7639574f5d26af531de4ba8dc609456f34671e |
| acs5_2021_counties_b2.json | 8c618c29aad6a7573077a6d3787db90b187685eb68ed8248af943e90684ea489 |
| acs5_2021_districts_b1.json | b288e1d2c4c4575c40e05b6f3fd72820ec6f9c24ce75a2233c15cfd1c7986f11 |
| acs5_2021_districts_b2.json | 3c774ec0b2ab78848a556d0f712fdd866c1e2d86b229ec5b63bddb543de5262f |
| acs5_2021_states_b1.json | f0ccfc15fd278938bd7eba8f27b9b76b38849f8c7f5fb75b7ee11bad56f9aa80 |
| acs5_2021_states_b2.json | 14f33b13e865a98adf7d7b7db5b92b23bb19fd830caeccb052e7766c6d67a677 |
| acs5_2021_tracts_b1.json | d9a83da1478bfeb5f470507eb2a58745f907115bafd5232f6b817ba509f3c6f6 |
| acs5_2021_tracts_b2.json | 7e3b5c4fb166e0d20d85e240b055f068315eab0d4c529949d712eaead100d2f7 |
| acs5_2022_counties_b1.json | a738422938d418d46dafef77515301f722571beacddc4b5c77b0f61e805f44aa |
| acs5_2022_counties_b2.json | a65fb9dfab268cb71caf59c28c75f21700a13c30dbaff03e630a0503c0aeae41 |
| acs5_2022_districts_b1.json | aae870b16df454a1bfff7d6e176988a76f03a5b999416790f28d0ea3b0f940ad |
| acs5_2022_districts_b2.json | 966ec0f10dec7af4fa4df4c879f7c3b12a9ad90cda248fa99ebbd69b92408c61 |
| acs5_2022_states_b1.json | d28edf5bd1ecb3acedf3f10b63e2009691541a295de8ad2c80287904f9276853 |
| acs5_2022_states_b2.json | de1c58383296e5550e1c74cd9697dbc15cef100b52a18d65d35b415a1ab143da |
| acs5_2022_tracts_b1.json | e4ccc5ed58a4c5b9c9cd46d4d32e257e0f5e551bf0cd98f644aa1424cf01578c |
| acs5_2022_tracts_b2.json | 461c5c2ea8809cb2f08968c827cccc2cbe715f0cb4d904e6ca7c20c6925d1e80 |
| acs5_2023_counties_b1.json | 3ceba5caf530a7cb064f27a7584b00c69e05e95609376b39976475e8775d5c64 |
| acs5_2023_counties_b2.json | 2bc84ab1cd4b6768528d2ba3147c41fb65f3a900d05541f5b241a0db2d73a448 |
| acs5_2023_districts_b1.json | 06f4403a16239cd8acd56ade8b6176c555eebf02c90687a1210cb03927ca72df |
| acs5_2023_districts_b2.json | a3593217200c41412d1e051ad179a066c537b215253a8904a2ae264dc2fdd064 |
| acs5_2023_states_b1.json | e3f369223989f8a2a2f373e38a1b880f30577ab787de2e5cefdd4a06a6b0b679 |
| acs5_2023_states_b2.json | a7057d7236f0b506d8fa2923df255c9b40fabd324e5d8d01efeb14e1d58a882c |
| acs5_2023_tracts_b1.json | 66682629865900dfd5b72e1ffad2d3b388d89f53e8d31b6e5f174ee49227bb2e |
| acs5_2023_tracts_b2.json | ff7b2978b82e69007c34151fb7b646abe1b6bda2b52043f66151e97ca60b131c |
| acs5_2024_counties_b1.json | e2665aa0165642dbf0345dd847a8e7d441805741fd06dfa56e9f3acd5e523af7 |
| acs5_2024_counties_b2.json | 88911564ce61dae00d31772b880405e87ef01d86a5084baa7775cee062443f0e |
| acs5_2024_districts_b1.json | 3c74c74537322be18947e3ca1b8912a03f715f58af1a30f00ab1d7bb5aad2e21 |
| acs5_2024_districts_b2.json | 2aa62742fc56d3450bd9073a103cbe1c15e6c414ddf14b107807166e97a47bc3 |
| acs5_2024_states_b1.json | 417bd12fb8b52ba2da65868e16a2127c26e0c6ba5a00ef40ebe871bfda234a83 |
| acs5_2024_states_b2.json | 0c77937dbc6a7bee57162a25b4709b0e8e35f5b127360f650c54529ce669107b |
| acs5_2024_tracts_b1.json | 5b8e1ef7c6474ac0eacd7fd6f57fadd969b8ebeb469c4c3d90f5dc168ea7852a |
| acs5_2024_tracts_b2.json | 19f2f28eee04513d303e4f4019458debb4e84532fdb65a7488e215970898884a |
| acs5subject_2020_counties_b1.json | b7afa118184fe9826deb0a14412836fc2a0646925e8b93921c51f1c116c3f4c7 |
| acs5subject_2020_districts_b1.json | 0339513e8a4d0630777a84c6e41be77cec0160c5c129b64cc5c1fc227191bbf5 |
| acs5subject_2020_states_b1.json | 040c0df972d7e34099ff3cdfd0f333c85de4bfa492bbeb797fe848b2d816ac44 |
| acs5subject_2020_tracts_b1.json | 10f48c30423cfd4fd86558d537c0552b64b8ee90d447317dd5389ac0b022dbf0 |
| acs5subject_2021_counties_b1.json | 8708ee9538ff16d9b323ff3bffd48b006e7b2506b556ab118365f0c09bd57b3d |
| acs5subject_2021_districts_b1.json | 9ce2c499d62cd0cbf8a00196b2d999978c1c53291176abfa47c9d0064483d0bd |
| acs5subject_2021_states_b1.json | 976ce64c3ed5d375381941e394419c40427bb4b06feda57663384d51e5bc81c0 |
| acs5subject_2021_tracts_b1.json | a6962d63e19bf1fe17b54b875ba8cfa3a490231572f0e2916d1c250c3d9da2a2 |
| acs5subject_2022_counties_b1.json | 588558ca21f5de7863d399a68c0c58a1623822ac6b40f1e1aeec3dfd0ad93522 |
| acs5subject_2022_districts_b1.json | 8b77c331f322765a384213b793e7a89c48a9e2fe688e119ef73b8d357a20126a |
| acs5subject_2022_states_b1.json | d522b40350ecb89bb2636fe12509344aed49070063f02ff0d4f6811e65f15267 |
| acs5subject_2022_tracts_b1.json | 5de3608d02e8e70201548761618c3a4628e2c4640d1e40dc75260cdb1c09f93f |
| acs5subject_2023_counties_b1.json | acb4e3717f1229ca7035407da5f7ee65e44abbe22862e1ee961c61b11f16a868 |
| acs5subject_2023_districts_b1.json | 21e4ca112b2a11fb5b6db9b5ccafd6ef641eb9dfde0016206ab6b52ef53b3889 |
| acs5subject_2023_states_b1.json | e0d311463fe7d1b6b9bb75ffcb2ae072b0ac6e96fcf2f4721e3b974b6459dc29 |
| acs5subject_2023_tracts_b1.json | d54274675ad5f3fcb2de9f57d0f83df01c87647f1a960f4fd7ba9a48ea3cfc7b |
| acs5subject_2024_counties_b1.json | bc249db2d5759e20c4b46dad6c3c6171187356030acbc58050f489c52c6eb2f7 |
| acs5subject_2024_districts_b1.json | e5389b7b0782152384ca35f213d35004882e00f9a3d27cc48d5c5dc10e050a81 |
| acs5subject_2024_states_b1.json | a23171868c4ad67202f054977e4c1ef1505d104c4e46e2a34a7b543b6840cd9d |
| acs5subject_2024_tracts_b1.json | 807c33214255515bea2c3380c3db63ec20de26f8ce4073b6de5d820db14a6a01 |

## S0101 companion pull (`acs5subject_{vintage}_{level}_b1.json`)

Added 2026-09-24 (Shane: serve the Census's published margin where S0101 carries the
bracket). 20 files, one per vintage 2020-2024 x level, from
`https://api.census.gov/data/{vintage}/acs/acs5/subject`: the Total-column estimate and
published MOE for three S0101 (Age and Sex) rows, pinned by id and re-verified by label
against `groups/S0101.json` on every download (ids identical 2020-2024):

| Bracket | Cell | Label |
|---|---|---|
| under_5 | `S0101_C01_002` | Total population!!AGE!!Under 5 years |
| 18_24 | `S0101_C01_023` | Total population!!SELECTED AGE CATEGORIES!!18 to 24 years |
| 65_plus | `S0101_C01_030` | Total population!!SELECTED AGE CATEGORIES!!65 years and over |

- Rows per file: counties 159, districts 182, states 1, tracts 2796 -
  the same geographies as the B01001 files (the transform joins them 1:1 on the API
  geography columns and requires matching NAMEs).
- Sentinels: only `-555555555` (controlled estimate, no sampling error), on margins only:
  122 cells across counties and their coterminous school districts (under 5: 36, 18-24:
  6, 65+: 80), none at state or tract level. NULLed like the B01001 sentinels.
- The S0101 estimate equals the B01001 bracket sum on every row (the transform asserts
  it and stops otherwise).
- Gold role: `population_count_moe` for the three brackets (the published margin
  replaces the sqrt-sum-of-squares approximation, which ignored the population
  controls and ran up to ~6x wider at county level).

## Summary

Population by age from the ACS 5-year detailed table **B01001 (Sex by
Age)**: the total (B01001_001) plus the 23 male (003–025) and 23 female
(027–049) age cells, each with its 90% MOE sibling — 94 pinned value
variables per geography, pulled in **two request batches** per
(vintage, level) because the API caps requests at 50 variables. At
transform time the 46 sex-by-age cells are collapsed (summed over sex) into
six school-age-aware brackets — no sex split is served (design decision,
census-merge.md [see git history] §5.2). The six brackets partition the total **exactly**
(verified: state 2024 bracket sum = 10,940,407 = B01001_001E; all 159
counties partition exactly in every vintage).

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Residing population (ACS 5-year estimate) | population_count, population_count_moe | population_count | — |

All metric columns describe the same observation: `population_count` is the
key metric (the topic IS a headcount — §4c allows a count key metric here);
`population_count_moe` is its same-event uncertainty variant (§2a criterion
4; per §7.3 every ACS estimate carries its MOE sibling and the MOE is never
the key metric). The age axis is the `age_bracket` breakdown column, not a
second family.

## Eras

### Era 1: vintages 2020–2024 (single era — pinned API pull, no drift)

All 20 files share one schema per (level, batch): `NAME`, the batch's
`B01001_*` value columns (all numeric strings), then the geography component
columns the API appends. **The two batches per (vintage, level) cover the
same geography rows and must be merged by joining on the geography
components** (`NAME` repeats in both batches and is verified equal, then
dropped):

| Level | Rows/vintage | Geography columns (join keys) |
|-------|--------------|-------------------------------|
| states | 1 | `state` ("13") |
| counties | 159 | `state`, `county` (3-digit) |
| districts | 182 | `state`, `school district (unified)` (5-digit SDU code) |
| tracts | 2,796 | `state`, `county`, `tract` (6-digit) |

Batch layout (variable order follows `BRACKET_CELLS` in `download.py`):

| Batch | Value columns | Cells covered |
|-------|---------------|---------------|
| b1 | 48 (24 E/M pairs) | under_5 (003, 027), 5_17 (004–006, 028–030), 18_24 (007–010, 031–034), 25_44 (011–014, 035–038) |
| b2 | 46 (23 E/M pairs) | 45_64 (015–019, 039–043), 65_plus (020–025, 044–049), all (001) |

Each bracket's member cells happen to land entirely in one batch, but the
transform merges the batches by geography join and treats the merged frame
as the unit of work, so batch boundaries are irrelevant downstream.

Bracket collapse map (pinned as `BRACKET_CELLS` in `download.py`; estimates
sum over member cells, bracket MOE = sqrt-sum-of-squares via `_acs.moe_sum`;
`all` is B01001_001 direct with its published MOE):

| Bracket | Male cells | Female cells | Source age bands |
|---------|-----------|--------------|------------------|
| under_5 | B01001_003 | B01001_027 | Under 5 years |
| 5_17 | B01001_004–006 | B01001_028–030 | 5–9, 10–14, 15–17 |
| 18_24 | B01001_007–010 | B01001_031–034 | 18–19, 20, 21, 22–24 |
| 25_44 | B01001_011–014 | B01001_035–038 | 25–29, 30–34, 35–39, 40–44 |
| 45_64 | B01001_015–019 | B01001_039–043 | 45–49, 50–54, 55–59, 60–61, 62–64 |
| 65_plus | B01001_020–025 | B01001_044–049 | 65–66, 67–69, 70–74, 75–79, 80–84, 85+ |
| all | B01001_001 | (total, both sexes) | Total population |

The male/female subtotals (B01001_002/026) are deliberately not pulled — no
sex split is served.

#### Sample Data

`acs5_2024_counties_b1.json` + `_b2.json`, first data row (merged on
`state=13, county=001`): `Appling County, Georgia — all 18,493 (MOE
-555555555 = controlled); collapsed brackets: under_5 1,111; 5_17 3,394;
18_24 1,392; 25_44 4,626; 45_64 4,539; 65_plus 3,431 (sum = 18,493, exact).`

#### Statistics

State 2024 vintage (collapsed brackets): total (`all`) 10,940,407; under_5
636,230; 5_17 1,905,268; 18_24 1,039,088; 25_44 2,975,575; 45_64 2,747,437;
65_plus 1,636,809. Sum of the 6 brackets = 10,940,407 (exact partition).
Every vintage 2020–2024 partitions exactly at both state and county grain.

#### Null Counts

Zero JSON nulls in any file; zero empty strings; every `B01001_*` cell is a
numeric string. Suppression is expressed via annotation sentinels only
(below).

#### Categorical Columns

No in-file categorical label columns. The gold `age_bracket` axis is
derived from the pinned `BRACKET_CELLS` collapse map in `download.py`
(member-cell sums → `under_5, 5_17, 18_24, 25_44, 45_64, 65_plus`, plus
`all` from B01001_001 direct).

#### Suppression Markers

| Column | Non-numeric / sentinel values |
|--------|-------------------------------|
| B01001_001M | `-555555555` — "controlled estimate" annotation: the total is controlled to official population estimates, so no sampling error is published. 289–293 cells per vintage (155–157 of 159 counties, 129–133 of 182 SDUs, the state row, 2–3 of 2,796 tracts); by (vintage: counties/districts/state/tracts) — 2020: 155/131/1/2, 2021: 157/133/1/2, 2022: 157/133/1/2, 2023: 157/130/1/2, 2024: 157/129/1/3. NULL in gold with `null_meaning` = controlled estimate. |
| B01001_011M/012M/016M/035M/036M/039M/040M | `-555555555` — scattered controlled member cells (66 cells total across all vintages — 35 county-level + 31 district-level, none at state or tract level; only in the 25_44 and 45_64 member ranges). A district-level sentinel is the same controlled cell as its county twin for county-coterminous SDUs. NULLed BEFORE bracket summation, so the affected bracket MOE is NULL (never an understated sqrt-sum). |
| all estimate (`*E`) columns | none — full sentinel-family scan (≤ −222,222,222) found `-555555555` on MOE columns only |

Counts re-taken 2026-09-05 over all 40 files (the earlier figures — 156–158 per vintage and ~35 member cells — were the counties + states subset only). Total sentinel cells across all 40 files: 1,521, equal to the manifest's `masked_values` sum.

## ETL Considerations

1. **`year` = vintage end year** (from the filename), Int32; vintages
   2020–2024 only (design decision D9). Never difference overlapping
   vintages (documented in `limitations`).
2. **Two-batch merge**: the two `_b{1,2}` files per (vintage, level) must be
   joined 1:1 on the geography component columns (`state`, plus
   `county`/`tract`/`school district (unified)` as present). Row counts
   must match exactly and `NAME` must be equal across batches (verify, then
   drop the duplicate). The transform is level-agnostic — it processes
   whatever `acs5_*_{level}_b*.json` files exist, so Pass B
   (districts + tracts) attaches with no code change.
3. **Geography assembly** per `_acs.assemble_geography`: `county_fips` =
   `state+county` (5-digit); components are zero-padded strings — never
   cast to int. SDU → `district_code` via `_acs.sdu_to_district_code` when
   district files attach (Pass B).
4. **Sentinels before summation**: cast all 94 raw cell columns to Int64
   (`strict=True` — verified all-numeric source, a non-numeric cell is
   schema drift) and apply `_acs.null_sentinels` (threshold ≤ −222,222,222)
   to the RAW columns BEFORE collapsing brackets, so a sentinel can never
   leak into a sum. A NULL member cell then propagates NULL into its
   bracket sum (estimate and MOE alike) — the correct known-bad behavior.
   Masked counts recorded via `manifest.record_masked`.
5. **Bracket collapse**: per bracket, `population_count` = sum of member
   `*E` cells (NULL-propagating add, not a NULL-skipping horizontal sum);
   `population_count_moe` = `_acs.moe_sum` over member `*M` cells
   (sqrt-sum-of-squares → **Float64**, not rounded). The `all` bracket is
   B01001_001E direct with its published MOE (cast Float64 to match).
6. **Partition invariant**: the 6 non-`all` brackets sum exactly to `all`
   per geography × vintage (B01001 age cells are a strict partition of the
   total) — author it as a contract quality check (pivot-style SQL per
   standards §15b, never a self-join), NULL-guarded.
7. **Bracket mapping recorded**: `manifest.record_categorical` with
   `map_dict = {"+".join(cells): bracket}` and a `_variable` literal of the
   joined member-cell list per bracket sub-frame — 100% review coverage of
   the collapse decision.
8. **`NAME` is not carried to gold** (names live in dimensions); it stays
   in bronze for review cross-checks.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (filename vintage) | fact_key | year | Int32, vintage end year |
| state + county | fact_key | county_fips | 5-digit string; county level only, else NULL |
| school district (unified) | fact_key | district_code | Pass B; SDU→standard-district map; district level only, else NULL |
| state + county + tract | fact_key | tract_geoid | Pass B; 11-digit string; tract level only, else NULL |
| B01001_0XXE (pinned member-cell sets) | fact_key | age_bracket | BRACKET_CELLS collapse map (7 values incl. `all`) |
| B01001_0XXE (summed values) | fact_metric | population_count | Int64, unit count, **key metric** |
| B01001_0XXM (sqrt-sum-of-squares) | fact_metric | population_count_moe | Float64, unit count, 90% MOE; never key metric; NULL = controlled estimate (direct or member cell) |
| NAME | dimension_attribute | — | display names live in the counties/districts/tracts dimensions |
| state (alone) | not_in_gold | — | constant "13" |
