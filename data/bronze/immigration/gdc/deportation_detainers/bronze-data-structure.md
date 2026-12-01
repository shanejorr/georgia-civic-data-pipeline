# deportation_detainers — Bronze Data Structure

## Overview

- Topic: `deportation_detainers`
- Source: `gdc` — the Georgia Department of Corrections' **"O.C.G.A. 42-1-11.4
  Monthly Report – Detainers for Deportation"**, the count of *current GDC inmates
  who have an active immigration (deportation) detainer*, by country of citizenship
  and by offense, as of a date near month-end. It is a Tableau dashboard exported to
  a five-page PDF and published at one URL that GDC overwrites every month.
- Files: **6 PDFs** (2.2 MB), one per monthly release recovered:
  2025-03-31, 2025-04-30, 2025-08-29, 2025-12-31 (four Wayback Machine captures),
  2026-08-31 (the live file on 2026-09-23) and 2026-10-31 (the live file on
  2026-11-11). The series is now **2025-03-31, 2025-04-30, 2025-08-29, 2025-12-31,
  2026-08-31, 2026-10-31**. Months between the first five releases were never captured by
  the Internet Archive and are gone — GDC keeps no archive. The September 2026
  report (data as of 2026-09-30) was never downloaded: GDC overwrote it with
  October's before anyone fetched it, and the Wayback Machine has no capture of it.
- Unreadable files: none. All six have a text layer; none needs OCR. The text
  layer is *awkward* (see ETL consideration 1) but complete; the October 2026
  export's is the cleanest yet (era 3 below).
