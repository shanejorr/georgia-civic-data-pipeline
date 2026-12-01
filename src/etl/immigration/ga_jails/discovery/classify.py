"""Stage 4 — decide which harvested documents are § 42-4-16 quarterly filings,
and read the facility / calendar year / quarter off each one.

Year and quarter are resolved *independently*, each from the strongest source
available. They routinely come from different places: a flattened PDF form
prints "Calendar Year: 2025" but loses its checkbox glyph, so the quarter
survives only in the filename. Resolving the pair from a single source, as an
earlier version did, silently took the WordPress upload-path year
(.../uploads/2026/02/...Q4-2025.pdf) over the year printed on the form.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).parent

# --- what makes a document a filing ------------------------------------------
# The statute's five rows. Three formats are in the wild: the fill-in form
# ("Number of Inmates Booked"), a jail-management-system printout ("Total number
# of inmates booked during the date range"), and a free-text affidavit (Barrow:
# a bulleted "Inquires / Responses / Detainers" list). The patterns are loose on
# purpose — the statute anchor below is what keeps precision.
ROW_PATTERNS = {
    "booked": re.compile(r"\bbook(?:ed|ings?)\b", re.I),
    "inquiries": re.compile(r"\binquir\w+", re.I),
    "responses": re.compile(r"\brespons\w+|answered\s+LESC", re.I),
    "illegal": re.compile(r"illegal\s+alien|unlawfully\s+present", re.I),
    "detainers": re.compile(r"\bdetainer\w*|holds?\s+placed\s+by\s+ICE", re.I),
}
# Anchors the document to this reporting duty rather than to immigration
# generally (a use-of-force policy mentioning detainers must not qualify).
STATUTE = re.compile(
    r"(\bH\.?B\.?\s*1105\b|house\s+bill\s+1105|42\s*-\s*4\s*-\s*(?:14|16)|"
    r"criminal\s+alien\s+track|foreign\s+national\s+statistical\s+report)",
    re.I,
)
# The enrolled bill, the code section, and legislative analyses use the same
# vocabulary as a filing; these phrases mark a document *about* the law.
NOT_A_FILING = re.compile(
    r"(A\s+BILL\s+TO\s+BE\s+ENTITLED|AS\s+PASSED\s+HOUSE\s+AND\s+SENATE|"
    r"BE\s+IT\s+ENACTED\s+BY\s+THE\s+GENERAL\s+ASSEMBLY|LEGISLATIVE\s+COUNSEL|"
    r"\bLC\s+\d+\s+\d{4}\b)",
    re.I,
)


# --- which jurisdiction filed it --------------------------------------------
# Attribution must come from the document, not from how it was found. The
# per-county web search returns the same handful of well-indexed pages for
# every county queried, so a discovery-path attribution silently labelled
# Fulton's filings "Bacon". The filing names its own agency in its header;
# that is the only trustworthy signal, with the publishing hostname second.

import polars as pl  # noqa: E402

from .paths import COUNTIES_PARQUET  # noqa: E402

COUNTIES = sorted(pl.read_parquet(COUNTIES_PARQUET)["county_name"].to_list())
# Consolidated city-county governments file under a name the county list does
# not contain.
CONSOLIDATED = {
    "athens-clarke": "Clarke",
    "athens clarke": "Clarke",
    "augusta-richmond": "Richmond",
    "augusta richmond": "Richmond",
    "macon-bibb": "Bibb",
    "macon bibb": "Bibb",
    "columbus consolidated": "Muscogee",
    "muscogee": "Muscogee",
    "georgetown-quitman": "Quitman",
    "cusseta-chattahoochee": "Chattahoochee",
    "webster county": "Webster",
    # Municipal detention facilities report under the containing county in
    # the coverage grid; the facility name remains distinct in report_index.
    "east point": "Fulton",
}
_COUNTY_RE = {c: re.compile(rf"\b{re.escape(c)}\s+county\b", re.I) for c in COUNTIES}


def county_from_text(text: str) -> str | None:
    """The agency named in the filing's header wins."""
    head = text[:2500]
    low = head.lower()
    for key, county in CONSOLIDATED.items():
        if key in low:
            return county
    hits = [c for c, rx in _COUNTY_RE.items() if rx.search(head)]
    if len(hits) == 1:
        return hits[0]
    if hits:
        # Several county names in the header (a mailing address, a neighbouring
        # jurisdiction). Prefer the one bound to the agency itself.
        for c in hits:
            if re.search(
                rf"\b{re.escape(c)}\s+county\s+"
                r"(sheriff|jail|detention|correctional|board)",
                head,
                re.I,
            ):
                return c
        return hits[0]
    return None


