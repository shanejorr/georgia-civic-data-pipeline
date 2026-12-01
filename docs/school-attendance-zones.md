# School attendance zones

How the platform builds, validates and serves Georgia's school attendance zones —
the polygons that assign a home address to its zoned elementary, middle and high
school. The source research behind every district lives in
[`school-zones/`](../school-zones/README.md); this document covers the built data.

## What exists

| Piece | Where | Notes |
| --- | --- | --- |
| Zone geometry topic | `data/gold/education/school_attendance_zones/year=2027/` | `kind: geometry` in `topic-status.yaml`; contract `contracts/education/school_attendance_zones.odcs.yaml`. Four files: the zones, their display copy, the per-district coverage table, and the per-school status table (whether each school has a zone, and if not, why) |
| Zone x tract crosswalk | `data/gold/education/school_attendance_zone_tracts/year=2027/schools.parquet` | a normal fact topic; contract `contracts/education/school_attendance_zone_tracts.odcs.yaml`; see [the crosswalk](#zone-x-tract-crosswalk-school_attendance_zone_tracts) |
| Zone x block group crosswalk | `data/gold/education/school_attendance_zone_block_groups/year=2027/schools.parquet` | a normal fact topic, the block-group sibling of the tract crosswalk with population and household weights; contract `contracts/education/school_attendance_zone_block_groups.odcs.yaml`; see [the block-group crosswalk](#zone-x-block-group-crosswalk-school_attendance_zone_block_groups) |
| Zone household income | `data/gold/education/school_zone_income/year=2027/schools.parquet` | a normal fact topic, all households: published ACS district (or county) figures for zones that are a whole district (county), else built from ACS block-group income through the block-group crosswalk; contract `contracts/education/school_zone_income.odcs.yaml`; see [zone household income](#zone-household-income-school_zone_income) |
| Zone population | `data/gold/education/school_zone_population/year=2027/schools.parquet` | a normal fact topic: population all ages and 5-17 (`age_bracket`), density per square mile of land and land area; published ACS district (or county) figures for whole-district (county) zones, else ACS block-group population through the block-group crosswalk; contract `contracts/education/school_zone_population.odcs.yaml`; see [zone population](#zone-population-school_zone_population) |
| Reference geometry layers | `data/gold/education/_geometries/` | TIGER school districts, 2020 tracts, 2020 blocks with population; hashed with the dimension baselines |
| ETL | `src/etl/education/school_zones/school_attendance_zones/` | adapters, registry YAML, transform, validator |
| Reference bronze | `data/bronze/census/reference/{school_districts,tract_boundaries,blocks,block_groups}/` | `retired: true` tombstones (never topics); `block_groups` feeds the global `block_groups` dimension |
| Zones bronze | `data/bronze/education/school_zones/school_attendance_zones/<district_code>/` | raw sources exactly as fetched |

## Data model

### `zones.parquet` (the contract's table)

One row per zoned school, level and grade band. GeoParquet 1.1: an ISO WKB
`geometry` column (MultiPolygon, longitude/latitude, declared `OGC:CRS84`,
counterclockwise exterior rings) plus the `geo` file metadata.

- **Grain:** `(year, district_code, school_code, zone_level, grade_low)`.
- **`year`:** the school year the zones are in effect for, as its ending calendar
  year (2027 = 2026-27), like every education fact table. The lines may be older:
  that is `boundary_vintage`.
- **`zone_level` / `grade_low` / `grade_high`:** a school gets one row per level
  it serves, cut to that level's grades. Default bands: elementary `k`-`05`, middle
  `06`-`08`, high `09`-`12` (so a K-8 school has an elementary `k-05` row and a
  middle `06-08` row). Pre-K is not zoned by default (Georgia Pre-K seats are
  assigned by lottery), so a pre-K-only center gets no zone. A source that draws
  a different band (Savannah's grade-specific sets, a 6th-grade center) wins.
- **`method`:** `official_gis`, `vendor_api`, `geopdf_vector`,
  `pdf_vector_georeferenced`, `raster_digitized`, `tile_digitized`,
  `street_list_reconstructed`, `district_outline`, `nces_sabs_copy` (lines copied
  from the NCES SABS 2015-16 survey, read from the NCES layer or re-served
  unchanged by a vendor), `feeder_union` (a level no source draws: the union of
  another level's zones by a feeder pattern; accuracy class and error are the base
  zones').
- **`accuracy_class`:** `authoritative_vector`, `derived_from_official_map`,
  `approximate_reconstruction`, `district_outline`. Traced maps carry
  `positional_rmse_m`, a registration residual: the trimmed RMS distance of the
  traced outer edge from the TIGER district line (of its roads from TIGER roads, for
  a map registered by its road network). A GeoPDF raster placed by its own control
  points reports the same edge distance, and its fit residual (in metres, whatever
  the PDF's CRS units) is kept in the notes. A GeoPDF read as vector fills reports
  its control-point fit residual; one drawn as lines reports the distance of its
  drawn county line from TIGER.
  It says how well the map was placed, not how accurate each zone line is.
- **`currency_status`:** `current_stated` (the source says in writing that it is
  current: it names the school year, as a map or layer titled for 2026-27, or the
  district states that its live lookup or listing is current, as Savannah's
  announcement that its 2026-27 changes are in its locator or Catoosa's page
  posting its listing "for the current school year"); `current_presumed` (no such
  statement and no later adopted change found; edit dates, vendor refresh stamps
  and a live lookup alone do not make a source stated); `stale_known_changes` (a
  later adopted change could not be applied; the lookup warns).
- **`currency_note`:** for a `stale_known_changes` zone, one short sentence on what
  changed and when (the source's `currency_note` in `sources.yaml`, required there
  for any stale source and at most 254 bytes, so it survives the shapefile export
  whole); null otherwise. The lookup's `currency_warning` quotes it with the zone's
  level.
- No names beyond `source_school_name` (the provenance spelling): the school's
  name, level, NCES id and coordinates come from the schools dimension.

Companion files in the same partition, `_`-prefixed so generic Parquet readers skip
them (the approval hash still covers them):

- `_zones_display.parquet` — the same rows simplified for plotting (7 m, as a
  coverage per district, level and grade band, so neighbouring zones keep shared
  edges). Lookups never use it.
- `_coverage.parquet` — one row per standard district (all 180): tier, `status`
  (`complete`, `partial`, `one_school_per_grade`, `not_available`), per-level
  status (`zoned`, `one_school_per_grade`, `partial` — a grade of the level, over 2%
  of its land or, for a multi-school level, of its 2020 population left unassigned,
  or a zone withheld — `not_available`, `served_by_other_district`), the share of the district's **land** (2020 land blocks) and **population**
  (2020 blocks by interior point) its zones cover per level (worst grade of the
  level), methods, the reason for anything short of complete, the best lead for
  Tier D/E, `extension_note` (what a lookup says in a Department of Defense area the
  district serves at some grades: Fort Benning's on-post high-school choice), and
  `served_elsewhere` (a level the district does not operate, with the
  receiving district and school — e.g. Clay County's high school students attend
  Randolph Clay High School). Carries each district's outline, simplified. A zoned
  district's `reason` (which a lookup in a gap returns) also carries its registry
  `gap_reason` (the cause of a known gap, such as Mercer University's campus in
  Bibb's layers) and measured notes: per level, the 2020 residents no zone covers
  inside the district and those in slivers along its line where the source's outer
  boundary stops short of the Census Bureau's district outline (at the level's worst grade), and, when 100 or more or when they hold a one-school level under 98%,
  the residents of blocks the 2020 Block Assignment File gives the district but its
  TIGER outline no longer holds (an annexation since 2020, such as Emory's). The reason and best lead are served verbatim, so the registry's
  `blocker`, `best_lead`, `gap_reason`, `level_notes`, `extension_note` and
  `levels_not_offered` text is plain public language in full sentences; research
  notes go in `notes`, which is never published (checked by
  `tests/test_school_zones_coverage_text.py`).
- `_school_status.parquet` — one row per school of the 180 standard districts,
  saying whether the school has a zone here and, if not, why. A plain Parquet table
  (no geometry), sorted by its grain `year`, `district_code`, `school_code`. Without
  it an API user cannot tell a school with a published zone from one with no zone by
  design from one whose zone is not collected. Columns:

  | Column | Content |
  |---|---|
  | `year` | 2027, like the other files |
  | `district_code`, `school_code` | keys to the schools dimension (no names in the file; the route joins them) |
  | `zone_status` | `zoned` (at least one row in `zones.parquet`), `no_zone` (the school is excluded: `_inventory.is_excluded`), `not_yet_collected` (everything else: it should have a zone and none is published) |
  | `zone_levels` | the levels its zone rows carry, comma-separated in level order (`elementary, middle`), like coverage's `levels_covered`; null unless `zoned` |
  | `no_zone_category` | null unless `no_zone`: `charter`, `virtual`, `alternative`, `special_education`, `vocational`, `pre_k_only`, `no_grades`, `magnet_or_choice`, `residential_or_treatment`, `closed_or_consolidated`, `other` (`_registry.NO_ZONE_CATEGORIES`) |
  | `reason` | plain public sentences; null when `zoned` |

  The rows are exactly `_inventory.district_schools(district)` over the standard
  districts: their active schools in the SY 2025-26 NCES snapshot plus the schools a
  district declares under `schools_since_snapshot`. **A school with no row** is not a
  school without a zone: it belongs to a non-standard district (a state charter
  school, a state school, a RESA), was not active in the snapshot, or is a
  `held_new_schools` entry (absent from the schools dimension, so there is no key to
  give it; none today). `reason` comes from one of three places and is served as
  written: a rule exclusion's fixed sentence (`_registry.RULE_REASON`; the yaml's
  `reason: 'rule-based: charter'` is never served), a judgment exclusion's own
  `reason` from `exclusions.yaml`, or, for `not_yet_collected`, the district's
  coverage `reason`. An exclusion's `evidence` is never written to gold or served.
  `zoned` says only that a zone is published, not that it covers every grade the
  school teaches (see Known limitations).

### Reference layers (`data/gold/education/_geometries/`)

Built by `uv run python -m src.etl.education.school_zones.build_geometry_layers`:

- `school_district_boundaries.parquet` — TIGER/Line 2025 (latest published)
  unified districts keyed to `district_code` through `district_census_id`
  (`boundary_type = unified`), plus `secondary_extension` rows where a district
  serves some grades (`grade_low`-`grade_high`) over a Department of Defense
  district. Two come from TIGER's secondary-only file: on Fort Benning the
  Department of Defense runs the K-8 schools and **Muscogee and Chattahoochee serve
  grades 09-12**. The third is added by the build (`DODEA_SERVICE`): Fort
  Stewart's schools teach K-6 and its **grades 07-12 attend Liberty County's
  schools**, but TIGER files Fort Stewart as a unified PK-12 district, so the part of
  it in Liberty County is Liberty's extension for grades 07-12. A zone may cover an
  extension only at the grades it serves (a Liberty middle school's zone there is
  a 07-08 row; its grade-6 row stops at Liberty's outline). Department of Defense
  districts (Fort Stewart, Fort Benning K-8) are `dodea` rows with no
  `district_code`. A block counts for an extension by the 2020 Block Assignment
  File: the secondary-only district's own id (`13053`, `13215`) for Fort Benning,
  the DoDEA district's blocks in Liberty County for Fort Stewart.
- `census_tract_boundaries.parquet` — the 2,796 2020 tracts (the tracts dimension).
- `census_blocks_2020.parquet` — 232,717 blocks with P.L. 94-171 `P1_001N`,
  `P3_001N` (18+), under-18, housing units, interior point, and the district each
  block was tabulated in (the 2020 Block Assignment File). Build input only.

TIGER coordinates are NAD83, relabeled as `OGC:CRS84` without a datum shift (about
a metre in Georgia). Areas are measured in EPSG:5070.

## How zones are built

`sources.yaml` holds one entry per standard district: tier, source **terms**
(`redistribution: allowed | unstated | restricted`), zone sources (adapter +
verbatim URLs + request parameters), the expected zoned schools per level, levels
served by another district, the published feeder list, second copies for
comparison, and a blocker plus best lead for districts without zones. It also
carries the corrections the build needs without touching the schools dimension:
`grade_corrections` (a school whose NCES grade span is wrong — Dalton's Hammond
Creek MS serves 6-7, not 6-8), `schools_since_snapshot` (opened after the SY
2025-26 snapshot but keyed in the dimension, or in it without an NCES EDGE point yet), and `held_new_schools` (not in the
dimension at all: the zone is withheld until it is). The
transform rebuilds every polygon from bronze plus these tracked files; gold is
never edited by hand.

Per district: adapter `extract` → school matching (`aliases.yaml`, keyed by
district, reviewed; an unmatched name blocks the build, a school missing from the
dimension goes to Shane with a proposed addition) → grades (the source's, else the
school's span cut to the level) → clip to the district outline (plus any extension
at the grades it serves, a row's grades cut where an extension starts; where a
source edge runs within centimetres of the TIGER line and the overlay leaves a thin
residual sliver, the zone is snapped to the district line within 0.5 m and clipped
again) → merge pieces per grain (coordinates kept as clipped, so a zone never
strays past its district line).
**Assignment gaps are not filled**: a point inside a district but outside every
zone of a level is a lookup answer (`coverage_status: gap`), and the coverage row
says how many 2020 residents such gaps hold. One exception is explicit: a zone
source marked `only_uncovered: true` keeps only the part of its level that the
district's other sources leave uncovered (Clayton's Fountain ES: its 2014 lines
from NCES SABS 2015-16, used only where the district's 2026-27 Infofinder lookup,
which lacks Fountain's polygon while the school is at a swing site, draws no other
school). What the digitizing adapters do fill
is reconstruction noise, not assignment gaps: blocks no traced colour touches
(roads, labels, water) go to the nearest zone within `max_gap_m` (500 m unless a
source sets it), strips between a traced edge and the TIGER line go to the nearest
zone, and a street list's unaddressed blocks go to the nearest credited block.

Rules: attendance zones only (never walk, hazard, bus, choice, magnet,
board-election or speed-zone polygons); a level with exactly one zoned school uses
the district outline (`method: district_outline` — all Tier N districts, and the
single-school middle and high levels of 24 Tier D/E districts, whose other levels
have no source and carry `level_notes`; `grades` cuts a school to the grades it
alone teaches, such as Charlton's Bethune MS at 07-08);
`exclusions.yaml` lists every active school that gets no zone — rule-based entries
(`rule:` charter, NCES school types 2-4, virtual, pre-K only) written by
`seed_registry.py` and re-checked by the transform, plus reviewed judgment calls
(alternative programs NCES files as regular schools, choice academies, schools
closed since the dimension's snapshot) with evidence. The file is also what the
school status table publishes, so each entry has a public face. A rule entry's
category and sentence follow its rule (`_registry.RULE_CATEGORY`, `RULE_REASON`:
`nces_alternative` → `alternative`, `nces_special_education` →
`special_education`, `nces_vocational` → `vocational`, the rest by name; with
several rules the first decides), and it must not carry a `category`. A judgment
entry (no `rule:`) must carry a hand-entered `category:` from the closed enum
`_registry.NO_ZONE_CATEGORIES` and a `reason:` that is one plain sentence for the
public (capital first letter, full stop), because it is served as written;
`load_exclusions` rejects anything else. Research notes (what a source shows, NCES
quirks, dates of news reports, "confirm with the district") go in `evidence:`,
which is never published. Schools inside residential or treatment programs are
worded neutrally: who the school serves and that it has no attendance zone, nothing
more. `seed_registry.py` writes rule entries only and carries every other key
through unchanged (`tests/test_school_zones_build.py`); it adds a rule entry only
for a school with no entry at all, so a judgment entry may stand in for a rule
entry whose NCES flag is wrong for the school.

### Adapters

| Adapter | Source kind |
| --- | --- |
| `district_outline` | Single-school level: the TIGER district outline |
| `busplanner` | BusPlanner Web School Info page: one postback per school returns its boundary (never the CAPTCHA-protected Eligibility form); contact fields are dropped before bronze |
| `arcgis_rest` | ArcGIS REST feature/map layers: paged by object id, `outSR=4326`, only the name fields and any `extra_fields` requested (Bibb's `TermName` and `Notes`) (editor fields with staff names never enter bronze); single-level or composite layers dissolved per level. With `fill_gaps: nearest` (a parcel layer dissolved by its school attribute — Marietta), the streets and water between parcels go to the nearest zone: see design decision 6. Download also saves the layer's object-id list (`__ids.json`); extract refuses pages that do not hold every listed id exactly once (older bronze: the pages must be exactly the logged requests), and counts features skipped for a null geometry or a null school name (manifest note `arcgis_skipped_features`). A GeoJSON polygon part nested inside another part is a hole (even-odd), as in the Esri-JSON path |
| `feeder_union` | Middle/high zones built as unions of another source's elementary zones by the district's published feeder key, a split zone cut along a TIGER/Line road fetched from TIGERweb (Gordon: Belwood ES splits at I-75). `key_url` fetches the document stating the key into bronze when it is not the base source (Jackson's 2026-27 zone-map legend). `areas` moves part of a union to another zone, as a second copy's zone cut to a box (`within`, or `outside` another zone): Gordon's road listing puts Red Bud ES's Newtown area on the Ashworth MS / Gordon Central HS sheet |
| `geopdf` | GeoPDF maps with vector zones, georeferenced by an affine fit of the PDF's own `/VP` `/Measure` control points in its projected CRS (the fit residual is recorded; checked against the map's own county line). Read with pdfplumber, not PyMuPDF. Two modes: `fills`, where zones are filled paths picked by colour inside a named viewport (Emanuel); and `strokes`, where zones are drawn only as boundary lines of one colour (Douglas middle and high). In `strokes` mode the lines are noded with the TIGER outline, free ends are bridged within `max_gap_m`, and each face is named by the one label point inside it. Unlabelled slivers narrower than `sliver_m` go to the nearest zone; a face with no label or two labels is an error. A district that posts one GeoPDF per school (Effingham's 2022 elementary maps) takes `pdfs`, a list of per-PDF entries; an ArcMap export that writes projected coordinates into `/GPTS` and an ESRI class id in place of the CRS is read with `crs` (e.g. `EPSG:2239`) and `gpts: projected`. ArcMap 9.x writes the viewport `/BBox` truncated to whole points; when every value is whole and exactly one rectangular clip path in the page lies within a point of each edge, that drawn frame replaces the box (Rockdale's maps had sat up to about 40 m east) |
| `agol_webmap` | Feature collections embedded in a public ArcGIS Online web map item (Web Mercator, reprojected) |
| `infofinder` | Transfinder Infofinder i redistrict sets (encoded polylines at 1e6). Each `Polygons[]` entry of a school is one drawing, its rings combined even-odd; separate entries are unioned when they only touch, and materially overlapping entries (versions kept side by side, as in Muscogee's sets) stop the build unless the set lists `entries` (school code -> the drawings to use). `skip_codes` drops closed or magnet schools' drawings; `evidence_sets` are fetched, never built. Office phone fields (and Infofinder's bulletin HTML, which repeats the number) are removed before bronze is written |
| `kml` | A district's Google My Maps export or .kml file, folders mapped to levels |
| `etstack` | Edulog/Karros ETStack Web Query: the school codes from a lookup at each school's own point, then each school's attendance boundary per grade for its regular program `DFLT` (magnet or career programs return other boundaries; the web query key is read from the app's public config at run time and never stored; walk and hazard polygons are never used) |
| `findmyschool` | Geo Data Intelligence Find My School: one district-wide search returns every school's polygon; the page's client-side AES envelope (passphrase sent with the message) is applied as the page does and responses are saved decrypted. Polygons identical to the NCES SABS 2015-16 copy block the build unless evidence shows the line is unchanged. Office phone fields (and Infofinder's bulletin HTML, which repeats the number) are removed before bronze is written |
| `raster_geopdf` | GeoPDFs whose zone fills are an embedded raster (Franklin): the image strips reassembled, pixels classified by legend colour, polygonized in the PDF's own georeferencing, snapped to 2020 blocks. `pdfs` reads one map per school (Effingham's 2018-19 middle and high maps): each traced on its own, then all snapped together so they tile |
| `vector_pdf` | Vector PDFs with no georeferencing (Peach's VersaTrans plot): filled or stroked zones registered by their outline to the TIGER district, snapped to 2020 blocks |
| `raster_image` | Zone maps published as images or scanned pages (Harris, Walton): classified by legend colour, registered by outline, snapped to 2020 blocks. Maps drawn as lines only use outline mode: areas between the lines are filled from seeds (Douglas elementary). A line map over a black road base whose roads weigh as much as its county line (Murray's 2026 map) uses `georef: boundary`: it is placed by its drawn district line (`boundary_colour`), and every pixel outside the TIGER district then walls the regions, so only the zone lines divide it. For a GeoPDF page, `georef: geopdf` places pixels by the PDF's own control points instead of the outline, and `snap: false` keeps the lines as drawn (Douglas, whose lines follow parcels through 2020 blocks); the strips left between the traced edge and the TIGER line then go to the nearest zone, as in `geopdf` strokes mode. `positional_rmse_m` is the traced edge's distance from TIGER here too, and the control-point fit is kept in the notes. `gaps` names traced areas left out, such as a closed school's former zone that no map reassigns. In palette mode, `line_px` / `line_window` give a line narrower than about 2·line_px+1 pixels drawn across another zone's solid fill to that zone, and `fill_boxes` read a label hiding a zone's fill as that zone (McDuffie's two-grey exhibit: dark road lines and a school label); `outline_fill` reads a map that draws one zone as an outline, its interior that zone (Coweta's 2021 Northgate 'Option 2' map) |
| `slide_zones` | An adopted rezoning published only as a slide deck of per-school map screenshots (Effingham's 2026-27 deck). Each school's new zone is traced from the translucent fills (pixels vote in a window, so roads, labels and hatching under a fill do not break it; a numbered marker inside one fill takes that fill). A marker on a boundary hides the line: by default each side takes the part of it nearer to it (`markers: nearest`; `hidden` leaves it out), and the pixels that split adds are kept apart as a guess. A marker the image draws beside a line, not on it, names the fill it lies in as a fifth `ignore_boxes` element and takes that fill (Effingham's Ebenezer marker 5). A deck's zoomed per-area slide is added as one more image of the receiving school where an overview's marker hides the line. A drawn line (unclassified, under about 12 px wide) is split the same way whatever the size of the network it belongs to, so a line drawn between two fills of one zone is inside it. Each screenshot is placed by road-junction control points (one scale, or a scale per axis for a stretched screenshot) and refined either against Census roads (`refine: roads`) or, for a faint basemap, by fitting the school's current zone as the slide draws it to the same school in the base layer (`refine: current_zone`, leaving out the edge beside markers and the frame); `_digitize/roads`, below. The new zones are then applied to the district's older layer (a `base_copy` among its second copies) as gains: an area a school's new zone takes from another (or only from the zones in `gain_from`), clipped to the district. A move needs both maps where both show it: a gain is dropped where the losing school's own map still shows the area as its new zone (`disputed_km2` in the notes), a guessed gain is dropped where any other school's map shows or guesses the area (`overruled_km2`), and two schools' gains overlapping by more than 0.05 km² stop the build. Differences narrower than about 80 m are the two drawings disagreeing along an unchanged line and keep the base line; detached slivers left over go to the neighbour sharing the longest edge (a detached part with no neighbour is kept), and a larger piece of a school's old zone that the changes cut off and surround with one other school (typically a thick drawn line between two parts of that school's new zone) goes to it, unless the piece's own school's map still shows it as its own. The base is made a coverage first (a base drawn one map per school overlaps along shared lines, by under 4 m in Effingham's: each strip goes to the first school by name), and so is the result. `within` clips an image's zone to a box (a move drawn only on the losing school's map, like Meldrim on Sand Hill's); `mode: full` images also give losses, routed by `loss_to`. A new school's zone is a gain from nothing, withheld while the schools dimension lacks the school (`held_new_schools`), published once it is keyed there (`schools_since_snapshot`, as Effingham's Creekside). `positional_rmse_m` is the worst of the base's own error and the placements of the images that changed the zone (for a `current_zone` placement, its residual against the base it was fitted to: a consistency measure, not an independent one); a zone no image changed keeps the base's line, method, accuracy, error, source and dates |
| `xyz_tiles` | Georeferenced Web Mercator tiles drawing one zone each (Stephens' GuideK12 lookup), fetched over the district and stored as one zip per zone |
| `mapline` | A Mapline territory layer, captured from the public viewer in a browser session (the API checks the request's origin, so no script forges it) and imported with its author fields redacted |
| `street_list` | A district's street listing (street, optional town, house-number range and side -> school per level), rebuilt on TIGER/Line 2020 streets and blocks (`_digitize/streets`, below). One parser per published format in `street_formats.py` (Troup, Catoosa, Murray PDFs; Walker, Haralson Google Sheets; and, as test D copies, Gordon's workbook of one worksheet per school and Rockdale's street / house-range table, Lee's 2022-23 bus-route street tables (`zone_range_csv`), Clarke's 2026-27 street index (`columns_csv`) and McDuffie's 2026-27 'Buses Assigned to Streets and Roads' workbook (`bus_columns_csv`: a road gets the zone whose buses serve it)); `extra_urls` joins a listing published in several files (Murray's North and South indexes). A CSV listing keeps only its `keep_columns` in bronze, a workbook only its `xlsx_keep_columns` (written as CSV rows `[worksheet, *cells]`, with `strip_house_numbers` cutting '#123' qualifiers): bus-route sheets also carry driver names, stop locations and house-number notes, which are never stored. A PDF listing is kept only as CSV text: `pdf_line_pattern` keeps the named groups of each matching line (Lee), `pdf_columns` splits each line into columns by word position (Clarke), and `pdf_drop_pattern` leaves out rows naming individual houses. `street_aliases` maps a listed name to TIGER's spelling (reviewed per district); `drop_directionals` matches a listing that leaves out the quadrant TIGER appends ('Abbott Rd' for 'Abbott Rd SW'). Row notes are read by `street_formats.qualifier()` (Walker, Haralson, Murray, Troup); `alt_names` (TIGER FEATNAMES alternates, such as GA 136's local names) and `towns` (2020 places) also resolve the features notes name, and a row town that is not a 2020 place (Troup's Mountville) becomes a locator. `one_zone_pdf` reads a table of one zone's streets (Coweta's Option 2 list: ranges, odd/even sides, single house numbers), and `unlisted_code` gives every street it does not name to another zone |


**`reassign`** (any zone source, `_copies.py`): moves an area from one zone to another before clipping, the area given as a second copy's zone cut to a box (optionally only `near` another copy's zone), and can set the moved rows' `boundary_vintage`, `method`, `accuracy_class` and `currency_status`. Coweta's high zones are the county layer with the October 2021 East Coweta to Northgate redistricting (effective August 2022) applied this way: west of the Blake Bass MS zone, the blocks the Option 2 street list names; east of it, the Option 2 map, whose line there is the Blake Bass border. Gordon's Tolbert / Red Bud elementary line west of I-75 follows its road listing the same way. Lee's traced map takes two blocks from its 2022-23 street tables, and Clarke's county layer one block (Elder Rd / Estelle Ave / William Dr) from its 2026-27 street index, the same way: blocks every one of whose listed streets the table gives the other school.
(More are added as each tier is collected; see `adapters/__init__.py`.)

### Digitizing maps published only as pictures (`src/etl/education/school_zones/_digitize/`)

Tier C maps carry zones as colour fills in an image, or as vector drawings with
no map coordinates. The toolkit (numpy, scipy, shapely, pyproj only):

- **`raster`** — reassembles images a PDF stores as strips (their orientation
  decided from the overlapping rows), classifies pixels by nearest legend colour
  within a tolerance, drops specks, and polygonizes classes by row runs.
- **`georef`** — georeferences a map without control points by **registering its
  outline**: on a district map the zones together tile the district, so the
  traced outer edge is fitted to the TIGER district boundary by iterative
  closest point (an affine transform, starting from the bounding boxes, keeping
  the closest 80% of pairs each round). Checked on Franklin, whose GeoPDF gives
  the true placement: a median 57 m off without any control point.
- **`snap`** — gives each 2020 census block of the district (by the 2020 Block
  Assignment File, plus the blocks whose interior point lies inside today's TIGER
  outline, which the file may give a neighbour: Walton's Loganville-area blocks) to
  the class covering most of it (a block no class touches, to the nearest class
  within 500 m).
  Staircase edges, road and label holes and georeferencing error disappear, and
  the zones fall on Census geography. A block keeps the traced line instead where
  the map draws a piece of it at least 200 m wide (`split_width_m`, after closing
  road and label holes) as another zone: registration error moves a line by tens
  of metres, so a thinner piece is noise along a line the block edge already
  follows, and a wider one is a pocket or a line through a large rural block that
  whole-block snapping would move by up to kilometres (Coffee's Carver Rd loop).
  The result is rebuilt as one noded coverage. The adapter notes (in the
  manifest's clip report) record the blocks the traced line split, those that kept
  it, and the area moved between zones.
- **`streets`** — rebuilds zones from a street listing. Each row's normalized
  street name (suffixes, ordinals, highway forms; a trailing directional moved
  to the front, as TIGER writes it, and spaced initials closed up) is matched to
  the sides of
  TIGER/Line 2020 street segments, checked against the row's town (the side's
  2020 place), ZIP, house-number range and odd/even side; the segment's length
  is credited to the row's school in the 2020 block that side faces. Every block
  of the district goes to the school with the most credited frontage, and a
  block with none (interior or unaddressed) to the school of the nearest
  credited block. A block whose listed streets go to two or more schools (each
  with at least 100 m of frontage, `split_frontage_m`) is divided between them by
  nearest credited frontage, so each listed street keeps its school (Walker's
  Arnold Rd). A note on where a row applies (a segment between named cross
  streets, rivers, rail or the county line; a side of a feature, "N of X"; a
  locator, "Off X" or a place) is read against the TIGER network (`Network`:
  named roads, water, rail, alternate names and county-line nodes) and cuts the
  street there; a row nothing pins to part of a split street credits only the
  sides where the rest of the listing agrees; a row matching same-named streets
  more than 1 km apart credits only those consistent with the listing around them;
  overlapping ranged rows give a side to the school covering at least twice its
  numbers. A highway listed in halves ("Hwy 411 N" / "Hwy 411 S") is read as the
  two halves either side of where its numbering starts. Of the rows fitting a side, one with a fitting
  house-number range beats one with none, then a row matching the segment's
  primary name beats one matching an alternate name (Murray's N 3rd Ave is also
  US 411, whose rows name another school). The adapter notes record the rows
  matched and the
  streets TIGER does not have (typically subdivisions built after 2020), which
  fall to the nearest-block rule. Accuracy class `approximate_reconstruction`.
- **`roads`** — places a web-map screenshot with no coordinates, scale, legend
  or whole-district outline (a slide deck's per-school maps) in Web Mercator,
  where a north-up basemap differs from the world only by scale and offset per
  axis (a pasted screenshot is rarely at its true aspect ratio: several of
  Effingham's are stretched 8-13%). Three or more road junctions read off the
  image and located on TIGER/Line 2020 EDGES by street name give the start; a
  sharp image is then refined by affine iterative closest point of its light
  road lines to TIGER roads (keeping the closest 50-60% of pairs), a faint one by
  its current zone against the base layer, or, when its roads show only after a
  local-contrast stretch (Effingham's slide 30), by four road junctions alone,
  checked against TIGER roads and the base layer's unchanged line. Every placement was checked by
  overlaying TIGER roads on the image. A global search over scale and offset was
  tried and dropped: on screenshots dominated by fills and labels it locked onto
  wrong scales. The reported RMSE is that of the kept pairs in ground metres.
- **`accuracy`** — `positional_rmse_m` for a traced set is the trimmed RMS
  distance of its outer edge from the TIGER district line (registration RMSE
  where the outline was registered).

A school building that a traced line puts just outside its zone, within the
map's positional error, is a `digitization_tolerance` test A exception that
names the better copy showing it inside.

## Zone x tract crosswalk (`school_attendance_zone_tracts`)

A normal fact topic (school rows) built by
`uv run python -m src.etl.education.school_zones.school_attendance_zone_tracts.transform`
from the zones and the 2020 block layer. One row per school, grade (`grade_level`,
k-12) and 2020 tract its zone covers at that grade: `num_population` (numerator),
`num_tract_population` (denominator), `pct_of_tract_population` (key metric),
`pct_of_tract_area`, `pct_of_zone_population` (for rolling tract data up to a
zone), `is_largest_zone_for_tract`, and `zone_level` (the level of the school's
zone at that grade; it follows from the grade, so it is not part of the grain).
A consumer pins one grade: a tract's rows at one grade split its people without
overlap, across levels and districts. (The grain was a run of grades until
2026-10; a single `grade_low` pin then selected only the zones whose run started
there.)

- **Universe.** A district's blocks at a grade are those whose 2020 interior
  point today's TIGER outline (plus an extension serving the grade) holds, and,
  where no standard district's outline holds the point, those the 2020 Block
  Assignment File gives the district (Fort Benning's secondary-only pieces by
  their own ids, Fort Stewart's Liberty County blocks for grades 07-12). An area
  whose district changed after 2020 counts toward its current district, as a
  point lookup answers (the Emory/CDC area Atlanta annexed from DeKalb), and every
  block still counts toward one district: the unified outlines do not overlap.
- **Weights.** Grade by grade, every zone row of the district serving the grade
  takes part, whatever its level (a child in one grade attends one school, so
  Savannah's grade 6, taught in Bloomingdale's K-6 school and in 6-8 schools
  elsewhere, splits each block once). A school's zone at a grade is the union of
  its rows serving it. The district's **substantive gap** at the grade (its
  uncovered area, opened by 50 m so the slivers a source's line leaves along the
  TIGER outline drop out, keeping only the parts whose blocks' interior points
  hold at least 25 residents per km², net of each block's water) competes like a
  zone: a withheld new school's area, a placement area or a closed school's
  former area takes its area share of a block it crosses, and no zone gets those
  people; marsh, lakes and training ranges no source zones take nothing. A block
  that two or more of these (zones or the gap) each cover by more than 1% of its
  area (EPSG:5070) is split between them by area, its people apportioned in whole
  persons by largest remainder; otherwise it goes whole to the school (or the
  gap) holding its interior point; a block whose interior point lies outside the
  district's TIGER container (the 2020 block runs past the line) goes to the zone
  covering most of it, if at least 1%; anything else counts toward no zone. A row
  with nobody in it covering under 0.1% of its tract's land (a zone line and a
  tract line metres apart) is dropped. The manifest counts blocks by rule and the
  people in documented same-grade overlaps between schools, which are split by
  area. Sums run in a fixed block order, so a rebuild from the same zones is
  byte-identical.
- **Additivity.** `grade_level` is declared non-additive (each grade's rows count
  the same people again), and `num_tract_population`, the tract's total repeated
  on every row, is non-additive across `school_code` and `district_code`.
- **Staleness.** The build refuses zones written after their last validation, or
  whose validation failed, and pins the zones' sha256 in the manifest.
- **Check 9** is contract quality SQL: per (tract, grade), a tract whose rows'
  people add up to its population has shares adding to 1 (1e-6) and no tract is
  over-assigned; each zone's `pct_of_zone_population` adds to 1 per grade; both
  shares equal their counts' ratio (NULL exactly where the denominator is 0); and
  exactly one row per tract and grade is the largest zone.
- **Bronze.** None of its own: its `bronze-data-structure.md` checksums the
  census reference files it depends on by relative path, so the freshness gate
  covers them.

## Zone x block group crosswalk (`school_attendance_zone_block_groups`)

A normal fact topic (school rows) built by
`uv run python -m src.etl.education.school_zones.school_attendance_zone_block_groups.transform`.
One row per school, grade and 2020 block group (`block_group_geoid`, FK to the
global `block_groups` dimension) its zone covers at that grade:
`num_population` / `num_block_group_population` / `pct_of_block_group_population`
(key metric), `pct_of_block_group_area`, `pct_of_zone_population`,
`num_households` / `num_block_group_households` / `pct_of_block_group_households`
and `is_largest_zone_for_block_group`.

- **Same blocks, same rules as the tract crosswalk.** It runs that topic's
  `build` with `unit_col="block_group_geoid"`, so every block is assigned and
  split exactly as there; only the grouping differs. Gate: summed to tracts, its
  people equal the tract crosswalk gold for every (school, grade, tract).
- **Households.** 2020 P.L. 94-171 `H1_002N` per block (this topic's bronze, one
  file per county), apportioned with the same block weights in whole households
  (`build(extra=...)`). A dorm, prison or barracks block adds people, no
  households. Gate: block-group totals equal the `block_groups` dimension's
  `population_2020` and `households_2020`.
- Use `pct_of_block_group_households` to roll household data (ACS household
  tables) up to a zone, `pct_of_block_group_population` for person data.
  `explorer: false`, like the tract crosswalk.

## Shared roll-up code (`_zone_rollup.py`)

`src/etl/education/school_zones/_zone_rollup.py` holds what the zone topics built
on the block-group crosswalk share, so `school_zone_income` and
`school_zone_population` apply the same rules (moved out of the income transform
unchanged, 2026-10-08; income's gold re-ran byte-identical):

- `load_crosswalk`: refuses a crosswalk written after its last validation, or
  whose validation failed; returns its sha256 and validation time for the
  manifest.
- `ACS_GEOGRAPHIES` / `ACS_KEYS`: the Census API clauses each topic's
  `download.py` pulls (block groups, school districts, counties) and the gold
  key each forms.
- `grade_variation` / `zone_weights`: a block group's weight in a school's zone at
  a level is its crosswalk share averaged over the level's grades the school
  serves (0 at a grade the zone misses it); `zone_differs_by_grade` where the
  zone's block groups or 2020 people differ between grades.
- `group_starts` / `weighted_sum` / `weighted_var`: per-zone sums in a fixed
  order; margins by root sum of squares of the weighted margins with the Census
  zero-cell rule.
- `district_universe` / `classify_zones`: the whole-district and whole-county
  rule (`WHOLE_AREA_MIN_SHARE` = 99%) behind `estimate_source`.
- `level_overcount` / `overcount_note` / `overcount_check` (2026-10-08): per
  district and zone level, the share of the level's zones' summed 2020 count
  (the topic's own shares and block-group sizes: people for population,
  households for income) counted more than once, with its manifest note and
  contract check. Moved out of the population transform unchanged (its gold
  re-ran byte-identical).

Each topic keeps its own statistics and decisions in its `transform.py`. Tests:
`tests/test_school_zones_rollup.py`.

## Zone household income (`school_zone_income`)

A normal fact topic (school rows) built by
`uv run python -m src.etl.education.school_zones.school_zone_income.transform`
from the block-group crosswalk gold and its own bronze (ACS 2020-2024 files
for block groups, school districts and counties: B19001 income brackets, B19025
aggregate income, B19013 median). One row per school and `zone_level`, **all
households only**: `num_households`, the key metric `median_household_income`,
`mean_household_income`, each with a 90% margin,
`pct_level_households_overcounted`, `estimate_source` and
`zone_differs_by_grade`.

- **Whole districts and counties use their own figures** (Shane, 2026-10-04).
  A zone is its whole district when, at every grade it serves, it is the
  district's only zone, no extension beyond the unified outline serves the grade,
  and it holds at least 99% of the 2020 population the crosswalk weighs the
  district over (`block_universe`). It then serves the district's published
  households, B19013 median and margins, and mean (B19025 / households):
  `estimate_source = school_district` (388 zones on 2026-10-04). A zone that is
  its whole county (99% each way) but not a whole district takes the county's
  (`county`: Chattahoochee's high zone, which adds the Fort Benning extension).
  The rest are `block_groups`. The block-group roll-up of the whole-area zones
  is compared with the published figures in the manifest (`whole_area_check`:
  typical median gap 1%).

- **Why block groups, no breakdowns** (Shane, 2026-10-03): income varies inside
  tracts, block groups nest exactly in tracts, and the Census publishes no
  race-of-householder brackets or medians by block group.
- **Weights.** A block group's ACS households go to a zone in the share of its
  2020 households living there (population share where it had no households),
  averaged over the level's grades the school serves.
- **Statistics.** Median interpolated linearly in the zone's weighted 16-bracket
  distribution (top-coded 200001 in the open $200,000+ bracket); margin by the
  Census confidence-interval method from the bracket margins, with a floor on the
  proportion-form radicand. Mean = aggregate over households across block groups
  with a published aggregate, only where withheld block groups hold at most 1% of
  the zone's households. Income figures need at least 50 estimated households,
  and a median or mean whose 90% margin exceeds the estimate is withheld (NULL)
  with its margin (Shane, 2026-10-04; one median on 2026-10-04).
- **Checks in the run.** Brackets add to households in every file; the method
  applied to each block group is compared with the published B19013 median and
  margin, and to each whole-area zone with its published figures (manifest);
  every standard district maps to an ACS district; a coded published median
  fails; the crosswalk must be validated after it was written.
- **Overcount** (2026-10-08, contract 1.1.0, pending re-approval):
  `pct_level_households_overcounted` is population's `pct_level_overcounted`
  computed on households: the share of the summed 2020 households of all the
  district's zones at the level that the sum counts more than once
  (`household_overcount` -> `_zone_rollup.level_overcount` over the household
  shares this roll-up places households by, block groups weighted by their 2020
  households). Households because `num_households` is the only figure here that
  adds. One value per district level, on every zone row of it whatever its
  `estimate_source`: two whole-district zones splitting a level's grades (a K-2
  and a 3-5 school) give 0.5, a level's only zone 0. Same split as population:
  of 216 district levels with two or more zones, 148 are 0 and 68 overcount,
  from 0.0516 (Henry elementary) to 0.75 (Bryan elementary 0.4869; no level is
  0 on one weighting and not the other, largest gap 0.014). The contract's
  school_code `non_additive` names it (`overlap_share`; it was `conditional`, a
  possibility no row showed): Data Talk states the overlap as fact with the
  share only for rows above 0 (Liberty's elementary zones: 0, no caveat) and MCP
  `aggregate` measures a `num_households` sum (`double_counted_share`).
- **Refresh.** Re-run after the block-group crosswalk changes, and when a new ACS
  5-year release replaces the vintage (bump `ACS_END_YEAR` in `_vintages.py`,
  re-download, regenerate the bronze checksums; [Refreshing](#refreshing)).

## Zone population (`school_zone_population`)

A normal fact topic (school rows) built by
`uv run python -m src.etl.education.school_zones.school_zone_population.transform`
from the block-group crosswalk gold, the `block_groups` dimension (land area) and
its own bronze (ACS 2020-2024 B01001 for block groups, school districts and
counties: the total and the six 5-17 cells, male and female 5-9, 10-14, 15-17;
the cell map is imported from `census/acs/population_by_age`). Two rows per
school and `zone_level`, one per `age_bracket` (`all`, `5_17`): `num_population`
(key metric), `population_per_sq_mi`, each with a 90% margin, `land_area_sq_mi`,
`pct_level_overcounted`, `estimate_source` and `zone_differs_by_grade`. It shares
`src/etl/education/school_zones/_zone_rollup.py` with `school_zone_income` (see
[Shared roll-up code](#shared-roll-up-code-_zone_rolluppy)).

Decisions (Shane, 2026-10-07):

1. **Key metric** `num_population`.
2. **Units** `rate_per_area` for density (the per-area factor is in the column
   name, as for `rate_per_population`) and `area` for land area, both added to
   the unit vocabulary for this topic.
3. **Withholding** as income: a population whose 90% margin exceeds it is NULLed
   with its margin, density and density margin; land area is never withheld;
   counts by `age_bracket` in the manifest (`withheld_uncertain`: none on
   2026-10-07).
4. **Land area is a plain metric column, not a declared denominator.** No column
   sets `metric_component`; the contract's `usage` gives pooled density as
   `SUM(num_population) / SUM(land_area_sq_mi)` at one `zone_level` and one
   `age_bracket`, and says never to average `population_per_sq_mi`.
5. **Overcount** (2026-10-08, contract 1.1.0, pending re-approval):
   `pct_level_overcounted` is the share of the summed 2020 population of all the
   district's zones at the level that the sum counts more than once
   (`level_overcount`: per block group, the level's grade-averaged weights beyond
   the most its zones hold at any one grade). Schools that split a level's grades
   (a K-2 primary and a 3-5 elementary over the same homes) give it; a phased
   rezoning does not. One value per district level, on every zone row of it. Of
   216 district levels with two or more zones, 148 are 0 and 68 overcount, from
   0.0455 (Henry elementary) to 0.75 (Bryan elementary 0.4811, Houston
   elementary 0.3228). The contract's school_code `non_additive` names it
   (`overlap_share`): Data Talk pools a density only where the level's share is
   0 and says why it gives none elsewhere; MCP `aggregate` measures it per
   group (`double_counted_share`). A level-wide share, not a per-zone one: the
   block-group weights say exactly how much a level overcounts, not which zone's
   homes inside a shared block group are the doubled ones. The computation is
   `_zone_rollup.level_overcount`, shared with income's households share.

- **Whole districts and counties** use the published figures, by income's exact
  rule (388 district zones in 132 districts and Chattahoochee's high zone on the
  county, 2026-10-07). The Census controls most district and county totals to its
  population estimates and publishes no margin for them (-555555555): those
  all-ages rows (295 zones) carry a NULL margin, as `census/population_by_age`
  does. A 5-17 margin is the root sum of squares of the six cells' margins
  (zero-estimate rule).
- **Block groups.** A block group's ACS people go to a zone in its 2020 population
  share (`pct_of_block_group_population`), averaged over the level's grades the
  school serves; margins are the root sum of squares of the weighted margins
  (zero-cell rule). A crosswalk block group with no 2020 people must hold no ACS
  people (hard-fail). `zone_differs_by_grade` is income's test (block groups or
  their 2020 people differ between grades) or the zone's land differing between
  grades by at least 0.001 sq mi.
- **Land area** = sum of each block group's `land_area_sq_mi` (dimension, 2020
  TIGER land) times the crosswalk's `pct_of_block_group_area`, which is a share of
  block **land** area; the same method for every zone, whole-area ones included,
  so densities are comparable. Density = population / land area (served values),
  its margin the population margin over land area (land treated as exact).
- **Checks in the run** (manifest): the three bronze files add to the same state
  totals; `district_totals` hard-fails when, at a grade with a block-group zone,
  the zones' populations differ from the district's published total (scaled by
  the zones' 2020 coverage of the district) by more than 5% (largest +3.65%,
  Dalton; extension grades for Fort Benning and Fort Stewart are reported only);
  `whole_area_check` compares the block-group roll-up with the published figures
  (report); `census_age_check` compares the district figures with
  `census/population_by_age` 2024 gold (identical for all 180 districts);
  `land_vs_polygon` hard-fails when a zone's land exceeds its polygon's
  `area_sq_mi` by more than 10% (largest 5.8%: whole blocks go to the zone holding
  their interior point); the crosswalk must be validated after it was written.
- **Bronze** checksums the three ACS files and, by relative path, the crosswalk,
  the `block_groups` dimension and the zones GeoParquet, so the freshness gate
  fails when any of them is rebuilt.

## Validation

`validate.py` runs as the transform's last step (and via
`scripts/validate_topic.py education school_attendance_zones`), reads the files
just written — the GeoParquet, the display copy, and a shapefile produced by the
same export path the API serves — and writes `_validation.json` (what
`approve_topic.py` gates on; approval also runs the real-gold test files, which
skip in CI) plus `_validation_details.json`.

Hard checks: valid lon/lat MultiPolygons inside Georgia; each zone inside its
district (≤ 1 m² outside) on the GeoParquet and the shapefile; FKs to the schools
dimension; grain uniqueness and the contract's quality SQL; every expected and
every active non-excluded school has its zones; two schools' zones that assign a
shared grade, at the same level or not (a K-8 middle row against a K-6 elementary
row at grade 6), overlap by ≤ 0.1% of district area and under 25 2020 residents
(block population apportioned by the share of each block's area the overlap
covers), and all of a district level's undocumented overlaps together hold at most
100 residents, unless documented in `overlap_exceptions` (a pair, at either row's
level; or `{level, schools: '*', max_residents, reason}` for a level's measured
total of slivers between separately drawn layers, which raises only that level's
total cap); each level covers ≥ 98% of district land, and a zoned (not
one-school) level ≥ 98% of its 2020 population (counted over the blocks of the 2020
Block Assignment File and those whose interior point lies in today's TIGER outline), or
the district is `partial` and the registry gives the reason (`level_notes`,
`gap_reason`, or `held_new_schools` at that level; the transform's measured sentence
alone does not pass) (a small dense gap, like Colquitt's
'UNASSIGNED' pocket in central Moultrie, fails only the population test); the
display copy is a
valid coverage; and **test A** — every zone contains its own school's NCES point,
except entries in `school_exceptions.yaml` (`outside_own_zone` with evidence, or
`bad_nces_coordinate`, which is raised with Shane — the dimension is never edited;
keyed `district|school|level`, or `district|school|level|low-high`, which is
required when the school has two rows at that level).

Reported (never fail the build; each flag needs a cause): test B before clipping
(source area outside the TIGER district), test E feeder patterns (from each band's
last grade to the zones serving the next grade), test F zone under-18
population share vs enrollment share per grade (0.5-2x band), and two whole-polygon
comparisons (`_compare.py`), each reporting **area IoU** and **population
agreement** (the population-weighted IoU over 2020 block interior points; a block
whose point falls within 20 m of both copies of a line counts as agreeing, so two
drawings of one line a few metres apart do not hand a whole block to one side):

- **Test D, second copies.** A `second_copies` entry that names an adapter is a
  full source — fetched into bronze by `download.py`, read by the same adapter
  code — that is compared with the published zones and never published: a
  county GIS layer when the zones came from a vendor lookup, a vendor lookup
  (ETStack, Infofinder, Find My School, BusPlanner) when they came from GIS, a
  planning department's copy. Its names resolve through its own `aliases`, then
  the district's table, then (for this report only) an exact core-name match;
  `ignore` lists copy entries that are not zones. A zone under 95% population
  agreement needs a cause (`causes` on the copy: `{kind, schools, level?, cause}`, where
  `schools` lists codes or is `'*'` for every zone, said explicitly; a cause of kind
  `unexplained` is reported as an open question, not as explained, and zones
  excused only by a `'*'` cause are listed);
  zones identical to the copy confirm nothing and are only counted.
- **NCES SABS 2015-16.** Every zone against its school's SABS polygon (matched
  by NCES id, Georgia file in `_nces_sabs_1516/`). A zone of a multi-school
  level under 50% population agreement is a lead that must match a known
  change: the check names it itself where a school opened since (no SABS
  polygon) holds part of the old area or the zone absorbed a closed school's
  area; other changes are documented in the district's `sabs_causes`, which take
  the same structure (kinds: rezoned, school_opened, school_closed, realigned,
  source_scope, copy_outdated, copy_imprecise, copy_error, unexplained).
- **Inferred assignment** (`inferred_assignment`, reported): the manifest's clip
  report records, per zone, residents assigned on thin evidence
  (`snap_zone_population_untouched` / `_under_half`; street lists'
  `population_by_proximity`, `max_proximity_distance_m`), and the check lists
  district levels above 5%.

The per-school status table has its own hard checks (`check_school_status`, one
named result per rule, each failing the transform): its columns are the ones the
contract's `companion_files` entry describes, with the build's types
(`school_status_schema`; a missing file fails here too); the grain is unique, in
the partition's year, and every key exists in the schools dimension
(`school_status_grain_unique`, `school_status_foreign_keys`); the rows equal the
district inventories, no more and no fewer (`school_status_row_set`); a school is
`zoned` if and only if it has a row in `zones.parquet`, and `zone_levels` matches
those rows (`school_status_zoned_matches_zones`); it is `no_zone` if and only if
`is_excluded`, with the exclusion's category, in the enum, and null outside
`no_zone` (`school_status_no_zone_matches_exclusions`); and every school without a
zone carries a reason that is a finished sentence and is exactly what its source
publishes (the exclusion's rule sentence or `reason`, or the district's coverage
reason), while a zoned school carries none (`school_status_reasons`). The last
rule is what keeps `evidence` out of gold. Tests:
`tests/test_school_zones_school_status.py` (the build on a synthetic registry and
one test per gate), `tests/test_school_zones_school_status_gold.py` (real gold,
recomputed from the dimension, the zones and the yaml; skips without the file) and
the exclusion-text tests in `tests/test_school_zones_coverage_text.py`.

## Serving

The zones are served by their own router, `src/api/routers/school_zones.py`
(routes and settings in [`src/api/CLAUDE.md`](../src/api/CLAUDE.md)), and one MCP
tool. Since 2026-11-02 the REST routes sit with every other dataset, keyed by name:
`/api/v1/datasets/school_attendance_zones` (the schema; `/rows` the polygons;
`/contract`, `/coverage`, `/school_status`, `/attendance_rules`) and
`/api/v1/datasets/school_district_boundaries` (schema, `/rows`), both listed in the
catalog as `kind: geometry`; the lookup is `/api/v1/locate` (GET and POST), which also
returns the point's 2020 block group (`block_group_geoid`, read from the blocks file
per tract). The old `/api/v1/education/school_attendance_zones...` paths return 404
naming the new path. The MCP tool is `lookup_school_zone` (a lookup, or the attendance rules with
`attendance_rules=true`). All of it exists only when the zones topic is approved, or
named in `PREVIEW_UNAPPROVED_TOPICS` (only when the environment is explicitly
staging, preview or local; refused if any environment variable says production). The
crosswalk is a normal fact topic and is served like any other once approved, except
that `explorer: false` keeps it out of the Data Explorer (a chart would plot one bar
per tract); a GET lookup by `tract_geoid` reads it too.

- **Index.** `src/api/school_zones_index.py` loads the full-resolution zones, the
  2020 tracts and the TIGER district outlines once as shapely geometries with
  STRtrees (lazily, and prewarmed at boot in s3 mode). Measured locally: boot 206 MB
  resident, 550 MB with the index loaded (+345 MB), about 700 MB while building a
  statewide GeoJSON; a cold first lookup takes 0.8 s, a warm one about 10 ms. The
  display zones and coverage outlines are read from Parquet per request (they only
  feed map downloads, which the CDN caches). DuckDB fetches the files' bytes
  (`read_blob`, local or R2) and pyarrow decodes them; the spatial extension is
  never loaded.
- **Lookups.** A point returns the zones containing it (full resolution, listed by
  level, then grade), its 2020 tract and county, its district, a `level_status`
  per level the asked grade falls in, and a `coverage_status`: `zoned`, `gap` (a
  zoned district with no zone there at some level the point's grades fall in; the
  zones found at other levels are still listed, with the district's coverage
  reason), `one_school_per_grade`, `not_available` (the district publishes no
  zones at some level the point's grades fall in, such as a Tier D/E district's
  elementary level; zones found at other levels are still listed, with the
  district's reason; also Department of Defense areas, unless every grade asked
  about is served there by a district's extension, whose reason says whether that
  district's zone is listed or covers the point at its grades, and adds the
  district's `extension_note`), `not_zoned` (no zone of the district assigns the
  grade asked: pre-K), or `outside_georgia`. Which levels a grade falls in comes
  from the district's own zones (Dawson's grade 8 is its junior high's; a grade-5
  lookup in a K-5 district has no middle level), with a broad band only where a
  level has no zones. A grade the district places at two levels (Floyd's grade 8:
  a 6-8 middle school in one area, an 8-12 high school in another; Savannah's
  grade 6) is answered by the zone found for it at the point, at whatever level,
  and the other level is not a gap there. A returned zone with
  `currency_status: stale_known_changes` adds a `currency_warning` that quotes each
  such zone's `currency_note`, by level. Two schools' zones covering the point for
  the same grades (a documented overlap, or a sliver along a reconstructed shared
  line) add an `overlap_warning` naming them by level; a split-grade pair (K-2 and
  3-5 schools) is not an overlap. Every answer carries the note that it is not an official enrollment determination.
  Point and address lookups (REST and MCP) also carry `assignment_note`
  (`ASSIGNMENT_NOTE` in the index): a zone is the default assignment, not the only
  option, and `attendance_rules` lists the main ways to attend another public school.
  It is English API text; the website shows its own English and Spanish sentence. It
  is a separate key from `note` on purpose: `NOTE` is also written into shapefile
  READMEs and GeoParquet metadata, which stay as they are. Tract lookups, layer
  downloads, `/coverage` and `/school_status` do not carry it. A tract
  lookup lists the crosswalk's rows for the tract (at the asked grade, or, with
  no grade, each school's grades with the same shares as one run with its
  `grade_low`/`grade_high`). When no zone covers the tract, `coverage_reason` says
  why: the district publishes no zones at the levels asked, pre-K is not zoned, a
  Department of Defense area, or a gap in the district's zones.
- **School status.** `GET /api/v1/datasets/school_attendance_zones/school_status`
  serves `_school_status.parquet` with `school_name` and `district_name` joined from
  the dimensions at read time, as the zone layers do. Filters: `district_code`,
  `school_code`, `zone_status`, `no_zone_category` (comma lists, a union within each;
  the two enums are validated, `400 INVALID_FILTER_VALUE` otherwise). `format=json`
  (default: `{"data", "count", "note"}`, unpaginated, like `/coverage`) or `csv`.
  Static cache headers and the meta rate limit, like `/coverage`; not a usage event.
  Filter values are matched in polars against the loaded table: nothing from the
  request becomes SQL or an identifier. **A missing file never breaks the zones
  surface.** Code and gold deploy separately (Railway from git, gold by
  `rclone copy`), so the API can run against R2 gold that has no status file yet:
  the index loads without it, the layers, `/coverage` and the lookups answer as
  before, and only this route answers `503 ZONES_UNAVAILABLE`. The index looks for
  the file again at most once a minute (`STATUS_RETRY_SECONDS`), so the route starts
  answering without a restart once the gold arrives; either deploy order is safe.
  `/schema` lists the file and its columns under `companion_files`. Lookups and the
  MCP tool are unchanged: a point lookup returns the zones at a point and a
  district-level coverage reason, and never names a school that has no zone.
- **Attendance rules.** `GET /api/v1/datasets/school_attendance_zones/attendance_rules`
  (`lang=en`, the default, or `es`; anything else is a 422) serves a short, sourced,
  plain-language summary of what a zone means for where a student goes to school:
  three `basics` (who draws zones, what a zone does, that the school system comes
  first) and 16 `routes`, the main ways a Georgia student attends a public school
  other than the zoned one, in three groups (`any_student`,
  `student_circumstances`, `schools_without_a_neighborhood_zone`). Each route has a
  title, a summary, who decides, `crosses_district_line` (`no` / `yes` / `either` /
  `not_stated`), `transportation` (`family` / `district` / `varies` /
  `not_stated`), conditions, and the statute or rule it rests on (`sources`: `cite`
  and `url`). `not_stated` means the cited source does not say. The body also carries
  `as_of`, `law_checked_through`, a `disclaimer`, `lang` and `count`; it has the same
  shape, ids, codes and sources in both languages, and legal citations stay in their
  English form. It is a summary, not legal advice, and it covers rights and options a
  family can use: not placements a district makes (special education placement,
  alternative school), district-specific local policies, or private-school
  scholarships. Over MCP there is no rules tool of its own: `lookup_school_zone`
  called with `attendance_rules=true` and no place (optional `lang`) returns the same
  body in place of a lookup, and an unknown language is an error there, never
  English. The body is also an MCP resource per language
  (`georgia-data://school-attendance-rules/en` and `/es`).
  **It is authored prose, not data, so it lives in no contract and no gold file**:
  `src/api/school_attendance_rules.yaml` is the single source of truth, with English
  and Spanish side by side (every reader-facing text is an `{en, es}` map), and
  `src/api/school_attendance_rules.py` loads and validates it once per process
  (required keys and no others, unique snake_case ids, the three closed
  vocabularies, both languages on every text, a `cite` and an `https://` `url` on
  every source, at least one source per route except the local-policy
  `magnet_or_choice_program`, and no email address or phone number anywhere). A
  malformed file is a `503 RULES_UNAVAILABLE`, never a partial answer. Static cache
  headers and the meta rate limit; the URL carries `lang`, so a cache never serves
  one language for the other. The REST route is metadata and not a usage event; the
  MCP tool call is counted like every tool call (tool `lookup_school_zone`, no
  dataset), and a resource read is not counted. `/schema` also returns the geometry
  contract's `limitations` at its top level, with `assignment_note` (`/schema` here and
below is the zones' schema route, `GET /api/v1/datasets/school_attendance_zones`). The website
  renders the route as a page (see [`web/CLAUDE.md`](../web/CLAUDE.md)). Tests:
  `tests/api/test_school_attendance_rules.py` (the file and each validation rule),
  `tests/api/test_school_zones_attendance_rules.py` (the route, the note, `/schema`),
  `tests/mcp/test_school_attendance_rules.py` (the tool's rules mode, the resources,
  and their parity with REST).
- **Privacy.** Addresses are POST-only and geocoded by the U.S. Census Geocoder;
  neither addresses nor coordinates are written to the application logs, cached
  (`no-store`, error responses included) or recorded in usage events; the access
  log drops `/api/v1/locate` query strings, an unhandled error on a lookup path is a
  `no-store` 500 logged without its message, and errors never echo the request
  (grade, year, tract and MCP argument values included). A GET lookup's
  coordinates still pass through the frontend rewrite and the hosting edge in the
  URL; POST keeps them out of URLs.
- **Exports.** Every format carries the disclaimer: a top-level `note` in GeoJSON
  and json, a `README.txt` in each shapefile zip (with the field map and text
  limit), and a `note` key in the GeoParquet file metadata. dBASE text holds 254
  bytes: longer values (most often `boundary_vintage`) are cut at a character
  boundary and end with `...`; `/schema` (`shapefile_text_limit`) and the README
  say so.
- **File sizes.** `zones.parquet` 20.8 MB, `_zones_display.parquet` 7.4 MB,
  `_coverage.parquet` 1.7 MB (1,951 zones, 2026-10-01 after the second review's
  fixes), `_school_status.parquet` 15 KB (2,252 schools, 2026-10-11); a statewide GeoJSON was 43 MB at display resolution and 128 MB at full
  resolution (1,906 zones).
- **Test G** (`tests/api/test_school_zones.py` on synthetic gold in CI;
  `tests/api/test_school_zones_real_gold.py` locally): 4,000 population-weighted
  block points look up exactly the zones a direct point-in-polygon test finds; every
  zoned school's own point returns it (1,848 school-levels, 2026-09-29); the three
  export formats carry the same zones; the display map would show a different school
  for 0.0005% of person-levels statewide (worst district 0.05%). Synthetic suites
  beside it: `tests/api/test_school_zones_serving_edges.py` (empty selections,
  district-specific level grades, one-level gaps, Department of Defense extensions,
  no-store on errors), `tests/test_school_zones_reference_rules.py` (extension block
  rules and grade runs, the ArcGIS page check), `tests/test_school_zones_block_division.py`
  (a traced line kept through a block, a street list dividing a block), and
  `tests/test_school_zones_gold_consistency.py` (real gold: Tier N premises, coverage
  recomputation, rebuild equality), `tests/test_school_zones_validator_gates.py`
  (coverage reasons, overlaps at a grade and the cumulative cap, test A band keys,
  structured causes, the approval hook) and `tests/test_school_zones_decoder_fixtures.py`
  (known answers for seven vendor decoders from redacted saved responses in
  `tests/fixtures/school_zones/`).

## Keeping the attendance rules current

The attendance rules (`src/api/school_attendance_rules.yaml`) change when the
legislature or the State Board of Education acts, not when a transform runs, and
nothing fails when they get old: no test checks the age of `as_of`. Keeping them
current is a review a person does.

- **When.** After each legislative session. Georgia laws usually take effect July 1,
  so review the file each summer, and again when a State Board rule it cites is
  amended.
- **What to re-read.** Each cited O.C.G.A. section against the session's enacted
  bills; State Board of Education rules 160-5-4-.09 and 160-4-8-.16 from GaDOE's own
  PDFs (the `url` of those sources); the two federal provisions (42 U.S.C. § 11432,
  20 U.S.C. § 6311) in the U.S. Code.
- **What to update.** The entries that changed, then `as_of` (the date of the
  review) and `law_checked_through` (which code and session were checked), in both
  languages.
- **English and Spanish change together.** A change to the English of an entry must
  change its Spanish in the same commit. The loader refuses an entry that has only
  one language, but it cannot tell that a translation is stale.
- **Keep it within scope.** No district-specific rules, tuition amounts or other
  facts that go stale within a year, and no personal contact data (the loader
  refuses emails and phone numbers). `not_stated` means the cited source does not
  say: never replace it with a guess.
- **No deploy step beyond the code.** The file ships with the API, so a merged change
  reaches REST and MCP when Railway deploys, and the website's page within an hour
  (it re-reads the route hourly). No gold, contract or approval is involved. A new
  `group`, `crosses_district_line` or `transportation` code also needs its English
  and Spanish label in `web/src/lib/strings.ts` (`attendanceRules`), and a new group
  its place in `GROUP_ORDER` (`web/src/lib/attendanceRules/logic.ts`).

The five zone contracts each carry one sentence on the same point in their
`limitations` (a zone describes residents, or the default assignment, not
enrollment). On the four fact topics it is the first sentence, because Data Talk's
narrator reads only the first 500 characters of `limitations`
(`_LIMITATIONS_MAX_CHARS` in `src/datatalk/answerer.py`): keep it first.

## Refreshing

```bash
uv run python -m src.etl.census.reference.school_districts.download   # new TIGER vintage: bump TIGER_YEAR
uv run python -m src.etl.education.school_zones.build_geometry_layers
uv run python -m src.etl.education.school_zones.school_attendance_zones.seed_registry   # adds missing districts / rule exclusions
uv run python -m src.etl.education.school_zones.school_attendance_zones.download [--district 667]
uv run python scripts/check_bronze_freshness.py education school_zones school_attendance_zones
uv run python -m src.etl.education.school_zones.school_attendance_zones.transform   # self-validates
uv run python school-zones/record_collection.py && uv run python school-zones/build_doc.py
```

Then rebuild everything downstream of the zones, in this order (each step refuses
input that is stale or unvalidated):

```bash
uv run python -m src.etl.build_block_groups_dimension          # after build_geometry_layers (reads the block layer and the tracts dimension)
uv run python -m src.etl.education.school_zones.school_attendance_zone_tracts.transform
uv run python -m src.etl.education.school_zones.school_attendance_zone_block_groups.transform   # its gate needs the fresh tract crosswalk
uv run python -m src.etl.education.school_zones.school_zone_income.transform   # refuses a crosswalk written after its validation
# first: /bronze-data-structure education school_zones school_zone_population (re-checksums the gold it reads)
uv run python -m src.etl.education.school_zones.school_zone_population.transform
```

`school_zone_population` is re-run after the crosswalk, the block-group dimension
or the zones change. Its `bronze-data-structure.md` checksums those gold files by
relative path, so regenerate the doc's checksums first or the freshness gate
fails.

**Vintages.** The zone fact topics, their downloads and `_zone_rollup.py` take every
year from `src/etl/education/school_zones/_vintages.py`
(`tests/test_school_zones_vintages.py` fails on a year typed out in them). A new ACS
5-year release (2021-2025, December 2026): bump `ACS_END_YEAR` (2024 -> 2025),
re-download both ACS topics with `--force`, regenerate their bronze checksums and
re-run them. A new zone year: bump the geometry topic's `YEAR`
(`school_attendance_zones/transform.py`; `ZONE_YEAR` is that constant) and rebuild as
above. The geometry topic is not on `_vintages` yet (`validate.run` defaults to
`year=2027`; its prose, `ZONES_YEARS` in `src/api/school_zones_index.py` and the MCP
usage doc type out 2027 / 2026-27): edit those by hand. `CENSUS_YEAR` (2020) moves
only with a rebuild of the reference layers and the tract and block-group dimensions.

**Add or refresh one district:** edit its `sources.yaml` entry (drop `pending`,
add `terms`, `zones`, `expected_schools`), add its school-name aliases to
`aliases.yaml`, run `download.py --district <code>`, then the transform. Fix every
blocking error it lists (unmatched names, schools without zones, test A failures)
by editing the tracked files — never the gold or the dimension.

## Design decisions (deviations from the build prompt, with reasons)

1. **Zone gold at the standard topic path** (`data/gold/education/school_attendance_zones/`),
   not `_geometries/`: every approval, drift, foreign-key, contract and review tool
   keys on `data/gold/{main}/{topic}`. `_geometries/` holds only the untracked
   reference layers.
2. **Crosswalk columns follow the vocabulary gate:** `pct_of_tract_population`
   (key metric), `pct_of_tract_area`, `pct_of_zone_population`, `num_population`,
   `num_tract_population` — `*_share` names are a hard validator failure.
3. **No PyMuPDF** (AGPL; `src/etl` ships in the public mirror): GeoPDF paths are
   read with pdfminer/pdfplumber and pages rendered with pypdfium2.
4. **Blocks are assigned to districts by the 2020 Block Assignment File**, not by
   overlaying the latest outline, whose edges do not follow 2020 blocks.
5. **Find My School polygons identical to NCES SABS are blocked, with a
   corroborated exception.** The build prompt says to keep a Find My School
   polygon only if it matches neither SABS vintage. For districts that are the
   vendor's own clients (Oconee, Fayette), a few lines have simply not moved
   since 2015-16; dropping them would leave large gaps. Such a polygon is kept
   only when a newer official layer draws the same line (the county GIS layers
   of 2021, within 0.6-2.4%), recorded as `sabs_copies_allowed` with the evidence.
   One owner-approved exception has no newer layer: Butts County's three elementary
   zones (Shane, 2026-09-28). The district links the vendor map as its School Zone
   Map, the board minutes 2014-2025 record no rezoning, and each zone's population
   share is 0.93-1.15 times its fall 2025 enrollment share, which rules out only
   gross change, not a smaller rezoning (Liberty's 2019 lines, wrong for 18% of
   residents, scored 0.83-1.12 on the same test). They are published as
   the 2015-16 lines, presumed current. Two more owner-approved districts
   (2026-09-28) have no drawing of their lines other than SABS, so they read the NCES
   SABS 2015-16 layer directly (`arcgis_rest`, publisher `federal`), with the
   evidence in `boundary_vintage`:
   - Ware elementary and middle: the district's only map is a partial 1989 street
     map whose hand-drawn lines SABS follows, the middle zones are clean feeder
     unions, and the population/enrollment ratios (0.85-1.16x) rule out only
     gross change.
   - Peach middle: in the district's FY27 morning bus-stop reports (public PDFs on
     its document host, reproduced 2026-10-02), 38 of 40 Byron MS and 40 of 40 Fort
     Valley MS stops given as a road intersection fall inside the SABS polygons.

   Any other SABS-identical polygon blocks the build.
6. **Parcel-attribute zones fill streets by nearest zone.** Marietta publishes
   its elementary assignment only as a `SCHOOL` attribute on the city's parcel
   layer. Parcels leave out streets, rail and water, which have no addresses:
   those gaps are split by the Voronoi edges of points sampled along the zone
   boundaries (streets are shared out midway), and the zones are rebuilt as one
   polygonized coverage bounded by the district outline's own coordinates
   (`_gapfill.py`).
7. **A district's live lookup is primary when documents show the county GIS is
   behind.** Cobb and Henry are built from their ETStack lookups (the lines the
   districts serve for 2026-27), and the county GIS layers are kept as second copies.
   The county layers missed a 2026-27 change on the board's 2026-04-23 agenda (Cobb
   Garrett/Lindley; drawn in the lookup, no vote record found), a subdivision's assignment (Henry Hawthorne Ridge) and an
   Aug 2025 re-cut (Henry Dutchtown/Pates Creek). Test D records each difference.

### School status table (decided 2026-10-11)

The per-school status table was added on 2026-10-11 with these decisions (Claude's
defaults, open to Shane's revision):

1. **Home.** A companion file, `_school_status.parquet`, in the zones topic's year
   partition beside `_coverage.parquet`, written by the zones `transform.py`. Plain
   Parquet, no geometry. Not a new topic.
2. **Grain.** One row per school (`district_code`, `school_code`): exactly
   `_inventory.district_schools(district)` over the 180 standard districts. Schools
   of non-standard districts, schools not active in the SY 2025-26 snapshot, and
   `held_new_schools` (no key in the schools dimension) get no row.
3. **Columns.** `year`, the two keys, `zone_status`, `zone_levels`,
   `no_zone_category`, `reason`. No names in the file: the route joins
   `school_name` and `district_name` at read time.
4. **Categories.** A closed enum of eleven. A rule entry's category follows its
   rule; a judgment entry carries a hand-entered `category:`, required and
   validated by `load_exclusions`.
5. **Public text.** `reason` is served as written: a fixed sentence per rule,
   defined once in code; a judgment entry's yaml `reason`, written as a plain
   sentence; the district's coverage reason for `not_yet_collected`. `evidence` is
   never written to gold or served.
6. **Route.** `GET /api/v1/datasets/school_attendance_zones/school_status`, filters
   `district_code`, `school_code`, `zone_status`, `no_zone_category`, `format=json`
   or `csv`, static cache headers, meta rate limit.
7. **Lookups and MCP unchanged.** A lookup never identifies a school that has no
   zone, so the table has no natural slot there; no new MCP tool.
8. **Usage events.** The route is not counted, the same as `/coverage`.
9. **Denominator for "schools that have school zones".** `zoned` +
   `not_yet_collected` (2,070 on 2026-10-11, of which 1,907 zoned): schools with no
   zone by design are left out of both.
10. **One write path.** Built in the zones transform's `main()` from the same
    in-memory inputs as coverage; no separate script writes it into gold.
11. **No version bump.** `companion_files` and `limitations` sit outside
    `schema_hash`; the contract stays at 1.0.0.

On 2026-10-11 the table held 2,252 rows: 1,907 `zoned`, 182 `no_zone` (56 magnet
or choice, 45 charter, 31 alternative, 18 closed or consolidated, 13 residential or
treatment, 11 virtual, 4 pre-K only, 3 special education, 1 other) and 163
`not_yet_collected` (73 in `not_available` districts, 90 in `partial` ones).

How the judgment categories were drawn (reviewed against each school's, district's
or provider's own pages, 2026-10-11):

- **The category says why there is no zone.** A school students apply to or choose
  is `magnet_or_choice` whatever its theme, so the college and career academies
  and career-themed magnets are there, and `vocational` holds only schools NCES
  types as vocational (none today).
- **`charter` needs a charter in force**, by the State Charter Schools
  Commission's master list of state and locally approved charter schools
  (published by its Office of Charter School Compliance; the 2025-26 list prints
  system and school codes). Checked 2026-10-11 against the 2025-26 and 2026-27
  lists: every locally approved or conversion charter with a row here is
  `charter` or, for the two conversion charters (Walton High, Centennial
  Academy), `zoned`. Gwinnett School of Mathematics, Science and Technology
  (charter dropped in 2016) and International Studies Elementary Charter School
  (on neither list, despite its name) are `magnet_or_choice`. The NCES charter
  flag lags the list by a year or more, so a school that opens, moves authorizer
  or closes needs a judgment entry until NCES catches up.
- **A school on a treatment provider's campus is `residential_or_treatment`**, not
  `special_education` or `other` (Harpst Academy, Hillside Conant School, both
  Devereux Ackerman Academies).
- **A judgment entry can stand in for a rule entry** whose NCES flag is wrong for
  the school: drop `rule:`, give it a category, reason and evidence, and the
  seeder leaves it alone. Two cases: KIPP Soul Primary and KIPP Soul Academy
  (761/1419, 761/1422), charter schools that closed on 2026-06-30 and are still
  flagged charter in the SY 2025-26 snapshot.

## Known limitations

- Not an official enrollment determination; the lookup says so.
- **The school status table does not model partial zoning.** `zoned` means the
  school has at least one zone row, not that every grade it teaches is zoned. On
  2026-10-11, 3 of the 1,907 zoned schools lacked a zone for some K-12 grade of
  their span (measured by grade, as `check_expected_schools` does): Bethune Middle
  (624/0112, grades 5 and 6), Jasper Middle (712/0203, grade 5) and Dublin Middle
  (774/0102, grade 5), each in a `partial` district that publishes no zone for
  those grades. Compare a school's grades with its rows' `grade_low` and
  `grade_high` in `zones.parquet`, and read the district's coverage reason.
- **The school status table covers the 180 standard districts only.** State charter
  schools, state schools and RESAs have no rows, nor do schools that were not active
  in the SY 2025-26 NCES snapshot (unless their district lists them under
  `schools_since_snapshot`).
- **A rule entry's category is the rule's.** It reflects a flag in the NCES
  directory, which can be wrong or partial for a school: Cobb Horizon High
  (633/0808) and Haralson County Rebel Academy (671/0198) are `virtual` by rule and
  describe themselves as alternative programs. The published sentence attributes
  the label to NCES. To correct one, replace the rule entry with a judgment entry
  (see the school status decisions above).
- **Two consolidations rest on enrollment alone.** Social Circle Primary (786/0100)
  has no fall 2025 students and its grades moved to Social Circle Elementary, but
  no district announcement was found. Barton Chapel Elementary (721/2050) is
  closed only until its new building opens in fall 2028: revisit its entry then.
- District lines are TIGER/Line's, which can lag annexations. About 1.2 km² (66
  residents in 2020) that the City of Gainesville annexed since about 2022 lies in
  Hall County SD's TIGER 2025 outline. Under Georgia law, and in both districts'
  zone maps, it belongs to Gainesville City Schools, but neither district's zones
  here cover it. The TIGER line is kept, as the one consistent statewide district
  definition, and a lookup there answers `gap` with Hall's `gap_reason`. Revisit
  when a TIGER vintage catches up.
- NCES school points can be coarse (4-decimal rounding); test A exceptions record
  them.
- Effingham County's zones are rebuilt from the district's own maps (2022 elementary,
  2018-19 middle and high) plus its adopted 2026-27 deck, traced from screenshots:
  changed lines are placed to within about 12-40 m. Where an overview's numbered
  marker hides a changed line, the deck's zoomed per-area slide is traced if it
  shows the line (Springfield's Area #3, slide 30: GA 119 N north of Mock Rd);
  elsewhere, if no other school's map shows the area, the line is the marker's
  midline (a guess, recorded per slide); the remaining guesses holding 2020
  residents were checked against the zoomed slides covering them and agree. The
  county GIS layer used before 2026-09 reproduced the 2015-16 lines. Creekside ES
  (0391, opened 2026-08) is published from the deck (k-05, under
  `schools_since_snapshot`).
- Liberty County's elementary zones are the regional commission's Liberty/Schools
  layer redrawn 2026-06-10, which carries the 2024-25 rezoning and the adopted
  2026-27 one except the Taylors Creek to Frank Long move (Kelly Drive, Belmore;
  about 62 students): those two zones are `stale_known_changes`. Middle and high
  zones are still the 2019 lines; the 2026-27 Snelson-Golden to Midway Middle move
  (Tranquil South, about 48 students) is drawn nowhere published, so those two
  middle zones are `stale_known_changes`.
- Fort Benning: TIGER gives grades 9-12 of its two pieces to Chattahoochee and
  Muscogee as secondary-only districts, but the installation says on-post
  high-school students may attend Spencer, Chattahoochee County or Russell County
  (Alabama) High School. Chattahoochee's piece keeps its high school's zone,
  Muscogee's has none, and a lookup in either says so (`extension_note`).
- Gordon's 2025-26 road listing (the 2022-23 edition agrees) decides two areas the
  2020 map does not: Red Bud ES's Newtown area and its streets west of I-75 feed
  Ashworth MS / Gordon Central HS (about 1,180 residents in 2020), and the Danny
  Cir / Iracille Ln / Joan Ln / Sherry Ln / Hines Rd streets west of I-75 are Red
  Bud ES's (about 100). Elsewhere it is a test D copy; north of the Coosawattee its
  rebuild differs from the map for about 600 residents, but read road by road
  (2026-10-02) the listing agrees with the map there: Red Bud's sheet lists
  Nicklesville Rd (GA 136) only east of Hwy 225, in a note bronze does not keep, and
  three of Tolbert's roads there are spelt unlike TIGER.
  Rockdale's street table (SY2010 columns) remains a test D copy; it disagrees in
  downtown Conyers (Taylor, Veal, Huff, Loyd Sts: C.J. Hicks on the 2011 map and
  in SABS 2015-16, Pine Street in the table), a question for the district.
- Tier D/E districts publish only their single-school levels; elementary (and,
  where several schools share it, middle) answers `not_available` there.
- The schools dimension is the SY 2025-26 NCES snapshot. Schools opened since
  come from the fall enrollment files once those list them (the fall 2026 count
  lists the August 2026 openings named below) and, until then, from the GaDOE
  school registry (`SCHOOLS_ADDED` in
  `src/etl/education/build_dimensions.py`), and are zoned through
  `schools_since_snapshot`: name-only rows, so a lookup shows the school's name
  but no NCES id or address until the NCES directory is refreshed (Murphy MS,
  Langford-Tutt MS, Creekside ES and Seminole County MS, all opened August 2026;
  Crossroads ES, also opened then, is in the SY 2025-26 directory as a future
  school, with its NCES id and address but no grades). Everwood ES and the new
  Maxwell ES opened in fall 2025 and are active in the snapshot, but the NCES EDGE
  geocodes (2024-25) predate them, so they stay under `schools_since_snapshot` for
  their test-A point until EDGE catches up.
