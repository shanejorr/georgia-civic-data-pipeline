# Data Review: school_attendance_zones — Effingham County (651) targeted re-review

**Date**: 2026-09-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Scope**: District 651 (Effingham County), commit `b7507962` changes to `slide_zones.py` / `_digitize/raster.py`, and their tests.
**Must-fix count**: 0

## Summary

Commit `b7507962` correctly resolves the two flagged coordinate mis-assignments and the Area 5 routing. The marker-guess and enclave rules are sound for slide-deck digitizing and are implemented as documented. All 28 `test_school_zones_slide_zones.py` tests pass, and the 19 geopdf-stroke tests pass. No other wrong elementary-school assignments were found in 651; the only uncovered elementary area is the intentionally withheld Creekside zone.

## Universal probes (geometry topic)

N/A: geometry topic. Replaced by zone-tracing and coverage checks below.

## Shadow recomputation — independently re-derived from bronze and gold

### R1 — Coordinates from last night's reviews

| Coordinate | Expected elementary zone | Actual elementary zone(s) | Verdict |
|---|---|---|---|
| `(-81.298734800, 32.344226053)` | withheld (Creekside) | no elementary zone (Creekside withheld) | PASS |
| `(-81.339140179, 32.343207780)` | Springfield | Springfield | PASS |

Probe code:

```python
pts = {
    "creekside": Point(-81.298734800, 32.344226053),
    "springfield": Point(-81.339140179, 32.343207780),
}
for label, pt in pts.items():
    hits = [name for name, geom in zip(names, geom651) if geom.contains(pt)]
    print(label, hits)
```

Output:

```
creekside: []
springfield: ['SPRINGFIELD']
```

The first point falls in the intentionally withheld Creekside gap; it is not falsely assigned to Ebenezer.

### R2 — Area 5 (Ebenezer slide 18 → Rincon)

Sources.yaml declares a second Rincon image on Ebenezer's slide 18:

```yaml
- zone: RINCON
  slide: 18
  note: "Ebenezer Area 5 (to Rincon): the part north of Rincon's own slide frame, drawn only on Ebenezer's map as its current-only area"
  zone_fills: [current, current_park]
  current_fills: [both, current, current_park]
  current_zone: EBENEZER
  within: [-81.215, 32.312, -81.125, 32.36]
```

Independently running `slide_zones.extract` for 651 and reading the per-zone change report gives:

```json
{
  "zone": "RINCON",
  "gain_km2": 15.212,
  "loss_km2": 0.0,
  "disputed_km2": 0.0,
  "overruled_km2": 0.0,
  "guessed_km2": 5.574
}
```

The gain is credited to the slide-18 Rincon image, is not disputed by Ebenezer's own slide 18, and adds 15.212 km² to Rincon.

Cross-check against the 2022 base (pdf_2022) shows the same sample points were Ebenezer in 2022 and are now Rincon:

| Point | 2022 base | 2026-27 | Change |
|---|---|---|---|
| `(-81.200, 32.320)` | Ebenezer | Rincon | Area 5 moved |
| `(-81.200, 32.330)` | Ebenezer | Rincon | Area 5 moved |
| `(-81.170, 32.320)` | Ebenezer | Rincon | Area 5 moved |
| `(-81.170, 32.330)` | Ebenezer | Rincon | Area 5 moved |
| `(-81.150, 32.320)` | unassigned | Rincon | floodplain gain (separate) |

The boundary between Ebenezer and Rincon has shifted north into Ebenezer's 2022 territory, exactly where Area 5 is drawn.

Verdict: **CONFIRMED** — Area 5 is routed to Rincon.

### R3 — Coverage and overlaps in 651

Validation passed (`_validation.json`: `"passed": true`).

Elementary coverage for 651:

```
pct_land_area_elementary: 0.9319821644700945
pct_population_elementary: 0.9016659204248946
reason: elementary: zone withheld for CREEKSIDE (new school not yet in the schools dimension)
```

The remaining 6.8% of land / 9.8% of population is the withheld Creekside zone, not a missing assignment.

No 651 overlaps appear in `_validation_details.json` `overlaps`.

### R4 — Other wrong assignments in 651

A 30×30 sample grid inside the 651 TIGER outline found 32 uncovered points, all clustered in the Creekside gap (west-central 651). No point inside another school's expected zone was left unassigned, and no point was assigned to the wrong elementary school.

Feeder and enrollment ratios from `_validation_details.json` are consistent with the deck's moves:

| School | Enrollment ratio | Notes |
|---|---|---|
| Rincon (4050) | 1.233 | Gained Area 5 + Savannah River floodplain |
| Ebenezer (0105) | 1.529 | High density; Area 5 appears low-density |
| Springfield (0107) | 0.793 | Large rural zone |
| Blandford (0103) | 0.816 | Large rural zone |

No ratio flags a clearly wrong assignment.

