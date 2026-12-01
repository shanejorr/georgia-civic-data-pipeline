# Data Review: pathway_completion_advanced_academic

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

The 2025 refresh is correct. I re-read all five bronze workbooks with openpyxl, separately from the shared reader, and applied the documented rules: `ALL` becomes NULL before zfill, `NA`/`TFS` become NULL, values are divided by 100, and the two-stage 2021 mask is re-implemented from its prose. That re-derivation matches gold on all 3,476 rows, with 0 unmatched rows, 0 value mismatches, and 2,897 of 2,897 non-NULL cells equal bit for bit. Two outside sources confirm the 2025 column. The 2025 state row, `99.70`, becomes 0.997. Rockdale County's own release gives "graduation rates for pathway completers in the areas of Advanced Academics, World Language, and Fine Arts ... 99.79%, 99.40%, and 100%, respectively", and its bronze row is `99.79 / 99.40 / 100.00`, which gold carries as 0.9979. So the 2025 Advanced Academic column is not swapped with another area, and it measures what the contract says it does.

Regression check: the 2021-2024 gold is unchanged. All 12 parquet files are byte-identical to the pre-refresh snapshot. The NULL-safe diff on (year, district_code, school_code) finds 0 differences across 2,773 rows. The hash of the 2021-2024 subset equals the approved baseline `b35f5e7b…`. The contract keeps `schema_hash` `81622502…` and `version` 1.1.0, and its diff touches only prose, year spans, `available_years`, and the example queries.

v1 parity: **N/A, no v1 baseline.** `docs/rebuild/v1-baseline.yaml` has only the retired parent `pathway_graduation_rate`. There are no Required Fixes and no judgment calls.

## Manifest Verification

**Categorical maps.** `categorical_mappings` is `{}`. The topic has no categorical columns and no demographic column, so `unmapped_count` is 0 by construction.

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| (none) | 0 | — | 0 | N/A, no categoricals |

- **2a-2d:** N/A, because there is no map. Instead I checked the rate column's non-numeric vocabulary directly. My openpyxl read finds only `NA` and `TFS` in `ADVANCED ACADEMIC` for 2022-2025:
  - 2022: `NA` 64, `TFS` 76
  - 2023: `NA` 58, `TFS` 72
  - 2024: `NA` 59, `TFS` 63
  - 2025: `NA` 63, `TFS` 56

  Every count equals the bronze doc's Suppression Markers table, and 2025 adds no new marker. The geography sentinel `ALL` appears in 199 2025 `SCHOOL ID` cells, which is 1 state row plus 198 district rows.
- **2e (Asian/PI conflation):** N/A. The script printed `SKIP: no demographic column`, and the grep printed `NO_NHPI_LABEL_IN_BRONZE`.
- **2f (mutual exclusivity):** N/A, no demographic column.

**Row-count reconciliation.** Counts come from the manifest's `row_counts`. Detail-level counts come from the gold files and agree with the bronze doc's Statistics table.

| year | file (sheet) | bronze | filtered | gold | state / district / school | expansion |
|---|---|---:|---:|---:|---|---:|
| 2021 | `2021 Pathways Graduation Rates.xlsx` (`Sheet1`) | 688 | 0 | 688 | 1 / 195 / 492 | 1.0 |
| 2022 | `2022 …` (`Sheet1`) | 690 | 0 | 690 | 1 / 194 / 495 | 1.0 |
| 2023 | `2023 …` (`2023`) | 694 | 0 | 694 | 1 / 195 / 498 | 1.0 |
| 2024 | `2024 …` (`Sheet1`) | 701 | 0 | 701 | 1 / 197 / 503 | 1.0 |
| 2025 | `2025 …` (`2023`) | 703 | 0 | 703 | 1 / 198 / 504 | 1.0 |

