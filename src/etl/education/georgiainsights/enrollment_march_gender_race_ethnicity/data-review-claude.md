# Data Review: enrollment_march_gender_race_ethnicity

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

FY2026-3 refresh review. No data inaccuracies found: an independent bronze re-parse (stdlib `csv`, not the transform's reader) reproduces every gold cell for all 17 years (597,100 rows, 0 missing, 0 extra, 0 value mismatches, NULL pattern identical), the 2026 state total is 1,702,086 (2.0% below 2025's 1,736,730) and equals the `State-Wide Total` of GaDOE's FY2026-3 FTE Enrollment by Grade file exactly, and the 2010-2025 gold is byte-identical to the pre-refresh snapshot (48/48 parquet files; the pre-2026 files hash to the approved baseline `f9a11957…`). v1 parity: **DIFFERS**, fully explained (the 2026-06-24 `student_count` -> `num_students` rename, already recaptured as the approved baseline, plus the new `year=2026` partition). Two judgment calls, neither a gold defect: the rebuilt education dimensions do not carry the two 2026 charter renames the structure doc says they would, and the hierarchy-consistency quality checks raised in the 2026-09-03 review are still not authored.

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Contract enum == gold_values_produced | Status |
|---|---:|---:|---:|---|---|
| `gender` | 2 | 2 (`Female`, `Male`); the third bronze value `Total` is dropped before the map and recorded as `gender_total_rows_dropped_redundant_with_female_plus_male` = 42,667 (= 128,001 bronze rows / 3) | 0 | `['female','male']` == `['female','male']` | PASS |
| `race` | 7 | 7 (all seven bronze count-column names) | 0 | 7-value enum == `gold_values_produced` | PASS |

The categorical maps are identical to the pre-refresh manifest (`a['categorical_mappings'] == b['categorical_mappings']` -> `True`).

**2a Completeness.** The structure doc says the 2026 files carry the same `Gender` values ("no new label in 2026 — 238 / 2,317 of each") and the same seven race columns. `files_processed` for both FY2026-3 files shows the same 10 / 11 stripped columns as every earlier file, so no file or column was skipped.

**2b Correctness (every map entry):**

| Bronze key (post-strip) | Gold value | Semantically correct? |
|---|---|---|
| `Female` | `female` | Yes |
| `Male` | `male` | Yes |
| `Ethnic Hispanic` | `hispanic` | Yes. A non-overlapping bucket: 2026 state six race buckets 1,369,089 + Hispanic 332,997 = 1,702,086 = the published state total |
| `Race AmericanIndian` | `native_american` | Yes (American Indian / Alaska Native) |
| `Race Asian` | `asian` | Yes. Asian only, because a separate `Race Pacific Islander` column exists in every file |
| `Race Black` | `black` | Yes |
| `Race Pacific Islander` | `pacific_islander` | Yes (Native Hawaiian / Pacific Islander) |
| `Race White` | `white` | Yes |
| `Two or more Races` | `multiracial` | Yes |

**2c** Contract `race` enum (7 values) and `gender` enum (2 values) equal `gold_values_produced`. **2d** `unmapped_count` = 0 for both.

**2e Asian / Pacific Islander (Risk 1): PASS, split convention.** `gold_values_produced` includes `pacific_islander`. Positive evidence: the 2026 state race sums are hispanic 332,997, white 570,506, black 613,131, asian 92,362, multiracial 87,149, native_american 4,236, pacific_islander 1,705, totaling 1,702,086, the published total. (The skill's snippet keys on `demographic`; this topic's axis is `race` with no `all` row, so the test was run on `race`.)

**2f Mutual exclusivity (Risk 6): PASS, single convention.** No `asian_pacific_islander` rollup is produced.

**Row-count reconciliation (3a/3b).**

