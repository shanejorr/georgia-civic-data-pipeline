# Data Review: dementia_er_visits

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 15 confirmed / 0 refuted / 0 unverifiable of 15 registered
**Must-fix count**: 0

## Summary

The transform faithfully converts OASIS ADRD emergency-room-visit responses into the planned fact table. Independent decoding of the gzipped bronze JSON (one response at a time) reproduces Georgia's and the counties' 2024 counts and rates exactly; the crude rate equals `num_er_visits / num_population * 100,000` on every row; suppression, no-population masking, race/ethnicity residuals, cause additivity, and the held-back 2025 year all behave as documented. Generic validation passed with 22/22 checks and no read-loss events. No data accuracy issues were found.

## Universal probes

**P0 — Freshness and validation state**

```text
transform mtime : 2026-10-28T18:27:18.431939+00:00
manifest gen    : 2026-10-28T18:27:57.214886+00:00
validation ts   : 2026-10-28T18:30:22.065693+00:00
validation pass : True
FRESH
read_loss events: 0
```

**P1 — Grain uniqueness**

Grain: `(year, county_fips, tract_geoid, demographic, cause)`. Duplicate tuples: **0**. `tract_geoid` is NULL on every row.

**P2 — Vocabulary anti-joins**

Gold cause values (25) and demographic values (11) match the contract enums exactly. No suppression-marker strings survive in string columns.

**P3 — Marker and sentinel scan**

