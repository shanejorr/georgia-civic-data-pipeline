# Data Review: educator_qualifications_inexperienced_teachers_leaders

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review for the added 2025 file (school year 2024-25). The 2025 values carry over
from bronze exactly: grouped by role and poverty stratum, 5 of the 8 groups are identical
to bronze after the 8 documented drops, and the other 3 (Leaders high_poverty /
low_poverty / total) differ only by the 429 masked district Leaders rows. Sums and NULL
counts match to the cell. The §4b mask on 2025 district Leaders rows is correct, complete,
recorded and documented. Every resolver change in this refresh binds the right code. The
2018-2024 gold is **byte-identical** to the approved baseline.

One new HIGH defect: the Leaders `poverty_subgroup` label is wrong at school level. In
2025 it disagrees with the same school's Teachers stratum for 1,867 of 2,288 schools,
including 563 schools labelled high-poverty for one role and low-poverty for the other.
GOSA's Leaders HP/LP aggregates are built on these labels. The same fault exists partly in
the approved 2019 and 2024 data. There is also one LOW prose fix and one LOW judgment call.

v1 / approved-baseline parity: **MATCH for 2018-2024**. The full-topic hash differs only
because the `year=2025` partition was added. Against `docs/rebuild/v1-baseline.yaml` the
gold still **DIFFERS** for the reasons already documented at approval; this refresh does
not change that.

## Manifest Verification

Preconditions: FRESH (transform mtime 00:43:16Z < manifest 00:43:31Z < validation 00:43:55Z),
`_validation.json` passed (24 pass / 0 fail / 0 warning), `read_loss` absent (0 events;
2025 read `raw_rows 6862 == parsed_rows 6862`).

### Categorical map table

| Column | Entries | Bronze values seen | Unmapped | Contract enum == gold_values_produced | Status |
|---|---|---|---|---|---|
| `role` | 2 | `Leaders`, `Teachers` | 0 | `[leaders, teachers]` | PASS |
| `poverty_subgroup` | 5 | `High Poverty`, `Low Poverty`, `Not Applicable`, `Total`, `Unknown` | 0 | `[high_poverty, low_poverty, not_applicable, total, unknown]` | PASS |

**Full map review (2b)**

| Bronze | Gold | Correct? |
|---|---|---|
| `Teachers` | `teachers` | Yes |
| `Leaders` | `leaders` | Yes (principals / assistant principals) |
| `Total` | `total` | Yes (all schools in the entity) |
| `High Poverty` | `high_poverty` | Yes as a mapping; but the bronze **Leaders** label itself is unreliable in 2019/2024/2025, see Fix 1 |
| `Low Poverty` | `low_poverty` | Yes as a mapping; same caveat (Fix 1) |
| `Not Applicable` | `not_applicable` | Yes (Leaders at schools in neither quartile: in clean years 97-99% of these sit at schools whose Teachers row is Total-only) |
| `Unknown` | `unknown` | Yes (Leaders-only, school rows only) |

**2a Completeness, 2025.** The 2025 bronze carries exactly the documented values:
`LABEL_LVL_3_DESC` Leaders 2,854 / Teachers 4,008; `LABEL_LVL_2_DESC` High Poverty 1,584 /
Low Poverty 1,303 / Not Applicable 1,146 / Total 2,704 / Unknown 125 (bronze doc lines
121-122 agree). `#CATEGORY_DESC` is the constant `Inexperienced` on all 6,862 rows, so
dropping it is safe. PASS.

**2c / 2d.** The contract's `role_in_allowed_values` and `poverty_subgroup_in_allowed_values`
enums equal `gold_values_produced`, and `unmapped_count` is 0 for both columns. PASS.

**2e Asian/PI conflation: N/A.** No `demographic` column (`poverty_subgroup` is a school-poverty
stratum); the validator reports "No demographic column (skipped)". **2f: N/A** for the same reason.

### Row-count reconciliation

| Year | Bronze | Filtered | Gold | School | District | State | Reclassified (restore / hybrid) |
|---|---|---|---|---|---|---|---|
| 2018 | 6,395 | 0 | 6,395 | 5,678 | 711 | 6 | — |
| 2019 | 6,427 | 0 | 6,427 | 5,677 | 744 | 6 | — |
| 2020 | 6,435 | 0 | 6,435 | 5,683 | 746 | 6 | — |
| 2021 | 6,448 | 0 | 6,448 | 5,695 | 747 | 6 | — |
| 2022 | 6,460 | 0 | 6,460 | 5,703 | 751 | 6 | — |
| 2023 | 6,485 | 15 | 6,470 | 5,697 | 767 | 6 | 38 / 100 |
| 2024 | 6,462 | 4 | 6,458 | 5,652 | 800 | 6 | 20 / 40 |
| 2025 | 6,862 | 8 | 6,854 | 6,035 | 813 | 6 | 24 / 51 |