The gold parquet sums to 3,476 rows, which equals the manifest's `total_gold`. `files_processed` routes `2025 Pathways Graduation Rates.xlsx` to year 2025 and era `era_1_2021_2025`. The era-key rename reaches only that label. In my re-derivation, every row's detail-level file matches its ID-null pattern (0 mismatches). The bronze freshness gate passes on the shared dir: `PASS: all 5 bronze file checksums match; no unanalyzed files`.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `COHORT YEAR` | `year` | MAPPED. One value per file, equal to the filename year. The 2025 file has `"2025"` on all 703 rows even though its sheet is named `2023`. |
| `SYSTEM ID` | `district_code` | MAPPED. `ALL` becomes NULL, then zfill(3). Seven-digit network codes pass through, e.g. `7820108`, `7830642`. |
| `SCHOOL ID` | `school_code` | MAPPED. `ALL` becomes NULL, then zfill(4). 2021-2023 mix 3- and 4-char codes (2021: 349 3-char, 143 4-char rows). 2024 and 2025 are uniformly 4-char (2025: 504 4-char, 199 `ALL`), so zfill does nothing to them. |
| `SYSTEM NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `SCHOOL NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `ADVANCED ACADEMIC` | `advanced_academic_pathway_rate` | MAPPED. Divided by 100. `NA`/`TFS` become NULL. 2021 two-stage mask. |
| `WORLD LANGUAGE` / `FINE ARTS` / `CTAE` | — | CORRECTLY EXCLUDED. These are the three sibling topics; they are read here only for the joint 2021 mask. |

Every gold column traces to bronze. `detail_level` is derived from the sentinel pattern and is used only by the export split. The rename-coverage guard in `_transform_one_year` raises if any source column is missing.

**Contract prose fidelity.** I checked for contradictions only and found none against `bronze-data-structure.md`:
- **Year range:** 2021-2025 in purpose, summary, `year_range`, and limitations; `available_years` [2021..2025]. Matches the bronze doc.
- **`null_meaning`:** "bronze 'NA' in 2022-2025 … 'TFS'". Matches the marker vocabulary above.
- **`school_code` description:** "uniformly 4-char format of 2024-2025". Verified by the widths above.
- **`year` description:** COHORT YEAR "equals the filename year in every bronze file". Verified for all five files.
- **`one_state_row_per_year`:** "verified against all five bronze files". Gold has exactly 1 state row per year.
- **`no_zero_rates_from_2022`:** "verified 0 zero cells in every 2022-2025 bronze file". My openpyxl count is 0 zero cells in all four rate columns for 2022, 2023, 2024, and 2025.
- **Limitations, 2021 mask:** "21 of this topic's 22" and "in this topic: 1, Alternative Education Center at Morgan 721/0391, absent from 2022". Verified: 69 2021 bronze zero cells in this column = 47 joint + 21 lookback + 1 kept. The kept zero, `721`/`391`, is absent from every 2022-2025 file.
- **Percentage scale and demographics:** 0-100 divided by 100; no demographic breakdown. Both match.

## Value-Level Spot Checks

All bronze values are quoted from openpyxl reads of the raw workbooks.

**4a Extreme rows.**

| year | entity | bronze `ADVANCED ACADEMIC` (WL / FA / CTAE) | expected | gold | verdict |
|---|---|---|---|---|---|
| global min (2021) | `721`/`391` Alternative Education Center at Morgan | `0` (`0` / `0` / `100`) | 0.0 (documented kept zero: identity absent from 2022) | 0.0 | MATCH |
| global max | 441 rows in 2025 alone, e.g. `601`/`ALL` Appling County | `100.00` | 1.0 | 1.0 | MATCH |
| 2025 min | `7820108` Mountain Education HS, district row and school `0108` | `58.33` (`TFS` / `17.07` / `40.00`) | 0.5833 | 0.5833 on both rows | MATCH |
| 2025 2nd-lowest | `7820618` Coastal Plains HS, district row and `0618` | `77.27` | 0.7727 | 0.7727 on both rows | MATCH |
| 2022 min | `7820613` Foothills Charter HS, district row | `30.43` | 0.3043 | 0.3043 | MATCH |
| 2023 min | `7820618` Coastal Plains Charter HS, district row | `58.82` | 0.5882 | 0.5882 | MATCH |
| 2024 min | `7820618` Coastal Plains HS, district row | `38.71` | 0.3871 | 0.3871 | MATCH |

The 2025 minimum matches the bronze doc ("58.33 to 100.00") and the transform docstring. As in every earlier year, the low values are single-school dropout-recovery networks where all four areas fall together.

**State rows (one per year):** bronze `99.28 / 99.3 / 99.43 / 99.50 / 99.70` becomes gold `0.9928 / 0.993 / 0.9943 / 0.995 / 0.997`. All MATCH. The same 2025 row's CTAE value, `98.45`, is the press-release anchor for the metric definition.