- Year representation: **inside the PDF** — `Data as of: M/D/YYYY h:mm:ss AM` on
  page 1 (and on every page's repeated title block). The bronze filename carries that
  date (`gdc_deportation_detainers_2026-08-31.pdf`); it was *derived* by the
  downloader from the PDF, not from the URL (which is undated) nor from the PDF
  metadata title (blank on two of the six).
- Filename-to-data year offset: none — the filename *is* the as-of date. Note that
  the as-of date is the last calendar day of the month except 2025-08-29 (a Friday;
  the 31st was a Sunday). The gold `month` should come from the as-of date's month,
  not from the day.
- Detail levels: **state only** (Georgia's whole prison system). No facility or
  county breakdown exists anywhere in the report.
- Percentage scale: no percentages; every value is a count of inmates.
- Checksums generated: 2026-11-11 (first five files first analyzed 2026-09-23)

## Source Provenance

See [`_provenance.md`](_provenance.md) in this directory. In brief:

- **Source URL**: `https://gdc.georgia.gov/document/document/hb-1105-monthly-report/download`
  (the live, overwritten-monthly file; served with
  `Content-Disposition: DetainersForDeportationAug2026.pdf` on 2026-09-23, and
  as `DetainersForDeportation-Oct2026.pdf` on 2026-11-11 — GDC's served name
  gained a hyphen), listed
  on `https://gdc.georgia.gov/organization/about-gdc/research-and-reports`. The four
  earlier months are the Wayback Machine's distinct captures of that URL
  (timestamps `20250418224515`, `20250526040856`, `20250927111759`,
  `20260118015801`), fetched as original bytes through the `id_` raw URL.
- **Retrieved**: 2026-09-23 (the four Wayback captures and the August 2026 live
  file); 2026-11-11 (the October 2026 live file,
  `gdc_deportation_detainers_2026-10-31.pdf`). `_provenance.md` also records a
  second downloader run that day, which found the live file byte-identical to the
  one already on disk and kept the existing file.
- **Months not held**: the September 2026 report (data as of 2026-09-30) was never
  downloaded: GDC overwrote it with October's before anyone fetched it, and the
  Wayback Machine has no capture of it.
- **Method**: scripted fetch, `src/etl/immigration/gdc/download.py`. Re-running it
  monthly adds only the new month: it fetches the live file to a temp path, reads
  the as-of date from page 1, and keeps it only if that dated file is not already on
  disk; Wayback captures are recognised by their CDX digest (base32 SHA-1 of the
  bytes) and never re-downloaded once archived.
- **Release stamp**: the report's own "Data as of" date. Two captures with the
  same as-of date would be one release; the first is kept and the second logged in
  `_provenance.md` with its Wayback timestamp (none occurred in this collection).

## File Checksums

Generated: 2026-11-11 (the first five rows are unchanged from 2026-09-23)

| File | SHA-256 |
|------|---------|
| gdc_deportation_detainers_2025-03-31.pdf | 7db7c0cd9f27a7dc9aa5363c103e4d516e595f4c6c313a9d1b5048b21915963c |
| gdc_deportation_detainers_2025-04-30.pdf | 10331ee73035c793dbcb24418faa69a5f4139508167106117b07a5b39422d199 |
| gdc_deportation_detainers_2025-08-29.pdf | a4ca03069218fbd57fd1cc3c96ff7568b43b40c72a4e6c6b97de160efe10da46 |
| gdc_deportation_detainers_2025-12-31.pdf | 05da1d1241c8c1977b7b479a9c57cba18f5d81a8fe77f07c4d38ff84794f0a8e |
| gdc_deportation_detainers_2026-08-31.pdf | d2172813541f927de781c21d882afc74c55332a7698f40980ba9c2fbfbe2f0df |
| gdc_deportation_detainers_2026-10-31.pdf | b5dcf41c736ef39fd787b8c99bcc19476d1de1fff46691e37e7ca57fc1d3f6d6 |

## Summary

One number and two breakdowns of it, every month: the **stock of GDC inmates with an
active deportation detainer** on the as-of date (1,770 in March 2025 → 2,012 in
August 2026 → 2,027 in October 2026), broken down by **country of citizenship**
(79–85 rows per month, 93 distinct countries across the six months, plus a `Null`
row from December 2025 on) and by **offense** (113–123 rows per month, 134 distinct
GDC offense codes). It is a
*stock*, not a flow: the same inmate appears month after month until released or
transferred. Mexico is 53.8–57.9% of the stock every month (falling steadily, from
57.9% in March 2025 to 53.8% in October 2026); child molestation, murder, rape and aggravated assault are the four largest offense
rows in every month.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | an inmate held in GDC custody with an active deportation detainer on the as-of date (a stock) | the Grand Total; the same count by country of citizenship; the same count by offense | `num_inmates_with_detainer` | — (single topic) |

The country-of-citizenship rows and the offense rows are the **same headcount cut two
ways** (`data-cleaning-standards` §2a, subset hierarchy of one event): every country
row is a subset of the Grand Total, and the country rows sum to it exactly in all six
months. The offense rows are also subsets of the same stock, with one wrinkle recorded
in ETL consideration 3: they sum to *more* than the Grand Total (by 51–59 inmates,
2.7–3.1%; October 2026: 59, 2.9%), because an inmate serving time for two qualifying offenses is counted in
both offense rows while the Grand Total counts them once. That makes `offense` a
breakdown whose parts overlap, not a second measure family — the event (an inmate in
custody with a detainer) is unchanged. No split is warranted. The proposed gold shape
is one fact table at `year` × `month` × `citizenship_country` × `offense` where each
row pins one breakdown and the other is `all` (the report never crosses the two).

## Excel Sheet Structure

Not applicable — PDF only.

## Eras

The table layout is identical in all six months; what changes is the Tableau
version (and build) that exported the PDF, and with it the PDF's *text layer*.
Three flavors:

### Era 1 — untagged export, Tableau 2024.2 / 2025.1 (2025-03-31, 2025-04-30, 2025-08-29)

| Property | Value |
|---|---|
| `pdfinfo` Creator | `Tableau 20242.25.224.1609` (Mar, Apr) / `Tableau 20251.25.805.1421` (Aug) |
| Tagged / Form | no / none |
| Metadata Title | `Detainers for Deportation - March 2025` (Mar); **blank** (Apr, Aug) |
| Pages | 5 (letter, 612×792 pt) |
| Text layer | one glyph per character with correct positions; `pdfplumber.extract_words(x_tolerance=1.5)` recovers labels cleanly |

### Era 2 — tagged export with AcroForm, Tableau 2025.1 / 2025.3 (2025-12-31, 2026-08-31)

| Property | Value |
|---|---|
| `pdfinfo` Creator | `Tableau 20251.25.1121.1650` (Dec 2025) / `Tableau 20253.26.403.1112` (Aug 2026) |
| Tagged / Form | yes / AcroForm |
| Metadata Title | `O.C.G.A. 42-1-11.4 Monthly Report - Detainers for Deportation - <Month YYYY>` |
| Pages | 5 (letter) |
| Text layer | glyph bounding boxes overlap (each 9.7 pt wide on a ~5.5 pt advance) and spaces are explicit space characters; geometric word-splitting breaks words (`GrandT otal`, `ANTIGUAA NDB ARBUDA`), `use_text_flow=True` restores them (see ETL consideration 1) |

### Era 3 — tagged export with true glyph widths, Tableau 2025.3 build 26.1022 (2026-10-31)

Added 2026-11-11 with the October 2026 release.

| Property | Value |
|---|---|
| `pdfinfo` Creator | `Tableau 20253.26.1022.1113` (same 2025.3 release as August 2026, later build); Producer `Qt 6.5.11` as in era 2 |
| Tagged / Form | yes / AcroForm |
| Metadata Title | `O.C.G.A. 42-1-11.4 Monthly Report - Detainers for Deportation - October 2026` |
| Pages | 5 (letter); PDF created 2026-11-06 12:01 EST |
| Fonts | embedded as `ArialMT` / `Arial-BoldMT` (era 2: `Arial-0-400` / `Arial-0-700`), with about 23 KB of font data against about 353 KB in the August 2026 file. That is why the file is 149 KB against 380–480 KB for the earlier five; the other streams are about the same size (29 KB vs 26 KB compressed), and neither file has images |
| Text layer | glyph boxes carry the font's real widths (bold title `C` 7.0 pt, `o` 6.0 pt; era 2: a fixed 9.75 pt), so geometric word-splitting (`use_text_flow=False`) reads **every** label in its canonical spelling; the transform's `use_text_flow=True` reads them all cleanly too except one boundary row (`J A M A I C A`, see ETL consideration 1). `pdftotext -layout` reads this file line by line (label and value on one line), which it does not for the earlier five |

The **page layout**, common to all three eras (verified on every file):

```
Page 1   title block (3 lines) · "Country of Citizenship" · Grand Total · rows A…J
Page 2   title block · "Country of Citizenship" · rows J…Z  (continuation)
Page 3   title block · "Offense" · Grand Total · rows A…F
Page 4   title block · "Offense" · rows F…S
Page 5   title block · "Offense" · rows S…V
```

Each page is a window onto one tall Tableau canvas. Rows are 15 pt apart; labels
sit at x≈40 pt, values right-aligned ending at x≈440 pt (country table) or ≈415 pt
(offense table). The title block —

```
Current Offenders with Active Deportation Detainer
Data as of: 8/31/2026 5:03:14 AM
*No Current Offenders with an Active Deportation Detainer have US Dual Citizenship
```

— is repeated at the top of **every** page and is drawn *over* the first three to
four data rows of the continuation window. Those covered rows are always rows that
were already labeled at the foot of the previous page (the windows overlap by
several rows — in August 2026 page 1's labels run through `JAPAN`, page 2's labels
start at `JAPAN`; in October 2026 the shared row is `JAMAICA`), so nothing is lost,
but a naive page-by-page reader will see values with
no label under the header and a garbled label where the column header
(`Country of Citizenship` / `Offense`) is drawn over the row at y≈89 pt
(`CJAoMunAtIrCyA of Citizenship 52` = `JAMAICA 52` interleaved with `Country`;
October 2026, under `use_text_flow`: `Country ISRAEL of Citizenship 2`).
October 2026 sits about 0.8 pt lower on the page than August 2026 (column header at
91.3 pt, first data row at 104.1 pt on page 1), still clear of the `top < 95` band.
The value column is also emitted for rows *outside* the visible window (tops
< 0 and > 792 pt), while labels are emitted only inside it.

#### Table 1 — Country of Citizenship (pages 1–2)

| Column (positional) | Description |
|---|---|
| label (x≈40) | GDC's country-of-citizenship string, upper case, ISO-style long forms (`KOREA, REPUBLIC OF`, `CONGO, DEMOCRATIC REPUBLIC OF THE`, `VIRGIN ISLANDS, BRITISH`, `CÔTE D'IVOIRE`); `Null` for inmates with no recorded citizenship (December 2025: 1; August 2026: 4; October 2026: 5; absent before) |
| value (x>380) | inmates with an active detainer, integer with thousands separator on the total (`2,012`, `2,027`) |
| `Grand Total` row | the topic's key figure; first data row on page 1 |

#### Table 2 — Offense (pages 3–5)

| Column (positional) | Description |
|---|---|
| label (x≈40) | GDC's 25-character offense code text (the same abbreviations GDC uses in its inmate-statistics reports: `AGGRAV CHILD MOLESTATION`, `TRAF METHAMPH 200-399 GM`, `BURG 1ST AFT 6/30/12`, `POSS W INT DIST MARIJUANA`) |
| value | inmates with an active detainer serving for that offense |
| `Grand Total` row | repeats the same total as Table 1 |

#### Sample data (extracted, August 2026 — the `Check` file — and October 2026)

Country of Citizenship, top rows (August 2026: 80 rows, Grand Total **2,012**, rows
sum to 2,012; October 2026: 85 rows, Grand Total **2,027**, rows sum to 2,027):

| label | Aug 2026 | Oct 2026 |
|---|---|---|
| MEXICO | 1,094 | 1,090 |
| GUATEMALA | 233 | 227 |
| HONDURAS | 150 | 156 |
| EL SALVADOR | 121 | 119 |
| JAMAICA | 52 | 54 |
| DOMINICAN REPUBLIC | 33 | 33 |
| CUBA | 28 | 28 |
| COLOMBIA | 27 | 29 |
| VENEZUELA | 22 | 24 |
| VIETNAM | 19 | 18 |
| NICARAGUA | 17 | 20 |
| Null | 4 | 5 |

Offense, top rows (August 2026: 117 rows, Grand Total 2,012, rows sum to **2,067**;
October 2026: 121 rows, Grand Total 2,027, rows sum to **2,086**):

| label | Aug 2026 | Oct 2026 |
|---|---|---|
| CHILD MOLESTATION | 251 | 245 |
| RAPE | 225 | 229 |
| MURDER | 209 | 208 |
| AGGRAV ASSAULT | 173 | 176 |
| AGGRAV CHILD MOLESTATION | 136 | 138 |
| TRAF METHAMPH 200-399 GM | 82 | 83 |
| ARMED ROBBERY | 76 | 78 |
| TRAF METHAMPH 400+ GM | 71 | 74 |
| STATUTORY RAPE | 67 | 67 |
| VOLUNTARY MANSLAUGHTER | 57 | 59 |

#### Statistics — every month, both tables, extracted and reconciled

| File (as of) | Tableau | Grand Total | Country rows | Country sum | Offense rows | Offense sum | Offense excess |
|---|---|---|---|---|---|---|---|
| 2025-03-31 (7:31:36 AM) | 2024.2 | **1,770** | 81 | 1,770 | 114 | 1,821 | +51 (2.9%) |
| 2025-04-30 (7:31:36 AM) | 2024.2 | **1,779** | 79 | 1,779 | 113 | 1,835 | +56 (3.1%) |
| 2025-08-29 (7:32:10 AM) | 2025.1 | **1,881** | 80 | 1,881 | 115 | 1,940 | +59 (3.1%) |
| 2025-12-31 (5:55:30 AM) | 2025.1 | **1,942** | 81 | 1,942 | 123 | 1,999 | +57 (2.9%) |
| 2026-08-31 (5:03:14 AM) | 2025.3 | **2,012** | 80 | 2,012 | 117 | 2,067 | +55 (2.7%) |
| 2026-10-31 (5:03:25 AM) | 2025.3 | **2,027** | 85 | 2,027 | 121 | 2,086 | +59 (2.9%) |

**Check: the 2026-08-31 report lists 2,012 inmates** — confirmed (Grand Total on
pages 1 and 3; the 80 country rows sum to exactly 2,012). By offense the same report
has 117 rows summing to 2,067 (see ETL consideration 3).

**The 2026-10-31 report lists 2,027 inmates** — confirmed 2026-11-11 (Grand Total on
pages 1 and 3; the 85 country rows sum to exactly 2,027; the 121 offense rows sum to
2,086, +59). Both value-column guards reconcile: the country table's full value
column has 86 entries (Grand Total + 85 rows) and the offense table's 122 (Grand
Total + 121 rows), each equal, in order, to the extracted values.

Per-month value distribution (country table, excluding the total): the largest row
is Mexico at 53.8–57.9% of the stock (the low is October 2026); the median country row is
2 inmates; 34–43% of country rows are a single inmate (October 2026: 37.6%). Offense
table: the median row is 2–3; 28–35% of offense rows are a single inmate (October
2026: median 3, 30.6% single-inmate rows).

#### Null counts

Not applicable as a table. Missing citizenship is a *row* (`Null`), present in
December 2025 (1), August 2026 (4) and October 2026 (5) and absent earlier. No
offense row is null.
The footnote `*No Current Offenders with an Active Deportation Detainer have US Dual
Citizenship` is an assertion, not a value.

#### Categorical columns

Every distinct label seen across the six months, in the canonical spelling (the
most common rendering across captures; see ETL consideration 1 for why a
normalized key, not this string, must be the join key). Labels marked
*(new Oct 2026)* first appear in the October 2026 file (one inmate each); ETL
consideration 10 lists what the transform needs for them.

**Country of citizenship (94 distinct, including `Null`; 91 across the first five
months)**:

ALBANIA · ANTIGUA AND BARBUDA · ARGENTINA · BAHAMAS · BARBADOS · BELARUS · BELIZE ·
BENIN · BHUTAN · BOSNIA AND HERZEGOVINA · BRAZIL · CAMBODIA · CAMEROON · CANADA ·
CENTRAL AFRICAN REPUBLIC · CHAD · CHILE · CHINA · COLOMBIA · CONGO · CONGO,
DEMOCRATIC REPUBLIC OF THE · COSTA RICA · CUBA · CZECH REPUBLIC · CÔTE D'IVOIRE ·
DOMINICA · DOMINICAN REPUBLIC · ECUADOR · EGYPT · EL SALVADOR · EQUATORIAL GUINEA ·
ERITREA · ESTONIA · ETHIOPIA · GAMBIA · GERMANY · GHANA · GRENADA · GUATEMALA ·
GUYANA · HAITI · HONDURAS · INDIA · INDONESIA · IRAQ · ISRAEL · ITALY · JAMAICA ·
JAPAN · KAZAKHSTAN *(new Oct 2026)* · KENYA · KOREA, REPUBLIC OF · LAO PEOPLE'S
DEMOCRATIC REPUBLIC · LEBANON ·
LIBERIA · MALI · MEXICO · MICRONESIA, FEDERATED STATES OF · MOLDOVA, REPUBLIC OF ·
MYANMAR · NEPAL · NETHERLANDS · NICARAGUA · NIGERIA · Null · PAKISTAN · PANAMA ·
PARAGUAY *(new Oct 2026)* · PERU · PHILIPPINES · ROMANIA · RUSSIAN FEDERATION ·
RWANDA · SAINT LUCIA · SAINT VINCENT AND GRENADINES *(new Oct 2026)* · SENEGAL ·
SIERRA LEONE · SOMALIA · SOUTH AFRICA · SPAIN · SUDAN · THAILAND · TOGO · TRINIDAD
AND TOBAGO · TURKEY · UGANDA · UKRAINE · UNITED KINGDOM · URUGUAY · VENEZUELA ·
VIETNAM · VIRGIN ISLANDS, BRITISH · ZAMBIA · ZIMBABWE

**Offense (134 distinct; 130 across the first five months)**:

ABUSE NEGLECT ELDER/DISAB · AGG ASLT W INTNT TO RAPE · AGGRAV ASSAULT · AGGRAV
ASSAULT PEACE OFCR · AGGRAV BATTERY · AGGRAV BATTERY PEACE OFCR · AGGRAV CHILD
MOLESTATION · AGGRAV CRUELTY TO ANIMALS · AGGRAV SEXUAL BATTERY · AGGRAV SODOMY ·
AGGRAV STALKING · ARMED ROBBERY · ARSON 1ST DEGREE · ARSON 2ND DEGREE · ATMPT ARMED
ROBBERY · ATMPT BURGLARY · ATMPT KIDNAP · ATMPT MURDER · ATMPT RAPE · ATMPT ROBBERY ·
ATT/CONSPRCY COMMT C/S/OF · BURG 1ST AFT 6/30/12 · BURG 2ND AFT 6/30/12 · BURG BEF
7/1/12 · BURGLARY SMASH AND GRAB · CHILD MOLESTATION · CNSPIRE TRAFFIC CNTRL SUB ·
COMPUTER PORNOGRAPHY · CONCEAL DEATH OF ANOTHER · CONSPIRACY · CRML ATMPT FELONY ·
CRMNL DAMAGE 1ST DEGREE · CRMNL DAMAGE 2ND DEGREE · CRMNL INTERFERE GOVT PROP ·
CRMNL TRESPASSING (rendered `crmnltrespassing`, December 2025 only) · CRUELTY TO
CHILDREN · DRVNG HABTL VIOLATOR · ENTERING VEHICLE · ENTICING CHILD-INDEC PURP ·
EXPLOIT DISABLED/ELDER · FALSE IMPRISONMENT · FALSE STATEMENTS GOVT · FAMILY VIOLENCE
BATTERY · FLEEING/ELUDING POLICE · FORG 1ST AFT 6/30/12 · FORG 1ST BEF 7/1/12 ·
FORG 2ND AFT 6/30/12 *(new Oct 2026)* · FORG 3RD AFT 6/30/12 *(new Oct 2026)* ·
FRAUDULENT CREDIT CARD · GANG PARTICIPATION · HABIT TRAF VIOL/IMPAIRED · HIJACKING
MOTOR VEHICLE · HIT-RUN W/INJURY/FATALITY · HOM VEHICLE 2ND DEGREE · HOME INVASION
1ST DEGREE · HOMICIDE BY VESSEL · IDENTITY FRAUD · INCEST · INCEST ATMPT · INJURY BY
VEHICLE · INTERFERENCE WITH CUSTODY · INVOLUNTARY MANSLAUGHTER · KIDNAPPING · MANF
METHAMPH UNSPEC AMT · MANUFACT METH NEAR CHILD · MISC FAMILY VIOLENCE · MISC
OBSCENITY · MISC SEXUAL OFFENSE · MURDER · MURDER 2ND DEGREE · MUTINY IN PENAL INST ·
OBSTR OF LAW ENF OFFICER · PEEPING TOM · POSS FA BY C/F DUR CRIME · POSS FIREARM 1ST
OFFENDER · POSS FIREARM CONVCT FELON · POSS METHAMPHETAMINE · POSS OF COCAINE · POSS
OF FIREARM DUR CRIME · POSS OF MARIJUANA · POSS SCHEDULE I DRUG · POSS SCHEDULE II
DRUG · POSS TOOLS COMMIT CRIME · POSS W INT DIS OTHER DRUG · POSS W INT DIST COCAINE ·
POSS W INT DIST MARIJUANA · POSS W INT DIST METH · RACKETEERING · RAPE · ROBBERY ·
ROBBERY BY FORCE · ROBBERY BY INTIMIDATION · ROBBERY BY SUDDEN SNATCH · S/D COCAINE ·
S/D OF MARIJUANA · SALE METHAMPHETAMINE · SEX EXPLOITATION CHILD · SEX OFFENDER FAIL
REGISTR · SEXUAL BATTERY · SIMPLE BATTERY *(new Oct 2026)* · SODOMY · STATUTORY
RAPE · TERRORIST THREATS & ACTS · THEFT
BRING PROP IN STATE · THEFT BY DECEPTION · THEFT BY REC STOLEN PROP · THEFT BY
SHOPLIFTING · THEFT BY TAKING · THEFT CREDIT CARD · THEFT OF SERVICES *(new Oct
2026)* · TRAF AMPHTMINE 28-199 GM · TRAF
AMPHTMINE 400+ GM · TRAF COCAINE 201-400 GM · TRAF COCAINE 401+ GM · TRAF COCAINE LESS
200 GM · TRAF FENTANYL 14-27 GRAM · TRAF FENTANYL 4-14 GRAM · TRAF MARIJNA 10-2000 LB ·
TRAF MDA/EXTSY 200-399GM · TRAF MDA/EXTSY 28-199GM · TRAF METHAMPH 200-399 GM · TRAF
METHAMPH 28-199 GM · TRAF METHAMPH 400+ GM · TRAF METHAMPH UNSPEC AMT · TRAF NARCOTIC
15-28 GM · TRAF NARCOTIC 29+ GM · TRAF NARCOTIC LESS 14 GM · TRAFFICK SEXUAL
SERVITUDE · VEHICULAR HOMICIDE · VIOL DNGROUS DRGS ACT · VIOL GA CNTRL SBST ACT · VIOL
MOTOR VEHICLE LAWS · VIOLATN OTHR STATES LAW · VOLUNTARY MANSLAUGHTER

Tableau lists only non-empty rows, so a label seen earlier can drop out of a month.
Absent from October 2026 but present in an earlier month: 9 countries (BHUTAN ·
CONGO, DEMOCRATIC REPUBLIC OF THE · CÔTE D'IVOIRE · DOMINICA · ESTONIA · ITALY ·
SPAIN · TOGO · ZAMBIA) and 13 offenses (ABUSE NEGLECT ELDER/DISAB · CRMNL INTERFERE
GOVT PROP · CRMNL TRESPASSING · FALSE STATEMENTS GOVT · MISC FAMILY VIOLENCE · MISC
OBSCENITY · MISC SEXUAL OFFENSE · POSS SCHEDULE I DRUG · POSS SCHEDULE II DRUG ·
ROBBERY BY FORCE · THEFT BY DECEPTION · THEFT CREDIT CARD · TRAF MDA/EXTSY
200-399GM). ZIMBABWE, absent in August 2026, is back (1); it is not a new label.

#### Suppression markers

None. GDC publishes every cell, including single-inmate rows (34–43% of country
rows). This topic is a **published government aggregate**, so the domain's
person-level disclosure rule does not apply (`src/etl/immigration/CLAUDE.md`,
"Scope: the rule applies only when each source row is a person"); list it in
`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`.

## Extraction test (feasibility, one per era)

Run 2026-09-23 with `pdfplumber` 0.11.10 on every file; the method below reconciled
the country table to the Grand Total in all five months. The approach:

1. `pdfplumber.open(path)`; on **every** page take
   `page.extract_words(x_tolerance=1.5, y_tolerance=2, use_text_flow=True)`
   (`use_text_flow` is what era 2 needs; it is harmless in era 1), keep only words
   with `0 ≤ top` and `bottom ≤ page.height` (the value column is emitted for
   off-page rows too), and cluster words into rows by `top` (±3 pt).
2. A row's value is the last token matching `^[\d,]+$` with `x0 > 380`; its label
   is every other token joined with a space.
3. Rows with `top < 95` are the title block plus the column header (and, on
   continuation pages, the three or four data rows the title block covers — all of
   them already labeled on the previous page): use them only to read the current
   table name (`Country of Citizenship` / `Offense`) and skip the rest.
4. `Grand Total` (normalize first — era 2 can render it `GrandT otal`) is the
   total; every other labeled row with a value is a data row. De-duplicate rows on a
   **normalized label key** (`re.sub(r"[^A-Z0-9]", "", label.upper())`) because the
   row at a page boundary is labeled on both pages (`JAPAN` on pages 1 and 2,
   `FRAUDULENT CREDIT CARD` on pages 3 and 4) with different word splitting.
5. Read the as-of date from page 1 text with
   `Data\s*as\s*of:?\s*(\d{1,2})/(\d{1,2})/(\d{4})` (era 2 drops the spaces:
   `Dataasof:12/31/20255:55:30AM`).

Result: 80 labeled country rows summing to 2,012 = Grand Total (August 2026), and
likewise 1,770 / 1,779 / 1,881 / 1,942 for the four earlier months — zero residual in
every file. `pdftotext -layout` is **not** usable: it emits one letter per line for
these files (the first five; it does read the October 2026 file, but the
transform's method covers all six and needs no second reader). The per-month
extracted tables were saved during this analysis but are
not bronze; the transform re-extracts from the PDFs.

**Re-check for the October 2026 file (2026-11-11, `pdfplumber` 0.11.10).** The
transform's own `extract_report()` (read only; no transform run, no gold written)
was run on all six files with the transform's settings above. Every file passes
every guard: the as-of date on page 1 matches the filename, all five page headers
name the expected table, and each table's full value column equals the Grand Total
followed by the extracted rows' values, in order. October 2026: Grand Total 2,027;
85 country rows summing to 2,027 (zero residual; value column 86 = 1 + 85); 121
offense rows summing to 2,086 (+59, 2.9%; value column 122 = 1 + 121); one country
and two offense page-boundary repeats dropped, as in every earlier file (the shared
rows are `JAMAICA`, `FORG 2ND AFT 6/30/12` and `SALE METHAMPHETAMINE`). The five
earlier files give the same totals, row counts and sums as the table above.
Raising `x_tolerance` to 3 changes no key in any file. With `use_text_flow=False`
the transform's header guard fails on page 4 of **all six** files (the `Offense`
header interleaves with the row it covers: `OFOFFRENGS1ESTBEF71121`), so the
transform depends on `use_text_flow=True` in every era, not only era 2.

## Detail levels

State only. The report is a statewide count for the whole GDC system; no facility,
county or field-office field exists. Gold rows carry `county_fips = NULL` (the
domain's `state` detail level) and there is no county file.

## Year representation

- **Inside the PDF only**: `Data as of: M/D/YYYY h:mm:ss AM` (Eastern time,
  early morning of the as-of day). No column, no filename (the URL is undated); the
  PDF metadata title names the month in four of six files and is blank in two.
- The as-of date is a **calendar** month-end snapshot (or the last business day —
  2025-08-29). Gold: `year` = calendar year, `month` = `"01"`–`"12"` from the as-of
  date, one row-set per month; there is no `all`-month annual figure, because a
  stock cannot be summed across months. Follow the domain's `month` key; the annual
  sentinel is inapplicable and should be documented as such in the contract.
- Coverage on disk is **sparse**: 2025-03-31, 2025-04-30, 2025-08-29, 2025-12-31,
  2026-08-31, 2026-10-31. The September 2026 report (data as of 2026-09-30) was
  never downloaded: GDC overwrote it with October's before anyone fetched it, and
  the Wayback Machine has no capture of it. A line chart must break across the
  missing months, never interpolate.

## ETL Considerations

1. **The text layer changes with the Tableau version; match on normalized keys.**
   Era 1 files split words correctly with `x_tolerance=1.5`; era 2 files (Dec 2025 →)
   have overlapping glyph boxes with explicit space characters, so geometric
   splitting yields `GrandT otal`, `ANTIGUAA NDB ARBUDA`, `Dataasof:`. With
   `use_text_flow=True` era 2 reads cleanly but era 1 gains a few intra-word gaps
   (`M URDER`, `RW ANDA`, `J A P A N`). Across the five files the same 221
   normalized keys (91 countries incl. `Null`, 130 offenses) come out under every
   setting, but **52 keys have more than one spelling**. Join months on the
   normalized key and map keys to display labels through a curated vocabulary
   (`citizenship_country` should reuse the domain's 22-country shared vocabulary
   in `_shared.py` plus `other`/`unknown`; `Null` → `unknown`). Do not use the raw
   label string as a key. Two residual oddities to include in the map:
   `INTERFERENCE W ITH CUSTODY` and `MU TINY IN PENAL INST` (era 2 splits) and
   `crmnltrespassing` (lower case, December 2025 only).
   **October 2026 (era 3)**: with the transform's settings the six files give 228
   keys (94 countries incl. `Null`, 134 offenses; the 7 new ones are listed in
   consideration 10), and **54 keys now have more than one spelling**. The two
   added by October 2026 are `J A M A I C A` (a new gap spelling of `JAMAICA`; it is
   the page-1 foot row, the same spot that gives `J A P A N` in earlier files) and
   the clean `INTERFERENCE WITH CUSTODY` (the two era-2 files print `INTERFERENCE W
   ITH CUSTODY`). Every other October label prints exactly as its canonical label
   under the transform's settings, and every label does under geometric splitting.
   No new spelling of a known label needs anything beyond the normalized key;
   `J A M A I C A` is a candidate for `KNOWN_SPELLING_VARIANTS`.
2. **Page windows overlap and the title block covers rows.** Skip every row with
   `top < 95` on every page, and de-duplicate boundary rows by key; then check that
   country rows sum to the Grand Total — make that an authored quality check, since
   it held exactly in all six months and any residual means the layout changed.
3. **The offense rows over-sum the Grand Total by ~3%** (51–59 inmates per month,
   2.7–3.1%; October 2026: +59, 2.9%;
   verified from the full value column on page 3 alone, so it is not an extraction
   artefact). The Grand Total is a distinct count of *inmates*; an inmate serving
   sentences for two qualifying offenses appears in both offense rows. Therefore:
   never derive the total from the offense rows; publish the offense breakdown as
   counts of inmates *serving for* that offense with the contract stating that the
   parts overlap and do not sum to the total; and do not compute offense *shares*
   against the sum of offense rows. Country rows do not overlap (one citizenship
   per inmate) and reconcile exactly.
4. **It is a stock, not a flow.** Each month's figure is the population in custody
   with a detainer on that day. Month-over-month differences are net change, not
   new detainers. The contract's `limitations` must say so, and `num_` naming should
   not suggest events (`num_inmates_with_detainer`, not `num_detainers`).
5. **Months are missing and always will be for the past.** Only months the Wayback
   Machine happened to capture exist before this collection began (March, April,
   August, December 2025). From September 2026 on, the monthly downloader run is the
   archive; a missed run is a lost month. That has already happened once: the
   September 2026 report (data as of 2026-09-30) was never downloaded: GDC
   overwrote it with October's before anyone fetched it, and the Wayback Machine has
   no capture of it. The months held are 2025-03-31, 2025-04-30, 2025-08-29,
   2025-12-31, 2026-08-31 and 2026-10-31. Schedule the run early each month — GDC
   posts the report in the first days of the following month (PDF creation dates: 1
   Apr, 2 May, 8 Sep 2025; 13 Jan, 1 Sep, 6 Nov 2026).
6. **`Null` citizenship appears from December 2025.** One inmate then, four in
   August 2026, five in October 2026; absent in the three earlier months (which is
   why those months have 81/79/80 rows without it). Map to `unknown`; it is a real
   count, not suppression.
7. **The offense vocabulary is GDC's 25-character code text**, including statute
   dates (`BURG 1ST AFT 6/30/12` = burglary first degree, offense after 30 June
   2012) and weight bands. A gold `offense` categorical at this granularity would be
   134 values (130 across the first five months); the domain's categorical budget
   suggests collapsing to a coarse
   offense group (violent / sexual / drug trafficking / property / other) for the
   fact table and keeping the fine code only in the manifest.
8. **The report is Georgia-only and named in the immigration domain's exemption
   list**: it is a published aggregate, exempt from county suppression, and has no
   county grain at all (`county_fips` NULL on every row).
9. **`Data as of` times are early-morning Eastern** (5–7 AM). Do not treat them as
   UTC or shift them; take the date as printed.
10. **New releases bring new labels; the October 2026 file has seven** (added
    2026-11-11). Each has one inmate, and each stops the transform as an unseen key
    until it is added to the vocabulary (by design). Checked against the
    transform's `COUNTRY_LABELS`, `OFFENSE_GROUPS` and `KNOWN_SPELLING_VARIANTS`:
    - **Country** (add to `COUNTRY_LABELS`): `KAZAKHSTAN`, `PARAGUAY`, `SAINT
      VINCENT AND GRENADINES` (GDC's spelling, without the "the" of the ISO name
      "Saint Vincent and the Grenadines"). None is one of the 22 shared countries
      or a different form of one, so all three map to `other` and need no alias.
    - **Offense** (add to `OFFENSE_GROUPS`; the group is a review decision):
      `FORG 2ND AFT 6/30/12`, `FORG 3RD AFT 6/30/12` (forgery second and third
      degree, after 30 June 2012; siblings of `FORG 1ST AFT 6/30/12`, which the
      transform puts in `property`), `THEFT OF SERVICES` (a theft offense; the other
      theft codes are `property`), and `SIMPLE BATTERY` (a battery offense; the
      transform puts `FAMILY VIOLENCE BATTERY` in `violent`). The GDC code numbers
      for these four were not looked up here, so where each falls under the
      transform's code-series rule is unverified.
    - **Spelling variant**: `J A M A I C A` → `JAMAICA` (consideration 1); the
      normalized key already absorbs it.
    The overcount (59, 2.9%) stays inside the transform's measured 51–59 / 2.7–3.1%
    range and far under its 10% ceiling.

## Gold Schema Classification

There are no bronze columns; the table maps the PDF's fields to their gold role.

| Document field | Gold Role | Gold Name | Notes |
|---|---|---|---|
| `Data as of` date | fact_key | `year`, `month` | calendar year + `"01"`–`"12"` from the as-of date; no `all`-month row (stock) |
| (implicit: statewide) | fact_key | `county_fips` | always NULL — state detail level only; no county file |
| Country-of-citizenship label | fact_categorical | `citizenship_country` | shared 22-country vocabulary + `other` + `unknown` (`Null` → `unknown`); `all` on offense-breakdown rows |
| Offense label | fact_categorical | `offense_group` (proposed) | collapse the 134 GDC codes (130 before October 2026) to a small group vocabulary; `all` on country-breakdown rows; parts overlap (consideration 3) |
| Grand Total / row value | fact_metric | `num_inmates_with_detainer` | `unit: count`, **`key_metric: True`**; the `all`/`all` row carries the Grand Total |
| Title, footnote on dual citizenship, page furniture | not_in_gold | — | prose |
| Tableau version, PDF metadata title | not_in_gold | — | provenance only |

Proposed grain: `year` × `month` × `citizenship_country` × `offense_group`, state
level, with exactly one of the two categoricals non-`all` per row (the source never
crosses them) plus the `all`/`all` total row.
