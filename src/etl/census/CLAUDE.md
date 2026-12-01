# Census ETL — Domain Conventions

> `AGENTS.md` is a symlink to this file — edit `CLAUDE.md` only.
> Census-specific conventions for `transform.py` scripts, supplementing the
> universal standards in the `data-cleaning-standards` skill. The design
> rationale (decisions D1–D9) lives in
> `census-merge.md` [see git history].

## What this domain is

U.S. Census Bureau context data (plus one BLS source, `bls_qcew`), in these sub_topics:

- **`acs`** — ACS 5-year tables pulled from the Census data API. **ACS 5-year
  is the only ACS product used (D1); vintages 2020–2024 only (D9)** — the
  2020-boundary era at every level; new vintages append each December. ACS
  tables on immigrants (nativity, citizenship, country of birth) live here,
  not in the `immigration` domain.
- **`pep`** — Population Estimates Program. County components of change:
  net international migration (`net_international_migration`, built
  2026-09-23), births (`estimated_births`) and deaths (`deaths`), both built
  2026-10-30 from the same file. The births topic is `estimated_births`, not
  `births`, because topic names are unique across domains and
  `health/oasis/births` (DPH vital records) holds that name. July 1
  population, 2000 on (built 2026-11-13): `resident_population` (state,
  counties, and incorporated cities and towns, the only `places` level in
  the platform) and `resident_population_by_age_sex_race` (state and
  counties by five-year age group x sex x race and Hispanic origin, crossed).
  See "PEP population topics" below.
- **`nesd`** — Nonemployer Statistics by Demographics: business owners by
  nativity and citizenship (`nonemployer_owners_by_nativity`, built
  2026-09-23).
- **`sahie`** — Small Area Health Insurance Estimates: model-based annual
  estimates of health insurance coverage for people under 65, state and
  county (`uninsured`, built 2026-10-28).
- **`cre`** — Community Resilience Estimates: model-based counts and shares
  of residents with 0, 1–2 or 3+ of ten social-vulnerability components,
  county and tract (`community_resilience`, built 2026-10-28).
- **`bls_qcew`** — Bureau of Labor Statistics QCEW annual averages, the
  first non-Census-Bureau source here: health care and social assistance
  jobs, establishments and pay by NAICS 62/621–624 and ownership, state and
  county (`health_care_employment`, built 2026-10-28).
- **`reference`** — bronze-only, feeding the global tracts and block_groups
  dimensions, the places dimension's land area and point (`place_gazetteer`), the HRSA shortage-area helper (`relationship_2010_2020`,
  `county_subdivisions`), and ZIP placement for health topics (`zcta`:
  each 2020 block's ZCTA, so each ZCTA's population share per county).
  None of them needs a login or token.

The health-related Census topics (`sahie`, `cre`, ACS disability, PEP estimated
births and deaths, BLS QCEW) are catalogued in `docs/health-data-sources.md`,
section H. Most of this guide describes `acs`. Where the others differ, see
"Non-ACS sub_topics" below.

## Fact table key columns

Census fact tables carry **geography FK columns** (always in this order,
before `demographic`/categoricals). At most **one is non-NULL per row**,
selected by the detail level; state rows have all of them NULL. ACS topics
carry the first three; the PEP population topics carry only the ones their
levels use (`county_fips`, plus `place_fips` on `resident_population`).

| Column | Type | Description |
|--------|------|-------------|
| `year` | `pl.Int32` | **ACS vintage end year** (2024 = the 2020–2024 5-year period) |
| `county_fips` | `pl.Utf8` | 5-digit county FIPS (FK to global counties dim) |
| `district_code` | `pl.Utf8` | GCD/GOSA district code (FK to the **education** districts dim) — see the SDU mapping rule below |
| `tract_geoid` | `pl.Utf8` | 11-digit 2020-vintage tract GEOID (FK to global tracts dim) |
| `place_fips` | `pl.Utf8` | 7-digit Census place code of a city or town (FK to the global places dim; PEP `resident_population` only) |

## Detail levels and geography nulling

Five detail levels: `"state"`, `"county"`, `"district"`, `"tract"`,
`"place"` → filenames `states/counties/districts/tracts/places.parquet` via
`CENSUS_DETAIL_LEVEL_FILES` (`src/utils/transformers.py`). Validator rules
live in `CENSUS_DOMAIN_CONFIG` (`src/utils/validators.py`).

| Detail level | `county_fips` | `district_code` | `tract_geoid` |
|--------------|---------------|-----------------|----------------|
| `state` | NULL | NULL | NULL |
| `county` | value | NULL | NULL |
| `district` | NULL | value | NULL |
| `tract` | NULL | NULL | value |

