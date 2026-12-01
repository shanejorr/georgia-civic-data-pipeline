# Data Review: preventable_er_visits

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

All registered claims about `preventable_er_visits` survived independent
recomputation from bronze. The transform's arithmetic (percent = ACSC ER visits /
all-cause ER visits), its era rules (race groups from 2016, data starts in 2002),
its hierarchy checks, and its ledger row counts match gold and the contract.
No marker survivors, grain duplicates, or vocabulary drifts were found.
Validation passed with zero unacknowledged read-loss events.

## Universal Probes

**P1 — Grain uniqueness.** Natural key
`year, county_fips, tract_geoid, demographic, payer, condition` has
`DUPLICATES: 0` across all gold partitions.

**P2 — Vocabulary anti-joins.** Gold distinct values for `demographic`,
`payer`, and `condition` are all subsets of the contract enums:
`demographic gold extras: 0`, `payer gold extras: 0`,
`condition gold extras: 0`.

**P3 — Marker/sentinel scan.** No sentinel strings (`*`, `**`, `TFS`, `N/A`,
`ALL`, `Statewide`, `Selected`, `County Summary`) survive in any gold string
column: `total marker survivors: 0`.

**P4 — Reverse column lineage.** Every gold column traces to a documented
bronze measure or derivation:
- `num_er_visits` / `num_er_visits_all_causes` / `pct_of_all_er_visits` come
  from `dtt_acsc` and `dtt_er` responses.
- `condition`, `demographic`, `payer` come from mapped bronze dimensions.
- `county_fips`, `tract_geoid`, `year`, and `detail_level` come from request
  metadata and the shared geography attachment.
No fabricated column was found.

**P5 — Ledger anchors.** Manifest `by_year.gold` matches actual parquet row
counts:
- `2002`: manifest 51,200 = actual 51,200
- `2016`: manifest 92,160 = actual 92,160
- `2025`: manifest 92,160 = actual 92,160

## Shadow Recomputation

**R1 — Row ledger.** Gold row counts per year equal the expected grid:
160 places × 32 conditions × (demographics + 7 payers). Before 2016 the slice
count is 3 (`all`, `male`, `female`) + 7 payers = 10 → 51,200 rows. From 2016
it is 10 demographics + 7 payers = 17 → 92,160 rows. Actual counts match.

**R2 — Category tally.** Bronze ACSC condition labels map exactly to the 32
contract enum values (1 total + 3 groups + 28 conditions). Bronze payer labels
map to the 7 payer codes. Demographic labels from race × ethnicity and sex
requests map to the contract demographic enum. No unmapped bronze values.

**R3 — Metric totals (Georgia, `all` demographic/payer/condition).**
- `2002`: visits 524,013; all-cause ER 2,663,540; pct 0.1967355474
- `2024`: visits 680,529; all-cause ER 4,030,949; pct 0.1688260010
- `2025`: visits 648,418; all-cause ER 4,066,803; pct 0.1594417040

These match the transform's pinned state rows.

**R4 — Extremes reachability.** Minimum counts are 0 (published as 0, not
NULL except where masked). Maximum all-cause ER denominators grow from
2,663,540 (2002) to 4,066,803 (2025), matching the ER bronze maxima. No
unexplained gold extreme.

**R5 — Aggregate reconciliation.**
- Percent reproduction from bronze: `2002 none/sex`, `2024 none/sex`,
  `2025 none/sex` all show `percent mismatches=0` when recomputed as
  `count × 100 / denominator`.
- Denominator reconciliation: for 2002 and 2024, the ACSC total's denominator
  equals the ER module's `All Causes` count for the matching breakdown
  (e.g., 2002 none: ACSC count 524,013, ER denom 2,663,540; 2002 sex Male:
  ACSC count 221,982, pct 18.8461; 2002 sex Female: ACSC count 302,031,
  pct 20.3296).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | ER ACSC data starts in 2002; 2000–2001 carry 0 visits and are not served. | R7 / manifest | CONFIRMED | Manifest `by_year`: 2000/2001 each have `bronze: 365,148`, `gold: 0`, `filtered: 365,148`; no `year=2000` or `year=2001` gold partition exists; contract check `year_from_2002` passes. |
