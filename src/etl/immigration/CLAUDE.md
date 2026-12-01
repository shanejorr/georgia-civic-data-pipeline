# Immigration ETL — Domain Conventions

> `AGENTS.md` is a symlink to this file — edit `CLAUDE.md` only.
> Immigration-specific conventions for `transform.py` scripts, supplementing
> the universal standards in the `data-cleaning-standards` skill.

## What this domain is

Three kinds of data on the same subject, deliberately in one domain:

1. **Immigration enforcement** — arrests, detainers, encounters, detentions,
   removals, and immigration-court cases, from federal records obtained under
   FOIA. First sub_topic: `deportation_data` (the Deportation Data Project).
2. **Legal status and immigrant population** — administrative counts of people
   holding or gaining a legal status (active DACA recipients, new permanent
   residents, naturalizations, refugee arrivals), plus modeled estimates of the
   undocumented population (Pew, MPI, CMS, DHS). Approved 2026-09-22; not yet
   built. **ACS survey tables on immigrants live in the `census` domain, not
   here.**
3. **Work-visa programs** — DOL labor certifications (H-2A, H-2B, and H-1B
   labor condition applications) by worksite county. Approved 2026-09-22; not
   yet built.

The three count different things and must never share a fact table
(`data-cleaning-standards` §2a): an enforcement action is an event, a
population estimate is a stock, and a certified position is a job slot.

## Fact table key columns

Immigration fact tables carry **one geography FK column** plus a `month` time
key, in this order, before `demographic`/categoricals:

| Column | Type | Description |
|--------|------|-------------|
| `year` | `pl.Int32` | **Calendar year** of the event (see Year semantics) |
| `month` | `pl.Utf8` | `"all"` for the calendar-year total, `"01"`–`"12"` for the event month. County rows carry only `"all"` (annual); absent on annual-only topics |
| `county_fips` | `pl.Utf8` | 5-digit county FIPS (FK to the global counties dim) |

`month` sits immediately after `year` because it is a time key, not a
geography — the domain's one deviation from the "year, then geography FKs"
prefix shape enforced by `IMMIGRATION_DOMAIN_CONFIG`
(`src/utils/validators.py`). A topic with no sub-annual grain simply omits it.

`"all"` is the annual-total sentinel, the same token every other categorical
uses (`demographic = 'all'`, `grade_level = 'all'`), so the serving layer
treats `month` as a toggle: pinned to the year total by default, broken out
into months on request. A NULL month was rejected because the county file
shares the contract's column set and a NULL there would read as "not
reported" rather than "annual".

**There is no facility, field-office, or agency FK.** The sources name plenty
of entities — ICE detention facilities, ICE field offices and their areas of
responsibility, the jails that receive detainers — and none of them is
modelled as a geography. A topic that needs one adds the FK column to
`IMMIGRATION_DOMAIN_CONFIG` and builds the dimension behind it;
`check_column_order` and `check_geography_nulling` both skip columns a given
file does not carry, so appending is safe for existing topics.

## Detail levels and geography nulling

Two detail levels: `"state"`, `"county"` → filenames
`states.parquet` / `counties.parquet` via `IMMIGRATION_DETAIL_LEVEL_FILES`
(`src/utils/transformers.py`). **Pass that map explicitly to
`export_to_parquet()`** — it defaults to the education map.

| Detail level | `county_fips` |
|--------------|---------------|
| `state` | NULL |
| `county` | value |

## Gold shape (settled 2026-09-06)

Every `deportation_data` transform aggregates person-event rows into the same
shape. The shared helpers live in
`src/etl/immigration/deportation_data/_shared.py`; use them rather than
re-deriving the rules per topic. The grid helpers (`ALL`, `cube_aggregate`,
`complete_grid`, `fill_grid`, `georgia_county_fips`) live in the domain-level
`src/etl/immigration/_grid.py` (re-exported by `_shared.py`), so non-DDP
topics such as `dol_oflc` import them from there. Shared bronze readers (the
`pdftotext` check, PDF layout lines, one-sheet and all-sheet workbook grids)
are in `src/etl/immigration/_readers.py`.

