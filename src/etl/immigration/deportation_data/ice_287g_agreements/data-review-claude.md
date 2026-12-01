# Data Review: ice_287g_agreements

**Date**: 2026-09-25
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

This is a re-review of the approved topic after one change: the relabel change, which applied the previous review's Judgment Call 1. The gold is correct. I rebuilt all 20,000 cells from `ice_287g_agreements_sf_2026-09-19.parquet` with independent code, which excludes the relabel successor from the signed count. Every cell matches, with 0 mismatches and 0 unmatched keys.

I also diffed the new gold against the gold currently served from R2. Exactly 4 cells changed, all in 2008 and all in `num_agreements_signed`, each down by 1:
- state `all`: 3 → 2
- state `jail_enforcement_model`: 2 → 1
- Hall 13139 `all`: 2 → 1
- Hall 13139 `jail_enforcement_model`: 1 → 0

No `num_agreements_active` cell moved. This is exactly the intended effect.

The contract prose describing the change agrees with the gold and the bronze. The schema is unchanged: `schema_hash` is still `2dc5d992…` and the version is 1.0.0. The two fixes from the previous review (the 2007-only mask and the prose corrections) are in place.

v1 parity: N/A. The immigration domain has no v1 baseline.

## Manifest Verification

**Preconditions**: FRESH.
- Transform mtime 2026-09-26T02:52:09Z; manifest generated 02:52:20Z; validation 03:06:58Z.
- Validation `passed: true`: 21 pass / 0 fail / 1 warning.
- `read_loss`: 0 events (section absent).
- `masked_values`: 1 entry (800 cells, 2007).
- `reclassified`: 1 event, `{"year": 2008, "count": 1, "reason": "ICE relabel of an existing MOA (same agency and signing date, new model): not counted as a second signing in num_agreements_signed"}`. This is the new change's audit trail.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| `agreement_type` (from `support_type`) | 7 | 7 of 7 documented spellings | 0 | PASS |

**2a Completeness.** The bronze doc's seven `support_type` spellings (Georgia counts "77 / 29 / 30 / 8 / 1 / 1 / 1") all appear in `bronze_values_seen`.

**2b Correctness.** Every entry is semantically right. The transform also cross-checks each one against DDP's model token in `agreement_id` and raises on any disagreement; none was raised.

| Bronze `support_type` | Gold `agreement_type` | Correct? | Evidence |
|---|---|---|---|
| `Jail Enforcement Model` | `jail_enforcement_model` | Yes | current label; token `JEM` |
| `JAIL ENFORCEMENT` | `jail_enforcement_model` | Yes | 2007–2013 spelling; `GA-hall-county-sheriff-office#JEM#2008-02-29` prints `JAIL ENFORCEMENT` |
| `Jail Enforcement` | `jail_enforcement_model` | Yes | token `JEM` |
| `Task Force Model` | `task_force_model` | Yes | token `TFM` |
| `TASK FORCE` | `task_force_model` | Yes | `GA-department-of-public-safety#TFM#2007-07-27` |
| `Warrant Service Officer` | `warrant_service_officer` | Yes | token `WSO` |
| `JAIL & TASK FORCE` | `jail_and_task_force` | Yes | `GA-hall-county-sheriff-office#JTF#2008-02-29`, kept distinct, not split |

**2c Contract cross-check.** The 4 values in `gold_values_produced` plus `all` equal the contract `enum` of 5. PASS.
**2d Unmapped.** 0. PASS.
**2e Asian/PI conflation.** N/A: there is no `demographic` column. The math-test script printed `SKIP: no demographic column`, and the validator reports "No demographic column (skipped)".
**2f Mutual exclusivity.** N/A: there is no demographic column. `agreement_type` is a true partition, enforced by `*_types_sum_to_all`.

**Relabel detection (the change).** `relabel_successors` pairs rows on the same agency and `signed` where the old row is `superseded`, the model differs, and the new row was first listed on or after the old row's last listing. Evidence it finds the right rows:

