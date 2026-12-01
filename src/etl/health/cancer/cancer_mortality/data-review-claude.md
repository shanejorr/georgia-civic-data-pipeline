# Data Review: cancer_mortality

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold is accurate: an independent re-parse of all 336 bronze exports (Python `csv` module, not `_scp.py`) matches every one of the 53,760 gold rows on all four metrics, with 0 mismatches and identical NULL sets (48,342 suppressed rows in both). The site, race and sex code maps match every file's own title and subtitle lines. Suppressed cells are NULL and never backed out. All 22 validator checks pass. The one Required Fix is LOW: three quality checks for how suppression nests across sex, race and site, mirroring the existing county-to-state check. Two judgment items concern what is served, not data accuracy: the recent-trend AAPC (dropped here, kept in sibling `cancer_incidence`), and the Data Explorer's handling of the sex-specific sites. v1 parity: N/A (health has no v1 baseline).

## Manifest Verification

Preconditions: transform mtime 2026-10-28T06:43:26Z is before manifest `generated_at` 06:43:29Z. `_validation.json` timestamp is 06:47:41Z with `passed: true`. FRESH. No `read_loss` section (zero events).

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| cancer_site | 22 | 22 (`001`…`516`) | 0 | PASS |
| demographic | 6 | 6 (`00`,`05`,`07`,`28`,`38`,`48`) | 0 | PASS |
| sex | 3 | 3 (`0`,`1`,`2`) | 0 | PASS |

`gold_values_produced` equals the contract `enum` for all three columns (2c). `unmapped_count` is 0 everywhere (2d). The bronze values are file-name codes. Bronze has no row-level categoricals, so completeness (2a) means every code in the structure doc's legend appears: 22 mortality sites (no `400`), 6 races and 3 sexes, all seen.

**Full map review (2b).** I read the labels from every file's title line and subtitle line myself, not from the transform's pins. Each code carries exactly one label in all its files:

| Code | Bronze title/subtitle label (all files) | Gold | Correct? |
|---|---|---|---|
| c001 | `All Cancer Sites` | all | yes (total) |
| c003 | `Oral Cavity & Pharynx` | oral_cavity_and_pharynx | yes |
| c017 | `Esophagus` | esophagus | yes |
| c018 | `Stomach` | stomach | yes |
| c020 | `Colon & Rectum` | colon_and_rectum | yes |
| c035 | `Liver & Bile Duct` | liver_and_bile_duct | yes |
| c040 | `Pancreas` | pancreas | yes |
| c047 | `Lung & Bronchus` | lung_and_bronchus | yes |
| c053 | `Melanoma of the Skin` | melanoma_of_the_skin | yes |
| c055 | `Breast` (files exist only for `s2`, Female) | breast_female | yes. The mortality title drops "(Female)", but only female files exist, so the rate is per 100,000 women. |
| c057 | `Cervix` | cervix | yes |
| c058 | `Uterus (Corpus & Uterus, NOS)` | uterus | yes |
| c061 | `Ovary` | ovary | yes |
| c066 | `Prostate` (files exist only for `s1`, Male) | prostate | yes |
| c071 | `Bladder` | bladder | yes |
| c072 | `Kidney & Renal Pelvis` | kidney_and_renal_pelvis | yes |
| c076 | `Brain & ONS` | brain_and_other_nervous_system | yes |
| c080 | `Thyroid` | thyroid | yes |
| c086 | `Non-Hodgkin Lymphoma` | non_hodgkin_lymphoma | yes |
| c090 | `Leukemia` | leukemia | yes |
| c515 (age `015`) | `Childhood (Ages <20, All Sites)` | childhood_under_20 | yes |
| c516 (age `016`) | `Childhood (Ages <15, All Sites)` | childhood_under_15 | yes |
| r00 | `All Races (includes Hispanic)` | all | yes |
| r07 | `White Non-Hispanic` | white | yes |
| r28 | `Black Non-Hispanic` | black | yes |
| r38 | `American Indian/Alaska Native Non-Hispanic` | native_american | yes |
| r48 | `Asian/Pacific Islander Non-Hispanic` | asian_pacific_islander | yes (combined bucket, §5b) |
| r05 | `Hispanic (any race)` | hispanic | yes |
| s0 | `Both Sexes` | all | yes |
| s1 | `Male` | male | yes |
| s2 | `Female` | female | yes |

