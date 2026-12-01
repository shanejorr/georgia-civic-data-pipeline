# Data Review: state_charter_academic_comparison

**Date**: 2026-10-27
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The transform reproduces SCSC's file exactly: an independent re-parse of all 1,920 bronze rows (Python `csv`, not the shared reader) matches every gold key (1,485 of 1,485) and every one of the 7,425 metric cells, except the single documented float-noise snap. The recorded decisions hold up against the CPF PDFs: Value-Add filtered, `determination` left out, district-level rows only, margin over the school comparison as key metric. One data defect comes from SCSC's file itself. In 15 whole-school (`grade_cluster = all`) rows, the charter's whole-school score counts a grade band that has no charter score as 0, while the comparison scores still include that band. One more whole-school row (Georgia Fugees 2022 content mastery) lies outside the range of its own band scores. Together these 16 rows carry margins that are wrong by up to 64 points, and they include the 2024 minimum of the key metric. The served prose also misstates the frameworks' use of the district comparison. v1 parity: N/A (new sub_topic, no v1 baseline).

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| grade_cluster | 4 | 4 (`E`, `H`, `M`, `Whole School Score`) | 0 | PASS |
| measure | 6 | 6 (Value-Add filtered before mapping) | 0 | PASS |

Completeness (2a): every value the structure doc lists (`grade`: E 675, M 606, H 242, Whole School Score 397; `measure_name`: the six non-Value-Add measures) is in `bronze_values_seen`. Contract cross-check (2c): `gold_values_produced` equals the contract `enum` for both columns. Unmapped (2d): 0 for both.

**grade_cluster (2b, every entry):**

| Bronze | Gold | Correct? |
|---|---|---|
| E | elementary | YES: SCSC's elementary grade band |
| M | middle | YES |
| H | high | YES |
| Whole School Score | all | YES: the framework's "grade band enrollment-weighted whole school score" (`scsc_cpf_framework_2021-22.pdf` p.4; 2023-24 p.6: "60% of the school's elementary school score plus 40% of the school's middle school score"). `all` is the same total spelling as `ccrpi_content_mastery`, `ccrpi_progress` and `ccrpi_readiness`. For 83 single-band schools the `all` charter and school-comparison values equal the band row exactly (0 differences), which confirms the weighted-average meaning. The exceptions are Fix 1. |

**measure (2b, every entry):**

| Bronze | Gold | Correct? |
|---|---|---|
| Content Mastery | content_mastery | YES. Charter values match `ccrpi_scoring_by_component.content_mastery` within 0.5 on 337 of 339 comparable rows. |
| Progress | progress | YES. Matches CCRPI Progress on 256 of 256 rows (2023-2025). For 2022 the 2021-22 framework p.4 confirms "SCSC generated Student Growth Percentiles- a replication of the CCRPI Progress component ... Georgia Southern University", as the contract says. |
| Grade Band Score | grade_band_score | YES (2023-2025 only) |
| Content Mastery Adjusted | content_mastery_adjusted | YES. 2020-21 framework: participation adjusted to 95%. Semantics check: the non-adjusted charter score is ≥ the adjusted one on 48 of 51 school-bands (means 54.8 vs 46.2), so the adjustment lowers scores as it should and the labels are not swapped. |
| Content Mastery Non-Adjusted | content_mastery_non_adjusted | YES |
| GaDOE Achievement | gadoe_achievement | YES |

2e (Asian/PI conflation): N/A, no `demographic` column (validator: "No demographic column (skipped)"). 2f (mutual exclusivity): N/A.

**Row-count reconciliation:**

| Year | Bronze | Filtered (Value-Add) | Gold | Bronze − filtered = gold |
|---|---|---|---|---|
| 2021 | 210 | 0 | 210 | yes |
| 2022 | 265 | 76 | 189 | yes |
| 2023 | 488 | 122 | 366 | yes |
| 2024 | 580 | 145 | 435 | yes |
| 2025 | 377 | 92 | 285 | yes |
| Total | 1,920 | 435 | 1,485 | yes |

