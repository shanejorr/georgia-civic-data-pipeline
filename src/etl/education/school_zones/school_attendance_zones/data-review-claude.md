# Data Review: school_attendance_zones

**Date**: 2026-09-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This re-review covers the owner-approved changes (Cobb and Henry on ETStack, Douglas from its GeoPDFs, Paulding elementary, Polk high, Ware and Peach from SABS, Butts, and the cause records). They trace back to bronze exactly. Every changed source was re-extracted from bronze with its own adapter. All 185 zones checked in 9 districts match gold at IoU 1.0000. The three disputed areas now fall in the school the evidence supports:
- Cobb: the Garrett→Lindley area and the Terrell Mill Rd island.
- Henry: Hawthorne Ridge.

Every new cause text I could check offline matches its evidence. The morning's 8 fixes and 5 judgment calls have all landed. One real defect is new: `positional_rmse_m` now carries two different measures for GeoPDF-placed raster maps. Douglas elementary reports 0.57 m, the control-point fit. Franklin reports 43.5 m, the traced edge's distance from TIGER. The served contract text claims the fit residual for every GeoPDF (Fix 1). v1 parity: N/A (geometry topic, no v1 baseline).

## Manifest Verification

Preconditions:
- Freshness: transform mtime 2026-09-28T20:27:24Z ≤ manifest `generated_at` 20:42:06.739Z ≤ validation 20:42:06.863Z → **FRESH**.
- `_validation.json` has `passed: true` (19 pass, 0 fail, 1 warning).
- `read_loss`: 0 events.

| column | entries | bronze seen | unmapped | status |
| --- | --- | --- | --- | --- |
| school_code (alias map) | 1,846 | 1,846 | 0 | sampled (below); 3 `HELD` = withheld new schools (667 Murphy MS, 710 Crossroads ES, 721 Langford-Tutt MS) |
| method | 8 | 8 | 0 | PASS (identity; = contract enum) |
| accuracy_class | 4 | 4 | 0 | PASS (identity; = contract enum) |
| currency_status | 3 | 3 | 0 | PASS (identity; = contract enum) |
| source_publisher | 6 | 6 | 0 | PASS (identity; = contract enum) |
| zone_level | 3 | 3 | 0 | PASS (identity; = contract enum) |

**Alias map (the geometry replacement for 2b).** Every mapping in the changed districts was checked, 255 in all across 8 districts. Each check compared the source name with the dimension name and the zone grades with the NCES span, and tested whether the school's NCES point lies in its own zone.

| district | mappings | point in own zone | notes |
| --- | --- | --- | --- |
| 618 Butts | 5 | 5/5 | `Hampton L. Daughtry Elementary S` (vendor truncation) → 0104 |
| 633 Cobb (ETStack) | 108 | 108/108 | `MT BETHEL ELEMENTARY`→0278 Mount Bethel; `MTN VIEW ELEMENTARY`→0288; `PINE MTN MIDDLE`→0280; `KENNESAW MTN HIGH`→0101. Split pairs: `MCCALL PRIMARY` 0107 k-01 + `ACWORTH INTERMEDIATE` 0302 02-05, and `KENNESAW PRIMARY` 0404 k-02 + `BIG SHANTY INTERMEDIATE` 0504 03-05, each matching its NCES span |
| 675 Henry (ETStack) | 50 | 50/50 | `STOCKBRIDGE ELEMENTARY SCHOOL` 3052 k-03 and `SMITH BARNES ELEMENTARY SCHOOL` 2552 04-05 share one 6.006 sq mi area (NCES pk-03 / 04-05); `MT CARMEL`→0200 Mount Carmel; `PATES CREEK`→0196 Pate's Creek |
| 648 Douglas (Tier C) | 32 | 31/32 | Factory Shoals ES 0213 lies about 45-52 m outside its own zone, a documented test A exception (below) |
| 710 Paulding | 35 | 34/34 + 1 HELD | `Russom ES`→0204 Roland W. Russom; `Dugan ES`→0304 Connie Dugan; `McClure MS`→0108 Sammy McClure Sr.; `Crossroads ES` held (not in the dimension) |
| 715 Polk | 10 | 10/10 | high rows named by the feeder union |
| 748 Ware (Tier C) | 9 | 9/9 | SABS `schnam` names equal the dimension names |
| 711 Peach (Tier C) | 6 | 6/6 | `KAY RD`→0110, `HUNT ELEM`→0210, `BYRON`→1050 |

Spot checks in the districts with new cause records also passed:
- 611/0104 `Burdell Elementary Zone`
- 616/0199 `LANGSTON CHAPEL`
- 625/1058
- 631/5052, 5054, and 0115 `Drew HS` → Charles R. Drew High School
- 721/0394, 2054
- 761/0305
- 727/0295 Eastanollee: the new registry point (-83.24395, 34.52105) is inside its zone, 1,177 m from the edge; the evidence says 1.18 km.

This morning's sample of about 60 mappings across 25 districts, including every earlier Tier C district, is carried forward because none of those entries changed. **Semantic mapping errors: none.**

**Exclusions.** 180 entries: 68 rule-based and 112 judgment calls. **0 lack a reason, and 0 judgment entries lack evidence.** The two new entries both hold:
- **648/0398 Burnett ES (closed).** GaDOE `enrollment_by_grade` has 380 students in fall 2024 and no fall 2025 row.
- **648/0507 Youth Villages at Inner Harbour (residential treatment campus).** The dimension has it as `k12` pk-12. GaDOE counts 61 students in fall 2025; the entry's "46" is the NCES count, which is not contradictory.

The Fountain 631/2554 exclusion is unchanged, but the new research questions its premise (Judgment Call 2).

**Row counts.** The manifest has `total_gold` 1,852 and `total_bronze` 0 (per-district source files have no bronze row count). The parquet has 1,852 rows, which matches. The +63 since the Butts build:

| source | rows |
| --- | --- |
| Douglas | 32 |
| Paulding elementary | 19 |
| Ware | 8 |
| Peach middle | 2 |
| Polk high | 2 |

Coverage table: 54 complete, 15 partial, 82 one_school_per_grade, 29 not_available (was 52/16/82/30).
- Ware, Peach and Polk moved to complete.
- Douglas moved from not_available to partial.
- Colquitt 635 became partial under the new population rule.

## Column Coverage

N/A: geometry topic (per-column bronze coverage does not apply). Every gold column is written by the transform from the registry plus adapter output. `source_school_name` is verbatim from the source; provenance comes from `sources.yaml`; `retrieved_on` comes from `fetch_log.yaml`.

**Contract prose fidelity.** `schema_hash` is unchanged and so are the enums. The changed text (the `method` and `source_publisher` descriptions naming SABS 2015-16 and GeoPDF control points) is accurate. Two contradictions remain:
- **`positional_rmse_m` (Fix 1).** The description says "for a GeoPDF, the fit residual of the PDF's own control points". This is false for Franklin 659, whose GeoPDF raster rows carry the outline RMSE of 43.5 m while their fit residual is 0.0 m.
- **`purpose` / `usage` (Fix 2).** `purpose` omits the federal SABS source that Ware and Peach are now built from. `usage` says "every address sits in one zone per level", which the documented Clayton Edmonds/Huie overlap contradicts.

