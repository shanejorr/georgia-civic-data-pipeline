# Data Review: deportation_detainers

**Date**: 2026-11-11
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

Gold is accurate, including the new October 2026 month. I checked all 32 October cells against an independent reader (poppler `pdftotext -layout`, which reads this era-3 file line by line) and against the rendered PDF pages. Grand Total 2,027, 85 country rows summing to 2,027, 121 offense rows summing to 2,086 (+59, 2.9%): 0 mismatches. The seven new vocabulary entries are semantically right. The four new offense codes carry the GDC code numbers the transform cites (1316, 1712, 1713, 1807), confirmed in GDC's October 2026 all-inmates Inmate Statistical Profile. The five earlier months are unchanged: `year=2025/states.parquet` is byte-identical to production R2 gold, and the 2026-08 rows match production cell for cell. Every month's cells re-aggregate exactly from the transform's extraction with independent code. v1 parity: N/A (no v1 baseline for the immigration domain). No Required Fixes and no judgment calls.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `citizenship_country` | 94 (72 → `other`, 21 → a named country, `Null` → `unknown`) | 94 | 0 | PASS |
| `offense_group` | 134 | 134 | 0 | PASS |

**2a Completeness.** The structure doc's "Country of citizenship (94 distinct, including `Null`)" list and its "Offense (134 distinct)" list equal the manifest's `bronze_values_seen` sets exactly (set comparison run; 0 documented values unseen, 0 seen values undocumented). `label_keys`: `country_keys_seen 94`, `offense_keys_seen 134`, `keys_with_more_than_one_spelling 54`, as the structure doc states.

**Refresh delta.** Compared with the production manifest (R2, 2026-09-26), the only map changes are additions: `PARAGUAY`, `KAZAKHSTAN`, `SAINT VINCENT AND GRENADINES` → `other`; `SIMPLE BATTERY` → `violent`; `FORG 2ND AFT 6/30/12`, `FORG 3RD AFT 6/30/12`, `THEFT OF SERVICES` → `property`. Nothing was removed or changed. The only new spelling is `'J A M A I C A': 'JAMAICA'` (country `label_spellings`).