**4b Ordinary traces, 2021 to 2025** (single era; bronze verbatim, then gold):
- `625`/`0411` Islands High School: `98.95`, `100`, `100`, `100.00`, `100.00` becomes 0.9895, 1.0, 1.0, 1.0, 1.0. MATCH. 2021-2023 bronze `411` pads to `0411`.
- `748`/`0195` Ware County High School: `99.12`, `100`, `99.02`, `99.29`, `99.34` becomes 0.9912, 1.0, 0.9902, 0.9929, 0.9934. MATCH.
- `602`/`ALL` Atkinson County district: `100`, `100`, `100`, `100.00`, `100.00` becomes 1.0 in all five years. The 2021 row is `(100, 0, 100, 97.65)`, a partial-zero row, so it is correctly not masked. MATCH.
- `7820120`/`0120` Georgia Cyber Academy: `98.82`, `99.37`, `97.32`, `98.47`, `99.30` becomes 0.9882, 0.9937, 0.9732, 0.9847, 0.993. MATCH. The network code passes through unpadded.
- 2025 `722`/`ALL` Rockdale County, bronze row `('2025','722','Rockdale County','ALL','All Schools','99.79','99.40','100.00','99.38')`, becomes 0.9979. MATCH. This equals Rockdale's published Advanced Academics completer rate (99.79%).
- 2025 `633`/`0707` Hillgrove HS `99.70` becomes 0.997; `625`/`ALL` Savannah-Chatham `99.77` becomes 0.9977. MATCH.
- 2025 new identity `675`/`0805` Impact Academy High School: `100.00` becomes 1.0. MATCH. It resolves in the schools dimension.

**4c Sentinel year attribution (Risk 3):** PASS. The only year-bearing artifact is the 2025 sheet name `2023`. Gold `year=2025` holds the 703 rows of the 2025 file. `year=2023` holds 694 rows, the 2023 file's count, and those files are byte-identical to the snapshot. `ZERO_ENCODED_YEAR` and `LOOKBACK_YEAR` are mask constants, not years parsed from strings.

**4d Aggregate rows (Risk 4):** District and state rows come from bronze, so I ran the feasibility screen. With no completer counts, the only test available is whether a district's rate sits within [min, max] of its numeric school rows.
- District-years with a numeric district rate and at least one numeric school: 189 / 165 / 169 / 173 / 175 (2021 to 2025). Of these, 0 / 5 / 0 / 2 / 1 fall outside the school range.
- Every excursion has at least one suppressed school row, and among fully reported districts there are 0 excursions in any year.
- The one 2025 case is Pike County. Bronze `714`/`ALL` is `98.88`. Pike County HS `0194` is `98.85`, Zebulon HS `0296` is `TFS`, and the new GA Baptist Children's Home `0111` is `NA`. Completers at the `TFS` school can lift the district above 98.85, so this is feasible.
- No district row is NULL while a school row is numeric, and no district row is numeric while all its schools are NULL, in any year.
- The 2025 state value 0.997 lies inside the 2025 district range [0.5833, 1.0].
- The transform does no re-aggregation. **PASS.**

**4e Dedup tie-break (Risk 5):** N/A. There is one file per year and no cross-file overlap. Bronze has 0 duplicate natural keys (the re-derivation join is 1:1 on 3,476 rows), so the collision guard and `deduplicate_by_detail_level` do nothing.

**4f Suppression semantics (2025):**
- `NA` school: `604`/`0183` Baker County Learning Academy `('NA','NA','NA','TFS')` becomes NULL.
- `NA` school: `611`/`0307` Price Academy `('NA','NA','NA','NA')` becomes NULL.
- `NA` district: `7830615` Genesis Innovation Academy for Boys `ALL` becomes NULL.
- `NA` district: `7820620` Discovery Regional HS `ALL`, a new 2025 network, becomes NULL.
- `TFS` school: `604`/`0105` Baker County High School `('TFS','NA','TFS','100.00')` becomes NULL.
- `TFS` district: `619` Calhoun County `ALL` `('TFS','TFS','NA','100.00')` becomes NULL.

All MATCH. Per year, gold NULLs equal bronze markers: 140 / 130 / 122 / 119 for 2022-2025. For 2021, gold has 68 NULLs = 47 joint + 21 lookback, from a file with no markers. Gold has 0 zeros in 2025, and 0 zeros anywhere from 2022 on.