**State grain** — `year` × `month` (`all` + every month inside the coverage
window) × `demographic` × the topic's categoricals, as a **full cross
product** in which every categorical carries an `all` total. Cells with no
events are emitted as `0` (a state zero is real). Full crossing is what lets
the Data Explorer toggle any two breakdowns and MCP/Data Talk filter any
combination; a partial cross returns empty results for the combinations it
omits.

**County grain** — `year` × `county_fips` × the same columns, but **every
categorical pinned to `all`** (`month = 'all'`, `demographic = 'all'`,
`citizenship_country = 'all'`, …) so county rows are annual totals. One
justified exception per topic is allowed (EOIR carries `custody`, because
without it Stewart County's detention-center caseload reads as residents);
the helper then applies 1-D complementary suppression across that
categorical's parts. Complete grid: all 159 counties × every coverage year ×
the county-grain categorical values.

**Categorical budget.** At most four grain categoricals at state grain,
counting `demographic` when a topic has one (three topic categoricals plus
`demographic`, or four without it; `h2b_certifications` has four), and the
product of their (values + 1) at most ~3,000, so a
full cross stays in the low hundreds of thousands of rows. Prefer the small,
analytically loaded fields (`criminality`, `ice_program`, `custody`,
`citizenship_country`) over long-tail administrative codes — and over a
field that is a true partition but empty for Georgia (removals'
`arresting_agency`: 13,913 ICE / 10 CBP, because 99.7% of CBP removals carry
no apprehension state; it lives in that contract's `limitations` instead)
(`case_category`, `case_status`, `processing_disposition`, `age_group`,
`ice_field_office`, `threat_level`), which are deferred, not lost — the
bronze is kept and a later minor-version bump can add one.

**Shared vocabularies** (in `_shared.py`; every raw value must be enumerated in
the map or routed through the helper so the manifest's unmapped guard sees
it):

- `citizenship_country` / `nationality` — the **22 countries** in the top 15
  of any source's Georgia distribution (ICE arrests, detention stints/stays,
  EOIR), plus `other` and `unknown`. Covers 90–97% of Georgia rows in every
  source. Recorded on the manifest as the effective per-value map so the
  `other` bucket is auditable. Adding a country is an additive enum change
  (minor version bump).
- `criminality` — `convicted_criminal` / `pending_criminal_charges` /
  `other_immigration_violator`, from the `1 `/`2 `/`3 `-prefixed source
  labels.
- `ice_program` — collapsed to the programs that carry meaning for Georgia:
  `criminal_alien_program`, `287g_program`, `287g_task_force`,
  `fugitive_operations`, `border_patrol`, `alternatives_to_detention`,
  `docket_control`, `other`. The two 287(g) labels are **different programs**
  (jail-enforcement model vs task-force model) and stay distinct. In the
  removals source the `Final Program` / `Final Program Code` headers are
  swapped; once resolved by content, code `287` ↔ `287G Program` and code
  `TFM` ↔ `287g Task Force` are exact 1:1 pairs (verified 2026-09-06) — the
  bare `287` is the jail model alone, not a union.
- `demographic` — ICE `Male`/`Female` → `male`/`female`; `Unknown` and NULL
  count toward `all` only (no `gender_unknown` key exists in the demographics
  dimension), so `male + female ≤ all`. EOIR `sex` is 37% null; same rule.

**Metric naming.** Counts take the `num_` prefix (`num_detainers`,
`num_arrests`, `num_removals`, `num_stints`, `num_stays`, `num_cases`) per
`data-cleaning-standards` §16. Average durations (`avg_stint_length_days`,
`avg_stay_length_days`, `avg_days_in_georgia`, `avg_days_to_decision`) carry
**no `unit`** — days
are neither a percentage nor a score, and `ratio` would trip the
never-divided-by-100 check — and are guarded by an authored
`>= 0` quality check instead. Their N is the count of *completed* events
(`num_stints_ended`, `num_stays_ended`, `num_cases_decided`), flagged
`metric_component: denominator` only when the average is the key metric.

**Served default.** Pass `default_detail="states"` on two-grain topics: the
state file is the rich monthly series; the county file is a suppressed annual
grid and should not be what an unpinned query lands on.

**Coverage window.** Filter to the release's advertised window (ICE
2022-10-01 →, EOIR 1997-10-01 →) and record the drop on the manifest —
pre-window book-ins/stays are the still-open residue, not a series. Rows
whose event date falls after the coverage end date cannot be placed in a
calendar cell and are dropped with a logged reason (they are a handful).