- **Georgia.** It finds exactly one pair. Bronze:
  - `GA-hall-county-sheriff-office#JTF#2008-02-29`: `superseded`, `JAIL & TASK FORCE`, first 2008-04-29, last 2013-01-18, removed_by 2013-04-02.
  - `GA-hall-county-sheriff-office#JEM#2008-02-29`: `superseded`, `JAIL ENFORCEMENT`, first 2013-04-02, last 2013-06-01, removed_by 2013-09-03.

  This is DDP's README definition ("the old one is `superseded`, as is ICE's 2011–13 relabel of one MOA under a new model (same signing date)"). No other Georgia superseded row has a same-day, different-model sibling. I checked the 15 Georgia superseded rows.
- **National.** Applied to all states, the rule returns 25 pairs. Every one is a JTF/TFM → JTF/JEM relabel whose new label was first listed between 2010-04-23 and 2013-04-02, so there are no false positives in this release.
- **Relabel chains.** In the 4 chains elsewhere (for example AZ DPS TFM → JTF → JEM), the successor would appear in two pairs. That trips the transform's `an agreement relabels two MOAs` guard, so the failure is loud, not silent. Georgia has no chain.

**Row-count reconciliation.** Bronze here means Georgia agreement rows by `signed` year. Gold is a complete grid.

| Year(s) | Bronze agreements | Gold rows | State `all` signed | Notes |
|---|---|---|---|---|
| 2002–2006 | 0 each | 800 each | 0 | Grid zeros; Georgia's earliest `signed` is 2007-02-13 |
| 2007 | 2 | 800 | 2 | Cobb JEM, DPS TFM |
| **2008** | **3** | 800 | **2** | Hall JTF + Whitfield JEM `2008-02-04`; Hall's JEM relabel is the 1 reclassified row |
| 2009 / 2013 / 2016 | 1 / 4 / 4 | 800 each | 1 / 4 / 4 | |
| 2018 / 2019 / 2020 | 3 / 1 / 7 | 800 each | 3 / 1 / 7 | |
| 2025 / 2026 | 37 / 85 | 800 each | 37 / 85 | Matches the bronze doc's "37 agreements signed in 2025 and 85 in 2026" |
| Other years | 0 | 800 each | 0 | |
| **Total** | **147** | **20,000** | **146** | 147 bronze = 146 signings + 1 reclassified relabel |

**3b**: the actual parquet row count is 20,000, which equals `total_gold`. The grid is 25 years × (5 state + 159×5 county) rows, and `total_filtered` is 0.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `signed` | `year` (calendar year) | MAPPED |
| `county_fips` (agreements; agencies fallback) | `county_fips` | MAPPED. The fallback filled 0 rows, with 0 agreement/agency disagreements. |
| `state` / `state_abbr` / `state_fips` | — | CORRECTLY EXCLUDED: Georgia filter only. `state == 'Georgia'` and `state_fips == '13'` both return 147. |
| `support_type` | `agreement_type` | MAPPED (renamed per the topic guidance) |
| `status` | — | CORRECTLY EXCLUDED. It drives the as-of assertion and relabel detection. The bronze doc allows "or derive the active-stock variant from listing dates". |
| `jurisdiction_level` | — | CORRECTLY EXCLUDED per the topic guidance. It is used for county placement. |
| `first_appeared`, `last_appeared`, `removed_by` | `num_agreements_active` (derived); `as_of = max(last_appeared)` | MAPPED (transform-time). `last_appeared` also drives relabel detection. |
| `ORI9` | — | CORRECTLY EXCLUDED (future `ori` FK; documented) |
| agency names/ids, `county` name, `ice_type`, geometry/match provenance, `moa*`, `sheet_row` | — | CORRECTLY EXCLUDED (dimension attributes / audit trail) |
| agencies table, ICE sheet | — | CORRECTLY EXCLUDED (lookup / QA note `ice_sheet_qa` only) |
| (derived) | `num_agreements_signed` (key), `num_agreements_active` | MAPPED |

No column is fabricated.

**Contract prose fidelity.** I audited the served text against the bronze doc and README and found no contradictions. The claims touched by the change hold:
- **Limitations**: "the source keeps both labels as agreements, but it is one instrument, so 2008 counts that signing once, under Jail & Task Force". Gold 2008 state has `jail_and_task_force` 1 and `jail_enforcement_model` 1 (Whitfield).
- **`num_agreements_signed` description**: "the MOA counts once, in 2008, under jail_and_task_force". Gold Hall 2008 has `jail_and_task_force` 1 and `jail_enforcement_model` 0.
- **`active_within_cumulative_signed` description**: "its listing window holds no 31 December in this release". Bronze window 2013-04-02 → 2013-09-03.