`place` rows (`resident_population` only) carry `place_fips` and nothing
else; every other level has `place_fips` NULL.

## The SDU → district_code mapping rule

The Census publishes school-district estimates at **unified school district
(SDU)** geography (5-digit Census codes). Gold serves them on the education
districts dimension's PK instead: map SDU code → `district_code` via the
dim's `district_census_id`, **restricted to `district_type == 'standard'`**
(charters map many-to-one onto their host county's SDU and must not receive
its estimates). Use `sdu_to_district_code()` in `src/etl/census/acs/_acs.py`
— it asserts the restricted reverse map is unique, drops + logs SDUs with no
standard district (e.g. the Fort Stewart DoD district), and hard-fails if
more than 5 drop. Document the dropped SDUs in the topic's `limitations`.

## Extraction (`download.py` per topic)

- Shared client: `src/etl/census/_api.py` (retries/backoff, `CENSUS_API_KEY`
  from the gitignored `.env`, ≤48-variable batching, idempotent skip-existing
  downloads, `_provenance.md` writer). Plain `requests` + polars — no client
  libraries (§8 of the design doc).
- **Pinned variable lists as module constants** (E+M pairs) — never
  discovered at runtime. Cross-check against the dataset's `variables.json`
  when authoring.
- Bronze: raw API JSON saved verbatim, one file per (vintage, level, batch):
  `data/bronze/census/acs/{topic}/acs5_{vintage}_{level}_b{n}.json`.
- Geography clauses come from `_api.LEVEL_GEOGRAPHY`, keyed by the gold
  level names (`states`/`counties`/`districts`/`tracts`).
- `--levels` selects levels (Pass A pulls `counties,states`; Pass B attaches
  `districts,tracts`); `--force` re-downloads. After ANY new bronze files,
  regenerate the checksum table in `bronze-data-structure.md`.

## Transform conventions

- Shared helpers in `src/etl/census/acs/_acs.py`: `read_acs_bronze` (header
  -row JSON → all-Utf8 DataFrame + read-loss dict), `merge_batches` (joins a
  (vintage, level)'s request batches 1:1 on `BATCH_JOIN_KEYS`, hard-failing on
  a lost row or `NAME` mismatch; options for an expected batch count,
  per-batch pinned columns, and an era label that can be detected from the
  merged frame - use it, never a per-topic copy), `assemble_geography`
  (FIPS/GEOID assembly + per-level NULL pattern + `detail_level` tag),
  `null_sentinels` (ACS annotation sentinels → NULL + `manifest.record_masked`),
  `sdu_to_district_code`, `moe_sum` / `moe_ratio` (MOE math), the 4-level
  dedup key map, and shared `limitations` prose constants.
- The API JSON reader and `require_columns` are census-level, in
  `src/etl/census/_readers.py` (`read_census_api_json`); `_acs.py`
  re-exports them as `read_acs_bronze` / `require_columns`. Non-ACS
  sub_topics import from `_readers.py`, not from `_acs.py`.
- **ACS sentinels are known-bad**: every value ≤ −222,222,222 (the
  annotation family: −222222222, −333333333, −555555555, −666666666,
  −888888888, −999999999) → NULL, row kept, count recorded via
  `manifest.record_masked`. A NULL MOE next to a present estimate usually
  means a **controlled estimate** (no sampling error) — say so in the MOE
  column's `null_meaning`.
- **Every estimate gets an MOE sibling** (`{col}_moe`, same unit, never the
  `key_metric`). Aggregated cells (summing sexes/age cells) use
  `moe_sum` (√Σ MOE²) and always pass `estimates=` for the Census zero-cell
  rule: only the largest zero-estimate margin enters the sum. Without it a
  tract bucket of many cells (educational attainment's 15-cell
  `less_than_hs`) ran 1.08× S1501's published margin at the median, with 561
  cells over 2×; with it, 1.00 and 48. At county level `moe_sum` over
  controlled cells (B01001 age x sex) still runs well above the published
  margin - √Σ MOE² ignores the correlation the population controls create
  (county 65+ median 5.7× S0101's). Where a subject table publishes the same
  aggregate, pull it and serve its margin after asserting its estimate
  equals your sum (population_by_age takes under 5 / 18-24 / 65+ from
  S0101); disclose the rest as conservative. Derived rates use `moe_ratio` (the
  Census proportion-MOE formula, falling back to the addition form whenever the radicand is ≤ 0 so a
  degenerate cell never serves a 0.0 margin); a computed rate MOE > 1 is
  NULLed as known-bad (logged + masked). A rate of exactly 0 or 1 instead
  takes the Census's own 0%/100% model (`moe_boundary_proportion`:
  R = min(2.3·AW/N, 0.5), MOE = 1.645·√(R(1−R)·AW/N), N the denominator;
  it reproduces the published S2701 margins where the formula gave about
  half), with AW Georgia's average weight per vintage pinned in
  `ACS5_AVERAGE_PERSON_WEIGHT_GA` and passed as `moe_ratio`'s required
  `avg_weight=`. **A new vintage needs its weight added** from the Census's
  `VRE_AVERAGE_WEIGHT_{vintage}.csv` — the lookup raises until it is.