**Georgia membership for multi-facility events.** `ice_detention_stays`
(2.0.0) counts a stay if ANY of its stints was at a Georgia facility, reading
the sibling `ice_detention_stints` bronze (same extract, linked by `stay_ID`,
`duplicate_drop_row` dropped), and places it in ONE county — the Georgia county
with the most stint days — so county rows never double-count. Whole-stay
measures (length, facilities, release reason) describe the whole stay,
out-of-state time included; `avg_days_in_georgia` is the Georgia-only duration.

## Year semantics

**`year` is a calendar year**, taken from the event date in the record, paired
with a `"01"`–`"12"` `month` so monthly aggregates and trend lines are
possible. This is a deliberate choice against the federal convention, and
every immigration contract's `limitations` must say so:

- Federal immigration statistics — including everything ICE and EOIR publish
  themselves — are reported by **federal fiscal year** (Oct 1 – Sep 30). A
  figure here will **not** match a published "FY2025" figure. Say this
  explicitly; a user cross-checking against a news story deserves the warning.
- Both DDP sources begin on a fiscal-year boundary (ICE core data 2022-10-01,
  EOIR 1997-10-01), so the **first calendar year is a partial year** — ICE
  2022 covers October through December only. The last year is partial too,
  truncated at the release's coverage end date. Record both endpoints in
  `limitations`; a chart that silently dips at both ends is the failure mode.
- Give the exact coverage window (from the bronze `_provenance.md`) rather
  than implying whole years.
- **Calendar dates are Eastern time (America/New_York).** DDP types every ICE
  timestamp `Datetime(UTC)`, but the values are the facility's *local
  wall-clock* time (measured 2026-09-23: book-ins and arrests in GA, NY, CA and
  WA all trough at raw hours 1–5 and peak at 9–13, with no summer/winter shift —
  true UTC would offset the Pacific states by three hours). Never apply a
  UTC→Eastern shift: it would move Georgia events four to five hours early.
  An event recorded at a Georgia facility already carries its Eastern date;
  one recorded elsewhere (a detention stay whose first facility is in Arizona)
  is re-read in that facility's zone and converted with
  `_shared.facility_time_zone` + `_shared.local_to_eastern_date`. Date-only
  sources (detainers, removals, EOIR) are used as recorded.
- **`ice_arrests` ends ten days before the release.** DDP links an arrest to
  a stay booked in up to ten days after it, and the detention records stop at
  the release's end, so the last ten days' detention outcomes are incomplete.
  The topic's `COVERAGE` ends `MATCH_DAYS_AFTER_ARREST` days early and those
  arrests are dropped from every column, counts included.

**Georgia facilities with no state in the detention files.** Three Georgia
facilities have a NULL `state` and `county` in DDP's stints file (Whitfield
County Jail, D. Ray James in Folkston, DeKalb County Jail).
`_shared.NULL_STATE_GEORGIA_FACILITIES` maps their DETLOCs to a Georgia county;
apply `place_null_state_georgia_facilities` before any `state == 'GA'`
filter (both detention topics do). Screened over all 99 NULL-state facilities
nationally and the detainer workbooks, which have none; re-screen on a new
release.

**Legal-status and work-visa topics use the federal fiscal year** instead,
because their sources (DHS, USCIS, the State Department, DOL) publish only
fiscal-year figures, and the platform keeps their published totals. These
topics carry no `month`. Their contracts must say `year` is a federal fiscal
year, the reverse of the warning the enforcement topics carry. A point-in-time
count (active DACA recipients) also names its snapshot date. Modeled
undocumented-population estimates use each estimator's own reference date;
state it per estimator.