# Stage 1 found each county's domains by searching for that county by name, so
# its host->county map is a sound third opinion when a scan is too poor for the
# header to be read (Wayne's OCR renders "Wayne County" as "JGapne County").
_DOMAIN_MAP: dict[str, str] = {}
_dm = Path(__file__).parent / "county_domains.json"
if _dm.exists():
    for _county, _hosts in json.loads(_dm.read_text()).items():
        for _h in _hosts:
            _DOMAIN_MAP.setdefault(_h, _county)

# Publishers that write *about* the duty rather than discharging it. Their
# documents quote the statute verbatim and would otherwise classify as filings.
NOT_A_JAIL = re.compile(
    r"(audits2?\.ga\.gov|legis\.ga\.gov|gdc\.georgia\.gov|glahr\.org|galeo\.org|"
    r"gbpi\.org|georgiarecorder|gpb\.org|11alive|fox5|wsbtv|ajc\.com|"
    r"theblacksheartimes|hineslaw|hopeimmigration|advancingjustice|"
    r"georgiasheriffs\.org|facebook\.com|youtube\.com|projectsouth\.org|"
    r"aclu|splcenter|law\.uga\.edu)",
    re.I,
)


# Hostnames that a substring match reads wrong, or that name no county at all.
HOST_OVERRIDES = {
    # Wayne County Sheriff's Office; its scans OCR too poorly to read the header
    "wcsoga.com": "Wayne",
    # Thomaston is the seat of UPSON county — "thomaston" contains "Thomas"
    "thomastonupsonrecreation.com": "Upson",
    "fcsoga.org": "Fulton",
    "accgov.com": "Clarke",
    "jdsoga.com": "Jeff Davis",
    "content.glynncounty.org": "Glynn",
}

# Generic CDN hosts cannot identify a county, but the official report index a
# document came from can. Keep these explicit: search-path attribution itself
# is not trusted because semantic search routinely returns the wrong county.
INDEX_PAGE_COUNTIES = {
    "https://cookcogasheriff.com/georgia-hb1105": "Cook",
    "https://greeneso.org/resources": "Greene",
    "https://greeneso.qscend.com/resources.html": "Greene",
    "https://pickensgasheriff.com/alien-track-report": "Pickens",
    "https://www.harriscountysheriff.org/criminalalienreport": "Harris",
}


def county_from_index_page(page: str | None) -> str | None:
    if not page:
        return None
    return INDEX_PAGE_COUNTIES.get(page.split("#", 1)[0].rstrip("/").lower())


def county_from_host(host: str | None) -> str | None:
    if not host:
        return None
    if host in HOST_OVERRIDES:
        return HOST_OVERRIDES[host]
    h = re.sub(r"[^a-z]", "", host.lower())
    hits = [c for c in COUNTIES if re.sub(r"[^a-z]", "", c.lower()) in h]
    return max(hits, key=len) if hits else None