The filtered counts equal the structure doc's Value-Add counts (76/122/145/92). Every Value-Add row has `score_type = decimal` and every kept row has `percentage`, checked independently. The parquet row count (3b) is 1,485, equal to the manifest's `total_gold`. All five expected years are present. 2020 is absent, as documented (no 2019-20 testing). No `read_loss` section, so zero events.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| system_id | district_code | MAPPED (7-digit; all 51 resolve in the districts dim: 40 `commission_charter` = every 783 code, 11 `state_charter` = every 782 code; each has exactly 1 school in the schools dim) |
| — | school_code | MAPPED (always NULL, education key shape) |
| school_year | year | MAPPED (ending year) |
| grade | grade_cluster | MAPPED |
| measure_name | measure | MAPPED (Value-Add rows filtered) |
| school_score | charter_score | MAPPED |
| school_comparison_score | school_comparison_score | MAPPED |
| district_comparison_score | district_comparison_score | MAPPED |
| (derived) | margin_over_school_comparison | MAPPED (key metric; exact difference, verified on all rows) |
| (derived) | margin_over_district_comparison | MAPPED |
| determination | — | CORRECTLY EXCLUDED. Spot-verified: all 167 scored 2020-21 rows are `Y` and all 43 TFS rows `nan`; 2024-25 bronze has no `S` at all (EX 85, N 125, Y 69, NA 3, TFS 3); Coweta Charter Academy 2024-25 middle Progress (bronze line 441: `N`, "79.00","82.00","81.00") is "Approaches" in `scsc_cpf_report_all_schools_2024-25.pdf` (Coweta section, printed p.82). |
| score_type | — | CORRECTLY EXCLUDED (constant `percentage` on kept rows) |
| school_name | — | CORRECTLY EXCLUDED (dimension attribute) |

Column identity (school vs district comparison not swapped): the 2024-25 report's bar charts for Coweta (printed p.83) show CM E 72/64, M 58/62/65; Progress E 87/79, M 79/82/81; GBS E 75/72, M 65/76/79. These equal bronze lines 435-441 and gold in order: charter, school comparison, district comparison. The elementary bars carry no district value, and bronze has one (68/84/76). As a second check, on 2024-2025 band rows `district_comparison_score` matches the home-county district's CCRPI within 0.5 on 90 of 590 rows, against 35 for `school_comparison_score`.

Contract prose fidelity: two contradictions with the source PDFs (Fixes 2 and 3) and one with the gold itself (the `grade_cluster` "weighted average" claim, Fix 1). Everything else checked agrees with bronze: year range, NULL markers, the 2022 district-comparison gap (37 CM `all` + 1 + 1 CM + 76 Progress = 115), "through 2024 school comparison NULL only where the charter has no score" (0 counter-examples), whole-school 2022 content mastery only, and the DeKalb Brilliance Academy 2023 / Sankofa Montessori 2024 all-NULL rows.

## Value-Level Spot Checks

All 1,485 rows were compared cell by cell against an independent re-parse of bronze. Every key matches, every score matches exactly, and every margin equals the Python float difference exactly. The one difference is the documented snap. Gold has 0 NaN cells. The traces below quote bronze for the extremes and one row per era.

**Extreme rows (4a):**