Actual parquet rows sum to 51,947, which equals manifest `total_gold` (3b PASS).

**2025 reconciliation.** By the naive suffix test the bronze splits 6,112 school / 744
district / 6 state rows (bronze doc table, line 283). The 75 reclassified rows move to
district level (819 district / 6,037 school). Dropping the 6 Genesis force-drop district
rows and the 2 source-gap school rows leaves 813 / 6,035 / 6, which matches gold exactly.

I listed every 52-character `INSTN_NAME` under the two placeholder labels in 2025: there
are 78 rows. Three are the bare school name `SAIL Charter Academy - School for Arts-Infused Learn`.
It has no charter prefix, so it correctly stays a school row and resolves to 7830618/0618.

The other 75 are aggregates:

- **24 restore.** Atlanta Unbound 4, Cirrus 4, Furlow 3, Liberation 3, Sankofa 3, The Anchor School 4, Dubois 3.
- **51 hybrid.** This includes the 8 D.E.L.T.A. STEAM / DeKalb Brilliance rows, whose cut leaves only the
  suffix's leading `-`.

That confirms the docstring's explanation of why the bronze doc's 32/43 split reads 24/51 here.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `#CATEGORY_DESC` (Era 1) | — | CORRECTLY EXCLUDED (constant `Inexperienced`, asserted per file; 2025: 6,862/6,862) |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED (`2024-25` -> 2025) |
| `SCHOOL_DSTRCT_NM` | `district_code` | MAPPED (name lookup; NULL on state rows) |
| `INSTN_NAME` | `school_code` | MAPPED (name lookup; NULL on district/state rows) |
| `LABEL_LVL_3_DESC` | `role` | MAPPED |
| `LABEL_LVL_2_DESC` | `poverty_subgroup` | MAPPED |
| `FTE` | `total_fte` | MAPPED |
| `CATEGORY_FTE` / `INEXPERIENCED_FTE` | `inexperienced_fte` | MAPPED (era-routed via `ERA_METRIC_COLUMNS`) |
| `CATEGORY_FTE_PCT` / `INEXPERIENCED_FTE_PCT` | `inexperienced_fte_rate` | MAPPED (÷100) |

Every gold column traces to bronze; nothing is fabricated. The rename-coverage guard in
`_transform_era` raises if a metric column is missing.

**Contract prose fidelity.** Checked against the bronze doc and the data:

- **Accurate:**
  - Year range 2018-2025.
  - `TFS` suppression from 2021.
  - 0-100 → 0-1 percent scale.
  - The single 120 cell sits on the dropped Gateway Academy row (bronze line 3039:
    `"Forsyth County","Gateway Academy","Leaders","Unknown","TFS","TFS","120"`).
  - `unknown` counts for 2025: 28 DJJ rows and 95 others in 49 districts, all verified.
  - District Teachers rows sum to about 0.985 of the state row in 2025 (verified 0.985375).
  - Utopian aggregates bound to Trilith.
- **Imprecise (Fix 2):** two 2025 claims, the 1.02-1.64 ratio range and "32 state-charter
  districts".
- **Contradicted by the data (Fix 1):** the `poverty_subgroup` description says that for a
  school-level row "the stratum describes the school itself". That fails for Leaders rows
  in 2019, 2024 and 2025.

## Value-Level Spot Checks

### 4a Extreme-row traces

| Metric | Row | Bronze (quoted) | Expected | Gold | Verdict |
|---|---|---|---|---|---|
| `total_fte` 2025 max / `inexperienced_fte` 2025 max | state Teachers Total | `"State of Georgia","All Georgia Schools","Teachers","Total","112105","28556","25"` | 112105.0 / 28556.0 / 0.25 | 112105.0 / 28556.0 / 0.25 | MATCH |
| `total_fte` 2025 min (10.0) | Clayton 631/0383 Utopian Academy for the Arts High School, Teachers Total | `"Clayton County","Utopian Academy for the Arts High School","Teachers","Total","10","10","91"` | 10.0 / 10.0 / 0.91 | 10.0 / 10.0 / 0.91 | MATCH |
| `total_fte` 2025 min (10.0) | Cobb 633/1054 Campbell HS, Leaders NA | `"Cobb County","Campbell High School","Leaders","Not Applicable","10","TFS","40"` | 10.0 / NULL / 0.40 | 10.0 / None / 0.4 | MATCH |
| `inexperienced_fte` 2025 min (10.0) | Bacon 603/0102 Bacon County Primary, Teachers HP + Total | `"Teachers","High Poverty","37.5","10","27"` / `"Teachers","Total","37.5","10","27"` | 37.5 / 10.0 / 0.27 | 37.5 / 10.0 / 0.27 (both) | MATCH |
| rate 2025 min (0.1) | DeKalb 644/0399 Robert Shaw Theme School, Teachers HP + Total | `"Teachers","High Poverty","21","TFS","10"` | 21.0 / NULL / 0.10 | 21.0 / None / 0.1 | MATCH |
| rate 2025 min (0.1) | Coweta 638/0191 Canongate ES, Leaders NA | `"Leaders","Not Applicable","TFS","TFS","10"` | NULL / NULL / 0.10 | None / None / 0.1 | MATCH |
| rate 2025 max (1.0) | Appling 601/0103 Appling County HS, Leaders HP | `"Appling County","Appling County High School","Leaders","High Poverty","TFS","TFS","100"` | NULL / NULL / 1.0 | None / None / 1.0 | MATCH |
| global max `total_fte` / `inexperienced_fte` | 2019 state Teachers Total | (approved; unchanged) | 162256.2 / 46940.0 / 0.29 | 162256.2 / 46940.0 / 0.29 | MATCH (2018-2024 byte-identical to approved baseline) |
| global min 0.0 | e.g. 2020 DeKalb 644/0503 East DeKalb Special Education Center | (approved; unchanged) | 0.0 true zeros (pre-2021) | 0.0 / 0.0 / 0.0 | MATCH |