**2021 mask (unchanged by the refresh).** My separate re-implementation finds 47 joint rows and lookback cells of AA 21 / WL 101 / FA 36 / CTAE 13, leaving AA 1 / WL 4 / FA 3 / CTAE 1 zero cells. These equal the shared module's hard assertions, which held in this run (run log: "2021 zero-suppression mask: 47 row(s) NULLed"; "advanced_academic_pathway_rate — 21 cell(s) NULLed"). The manifest's `masked_values` are identical to the pre-refresh manifest.

## Validation Cross-Read

`_validation.json` (2026-10-24T23:52:35Z) **passed** with 24 pass / 0 fail / 0 warning.
- `contract_parquet_schema` passes on 15 files.
- `grain_uniqueness` passes on `year, district_code, school_code`.
- `contract_quality_sql` passes all 4 checks.
- `foreign_keys` passes: "district_code -> districts: all 199 keys resolve", "school_code -> schools: all 521 keys resolve". All 9 new 2025 identities resolve in the rebuilt dimensions, with 0 missing.
- `geography_nulling` passes at all three levels, and `null_rate_spikes` passes.

Contract `schema_hash`: `81622502995f8e35a6fbeb80d7221969b6141551262052d2e35ccc578bc3bd6e`, the same as before the refresh. The contract snapshot equals the HEAD contract, and the diff against it is prose and year-span only.

**§4b masking audit:** PASS.
- The topic has no local `_null_*` helper. The two masks are the shared module's joint 2021 all-four-zero NULL and the per-column 2022 lookback.
- The manifest records `advanced_academic_pathway_rate` 47 [2021] and 21 [2021], each with a reason. Both counts match my re-derivation.
- Both masks are documented in `null_meaning` and `limitations`.
- A range guard exists: `unit: proportion` gives `advanced_academic_pathway_rate_within_unit_interval`. The hard assertions halt the run if the bronze changes.

**§15b coverage judgment:** Adequate. The checks are `non_empty`, the unit range, `one_state_row_per_year`, and `no_zero_rates_from_2022`. That last check is what guards the 2025 file against a return of 2021-style zero encoding. A single-metric table with no counts has no partition-sum or co-null invariant to add. The cross-sibling conditions (joint zero rows, identical row sets) cannot be expressed on one table; the shared-module assertions enforce the first.

**v1 parity (verbatim):**

```
DIFFERS from v1
  v1:  None
  now: 7d63a32325f5dfc6403092a61881a72bdc9bc2486a274a774616586768712015
pathway keys in v1 baseline: ['education/georgiainsights/pathway_graduation_rate']
```

The verdict is **N/A, no v1 baseline**: the split id has no entry. Against the approval baseline instead:

```
approved baseline : b35f5e7b17b53fcf47386d91e9f89839b7c84d25d1ab85e6ff3d3579c0ef71b1
snapshot (pre)    : b35f5e7b17b53fcf47386d91e9f89839b7c84d25d1ab85e6ff3d3579c0ef71b1
current 2021-2024 : b35f5e7b17b53fcf47386d91e9f89839b7c84d25d1ab85e6ff3d3579c0ef71b1
current all       : 7d63a32325f5dfc6403092a61881a72bdc9bc2486a274a774616586768712015
```

The full-gold hash differs from `approved_gold_sha256` only because of the new `year=2025` partition. Re-approval (`/approve-topic`) will capture the new baseline.

## Cross-Era Consistency

There is a single era, `era_1_2021_2025`. All five files have the same 9 columns in the same order, and there are no overlap years.

**Regression vs the pre-refresh snapshot:** All 12 2021-2024 parquet files are byte-identical. Rows per year and level are equal. A NULL-safe full join on (year, district_code, school_code) gives 2,773 rows, with 0 old-only, 0 new-only, 0 value differences, and 0 level-file differences. Dtypes are identical. The manifest's `metric_stats` for 2021-2024 and its `masked_values` are identical. The refactor of the shared helper (`_read_one_file`, `_apply_joint_mask`) preserved behavior for this topic.

**Cross-year NULL sweep:** NULL rates by year are 9.9% / 20.3% / 18.7% / 17.4% / 16.9% (2021-2025): `OK no ~100%-NULL year`.

