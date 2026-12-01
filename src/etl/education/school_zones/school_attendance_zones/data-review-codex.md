# Data Review: school_attendance_zones

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: No confirmed must-fix assignment error remains in the targeted Effingham review; all 13 district polygons reproduce exactly from current bronze and code. Both reported coordinates and Area 5 are corrected. The marker arbitration works as specified; the six actual enclave moves are supported by the source maps, subject to the limits below. All 47 targeted tests pass.

## Summary

- Review date: 2026-09-29; first report 04:47:14 UTC (audit began 04:42 UTC); completed 04:53 UTC; updated as checks completed.
- Review mode: Contract-and-manifest-first, independent targeted re-review of commit `b7507962`.
- Scope: Effingham County, district `651`; changed adapters, raster helpers, registry parameters, transform and tests. Other districts retain the user's stated 2026-09-28 PASS and were not re-audited.
- Artifact freshness: FRESH — all 33 district bronze files match the structure report's SHA-256 inventory, including all 12 `.img` files. Manifest generated `2026-09-29T04:33:11.375336+00:00`; validation `2026-09-29T04:33:11.499831+00:00`, passed, 20 checks and no failures/warnings.
- Read-only audit: only this report is written. Reconstruction and experimental checks run in memory, with Python bytecode and pytest cache writing disabled; existing tests use their own temporary fixtures.

## Files Reviewed

- Transform: `src/etl/education/school_zones/school_attendance_zones/transform.py`.
- Adapters: `adapters/slide_zones.py`, `adapters/geopdf.py`, `adapters/raster_geopdf.py` under that topic directory; `src/etl/education/school_zones/_digitize/raster.py`.
- Registry: the topic's `sources.yaml`, `school_exceptions.yaml`, aliases resolved through `_registry.py`.
- Contract: `contracts/education/school_attendance_zones.odcs.yaml`.
- Bronze: `data/bronze/education/school_zones/school_attendance_zones/651/`: 8 elementary 2022 GeoPDFs, 5 secondary 2018 GeoPDFs, 12 slide images, 2 road ZIPs and 6 comparison GIS JSON/GeoJSON files.
- Gold: `data/gold/education/school_attendance_zones/year=2027/zones.parquet`; 13 district rows (8 elementary, 3 middle, 2 high).
- Manifest and validator: `_transform_manifest.json`, `_validation.json`, `_validation_details.json` under the topic gold directory; geometry validator `validate.py`.
- Tests: `tests/test_school_zones_slide_zones.py`, `tests/test_school_zones_geopdf_strokes.py` (47 passed).
- Supporting guidance: the Codex skill and report contract, ETL/domain instructions, geometry topic documentation and workflow/cleaning skills. No prior reviewer report informed these findings.

## Contract Verification

- Schema/parquet column match: PASS — fresh geometry validator confirms exact contract columns.
- Column roles and grain: PASS — geometry grain is year, district, school, level and grade_low; source name and geometry provenance are permitted attributes for this geometry topic.
- Metric units and derived quality checks: N/A: geometry topic; `area_sq_mi` is an area attribute, not a count/rate fact.
- Categorical enums: PASS — six manifest maps have zero unmapped values.
- Detail levels and layout metadata: PASS — year 2027 GeoParquet geometry layout.
- Foreign-key descriptors: PASS — composite school keys resolve; Creekside is explicitly withheld because the dimension has no school key.
- Schema hash/version consistency: PASS — unchanged geometry schema, version 1.0.0, schema hash `471c0563e1f69bed16fc55e0612fec8f8cc013fa83ba1689036743f5ffc7b8ac`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp follows manifest; 20 passing checks.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — geometry equivalents pass, including all 12 authored SQL checks.
- Validator warnings explained: PASS — none at check level; district detailed comparison differences cite the 2022/2026-27 changes and withheld Creekside.
- Cross-column/geometry invariants: PASS — valid polygons, district clipping, grade spans, uniqueness, coverage and overlap checks are present.

## Manifest Verification

- Files processed coverage: geometry-specific accounting — `files_processed` is empty by established geometry implementation; district input inventory is reconciled directly against sources and checksums, and runtime provenance is in `notes.clip_report`.
- Categorical and recode coverage: PASS — all 14 Effingham source-name dispositions inspected: 13 natural school-key mappings and the explicit Creekside hold; zero unmapped values.
- Row-count reconciliation: PASS — global gold/manifest 1,852 rows; district 13 published rows. Elementary adapter reconstructs 9 zones, with Creekside intentionally withheld.
- Metric stats sanity: PASS — positive areas; no count/rate metrics.