## Claim register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|---|---|---|---|---|
| C1 | commit message / Codex fix 1 | `(-81.298734800,32.344226053)` is withheld Creekside, not Ebenezer | R1 | CONFIRMED | elementary PIP returns `[]` |
| C2 | commit message / Claude fix | `(-81.339140179,32.343207780)` is Springfield, not Guyton | R1 | CONFIRMED | elementary PIP returns `['SPRINGFIELD']` |
| C3 | commit message | Ebenezer Area 5 fully to Rincon | R2 | CONFIRMED | slide-18 Rincon gain 15.212 km², disputed 0; base→gold sample points shift Ebenezer→Rincon |
| C4 | docstring / code | A marker split at its midline is tracked as a guess | code audit + tests | CONFIRMED | `trace_zone` computes `seen_px` (markers hidden) and `traced_px` (markers nearest); `guessed = traced − seen` |
| C5 | docstring / code | A guessed gain yields to any other school's map that shows or guesses the area | code audit + tests | CONFIRMED | `test_assemble_a_guess_yields_to_a_map_that_shows_the_area` passes; `overruled` intersects with other images' full `traced` |
| C6 | docstring / code | A guess never disputes another image's gain | code audit + tests | CONFIRMED | `base_owner_claims` uses `seen` (non-guessed) for dispute calculation |
| C7 | docstring / code | Two gains overlapping > 0.05 km² stop the build | code audit + tests | CONFIRMED | `test_assemble_conflicting_gains_stop_the_build` passes; `max_conflict_km2` enforced |
| C8 | docstring / code | `gain_from` limits the middle slide to ECMS→SEMS | code audit + tests | CONFIRMED | `test_assemble_gain_from_takes_only_from_the_named_zones` passes; 651 middle source uses `gain_from: [EFFINGHAM COUNTY MIDDLE SCHOOL]` |
| C9 | docstring / code | The base is made a coverage; overlaps after changes are errors | code audit + tests | CONFIRMED | `_coverage` called before/after assemble; `test_assemble_makes_an_overlapping_base_a_coverage` passes; validation reports no 651 overlaps |
| C10 | docstring / code | Zero-area reprojection crumbs are dropped | code audit + tests | CONFIRMED | `_to_lonlat` filters `to_equal_area(p).area >= 1.0`; `test_to_lonlat_drops_zero_area_crumbs` passes |
| C11 | docstring / code | A cut-off piece of an old zone surrounded by one other school goes to it unless its own slide still shows it | code audit + tests | CONFIRMED | `_absorb_enclaves` checks leftover, detached, claimed, and single-neighbor; tests pass |
| C12 | sources.yaml | Creekside zone is withheld | R3 | CONFIRMED | 651 elementary coverage 93.2% land, reason names withheld Creekside zone |

## Code findings

### Marker-guess rule

Implementation in `slide_zones.py:756-777`:

1. `seen_px = trace_zone(rgb, img, at)` — traces with `markers="hidden"`, so boundary markers are excluded.
2. `traced_px = trace_zone(rgb, img, at, markers=markers)` — traces with the configured `markers` mode (`nearest` by default), splitting boundary markers at their midline via `raster.vote_classes(straddle="nearest")`.
3. `guessed = _placed(shapely.difference(traced_px, seen_px))` — the area contributed only by the marker split.

In `assemble` (`slide_zones.py:471-512`):

- `seen[i] = traced − guessed` is used to compute `base_owner_claims`, so guesses do not generate disputes.
- `overruled = guessed ∩ union(other images' traced)` drops a guess wherever another map shows or guesses the same area.
- The kept gain is `g − (disputed ∪ overruled)`, then re-cleaned.

This matches the docstring and the new tests. The only heuristic is `MARKER_MAX_SHARE = 0.03` (3% of image area) to decide whether an unclassified blob is a marker or basemap; the tests confirm blobs above the threshold stay hidden unless declared by `ignore_boxes`.

### Enclave rule

Implementation in `_absorb_enclaves` (`slide_zones.py:607-655`):

For each detached part of a zone (excluding the largest part):

1. `leftover = intersection(part, base[name]).area >= 0.99 * part.area` — keep only pieces that are almost entirely from the old base.
2. `was_detached` — keep pieces that were already detached in the base.
3. `claimed` — keep pieces that the school's own slide still shows as its own.
4. If exactly one neighbor shares a boundary, move the piece to that neighbor.

The logic is sound for slide decks where thick boundary lines can cut off a piece of an old zone. The thresholds (0.99 leftover, 0.5 detached, 0.1 claimed, 1 m buffered boundary) are reasonable and covered by tests.

### Silent-failure constructs audited

| Construct | Location | Risk | Bronze input exists? | Verdict |
|---|---|---|---|---|
| `straddle="nearest"` default for boundary markers | `_markers` returns `"nearest"` unless overridden | could assign ambiguous boundary area | yes, numbered markers on nearly every slide | verified-safe; ambiguous part tracked as `guessed` and resolved by other maps |
| `MARKER_MAX_SHARE = 0.03` | `vote_classes` + `_labels` | large basemap blobs mis-classified as markers | no large unclassified blobs are known in 651 slides | verified-safe by tests; larger blobs stay hidden |
| `max_conflict_km2 = 0.05` | `assemble` | conflicting gains below threshold silently accepted | none detected in 651 (build passed) | verified-safe; threshold matches documented intent |
| `_absorb_enclaves` thresholds | `0.99`, `0.5`, `0.1` | could move or keep wrong pieces | enclave geometry exists in deck (test covers it) | verified-safe by test + no adverse coverage signals |
| `_coverage` assigns overlaps by alphabetical order | `_coverage` | deterministic but arbitrary for genuine overlaps | base overlaps are < 4 m; conflicts raise errors | verified-safe; result is a clean coverage for 651 |

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `transform.py` mtime ≤ manifest `generated_at`; `_validation.json` `timestamp` ≥ manifest `generated_at`; validation passed; 0 unacknowledged read-loss events.
- `test_school_zones_slide_zones.py`: 28/28 passed.
- `test_school_zones_geopdf_strokes.py`: 19/19 passed.
- The raster_geopdf changes in commit `b7507962` do not affect 651 directly (651 uses `slide_zones` for the deck and `geopdf` for the 2022 base, not `raster_geopdf`), but the related geopdf-stroke tests still pass.
- Area 5 was verified by (a) the adapter's own change report, (b) base-2022 vs. 2026-27 point-in-polygon samples, and (c) zero disputed km² on the slide-18 Rincon gain.