## Value-Level Spot Checks

**Zone traces to bronze.** Each changed source was re-extracted from bronze with its own adapter, clipped as the transform clips, and compared with gold:

| district | method (adapter) | zones traced | bronze → gold | provenance |
| --- | --- | --- | --- | --- |
| 633 Cobb | vendor_api (etstack) | All 108, including Lindley MS (`sgp__325__06.json`: "LINDLEY MS BOUNDARY", timeChanged 2026-03-23), Garrett MS, Powers Ferry ES (boundaries 24A/24B, 2026-04-26), Green Acres, McCall/Acworth, Kennesaw/Big Shanty | IoU 1.0000 each. Lindley: raw 11.132 → clip 11.038 = gold 11.038 sq mi | MATCH: `current_stated`; the vintage "re-edited 2026-03-19 to 2026-08-13" equals the min/max timeChanged of all 108 boundaries |
| 675 Henry | vendor_api (etstack) | All 50, including Oakland ES ("Oakland Elem Attbnd 06-24-24"), Dutchtown ES ("Dutchtown Elem Attbnd 08-08-25"), Luella MS/HS, Stockbridge/Smith-Barnes | IoU 1.0000. Oakland 6.766 = 6.766 sq mi | MATCH: the vintage "names dated up to 2025-08-08" matches the latest dated boundary name |
| 648 Douglas ES | raster_digitized (raster_image, `georef: geopdf`, `snap: false`) | All 19 | IoU 1.0000 (e.g. South Douglas raw 43.572 → clip 43.165 = gold). Notes: fit 0.573 m, `outline_rmse_m` 26.5, gap "Former Burnett zone" 7.718 km² | method/vintage MATCH; `positional_rmse_m` 0.57 (Fix 1) |
| 648 Douglas MS | geopdf_vector (geopdf strokes) | All 8 | IoU 1.0000. Stats: 18 lines, 7 bridges, 0 loose ends, 23 faces, 15 slivers (2.89 km²), drawn county line 37.8 m median from TIGER | MATCH (vector: rmse null) |
| 648 Douglas HS | geopdf_vector (geopdf strokes) | All 5 | IoU 1.0000. 11 lines, 6 bridges (max 2.2 m), 20 faces | MATCH |
| 710 Paulding ES | official_gis (arcgis_rest, `ELEM_DESC`) | Dallas, Shelton, Russom, Abney, Hal Hutchens | IoU 1.0000. Dallas 3.336 = 3.336. Hal Hutchens raw 10.440 → 9.477: a 2.49 km², 402 m-wide piece into Douglas, pre-clip cause "edge disagreement", the same strip the middle and high zones carry | MATCH |
| 715 Polk HS | vendor_api (feeder_union) | Cedartown HS, Rockmart HS | equal to the Find My School middle polygons: 189.057 and 122.769 sq mi, IoU 1.0000 | MATCH (`approximate_reconstruction`, like 715's other levels) |
| 748 Ware ES/MS | official_gis (arcgis_rest, SABS_1516 `leaid='1305430'`) | 6 ES + 2 MS | raw bronze `schnam` features: Wacona 122.269 → 122.262. Waycross MS 131.071 = Williams Heights 4.523 + Center 4.843 + Memorial Drive 121.705. The validator marks all 8 SABS-identical | MATCH (publisher federal) |
| 711 Peach MS | official_gis (arcgis_rest, `leaid='1304050' AND level='2'`) | Byron MS, Fort Valley MS | 48.408 → 48.402; 102.893 → 102.884; SABS-identical | MATCH |
| 618 Butts ES | vendor_api (findmyschool) | Daughtry, Stark, Jackson | vendor vs bronze SABS 2015-16: 53.820 / 53.828, 51.985 / 51.973, 82.239 / 82.240 sq mi (SABS IoU 0.9997-0.9999) | MATCH ("identical to SABS 2015-16") |

- **Disputed areas** (research geojsons intersected with gold):
  - Cobb Garrett→Lindley: 501.7 ha, 100% in 0202 Lindley.
  - Cobb Terrell Mill island: 41.5 ha, 100% in 1067 Powers Ferry.
  - Henry Hawthorne Ridge: 99.5% in 0291 Oakland, 99.3% in 0603 Luella MS, 100% in 0104 Luella HS.
- **Kindergarten codes.** Cobb's 64 `KK` files and Henry's 28 `KG` files each return the same boundary set (uuid signature) as grade 01, so the rows are k-05, with no separate kindergarten zone.
- **Checksums.** Nine new bronze files were re-hashed, including the 3 Douglas PDFs, the Ware and Peach SABS pages, an ETStack sgp file and a Paulding page. All equal the `fetch_log.yaml` sha256, and `retrieved_on` 2026-09-28 equals gold.

**Douglas label and seed naming, independently confirmed:**
- NCES points: 8/8 middle and 5/5 high schools lie in their own named face; 18/19 elementary.
- SABS 2015-16 agreement per zone: IoU ≥ 0.994 (middle and high), ≥ 0.983 (elementary).
- Factory Shoals ES: its point is outside its traced zone, and also 67.5 m outside the SABS Factory Shoals polygon, inside SABS Sweetwater. This confirms the `school_exceptions.yaml` entry.

**Adapter code paths against their unit tests.** `test_school_zones_geopdf_strokes.py` (16) plus `test_etstack_grade_runs_split_by_level` all pass.
- **`etstack._grade`.** `K`/`KK`/`KG` → `k`, `PK` → None, `5` → `05`, all asserted. Download and extract both gate on `_grade`, so the KK/KG files are now fetched and read.
- **`geopdf` strokes mode.** Read in full:
  - The linework is noded at a 1 cm grid in EPSG:5070 with the TIGER outline.
  - Free ends are bridged to another line within `max_gap_m`, with a 1 m overshoot.
  - Faces inside the district are named by labels. A label in no face, a face with two labels, or an unlabelled face wider than `sliver_m` raises an error.
  - Narrower slivers go to `_gapfill.fill_gaps`.
  - Tests cover tiling, near misses, the three failure modes, a leak, labels by lon/lat and unchanged fills mode.
- **`raster_image` `georef: geopdf` / `snap: false` / `gaps`.**
  - Pixel → page: `left + (crop + col·downsample)·72/dpi`, `top − …`, then through `geopdf.fit`. This is tested at downsample 1 and 2, with the zone edge within one pixel of the drawn divider.
  - With `snap: false`, `snap_to_blocks` is monkeypatched to fail, so a call would fail the test.
  - Gaps are traced but dropped, and unknown gaps or georef values raise errors.
  - The test asserts `positional_rmse_m` equals the fit residual, the behaviour that Fix 1 questions.
  - Not tested: a `crop` offset combined with `georef: geopdf`. Douglas uses none.

**New cause records against their evidence** (open-items research findings, GaDOE `enrollment_by_grade`, the Paulding final-recommendation PDF):

| record | checked claim | evidence | verdict |
| --- | --- | --- | --- |
| 611/0104 enrollment_cause | magnet; 0.48 on fall 2019; neighbours 0.97-1.03 | findings: 0.48; MLK 0.97, Williams 0.99, Ingram-Pye 1.03 | MATCH |
| 616/0199 enrollment_cause | 2015 transportation change; 1.13 on ETStack zones | findings: "Langston Chapel 1.13" | MATCH |
| 625/1058 enrollment_cause | STEM choice program; 0.40 on fall 2019 | findings | MATCH |
| 721/0394 enrollment_cause | 38% of new road-km; Augusta Chronicle 2022-02-22 | findings: 11.7 of 30.5 km | MATCH |
| 721/2054 enrollment_cause | Barton Chapel's 369 K-5 students | GaDOE 721/2050 K-5, fall 2025 = 369 | MATCH |
| 761/0305 enrollment_cause | 482 (fall 2020) → 579 (fall 2025) | GaDOE 0305 K-5: year 2021 = 482, year 2026 = 579 | MATCH (the "undercount" mechanism is inferred; the research rates it medium) |
| 710/1050, 0113 enrollment_causes | Dallas 160% of 360 seats; Abney 114% | final recommendation p.8: "Dallas ES 360 159.7%", "WC Abney ES 1150 114.2%" | MATCH |
| 710 sabs_causes 0194/1050 | 8 moves, about 1,412 students; additions at Burnt Hickory 2024, Northside and Roberts 2025 | findings; PDF p.7 | MATCH |
| 710 `notes` (parkway strip) | line on the south carriageway; 0 frontage residents | findings item 1 | MATCH |
| 631 overlap reason | former Unidos zone, IoU 0.96, charter ended June 2016 | findings A1 | MATCH |
| 631 sabs_causes 0115 | five HS maps reissued 04/12/2018; what moved | findings A2 | MATCH on the facts. The research rates the rezoning "medium, inferred", which the text states as fact. "(test C, 18/18)" has no evidence file offline |
| 625 `level_notes.middle` | 1,897 residents, 1,633 in one group-quarters block, 8 housing units, 4 children, SAGIS 2022 hole | findings item 4 | MATCH |
| 727 Eastanollee point | NAIP building, 612 m from the old point | findings item 5; inside the zone, 1,177 m from the edge | MATCH |
| 633 causes (0202/1060, 0397/1067); 675 cause (0291/0107) | as quoted | cobb-henry `cause_text` verbatim, plus the geometry checks above | MATCH |
| 715 feeders vintage | Rockmart 227 → 241; Cedartown 341 → 357 | GaDOE grade 8 fall 2024 vs grade 9 fall 2025 | MATCH |
| 748 vintage | 0.85-1.16x; middle zones are clean unions | test F 0.864-1.156; area sums above | MATCH |
| 711 middle vintage and `notes` | bus stops 38/40, 40/40, 11/11, 7/7; unitary status | findings item 2 (bus-stop PDFs not in bronze) | MATCH |
| 648 vintages | ES SABS IoU ≥ 0.98; MS/HS ≥ 0.99; ratios "0.80-1.28x" / "0.75-1.22x" | validator SABS IoU min 0.983 / 0.994. The ratio ranges come from the research's own calculation; the build's test F medians give 0.79-1.27 (MS) and 0.84-1.30 (HS) | MATCH in substance; the ranges do not reproduce exactly (Notes) |
| 618 `sabs_copy_evidence` | the polygons are the SABS 2015-16 lines | areas above | MATCH |

**Carried forward, re-verified in gold.** The morning's Fixes 1-6 all landed:

| school | gold row now |
| --- | --- |
| 625/0514 | elementary k-05 |
| 625/0517 Formey | k-01 |
| 625/2068 | 02-05 |
| 657/4054 | k-01 |
| 635/3052 | middle 08-08 |
| 635/1554 | high 09-12 |
| 709/0298, 786/0100 | excluded |
| 786/0200 | k-05 + middle 06-06 |
| 786/0103 | 07-08 |
| 666/0101 | 06-08 |
| 666/0201 | k-05 |
| Murray 705 | k-05 / 06-08 / 09-12 |

The morning's zone traces (Barrow, Fayette, Savannah, Emanuel, Lee, Bryan, Troup, district outlines) are carried; those sources did not change.

## Validation Cross-Read

`_validation.json`: 19 pass / 0 fail / 1 warning.
- **Pass:** `contract_schema`, `grain_unique`, `contract_quality_sql` (12/12), `foreign_keys`, `within_district` (GeoParquet and shapefile, max 0.000 m² outside), `no_overlaps_within_level`, `coverage_threshold`, `expected_schools_zoned`, `display_coverage_valid`.
- **New check `zone_grades_taught` (the morning's Fix 8):** passes, with 9 differences, each with a cause (605/0303, 625/4052 ×2, 727 ×4, 676/2058, 676/3052).
- **Test A:** 1,832/1,852 inside; 20 documented exceptions, including the new 648|0213.

`schema_hash` 471c0563e1f69bed16fc55e0612fec8f8cc013fa83ba1689036743f5ffc7b8ac is unchanged, at version 1.0.0.

Warnings and causes:
- **`zone_population_vs_enrollment` (test F): 1 open.** 715/0310 Youngs Grove at 0.17x is deliberately left open pending the owner (Judgment Call 1). All seven of the morning's other unexplained flags now carry `enrollment_causes`. Paulding 710/1050 (0.402) and 0113 (0.495) carry Plan Blue causes.
- **`second_copies_agree`: pass (499).** Cobb/Henry county GIS copies:
  - 633/1067 Powers Ferry (0.672) and 0397 (0.718): caused.
  - 633/0202 and 1060: caused.
  - 675/0291 (0.946) and 0107: caused.
  - The next lowest, 633/0394 at 0.968, needs no cause.
- **`sabs_1516_comparison`: pass (1,644 compared, median 0.9979).** The zones with causes:
  - 631/0115 at 0.39: now caused.
  - 710/0194 (0.32) and 1050 (0.33): caused.
- **`pre_clip_outside_district`:** 351 flagged, all with a cause.
- **`feeder_patterns`:** pass.
  - Ware: every elementary school feeds one middle school, 100%.
  - Peach: Kay Road ES splits 0.58 Fort Valley / 0.42 Byron, as the vintage says; Byron ES and Hunt ES each feed 100%.
  - Polk: middle-to-high feeds are 1.0 (a 0.0004 sliver share).

Every partial district carries a reason, and every one of the 29 not_available districts does too.
- The new population rule marks Colquitt 635 (94.8% of population) and Douglas 648 (96.5%) partial.
- One-school levels are exempt: 752 and 765 at 97%.
- Douglas's residual is about 10 residents beyond Burnett's 5,054.

**§4b masking audit**: N/A (no `_null_*` helpers). **§15b coverage judgment**:
- `zone_grades_taught` closes the morning's grade-band gap.
- `check_coverage` in `validate.py` still tests land only. The transform's new "under 98% of 2020 population → partial" rule is not independently enforced (Fix 3).

**v1 parity**: `docs/rebuild/v1-baseline.yaml` has no entry for this topic, so N/A.

## Cross-Era Consistency

N/A: geometry topic (single year partition 2027, no eras, no dedup, no overlap years). Within the partition, `positional_rmse_m` is non-null exactly for raster, tile and fitted-vector-PDF rows (contract check `digitized_rows_carry_rmse` passes). Across those rows, though, the value measures two different things for GeoPDF-placed rasters (Fix 1):

| district | source | positional_rmse_m | what it measures |
| --- | --- | --- | --- |
| 648 Douglas | raster_image, georef geopdf | 0.57 | control-point fit |
| 659 Franklin | raster_geopdf | 43.5 | outline RMSE |
| other rasters | registered by outline | 25.5-56.9 | outline RMSE |

## Transform Logic Risks

| risk | severity | details |
| --- | --- | --- |
| `positional_rmse_m` semantics split across GeoPDF raster adapters | MEDIUM | `raster_image` (georef geopdf) returns the fit residual; `raster_geopdf` returns `accuracy.outline_rmse`. See Fix 1 |
| Unsnapped traced zones leave edge slivers | LOW | Douglas ES with `snap: false`: 340 pieces along the county line (0.49 km², largest 0.144 km², mean width 43 m) have no elementary zone. The same district's middle and high tile the outline via `fill_gaps` (Judgment Call 3) |
| Coverage population rule only in the transform | LOW | `build_coverage` adds `not outline_only and pct_pop < 0.98`; the validator does not re-check it (Fix 3) |
| ETStack grade codes | PASS | KK/KG → k; 64/64 and 28/28 kindergarten files match grade 01 |
| Strokes-mode face naming | PASS | label-in-no-face, two-labels and wide unlabelled faces all raise errors; Douglas labels are confirmed by NCES points and SABS IoU |
| Silent column drops / era routing / dedup / year extraction | N/A | geometry topic; grain collisions raise "pieces disagree on grades" |
| Filter logic | PASS | 180 exclusions with reasons; 3 withheld new schools recorded with evidence |
| §4b masks | N/A | none |

## Required Fixes

### Fix 1: `positional_rmse_m` means two different things for GeoPDF-placed raster maps, and the served text is wrong for one of them
- **Severity**: MEDIUM
- **Issue**: Douglas elementary (19 rows) and Franklin elementary (3 rows) are both raster zone maps inside a GeoPDF, placed by the PDF's own control points. Douglas reports `positional_rmse_m` = 0.57, the control-point fit residual. Franklin reports 43.5, the traced outer edge's trimmed RMS distance from TIGER, which is the measure every other traced row uses. By that shared measure Douglas is 26.5 m, not 0.57 m. The column therefore ranks Douglas as the most accurately placed traced map by a factor of about 50. The served contract says "for a GeoPDF, the fit residual of the PDF's own control points", which is false for Franklin.
- **Evidence**:
  - Gold: `648 raster_digitized 0.57` (19 rows) vs `659 raster_digitized 43.5`.
  - Douglas raw notes: `"georeference_fit_rmse_m": 0.573, "outline_rmse_m": 26.5`.
  - Franklin manifest `source_notes`: `georeference_fit_residual: 0.0`.
  - Code: `raster_geopdf.py`, `rmse = accuracy.outline_rmse(...)` → `positional_rmse_m=rmse`; `raster_image.py`, `rmse = round(fit_rmse, 2)` when `placement == "geopdf"`.
  - `test_raster_image_placed_by_geopdf_control_points` asserts the fit-residual behaviour.
- **Location**: `adapters/raster_image.py` `extract` (the `georef: geopdf` branch); `transform.py` column spec for `positional_rmse_m` (description)
- **Suggested fix**: In the `georef: geopdf` branch set `positional_rmse_m` to `outline_rmse_m` (26.5 for Douglas), as `raster_geopdf` does. Keep the fit residual in the notes and the boundary_vintage. Drop "for a GeoPDF, the fit residual of the PDF's own control points" from the description, and update the unit test's assertion. Prose only, so no version bump; this needs a zones rebuild, then the crosswalk.

### Fix 2: Served `purpose` / `usage` text no longer matches the build
- **Severity**: LOW
- **Issue**:
  - `purpose` says the zones are "Built from each district's own GIS layers, routing-vendor lookup APIs, georeferenced PDF and image maps, and published street lists". Ware elementary/middle and Peach middle (8 rows) are now built from the NCES SABS 2015-16 federal survey, and Butts elementary serves the same lines through a vendor.
  - `usage` says "every address sits in one zone per level". The documented Clayton Edmonds/Huie overlap (10.23 km², `overlap_exceptions` 631) returns two elementary schools at every address inside it.
- **Evidence**:
  - Gold: `748 … official_gis … federal` (8 rows) and `711 middle official_gis federal`.
  - `_validation_details.json` overlaps: `631/5052 × 631/5054, overlap_m2 10232763, district_share 0.0274`.
  - The registry reason says "the lookup returns both".
- **Location**: `transform.py` contract kwargs (`purpose`, `usage`, or `limitations`)
- **Suggested fix**:
  - Add to `purpose`: "and, by owner decision where no newer map exists, the NCES School Attendance Boundary Survey 2015-16 lines".
  - Change the `usage` sentence to "an address normally sits in one zone per level (a few documented overlaps return two schools)".

### Fix 3: The validator does not enforce the new population coverage rule
- **Severity**: LOW
- **Issue**: `build_coverage` now marks a zoned level partial when it covers under 98% of the district's 2020 population. `check_coverage` in `validate.py` still tests only `pct_land_area_*`, so a regression in the transform rule would publish a sub-98% level as complete with no failing check.
- **Evidence**: `validate.py` `check_coverage`: `pct = r[f"pct_land_area_{level}"] … if pct < COVERAGE_THRESHOLD and r["status"] != "partial"`, with no `pct_population_*` term. The transform diff adds `or (not outline_only and pct_pop < COVERAGE_THRESHOLD)`.
- **Location**: `validate.py` `check_coverage`
- **Suggested fix**: Also fail when `level_status_{level} == "zoned"`, `pct_population_{level} < 0.98` and the status is not partial. Update the check message to "land or population".

## NEEDS_JUDGMENT

### Judgment Call 1: Polk 715/0310 Youngs Grove test F flag is open (pending the owner)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The vendor's Youngs Grove polygon is probably too small, and its Cedartown-side neighbours correspondingly too large. The lookup would then send part of south Cedartown to the wrong elementary school.
- **Evidence available**:
  - Test F median 0.168: 252 under-18 residents in 2020 against 457 K-5 students enrolled. The ratio is the same (0.17) on fall 2019 enrollment.
  - Neighbours: Westside 1.25, Van Wert 1.255, Northside 1.297, Cherokee 1.199.
  - The zipdatamaps copy is the same data (IoU 0.98-1.00), so it is not an independent check. There are no SABS polygons for Polk: the bronze `findmyschool__sabs1516.geojson` has 0 features.
  - Polk high (feeder union of the middle zones) is unaffected: 1.027 and 0.96.
- **Why uncertain**: No public map exists. The district has been asked.
- **Location**: `sources.yaml` 715 (`enrollment_causes`, `currency_status`)
- **If confirmed, suggested fix**: Record an open cause (as the research drafted), or set `stale_known_changes` / hold the 715 elementary level until the district supplies a map.

### Judgment Call 2: The Clayton Fountain ES 631/2554 exclusion rests on "no attendance zone", which the new research contradicts
- **Severity if confirmed**: LOW
- **Suspicion**: The exclusion reason says "no attendance zone in 2026-27". The open-items research found:
  - Fountain is operating at a swing site (the former Morrow HS building) while its replacement is built.
  - It is enrolling for 2026-27.
  - The 7.0 km² elementary gap (about 5,900 residents) is its old SABS/2014 zone.
- **Evidence available**: The research's Fountain finding (CCPS advisory 2025-04-14, district map "Updated 4/2/26" listing "Fountain ES Temporary Location", RFP #26-03). The coverage reason still reads "while its replacement building is planned (Fountain is excluded; open question for the district)".
- **Why uncertain**: This is in the research's group E (keep, with a better reason), which is not yet approved. The zone itself is a district question.
- **Location**: `exclusions.yaml` 631/2554; `sources.yaml` 631 `level_notes.elementary`
- **If confirmed, suggested fix**: Reword both: the school is operating at a temporary site and the source draws no zone for it. Publish the old area as Fountain's zone only if CCPS confirms it.

### Judgment Call 3: Douglas elementary leaves unsnapped edge slivers with no zone
- **Severity if confirmed**: LOW
- **Suspicion**: Douglas elementary uses `snap: false`, and the traced outer edge lies 26.5 m RMS from TIGER. A point near the county line can therefore return no elementary school, while middle and high from the same district's PDFs tile the outline (strokes mode hands slivers out via `fill_gaps`).
- **Evidence available**: Outside Burnett, 345 uncovered pieces total 0.49 km²:
  - 340 touch the county line.
  - The largest is 0.144 km² (mean width 43 m).
  - The interior pieces are under 1 m².
  - About 10 residents in 2020, from the coverage table (96.5% vs Burnett's 3.5%).
- **Why uncertain**: Other vendor sources leave similar edge slivers (e.g. Paulding about 1.8 km² per level), and the contract calls uncovered land "a gap in the source". Here, though, the gap is a misfit between the map's county line and TIGER, not a gap in the source.
- **Location**: `adapters/raster_image.py` (the `snap: false` branch)
- **If confirmed, suggested fix**: When `snap: false`, hand the container-minus-zones slivers (excluding the declared `gaps`) to the nearest zone with `_gapfill.fill_gaps`, as strokes mode does.

## Notes

- `schema_hash` is 471c0563e1f69bed16fc55e0612fec8f8cc013fa83ba1689036743f5ffc7b8ac, version 1.0.0, both unchanged.
- Validation: 19 pass / 0 fail / 1 warning. Rows: 1,852. Coverage: 54 / 15 / 82 / 29.
- **The morning's items are all resolved:**
  - Fixes 1-6: grade bands corrected in gold.
  - Fix 7: `positional_rmse_m`, `pdf_vector_georeferenced` and `null_meaning` prose, now accurate apart from the GeoPDF clause in Fix 1.
  - Fix 8: the `zone_grades_taught` check.
  - Judgment Call 1: Cobb/Henry second copies now have causes, after the ETStack switch.
  - Judgment Call 2: the Clayton 0115 `sabs_causes` entry.
  - Judgment Call 3: all test F causes except 715/0310.
  - Judgment Call 4: the `district_outline` description now covers a district in separate parts.
  - Judgment Call 5: partial reasons for 625, 631 and 776 now state causes.
- **Not verifiable offline:**
  - Clayton 0115's "(test C, 18/18)": no evidence file.
  - Peach's FY27 bus-stop counts: the PDFs are not in bronze.
  - Youth Villages' "46 students": NCES membership is not in the dimension.
- The Douglas middle/high vintage ranges ("0.80-1.28x", "0.75-1.22x") come from the research's own calculation. The build's test F gives 0.79-1.27 and 0.84-1.30. The conclusion (no large change since 2019) holds either way.
- **Orphaned bronze.** The superseded `633/etstack_copy/` and `675/etstack_copy/` folders (fetched before the KK/KG fix, so they have no kindergarten files) are still listed in `fetch_log.yaml` and the bronze doc, but no source reads them. Delete or annotate them when convenient.
- **Owner decisions.** Ware, Peach middle and Butts publish SABS 2015-16 lines as `current_presumed`, with evidence in `boundary_vintage`. The Hall/Gainesville annexation gap (research group E) is unchanged and still pending.
- **N/A (geometry topic):**
  - Risk 1 (Asian/PI conflation) and Risk 6 (demographic mutual exclusivity).
  - Risk 5 (eras and dedup).
  - Risk 4 (derived aggregate rows).
  - Risk 3 (sentinel year attribution).
  - Risk 2 (per-column bronze coverage).
  - Percentage scale.
- Risk 7 (semantically wrong mapping) is ruled out for the 255 changed-district aliases.
- Every fix lands in an adapter, `transform.py` prose or `validate.py`, never in gold. Re-run the zones transform (about 8 minutes), then `school_attendance_zone_tracts`.
- Nothing was edited. Scratch scripts are under `data/_scratch/review-claude/`.

## Fixes applied (2026-09-28, after this review)

Applied through the adapter, the transform prose and the validator, then rebuilt the zones and crosswalk. Result: 19 pass / 0 fail / 1 warning (Youngs Grove, pending the owner); crosswalk 20/20.

| item | change | verification in regenerated gold | status |
| --- | --- | --- | --- |
| Fix 1 | `raster_image` `georef: geopdf` now reports `positional_rmse_m` = the traced edge's trimmed RMS from TIGER (as `raster_geopdf`), keeping the fit residual in `georeference_fit_rmse_m`; the "for a GeoPDF, the fit residual" clause is dropped from the column description; the unit test asserts the new behaviour | 648 raster rows 26.5, 659 43.5, the same measure; the contract no longer contains the clause | VERIFIED |
| Fix 2 | `description` names the owner-approved NCES SABS 2015-16 lines; `usage` says an address normally sits in one zone per level (a few documented overlaps return two schools) | both phrases present in the emitted contract | VERIFIED |
| Fix 3 | `check_coverage` also fails a `zoned` level under 98% of its 2020 population whose district is not partial | `coverage_threshold` passes with the new message; 635 and 648 are partial | VERIFIED |
| Judgment Call 3 | with `snap: false`, `raster_image` hands the strips between the traced edge and TIGER (and pixel seams) to the nearest zone via `_gapfill.fill_gaps`, keeping declared gaps; a left-over piece wider than `sliver_m` (default 150 m) raises; unit tests cover both | Douglas elementary's only uncovered area is the 7.718 km² former Burnett gap (1 piece) | VERIFIED |
| Judgment Calls 1-2 | not applied: research group E (Youngs Grove, Clayton Fountain), pending the owner | | DEFERRED |

The orphaned `633/etstack_copy/` and `675/etstack_copy/` bronze folders are kept: R2 holds them, and removing only the local copy would make a later hydrate re-add unlisted files.

## Group E applied (2026-09-28, owner decision)

- **Judgment Call 1 (Youngs Grove 715/0310).** An open `enrollment_cause` records that the vendor zone probably omits part of south Cedartown: 252 children against 457 enrolled, and its neighbours are over-sized. The zone is published as the vendor draws it, pending the district's map. Test F now has no uncaused flag.
- **Judgment Call 2 (Clayton Fountain 631/2554).** The exclusion and the elementary level note now say Fountain is operating at a temporary site (the former Morrow HS building) while its replacement is built, and the district's 2026-27 data draws no zone for it. Its former zone stays uncovered until the district confirms which school serves it.
- **Hall/Gainesville gap.** A new registry field, `gap_reason`, is carried as the coverage reason even for a complete district, so a lookup in the gap returns it. Hall's text covers the land Gainesville has annexed since about 2022 (Upson County SD v. City of Thomaston; Annexation Ordinances 2025-08 and 2026-18) and the Buford and county-line slivers. The TIGER line is kept.
- **Validation after the rebuild:** zones 20 pass / 0 fail / 0 warnings; crosswalk 20/20.

---

## Evening re-review (2026-09-28): Effingham rebuild and Liberty text

**Scope:** commit `6a994cf7` (Effingham 651 rebuilt from the district's 2022/2018-19 maps plus
its adopted 2026-27 deck; Liberty 689 registry text). Other districts unchanged.

**Status:** NEEDS FIXES (1 MEDIUM, 5 LOW; none touches another district).

**Reproduction.** Every 651 adapter re-run from bronze and clipped as the transform does
matches gold for all 13 rows (symmetric difference 0.0 m²; method, accuracy, RMSE, currency,
URL and dates equal). The 651 bronze (32 files) matches `fetch_log.yaml`. The crosswalk
manifest pins the current zones sha and validation time.

**2022 elementary GeoPDFs (EPSG:2239 override).** `/GCS` is an ESRI class id; `/GPTS` read as
Georgia East US-feet northing/easting place each map in its area, with an aspect ratio equal
to the viewport's; the 2018 PDFs from the same office carry that WKT. Independently, 35% of
the 2022 internal lines lie within 25 m of the county layer's unchanged lines at a median of
1.0 m; the outer edge is a median 27 m from TIGER. The 0.0 fit residual proves nothing (four
corners always fit exactly).

**Deck moves (2022 base → gold, 2020 residents, area-weighted).** Nearly every transfer is
drawn as current-only on the losing school's own slide; residents moved agree with the deck's
student counts (0.08–0.13 students per resident) except EES→RES (Judgment Call 1). Test A 13/13;
test F 0.79–1.53; the county-GIS and SABS causes are genuine (gold's agreement with the county
layer equals its agreement with SABS 2015-16 for 0107, 0186, 4050).

### Required fixes

1. **(MEDIUM) Ebenezer Area 5 ("to RES") north of the Rincon slide's frame stays in Ebenezer.**
   Slide 18 draws all of Area 5 as current-only, but the gain-only default applies it only
   where the Rincon slide (45) shows it; the gold EES/RES line there is slide 45's frame edge
   (a 5.6 km straight segment 621–895 m off any 2022 line; 9.41 km², about 14 residents). Fix:
   add a `RINCON` image from slide 18 (`zone_fills: [current]`, placed like the Ebenezer entry,
   `current_zone: EBENEZER`, `within: [-81.215, 32.312, -81.125, 32.360]`).
2. **(LOW) `_absorb_slivers` drops a detached sliver with no neighbour** (157,295 m² lost from
   the union, 4 Rincon floodplain parts, 0 residents), counting it as moved. Keep it instead.
3. **(LOW) Untouched zones carry the deck's provenance.** Ebenezer MS (0203) keeps the 2018
   line, method and RMSE but reports the deck URL, `current_stated` and the deck's date. Take
   the base's URL, retrieval date, currency, vintage and publisher.
4. **(LOW) Stale test-A exception `651|4050|elementary`** (Rincon ES is now inside its rebuilt
   zone). Delete it.
5. **(LOW) `raster_geopdf` `pdfs` stamps the last PDF's diagnostics on every zone** (ECHS shows
   SEHS's residual 0.643; its own is 1.073), would overwrite a palette name repeated across PDFs,
   and dates every zone by the first PDF. Keep per-zone diagnostics and dates; refuse repeats.
6. **(LOW) Liberty note** puts the street lists in the 2026-02-10 minutes; they are on the
   2026-01-27 presentation slides. Reword.

### Judgment calls

1. EES→RES carries about 2,052 residents for the deck's 48 students (0.023 per resident against
   0.08–0.13 elsewhere); two slides draw the same 9.2 km². No data fix; ask the district.
2. Where two slides disagree the gaining slide wins regardless of placement quality: about 190
   residents (0.3%) sit in areas the losing school's own slide still draws as its own (largest:
   MARLOW→SEES 0.81 km², EES→SES 1.16 km²); 1.08 km² of Creekside's traced zone went to EES.
3. The middle level ignores the deck's current SEMS line (1.90 km², about 37 residents, kept in
   ECMS); consider `zone_fills: [sems, gain]`.