| Metric extreme | Bronze (line) | Gold | Verdict |
|---|---|---|---|
| charter_score max | 1141 Ivy Preparatory Academy 7820612 2021-22 M Progress "100","77.3",nan | 100 / 77.3 / NULL / 22.7 / NULL | MATCH |
| charter_score min | 353 Cirrus 7830611 2020-21 E CM Adjusted "4.641512509050485","14.280421885545076",nan | 4.6415 / 14.2804 / margin −9.6389 | MATCH |
| school & district comparison max | 676 Furlow 7830626 2023-24 H Progress "55","97.0","98.0" | 55 / 97 / 98 / −42 / −43 | MATCH |
| school comparison min | 636 Furlow 7830626 2020-21 E CM Non-Adjusted "49.00004912582858","1.7583573795063487" | margin 47.2417 | MATCH (value questioned in Judgment Call 2) |
| district comparison min | 644 Furlow 7830626 2021-22 E CM "63.6","24.5","25.1" | 39.1 / 38.5 | MATCH |
| key metric max (global, 2021) | 5 ACE 7830623 2020-21 H CM Adjusted "86.31194300000001","9.383124745139668" | 76.9288 | MATCH |
| key metric min (global, 2022) | 1782 Statesboro STEAM 7830103 2021-22 H Progress "19.2","78.0",nan | −58.8 | MATCH |
| district margin max | 14 ACE 2021-22 H CM "98.8","43.6","36.2" | 55.2 / 62.6 | MATCH |
| district margin min (global) and key metric min 2024 | 198 Atlanta Unbound 7830632 2023-24 Whole School Score Progress "27","82.0","87.0" | −55 / −60 | MATCH as transformed. **Artifact, see Fix 1**: the school's only scored band (line 194, M "79","80.0","86.0") has a margin of −1. |
| key min 2021 | 800 Georgia Connections 7820412 E CM Adjusted "13.207...","42.775..." | −29.5684 | MATCH |
| key min / max 2023 | 660 Furlow H Progress "42.7","93.143...","93.780..." / 25 ACE H CM "98.5","44.203..." | −50.4433 / 54.2967 | MATCH |
| key max 2024 | 41 ACE H CM "99","46.0","39.0" | 53 / 60 | MATCH |
| key min / max 2025 | 1649 Scintilla 7820615 H Progress "44.00","86.00","85.00" / 1469 Resurgence Hall 7830617 E CM "100.00","52.00","79.00" | −42 / 48 | MATCH |

**Ordinary rows, one per measure era (4b):**

- 2021 stopgap: line 4, ACE E GaDOE Achievement "91.87729999999999","45.051062709966416",nan → gold 91.8773 / 45.0511 / NULL / 46.8262 / NULL. MATCH.
- 2022: line 11, ACE E CM "97.5","57.0","45.1" → 97.5 / 57 / 45.1 / 40.5 / 52.4. Line 12, E Progress "85.9","86.7",nan → margin −0.7999999999999972 (unrounded, as documented). MATCH.
- 2023: lines 330-331, Cherokee Charter 7820212 E GBS "77.75999999999999","76.72664621676891","77.96310838445808" → 1.0334 / −0.2031; E Progress "82.6","86.9584867075665","87.71595092024542" → −4.3585 / −5.1160. MATCH.
- 2024: line 41 (above). MATCH.
- 2025: lines 435-441, Coweta: all six rows MATCH. They also equal SCSC's printed bar charts (see Column Coverage).
- Snap: line 1892, Yi Hwang 7830625 2022-23 Whole School Score Progress "100.00000000000007" → gold 100.0, margins 9.7542 / 11.3351 computed from the snapped value. Line 1888 (E Progress "100") confirms an elementary-only school. The other whole-school cells of the same school-year carry the same +7e-14 residue (99.70000000000007, 99.11000000000007; in range, left as given). MATCH; recorded under manifest note `float_noise_snapped_to_bound`.

**4c sentinel year attribution:** N/A. The year comes only from `school_year` (`"2020-2021"` → 2021, validated as consecutive years; ACE line 4 lands in `year=2021`). Year literals in `transform.py` appear only in docstrings and structural quality SQL.

