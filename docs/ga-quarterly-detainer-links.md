# Georgia local quarterly detainer reports — source register

Every § 42-4-16 quarterly jail report this project has located, with the
web address it was collected from and the facility that published it.

**What these are.** [O.C.G.A. § 42-4-16](https://law.justia.com/codes/georgia/title-42/chapter-4/article-1/section-42-4-16/),
added by HB 1105 (the Georgia Criminal Alien Track and Report Act of 2024),
requires a supervisor at every Georgia county jail and municipal detention
facility to prepare and post a report, at least quarterly, on the local
jurisdiction's public website. It must state, for the quarter: inmates
booked; inquiries to the DHS Law Enforcement Support Center (LESC) about
foreign-born inmates; responses received; responses indicating an inmate is
an illegal alien; **immigration detainers issued by ICE**; and a sworn
affidavit of compliance. The reports are the only recurring, official,
facility-level, county-identifiable source of ICE detainer volume in Georgia.

**Why this file exists.** There is no central repository, index, dataset or
API. Each jurisdiction posts to its own site, on its own schedule, in its
own format. This register is the acquisition record for the bronze topic
`immigration/ga_jails/quarterly_detainer_reports`: it is how a reader
verifies a published figure against the filing it came from, and how the
collection is re-run. It is generated from that topic's `report_index.csv`
— correct it there and regenerate, do not hand-edit.

**Collected**: 2026-09-07. **Counties represented**: 91 of Georgia's 159 counties. **Reports**: 323.

---

## Coverage

Quarters held per county. `•` = a filing was collected for that quarter;
`—` = none found. A blank quarter is **not** proof the jurisdiction failed
to file: it may have posted somewhere this sweep did not reach. See
*Known gaps* below.

A county whose row is all dashes still has filings: it publishes a single
artifact — usually an HTML page — carrying several quarters at once, which
cannot be placed in one cell. Those are counted under *Multi*.

| County | 24Q1 | 24Q2 | 24Q3 | 24Q4 | 25Q1 | 25Q2 | 25Q3 | 25Q4 | 26Q1 | 26Q2 | 26Q3 | 26Q4 | Multi | Reports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Appling | — | — | — | — | • | — | • | — | — | — | — | — |  | 2 |
| Atkinson | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Baldwin | — | — | — | — | • | • | • | • | • | — | — | — |  | 5 |
| Banks | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Barrow | • | • | • | • | • | • | • | • | • | • | — | — |  | 10 |
| Bartow | — | — | • | • | • | • | • | • | • | — | — | — |  | 8 |
| Bibb | — | — | — | — | — | — | • | • | • | • | — | — |  | 4 |
| Bleckley | — | — | — | — | • | — | — | — | — | • | — | — |  | 2 |
| Burke | — | — | — | — | • | — | • | • | — | • | — | — | 1 | 4 |
| Camden | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Candler | — | — | — | — | • | — | — | — | — | — | — | — |  | 1 |
| Carroll | — | — | — | — | — | — | — | • | • | • | — | — |  | 3 |
| Catoosa | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Chatham | — | — | — | — | — | — | — | • | — | — | — | — |  | 1 |
| Cherokee | — | — | • | • | • | • | • | — | • | • | — | — |  | 7 |
| Clarke | — | — | — | • | • | • | • | • | • | • | — | — |  | 7 |
| Cobb | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Coffee | — | — | — | — | — | — | — | — | — | — | — | • |  | 1 |
| Cook | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Coweta | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Crawford | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Dade | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Dawson | — | — | — | — | — | • | • | • | • | — | — | — |  | 4 |
| Decatur | — | — | — | — | • | — | • | • | • | • | — | — | 2 | 6 |
| Douglas | — | — | — | — | • | • | • | — | • | • | — | — |  | 9 |
| Effingham | — | — | — | — | • | — | — | — | — | — | — | — |  | 1 |
| Elbert | — | — | — | — | • | — | • | • | • | • | — | — |  | 5 |
| Fannin | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Fayette | — | — | — | — | — | • | — | — | — | — | — | — |  | 1 |
| Floyd | — | — | — | — | — | — | — | — | — | — | — | — | 1 | 1 |
| Forsyth | — | — | — | — | — | — | — | — | — | • | — | — | 1 | 2 |
| Fulton | — | — | — | — | • | • | • | • | • | • | — | — |  | 7 |
| Gilmer | — | — | — | • | — | • | — | — | — | — | — | — |  | 2 |
| Glynn | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Gordon | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Greene | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Gwinnett | — | — | — | • | • | • | • | • | • | • | — | — |  | 7 |
| Habersham | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Hall | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Hancock | — | — | — | — | • | • | • | • | • | — | — | — |  | 5 |
| Haralson | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Harris | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Hart | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Heard | — | — | — | — | • | • | • | — | • | • | — | — |  | 5 |
| Henry | — | — | — | — | • | • | • | — | — | — | — | — |  | 3 |
| Houston | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Irwin | — | — | — | — | • | — | — | — | — | — | — | — | 1 | 1 |
| Jackson | — | — | — | — | • | • | — | — | — | — | — | — |  | 2 |
| Jasper | — | — | — | — | • | • | • | • | — | — | — | — |  | 4 |
| Jeff Davis | — | — | — | — | — | — | • | • | • | • | — | — |  | 4 |
| Jefferson | — | — | — | — | — | • | • | • | • | • | — | — |  | 5 |
| Johnson | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Laurens | — | — | — | — | — | • | — | — | • | • | — | — |  | 3 |
| Liberty | — | — | — | — | — | — | — | • | — | — | — | — |  | 1 |
| Long | — | — | — | — | — | • | — | — | — | — | — | — |  | 1 |
| Lowndes | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Lumpkin | — | — | — | — | — | — | • | • | • | • | — | — |  | 4 |
| Madison | — | — | — | — | • | • | • | • | • | • | — | — |  | 7 |
| Marion | — | — | — | — | • | — | — | — | • | — | — | — |  | 2 |
| McDuffie | — | — | — | — | — | • | — | — | — | — | — | — |  | 1 |
| Monroe | — | — | — | — | — | — | — | — | • | • | — | — |  | 2 |
| Morgan | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Murray | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Muscogee | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Newton | — | — | — | — | • | — | — | — | — | • | — | — | 1 | 2 |
| Oconee | — | — | — | — | • | — | — | — | — | — | — | — |  | 1 |
| Oglethorpe | — | — | — | • | — | • | • | — | — | — | — | — |  | 3 |
| Paulding | — | — | — | — | — | — | — | — | — | — | — | — | 1 | 1 |
| Peach | — | — | — | — | — | — | — | • | — | — | — | — |  | 1 |
| Pickens | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Pike | — | — | — | — | • | — | • | • | — | — | — | — |  | 3 |
| Pulaski | — | — | — | — | • | — | — | — | — | — | — | — |  | 1 |
| Putnam | — | — | — | — | • | — | — | — | — | — | — | — |  | 1 |
| Rabun | — | — | — | — | • | • | • | — | • | — | — | — |  | 4 |
| Richmond | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Rockdale | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Spalding | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Stephens | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Taylor | — | — | — | — | • | — | — | — | — | — | — | — |  | 1 |
| Tift | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Troup | — | — | — | — | • | — | — | • | — | — | — | — |  | 2 |
| Twiggs | — | — | — | — | — | — | — | — | — | • | — | — |  | 1 |
| Union | — | — | — | — | — | — | • | • | • | — | — | — |  | 3 |
| Upson | — | — | — | — | • | • | • | — | — | — | — | — | 1 | 4 |
| Walker | — | — | — | — | — | — | — | • | — | • | — | — |  | 2 |
| Walton | — | — | — | — | • | • | • | • | — | — | — | — |  | 4 |
| Ware | — | — | — | — | • | • | • | • | — | — | — | — |  | 4 |
| Washington | — | — | — | — | • | • | • | • | • | • | — | — |  | 6 |
| Wayne | — | — | — | — | • | • | • | • | — | • | — | — |  | 5 |
| White | — | — | • | — | • | — | • | — | — | — | — | — |  | 3 |
| Worth | — | — | — | • | • | • | • | • | • | — | — | — |  | 6 |

## Reports

`Period` is the reporting period stated by the document or its first-party
source context, with the field used to resolve it. Where a jurisdiction's
own form is misdated, this register repeats the document's claim rather
than silently correcting it; discrepancies are listed under *Known gaps*.

### Appling County

Facility as named in the filings: **HERI APPLING COUNTY SHERIFF'S OFFICE**

Report index page(s): <http://www.applingcountysheriffsoffice.com/Georgia-Criminal-Alien-Track---Report-Act.html>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | image (OCR) | `appling_2025_q1.jpg` | <http://www.applingcountysheriffsoffice.com/doc07363320250404145221_001.jpg> |
| 2025 Q3 | date_range / date_range | image (OCR) | `appling_2025_q3.jpg` | <http://www.applingcountysheriffsoffice.com/Criminal_Alien_Tracking_3rd_qtr_2025.jpg> |

### Atkinson County

Facility as named in the filings: **ATKINSON COUNTY SHERIFF'S OFFICE**

Report index page(s): <https://atkinsonsheriff.org/criminal-alien-tracking>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | date_range / date_range | pdf (OCR) | `atkinson_2026_q2.pdf` | <https://atkinsonsheriff.org/wp-content/uploads/2026/08/criminal-alien-August-2026.pdf> |

### Baldwin County

Facility as named in the filings: **Baldwin County Sheriff’s Office**

Report index page(s): <https://baldwinsheriff.com/ga-hb1105>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `baldwin_2025_q1.pdf` | <https://baldwinsheriff.com/wp-content/uploads/2025/04/Quarterly-Jail-Report-3-31-2025.pdf> |
| 2025 Q2 | calendar_year_field / filename | pdf | `baldwin_2025_q2.pdf` | <https://baldwinsheriff.com/wp-content/uploads/2025/07/Quarterly-Jail-Report-7-1-2025-Copy_Flatten.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `baldwin_2025_q3.pdf` | <https://baldwinsheriff.com/wp-content/uploads/2025/11/Quarterly-Jail-Report-10-1-2025_Flatten.pdf> |
| 2025 Q4 | calendar_year_field / filename | pdf | `baldwin_2025_q4.pdf` | <https://baldwinsheriff.com/wp-content/uploads/2026/02/Quarterly-Criminal-Alien-Jail-Report-Q4-2025_Flatten.pdf> |
| 2026 Q1 | calendar_year_field / filename | pdf | `baldwin_2026_q1.pdf` | <https://baldwinsheriff.com/wp-content/uploads/2026/04/Quarterly-Criminal-Alien-Jail-Report-4-1-26_F.pdf> |

### Banks County

Facility as named in the filings: **Carlton Speed Banks County Sheriff’s Office**

Report index page(s): <https://bankscountysheriff.org/hb-1105-quarterly-jail-report>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / heading | pdf | `banks_2025_q1.pdf` | <https://www.bankscountysheriff.org/_files/ugd/9b67da_82e603a71f8a492e9490f2f32debd5d7.pdf> |
| 2025 Q2 | calendar_year_field / heading | pdf | `banks_2025_q2.pdf` | <https://www.bankscountysheriff.org/_files/ugd/9b67da_a954bfce59a64acbb555402b8228e9b3.pdf> |
| 2025 Q3 | calendar_year_field / heading | pdf | `banks_2025_q3.pdf` | <https://www.bankscountysheriff.org/_files/ugd/9b67da_8ab66a9cbe244314b3b6cdf2ec94ce60.pdf> |
| 2025 Q4 | calendar_year_field / filename | pdf | `banks_2025_q4.pdf` | <https://bankscountysheriff.org/_files/ugd/9b67da_b040a92fca8744fa83381ee9c5970a6c.pdf> |
| 2026 Q1 | calendar_year_field / heading | pdf | `banks_2026_q1.pdf` | <https://www.bankscountysheriff.org/_files/ugd/9b67da_63ac8d6e9a0f42db9cfbe135c2bd68ab.pdf> |
| 2026 Q2 | calendar_year_field / heading | pdf | `banks_2026_q2.pdf` | <https://www.bankscountysheriff.org/_files/ugd/9b67da_369c9a4586164dd489bfc7f5be86d4b7.pdf> |

### Barrow County

Facility as named in the filings: **Barrow County Sheriff’s Office Detention Center**

Report index page(s): <https://barrowsheriff.com/criminal-alien-tracking-and-reporting>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 Q1 | date_range / date_range | pdf (OCR) | `barrow_2024_q1.pdf` | <https://barrowsheriff.com/wp-content/uploads/2024/09/Affd.1st.2024.pdf> |
| 2024 Q2 | date_range / date_range | pdf | `barrow_2024_q2.pdf` | <https://barrowsheriff.com/wp-content/uploads/2024/10/Affd.2nd.2024.pdf> |
| 2024 Q3 | date_range / date_range | pdf | `barrow_2024_q3.pdf` | <https://barrowsheriff.com/wp-content/uploads/2024/10/Affd.3rd.2024.pdf> |
| 2024 Q4 | date_range / date_range | pdf | `barrow_2024_q4.pdf` | <https://barrowsheriff.com/wp-content/uploads/2025/01/Affd.4th.2024.pdf> |
| 2025 Q1 | date_range / date_range | pdf | `barrow_2025_q1.pdf` | <https://barrowsheriff.com/wp-content/uploads/2025/04/Affd.1st.2025.pdf> |
| 2025 Q2 | date_range / date_range | pdf | `barrow_2025_q2.pdf` | <https://barrowsheriff.com/wp-content/uploads/2025/07/Affd.2nd.2025.pdf> |
| 2025 Q3 | date_range / date_range | pdf | `barrow_2025_q3.pdf` | <https://barrowsheriff.com/wp-content/uploads/2025/10/Affd.3rd.2025.pdf> |
| 2025 Q4 | date_range / date_range | pdf | `barrow_2025_q4.pdf` | <https://barrowsheriff.com/wp-content/uploads/2026/01/Affd.4th.2025.pdf> |
| 2026 Q1 | date_range / date_range | pdf | `barrow_2026_q1.pdf` | <https://barrowsheriff.com/wp-content/uploads/2026/04/Affd.1st.2026-002.pdf> |
| 2026 Q2 | date_range / date_range | pdf | `barrow_2026_q2.pdf` | <https://barrowsheriff.com/wp-content/uploads/2026/07/Affd.2nd.2026.pdf> |

### Bartow County

Facility as named in the filings: **Bartow County Sheriff's Office**

Report index page(s): <https://bartow.org/190/Immigration-Report> · <https://ga-bartowcountysheriff.civicplus.com/193/1791/All-HB1105-quarterly-reports?activeLiveTab=widgets>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 Q3 | date_range / date_range | xlsx | `bartow_2024_q4.xlsx` | <https://ga-bartowcountysheriff.civicplus.com/DocumentCenter/View/145> |
| 2024 Q4 | date_range / date_range | xlsx | `bartow_2025_q1.xlsx` | <https://ga-bartowcountysheriff.civicplus.com/DocumentCenter/View/151> |
| 2025 Q1 | date_range / date_range | xlsx | `bartow_2025_q2_v2.xlsx` | <https://ga-bartowcountysheriff.civicplus.com/DocumentCenter/View/148> |
| 2025 Q2 | calendar_year_field / checkbox | xlsx | `bartow_2025_q2.xlsx` | <https://bartow.org/DocumentCenter/View/153> |
| 2025 Q2 | date_range / date_range | xlsx | `bartow_2025_q3.xlsx` | <https://ga-bartowcountysheriff.civicplus.com/DocumentCenter/View/147> |
| 2025 Q3 | date_range / date_range | xlsx | `bartow_2025_q4_v2.xlsx` | <https://ga-bartowcountysheriff.civicplus.com/DocumentCenter/View/146> |
| 2025 Q4 | date_range / date_range | xlsx | `bartow_2025_q4.xlsx` | <https://ga-bartowcountysheriff.civicplus.com/DocumentCenter/View/150> |
| 2026 Q1 | filename / heading | xlsx | `bartow_2026_q1.xlsx` | <https://ga-bartowcountysheriff.civicplus.com/DocumentCenter/View/149> |

### Bibb County

Facility as named in the filings: **BIBB COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://bibbsheriff.us/hb-1105-quarterly-reports>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q3 | calendar_year_field / checkbox | pdf (OCR) | `bibb_2025_q3.pdf` | <https://bibbsheriff.us/wp-content/uploads/2025/11/Quarter-3-2025-as-PDF.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf (OCR) | `bibb_2025_q4.pdf` | <https://bibbsheriff.us/wp-content/uploads/2026/07/criminal-alien_4Q2025_signed.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf (OCR) | `bibb_2026_q1.pdf` | <https://bibbsheriff.us/wp-content/uploads/2026/04/1Q2026.pdf> |
| 2026 Q2 | calendar_year_field / filename | pdf (OCR) | `bibb_2026_q2.pdf` | <https://bibbsheriff.us/wp-content/uploads/2026/07/criminal-alien_2Q2026_signed.pdf> |

### Bleckley County

Facility as named in the filings: **Bleckley County Sheriff’s Office**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `bleckley_2025_q1.pdf` | <https://bleckley.org/wp-content/uploads/2025/05/Georgia-Criminal-Alien-Track-and-Report-Act-Quarterly-Report-Q1-2025.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf (OCR) | `bleckley_2026_q2.pdf` | <https://bleckley.org/wp-content/uploads/2026/07/2026-Q2-Georgiia-Criminla-Alien-Track-and-Report.pdf> |

### Burke County

Facility as named in the filings: **BURKE COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://burkecountysheriff.com/house-bill-1105.cfm>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `burke_2025_q1.pdf` | <https://burkecountysheriff.com/documents/Quarterly Jail Report/Jail-Report---2025Q1.pdf> · <https://www.burkecountysheriff.com/documents/Quarterly%20Jail%20Report/Jail-Report---2025Q1.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf (OCR) | `burke_2025_q3.pdf` | <https://burkecountysheriff.com/documents/Quarterly Jail Report/2025-Q3-Jail-Report-BCSO.pdf> · <https://www.burkecountysheriff.com/documents/Quarterly%20Jail%20Report/2025-Q3-Jail-Report-BCSO.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf (OCR) | `burke_2025_q4.pdf` | <https://burkecountysheriff.com/documents/Quarterly Jail Report/Fourth-Quarter-I.C.E-Report.pdf> · <https://www.burkecountysheriff.com/documents/Quarterly%20Jail%20Report/Fourth-Quarter-I.C.E-Report.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `burke_2026_q2.pdf` | <https://burkecountysheriff.com/documents/Quarterly Jail Report/Jail-Report-2026-Q2.pdf> · <https://www.burkecountysheriff.com/documents/Quarterly%20Jail%20Report/Jail-Report-2026-Q2.pdf> |

### Camden County

Facility as named in the filings: **CAMDEN COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://www.camdensheriff.org/Archive/36>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `camden_2025_q1.pdf` | <https://camdensheriff.org/Archive/ViewFile/Item/47> |
| 2025 Q2 | calendar_year_field / filename | pdf (OCR) | `camden_2025_q2.pdf` | <https://camdensheriff.org/Archive/ViewFile/Item/48> |
| 2025 Q3 | calendar_year_field / checkbox | pdf (OCR) | `camden_2025_q4.pdf` | <https://camdensheriff.org/Archive/ViewFile/Item/50> |
| 2025 Q4 | calendar_year_field / filename | pdf (OCR) | `camden_2025_q4_v2.pdf` | <https://camdensheriff.org/Archive/ViewFile/Item/78> |
| 2026 Q1 | filename / filename | pdf (OCR) | `camden_2026_q1.pdf` | <https://camdensheriff.org/Archive/ViewFile/Item/75> |
| 2026 Q2 | filename / filename | pdf (OCR) | `camden_2026_q2.pdf` | <https://camdensheriff.org/Archive/ViewFile/Item/77> |

### Candler County

Facility as named in the filings: **John Miles Candler County Sheriff’s Office**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `candler_2025_q1.pdf` | <https://metter-candlercounty.com/better-community-county-sheriff_5_4121512800.pdf> · <https://www.candlerco-ga.gov/DocumentCenter/View/350/Better-Community-County-Sheriff-PDF> |

### Carroll County

Facility as named in the filings: **Carroll County Sheriff’s Office**

Report index page(s): <https://carrollsheriff.net/ccso-jail-population> · <https://www.carrollcountyga.gov/917/CCSO-Jail-Population>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q4 | date_range / date_range | pdf | `carroll_2025_q4.pdf` | <https://carrollcountyga.gov/DocumentCenter/View/7205/Quarterly-Reports-1-2-26-PDF> · <https://img1.wsimg.com/blobby/go/9614d371-2821-4bfd-9e0f-4c42fe3ae2ce/downloads/f2e4896a-3955-4eac-8ae7-95d8365043dc/Quarterly%20Reports%201-2-26.pdf?ver=1784061741535> |
| 2026 Q1 | date_range / date_range | pdf | `carroll_2026_q1.pdf` | <https://carrollcountyga.gov/DocumentCenter/View/7204/Quarterly-Reports-4-1-26-PDF> · <https://img1.wsimg.com/blobby/go/9614d371-2821-4bfd-9e0f-4c42fe3ae2ce/downloads/cac894ae-7d20-45d5-9f06-cd239d9ea4d6/Quarterly%20Reports%204-1-26.pdf?ver=1784061741535> |
| 2026 Q2 | date_range / date_range | pdf (OCR) | `carroll_2026_q2.pdf` | <https://img1.wsimg.com/blobby/go/9614d371-2821-4bfd-9e0f-4c42fe3ae2ce/downloads/fb47c531-9523-41e8-b0f0-b0b7b23656d4/Quarterly%20Reports%2006-1-2026.pdf?ver=1784061741535> |

### Catoosa County

Facility as named in the filings: **Catoosa County Sheriff's Office**

Report index page(s): <https://catoosacountysheriff.com/criminal-alien-track-quarterly-report>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | calendar_year_field / checkbox | html | `catoosa_2026_qunknown.html` | <https://catoosacountysheriff.com/criminal-alien-track-quarterly-report> |

### Chatham County

Facility as named in the filings: **Chatham County Sheriff's Office**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q4 | filename / filename | pdf | `chatham_2025_q4.pdf` | <https://cms.chathamcountyga.gov/api/assets/sheriffpublic/16c24296-f119-4fa3-a875-8e15855aee8b?download=0> |

### Cherokee County

Facility as named in the filings: **Cherokee Sheriff’s Office**

Report index page(s): <https://sheriff.cherokeecountyga.gov/jail/immigrationalact.php>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 Q3 | date_range / date_range | pdf | `cherokee_2024_q4.pdf` | <https://sheriff.cherokeecountyga.gov/jail/assets/docs/QuarterlyReportHB1105CherokeeSheriffsOffice.pdf> |
| 2024 Q4 | date_range / date_range | pdf | `cherokee_2025_q1.pdf` | <https://sheriff.cherokeecountyga.gov/jail/assets/docs/Quarterly Report HB1105Jan2025.pdf> |
| 2025 Q1 | date_range / date_range | pdf (OCR) | `cherokee_2025_q2.pdf` | <https://sheriff.cherokeecountyga.gov/jail/assets/docs/2ndQuarterHB11052025.pdf> |
| 2025 Q2 | date_range / date_range | pdf (OCR) | `cherokee_2025_q3.pdf` | <https://sheriff.cherokeecountyga.gov/jail/assets/docs/3rdQuarterlyReportHouseBill1101.pdf> |
| 2025 Q3 | date_range / date_range | pdf (OCR) | `cherokee_2025_q4.pdf` | <https://sheriff.cherokeecountyga.gov/jail/assets/docs/4thQuarter2025.pdf> |
| 2026 Q1 | date_range / date_range | pdf (OCR) | `cherokee_2026_q2.pdf` | <https://sheriff.cherokeecountyga.gov/jail/assets/docs/1st Quarter 2026 Immigration Report.pdf> |
| 2026 Q2 | filename / filename | pdf (OCR) | `cherokee_2026_q2_v2.pdf` | <https://sheriff.cherokeecountyga.gov/jail/assets/docs/2026 - 2nd Quarter Immigration Report.pdf> |

### Clarke County

Facility as named in the filings: **Clarke County Sheriff’s Office**

Report index page(s): <https://accgov.com/11321/Georgia-HB-1105---Georgia-Criminal-Alien>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 Q4 | date_range / date_range | pdf (OCR) | `clarke_2024_q4.pdf` | <https://accgov.com/DocumentCenter/View/104526/4th-Quarter-Report-Oct-Dec-2024> |
| 2025 Q1 | date_range / date_range | pdf (OCR) | `clarke_2025_q1.pdf` | <https://accgov.com/DocumentCenter/View/106871/1st-Quarter-Report-January---March-2025> |
| 2025 Q2 | date_range / date_range | pdf (OCR) | `clarke_2025_q2.pdf` | <https://accgov.com/DocumentCenter/View/109736/2nd-Quarter-Report-April---June-2025> |
| 2025 Q3 | date_range / date_range | pdf (OCR) | `clarke_2025_q3.pdf` | <https://accgov.com/DocumentCenter/View/111923/3rd-Quarter-Report-July---September-2025> |
| 2025 Q4 | date_range / date_range | pdf (OCR) | `clarke_2025_q4.pdf` | <https://accgov.com/DocumentCenter/View/113534/4th-Quarter-Report-October---December-2025> |
| 2026 Q1 | date_range / date_range | pdf (OCR) | `clarke_2026_q1.pdf` | <https://accgov.com/DocumentCenter/View/115881/1st-Quarter-Report-January---March-2026> |
| 2026 Q2 | date_range / date_range | pdf (OCR) | `clarke_2026_q2.pdf` | <https://accgov.com/DocumentCenter/View/119020/2nd-Quarter-Report-April---June-2026> |

### Cobb County

Facility as named in the filings: **COBB COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://cobbsheriff.org>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | filename / filename | pdf (OCR) | `cobb_2026_q2.pdf` | <https://cobbsheriff.org/images/documents/Second_Quarter_2026_HB 1105_Report.pdf> |

### Coffee County

Facility as named in the filings: **Coffee County Sheriff’s Office**

Report index page(s): <https://coffeesheriffga.gov/hb1105>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q4 | calendar_year_field / checkbox | pdf | `coffee_2026_q4.pdf` | <https://coffeesheriffga.gov/s/QUARTER-4-ICE-JAIL-REPORT.pdf> |

### Cook County

Report index page(s): <https://cookcogasheriff.com/georgia-hb1105>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | calendar_year_field / filename | image (OCR) | `cook_2026_q2.jpg` | <https://img1.wsimg.com/isteam/ip/82bbd714-dbee-4258-9d80-e490e8c0d290/Screenshot%202026-07-08%20161518.png> |

### Coweta County

Facility as named in the filings: **Coweta County Sheriff’s Office**

Report index page(s): <https://www.coweta.ga.us/400/Jail-Division>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | signature_date / filename | pdf | `coweta_period_unknown.pdf` | <https://coweta.ga.us/DocumentCenter/View/1545> |

### Crawford County

Report index page(s): <https://crawfordsheriff.net/immigration>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | calendar_year_field / checkbox | html | `crawford_2026_qunknown.html` | <https://crawfordsheriff.net/immigration> · <https://crawfordsheriff.net/immigration-status-information> |

### Dade County

Facility as named in the filings: **Dade County Sheriff's Office**

Report index page(s): <https://dadesheriff.com/316/Divisions>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `dade_2025_q1.pdf` | <https://dadesheriff.com/DocumentCenter/View/2669> · <https://dadecounty-ga.gov/DocumentCenter/View/2669> |
| 2025 Q2 | calendar_year_field / filename | pdf (OCR) | `dade_2025_q2.pdf` | <https://dadesheriff.com/DocumentCenter/View/2720> · <https://dadecounty-ga.gov/DocumentCenter/View/2720> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `dade_2025_q3.pdf` | <https://dadesheriff.com/DocumentCenter/View/2851> · <https://dadecounty-ga.gov/DocumentCenter/View/2851> |
| 2025 Q4 | calendar_year_field / checkbox | pdf (OCR) | `dade_2025_q4.pdf` | <https://dadesheriff.com/DocumentCenter/View/2986> · <https://dadecounty-ga.gov/DocumentCenter/View/2986> |
| 2026 Q1 | calendar_year_field / checkbox | pdf (OCR) | `dade_2026_q1.pdf` | <https://dadesheriff.com/DocumentCenter/View/3088> · <https://dadecounty-ga.gov/DocumentCenter/View/3088> |
| 2026 Q2 | calendar_year_field / filename | pdf (OCR) | `dade_2026_q2.pdf` | <https://dadesheriff.com/DocumentCenter/View/3202> · <https://dadecounty-ga.gov/DocumentCenter/View/3202> |

### Dawson County

Facility as named in the filings: **DAWSON COUNTY SHERIFF’S OFFICE DETENTION CENTER**

Report index page(s): <https://dawsoncountysheriff.org/components/detention>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q2 | filename / filename | pdf | `dawson_2025_q2.pdf` | <https://dawsoncountysheriff.org/wp-content/uploads/2025/07/Quarterly-Immigration-Report-Q2-2025.pdf> |
| 2025 Q3 | filename / filename | pdf | `dawson_2025_q3.pdf` | <https://dawsoncountysheriff.org/wp-content/uploads/2025/10/Quarterly-Immigration-Report-Q3-2025.pdf> |
| 2025 Q4 | filename / filename | pdf | `dawson_2025_q4.pdf` | <https://dawsoncountysheriff.org/wp-content/uploads/2026/01/Quarterly-Immigration-Report-Q4-2025.pdf> |
| 2026 Q1 | filename / filename | pdf | `dawson_2026_q1.pdf` | <https://dawsoncountysheriff.org/wp-content/uploads/2026/04/Quarterly-Immigration-Report-Q1-2026.pdf> |

### Decatur County

Facility as named in the filings: **Decatur County Sheriff’s Office**

Report index page(s): <https://decaturcountyga.gov/departments-agencies/sheriffs-office> · <https://decaturso.com/jail>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `decatur_2025_q1.pdf` | <https://decaturso.com/wp-content/uploads/2026/01/2025-Quarterly-Immigration-Reports.pdf> |
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `decatur_2025_q1_v2.pdf` | <https://decaturcountyga.gov/wp-content/uploads/2025/06/Decatur-County-Sheriffs-Office-Ga-Criminal-Alien-Track-Report-Act.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `decatur_2025_q3.pdf` | <https://decaturcountyga.gov/wp-content/uploads/2025/10/July-September-2025-Quarterly-Immigration-Report.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf | `decatur_2025_q4.pdf` | <https://decaturcountyga.gov/wp-content/uploads/2026/01/December-31-2025-Quarterly-Immigration-Report.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `decatur_2026_q1.pdf` | <https://decaturso.com/wp-content/uploads/2026/04/2026-Quarter-1-Immigration-Report.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `decatur_2026_q2.pdf` | <https://decaturso.com/wp-content/uploads/2026/07/2026-Quarter-2-Immigration-Report.pdf> |

### Douglas County

Facility as named in the filings: **Douglas County Sheriff’s Office**

Report index page(s): <https://sheriff.douglas.ga.us/jail-division/jail-information/immigration-stats>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `douglas_2025_q1.pdf` | <https://sheriff.douglas.ga.us/wp-content/uploads/2025/04/HB1105-Report-for-Website-1st-quarter-2025.pdf?x24273> |
| 2025 Q1 | date_range / date_range | pdf | `douglas_2025_q2.pdf` | <https://sheriff.douglas.ga.us/wp-content/uploads/2025/04/HB1105_Compliance_Module_Monthly_2025-04-01_02.53.44.pdf?x24273> |
| 2025 Q2 | calendar_year_field / checkbox | pdf | `douglas_2025_q2_v2.pdf` | <https://sheriff.douglas.ga.us/wp-content/uploads/2025/07/HB1105-Report-for-Website-2nd-quarter-2025.pdf?x24273> |
| 2025 Q2 | heading / heading | pdf | `douglas_2025_q2_v3.pdf` | <https://sheriff.douglas.ga.us/wp-content/uploads/2025/06/HB1105_Compliance_Module_Monthly_2025-06-01_02.53.31.pdf?x24273> |
| 2025 Q2 | heading / heading | pdf | `douglas_2025_q2_v4.pdf` | <https://sheriff.douglas.ga.us/wp-content/uploads/2025/05/HB1105_Compliance_Module_Monthly_2025-05-01_02.53.30.pdf?x24273> |
| 2025 Q2 | date_range / date_range | pdf | `douglas_2025_q3.pdf` | <https://sheriff.douglas.ga.us/wp-content/uploads/2025/07/HB1105_Compliance_Module_Monthly_2025-07-01_02.53.52.pdf?x24273> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `douglas_2025_q3_v2.pdf` | <https://sheriff.douglas.ga.us/wp-content/uploads/2025/10/3rd-Quarter-Report.pdf?x24273> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `douglas_2026_q1.pdf` | <https://sheriff.douglas.ga.us/wp-content/uploads/2026/04/FirstQuarterImmigrationReport2026.pdf?x24273> |
| 2026 Q2 | filename / filename | pdf | `douglas_2026_q2.pdf` | <https://sheriff.douglas.ga.us/wp-content/uploads/2026/07/Immigration-Stats-2026-2nd-Quarter.pdf?x24273> |

### Effingham County

Report index page(s): <https://effinghamcounty.org/594/Criminal-Alien-Tracking-And-Reporting>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | signature_date / heading | html | `effingham_period_unknown.html` | <https://effinghamcounty.org/594/Criminal-Alien-Tracking-And-Reporting> · <https://effinghamsheriff.org/594/Criminal-Alien-Tracking-And-Reporting> |

### Elbert County

Facility as named in the filings: **Elbert County Sheriff’s Office**

Report index page(s): <https://elbertcosheriff.com>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `elbert_2025_q1_v2.pdf` | <https://elbertcosheriff.com/wp-content/uploads/2025/04/criminal-alien-track-and-report-act_april2025.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf (OCR) | `elbert_2025_q3.pdf` | <https://elbertcosheriff.com/wp-content/uploads/2025/10/criminal-alien-track-and-report-act_sep2025.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf (OCR) | `elbert_2025_q1.pdf` | <https://elbertcosheriff.com/wp-content/uploads/2026/01/criminal-alien-track-and-report-act_jan2026-1.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf (OCR) | `elbert_2026_q2.pdf` | <https://elbertcosheriff.com/wp-content/uploads/2026/04/criminal-alien-track-and-report-act_april2026.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf (OCR) | `elbert_2026_q3.pdf` | <https://elbertcosheriff.com/wp-content/uploads/2026/07/criminal-alien-track-and-report-act_jul2026.pdf> |

### Fannin County

Facility as named in the filings: **Pag Fannin County Sheriff's Office**

Report index page(s): <https://fanninsheriffga.us/term>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | filename / filename | pdf (OCR) | `fannin_2025_q1.pdf` | <https://fanninsheriffga.us/wp-content/uploads/2025/04/2025-1st-QUARTER.pdf> |
| 2025 Q2 | filename / filename | pdf (OCR) | `fannin_2025_q2.pdf` | <https://fanninsheriffga.us/wp-content/uploads/2025/07/2ND-QUARTER-2025.pdf> |
| 2025 Q3 | filename / filename | pdf (OCR) | `fannin_2025_q3.pdf` | <https://fanninsheriffga.us/wp-content/uploads/2025/10/3RD-QUARTER-2025.pdf> |
| 2025 Q4 | filename / filename | pdf (OCR) | `fannin_2025_q4.pdf` | <https://fanninsheriffga.us/wp-content/uploads/2026/01/4-4TH-QUARTER-2025.pdf> |
| 2026 Q1 | filename / filename | pdf (OCR) | `fannin_2026_q1.pdf` | <https://fanninsheriffga.us/wp-content/uploads/2026/04/2026-1st-Quarter.pdf> |
| 2026 Q2 | date_range / date_range | pdf (OCR) | `fannin_2026_q2.pdf` | <https://fanninsheriffga.us/wp-content/uploads/2026/07/2ND-QUARTER-2026.pdf> |

### Fayette County

Facility as named in the filings: **FAYETTE COUNTY SHERIFF’S OFFICE**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q2 | date_range / date_range | pdf (OCR) | `fayette_2025_q2.pdf` | <https://fayettesheriff.org/wp-content/uploads/2025/09/APRIL201_JUNE2030.pdf> |

### Floyd County

Facility as named in the filings: **of page FLOYD COUNTY SHERIFF'S OFFICE**

Report index page(s): <https://www.floydsheriffga.gov/hb1105>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| multiple / unread | unknown / unknown | html | `floyd_period_unknown.html` | <https://www.floydsheriffga.gov/hb1105> |

### Forsyth County

Facility as named in the filings: **Forsyth County Sheriff's Office**

Report index page(s): <https://forsythsheriff.org/immigration> · <https://www.forsythsheriff.org/past-immigration-compliance-reports>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| multiple / unread | unknown / unknown | html | `forsyth_period_unknown_v2.html` | <https://www.forsythsheriff.org/past-immigration-compliance-reports> · <https://forsythsheriff.org/resources/immigration-compliance-reporting/past-immigration-compliance-reports> |
| 2026 Q2 | heading / heading | html | `forsyth_period_unknown.html` | <https://forsythsheriff.org/immigration> · <https://forsythsheriff.org/immigration-compliance> · <https://www.forsythsheriff.org/immigration-compliance-reporting> · <https://forsythsheriff.org/resources/immigration-compliance-reporting> |

### Fulton County

Facility as named in the filings: **Fulton County Sheriff’s Office**

Report index page(s): <https://fcsoga.org/georgia-hb1105-quarterly-reports>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `fulton_2025_q1.pdf` | <https://fcsoga.org/wp-content/uploads/2026/01/Revised-FCSO-Quarterly-Jail-Report-Immigration-Q1.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf | `fulton_2025_q2.pdf` | <https://fcsoga.org/wp-content/uploads/2026/01/Revised-FCSO-Quarterly-Jail-Report-Immigration-Q2.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `fulton_2025_q3.pdf` | <https://fcsoga.org/wp-content/uploads/2026/01/Revised-FCSO-Quarterly-Jail-Report-Immigration-Q3.pdf> |
| 2025 Q3 | date_range / date_range | pdf (OCR) | `fulton_2025_q3_v2.pdf` | <https://eastpointga.gov/wp-content/uploads/2025/11/IMG_0735.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf | `fulton_2025_q4.pdf` | <https://fcsoga.org/wp-content/uploads/2026/01/Revised-FCSO-Quarterly-Jail-Report-Immigration-Q4.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `fulton_2026_q1.pdf` | <https://fcsoga.org/wp-content/uploads/2026/07/2026-FCSO-Quarterly-Jail-Report-Immigration-Q1-.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `fulton_2026_q2.pdf` | <https://fcsoga.org/wp-content/uploads/2026/07/2026-FCSO-Quarterly-Jail-Report-Immigration-Q2-1.pdf> |

### Gilmer County

Facility as named in the filings: **Gilmer County Sheriff’s Office**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 Q4 | filename / filename | pdf | `gilmer_2024_q4.pdf` | <https://gilmersheriff.com/wp-content/uploads/2025/01/GilmerCountyUndocumentedPersonsQuarter4-2024.pdf> |
| 2025 Q2 | filename / filename | pdf | `gilmer_2025_q2.pdf` | <https://gilmersheriff.com/wp-content/uploads/2025/07/2025GilmerCountySheriff-SecondQuarterReport.pdf> |

### Glynn County

Facility as named in the filings: **Glynn County Sheriff's Office**

Report index page(s): <https://www.glynncounty.org/government/departments/sheriffs-office>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | filename / filename | pdf (OCR) | `glynn_2026_q2.pdf` | <https://content.glynncounty.org/sites/default/files/2026-07/2Q%202026%20Foreign%20National%20Stat%20Report.pdf> |

### Gordon County

Facility as named in the filings: **GORDON COUNTY MITCH RALSTON SHERIFF'S OFFICE**

Report index page(s): <https://gordonsheriff.org/services/georgia-criminal-alien-quarterly-report>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | filename / filename | pdf (OCR) | `gordon_2026_q2.pdf` | <https://gordonsheriff.org/wp-content/uploads/2026/07/2026-Q2.pdf> |

### Greene County

Report index page(s): <https://greeneso.qscend.com/resources.html>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | calendar_year_field / filename | pdf (OCR) | `greene_2026_q2.pdf` | <https://storage.googleapis.com/its-greene-ga/Readiness/1783350548966-gcsosharpcopier_20260701_104027-copy.pdf> |

### Gwinnett County

Facility as named in the filings: **ry fOr Gwinnett County Sheriff's Office**

Report index page(s): <https://www.gwinnettcountysheriff.org/copy-of-evictions>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 Q4 | date_range / date_range | pdf (OCR) | `gwinnett_2024_q4.pdf` | <https://www.gwinnettcountysheriff.org/_files/ugd/e2fb58_4eb8afee53f549e0b72e1e42123ad250.pdf> |
| 2025 Q1 | date_range / date_range | pdf (OCR) | `gwinnett_2025_q1.pdf` | <https://www.gwinnettcountysheriff.org/_files/ugd/e2fb58_5b94130da02c411d82f4b8468909a420.pdf> |
| 2025 Q2 | date_range / date_range | pdf (OCR) | `gwinnett_2025_q2.pdf` | <https://www.gwinnettcountysheriff.org/_files/ugd/e2fb58_0958c2c80e1048f0919c4dd41062fb7e.pdf> |
| 2025 Q3 | date_range / date_range | pdf (OCR) | `gwinnett_2025_q3.pdf` | <https://www.gwinnettcountysheriff.org/_files/ugd/e2fb58_2159383f73c84a0988645185685364f1.pdf> |
| 2025 Q4 | date_range / date_range | pdf (OCR) | `gwinnett_2025_q4.pdf` | <https://www.gwinnettcountysheriff.org/_files/ugd/e2fb58_371658d4cd9241d5b505ceb9f4063c85.pdf> |
| 2026 Q1 | date_range / date_range | pdf (OCR) | `gwinnett_2026_q1.pdf` | <https://www.gwinnettcountysheriff.org/_files/ugd/e2fb58_9201ea7483d54d75be416f6b5d02ca6e.pdf> |
| 2026 Q2 | date_range / date_range | pdf (OCR) | `gwinnett_2026_q2.pdf` | <https://www.gwinnettcountysheriff.org/_files/ugd/e2fb58_f79c3f1adda34c02ae40c144f9c5f2e7.pdf> |

### Habersham County

Facility as named in the filings: **Habersham County Sheriff’s Office**

Report index page(s): <https://habershamsheriff.com/about-1>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `habersham_2025_q1.pdf` | <https://habershamsheriff.com/_files/ugd/642e58_b7dd042cfa914646b7e98e1db2ff90a5.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf (OCR) | `habersham_2025_q2.pdf` | <https://habershamsheriff.com/_files/ugd/642e58_7bcb97251cc44c4492a6c1d8c8269a74.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf (OCR) | `habersham_2025_q3.pdf` | <https://habershamsheriff.com/_files/ugd/642e58_32bb12b8f68442c6988fd4f9f0d365e0.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf | `habersham_2025_q4.pdf` | <https://habershamsheriff.com/_files/ugd/642e58_dff15aeb07344f74bcf630af50386e7b.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `habersham_2026_q1.pdf` | <https://habershamsheriff.com/_files/ugd/642e58_ed62ecaf840f428b8b6cbd7de1e86d6e.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `habersham_2026_q2.pdf` | <https://habershamsheriff.com/_files/ugd/642e58_4ff62ee9d9c14511a6119befb39a7e4d.pdf> |

### Hall County

Report index page(s): <https://hallcounty.org/1056/Departments>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | filename / filename | pdf (OCR) | `hall_2026_q2.pdf` | <https://hallcounty.org/DocumentCenter/View/22726/HB1105-2026-Q2> |

### Hancock County

Facility as named in the filings: **Hancock County Detention Center**

Report index page(s): <https://www.hancockcountyga.gov/sheriffs-office>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `hancock_2025_q1.pdf` | <https://hancockcountyga.gov/s/20250401160615268.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf (OCR) | `hancock_2025_q2.pdf` | <https://hancockcountyga.gov/s/CCE_000751-1.pdf> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `hancock_2025_q3.pdf` | <https://hancockcountyga.gov/s/20251006155027942.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf (OCR) | `hancock_2025_q4.pdf` | <https://hancockcountyga.gov/s/20251231150727184.pdf> |
| 2026 Q1 | calendar_year_field / filename | pdf (OCR) | `hancock_2026_q1.pdf` | <https://hancockcountyga.gov/s/Quarterly-Jail-Report-2026-Quarter-1-January-February-March.pdf> |

### Haralson County

Report index page(s): <https://haralsoncountysheriff.org/reports.cfm>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `haralson_2025_q1.pdf` | <https://haralsoncountysheriff.org/documents/Quarterly Jail Report/2025-Q1-Jail-Report.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf | `haralson_2025_q2.pdf` | <https://haralsoncountysheriff.org/documents/Quarterly Jail Report/2025-Q2-Jail-Report.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `haralson_2025_q3.pdf` | <https://haralsoncountysheriff.org/documents/Quarterly Jail Report/2025-Q3-Jail-Report.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf | `haralson_2025_q4.pdf` | <https://haralsoncountysheriff.org/documents/Quarterly Jail Report/2025-Q4-Jail-Report.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `haralson_2026_q1.pdf` | <https://haralsoncountysheriff.org/documents/Quarterly Jail Report/2026-Q1-Jail-Report.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `haralson_2026_q2.pdf` | <https://haralsoncountysheriff.org/documents/Quarterly Jail Report/2026-Q2-Jail-Report.pdf> |

### Harris County

Facility as named in the filings: **Harris County Sheriff's Office**

Report index page(s): <https://www.harriscountysheriff.org/criminalAlienReport>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `harris_2025_q1.pdf` | <https://cdn.myocv.com/ocvapps/a130931811/fileGalleries/67fe7306aa099bf0320f648c/67fe7330486a5-GACriminalAlienTrackandReportAct(1).pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf (OCR) | `harris_2025_q2.pdf` | <https://cdn.myocv.com/ocvapps/a130931811/fileGalleries/67fe7306aa099bf0320f648c/686bd837042f4-ga_criminal_alien_track_and_report_qtr_2_2025.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf (OCR) | `harris_2025_q3.pdf` | <https://cdn.myocv.com/ocvapps/a130931811/fileGalleries/67fe7306aa099bf0320f648c/68e3ebd7404e2-ga_criminal_alien_track_and_report_qtr_3_2025.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf (OCR) | `harris_2025_q4.pdf` | <https://cdn.myocv.com/ocvapps/a130931811/fileGalleries/67fe7306aa099bf0320f648c/695bee1f31376-ga_criminal_alien_track_and_report_qtr_4_2025.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf (OCR) | `harris_2026_q1.pdf` | <https://cdn.myocv.com/ocvapps/a130931811/fileGalleries/67fe7306aa099bf0320f648c/69cea16760955-criminal_alien_report_quarter_1_2026.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf (OCR) | `harris_2026_q2.pdf` | <https://cdn.myocv.com/ocvapps/a130931811/fileGalleries/67fe7306aa099bf0320f648c/6a4686a87afc9-immigration_qtr_2_report_2026.pdf> |

### Hart County

Facility as named in the filings: **Hartwel e oo HARTWELL POLICE DEPARTMENT**

Report index page(s): <https://hartwellga.gov/home/news/required-public-reporting-municipal-detention-facility>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | calendar_year_field / checkbox | pdf (OCR) | `hart_2026_q2.pdf` | <https://hartwellga.gov/sites/g/files/vyhlif6631/f/news/criminal_alien_track_and_report_quarter_2.pdf> |

### Heard County

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | filename / filename | pdf (OCR) | `heard_2025_q1.pdf` | <https://www.heardcosheriff.com/GATR%20Q1%202025.pdf> · <https://web.archive.org/web/20250521050608id_/https://heardcosheriff.com/GATR%20Q1%202025.pdf> |
| 2025 Q2 | filename / filename | pdf (OCR) | `heard_2025_q2.pdf` | <https://www.heardcosheriff.com/GATR%20Q2%202025.pdf> · <https://web.archive.org/web/20250809203039id_/https://heardcosheriff.com/GATR%20Q2%202025.pdf> |
| 2025 Q3 | filename / filename | pdf (OCR) | `heard_2025_q3.pdf` | <https://www.heardcosheriff.com/Jail_Division/GATR%20Q3%202025.pdf> · <https://web.archive.org/web/20251107130434id_/https://heardcosheriff.com/Jail_Division/GATR%20Q3%202025.pdf> |
| 2026 Q1 | filename / filename | pdf (OCR) | `heard_2026_q1.pdf` | <https://www.heardcosheriff.com/GATR%20Q1%202026.pdf> |
| 2026 Q2 | filename / filename | pdf (OCR) | `heard_2026_q2.pdf` | <https://www.heardcosheriff.com/Jail_Division/GATR%20Q2%202026.pdf> |

### Henry County

Report index page(s): <https://henrycountysheriffga.gov/immigration>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | date_range / date_range | pdf | `henry_2025_q1.pdf` | <https://henrycountysheriffga.gov/wp-content/uploads/2025/04/HCSO_QuarterlyImmigrationReport_01.1.25-3.30.25.pdf> |
| 2025 Q2 | date_range / date_range | pdf | `henry_2025_q2.pdf` | <https://henrycountysheriffga.gov/wp-content/uploads/2025/08/QuarterlyImmigrationReport_6.30.25.pdf> |
| 2025 Q3 | date_range / date_range | pdf | `henry_2025_q3.pdf` | <https://henrycountysheriffga.gov/wp-content/uploads/2026/01/HCSO_QuarterlyReport_Immigration_Jul-Sep2025.pdf> |

### Houston County

Report index page(s): <https://www.houstoncountyga.gov/government/detention-center.cms>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | filename / filename | pdf | `houston_2025_q1.pdf` | <https://www.houstoncountyga.gov/skins/userfiles/files/Quarterly%20Info%20for%20HB%201105.pdf> |
| 2025 Q2 | filename / filename | pdf | `houston_2025_q2.pdf` | <https://www.houstoncountyga.gov/skins/userfiles/files/Quarterly%20Info%20for%20HB%201105%20Q2%202025.pdf> |
| 2025 Q3 | filename / filename | pdf | `houston_2025_q3.pdf` | <https://www.houstoncountyga.gov/skins/userfiles/files/Quarterly%20Info%20for%20HB%201105Q3%202025.pdf> |
| 2025 Q4 | filename / filename | pdf | `houston_2025_q4.pdf` | <https://www.houstoncountyga.gov/skins/userfiles/files/Quarterly%20Info%20for%20HB%201105Q4%202025.pdf> |
| 2026 Q1 | filename / filename | pdf | `houston_2026_q1.pdf` | <https://www.houstoncountyga.gov/skins/userfiles/files/Quarterly%20Info%20for%20HB%201105Q12026.pdf> |
| 2026 Q2 | filename / filename | pdf | `houston_2026_q2.pdf` | <https://www.houstoncountyga.gov/skins/userfiles/files/Quarterly%20Info%20for%20HB%201105Q2%202026.pdf> |

### Irwin County

Report index page(s): <https://irwincountysheriff.org/georgia-criminal-alien-track-and-report-act>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | heading / heading | html | `irwin_2025_q1.html` | <https://irwincountysheriff.org/georgia-criminal-alien-track-and-report-act> |

### Jackson County

Facility as named in the filings: **JACKSON COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://www.jacksoncountysheriff.us/663/Georgia-Criminal-Alien-Track-and-Report->

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `jackson_2025_q1.pdf` | <https://www.jacksoncountysheriff.us/DocumentCenter/View/3229/Q1-GA-Criminal-Alien-Track-and-Report> |
| 2025 Q2 | calendar_year_field / filename | pdf (OCR) | `jackson_2025_q2.pdf` | <https://www.jacksoncountysheriff.us/DocumentCenter/View/3239> |

### Jasper County

Facility as named in the filings: **Jasper County Sheriff’s Office**

Report index page(s): <https://jaspercosheriff.com/georgia-criminal-alien-tracking-report>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `jasper_2025_q1.pdf` | <https://jaspercosheriff.com/wp-content/uploads/Quarterly-Jail-Report-Example-3.pdf> |
| 2025 Q2 | date_range / date_range | pdf (OCR) | `jasper_2025_q2.pdf` | <https://jaspercosheriff.com/wp-content/uploads/quarter2.pdf> |
| 2025 Q3 | date_range / date_range | pdf | `jasper_2025_q3.pdf` | <https://jaspercosheriff.com/wp-content/uploads/9-30-25-HB1105.pdf> |
| 2025 Q4 | date_range / date_range | pdf (OCR) | `jasper_2025_q4.pdf` | <https://jaspercosheriff.com/wp-content/uploads/Xerox-Scan_12312025100520.pdf> |

### Jeff Davis County

Facility as named in the filings: **page JEFF DAVIS COUNTY SHERIFF'S OFFICE**

Report index page(s): <https://jdsoga.com/post/georgia-criminal-alien-track-and-report-act-quarterly-jail-report-quarter-1-2026-january-february> · <https://jdsoga.com/post/georgia-criminal-alien-track-and-report-act-quarterly-jail-report-quarter-1-2026-january-february-1> · <https://jdsoga.com/post/georgia-criminal-alien-track-and-report-act-quarterly-jail-report-quarter-3-2025-july-august-sept>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q3 | spelled_out_heading / spelled_out_heading | html | `jeff_davis_2025_q3.html` | <https://jdsoga.com/post/georgia-criminal-alien-track-and-report-act-quarterly-jail-report-quarter-3-2025-july-august-sept> |
| 2025 Q4 | spelled_out_heading / spelled_out_heading | html | `jeff_davis_2025_q4.html` | <https://jdsoga.com/post/georgia-criminal-alien-track-and-report-act-quarterly-jail-report-quarter-4-2025-october-november> |
| 2026 Q1 | spelled_out_heading / spelled_out_heading | html | `jeff_davis_2026_q1.html` | <https://jdsoga.com/post/georgia-criminal-alien-track-and-report-act-quarterly-jail-report-quarter-1-2026-january-february> |
| 2026 Q2 | spelled_out_heading / spelled_out_heading | html | `jeff_davis_2026_q2.html` | <https://jdsoga.com/post/georgia-criminal-alien-track-and-report-act-quarterly-jail-report-quarter-1-2026-january-february-1> |

### Jefferson County

Facility as named in the filings: **JEFFERSON COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://www.jeffersoncountyga.gov/435/Georgia-Criminal-Alien-Track-and-Report->

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q2 | calendar_year_field / filename | pdf (OCR) | `jefferson_2025_q2.pdf` | <https://jeffersoncountyga.gov/DocumentCenter/View/1081/2025-2nd-Quarter> |
| 2025 Q3 | calendar_year_field / checkbox | pdf (OCR) | `jefferson_2025_q3.pdf` | <https://jeffersoncountyga.gov/DocumentCenter/View/972/2025-3rd-Quarter-Jail-Report> |
| 2025 Q4 | calendar_year_field / checkbox | pdf (OCR) | `jefferson_2025_q4.pdf` | <https://jeffersoncountyga.gov/DocumentCenter/View/999/2025-4th-Quarter-Jail-Report> |
| 2026 Q1 | calendar_year_field / checkbox | pdf (OCR) | `jefferson_2026_q1.pdf` | <https://jeffersoncountyga.gov/DocumentCenter/View/1034/2026-1st-Quarter-Jail-Report> |
| 2026 Q2 | calendar_year_field / checkbox | pdf (OCR) | `jefferson_2026_q2.pdf` | <https://jeffersoncountyga.gov/DocumentCenter/View/1080/2026-2ndf-Quarter-Report> |

### Johnson County

Facility as named in the filings: **JOHNSON COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://johnsonsheriff.org/2025-georgia-criminal-alien-track-and-report-act> · <https://johnsonsheriff.org/2026-georgia-criminal-alien-track-and-report-act>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | url_path / filename | pdf | `johnson_2025_q1.pdf` | <https://johnsonsheriff.org/wp-content/uploads/2025/04/Q1.pdf> |
| 2025 Q2 | calendar_year_field / filename | pdf | `johnson_2025_q2.pdf` | <https://johnsonsheriff.org/wp-content/uploads/2025/07/Quarterly-Jail-Report-june.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `johnson_2025_q3.pdf` | <https://johnsonsheriff.org/wp-content/uploads/2025/10/Quarterly-Jail-Report.pdf> |
| 2025 Q4 | calendar_year_field / filename | pdf (OCR) | `johnson_2025_q4.pdf` | <https://johnsonsheriff.org/wp-content/uploads/2026/01/q4-jail.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `johnson_2026_q1.pdf` | <https://johnsonsheriff.org/wp-content/uploads/2026/04/Quarterly-Jail-Report-Q1-2026.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `johnson_2026_q2.pdf` | <https://johnsonsheriff.org/wp-content/uploads/2026/07/Q2-Jail-Report2026.pdf> |

### Laurens County

Facility as named in the filings: **Laurens County Sheriff’s Office**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q2 | calendar_year_field / checkbox | pdf | `laurens_2025_q2.pdf` | <https://www.laurenscoga.org/DocumentCenter/View/6288/Quarterly-Jail-Report-2025-April-June> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `laurens_2026_q1.pdf` | <https://www.laurenscoga.org/DocumentCenter/View/6625/Quarterly-Jail-Report-January---March-2026> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `laurens_2026_q2.pdf` | <https://www.laurenscoga.org/DocumentCenter/View/6783/Quarterly-Jail-Report-April---June-2026> |

### Liberty County

Facility as named in the filings: **Liberty County Sheriff’s Office**

Report index page(s): <https://www.libertyso.org/public-information/ina2024-q4>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q4 | filename / filename | pdf | `liberty_2025_q4.pdf` | <https://libertyso.org/wp-content/uploads/2026/01/2025-Q4-Reporting.pdf> |

### Long County

Facility as named in the filings: **LONG COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://www.longcountyso.org/plugins/show_image.php?id=503>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q2 | calendar_year_field / checkbox | pdf (OCR) | `long_2025_q2.pdf` | <https://longcountyso.org/plugins/show_image.php?id=503> |

### Lowndes County

Facility as named in the filings: **Lowndes County Sheriff's Office**

Report index page(s): <https://sheriff.lowndescounty.com/default.asp?P=catra>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `lowndes_2025_q1.pdf` | <https://sheriff.lowndescounty.com/CATRA/CriminalAlienReport Q12025.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf | `lowndes_2025_q2.pdf` | <https://sheriff.lowndescounty.com/CATRA/CriminalAlienReport Q2 2025.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `lowndes_2025_q3.pdf` | <https://sheriff.lowndescounty.com/CATRA/CriminalAlienReport Q3 2025.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf | `lowndes_2025_q4.pdf` | <https://sheriff.lowndescounty.com/CATRA/CriminalAlienReport Q4 2025.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `lowndes_2026_q1.pdf` | <https://sheriff.lowndescounty.com/CATRA/CriminalAlienReport Q12026.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `lowndes_2026_q2.pdf` | <https://sheriff.lowndescounty.com/CATRA/CriminalAlienReport Q22026.pdf> |

### Lumpkin County

Facility as named in the filings: **Stacy Jarrard Lumpkin County Sheriff’s Office**

Report index page(s): <https://lumpkincounty.gov/708/House-Bill-1105>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `lumpkin_2025_q3.pdf` | <https://lumpkincounty.gov/DocumentCenter/View/4537/Quarter-3> |
| 2025 Q4 | calendar_year_field / filename | pdf (OCR) | `lumpkin_2025_q4.pdf` | <https://lumpkincounty.gov/DocumentCenter/View/4587/Quarter-4> |
| 2026 Q1 | calendar_year_field / filename | pdf (OCR) | `lumpkin_2026_q1.pdf` | <https://lumpkincounty.gov/DocumentCenter/View/4634/Quarter-1> |
| 2026 Q2 | calendar_year_field / filename | pdf (OCR) | `lumpkin_2026_q2.pdf` | <https://lumpkincounty.gov/DocumentCenter/View/5037/Quarter-2> |

### Madison County

Facility as named in the filings: **Madison County Sheriff's Office**

Report index page(s): <http://www.madisoncountysheriffga.org/Criminal-Alien-Tracking.html>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 (quarter unread) | date_range / unknown | pdf (OCR) | `madison_2024_q4.pdf` | <http://www.madisoncountysheriffga.org/JulytoDec-_2024.pdf> |
| 2025 Q1 | heading / heading | pdf (OCR) | `madison_2025_q1.pdf` | <http://www.madisoncountysheriffga.org/SKM_C25825033114060.pdf> |
| 2025 Q2 | date_range / date_range | pdf (OCR) | `madison_2025_q2.pdf` | <http://www.madisoncountysheriffga.org/SKM_C25825070112550.pdf> |
| 2025 Q3 | date_range / date_range | pdf (OCR) | `madison_2025_q3.pdf` | <http://www.madisoncountysheriffga.org/SKM_C250i25100214190.pdf> |
| 2025 Q4 | date_range / date_range | pdf (OCR) | `madison_2025_q4.pdf` | <http://madisoncountysheriffga.org/SKM_C250i26011216010.pdf> |
| 2026 Q1 | calendar_year_field / filename | pdf (OCR) | `madison_2026_q1.pdf` | <http://madisoncountysheriffga.org/SKM_C250i26040109010.pdf> |
| 2026 Q2 | calendar_year_field / filename | pdf (OCR) | `madison_2026_q2.pdf` | <http://madisoncountysheriffga.org/SKM_C250i26070913150.pdf> |

### Marion County

Facility as named in the filings: **Marion County Sheriff’s Office**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `marion_2025_q1.pdf` | <https://0201.nccdn.net/1_2/000/000/193/54a/doaa-5-13-25.pdf> |
| 2026 Q1 | calendar_year_field / filename | pdf (OCR) | `marion_2026_q1.pdf` | <https://0201.nccdn.net/4_2/000/000/023/130/jail-report-5-1-26.pdf> |

### McDuffie County

Facility as named in the filings: **McDuffie County Sheriffs Office**

Report index page(s): <https://mcduffiecountysheriff.com/jail-division.cfm>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q2 | heading / heading | html | `mcduffie_period_unknown.html` | <https://mcduffiecountysheriff.com/jail-division.cfm> |

### Monroe County

Facility as named in the filings: **MONROE COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://monroecosheriffga.us/detention>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q1 | calendar_year_field / checkbox | pdf | `monroe_2026_q1.pdf` | <https://monroecosheriffga.us/_files/ugd/c2d041_7e866e7dd3fb4ceb8bfa09c9e3e1c52f.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `monroe_2026_q2.pdf` | <https://monroecosheriffga.us/_files/ugd/c2d041_ab8e9a71d52a4addb025a49ac9a2d79e.pdf> |

### Morgan County

Facility as named in the filings: **Morgan County Sheriff’s Office**

Report index page(s): <https://www.morgancountyga.gov/513/HB1105>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `morgan_2025_q1.pdf` | <https://morgancountyga.gov/DocumentCenter/View/4512/Quarterly-Jail-Report-1st-quarter-2025> |
| 2025 Q2 | calendar_year_field / checkbox | pdf | `morgan_2025_q2.pdf` | <https://morgancountyga.gov/DocumentCenter/View/4631/Quarterly-Jail-Report-2nd-Quarter-2025> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `morgan_2025_q3.pdf` | <https://morgancountyga.gov/DocumentCenter/View/4734/Quarterly-Jail-Report-3rd-Quarter-2025> |
| 2025 Q4 | calendar_year_field / checkbox | pdf | `morgan_2025_q4.pdf` | <https://morgancountyga.gov/DocumentCenter/View/4962/Quarterly-Jail-Report-4th-Quarter-2025> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `morgan_2026_q1.pdf` | <https://morgancountyga.gov/DocumentCenter/View/5209/Quarterly-Jail-Report-1st-quarter-2026> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `morgan_2026_q2.pdf` | <https://morgancountyga.gov/DocumentCenter/View/5208/Quarterly-Jail-Report-2nd-Quarter-2026> |

### Murray County

Facility as named in the filings: **Murray County Sheriff’s Office Detention Center**

Report index page(s): <https://murraycountyga.org/635/Criminal-Alien-Tracking-and-Reporting>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | date_range / date_range | pdf | `murray_2025_q1.pdf` | <https://murraycountyga.org/DocumentCenter/View/2633/Criminal-Alien-Track-and-Reporting-Act-2025-qtr1> |
| 2025 Q2 | date_range / date_range | pdf | `murray_2025_q2.pdf` | <https://murraycountyga.org/DocumentCenter/View/2668/Criminal-Alien-Track-and-Reporting-Act-2024-qtr2> |
| 2025 Q3 | filename / filename | pdf | `murray_2025_q3.pdf` | <https://murraycountyga.org/DocumentCenter/View/2772/Criminal-Alien-Track-and-Reporting-Act-2024-qtr3> |
| 2025 Q4 | filename / filename | pdf | `murray_2025_q4.pdf` | <https://murraycountyga.org/DocumentCenter/View/2809/Criminal-Alien-Track-and-Reporting-Act-2024-qtr4> |
| 2026 Q1 | date_range / date_range | pdf | `murray_2026_q1.pdf` | <https://murraycountyga.org/DocumentCenter/View/2878/Criminal-Alien-Track-and-Reporting-Act-2024-qtr1-2026> |
| 2026 Q2 | date_range / date_range | pdf | `murray_2026_q2.pdf` | <https://murraycountyga.org/DocumentCenter/View/2917/Criminal-Alien-Track-and-Reporting-Act-2024-qtr2-2026> |

### Muscogee County

Facility as named in the filings: **MUSCOGEE COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://ccg.azurewebsites.us/sheriff/Georgia-Criminal-Alien-Track-and-Report-Act>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | filename / filename | image (OCR) | `muscogee_2026_q2.png` | <https://cdnresources.blob.core.usgovcloudapi.net/sheriff/resources/immigration/2026/MCSO-Q2-Immigration.png> |

### Newton County

Facility as named in the filings: **NEWTON COUNTY SHERIFF OFFICE**

Report index page(s): <https://www.newtonsheriffga.org/georgiaHouseBillQuarterlyReports>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `newton_2025_q1.pdf` | <https://public.content.myocv.com/media/de3101d2e6f2dd5a4b3d9c695bb0670e4e572fbe615c795d4010b4a20511f3f0> |
| 2026 Q2 | calendar_year_field / checkbox | docx | `newton_2026_q2.docx` | <https://public.content.myocv.com/media/93991c7cd01040b2a7c625d73756b3633f337013420f1e4f4f58275f138b4a78> |

### Oconee County

Facility as named in the filings: **with the Oconee County Sheriff’s Office**

Report index page(s): <https://www.oconeecountyga.gov/Archive/ViewFile/Item/2306>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | heading / heading | pdf | `oconee_2025_q1.pdf` | <https://oconeecountyga.gov/Archive/ViewFile/Item/2306> |

### Oglethorpe County

Facility as named in the filings: **OGLETHORPE COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://oglethorpesheriff.org/2025/03/12/2024-q4-hb1105> · <https://oglethorpesheriff.org/2025/12/22/2025-q3-hb1105>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 Q4 | calendar_year_field / filename | pdf (OCR) | `oglethorpe_2024_q4.pdf` | <https://oglethorpesheriff.org/wp-content/uploads/2025/03/2024-Q4-HB1105.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf | `oglethorpe_2025_q2.pdf` | <https://oglethorpesheriff.org/wp-content/uploads/2025/08/2025-Q2-HB1105.pdf> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `oglethorpe_2025_q3.pdf` | <https://oglethorpesheriff.org/wp-content/uploads/2025/12/2025-Q3-HB1105.pdf> |

### Paulding County

Report index page(s): <https://www.paulding.gov/1564/Georgia-Criminal-Alien-Track-and-Report->

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| multiple / unread | unknown / unknown | html | `paulding_period_unknown.html` | <https://www.paulding.gov/1564/Georgia-Criminal-Alien-Track-and-Report-> |

### Peach County

Facility as named in the filings: **Peach County Sheriff’s Office**

Report index page(s): <https://peachcountysheriff.com/gcat-report-act.cfm>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q4 | calendar_year_field / checkbox | pdf (OCR) | `peach_2025_q4.pdf` | <https://peachcountysheriff.com/documents/GCAT Reports/PCSO-Georgia-Criminal-Alien-Track-and-Report-Act---Quar-(1).pdf> |

### Pickens County

Report index page(s): <https://pickensgasheriff.com/alien-track-report>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `pickens_2025_q1.pdf` | <https://img1.wsimg.com/blobby/go/479b5668-b36e-44e1-9908-c79299803b4c/downloads/c1261f4f-eb30-472a-8fec-3840a96011c4/1st%20Quarter%202025%20Report.pdf?ver=1786643598730> |
| 2025 Q2 | calendar_year_field / filename | pdf (OCR) | `pickens_2025_q2.pdf` | <https://img1.wsimg.com/blobby/go/479b5668-b36e-44e1-9908-c79299803b4c/downloads/6a1c8725-fa12-44d6-bdbd-1f2a69468821/2nd%20quarter%20Jail%20Report%202025.pdf?ver=1786643598730> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `pickens_2025_q3.pdf` | <https://img1.wsimg.com/blobby/go/479b5668-b36e-44e1-9908-c79299803b4c/downloads/4a53c431-1322-43ce-939c-f13e84e31a0d/Q32025Criminal%20Alien%20Report.pdf?ver=1786643598730> |
| 2025 Q4 | calendar_year_field / filename | pdf (OCR) | `pickens_2025_q4.pdf` | <https://img1.wsimg.com/blobby/go/479b5668-b36e-44e1-9908-c79299803b4c/downloads/90260a7b-2124-4843-ba8b-ebfb8bc7676c/Q42025%20Criminal%20Alien%20Report.pdf?ver=1786643598730> |
| 2026 Q1 | calendar_year_field / filename | pdf (OCR) | `pickens_2026_q1.pdf` | <https://img1.wsimg.com/blobby/go/479b5668-b36e-44e1-9908-c79299803b4c/downloads/9423be32-7bd0-4796-bba3-9b4e8b42c9b1/1st%20Quarter%202026%20Alien%20Tracking%20Report.pdf?ver=1786643598753> |
| 2026 Q2 | calendar_year_field / filename | pdf (OCR) | `pickens_2026_q2.pdf` | <https://img1.wsimg.com/blobby/go/479b5668-b36e-44e1-9908-c79299803b4c/downloads/2a1ac095-1fca-4d33-be7a-e2100287430e/2nd%20quarter%202026%20Alien%20Tracking%20Report%20.pdf?ver=1786643598753> |

### Pike County

Facility as named in the filings: **Pike County Sheriff’s Office**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | pdf | `pike_2025_q1.pdf` | <https://www.pikecoga.com/uploads/1/3/3/6/133643513/quarterly_jail_report_1st_quarter.pdf> |
| 2025 Q3 | calendar_year_field / filename | pdf | `pike_2025_q3.pdf` | <https://www.pikecoga.com/uploads/1/3/3/6/133643513/quarterly_jail_report_3rd_quarter_2025.pdf> |
| 2025 Q4 | calendar_year_field / filename | pdf | `pike_2025_q4.pdf` | <https://www.pikecoga.com/uploads/1/3/3/6/133643513/quarterly_jail_report_4th_quarter_2025.pdf> |

### Pulaski County

Facility as named in the filings: **Pulaski County Sheriff’s Office**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `pulaski_2025_q1.pdf` | <https://hawkinsville-pulaski.org/wp-content/uploads/2025/02/Jail-report-Q1-2025.pdf> |

### Putnam County

Facility as named in the filings: **Putnam County Sheriff's Office**

Report index page(s): <http://putnamcountysheriff.org/sheriffs-message/putnam-criminal-alien-tracking-report>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | heading / heading | html | `putnam_2025_q1.html` | <http://putnamcountysheriff.org/sheriffs-message/putnam-criminal-alien-tracking-report> |

### Rabun County

Facility as named in the filings: **Rabun County Sheriff's Office**

Report index page(s): <https://rabuncountysheriff.org/jail-info>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `rabun_2025_q1.pdf` | <https://rabuncountysheriff.org/wp-content/uploads/2026/04/Georgia-Criminal-Alien-Track-and-Report-Act-Quarterly-Report.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf (OCR) | `rabun_2025_q2.pdf` | <https://rabuncountysheriff.org/wp-content/uploads/2026/04/Criminal-Alein-Track-and-Report-Act-2nd-quarterly-report.pdf> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `rabun_2025_q3.pdf` | <https://rabuncountysheriff.org/wp-content/uploads/2026/04/20251002103218625.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf (OCR) | `rabun_2026_q1.pdf` | <https://rabuncountysheriff.org/wp-content/uploads/2026/04/20260406115746814.pdf> |

### Richmond County

Facility as named in the filings: **RICHMOND COUNTY SHERIFF'S OFFICE**

Report index page(s): <https://richmondcountysheriffsoffice.com/criminal-alien-track-and-reporting.cfm>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | date_range / date_range | pdf | `richmond_2025_q1.pdf` | <https://richmondcountysheriffsoffice.com/documents/Quarterly Jail Report/2025-Quarter-1.pdf> |
| 2025 Q2 | date_range / date_range | pdf (OCR) | `richmond_2025_q2.pdf` | <https://richmondcountysheriffsoffice.com/documents/Quarterly Jail Report/2025-Q2-Jail-Report.pdf> |
| 2025 Q3 | date_range / date_range | pdf | `richmond_2025_q3.pdf` | <https://richmondcountysheriffsoffice.com/documents/Quarterly Jail Report/-2025-Q3-Jail-Report.pdf> · <https://www.richmondcountysheriffsoffice.com/documents/Quarterly%20Jail%20Report/-2025-Q3-Jail-Report.pdf> |
| 2025 Q4 | date_range / date_range | pdf | `richmond_2025_q4.pdf` | <https://richmondcountysheriffsoffice.com/documents/Quarterly Jail Report/2025-Q4-Jail-Report.pdf> |
| 2026 Q1 | date_range / date_range | pdf | `richmond_2026_q1.pdf` | <https://richmondcountysheriffsoffice.com/documents/Quarterly Jail Report/2026-Immigration-Quarter-1-Jan-Mar-Report-HB-1105.pdf> · <https://www.richmondcountysheriffsoffice.com/documents/quarterly%20jail%20report/2026-Immigration-Quarter-1-Jan-Mar-Report-HB-1105.pdf> |
| 2026 Q2 | date_range / date_range | pdf | `richmond_2026_q2.pdf` | <https://richmondcountysheriffsoffice.com/documents/Quarterly Jail Report/2026-Immigration-Quarter-2-Apr-Jun-Report-HB-1105.pdf> |

### Rockdale County

Facility as named in the filings: **Rockdale County Sheriff’s Office**

Report index page(s): <https://www.rockdalesheriff.com/gahb1105>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `rockdale_2025_q1.pdf` | <https://rockdalesheriff.com/wp-content/uploads/2025/10/HB1105-Q1-2025.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf | `rockdale_2025_q2.pdf` | <https://rockdalesheriff.com/wp-content/uploads/2025/08/HB1105-Q2-2025.pdf> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `rockdale_2025_q3.pdf` | <https://rockdalesheriff.com/wp-content/uploads/2025/10/Q3-2-25-HB1105.pdf> |
| 2025 Q4 | calendar_year_field / filename | pdf (OCR) | `rockdale_2025_q4.pdf` | <https://rockdalesheriff.com/wp-content/uploads/2026/01/HB1105-Q4-2025.pdf> |
| 2026 Q1 | filename / filename | pdf (OCR) | `rockdale_2026_q1.pdf` | <https://rockdalesheriff.com/wp-content/uploads/2026/04/HB-1105-Q1-2026.pdf> |
| 2026 Q2 | calendar_year_field / filename | pdf (OCR) | `rockdale_2026_q2.pdf` | <https://rockdalesheriff.com/wp-content/uploads/2026/07/HB1105-Q2-2026-1.pdf> |

### Spalding County

Facility as named in the filings: **Spalding County Sheriff’s Office**

Report index page(s): <https://spaldingsheriff.org/pages/Detention_Immigration_Report.html>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `spalding_2025_q1.pdf` | <https://spaldingsheriff.org/DOCUMENTS/Jail/IMMIGRATION_REPORTS/2025-Q1-Jail_Immigration_Report.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf | `spalding_2025_q2.pdf` | <https://spaldingsheriff.org/DOCUMENTS/Jail/IMMIGRATION_REPORTS/2025-Q2-Jail_Immigration_Report.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `spalding_2025_q3.pdf` | <https://spaldingsheriff.org/DOCUMENTS/Jail/IMMIGRATION_REPORTS/2025-Q3-Jail_Immigration_Report.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf | `spalding_2025_q4.pdf` | <https://spaldingsheriff.org/DOCUMENTS/Jail/IMMIGRATION_REPORTS/2025-Q4-Jail_Immigration_Report.pdf> |
| 2026 Q1 | calendar_year_field / checkbox | pdf | `spalding_2026_q1.pdf` | <https://spaldingsheriff.org/DOCUMENTS/Jail/IMMIGRATION_REPORTS/2026-Q1-Jail_Immigration_Report.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `spalding_2026_q2.pdf` | <https://spaldingsheriff.org/DOCUMENTS/Jail/IMMIGRATION_REPORTS/2026-Q2-Jail_Immigration_Report.pdf> |

### Stephens County

Facility as named in the filings: **Stephens County Sheriff’s Office**

Report index page(s): <https://stephenscountyga.gov/hb1105-quarterly-reports>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | filename / filename | pdf (OCR) | `stephens_2025_q1.pdf` | <https://stephenscountyga.gov/wp-content/uploads/2025/04/HB-1105-Q1-2025.pdf> |
| 2025 Q2 | filename / filename | pdf (OCR) | `stephens_2025_q2.pdf` | <https://stephenscountyga.gov/wp-content/uploads/2025/06/20250630_Office-of-the-Sheriff-Stephens-County-Georgia-Rusty-Fu.pdf> |
| 2025 Q3 | filename / filename | pdf (OCR) | `stephens_2025_q3.pdf` | <https://stephenscountyga.gov/wp-content/uploads/2025/09/3rd-Qtr-Report-July-Sept-2025.pdf> |
| 2025 Q4 | filename / filename | pdf (OCR) | `stephens_2025_q4.pdf` | <https://stephenscountyga.gov/wp-content/uploads/2026/01/HB-1105-4th-quarter-2025.pdf> |
| 2026 Q1 | filename / filename | pdf (OCR) | `stephens_2026_q1.pdf` | <https://stephenscountyga.gov/wp-content/uploads/2026/04/20260401_Office-of-the-Sheriff-Stephens-County-Georgia-Rusty-Fu.pdf> |
| 2026 Q2 | filename / filename | pdf (OCR) | `stephens_2026_q2.pdf` | <https://stephenscountyga.gov/wp-content/uploads/2026/07/20260701_Office-of-the-Sheriff-Stephens-County-Georgia.pdf> |

### Taylor County

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `taylor_2025_q1.pdf` | <https://taylorcountyga.com/departments-sheriffs-office_5_1623918100.pdf> |

### Tift County

Facility as named in the filings: **VW TIFT COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://www.tiftsheriff.org/plugins/show_image.php?id=1505>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | date_range / date_range | pdf (OCR) | `tift_2026_q2.pdf` | <https://tiftsheriff.org/plugins/show_image.php?id=1505> |

### Troup County

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `troup_2025_q1.pdf` | <http://troupcountysheriff.org/Content/Documents/2025/General/1st%20Quarte%20Jail%20Report%20for%201105.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf | `troup_2025_q4.pdf` | <http://troupcountysheriff.org/Content/Documents/2025/General/Quarterly%20Jail%20Report%20for%201105.pdf> |

### Twiggs County

Report index page(s): <https://twiggssheriff.org/open-records>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2026 Q2 | filename / filename | pdf | `twiggs_2026_q2.pdf` | <https://twiggssheriff.org/wp-content/uploads/Monthly-Immigration-report-April-2026-June-2026.pdf> |

### Union County

Facility as named in the filings: **Union County Sheriff’s office**

Report index page(s): <https://unioncountygasheriff.org/criminal-alien-track-reports.html>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q3 | calendar_year_field / heading | pdf | `union_2025_q3.pdf` | <https://unioncountygasheriff.org/uploads/1/3/1/1/131115700/2025_-_3rd_quarter__jul_-_sep_.pdf> |
| 2025 Q4 | calendar_year_field / heading | pdf (OCR) | `union_2025_q3_v2.pdf` | <https://unioncountygasheriff.org/uploads/1/3/1/1/131115700/2025_-_4th_quarter__oct_-_dec_.pdf> |
| 2026 Q1 | calendar_year_field / heading | pdf (OCR) | `union_2026_q1.pdf` | <https://unioncountygasheriff.org/uploads/1/3/1/1/131115700/2026_-_1st_quarter__jan_-_mar_.pdf> |

### Upson County

Facility as named in the filings: **Upson County Sheriff's Office**

Report index page(s): <https://www.upsoncountyga.org/Archive/37>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| multiple / unread | unknown / unknown | pdf (OCR) | `upson_2025_q2_v2.pdf` | <https://upsoncountyga.org/Archive/ViewFile/Item/52> · <https://upsoncountyga.org/ArchiveCenter/ViewFile/Item/52> |
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `upson_2025_q1.pdf` | <https://upsoncountyga.org/Archive/ViewFile/Item/49> |
| 2025 Q2 | calendar_year_field / filename | pdf (OCR) | `upson_2025_q2.pdf` | <https://upsoncountyga.org/Archive/ViewFile/Item/50> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `upson_2025_q3.pdf` | <https://upsoncountyga.org/Archive/ViewFile/Item/51> · <https://thomastonupsonrecreation.com/Archive/ViewFile/Item/51> |

### Walker County

Facility as named in the filings: **WALKER COUNTY SHERIFF OFFICE**

Report index page(s): <https://walkerso.com>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q4 | calendar_year_field / filename | pdf (OCR) | `walker_2025_q4.pdf` | <https://www.walkerso.com/docs/4thqtrreport.pdf> |
| 2026 Q2 | calendar_year_field / filename | pdf (OCR) | `walker_2026_q2.pdf` | <https://walkerso.com/docs/2ndqtr2026.pdf> |

### Walton County

Facility as named in the filings: **KEITH BROOKS WALTON COUNTY SHERIFF’S OFFICE**

Report index page(s): <https://waltonsheriff.com/jail>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf | `walton_2025_q1.pdf` | <https://waltonsheriff.com/s/Georgia-Criminal-Alien-Report-Q1-2025.pdf> |
| 2025 Q2 | calendar_year_field / checkbox | pdf | `walton_2025_q2.pdf` | <https://waltonsheriff.com/s/Georgia-Criminal-Alien-Track-and-Report-Q2-2025.pdf> |
| 2025 Q3 | calendar_year_field / checkbox | pdf | `walton_2025_q3.pdf` | <https://waltonsheriff.com/s/Georgia-Criminal-Alien-Track-and-Report-Q3-2025.pdf> |
| 2025 Q4 | calendar_year_field / checkbox | pdf | `walton_2025_q4.pdf` | <https://waltonsheriff.com/s/Georgia-Criminal-Alien-Track-and-Report-Q4-2025.pdf> |

### Ware County

Facility as named in the filings: **WARE COUNTY SHERIFF'S OFFICE**

Report index page(s): <https://waresheriff.com/HouseBill/index.html>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | date_range / date_range | pdf (OCR) | `ware_2025_q1.pdf` | <https://waresheriff.com/HouseBill/1quarter.pdf> |
| 2025 Q2 | calendar_year_field / filename | pdf (OCR) | `ware_2025_q2.pdf` | <https://waresheriff.com/HouseBill/2quarter.pdf> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `ware_2025_q3.pdf` | <https://waresheriff.com/HouseBill/3quarter.pdf> |
| 2025 Q4 | calendar_year_field / filename | pdf (OCR) | `ware_2025_q4.pdf` | <https://waresheriff.com/HouseBill/4quarter.pdf> |

### Washington County

Report index page(s): <https://www.washingtoncountyga.gov/266/Georgia-Quarterly-Jail-Report>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / checkbox | pdf (OCR) | `washington_2025_q1.pdf` | <https://washingtoncountyga.gov/DocumentCenter/View/529> |
| 2025 Q2 | calendar_year_field / checkbox | pdf (OCR) | `washington_2025_q2.pdf` | <https://washingtoncountyga.gov/DocumentCenter/View/531> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `washington_2025_q3.pdf` | <https://washingtoncountyga.gov/DocumentCenter/View/532> |
| 2025 Q4 | calendar_year_field / checkbox | pdf (OCR) | `washington_2025_q4.pdf` | <https://washingtoncountyga.gov/DocumentCenter/View/533> |
| 2026 Q1 | calendar_year_field / filename | pdf (OCR) | `washington_2026_q1.pdf` | <https://washingtoncountyga.gov/DocumentCenter/View/534> |
| 2026 Q2 | calendar_year_field / checkbox | pdf (OCR) | `washington_2026_q2.pdf` | <https://washingtoncountyga.gov/DocumentCenter/View/535> |

### Wayne County

Facility as named in the filings: **JGapne County Sheriffs Office**

Report index page(s): <https://www.wcsoga.com/criminal-alien-report.cfm>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `wayne_2025_q1.pdf` | <https://wcsoga.com/documents/Criminal Alien Reports/QUARTER-1.pdf> · <https://www.wcsoga.com/documents/Criminal%20Alien%20Reports/QUARTER-1.pdf> |
| 2025 Q2 | calendar_year_field / filename | pdf (OCR) | `wayne_2025_q2.pdf` | <https://wcsoga.com/documents/Criminal Alien Reports/QUARTER-2.pdf> · <https://www.wcsoga.com/documents/Criminal%20Alien%20Reports/QUARTER-2.pdf> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `wayne_2025_q3.pdf` | <https://www.wcsoga.com/userfiles/File/Q3-alien-report.pdf> · <https://wcsoga.com/documents/Criminal Alien Reports/Q3-alien-report.pdf> · <https://www.wcsoga.com/documents/Criminal%20Alien%20Reports/Q3-alien-report.pdf> |
| 2025 Q4 | calendar_year_field / filename | pdf (OCR) | `wayne_2025_q4.pdf` | <https://wcsoga.com/documents/Criminal Alien Reports/Q4-ALIEN-TRACK-AND-REPORT-ACT.pdf> · <https://www.wcsoga.com/documents/Criminal%20Alien%20Reports/Q4-ALIEN-TRACK-AND-REPORT-ACT.pdf> |
| 2026 Q2 | calendar_year_field / checkbox | pdf | `wayne_2026_q2.pdf` | <https://wcsoga.com/documents/Criminal Alien Reports/q2--criminal-alien-track-report.pdf> · <https://www.wcsoga.com/documents/Criminal%20Alien%20Reports/q2--criminal-alien-track-report.pdf> |

### White County

Facility as named in the filings: **White County Sheriff’s Office**

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 Q3 | filename / filename | pdf | `white_2024_q3.pdf` | <https://www.whitecountyga.gov/DocumentCenter/View/3296/2024-Q3> |
| 2025 Q1 | filename / filename | pdf | `white_2025_q1.pdf` | <https://www.whitecountyga.gov/DocumentCenter/View/3298/2025-Q1> |
| 2025 Q3 | filename / heading | pdf | `white_2025_q2.pdf` | <https://www.whitecountyga.gov/DocumentCenter/View/3299/2025-Q2> |

### Worth County

Facility as named in the filings: **Worth County Sheriff's Office**

Report index page(s): <https://worthcountysheriff.com>

| Period | Read from | Format | Bronze file | Source URL(s) |
|---|---|---|---|---|
| 2024 Q4 | calendar_year_field / filename | pdf (OCR) | `worth_2024_q4.pdf` | <https://worthcountysheriff.com/wp-content/uploads/2025/02/2024-Quarter-4-Criminal-Alien-Tracker.pdf> |
| 2025 Q1 | calendar_year_field / filename | pdf (OCR) | `worth_2025_q1.pdf` | <https://worthcountysheriff.com/wp-content/uploads/2026/01/2025-QTR-1-.pdf> |
| 2025 Q2 | calendar_year_field / filename | pdf (OCR) | `worth_2025_q2.pdf` | <https://worthcountysheriff.com/wp-content/uploads/2026/01/2025-QTR-2.pdf> |
| 2025 Q3 | calendar_year_field / filename | pdf (OCR) | `worth_2025_q3.pdf` | <https://worthcountysheriff.com/wp-content/uploads/2026/01/2025-QTR-3.pdf> |
| 2025 Q4 | calendar_year_field / filename | pdf (OCR) | `worth_2025_q4.pdf` | <https://worthcountysheriff.com/wp-content/uploads/2026/01/2025-QTR-4.pdf> |
| 2026 Q1 | calendar_year_field / filename | pdf (OCR) | `worth_2026_q1.pdf` | <https://worthcountysheriff.com/wp-content/uploads/2026/04/HB-1105-Report.pdf> |

## Known gaps and source defects

### Filings dated to a quarter that had not happened

Read as printed on the form. At the 2026-09-07 sweep, any period at or after 2026 Q3 was not a
completed quarter. In each case the signature date and the figures point
to an earlier quarter — the jurisdiction ticked the wrong box, or carried
a stale year field forward. **A transform must not take these at face
value.**

| County | Period as printed | Bronze file | Source |
|---|---|---|---|
| Coffee | 2026 Q4 | `coffee_2026_q4.pdf` | <https://coffeesheriffga.gov/s/QUARTER-4-ICE-JAIL-REPORT.pdf> |

### Stale or contradictory period labels

| County | Conflict | Bronze file | Source |
|---|---|---|---|
| Bartow | The current report is signed 2026-07-01 and linked as the July 2026 report, but its form says calendar year 2025 Q2. The register retains the printed period; it is likely a stale year field. | `bartow_2025_q2.xlsx` | <https://bartow.org/DocumentCenter/View/153> |
| Jackson | The live index labels this "2026 Second Quarter," but the linked form says 2025 Q2 and is signed in July 2025. The register retains the form's period. | `jackson_2025_q2.pdf` | <https://www.jacksoncountysheriff.us/DocumentCenter/View/3239> |

### Forms missing part of the statutory table

| Jurisdiction | Missing or altered field | Source |
|---|---|---|
| Chatham County | Its alternate four-row layout omits the count of LESC responses indicating an inmate is an illegal alien. | <https://cms.chathamcountyga.gov/api/assets/sheriffpublic/16c24296-f119-4fa3-a875-8e15855aee8b?download=0> |
| Glynn County | Its `Foreign National Statistical Report` gives booked, LESC inquiry, response and ICE-hold counts, but omits the count of responses indicating an inmate is an illegal alien and the compliance affidavit. | <https://content.glynncounty.org/sites/default/files/2026-07/2Q%202026%20Foreign%20National%20Stat%20Report.pdf> |
| Hartwell Municipal Jail | The first row counts only `Criminal Aliens Booked`, rather than all inmates booked, and the responses-received row is absent. | <https://hartwellga.gov/sites/g/files/vyhlif6631/f/news/criminal_alien_track_and_report_quarter_2.pdf> |

### Jurisdictions that publish something, but not the statutory table

| Jurisdiction | What is posted | Page |
|---|---|---|
| DeKalb County Sheriff | Every quarter's link resolves to a one-page **affidavit of compliance only** — § 42-4-16(a)(6) with none of (a)(1)–(5), so there are no numbers to collect. Worse, **one byte-identical file is linked under four different quarter headings**: 2026 Q1, 2025 Q4, 2025 Q3 and 2025 Q2 all point at `SKM_C751i25052910250.pdf`, served from two upload paths. | <https://dekalbsheriff.org/georgia-house-bill-1105> |

### Jurisdictions that block automated collection

| Jurisdiction | Behaviour | Page |
|---|---|---|
| Bryan County | Returns HTTP 403 to scripted clients **and** to a real headless browser; the page lists Q1–Q4 plus 2026 Q1–Q2. Collect by hand. | <https://www.bryancountyga.gov/government/departments-h-z/sheriff-s-office/house-bill-1105> |
| Berrien County Sheriff | The official HB 1105 page was indexed during the sweep, but the origin repeatedly timed out and exposed no recoverable artifact URL. | <https://berriencountysheriff.com/georgia-hb-1105-georgia-criminal-alien-track-and-report-act-of-2024> |
| Dougherty County | The official quarterly-report PDF returns HTTP 403 to scripted collection. | <https://www.dougherty.ga.us/files/assets/county/v/7/public-safety/documents/hb1105compliancequarterlyreport.pdf> |
| Montgomery County | Two official document endpoints, labelled 2025 Q1 and Q2, return HTTP 403 behind the county site's protection. | <https://www.montcoga.gov/media/3301> · <https://www.montcoga.gov/media/3306> |

### Formats other than a one-page PDF

| Form | Jurisdictions | Consequence |
|---|---|---|
| HTML report page (3 accumulate several quarters) | Catoosa, Crawford, Effingham, Floyd, Forsyth, Irwin, Jeff Davis, McDuffie, Paulding, Putnam | The page *is* the filing. Stored as saved HTML; multi-period pages must be split during ETL. |
| PDF bundling two quarterly forms | Burke, Decatur, Newton, Upson | Five files must each emit two reporting-period rows during ETL. |
| Microsoft Word | Newton | Stored as `.docx`. |
| Microsoft Excel | Bartow | Stored as `.xlsx`. |
| Standalone page image | Appling, Cook, Muscogee | Stored in its original image format; text is OCR. |
| Scanned image inside a PDF | 162 of the collected PDFs | Text is OCR, not extracted — see the `text_extraction` column. Figures must be verified against the page image before use. |
| Free-text affidavit rather than the five-row form | Barrow | Carries the same five numbers in prose, plus an annual total and countries of citizenship. |

### Municipal detention facilities file separately

§ 42-4-16 binds "a county jail **or municipal detention facility**".
Two municipal filings were found alongside the county-jail filings:

- **Hartwell Municipal Jail** (City of Hartwell, in Hart County):
  <https://hartwellga.gov/sites/g/files/vyhlif6631/f/news/criminal_alien_track_and_report_quarter_2.pdf>.
- **East Point Police Department** (City of East Point, in Fulton County):
  <https://eastpointga.gov/wp-content/uploads/2025/11/IMG_0735.pdf>.

Each is catalogued under its containing county. Hartwell's form departs
from the statute: the first row reads *Number of Criminal Aliens Booked*, not
total inmates booked, and it omits responses received altogether.

### Reported beyond what the statute requires

Several jurisdictions publish more than § 42-4-16(a)(1)–(6) asks for:
Cherokee adds total foreign-born inmates booked; Forsyth adds warrants
for removal; Gwinnett adds immigration status, offense categories and
home countries; Barrow adds countries of citizenship and how many people
ICE actually collected. These extras are **not** part of the statutory
minimum, are reported by only a handful of counties, and are excluded
from the gold dataset.

## Counties with no filing collected

68 of 159 counties. Absence here means this sweep found no
machine-retrievable filing — it is not a finding of non-compliance.

Bacon, Baker, Ben Hill, Berrien, Brantley, Brooks, Bryan, Bulloch, Butts, Calhoun, Charlton, Chattahoochee, Chattooga, Clay, Clayton, Clinch, Colquitt, Columbia, Crisp, DeKalb, Dodge, Dooly, Dougherty, Early, Echols, Emanuel, Evans, Franklin, Glascock, Grady, Jenkins, Jones, Lamar, Lanier, Lee, Lincoln, Macon, McIntosh, Meriwether, Miller, Mitchell, Montgomery, Pierce, Polk, Quitman, Randolph, Schley, Screven, Seminole, Stewart, Sumter, Talbot, Taliaferro, Tattnall, Telfair, Terrell, Thomas, Toombs, Towns, Treutlen, Turner, Warren, Webster, Wheeler, Whitfield, Wilcox, Wilkes, Wilkinson.