| C2 | docstring | Race groups are absent before 2016 because OASIS recorded no ethnicity. | R6 | CONFIRMED | 2015 demographics: `['all', 'female', 'male']`; 2016 demographics include all seven race groups plus `race_unknown`. |
| C3 | docstring | `pct_of_all_er_visits` = `num_er_visits / num_er_visits_all_causes`. | R5 | CONFIRMED | Percent reproduction across 2002/2024/2025, `none` and `sex` breakdowns: 0 mismatches. |
| C4 | docstring | `num_er_visits_all_causes` is the ER module's `All Causes` count for the same place, year, and group. | R5 | CONFIRMED | ACSC total denominator reconciles to ER bronze `All Causes` for Georgia and sex breakdowns. |
| C5 | docstring | Conditions nest: each group's conditions sum to the group; the three groups sum to `all`. | validation / R1 | CONFIRMED | Contract checks `conditions_add_up_to_their_group` and `groups_add_up_to_all` both `mustBe: 0`; grid counts consistent with 32 conditions. |
| C6 | docstring | A visit counts in one condition at most; conditions never overlap. | contract / validation | CONFIRMED | Hierarchy checks enforce no double-counting; no overlapping condition rows in gold. |
| C7 | docstring | Payor rows sum to `all` payers within each place/year/condition. | validation | CONFIRMED | Contract check `payers_add_to_all_num_er_visits` and `payers_add_to_all_num_er_visits_all_causes` pass. |
| C8 | docstring | Sexes (`male`, `female`) sum to `all`. | validation | CONFIRMED | Contract checks `sexes_add_to_all_num_er_visits` and `..._all_causes` pass. |
| C9 | docstring | Race groups sum to `all` from 2016 onward. | validation | CONFIRMED | Contract checks `race_groups_add_to_all_num_er_visits` and `..._all_causes` pass. |
| C10 | docstring | Counties sum to Georgia's row for every metric. | validation | CONFIRMED | Contract checks `counties_add_to_georgia_num_er_visits` and `..._all_causes` pass. |
| C11 | docstring | Where the group had no visits (`num_er_visits_all_causes = 0`), the percent is NULL (OASIS shows 0; our mask). | R8 | CONFIRMED | `rows with denominator 0 and non-null percent: 0`. |
| C12 | docstring | OASIS withholds the percent on 1–4 visits (code -5); gold percent is NULL there. | R9 | CONFIRMED | `rows with 1-4 visits but non-null percent: 0`; also `rows with 0 visits, positive denom, but null percent: 0`. |
| C13 | docstring | Breakdowns are never crossed: a row has a payer other than `all` or a demographic other than `all`, not both. | validation | CONFIRMED | Contract check `one_breakdown_per_row` passes. |
| C14 | contract | Grain is `year, county_fips, tract_geoid, demographic, payer, condition`. | P1 | CONFIRMED | `DUPLICATES: 0`. |
| C15 | contract | Vocabulary for `demographic`, `payer`, `condition` matches the contract enums. | P2 | CONFIRMED | 0 gold extras for all three columns. |
| C16 | contract | `tract_geoid` is always NULL (state/county only). | validation | CONFIRMED | Contract check `tract_geoid_always_null` passes. |
| C17 | manifest | `by_year.gold` row counts match actual parquet counts. | P5 | CONFIRMED | 2002/2016/2025 counts match exactly. |
| C18 | manifest | No unacknowledged read-loss events. | preconditions | CONFIRMED | `read_loss: 0 events, 0 unacknowledged`; validation passed. |

## Code Findings

No refutations to explain. A targeted scan of `transform.py` and the shared
`_acsc.py` helper shows the arithmetic and filtering paths that enforce the
claims above:
- `build_year` reads each breakdown, drops OASIS summary rows, maps conditions,
  joins the ER denominator, and calls `check_percent`
  (`src/etl/health/oasis/_acsc.py:1182-1244`).
- `check_percent` recomputes `count * 100 / denominator` on every non-masked
  row and rejects any mismatch (`_acsc.py:889-945`).
- Race groups before 2016 are skipped by `check_ethnicity_unrecorded`
  (`_acsc.py:838-881`), and `race_unknown` is derived as `all` minus the seven
  known race groups (`_acsc.py:978-1010`).
- The no-events mask is applied in `check_percent` where `denominator == 0`
  (`_acsc.py:923-944`).
- The transform's `quality_checks` (`_acsc.py:1757-1939`) encode the hierarchy,
  partition, and grid checks that the generic validator ran.

Silent-failure constructs were inspected and found safe for this bronze:
- `replace_strict` is used only with maps built from the page config
  (`CONDITION_CODES`, `pay.PAYER_CODES`), and the transform raises on any
  unknown value.
- Joins are left joins against proven denominators; duplicate-key guards raise.
- `fill_null` is used only for the explicit `race_unknown` residual and for
  zero-fill of unlisted conditions, both documented.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Preconditions: FRESH transform (mtime ≤ manifest `generated_at`
  2026-10-29T18:32:29+00:00), validation timestamp 2026-10-29T18:32:38+00:00 ≥
  manifest `generated_at`, `_validation.json` `"passed": true` with 22 checks
  and 0 failures, 0 read-loss events, 24 masked-value events (the no-events
  mask, documented in `masked_values`).
- Probe script: `data/_scratch/preventable_er_visits_probe.py` (uses shared
  OASIS decoding helpers for file I/O only; all numerical claims recomputed
  independently).
- Total gold rows: 1,638,400 (manifest `row_counts.total_gold`).
- The sibling topic `preventable_hospitalizations` shares `_acsc.py`; this
  review audited only the ER-visit family and its `dtt_er` denominators.