QUARTER_MONTHS = {1: (1, 3), 2: (4, 6), 3: (7, 9), 4: (10, 12)}
MONTH_TO_Q = {m: q for q, (a, b) in QUARTER_MONTHS.items() for m in range(a, b + 1)}
CHECK = r"[xX☒☑■●✔✓►⬛&]"
MONTHS = (
    "january february march april may june july august september "
    "october november december"
).split()
ABBR = "jan feb mar apr may jun jul aug sep oct nov dec".split()
NAMED_Q = re.compile(
    r"(?:\b(1st|first|2nd|second|3rd|third|4th|fourth)[\s\-_\.]*(?:qtr|quarter)"
    r"|\b(?:qtr|quarter)[\s\-_\.]*([1-4])\b|\bq[\s\-_\.]?([1-4])\b|\b([1-4])q\b"
    # Pickens names two files Q32025... / Q42025... with no separator.
    r"|(?<![A-Za-z0-9])q([1-4])(?=20\d\d)"
    # Bibb uses the inverse compact form: 2Q2026.
    r"|(?<![A-Za-z0-9])([1-4])q(?=20\d\d)"
    # Ware names its files "3quarter.pdf" / "4quarter.pdf" — no separator at all
    r"|\b([1-4])(?:st|nd|rd|th)?\s*(?:qtr|quarter))",
    re.I,
)
ORD = {
    "1st": 1,
    "first": 1,
    "2nd": 2,
    "second": 2,
    "3rd": 3,
    "third": 3,
    "4th": 4,
    "fourth": 4,
}


def classify(text: str) -> dict:
    hits = [k for k, rx in ROW_PATTERNS.items() if rx.search(text)]
    narrow_alternate = bool(
        re.search(r"foreign\s+national\s+statistical\s+report", text, re.I)
        and "booked" in hits
    )
    return {
        "rows_matched": hits,
        "has_statute": bool(STATUTE.search(text)),
        "looks_like_bill": bool(NOT_A_FILING.search(text)),
        "is_filing": bool(STATUTE.search(text))
        and (len(hits) >= 3 or narrow_alternate)
        and not NOT_A_FILING.search(text),
    }


def _place_range(y1: int, m1: int, d1: int, y2: int, m2: int, d2: int):
    """Place a printed reporting window on the quarter it actually covers.

    By the window's **midpoint**, because both endpoints lie, in opposite
    directions:

    * Bartow and Cherokee write their quarters half-open — `July 1, 2024
      through October 1, 2024` is Q3, but the end date is already in Q4.
    * Gwinnett's windows are offset from the calendar entirely — `March 31,
      2025, through June 28, 2025` is Q2, but the start date is still in Q1.

    An earlier version of this function read the END month, which is right for
    Gwinnett and wrong for everyone else: it walked Bartow's and Cherokee's
    whole series forward one quarter and put 27 filings under the wrong
    heading in the published source register. The midpoint is right for all
    three, and for the ordinary `04/01/2026 to 06/30/2026` case.
    """
    try:
        start = date(y1, m1, min(max(d1, 1), 28))
        end = date(y2, m2, min(max(d2, 1), 28))
    except ValueError:
        return None
    if end < start:
        return None
    middle = start + (end - start) / 2
    return middle.year, MONTH_TO_Q[middle.month]