**4d aggregate rows (feasibility screen on the `all` rows, which come from bronze):** For each whole-school row I checked that each score lies within [min, max] of its band rows (tolerance 1e-6 through 2023 and 0.5 for whole numbers). 23 cells fall outside. 15 charter rows are explained by a missing band counted as zero (Fix 1a). Georgia Fugees 2022 CM fails with every band published (Fix 1b). Yi Hwang 2024 district comparison CM (76 vs its single band's 77) is float-noise rounding: SCSC's weighted averages carry +7e-14 residue (see the snap), so a raw 76.5 can round two ways. Benign. The remaining cells are comparison scores on rows where a band's comparison is not shown; they are consistent with SCSC using the zone's real band score.

**4e dedup tie-break:** N/A. One file, no overlap years; the independent parse found 0 duplicate `(system_id, school_year, grade, measure_name)` keys.

**4f suppression semantics:**

| Marker | Bronze (line) | Gold | Verdict |
|---|---|---|---|
| `TFS` | 595 Excelsior Village 7830648 2024-25 E CM TFS,"50.00","56.00" | charter NULL; 50 / 56 kept; margins NULL | MATCH |
| `NA` | 596 Excelsior Village E GBS NA,"71.00","77.00" | charter NULL; 71 / 77 kept | MATCH |
| `TFS` (2021) | 88 Atlanta Heights 7830410 2020-21 M CM Adjusted TFS,nan,nan | all NULL, row kept | MATCH |
| `nan` | 190 Atlanta Unbound 2023-24 E Progress nan,nan,nan | all NULL, row kept | MATCH |

Per-year NULL counts equal the structure doc's table: 2021 43/43/210, 2022 5/5/115, 2023 29/29/29, 2024 14/14/14, 2025 6 (TFS 3 + NA 3)/0/0.

## Validation Cross-Read

`_validation.json`: passed, 19 pass / 0 fail / 1 warning. `contract_parquet_schema`, `contract_quality_sql` (17 checks), `grain_uniqueness` and `foreign_keys` (district_code: all 51 keys resolve; school_code: none populated) all pass. The warning is `null_rate_spikes`: `district_comparison_score` and its margin are 100% NULL in 2021 and 60.8% NULL in 2022. Bronze explains both (210 of 210 and 115 of 189 `nan`; the 2020-21 framework used only a school comparison), and the contract `null_meaning` documents them. schema_hash `ed84b41638ed60888b432b9bed3761f78126c9d7e7d6493cbe27c9edeae5086f`.

**§4b masking audit (5b):** `transform.py` has no `_null_*` helper and no `masked_values`. `_snap_float_noise_to_bounds` changes one cell (Yi Hwang 2023 `all` progress, 100.00000000000007 → 100). It is recorded as a manifest note with the published value (deliberately not `record_masked`, since nothing is NULLed), described in the `charter_score` contract description, and guarded by the [0, 100] range check, with anything beyond 1e-9 raising. PASS. Fix 1 needs a real mask, recorded with `record_masked`.

**§15b coverage judgment (5c):** the authored checks cover the margin identity and NULL propagation, `school_code` NULL, no 2021 district comparison, the 2021 stopgap set, `all` rows only in 2022-2024, and whole numbers from 2024. Missing: (a) whole-school feasibility (an `all` value within its band range when every band has a value). This is the topic's main structural invariant, and authoring it would have caught Fix 1b, so it belongs to Fix 1. (b) The era facts the contract prose asserts but no check enforces: `grade_band_score` only from 2023, 2022 `all` rows content mastery only, and school comparison NULL implying charter NULL through 2024 (Fix 4).

**v1 parity (5d):** N/A, no v1 baseline. `docs/rebuild/v1-baseline.yaml` has no `education/scsc/...` entry, and `topic-status.yaml` holds the topic at `approved: false`.

## Cross-Era Consistency

- Overlap years: none (one file, one column era).
- Measure-era continuity (mean charter / school comparison / margin by measure-year): content_mastery 2022-2025 runs 57.3/47.6/9.7, 59.5/49.4/10.0, 58.2/51.8/6.4, 60.5/53.0/7.5. Progress 2022-2025 runs 77.9/76.5/1.3, 80.9/81.8/−0.9, 76.2/81.6/−5.4, 80.4/81.7/−1.4. grade_band_score 2023-2025 runs 72.7/68.5/4.1, 69.2/69.9/−0.7, 71.7/69.7/2.0. No >10x jumps and no reverting level shifts. The 2021→2022 rise in the mean school comparison (35.4 → 59.1) is a change of measure (SCSC-calculated stopgaps vs CCRPI), not one series.
- Whole numbers from 2024: enforced by a quality check (passes); full floats through 2023, as documented.
- Cross-year NULL sweep (3c): `FLAG district_comparison_score: ~100% NULL only in [2021]` and `FLAG margin_over_district_comparison: ~100% NULL only in [2021]`. Both are explained by bronze and the 2020-21 framework, not a rename bug. `school_code` is NULL every year by design (a key column, excluded from the sweep).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Full-header era signature; `determination`, `score_type`, `school_name` dropped deliberately and documented |
| Era routing | PASS | One era; year from `school_year` with a consecutive-years guard |
| Filter logic logged + justified | PASS | Value-Add filter recorded per year (`value_add_rows_deferred_to_own_topic`); asserts `measure_name`/`score_type` agree |
| Normalization map completeness | PASS | Both maps strict (`replace_strict(default=None)` plus the unmapped guard); maps cover all bronze values |
| `strict=False` casts | PASS | `nan`/`TFS`/`NA` NULLed at read; residue raises; NaN/inf raise; 0 NaN in gold |
| Dedup keys + tie-break | PASS | Keys unique; dedup is a guarded no-op |
| Year extraction | PASS | `parse_school_year` plus validation |
| Whole-school rows taken as given | FLAG (HIGH) | 16 `all` rows are not weighted averages of their bands (Fix 1) |
| §4b masks / float snap | PASS | Snap recorded and documented; no masks yet (Fix 1 adds one) |

## Required Fixes

### Fix 1: Whole-school rows whose charter score is not a weighted average of the bands (SCSC counts a missing band as 0)
- **Severity**: HIGH
- **Issue**: SCSC defines the whole-school score as an enrollment-weighted average of the band scores, compared with the same weighting of the comparison zones. The contract's `grade_cluster` description repeats that definition. (a) In SCSC's file, when a band has no charter score (TFS/`nan`), the whole-school **charter** score counts that band's enrollment share at 0, while the whole-school **comparison** scores still include the zone's score for that band. The whole-school margins on those rows are artifacts, sometimes large. 15 rows (2022: 2, 2023: 11, 2024: 2). (b) Georgia Fugees Academy (7830634) 2022 whole-school content mastery has every band published, yet its charter and school-comparison values both lie outside the range of its band values.
- **Evidence**: The reconstructions below were computed in this review from gold and bronze. Weights come from the same school-year's fully published measures.
  - Atlanta Unbound 7830632, 2023: the elementary band is all `nan` (fall 2022-23 enrollment K-2 only, 149 of 241 students, so no tested grades). Whole/middle ratio = 0.3735408560311284 for CM (16.510505836575877 / 44.2), GBS (27.40856031128405 / 73.375) and Progress (35.29961089494164 / 94.5), identical to 16 digits. That is middle weight × middle score + elementary weight × 0. The whole-school school comparison (line 186: 83.505) is not the middle band's (line 182: 78.870), so the comparison does include the elementary zone. Gold margins: whole-school progress −48.21 against the only scored band's +15.63; CM −24.93 vs +4.09; GBS −39.57 vs +9.44.
  - SLAM Academy 7830621, 2023 GBS (middle `nan`, line 1564): weights from CM and Progress are E 0.7754 / M 0.2246 (residual 0). Zero-imputed 0.7754 × 52.57 = 40.7628 = published 40.76283422459893 (line 1568); a renormalized average would be 52.57.
  - Southwest Georgia STEM 7830612 2023 GBS (H `nan`): zero-imputed 55.0705 = published; renormalized would be 69.756. Spring Creek 7830624 2023 GBS (H `nan`): zero-imputed 67.6213 = published; renormalized 72.643.
  - Georgia Fugees 7830634, 2023 CM and GBS (H TFS/`nan`, lines 939-940): middle weight 0.6961 from Progress (line 949); 0.6961 × 45 = 31.326 = published 31.325966850828724 (line 947); 0.6961 × 78.695 = 54.782 = published 54.78215469613259 (line 948).
  - Statesboro STEAM 7830103, 2023 (E TFS on all three measures): M/H weights solved from CM and Progress sum to 0.917 (implied E 0.083; fall enrollment E share 0.0785). They predict GBS 60.449, exactly the published 60.449.
  - 2022 (whole school is CM only): Genesis 7830615 whole 46.478 (line 716) lies below both scored bands, E 50.5 and M 48.7 (lines 707, 713; H all `nan`, line 710). SLAM 7830621 whole 13.827 (line 1558) lies below its only scored band, E 17 (line 1552).
  - 2024: Atlanta Unbound progress whole "27" (line 198) vs the only scored band, M "79" (line 194; E `nan`, line 190). Weights from CM/GBS give E 0.667, so zero-imputed = 26.3; renormalized would be 79. The gold margins −55 / −60 are the 2024 minimum of the key metric and the global minimum of `margin_over_district_comparison`. Statesboro 2024 progress whole 45 (zero-imputed 43.6 by enrollment, renormalized 49.8) follows the same pattern. SCSC's own 2023-24 report (Atlanta Unbound, printed p.58) prints Schoolwide CCRPI Progress "DNM" while the band designations are E "NA" and M "Approaches", so SCSC's designation used this artifact.
  - (b) Georgia Fugees 2022 CM, lines 932/935/938: bands H "16.7","42.6" and M "22.1","39.2", whole "40.140476190476186","47.74285714285714". A weighted average must lie in [16.7, 22.1] (charter) and [39.2, 42.6] (school comparison). The published values match a one-column shift: w_H = 0.2766 reproduces 40.1405 from the band **school comparisons**, and the same weight on the band **district comparisons** (50.6, 46.6) gives 47.71 ≈ 47.743, within the bands' 0.1 rounding (fall H share 50/168 = 0.298). The likely true whole-school margin is about −19.5, not the gold −7.60.
  - Control: for all 83 single-band whole-school rows, gold `all` equals the band exactly for charter and school comparison (0 differences).
- **Location**: `transform_file()`, after `_snap_float_noise_to_bounds(_cast_scores(df), manifest)` and before the margins are computed. Also `_emit_contract()` (the `grade_cluster` and `charter_score` descriptions/`null_meaning`, plus `quality_checks`).
- **Suggested fix**: Add a rule-based §4b mask, recorded with `manifest.record_masked(...)` per year and reason, before the margins are computed:
  1. On `grade_cluster = 'all'` rows, NULL `charter_score` when any band row of the same `(year, district_code, measure)` has a NULL `charter_score`. Reason `whole_school_counts_missing_band_as_zero`. 15 cells: 2022: 2, 2023: 11, 2024: 2.
  2. On `all` rows whose bands are all non-NULL for a score column, NULL that column's whole-school value when it lies outside [min, max] of the band values (tolerance 1e-6 through 2023 and 1.0 from 2024, so Yi Hwang 2024's 76 vs 77 float-noise rounding passes). Reason `whole_school_outside_band_range`. 2 cells: Georgia Fugees 2022 CM `charter_score` and `school_comparison_score`.

  Margins then go NULL through the existing NULL propagation, and the `*_null_iff_term_null` checks keep holding. Leave the comparison scores on the rule-1 rows as given: they are valid weighted zone scores. Document this in the `grade_cluster` description and the `charter_score` `null_meaning`. Name the mechanism: SCSC's file and its schoolwide designations count a band with no charter score as 0, so such whole-school charter scores are withheld. Name the Fugees 2022 row. Author two quality checks: (i) no `all` row has a non-NULL `charter_score` while a band row of the same key has a NULL one; (ii) for each score column, an `all` value lies within its band range (with the tolerances above) when every band has a value. If you would rather keep SCSC's figures because they drove SCSC's own designations, the minimum fix is still the contract caveat plus quality check (ii) with documented exceptions. The `grade_cluster` description cannot keep calling these rows weighted averages.