All 336 title lines read `…, 2020-2024`. The 336 (site label, subtitle) pairs are all distinct. Among the 260 files that publish any Georgia figure, no two have identical Georgia/county data blocks. So no request was silently swapped by the server, the "prostate with sex=2 returns the male table" risk in docs B2. All 1:1 file-name `age` codes are `001` with the subtitle `, All Ages`, except the childhood files (`015`/`016`), whose subtitle has no age suffix.

**2e Asian/PI conflation: PASS (explicit combined label).** Bronze labels the group `Asian/Pacific Islander Non-Hispanic`, and the structure doc has no separate NHPI label. Gold emits `asian_pacific_islander`, not `asian`. Math test as positive evidence, at the state row with sex = all and site = all:
`avg_annual_deaths: year=2024 total=18342 race_sum=18337 ratio=0.9997`.
The five groups are exhaustive except unknown Hispanic origin and rounding, which matches the prose.

**2f Mutual exclusivity: PASS, single convention.** No `asian` / `pacific_islander` alongside `asian_pacific_islander`. The groups are NH white, NH black, NH AIAN, NH API and Hispanic of any race, which are disjoint.

**Row-count reconciliation**

| Year | Bronze | Filtered (US row) | Gold | Check |
|---|---|---|---|---|
| 2024 | 54,096 (= 336 × 161) | 336 (`us_comparator_row_no_georgia_geography`) | 53,760 (= 336 × 160) | bronze − filtered = gold exactly |

The actual parquet row count is 53,424 (`counties.parquet`) + 336 (`states.parquet`) = 53,760, equal to the manifest `total_gold`. All 336 `files_processed` entries are year 2024, era `scp_death_report`. The only expected year is present.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| file-name `c` | cancer_site | MAPPED |
| file-name `r` | demographic | MAPPED |
| file-name `s` | sex | MAPPED |
| file-name `a` | (none) | CORRECTLY EXCLUDED (implied by the site, checked per file) |
| title-line window `2020-2024` | year = 2024 (+ `year_meaning`) | MAPPED |
| County | (none) | CORRECTLY EXCLUDED (dimension attribute; each name checked against `counties` dim as "<name> County") |
| FIPS | county_fips | MAPPED (13000 → NULL state row; 00000 dropped and recorded) |
| 2023 Rural-Urban Continuum Codes | (none) | CORRECTLY EXCLUDED (county attribute) |
| Met Healthy People Objective of …? | (none) | CORRECTLY EXCLUDED (optional in the structure doc; derivable from the rate: 2,794 No + 377 Yes agree with the rate, 6 ties at the rounded objective) |
| Age-Adjusted Death Rate | age_adjusted_death_rate_per_100k | MAPPED (key metric) |
| Lower CI (Rate) / Upper CI (Rate) | …_ci_lower / …_ci_upper | MAPPED |
| CI*Rank, Lower/Upper CI (CI*Rank) | (none) | CORRECTLY EXCLUDED (structure doc `not_in_gold`) |
| Average Annual Count | avg_annual_deaths | MAPPED |
| Recent Trend | (none) | EXCLUDED: optional in the structure doc; see Judgment Call 1 |
| Recent 5-Year Trend + Lower/Upper 95% CI | (none) | EXCLUDED: optional in the structure doc; see Judgment Call 1 |

Every gold column traces to bronze. `tract_geoid` is a constant NULL for the domain's key shape, and `detail_level` is dropped at export.