def _date_range(text: str):
    """A printed range pins year and quarter together and outranks everything."""
    m = re.search(
        r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})\s*(?:to|through|-|–)\s*"
        r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})",
        text,
        re.I,
    )
    if m:
        m1, d1, y1, m2, d2, y2 = (int(x) for x in m.groups())
        if 1 <= m1 <= 12 and 1 <= m2 <= 12:
            placed = _place_range(y1, m1, d1, y2, m2, d2)
            if placed:
                return placed
    m = re.search(
        # Separators are whatever the typist used: "January 1 , 2026",
        # "March 31.2026", "January 1,2025". Keep them loose.
        r"(?:from|form)\s+([A-Z][a-z]+)\s*(\d{1,2})\s*[.,]?\s*(20\d\d)?\s*[.,]?\s*"
        r"(?:to|through|-|–)\s*([A-Z][a-z]+)\s*(\d{1,2})\s*[.,]?\s*(20\d\d)",
        text,
        re.I,
    )
    if m:
        start_name, start_day, start_year, end_name, end_day, end_year = m.groups()

        def _month(name):
            return next(
                (
                    i + 1
                    for i, mo in enumerate(MONTHS)
                    if name.lower().startswith(mo[:3])
                ),
                None,
            )

        start_month, end_month = _month(start_name), _month(end_name)
        if start_month and end_month:
            # The start year is often omitted ("from January 1 through March
            # 31, 2026"); it is the end year, unless the window wraps a year
            # boundary, which only a start month later than the end month can.
            y2 = int(end_year)
            y1 = (
                int(start_year)
                if start_year
                else (y2 - 1 if start_month > end_month else y2)
            )
            placed = _place_range(
                y1, start_month, int(start_day), y2, end_month, int(end_day)
            )
            if placed:
                return placed

    # "(OCT-DEC 2025)" / "October - December 2025"
    for i, a in enumerate(ABBR):
        for j, b in enumerate(ABBR):
            if MONTH_TO_Q[i + 1] != MONTH_TO_Q[j + 1] or i >= j:
                continue
            m = re.search(
                rf"\b{a}\w*\s*(?:-|–|to|through|,|&|and)\s*{b}\w*[\s,]*(20\d\d)",
                text,
                re.I,
            )
            if m:
                return int(m.group(1)), MONTH_TO_Q[i + 1]
    return None


def _year_from_text(text: str):
    m = re.search(r"calendar\s+year\s*[:\-]?\s*(20\d\d)", text, re.I)
    return int(m.group(1)) if m else None


def _quarter_from_checkbox(text: str):
    ampersand_checked = set()
    for line in text.splitlines():
        mq = re.search(r"quarter\s*([1-4])\b", line, re.I)
        if mq and re.search(r"&[A-Za-z]?[\]\)]?\s*$", line[: mq.start()]):
            ampersand_checked.add(int(mq.group(1)))
    if len(ampersand_checked) == 1:
        return ampersand_checked.pop()

    checked = set()
    for line in text.splitlines():
        mq = re.search(r"quarter\s*([1-4])\b", line, re.I)
        if not mq:
            continue
        before = line[: mq.start()]
        if (
            re.search(CHECK + r"\s*$", before)
            or re.search(r"^\s*" + CHECK + r"\s", line)
            or re.search(r"(?:[xX&])[A-Za-z]?[\]\)]?\s*$", before)
        ):
            checked.add(int(mq.group(1)))
    return checked.pop() if len(checked) == 1 else None


def _quarter_from_blob(blob: str):
    matches = []
    for m in NAMED_Q.finditer(blob):
        matches.append(
            ORD.get((m.group(1) or "").lower())
            or int(next(group for group in m.groups()[1:] if group))
        )
    if len(set(matches)) == 1:
        return matches[0]
    names = {
        MONTH_TO_Q[i + 1]
        for i, mo in enumerate(MONTHS)
        if re.search(rf"\b{mo}\b", blob, re.I)
    }
    if len(names) == 1:
        return names.pop()
    return None


def _year_from_blob(blob: str):
    ys = [int(y) for y in re.findall(r"\b(20\d\d)\b", blob) if 2024 <= int(y) <= 2030]
    return max(ys) if ys else None


def filename_blob(url: str, label: str) -> str:
    """Label plus the final path segment — the parts an author chose. The
    WordPress /uploads/YYYY/MM/ prefix is the *upload* date and is excluded."""
    seg = unquote(urlparse(url).path.rsplit("/", 1)[-1])
    return f"{label or ''} {seg}"