### Fix 2: Contract misstates how SCSC used the district comparison ("2023-24 framework", elementary, "primary comparison")
- **Severity**: MEDIUM
- **Issue**: The `district_comparison_score` description says "The 2023-24 and 2024-25 frameworks say district comparison scores are used only for the middle and high grade bands, yet SCSC's file carries elementary district comparison scores from 2022 on". The 2023-24 framework says no such thing. Restricting the district comparison to middle and high was a 2024-25 change, so the 2022-2024 elementary district comparisons were part of SCSC's method, and only the 2025 ones are unused. The `school_comparison_score` and key-metric descriptions also call the school comparison "SCSC's primary comparison". In 2022-2024, though, SCSC credited a charter for outperforming either comparison on equal terms. Data Talk and MCP would ground answers on this text.
- **Evidence**: `scsc_cpf_framework_2023-24.pdf` p.6 describes the District Comparison Zone Score with no grade-band restriction. The sentence "District Comparison scores are only used in the middle and high school grade bands." first appears in `scsc_cpf_framework_2024-25.pdf` p.5. `scsc_accountability_presentation_2024-25.pdf` p.6: "The following academic CPF changes have been fully adopted for the 2024-2025 school year: ... Removal of the District-Weighted Comparison Score for the elementary grade band". `scsc_cpf_framework_2021-22.pdf` p.4: "outperforms the school-weighted or district-weighted comparison score on any one or combination of the above measures in all grade bands served". `scsc_cpf_framework_2022-23.pdf` p.6: "NOTE: A school is considered meeting standards if it outperforms any on one or combination of the comparison calculations". In the 2024-25 report, Coweta's elementary bar charts (printed p.83) show no district bar, though bronze has one (68/84/76). The structure doc's own determination evidence says 2023-24 determinations follow "the better of the school and district comparisons".
- **Location**: `_emit_contract()`: `district_comparison_score.description`, `school_comparison_score.description`, `margin_over_school_comparison.description`. Also the structure doc's ETL Consideration 9 and "Contract prose to carry".
- **Suggested fix**: Reword to the following. In 2022-2024 SCSC credited a charter for outperforming either the school or the district comparison, in every grade band. From 2025 (school year 2024-25) the district comparison applies only to middle and high, so the 2025 elementary district scores in SCSC's file were not used. Replace "SCSC's primary comparison" with a statement of what is true: the school comparison is the one published for every year and grade band (the only one in 2021, partial district coverage in 2022), which is why it is the key metric. The key-metric choice itself stands.