**Year-over-year continuity:** State 0.9928, 0.993, 0.9943, 0.995, 0.997. District means 0.9873, 0.9887, 0.9906, 0.9903, 0.9945 (adjacent ratios 1.0014 to 1.0042). School means 0.9825, 0.9913, 0.9932, 0.9921, 0.9959. There are no jumps and no scale shifts. The low 2021 school mean comes from the one kept zero plus lower-value rows, as documented.

**2025 identity churn** matches the bronze doc exactly. New: `667/1821`, `675/0805`, `682/0202`, `714/0111`, `776/0212`, `7820620` (district and `0620`), `7830642` (district and `0642`). Gone: `609/0392`, `631/0381`, `644/0500`, `644/0503`, `674/1051`, `7830310` (district and `0310`).

**Sibling row sets:** Against `pathway_completion_ctae` (2021-2025, 3,476 rows), there are 0 key differences in either direction. Against `pathway_completion_fine_arts` and `pathway_completion_world_language`, there are 0 differences over 2021-2024. Those two are not yet refreshed and still end at 2024 (see Notes).

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Names are dropped explicitly. The three sibling rates are dropped by `select(STANDARD_COLUMNS)` after the joint mask, as intended. The rename-coverage guard raises on a missing column. |
| Era routing | PASS | The 2025 file matches `era_1_2021_2025`, and `detect_era_by_columns` raises if nothing matches. First-sheet reading handles both `2023`-named sheets (the 2023 and 2025 files). |
| Filter logic | N/A | `total_filtered` is 0; there are no row filters. |
| Normalization map completeness | PASS | No categoricals. `COLUMN_RENAME_MAP` covers the seven data columns. |
| `strict=False` casts | PASS | Year is validated as a single int per file and cross-checked against the filename. Rates: `NA`/`TFS` become NULL at read. My raw read finds no other non-numeric token, and markers equal NULLs exactly each year, so nothing is silently coerced. 2025 text numerics all have 2 decimals and parse cleanly. |
| Dedup keys + tie-break | PASS / N/A | The collision guard runs on all four rates before dedup. There are 0 duplicate keys, so dedup does nothing. |
| Year extraction | PASS | In-file `COHORT YEAR`, cross-checked against the filename year; never the sheet name. |
| §5b mask ledger | PASS | 47 + 21 (2021) are recorded, documented, range-guarded, and hard-asserted. They are unchanged by the refresh. |

## Notes

- **Sibling sequencing (not a fix):** `pathway_completion_fine_arts` and `pathway_completion_world_language` gold still end at 2024. Until they are re-run, this contract's statement that the four topics "publish identical (year, district, school) row sets" holds on disk only for 2021-2024 (AA and CTAE already agree through 2025). Their refresh is next in this session.
- **Re-approval:** the gold hash moves from `b35f5e7b…` to `7d63a323…` only because 2025 was added. `/approve-topic education georgiainsights pathway_completion_advanced_academic` captures the new baseline.
- **External cross-checks of the 2025 file:** Rockdale County Public Schools, "2025 RCPS CTAE Graduation Rate Continues to Soar", lists the district's 2025 completer graduation rates for Advanced Academics, World Language, and Fine Arts as 99.79%, 99.40%, and 100%. These equal the bronze `722`/`ALL` row exactly, and its CTAE 99.38% plus the state 98.45% match the CTAE column. This confirms both the area order and the completer-graduation-rate reading for this column.
- **Dimension observation (out of scope):** the schools dimension name for new school `682/0202` is the truncated `Virtual Preparatory Academy Of Ga A`. It shows up in this topic's joined `school_name`. Any fix belongs in the dimension build, not here (also noted in the CTAE review).
- **Served-prose scope:** the transform's `notes=` kwarg, which holds the press-release values, is unused by `write_data_dictionary` (`metadata.py`: "Accepted for backward compatibility; unused"). Only purpose, summary, limitations, column descriptions, and `null_meaning` are served, and all of them were checked above.
- Manifest generated 2026-10-24T23:49:37Z; transform mtime 23:37:20Z; shared helper mtime 23:24:20Z; validation 23:52:35Z. All FRESH. There is no `read_loss` section (0 events) and no `reclassified` section.
- Scratch scripts are in `<scratchpad>/pathway/`: `aa_rederive.py`, `aa_regress.py`, `aa_hashes.py`, `aa_checks.py`, `aa_traces.py`, `aa_misc.py`.