**The one legal-status topic with a month: `refugee_arrivals_monthly`.** RPC's
FY2021+ reports print months, so the months are served in a sibling of the
fiscal-year `refugee_arrivals`, keyed to a **calendar** `year` + `month` (the
domain's month semantics, which the MCP and Data Talk instructions assume). A
fiscal month under a fiscal year would turn "October 2024" into October 2023.
Its `month = 'all'` rows are calendar-year sums of the months, and its months
summed October–September reproduce RPC's fiscal-year totals.

## Individual-level bronze, aggregate gold

The `deportation_data` bronze is **one row per person-event**, keyed by an
anonymized A-number, with birth dates, nationality, criminal-history fields,
and free-text locations. It stays in bronze.

Two rules follow, and both are enforced:

- **No person-level column reaches gold.** `unique_identifier`,
  `anonymized_identifier`, `alien_file_number`, `idncase`, `stay_id`,
  `stint_id`, and `birth_date` are all in `forbidden_fact_columns`, alongside
  the usual name/label columns. `check_star_schema_compliance` fails the
  transform if any appears.
- **Every gold row is a count over people, never a person.** A transform here
  always aggregates; there is no pass-through shape.

## Disclosure control (settled 2026-09-06)

Every other domain **inherits** suppression: GOSA ships `TFS`/`*` markers and
`SUPPRESSION_VALUES` (`src/utils/readers.py`) honors them; the Census ships
MOEs and controlled estimates. ICE and EOIR publish raw person-level records
with no suppression at all, so **every published immigration cell is this
platform's own disclosure decision**, with nothing upstream to defer to. That
the raw records are already public on deportationdata.org does not settle it:
those are 300 MB national files, while a county API with a chatbot in front
turns "technically public" into "trivially queryable about one small town".

**Scope: the rule applies only when each source row is a person.** In practice
that means topics built from the Deportation Data Project's ICE and EOIR
records. It does not apply to a topic whose rows are not people (287(g)
agreements, DOL certified positions), or whose source is already a published
government aggregate (the HB 1105 jail reports; DHS, USCIS, State Department
and GDC tables). Name each such topic in
`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]` with a
one-line reason in the config comment. The list is opt-out on purpose. A
forgotten exemption fails the transform loudly; a forgotten opt-in would
publish small person counts silently.

Three rules, enforced by `check_disclosure_control` (`src/utils/validators.py`,
config in `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]`):

1. **`month` is published at state level only.** County-grain topics are
   annual. Measured on the bronze: EOIR Georgia at county × year runs 26.0%
   cells below 5 and 9.8% single-case cells; adding month takes that to 50.5%
   and 23.0%. A state monthly series still shows the 2025 enforcement surge
   plainly, which is what the month key is for.
2. **County-grain counts below 5 are NULLed — zero included.** At county ×
   year that hides 26.0% of cells but only **0.3% of people** — cheap in
   aggregate, decisive for the small places. Zero is NULLed too: on a complete
   grid a published 0 next to a NULL would make NULL mean "one to four", which
   is exactly the "at least one case here" disclosure the grid exists to
   prevent. A county NULL therefore means "fewer than five, possibly none". The
   validator only enforces 1–4 (`test_zero_is_allowed`); the transform helper
   applies 0–4.
3. **County is never crossed with nationality or citizenship country.** ICE
   detention stints at county × year × month × citizenship are 39.4% one-person
   cells. The crossing is not published at county grain at any threshold.

Two things the validator **cannot** see, which are the transform author's
responsibility — both implemented once in `_shared.suppress_county_cells()`:

- **Complementary suppression.** Publishing a county-year total of 12 next to
  twelve monthly parts with one part blanked recovers the blanked value by
  subtraction. Blank a second cell in every affected row and column, or do not
  publish the totals alongside the parts.
- **Row existence.** If gold emits only rows that exist, a row with a NULLed
  count still says "at least one case here". Echols County contributes 40 EOIR
  cases across 29 years — about one a year — so the row's presence *is* the
  disclosure. Emit a **complete grid** for county-grain topics so a missing row
  is indistinguishable from a zero.

The helper's full rule set, applied to county rows only:

1. **Primary**: every count in `[0, 5)` → NULL.
2. **Complement**: for a rate `num / den`, NULL `num` (and the rate) when
   `den − num` is in `[1, 5)` — a published 98 of 100 reveals the two. A
   count pair published with no rate column (e.g. `ice_detainers`' declined
   count inside its detainer count) passes `complements=[(num, den)]` for the
   same protection.
3. **Dependents**: a rate or average is NULL whenever a count it depends on is
   NULL. **Averages need N ≥ 5 at every grain, state rows included**
   (`_shared.null_thin_averages`): an average over one to four people is those
   people's values and statistical noise besides. State counts stay complete;
   only the average is withheld.
4. **Partition** (only where a county-grain categorical exists): within each
   county-year the **`all` total is withheld whenever any part is withheld**,
   and the parts stay. Anything weaker was shown to leak on EOIR: a published
   total minus the published parts recovers a lone withheld part exactly
   (whatever it was withheld for), a residual over `k` small parts pins them
   to ≥ 1 once it exceeds `4(k−1)`, and a total withheld only for small
   residuals is itself the signal that the parts sum to 1–4. With the total
   gone whenever a part is, a NULL total is consistent with every withheld
   part being zero. The parts are the analytically useful cells (for EOIR
   `never_detained` is the residence-like reading and publishes in every
   county-year with ≥ 5 cases); the county `all` total survives only where
   every part does (EOIR: 143 of 4,770 county-years).
5. **Geography**: within each year (and part), if exactly one county cell is
   NULL, NULL the smallest published county cell too — the state total is
   published beside it.

Because the county rule NULLs zero as well as 1–4, **a published 0 in this
domain is always real** (state zeros are exact; county rows never publish a
zero). Contracts therefore keep `zero_is_real=True` and carry the withheld
semantics on the NULL side: `suppressed_to_null=True` plus a `null_meaning`
on every county-suppressible column ("withheld: fewer than 5, including zero
— county rows only; state rows are complete"). That is what stops Data Talk
narrating a suppressed cell and a true zero identically — `zero_is_real=False`
would instead stamp "a published zero may be a suppressed cell" on surfaces
where no such zero exists. State the rule in every immigration contract's
`limitations`, and report the suppression tally (cells withheld, share of
people hidden) the helper returns.

Over-suppression is also a failure. A flat threshold falls almost entirely on
rural Georgia — at county × year × month the twelve largest counties lose 0.0%
of people while the other 143 lose 15.3% — and Whitfield (Dalton), Hall
(Gainesville) and Colquitt (Moultrie) are where much of the story is. Rule 1
exists so the threshold in rule 2 can stay low enough to keep them.

Because REST, MCP, Data Explorer, Data Talk, exports and `link_query` all read
the same gold parquet, suppressing **in the transform** covers every surface at
once. There is no per-surface enforcement to get right.

## Suppression in the source

Unlike the education sources, the FOIA data carries **no suppression markers**:
cells are absent, not starred. A missing value means ICE or EOIR did not
record it. Several fields are recorded but meaningless — the ICE codebook says
outright that it does not know what `Lead Source`, `Entry Status`, or the
`(Yes/no)` flag family mean. **Do not promote a field to gold whose meaning the
codebook cannot state**; note the exclusion in the bronze structure doc's Gold
Schema Classification table instead.

Where a NULL is meaningful, say so in `null_meaning` — e.g. a missing
`Case Threat Level` means ICE has no record of a criminal conviction, which is
information, not absence.

## Vocabulary

- **Nationality / citizenship country** is not a demographic in the shared
  demographics dimension sense. It is a topic-specific categorical; it does not
  publish the `demographic` FK.
- `gender` in these sources is ICE's own determination, not self-reported.
  Where it maps cleanly onto the shared demographics vocabulary it may use the
  `demographic` FK; say in `limitations` that the value is agency-assigned.
- Prefer the source's own noun for the event in the topic name — `arrests`,
  `detainers`, `encounters`, `removals`, `detention_stays` — over
  "deportations", which conflates ICE removals with CBP expulsions and with
  court-ordered removals that never happened.

## Extraction (`download.py` per sub_topic)

`src/etl/immigration/deportation_data/download.py` fetches all eight bronze
topics. Download URLs are **read from the source page at run time**, never
hardcoded — DDP rewrites them on every release. Bronze filenames carry the
release's coverage end date (`ice_arrests_2026-08-06.parquet`) because DDP
overwrites its published files in place; an undated name would change content
under a fixed checksum. Existing files are skipped; `--force` re-downloads and
invalidates the topic's checksum table.

**Cross-directory bronze read.** `ice_arrests` (1.1.0) reads
`data/bronze/immigration/deportation_data/ice_arrests_with_detention_stays/` —
the tombstone dir of the id merged into it on 2026-09-22 (§2a: detained arrests
are a subset of arrests). Its own `ice_arrests/` file stays collected but is
not read, so run the freshness gate against `ice_arrests_with_detention_stays`.

Two siblings read the bronze of a served topic from a documentation-only
bronze dir whose checksum table names the sibling's files by relative path
(`../<sibling>/<file>`), so their own freshness gate pins the bytes they read:
`undocumented_population_characteristics` (CMS's breakdowns, from
`undocumented_population_estimates/`) and `refugee_arrivals_monthly` (the PDF
reports in `refugee_arrivals/`, through that topic's reader and OCR cache).

```bash
uv run python -m src.etl.immigration.deportation_data.download
uv run python -m src.etl.immigration.deportation_data.download --topics ice_arrests
```

**DOL OFLC worksite geocodes.** The `dol_oflc` topics correct a worksite
county from its street address (`_oflc_shared.place_by_certain_address`). The
Census Geocoder's answers are bronze (`census_geocoder_worksites.csv` in each
topic dir), written only by `geocode_worksites.py`, never by a transform.
`h1b_lca_secondary_worksites` reads its parent's file plus its own
(`GEOCODE_SIBLINGS`), so only its new addresses are sent (a row the parent's
file later gains, with the same answer, is dropped from its own on the next
run: an address sits in exactly one of the two files). A distance-only
county override must land in a county holding some of the worksite ZIP's 2020
population.

Street lines are read from the house number on (`read_street_line`): past a
leading name (organization, building, `HOME OFFICE:`), a unit block (`SUITE
200 1105 ...`, `#400 1725 ...`), a list marker, a glued or zero-led house
number and URL-encoded spaces, cut where coordinates start; `APARTMENT`, `FLR`,
`FLOORS` and `SUITES` are unit words. Never read past a prefix that places the
site relative to another address or names a mailing one (`NEAR`, `OFF`,
`MILES`, `C/O`, `PO BOX`) or a number after a route word, and never read a
bare run of numbers as a house number (`13824-14982 SR 112`, `1 & 3 EDISON
DR`, `1110 - 400 GALLERIA PKWY`: ranges, lists of sites or bare suites are
ambiguous); `1725#400` does not occur in the bronze. `geocoder_street` sends a
line rewritten this way to the geocoder and keys it in the bronze; every other
line is sent as written, so a parser change that rewrites more lines needs a
geocoder run (earlier spellings' rows stay in the file, unused).

Addresses the geocoder can't match (or matches in a county the records
contradict) can be settled by pins in `_oflc_shared.py`, street as written plus
ZIP -> county FIPS, under two evidence standards. `ADDRESS_COUNTY_PINS`: a
county tax parcel or address point found UNDER THE ADDRESS, its ID in the
comment, the neighbouring counties' records checked for the same address.
`ADDRESS_SITE_PINS` (`SiteParcel`): a landmark site whose parcel is not indexed
under DOL's street text (a plant on a street the roll does not carry yet, a
complex filed under another frontage), its county parcel found by OWNER NAME or
MAP LOCATION, parcel ID and layer queried recorded, and the county corroborated
by at least one independent source (the employer's published address, a
permit, a listing); Nominatim house-number hits never count. Site-pinned rows
carry reason `county_pinned_by_site_parcel` and are counted apart
(`site_pinned*` in the manifest's address placement). A pinned address that
later geocodes certainly into another county stops the run. Pins,
confirmations and exclusions all key on `records_street_core()`. The doc-only DOL siblings (`h2a_wage_offers`, `h2b_wage_offers`,
`h1b_wage_offers`, `h2a_worker_housing`, `h1b_lca_secondary_worksites`) keep
only their structure doc in their own bronze dir and checksum the parent's
files by relative path (`../<parent>/<file>`). After
new DOL bronze arrives, geocode the new addresses and update the file's checksum
row in the structure doc and `_provenance.md`; a transform stops on any Georgia
address missing from the file.

```bash
uv run python -m src.etl.immigration.dol_oflc.geocode_worksites --all --dry-run
uv run python -m src.etl.immigration.dol_oflc.geocode_worksites --all
```

## Run

```bash
uv run python -m src.etl.immigration.{sub_topic}.{topic}.transform   # self-validates
uv run python scripts/validate_topic.py immigration {topic}
uv run python scripts/check_bronze_freshness.py immigration {sub_topic} {topic}
```