### Fix 3: Unreproducible CCRPI match count in the served `charter_score` description
- **Severity**: LOW
- **Issue**: The description says content mastery "matches the ccrpi_scoring_by_component topic within 0.5 points on 360 of 362 comparable rows (2022-2025)". Against current gold it is 337 of 339. The two named exceptions and the progress figure (256 of 256) do reproduce.
- **Evidence**: Joining band rows with a charter score to `ccrpi_scoring_by_component` district rows on `(year, district_code, grade_cluster)` gives 339 comparable rows, 337 within 0.5. The exceptions are 7820614 2022 elementary 84.7 vs 89.7 and middle 78.7 vs 94.2. There are 340 CM band rows with a charter score; 7830641 2023 middle has no CCRPI row. School-level CCRPI rows give the same 337 of 339.
- **Location**: `_emit_contract()`, `charter_score.description`; structure doc ETL Consideration 11.
- **Suggested fix**: Change it to "337 of 339", or drop the counts and keep "all but two comparable rows".

### Fix 4: Era facts asserted in the contract prose are not enforced
- **Severity**: LOW
- **Issue**: The contract states that `grade_band_score` exists only from 2023, that 2022 whole-school rows are content mastery only, and (`school_comparison_score.null_meaning`) that through 2024 a NULL school comparison occurs only where the charter has no score. No quality check enforces any of them, so a source change would silently falsify the served text.
- **Evidence**: All three hold today: `value_coverage` shows `grade_band_score` first_year 2023; the 37 `all` rows in 2022 are all content_mastery; there are 0 rows with school comparison NULL and charter non-NULL.
- **Location**: `_emit_contract()`, `quality_checks`.
- **Suggested fix**: Author three `mustBe: 0` checks. `measure = 'grade_band_score' AND year < 2023`; `year = 2022 AND grade_cluster = 'all' AND measure <> 'content_mastery'`; `year <= 2024 AND school_comparison_score IS NULL AND charter_score IS NOT NULL`.

