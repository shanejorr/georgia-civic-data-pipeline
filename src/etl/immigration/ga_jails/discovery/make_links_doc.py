"""Generate docs/ga-quarterly-detainer-links.md from the bronze report index."""

from __future__ import annotations

import csv
import re
from collections import defaultdict

import polars as pl

from .paths import BRONZE, COUNTIES_PARQUET, REPO  # noqa: E402


def collected_date() -> str:
    """When the corpus was swept, read from the bronze `_provenance.md`.

    NOT `date.today()`. This register is regenerated whenever
    `report_index.csv` is corrected, and dating it "today" silently
    restates when the filings were collected - which is a property of the
    sweep, is quoted in the contract's limitations and the provenance doc,
    and does not change because a period was fixed.
    """
    text = (BRONZE / "_provenance.md").read_text()
    m = re.search(r"^\|\s*Retrieved\s*\|\s*(\d{4}-\d{2}-\d{2})", text, re.M)
    if not m:
        raise ValueError(
            "no `| Retrieved | YYYY-MM-DD` row in the bronze _provenance.md; "
            "the register cannot state a collection date it does not know"
        )
    return m.group(1)


OUT = REPO / "docs/ga-quarterly-detainer-links.md"

QUARTERS = [(y, q) for y in (2024, 2025, 2026) for q in (1, 2, 3, 4)]

DEKALB_NOTE = (
    "Every quarter's link resolves to a one-page **affidavit of compliance "
    "only** — § 42-4-16(a)(6) with none of (a)(1)–(5), so there are no numbers "
    "to collect. Worse, **one byte-identical file is linked under four "
    "different quarter headings**: 2026 Q1, 2025 Q4, 2025 Q3 and 2025 Q2 all "
    "point at `SKM_C751i25052910250.pdf`, served from two upload paths."
)


