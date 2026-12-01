# Education ETL — Domain Conventions

Education-specific conventions for `transform.py` scripts. These supplement the universal standards in the `data-cleaning-standards` skill.

---

## GOSA is now GOEWS

The `gosa` sub_topic's publisher, the Governor's Office of Student Achievement (GOSA), is now the **Governor's Office of Education and Workforce Strategy (GOEWS)**. Identifiers keep `gosa`: the sub_topic id, `src/etl/education/gosa/`, `data/bronze/education/gosa/`, topic ids, and "GOSA district/school code" as the name of the code system. The download page is https://goews.georgia.gov/dashboards-data-report-card/downloadable-data (`gosa.georgia.gov` redirects there); the files are still served from `https://download.gosa.ga.gov/`. Every `gosa` transform takes its contract `source` / `source_url` from `SOURCE_NAME` / `SOURCE_URL` in `src/etl/education/gosa/__init__.py`. In prose, name the current publisher GOEWS ("GOEWS, formerly GOSA" on first mention); statements about what GOSA published or suppressed in past files stay as written.

---

## Downloading GOSA and Georgia Insights bronze

Each sub_topic has one downloader, sharing `src/etl/education/_download.py`.
Guide: [`docs/source-checks.md`](../../../docs/source-checks.md), "Downloading".

- `uv run python -m src.etl.education.gosa.download [--plan]` reads the GOEWS
  download page and maps each file link for school years ending 2023 or later
  to its bronze directory and name (`RULES`). Bronze keeps this sub_topic's
  own names (`<stem>_<ending year>.<ext>`), not the publisher's. An UNMAPPED
  link exits 1: widen a rule (a renamed file) or add it to `NOT_HELD`.
- `uv run python -m src.etl.education.georgiainsights.download [--plan]`
  cannot read GaDOE's Data Downloads page (a Power BI table), so it asks the
  public file store for names it can predict (`FAMILIES`) and takes any other
  file by `--topic <dir> --url <link>` (`MANUAL`: the CCRPI indicator files,
  the Student Growth Model files, the disability enrollment report). Bronze
  keeps the publisher's names unchanged; the transforms parse them.
- Both are **immutable by default**: a held file whose publisher copy now
  differs is reported as `revised` and kept; `--replace-revised` takes the
  new copy. Both record every fetch or verification in a tracked
  `_fetch_log.json` beside the script and rewrite `_provenance.md` from it.
- A new topic in either sub_topic needs a `RULES` or `FAMILIES`/`MANUAL`
  entry; `tests/test_education_downloads.py` compares them with the bronze
  directories.

---

## Fact Table Key Columns

Education fact tables use these key columns (always in this order, before any topic-specific columns):

| Column | Type | Description |
|--------|------|-------------|
| `year` | `pl.Int32` | Ending calendar year (e.g., 2024 for "2023-2024") |
| `district_code` | `pl.Utf8` | GOSA district code (FK to districts dimension) |
| `school_code` | `pl.Utf8` | GOSA school code (FK to schools dimension) |

The `demographic` column (FK to global demographics dimension) follows geography keys when the topic has demographic breakdowns. See `data-cleaning-standards` skill for demographic rules.

**District-only topics still include `school_code`.** When bronze publishes only district and state-level rows (e.g., `salaries_and_benefits`), the fact table still emits a `school_code` column — always NULL — so every education fact table shares the same key-column shape. Add it via `pl.lit(None).cast(pl.Utf8).alias("school_code")` in each per-file transform before the final `.select(STANDARD_COLUMNS)`. Do not drop the column just because the topic has no school-level data.

---

## Detail Levels and Geography Nulling

Three detail levels: `"school"`, `"district"`, `"state"`.

| Detail Level | `district_code` | `school_code` |
|-------------|-----------------|----------------|
| `state` | NULL | NULL |
| `district` | value | NULL |
| `school` | value | value |

Sentinel strings from bronze (`"ALL"`, `"State of Georgia"`, `"Statewide"`, `"All Systems"`) must become NULL in gold.

```python
df = df.with_columns(
    pl.when(pl.col("detail_level") == "state").then(None)
    .otherwise(pl.col("district_code")).alias("district_code"),
    pl.when(pl.col("detail_level") != "school").then(None)
    .otherwise(pl.col("school_code")).alias("school_code"),
)
```

