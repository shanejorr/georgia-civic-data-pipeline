# Health ETL — Domain Conventions

> `AGENTS.md` is a symlink to this file — edit `CLAUDE.md` only.
> Health-specific conventions, supplementing the universal standards in the
> `data-cleaning-standards` skill. The source catalog (every chosen source,
> its links, decisions and caveats) and the bronze plan live in
> [`docs/health-data-sources.md`](../../../docs/health-data-sources.md); read
> the entry for a source before touching its bronze or transform.

## What this domain is

Public health data for Georgia: deaths and births (DPH OASIS), hospital
discharges and ER visits, chronic disease and cancer, immunization, health
care access and workforce, facilities, injury, environment and food access.
First gold topic: `health/epa/air_quality_days` (built 2026-10-28). 62 health topics
were approved on `health_data` on 2026-10-30; none is served until `health_data`
merges into staging.
Health-related Census data (SAHIE, ACS insurance and disability, PEP births and
deaths, CRE, QCEW health-care employment) lives in the `census` domain, not
here (docs section H).

## Before the transforms (decided by Shane, 2026-10-27)

- **Done 2026-10-27:** `origin/staging` merged into `health_data`, and the
  pipeline follows the `bronze:` field (Bronze layout, "Shared bronze").
- **Done 2026-10-30:** Data Talk's multi-year windows, by the contract
  `year_window` declaration (Year semantics).
- **Build the `health_facilities` dimension after the first wave of county
  topics**, not alongside them.

## Fact table key columns

Health fact tables carry **two geography FK columns** (in this order, before
`demographic`/categoricals); exactly one is non-NULL per row, and state rows
have both NULL (`HEALTH_DOMAIN_CONFIG` in `src/utils/validators.py`):

| Column | Type | Description |
|--------|------|-------------|
| `year` | `pl.Int32` | Calendar year (see Year semantics) |
| `county_fips` | `pl.Utf8` | 5-digit county FIPS (FK to the global counties dim) |
| `tract_geoid` | `pl.Utf8` | 11-digit 2020-vintage tract GEOID (FK to the global tracts dim) |

Detail levels `states` / `counties` / `tracts` → `HEALTH_DETAIL_LEVEL_FILES`
(`src/utils/transformers.py`); pass it to `export_to_parquet`.

**Facility grain is deferred.** Hospitals, nursing homes and the other
facility topics (docs section D) need a `health_facilities` dimension keyed by
CMS Certification Number (docs D1), a separate project, started after the
first wave of county topics (decided by Shane, 2026-10-27). Public health district
is planned as an enum attribute of the global counties dimension, not a
geography level: district-only tables have no key and are left out (docs
data-model decision 2).

## Data Talk reads only the start of `limitations`

Data Talk's narrator gets a topic's `limitations` cut at the last full stop
before character 500 (`src/datatalk/answerer._truncate_at_sentence`), not at
exactly 500 characters. A caveat it must see ("estimate", a pooled window, the
modelled 2024–2025 county figures) belongs in a complete sentence that ends
before then: check with `_truncate_at_sentence(limitations, 500)`.

## Year semantics

- `year` is the **calendar year**. No health topic goes back before **2000**
  (Shane, 2026-10-23); where a source starts earlier, pull and publish from
  2000 on.
- **Pooled windows** (cancer 5-year, heart and stroke 3-year, OASIS tract
  5-year): `year` is the window's END year; `year_meaning` names the windows
  in words and `year_window={"years": N}` declares them (root `CLAUDE.md`,
  "Pooled windows"). The emitter reads `overlapping` from the gold years. The
  first OASIS tract window used is 2001–2005.
- What the declaration does: MCP planning and Data Talk read it before the
  ACS wording rule and word it as pooled years of data, never a survey
  estimate (`planning.period_is_survey`). Overlapping windows (the atlas)
  get no trend test or offer, a `period_windows:` narrator line (latest
  window unless a change is asked), an MCP `overlapping_windows` advisory and
  a Data Explorer chart note. Back-to-back windows (OASIS tract) keep trends
  across windows, each point one window. A single window (cancer) has no
  change over time. Data Talk answers a year inside a window with that
  window. The `year` description wording no longer matters to Data Talk.

## Suppression and small cells

- Every source has its own rule (docs data-model decision 6): OASIS hides
  county rates on 1–4 events and shows counts; OASIS tract exports show counts
  under 5 as `0-4`; MIOV shows 1–9 as a range; cancer suppresses under 16;
  CMS uses footnote codes. Most topics need `zero_is_real=False` or an
  explicit `null_meaning`.