## Row and Join Accounting

- Bronze file/year disposition: PASS — 2022 elementary base plus adopted deck, 2018 secondary sources plus one middle transfer, older GIS for comparisons. Secondary reconstruction confirms a 7.337 km² ECMS→SEMS transfer, 934 block-point residents, no middle gain conflicts and no middle enclave moves; Ebenezer Middle is unchanged.
- Filter accounting: PASS — Creekside has no invented school code and remains a lookup gap; unrecognized source names fail the build.
- Join accounting: PASS — source names resolve to natural composite school keys; no district row multiplication.
- Deduplication accounting: PASS — one row per district/school/level/grade grain.
- Aggregation accounting: PASS — reconstructed all 13 served Effingham polygons (8 elementary, 3 middle, 2 high) through the actual clipping and small-piece code; symmetric difference from current gold is exactly 0 m² for every polygon.

## Reconciliation Checks

- Artifact and contract freshness: PASS — checksum inventory and exact reconstruction of all 13 polygons support the current artifacts.
- Year/row/column coverage: PASS within district scope.
- Demographics, percentage scale, fact-only column order, demographic collision handling and shared subject utilities: N/A: geometry topic.
- FK keys and API semantics: PASS — no fabricated Creekside key; provenance carried in geometry rows.
- Assignment reconciliation: PASS for the inspected transfers, marker arbitration and six actual enclave moves; population and generalization limits are recorded below.

## Spot Checks

### Check 1: Former false Ebenezer gain

- Bronze: `651/deck_2026_27__slide18_ebenezer.img` marker versus `651/deck_2026_27__slide52_creekside.img`.
- Transform path: tracked guesses, cross-image overruling in `slide_zones.assemble`, then `_resolve_schools` withholding Creekside.
- Gold: `(-81.298734800, 32.344226053)` has no elementary match; the middle/high matches are unaffected.
- Result: MATCH — corrected. In-memory elementary reconstruction assigns this exact point to CREEKSIDE before the explicit dimension-key hold removes it.

### Check 2: Former false Guyton gain

- Bronze: `651/deck_2026_27__slide32_guyton.img` callout versus Springfield slide 26.
- Transform path: guessed-gain overruling and visible-only disputes.
- Gold: `(-81.339140179, 32.343207780)` resolves to Springfield (`651|0103`) at elementary level.
- Result: MATCH — corrected.

### Check 3: Ebenezer Area 5

- Bronze: Ebenezer slide 18 shows the current-only southeastern strip; the deck text identifies Crosswinds, Plantation, Governors Ridge and Williams Street as moving to Rincon (48 students).
- Transform path: a second slide-18 image specification selects `current`/`current_park`, clips to its declared box and assigns RINCON.
- Gold: `(-81.170000, 32.320000)` and `(-81.179332212, 32.322924994)` resolve to Rincon (`651|4050`).
- Result: MATCH — the formerly missing northern part is now supplied by slide 18, while slide 45 supplies the southern Rincon geometry.

### Check 4: Untouched middle-zone provenance

- Bronze: Ebenezer Middle's 2018 GeoPDF.
- Transform path: `gain_from` restricts slide 65 to ECMS; untouched rows preserve base provenance.
- Gold/runtime report: Ebenezer Middle has no touched images and its published comparison is identical to the 2018 base. High-school per-file residuals are distinct (0.327063 and 0.195969 metres), rather than copied from the final PDF.
- Result: MATCH.

## Rule Assessment

### Marker guesses

**Acceptable for this district as documented interpolation; correctly arbitrated, not direct evidence of a hidden boundary.** `slide_zones.py:471-512` subtracts the guessed area before building the base owner's visible claim, then removes a guessed gain wherever any other school's trace (including its guesses) claims it. The two prior false gains now resolve correctly. Independent tests exercise visible-versus-guessed and guessed-versus-guessed arbitration. The 3% threshold applies to connected unclassified blobs; explicit marker masks are inscribed ellipses. A nearest split is a nearest-class boundary, not necessarily a straight diameter through a round marker.

