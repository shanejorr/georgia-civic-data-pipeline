# Georgia Data — Agent Instructions

> `AGENTS.md` is a symlink to this file — edit `CLAUDE.md` only.

## Project Overview

Georgia Public Data Aggregation Platform — aggregates, cleans, and serves public data for Georgia (education, Census context, immigration, and health) via a REST API, MCP server, Data Explorer, and the Data Talk chatbot, with cross-dataset linking. **Health** (state, county and tract grain) serves 62 topics as of 2026-11-02, from Georgia DPH OASIS, CDC, CMS, HRSA, USDA and others; a few more (CMS facility quality, HRSA health center sites) are built but unapproved (catalog and plan: [`docs/health-data-sources.md`](docs/health-data-sources.md)).

**Public name & domain**: **Georgia Civic Data** at **[georgiacivicdata.org](https://georgiacivicdata.org)** (canonical). `georgiacivicdata.com` also registered.

**Scope: tabular and structured data.** This platform holds data that fits in tables,
including tables extracted from PDFs (e.g. the county jail HB 1105 reports).
Unstructured government documents (General Assembly bills, Supreme Court of Georgia
opinions, the Official Code of Georgia Annotated) and their metadata belong to the
organization's separate **Georgia Commons** product
([georgiacommons.org](https://georgiacommons.org)), not this repo. Site copy describing
what this platform holds must not imply it has documents.

## License

Code is **MIT** (`LICENSE`). Data and documentation (gold datasets, contracts,
docs, stories) are **CC BY 4.0**: credit "Georgia Civic Data
(georgiacivicdata.org)" and the original source; the license covers our
cleaning, standardization, compilation, and documentation, while source data
stays under its publisher's terms. Two constants state it everywhere and change
together: `src/api/data_license.py` (OpenAPI `info.license`, a
`Link: rel="license"` header on every API response, the REST root and
`/api/v1/datasets` `license` object, the MCP instructions, `list_datasets` and
usage resource, Data Talk's Excel About sheet and analysis scripts) and
`DATA_LICENSE` in `web/src/lib/site.ts` (footer credit bar, About `#license`,
the API page, `llms.txt` / `llms-full.txt`, the homepage Markdown, JSON-LD). A
new answer surface should carry it too.

## Product positioning lives in the org wiki

Marketing and positioning for this product are maintained in the Georgia Civic
Data organization wiki, at
`~/projects/_georgia-civic-data/knowledge/products/georgia-civic-data/` (a positioning
note and an engineering overview), not in this repo. `docs/app-description.md` is a stub pointing there. If a change
here alters what the product does or claims publicly (surfaces, grounding
guarantees, coverage), flag Shane so the wiki positioning note gets updated:
marketing agents work from the wiki and will not see an unflagged change.

## `docs/` vs `docs-temp/`

- `docs/` is **persistent** engineering reference. Other files may link to it freely.
  See `docs/CLAUDE.md` for the sorting rule.
- `docs-temp/` (repo root) is **temporary**: documents Shane reads once and then deletes.
  One-off prompts for coding agents (there is no separate `prompts/` folder), explainers
  about how something works, advice and recommendation write-ups, research reports. Files
  are added and removed constantly.
  It replaced the old `docs/notes/` folder.

Three rules for `docs-temp/`:

1. **Never link to or name a specific file in it** from code, scripts, tests, `docs/`,
   READMEs, or any `CLAUDE.md`, and never write anything that reads a file there. The
   contents do not persist. Referring to the folder itself is fine.
2. **Markdown is the default** for documents written into it, unless something else is
   asked for.
3. **If a document there proves durable, promote it** into `docs/` (or the org wiki) and
   delete the temp file. Promote, do not cite.

The folder carries its own `CLAUDE.md` with the full rules.



---

## Code Conventions

- Use **polars** over pandas for all ETL code; **pathlib** for file paths
- Column names: **snake_case** and descriptive; proper names: **title case**; sentences: **sentence case**
- **FIPS codes** for county identifiers; **Census GEOIDs** for tract-level data

---

## Data Hierarchy

Three levels: **main_topic** / **sub_topic** / **topic** (e.g., `education` / `gosa` / `act_scores`).

**Topic names are unique across all main_topics** (Shane, 2026-10-30): no two `topic-status.yaml`
entries, retired tombstones included, share the last part of the key, because one bare name must
mean one dataset everywhere it stands alone (gold and contract file names, MCP and Data Talk dataset
names, links, stories). Census PEP's births are `census/pep/estimated_births` because
`health/oasis/births` holds `births`. A test (`tests/test_topic_names_unique.py`),
`sync_topic_status.py`, `approve_topic.py` and a registry boot gate refuse a duplicate.

Key paths:
- Bronze: `data/bronze/{main_topic}/{sub_topic}/{topic}/`
- Gold: `data/gold/{main_topic}/{topic}/` (no sub_topic)
- ETL scripts: `src/etl/{main_topic}/{sub_topic}/{topic}/`

---

## School Attendance Zones (`school-zones/` + `education/school_zones`)

> **Built data: [`docs/school-attendance-zones.md`](docs/school-attendance-zones.md)** —
> data model, adapters, validation, refresh. **Research catalog:
> [`school-zones/README.md`](school-zones/README.md).**

School attendance-zone polygons (the catchments assigning an address to a specific
school — *not* district outer boundaries, which TIGER/Line provides) are now built
into gold as a **geometry topic**, `education/school_zones/school_attendance_zones`
(`kind: geometry` in `topic-status.yaml`): GeoParquet under
`data/gold/education/school_attendance_zones/year=2027/` (`zones.parquet` plus
`_zones_display.parquet`, `_coverage.parquet` and `_school_status.parquet`, a plain
table with one row per school of the 180 standard districts: `zone_status` `zoned`,
`no_zone` with a `no_zone_category` and `reason`, or `not_yet_collected`), contract
`contracts/education/school_attendance_zones.odcs.yaml` (`contract_kind: geometry`),
and its own validator (`validate.py` beside the transform; `scripts/validate_topic.py`
routes to it). The fact registry never serves a `kind: geometry` topic; reference
layers (TIGER districts, 2020 tracts and blocks) live in
`data/gold/education/_geometries/` and are hashed with the dimension baselines.

A second topic, `education/school_zones/school_attendance_zone_tracts`, is a
normal fact topic (school rows): per school zone, level and grade run, the 2020
tracts it covers with population and area shares (`explorer: false` keeps it out
of the Data Explorer). Its block-group sibling,
`education/school_zones/school_attendance_zone_block_groups` (FK to the global
`block_groups` dimension), carries population and 2020 household shares with the
same block assignment; `education/school_zones/school_zone_income` gives each
school zone's ACS 2020-2024 household income (all households only): a zone that
is its whole school district (or county) carries that district's (county's)
published figures, every other zone is rolled up from block groups through the
crosswalk (`estimate_source`): households, the key metric median household
income (interpolated from the zone's income brackets for block-group zones), and
mean household income, with margins of error, plus `pct_level_households_overcounted`
(contract 1.1.0: the share of a district level's summed households its zones count
twice, split-grade schools; see the doc's sections); and
`education/school_zones/school_zone_population` gives each zone's ACS 2020-2024
population, all ages and 5-17 (`age_bracket`), with density per square mile of
land (`rate_per_area`) and land area (`area`), by the same whole-district/county
rule and block-group roll-up (key metric `num_population`; `pct_level_overcounted`, contract 1.1.0, is the share of a district level's summed people its zones count twice, split-grade schools; land area is a plain
column, not a `metric_component`; the pooled density is its `usage` formula and a `pooled_rates` declaration, which Data Talk computes for several zones). **Serving:** `src/api/routers/school_zones.py`: two geometry datasets in the
catalog (`kind: geometry`), `/api/v1/datasets/school_attendance_zones` (schema, `/rows`,
`/contract`, `/coverage`, `/school_status`, `/attendance_rules`) and
`/api/v1/datasets/school_district_boundaries` (schema, `/rows`), and GET/POST
`/api/v1/locate` (a point, address or tract to its county, 2020 tract and block group,
district and zones), over an in-memory STRtree index (`src/api/school_zones_index.py`, ~345 MB resident),
and the MCP tool `lookup_school_zone` (a lookup, or the attendance rules with `attendance_rules=true`), all registered only when the zones topic is
approved or named in `PREVIEW_UNAPPROVED_TOPICS` (staging only; refused in
production). Addresses are POST-only, geocoded by the U.S. Census Geocoder, and
never logged, cached or recorded; `/locate` responses are `no-store`.

**Attendance rules** (`/attendance_rules?lang=en|es`, the MCP tool
`lookup_school_zone` called with `attendance_rules=true` and no place, the MCP
resources `georgia-data://school-attendance-rules/{en,es}`, and the website page
`/stories/school-attendance-rules`): a short, sourced, plain-language summary of who
draws zones in Georgia and the 16 main ways a student attends a public school other
than the zoned one. It is authored prose, not data, in no contract and no gold file:
`src/api/school_attendance_rules.yaml` (English and Spanish side by side) is the
single source of truth, loaded and validated by `src/api/school_attendance_rules.py`.
Point and address lookups and `/schema` carry `assignment_note` (a zone is the
default assignment, not the only option). A change to an entry's English must change
its Spanish in the same commit; review the file after each legislative session
(`docs/school-attendance-zones.md`, "Keeping the attendance rules current"). A summary
of the law, not government documents: those belong to Georgia Commons.

Collection runs tier by tier; each district's status is the dated `collection`
object in `school-zones/school-zone-findings.jsonl` (`school-zones/record_collection.py`
writes it from the gold coverage table). Things to know:

- **Everything a zone depends on is tracked beside the transform** — `sources.yaml`
  (one entry per district: terms, adapters, verbatim URLs, expected schools),
  `aliases.yaml`, `exclusions.yaml`, `school_exceptions.yaml`, `params/`, and the
  generated `fetch_log.yaml`. Never edit gold or the schools dimension to make a
  check pass. `exclusions.yaml` is also what `/school_status` publishes: a judgment
  entry (no `rule:`) needs a `category:` from the closed enum and a `reason:` that is
  one plain public sentence, served as written; research notes go in `evidence:`,
  which is never written to gold or served.
- **The research catalog is generated, never hand-edited.** `uv run python
  school-zones/build_doc.py` rebuilds it from the JSONL, copying every URL verbatim.
- **Keep it free of personal contact data and home addresses.** The generator
  refuses to write a document containing any email or phone number — don't defeat
  that gate. Bronze keeps only redacted extracts of sources that mix zone data with
  personal data; student-location layers are never queried.
- **Fetching is read-only and paced** (1 request/second/host, cached in bronze).
  Never bypass logins, CAPTCHAs, tokens or bot walls.

Re-running the research sweep or any multi-agent digitizing: keep `concurrency: 4`.
The default `pipeline()` cap of 10 is CPU-sized, but these agents are memory-bound
and OOM-killed the session at 10.8 GB.

---

## Key Commands

```bash
uv sync                                          # Install dependencies
uv run pytest                                    # Offline Python suite
uv run pytest -n 2 --dist=loadfile                 # Same suite, two workers
uv run pytest --run-data                          # Also run hydrated bronze/gold checks
uv run ruff check src/                           # Lint
uv run ruff format src/                          # Format
uv run python -m src.etl.{main_topic}.{sub_topic}.{topic}.transform   # Run transform (self-validates)
uv run python scripts/validate_topic.py {main_topic} {topic}          # Re-run the generic validator
uv run python scripts/check_bronze_freshness.py {main} {sub} {topic}  # Bronze checksum + unanalyzed-file gate (a derived topic is checked against its transform's BRONZE_DIR)
uv run python scripts/check_referential_integrity.py [--all]          # Fact->dimension FK sweep
uv run python scripts/check_approved_topics.py   # Detect drift in approved gold + dimension baselines
uv run python scripts/generate_contracts.py      # (Re)generate ODCS contracts for approved topics
uv run python scripts/generate_dimension_contracts.py  # (Re)emit the 8 dimension contracts
uv run python scripts/check_contracts.py         # Contract CI gate (add --s3-test for R2 conformance)
uv run python scripts/usage_report.py            # Monthly answer-event counts (--tokens, --export, --verify)
uv run python -m src.source_checks run --dry-run [--all | {main}/{sub}]  # Is a source still current? Print only
uv run python -m src.source_checks validate      # Registry lint: every live topic has one source, every probe a baseline
scripts/refresh_source.sh {main}/{sub}           # Headless /refresh-source (Opus 5.5, extra-high effort) -> PR into staging
uv run python scripts/build_search_index.py --publish  # Re-embed changed search text, copy to R2, update src/search/index.lock.json
uv run python -m evals.search.run --variants legacy,lexical,hybrid --split dev  # Dataset-search retrieval eval (real Voyage, cached)
uv tool install 'datacontract-cli[all]'          # Install the datacontract CLI
```

**Before adding, changing or removing tests anywhere in this repo, read and
follow [`tests/CLAUDE.md`](tests/CLAUDE.md).** Read it once: guidance already loaded
through its `tests/AGENTS.md` symlink satisfies this requirement. Search existing
coverage and shared fixtures first; extend the appropriate suite and reuse its
helpers when possible.
Add cases for distinct behavior or failure modes, parameterize input variants,
and consolidate duplicate checks. The guide defines test locations, fixture
isolation, mocking, local-data checks and frontend/Stories commands.

**Object store (Cloudflare R2)**: gold/bronze live in R2 (S3-compatible). Access via the `rclone` remote `r2:` or `aws s3 … --endpoint-url https://$R2_ACCOUNT_ID.r2.cloudflarestorage.com`. Creds: `R2_ACCOUNT_ID` / `R2_ACCESS_KEY_ID` / `R2_SECRET_ACCESS_KEY`.

---

## ETL Architecture

> **Code-level ETL guide: [`src/etl/CLAUDE.md`](src/etl/CLAUDE.md)** — the
> `transform.py` pipeline shape, shared `src/utils/` toolkit, and the manifest.
> Domain conventions: [`src/etl/education/CLAUDE.md`](src/etl/education/CLAUDE.md).
> This section covers the **workflow/skills** layer.

### Cardinal Rule

**Never edit gold data directly.** All changes must go through the topic's `transform.py`. After every edit, re-run both transform and validation.

Data quality always takes priority over code quality.

### Bronze-to-Gold Workflow

| Step | Skill / Tool | What it does |
|------|-------------|--------------|
| 1 | `/bronze-data-structure` | Analyze bronze files; produce `bronze-data-structure.md` (incl. provenance + checksums) |
| 2 | `/transform-topic` | Author + run `transform.py` — emits gold Parquet, the ODCS contract, the manifest, and **validates itself** (generic contract-driven validator; no per-topic validate.py) |
| 3a | `/data-review-claude` | Value-level accuracy review (judgment layer over the validator); produces `data-review-claude.md` |
| 3b | `data-review-codex` | Independent Codex review; produces `data-review-codex.md`. See [docs/codex-review-contract.md](docs/codex-review-contract.md) |
| 4 (user) | `/approve-topic` | Flip `approved: true`; capture gold + dimension hash baselines (requires fresh passing validation) |

**Orchestrators:** `/full-pipeline` (steps 1-gate + 2–3 + fix-from-reviews when needed), `/batch-pipeline` (parallel non-prompting batches of full-pipeline).

**Blocking integrity checks** — halt with a clear message instead of warning:
- Stale bronze checksums or **unanalyzed bronze files** (`scripts/check_bronze_freshness.py`; `--allow-stale-bronze` overrides staleness only, never unanalyzed files)
- Any categorical with `unmapped_count > 0` in `_transform_manifest.json`
- Any failing validation check — the transform exits non-zero (schema↔contract↔parquet, units/scale, grain uniqueness, contract quality SQL, FK integrity, vocabulary, geography nulling, disclosure control)
- Missing/stale manifest or `_validation.json` at data-review time; unacknowledged read-loss events

**Other skills:** `/pipeline-status`, `/review-transform`, `/fix-from-reviews`, `/next-topic`, and the two source-check skills below (`/check-sources`, `/refresh-source`).

### Keeping sources current (`src/source_checks/`)

> **Full guide: [`docs/source-checks.md`](docs/source-checks.md).**

Every upstream source is checked once a month, read-only. A registry
(`src/source_checks/sources/*.yaml`, one entry per source group, usually a
`{main_topic}/{sub_topic}`) gives each source a day of the month and its
**probes**: small deterministic fingerprints of the publisher's pages, files
and APIs (a page's file links, a file's `Last-Modified`, an API's modified
date, whether next year's file exists yet). A daily Railway cron service
(`source-checks`, production only, declared in `.railway/railway.ts`) runs the
sources due that day, compares each probe with the fingerprint committed in
`src/source_checks/baselines/` when the data was last ingested, has Claude
Sonnet read the landing page beside the held years (it explains a finding and
can raise one; it never clears one, has no tools, and its text is defanged),
and opens a GitHub issue (label `source-check`) for new data, a revised file,
a moved source, or a check that failed twice. Its schedule state lives in the
body of one status issue. It downloads no bronze and holds no R2 or deploy
credentials.

The refresh is started by a person: `scripts/refresh_source.sh <source>` on
a Linux server or a Mac runs `/refresh-source` (downloads the new bronze, re-runs
the affected transforms and both data reviews on a `data-refresh/...` branch
in a worktree, updates the source's baseline, opens a pull request into
`staging`; it never approves, publishes or merges). `/check-sources` looks
into a moved, failed or needs-a-look finding and maintains the registry.

Rules when touching this:

- **Every live topic belongs to exactly one source** (`validate` and
  `tests/test_source_checks.py`), so a new sub_topic needs a registry entry
  and a baseline in the same change. `education/school_zones` is excluded
  (its own collection process).
- **A baseline says what bronze holds.** `snapshot` rewrites it from live
  readings, so run it only after an ingestion or to accept a change that
  does not matter; never to silence a finding while the old data is held.
- **Manners:** only a source's landing page, the URLs its download script
  uses and public metadata endpoints; one request a second per host; never
  past a 401/403, CAPTCHA or login; never list or crawl a file store.
- GOSA and Georgia Insights have downloaders now
  (`src/etl/education/{gosa,georgiainsights}/download.py`): bronze is
  immutable by default (a reissued file is reported, replaced only with
  `--replace-revised`), each keeps a tracked `_fetch_log.json`, and Georgia
  Insights can only fetch files whose names it can predict (the rest by
  `--url`, because GaDOE's download page is a Power BI table).

**"Next topic" semantics.** When no topic is named, invoke `/next-topic` — it picks the first unapproved, non-retired topic alphabetically whose bronze has `bronze-data-structure.md` but no `transform.py` yet (topics awaiting approval are surfaced separately, not re-run; `retired: true` tombstones are never candidates). Pass `--dry-run` to preview.

**Maintenance:** `uv run python scripts/sync_topic_status.py` adds new bronze topics to the tracker (idempotent).

### Gold output + transform manifest

Fact tables are year-partitioned Parquet under `data/gold/{main_topic}/{topic}/`; dimensions are single non-partitioned Parquet under `data/gold/_dimensions/` (global) and `data/gold/{main_topic}/_dimensions/` (domain). Each `transform.py` emits `_transform_manifest.json` (categorical recode maps, per-year counts, metric summaries) that `/data-review-claude` reads for 100% categorical verification. Full mechanics: [`src/etl/CLAUDE.md`](src/etl/CLAUDE.md).

### Topic Approval Tracker

`topic-status.yaml` records approval state. Workflow:
1. Run `/full-pipeline <main_topic> <sub_topic> <topic>`.
2. Review gold parquet + the data-review reports.
3. Run `/approve-topic <main_topic> <sub_topic> <topic>` → flips `approved: true`, captures `approved_gold_sha256`.
4. Rebuild the dataset-search index (`uv run python scripts/build_search_index.py --publish`, commit the lockfile): a served topic missing from it is found by keyword only, and `tests/test_search_aliases.py` fails until it is rebuilt.

**Retired-id tombstones (`retired: true`).** A bronze dir whose topic id was retired but whose files still feed derived split siblings (e.g. `certified_personnel` → the three `certified_personnel_*` topics) keeps an `approved: false, retired: true` entry. The entry's *presence* stops `sync_topic_status.py` from re-adding the id (sync only adds missing ids and round-trips existing entries, so the flag survives), and `/next-topic` skips `retired: true` entries. Never delete a tombstone entry; each retained bronze doc's banner names its successors. `enrollment_by_subgroup_programs` (a bronze-only shared source that never had its own gold) uses the same flag. `immigration/deportation_data/ice_arrests_with_detention_stays` is a merge tombstone: merged into `ice_arrests` 2026-09-22, its bronze dir now feeds the successor.

**Shared-bronze topics (`bronze:`).** A topic with no bronze directory of its own (it reads a shared one, such as a tombstone above) lists the directories it reads in a `bronze:` field on its entry, e.g. `bronze: [education/gosa/certified_personnel]`; when present it is the complete list. `scripts/check_bronze_freshness.py` checks every listed directory, and `/next-topic`, `/pipeline-status`, `/batch-pipeline` and the transform and review skills resolve bronze the same way, through `src/utils/bronze_dirs.py` (`uv run python -m src.utils.bronze_dirs {main} {sub} {topic}` prints them). `sync_topic_status.py` only adds entries for bronze directories, so add a shared-bronze topic's entry by hand, with its `bronze:` field, before its first pipeline run.

**Drift detection.** `scripts/check_approved_topics.py` re-hashes approved gold **and the dimension baselines** and reports changes. `/pipeline-status` runs it (CI cannot — parquet is not in git). After a dimension rebuild, also run `scripts/check_referential_integrity.py`.

---

## Gold Data Model

Star schema: lean fact tables (keys + metrics) + shared dimension tables. Full spec in `data-cleaning-standards` skill.

- Fact tables contain only `year`, geography FKs, `demographic` (if applicable), categoricals, and metrics — no names or labels.
- **One measure family per fact table.** Every metric column must be the topic's key metric, one of its `metric_component` counts, in its subset hierarchy, or a same-event variant. Metrics measuring a *different event* split into separate topics, even at identical grain — same grain is necessary but never sufficient to share a table. Signal: if the `key_metric` choice between two candidates feels arbitrary, the topic holds two families. Full rule + litmus tests: `data-cleaning-standards` §2a.
- **Natural keys only** — no surrogate integer keys. Fact tables join to dimensions on the natural key.
- **Demographic groups can overlap across or within categories.** Prefer disjoint groups, but declare source-published nested groups with `non_additive` (e.g. `active_duty` within `military_connected`). Use the published `all` total when available; never add it to its subgroups. Counts reconcile only when groups are complete, disjoint, and available; subgroup rates generally do not add. Never combine the split `asian` / `pacific_islander` pair with `asian_pacific_islander` for the same population and period; a topic may change conventions between years. See [MCP dataset queries](docs/mcp-queries.md).

---

## Data Contracts

Each approved topic has a git-tracked **ODCS v3.2.0** contract at `contracts/{main_topic}/{topic}.odcs.yaml` — the single machine-readable schema artifact consumed by the API, the generic validator (which derives its entire per-topic config from it — see `src/utils/contract_reader.py`), the MCP server, and Data Talk (whose catalog digest + planner dataset enum are built from the same registry at boot). See [docs/contract-creation.md](docs/contract-creation.md) for how contracts are emitted.

**Emitted by the transform.** `write_data_dictionary()` (`src/utils/metadata.py`) → `src/utils/contract_emitter.py`. No `_metadata.json`. Re-running the transform re-emits the contract.

**Per-column `unit`.** Each metric column declares `unit`: `count | proportion | ratio | score | rating | currency | percentile | rate_per_population | signed_count | signed_rate_per_population | rate_per_area | area` (with optional `value_min`/`value_max`; omit for exempt columns). Range checks auto-derive: `proportion` → `[0,1]`; `ratio`/`count`/`rate_per_population`/`rate_per_area`/`area` → `≥ 0`; `score`/`rating`/`percentile` → `[value_min, value_max]`; the two signed units → none. `rate_per_population` is a population-scaled rate (deaths per 100,000, cases per 1,000) — unlike `ratio` it is not a rescaled 0-100 percentage, so it is exempt from the percentage-scale check; the per-N factor lives in the column name, not the unit, and the name must spell it (`_per_1k` / `_per_1000` -> 1,000, `_per_10k`, `_per_100k` / `_per_100000` -> 100,000, also mid-name: `er_visits_per_1000_beneficiaries`): `src/utils/rate_scale.py` reads it there for every pooled figure and the Data Talk Poisson fit, and the emitter refuses a per-population rate whose name spells none (or a `proportion`/`ratio` that spells one; their scale is 1). `signed_count` / `signed_rate_per_population` are the same classes for net flows that are legitimately negative (net international migration and its per-1,000 rate): no lower bound, a signed count may still carry `metric_component`, the signed rate shares the percentage-scale exemption, and the Data Explorer gives them a `[auto, auto]` y-axis. `rate_per_area` is a quantity per unit of land area (people per square mile; the per-area factor in the column name, as for `rate_per_population`) and `area` a land area (square miles): both `≥ 0`, neither a percentage unit nor a count (so no `metric_component`; a topic publishing both gives its pooled-density formula in `usage` and declares it with `pooled_rates`, below), `[0, auto]` y-axis; the MCP rate advisories treat `rate_per_area` as a rate.

**Per-column key metric.** Every fact table declares its headline metric: **exactly one** column sets `"key_metric": True` (the single metric most users want — a score/proportion over a count, the most granular over a derived category; the emitter raises otherwise, and also emits a schema-object `key_metric: <colname>` pointer). The count column(s) composing a rate/average key metric set `"metric_component": "numerator"|"denominator"` (`unit: count`). See data-cleaning-standards §4c. **These are served, not contract-only:** the schema endpoint (`/api/v1/datasets/{name}`) and MCP `describe_dataset` expose the topic-level `key_metric` + per-column `key_metric_grain_contributor` / `metric_component`, and MCP `query_dataset`/`aggregate` flag the headline column with `is_key_metric`. **A metric-free fact table** (no metric columns, its outcome a grain categorical: `education/scsc/state_charter_accountability_designations`, one row per school, year, `area` and `designation`) declares no key metric; the registry then serves no key-metric grain contributors, so `recommended_query` and Data Talk pin nothing and consumers count rows (`aggregate(agg='count', group_by=[...])`).

**Auto-derived fields (no authoring needed).** The emitter auto-derives: row grain (`primaryKey`/`primaryKeyPosition`), the key metric's `key_metric_grain_contributor` flags (grain − year − geography), `limitations`, `schema_hash`, `example_queries`, `foreign_keys` block, layout properties, and per-column `value_coverage` (per-enum-value `{value, first_year, last_year, rows}`, plus `missing_years` for holes inside the span, on every grain-contributor categorical and on the demographic FK when it has a total, counted where the key metric is non-null; a has-total column also gets `total_row_years`, the years its total has rows at all — data-derived like `available_years`, outside `schema_hash`; it grounds MCP/Data Talk `recommended_query` pins so an era-bound value is never suggested, and an era-bound total never pinned, for a year it doesn't cover). Override `limitations`/`usage`/`example_queries` via kwargs only when the derived prose is insufficient.

**Author-declared additivity + value implications (`non_additive`, `value_implications`).** Two optional `write_data_dictionary()` kwargs, emitted as schema custom properties outside `schema_hash` (no version bump), parsed by the registry into `TopicSpec.non_additive` / `.value_implications`, and served on the REST schema endpoint + MCP `describe_dataset`. `non_additive=[{"column", "reason", "metrics"?, "values"?}]` declares a grain column whose rows overlap, so a count summed across two or more of its values is not a total (H-1B secondary-worksite county rows, detainer `offense_group` and `month`, the `citizenship_status` hierarchy, `race_iteration`, school rows of the certified-personnel topics, …); `metrics` scopes it to some count columns, `values` to some enum values, `"overlap_share": "<proportion metric>"` names the column that measures the overlap (each row's group share of summed members counted more than once, 0 where none: the two school-zone topics' `pct_level_overcounted` (people) and `pct_level_households_overcounted` (households), both from `_zone_rollup.level_overcount`, so consumers state the overlap, and refuse a sum or pooled figure, exactly where the data shows it; MCP `aggregate` measures it per group as `double_counted_share`, weighted by the summed metric, and drops the flag where it is 0; Data Talk's narrator line names the declaration's metric, never a hardcoded noun), and `"conditional": true` says only some combinations of its rows overlap and no row shows which (no served contract declares it since 2026-10-08, when School Zone Income's split-grade overlap got its measured share: MCP flags a sum across it "MAY NOT BE A TOTAL", Data Talk never states that overlap as a fact about the rows shown); a metric-column entry `{"column", "reason", "with"}` declares metric columns never added to each other (private + public coverage). MCP `aggregate` returns a SUM across one but flags it (leading `non_additive_sum` advisory + top-level `non_additive`); Data Talk never sums across one (the rollup is split per value or moved to the published total) and tells the narrator why; Data Explorer notes a breakdown by one. `value_implications=[{"when": {col: [values]}, "implies": {col: value}, "excludes"?: {col: [values]}, "reason"}]` says a value implies another column's value (born in Puerto Rico -> `citizenship_status` native, never noncitizen): Data Talk answers a named implied value from the total and explains a named excluded one as an impossible combination. Shared census declarations live in `src/etl/census/acs/_nativity.py` / `_acs.py`. A third optional kwarg, `year_meaning="..."`, is a sentence for a topic whose `year` labels something other than when its figures were measured (the school-zone income and population topics: `year` 2027 is the 2026-27 zones' school year, the figures ACS 2020-2024); same treatment (schema custom property outside `schema_hash`, `TopicSpec.year_meaning`, REST + MCP `describe_dataset`), and Data Talk's narrator gets a `year_meaning:` line so it never writes "in 2027" for those figures; Data Explorer shows it as an "About the year" chart note. The two zone crosswalks declare it too (2020 Census figures keyed to 2027).

**Partitions (`partitions`).** An optional `write_data_dictionary()` kwarg, a schema custom property outside `schema_hash` (no version bump; not the storage `partition_columns`): `partitions=[{"column", "share", "reason"}]` says a grain categorical with **no total** has none because its values partition the whole: they never overlap and together are every member, so within one group of the other grain columns the `share` metric (a `proportion`) adds up to 1 across them (Shane, 2026-10-30; the three OASIS payer topics, `_payer.payer_partition`, whose `payer` has no `all` row). The emitter refuses a column that is not an enum grain categorical, one with a total, a share that is not a proportion, and a `non_additive` entry on the same column that says its rows overlap (unscoped, `values`-scoped, or scoped to the share's numerator; one scoped to the repeated whole, `<count>_all_payers`, is fine), and derives a `<column>_shares_add_up_to_one` check (per group, tolerance 1e-6) unless the topic authors one by that name (`_payer` does). Parsed into `TopicSpec.partitions` (`spec.partition(col)`; such a column is not in `nonaggregable_grain_contributors`) and served on the REST schema endpoint + MCP `describe_dataset`; its filter descriptor has `requires_single_value: false`. Consumers show every value side by side instead of forcing one: the Data Explorer charts each value as its own series by default (narrowable to one), MCP `recommended_query` pins none (`partitions` key; advisories `partition_of_total` on rows spanning it, `partition_share_sum` on an avg/sum of the share across it), and Data Talk returns the full mix when no value is named (a named value still filters; an aggregate is split per value; the narrator gets a `partition:` line; the statistical analysis, which tests one share, pins the default and says so).

**Pooled rates (`pooled_rates`).** An optional `write_data_dictionary()` kwarg, a schema custom property outside `schema_hash` like `year_meaning`: `pooled_rates=[{"column", "numerator", "denominator"}]` says the rate metric `column` is numerator / denominator on every row (times its per-N scale), so several rows pool as `scale * SUM(numerator) / SUM(denominator)`, never an average of the rows' rates (School Zone Population: `population_per_sq_mi` = `num_population` / `land_area_sq_mi`, scale 1; a death rate per 100,000 pools as `100000 * SUM(deaths) / SUM(population)`). It is the twin of the key metric's `metric_component` pair for a rate whose denominator is not a count (an `area` is never a `metric_component`) or that is not the key metric; the emitter checks the units (numerator `count`/`signed_count`/`currency`, denominator `count`/`area`). Parsed into `TopicSpec.pooled_rates`, served on the REST schema endpoint + MCP `describe_dataset` (each entry plus its `scale`); MCP `aggregate(agg='weighted_rate', metric=<column>)` computes it over the rows carrying both parts, and Data Talk gives the pooled figure when a question names the rate across several places (pooled across places, split by every other grain column, never across zone levels or age brackets, and never across zones the data shows sharing homes: a group whose `double_counted_share` exceeds `additivity.OVERLAP_MAX`, 1%, gets no figure and the narrator says why). The card shows the pooled figure above the table, and the table's default columns include any metric the question names (the density). **The scale is one source of truth:** `TopicSpec.rate_scale(column)` (`src/utils/rate_scale.py`, from the column name and unit; `proportion`/`ratio`/`rate_per_area` 1) is applied by every weighted rate, the `pooled_rates` path and the key metric's `metric_component` path alike (a rate per 1,000 pooled without it came back 1,000 times too small: Net International Migration, fixed 2026-10-28), and is the Data Talk Poisson fit's `per`; a rate whose scale cannot be told is refused (`WEIGHTED_RATE_UNAVAILABLE`, `reason: rate_scale_unknown`), never pooled at scale 1. `tests/test_rate_scale.py` checks every committed contract, and `tests/test_rate_scale_gold.py` (local gold only) that each served pooled rate is `scale * numerator / denominator` row by row.

**Withheld rates are never rebuilt by pooling (`pooled_min_count`).** A publisher can withhold a rate while publishing both of its parts (OASIS withholds a rate or percent on 1-4 events and shows the count and the population), and a pooled figure over such rows would turn the withheld rate back into a number. Two rules, applied by MCP `aggregate(agg='weighted_rate')` on either pair and followed by Data Talk: (1) the optional `write_data_dictionary()` kwarg `pooled_min_count={"count": 5, "reason": "..."}` (a schema custom property outside `schema_hash`, no version bump; `TopicSpec.pooled_min_count`, served on the REST schema endpoint + MCP `describe_dataset`, `null` when undeclared) gives a group whose summed numerator is above 0 and below `count` no figure; a pooled 0 stays 0 unless `null_semantics.zero_is_real` is false. It covers the key metric's `metric_component` pair and every `pooled_rates` entry; the emitter requires a positive int, a reason sentence, a pooled figure and event-count numerators (`unit: count`). (2) With no declaration, a group whose every pooled row publishes both parts but not its own rate gets no figure either: the publisher withheld each of those rates. A refused group's value is NULL, `pooled_rate_refused` says why (`min_count` / `rates_withheld`), the `*_sum` columns stay, and the `weighted_rate_below_min_count` / `weighted_rate_rates_withheld` advisory names the groups (the first with the contract's reason); a mixed group pools as usual, and our own masks NULL the counts too, so those rows drop out as half-published. Data Talk shows no number for a refused group (card, `pooled_rate:` and `pooled_refused:` narrator lines quoting only the contract's reason) and its analysis treats it as unpublished. Declared on 18 OASIS topics through `_rate_topic.pooled_min_count(events)`; not on YPLL (its numerator is years, not the deaths OASIS counts) or the payer shares (our calculation).

**Series breaks (`series_breaks`).** An optional `write_data_dictionary()` kwarg, a schema custom property outside `schema_hash` like `year_meaning`: `series_breaks=[{"year", "reason", "metrics"?}]` says figures from `year` on are not comparable with earlier years (a revised method or count basis), so a trend must not run across the step into `year`; `metrics` limits it to those metric columns, and the emitter requires `year` to be a gold year after the first. Parsed into `TopicSpec.series_breaks` (`series_breaks_within(year_min, year_max, metric)` names the breaks a span crosses), served on the REST schema endpoint + MCP `describe_dataset` (`[]` when none). MCP `query_dataset` / `aggregate` add a `series_break_in_range` advisory naming the year and reason when the years holding values in a result (or, for an aggregate not grouped by year, the years it pools) cross a break for a metric involved; Data Explorer never joins the year before a break to the break year on a line chart and adds a chart note with the reason when the key metric is covered and the rows hold values on both sides. First declared by CCRPI Climate Star Rating (2025: GaDOE's revised, quarter-star Hold Harmless year).

**Pooled windows (`year_window`).** An optional `write_data_dictionary()` kwarg, a schema custom property outside `schema_hash` like `year_meaning` (pair the two: `year_meaning` names the windows in words): `year_window={"years": N}` says every figure pools N calendar years and `year` is the window's END year (2024 = 2022-2024 for N=3). The emitter adds `overlapping`, read from the gold years (two end years less than N apart share years; a declared `"overlapping"` must match), requires non-overlapping windows to step by a multiple of N, and for them lists only missing windows as `year_gaps` (never the years inside one). Parsed into `TopicSpec.year_window` (`YearWindow`, `.label(year)`), served on the REST schema endpoint + MCP `describe_dataset` (`null` when undeclared). `planning.overlapping_period_years` reads it before the ACS wording rule, and `planning.period_is_survey` keeps the Census "survey estimate" wording for ACS only. Overlapping windows (CDC's rolling 3-year death rates): no trend test or offer, MCP `overlapping_windows` advisory on results holding several, a Data Talk `period_windows:` narrator line (latest window only unless a change is asked), a Data Explorer chart note on the line. Back-to-back windows (OASIS's 5-year tract windows): trends run across windows, each point one window (the analysis caution says so). A single window (one cancer release): no change over time. Data Talk answers a year inside a window with that window (`year_window:` note). Declared by the six pooled health topics; the ACS topics still use the wording rule (not migrated).

**Search aliases (`search_aliases`).** A `write_data_dictionary()` kwarg every fact, geometry and dimension contract declares (Shane, 2026-11-01; `tests/test_search_aliases.py` fails a contract without one), a schema custom property outside `schema_hash` like `year_meaning`: `search_aliases={"en": [...], "es": [...]}` gives the everyday English and Spanish phrases people search for the dataset by, words its title does not already hold ("jobless", "kids missing school", "desempleo", "faltar a la escuela"), specific to the dataset (siblings keep phrases that tell them apart), never a concept the data does not hold, a place name or a year. 4 to 10 short phrases per language; the emitter cleans them, drops repeats and caps each at 60 characters and 20 per language. Parsed into `TopicSpec.search_aliases` / `DimensionSpec.search_aliases` (`SearchAliases`), served in the REST catalog (`/api/v1/datasets`) and dataset detail and MCP `describe_dataset`, and read by every dataset search: MCP `search_datasets` and Data Talk (BM25F field and embedded profile text, `src/search/`) and the Data Explorer's MiniSearch index (which replaced its own hand-written synonym tables). Dimension aliases live in `DIMENSION_SEARCH_ALIASES` (`src/utils/dimension_contract_emitter.py`). A change to a served topic's aliases (or title, summary, description, columns) changes its search text: rebuild the embedding index (`scripts/build_search_index.py --publish`, below).

**`version` / `schema_hash` policy.** Stay at `version: 1.0.0`. Bump minor for additive **schema** changes (a new column or enum value); bump major for breaking changes (renamed/removed/retyped column, changed grain, renamed enum value). One grain change is minor: adding a grain categorical that carries an `all` total while every existing row keeps its values at `all` (Shane, 2026-09-26). Queries that pin totals (the Data Explorer, MCP `recommended_query`, Data Talk) see identical results; a raw REST/MCP caller who doesn't pin the new column gets the added detail rows, so name the column in the change note. Authored quality checks, descriptions, `null_meaning`, `limitations`, and other prose are **not versioned** — they sit outside `schema_hash` and never bump `version`. Unchanged `schema_hash` guarantees reproducible regeneration.

**`null_semantics.zero_is_real`.** Defaults to `true`. Pass `zero_is_real=False` to `write_data_dictionary()` when a published 0 may be a suppressed cell. For era-dependent sources pass `zero_is_real_from_year=YYYY` (zeros real from that year, suppression before it) or its mirror `zero_is_real_until_year=YYYY` (zeros real through that year, suppressed or rounded after it); the boolean is then forced `false`, and the two are mutually exclusive. The REST description, MCP `describe_dataset`, and Data Talk (a `zeros:` narrator line and the Excel About sheet) render it.

**Dimension contracts.** `contracts/education/_dimensions/{districts,schools}.odcs.yaml` and `contracts/_dimensions/{demographics,counties,tracts,block_groups,places,place_counties}.odcs.yaml` (tracts: 2,796 2020-vintage GA census tracts, PK `tract_geoid`, rebuilt via `uv run python -m src.etl.build_tracts_dimension`; block_groups: 7,446 2020-vintage GA block groups, PK `block_group_geoid`, FK role `fk_block_group`, rebuilt via `uv run python -m src.etl.build_block_groups_dimension`; places: the 545 Georgia incorporated cities, towns and consolidated governments PEP has estimated since 2000 (538 active), PK `place_fips` (7 digits, e.g. `1304000` Atlanta), FK role `fk_place`, with `place_counties`, a lookup table of each place's counties and population shares that no fact joins; both rebuilt via `uv run python -m src.etl.build_places_dimension`). Re-emit: `uv run python scripts/generate_dimension_contracts.py`. The districts dim exposes a `district_census_id` link key (NULL for charters/RESAs/state agencies). Both education dims also carry **NCES CCD directory attributes** (SY 2025-26 CCD directory snapshot, with coordinates, county and locale from the NCES EDGE 2024-25 geocodes; addresses, coordinates, county FIPS, `active`, and for schools: `school_level`, grade span, locale, NCES id, phone, website, charter) — rebuilt from `data/bronze/education/nces/ccd_directory/` (files downloaded from NCES directly; refresh via `uv run python -m src.etl.education.nces.download`). `active` is the snapshot's; a row the snapshot does not list as operating carries its last-known attributes from earlier NCES files (SY 2003-04 on), and `directory_year` (contract 1.1.0) says which NCES year a row's attributes describe (`src/etl/education/CLAUDE.md`, "Building dimensions"). **A dimension attribute that declares an `enum` becomes a fact-query filter** (see REST/MCP "Dimension-attribute filters"): currently `demographic_category`, `district_type`, `school_level`, `locale`, and `place_type`. Adding/removing such an enum attribute changes the filter surface for every topic that joins that dimension — no per-topic change needed. A per-property `join_projected: false` custom property keeps an attribute **out of fact-query join output** (it stays served by the dimension endpoints and, when enum-bearing, filterable) — all directory attributes opt out this way, which also prevents same-named attributes on two joined dims (e.g. `county_fips` on both education dims) from colliding in fact output.

**The API consumes contracts directly** — joins and filters derived from contracts, nothing hardcoded.

**CI gate (`scripts/check_contracts.py`):** Fast (every push): lint + quality-type guard for all approved fact + dimension contracts (`--all` lints every committed fact contract regardless of approval). `--s3-test` (opt-in nightly): full `datacontract test` against R2 gold (via the S3-compatible API) + check-count assertion.

---

## Schema Evolution

### Fact table changes

1. Update `transform.py` — set `unit` on metric columns; author/adjust `quality_checks=` for any new cross-column invariant; grain/schema_hash/foreign_keys auto-derived.
2. Re-run transform → rewrites gold, re-emits the contract, and re-validates (the validator derives its config from the new contract — nothing to mirror). Bump `version` if breaking.

**Adding a column:** also verify it exists in bronze, add to `STANDARD_COLUMNS`/`TARGET_TYPES`.  
**Renaming a column:** also update any API endpoints referencing the old name.

> To refresh all approved contracts at once: `uv run python scripts/generate_contracts.py`.

### Dimension table changes

1. Update `src/etl/{main_topic}/build_dimensions.py` (or `build_demographics_dimension.py`).
2. Rebuild (see domain CLAUDE.md).
3. Verify FK columns in fact tables still match dimension PKs.

---

## Data Cleaning Standards

Full standards in the `data-cleaning-standards` skill: column naming, data types, percentage scaling, demographics, suppression, tidy format, logging.

**Known-bad data is NULLed.** Impossible values (e.g., ACT score > 36, proportion outside `[0,1]`) → NULL, row preserved, count logged. Extreme-but-conceivable values are preserved + documented. See `data-cleaning-standards` §4b.

---

## Object Storage (Cloudflare R2)

Gold and bronze live in **Cloudflare R2** (S3-compatible API). Bucket names are unchanged, and code/DuckDB still address objects with the `s3://` scheme — DuckDB resolves it through its R2 secret (`src/api/sql.py`), and boto3 through the R2 endpoint (`src/utils/s3.py`).

| Bucket | Purpose | Path pattern |
|--------|---------|-------------|
| `georgia-data-bronze` | Raw source files | `{main_topic}/{sub_topic}/{topic}/` |
| `georgia-data-gold` | Processed Parquet | `{main_topic}/{topic}/year=YYYY/` |

Gold also contains: `_dimensions/` (global), `{main_topic}/_dimensions/` (domain-specific), `crosswalks/`.

R2 is canonical. Local `data/` are working copies — wipe-and-rebuild safe.

Access via an `rclone` remote named `r2:` (recommended) or the AWS CLI with `--endpoint-url`. Credentials come from `R2_ACCOUNT_ID` / `R2_ACCESS_KEY_ID` / `R2_SECRET_ACCESS_KEY`.

**Push with `copy`, never `sync`.** `rclone sync` mirrors — it deletes destination
objects absent from the source. Local `data/` is a partial, disposable working copy, so
syncing it onto R2 inverts which side is canonical and deletes live data. `rclone copy`
adds new files and overwrites changed ones (everything a deploy needs) and never deletes.

```bash
# Hydrate locally — sync is correct here; the only thing it deletes is your local copy
rclone sync r2:georgia-data-bronze data/bronze/
rclone sync r2:georgia-data-gold   data/gold/

# Push back — copy only; --dry-run first
rclone copy data/bronze/ r2:georgia-data-bronze --exclude ".DS_Store" --dry-run
rclone copy data/gold/   r2:georgia-data-gold   --exclude ".DS_Store" --dry-run
```

Scope the push to what changed (`data/gold/census/` → `r2:georgia-data-gold/census`) when
you only mean to publish one topic. **Then restart or redeploy the Railway service:** the
API serves gold from a copy it makes on its own disk at boot (`src/api/gold_cache.py`), so
gold pushed to R2 reaches the API only on the next restart or redeploy.

**Deleting from R2 is a separate, deliberate act.** Nothing in the deploy path removes
objects. To retire a path — a dropped year-partition, a renamed topic — remove it
explicitly and only when you mean to:

```bash
rclone purge r2:georgia-data-gold/{main_topic}/{topic} --dry-run   # inspect, then re-run without --dry-run
```

**Geography identifiers:** State FIPS `13`; county FIPS 5-digit (e.g., `13121`); Census Tract GEOID 11-digit. Domain-specific IDs in the relevant domain `CLAUDE.md`.

---

## Common Tasks


### Adding a new data source

1. Create the `src/etl/{main_topic}/{sub_topic}/{topic}/` module + `transform.py` (extraction → bronze; transform → gold Parquet). Fact tables: geography keys only; names/census IDs belong in dimension tables.
2. Run the pipeline (`/full-pipeline`) + reviews, then approve in `topic-status.yaml` → API, MCP, Data Explorer, and Data Talk pick it up automatically. Add tests.

### Updating geography crosswalks

- **Logic:** `src/utils/crosswalks.py` — `add_census_district_code()` populates `district_census_id`. Add GOSA-to-Census name mismatches to `DISTRICT_NAME_OVERRIDES`.
- **Data:** `data/gold/crosswalks/ga_census_crosswalk.parquet` (no build script — maintained artifact; do not look for `src/crosswalks/build_crosswalks.py`).
- To fix a missing `district_census_id`: add to `DISTRICT_NAME_OVERRIDES`, then `uv run python -m src.etl.education.build_dimensions`.