## NEEDS_JUDGMENT

### Judgment Call 1: International Charter School of Atlanta 2022 content mastery looks garbled in SCSC's file
- **Severity if confirmed**: MEDIUM
- **Suspicion**: ICSA's (7820614) 2021-22 charter content mastery (E 84.7, M 78.7, whole school 84.3) is not GaDOE's CCRPI figure. The documented decision publishes SCSC's figures as given, but the rest of that school-year block in SCSC's file is also malformed.
- **Evidence available**: `scsc_cpf_framework_2021-22.pdf` p.4 says SCSC used "GaDOE calculated CCRPI Content Mastery scores", and `ccrpi_scoring_by_component` has ICSA 2022 at E 89.7 and M 94.2 (both district and school rows). Bronze lines 1100 and 1103: ICSA's 2021-22 Value-Add charter scores are "62" and "81", integers in an effect-size column, the only such values among the 2021-22 Value-Add rows. Line 1101: middle CM charter "78.7" equals its school comparison "78.7" exactly. With GaDOE's values the margins would be about +5.3 (E) and +15.5 (M) instead of +0.3 and 0.0.
- **Why uncertain**: SCSC may have used a different student set (e.g. full-academic-year) for ICSA. The 2021-22 report prints one designation per measure, not the numbers, and both versions give "outperforms". The structure doc records this as a known difference published as given.
- **Location**: `transform_file()` (would need a pinned §4b mask); the `charter_score` description already names the two exceptions.
- **If confirmed, suggested fix**: Mask ICSA 2022 `charter_score` for content_mastery (elementary, middle, all) with a pinned `record_masked` entry citing the malformed block. Otherwise keep the current caveat. Also flag the 2021-22 ICSA Value-Add rows to whoever builds the Value-Add topic.