**Contract prose fidelity.** I audited the prose against the bronze footnotes and the structure doc and found no contradictions. Checked:
- Window 2020–2024.
- The footnote "Counts are suppressed if fewer than 16 records were reported in a specific area-sex-race category" (`*` and `3 or fewer`).
- "If an average count of 3 is shown, the total … is 16 or more … (but is rounded to 3)".
- "age-adjusted to the 2000 US standard population (20 age groups: <1, 1-4, 5-9, ... , 80-84, 85-89, 90+)".
- "Death data provided by the National Vital Statistics System public use data file".
- "Population counts for denominators are based on Census populations as modified by NCI".
- The Healthy People objectives (122.7 / 25.1 / 15.3 / 16.9 / 8.9, from the 4th header), with "rates adjusted using different methods".
- The limitations line "90% of county rows": 5,158 of 53,424 county rows are published, so 90.3% are withheld.
- "every county row for … native_american": 0 of 8,904 published.
- The childhood rates per 100,000 children (Georgia <15: 1.9 with 39 deaths a year; <20: 2.1 with 60 deaths a year; these are consistent with Georgia's child population).
- The extreme-rate note.

## Value-Level Spot Checks

**Full trace (stronger than sampling).** I re-read all 336 files with Python's `csv` module, independent of `_scp.py` and the transform, and mapped codes from the file names. The result: 53,760 bronze Georgia rows, of which 0 had no gold match and 0 gold rows had no bronze match. Per metric: `age_adjusted_death_rate_per_100k: mismatches=0, bronze_null=48342, gold_null=48342`, and the same for `_ci_lower`, `_ci_upper` and `avg_annual_deaths`.

**4a Extreme rows** (global max/min of each metric):

| Metric extreme | Bronze (file → line) | Gold | Verdict |
|---|---|---|---|
| rate max 886.6, CI upper max 2406.5 | `death_c001_r28_s1_a001.csv`: `"Charlton County",13049,Rural,No,886.6 ,134.2, 2406.5,1 , 1 , 105,4,*,*,*,*` | 13049 / black / male / all: 886.6, 134.2, 2406.5, 4 | MATCH (documented extreme; next highest Treutlen 528.5, as the note says) |
| rate min 0.2, CI lower min 0.1 | `death_c053_r28_s2_a001.csv`: `"Georgia",13000,N/A,***,0.2 ,0.1, 0.3,5 , 2 , 6,4,*,*,*,*` | state / black / female / melanoma_of_the_skin: 0.2, 0.1, 0.3, 4 | MATCH |
| count max 18,342 | `death_c001_r00_s0_a001.csv`: `"Georgia",13000,N/A,No,148.5 ,147.5, 149.5,21 , 18 , 25,18342,falling,-1.5 ,-2.0, -1.4` | state / all / all / all: 148.5, 147.5, 149.5, 18342 | MATCH |
| count min 3 | `death_c047_r00_s2_a001.csv`: `"Appling County",13001,Rural,Yes,23.8 ,13.2, 40.4,91 , 4 , 111,3,falling,…` | 13001 / all / female / lung_and_bronchus: 23.8, 13.2, 40.4, 3 | MATCH |

**4b Ordinary traces** (one era; a spread across sites, races, sexes, state and county):

| Bronze file → line | Gold row | Verdict |
|---|---|---|
| `death_c516_r00_s0_a016.csv` (`Childhood (Ages <15, All Sites)`): `"Georgia",13000,N/A,***,1.9 ,1.6, 2.2,28 , 5 , 42,39,…` | state / all / all / childhood_under_15: 1.9, 1.6, 2.2, 39 | MATCH |
| `death_c515_r00_s0_a015.csv` (`Childhood (Ages <20, All Sites)`): `"Georgia",13000,N/A,***,2.1 ,1.9, 2.3,29 , 6 , 45,60,…` | state / all / all / childhood_under_20: 2.1, 1.9, 2.3, 60 | MATCH (u20 ⊇ u15) |
| `death_c516_r00_s0_a016.csv`: `"Gwinnett County",13135,Urban,***,1.5 ,0.9, 2.5,N/A , N/A , N/A,3,…` | 13135 / all / all / childhood_under_15: 1.5, 0.9, 2.5, 3 | MATCH |
| `death_c515_r00_s0_a015.csv`: `"Fulton County",13121,Urban,***,2 ,1.3, 3,1 , 1 , 3,5,…` | 13121 / all / all / childhood_under_20: 2.0, 1.3, 3.0, 5 | MATCH |
| `death_c066_r28_s1_a001.csv` (Prostate, Black NH, Male): `"Fulton County",13121,Urban,No,42.6 ,37.9, 47.7,10 , 5 , 17,68,…` | 13121 / black / male / prostate: 42.6, 37.9, 47.7, 68 | MATCH |
| `death_c055_r48_s2_a001.csv` (Breast, API NH, Female): `"Georgia",13000,N/A,Yes,11.1 ,9.3, 13.2,16 , 5 , 33,29,…` | state / asian_pacific_islander / female / breast_female: 11.1, 9.3, 13.2, 29 | MATCH |
| `death_c020_r05_s1_a001.csv` (Colon & Rectum, Hispanic, Male): `"Gwinnett County",13135,Urban,Yes,8.8 ,4.7, 14.6,3 , 2 , 3,4,…` | 13135 / hispanic / male / colon_and_rectum: 8.8, 4.7, 14.6, 4 | MATCH |
| `death_c040_r07_s2_a001.csv` (Pancreas, White NH, Female): `"Cobb County",13067,Urban,***,8.9 ,7.5, 10.6,20 , 8 , 32,28,…` | 13067 / white / female / pancreas: 8.9, 7.5, 10.6, 28 | MATCH |
| `death_c001_r38_s0_a001.csv` (All sites, AIAN NH): `"Georgia",13000,N/A,Yes,43.1 ,34, 54.2,44 , 37 , 48,17,…` | state / native_american / all / all: 43.1, 34.0, 54.2, 17 | MATCH |
| `death_c058_r28_s2_a001.csv` (Uterus, Black NH, Female): `"Richmond County",13245,Urban,***,7.2 ,4.8, 10.6,10 , 4 , 10,6,…` | 13245 / black / female / uterus: 7.2, 4.8, 10.6, 6 | MATCH |
| `death_c001_r48_s2_a001.csv`: `"Gwinnett County",13135,Urban,Yes,87 ,77, 98,7 , 4 , 10,62,…` | 13135 / asian_pacific_islander / female / all: 87.0, 77.0, 98.0, 62 | MATCH (bronze drops ".0") |
| `death_c001_r00_s0_a001.csv`: `"Taliaferro County",13265,Rural,No,185.1 ,121.6, 281.3,31 , 1 , 159,6,…` | 13265 / all / all / all: 185.1, 121.6, 281.3, 6 | MATCH |
| `death_c057_r00_s2_a001.csv`: `"Fulton County",13121,Urban,***,2.9 ,2.3, 3.6,4 , 1 , 6,17,…` | 13121 / all / female / cervix: 2.9, 2.3, 3.6, 17 | MATCH |

**4c Sentinel year attribution: N/A.** The only year source is the title window, pinned to `(2020, 2024)` and checked on every file. All 336 titles read `2020-2024`, and gold `year` = 2024 is the window end (the same convention as the sibling's 2019-2023 → 2023).

**4d Aggregate rows (feasibility screen; state rows come from bronze, nothing is derived).**
- All sites, all races, both sexes: the sum of the 159 county counts is 18,343 against a state count of 18,342, with 0 suppressed counties. That is consistent within rounding.
- Male + female = all at the state row, all sites: all 9,586 + 8,755 = 18,341 ≈ 18,342; white 6,566 + 5,667 = 12,233; black 2,567 + 2,634 = 5,201; API 200 + 201 = 401; Hispanic 243 + 242 = 485; AIAN 7 + 10 = 17.
- Race groups against `all` at the state row, every sex and site where no group is suppressed: worst ratio 0.9997.
- No parent is impossibly low. I tested whether a subgroup is published where its parent is suppressed, on four axes: sex (male/female published, `all` NULL): 0; race (group published, `all` NULL): 0; site (named site published, `all` NULL): 0; childhood (`under_15` published, `under_20` NULL): 0. The contract's authored checks (county ≤ state, groups ≤ all, sites ≤ all) also pass.

**4e Dedup tie-break: N/A.** One era, one file per site × race × sex, and each area appears once per file. The collision guard and `grain_uniqueness` pass.

**4f Suppression semantics: PASS.**
- County cell: `death_c001_r38_s0_a001.csv` `"Glynn County",13127,Urban,*,* ,*, *,* , * , *,3 or fewer,*,*,*,*` → 13127 / native_american / all / all: all four metrics NULL.
- State cell: `death_c080_r38_s1_a001.csv` `"Georgia",13000,N/A,*,* ,*, *,* , * , *,3 or fewer,*,*,*,*` → NULL.

Manifest markers: `rate *`, `rate_ci_lower *` and `rate_ci_upper *` are 48,342 each, `avg_annual_count 3 or fewer` is 48,342, and gold has exactly 48,342 NULL rows on every metric. Nothing is backed out: there is no `race_unknown` row and no residual.

## Validation Cross-Read

- `_validation.json`: 22 pass, 0 fail, 0 warning. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` all pass (`county_fips -> counties: all 159 keys resolve`, `demographic -> demographics: all 6 keys resolve`). `null_rate_spikes` passes.
- Contract `schema_hash`: `cd18ac4b2138346643e370618874963fb03a798bea70b26ad3c538f93452b28c`, version 1.0.0.
- **§4b masking audit:** no `_null_*` helper and no `masked_values` section, which is correct. Every published rate and bound is > 0 and inside its CI, and every count is ≥ 3. The one extreme (Charlton, 886.6) is extreme-but-conceivable: CI 134.2–2406.5 on about 4 deaths a year. It is preserved, documented in the key-metric description, and pinned by `check_documented_extreme`. The casts are strict, with markers masked first (`_scp.parse_number`), so an unexpected cell would stop the run rather than become a silent NULL.
- **§15b coverage:** the 14 authored checks cover:
  - CI bracketing, co-NULL, count ≥ 3 and rate > 0;
  - sex-specific sites, the full grid and the 160 geographies;
  - county → state publication and the county sum ≤ state;
  - race groups ≤ all and male + female = all, with tolerances correct for integer rounding (|a − m − f| ≤ 1.5 → ≤ 1);
  - sites ≤ all and u15 ≤ u20;
  - the year floor and tract NULL.

  Gap: suppression nesting on the sex, race and site axes (Fix 1). The sum checks pass vacuously when the parent row is NULL, so a parent withheld while its children are published goes unchecked.
- **v1 parity:** `N/A — no v1 baseline` (`docs/rebuild/v1-baseline.yaml` has no health entries).

## Cross-Era Consistency

One window and one export layout: no overlap years and no era boundaries. NULL sweep: each metric is 89.9% NULL in its only year (48,342 / 53,760). That is suppression, not a rename bug: every row's NULL pattern matches its bronze markers exactly (full trace above). No column is 100% NULL. 3d year-over-year continuity: N/A (a single year).

**Keeping the 48,342 fully suppressed rows: PASS.**
- §8 says suppressed values become NULL. Nothing in the standards drops a suppressed row, and health CLAUDE.md says to inherit publisher suppression.
- Each such row is a real publisher cell (`*` / `3 or fewer`) meaning "fewer than 16 deaths". It is information, and the `full_grid_per_geography` check depends on it.
- Approved precedent: `education/act_scores` keeps 8,973 of 70,927 rows with both metrics NULL.
- The concentration is in the data: all 8,904 AIAN county rows are suppressed, and the limitations line says so.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | 15 header cells pinned by position (the 4th by pattern, with its objective pinned per site). The six columns left out are listed on the manifest (`source_columns_not_served`). |
| Era routing | N/A | One layout; title, window, site label, subtitle and sort line checked on every file. |
| Filter logic logged and justified | PASS | Only the US row is dropped: 336 rows recorded as `us_comparator_row_no_georgia_geography`, asserted equal to the file count. |
| Normalization map completeness | PASS | 22/6/3 codes, `replace_strict`, every code matched to its own title label. |
| `strict=False` casts | PASS | None. Markers are masked, then the cast is strict. |
| Dedup keys and tie-break | PASS | Documented no-op; grain unique. |
| Year extraction | PASS | From the title window, pinned and checked. |
| §4b masks (5b) | PASS | None needed. |
| Quality-check coverage (5c) | LOW | Suppression nesting by sex, race and site not authored (Fix 1). |

## Required Fixes

### Fix 1: Author suppression-nesting quality checks for the sex, race and site axes
- **Severity**: LOW
- **Issue**: NCI's rule withholds a cell under 16 deaths, so a published subgroup always implies a published parent (≥ 16 in a part means ≥ 16 in the whole). The transform enforces this only on the geography axis (`published_county_implies_published_state`). On the other axes, the authored sum checks (`male_plus_female_equals_both_sexes`, `race_groups_within_all_races_count`, `named_sites_within_all_sites`, `childhood_under_15_within_under_20`) all filter on the parent being non-NULL. A parent wrongly NULL beside published children therefore passes every check. That could be a NCI regime change such as complementary suppression, or a parse or marker error on one file. Un-authored invariants are never enforced.
- **Evidence**: The invariant holds today on every axis (executed on gold): sex `male`/`female` published with `all` NULL: 0 groups; race group published with `all` NULL: 0; named site published with `all` NULL (among sites that have an `all` row): 0; `childhood_under_15` published with `childhood_under_20` NULL: 0. None of the 14 contract checks tests these.
- **Location**: `QUALITY_CHECKS` in `transform.py`
- **Suggested fix**: Add three checks modelled on `published_county_implies_published_state`:
  - (a) sex: per `(year, county_fips, demographic, cancer_site)`, count groups where a `sex IN ('male','female')` row has a non-NULL count, a `sex='all'` row exists, and its count is NULL; must be 0.
  - (b) race: per `(year, county_fips, sex, cancer_site)`, a non-`all` demographic published while `demographic='all'` is NULL; must be 0.
  - (c) site: per `(year, county_fips, demographic, sex)`, a non-`all` site published while the `cancer_site='all'` row exists and is NULL, plus `childhood_under_15` published while `childhood_under_20` is NULL; must be 0.

  These change prose and checks only, outside `schema_hash`, so no version bump. Re-run the transform.

## NEEDS_JUDGMENT

### Judgment Call 1: The recent 5-year trend (AAPC) is left out here but served by the sibling `cancer_incidence`
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The two State Cancer Profiles topics, from one publisher with the same export shape and the same trend columns, make opposite serving decisions. `cancer_incidence` serves `recent_trend_aapc` plus its CI as unit-less signed fractions (its contract: "a signed fraction (the published percent / 100: -0.029 = falling 2.9% a year)"). `cancer_mortality` keeps them in bronze. Mortality is a single pooled window, so the AAPC is its only time information. A user asking "are cancer deaths falling in Georgia?" gets an answer from the incidence table but none from the mortality table.
- **Evidence available**:
  - Georgia, all sites, all races, both sexes (`death_c001_r00_s0_a001.csv`): `…,18342,falling,-1.5 ,-2.0, -1.4`.
  - Trend coverage on Georgia rows: published on 3,923 rows, withheld where the rate is shown on 1,495 (manifest `trend_withheld_where_rate_published`), and never published where the rate is withheld.
  - The direction label follows exactly from the CI on all 3,923 published rows (stable 2,404, falling 1,415, rising 104; 0 disagreements), so dropping the label loses nothing if the AAPC is served.
  - The docstring's reasons are (a) no signed-percent unit, (b) "a different period from the pooled rate", and (c) its own suppression regime. On (a), the sibling shows the unit-less route passes validation. On (b), the cited footnote ("the time period used in the calculation of the joinpoint regression model may differ for selected counties") is about the joinpoint fit range. My understanding, not verified against NCI documentation, is that the recent 5-year AAPC for this release spans 2020–2024, the same years as the pooled rate. On (c), the sibling handles the separate suppression with its own `null_meaning`.
- **Why uncertain**: This is a scope decision about what to serve, not a data error. Excluding an optional column is allowed under the structure doc ("fact_metric (optional)"). The choice between a unit-less metric and a future signed-percent unit is platform policy.
- **Location**: `NOT_SERVED`, `COLUMNS`, the `limitations_text` "Not served" sentence, docstring item 6.
- **If confirmed, suggested fix**: My recommendation is to align with the sibling. Add `recent_trend_aapc`, `_ci_lower` and `_ci_upper` as signed fractions with no unit; leave the label unstored and check that it follows from the CI on every row; give them a `null_meaning` for trend-only withholding; add a check that the three are NULL together with the AAPC inside its CI. This is a schema addition (minor version bump if done after approval; free before). If Shane instead prefers no unit-less metrics, drop the AAPC from `cancer_incidence` too, so the two topics agree.

### Judgment Call 2: Sex-specific sites never appear under the Data Explorer's default `sex='all'` pin
- **Severity if confirmed**: LOW
- **Suspicion**: `breast_female`, `cervix`, `ovary` and `uterus` have rows only at `sex='female'`, and `prostate` only at `sex='male'`. This is correct and must not be relabelled `all`, because their rates are per 100,000 women or men (Georgia breast 21.0 with 1,405 deaths a year; prostate 21.6 with 1,037). Data Talk and MCP read the contract's `dependent_filter` (sex → cancer_site): `src/mcp/hierarchy.py` re-pins sex to a site's carrier, and `mismatch_advisories` explains an empty result. The Data Explorer, however, pins a has-total categorical to `all`, and `grep -rn dependent_filter web/src` finds nothing. So the Data Explorer would show an empty chart for prostate or breast until the visitor picks the sex, and a breakdown by `cancer_site` at `sex='all'` would silently omit the five sex-specific sites. The transform's own docstring flags this as a judgment item.
- **Evidence available**: Contract `dependent_filter` block, the `sex_specific_sites_carry_their_own_sex` check, and the empty grep result for `web/src`.
- **Why uncertain**: The gold is correct. This is a serving and UX gap whose fix belongs in the Data Explorer, not the transform, and the sibling `cancer_incidence` has the same design.
- **Location**: `web/src/lib/dashboard/` (deriveControls / queryPlan); no change in `transform.py`.
- **If confirmed, suggested fix**: Approve the gold as it is. Before serving either cancer topic, teach the Data Explorer to honor `dependent_filter`: when the chosen dependent value has a single carrier, set the primary to it. For a breakdown by the dependent column, either note the omitted values or re-pin per value.

## Notes

- `schema_hash` `cd18ac4b2138346643e370618874963fb03a798bea70b26ad3c538f93452b28c`; validation 22 pass / 0 fail / 0 warning; manifest total_bronze 54,096, total_gold 53,760, filtered 336.
- Coverage: 5,158 of 53,424 county rows published (90% withheld); 76 of 336 state rows withheld; county rows published by race: all 2,333, white 1,886, black 778, Hispanic 89, API 72, AIAN 0.
- Domain gate, already recorded in `src/etl/health/CLAUDE.md` ("Year semantics"): Data Talk's `period_estimates` / trend-refusal prose must be fixed before any pooled health topic is served. `year_meaning` alone does not trigger it. This applies here.
- Windows differ from the sibling: incidence 2019–2023 (year 2023), mortality 2020–2024 (year 2024). A cross-topic join on `year` matches nothing. The structure doc notes this, but the mortality `limitations` does not mention it. This is not a contradiction, so it is not a fix.
- The `source` string hardcodes "as retrieved 2026-10-24". A same-window re-pull with `--force` would leave it stale. A new window stops the run at the `EXPECTED_WINDOW` pin anyway.
- The Charlton County figure (Black men, 886.6) is as published. Charlton holds a large detention facility, which may explain a small, unusually aged population. This is speculation and does not affect the decision: the figure is preserved with its interval.
- Review artifacts: a scratch trace file was written under `data/_scratch/` and deleted after the review. No bronze, gold, transform or contract file was modified.