- **A zero estimate is a sample result, not proof of absence.** A published
  0 is a real estimate, never suppression (keep `zero_is_real=True`), but it
  means the survey sampled no one in that cell - not that no one is there.
  The Census still publishes a margin for it (every zero universe in the
  2020-2024 gold carries one: typically ±14 people at tract level and ±20
  at county level, up to ±34). A rate over a zero universe is NULL because it has no denominator.
  Served prose (`description`, `null_meaning`, `limitations`) says: "NULL
  when the group's universe estimate is 0 in the geography: no one in the
  group was sampled there, which is not proof there are none (and not
  suppression)." Never write "a true absence" or "the group has no
  members".
- **Top-coded medians are preserved + documented** (e.g. 250001 = "$250,000
  or more" income; 2000001 = "$2,000,000 or more" home value) — they are
  extreme-but-real jam values, not errors. The income bottom code is 2499 =
  "$2,499 or less" (the median falls in the lowest, under-$2,500 interval;
  the Census displays it as "2,500-"), never "$2,500 or less".
- Demographic mapping is **pinned variable→canonical-key tables** in each
  transform — recorded on the manifest via `record_categorical`. The bronze
  categorical IS the variable id, so `normalize_demographic_column()` does
  not apply; the validator's canonical-vocabulary check still enforces the
  key set. **Which column the keys land on depends on exclusivity:**
  `population_by_race` (B03002, design doc §6) is genuinely mutually
  exclusive and publishes the shared `demographic` FK. `poverty` and
  `median_household_income` publish the §6a race iterations on a
  **topic-specific `race_iteration` categorical** instead (same nine keys;
  `enum` with `all` as `total_value`; NO demographics FK; contract 2.0.0):
  `white` = iteration H (White alone, not Hispanic), `hispanic` = I (any
  race), and `black`…`multiracial` = the race-alone iterations B–G, which
  INCLUDE Hispanic members — the iterations overlap (a Hispanic Black person
  is in both `hispanic` and `black`), so they can never honor the
  demographics dimension's within-category mutual-exclusivity promise and
  must never be summed across the axis. The Census publishes no
  non-Hispanic iteration except White, so exclusivity cannot be built from
  source; document the overlap in the topic's `limitations`, never "fix" it.
- `write_data_dictionary(..., default_detail="counties")` on every census
  topic — tract-grain defaults would hand consumers ~2,800 rows/year.
- Every census contract's `limitations` is passed explicitly and must cover:
  period-estimate semantics (`year` = vintage end year; estimates pool 5
  years), the **no-differencing rule** (consecutive vintages share ~80% of
  their sample), MOE interpretation (90%% confidence), the SDU universe gap
  (dropped Census-only SDUs; charters/RESAs have no SDU), 2020 tract
  boundaries, and topic-specific universe notes.

## Non-ACS sub_topics (`pep`, `nesd`, `sahie`, `cre`, `bls_qcew`)

They share the geography FK columns above but differ from `acs`. The bullets
directly below cover `pep` and `nesd` (first topics built 2026-09-23:
`net_international_migration`, `nonemployer_owners_by_nativity`); `sahie` and
`cre` and `bls_qcew` have their own subsections after them.

- **Detail levels: state and county only** (plus cities and towns on
  `resident_population`). Neither source publishes school district or tract
  estimates. The older PEP and NES-D topics carry `district_code` and
  `tract_geoid` NULL on every row; the two PEP population topics drop those
  always-NULL columns (the validator skips absent geography columns).
- **No MOEs.** PEP publishes point estimates. NES-D is built from
  administrative records and rounds its counts on a magnitude-banded scale
  (under 100 to 10, 100–999 to 50, 1,000–9,999 to 100, 10,000–99,999 to 500,
  100,000 and over to 1,000), so there is no `_moe` sibling. The ACS
  no-differencing rule does not apply.
- **PEP `year` is the estimate year.** A component value for 2025 covers
  July 1, 2024 – June 30, 2025. Drop the partial-year 2020 column.
- **Each PEP vintage restates the whole series.** Vintage 2026 will revise
  2021–2025. Publish only the latest vintage, replacing earlier values, and
  name the vintage in the contract. That is the opposite of `acs`, where each
  vintage appends.
- **Net international migration can be negative.** It uses the
  `signed_count` unit, and its per-1,000 rate uses
  `signed_rate_per_population` (both added 2026-09-23). The `count` and
  `rate_per_population` units derive a `>= 0` range check, which would
  reject real values; the signed twins derive none, the signed count may
  carry `metric_component`, and the Data Explorer draws them on an
  `[auto, auto]` y-axis.
- **PEP is modeled, and its method keeps changing.** Vintage 2024 added
  humanitarian migrants. Vintage 2025 changed the emigration inputs for the
  2025 estimate year and, for estimate years 2022-2024 only, uses EOIR
  immigration-court records to place humanitarian migrants by county, so
  county net international migration for those years partly reflects the
  same EOIR address data behind the immigration domain's `eoir_case_outcomes`.
  Say both in `limitations`, scoped to the years they affect.
- **NES-D asks two overlapping questions.** "Born in the U.S." and "U.S.
  citizen" each split the same total of owners, and a naturalized owner is
  "not U.S.-born" and "citizen" at once. Publish them as side-by-side count
  columns, never as one categorical. Nonemployer owners include gig workers
  and sole proprietors; say so in `limitations`.
- **NES-D omits small answers instead of marking them.** A small answer count
  (under about 20 owners) has no row at all. The count stays NULL, never
  filled from the total minus the complement, because the counts are
  rounded. The share IS filled, as 100 minus the opposite answer's published
  percent: the two published percents sum to exactly 100.0 wherever both
  appear, which the transform asserts.
- **Extraction.** NES-D is on the Census data API (`absnesdo`), so `_api.py`
  applies. PEP is a flat CSV on `www2.census.gov`, pinned per vintage
  (Vintage 2025: `popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv`).

### PEP population topics (`resident_population`, `resident_population_by_age_sex_race`)

- **Year = July 1 of the year**, 2000-2025, one series per year
  (`src/etl/census/pep/_population.py`): the 2000s and 2010s intercensal
  files (final) and the latest vintage for 2020 on (restated each spring). A
  new vintage replaces the 2020s rows of BOTH topics and the places
  dimension; their state and county totals must stay equal (the
  `resident_population` transform hard-fails otherwise).
- **Cities and towns** are SUMLEV 162 rows of the `sub-est` files, keyed by
  `place_fips` (state 13 + place code). 157 (place-in-county parts; PLACE
  99990 is a county's unincorporated remainder), 170 and 172 rows are
  dropped. Athens-Clarke and Augusta-Richmond are served as the
  consolidated governments' balance (their 162 rows). Each series uses its
  own end-date city boundaries, so a city can step at 2010 or 2020
  (annexations; Chamblee 9,907 vs 27,000 at July 1, 2010), and a city
  incorporated during a series has its earlier years. Say both in
  `limitations`.
- **The places dimension** (`src/etl/build_places_dimension.py`) reads the
  same files plus the 2025 Gazetteer: one row per place code since 2000
  (545; 538 active), with `place_type`, primary `county_fips`,
  `consolidated_county_fips` (eight consolidated governments, pinned and
  checked), `successor_place_fips` (pinned: Macon city and Payne city ->
  Macon-Bibb; Helena and McRae -> McRae-Helena), `first_year`/`last_year`
  (the fact topic hard-fails unless each place's years match), land area and
  point. `place_counties` lists each place's counties with population shares.
- **Characteristics**: county files give 18 five-year age groups x 2 sexes x
  the seven mutually exclusive race groups (non-Hispanic six plus Hispanic;
  no "some other race"); the state rows come from the state files (single
  years of age grouped) and must equal the county sums cell by cell. Every
  `all` row is summed from the cells and checked against the files' own
  totals. Age codes match `population_by_age` (`under_5`, `5_9`, ...,
  `85_plus`); an exact under-18 cannot be made (18 is inside `15_19`).

### `sahie` (Small Area Health Insurance Estimates)

- **State and county only;** the state row's GEOID is `13000`. Pulled from
  the Census API `timeseries/healthins/sahie`; the category codes and labels
  are pinned in `download.CATEGORIES`, and the transform checks every
  (code, label) pair before mapping.
- **`year` is a single estimate year** (an annual model, not a pooled
  period), so the ACS no-differencing rule does not apply: judge year-to-year
  change against both years' margins. Serve 2008 on; 2006–2007 are the older
  CPS-based series, not comparable, dropped with `record_filtered`.
- **Universe: people under 65; every figure is a model-based estimate.** Say
  both in `limitations` and `usage`. "Under 65" is served as
  `age_bracket = 'all'`.
- **Axes.** Race on `demographic` (state only; codes 4–7 from 2021). Its
  groups follow the population estimates' race categories (no "some other
  race"), close to but not identical with `population_by_race`: never mix
  counts across the two. Sex on a `sex` categorical; age bands
  (`age_bracket`) and income-to-poverty ranges (`income_to_poverty`) nest and
  overlap, so both are `non_additive`.
- **Statistics.** Serve each estimate and its 90% margin (`_moe`; percents
  divided by 100). The published bounds and the insured percent are
  redundant (asserted, then dropped). Serve the uninsured percent as
  published, never recomputed (2008–2012 differ from the count ratio by up
  to 0.86 points). `NIPR_MOE` is 0 exactly on all-incomes rows, a
  population-estimate control: served as 0 and documented, not suppression.
- **Arithmetic.** Counties are controlled to the state: exact from 2013, off
  by rounding in 2008–2012 (quality checks carry year-dependent tolerances).
  No suppression: every metric is non-NULL.

### `cre` (Community Resilience Estimates)

- **One edition per year, 2016–2024,** national flat CSVs on
  `www2.census.gov` (`CRE_{yy}_{County|Tract}.csv`). `year` is the edition
  year, the year the estimates describe. Each edition is its own small-area
  model run on that year's ACS 1-year data and population estimates, so the
  ACS no-differencing rule does not apply, but method eras do: the population
  base is the 2010 Census through 2019 and the 2020 Census from 2020. The
  2016–2018 and 2020 editions are a historical series published May 2026
  with the 2024 method; the Census urges extra caution with 2020. Say
  "estimate" and these caveats within the first 500 characters of
  `limitations` (Data Talk's cut).
- **County and tract;** no district or state row (the state CSV is not
  pulled). Tracts are served from 2020 only (2016–2019 use 2010 tracts and
  are county-only); tract counts sum exactly to county counts.
- **Margins** (`_M`, `_PM`) are kept as `_moe` siblings; count margins are
  Float64 (2021–2022 publish one decimal).
- **Zero-population tracts** (water, 98xxxx) carry 0 counts and NULL shares.
  The 2019 and 2021 editions publish nonzero modeled rates there, so the mask
  keys on population = 0, never on all-zero rows.
- **Files** are Latin-1 except 2019 (UTF-8, BOM on the county file): read
  with `utf8-lossy` and take geography from `GEO_ID`, never from the
  unpadded 2019 component columns.

### `bls_qcew` (BLS Quarterly Census of Employment and Wages)

- **The source is BLS, not the Census Bureau;** say so in the description
  and `limitations`. It counts jobs covered by unemployment insurance at the
  place of work (a person with two jobs counts twice; no self-employed).
- **Two bronze layouts:** API CSVs for 2014 on
  (`data.bls.gov/cew/data/api/{year}/a/industry/{code}.csv`) and bulk
  `{year}_annual_by_industry.zip` members for 2000–2013, which use
  `annual_avg_estabs_count` names and add five `*_title` columns. Column
  lists are pinned per layout and checked both ways.
- **Suppression is the `N` disclosure flag,** whose figures print as 0: NULL
  them, and never back a cell out of a total minus the others. In 2001–2003
  `N` rows also print 0 establishments; those are withheld too (each sector
  minus its published subsectors leaves a gap) and are NULLed. 2000 is BLS's
  reconstructed NAICS history: withheld cells are absent, not flagged.
- **No all-ownership total is published, and none is made up;** ownership
  is a required pick with `private` first. `industry` keeps sector 62 under
  its descriptive name (no `all` value) and is `non_additive` (the sector is
  the sum of 621–624; 624 social assistance is not health care). Area 13999
  (unknown county) is dropped, so the counties never add up to the state.
- **Average pay** is served as published (BLS divides by unrounded
  employment). A printed 0 is masked as undefined; a positive pay where
  employment rounds to 0 is kept. `pooled_rates` declares pay =
  total wages / employees, which is close for large cells but can be far off
  for rows of a few jobs; the served prose says so.
- **Not served:** weekly wage, UI taxable wages and contributions, the
  over-the-year `oty_*` columns, and every location quotient except
  employment's.

## Run

```bash
uv run python -m src.etl.census.acs.{topic}.download [--levels a,b] [--force]
uv run python -m src.etl.census.acs.{topic}.transform    # self-validates
uv run python scripts/validate_topic.py census {topic}
```