**Single-school charter district rows (GOSA topics).** GOEWS files often omit the
district row of a single-school charter (a 7-digit 782/783 district code), although
where one is published it equals its school row exactly. From 2018 on,
`src/etl/education/gosa/_charter_district_rows.py` copies the school rows to the
district level for such a charter (exactly one school in the schools dimension and
in that year's rows, no district row), records the copies on the manifest
(`record_derived`), and builds the topic's equality check. A topic uses it only
when every published pair agrees; 799 (state schools) and 891 (DJJ) are never
rebuilt.

---

## ID Column Formatting

- **District codes**: `.cast(pl.Utf8).str.zfill(3)` — pads 3-digit standard codes while preserving 7-digit charter codes, and also preserves the small allowlisted set of non-numeric pseudo-district codes (see below). **Never truncate** with `.str.slice(0, 3)`.
- **School codes**: `.cast(pl.Utf8).str.zfill(4)`

### Pseudo-district codes

A small set of non-numeric, non-3/7-digit district codes is allowlisted in `src/etl/education/build_dimensions.py` (`PSEUDO_DISTRICT_CODES`). Each must also have an entry in `HARDCODED_DISTRICTS` with an explicit `district_type`. Current members:

| Code | Name | `district_type` | Source topics |
| --- | --- | --- | --- |
| `RTC` | Residential Treatment Center | `state_special` | `ccrpi_content_mastery` (2015-2017), `ccrpi_graduation_rate` (2015-2018), `ccrpi_scoring_by_component` (2015-2017) |

The `state_special` type is reserved for these aggregated state-managed pseudo-districts.

---

## Dimension Tables

Education dimension tables are stored at `data/gold/education/_dimensions/`. These are built and maintained separately from topic fact tables.

### districts.parquet

| Column | Type | Description |
|--------|------|-------------|
| `district_code` | `pl.Utf8` | PK — 3-digit standard or 7-digit charter, zfill(3) |
| `district_name` | `pl.Utf8` | Title case |
| `district_census_id` | `pl.Utf8` | 5-digit Census school district code for cross-dataset linking (e.g., `00060`). Sourced via `src/utils/crosswalks.py`. NOT the 7-digit NCES LEA ID. |
| `district_type` | `pl.Utf8` | `standard`, `state_charter`, `commission_charter`, `state_school` (the 799-prefix Georgia state schools — Deaf/Blind), `state_agency` (state agencies that report education programs under a district code but are not schools — Depts. of Corrections `890`, Juvenile Justice `891`, Human Resources `892`, Labor `896`; no Census ID), `state_special` (pseudo-districts — see "Pseudo-district codes" above), `resa` (Regional Educational Service Agencies — service agencies in the 850–888 range; not Census-matchable districts, so `district_census_id` is NULL) |
| `county_fips` | `pl.Utf8` | 5-digit county FIPS (validated against the counties dim). Standard districts: their LEA county (NCES EDGE LEA geocode). Charters/state schools: only when all their CCD schools share one county. NULL for RESAs, state agencies, state_special, multi-county charters, and LEAs new since the EDGE year. |
| `street_address` / `city` / `zip` | `pl.Utf8` | District office physical address (CCD directory; `zip` stays a string). |
| `latitude` / `longitude` | `pl.Float64` | District office location (WGS84; NCES EDGE LEA geocode). |
| `active` | `pl.Boolean` | In the latest CCD LEA snapshot with open status (Open/New/Added/Changed agency/Reopened) → `true`; listed as Closed or Future, or absent → `false` (closed/historical), except CCD-out-of-scope types (`state_school`/`state_special`) where absence → NULL. |
| `directory_year` | `pl.Int32` | NCES school year (ending calendar year, 2026 = SY 2025-26) the directory attributes describe: the snapshot's for an LEA open in it, else the last year an NCES file listed it as operating (else listed it at all); NULL when no NCES file from SY 2003-04 on lists it. See "Building dimensions". |

Census ID matching uses `add_census_district_code()` from `src/utils/crosswalks.py`. Match rate should be >95%. Charter schools (7-digit codes) typically get null census IDs. Add unmatched districts to `DISTRICT_NAME_OVERRIDES` in `src/utils/crosswalks.py`.

**`nces_district_id` is intentionally not stored**: for Georgia it is just `"13" + district_census_id`, so it is derivable from what is already stored (the derivability note is in the districts contract's limitations).

### schools.parquet

| Column | Type | Description |
|--------|------|-------------|
| `district_code` | `pl.Utf8` | Composite PK part 1 / FK to districts dimension |
| `school_code` | `pl.Utf8` | Composite PK part 2 — 4-digit, zfill(4) |
| `school_name` | `pl.Utf8` | Title case |
| `school_level` | `pl.Utf8` | Enum `elementary`/`middle`/`high`/`k12`/`other` (fact-query filter). CCD `LEVEL` Elementary/Middle/High mapped directly; **k12 override** when the grade span covers ≤ grade 3 (incl. pk/k) through ≥ grade 11; all other CCD levels (Other, Prekindergarten, Ungraded, Adult Education, Secondary) → `other`; Not reported / Not applicable → NULL. |
| `grade_low` / `grade_high` | `pl.Utf8` | Grade span in canonical codes `pk`, `k`, `01`–`12` (same vocabulary as fact `grade_level`). |
| `county_fips` | `pl.Utf8` | 5-digit county FIPS of the school (NCES EDGE school geocode; validated against the counties dim). |
| `nces_school_id` | `pl.Utf8` | 12-digit NCES school id (`NCESSCH`) — federal link key. |
| `street_address` / `city` / `zip` / `phone` / `website` | `pl.Utf8` | Physical address + contacts (CCD directory; `website` ~43% populated). |
| `latitude` / `longitude` | `pl.Float64` | Point location (WGS84; NCES EDGE school geocode). |
| `locale` | `pl.Utf8` | Enum `city`/`suburb`/`town`/`rural` (fact-query filter). NCES urban-centric locale (EDGE school geocode) collapsed: 11–13 → city, 21–23 → suburb, 31–33 → town, 41–43 → rural. |
| `charter` | `pl.Boolean` | CCD charter flag (boolean by design — not a filter). |
| `active` | `pl.Boolean` | In the latest CCD snapshot with open status (Open/New/Added/Changed agency/Reopened) → `true`; closed-in-snapshot or absent → `false`; absent under `state_school`/`state_special` districts → NULL. |
| `directory_year` | `pl.Int32` | NCES school year (ending calendar year) the directory attributes describe: the snapshot's for a school open in it, else the last year an NCES file listed it as operating with a school level (else its last operating year, else the last year listed); NULL when no NCES file from SY 2003-04 on lists it (`nces_school_id` is NULL exactly then). |

**Note**: School codes are NOT globally unique — the same code (e.g., `0101`) can appear in multiple districts. The primary key is the `(district_code, school_code)` pair (district_code first — matches the dimension contract's `primaryKeyPosition` order and the on-disk parquet column order).

### Building dimensions

Run `uv run python -m src.etl.education.build_dimensions` to rebuild both tables from bronze data. The script scans all GOSA Era 3+ files (2011 onward), keeps the latest name per entity, applies title case, and adds census IDs for districts. It then joins the **NCES CCD directory snapshot** (`data/bronze/education/nces/ccd_directory/`, refreshed via `uv run python -m src.etl.education.nces.download`: the NCES CCD school and LEA directory files for `CCD_YEAR`, SY 2025-26, plus the NCES EDGE public school and LEA geocode files for `EDGE_YEAR`, 2024-25, which supply coordinates, county and locale) onto both dims: districts on `ST_LEAID == "GA-<district_code>"` (exact for all GA LEAs incl. RESAs and 7-digit charters — NOT `LEAID == "13"+census_id`, which is wrong for charters), schools on `ST_SCHID == "GA-<district_code>-<school_code>"`; EDGE joins on `NCESSCH` / `LEAID`, so a school or LEA new since the EDGE year keeps NULL coordinates, county and locale (logged). Codes are NCES's own (`LEVEL` text, `GSLO`/`GSHI`, `UPDATED_STATUS`, `CHARTER_TEXT`, EDGE `LOCALE`); a code outside the build's maps fails the build. Hard gates (snapshot only): every CCD entity must land in the dim, county FIPS must join the counties dim, derived enums must stay in vocabulary. **`active` comes from the snapshot alone; the directory attributes do not.** A row the snapshot does not list as operating (closed, historical, or listed as Closed) takes its **last-known attributes** from the NCES history in the same bronze dir (every school and LEA file from SY 2003-04, the first year with school rows in education gold, to the year before the snapshot, plus each year's EDGE geocodes from SY 2014-15; downloaded by the same script): all attributes from one year, the latest listing it as operating (for a school, preferring a year with a school level, since a closing school's last year often reports no grades), recorded in `directory_year`. The history is a lookup only: each era's state IDs are matched to GOSA keys (universe files' `STID`/`SEASCH` through SY 2013-14; `ST_LEAID`/`ST_SCHID` after, bare in 2014-15, `"<district>-<school>"` in 2015-16, `"GA-…"` since 2016-17), an unmatched historical row is ignored, a historical county FIPS outside the counties dim is NULLed, and urban-centric locale is taken only from SY 2006-07 on (earlier metro-centric codes do not map, so those years leave `locale` NULL). The universe files (through SY 2013-14) write street addresses and cities in capitals; the build re-cases each word to the spelling the later mixed-case NCES files use most often (`_nces_casing`: "MCEVER" -> "McEver", "NE" stays), else title case (`_recase`; ordinals, words with digits and vowelless two-letter initials are kept). Each year's match rate is written to the tracked `src/etl/education/nces_directory_matches.csv` on every build — review its diff. Rows no NCES file lists (mostly GOSA facility and program codes such as `80xx` central offices, and schools that closed before SY 2003-04) keep NULL attributes. Two tracked lists in `build_dimensions.py` come from the GaDOE Facilities Database (the state's registry of school codes): `SCHOOLS_ADDED` (schools opened since the name bronze, as name-only `active = false` rows, plus schools the NCES SY 2025-26 directory lists with status Future whose codes no bronze has yet; `DISTRICTS_ADDED` holds such schools' single-school charter districts, so the every-CCD-entity gate holds. The August 2026 openings and the three new charters left both lists when the fall 2026 enrollment files, fiscal year 2027, listed them: one school remains in `SCHOOLS_ADDED` and `DISTRICTS_ADDED` is empty) and `SCHOOL_NAME_OVERRIDES` (a code's current name where bronze still has an old one, e.g. Royston ES → South Franklin ES; under latest-name-only it relabels the code's earlier years too; served as written, not title-cased). Earlier names are kept in `former_names` (both dims, dim contracts 1.2.0, `join_projected: false`, names joined with "; ", most recent first), and MCP `resolve_entity` matches each, so an old name still finds the school. Districts carry only the name a `DISTRICT_NAME_RENAMES` entry replaced, or the container-prefixed name a charter district lost (below). Schools carry the name an override replaced (none where the override only repairs the same name), then every other bronze name the code had in any year (`add_school_former_names`), except the current name written another way (`same_school_name`: case and punctuation, a cut, abbreviations such as "Elem" or "Ms" expanded and filler words such as "county" dropped, or one name's words all in the other in order), a 2014-2015 Georgia Insights 15-character short name, an "Unknown School" placeholder, and a name another open school in the same district has now. A former name can be a code's earlier school, not only a rename (GaDOE reuses codes), so lookups call it "an earlier name published under the code". `DISTRICT_NAME_RENAMES` renames a single-school charter's district row together with its school (BIA Charter School, Jonquil Preparatory Academy). Every other charter district (782/783 codes) is served by its bare name: a latest bronze spelling with a container prefix ("State Specialty Schools II- The Anchor School", "State Charter Schools- ...", "Commission Charter Schools- ...") loses it (`_strip_charter_container_prefixes`, Shane, 2026-11-12), and the prefixed name goes to `former_names`; the 799 state schools keep "State Schools- ". Parent-coded 782/783 school rows are read for names only through 2017 (later HOPE files re-use those keys with late names), and the parent-coded keys themselves (`PARENT_CODED_SCHOOL_DUPLICATES`, all 24: 782/0108, 783/0103, 783/0210 and the 21 keys of the 2014-2017 Georgia Insights files) are left out of the schools dim: no fact uses them and their 7-digit twins (7820108/0108, ...) stay. The build fails if an added key (school or district) appears in bronze, a renamed or left-out key does not, or a left-out key lacks its 7-digit twin, so each entry is moved or dropped as bronze catches up. **Truncated school names are repaired in the build** (`repair_truncated_school_names`): GOSA's name fields cut at 35 or 75 characters (and the 2014-15 Georgia Insights short name at 15), so the latest-name rule can keep "Lakeview-Fort Oglethorpe High Schoo". A name is replaced only by a longer spelling of the same `(district_code, school_code)` that it is a case-insensitive prefix of (literally, or with punctuation ignored: "@" reads as "at", "&" as "and", and the longer spelling may add word breaks but never join two words), when the cut falls mid-word or at a field width (a spelling that only adds a legal-entity suffix such as ", Inc." or a bare "Etc" is refused); GOSA's spelling wins over the NCES CCD name, and the winner is title-cased like every other name. Every repair, and every apparent cut left alone for want of a full form, is written to the tracked `src/etl/education/school_name_repairs.csv` on each build — review its diff. **District names get the same repair** (`repair_truncated_district_names`, the same `repair_truncated_names` rule keyed by `district_code`): GOSA's district-name field cuts the charter "districts" at 35 characters too ("International Charter School Of Atl"). Candidates are the district's other bronze spellings only (`district_name_observations`; the NCES LEA names carry a "State Specialty Schools I-" prefix and their own 60-character cut, so they never extend a GOSA name); `HARDCODED_DISTRICTS` rows are never touched; the audit is `src/etl/education/district_name_repairs.csv`. Anything that matches bronze names to dim names (the educator-qualifications `SCHOOL_NAME_ALIASES` and district overrides in `gosa/_educator_lookups.py`) must target the repaired names.

### Notes

- Dimension tables store the **latest name only** (no year versioning, no slowly-changing dimensions).
- The global demographics dimension (`data/gold/_dimensions/demographics.parquet`) is defined in the root `CLAUDE.md` and built via `uv run python -m src.etl.build_demographics_dimension`.

---

## Gold Output Format

Education gold data is split by `detail_level` into separate fact files per year:

```
data/gold/education/
├── _dimensions/
│   ├── districts.parquet       # District dimension table
│   └── schools.parquet         # School dimension table
├── {topic}/
│   └── year=2024/
│       ├── schools.parquet     # School-level fact rows
│       ├── districts.parquet   # District aggregate fact rows
│       └── states.parquet      # State aggregate fact rows
```

The topic's documentation and machine-readable schema is the single git-tracked
ODCS contract at `contracts/education/{topic}.odcs.yaml` — emitted directly by
the transform (see **Data Contracts** below). It carries both the schema and the
human-facing fields (`title`/`summary` at the topic level, `label`/
`short_description` per column). There is no `_metadata.json` and no per-topic
gold `README.md` (retired — the contract is the one documentation artifact).

Note: The `_dimensions/` directory name uses a leading underscore to distinguish it from topic directories.

### Geometry topics and `_geometries/`

`education/school_zones/school_attendance_zones` is a **geometry topic**
(`kind: geometry` in `topic-status.yaml`): its gold is GeoParquet at the normal
topic path (`year=2027/zones.parquet`, plus `_zones_display.parquet`,
`_coverage.parquet` and the per-school `_school_status.parquet`), its contract carries `contract_kind: geometry`, and it has its
own `validate.py` instead of the generic validator. The fact registry never serves
it. `data/gold/education/_geometries/` holds the untracked reference layers the
zones are built against (TIGER school districts, 2020 tracts, 2020 blocks), built
by `src/etl/education/school_zones/build_geometry_layers.py`. Full guide:
[`docs/school-attendance-zones.md`](../../../docs/school-attendance-zones.md).

---

## Data Contracts

Each approved education topic has a git-tracked ODCS v3.1.0 data contract at `contracts/education/{topic}.odcs.yaml`. **The contract is emitted directly by the transform** — `write_data_dictionary()` projects the transform's in-code column declaration into the contract via `src/utils/contract_emitter.py`. There is no `_metadata.json` intermediary and no separate generate step. Each metric column's semantics are authored in the transform's column declaration via a per-column `"unit"` key (vocabulary: `count | proportion | ratio | score | rating | currency | percentile | rate_per_population | signed_count | signed_rate_per_population | rate_per_area | area`, with optional `value_min`/`value_max`; omit for unitless/exempt columns); the emitter projects it to a contract `unit` custom property and derives the range-check quality SQL from it (`proportion` → `[0, 1]`; `ratio`/`count`/`rate_per_population`/`rate_per_area`/`area` → `>= 0`; `score`/`rating`/`percentile` → `[value_min, value_max]` when bounds are given, percentile defaults 0–100; `currency` and the two signed units → no range check). The generic validator derives its entire per-topic config back from the contract (`src/utils/contract_reader.py`) — there are no per-topic `validate.py` files. Re-running the transform re-emits the contract; `scripts/generate_contracts.py` is a thin batch wrapper that re-runs every approved topic's transform. `scripts/check_contracts.py` is the CI gate: a fast lint + quality-`type` guard on every push (fact **and** dimension contracts), plus an opt-in nightly `contracts-s3` job that runs `datacontract test` against R2 gold via the S3-compatible API (schema + quality checks + check-count assertion).

The transform authors per column: `unit` (and optional `value_min`/`value_max`/`null_meaning`), plus the **key-metric** keys below. Everything else is **auto-derived** by the emitter — the row grain (native `primaryKey`/`primaryKeyPosition` + `dataGranularityDescription`), `limitations`/`null_semantics`, layout metadata, a deterministic `schema_hash`, `example_queries`, and the per-FK-column `foreign_keys` block — so there is no authoring burden for those. (`limitations`/`usage`/`example_queries` are overridable via `write_data_dictionary` kwargs only if the derived prose is insufficient.)

**Key-metric properties (per fact table).** Three properties make a table's headline metric machine-readable (full rules in `data-cleaning-standards` §4c):

- `"key_metric": True` — authored on **exactly one** column: the single metric most users want given the topic description (prefer a score/proportion over a count, the most granular over a derived category; rarely a count). The emitter **raises** unless exactly one is set on a table with metric columns, and also emits a schema-object `key_metric: <colname>` pointer. A categorical key metric (rare) needs `"key_metric_categorical": True`.
- `"metric_component": "numerator" | "denominator"` — authored on the count column(s) that compose the key metric when it is a rate/average (must be `unit: count`). Education conventions: an average's denominator is its N (`avg_score` → `num_tested`; `avg_scale_score` → `num_tested`; `sgp_median` → `num_received_sgp`); a rate's pair is its numerator + denominator (`graduation_rate` → `graduate_count` + `cohort_size`; `*_fte_rate` → `*_fte` + `total_fte`). A count, currency, or rating headline has no `metric_component`.
- `key_metric_grain_contributor` — **auto-derived** (no authoring): the grain columns that disaggregate the key metric (`demographic`, `test_component`, `grade_level`, `subject`, …) — i.e. grain minus `year` minus geography (`district_code`/`school_code`).
- **Withheld rates are never pooled back.** MCP `aggregate(weighted_rate)` and Data Talk give no pooled figure for a group whose every row carries both counts but a NULL rate (the publisher withheld every rate in it). Two topics hit this: `educator_qualifications_emergency_and_provisional_credentials` and `educator_qualifications_out_of_field_teachers` left-censor the rate below 10% beside published FTE counts. A group made only of censored rows gets no figure (Shane, 2026-10-30: kept, since it matches GOSA's own withholding); a group with any published rate pools as usual. No `pooled_min_count` is declared for education topics.
- **Metric-free tables.** A fact table whose outcome is a grain categorical may have no metric columns and no key metric (`scsc/state_charter_accountability_designations`: `area` × `designation`). Author no numeric column for it; the emitter still flags the grain categoricals (for `value_coverage`), but the registry serves them as non-contributors, so no served surface forces a single designation. Set `explorer: false` in `topic-status.yaml` (the Data Explorer charts a key metric).

**Dimension contracts.** The dimension tables now have contracts too, emitted by the dimension build scripts (same pattern): `contracts/education/_dimensions/{districts,schools}.odcs.yaml` and the global `contracts/_dimensions/demographics.odcs.yaml` (re-emit with `uv run python scripts/generate_dimension_contracts.py`). The **districts** dim declares the cross-dataset link key — `district_census_id` carries a `link_key` custom property (target `census.county_fips` via the Census crosswalk; NULL for charters/RESAs/state agencies). The **schools** dim declares the composite primary key `(district_code, school_code)`. The REST API (and MCP) derive their fact→dimension joins from these contracts (composite-aware) and expose every categorical column as an independent filter — no join keys or filter lists are hardcoded in the API. **A joined dimension's enum attributes are also filterable** (`demographic_category`, `district_type`, `school_level`, `locale`): an enum attribute on a dim contract auto-becomes a fact-query filter on every topic that joins it (resolved as a semi-join on the FK code column; composite-key tuple form for the schools dim — see the root `CLAUDE.md` "Dimension-attribute filters"). So declaring an `enum` on a new dimension attribute is the only step needed to make it filterable. The complement is `join_projected: false`: a per-property custom property that keeps an attribute out of fact-query **join output** (the CCD directory attributes all set it; they stay served by the dimension endpoints, and the enums stay filterable).

---

## Columns NOT Stored in Fact Tables

| Column | Reason |
|--------|--------|
| `school_year` | Derivable from `year` (year 2024 → "2023-2024") |
| `detail_level` | Implicit in filename (`schools.parquet`, `districts.parquet`, `states.parquet`) |
| `district_name` | Stored in districts dimension table |
| `school_name` | Stored in schools dimension table |
| `district_census_id` | Stored in districts dimension table |

---

## Geography Identifier

School districts use **GOSA district codes** (3-digit standard like `601`, or 7-digit for charters) as the natural key (`district_code`) in fact tables. The districts dimension table additionally carries the 5-digit Census school district code (`district_census_id`, e.g., `00060`) for cross-dataset linking. The NCES 7-digit LEA ID format (e.g., `1300120`) is not currently stored — add a separate column if it becomes needed.

---

## Percentage Scale Exceptions

These education-specific columns are NOT converted to 0-1 scale — they keep their natural scale and are annotated with the matching non-percentage `unit`:

- Score columns (SAT, ACT 1–36, CCRPI indicator scores 0–100) → `unit: score` (with `value_min`/`value_max` where known)
- Star ratings (FESR 1–5, CCRPI climate 1–5) → `unit: rating` (`value_min: 1`, `value_max: 5`)
- Percentile ranks (0–100 integers) → `unit: percentile` (defaults to 0–100)
- Money columns (salaries, revenue, expenditure) → `unit: currency` (no derived range check)
- Plain integer counts → `unit: count` (`>= 0`)

Per data-cleaning-standards §4a, percentage columns split into **bounded → `unit: proportion`** (must be 0–1, e.g. `graduation_rate`) and **ratio → `unit: ratio`** (divided by 100 but may exceed 1, e.g. `mobility_rate`, `participation_rate` in early years, `salaries_and_benefits.pct_*` against a chosen base). The transform authors this per column via a `"unit"` key in the column declaration (omit for exempt columns); the emitter writes it to the contract's `unit` custom property, and the generic validator reads it back from the contract to apply the right rule (`proportion`→bounded, `ratio`→ratio). There are no per-topic validator files.

---

## Cross-Topic Naming Conventions

Beyond the universal canonical vocabulary in `data-cleaning-standards` §16, these education-specific conventions apply across topics. The full rationale and the spelling-variant resolutions live in §16 — this list is a quick reference for education contributors.

| Concept | Canonical column / value | Notes |
| --- | --- | --- |
| Academic assessed content | `subject` | Used by Milestones EOC/EOG, GAA, SGM, AP, CCRPI content mastery, Lexile. Spelling variants (e.g., `us_history` vs `united_states_history`) resolve via `src/utils/subjects.py`. Curriculum-era distinctions (`algebra_i` vs `coordinate_algebra`; `geometry` vs `analytic_geometry`) stay distinct. |
| Non-academic test section | `test_component` | Reserved for SAT/ACT-style sections (`math`, `reading`, `evidence_based_reading_and_writing`, etc.). |
| Georgia state assessment program | `assessment_type` | Values: `crct`, `eoct`, `eog`, `eoc`, `eog_and_eoc_combined`. CRCT/EOCT are the pre-2015 program; EOG/EOC are the Milestones-era program. `eog_and_eoc_combined` is a 2016-2021 transitional reporting bucket. Each topic emits only the subset its bronze reports (e.g., `ccrpi_content_mastery` uses `{crct, eoct, eoc, eog}`; `georgia_milestones_end_of_grade` uses `{eoc, eog, eog_and_eoc_combined}`). |
| Academic grade | `grade_level` | String, zero-padded 2-char (`'01'`–`'12'`, `'k'`, `'pk'`). Aggregate row uses `'all'`. Normalize via `src/utils/grades.py`. Move grade out of `demographic` when the topic is grade-primary. |
| Race × gender cross-classification | `race` + `gender` columns | When a topic's bronze publishes a true cross-classification of race × gender (currently `enrollment_march_gender_race_ethnicity`, `enrollment_october_gender_race_ethnicity`), each axis becomes its own fact-table column rather than collapsing into `demographic`. `race` takes the canonical race demographic keys; `gender` takes `male` / `female`. The two-column shape is preserved because flattening would force fabrication of cells the source does not measure (e.g., race=asian × gender=female × economic=disadvantaged). Topics that publish a single demographic axis must continue to use only `demographic`. |
| CCRPI color flag | `ccrpi_flag` | Values `green`, `green_star`, `yellow`, `red`. No source-code values. Not every CCRPI topic emits `green_star`; each topic's contract `enum` enumerates the values it can publish. |
| CCRPI improvement target | `target` | Inside CCRPI topics only; no `ccrpi_` prefix. |
| SGP count | `num_received_sgp` | Not `n_received_sgp` or `number_received_sgp`. |
| Proficiency threshold suffix | `_or_above` | Not `_and_above`. |
| Rate metric suffix | `…_rate` only | No `_rate_pct` / `_pct` on a column already on 0–1 scale (e.g. `dropout_rate`, `graduation_rate`, `mobility_rate`). |
| Share-of-denominator prefix | `pct_of_<denominator>` | For share-of-denominator metrics on 0-1 scale (`pct_of_enrollment`, `pct_of_district_enrollment`, `pct_of_retained_cohort`, `pct_of_credential_type`). Not `*_share`. See data-cleaning-standards §16 "Share-of-denominator metric". |
| FESR FTE enrollment | `fte_enrollment` | `per_pupil_expenditure` (the FESR annual spending panel). |
| FESR per-pupil expenditure | `per_pupil_expenditure` | In the `per_pupil_expenditure` topic, plus `federal_per_pupil_expenditure`, `state_local_per_pupil_expenditure`. |
| FESR three-year CCRPI average | `ccrpi_three_year_avg` | `financial_efficiency_star_rating` (the annual `ccrpi_single_score` was dropped in the 2026-07 §2a restructure — redundant with `ccrpi_scoring_by_component`). |
| FESR star rating | `fesr_star_rating` | `financial_efficiency_star_rating` (report-year rating topic; district + school rows). |

### Grade-in-demographic policy

When grade is the **primary row axis** for a topic (one row per grade × geography × year), put grade in `grade_level` and drop `demographic` if all surviving rows would be `'all'`. When grade is **one slice among race/gender/economic demographic breakouts**, grade values may live in the `demographic` column — but the topic's transform docstring must explicitly state that decision and the rationale.

**Value-format note.** The two columns intentionally use different value vocabularies:

- `grade_level` uses canonical zero-padded codes per data-cleaning-standards §16: `'01'`–`'12'`, `'k'`, `'pk'`, `'all'`.
- The grade values inside `demographic` use the demographics dimension's long-form labels: `grade_1`–`grade_12`, `kindergarten`, `pre_kindergarten` (see `src/utils/demographics.py`).

This is intentional. The two columns belong to different conceptual axes — `grade_level` is the grade as a row partition; `demographic` is the demographic axis a row is keyed on. Analysts joining a grade-primary topic to a grade-in-demographic topic must translate between the two encodings explicitly (e.g., `grade_1` ↔ `'01'`, `kindergarten` ↔ `'k'`).