def resolve(text: str, url: str, label: str) -> dict:
    head = "\n".join(text.splitlines()[:15])
    fname = filename_blob(url, label)
    year = quarter = None
    ysrc = qsrc = "unknown"

    dr = _date_range(head) or _date_range(text[:4000])
    if dr:
        year, quarter = dr
        ysrc = qsrc = "date_range"

    # A spelled-out heading — "Quarter 2 2026 (April, May, June)" — states both
    # halves unambiguously and outranks the filename, which jurisdictions get
    # wrong: Jeff Davis published its Q2 2026 figures at a URL still ending
    # `quarter-1-2026-january-february-march-1`, having duplicated the Q1 post
    # and edited only the body. The standard form's checkbox labels print the
    # months without a year, so they cannot match this.
    if year is None or quarter is None:
        m = re.search(
            r"quarter\s*([1-4])\s*(20\d\d)\s*\(\s*"
            r"(january|april|july|october)",
            text,
            re.I,
        )
        if m:
            year, quarter = int(m.group(2)), int(m.group(1))
            ysrc = qsrc = "spelled_out_heading"

    if year is None:
        y = _year_from_text(text)
        if y:
            year, ysrc = y, "calendar_year_field"
    if year is None:
        y = _year_from_blob(fname)
        if y:
            year, ysrc = y, "filename"
    if year is None:
        y = _year_from_blob(head)
        if y:
            year, ysrc = y, "heading"
    if year is None:
        y = _year_from_blob(unquote(url))
        if y:
            year, ysrc = y, "url_path"

    if quarter is None:
        # On a PDF that bundles two forms, the artifact-level period is the
        # first displayed form. Checking the header first preserves that
        # convention; the whole-document fallback handles letterhead-heavy
        # one-period forms whose checkbox falls below the first 15 lines.
        q = _quarter_from_checkbox(head) or _quarter_from_checkbox(text)
        if q:
            quarter, qsrc = q, "checkbox"
    if quarter is None:
        q = _quarter_from_blob(fname)
        if q:
            quarter, qsrc = q, "filename"
    if quarter is None:
        q = _quarter_from_blob(head)
        if q:
            quarter, qsrc = q, "heading"
    # Some jurisdictions publish one artifact covering several quarters: an
    # HTML page that accumulates every quarter's table (Forsyth, Paulding).
    # Counting *quarter words* cannot detect this — the standard form prints all
    # four as checkbox labels, so every ordinary filing names Q1 through Q4.
    # Counting the statutory row label counts data blocks, which is the thing.
    data_blocks = len(re.findall(r"inmates?\s+booked", text, re.I))
    return {
        "year": year,
        "quarter": quarter,
        "year_source": ysrc,
        "quarter_source": qsrc,
        "data_blocks": data_blocks,
        "covers_multiple_quarters": data_blocks > 1,
    }


FACILITY = re.compile(
    r"((?:[A-Z][\w'’\-\.]*\s+){1,4}"
    r"(?:Sheriff'?’?s?\s+Office|Sheriff'?’?s?\s+Department|Detention\s+Cent(?:er|re)|"
    r"Correctional\s+Institution|Police\s+Department|County\s+Jail))",
    re.I,
)


def facility(text: str):
    head = "\n".join(text.splitlines()[:15])
    m = FACILITY.search(head)
    if not m:
        return None
    value = re.sub(r"\s+", " ", m.group(1)).strip()
    if "supervisory role at a county jail" in value.lower():
        return None
    value = re.sub(r"^Sheet\d+\s+", "", value, flags=re.I)
    value = re.sub(r"^EAST\s+(?=East Point Police Department$)", "", value)
    value = re.sub(
        r"^nd Quarter\s+(?=Glynn County Sheriff's Office$)", "", value, flags=re.I
    )
    return value