| Year | Bronze rows (District + School) | Filtered (Total rows + state twins) | Gold | Identity `14 x (districts + schools + 1)` |
|---|---:|---:|---:|---|
| 2025 | 708 + 6,975 = 7,683 | 2,561 + 14 = 2,575 | 35,840 | 14 x (235 + 2,324 + 1) = 35,840 |
| 2026 | 714 + 6,951 = 7,665 | 2,555 + 14 = 2,569 | 35,756 | 14 x (237 + 2,316 + 1) = 35,756 |
| 2010-2026 | 128,001 | 42,667 + 238 | 597,100 | holds for all 17 years |

2026 splits into `states.parquet` 14, `districts.parquet` 3,318 (= 237 x 14), `schools.parquet` 32,424 (= 2,316 x 14). The summed parquet row count (597,100) equals manifest `total_gold`. Physical line counts: District file 719 lines = 4 preamble + 1 header + 714 data; School file 6,956 = 5 + 6,951. `read_loss` absent = 0 events.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename / preamble year `Fiscal Year2026-3` | `year` (2026) | MAPPED |
| `System ID` | `district_code` (`""` -> NULL before zfill) | MAPPED |
| `System Name` | (none) | CORRECTLY EXCLUDED (dimension-only) |
| `School ID` code prefix | `school_code` | MAPPED |
| `School ID` name part | (none) | CORRECTLY EXCLUDED (dimension-only) |
| `Gender` (Female, Male) | `gender` | MAPPED (`Total` dropped, recorded) |
| 7 race/ethnicity count columns | `race` + `num_students` (unpivot) | MAPPED |

No gold column lacks a bronze source. The transform diff against HEAD is prose only (docstring, comments, era label `era_1_2010_2026_fte_cycle3`, contract description/summary/notes/quality-check descriptions, `year` example 2026); no logic line changed.

**Contract prose fidelity.** Checked `purpose`, `limitations`, `null_semantics`, and every column description against the structure doc. Year range "2010-2026", the `year` description ("2026 = March 2026, i.e. the 2025-2026 school year"), the `*`-only suppression scheme, the floor of 15 "across all 34 bronze files", "state-level cells are never suppressed", the split Asian/PI convention, and Hispanic as a non-overlapping bucket all agree with the structure doc and with re-run evidence. The `complete_race_by_gender_partition_every_geography` description's "42,650 groups" = 597,100 / 14. No contradictions.

## Value-Level Spot Checks

Every cell was checked, not just a sample: `rebuild.py` (scratchpad) re-parses each bronze CSV with Python's `csv` module, drops `Total`, maps `""` to state, splits `School ID` on the first hyphen, asserts the District-file and School-file state rows are identical, and compares to gold. Result for 2026: `expected=35756 gold=35756 missing=0 extra=0 value_mismatch=0 non_null_expected=16690 non_null_gold=16690`; same zero-difference line for each of 2010-2025. Quoted traces:

**Extremes (4a).**
- 2026 max, state Black male: School file line 7 `"","State-Wide","State-Wide","Male","169735","2137","47585","309761","836","294555","44119"` -> gold `(2026, NULL, NULL, black, male)` = 309,761. Matches the manifest 2026 `max_val` 309761. MATCH.
- Global max, 2010 state White male: District FY2010-3 line 7 `"","State-Wide","Male","97352","2155","27399","312055","744","383296","23719"` -> gold `(2010, NULL, NULL, white, male)` = 383,296. MATCH.
- 2026 largest non-state cell, Gwinnett (667) Hispanic male: District line 208 `"667","Gwinnett County","Male","32641","226","12041","28730","81","13341","4006"` -> gold 32,641; all 14 Gwinnett cells match (e.g. asian female 11,381, pacific_islander male 81). MATCH.
- 2026 min (15), Barnhardt Academy 623-0207 White female: School line 642 `"623","Catoosa County","0207-Barnhardt Academy","Female","*","*","*","*","*","15","*"` -> gold white/female 15, the other six female cells NULL. MATCH.