All of the previous review's Fix 2 items are in the served text: the "attest agencies, not agreement windows" wording, no "takes the earliest" clause, the two-metric `year` description, and "at most". The fifth NULL-county row and the NJC `Elbert County` sheet row were bronze-doc errors noted last time; the bronze doc now states both correctly.

## Value-Level Spot Checks

**Full-population check (strongest evidence).** I recomputed every cell with independent code:
- `replace_strict` recode.
- signed = `signed.year == year` and not the Hall JEM successor.
- active = `first_appeared <= ref < removed_by` (or `removed_by` NULL), with ref = 31 Dec, or 2026-09-18 for 2026.
- NULL for 2007.

Output: `expected rows 20000 gold rows 20000` / `unmatched 0` / `mismatches 0`.

**Served-vs-new diff.** I copied the served R2 gold (read-only) and joined it to the local gold. Output: `served rows 20000 local rows 20000` / `unmatched 0` / `changed cells: 4`:
- 2008 state `all`: signed 3 → 2, active 4 → 4
- 2008 state `jail_enforcement_model`: signed 2 → 1, active 2 → 2
- 2008 13139 `all`: signed 2 → 1, active 1 → 1
- 2008 13139 `jail_enforcement_model`: signed 1 → 0, active 0 → 0

These are exactly the four cells the change intends.

**4a Extreme rows.**
- **Global max `num_agreements_signed` = 85** (2026, state, `all`). Bronze 2026 signings: "Jail Enforcement Model 10, Task Force Model 66, Warrant Service Officer 9". Gold 2026 state: jem 10, tfm 66, wso 9, jtf 0, all 85. MATCH.
- **Global max `num_agreements_active` = 125** (2026, state, `all`). Bronze `status == 'active'`: "Jail Enforcement Model 21, Task Force Model 76, Warrant Service Officer 28". Gold: jem 21, tfm 76, wso 28. MATCH. The transform asserts this equality.
- **County max = 4 signed / 5 active** (2026: 13027 Brooks and 13119 Franklin; also 13275 and 13321 at 4/4).
  - Franklin bronze: sheriff WSO `2025-11-10`; Lavonia PD TFM `2026-07-29` (first 2026-08-13); sheriff TFM `2026-09-04`; Canon PD TFM `2026-09-08`; Franklin Springs PD TFM `2026-09-10` (first 2026-09-11). All active. Gold 13119: 2026 all 4/5, tfm 4/4; 2025 all 1/1. MATCH.
  - Brooks bronze: Morven PD TFM `2025-08-28`; sheriff JEM/TFM/WSO `2026-06-03`; Quitman PD TFM `2026-09-02`. Gold 13027: 2026 all 4/5, jem 1/1, tfm 2/3; 2025 tfm 1/1. MATCH.
- **Min = 0.** 2002–2006 state `all` is (0, 0) in every year. Georgia's earliest `signed` is `2007-02-13`, so these are real zeros.

**4b Ordinary traces.**
- **Relabel (the change), Hall 13139.** Bronze Hall rows:

  | Agreement | Signed | First listed | removed_by |
  |---|---|---|---|
  | JTF | `2008-02-29` | 2008-04-29 | 2013-04-02 |
  | JEM (relabel) | `2008-02-29` | 2013-04-02 | 2013-09-03 |
  | JEM | `2013-06-28` | 2013-09-03 | 2016-08-19 |
  | JEM | `2016-06-23` | — | — |
  | JEM (active) | `2020-06-09` | — | — |

  - Expected 2008: signed all 1 (jtf 1, jem 0), active all 1 (jtf).
  - Expected 2013: signed jem 1 (the 2013-06-28 renewal), active jem 1.

  Gold: `(2008, '13139', 'all', 1, 1)`, `(2008, '13139', 'jail_and_task_force', 1, 1)`, `(2008, '13139', 'jail_enforcement_model', 0, 0)`, `(2013, '13139', 'all', 1, 1)`, `(2013, '13139', 'jail_enforcement_model', 1, 1)`. MATCH.