### 4b Ordinary traces (2025 plus the resolver-change entities)

| Entity | Bronze (2025, quoted) | Gold | Verdict |
|---|---|---|---|
| Bulloch 616/0199 Langston Chapel ES | `"Teachers","Total","41.7","20","48"`; `"Teachers","High Poverty","41.7","20","48"`; `"Leaders","Low Poverty","TFS","TFS","50"` | 41.7/20.0/0.48 (both Teachers rows); leaders low_poverty None/None/0.5 | MATCH (label issue: Fix 1) |
| Muscogee 706/3066 Rigdon Road ES | `"Teachers","High Poverty","28","15.5","55"` | 28.0/15.5/0.55 | MATCH |
| Richmond 721/1054 Garrett ES | `"Leaders","Not Applicable","TFS","TFS","20"`; `"Teachers","High Poverty","31.3","22.3","71"` | NA None/None/0.2; HP 31.3/22.3/0.71 | MATCH |
| Bibb 611 district (Teachers kept, Leaders masked) | `"Bibb County- All Schools","Leaders","Total","1573.9","721.4","46"`; `"Teachers","Total","1304.9","586.9","45"`; `"Teachers","Low Poverty","206.8","104.4","51"` | Leaders total + HP: all NULL (mask); Teachers total 1304.9/586.9/0.45; LP 206.8/104.4/0.51 | MATCH |
| Clayton Charles R. Drew HS (new `MANUAL_SCHOOL_CODE_PINS`) | `"Clayton County","Charles R. Drew High School","Teachers","Total","82","51","62"` | 631/**0115**: 82.0/51.0/0.62 | MATCH. certified_personnel 2024-25 lists 0110 with Support Personnel only (`"0110","Charles R. Drew High School","N/A",...,"Support Personnel","1"`) and 0115 with 73+21 teachers and 6 administrators; dim 0115 active, grades 09-12 |
| Utopian 2025 aggregate (new `YEAR_SCOPED_DISTRICT_CODE_OVERRIDES`) | `"State Charter Schools- Utopian Academy for the Arts ","Teachers","Total","TFS","TFS","90"` / `"Teachers","Low Poverty","TFS","TFS","90"`; Trilith school: `"Utopian Academy for the Arts Trilith","Teachers","Total","TFS","TFS","90"` / LP `90` | 7820619 district rows: Teachers total + LP None/None/0.9; Leaders total masked | MATCH. certified_personnel 2024-25 publishes Utopian only as `"7820619","State Charter Schools- Utopian Academy for the Art","0619",...`; 7820121 (main) publishes nothing; the other Utopian campuses now sit under Clayton (631/0382-0384) |
| Jenkins virtual (new alias) | `"Jenkins County","Virtual Preparatory Academy of GA @ Jenkins","Teachers","Total","TFS","TFS","TFS"` | 682/0202 (dim "Virtual Preparatory Academy Of Ga A", grades k-12, the district's only virtual school): None/None/None | MATCH |
| SAIL (52-char bare school row) | `"State Charter Schools ","SAIL Charter Academy - School for Arts-Infused Learn","Teachers","Total","42.5","28","66"` | 7830618/0618: 42.5/28.0/0.66 | MATCH |
| Genesis bare campus rows | `"Genesis Innovation Academy for Boys","Teachers","Total","27.9","17.7","63"`; `"...for Girls","Teachers","Total","26.4","TFS","37"` | 7830615/0615 27.9/17.7/0.63; 7830616/0616 26.4/None/0.37 | MATCH |
| Era 2 sample (2022 Decatur 643/4052 Jones-Wheat) | bronze doc sample `"Jones-Wheat Elementary School","Teachers","Total",39.6,15.6,39` | 39.6/15.6/0.39 | MATCH (unchanged approved year) |

**Resolver-guard check (2025).** I ran the shared resolver on every distinct 2025 name
combination:

- **No rows bound to the 782 or 783 umbrella codes.** In the whole topic, the only rows on
  any umbrella-family code are the pre-existing 799 rows (2020: 8, 2021: 4).
- **Every placeholder school row resolved to its own 7-digit campus.** That covers 37
  `State Charter Schools ` names, 12 `State Charter Schools-` names and 3
  `State Specialty School` names. Examples: Georgia Connections Academy (Virtual) →
  7820412/0412, Resurgence Hall Middle Academy → 7830641/0641, Discovery Regional HS →
  7820620/0620.
- **Only 2 combinations stayed unresolved**, and both are the documented source gaps:
  - Forsyth Gateway Academy. The dim has two Forsyth "Gateway Academy" codes (6002 and
    6501), and certified_personnel 2024-25 shows administrators at both (1 and 5).
  - DJJ Georgia Preparatory Academy Online. It is in neither the dim nor certified_personnel.
- **96 school rows bind to inactive-dim program codes** (6xxx GNETS / alternative / virtual
  / career-academy programs, `z_Alpha Academy` → 722/6500). All are exact-name matches.

### Exhaustive 2025 bronze-vs-gold reconciliation

I grouped rows by (role, poverty_subgroup) and compared row count, the sum of each metric
and the NULL count of each metric. Bronze is taken after removing the 8 rows the
documented drop predicates select (6 Genesis aggregates, Gateway, GPA Online):

```
groups identical: 5 [('leaders','not_applicable'), ('leaders','unknown'), ('teachers','high_poverty'), ('teachers','low_poverty'), ('teachers','total')]
leaders high_poverty rows 717 717 | bronze-minus-masked == gold: [True, True, True] | gold nulls [714, 716, 267] == bronze nulls + masked non-null [714, 716, 267]
leaders low_poverty  rows 660 660 | bronze-minus-masked == gold: [True, True, True] | gold nulls [659, 659, 243] == [659, 659, 243]
leaders total        rows 202 202 | bronze-minus-masked == gold: [True, True, True] | gold nulls [201, 201, 201] == [201, 201, 201]
```

Every 2025 difference between bronze and gold is accounted for by the documented drops and
the §4b mask.

### 4c Sentinel year-attribution (Risk 3): N/A

`year` comes from `LONG_SCHOOL_YEAR` via `parse_school_year`, with the filename only as a
cross-check. The 2025 file has a single value, `2024-25` (6,862 rows), and all 6,854 gold
rows sit in `year=2025`. No year is embedded in the name strings. The new year-scoped pin
keys on the parsed year, which is correct.

### 4d Aggregate-row reconciliation / feasibility (Risk 4)

The aggregates come from bronze, so I ran the feasibility screen.

**2025 Teachers Total.** No district row is smaller than its largest school row (0 of 201).
In the 152 districts with no suppressed school, the school sum divided by the district row
has mean 1.0001 and range 0.995-1.0017; the worst case is Greene 666, 198.5 vs 199.5. In
2024 the range was 0.9991-1.0017.

**State level.** The district Teachers Total rows sum to 0.985 of the state row. The gap
(~1,640 FTE) is explained by the districts with school rows and no district row: 31
charter codes plus DJJ 891, whose school Teachers rows hold 1,582.4 non-null FTE. For
Leaders, the 2025 district Leaders/Total rows sum to **124,213.8 against the state's
6,964.1, 17.8 times**. In 2018-2020 the ratio was 1.000-1.0006 and in 2021-2024 about 0.93.
That is the §4b fault, masked; see 5b.

### 4e Dedup tie-break (Risk 5): N/A

There is one file per year, so no year is covered by two eras. In 2025 no duplicate keys
reach dedup after the Genesis force-drop. The manifest's only `duplicate_rows_deduped` row
is the 2024 Utopian pair, which is unchanged.

### 4f Suppression semantics

- `TFS` → NULL, numerator: Robert Shaw `"21","TFS","10"` → 21.0 / None / 0.1.
- `TFS` → NULL, all three metrics: Jenkins virtual `"TFS","TFS","TFS"` → None / None / None.
- The 2025 bronze has only one non-numeric marker, `TFS` (FTE 2,537, CATEGORY_FTE 2,986,
  PCT 647).
- The numeric floor is 10 and there are no zeros, which matches the bronze doc.

PASS.

## Validation Cross-Read

- **`_validation.json`:** passed, 24 pass / 0 fail / 0 warning. `contract_parquet_schema`
  (24 files), `grain_uniqueness`, `contract_quality_sql` ("All 16 contract quality checks
  pass") and `foreign_keys` (244 district keys, 2,533 school keys resolve) all pass.
- **`schema_hash`:** `97f942f22b6bb4ed8c400d5006fa87998929f352b6c65529faec9cd00e51b4dc`,
  unchanged from the pre-run contract. `version` stays 1.1.0, which is correct because only
  prose, years and quality checks changed.

**5b §4b masking audit: `_null_misreported_district_leaders`.** PASS on correctness,
completeness, recording and documentation.

*Correct.* Every 2025 district with both Leaders and Teachers Total values has Leaders/Teachers
FTE at or above 1.0, against 2018-2024 maxima of 0.268 (standard) and 0.175 (charter):

| Year | Standard districts (min / median / max ratio) | Charter aggregates (min / max ratio) |
|---|---|---|
| 2025 | 1.0199 / 1.125 / 1.6438 (n=180) | 1.0063 / 1.7818 (n=16) |
| 2024 | max 0.0947 | — |

The Leaders-vs-Teachers rate gap (mean |Lr − Tr|) collapses to 0.014 in 2025, from
0.09-0.14 in 2018-2024. Gwinnett is the extreme case: 12,974.4 Leaders FTE vs 11,980.2
Teachers FTE in 2025, against 742.1 vs 11,982.9 in 2024. The 2025 state Leaders Total
(6,964.1) and the 2025 school Leaders rows look normal:

| Year | School Leaders rows with a non-null FTE | Their FTE sum | Their mean rate |
|---|---|---|---|
| 2025 | 17 | 201.5 | 0.537 |
| 2024 | 16 | 188.9 | 0.527 |

*Complete.* All 429 district Leaders rows (142 HP, 86 LP, 201 Total) have all three metrics
NULL in gold. All other 6,425 rows from 2025 equal the pre-mask frame.

*Recorded.* The manifest's `masked_values` (423 / 405 / 429, years [2025]) equals the
pre-mask non-null counts I recomputed: 423 / 405 / 429.

*Documented.* The `description` of each of the three metrics and their `null_meaning` say
so, and so does a `limitations` paragraph.

*Range guards and new quality checks.* The contract's range guards hold (proportion
[0, 1]; counts ≥ 0). I ran both new quality checks on the pre-mask frame and on gold:

| Check | Violations before the mask | Violations in gold |
|---|---|---|
| `district_fte_within_state_fte` | 8, all in 2025 | 0 |
| `district_leaders_fte_below_teachers_fte` | 196 | 0 |

So the guards would catch the fault if it ever reached gold unmasked.

*Detector.* It re-detects the fault both ways (pinned years vs detected years), so a
revised file stops the run. The thresholds in its comments match the data: 2018-2020 at
1.000-1.0006, 2021-2024 at about 0.93, 2025 at 17.84.

**5c §15b coverage.** The two new checks cover the 2025 fault. One obvious invariant is
**missing**: a school's Leaders stratum never contradicts its own Teachers stratum (no
school is high-poverty for one role and low-poverty for the other). It holds with 0
violations in 2018 and 2020-2023 and fails in 2019, 2024 and 2025. It is folded into Fix 1.

**5d v1 parity.** Script output, verbatim:

```
DIFFERS from v1
  v1:  b8212c9fd819f87366b26294c9db805d93e312bb1b112ebfffcabff99c743724
  now: aa2904b88599003f95a151fa7a245f2a64b7ae4fd065c644713af0d55d392676
```

- **Against the approved baseline (the parity reference for this refresh): MATCH for
  2018-2024.**
  - The pre-refresh snapshot hashes to `b47e0ac6839a42ae7a1d8a52636cb9509a74be1e1c6972674cc9a0932060ee9e`.
    That equals `approved_gold_sha256` in `topic-status.yaml`.
  - The current 2018-2024 partitions hash to the same value, and every partition file is
    frame-equal to the snapshot.
  - The full-topic hash differs only because of the new `year=2025` partition.
- **Against `docs/rebuild/v1-baseline.yaml`:** the DIFFERS above is the original, already
  explained v1 delta (20 v1 rows → 17 rows in 2023-2024: Coweta 7830601→7830610, Coastal
  Middle 0198→0311, Oakhurst 0103→0105, Barrow Arts 2023 dropped). This refresh does not
  change it.

## Cross-Era Consistency

- **Regression of 2018-2024:** byte-identical to the approved snapshot, including after the
  dim rebuild and every change to `_educator_lookups.py`. The retargeted aliases (Centennial,
  Charles Drew JA/SR, Kindezi, King MS, Union Point), the removed Georgia Connections alias,
  the placeholder `return None` and the umbrella reverse-prefix guard produce identical
  bindings in those years.
- **Cross-year NULL sweep (3c):** no column is ~100% NULL in any year. The metric NULL
  rates follow the documented suppression step (0 in 2018-2020; 0.40-0.53 for the FTEs and
  0.11-0.16 for the rate from 2021). The 2025 rate NULL share rises to 0.157 because of
  the mask; 0.107 in 2024.
- **Year-over-year (3d), state level:**

  | Series | 2024 | 2025 | Change |
  |---|---|---|---|
  | Teachers Total FTE | 113,554.9 | 112,105 | −1.3% |
  | Teachers inexperienced FTE | 29,986.4 | 28,556 | — |
  | Teachers rate | 0.26 | 0.25 | — |
  | Leaders Total FTE | 6,865.9 | 6,964.1 | — |
  | Leaders rate | 0.39 | 0.40 | — |
  | Teachers high_poverty FTE | 22,884.2 | 29,612.3 | **+29%** |

  The Teachers high_poverty jump comes from stratum membership rising from 553 to 747
  schools; it is identical in the emergency and out-of-field 2025 files. See Judgment
  Call 1.

  No jump exceeds 10x, and no 1.5-2x level shift reverts. Teachers non-additivity holds in
  2025: district sum / state = 1.386 (1.38-1.49 in prior years).
- **Leaders poverty-stratum consistency across roles:** clean in 2018 and 2020-2023 (97-99%
  agreement), broken in 2019 (69%), 2024 (55%) and 2025 (18%). See Fix 1.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Rename-coverage guard; `#CATEGORY_DESC` asserted constant before drop |
| Era routing | PASS | 2025 detected as `era_1_2023_2025_category_desc` (manifest) with the 9-column signature |
| Filter logic logged + justified | PASS | 2025: 6 `force_drop_ambiguous_truncated_district_aggregate` + 2 `source_gap_school`, all manifest-recorded and traced to bronze lines 5991-5993/5996-5998, 3039, 2529 |
| Normalization map completeness | PASS | Both maps cover every bronze value; `replace_strict` sentinel would surface a new value |
| `strict=False` casts | PASS | Only non-numeric 2025 token is `TFS` |
| Dedup keys + tie-break | PASS | Per-level keys; collision guard runs first; 0 dedups in 2025 |
| Year extraction | PASS | `LONG_SCHOOL_YEAR`; filename cross-check |
| Truncation repair (2025) | PASS | 24 restore + 51 hybrid enumerated and matched; SAIL bare row left as school |
| Shared resolver changes | PASS | 2025 bindings verified (Drew 0115, Utopian 7820619, Jenkins 0202, no umbrella bindings); 2018-2024 byte-identical |
| §4b mask (5b) | PASS | Correct, complete, recorded, documented, guarded |
| Leaders stratum label (bronze fault, not handled) | FLAG (HIGH) | Fix 1 |
| Served prose precision | FLAG (LOW) | Fix 2 |

## Required Fixes

### Fix 1: School Leaders `poverty_subgroup` labels contradict the school's own Teachers stratum in 2025 (and 2019, 2024); GOSA's Leaders HP/LP aggregates are built on them
- **Severity**: HIGH
- **Issue**: The poverty stratum is a property of the school, so a school's Leaders row
  should carry the same stratum as its Teachers row. In clean years it does. In the 2025
  file it mostly does not, and in 2019 and 2024 it often does not. The label assignment
  is systematic, not random:
  - Teachers-high-poverty schools are labelled Leaders "Low Poverty".
  - Teachers-low-poverty schools are labelled "Not Applicable".
  - Teachers-mid schools are labelled "High Poverty".

  Gold serves these labels as published. As a result:
  - `poverty_subgroup = 'high_poverty'` on Leaders rows selects the wrong schools.
  - The Leaders high-poverty vs low-poverty comparison, the ESSA equity view this topic
    exists for, is wrong for 2025. It is partly wrong for 2019 and 2024.
- **Evidence**:
  - **Bronze, same school.** Bulloch / Langston Chapel ES, 2025:
    `"Leaders","Low Poverty","TFS","TFS","50"` next to
    `"Teachers","High Poverty","41.7","20","48"`. In 2023 the same school was Leaders
    `"High Poverty"` and Teachers `"High Poverty"`. Gold Leaders label by year:
    high_poverty 2019-2023, then **low_poverty in 2024 and 2025**; the Teachers label is
    high_poverty 2020-2025.

    Bacon County Primary, 2025: Leaders `"Low Poverty"` vs Teachers `"High Poverty"`.
    Richmond / Garrett ES, 2025: Leaders `"Not Applicable"` vs Teachers `"High Poverty"`;
    Leaders was `"High Poverty"` in 2018, 2020, 2022 and 2023.
  - **Agreement of the school Leaders stratum with the same school's Teachers stratum**
    (Teachers Total-only → not_applicable; `unknown` excluded):

    | Year | Agreement | Disagreeing rows / joined schools |
    |---|---|---|
    | 2018 | 0.984 | |
    | 2019 | **0.688** | 707 / 2,267 |
    | 2020 | 0.975 | |
    | 2021 | 0.974 | |
    | 2022 | 0.983 | |
    | 2023 | 0.986 | |
    | 2024 | **0.553** | 1,001 / 2,237 |
    | 2025 | **0.184** | 1,867 / 2,288 |
  - **Direct contradictions** (high-poverty for one role, low-poverty for the other): **0**
    in 2018 and 2020-2023; **261** in 2019, **338** in 2024, **563** in 2025.
  - **2025 cross-tab, Teachers stratum → Leaders label:**
    - high_poverty (747 schools) → low_poverty 551, not_applicable 189, unknown 5, high_poverty **0**.
    - low_poverty (576) → not_applicable 549, low_poverty 14, high_poverty 12.
    - Total-only (973) → high_poverty 562, not_applicable 407, low_poverty 4.
  - **The Leaders label is the wrong side.**
    - Teachers strata match the emergency sibling topic for 100% of schools in 2019, 2024
      and 2025.
    - For the disagreeing schools I compared each role's label with the nearest year in
      which the roles agree:

      | Disagreeing year, compared with | Teachers label matches | Leaders label matches |
      |---|---|---|
      | 2019, compared with 2018 | 81.6% | 14.7% |
      | 2019, compared with 2020 | 75.3% | 15.1% |
      | 2024, compared with 2023 | 81.8% | 10.7% |
      | 2025, compared with 2023 | 72.5% | 13.9% |

      For reference, ordinary year-to-year stability is about 0.81: 2023 vs 2022 Teachers
      0.809, Leaders 0.816.
  - **The aggregates inherit the labels.** In unsuppressed 2019, the district Leaders HP
    rows equal the sum of that district's Leaders-labelled HP school rows in 100% of 86
    districts (LP: 96.6%). They equal the sum of Leaders at Teachers-HP schools in only
    32.6% (LP: 19.5%).

    State 2019 Leaders LP is 1,196.1. The Leaders-labelled LP schools sum to 1,196.7; the
    Leaders at Teachers-LP schools sum to 1,395.8.

    2024 example: Henry County's Leaders HP row (28.0 FTE) covers 11 Leaders-labelled HP
    schools, while its Teachers HP row (18.5 FTE) covers 1 school. That is why Leaders HP
    FTE exceeds Teachers HP FTE there.
  - **Affected gold:**
    - School Leaders rows with a contradicted label: 707 (2019), 1,001 (2024), 1,867 (2025).
    - District Leaders HP/LP rows with values: 173 (2019), 212 (2024). The 2025 ones are
      already masked.
    - State Leaders HP/LP rows: 2 per affected year.

    The contract's `poverty_subgroup` description ("For a school-level row the stratum
    describes the school itself") is contradicted for these rows.
- **Location**: `transform.py`, specifically `_transform_era`, a new §4b helper next to
  `_null_misreported_district_leaders` in `main()`, and the `poverty_subgroup` description,
  `limitations` and `quality_checks` in `_emit_contract_and_readme`.
- **Suggested fix**: Add a detector modelled on `MISREPORTED_DISTRICT_LEADERS_YEARS`.
  Pin the years whose school Leaders/Teachers stratum agreement falls below about 0.90:
  {2019, 2024, 2025}. Re-detect them every run, both ways. For those years:
  1. **Recommended: repair the school Leaders labels.** Relabel each school-level Leaders
     row from the same school's Teachers stratum in the same file: Teachers HP/LP → same;
     Teachers Total-only → `not_applicable`. Keep `unknown` rows, and the 5 rows without a
     Teachers row, as published. Record the count via `manifest.record_reclassified`. The
     evidence is in-file and the Teachers strata are corroborated by the sibling topics.
     A school carries one Leaders row, so the grain is unaffected.
  2. **NULL-mask the Leaders aggregates.** Under §4b, NULL all three metrics on district
     and state Leaders `high_poverty` / `low_poverty` rows in those years. Their member
     sets are the mislabelled ones; that is shown exactly for 2019 and cannot be
     recomputed under suppression. Record via `record_masked`.
  3. **Add a quality check**, e.g. `school_leaders_stratum_consistent_with_teachers`:
     count school rows where the Leaders row is high_poverty and the Teachers row
     low_poverty, or the reverse. Must be 0. It holds today in 2018 and 2020-2023.
  4. **Document** the fault, years and remedy in the `poverty_subgroup` description and in
     `limitations`.

  The fix changes the **approved** 2019 and 2024 gold, so the topic needs re-approval. The
  choice of remedy (relabel vs mask-and-caveat only), and whether to extend it to 2019 and
  2024 now, is Shane's call. If only 2025 is fixed now, the 2019 and 2024 fault must at
  least be stated in `limitations`.

### Fix 2: Two 2025 figures in served contract prose are imprecise
- **Severity**: LOW
- **Issue**: Two statements in the served contract text are not exact.
  - **The ratio range.** Several places say "the 2024-25 file reports each district's
    Leaders FTE at 1.02-1.64 times its Teachers FTE": the `total_fte` description,
    `limitations`, the §4b `usage` paragraph, and the description of
    `district_leaders_fte_below_teachers_fte`. That range holds for the 180 standard
    districts only. The 16 charter aggregates with both values run 1.006-1.782.
  - **The 32 districts.** `limitations` and the `inexperienced_fte` description say
    "In 2025, 32 state-charter 'districts' ... publish only school rows and no district
    aggregate". The 32 codes with school rows and no district row break down as:
    - 29 charters that publish no aggregate.
    - The 2 Genesis codes (7830615 / 7830616), whose published aggregates are force-dropped
      by the transform.
    - Department of Juvenile Justice (891, `state_agency`, not a charter). It also had no
      district rows in 2024.
- **Evidence**:
  - The 2025 ratios: standard districts min 1.0199, max 1.6438 (n=180); charter districts
    min 1.0063 (7830620, 15.9 vs 15.8), max 1.7818 (7830641 Resurgence Hall Middle Academy,
    19.6 vs 11.0).
  - The 2025 codes with school rows and no district row are 7820108 ... 7830649 and 891.
    The districts dim types 891 as `state_agency`.
- **Location**: `_emit_contract_and_readme` (column descriptions, `limitations`, `usage`,
  quality-check descriptions) and the module docstring.
- **Suggested fix**: Write "1.02-1.64 times in the 180 standard districts (1.01-1.78 in the
  state-charter aggregates)". Replace "32 state-charter 'districts'" with "29 state-charter
  'districts' publish no district aggregate (plus Genesis Boys/Girls, whose aggregates are
  dropped, and the Department of Juvenile Justice, which publishes no district rows in
  2024-2025)". This is prose only, with no `schema_hash` or `version` change.

## NEEDS_JUDGMENT

### Judgment Call 1: The 2025 Teachers high-poverty stratum grew from about 555 to 747 schools
- **Severity if confirmed**: LOW
- **Suspicion**: The 2025 Teachers `high_poverty` rows cover 747 schools, 32.5% of the 2,296
  schools with a Teachers Total row. In 2018-2024 the share was 553-575 schools, about 25%.
  State HP Teachers FTE rises from 22,884.2 to 29,612.3 (+29%) while the HP rate barely
  moves (0.32 to 0.30). Anyone trending HP counts, or comparing the HP stratum's
  composition across 2024 to 2025, is comparing different school sets. The stratum is also
  no longer a quartile by school count, which the `poverty_subgroup` description implies.
- **Evidence available**:
  - Teachers school rows by stratum, HP / LP / Total-only: 553 / 555 / 2,245 in 2024;
    747 / 576 / 2,296 in 2025.
  - The 2025 state HP row `29612.3` is identical in the emergency
    (`"Teachers","High Poverty","29612.3","3181.3","11"`) and out-of-field 2025 files, and
    the school-level Teachers strata match the emergency topic 100%.
- **Why uncertain**: This is the publisher's classification, applied consistently across
  three files. It probably reflects a change in GOSA's poverty measure or cut-points, but
  that is speculative and undocumented in the CSVs. It is not a data error, only a
  comparability break.
- **Location**: The `poverty_subgroup` description and `limitations` in
  `_emit_contract_and_readme`. The sibling topics' contracts may need the same note.
- **If confirmed, suggested fix**: Add one sentence: "In 2025 the high_poverty stratum
  covers more schools than in earlier years (747 vs 553-575 Teachers school rows; state HP
  Teachers FTE +29%), so HP counts are not comparable across 2024-2025; rates are."

## Notes

- **Contract:** `schema_hash` `97f942f22b6bb4ed8c400d5006fa87998929f352b6c65529faec9cd00e51b4dc`
  is unchanged; version 1.1.0.
- **Validation:** 24 pass / 0 fail / 0 warning; 16 contract quality checks.
- **Manifest totals:** 51,974 bronze → 51,947 gold; 27 filtered. By reason: source_gap_district
  4, force_drop 13, source_gap_school 9, duplicate 1.
- **2025 bronze checksum:** matches the bronze doc (SHA-256 `652b5955…847d`). The bronze
  doc's claims about the 2025 file (row counts, markers, placeholders, Genesis pairs,
  Gateway 120, Utopian, Drew, Jenkins, the district Leaders fault) were all confirmed
  against the file.
- **Not verified here:** the claim that `YEAR_SCOPED_DISTRICT_CODE_OVERRIDES` affects only
  this topic. The emergency and out-of-field sibling transforms were not re-run in this
  review.
- **Product note:** if Fix 1 is applied, the topic's documented Leaders poverty-stratum
  coverage changes. The wiki positioning note does not appear to make stratum-level claims,
  but flag it to Shane if it does.
- **Scratch analysis scripts** used for this review:
  `<scratchpad>/review_inexp/`.
  They are not part of the repo.