**2026 state rows.** District lines 6-8 (identical to School lines 6-8): Female `163262, 2099, 44777, 303370, 869, 275951, 43030`; Male `169735, 2137, 47585, 309761, 836, 294555, 44119`; Total `332997, 4236, 92362, 613131, 1705, 570506, 87149`. Gold carries exactly the 14 Female/Male cells (one copy), and they sum to 1,702,086. The Enrollment by Grade FY2026-3 District file line 243 reads ` ,State-Wide Total,1702086,...` (School file line 2559 the same). MATCH.

**New charter campuses (first gold rows ever in 2026; 0 rows for these codes in 2010-2025).**
- 7820622 Cherokee Classical Academy School: District lines 567-568 `"Female","41","*","*","33","*","179","17"` / `"Male","33","*","*","31","*","153","20"` -> gold district and school (0622) rows hispanic 41/33, black 33/31, white 179/153, multiracial 17/20, others NULL. MATCH.
- 7830650 Four Points Preparatory Academy: District lines 681-682 `"Female","34","*","*","60","*","64","21"` / `"Male","30","*","*","56","*","57","23"` -> gold hispanic 34/30, black 60/56, white 64/57, multiracial 21/23. MATCH.
- 7830651 Movement School South Fulton Elementary: School lines 6765-6766 `"Female","*","*","*","95","*","*","*"` / `"Male","*","*","*","83","*","*","*"` -> gold school 0651 black 95/83, the other 12 cells NULL. MATCH.
- 7830652 Simple Vue Academy Charter School: District/School lines `"Female","*","*","*","33",...` / `"Male","*","*","*","31",...` -> gold black 33/31, others NULL. MATCH.
- Dimension rows exist for all four (`state_charter` for 7820622; `commission_charter` for the three 783 codes).

**New / returning schools in standard districts.**
- 601-0277 Appling County Primary School: School lines 18-19 `"Female","98","*","*","96","*","143","24"` / `"Male","86","*","*","92","*","194","24"` -> gold hispanic 98/86, black 96/92, white 143/194, multiracial 24/24. MATCH. (This code is in gold for 2010-2022 too; see Notes.)
- 669-0395 Everwood Elementary School: lines 3867-3868 `"313","*","*","20","*","85","*"` / `"344","*","*","21","*","88","*"` -> gold hispanic 313/344, black 20/21, white 85/88. MATCH.
- 697-0295 Maxwell Elementary School: lines 4608-4609 `"*","*","*","260","*","86","26"` / `"*","*","*","243","*","95","18"` -> gold black 260/243, white 86/95, multiracial 26/18. MATCH.
- 623-0207 Barnhardt Academy: see the min trace above. MATCH.

**Ordinary traces, 2026 (4b; single era).**
- District 623 Catoosa County: lines 75-76 `"359","*","108","169","*","3761","278"` / `"392","*","89","206","*","4132","293"` -> gold hispanic 359/392, asian 108/89, black 169/206, white 3,761/4,132, multiracial 278/293, native_american and pacific_islander NULL. MATCH.
- School 715-5050 Cedartown High School: lines 5196-5197 `"286","*","*","69","*","317","29"` / `"271","*","*","64","*","286","30"` -> gold matches all 14 cells. MATCH.

**4c Sentinel year attribution (Risk 3): N/A.** Year comes only from the filename, cross-checked against preamble line 2 (`Fiscal Year 2026-3 Data Report`); no year is embedded in a data value. Line 3 gained a leading space (`" March 5, 2026 (FTE 2026-3)"`) but the transform does not parse it.

**4d Aggregate feasibility (Risk 4): PASS.** Aggregates come from bronze; nothing is derived. Across all years: district published < visible school sum = 0; district < max school cell = 0; district suppressed while a child school cell is published = 0; state < visible district sum = 0; state < visible school sum = 0. For 2026: 913 fully published district cells all equal their school sums exactly; every district has school rows. Cross-source check: the 14 fully published 2026 districts match their Enrollment by Grade FY2026-3 `Total` exactly (14/14), and none of the 223 partly suppressed districts has a visible sum above its Enrollment by Grade total or a gap larger than 14 x its suppressed-cell count.