### Judgment Call 2: Implausibly low 2021 SCSC-calculated content mastery comparison scores
- **Severity if confirmed**: LOW
- **Suspicion**: Some 2021 school-comparison content mastery scores (SCSC-calculated stopgaps) are far below the same zone's GaDOE Achievement comparison. That inflates the 2021 margins.
- **Evidence available**: Furlow 7830626 2021 elementary: CM adjusted 1.779, non-adjusted 1.758 (bronze line 636), GaDOE Achievement 22.280, a ratio of 12.7 against a median of 1.12 across 51 school-bands. The next highest ratios are 3.4 (7830410 E), 3.3 (7820617 E) and 2.9 (7830628 E). Furlow's elementary margin is +47.2. The key-metric maximum overall (ACE 2021 high CM adjusted, comparison 9.383 vs GaDOE Achievement 45.69) is in the same family.
- **Why uncertain**: CM and GaDOE Achievement are different calculations. Low-scoring zones with many "Beginning" students can score very low on CM. The 2020-21 report prints only designations, so there is no second publication to check against.
- **Location**: contract prose for `measure` / the limitations.
- **If confirmed, suggested fix**: Keep the values (extreme but conceivable). Add a limitation that the 2021 SCSC-calculated content mastery comparison scores run far below GaDOE Achievement for some zones, so 2021 margins on those measures are not comparable with later years.

## Notes

- schema_hash `ed84b41638ed60888b432b9bed3761f78126c9d7e7d6493cbe27c9edeae5086f`; validation 19 pass / 0 fail / 1 warning (explained); bronze checksum fresh (`check_bronze_freshness.py`: PASS).
- Independent full comparison: 1,485 of 1,485 keys and 7,425 of 7,425 metric cells match, except the one documented snap; 0 NaN.
- Recorded decisions re-checked: Value-Add filter (435 rows, all `decimal`), `determination` exclusion (verified on 2020-21, 2024-25 and a 2024-25 report page), district-only rows (each of the 51 charter districts has exactly one school; matches the GOSA single-school-charter district-row convention), key metric (the only margin with coverage in every year: district comparison absent in 2021, 61% NULL in 2022). None is a defect. Fix 2 corrects the prose around the key metric, not the choice.
- `grade_cluster` is served with `has_total: true`, `total_value: all` and `total_row_years` 2022-2024. A total-pinned query (Data Explorer default, MCP `recommended_query`) therefore sees only 2022-2024, and only content mastery in 2022. That is correct given the data; after Fix 1 a few more `all` cells are NULL.
- Margins are deliberately unrounded, so float residue shows (e.g. −0.7999999999999972, 22.700000000000003). Documented; consumers should round for display.
- The structure doc repeats the Fix 2 and Fix 3 claims (ETL Considerations 9 and 11, "Contract prose to carry"). Correct both together.