4. The 4050 second-copy cause omits the 36.8 km² unpopulated floodplain the 2022 maps left
   unassigned and the deck gives Rincon.
5. The geopdf docstring overclaims a CRS self-check (four corners fit exactly under any CRS; no
   code compares drawn roads with TIGER), and in projected mode the residual is in US feet but
   labelled metres.
6. For current-zone placements `positional_rmse_m` is the fit's own residual against the base
   it was fitted to, not an independent measure (road-placed slides check at medians of
   9.5–24.7 m).

Liberty's text checks out against the 2024-05-14 and 2026-02-10 minutes and the Coastal Courier
coverage; it holds no personal data.

## 2026-09-29 targeted re-review (fixes to Effingham)

**Scope:** commit `b7507962` (adapters `slide_zones.py`, `_digitize/raster.py`, `raster_geopdf.py`, `geopdf.py`, transform display copy, `download.py`, `check_bronze_freshness.py`, the 651 `sources.yaml` block, `school_exceptions.yaml`, tests) and district 651. The Liberty (689) text was also checked. No other district is in scope.

**Status:** NEEDS FIXES. There is 1 MEDIUM fix, which is a regression introduced by this commit, and 1 LOW fix, which was already present before it.

**Summary.** Every fix from last night's reviews landed and checks out: Codex Fix 1, Claude Fixes 1–6, and Judgment Calls 3, 4 and 5. Gold rebuilds exactly from bronze. The new rules for markers, guesses, disputes, the base coverage and enclaves hold up on the cases they target. However, the new `max_blob` limit in `vote_classes` now leaves slide 18's drawn boundary line unclassified. As a result, two Springfield corridors (0.66 km², about 40 residents) cut through Ebenezer ES's 2026-27 zone, and Ebenezer ES (0296) is now in two main parts (124.8 km² plus a detached 43.4 km² Clyo part). Last night's build had it as one part (179.8 km²).