**4e Dedup tie-break (Risk 5): N/A** (single era, no overlap years). The only dedup is the state twins, asserted identical for all 17 years in `rebuild.py`.

**4f Suppression.** `*` -> NULL traced above (7830651 school cells, Catoosa native_american). Bronze-wide re-check: non-`*` non-digit values in the seven count columns = 0; min non-null = 15 in both FY2026-3 files. School-level Pacific Islander is published in 0 of 4,632 school cells in 2026 (2025: 1 cell, 7820412-0412 female = 16); district level publishes 34 Pacific Islander cells in 2026. This is the publisher's suppression, as the structure doc says.

## Validation Cross-Read

`_validation.json` (2026-10-25T15:09:20Z): `passed: true`, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` (51 files), `contract_quality_sql` (8 checks), `grain_uniqueness` (`year, district_code, school_code, race, gender`), `foreign_keys` (254 district keys, 2,712 school keys resolve against the rebuilt dimensions), `null_rate_spikes`, and all three `geography_nulling` checks pass. Freshness: transform mtime 14:50:25Z < manifest 15:08:42Z <= validation 15:09:20Z, so FRESH. `scripts/check_bronze_freshness.py`: "PASS: all 34 bronze file checksums match; no unanalyzed files". `scripts/check_referential_integrity.py`: PASS for this topic.

Contract: `version: 1.1.0` (unchanged, correct for a new year only), `schema_hash: ed137f9d5a165e37f018c7a89234153a59494127b5d164105adc5cf4ce6628f2` (unchanged from the old contract). The diff against the old contract is limited to year-range prose, `example_queries` (2025 -> 2026), the `year` example, `value_coverage` counts and `last_year: 2026`, the quality-check descriptions, and `available_years` + 2026.

**5b §4b masking audit: N/A.** No `_null_*` helpers in transform.py; manifest has no `masked_values` section; counts are non-negative by construction.

**5c §15b coverage.** Authored: per-geography 14-row partition, floor >= 15, state never suppressed, 14 state rows per year, plus emitter enum and non-negative checks. All pass on 2026. The cross-level hierarchy invariant (district >= visible school sum; state >= visible district sum) is still not authored; carried forward as Judgment Call 2.

**5d v1 parity:**

```
DIFFERS from v1
  v1:  d4e81a74b3f18d5772ee5071aeb2aa0bb01e839b530350f763dd185d13a33ada
  now: c555825f473f5c166997a36c592c582916ada7b9da5296c487a7251d86e7c922