if __name__ == "__main__":
    rows = [
        json.loads(line)
        for line in Path(sys.argv[1]).read_text().splitlines()
        if line.strip()
    ]
    out = []
    for r in rows:
        tp = r.get("text_path")
        if not tp or not Path(tp).exists():
            continue
        text = Path(tp).read_text()
        rec = {
            k: r.get(k)
            for k in (
                "url",
                "final_url",
                "label",
                "from",
                "host",
                "county",
                "sha256",
                "path",
                "text_path",
                "kind",
                "bytes",
                "text_method",
                "text_len",
                "alternate_urls",
            )
        }
        rec.update(classify(text))
        from_text = county_from_text(text)
        from_host = county_from_host(r.get("host"))
        from_index = county_from_index_page(r.get("from"))
        from_original = next(
            (
                county_from_host(urlparse(url).netloc.lower().removeprefix("www."))
                for url in (r.get("alternate_urls") or [])
                if county_from_host(urlparse(url).netloc.lower().removeprefix("www."))
            ),
            None,
        )
        rec["county_from_text"] = from_text
        rec["county_from_host"] = from_host
        rec["county_from_discovery"] = r.get("county")
        from_domain = _DOMAIN_MAP.get(r.get("host") or "")
        rec["county_from_domain_map"] = from_domain
        rec["county_from_index_page"] = from_index
        rec["county_from_original_url"] = from_original
        rec["county"] = (
            from_text or from_host or from_domain or from_index or from_original or None
        )
        rec["county_source"] = (
            "report_text"
            if from_text
            else "hostname"
            if from_host
            else "county_domain_map"
            if from_domain
            else "index_page"
            if from_index
            else "original_url"
            if from_original
            else "unresolved"
        )
        if NOT_A_JAIL.search(r.get("host") or ""):
            rec["is_filing"] = False
            rec["excluded_reason"] = "publisher is not a jail or sheriff"
        # CivicPlus and similar document centers put the human-readable
        # year/quarter only in the redirect target (the discovered URL may be
        # an opaque `/View/532`).  Checkbox/date-range evidence still wins in
        # `resolve`; the final URL supplies the filename fallback when OCR has
        # lost the selected box.
        period_url = r.get("final_url") or r["url"]
        rec.update(resolve(text, period_url, r.get("label") or ""))
        # These two official filenames/index labels are clearer than their OCR:
        # each empty Q3 box becomes `CX)` while the selected Q4 box loses its
        # recognizable glyph.
        if r["url"] in {
            "https://johnsonsheriff.org/wp-content/uploads/2026/01/q4-jail.pdf",
            "https://oglethorpesheriff.org/wp-content/uploads/2025/03/2024-Q4-HB1105.pdf",
        }:
            rec.update(
                year=2025 if "johnsonsheriff" in r["url"] else 2024,
                quarter=4,
                year_source="calendar_year_field",
                quarter_source="filename",
            )
        # Repeated row labels alone do not prove a multi-period artifact: many
        # one-quarter PDFs quote the statutory row in instructions before the
        # actual table, and Wix post pages repeat other quarters in a sidebar.
        # The accumulated HTML tables are undated as a whole, except Irwin's
        # page, whose body explicitly contains six labelled periods.
        repeated_report = len(re.findall(r"quarterly\s+jail\s+report", text, re.I))
        repeated_calendar = len(re.findall(r"calendar\s+year", text, re.I))
        repeated_lesc = len(
            re.findall(r"law\s+enforcement\s+support\s+center", text, re.I)
        )
        rec["covers_multiple_quarters"] = bool(
            (
                r.get("kind") == "html"
                and rec["data_blocks"] > 1
                and (
                    not rec["year"]
                    or not rec["quarter"]
                    or r.get("host") == "irwincountysheriff.org"
                )
            )
            or (
                r.get("kind") == "pdf"
                and repeated_report > 1
                and (repeated_calendar > 1 or repeated_lesc > 1)
            )
        )
        rec["facility_text"] = facility(text)
        out.append(rec)
    Path(sys.argv[2]).write_text("\n".join(json.dumps(o) for o in out) + "\n")
    fil = [o for o in out if o["is_filing"]]
    print(
        f"documents: {len(out)}  filings: {len(fil)}  "
        f"counties: {len({o['county'] for o in fil if o['county']})}"
    )
    print(
        "no year:",
        sum(1 for o in fil if not o["year"]),
        " no quarter:",
        sum(1 for o in fil if not o["quarter"]),
    )