### Preconditions and reproduction

- **Freshness.** The manifest was generated at 04:33:11Z and the validation ran at 04:33:11Z, after `transform.py`, the adapters and `sources.yaml` were last changed (04:20Z at the latest). Validation passed: 20 pass, 0 fail, 0 warnings. There are no `read_loss` events.
- **Reproduction.** `build_zone_rows({'651': …})` run in memory, writing nothing. All 13 rows match gold: the symmetric difference is 0.000 m² for every row, and every attribute is equal (method, accuracy class, RMSE, vintage, currency, URL, publisher, retrieval date).
- **Bronze.** The 33 files in 651 match `fetch_log.yaml`, including `slide18_rincon.img` (same sha as `slide18_ebenezer.img`: same URL). `check_bronze_freshness.py` reports PASS on 2,583 files. The bronze doc lists all 12 `.img` files.
- **Tests.** `test_school_zones_slide_zones.py` and `test_school_zones_geopdf_strokes.py` pass, 47 of 47.

### Last night's items

| item | evidence now | status |
| --- | --- | --- |
| Codex Fix 1, point (-81.298734800, 32.344226053) | In no elementary zone: the withheld Creekside gap, 266 m from Ebenezer. On slide 18 the point is inside marker 2; Creekside's visible fill on slide 52 overrules Ebenezer's guess | RESOLVED |
| Codex Fix 1, point (-81.339140179, 32.343207780) | Springfield (0103), 226 m inside. Slide 26 shows `both`; on slide 32 the 1B callout guess was overruled (Guyton overruled 0.517 km²) | RESOLVED |
| Fix 1: Area 5 | The RINCON@18 trace (15.216 km², 93 residents) is 99.99% inside gold Rincon. No straight Ebenezer/Rincon segment over 500 m remains (last night: a 5.6 km frame edge). Crosswinds Dr (-81.2314, 32.3103) and Williams St (-81.2255, 32.3014) were Ebenezer in the 2022 base and are now Rincon; slide 45 shows them `new`, slide 18 `current` | RESOLVED |
| Fix 2: slivers | Four Rincon floodplain islets (0.157 km², 0 residents) are kept | RESOLVED |
| Fix 3: untouched provenance | Ebenezer MS (0203) keeps the base's URL, `current_presumed`, 2018-19 vintage and 43.7 m; geometry equals the base exactly | RESOLVED |
| Fix 4: 4050 exception | Removed; test A passes | RESOLVED |
| Fix 5: `raster_geopdf` | Per-zone diagnostics (ECHS 0.327 m, SEHS 0.196 m); a name repeated across PDFs is refused, and a test covers it | RESOLVED |
| Fix 6: Liberty | The street lists are the 2026-01-27 work-session slides; the 2026-02-10 and 2024-05-14 minutes record the two adoptions. Accurate; no personal data | RESOLVED |
| Judgment Calls 3, 4, 5 | SEMS uses `zone_fills: [sems, gain]` with `gain_from`; the floodplain is named in the cause; `fit` returns metres and its docstring says corner points always fit | APPLIED |