- **Wayback regime, Cobb 13067.** Bronze JEM signings: `2007-02-13`, `2013-06-27`, `2016-06-30`, `2020-06-09` (removed_by 2021-01-15), plus Marietta PD TFM `2026-01-07`.
  - Expected signed: 1 in 2007, 2013, 2016, 2020 and 2026.
  - Expected active: 1 for 2008–2020, 0 for 2021–2025, 1 for 2026, NULL for 2007.
  - Gold series: exactly that. MATCH.
- **Year boundary, Oconee 13219.** Bronze WSO signed `2019-12-31`, first listed 2020-04-01. Gold: 2019 (1, 0), then 2020–2026 active 1. MATCH.
- **ICE-dated regime, Camden 13039.** Bronze: JEM, WSO and TFM signed 2026; JEM and WSO `removed`. Gold 2026: (3, 1). MATCH.

**4c Sentinel year-attribution.** N/A. The only year-bearing strings are filename release stamps, used to pick the newest snapshot. `year` comes from the `signed` date, and the 2026 reference date comes from data (`max(last_appeared)` = 2026-09-18).

**4d Aggregate reconciliation.** State rows are derived by `cube_aggregate`, with no `.mean()`. There are 32 non-zero state-minus-county gaps across 125 (year, type) cells and none is negative. Each is explained by the 5 NULL-county agreements:

| Agreement | Signed in | Active in |
|---|---|---|
| DPS TFM `2007-07-27` | 2007 | 2008–2012 |
| DOC JEM `2018-02-05` | 2018 | 2018–2019 |
| DOC JEM `2020-06-09` | 2020 | 2020–2026 |
| DPS TFM `2025-03-10` | 2025 | 2025–2026 |
| NJC Probation TFM `2026-08-02` | 2026 | 2026 |

After the change, 2008 `all` signed is state 2 = county sum 2 (Hall + Whitfield): the successor is removed from both grains consistently. PASS.

**4e Dedup tie-break.** N/A. This is one snapshot, `agreement_id` is asserted unique, the grids are complete cross products, and the collision guard runs first.

**4f Suppression.** N/A. The topic is in `exempt_topics` with the reason "rows are agreements between ICE and an agency, not people". The bronze doc's "Suppression Markers" section says "None".

## Validation Cross-Read

- `_validation.json`: passed, 21 pass / 0 fail / 1 warning.
  - `contract_parquet_schema`: "All 50 parquet file(s) match the contract".
  - `grain_uniqueness`: pass.
  - `contract_quality_sql`: "All 13 contract quality checks pass". These include `active_within_cumulative_signed`, which is the invariant most exposed to the change: an agreement active without a same-cell signing would break it. It holds.
  - `foreign_keys`: "county_fips -> counties: all 159 keys resolve".
  - Warning: `null_rate_spikes` "num_agreements_active year=2007: null_rate=100.0%". This is the documented §4b mask, now correctly scoped to 2007 only.
- `schema_hash`: `2dc5d992aadfda3ef2baf62117b67631aebb07fe23939737f10c2dc01f38f2b6`, unchanged from the previous review. That is correct: the change touches values and prose only, so the version stays 1.0.0.
- **§4b masking audit.** `_null_unobservable_active` is the only mask. PASS.
  - The manifest `masked_values` entry reports count 800, years [2007]; gold 2007 has 800 NULL active cells (`metric_stats` 2007 `null_count` 800).
  - The mask is documented in the column `description` and `null_meaning`.
  - The range guard is present (`unit: count` gives `>= 0`).
  - The co-null check `active_null_only_before_first_ice_list` (`2007 <= year < 2008`) enforces it.
- **Relabel exclusion audit.** The newer member's signing is excluded, not masked or filtered, so it is recorded as a `reclassified` event (count 1, year 2008) and a `relabel_pairs` note. Code, manifest, contract and bronze-doc consideration 10 all agree. PASS.
- **§15b coverage.** The authored checks cover the topic's invariants:
  - type partition sums to `all` (both metrics)
  - county sum ≤ state (both metrics)
  - complete grids, no year gaps
  - signed never NULL
  - active co-null rule
  - active ≤ cumulative signed

  The code also asserts the as-of stock equals DDP `status == 'active'`. No obvious invariant is missing. PASS.