**2c Contract cross-check.** `citizenship_country` produced 23 of the 24 non-`all` enum values. `mauritania` is never printed by GDC (no `MAURITANIA` in any file's page text) and is zero-filled in every month. That is correct: the enum is the domain's shared vocabulary, and the zero is real. `offense_group` produced all 7 non-`all` values. Both contract enums are `all` plus the gold vocabulary.

**2d Unmapped.** 0 in both columns.

### citizenship_country: every map entry

- **To a named country (21), all correct**: BRAZIL → brazil, CHINA → china, COLOMBIA → colombia, CUBA → cuba, DOMINICAN REPUBLIC → dominican_republic, ECUADOR → ecuador, EL SALVADOR → el_salvador, GUATEMALA → guatemala, HAITI → haiti, HONDURAS → honduras, INDIA → india, JAMAICA → jamaica, KOREA, REPUBLIC OF → south_korea (the shared map's own entry), MEXICO → mexico, NICARAGUA → nicaragua, NIGERIA → nigeria, PERU → peru, RUSSIAN FEDERATION → russia (topic alias, the ISO long form), SENEGAL → senegal, VENEZUELA → venezuela, VIETNAM → vietnam.
- **`Null` → unknown**: correct. This is GDC's row for no recorded citizenship (alias `Null` → `UNKNOWN`, which is in `CITIZENSHIP_UNKNOWN_LABELS`).
- **To `other` (72), all correct**. None is one of the 22 shared countries, or a different form of one: ALBANIA · ANTIGUA AND BARBUDA · ARGENTINA · BAHAMAS · BARBADOS · BELARUS · BELIZE · BENIN · BHUTAN · BOSNIA AND HERZEGOVINA · CAMBODIA · CAMEROON · CANADA · CENTRAL AFRICAN REPUBLIC · CHAD · CHILE · CONGO · CONGO, DEMOCRATIC REPUBLIC OF THE · COSTA RICA · CZECH REPUBLIC · CÔTE D'IVOIRE · DOMINICA · EGYPT · EQUATORIAL GUINEA · ERITREA · ESTONIA · ETHIOPIA · GAMBIA · GERMANY · GHANA · GRENADA · GUYANA · INDONESIA · IRAQ · ISRAEL · ITALY · JAPAN · **KAZAKHSTAN (new)** · KENYA · LAO PEOPLE'S DEMOCRATIC REPUBLIC · LEBANON · LIBERIA · MALI · MICRONESIA, FEDERATED STATES OF · MOLDOVA, REPUBLIC OF · MYANMAR · NEPAL · NETHERLANDS · PAKISTAN · PANAMA · **PARAGUAY (new)** · PHILIPPINES · ROMANIA · RWANDA · SAINT LUCIA · **SAINT VINCENT AND GRENADINES (new)** · SIERRA LEONE · SOMALIA · SOUTH AFRICA · SPAIN · SUDAN · THAILAND · TOGO · TRINIDAD AND TOBAGO · TURKEY · UGANDA · UKRAINE · UNITED KINGDOM · URUGUAY · VIRGIN ISLANDS, BRITISH · ZAMBIA · ZIMBABWE. `DOMINICA` is a separate country from `DOMINICAN REPUBLIC`, and the transform keeps them apart. `CONGO` (Republic of the Congo) and the DRC are both outside the 22.
- **New labels, checked against the PDF**: page 2 of the October 2026 file prints `KAZAKHSTAN 1`, `PARAGUAY 1`, `SAINT VINCENT AND GRENADINES 1`. Each maps to `other`, so `other` = 153. That figure matches the residual: 2,027 minus the 21 named countries and `unknown` (1,874) = 153.

### offense_group: every map entry (134)

The scheme follows GDC's offense-code series (rule 1), with the non-obvious placements pinned by GDC's published category totals in the September review (Dec 2025 veterans profile, ±1 per category). I re-read every entry.

- **violent (37)**: ABUSE NEGLECT ELDER/DISAB (2812) · AGGRAV ASSAULT · AGGRAV ASSAULT PEACE OFCR · AGGRAV BATTERY · AGGRAV BATTERY PEACE OFCR · AGGRAV STALKING · ARMED ROBBERY · ATMPT ARMED ROBBERY · ATMPT KIDNAP · ATMPT MURDER · ATMPT ROBBERY · CRUELTY TO CHILDREN (2801, per GDC totals) · EXPLOIT DISABLED/ELDER (7022, per GDC totals) · FALSE IMPRISONMENT · FAMILY VIOLENCE BATTERY · HIJACKING MOTOR VEHICLE · HOM VEHICLE 2ND DEGREE · HOME INVASION 1ST DEGREE · HOMICIDE BY VESSEL · INJURY BY VEHICLE · INTERFERENCE WITH CUSTODY (1312, 13xx) · INVOLUNTARY MANSLAUGHTER · KIDNAPPING · MISC FAMILY VIOLENCE · MURDER · MURDER 2ND DEGREE · POSS FA BY C/F DUR CRIME · POSS OF FIREARM DUR CRIME (2910, per GDC totals) · ROBBERY · ROBBERY BY FORCE · ROBBERY BY INTIMIDATION · ROBBERY BY SUDDEN SNATCH · **SIMPLE BATTERY (new)** · TERRORIST THREATS & ACTS · TRAFFICK SEXUAL SERVITUDE (1331, per GDC totals; the contract now says so) · VEHICULAR HOMICIDE · VOLUNTARY MANSLAUGHTER. All correct.
  - **SIMPLE BATTERY → violent: correct.** GDC's October 2026 profile prints `Simple Battery (1316) 10 … 10`, a 13xx assault/battery code, so rule 1 puts it in violent. That matches FAMILY VIOLENCE BATTERY (1301) and AGGRAV BATTERY (1305). Simple battery (O.C.G.A. 16-5-23) is an offense against the person. See Notes on the misdemeanor code with the same name.
- **sex_offense (18)**: AGG ASLT W INTNT TO RAPE · AGGRAV CHILD MOLESTATION · AGGRAV SEXUAL BATTERY · AGGRAV SODOMY · ATMPT RAPE · CHILD MOLESTATION · COMPUTER PORNOGRAPHY (1760, per GDC totals) · ENTICING CHILD-INDEC PURP · INCEST · INCEST ATMPT · MISC OBSCENITY · MISC SEXUAL OFFENSE · RAPE · SEX EXPLOITATION CHILD · SEX OFFENDER FAIL REGISTR · SEXUAL BATTERY · SODOMY · STATUTORY RAPE. All correct.
- **property (26)**: ARSON 1ST DEGREE · ARSON 2ND DEGREE · ATMPT BURGLARY · BURG 1ST AFT 6/30/12 · BURG 2ND AFT 6/30/12 · BURG BEF 7/1/12 · BURGLARY SMASH AND GRAB · CRMNL DAMAGE 1ST DEGREE · CRMNL DAMAGE 2ND DEGREE · CRMNL TRESPASSING · ENTERING VEHICLE · FORG 1ST AFT 6/30/12 · FORG 1ST BEF 7/1/12 · **FORG 2ND AFT 6/30/12 (new)** · **FORG 3RD AFT 6/30/12 (new)** · FRAUDULENT CREDIT CARD · IDENTITY FRAUD · POSS TOOLS COMMIT CRIME · RACKETEERING (3404, per GDC totals) · THEFT BRING PROP IN STATE · THEFT BY DECEPTION · THEFT BY REC STOLEN PROP · THEFT BY SHOPLIFTING · THEFT BY TAKING · THEFT CREDIT CARD · **THEFT OF SERVICES (new)**. All correct.
  - **FORG 2ND / 3RD AFT 6/30/12 → property: correct.** The profile prints `Forg 2nd Aft 6/30/12 (1712)` and `Forg 3rd Aft 6/30/12 (1713)`. These are 17xx forgery codes, siblings of `Forg 1st Aft 6/30/12 (1711)`, which is already in property.
  - **THEFT OF SERVICES → property: correct.** The profile prints `Theft Of Services (1807)`, an 18xx theft code like THEFT BY TAKING (1802).
- **drug_trafficking (19)**: CNSPIRE TRAFFIC CNTRL SUB · MANF METHAMPH UNSPEC AMT · TRAF AMPHTMINE 28-199 GM · TRAF AMPHTMINE 400+ GM · TRAF COCAINE 201-400 GM · TRAF COCAINE 401+ GM · TRAF COCAINE LESS 200 GM · TRAF FENTANYL 14-27 GRAM · TRAF FENTANYL 4-14 GRAM · TRAF MARIJNA 10-2000 LB · TRAF MDA/EXTSY 200-399GM · TRAF MDA/EXTSY 28-199GM · TRAF METHAMPH 200-399 GM · TRAF METHAMPH 28-199 GM · TRAF METHAMPH 400+ GM · TRAF METHAMPH UNSPEC AMT · TRAF NARCOTIC 15-28 GM · TRAF NARCOTIC 29+ GM · TRAF NARCOTIC LESS 14 GM. All correct (O.C.G.A. 16-13-31, including 16-13-31(f) meth manufacture).
- **drug_other (16)**: ATT/CONSPRCY COMMT C/S/OF · MANUFACT METH NEAR CHILD (2803; see Notes) · POSS METHAMPHETAMINE · POSS OF COCAINE · POSS OF MARIJUANA · POSS SCHEDULE I DRUG · POSS SCHEDULE II DRUG · POSS W INT DIS OTHER DRUG · POSS W INT DIST COCAINE · POSS W INT DIST MARIJUANA · POSS W INT DIST METH · S/D COCAINE · S/D OF MARIJUANA · SALE METHAMPHETAMINE · VIOL DNGROUS DRGS ACT · VIOL GA CNTRL SBST ACT. Correct.
- **traffic_dui (4)**: DRVNG HABTL VIOLATOR · HABIT TRAF VIOL/IMPAIRED · HIT-RUN W/INJURY/FATALITY (5007, per GDC totals) · VIOL MOTOR VEHICLE LAWS. Correct.
- **other (14)**: AGGRAV CRUELTY TO ANIMALS · CONCEAL DEATH OF ANOTHER · CONSPIRACY · CRML ATMPT FELONY · CRMNL INTERFERE GOVT PROP · FALSE STATEMENTS GOVT · FLEEING/ELUDING POLICE · GANG PARTICIPATION · MUTINY IN PENAL INST · OBSTR OF LAW ENF OFFICER · PEEPING TOM · POSS FIREARM 1ST OFFENDER · POSS FIREARM CONVCT FELON · VIOLATN OTHR STATES LAW. Correct.

The manifest's `codes_per_group` equals `codes_seen_per_group` (violent 37, sex_offense 18, property 26, drug_trafficking 19, drug_other 16, traffic_dui 4, other 14), so every listed code was seen in bronze.

**2e Asian/PI conflation (Risk 1)**: N/A. There is no `demographic` column (`SKIP: no demographic column`; `NO_NHPI_LABEL_IN_BRONZE`). Citizenship is not a race category.
**2f Demographic mutual exclusivity (Risk 6)**: N/A. There is no demographic column. The country rows are one partition (`country_breakdown_reconciles_to_total` passes), and the offense overlap is declared `non_additive`.

### Row-count reconciliation

| file (as of) | bronze rows (2 totals + country + offense) | gold rows | assessment |
|---|---|---|---|
| 2025-03-31 | 197 (2 + 81 + 114) | 32 | aggregation |
| 2025-04-30 | 194 (2 + 79 + 113) | 32 | aggregation |
| 2025-08-29 | 197 (2 + 80 + 115) | 32 | aggregation |
| 2025-12-31 | 206 (2 + 81 + 123) | 32 | aggregation |
| 2026-08-31 | 199 (2 + 80 + 117) | 32 | aggregation |
| 2026-10-31 | 208 (2 + 85 + 121) | 32 | aggregation |
| **total** | **1,201** | **192** | `total_gold` 192 = parquet rows 192 |

"Filtered" (1,009) is aggregation of printed rows into 1 + 24 + 7 cells per month (manifest `row_flow`), not row loss. There is no `read_loss` section, so zero events: each table's raw rows (its full value column) equal its parsed rows. October's ledger: country `value_column_rows 86` = 85 rows + Grand Total, `labelled_lines_read 87` (one boundary repeat); offense `value_column_rows 122`, `labelled_lines_read 124` (two repeats). Zero-filled cells: 2025 = 7 (`mauritania` × 4, `unknown` × 3 for Mar/Apr/Aug 2025, before GDC printed a `Null` row); 2026 = 2 (`mauritania` × 2). The parquet row count matches (192: 128 in 2025, 64 in 2026; 32 per month).

## Column Coverage

| bronze field | gold column | status |
|---|---|---|
| `Data as of` date | `year`, `month` | MAPPED |
| (implicit statewide) | `county_fips` (always NULL) | MAPPED |
| Country-of-citizenship label | `citizenship_country` | MAPPED |
| Offense label | `offense_group` | MAPPED |
| Grand Total / row value | `num_inmates_with_detainer` | MAPPED |
| Title, dual-citizenship footnote, page furniture | — | CORRECTLY EXCLUDED (prose) |
| Tableau version, PDF metadata title | — | CORRECTLY EXCLUDED (provenance; recorded as the manifest `era`) |

Every gold column traces to bronze; nothing is fabricated.

**Contract prose fidelity.** I checked it against the structure doc and found no material contradiction. The limitations list 6 held months (Mar, Apr, Aug, Dec 2025; Aug, Oct 2026) and 14 missing ones, ending with September 2026. That matches the doc ("The September 2026 report ... was never downloaded"). The overcount range "2.7-3.1% (51-59 inmates a month)" is unchanged by October's +59 / 2.9%. The "134 offense codes" are correct, and so is "'Null' row ... published from December 2025 on". The month text ("the others the month's last day") holds: October's report is as of 10/31/2026. The suppression text says "GDC publishes every cell", and the doc says "None ... including single-inmate rows". There is one wording nit, in Notes.

## Value-Level Spot Checks

All bronze quotes are from the PDFs: rendered pages read directly, and for October also `pdftotext -layout`, which reads the era-3 text layer line by line.

**4a Extreme rows (first)**

| trace | bronze | expected | gold | verdict |
|---|---|---|---|---|
| Global max: 2026-10 `all`/`all` | Oct 2026 p.1 `Grand Total 2,027`, p.3 `Grand Total 2,027`; `Data as of: 10/31/2026 5:03:25 AM` | 2,027, year 2026, month `10` | 2,027 | MATCH |
| 2025 max: 2025-12 `all`/`all` | Dec 2025 p.1 `Grand Total 1,942`; `Data as of: 12/31/2025 5:55:30 AM` | 1,942 | 1,942 | MATCH |
| Largest breakdown cell: 2026-10 `mexico` | Oct 2026 p.2 `MEXICO 1,090` | 1,090 | 1,090 | MATCH |
| Global min 0: `mauritania`, every month | no `MAURITANIA` in any file's page-1/2 text | real zero (zero-filled) | 0 × 6 | MATCH |
| Global min 0: `unknown`, 2025-03/04/08 | no `Null` row in those three files; present from Dec 2025 (`Null 1`) | 0, 0, 0 | 0, 0, 0 | MATCH |
| Smallest October offense group: `traffic_dui` | Oct p.3 `DRVNG HABTL VIOLATOR 1`, p.4 `HABIT TRAF VIOL/IMPAIRED 2`, `HIT-RUN W/INJURY/FATALITY 10`, p.5 `VIOL MOTOR VEHICLE LAWS 1` | 14 | 14 | MATCH |

**October 2026, the new month: all 32 cells.** An independent parse of the `pdftotext -layout` output gives `Grand Total 2027; 85 rows; sum 2027` (country) and `Grand Total 2027; 121 rows; sum 2086` (offense). Boundary repeats: country `ISRAEL`, `JAMAICA`; offense `FORG 2ND AFT 6/30/12`, `S/D OF MARIJUANA`, `SALE METHAMPHETAMINE`, each with the same value. Compared with the transform's `extract_report()`, the result is `diffs vs pdftotext: {}` for both tables. Aggregated with the transform's maps and compared with gold, the result is `gold cells checked: 32 mismatches: 0`. Group values: violent 779, sex_offense 807, drug_trafficking 311, property 86, drug_other 56, other 33, traffic_dui 14. Hand check of `property` from the rendered pages 3-5: 2+3+1+18+7+5+2+1+2+2+1+1+**1 (FORG 2ND)**+**1 (FORG 3RD)**+1+1+2+19+1+10+3+1+**1 (THEFT OF SERVICES)** = 86 = gold. The new country and offense rows each print `1` (rendered p.2 `KAZAKHSTAN 1`, `PARAGUAY 1`, `SAINT VINCENT AND GRENADINES 1`; p.4 `FORG 2ND AFT 6/30/12 1`, `FORG 3RD AFT 6/30/12 1`; p.5 `SIMPLE BATTERY 1`, `THEFT OF SERVICES 1`). The text-layer row `J A M A I C A 54` at the foot of page 1 is the page-2 `JAMAICA 54` (rendered p.2 `JAMAICA 54`), dropped as a same-value boundary repeat, so `jamaica` = 54 once. Offense excess: 2,086 − 2,027 = 59 (2.91%).

**4b Ordinary traces, one per era**

| era | bronze (rendered page) | gold | verdict |
|---|---|---|---|
| Era 1, 2025-03-31 (Tableau 2024.2, untagged) | p.1 `GUATEMALA 187`, `EL SALVADOR 103`, `HONDURAS 115`, `COLOMBIA 22`, `CUBA 23`, `DOMINICAN REPUBLIC 25`, `HAITI 12`, `INDIA 4`, `Grand Total 1,770` | 187, 103, 115, 22, 23, 25, 12, 4, 1,770 | MATCH |
| Era 2, 2025-12-31 (Tableau 2025.1, tagged) | p.1 `Null 1`; p.2 `MEXICO 1,083`, `RUSSIAN FEDERATION 2`, `KOREA, REPUBLIC OF 7`; p.1 `HONDURAS 138`, `GUATEMALA 213`; `other` hand-summed over the 59 non-shared labels on pp.1-2 = 79 + 68 = 147 | unknown 1, mexico 1,083, russia 2, south_korea 7, honduras 138, guatemala 213, other 147 | MATCH |
| Era 3, 2026-10-31 (Tableau 2025.3 b.26.1022) | all 32 cells above | — | MATCH |

**All months, aggregation.** Re-aggregating every month from the transform's (read-only) extraction with independent code (my own alias/shared-vocabulary lookup and group sums) gives `total mismatches: 0` over 6 × 32 cells. No expected cell is missing from gold.

**Earlier months unchanged.** Production R2 gold `year=2025/states.parquet` sha256 `7e31f0e9…44a9e4` equals the worktree file. Comparing all 160 production rows with refreshed gold: `in old not new: 0`, `changed: 0`, the only new month is 2026-10, and the schema is identical.

**4c Sentinel year attribution (Risk 3)**: N/A. `year`/`month` come only from the in-PDF `Data as of` date (`AS_OF_RE`), asserted equal to the filename date. Year-like literals in transform.py are comments, URLs and offense labels (`6/30/12`). October: `Data as of: 10/31/2026` → year 2026, month `10`. Verified.

**4d Aggregate-row reconciliation (Risk 4)**: The Grand Total comes from bronze. It is printed on both tables and asserted equal; derived cells are sums of counts, with no `.mean()`. Country parts sum exactly to the total in every month (1,770 / 1,779 / 1,881 / 1,942 / 2,012 / 2,027). Offense parts sum 1,821 / 1,835 / 1,940 / 1,999 / 2,067 / 2,086, which is +2.73% to +3.15%: above the total as documented, and under the 10% ceiling. No impossibly low parent (each part ≤ total). PASS.

**4e Dedup tie-break (Risk 5)**: N/A. There is one file per month (guard `Two bronze files report the same month`), and the page-boundary dedup only drops a key seen on the previous page with the same value. Independently confirmed for October's three repeats. PASS.

**4f Suppression semantics**: N/A. GDC prints single-inmate rows (October: 32 of 85 country rows = 37.6%, 37 of 121 offense rows = 30.6%, as the structure doc says). There are no markers, `counts_complete` = 0, and `suppressed_to_null: false`.

## Validation Cross-Read

`_validation.json`: `passed: true`, 20 pass / 0 fail / 0 warning. `contract_parquet_schema` ("All 2 parquet file(s) match the contract"), `contract_quality_sql` ("All 12 contract quality checks pass"), `grain_uniqueness`, `foreign_keys` ("county_fips -> counties: no populated keys"), `geography_nulling` and `disclosure_control` all pass. Freshness: transform mtime 15:46:09Z < manifest 15:46:18.79Z < validation 15:46:18.86Z (FRESH); `read_loss` 0 events. Bronze freshness gate: `PASS: all 6 bronze file checksums match; no unanalyzed files`. Contract `schema_hash` `caa895da38025404f4ace0727606353740d64af1a307667c1a2acde9c38d0409` is unchanged from HEAD, and `version: 1.0.0` is unchanged. That is correct for a new month plus prose (no new column or enum value).

**5b §4b masking audit**: There are no `_null_*` helpers (grep finds only `check_null_rate_spikes`) and no `masked_values` section, consistent with "§4b: no masks". PASS.

**5c §15b coverage**: The authored checks cover the real invariants. The country partition is exact; offense parts are ≥ total and ≤ 1.1 × total; the breakdowns are never crossed; the 32-row grid has exactly one total per month; rows are state-only; there are no NULL counts. Part ≤ total follows from these plus non-negativity. No missing invariant. PASS.

**5d v1 parity**:
```
baseline entry present: False
DIFFERS from v1
  v1:  None
  now: 6c07359ff658e3f58cc49bcb8286e98fa93c5b3254996d4907894b4aaa4af7a7
```
**N/A — no v1 baseline** (the baseline predates the immigration domain).

## Cross-Era Consistency

- **Eras**: three Tableau text-layer flavors (era 1 untagged Mar/Apr/Aug 2025; era 2 tagged Dec 2025/Aug 2026; era 3 Oct 2026, with true glyph widths). All go through one `use_text_flow=True` path with header and value-column guards. Era 3 was independently confirmed with a different reader (poppler), and eras 1-2 against rendered pages.
- **Overlap years**: none. The months are 2025-03, 04, 08, 12 and 2026-08, 10.
- **Level continuity**: state totals 1,770 → 1,779 → 1,881 → 1,942 → 2,012 → 2,027, smooth with no spike. The August → October 2026 cell moves are small: mexico 1,094 → 1,090, guatemala 233 → 227, honduras 150 → 156, other 146 → 153 (+3 from the three new countries), property 83 → 86 (+3 from the new codes), violent 771 → 779, sex_offense 811 → 807.
- **Cross-year NULL sweep**: no FLAG or INVESTIGATE lines. `county_fips` is excluded as an id column (NULL by design).

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_verify_table` requires the extracted values to equal each table's full value column. October: 86 = 1 + 85 and 122 = 1 + 121. |
| Era routing | PASS | One extraction path with a header guard per page. The era-3 file passes, and independent poppler output agrees on all 206 labelled rows. |
| Filter logic logged + justified | PASS | Only title-band rows and same-value boundary repeats are skipped, and both are counted on the manifest. |
| Normalization map completeness | PASS | 94/94 country and 134/134 offense keys. An unseen key raises. `_label_index` refuses two labels on one key, and `KNOWN_SPELLING_VARIANTS` (now with `J A M A I C A`) is asserted. |
| `strict=False` casts | PASS | None on data. The only `strict=False` is a `zip` in an error message. |
| Dedup keys + tie-break | PASS | `assert_no_natural_key_collisions`, then a no-op `deduplicate_by_levels`. |
| Year extraction | PASS | From the in-PDF as-of date, asserted equal to the filename date. |
| §4b masks (5b) | PASS | None needed, none present. |
| Offense-group scheme, new codes | PASS | The four new codes follow GDC's code series; code numbers confirmed in GDC's October 2026 profile. |

## Notes

- `schema_hash` `caa895da…0409` (unchanged). Gold sha256 is now `6c07359f…f7a7`, against `approved_gold_sha256` `e92b6756…6dbf` in `topic-status.yaml`. The difference is expected, from the added month, and drift detection will report it until the topic is re-baselined at approval. The search-index lock still matches the served contracts (`tests/test_search_aliases.py` locked-index test passes), so no index rebuild is needed for this refresh.
- **SIMPLE BATTERY code, a caveat, not a finding.** GDC's October 2026 profile also lists a misdemeanor-series `Simple Battery (25) 1`, alongside the felony-series `Simple Battery (1316) 10`. The detainer report prints only the 25-character label, so which code its one row carries cannot be read from the PDF. Either way it is a battery offense against the person, so `violent` is right. The impact is 1 inmate-offense pair.
- **The four new codes are placed by GDC's code series, not by a category-total check.** The September veterans-profile check (±1 per category) predates them. GDC's statewide counts are 10 (1316), 23 (1712), 62 (1713) and 3 (1807) inmates, too few to test against the all-inmates category totals. Each is 1 inmate-offense pair in October.
- **Carried from the September review, not re-raised.** Judgment Call 1 (sex trafficking in `violent`) was resolved: the contract's `offense_group` description now names it (commit 7ffcee1a). Judgment Call 2 (`MANUFACT METH NEAR CHILD`, 2803 → `drug_other`) was left as coded at approval. New evidence: GDC's October 2026 all-inmates profile lists `Manufact Meth Near Child (2803) … 2` statewide, so GDC's category totals still cannot pin it. The impact is 2 pairs a month.
- **Minor wording, harmless.** The `citizenship_country` description says "'other' for every other country (GDC lists 94 across the six reports)". The 94 includes the `Null` row: the structure doc's Summary says "93 distinct countries across the six months, plus a `Null` row", although its vocabulary heading says "94 distinct, including `Null`". The September review noted the same about "91". This is an optional edit ("93, plus a 'Null' row"). The country and offense counts in the prose (94, 134) are hand-maintained, so a future refresh has to update them. Deriving them from the run, as `_limitation_facts` does for months, would stop them drifting.
- External evidence was fetched into the review scratchpad only, not bronze, and nothing in the repo reads it. It is GDC, *Inmate Statistical Profile, All Active Inmates*, produced 01-NOV-26, from `https://gdc.georgia.gov/document/monthly-statistical-reports/profileallinmates202610/download`. Production gold was read from R2 (read-only `rclone copy` into the scratchpad) for the unchanged-months comparison.