The rule does not prove a lone surviving guess correct. Representative retained guessed areas (before subsequent cleanup) are 1.832 km² for Ebenezer slide 18, 1.463 km² for Guyton, 5.574 km² for the Area 5 Rincon trace and 3.113 km² for the Meldrim trace. Those areas are expressly inferred. The diagram registration residual of roughly 12–40 m does not bound the uncertainty of the hidden line. The documentation now distinguishes these facts.

The conflict gate is active at 0.05 km²; this reconstruction has four smaller gain conflicts (0.0002, 0.0003, 0.0290 and 0.0104 km²). Sequential gains resolve them, so this is a tolerance, not a claim that competing traces never overlap. Final gold's largest elementary pairwise overlap measured in EPSG:5070 is only 2.102 m² after reprojection; middle is 0.00162 m² and high is zero.

### Enclaves and slivers

**Supported for the six moves actually made here; not a universally valid school-assignment rule.** I intercepted `assemble()` in memory immediately before and after cleanup, retained the before geometries and projected sample locations back onto the source pixels. This is separate from accepting the unit tests' synthetic shapes.

| Base owner → receiver | Area km² | 2020 residents at block representative points | Representative longitude, latitude |
| --- | ---: | ---: | --- |
| Springfield → Ebenezer | 1.053 | 0 | -81.202326027, 32.467587587 |
| Springfield → Ebenezer | 0.442 | 113 | -81.271404164, 32.344959650 |
| Springfield → Ebenezer | 0.346 | 0 | -81.203382073, 32.441683337 |
| Springfield → Ebenezer | 0.198 | 0 | -81.203664810, 32.454069922 |
| Springfield → Ebenezer | 0.041 | 0 | -81.193358698, 32.454073469 |
| Ebenezer → Rincon | 0.289 | 0 | -81.147226348, 32.344404558 |

The river-side Springfield pieces sit inside the new blue Ebenezer outline, around the old river/boundary strokes. The populated 0.442 km² piece maps to Ebenezer pixel approximately `(264, 804)` and Springfield `(1163, 1564)`: both are thick old boundary strokes, not a visible retained Springfield fill. It belongs with the surrounding Ebenezer transfer. The 0.289 km² piece sits beside the Area 5 stroke in the Rincon transfer. No inspected enclave contradicts the former owner's visible retained zone.

The implementation preserves the largest component, requires at least 99% base ownership, excludes parts mostly belonging to previously detached base components, and protects a piece with more than 10% visible own-school claim. It then requires exactly one touching neighboring school, ignoring district edges and gaps. Thus the prose “unless its own slide still shows it” is implemented with a **10% area tolerance**, and “surrounded” means **one touching school**, not a complete perimeter enclosure test. These are material limits on reuse, but no wrong current assignment was demonstrated from them.

The sliver pass reports 89 component operations. My before/after ledger groups these into 15 source/receiver transfers totaling about 0.404 km² (including small edge effects), rather than treating the operation count as 89 residents or 89 output rows. One Springfield→Ebenezer transfer of 0.133 km² contains block points totaling 25 residents; it follows the northern boundary-stroke area. The only final sliver overlap exceeding 1,000 m² with a losing school's reconstructed visible mask was 5,786 m², Ebenezer→Springfield, with zero block-point population. Its sample maps to thick boundary pixels on both slides, within drawing/placement ambiguity; it does not establish a wrong assignment. The formerly dropped isolated component is now explicitly retained when it has no neighbor, and its regression test passes.

## Transfer Population Cross-check

These are **2020 all-age residents assigned by Census block internal points**, not student counts, address-level counts, or area-weighted estimates. The deck's counts concern a later enrollment population, include school-choice distinctions, and do not provide a complete numeric identity for every map adjustment. I used them to identify transfers needing attention, not to force the geometry to match a target count.