```

Explained: (1) commit `38f21e24` (2026-06-24, "standardize dataset & column names") renamed `student_count` -> `num_students` in this transform, a pure rename recaptured as the approved baseline `f9a11957…`; (2) this refresh adds `year=2026/{districts,schools,states}.parquet`. Proof that nothing else changed: hashing the current gold without `year=2026` gives `f9a119578dae958f5eb7f966b9e896fceca91fb87b7be8bd5cd4ea4f09bd4fc4`, equal to the snapshot hash and to `approved_gold_sha256` in `topic-status.yaml`.

## Cross-Era Consistency

Single era 2010-2026, no overlap years.

**Regression, 2010-2025 vs the pre-refresh snapshot (`regression.py`):** 48 of 48 snapshot parquet files are byte-identical to current gold; the only new files are the three `year=2026` files. Rows 561,344 = 561,344; sum of `num_students` 81,952,958 = 81,952,958; non-null cells 244,804 = 244,804. The manifest's per-year `row_counts`, `metric_stats` and `files_processed` (rows and columns) for 2010-2025 are identical to the snapshot manifest; only the era label string changed (`era_1_2010_2025_fte_cycle3` -> `era_1_2010_2026_fte_cycle3`).

**State YoY continuity (3d):** state totals change by -2.1% (2021, COVID) to +1.4%; 2026 is -2.0% (1,736,730 -> 1,702,086), matching GaDOE's own grade-level count. Per race 2025 -> 2026: white -3.1% to -3.3%, black -1.8% to -2.0%, Hispanic -1.8% to -2.4%, asian +1.6%, multiracial +1.5% to +1.8%. The adjacent-year state-cell ratio range for all years is 0.861 (2013 native_american female, pre-existing) to 1.129; no >10x jump and no one-year shift that reverts. The largest 3-digit district swing, Jenkins County (682), is from GaDOE (Enrollment by Grade totals 1,923 -> 3,028; race file Total-row Black 907 -> 1,459), not the transform.

**3c Cross-year NULL sweep:** `race` and `gender` are 0% NULL in every year; `num_students` NULL rate peaks at 59.8% (2010) and is 53.3% in 2026 (53.2% in 2025). No column is ~100% NULL in any year.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_race_columns` + base-column guard; 2026 headers identical to FY2025-3 |
| Era routing | PASS | Single era; the only change is the label string |
| Filter logic logged + justified | PASS | `Total` rows (2,555 in 2026) and state twins (14) recorded via `record_filtered` |
| Normalization map completeness | PASS | 9/9 entries, 0 unmapped, maps identical to snapshot |
| `strict=False` casts | PASS | Only after `*` -> NULL at read; 0 other non-digit values in bronze |
| Dedup keys + tie-break | PASS | State twins identical all 17 years (collision guard + independent assert) |
| Year extraction | PASS | Filename and preamble year agree for both FY2026-3 files |
| §4b masks (5b) | N/A | None needed; none present |

## NEEDS_JUDGMENT

### Judgment Call 1: Rebuilt education dimensions do not carry the two 2026 charter renames
- **Severity if confirmed**: LOW
- **Suspicion**: The structure doc's FY2026-3 section says "`7830619` is now 'Jonquil Preparatory Academy' ... and `7830613` is now 'BIA Charter School' ... these affect only the dimensions, which apply the latest-name rule." The rebuilt dimensions keep the old names, so this topic's 2026 rows for those codes are served under names GaDOE no longer uses, and an entity search for the new names will not resolve.
- **Evidence available**: Bronze FY2026-3 School file: `"7830613","State Specialty Schools II- BIA Charter School","0613-BIA Charter School",...` and `"7830619","State Specialty Schools II- Jonquil Preparatory Academy","0619-Jonquil Preparatory Academy",...` (the FY2026-3 Enrollment by Grade files also carry "Jonquil"). `data/gold/education/_dimensions/districts.parquet`: 7830613 = "Brookhaven Innovation Academy", 7830619 = "International Academy Of Smyrna"; `schools.parquet`: (7830613, 0613) = "Brookhaven Innovation Academy", (7830619, 0619) = "International Academy Of Smyrna". Cause: `build_dimensions.py` reads Georgia Insights CSVs only through `scan_georgia_insights_csv_fallback`, whose docstring says it is "a supplement only: add codes that are missing from the primary scan, never overwrite existing entries". The FK checks pass and fact values are unaffected.
- **Why uncertain**: This is the dimension's intended design (it protects name-based matching in other topics), not a defect in this topic's transform. Whether to adopt the 2026 names before GOSA/GOEWS or NCES publish them is a dimension policy choice outside this transform.
- **Location**: `src/etl/education/build_dimensions.py` (`SCHOOL_NAME_OVERRIDES`; districts have no equivalent override list); `data/bronze/education/georgiainsights/enrollment_march_gender_race_ethnicity/bronze-data-structure.md`, "FY2026-3 Refresh", the "Name changes (dimension-only)" bullet.
- **If confirmed, suggested fix**: Either add `("7830613","0613") -> "BIA Charter School"` and `("7830619","0619") -> "Jonquil Preparatory Academy"` to `SCHOOL_NAME_OVERRIDES` (with a matching district-name mechanism) and rebuild the dimensions, or keep the design and correct the structure-doc bullet so it no longer says the dimensions pick up these names. No change to this topic's transform or gold.