No `*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, or `Unknown Georgia County` values found in `county_fips`, `demographic`, or `cause`. Scan complete.

**P4 — Reverse column lineage**

Gold columns trace to bronze as follows:
- `year` from the request `Times` / folder year
- `county_fips` from `Geography` via the counties dimension; `tract_geoid` intentionally NULL
- `demographic` from the `Sex` breakdown and the `Race × Ethnicity` breakdown (platform race groups + residual `race_unknown`)
- `cause` from the `Cause` row header
- `num_er_visits`, `er_visit_rate_per_100k`, `age_adjusted_er_visit_rate_per_100k` from the three ER measures
- `num_population` from the separate OASIS population module (`dtt_population`)

SES and payer rows are filtered out and recorded on the manifest, consistent with the structure doc and topic decisions.

**P5 — Ledger anchors**

Manifest `row_counts.total_gold` = 396,000; actual parquet rows = **396,000**. Years processed = 9 (2016-2024); 2025 has 0 gold rows and 216,545 filtered rows, matching the held-back decision.

## Shadow recomputation

**R1 — Crude-rate proof**

Recomputed `er_visit_rate_per_100k` from `num_er_visits / num_population * 100,000` for every row with positive population:

```text
rows checked:                  329,471
exact matches (within 1e-6):   329,471
mismatches:                    0
```

This matches the manifest's `crude_rate_reproduced_rows` count.

**R2 — Suppression and no-population rules**

- Rows with 1-4 visits and a non-null rate: **0**
- Rows with `num_population = 0` and a non-null rate: **0**
- `race_unknown` rows with population or a rate: **0**

**R3 — F02 October-2022 codes**

Rows with cause in `dementia_with_anxiety`, `dementia_with_mood_disturbance`, `dementia_with_psychotic_disturbance` and `year < 2022` and non-zero visits: **0**.

**R4 — Cause additivity**

On county rows:
- The 8 groups sum to `all`: mismatches = **0**
- Alzheimer's subtypes sum to `alzheimers_disease`: mismatches = **0**
- `dementia_in_other_diseases` subtypes sum exactly: mismatches = **0**
- G31 direct subtypes never exceed `other_degenerative_nervous_system_diseases`: violations = **0**
- G31 listed subtypes (including Lewy body / corticobasal, which are inside `other_specified_degenerative_nervous_system_diseases`) exceed the parent on **678** county place-year-demographic combinations, as expected from the documented nesting.

**R5 — Demographic additivity**

For `cause = 'all'`, county and state rows:
- `male + female` = `all`: mismatches = **0**
- The seven race groups + `race_unknown` = `all`: mismatches = **0**

County visits also sum to Georgia's state row for `cause = 'all'` every year (2016-2024: all match).

**R6 — Source spot-check (2024 Georgia)**

Decoded the 2024 `none`, `sex`, and two `race-eth` responses independently:

| demographic | bronze visits | gold visits |
|-------------|--------------:|------------:|
| all         | 4,141         | 4,141       |
| male        | 1,871         | 1,871       |
| female      | 2,270         | 2,270       |
| hispanic    | 125           | 125         |
| white       | 2,544         | 2,544       |
| black       | 1,325         | 1,325       |
| asian       | 31            | 31          |
| native_american | 8         | 8           |
| pacific_islander | 2        | 2           |
| multiracial | 72            | 72          |
| race_unknown | 34           | 34          |

Georgia 2024 selected causes match byte-for-byte:
- `all`: visits 4,141, crude 36.95932813814238, age-adjusted 31.6997518
- `unspecified_dementia`: visits 2,750, crude 24.54434976573087, age-adjusted 21.1925326
- `alzheimers_disease`: visits 637, crude 5.685363927552934, age-adjusted 4.8926145
- `dementia_in_other_diseases`: visits 97, crude 0.8657461553730527, age-adjusted 0.7413264

**R7 — Withheld-rate spot-check**

For 2024, `cause = 'all'`, county `all`/`male`/`female` rows with 1-4 visits and a non-null age-adjusted rate: **0**.

**R8 — Pinned figures**

All pinned figures in `transform.py` match gold:
- 2016 Georgia all: 3,463 visits, crude 33.6, age-adjusted 36.1
- 2024 Georgia all: 4,141 visits, crude 37.0, age-adjusted 31.7
- 2024 unspecified_dementia: 2,750 visits
- 2024 alzheimers_disease: 637 visits
- 2024 dementia_in_other_diseases: 97 visits
- 2024 Fulton (13121) all: 337 visits, age-adjusted 30.4
- 2024 Cobb (13067) all: 246 visits

Highest key metric: 5,253.1870293 for `asian`, Washington County (13303), 2023, `cause = all`, 7 visits, population 96 — identical to the manifest's `prose_facts.highest_key_metric`.

**R9 — Held-back year**

2025 rows in gold: **0**. The manifest records 216,545 2025 bronze rows as filtered with the documented hold-back reason.

## Claim register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | contract / transform | Grain is `(year, county_fips, tract_geoid, demographic, cause)`; 44,000 rows/year; no duplicates | P1 | CONFIRMED | 0 duplicates; 396,000 total rows across 9 years |
| C2 | transform / contract | Coverage is 2016-2024; 2025 held back | P0, R9 | CONFIRMED | gold years 2016-2024; 2025 has 0 rows; manifest filter reason present |
| C3 | contract / manifest | 25 cause values; 8 groups add to `all`; Alzheimer's and F02 subtypes add exactly; G31 direct subtypes ≤ parent; G31 listed subtypes overlap | R4 | CONFIRMED | groups sum mismatch 0; subtype mismatches 0; G31 listed over parent on 678 rows |
| C4 | contract / transform | 11 demographic values; `race_unknown` is the residual; it has no population or rate | P2, R5, R6 | CONFIRMED | 11 values match enum; residual matches at state and county levels; 0 `race_unknown` rows with population/rate |
| C5 | contract | `num_er_visits` is a count, never NULL, non-negative | P0 validation | CONFIRMED | validation `num_er_visits_non_negative` passes; null_count 0 |
| C6 | contract | `num_population` is the place/group denominator, NULL only for `race_unknown`, constant across causes | R5, P0 | CONFIRMED | 0 place-group-years with >1 population value; `race_unknown` has no population |
| C7 | contract | `er_visit_rate_per_100k = num_er_visits / num_population * 100,000` (pooled) | R1 | CONFIRMED | 329,471/329,471 exact matches |
| C8 | contract / transform | Age-adjusted rate is OASIS's value; codes become NULL | R6 | CONFIRMED | Georgia 2024 age-adjusted 31.6997518 matches bronze byte-for-byte |
| C9 | transform / contract | Rates withheld on 1-4 visits (both NULL) | R2 | CONFIRMED | 0 rows with 1-4 visits and a rate |
| C10 | transform / contract | No rate where `num_population = 0` | R2 | CONFIRMED | 0 rows with pop=0 and a rate |
| C11 | transform / contract | Counties add to Georgia; sexes and race groups add to `all` | R5 | CONFIRMED | county/state sums match for every year |
| C12 | transform | Pinned figures match source | R8 | CONFIRMED | all pins OK |
| C13 | transform / contract | F02 October-2022 codes have no visits before 2022 | R3 | CONFIRMED | 0 pre-2022 visits |
| C14 | transform / contract | 2025 is held back; bronze still decoded and cross-checked | P0, R9 | CONFIRMED | 216,545 2025 rows filtered; 0 gold rows |
| C15 | manifest / contract | No unacknowledged read-loss events; validation fresh and passing | P0 | CONFIRMED | 0 read-loss events; validation 22 pass / 0 fail / 0 warning |

## Code findings

The transform delegates decoding, geography attachment, population joins, cause mapping, residuals, and validation to the shared helpers `_rate_topic.py` and `_hospital.py`. No per-topic silent-failure constructs were found:

- `_dtt.decode` raises if the value count does not equal `rows × years × measures`.
- `replace_strict(causes.codes)` has no default fallback; an unknown cause would raise.
- The no-population mask explicitly raises if a zero-population row carries a non-zero published rate or events with a coded/NULL count.
- `facts()` re-derives prose figures from the gold frame and raises on mismatch.
- The transform runs `validate_output` and `run_topic_validation`; the latter produced 22 passing checks.

## Required fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Schema hash: `a5bd733d3f0c50b6a48b901183d7e03905e3534f246b5c92a7c73e19a1615d2b`.
- Validation: 22 pass / 0 fail / 0 warning.
- The only mutation made by this review is the creation of this report file and the temporary probe script `dementia_er_visits_probe.py` in the repo root, used to generate the evidence above.