### Rules checked (assembly reports from the in-memory rerun)

- **Base coverage.** Raw 2022 overlaps run 12–7,491 m² per pair, mean widths under 0.5 m. None after assembly; the only overlap left in gold is 2.1 m² (0190/0196).
- **Guesses kept** (residents in them): Ebenezer 1.89 km² (512; marker 2, slide 26 draws it current-only, so it agrees); Marlow/Meldrim 3.11 km² (403; marker 2 inside the current-only Meldrim fill); SEMS 0.75 km² (232; the two label boxes, split follows the line); Rincon Area 5 5.58 km² (5); Guyton 1.46 km² (22; the Lorenzo strip, Fix 2); Creekside 0.47 km² (52).
- **Conflicts.** Largest 0.029 km² (Blandford/Creekside), below the 0.05 km² gate.
- **Enclaves.** Six pieces moved: Ebenezer→Rincon 0.289 km², and Springfield→Ebenezer 1.053, 0.442, 0.346, 0.198 and 0.041 km². In every case the losing school's own map claims 0.00 of the piece, and the piece lies inside the gaining school's drawn zone.
- **Visible fills vs gold** (80 m core): nothing missing for Blandford, Rincon, Creekside, Ebenezer, Guyton or Meldrim. Larger misses: SEES slide 43 0.80 km² (56 residents, now Marlow; disputed, last night's Judgment Call 2); Marlow slide 40 0.18 km² (13, now Sand Hill); SEMS 0.24 km² (14, Judgment Call 4); Springfield slide 26 gaps are river-tint specks its `min_share_of_zone` removes.
- **Residents per student** (area-weighted, block-centroid counts in brackets): Blandford→Creekside 1,053 [1,100] / 303 = 0.29; Rincon→Blandford 1,170 [1,209] / 140 = 0.12; Springfield→Ebenezer 1,193 [1,496] / 136 = 0.11; Ebenezer→Springfield 286 [187] / 23 = 0.08; Ebenezer→Rincon 2,072 [2,097] / 48 = **0.023**; Ebenezer→Creekside 1,532 [952] / 119 = 0.08; Guyton→Creekside 1,463 [2,125] / 147 = 0.10; Sand Hill→Creekside 1,316 [989] / 142 = 0.11; Sand Hill→Marlow 731 [960] / 61 = 0.08; Rincon→Creekside 758 [562] / 67 = 0.09. Moves with no deck count: Springfield→Creekside 8.94 km² (631), Blandford→SEES 3.66 km² (288), Springfield→Guyton 1.40 km² (20), Marlow→Blandford 0.45 km² (48), Rincon→Ebenezer 0.17 km² (18). Against last night: Springfield→Ebenezer 1,209 → 1,496, Springfield→Guyton 98 → 0; every other move within 25 residents.

### Provenance (all 13 rows correct)

Deck elementary rows: deck URL, `current_stated`, `raster_digitized`, `derived_from_official_map`, 2026-09-28; RMSE the largest of the slides that touched the zone (0103 = 34.0; 0105 = 19.5; 0107, 0296, 4050 = 39.2; 0186 = 16.2; 0190 = 34.0; 0196 = 18.7). 0290 and 0297: the deck's middle vintage, `current_stated`, 43.7. 0203: the base's provenance. 0197 and 0390: their own 2018 PDF URLs, `current_presumed`, 32.8.

### Required Fixes

#### Fix 1: Slide 18's drawn line leaves Springfield corridors inside Ebenezer's 2026-27 zone (regression)
- **Severity**: MEDIUM
- **Issue**: Two Springfield strips, 58–70 m wide, run along the current Ebenezer line that slide 18 draws inside Ebenezer's new zone (one between Area 1 and the purple `both` area, one between Area 2 and the purple area near Springfield town). They cut Ebenezer ES into a 124.79 km² part and a detached 43.36 km² part. Both maps take these strips from Springfield.
- **Evidence**: corridors 0.554 km² (9 residents) within -81.2782…-81.2088, 32.4212…32.4384, and 0.109 km² (31 residents) within -81.2996…-81.2911, 32.3539…32.3635. At (-81.2543, 32.4270–32.4276) and (-81.2941, 32.3592–32.3595) base and gold are Springfield; slide 18 shows `-/-` between `both` and `new`; slide 26 shows `current`/ground. Cause: the connected line blob on slide 18 is 32,641 px, just over `max_blob = 31,933`, so it is treated as basemap; the strip stays attached to Springfield's main body, so `_absorb_enclaves` does not move it. Last night's build had Ebenezer as one part of 179.76 km².
- **Location**: `_digitize/raster.py` `vote_classes` (the `max_blob` gate); `adapters/slide_zones.py` `trace_zone`, `_absorb_enclaves`.
- **Suggested fix**: make a drawn line between two fills of the same zone count as inside that zone: close the zone mask by the line width, or exempt thin blobs from `max_blob` (a blob that disappears after eroding 3–4 px is a line). Test: two `zone_fills` separated by a line blob larger than `max_blob` give one polygon. Rebuild; check 0296 is one main part and the corridors are Ebenezer.

#### Fix 2: Slide 32 has no `new` fill, so half of the Lorenzo strip stays with Springfield (present before this commit)
- **Severity**: LOW
- **Issue**: Guyton's new-only strip is [213,214,234], not in slide 32's fills, so it is split at its midline: the half nearer Guyton becomes a Guyton guess, the rest stays Springfield. Springfield's own slide draws the whole strip current-only.
- **Evidence**: transect (-81.39667…-81.39333, 32.4092…32.4108): base Springfield throughout; slide 26 `current` at every sample; slide 32 hidden `-`, nearest `both ×3, ground ×2`; gold Guyton ×3, Springfield ×2. Left with Springfield although its own map shows it leaving: 1.037 km² at (-81.3944, 32.4113), 10 residents; 0.061 km² at (-81.3588, 32.3666), 1 resident. The `pdf_2022` cause calls this strip a deck-versus-2022 drawing difference; at the transect the 2022 base and slide 26's current line agree, so it is an adopted 2026-27 move.
- **Location**: `sources.yaml` 651 `deck_2026_27` slide 32 entry (and `make_yaml2.py`); the `pdf_2022` cause.
- **Suggested fix**: add `new: [213, 214, 234]` to slide 32's `fills` and `zone_fills`; reword the cause.

### NEEDS_JUDGMENT

1. **Ebenezer→Rincon residents per student (carried over), LOW.** 2,072 residents for 48 students (0.023); most at the built-up west end (Crosswinds Dr, Williams St, both named in the deck); east of -81.215 adds only 93. Both maps agree on the lines; ask the district.
2. **Blandford→Creekside 0.28–0.29 students per resident, LOW.** Unchanged; both maps fully applied (Blandford's current-only fill left in its gold zone 0.000 km²; Creekside's visible fill elsewhere 0.52 km², 22 residents). Likely growth since 2020 around the new school. Optional `level_notes` note.
3. **`guessed` also counts some visible fill, LOW.** `traced(nearest) − trace_zone(hidden)` also catches visible fill that hidden mode drops through `min_share_of_zone` or the opening (Ebenezer's blue Area 2 north of marker 2), or a marker whose ring touches two fills of the same zone (Meldrim). No gold effect here; `guessed_km2` overstates. Suggested: define the guess per pixel (`hidden == -1` and `nearest` in `zone_fills`), and count a blob as seen when its ring touches only zone fills.
4. **Part of SEMS's current fill on slide 65 kept in Ebenezer MS, LOW.** 0.243 km² (14 residents) around (-81.2757, 32.2396) at the slide's east edge; `gain_from: [ECMS]` keeps it with Ebenezer MS. Owner decision.
5. **Elementary gaps outside Creekside, LOW.** 9.40 km², 47 residents (largest 2.09 km², 23, at (-81.157, 32.234); 1.03 km², 12, at (-81.387, 32.104)); edges of the 2022 maps, unchanged since last night. The coverage reason names only Creekside; add a clause.

### Notes

- Carried unchanged: last night's Judgment Call 2 (Marlow/SEES and Marlow/Sand Hill disputes, now 56 and 13 residents) and Judgment Call 6 (current-zone RMSE documented as a consistency measure).
- The "untouched" check ignores sliver and enclave moves; no effect now (Ebenezer MS equals its base).
- Tests not covering the new behaviour: the marker mask in `_current_edge`; untouched provenance at `extract` level; `raster_geopdf` per-zone diagnostics/URLs/dates and its 5 m fit gate (statewide; every source passes); the feet-to-metres change in `geopdf.fit`; the `display_geometries` fallback; an enclave still attached to its owner.
- Present before this commit (block snapping of the 2018 maps): an SEMS island in Ebenezer MS (0.0755 km², 89 residents, (-81.2594, 32.2331)) and an SEHS island in ECHS (0.0605 km², 50 residents, (-81.3048, 32.2829)); both joined to their own school in the raw traces. Judged how block snapping works, not a defect.
- Two detached crumbs remain in gold: SEES 12.1 m² and Guyton 9.0 m², no residents.
- Nothing was edited.

### Fix verification (commit 63cdf063)

**Overall: NEEDS FIXES (one LOW item).** Four of five items verified; one 0.042 km² piece of the second corridor is still Springfield.

- **Freshness and reproduction.** Manifest and `_validation.json` (05:27:27Z) are newer than every changed file; zones 20/0/0, crosswalk 20/0/0. The 651 adapters re-run in memory reproduce all 13 gold rows exactly. 87 tests pass in the three touched test files.
- **Only intended changes since b7507962:** Springfield→Guyton 1.304 km² (18 residents, the Lorenzo strip); Springfield→Ebenezer 0.652 km² (21, the corridors); Sand Hill→Guyton 0.253 km²; Sand Hill→Marlow 0.036 km² (1); Blandford→Rincon 0.011 km² (0). Middle and high unchanged. Sand Hill's `positional_rmse_m` 18.7 → 19.5 (slide 40 now takes area from it).

| item | verdict | evidence |
| --- | --- | --- |
| Fix 1 (drawn lines) | VERIFIED, one residual piece | 0296 is one main part (169.034 km²) plus the 0.167 km² piece its own map claims. Corridor 1 (0.554 km²) is 98.8% Ebenezer. Corridor 2 (0.109 km²) is 61% Ebenezer: 0.042 km² (~41 m wide, -81.2996…-81.2943 / 32.3594…32.3635) is still Springfield, where the line is ~10 px wide and survives `binary_opening(iterations=4)`. Slide 26 shows it `current`. About 28 residents by area share |
| Fix 2 (Lorenzo strip) | VERIFIED | All 7 transect samples inside the strip are Guyton (slide 26 `current`, slide 32 `new`); the 1B-callout point stays Springfield; cause reworded; Sand Hill→Guyton 0.253 km² correct (slide 32 `new`, slide 36 `current`) |
| Judgment Call 3 (per-pixel guesses) | VERIFIED | Slide 18's visible Area-2 fill is now traced, not guessed; Guyton's kept guess 1.463 → 0.095 km². A drawn line inside a zone now counts as a guess (Ebenezer 8.5 km²), so it never disputes |
| Judgment Call 5 (gap note) | VERIFIED | Coverage reason carries the clause; gap outside Creekside 9.15 km², 46 residents |
| `display_geometries` fallback | VERIFIED | 6.64 MB; 1 of 1,852 rows at full precision (district 625); `display_coverage_valid` passes |

**Fix 1 (LOW): remaining Springfield piece in the second corridor.** Transect (-81.2976…-81.2971, 32.3606–32.3615): base and gold Springfield, slide 18 `-/-` in both modes, slide 26 `current`. Suggested: `LINE_PX = 6` (lines up to ~12 px; markers are over 100 px), rebuild, check the corridor is fully Ebenezer.

**Note:** the Blandford/Creekside gain overlap is now 0.0426 km², close to the 0.05 km² conflict gate.