### Judgment Call 2: Hierarchy-consistency invariants are still verified but not authored (carried forward from the 2026-09-03 review)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The cross-level invariants (a published district cell >= the visible sum of its school cells; a state cell >= the visible sum of its district cells) are enforced by no contract check. They are the checks that would catch a school-to-district mis-routing or a mis-assigned file year on a refresh like this one.
- **Evidence available**: 4d output above: 0 violations in all 17 years, including 2026 (913 fully published district cells equal their school sums exactly). `quality_checks=[…]` in the transform is unchanged since that review, so no such check exists.
- **Why uncertain**: The data satisfies the invariant, so this is enforcement hardening, not an inaccuracy. It needs a self-join in contract quality SQL (a contract-design choice) and was not acted on after the earlier review, which may mean it was declined.
- **Location**: `_emit_contract_and_readme` -> `quality_checks=[…]` in `transform.py`
- **If confirmed, suggested fix**: Author `district_at_least_visible_school_sum` and `state_at_least_visible_district_sum` (`dimension: consistency`, `mustBe: 0`), using the SQL given in the 2026-09-03 review: parent rows joined to child rows on `year, district_code, race, gender` (state: `year, race, gender`), `HAVING parent < SUM(child)`. Quality checks sit outside `schema_hash`, so the contract version stays 1.1.0.

## Notes

- **Contract `schema_hash`:** `ed137f9d5a165e37f018c7a89234153a59494127b5d164105adc5cf4ce6628f2`; `version: 1.1.0`. Validation: 24 pass / 0 fail / 0 warning. `read_loss`, `masked_values`, `reclassified`: absent (0 events).
- **Structure-doc wording, 601-0277 (no data impact):** the FY2026-3 section lists `601-0277` Appling County Primary School among "four new schools". It is a returning code with the same name: it is in bronze and gold for 2010-2022 (2022 Total row `"143","*","*","151","*","329","34"`), absent in 2023-2025, and back in 2026. In those years its students appear folded into 0177 Appling County Elementary School (Hispanic Total 136 in 2022 -> 274 in 2023; 267 in 2025 -> 76 in 2026). Gold is correct as published. The other three schools (623-0207, 669-0395, 697-0295) and the four charter campuses first appear in 2026.
- **Dimension `active` flag:** all eight 2026 new or returning entities have `active = false` in the dimensions, because the NCES CCD snapshot (SY 2024-25) predates them. This follows the dimension's documented semantics, `active` is `join_projected: false` (not in fact-query output), and it is a dimension matter, not this topic's.
- **Absent in 2026:** 16 school keys present in 2025 are gone, including the charters 7830642 and 7830647 (districts 235 -> 237: -2, +4), matching the structure doc. They are publisher closures; their 2010-2025 gold is untouched.
- **Bronze-wide invariants re-verified (all 34 files):** Total == Female + Male on 123,830 fully published (geography, race) triples (7,941 in 2026), 0 violations; minimum non-null 15; `*` is the only non-numeric marker; state twins identical all 17 years.
- **Environment:** `scripts/check_contracts.py` fails locally on every contract because the installed datacontract-cli does not support apiVersion v3.2.0. This is an environment problem, not this topic's, and it was not used as evidence. `scripts/check_approved_topics.py` reports drift for this topic and for the districts/schools dimensions, as expected after adding 2026 and rebuilding the dimensions; re-approval recaptures both.
- **Scratch scripts** (not committed): `<scratchpad>/emgre/review/rebuild.py`, `.../regression.py`, `.../checks2026.py`, `.../crosscheck.py`.
- **Risk hypotheses:** 1 Asian/PI conflation: PASS (split). 2 Column-rename typo: PASS (3c clean). 3 Sentinel year: N/A. 4 Derived aggregation: PASS (nothing derived; feasibility 0 violations). 5 Dedup inversion: N/A (single era; twins identical). 6 Mutual exclusivity: PASS (single convention). 7 Semantically wrong mapping: PASS (9/9 entries).