- **v1 parity** (verbatim): `entry present: False` / `DIFFERS from v1` / `v1:  None` / `now: b14e670ad7758021bcc7f7fb9129de1807e34e30c515fdb576f09e8b487d0bc4`. This is **N/A — no v1 baseline** for the immigration domain.

## Cross-Era Consistency

- **Overlap years.** None: this is a single DDP snapshot.
- **Continuity (3d).**
  - State signed, 2007–2026: 2, 2, 1, 0, 0, 0, 4, 0, 0, 4, 0, 3, 1, 7, 0, 0, 0, 0, 37, 85.
  - State active, 2008–2026: 4, 4, 5, 5, 5, 4, 4, 4, 4, 4, 7, 6, 8, 6, 6, 6, 6, 43, 125.
  - There is no >10x jump and no reverting single-year level shift.
  - The 2024 → 2025 → 2026 rise is the documented 2025–26 surge (43 = 6 + 37; all 37 agreements signed in 2025 were listed by 31 Dec 2025).
  - The change lowers 2008 signed from 3 to 2 and leaves the active series untouched.
- **Cross-year NULL sweep (3c).** `FLAG num_agreements_active: ~100% NULL only in [2007]`. This is the deliberate mask; no other column is flagged.
- **Wayback lag.** Gwinnett's `2009-10-15` MOA was first captured `2010-04-23`, so it is not active on 31 Dec 2009. This is disclosed in the limitations.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Explicit `AGREEMENT_COLUMNS` select; missing columns raise. |
| Era routing | PASS / N/A | Single snapshot. `_newest()` picks by release stamp. The agencies table and ICE sheet contribute no rows. |
| Filter logic logged + justified | PASS | `state == 'Georgia'` returns 147, the same as `state_fips == '13'`. |
| Normalization map vs structure doc | PASS | 7 of 7 spellings; `replace_strict`; cross-checked against the `agreement_id` token. |
| `strict=False` casts | PASS | Only the QA-only ICE-sheet `SIGNED` parse. |
| Dedup keys + tie-break | PASS / N/A | Unique `agreement_id`; complete grids. |
| Year extraction | PASS | `signed.dt.year()`; 2026 reference date = data-derived as-of 2026-09-18; `removed_by == ref` counts as already out. |
| Relabel successor exclusion (new) | PASS | One Georgia pair, matching the README definition. The national rule gives 25 pairs, all real 2010–13 relabels. Chains raise loudly. The successor is excluded from `_signed` only, so `_active` is unchanged. The newer member is recorded (reclassified event + note). |
| §4b mask (5b) | PASS | Scoped to 2007 (800 cells), recorded, documented, guarded. |

## Notes

- `schema_hash` `2dc5d992aadfda3ef2baf62117b67631aebb07fe23939737f10c2dc01f38f2b6`; contract `version: 1.0.0`. Validation: 21 pass / 0 fail / 1 warning (the explained 2007 NULL-rate spike).
- **Drift is expected.** The gold hash is now `b14e670a…`, against the approved `730777a6…` in `topic-status.yaml`. The four changed cells explain it. The topic needs re-approval, and the new contract prose must ship with the gold: until both reach production, the served 2008 state `all` signed count stays 3.
- **Bronze doc nit (no gold effect).** ETL Considerations now has two items numbered `10.`: the new "A relabel is not a signing" and the existing "Long-tail and constant columns". Renumber the second to 11 in a later doc pass.
- **Latent robustness of relabel detection (no effect on this release).** The rule does not restrict itself to ICE's 2011–13 relabel era. In principle it could match a future same-day, multi-model signing whose superseded member was listed only once. Nationally it matches nothing but genuine 2010–13 relabels today. The Georgia history it covers is closed, and a chain raises. No action needed. If a future release adds a Georgia pair, the `relabel_pairs` note will show it for review.
- **Dependency note (commit hygiene, not data).** `_shared.py` now imports the grid helpers from the untracked `src/etl/immigration/_grid.py`. Their bodies are identical to the removed copies. Commit `_grid.py` together with `_shared.py`.
- **ICE-sheet QA** (`ice_sheet_qa`) is unchanged: the sheet-only names are ICE's typo `CLAY COUNTY SHERIFF' DEPARTMENT` and Wrens PD, signed 2026-09-21 (after the as-of date). QA only.