| Transfer | Area km² | 2020 block-point residents | Deck student context |
| --- | ---: | ---: | --- |
| Blandford → Creekside | 8.198 | 1,100 | 178 + 125 listed |
| Ebenezer → Creekside | 32.025 | 952 | 119 |
| Guyton → Creekside | 12.911 | 2,125 | 147 |
| Rincon → Creekside | 1.857 | 562 | 67 |
| Springfield → Creekside | 8.936 | 641 | Named on detailed slides; no separate comparable count |
| Sand Hill → Creekside | 13.256 | 989 | 142 |
| Ebenezer → Springfield | 9.353 | 187 | 23 |
| Springfield → Ebenezer | 47.215 | 1,496 | 48 + 88 |
| Ebenezer → Rincon | 20.029 | 2,097 | 48; follow-up below |
| Rincon → Blandford | 7.388 | 1,209 | 99/101 + 39 (deck itself varies) |
| Sand Hill → Marlow | 8.227 | 960 | 61 |
| Effingham County Middle → South Effingham Middle | 7.337 | 934 | 117 |
| Blandford → South Effingham | 3.661 | 469 | Geographic/land-use boundary adjustment, no movement count |

Smaller movements over 0.05 km² were checked too: Guyton→Springfield 0.109 km² / 0 residents; Marlow→Blandford 0.449 / 0; Marlow→Creekside 0.051 / 0; Rincon→Ebenezer 0.167 / 40 (YMCA area explicitly described in the deck, “no change” is enrollment context); Springfield→Guyton 1.407 / 0 (the documented Lorenzo base-versus-deck difference); Sand Hill→Guyton 0.095 / 0. The six substantial Creekside transfers sum to 6,369 block-point residents, versus the deck's 880 proposed students (about 7.2 residents per student); this is a useful order-of-magnitude check, not an enrollment reconciliation. None of the smaller movements alone proves an unintended residential transfer. Multiple slides use one image twice deliberately: Ebenezer for its own zone and Area 5, Sand Hill for its own zone and Meldrim.

Deck source inspected in memory: [district's published redistricting deck](https://docs.google.com/presentation/d/e/2PACX-1vQ8qRNwG5yww50tLLSvln4ltR95ucdU4pT4AMhBKY9hM1oR_uONU3WEfEfTlzEnLhrhI3dPEwgQV5wd/pub). The actual cached map images, not fetched replacement imagery, drove the geometry audit.

## Other Fix Verification

- **Area 5:** direct bronze/gold traces pass, including the northern piece omitted by Rincon's frame.
- **Isolated sliver retention:** no-neighbor branch keeps the polygon; regression passes.
- **Untouched provenance:** Ebenezer Middle remains `current_presumed`, source URL/vintage from its 2018 GeoPDF, with the base 43.7 m residual. Changed middle polygons retain the greater base residual rather than understating it as the slide's 11.9 m residual.
- **Rincon exception:** `651|4050|elementary` is removed, and the actual dimension point `(-81.204056, 32.296736)` lies in the current Rincon polygon.
- **Raster GeoPDF diagnostics/duplicates:** each zone receives its file's diagnostic dictionary, URL and retrieval date; duplicate palette names across PDFs fail before overwrite. The duplicate-name regression passes. High-school manifest fit residuals are distinct, 0.327063 and 0.195969 m. The GeoPDF affine residual now converts projected CRS units to metres.
- **Liberty wording:** verified only the requested wording diff: the registry now attributes map/street-list content to work-session slides, and adoption to the minutes. No Liberty geometry re-audit.
- **Display fallback:** changed code falls back to original group geometries if simplification itself is invalid. Fresh validation reports display coverage valid. Full-resolution lookup polygons were audited; the derived display file was not treated as an independent boundary source.
- **`.img` freshness:** extension added to the checksum gate; all 12 district image checksums verified.

## Needs Follow-up

- **Ebenezer→Rincon population discrepancy:** 2,097 2020 block-point residents versus 48 listed students is larger than the other comparable movements. Large contributing blocks include `131030303073017` (338 residents), `131030303071009` (212), and `131030303073001` (171). Direct map traces support Rincon, so this does not meet the bronze/logic/gold evidence threshold for a required fix. Reconcile with the district's count definition or a higher-resolution adopted map before claiming a population-to-student reconciliation.
- **Keep enclave inference scoped:** the one-neighbor and 10% own-claim tolerances are weaker than a literal enclosure/protection guarantee. The actual six moves are source-supported here; that does not validate applying the rule to other districts or genuine detached attendance areas. Existing tests do not cover every such case.

## Notes

- The live published deck was read in memory after Tavily and browser extraction failed; its embedded accessibility text supplies student-transfer context. Student counts are not equivalent to 2020 all-age block population.
- No transform, bronze, gold, tests or registry files were edited. No statewide re-review is implied.