def main() -> None:
    collected = collected_date()
    rows = list(csv.DictReader((BRONZE / "report_index.csv").open()))
    all_counties = sorted(pl.read_parquet(COUNTIES_PARQUET)["county_name"].to_list())
    by_county: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_county[r["county_name"]].append(r)

    have = sorted(by_county)
    missing = [c for c in all_counties if c not in by_county]

    lines: list[str] = []
    w = lines.append

    w("# Georgia local quarterly detainer reports — source register")
    w("")
    w("Every § 42-4-16 quarterly jail report this project has located, with the")
    w("web address it was collected from and the facility that published it.")
    w("")
    w(
        "**What these are.** [O.C.G.A. § 42-4-16](https://law.justia.com/codes/georgia/title-42/chapter-4/article-1/section-42-4-16/),"
    )
    w("added by HB 1105 (the Georgia Criminal Alien Track and Report Act of 2024),")
    w("requires a supervisor at every Georgia county jail and municipal detention")
    w("facility to prepare and post a report, at least quarterly, on the local")
    w("jurisdiction's public website. It must state, for the quarter: inmates")
    w("booked; inquiries to the DHS Law Enforcement Support Center (LESC) about")
    w("foreign-born inmates; responses received; responses indicating an inmate is")
    w("an illegal alien; **immigration detainers issued by ICE**; and a sworn")
    w("affidavit of compliance. The reports are the only recurring, official,")
    w("facility-level, county-identifiable source of ICE detainer volume in Georgia.")
    w("")
    w("**Why this file exists.** There is no central repository, index, dataset or")
    w("API. Each jurisdiction posts to its own site, on its own schedule, in its")
    w("own format. This register is the acquisition record for the bronze topic")
    w("`immigration/ga_jails/quarterly_detainer_reports`: it is how a reader")
    w("verifies a published figure against the filing it came from, and how the")
    w("collection is re-run. It is generated from that topic's `report_index.csv`")
    w("— correct it there and regenerate, do not hand-edit.")
    w("")
    w(
        f"**Collected**: {collected}. "
        f"**Counties represented**: {len(have)} of Georgia's 159 counties. "
        f"**Reports**: {len(rows)}."
    )
    w("")
    w("---")
    w("")
    w("## Coverage")
    w("")
    w("Quarters held per county. `•` = a filing was collected for that quarter;")
    w("`—` = none found. A blank quarter is **not** proof the jurisdiction failed")
    w("to file: it may have posted somewhere this sweep did not reach. See")
    w("*Known gaps* below.")
    w("")
    w("A county whose row is all dashes still has filings: it publishes a single")
    w("artifact — usually an HTML page — carrying several quarters at once, which")
    w("cannot be placed in one cell. Those are counted under *Multi*.")
    w("")
    w(
        "| County | "
        + " | ".join(f"{y % 100}Q{q}" for y, q in QUARTERS)
        + " | Multi | Reports |"
    )
    w("|---|" + "---|" * (len(QUARTERS) + 2))
    for c in have:
        held = {
            (int(r["stated_year"]), int(r["stated_quarter"]))
            for r in by_county[c]
            if r["stated_year"] and r["stated_quarter"]
        }
        multi = sum(1 for r in by_county[c] if r["covers_multiple_periods"] == "yes")
        cells = " | ".join("•" if p in held else "—" for p in QUARTERS)
        w(f"| {c} | {cells} | {multi or ''} | {len(by_county[c])} |")
    w("")
    w("## Reports")
    w("")
    w("`Period` is the reporting period stated by the document or its first-party")
    w("source context, with the field used to resolve it. Where a jurisdiction's")
    w("own form is misdated, this register repeats the document's claim rather")
    w("than silently correcting it; discrepancies are listed under *Known gaps*.")
    w("")
    for c in have:
        recs = sorted(
            by_county[c],
            key=lambda r: (int(r["stated_year"] or 0), int(r["stated_quarter"] or 0)),
        )
        fac = next(
            (
                r["facility_name_in_report"]
                for r in recs
                if r["facility_name_in_report"]
            ),
            "",
        )
        pages = sorted(
            {r["found_on_page"] for r in recs if r["found_on_page"].startswith("http")}
        )
        w(f"### {c} County")
        w("")
        if fac:
            w(f"Facility as named in the filings: **{fac}**")
            w("")
        if pages:
            w("Report index page(s): " + " · ".join(f"<{p}>" for p in pages[:3]))
            w("")
        w("| Period | Read from | Format | Bronze file | Source URL(s) |")
        w("|---|---|---|---|---|")
        for r in recs:
            if r["stated_year"] and r["stated_quarter"]:
                period = f"{r['stated_year']} Q{r['stated_quarter']}"
            elif r["stated_year"]:
                period = f"{r['stated_year']} (quarter unread)"
            else:
                period = "multiple / unread"
            read = f"{r['year_source']} / {r['quarter_source']}"
            fmt = r["file_format"] + (" (OCR)" if r["text_extraction"] == "ocr" else "")
            urls = [r["source_url"]] + [
                url.strip() for url in r["alternate_urls"].split(" | ") if url.strip()
            ]
            sources = " · ".join(f"<{url}>" for url in urls)
            w(f"| {period} | {read} | {fmt} | `{r['file']}` | {sources} |")
        w("")

    w("## Known gaps and source defects")
    w("")
    w("### Filings dated to a quarter that had not happened")
    w("")
    w(
        "Read as printed on the form. At the 2026-09-07 sweep, "
        "any period at or after 2026 Q3 was not a"
    )
    w("completed quarter. In each case the signature date and the figures point")
    w("to an earlier quarter — the jurisdiction ticked the wrong box, or carried")
    w("a stale year field forward. **A transform must not take these at face")
    w("value.**")
    w("")
    w("| County | Period as printed | Bronze file | Source |")
    w("|---|---|---|---|")
    for r in sorted(rows, key=lambda r: r["county_name"]):
        y, q = r["stated_year"], r["stated_quarter"]
        if y and q and (int(y), int(q)) >= (2026, 3):
            w(
                f"| {r['county_name']} | {y} Q{q} | `{r['file']}` | "
                f"<{r['source_url']}> |"
            )
    w("")
    w("### Stale or contradictory period labels")
    w("")
    w("| County | Conflict | Bronze file | Source |")
    w("|---|---|---|---|")
    bartow = next(r for r in rows if r["source_url"].endswith("/View/153"))
    w(
        "| Bartow | The current report is signed 2026-07-01 and linked as the "
        "July 2026 report, but its form says calendar year 2025 Q2. The register "
        "retains the printed period; it is likely a stale year field. | "
        f"`{bartow['file']}` | <{bartow['source_url']}> |"
    )
    jackson = next(r for r in rows if r["source_url"].endswith("/View/3239"))
    w(
        '| Jackson | The live index labels this "2026 Second Quarter," but the '
        "linked form says 2025 Q2 and is signed in July 2025. The register retains "
        f"the form's period. | `{jackson['file']}` | <{jackson['source_url']}> |"
    )
    w("")
    w("### Forms missing part of the statutory table")
    w("")
    w("| Jurisdiction | Missing or altered field | Source |")
    w("|---|---|---|")
    w(
        "| Chatham County | Its alternate four-row layout omits the count of LESC "
        "responses indicating an inmate is an illegal alien. | "
        "<https://cms.chathamcountyga.gov/api/assets/sheriffpublic/"
        "16c24296-f119-4fa3-a875-8e15855aee8b?download=0> |"
    )
    w(
        "| Glynn County | Its `Foreign National Statistical Report` gives booked, "
        "LESC inquiry, response and ICE-hold counts, but omits the count of responses "
        "indicating an inmate is an illegal alien and the compliance affidavit. | "
        "<https://content.glynncounty.org/sites/default/files/2026-07/"
        "2Q%202026%20Foreign%20National%20Stat%20Report.pdf> |"
    )
    w(
        "| Hartwell Municipal Jail | The first row counts only `Criminal Aliens "
        "Booked`, rather than all inmates booked, and the responses-received row is "
        "absent. | <https://hartwellga.gov/sites/g/files/vyhlif6631/f/news/"
        "criminal_alien_track_and_report_quarter_2.pdf> |"
    )
    w("")
    w("### Jurisdictions that publish something, but not the statutory table")
    w("")
    w("| Jurisdiction | What is posted | Page |")
    w("|---|---|---|")
    w(
        "| DeKalb County Sheriff | " + DEKALB_NOTE + " | "
        "<https://dekalbsheriff.org/georgia-house-bill-1105> |"
    )
    w("")
    w("### Jurisdictions that block automated collection")
    w("")
    w("| Jurisdiction | Behaviour | Page |")
    w("|---|---|---|")
    w(
        "| Bryan County | Returns HTTP 403 to scripted clients **and** to a real "
        "headless browser; the page lists Q1–Q4 plus 2026 Q1–Q2. Collect by hand. | "
        "<https://www.bryancountyga.gov/government/departments-h-z"
        "/sheriff-s-office/house-bill-1105> |"
    )
    w(
        "| Berrien County Sheriff | The official HB 1105 page was indexed during "
        "the sweep, but the origin repeatedly timed out and exposed no recoverable "
        "artifact URL. | <https://berriencountysheriff.com/"
        "georgia-hb-1105-georgia-criminal-alien-track-and-report-act-of-2024> |"
    )
    w(
        "| Dougherty County | The official quarterly-report PDF returns HTTP 403 "
        "to scripted collection. | <https://www.dougherty.ga.us/files/assets/"
        "county/v/7/public-safety/documents/hb1105compliancequarterlyreport.pdf> |"
    )
    w(
        "| Montgomery County | Two official document endpoints, labelled 2025 Q1 "
        "and Q2, return HTTP 403 behind the county site's protection. | "
        "<https://www.montcoga.gov/media/3301> · "
        "<https://www.montcoga.gov/media/3306> |"
    )
    w("")
    w("### Formats other than a one-page PDF")
    w("")
    w("| Form | Jurisdictions | Consequence |")
    w("|---|---|---|")
    html_counties = sorted(
        {r["county_name"] for r in rows if r["file_format"] == "html"}
    )
    docx_counties = sorted(
        {r["county_name"] for r in rows if r["file_format"] == "docx"}
    )
    xlsx_counties = sorted(
        {r["county_name"] for r in rows if r["file_format"] == "xlsx"}
    )
    image_counties = sorted(
        {r["county_name"] for r in rows if r["file_format"] == "image"}
    )
    n_ocr_pdf = sum(
        1 for r in rows if r["file_format"] == "pdf" and r["text_extraction"] == "ocr"
    )
    w(
        "| HTML report page (3 accumulate several quarters) | "
        + ", ".join(html_counties)
        + " | The page *is* the "
        "filing. Stored as saved HTML; multi-period pages must be split during ETL. |"
    )
    w(
        "| PDF bundling two quarterly forms | Burke, Decatur, Newton, Upson | "
        "Five files must each emit two reporting-period rows during ETL. |"
    )
    w("| Microsoft Word | " + ", ".join(docx_counties) + " | Stored as `.docx`. |")
    w("| Microsoft Excel | " + ", ".join(xlsx_counties) + " | Stored as `.xlsx`. |")
    w(
        "| Standalone page image | "
        + ", ".join(image_counties)
        + " | Stored in its original image format; text is OCR. |"
    )
    w(
        "| Scanned image inside a PDF | "
        f"{n_ocr_pdf} of the collected PDFs | Text is OCR, "
        "not extracted — see the `text_extraction` column. Figures must be "
        "verified against the page image before use. |"
    )
    w(
        "| Free-text affidavit rather than the five-row form | Barrow | Carries "
        "the same five numbers in prose, plus an annual total and countries of "
        "citizenship. |"
    )
    w("")
    w("### Municipal detention facilities file separately")
    w("")
    w('§ 42-4-16 binds "a county jail **or municipal detention facility**".')
    w("Two municipal filings were found alongside the county-jail filings:")
    w("")
    w("- **Hartwell Municipal Jail** (City of Hartwell, in Hart County):")
    w(
        "  <https://hartwellga.gov/sites/g/files/vyhlif6631/f/news/"
        "criminal_alien_track_and_report_quarter_2.pdf>."
    )
    w("- **East Point Police Department** (City of East Point, in Fulton County):")
    w("  <https://eastpointga.gov/wp-content/uploads/2025/11/IMG_0735.pdf>.")
    w("")
    w("Each is catalogued under its containing county. Hartwell's form departs")
    w("from the statute: the first row reads *Number of Criminal Aliens Booked*, not")
    w("total inmates booked, and it omits responses received altogether.")
    w("")
    w("### Reported beyond what the statute requires")
    w("")
    w("Several jurisdictions publish more than § 42-4-16(a)(1)–(6) asks for:")
    w("Cherokee adds total foreign-born inmates booked; Forsyth adds warrants")
    w("for removal; Gwinnett adds immigration status, offense categories and")
    w("home countries; Barrow adds countries of citizenship and how many people")
    w("ICE actually collected. These extras are **not** part of the statutory")
    w("minimum, are reported by only a handful of counties, and are excluded")
    w("from the gold dataset.")
    w("")
    w("## Counties with no filing collected")
    w("")
    w(f"{len(missing)} of 159 counties. Absence here means this sweep found no")
    w("machine-retrievable filing — it is not a finding of non-compliance.")
    w("")
    w(", ".join(missing) + ".")
    w("")
    OUT.write_text("\n".join(lines) + "\n")
    print(
        f"wrote {OUT} ({len(lines)} lines, {len(rows)} reports, {len(have)} counties)"
    )


if __name__ == "__main__":
    main()