- **Small-cell rule (decided by Shane, 2026-10-27): inherit each
  publisher's suppression,** as education and census do. The platform adds no
  blanket rule, and no disclosure rule is registered for `health` in
  `validators.py` (only `immigration` has one: its sources are person-level
  records). OASIS's race × ethnicity by cause counts of 1–4 in small counties
  are published as OASIS publishes them. Three targeted rules cover what the
  platform's own work could reveal beyond the publisher:
  - tract YPLL (below);
  - never undo a publisher's suppression: no residual, sum or rate that
    reveals a suppressed cell (for example, a state total minus the tract
    cells OASIS shows is never stored as a row or spread into the `0-4`
    cells, and a `race_unknown` residual is not computed where a race
    group's count is suppressed);
  - complementary suppression of tract cells against the county totals
    (see OASIS tract topics).
- **Tract YPLL (decided by Shane, 2026-10-27):** NULL YPLL 75 wherever the
  tract's deaths are `0-4` in the same window. OASIS publishes YPLL there,
  which can reveal one person's age at death. Record the masked count on the
  manifest, give the cells a `null_meaning`, and say in `limitations` that
  tract YPLL no longer sums to the state.
- Model-based and computed estimates (PLACES, SAHIE, the smoothed CDC atlas
  rates, MIOV modeled rates) say "estimate" or "our calculation" in
  `limitations` and `usage`.
- **A pooled figure never rebuilds a withheld rate** (2026-10-30). OASIS
  withholds a rate or percent on 1-4 events (`-5`) but shows the count and
  the population, so an OASIS topic whose pooled numerator is that event
  count declares `pooled_min_count=rt.pooled_min_count(events)` (count 5,
  OASIS's rule as the reason): MCP `weighted_rate` and Data Talk give no
  figure combined from 1-4 events (a pooled 0 stays 0). A group whose rows
  all withhold their own rate gets none either, with no declaration (YPLL;
  `all_other_causes`, which has no rate).
  - Declared (18): the three death cause topics, dementia and overdose
    deaths, discharges and ER visits by cause, dementia discharges and ER
    visits, overdose hospital visits, STI and congenital syphilis (cases),
    infant and fetal deaths, birth outcomes and both ACSC topics
    (percents), and births (the fertility rate).
  - Not declared: YPLL (its numerator is years; OASIS's rule counts deaths,
    which the table lacks), the payer shares (our calculation; OASIS hides
    no payer count), topics with no pooled figure, and the non-OASIS
    sources. MIOV, the atlas and cancer have no pooled figure; CMS hides
    the counts themselves on fewer than 11 beneficiaries or users, so no
    rate is withheld beside a published count.
  - Our own masks (the 20% race mask, decision 4) NULL the counts as well,
    so their rows drop out of a pool as half-published.

## Demographics (OASIS and wherever they apply)

Decided 2026-10-23 (docs "OASIS: modules, measures and tract exports"):

- **One request per breakdown, never crossing anything else:** none (totals),
  race × ethnicity **crossed**, sex, SES vulnerability, and where a page offers
  them payer and the birth-specific lists (mother's age, gestational age,
  birthweight), each on its own. The race × ethnicity response also carries
  the race-only and ethnicity-only rows.
- **Age and education are cut** as breakdowns everywhere (including the
  mother's education). Age was pulled once, as the input to county life
  tables (age × sex and age × race × ethnicity, all causes, from mortality and
  population); that topic was dropped (below), and the files stay in bronze.
  Mother's age stays: it is a birth breakdown, not the person's age.
- **Gold mapping:** the `demographic` column (§5 of `data-cleaning-standards`)
  carries category `race` built from the race × ethnicity cross in the
  platform's convention (`hispanic` of any race; non-Hispanic `white`,
  `black`, `asian`, `native_american`, `pacific_islander`, `multiracial`),
  plus `race_unknown` = total minus the known groups so the groups add up;
  category `gender` (`male`, `female`); and `all`. OASIS's own race groups
  (which include Hispanic people) stay in bronze. Payer and the birth lists
  are their own categoricals with an `all` total.
- **OASIS SES and payer "rates" are invalid:** every group's rate uses the
  same denominator as the total (the whole place's population; checked for
  deaths, discharges, ER visits, dementia discharges and births, 2024).
- **Rate/count split (decided by Shane, 2026-10-27):** each OASIS module whose
  headline is a population rate (deaths, overdose and dementia deaths,
  discharges, ER visits, overdose visits, dementia discharges and ER visits)
  becomes a rate topic: the race groups and sex, key metric the age-adjusted
  rate, with the count and population beside it. **SES rows stay in bronze:
  no SES count topic**, because counts without a population per group
  mislead (Fulton's least vulnerable tracts have the most deaths). **Payer
  rows go in a `..._by_payer` topic** (the hospital modules and births). Its
  key metric is each payer's **share** of the total (decided by Shane,
  2026-10-27): the payer's count ÷ the all-payer count for the same place,
  year and cause, `unit: proportion`, with the two counts beside it as its
  `metric_component` numerator and denominator. The denominator is every stay
  (visit, birth), including unknown payer, so the payers' shares sum to 1; the
  `all` row's share is 1, and a zero denominator gives NULL. The share is our
  calculation (OASIS publishes the counts), so `limitations` says so.
  Percent-headline modules (preventable conditions, birth
  outcomes) and those whose rates divide by births (fetal and infant deaths)
  are not covered: whether their SES and payer figures are valid is checked at
  their transforms, and an SES category in the demographics dimension waits
  on that.

## OASIS (Data Table Tool + Mapping Tool)

- **Endpoints.** Each Data Table Tool page `https://oasis.state.ga.us/dtt/<module>`
  posts JSON to `/dtt/<Module>/GetData`, built by its script
  `/dtt/js/wq.page.<module>.js` from option lists `/dtt/data/*.json`. The page
  sets a session cookie and embeds an anti-forgery token it sends with each
  request; no login. The extractor (`src/etl/health/oasis/`) builds payloads
  from those same files (`_dtt.py`), so a request is what the page would send.
  Only the controls a page actually has are breakdowns: births have no sex
  list, pregnancies offer only mother's age, race and ethnicity, STD has no
  payer or SES (checked 2026-10-23).
- **One call returns every selected measure,** and bronze keeps them all, but
  rates cost time: a race × ethnicity request of 160 places × 5 causes took
  12 s for deaths alone and 85 s with all 8 measures.
- **Slow.** One request at a time, long timeouts (900 s), retries with backoff;
  a failure is logged and a re-run fills the gap.
- **Cell codes** (`_dtt.NEG_CODES`, from the page's `NEG_TIPS`): `null` means
  **zero**, never missing. `-5` is a rate on 1–4 events (suppressed); `-1`,
  `-2`, `-3`, `-4`, `-6`, `-7`, `-8` are other "no value" reasons. All of them
  are NULL in gold with a matching `null_meaning`. The standard-ratio measures
  (SMR/SDR) are significance flags, not ratios; skip them, and skip the
  "percent by cause" and "percent within state" measures (computable).
- **Summary rows.** OASIS adds "Selected … Total" rows for every list with
  more than one value and a "County Summary" row for several counties; the
  decoder flags them (`DecodedRow.is_summary`). The births and ACSC modules
  return their whole value list twice (the page reads the first copy; the
  second is a display copy, with floats rounded, `null` as 0 and `-5` as `*`). The
  ACSC module has its own Total ACSC row but no all-causes row. The infant
  (period) module returns a Selected Causes Total (the sum of the selected listed
  causes; checked 2026-10-29), and so do the ADRD deaths, discharge and ER
  modules, counting each event once (Lewy bodies and corticobasal are also
  inside G31.8).
- **Rates exist only on some rows:** age-adjusted rates only for all ages;
  every rate is invalid for SES and payer; OASIS hides rates on 1–4 events.
  Keep hidden rates NULL; never recompute them from counts.
- **All-causes hospital rates (decided by Shane, 2026-10-27):** OASIS hides
  the age-adjusted rate of `All Causes` (`-3`) for Georgia and 83–142 counties
  a year in discharges, and 2–84 counties in ER visits (Georgia's ER rate is
  published every year). The age-adjusted rate
  stays the key metric anyway, NULL on those rows with a `null_meaning` saying
  OASIS withholds it, with the crude rate and count beside it. The
  deduplicated (people) measures stay in bronze.
- **Age-adjusted key metrics have no `metric_component` (decided by Shane,
  2026-10-27).** Deaths and population compose the crude rate, not the
  age-adjusted one: tagged, they would make Data Talk test the crude rate
  under the age-adjusted rate's name. Tagging deaths alone changes nothing in
  the analysis (it weights only by a tagged denominator) and would tell API,
  MCP and Data Talk users that deaths is the age-adjusted rate's numerator.
  Untagged, Data Talk compares the rate values: trends over 3+ years and
  relationships across counties are tested; two places in one year get a
  side-by-side comparison with no verdict. The crude rate gets `pooled_rates`
  (count ÷ population) so places combine correctly. This is the precedent for
  every age-adjusted rate on the platform.
- **YPLL (decided by Shane, 2026-10-27):**
  - Units: YPLL years `count` (OASIS counts each death at the middle of its
    year of age, so values end in .0 or .5; half-years pass the validator),
    the YPLL rate `rate_per_population`.
  - **YPLL years is never a `metric_component`.** Data Talk's Poisson
    comparison would treat each lost year as an independent event; years come
    in clumps (an infant death adds 74.5). Georgia 2024: the real variation is
    at least 32 times what that model assumes, so its ranges would be at
    least 5.6 times too narrow. The YPLL rate gets `pooled_rates`: YPLL ÷
    population under 75. That population is OASIS's population module (age
    rows under 75 summed), which reproduces OASIS's 2024 YPLL rates exactly
    (Georgia 10,454,609; Fulton 1,028,058).
  - **Built 2026-10-28:** `premature_death_ypll_nchs_rankable`, through
    `src/etl/health/oasis/_ypll.py`, which wraps `_rate_topic.py`; and
    `premature_death_ypll_georgia_rankable`, the Georgia Rankable list (57
    causes). Its all-cause rows equal the NCHS topic's exactly.
    - Sex-specific cancer YPLL rates divide by both sexes on the all and
      race rows (OASIS's rule).
    - Accidental poisoning was the largest cause of years lost in 2020 and
      2022–2024, not every year. Say "in 2024".
    - `_ypll.RATE_CODE_REASONS[-3]` says what fires it: the deaths, not
      the years lost, exceed the population under 75 (2 rows a topic).
      Fixed at the 2026-10-29 helper pass; the Georgia topic's override is
      gone.
    - `ypll_rate_per_100k` is per 100,000 residents under 75.
      `num_population_under_75` sums the 17 age groups under 75 from the
      age-sex and age-race-eth responses. It reproduces all 1,776,277
      published rates for 2000–2025.
    - OASIS withholds the rate (`-5`) exactly on rows with 1–4 deaths.
    - The no-population mask uses the population under 75 (32,470 cells).
    - **Race mask (decision 3):** the matching deaths topic's county-years,
      measured on deaths. `_ypll.death_unknown_shares` reads the all-cause
      `Deaths` decoded beside YPLL (check-only), and
      `_ypll.mask_unknown_race` NULLs the race groups' years lost and rate
      on every cause (population under 75 kept). 52 county-years in both
      topics, equal to the deaths topics' (checked 2026-10-30). The table
      has no deaths, so `_ypll.race_mask_checks` lists the masked
      county-years in the contract (`shared_quality_checks(causes,
      race_masked=...)`); `build_gold` returns the shares as a third value.
      `_ypll.race_counties_exact_check` (within `TOLERANCE`) sits beside the
      bounded check.
    - Both dementia moves are caveated in years lost
      (`dementia_shift_ypll_lead`, `dementia_second_move_ypll_sentence`):
      small, since most dementia deaths are at 75 and over. The residual
      jumps show.
  - One county YPLL topic per rankable cause list:
    `premature_death_ypll_nchs_rankable` (the national list researchers
    recognize; matches CDC and other states) and
    `premature_death_ypll_georgia_rankable` (names the causes people ask
    about: in 2024 accidental poisoning, mostly overdoses, is the largest
    single cause of years lost, which NCHS folds into "unintentional
    injuries"). Key metric the YPLL rate, YPLL years beside it.
  - `premature_death_ypll_tract` (all causes, 5-year windows) headlines YPLL
    years: no tract rate is published.
- **Rural / Non-Rural** rows in the geography list are skipped.
- **Tract exports** come only from the Mapping Tool
  (`/gis/TrendableMaps/agsMortTrend.aspx`, `agsDrugODTrend.aspx`): Census Tract
  → Get Map → Save Data, an Excel file per measure and fixed 5-year window, on
  2020 tracts; counts under 5 are `0-4`. Counts, YPLL 75 and average age at
  death only (no tract rates).

### OASIS rate topics: the shared helper

`health/oasis/deaths_by_cause_nchs_rankable` (built 2026-10-28, the pilot)
set the pattern. Every OASIS rate topic goes through
`src/etl/health/oasis/_rate_topic.py`; its docstring lists what a topic
supplies (a `RateTopic`, `RateMeasures`, a `CauseList`, pins, prose,
column specs and quality checks).

- Rows: Georgia (OASIS's own `Georgia` row) plus 159 counties ×
  `demographic` (`all`, 7 race groups, `race_unknown`, `male`, `female`) ×
  cause.
- `num_population` comes from OASIS's population module, so the topic's
  `bronze:` list adds `health/oasis/dtt_population`. Count ÷ population
  reproduces every published crude rate; the run checks it.
- A cause list over 20 values must author its enum (`CauseList.valid_values`):
  the emitter infers an enum only up to 20 values, and without one the
  contract declares no `all` total.
- OASIS never suppresses a death or hospital count (the run stops
  otherwise), so the `race_unknown` and `all_other_causes` residuals undo no
  suppression. The helper NULLs a residual wherever a component carries a
  code. **STD is the exception:** it hides county counts of 1–4 (`-7`) and
  groups under 100 residents (`-6`); see "OASIS sexually transmitted
  infections".
- Summary rows are cross-checks only. County Summary equals Georgia; each
  Selected … Total equals its All row; counties add up to Georgia, except
  a race group in a year the race mask NULLs some of its county rows
  (`race_group_counties_bounded_by_georgia` bounds those).
- **No-population mask:** where `num_population` is 0, OASIS shows rates
  of 0. Both rates are NULL there, our mask, recorded per column and year.
  Each topic wires the `null_meaning` count, `no_population_check` and
  `NO_POPULATION_SENTENCE`. In the death topics the count is taken after the
  race mask (`served_no_population`: rows with population 0 and 0 deaths),
  and the sentence says the count stays 0 unless the race mask NULLs it
  (588 such counts in NCHS, 672 in Georgia Rankable, 1,008 in Detailed, 160
  in dementia, 24 in overdose; YPLL 588 and 672);
  `check_served_no_population` ties the parts to the mask's tally. YPLL
  must apply the same rule to its own denominator (population under 75).
- A `-2` on an age-adjusted rate also occurs when any age group of the
  place and group has no population, so a crude rate can stand beside it.
  56% of rows with at least one death have no age-adjusted rate (the
  catalog's 18% probe covered 3 causes in 8 places).
- The smaller race groups' series break before 2015 (multiracial
  2007–2009, native_american 2005–2008, `race_unknown` 2000–2006):
  caveated in `limitations`; decision 3's race mask (below) NULLs the race
  groups where `race_unknown` passes 20%.
- **Race mask in the death topics** (Shane, 2026-10-29, decision 3; applied
  2026-10-30; one 20% rule with no minimum-events floor, Shane 2026-10-30,
  though some masked county-years rest on 1–4 events). Above 20% `race_unknown` on the place-year's total (cause
  `all`; `drug_type = 'all'` for overdose), every race group's deaths and
  both rates are NULL on every cause of the place-year
  (`_hospital.mask_unknown_race`; rows, `num_population` and the all, sex
  and `race_unknown` rows kept; never Georgia). The three cause topics mask
  the same 52 county-years (10 counties, 2000–2006). Each topic carries the
  mask both ways (`hosp.race_mask_checks`),
  `race_group_counties_bounded_by_georgia` (per race group, Georgia minus the
  unmasked counties lies between 0 and the masked counties' known-race
  deaths, exact where nothing is masked) and
  `race_groups_masked_counties_exact` (`hosp.race_counties_exact_check`:
  over the seven groups it equals them exactly), partition, county and
  hierarchy checks that skip masked rows, and `check_limitations_cut` with
  the mask inside Data Talk's cut. The pooled county crude rate is Georgia's
  for all, male and female, and for a race group only in a year the mask
  NULLs none of its county rows. Usage pools only rows with a count, says
  the formula equals the crude rate wherever OASIS publishes one, and never
  computes it for a single row (that would rebuild a rate withheld on 1–4
  deaths). Until the helper carries them, each topic fits three sentences
  locally: its "add up to all" clause (`RACE_ADD_UP`), "adds no small-cell
  suppression of its own" (`SMALL_CELL`; the race mask is a quality mask)
  and the no-population count clause (`NO_POPULATION_COUNT`); those local
  copies belong in `_rate_topic` at the next helper pass.
- **The run, in order:**
  1. `rt.check_bronze_years`;
  2. for nested lists, `rt.check_page_cause_tree`;
  3. `rt.build_gold`, which reads, checks and finishes each year before the
     next (`build_year`, `attach_geography`, `record_year`, `finish_year`
     with a `CodeTally`);
  4. pins and the no-population proof;
  5. the race mask, then `served_facts`;
  6. `rt.export_by_year`.

  The gold layout comes from `RateTopic` (`standard_columns`,
  `target_types`, `metric_columns`, `natural_keys`, `dedup_keys`). Peaks:
  NCHS 2.1 GB, Georgia Rankable 2.3 GB, Detailed 3.3 GB (7 min).
- `decode_file` returns row dimensions in the page's rule order, with a
  filled one at its position, so a one-cause batch concatenates.
- **Nested lists** (OASIS Detailed; the discharge, ER, preventable-condition
  and infant-death detailed lists nest the same way) use `CauseList.nested`,
  `rt.check_page_cause_tree` and `rt.cause_hierarchy_checks`, with `cause`
  `non_additive`. The summary check proves that Selected Causes Total equals
  the sum of the selected listed causes. A module with no Selected Causes
  Total sets `selected_total=False`. Every module checked so far returns one
  (deaths, hospital, ADRD, infant); ACSC's is its own Total ACSC row.
- Death cause topics share `DEATH_MEASURES`, `ALL_CAUSES_DEATH_PINS`,
  `RACE_BREAK_DEATH_PINS` and `race_break_death_prose`.
- **Cause-coding caveats** (decided in the 2026-10-28 run; reversible). Both
  go after the cut, with pinned figures, and the YPLL topics need both.
  - The dementia coding shift, 2014–2016: Alzheimer's deaths nearly double
    while unspecified dementia falls (`dementia_shift_lead`,
    `dementia_shift_pins`). It is in every death cause topic.
  - The second move, 2014–2025: senile degeneration of the brain (G31.1)
    rises from 5 deaths (2013) to 3,947 (2025) while Alzheimer's
    age-adjusted rate falls from 47.8 (2018) to 30.9 (2025); with
    unspecified dementia the three hold steady. `dementia_deaths` pins it.
    - The cause topics use `rt.dementia_second_move_sentence`, which names
      the cause holding G31.1: `all_other_causes` in NCHS;
      `other_nervous_system_diseases` in Georgia Rankable and Detailed
      (1,215 to 5,849, pinned).
    - `dementia_second_move_pins` pins Alzheimer's rate. The YPLL topics use
      `_ypll.dementia_second_move_ypll_sentence`.
    - `tests/test_health_oasis_dementia_caveat.py` keeps the figures equal
      to `dementia_deaths`' pins.
  - The rankable lists' `all_other_causes` jumps in 2008, 2012 and 2015 are
    deaths in no detailed group, probably pending causes; that cause is our
    reading (`residual_spike_sentence`).
- `rt.population_sentence(count_col)` and
  `rt.no_population_sentence(adjusted_coded=True)` word those sentences for
  other count columns and for modules that code the age-adjusted rate `-2`
  on no population.
- The helper docstring's "What a sibling wires" lists what a new topic
  must supply.
- Pooled crude rates (`pooled_rates`) are correct only once
  `fix-weighted-rate-scale` reaches `health_data`: no OASIS rate topic is
  served before that.

### OASIS hospital rate topics

`health/oasis/hospital_discharges_by_cause` (re-run 2026-10-29; 2,105,920
rows, 5 min, 2.0 GB) goes through `src/etl/health/oasis/_hospital.py`, which
the ER, dementia, overdose, payer and ACSC topics share. The helper holds:
- the measures (`EVENTS`);
- the 84-item hospital Detailed tree with discharge and ER glosses
  (`cause_description(causes, module)`);
- the module-aware withheld-total prose and both coverage sentences;
- the ER one-year drops (`ER_ONE_YEAR_DROPS`);
- `build_gold(..., race_from, drop, before_year, after_drop)`;
- the drop rules (`DropRule`, `drop_rules`, `no_icd10cm_rules`);
- the race mask (`mask_unknown_race`, `race_mask_checks`, `skip_null_rows`);
- the shared partition, county, grid and dropped-row checks.

Rules for the topics:
- A discharge is one inpatient stay of a Georgia resident in a Georgia
  non-federal hospital, by county of residence, counted per stay. Stays in
  other states' and federal hospitals are not counted, so border counties
  look low (Dade 458 against Georgia's 9,871 per 100,000 in 2024).
- **Race groups only from 2016:** no ethnicity before (checked every run).
  Unknown ethnicity is 3.2% (2024) to 13.3% (2016) of Georgia's stays.
- **Race mask (Shane, 2026-10-29, decision 3):** above 20% unknown on cause
  `all`, every race group's count and rates are NULL on every cause of the
  place-year. 168 county-years; never Georgia. Pins and the no-population
  proof run before the mask; `served_facts` after it, and `served_race_pins`
  re-checks the race-group pins the prose quotes against the served gold.
  `counties_add_check` (`skip_null`) leaves out a race group with a masked
  county; `race_county_checks` keeps it tested: per group, Georgia minus the
  unmasked counties lies between 0 and the masked counties' known-race
  count, and over the seven groups it equals that exactly. The prose uses
  `counties_add_up_sentence` and `RACE_POOL_SENTENCE` (pool only rows with a
  count; a race group pooled over counties is not Georgia's). "Highest"
  sentences use `highest_row` (ties broken by the natural key, tied causes
  named), so a re-run reproduces the contract byte for byte.
- Pickens 2012–2014, 12 small counties' low 2000, and Rabun's 2021
  native_american crude rate (37 stays, 38 residents) are pinned and
  caveated (our reading).
- The all-cause age-adjusted rate is withheld (`-3`) for Georgia every year
  and for 83–142 counties a year (as decided). On no-population rows OASIS
  codes the age-adjusted rate `-2`, so the mask touches only the crude rate.
- **Codes in years they couldn't be recorded have no rows (decision 1):**
  `lack_of_oxygen_to_the_fetus` from 2016 (P20–P21 is not in ICD-10-CM).
  Each drop is proved on the bronze-built frame (0 everywhere) and recorded
  as filtered. The other ICD-10-CM breaks are pinned and caveated.
  `covid_19` is 0 everywhere before 2020 and keeps those rows: the disease
  did not exist, so the zeros are true, unlike a code that could not record
  a condition people had.
- `_hospital.py` still calls three private `_rate_topic` functions; a
  `race_from` option in `_rate_topic` would retire them.
- `health/oasis/er_visits_by_cause` (2,025,280 rows, 2002–2025): an ER
  visit here is one that did not end in admission. Admitted ER patients are
  discharges (DefMorb: "mutually exclusive"), so the two never overlap.
  - Unknown ethnicity is 5.9% to 16.4% of Georgia's visits; 146
    county-years are masked.
  - ER's ICD-10-CM breaks differ from discharges (substance use 4,329 →
    38,036; HIV halves). `sids` is 0 from 2016, but R95 exists in
    ICD-10-CM, so it is kept and caveated.
  - 11 one-year county drops (Walker 2007 the largest) are pinned in
    `_hospital` and caveated.
  - `unintentional_poisoning` and `alcoholic_liver_disease` step up in 2016
    and stay (in `ICD_SHIFT`). Six southwest Georgia counties' 2011–2013
    cancer and anemia spike (Thomas 12 → 510 → 31) is pinned and caveated
    (our reading).

### OASIS dementia deaths

`health/oasis/dementia_deaths` (built 2026-10-28; 732,160 rows, 1.5 min)
goes through `_rate_topic.py` plus `src/etl/health/oasis/_adrd.py`, which the
two hospital ADRD topics will share.

- Race mask on all ADRD deaths (cause `all`): 35 county-years, 19
  counties, 2000–2006.
- Deaths are counted by underlying cause only. `all` is OASIS's own "All
  ADRD Causes", which includes Parkinson's, Huntington's and CJD (said
  inside the cut).
- The 8 groups add up to `all` exactly. Subtypes never exceed their group.
  `cause` is `non_additive`.
- Nine causes never have a death and are dropped: F02 is never an
  underlying cause, and the rest are ICD-10-CM-only codes.
- `alzheimers_disease` is identical to the three mortality cause topics.
- Both dementia coding moves (2014–2016, and senile degeneration 2014–2025)
  are caveated; the total shows no break.

### OASIS payer topics

`health/oasis/hospital_discharges_by_payer` (2,354,240 rows, 2000–2025),
`er_visits_by_payer` (2,192,960, 2002–2025) and `births_by_payer` (15,200,
from 2008) go through `src/etl/health/oasis/_payer.py`, which reads only
through `_rate_topic`'s public functions.

- Key metric `pct_of_<event>` (Shane's decision): our calculation, with both
  counts as `metric_component`s, NULL only where there are no stays. `payer`
  is `non_additive` for the denominator only.
- **No `all` payer row (Shane, 2026-10-29, decision 5b):** its share was
  always 1 and its count is `<count>_all_payers`, on every payer row. Checks
  (the seven payers add up to it, `no_total_row`) and pins read that column;
  births' denominator equals the `births` gold, and the hospital ones equal
  the cause topics. **`payer` is a contract partition** (Shane, 2026-10-30;
  `_payer.payer_partition`, `partitions=` in each transform): a no-total
  column whose shares add up to 1, so the Data Explorer charts every payer as
  a line by default (narrowable to one), MCP pins no payer and Data Talk
  gives the full mix when no payer is named. Its sum-to-1 check is authored
  as `payer_shares_add_up_to_one` (`share_quality_checks`; renamed from
  `shares_add_up_to_one` so the emitter keeps it instead of deriving its
  own).
- The payer list is pinned: the same 8 labels on every module's page and in
  every year. The 7 payers add up to All Payors exactly, and OASIS never
  suppresses a payer count.
- **Payers before they were recorded have no rows (decision 5a):**
  PeachCare 2000–2005 for discharges and 2002–2005 for ER
  (`peachcare_rules`); births: Medicare only in 2013–2014 and PeachCare only
  in 2013, 2014 and 2016 (`BIRTH_PAYERS_RECORDED_IN`; the 2003 certificate
  has no box for either). `PayerTopic.drop` carries the rules.
- `lack_of_oxygen_to_the_fetus` has no rows from 2016, as in the cause
  topics. Admitted ER visits are counted in the discharge payer topic.
- Statewide payer coding shifts (2006, 2007, 2016, 2023, 2024) are pinned
  and caveated. County-year coding blocks use `_payer`'s shared screen with
  each topic's thresholds and pins (43 discharges, 154 ER, 129 births;
  Dougherty 2016, Cobb 2007 at 81.7% self-pay).
- `births_by_payer` starts in 2008: payer was recorded only as Medicaid or
  unknown in 2000–2004, not at all in 2005–2006, and 75.5% unknown in 2007.
  Those years are checked on bronze every run and recorded as filtered.

### OASIS preventable hospitalizations (ACSC)

`health/oasis/preventable_hospitalizations` (1,626,560 rows, 2000–2025) and
`preventable_er_visits` (1,462,080, 2002–2025) go through
`src/etl/health/oasis/_acsc.py`.

- OASIS's ACSC headline is a **percent of all stays** of the same group
  (DefACSC: ACSC stays ÷ all stays × 100), not a population rate. The run
  proves it on every row. Key metric `pct_of_all_discharges` (ER:
  `pct_of_all_er_visits`), with both counts as `metric_component`s. The two
  ACSC percents are not comparable.
- The conditions are exclusive (first found). `condition = 'all'` is
  OASIS's own Total ACSC row; `non_additive`.
- **Payer and SES percents are valid here** (each group divides by its own
  stays). Payer is a one-way categorical and keeps its `all` row (a real
  percent). PeachCare payer rows before 2006 are dropped (5a). SES rows stay
  in bronze until there is an SES demographic category (decision 6 waits on
  DPH).
- OASIS withholds the percent (`-5`) exactly on 1–4 stays. Our no-stays
  mask NULLs the 0% where a group had no stays.
- **Decision 1:** no rows of cervical cancer from 2016, congenital syphilis
  from 2016 (inpatient) or pulmonary tuberculosis from 2017
  (`_acsc.UNRECORDED_FROM`); the ER topic leaves out
  `skin_grafts_with_cellulitis` and `congenital_syphilis` altogether
  (`REMOVED`; their definitions can't count an ER visit).
  `nonpulmonary_tuberculosis` has stays after 2017 and is kept.
  `failure_to_thrive` is kept: one stay in 2021 (DeKalb) shows the code can
  be recorded, so the rule doesn't apply; its 0s are true counts of OASIS's
  definition, which rarely captures it in ICD-10-CM (our reading).
- **Race mask:** measured on the all-cause denominator, so the masked
  county-years match the cause topics' (168 and 146); both counts and the
  percent are NULL there, and `_acsc.race_mask_null_meaning` names the all,
  sex, payer and `race_unknown` rows as kept (there is no population
  column). `_acsc.quality_checks` bounds each race group's county counts and
  sums the seven exactly, for both counts. Race groups only from 2016.
- The ER module collected no ACSC visits in 2000–2001 (checked, not served).
  Its denominators equal `er_visits_by_cause` and `er_visits_by_payer` gold
  (NULL-aware, checked every run), so build those first. ER's ICD-10-CM
  breaks differ from inpatient: kidney and urinary infections fall from
  85,879 to 8,966, and the total breaks by sex.

### OASIS birth outcomes

`health/oasis/birth_outcomes` (built 2026-10-29; 270,240 rows, 2000–2025)
goes through `src/etl/health/oasis/_birth_pct.py`, which `breastfeeding`,
`maternal_tobacco_use` and `prenatal_care` reuse.

- `outcome`: `low_birthweight`, `very_low_birthweight` (inside low) and
  `preterm`. No total; `non_additive`.
- Key metric `pct_of_births`, with both counts as `metric_component`s. The
  percent equals count ÷ births except preterm 2008–2014 and all outcomes in
  2021, where OASIS leaves unknowns out of the denominator (at most 0.011
  points for Georgia). Proved every run.
- **Payer is one-way and starts in 2008** (Shane, 2026-10-29, 5c, as
  `births_by_payer`). Medicare rows exist only in 2013–2014 and PeachCare
  only in 2013, 2014 and 2016 (5a: 0 births in every place in their other
  years, checked on bronze; the 2003 certificate has no box for either).
  **Payer and SES percents are valid** (each group's own births); SES rows
  stay in bronze.
- OASIS withholds the percent (`-5`) exactly on 1–4 events. Our no-births
  mask NULLs the 0% where a group had no births. The 20%-missing rule (below)
  masks no row here.
- **Race mask** (decision 3, the births topic's share;
  `_birth_pct.mask_unknown_race`): race groups' percent, count and
  `num_births` are NULL in the 97 county-years (2000–2012) where over 20% of
  births lack race: 2,037 rows, 905 percents. `num_births` equals the births
  topic's, NULLs included.
- Keeping `num_births` tagged as the denominator is a carried owner judgment
  (Codex asked to untag it on 2026-10-30); the births column states the
  preterm 2008–2014 and 2021 exception.
- Breaks, caveated inside the cut: preterm falls in 2008 (14.1% → 11.9%,
  the revised certificate, our reading); Catoosa, Dade and Walker
  birthweight is inflated in 2008–2010 and 2012.

### OASIS prenatal care and breastfeeding

All three go through `_birth_pct.py` in **known-status mode**
(`known_status`): their percents divide by births with the item recorded,
not all births (proved per row), so neither count is a `metric_component`.

- `health/oasis/prenatal_care` (270,240 rows, 2000–2025): `care_measure` is
  `inadequate_kotelchuck` (the headline, the steadiest), `late_or_no_care`
  and `fewer_than_5_visits`; they overlap, so it is `non_additive` with no
  total. OASIS codes `-4` (over 20% missing) on every row in 2008–2014, and
  in 2007 for two measures: NULL there, rows kept. The certificate changed
  in 2007, so compare within 2000–2006 or from 2015. Recording artifacts
  (late care in 2016 and 2019; Catoosa, Dade and Walker 2024–2025; Glynn
  2015–2021) are caveated. 0-of-0 mask (`zero_of_zero`): 73 rows, percent
  and count NULL.
- `health/oasis/breastfeeding` (48,640 rows, 2013–2025): breastfed at
  hospital discharge. Every 2000–2012 cell is `-4`, so the topic starts in
  2013 (checked every run). 0-of-0 mask (`mask_no_known_status`,
  `zero_of_zero`): 163 rows, percent and count NULL. County recording jumps (Fayette, Lowndes,
  Clarke) are pinned and caveated. Hall's 98–99% plateau (2013–2023, then
  84.0% and 76.4%) and Georgia's 2024 fall (83.7% → 80.7%) are caveated and
  checked.
- `health/oasis/maternal_tobacco_use` (90,080 rows, 2000–2025): tobacco use
  in pregnancy, again out of births of known status (exact only in 2009).
  The mid-2007 certificate break (NCHS: not comparable) is served across,
  with "compare from 2008".
- **OASIS's 20%-missing rule, per row** (decision 4;
  `_birth_pct.mask_missing_share`): where more than 20% of a row's births
  have an unknown value (births − count ÷ percent), the percent and count
  are NULL and `num_births` is kept. In known-status mode a 0% or withheld
  row is masked too where its breakdown's bound (`known_status_bound`: the
  place's known-status births less the other groups' lower bounds) proves it
  over 20% unknown (orchestrator's extension, 2026-10-30); a row no bound
  settles can't be tested and stays. `race_unknown`'s count is NULL where an
  input is. Pins are checked before the masks; quoted figures are taken
  after. Masked:
  - prenatal 1,530 rows (1,156 by the percent; 374 bounded, 101 at 0% and
    273 withheld; 154 county totals, Georgia's unknown payer from 2015, the
    border Kotelchuck rows 2024–25), the 73 0-of-0 counts, plus 227
    `race_unknown` counts;
  - breastfeeding 725 (384 by the percent: the 20 county totals of 2013–14,
    Georgia's unknown payer in 10 years and 354 county group rows; 341
    bounded, 72 at 0% and 269 withheld, Glynn 2013 among them), the 163
    0-of-0 counts, plus 89;
  - tobacco 236 (211 by the percent, 42 county totals; 25 bounded, 6 at 0%
    and 19 withheld, Georgia's unknown payer in 2016 and 2019) plus 43.

  It is a quality mask, not disclosure control. A masked count is not
  rebuilt: `race_unknown` is NULLed with it, so a masked `all` count cannot
  be summed from its race rows. Sums across counties or groups fall short
  where a mask applies, and the add-up sentences say so. The 0-of-0 rows
  lose their count too (orchestrator, round 2: all their births are of
  unknown status); they are tallied apart as `zero_of_zero_rows` and pinned
  in `count_null_only_where_masked`.
- **Race mask** (decision 3, the births topic's share): race groups'
  percent, count and `num_births` are NULL in the 97 county-years of
  2000–2012 (prenatal 742 counts / 295 percents; tobacco 679 / 307; none in
  breastfeeding). The `race_unknown`, all, mother's age and payer rows are
  kept.
- Shared checks bound every NULL: `births_null_only_where_race_masked`,
  `count_null_only_where_masked` (pinned to the masks' tallies, 0-of-0
  counts included), `masked_where_bound_proves_over_20_percent_unknown` and
  `no_zero_percent_without_known_status`; the last two read a masked count
  as 0 known-status births, so no place-year is skipped. Where a mask NULLs
  part of a sum, `counties_bounded_by_georgia_*` and
  `{race_groups,mother_ages,payers}_bounded_by_all_<count>` keep it tested:
  the total minus the published parts lies between 0 and the NULL parts'
  births.
- Payer as in birth outcomes. SES stays in bronze.
- `race_unknown` has no percent: OASIS's unknown-ethnicity cell equals it
  only outside 2008–2016.

### OASIS infant deaths

`health/oasis/infant_deaths` (built 2026-10-29; 4,347,200 rows, 2000–2025)
goes through `src/etl/health/oasis/_infant.py`, which
`infant_deaths_birth_cohort` can share.

- Key metric `death_rate_per_1k_births` (deaths ÷ live births × 1,000), with
  `num_deaths` and `num_births` as `metric_component`s. Births from
  `dtt_birth` reproduce every published rate on the all and race rows.
  `num_births` is NULL on sex and `race_unknown` rows (the births module has
  no sex breakdown; deriving it would be our calculation).
- Deaths carry the **infant's** race (equal to `dtt_mortality`'s under-1
  deaths in every cell, checked every run); births carry the **mother's**.
  This is said inside the cut.
- `age_at_death` (`all`, neonatal, early and late neonatal, postneonatal)
  keeps neonatal, so it is `non_additive`. The causes nest (4 groups, 14
  listed causes, `all`), and 11–19% of deaths fall in no group.
- **SES rates are valid here** (each divides by the group's own births). SES
  rows stay in bronze; the period module has no payer list.
- OASIS's 2010 under-reporting and the county race break (2000–2012) are
  pinned and caveated.
- The transform runs in two stages (build, then `os.execv` into
  emit-and-validate) to stay under 3 GB (peak 2.9 GB). A lazy validator
  would retire that. Shared pieces come from `_births` (`require_equal`,
  `Layout`).
- **Race mask** (decision 3; the two-event rule, 2026-10-30), each share
  measured on all causes and ages:
  - a race group's deaths are NULL where the deaths' share (the infant's
    race) is over 20%; a place-year with no deaths keeps its 0s;
  - its births are NULL where over 20% of live births lack the mother's race
    (the births topic's 97 county-years), never on the deaths' share alone;
  - the rate is NULL where either count is; the all, sex and `race_unknown`
    rows are kept.

  182 place-years, 2000–2018, never Georgia: 109 on deaths (72,485 cells),
  97 on births (64,505), 24 both. Applied per year after the pins. Checks:
  the deaths half both ways; the births half where births are published,
  and its converse on the 97 county-years listed in the contract
  (`births_null_only_where_births_mostly_unknown`); all-or-none per
  place-year. Race groups' county deaths and births are bounded.

### OASIS sexually transmitted infections

`health/oasis/sexually_transmitted_infections` (2000–2023; 386,240 rows after
the 2026-10-29 decisions) goes through `src/etl/health/oasis/_std.py`, not
`rt.build_gold`, because STD counts are suppressed. `congenital_syphilis`
reuses it.

- OASIS hides county counts of 1–4 (`-7`) and groups under 100 residents
  (`-6`), state included. No county count of 1–4 reaches gold,
  `race_unknown` aside.
- **`race_unknown`, the looser rule (Shane, 2026-10-29):** NULL only where
  OASIS hides a count it subtracts (all, hispanic or a non-Hispanic race).
  Where OASIS hides only its own unknown cells, its identities give the same
  figure from its own table. This publishes 3,087 values the strict rule
  withheld; county `race_unknown` can be 1–4.
- **Rows that cannot exist are dropped** (`_std.apply_drops` proves each
  count is 0 and records the rows as filtered; `value_coverage` gives the
  years):
  - unknown-latency syphilis from 2014 (OASIS folds it into late latency);
  - neurosyphilis from 2006;
  - `pacific_islander` 2000–2007 and `multiracial` 2000–2007 and 2009,
    which no case report recorded (2009 is our reading).
- **Race mask at 20% unknown (Shane, 2026-10-29):**
  - The share is `race_unknown` ÷ all on `infection = 'all'`. Where
    `race_unknown` is NULL it is bounded exactly on OASIS's whole race ×
    ethnicity table of the place (`_std.unknown_share_bounds` /
    `table_bounds`: 32 cells, 12 identities, scipy's `milp`, which
    statsmodels brings in) and masked only where surely above 20%;
    county-years whose total OASIS hides are assessed too.
    `check_identities` proves the 12 identities every run.
  - **Joint program (orchestrator's ruling, 2026-10-30: any identity OASIS's
    tables satisfy counts).** A place-year its own table leaves straddling is
    bounded again on `_std.JointProgram`: one integer program a year over
    the tables of all STIs and the 10 infections for Georgia, the 159
    counties and County Summary, adding all STIs = the infections' sum per
    cell from 2015 (at least it before; `_std.check_parts_identity` proves
    it on 72,033 published cells), County Summary = the counties' sum and
    Georgia ≥ County Summary. Of the 98 county-years the own table left
    straddling it masks 27 (Echols 2018 among them) and keeps 12; about 75 s
    of the 2-minute run.
  - The mask NULLs the race groups' counts and rates on every infection of
    the place-year.
  - Georgia: 41–53% unknown in 2000–2018 and 22% in 2019–2020 (masked),
    16–18% in 2021–2023. Its race series starts in 2021 (inside the cut).
  - 3,030 of 3,816 county-years are masked (7 with a hidden total); 59 that
    still straddle 20% are left unmasked.
  - Checked both ways on gold: the contract lists the 789 place-years left
    unmasked (one compact row a year) and checks no race-group figure
    elsewhere, a race-group count NULL outside the mask only beside a NULL
    `race_unknown`, and (by the infections' identity) a hidden count there
    fits OASIS's 1–4 (`race_mask_list_checks`).
  - Pool as SUM(cases) × 100,000 ÷ SUM(population) over rows with a
    published count, never for a single row.
- County Summary is the counties' sum. Georgia also counts cases placed in
  no county: 382–472 a year in 2011–2013, none from 2015.
- 10 exclusive infections (8 from 2014) plus `all`, which they add up to
  from 2015. Cases, not people.
- Key metric: the age-adjusted rate. The crude rate (`pooled_rates`) is
  for CDC comparisons.
- Caveats: the 2019 race recording break, Grady Memorial's reporting from
  2016, COVID-19 in 2020, the stated county before 2005, Rockdale's 2000
  count (2,750, about five times 2001–2008, unexplained; it holds the
  highest age-adjusted rate; asked of DPH), and the small race groups'
  2021–2023 fall (multiracial 366 → 108 → 66, native_american
  148 → 103 → 63, pacific_islander 67 → 61 → 34 while all STIs hold;
  probably recording, our reading; pinned, after the cut).

### OASIS pregnancies

`health/oasis/pregnancies` (built 2026-10-29; 74,880 rows, 2000–2025) reads
through `_births` with its own `Source` (module, `geographyPregnancy.json`,
Unknown Georgia County); its local reader copies were retired at the
2026-10-29 helper pass.

- A pregnancy ends in a live birth, a fetal death of any gestational age, or
  an induced termination; multiples count once (DefPregnancy). Pregnancies
  minus births is not a count of terminations, and none is published.
- Key metric `pregnancy_rate_per_1k_females` (per 1,000 females 10–55;
  age-specific on mother's-age rows). No `metric_component` and no
  `pooled_rates`.
- **"Unknown Georgia County"** holds about 6,000 pregnancies a year from
  2023 (0 before), in Georgia's row only. Counties add up to 96% of Georgia
  then, which is said inside the cut. These are probably terminations with no
  county (our reading); the rows are skipped like Rural/Non-Rural.
- Two masks: no residents (589 rows) and nobody aged 10–59 (191;
  `_births.mask_no_residents_10_59`, shared with births).
- **Race mask** (decision 3, every topic with race rows; its own share,
  `race_unknown` ÷ all on `mother_age = 'all'`): over 20%, race groups'
  pregnancies and rate are NULL. 99 county-years, 2000–2012, 20 counties,
  never Georgia; 693 rows. Checked both ways;
  `race_group_counties_bounded_by_georgia` bounds the race groups' county
  sums.
- The race break is as in births, but unknown race persists from 2008.
- **Wiki:** the topic touches abortion. Flag the positioning note when it
  is served.

### OASIS fetal deaths

`health/oasis/fetal_deaths` (built 2026-10-29; 74,880 rows, 2000–2025) reads
`dtt_fetaldeath` through `_births.build_one_way_year` (its own `Source` and
`check_response`), plus `dtt_birth`.

- Fetal deaths at 20+ weeks, by the mother's residence, race and age.
- Key metric `fetal_death_rate_per_1k` = fetal deaths × 1,000 ÷ (live births
  + fetal deaths), proved on every published row. Both counts are
  `metric_component`s; the denominator is our sum of two published counts.
- **SES rates are valid** (each group's own deliveries); SES rows stay in
  bronze. The page has no payer, education or sex control.
- The gestational-age method changed in 2008 (8.49 → 7.37), the race-group
  bias in 2000–2012, and the multiracial break: all pinned and caveated.
- **Race mask** (decision 3, the two-event rule), measured on fetal deaths
  and live births (`mother_age = 'all'`): race groups' fetal deaths are NULL
  where the fetal-death share is over 20% (place-years with none keep their
  0s); the denominator is NULL where either share is, and the rate goes with
  it. 399 place-years, 2000–2025, 122 counties, never Georgia: 328 on fetal
  deaths, 97 on live births (the births topic's); 71 are births-only and
  keep their fetal deaths (28 with none). Checks: the fetal-deaths half both
  ways; the births half where denominators are published, with its converse
  (`denominator_null_only_where_race_mostly_unknown`); all-or-none. County
  fetal deaths and denominators are bounded where masked.

### OASIS congenital syphilis

`health/oasis/congenital_syphilis` (built 2026-10-29; 39,520 rows, 2000–2023;
`bronze:` `dtt_std` + `dtt_birth`).

- Key metric `congenital_syphilis_rate_per_100k_births`, with cases and
  `num_births` as `metric_component`s. Cases × 100,000 ÷ live births
  reproduces every published rate. OASIS never publishes an age-adjusted
  rate for this cause.
- Sex is the baby's (`num_births` is NULL on sex rows). Race groups divide
  by births by the mother's race. OASIS doesn't say whose race or residence
  the cases carry, so the contract says "presumably" the mother's.
- `-6` here means fewer than 100 live births with a case. County Summary
  equals Georgia.
- Georgia: 127 cases in 2023 (101.6 per 100,000 births), up from 23 (17.5)
  in 2015.
- `race_unknown` follows the looser rule: Georgia's is published every year.
- The unrecorded race groups are dropped as in STI; the evidence is the STI
  total in the same responses.
- **Race mask, the two-event rule (2026-10-30):** on the seven race groups
  only (all, sex and `race_unknown` rows kept).
  - Cases: NULL where the case share is surely above 20%, bounded on the
    whole race × ethnicity table where `race_unknown` or all is hidden,
    then, where that straddles, on `_std.JointProgram` with every county's
    table, County Summary and Georgia. 16 county-years: Fulton 2000,
    Gwinnett 2022 and 14 whose total OASIS hides (85 published zeros among
    them). Cobb 2021 is at most 20% on the county tables together and
    kept.
  - Births: `num_births` NULL where the mother's race is unknown for more
    than 20% of live births, read from the births module before the drops.
    97 county-years, 2000–2012, the births topic's own set. Never because of
    the case share.
  - The rate is NULL wherever either count is. A place-year with no case
    has no case share, so its zeros stay. Never Georgia.
- Checked both ways on gold: the contract lists the 16 case-masked and 97
  births-masked place-years (`race_mask_list_checks`). The race mask is
  inside Data Talk's cut (481 characters).
- Pool as SUM(cases) × 100,000 ÷ SUM(births) over rows where both are
  published, never for a single row.

### OASIS births

`health/oasis/births` (built 2026-10-29; 74,880 rows, 2000–2025) goes
through `src/etl/health/oasis/_births.py`, which the other births topics
reuse (`births_by_payer` uses `_payer.py` with `causes=None`).

- Rows: Georgia + 159 counties × one-way `demographic` (mother's race: `all`,
  7 race groups, `race_unknown`) and `mother_age` (`all` + 9 groups), never
  crossed. The contract declares no pair for it: the Data Explorer reads it
  from the data (`/values`) and keeps the other column at `all` (as for
  birth outcomes, prenatal care, tobacco, breastfeeding, fetal deaths and
  pregnancies, payer included).
- Key metric `birth_rate_per_1k_females`, OASIS's Birth Rate: per 1,000
  females 10–55 on all-ages rows, age-specific on mother's-age rows. It has
  no published denominator, so it does not pool and has no
  `metric_component`.
- `general_fertility_rate_per_1k` (births per 1,000 women 15–44) is on total
  rows only, with `pooled_rates`. OASIS's fertility rate on mother's-age rows
  divides by all women 15–44, so it is not carried.
- The births module has no gestational-age or birthweight breakdown (those
  are in the infant cohort module). Payer and SES "rates" are invalid.
- The race recording break: Georgia settles by 2010, counties by 2013. It
  is caveated inside the cut.
- No rate where a group has residents but nobody aged 10–59 (Shane; 195
  cells per rate; `_births.mask_no_residents_10_59`).
- **Race mask** (decision 3): share = `race_unknown` ÷ all births on
  `mother_age = 'all'`; above 20%, the race groups' births and both rates
  are NULL. 97 place-years, 2000–2012, 19 counties, never Georgia. The
  race-break prose quotes OASIS's county figures (Tift 2011) and ends with
  `_births.RACE_MASKED_NOTE`, every births topic's default.
  `race_group_counties_bounded_by_georgia` bounds a race group's county sums
  there. 97 is pinned (`_births.RACE_MASK_PLACE_YEARS`): infant and fetal
  deaths stop unless their births half matches. The check
  `num_births_null_only_where_race_masked` bounds the NULLs. Counties add up
  to Georgia, and race groups to all, except in those county-years
  (`limitations`, `usage`). The fertility rate's `pooled_rates` stays:
  `fix-weighted-rate-scale` gives it its ×1,000 before serving.
- Title "Births (Georgia OASIS)". Not comparable with
  `census/estimated_births` ("Estimated Births (Census PEP)"), which counts
  July-June years per 1,000 residents. That topic was `census/pep/births`
  until 2026-10-30, the first topic name shared across domains; the audit
  then fixed MCP `link_tables(tables=[...])` (a shared bare name returns
  both tables), `TOPIC_NOT_FOUND` suggestions (full keys for a shared name),
  the MCP log line, `generate_contracts.py --topic` (refuses a shared bare
  name) and the Explorer's PNG file name (`health_births.png`). Shane then
  made topic names unique across domains (root `CLAUDE.md`, "Data
  Hierarchy") and the census topic was renamed. The fixes stay as
  defensive code, tested on synthetic specs in
  `tests/test_shared_topic_names.py`.

### OASIS dementia ER visits

`health/oasis/dementia_er_visits` (364,320 rows) covers 2016–2024. **2025 is
held back** (Shane): Georgia falls from 4,141 to 3,070, all in the F codes,
while all-cause ER visits rose. Checked every run, and said inside the cut.
Ask DPH before releasing it.

- Principal diagnosis (`alzheimers_disease` equals `er_visits_by_cause`'s).
  ER visits that end in admission are not counted.
- The 8 groups add up to `all` exactly; only G31's listed subtypes overlap
  (as in discharges).
- **The three F02 codes added in October 2022 have no rows in 2016–2021**
  (decision 1; `_adrd.f02_drop_rules`). 2022 covers October–December only.
- Race mask: 124 county-years, Houston's 2016 among them (the Houston
  caveat says so; the masked year is pinned).
- The vascular dementia break after October 2022 and Houston County's 2017
  multiracial coding are pinned and caveated.

### OASIS drug overdose hospital visits

`health/oasis/drug_overdose_hospital_visits` (184,800 rows, 2016–2025) runs
`_hospital.build_gold` once per OASIS measure triple and stacks the results
with a `setting` column.

- `setting`: `er` is ER visits that did not end in admission; `inpatient`
  is hospital stays, admitted ER patients included. `all` = er + inpatient
  (proved on every bronze row), so `setting` is `non_additive` for
  `num_population` only.
- `drug_type`: `all`, `any_opioid` and `heroin` share the death topic's
  codes. `fentanyl` is T40.41 only, not the death topic's T40.4 type, and
  **has no rows before 2021** (decision 1; `_overdose.fentanyl_drop_rules`;
  OASIS shows 0 everywhere, though the code began 2020-10-01). Part of
  fentanyl's 2021–2023 rise may be hospitals adopting T40.41 (our reading,
  after the cut).
- The case definition is any mention of T36–T50, all four intents,
  initial encounter (DefDERDrug.html). Never compare visits with
  `drug_overdose_deaths`.
- Race mask on drug_type and setting `all`: 145 county-years. 27 of the 167
  slices with only unknown ethnicity keep their race rows.

### OASIS dementia hospital discharges

`health/oasis/dementia_hospital_discharges` (401,280 rows, 2016–2025) is by
principal diagnosis (`alzheimers_disease` is identical to
`hospital_discharges_by_cause`) and runs through `_hospital.build_gold` with
the Selected Causes Total hook.

- The 8 groups add up to `all` exactly. Lewy bodies (G31.83) and
  corticobasal (G31.85) are listed beside G31.8 but counted inside it, so
  the degenerative subtypes exceed their group. `cause` is `non_additive`.
- `dementia_with_anxiety` is never a stay and is dropped. The mood and
  psychotic disturbance codes have no rows in 2016–2021 (decision 1; they
  begin October 2022) and have their first stays in 2024 (psychotic, 2 in
  Georgia) and 2025 (mood, 1), pinned and checked.
- Race mask: 78 county-years.
- OASIS never withholds the all-ADRD rate. The no-population mask touches
  only the crude rate (OASIS codes the age-adjusted rate `-2`).
- Vascular dementia moves to unspecified from 2022 (coding, our reading).
  It is pinned and caveated.

### OASIS drug overdose deaths

`health/oasis/drug_overdose_deaths` (built 2026-10-28; 274,560 rows, 50 s)
goes through `_rate_topic.py` plus `src/etl/health/oasis/_overdose.py`, which
`drug_overdose_hospital_visits` reuses.

- Gold column `drug_type`, not `cause`: the underlying cause is always a
  drug poisoning, and the types are drug involvement (T40 codes).
  - Values: `all`, `any_opioid`, `natural_semisynthetic_or_synthetic_opioid`
    (within it `synthetic_opioid_other_than_methadone`, mostly fentanyl, and
    `methadone`), and `heroin`.
  - The types overlap and nest (child ≤ parent is checked), so the column is
    `non_additive` with no residual. There are no stimulant types.
- Selected Causes Total equals the list's own `all` in this module.
- All four intents count (X40–44, X60–64, X85, Y10–14). Never mix this
  topic with CDC MIOV's `overdose_deaths` (unintentional and undetermined
  only); both points sit inside Data Talk's cut.
- The 2006 opioid dip is caveated as recording (our reading).
- Race mask on `drug_type = 'all'`: 33 county-years, 28 counties (2000–2006
  and 2013). Measured on a small total, so a county with only a few
  overdose deaths can trip it.

### OASIS life expectancy: dropped

`health/oasis/life_expectancy` (our Chiang II life tables from OASIS deaths
and population) was built and reviewed on 2026-10-29, then dropped by Shane
the same day: the county estimates are not reliable enough to serve.
Hispanic figures came out at 85.8–94.8 at birth for Georgia (up to 96.8 for
counties), the 20-year interval rule passed tables built on 6–8 deaths, and
Webster and Baker record about half their expected deaths. No government
source publishes county life expectancy (NCHS: state tables, and tract
estimates for 2010–2015 only). The transform, contract, gold,
`_life_table.py` and its tests were removed; the life-table inputs stay in
the shared `dtt_mortality` bronze (docs A4).

### OASIS tract topics (Mapping Tool)

`health/oasis/deaths_all_causes_tract` and `premature_death_ypll_tract`
(built 2026-10-28) read the shared `maps_mortality` exports through
`src/etl/health/oasis/_tract_maps.py`. The helper reads them with openpyxl,
because `read_bronze_file` takes the title row as the header and turns `*`
into NULL. It holds the file and window pins, the tract check, the `0-4` and
`*` markers, and the shared prose.

- Tract rows only: all 2,796 2020 tracts in every window, `county_fips`
  NULL, `explorer: false` (the Data Explorer has no tract level). No county
  or state rows: a sum would leave out the `0-4` cells, or reveal them
  beside OASIS's county totals.
- `year` is the window's end year (2005–2025). The windows share no year:
  `year_meaning` names them and `year_window` (`_tract_maps.YEAR_WINDOW`, 5,
  not overlapping) declares them, so `year_gaps` is empty (the years inside
  a window are not gaps), trends run across windows, and Data Talk answers
  2008 with the 2006–2010 window.
- The Mapping Tool has used 2020 tracts for every window since 2023-12-01.
  How OASIS placed older deaths is undocumented.
- `deaths_all_causes_tract`: key metric `avg_age_at_death` (`score`), with
  `num_deaths` as its `metric_component` denominator. OASIS itself warns
  that the all-cause average reflects the area's age structure and is not
  life expectancy; `limitations` opens with that. `0-4` deaths and `*`
  averages are NULL together (checked). Some `0-4` cells are tracts with no
  residents.
- `premature_death_ypll_tract`: key metric `num_ypll_75` (`count`,
  half-years), with no `metric_component` or `pooled_rates`. Shane's mask
  NULLs YPLL wherever deaths are `0-4` (82 cells; 30 of them values OASIS
  publishes), plus 61 complementary cells. Before the mask, tract YPLL equals OASIS's Georgia YPLL
  exactly (pinned).
- **Complementary suppression (Shane, 2026-10-29; extended 2026-10-30).**
  County deaths and YPLL (the county topics, summed over a window) equal the
  county's tract sums, so the county total minus the published tracts gives
  the hidden tracts' total. One `0-4` tract is given away; several can still
  be pinned (DeKalb 2001–2005: two tracts, 8 left over, so 4 each) or leave
  one death's age (McIntosh 2001–2005, Chatham 2016–2020).
  - Every county-window with a `0-4` tract (61: 13/10/12/13/13 by window; 48
    with one, 13 with two or more) gets one complementary tract, picked
    without looking at its deaths: among the published tracts with 20 or
    more deaths, the one with the smallest `_tract_maps.pick_hash` (SHA-256
    of `"<window end year>:<GEOID>"`). A window with no such tract uses the
    same hash among tracts with 9 or more (none falls back, 2001–2025). It is
    NULL in both topics (deaths, average age, YPLL); the complementary tracts
    hold 26–358 deaths.
  - Why a hash: a pick that sorts by deaths tells a reader who knows the rule
    where the hidden tract's deaths lie (the fewest-deaths pick let 17 of 61
    windows be narrowed, Clarke 2021–2025 pinned at 4); under the hash pick
    none can be.
  - `_tract_maps.check_county_residuals` proves it every run against the
    county topics' gold (`county_window_totals`; build
    `deaths_by_cause_nchs_rankable` and `premature_death_ypll_nchs_rankable`
    first). The residual is 0 in the 734 windows with no hidden tract; in the
    other 61 there is exactly one complementary tract, the residual is at
    least 27, and the rest fits the `0-4` tracts.
  - Served prose says the extra NULL holds 5 or more deaths and never states
    the pick rule.
  - Code: `secondary_suppression` / `apply_secondary`. Each topic records it
    per window, gives it a `null_meaning` and a `limitations` sentence, and
    carries `lone_null_check`. The run stops if a `0-4` tract is its
    county's only tract or a window has no tract with 9+ deaths.

## Air quality (EPA AirData)

`health/epa/air_quality_days` (built 2026-10-28):

- County rows only (`tract_geoid` NULL), and only for monitored counties: no
  row is not clean air. No state row, because the monitored set changes each
  year (counties join in 2002 and 2005 and drop out in 2003, 2009, 2017–2018
  and 2025). Pool as SUM(numerator) / SUM(`num_days_with_aqi`), a share of
  monitored county-days.
- Key metric: the share of monitored days with AQI above 100
  (`proportion`), with its day count and `num_days_with_aqi` as
  `metric_component` numerator and denominator. Raw day counts are never the
  headline: monitored days run from 11 to 366.
- AQI statistics are `score` with `value_min` 0 and no maximum. EPA computes
  every year with the current AQI breakpoints, so counts can differ from AQI
  reports published at the time.
- The transform extracts its CSV from each zip under `data/_scratch/` by
  hand. Since 2026-10-28 `read_bronze_file` reads a ZIP member itself
  (`zip_member="accident.csv"`; optional when the archive holds one CSV):
  use that for the zipped sources (FARS, physicians, food access, UDS).

## Immunization coverage (DPH)

`health/dph/child_immunization_coverage` and
`health/dph/adolescent_immunization_coverage` (built 2026-10-28) read DPH's
HTML reports through `src/etl/health/dph/_immunization.py` (`read_report`:
the DT tables keyed by section heading and the Georgia Totals chart).

- State and county rows only. DPH's UNKNOWN county (no Georgia address in
  GRITS: 44–48% of children, 50–58% of adolescents) is left out of the
  county rows and counted only in the state rows; district rows are used
  only in cross-checks. County rows never add up to Georgia.
- **An exception to the OASIS race mapping:** DPH publishes one-way race and
  ethnicity tables, no cross, and its race groups include Hispanic members.
  So race and ethnicity are topic columns (`race`, `ethnicity`, each with an
  `all` total, statewide only, never crossed), never the `demographic` FK.
  The statewide age (child) and `birth_year` (adolescent) breakdowns are kept:
  the "age is cut" rule is OASIS's.
- `vaccine` has no total; the key metric is `pct_up_to_date`, with the
  published cohort count (`num_children` / `num_adolescents`) as its only
  (denominator) `metric_component` and `vaccine` `non_additive` for it.
  `any_public_insurance` overlaps `only_public` and `multiple_insurance_types`
  (declared with `values`); the child report publishes no insurance counts.
- The cohort count is registry records, not population (adolescents: about
  1.5 times the ACS population aged 13–17), and it shifts with registry
  cleaning (children: 1.37 times the births of their birth window in 2018,
  0.98 in 2025; adolescents: 8.6% fewer records in 2025), so `limitations`
  says trends partly reflect registry changes. Both declare `year_meaning`
  (the report year's cohort and birth window).
- DPH's county Flag is a boolean outside the grain; no suppression (inherit).

## Physician workforce (Georgia Board of Health Care Workforce)

`health/workforce/physicians_by_specialty` (built 2026-10-28): physicians per
100,000 residents by county and core specialty, 2006, 2008, 2013, 2015 and
2017 (the board's county PDF tables) and 2020, 2022, 2024 (`physician_data.zip`,
the license-renewal cycles labelled by their end year; `year_meaning`).

- State rows are the sum of the 159 counties and equal every total the board
  prints. `specialty` is `all` plus the board's core list (emergency
  medicine from 2013, psychiatry from 2017, no `all` in 2013 or 2015); a
  specialty an edition didn't publish has no row, never a 0. Zip labels are
  pinned, so a new label stops the run; in the zip a missing county ×
  specialty is a real 0.
- The rate is recomputed from count and the board's own population (both
  `metric_component`s, since the board publishes the population); two board
  inconsistencies are pinned on the manifest.
- Physician race, sex, age and Medicaid/Medicare acceptance stay in bronze: a
  count over the whole county population is not a group rate. A
  share-of-physicians sibling topic could read the same zip.
- In 2022 and 2024, 7.9% and 6.7% of physicians have no recorded specialty, so
  specialty counts there may be low.

## Traffic fatalities (NHTSA FARS)

`health/injury/traffic_fatalities` (built 2026-10-28): state and county rows,
all 159 counties every year, 2000–2024 (FARS is a census of fatal crashes, so a
county with none is a real 0).

- Counted where the crash happened, not where the person lived, unlike OASIS
  deaths. Key metric `num_deaths` (`count`) with `num_fatal_crashes` beside
  it; no rate yet (it needs a 2000–2024 county population series, our
  calculation, with `pooled_rates` and no derived `metric_component`).
- FARS county codes 0 ("Not Applicable") and 997–999 name no county: those
  crashes (5, with 6 deaths, 2001–2006) count in the state row only, so
  county rows never add up to Georgia.
- `file_status` (`final` / `annual_report_file`) marks NHTSA's preliminary
  year, from the downloader's `ARF_YEARS`. When a Final File lands, re-pull
  with `--force`, update `YEARS`/`ARF_YEARS`, re-run the bronze report and the
  transform, and update the dated sentences in `limitations`.
- `accident.csv` is read with `read_bronze_file(zip_member="accident.csv",
  encoding="utf8-lossy")`: the 2019 and 2020 files hold Latin-1 bytes in other
  states' rows, and the run checks that no Georgia row has any.

## Cancer (NCI State Cancer Profiles)

`health/cancer/cancer_incidence` and `health/cancer/cancer_mortality` (built
2026-10-28) read the county report exports through
`src/etl/health/cancer/_scp.py` (`read_report`, the file-name code maps
`SITES`/`RACES`/`SEXES`/`STAGES`, `parse_number`).

- One pooled window per release (incidence 2019–2023, mortality 2020–2024):
  `year` is the window's end year, `year_meaning` names the window,
  `year_window` (5, one window, so not overlapping) declares it, and
  `limitations` says it is one pooled period, not an annual series. The two
  topics' years differ, so a join on `year` matches nothing. A re-pull with a
  new window stops the run until the expected window and dated prose are
  updated.
- State and county rows; the US comparator row, CI*Rank and the rural-urban
  class are dropped (rural-urban belongs in the counties dimension).
- Race maps to the `demographic` FK: non-Hispanic white, black,
  native_american and asian_pacific_islander (combined; never split in the
  source) plus Hispanic of any race, mutually exclusive, no `race_unknown`.
  `sex` is its own column; sex-specific sites (breast, cervix, uterus, ovary;
  prostate) have only their own sex, no `sex='all'` row. The two contracts
  declare the pair opposite ways: incidence `cancer_site → sex` (plus
  `cancer_site → stage`), mortality `sex → cancer_site`.
  `cancer_site` (`all` total) is `non_additive`, as is incidence's `stage`
  (`all`/`late`).
- Key metric: the age-adjusted rate per 100,000 with its published 95% CI, no
  `metric_component` and no `pooled_rates` (no population published). The
  average annual count beside it is the publisher's rounded average (a shown
  3 can mean 16 or more over five years). Suppression (fewer than 16 over the
  window) is inherited: rate, CI and count NULL together.
- **Trend (decision 10, Shane 2026-10-29):** NCI's recent-trend AAPC is
  served only where the platform has no yearly series. Incidence keeps it
  (with its CI, as a unitless signed fraction; no other topic has cancer
  incidence). Mortality leaves it out, and its `limitations` points to
  `health/oasis/deaths_by_cause_detailed` for trends: annual county deaths
  and age-adjusted rates for 2000–2025, for all cancers and 17 of NCI's 21
  sites (not non-Hodgkin lymphoma, thyroid or the two childhood groups).
  `cancer_mortality`'s `check_oasis_trend_pointer` re-reads that topic's
  contract each run (its `cause` value coverage) and stops if a mapped
  cause or the year span no longer fits the sentence. A signed
  percent-change unit stays a possible platform follow-up.
- Both `year` descriptions read "End year of the pooled five-year window:
  … Every figure covers those five years together" (aligned 2026-10-30;
  incidence's used to mention releases sharing four years). Data Talk
  names the window, offers no trend, and answers a year inside it (2021)
  with the window.
- **Sex-specific sites under the default `sex='all'` pin**, read from the
  observed pairs, so the two declarations behave alike. Data Talk re-pins:
  a request for one sex-specific site (or several, each under its own sex)
  moves the default `sex` pin to the site's sex with a narrator note
  (`hierarchy.resolve_pins`). A planner-written `sex='all'` is kept and
  explained as not published for incidence (`sex` is its dependent, never
  overridden) but re-pinned for mortality (`sex` is its primary, and a
  contradicting primary is corrected). A listing of sites under `sex='all'` (a
  grouping, a ranking, or prostate beside lung) keeps the pin, since no one
  sex value serves both kinds, and a note names the sites left out (only
  those the stage pin allows: in situ breast has no late stage). All sites
  beside a sex-specific site is split into two queries, the all-sites row at
  `sex='all'` and the site at its own sex, with a note
  (`hierarchy.split_total_mix`; one query re-pinned mortality's all-sites
  row to men only). A late-stage ask with no site lists every staged site,
  one row each, with a note that no all-sites late-stage figure is published
  (it was bladder alone, the first staged site): the staged sites are
  alternatives, not a hierarchy (`hierarchy.nested_carriers`, from
  `avg_annual_cases`); the sex-specific staged sites stay out under
  `sex='all'`, named by the note above. A rollup of it is one figure per
  site, and no statistical test runs on it (no combined figure exists to
  compare). MCP never
  re-pins (REST semantics): prostate under `sex='all'` returns no rows with a
  `dependent_filter_mismatch` advisory naming `sex='male'`, and a site
  listing under `sex='all'` gets `dependent_filter_omitted` naming the left-out
  sites. The Data Explorer shows each such site at its own sex with a note
  (`web/src/lib/dashboard/crossings.ts`).

## Food access (USDA LRAM 2019)

`health/usda/food_access_2019` (built 2026-10-28): the share of residents
(2010 Census) living beyond a straight-line distance from the nearest
supermarket, supercenter or large grocery store on ERS's 2019 store list,
Georgia and its 159 counties. One release: `year` 2019 is the store list
(`year_meaning`).

- ERS's 2010 tracts don't join the 2020 tracts dimension, so county rows sum
  tract counts and `Pop2010` (the GEOID prefix is the county; Georgia's
  counties are unchanged 2010–2020) and the state row sums all 1,957 tracts
  (= the 2010 Census, 9,687,653). Our calculation; never an average of tract
  shares.
- `distance_threshold` (no total, `non_additive`): ERS's three urban/rural
  definitions plus four single distances; USDA's main definition
  (`1_mile_urban_10_miles_rural`) is first.
- ERS's literal `NULL` counts mean nobody lives beyond the distance and are
  summed as 0, with the evidence checked on every run. `zero_is_real=False`:
  counts are whole-number estimates, so a 0 can be under one person.
- Subgroups (low-income, children, seniors, race, Hispanic) stay in bronze;
  race groups overlap Hispanic, so they would never go on `demographic`.
- Not comparable with SRAM (`health/usda/food_access`): different stores,
  tracts and population year. Not USDA's "food desert" (LILA tract)
  designation.

## Food access (USDA SRAM 2025)

`health/usda/food_access` and `health/usda/low_income_low_access_tracts`
(built 2026-10-28) read the shared `health/usda/food_access_sram` zip through
`src/etl/health/usda/_sram.py`. The helper holds:
- the release pin and the zip member names;
- the utf8-lossy read, checked for replacement characters in Georgia rows;
- tract-ID padding;
- the `POP2020` join from the General file, checked against the tracts
  dimension;
- the stop-the-run guards.

Shared by both topics:
- Rows: 2,791 tracts (2020 GEOIDs), 159 counties and Georgia. County and
  state rows are our sums of tract counts and `POP2020`, never averaged
  shares. The tracts dimension's 5 water-only 99xxxx tracts are not in ERS's
  file. The 7 zero-population 98xxxx tracts have a NULL share.
- `year` 2025 is the June 2025 SNAP store list (`year_meaning`).
- `distance_method` (`straight_line` first, `driving`) has no total and is
  `non_additive`. Straight-line is our default; ERS publishes both side by
  side and calls neither its main method.
- **SNAP stores, not supermarkets.** Every store accepting SNAP counts,
  convenience and dollar stores included, so rural low access nearly
  vanishes. Never call either topic a food desert measure without saying so.
- `TractLOWI` and every count built on it (`LALOWI*`, `lalowi*`) are never
  read (docs G3).

Topic by topic:
- `food_access`: the share of residents beyond a distance from the nearest
  SNAP store. Seven `distance_threshold` values (as in `food_access_2019`,
  `1_mile_urban_10_miles_rural` first), `non_additive`. Both counts are
  `metric_component`s (each resident's distance is measured on its own).
  `zero_is_real=False`: ERS's counts are rounded estimates. Georgia at the
  main definition: 12.85% straight-line, 28.18% by road. The highest county
  share is Chattahoochee, 56.1%, mostly the Fort Benning army post; the
  suburbs Forsyth and Fayette are next. Subgroup and housing-unit counts
  stay in bronze.
- `low_income_low_access_tracts`: the share of residents living in a tract
  USDA flags as low-income and low-access (LILA). A tract row's share is 0
  or 1, so the flag is queryable.
  - `lila_definition`: `1_mile_urban_10_miles_rural` (USDA's main
    definition, first), half/10, 1/20 and `no_vehicle_half_mile_or_20_miles`;
    `non_additive`.
  - **No `metric_component`; `pooled_rates` instead.** Whole tracts are
    flagged (about 3,800 people each), so a binomial test treating residents
    as independent gives ranges about 65 times too narrow (the YPLL
    reasoning).
  - The run checks that every flag equals `LowIncomeTracts` AND its
    low-access flag.
  - Georgia at the main definition: 5.72% straight-line (138 tracts) and
    15.00% by road (379).

## CDC heart disease and stroke atlas

`health/cdc_atlas/heart_disease_mortality` and `stroke_mortality` (built
2026-10-28) read their own window bronze through
`src/etl/health/cdc_atlas/_atlas.py`. The helper holds the window pins, the
checked reader, the race and sex maps, and the shared prose. It builds every
figure in the prose from gold or bronze metadata.

- Seven 3-year windows from data.cdc.gov, 2015–2017 to 2022–2024.
  data.cdc.gov has no 2020–2022 window; CDC posted it only as an ArcGIS
  layer, which is not used.
- `year` is the window's **end** year (2017–2021, 2023, 2024; no 2022).
  CDC's files label each window by its center year. `year_meaning` lists
  the windows. `limitations` opens, inside Data Talk's cut, with "modeled
  estimates for adults 35+" (county rates smoothed, Georgia not) and says
  consecutive windows share two years, so they are not an annual series.
  `year_window` (`_atlas.YEAR_WINDOW`, 3, overlapping) declares them: no
  trend test, latest window only in Data Talk, a chart note in the Data
  Explorer. `year_gaps` stays `[2022]` (the missing 2020–2022 window).
- Rows are Georgia plus 159 counties, the full sex × race cube. CDC's `~`
  cells are NULL (inherited), with CDC's reliability rules in `null_meaning`.
- Race goes on `demographic`: Hispanic of any race, the other groups
  non-Hispanic. `asian_pacific_islander` runs through 2020; `asian`,
  `pacific_islander` and `multiracial` from 2021, never both in one year.
  That switch is probably bridged-race to single-race (our inference), so
  race-specific rates are not comparable across 2020 → 2021. `sex` is its
  own column.
- **No `series_breaks` for the race switch** (checked 2026-10-30): a break
  can be scoped to metric columns only, not to `demographic` values, and
  the all-race rates stay comparable across 2021 (`race_sentence`). A
  topic-wide 2021 break would split the all-race line in the Data Explorer
  and tell MCP and Data Talk the all-race figures are not comparable. The
  era boundary is in `limitations` (`race_sentence`, past Data Talk's cut)
  and in `demographic` `value_coverage` (`asian_pacific_islander` through
  2020, `asian` / `pacific_islander` / `multiracial` from 2021). A
  value-scoped break would need a platform change.
- Key metric: `age_adjusted_death_rate_per_100k`, with no interval, count or
  population published (so no `metric_component` or `pooled_rates`).
  Extremes are pinned, including stroke's seven published 0.0 rates.
- Not comparable with OASIS `deaths_by_cause_nchs_rankable` (all ages,
  single years, unsmoothed). The 2000–2019 trends file (age bands, five
  conditions, a different model) is not used; it could be its own topic.

## Health center patients (HRSA UDS)

`health/hrsa/health_center_patients` (built 2026-10-28; HRSA crosswalk added
2026-10-30) reads only UDS's ZIP sheet (patients per health center × patient
ZIP; awardees H80 and Look-Alikes LAL summed). Its `bronze:` list: its own
directory, `census/reference/zcta`, `census/reference/blocks` and
`health/reference/hrsa_zip_zcta_crosswalk`.

- **ZIP placement** goes through `src/etl/health/_zip_county.py` (shared with
  the clinicians and SAMHSA topics):
  - `normalize_zip`, `is_georgia_zip`;
  - `read_zip_county` checks every ZCTA bronze-report figure on each run;
  - `allocate` splits each ZIP across counties by its ZCTA's 2020 population
    share, the same shares for every year;
  - `largest_county` is the one-county rule (facilities; clinicians only
    where the Census Geocoder finds no match);
  - `read_zip_zcta_crosswalk` and `resolve_zcta` give a ZIP that is not a
    2020 ZCTA the ZCTA HRSA's crosswalk assigns it (patients and facilities
    only; next bullet).

  Allocations are summed unrounded; only the published figures are rounded.
- **Non-ZCTA ZIPs go through HRSA's ZIP Code to ZCTA crosswalk** (Shane,
  2026-10-30, knowing the terms are unclear: HRSA states no reuse terms, and
  the workbook's ZIP points are Esri's "USA ZIP Code Points", under the Esri
  Master License Agreement). A Georgia ZIP that is not a 2020 ZCTA (PO boxes,
  single-organization ZIPs; 0.24–1.22% of patients a year) takes the ZCTA
  around its ZIP point and is then split like that ZCTA.
  - Edition: the data year's own, else the nearest usable one. 2022–2025 are
    usable (their Georgia rows are identical), so 2005–2022 use the 2022
    edition. The 2021 edition is on 2010-based ZCTAs and is never used
    (`HRSA_XWALK_UNUSABLE`, re-checked every run).
  - The run stops if a usable edition maps a Georgia ZIP outside Georgia's
    2020 ZCTAs, or maps a ZIP that is itself a 2020 ZCTA anywhere else.
  - It places 40,267 of 43,876 non-ZCTA patient-years (91.8%; all 1,755 in
    2025). `CROSSWALK_PINS` pins the per-year figures.
  - Contracts credit "ZIP points: Esri, via HRSA".
  - **Never for CMS clinician addresses** (`read_zip_county` and
    `largest_county` never read it).
- **Unplaced, never filled, counted per year on the manifest:** ZIPs in
  neither source (retired or invalid; 0–0.53% a year, 3,609 patient-years in
  all, none in 2025; the largest is `31251` in 2012, 1,642), suppressed cells
  (`--` 1–15, `---`), the "Other ZIP Codes" and "Unknown Residence" rows, and
  the out-of-state part of border ZCTAs.
- **Rows:** county rows, plus a Georgia row that is exactly the sum of the
  published county rows. `zero_is_real=False`.
- **Insurance:** from 2013; `all` only for 2005–2012. The insurance rows
  are incomplete (97% of `all` in 2025), and no residual is computed.
- Users (through 2011) are patients (HRSA's 2010–2011 crosswalk).
- Coverage: Georgians seen by any HRSA-funded center, out-of-state centers
  included; not every clinic patient. Key metric: the headcount
  `num_patients`. A per-1,000-residents rate (OASIS's county population)
  is deferred.

## Treatment facilities (SAMHSA)

`health/samhsa/treatment_facilities` (built 2026-10-28) counts the SAMHSA
national directories' Georgia listings per county. Its `bronze:` list is its
own directory plus `census/reference/zcta`, `blocks` and
`health/reference/hrsa_zip_zcta_crosswalk`, and it places each facility in
one county with `_zip_county.largest_county`.

- `year` is the N-SUMHSS survey year, 2021–2024 (the directory year minus
  1); `year_meaning` names each edition.
- Rows: county rows plus Georgia (the sum of counties), zero-filled. No
  suppression.
- Grain: `directory` (`all`, `substance_use`, `mental_health`) × `service`
  (`all`, plus OTP, buprenorphine, naltrexone, accepts Medicaid,
  telehealth), both `non_additive`.
  - Service codes are pinned per file; an unknown code stops the run.
  - The stale `MI` code is accepted only in a payment group.
  - The mental-health directory has no opioid rows.
- `directory = all` is our match of a facility's two listings (name,
  program, street, ZIP, plus 10 pinned pairs); services count if either
  listing shows them. The two 2021 pairs added on 2026-10-30 (Codex) share a
  street, ZIP and phone: Heritage Foundation / Heritage Foundation Inc
  (Thomasville) and Pineland's Toombs counseling clinic under two spellings.
  Five same-street pairs stay unpinned.
- A non-ZCTA ZIP takes its ZCTA from HRSA's crosswalk (`resolve_zcta`; the
  survey year's edition, 2022 for 2021): 10 of 1,718 listings (0.6%), three
  ZIPs. `CROSSWALK_PLACEMENT_PINS` checks they still land where the former
  hand pins put them: 31799 → 31792 → Thomas, 30459 → 30458 → Bulloch,
  30061 (a PO box) → 30060 → Cobb. Gold did not change. A listing in neither
  source stops the run (none).
- The 2024 mental-health jump (138 → 232) is a listing change. It is
  caveated inside Data Talk's cut.
- Key metric `num_facilities`; no per-resident rate yet.

## Health center sites (HRSA)

`health/hrsa/health_center_sites` (built 2026-10-28): FQHC and Look-Alike
sites per county on one list date a year, from the dated snapshots.

- `year` is the calendar year of HRSA's build date (the list's as-of date);
  the latest snapshot of each year is used and superseded ones are listed on
  the manifest. `year_meaning` and `limitations` are dated from the snapshot,
  so a new snapshot needs only `/bronze-data-structure` and a re-run.
- Key metric `num_service_delivery_sites` (Service Delivery plus
  Administrative/Service Delivery); `num_sites` adds administrative-only
  offices; `site_hours_per_week` sums the counted sites' hours.
- A full cube of `program` (`awardee`/`look_alike`) × `location_type` ×
  `setting`, each with `all`, zero-filled for all 159 counties plus the state
  row (the sum of counties).
- HRSA keeps a newly awarded Look-Alike's records beside its new award
  records: a Look-Alike record matching an awardee record of the same
  organization at the same normalized name, address and city is dropped and
  the awardee record kept (2026-10-23: all 5 Georgia Look-Alike records).
- A non-Active status, duplicate site id, unknown label, non-one-to-one
  Look-Alike pair or hours outside 0–168 stops the run.

## CDC PLACES

`health/cdc_places/chronic_conditions`, `prevention_services`, `risk_behaviors`
and `health_related_social_needs` (built 2026-10-28) read the
shared `health/cdc_places/places` bronze through
`src/etl/health/cdc_places/_places.py`: the release pin, all 40 measures,
stop-the-run guards, the reshape, per-category prose (`CATEGORY_PROSE`) and
by-measure example queries.

- One gold shape per category: one row per year × geography × `measure` (no
  total, `non_additive`), county and tract rows, no state row. Key metric
  `pct_adults` (crude prevalence, the only tract statistic) with 95% bounds;
  `pct_adults_age_adjusted` and its bounds on county rows only. No
  `metric_component` or `pooled_rates`.
- `year` is each measure's BRFSS year as served (2023; 2022 for the
  every-other-year questions), named by `year_meaning`: compare measures by
  `measure`, never by `year`. Model-based estimates; releases are not
  comparable, so a new release replaces the gold (never stack two).
- CDC models counties (Census 2023 estimates) and tracts (2020 Census)
  separately, so a county's figure can fall outside its tracts' range.
- Only HLTHOUT and PREVENT have measures covering a narrower group than adults
  18 and older; in RISKBEH and SOCLNEED every measure is a share of the same
  adults (`_places._same_adults`), and the prose says so. Measures never add:
  one adult counts in several.
- `health_related_social_needs` (7 measures, BRFSS 2023 only) comes from BRFSS's
  optional Social Determinants and Health Equity module, which CDC models only
  for states that asked it (Georgia did in 2023); `received_food_stamps` is help
  received, not an unmet need.

## Injury deaths (CDC MIOV)

`health/cdc_miov/overdose_deaths`, `suicide_deaths`, `homicide_deaths` and
`firearm_deaths` (built 2026-10-28) read the shared county snapshot
through `src/etl/health/cdc_miov/_miov.py`.

- County rows only, calendar years 2019–2024. No state row: the county file
  has none, and summing counties would hide the 1–9 cells (CDC's separate
  MIOV State dataset, `fpsi-y8tj`, has Georgia totals; not read).
- CDC's provisional trailing 12 months are not served: the window is neither
  calendar year it spans, CDC replaces it monthly, and a `period_type` with no
  total would make no-year questions default to it. The rows are recorded as
  filtered, and `year` and `limitations` name the window.
- Key metric `death_rate_per_100k` (crude), no `metric_component` or
  `pooled_rates` (no population published; a modeled rate is not deaths ÷
  population). Where a county had 1–9 deaths, `num_deaths` is NULL,
  `rate_modeled` is true and the rate is CDC's Bayesian estimate with its 95%
  credible interval. `-999` makes the rate and interval NULL; a 0 is real.
- Subset families carry `method` (`all`, `firearm`), `non_additive`; no
  non-firearm residual is computed.
- `firearm_deaths` is firearm deaths of every intent (suicide, homicide,
  unintentional, legal intervention, undetermined); its firearm suicides and
  homicides are also the `method = 'firearm'` rows of `suicide_deaths` and
  `homicide_deaths`, so figures never add across the MIOV topics. Where all
  three counts are published it is never below their sum (the run stops
  otherwise).
- Modeled rates of a subset and its total come from separate model fits, so a
  modeled subset rate can exceed its total's (Terrell 2023 homicide, Columbia
  2019 suicide); each topic pins the set and names it in `limitations`, so a
  re-pull that changes it stops the run.
- Deaths are counted by county of residence, not where they happened:
  homicides are not comparable with police crime counts.
- `-999` is CDC's "Unstable Rate": the modeled rate is withheld for
  instability (rate and interval NULL). Each topic's `limitations` puts the
  short `_miov.ESTIMATE_LEAD` right after its opening sentence, so Data
  Talk's cut (below) says the rates are model estimates.
- Overdose is unintentional or undetermined intent only; OASIS adds drug
  suicides and assaults and processes records separately, so the two are
  never mixed in one series.

## Medicare enrollment (CMS)

`health/cms/medicare_enrollment` and `health/cms/medicare_dual_eligibles` (built
2026-10-28) read the shared `health/cms/medicare_monthly_enrollment` bronze
through `src/etl/health/cms/_medicare_enrollment.py`.

- State and county rows, monthly from January 2013 to the release month.
  `month` is `'01'`–`'12'` or `'all'`, CMS's person-year "Year" row: average
  monthly enrollment (it equals the 12-month mean within 0.5, checked every
  run), never December or a sum of months. The release's partial year has no
  `'all'` row and none is built. `month` is `non_additive` (a stock).
- Unknown county 13999 is fully suppressed and dropped; county rows need not
  add up to the state. A county's December-to-January change can partly
  reflect CMS reassigning beneficiaries' county (inferred; the sentence reads
  its example from the data).
- `medicare_enrollment`: key metric `pct_medicare_advantage` (our calculation,
  MA ÷ total, both `metric_component`s); Original + MA = total. Demographic
  and Part D counts stay in bronze (no MA split).
- `medicare_dual_eligibles`: `dual_status` (`all` = every dual eligible;
  `full_dual`, `partial_dual` and six program groups), `non_additive`; key
  metric `pct_of_beneficiaries`. Program groups are suppressed on some county
  rows (inherited); the program groups shifted across 2017 (never compare them
  across it).
- Each monthly release restates the whole series: refresh with
  `download.py --force`, `/bronze-data-structure`, then re-run both topics.

## Medicare geographic variation (CMS)

`health/cms/medicare_spending_per_capita`, `medicare_service_utilization`,
`medicare_readmissions` and `medicare_er_visits` (built 2026-10-28) read
the shared `health/cms/geographic_variation` bronze through
`src/etl/health/cms/_geographic_variation.py`.

- Original Medicare only: every per-capita or per-1,000 figure is over
  `num_om_beneficiaries` (Parts A and B in Original Medicare, counted for each
  month entitled). The Medicare Advantage share leads `limitations`
  (`ORIGINAL_MEDICARE_LEAD`, `ma_share_sentence`).
- Georgia's row is CMS's own figure, including beneficiaries CMS places in no
  county (GA-UNKNOWN), so counties need not add up to it. **The gap is never
  printed** (it is in effect CMS's suppressed unknown-county row):
  `state_row_sentence` says only "a handful" and stops the run if the gap
  reaches 11. A lone suppressed service is never filled in as `all` minus the
  others.
- Spending: key metric standardized payment per capita (removes geographic
  price differences and the extra payments teaching and safety-net hospitals
  receive); both per-capita columns get `pooled_rates`; the beneficiary count
  is the key metric's `metric_component` denominator (a published count, as
  in `per_pupil_expenditure`).
- Utilization: CMS's published rate per 1,000 by `service` × `volume_unit`
  (never recomputed; rate × beneficiaries ÷ 1,000 is checked to be whole).
  Home health episodes break in 2020 (60-day episodes became 30-day periods),
  so `visits` comes first. Dialysis per 1,000 roughly halves after 2020 (who
  stays in Original Medicare). The per-service users count and share are a
  separate family, not built.
- Readmissions: CMS's all-cause 30-day rate (planned or not, not
  risk-adjusted, by residence; not CMS's hospital measures), `num_readmissions`
  its numerator only (no admissions count published, so no combined rate).
  Counts fall as Original Medicare shrinks: compare years by the rate.
- ER visits: CMS's visits per 1,000 with both published counts as components
  (`BENES_ER_VISITS_CNT` counts visits despite its prefix); no `pooled_rates`
  until the per-N fix lands. The share of beneficiaries with an ER visit
  counts people: a separate family, not built.
- **Age brackets (decision 9, Shane 2026-10-29):** all four topics keep
  Georgia's `under_65` and `65_plus` rows as `age_bracket` (`KEEP_AGE_BRACKETS
  = True`; county rows are `all`, which CMS's file has only). The brackets
  partition `all`, checked each run and as a contract quality check:
  beneficiaries exactly in all four; spending's dollars within CMS's
  rounding; readmissions' and ER visits' counts exactly; utilization's
  implied volume (rate x beneficiaries / 1,000, rounded to the whole count)
  exactly. Each `all` rate lies between its two bracket rates. `age_bracket`
  has its `all` total, so it is not `non_additive`; usage says to pin
  `age_bracket = 'all'` to compare places. The helper is unchanged
  (utilization and ER visits reword its `age_bracket` description, as
  readmissions does: no dollar amounts).

## Medicare clinicians (CMS)

`health/cms/medicare_clinicians` (built 2026-10-29; 800 rows, 2026) counts
distinct Medicare-enrolled clinicians (NPIs) per county × `specialty_group`
from CMS's Doctors and Clinicians National Downloadable File
(`data/bronze/health/cms/medicare_clinicians/`, national, about 0.9 GB: read
lazily with the `State` filter pushed down, through
`geocode_clinicians.georgia_rows`). Its `bronze:` list adds
`census/reference/zcta` and `census/reference/blocks` for the ZIP rule.

- **Year:** the snapshot's calendar year. The latest snapshot of each year
  is used; superseded ones are listed on the manifest. `year_meaning` names
  the pull date and CMS's release dates (2026: pulled 2026-10-24, release
  modified 2026-10-02). A stock on that date: never add across years.
- **County placement (decision 2a, Shane 2026-10-29),** per listing (one
  clinician × enrollment × group × address), joined to its geocode on
  `address_id`:
  1. the Census Geocoder's 2020 county when it matched in Georgia (86.9% of
     2026 listings; 61.9% exact);
  2. after no match, a tie or no street, the ZIP rule
     (`_zip_county.largest_county`; 11.7%);
  3. neither: a Georgia ZIP counts in Georgia's row only (1,392 listings,
     mostly Atlanta billing lockbox ZIPs such as 30374); any other ZIP is
     excluded.
  A match in another state (5 listings: GA rows with AL, TN or FL ZIPs) is
  excluded and never falls back to the ZIP rule. Never HRSA's ZIP-to-ZCTA
  crosswalk. The run stops if a snapshot has no geocodes or an address has
  none.
- **Counting:** a clinician counts once in every county where they list a
  placed address, so counties don't add up to Georgia (69,915 summed
  against Georgia's 48,845 in 2026; 31.6% of placed clinicians list two or
  more counties). `county_fips` is `non_additive`, and Georgia's row is the
  statewide distinct count, never a county sum. 1,139 clinicians count only
  in Georgia's row.
- **`specialty_group`** from the primary specialty (`pri_spec`; all 89
  Georgia values pinned, an unknown one stops the run): `all`,
  `primary_care` (family practice, internal medicine, general practice,
  pediatric and geriatric medicine), `ob_gyn`, `behavioral_health`
  (psychiatry and its subspecialties, psychologists, clinical social
  workers, counselors, marriage and family therapists), `np_pa` (NPs and
  PAs in any field). A selection, not a partition (other specialties count
  in `all` only; a clinician under two primary specialties can be in two
  groups), so `non_additive`. Hospitalists, nurse midwives, gynecological
  oncologists, preventive medicine and clinical nurse specialists are in
  no group.
- Key metric `num_clinicians` (count), zero-filled for every county and
  group (a 0 is real; CMS suppresses nothing). No per-resident rate, as in
  the sibling ZIP topics: counts by practice location repeat across
  counties. No name, NPI, address or sub-county geography reaches gold.
- **Geocoder bronze** (`src/etl/health/cms/geocode_clinicians.py`, run
  after each new snapshot): the distinct Georgia addresses (street =
  `adr_ln_1`, city, state, ZIP5; upper-cased, whitespace collapsed), each
  with a stable ID (the first 16 hex digits of the SHA-1 of
  `street|city|state|zip5`), in batches of 2,500 (the limit is 10,000) to
  `geographies/addressbatch` with benchmark `Public_AR_Current` and vintage
  `Census2020_Current`. Requests (as sent) and responses (as served) sit in
  the bronze directory as
  `census_geocoder_<snapshot>_batchNN_{request,response}.csv`, skipped when
  on disk unless `--force`. Both the geocoder and the downloader regenerate
  `_provenance.md` through `download.clinicians_provenance`. 2026-10-24:
  9,435 addresses; 69.7% exact, 18.9% non-exact, 10.6% no match, 0.8% tie.
  The geocoded county differs from the ZIP rule for 4.0% of addresses where
  both exist, nearly all within the ZIP's own counties; 7 are wrong ZIPs in
  CMS's record that the Geocoder corrects.
- The transform pins the bronze report's figures per snapshot (13 of them);
  a new snapshot without pins runs and logs a warning.
- **Refresh (monthly):** `uv run python -m src.etl.health.cms.download
  --topics medicare_clinicians`, then `uv run python -m
  src.etl.health.cms.geocode_clinicians`, then `/bronze-data-structure`,
  then re-run the transform.
- **Open (Shane):** a per-10,000-residents rate (it would need a rule for
  clinicians in several counties, such as weighting each 1/n across them);
  the specialty-group membership; the 8 Georgia listings CMS files under
  another `State` (2 clinicians missing statewide).
- **Wiki:** when the topic is approved, flag the positioning note (Medicare
  clinicians by county and specialty group).

## HIV surveillance (DPH)

`health/dph/hiv_new_diagnoses` and `health/dph/people_living_with_hiv` (built
2026-10-28) read the six annual HIV Surveillance Summary Report PDFs in the
shared `health/dph/hiv_surveillance` bronze through `src/etl/health/dph/_hiv.py`.

- Georgia plus 159 county rows a year, 2019–2024. District rows are
  cross-checks only. Counties never add up to Georgia (censored counts, and
  cases DPH assigns to no county).
- `<5` (1–4) → count and rate NULL; a printed 0 is real. **One rate rule in
  every year:** DPH's footnote says no rate on a count under 12, but its
  2019–2021 reports printed some anyway; both topics NULL those
  (`_hiv.null_rates_under_rule`, pinned). Webster County's people-with-HIV
  count of 3 (2020) is kept as published (decided); its rate is NULL.
- Georgia's rate: printed 2023–2024; for 2019–2022 our calculation, the
  state count ÷ the report's own population total × 100,000, which reproduces
  the printed 2023 and 2024 rates exactly.
- Key metric: the crude rate per 100,000, with the count its only
  `metric_component` (numerator); no population column, no `pooled_rates`.
- `people_living_with_hiv` adds statewide race rows on `demographic` (CDC's
  mutually exclusive groups; Asian/Pacific Islander combined 2019–2021, split
  from 2022, never both in one year; rates our calculation). The multiracial
  rate is the highest, perhaps because case reports and Census figures
  classify race differently (our reading).
- Correctional facilities and Stewart County's immigration detention
  facility can inflate rates; 2020 diagnoses are low (COVID-19 testing).

## Shortage areas (HRSA HPSA and MUA)

Decided by Shane, 2026-10-27 (docs C1; the numbers are from the 2026-10-24
primary care file):

- **One row per county × discipline × year.** Key metric: the share of the
  county's residents living in a geographic shortage area (`proportion`). A
  whole-county geographic designation counts as 1; tract and county
  subdivision designations are weighted by 2020 Census population. Our
  calculation, said in `limitations`. In 2026 gold, primary care is Fulton
  0.095 and Chatham 0.270. The 0.074 and 0.215 in the decision counted
  2020-tract codes only.
- **The coverage status sits beside it:** whole county; whole county,
  low-income residents only; part of the county; facilities only; none (46,
  91, 7, 3 and 12 counties). Population-group designations show in the
  status, not the share.
- **Never headline a count of designations.** Counts mostly measure
  facilities (Fulton has the most, 10, six of them facility designations;
  health centers are designated automatically), and "any part designated"
  marks 147 of 159 counties. Counts by type are detail only.
- **History from dates; scores current only.** Withdrawn designations go
  back to 1982, so status and share can be rebuilt by year
  (`Proposed For Withdrawal` is still designated). The files hold only
  today's scores and component lists, so past years carry no score.
- A designation's population is not split by county (a two-county
  designation repeats its whole population on each county's row): never sum
  it by county.
- Some designations still list 2010 tracts. 56 of the 256 active primary
  care tract components have codes that are not 2020 tracts. Read the
  vintage per designation, not per code: the 9 designations with any
  2010-only code list 194 components in all. Their population comes from
  the Census 2010-to-2020 relationship files
  (`census/reference/relationship_2010_2020`, added 2026-10-28): each 2020
  block's population is split by land overlap and attributed to the 2020
  block's county. Read the pipe-delimited files with polars
  (`separator="|"`, all strings); `read_bronze_file` has no separator option.
  See that directory's bronze report.
- County subdivisions (census county divisions) are weighted like tracts:
  each 2020 block counts in the 2020 CCD containing its TIGER interior point
  (`census/reference/county_subdivisions`, added 2026-10-28;
  `_shortage.read_block_county_subdivisions`). The assignment is exact, and
  every run checks it against CCD land, water and published 2020
  populations. Georgia's 586 CCD codes did not change 2010–2020, so HRSA's
  codes are read as 2020 CCDs.
- **Stray components** (decided in the 2026-10-28 run; reversible, for
  Shane to confirm). Three withdrawn urban tract designations also list
  every 2010 tract of a distant, non-adjacent rural county:
  - dental "West Atlanta": Hart;
  - primary care low-income Stone Mountain/Clarkson: Turner;
  - primary care low-income Central Muscogee: Dodge.

  This is an HRSA data-migration artifact. The HPSA transform drops these 13
  pinned components. A guard stops the run on any other multi-county tract
  or subdivision designation since 2000, except the adjacent
  Richmond/Columbia pair.
- `health/hrsa/hpsa_designations` (built 2026-10-28) reads its own bronze
  plus `census/reference/relationship_2010_2020`, `blocks` and
  `county_subdivisions` (its `bronze:` list), through
  `src/etl/health/hrsa/_shortage.py`.
  - 159 counties × 3 disciplines × 2000–2026. `year` is the designations in
    effect on December 31; 2026 is HRSA's 2026-10-23 build (`year_meaning`).
  - County rows only; Georgia pools through `pooled_rates`, and there is no
    `metric_component`.
  - **Every 2026 partial geographic share rests on designations HRSA
    proposes to withdraw.** Among designations in effect now, the 2010-tract
    ones are exactly the tract designations proposed for withdrawal
    (pinned). Those shares drop to 0 when HRSA withdraws them, unless
    2020-tract replacements arrive.
- `health/hrsa/mua_designations` (built 2026-10-28): the same approach,
  the same four-directory `bronze:` list and `_shortage.py`. The helper
  gained `facilities=False` / `facility=None` for a program with no facility
  tier.
  - 159 counties × 2000–2026 (4,293 rows), status as of December 31.
  - Key metric `pct_population_in_geographic_mua`, with `pooled_rates` and
    no `metric_component`.
  - Status: whole_county / whole_county_population_group (MUPs) /
    part_of_county / none (119/7/24/9 in 2026).
  - MUA and MUA-GE are geographic; MUP and MUP-GE are population.
  - Georgia pooled: 37.61% in 2026, between 37.16% and 37.74% across years.
  - Seven designations whose tract codes are valid in both vintages are read
    as 2010 (pinned).
  - Five undated withdrawals are dated by their update date (HPSA drops its
    undated ones, all facilities).
  - No stray components. The only multi-county designation, 07910, adds
    Clayton's airport tract (no residents).
  - **Scores differ from HPSA:** `min_imu_score` shows from each
    designation's last update (the IMU is set at designation), not the
    latest year only. Open (Shane): accept that, or NULL it before 2026.

## Personal data: strip at bronze

Never write these to bronze (docs data-model decision 9): DCH facility
directory `ADMINISTRATOR`, `EMAIL`, `TELEPHONE`; UDS `HealthCenterInfo`
project-director names, phones and emails; the UDS `Edits` comment columns
(`HealthCenterEditComment`, `ReviewerEditComment`, `QCReviewerEditComment`)
and any other UDS cell holding a phone number or email (`[redacted]`;
confirmed by Shane 2026-10-27); HRSA health center site phone numbers; CMS
clinician phone numbers.

**No person's name in gold (decided by Shane, 2026-10-27).** Owner, officer,
manager and operator names (the CMS nursing-home Ownership file, the DCH
survey owners, the ambulatory surgery center survey's physician owners, with
their license numbers) stay in bronze as served, but never reach gold. Gold
may keep organization owners, owner type, ownership percentages and a count
of individual owners. `_download.drop_csv_columns` and the
per-source JSON helpers do this and nothing else. The DCH health planning
survey databases go further: bronze keeps only redacted table exports and never the files. Congressional
representatives' names (HRSA sites) are public officials: kept in bronze,
left out of gold.

## Bronze layout and downloaders

- One downloader per sub_topic: `src/etl/health/{sub_topic}/download.py`
  (`--topics`, `--force`), sharing `src/etl/health/_download.py`: paced (one
  request per second per host), retrying, skip-existing, `.part` writes, and a
  `_provenance.md` per directory with each file's source, verbatim URL,
  retrieval date (the file's mtime), method and SHA-256. Logs and scratch go
  to `data/_scratch/health/`, never into a bronze directory.
- **As served:** files are kept byte for byte (CSV, XLSX, PDF, JSON, HTML,
  ZIP), except the personal-data stripping above. API pulls save the
  responses as returned (OASIS: gzipped, with the exact request body beside
  each response).
- **Snapshot-only sources** (DCH directory, HRSA health center sites, CMS
  clinicians) get dated file names; history exists only from the first pull,
  so re-pull them on a schedule (monthly).
- **Never bypass** a login, CAPTCHA, token or bot wall. hrsa.gov's FORHP
  workbook 403s scripts: it is a manual download, recorded as such.
- **Shared bronze.** A source that feeds several topics lands once in a
  directory named for the source, tracked `approved: false, retired: true` in
  `topic-status.yaml` so `/next-topic` never picks it; the gold topics read
  from it. The shared directories are listed in the docs' "Shared sources"
  table; in addition `health/cms/hospital_care_compare`,
  `health/cms/nursing_home_compare`, `health/dph/hiv_surveillance` and
  `health/usda/food_environment_atlas` are shared. All `health/oasis/dtt_*`
  and `maps_*` directories are shared, one per OASIS module.
- **`bronze:` field (decided by Shane, 2026-10-27; built the same day).** A
  gold topic that reads shared bronze has its own `topic-status.yaml` entry
  whose `bronze:` field lists the directories it reads (for example
  `bronze: [health/oasis/dtt_mortality, health/oasis/dtt_population]`). The
  freshness gate, `/next-topic`, `/pipeline-status`, `/batch-pipeline` and the
  transform and review skills all follow it (`src/utils/bronze_dirs.py`).
  - Entries exist for the 50 planned topics whose names and directories the
    docs settle: every OASIS rate, payer and percent topic, the YPLL topics
    (mortality + population), the OASIS tract topics,
    PLACES, the four county MIOV topics, Medicare enrollment and geographic
    variation, HIV, USDA food access, and PEP births and deaths.
  - A transform that reads one more directory (for example
    `health/oasis/dtt_population` for a population column beside a crude
    rate) adds it to its topic's list; the gate then checks it too.
  - Not yet entered, added when they are named or unblocked: the facility
    topics (after the `health_facilities` dimension), H2's insurance topics,
    the Food Environment Atlas topics, the MIOV tract-group topics, and the
    optional `infant_deaths_birth_cohort` and `drug_overdose_deaths_tract`.
    The heart disease and stroke atlas topics have their own directories;
    one that reads the shared trends file adds
    `health/cdc_atlas/heart_stroke_trends` to a `bronze:` list with its own.
- `health/reference/*` directories feed attributes of the global counties
  dimension (health district, NCHS urban-rural, FORHP rural), like
  `census/reference/tracts`; changing that dimension is its own task (docs
  data-model decision 3). The exception is
  `health/reference/hrsa_zip_zcta_crosswalk`, a lookup the two ZIP topics read
  (Health center patients).

## Run

```bash
uv run python -m src.etl.health.{sub_topic}.download [--topics a,b] [--force]
uv run python -m src.etl.health.oasis.download --stage mortality-none   # see --help
uv run python -m src.etl.health.oasis.download --stage all --dry-run    # plan + size
```
