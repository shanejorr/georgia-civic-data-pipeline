"""Parsers for the street listings districts publish, one per format.

Each returns ``_digitize.streets.Row`` objects: street, optional town,
house-number range and odd/even side, the list's school code per level, and
what the row's note says about where it applies (``qualifier``). Rows whose
school codes are not in the listing's code set (garbled text in the source)
are dropped and counted.
"""

from __future__ import annotations

import re
from pathlib import Path

from src.etl.education.school_zones._digitize.streets import Row

# A house number after '#'; a long range overflowing into the next cell may
# interleave it with letters ('R #o10a6d6' is 'Road #1066'). A chain of
# numbers after it ('#23-32,101,103') belongs to it.
_NUM = re.compile(r"#\s*([A-Z]?\d[\dA-Z]*)((?:\s*[-,]\s*\d+)*)")


def _range(text: str) -> tuple[int | None, int | None, str | None]:
    t = (text or "").upper()
    nums: list[int] = []
    first_at = None
    for m in _NUM.finditer(t):
        digits = re.sub(r"\D", "", m.group(1))
        if not digits:
            continue
        first_at = m.start() if first_at is None else first_at
        nums.append(int(digits))
        nums += [int(n) for n in re.findall(r"\d+", m.group(2))]
    parity = (
        "even"
        if re.search(r"\bEVEN\b", t)
        else "odd"
        if re.search(r"\bODD\b", t)
        else None
    )
    if len(nums) >= 2:
        return min(nums), max(nums), parity
    if len(nums) == 1:
        # "#2000 @X to End": from the number up; "Start @X to #4892" and
        # "All to #923": up to it.
        if "END" in t:
            return nums[0], 10**6, parity
        if "START" in t or re.search(r"\bTO\b", t[:first_at]):
            return 0, nums[0], parity
        return nums[0], nums[0], parity
    return None, None, parity


# Words of a note that say nothing about where the row applies.
_NOISE = re.compile(
    r"\b(?:do not travel|am do not travel|pick ?up|2nd tier|no turn ?around"
    r"|being doubled|only|block|(?:left|right)(?: side)?|turns into\b.*)\b",
    re.IGNORECASE,
)
_COMPASS = {"N": "N", "NORTH": "N", "S": "S", "SOUTH": "S", "E": "E", "EAST": "E"}
_COMPASS |= {"W": "W", "WEST": "W"}
_ROUTE_PREFIX = re.compile(r"^(?:GA|US|SR|I|HWY|STATE RTE|US HWY)$", re.IGNORECASE)


def _clean(phrase: str) -> str:
    """A feature phrase without a trailing '@ landmark' or '#123' and stray
    punctuation."""
    phrase = re.split(r"\s*@|\s+at\s+|\s+to\s+|#", phrase, maxsplit=1)[0]
    return phrase.strip(" .,;:-&/")


def _pair(text: str) -> tuple[str, str] | None:
    """'A to B', 'A thru B', 'A & B', or 'A - B' (not 'GA-120')."""
    m = re.match(r"^(.+?)\s+(?:to|thru|through|till|until)\s+(.+)$", text, re.I)
    if m:
        return m.group(1), m.group(2)
    for sep in (r"\s*&\s*", r"\s+and\s+"):
        parts = re.split(sep, text, maxsplit=1, flags=re.I)
        if len(parts) == 2 and all(p.strip() for p in parts):
            return parts[0], parts[1]
    parts = re.split(r"\s*-\s*", text)
    if len(parts) == 2 and all(p.strip() for p in parts):
        if not _ROUTE_PREFIX.match(parts[0].strip()) and not parts[1].strip().isdigit():
            return parts[0], parts[1]
    return None


def qualifier(text: str | None) -> dict:
    """What a listing's free-text note says about where a row applies, as
    ``Row`` fields: ``near`` (a locator: 'Off Lytle Rd.', 'Meet @ Ball Park
    Rd', a town), ``between`` ('from Hwy 136 to McCarter Rd', 'Btw. A & B',
    '(A-B)'; second ``None`` for 'from A' alone), ``beyond`` ('N of Shattuck
    Ind. Blvd'), ``low``/``high`` ('(1845 to 4500)', '401 and above', 'up to
    box 420'), ``parity`` and ``note`` (text that could not be read: a side of
    the street, a guess with '?', an unparsed landmark)."""
    out: dict = {"near": ()}
    unread: list[str] = []
    text = (text or "").replace("@", " at ")
    for clause in re.split(r"[()\[\];,]", text):
        c = _NOISE.sub(" ", clause)
        c = re.sub(r"^(?:top|bottom) of\s+", "", " ".join(c.split()), flags=re.I)
        c = c.strip(" .,:-")
        m = re.search(r"\bup\s+to\s+(?:box\s*|#\s*)?(\d+)$", c, re.I)
        if m:
            out["low"], out["high"] = 0, int(m.group(1))
            c = c[: m.start()].strip(" .,:-")
        if not c:
            continue
        if "?" in c:
            unread.append(c)
            continue
        m = re.search(r"\b(odd|even)\b(?:\s*(?:numbers?|#\s*'?s?|side))?", c, re.I)
        if m:
            out["parity"] = m.group(1).lower()
            c = (c[: m.start()] + c[m.end() :]).strip(" .,:-")
            if not c:
                continue
        m = re.fullmatch(
            r"(?:house\s*#'?\s*s|#|box)?\s*(\d+)\s*(?:-|to|thru)\s*(?:#|box)?\s*(\d+)",
            c,
            re.I,
        )
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            out["low"], out["high"] = min(lo, hi), max(lo, hi)
            continue
        m = re.fullmatch(r"(\d+)\s+(?:and|&)\s+(?:above|up|higher)", c, re.I)
        if m:
            out["low"], out["high"] = int(m.group(1)), 10**6
            continue
        m = re.fullmatch(r"(?:all\s+)?up\s+to\s+(?:box\s*|#\s*)?(\d+)", c, re.I)
        if m:
            out["low"], out["high"] = 0, int(m.group(1))
            continue
        # A side of the street itself ('W Main St. North side', '(East)').
        if re.fullmatch(r"(?:[NSEW]|north|south|east|west)\.?(?:\s+side)?", c, re.I):
            unread.append(c)
            continue
        m = re.fullmatch(
            r"(north|south|east|west|[nsew])\.?\s+(?:side\s+)?of\s+(.+)", c, re.I
        )
        if m:
            where = _COMPASS[m.group(1).upper()]
            pair = _pair(m.group(2))
            if pair:
                out.setdefault("between", (_clean(pair[0]), _clean(pair[1])))
            else:
                out.setdefault("beyond", (where, _clean(m.group(2))))
            continue
        m = re.search(r"(?:^|\s)(?:from|frm|btw\.?|between)\s+(.+)", c, re.I)
        body = m.group(1) if m else c
        pair = _pair(body)
        if pair and not re.match(r"(?:off|meet|bus stop|at|in)\b", c, re.I):
            a, b = _clean(pair[0]), _clean(pair[1])
            if a and b:
                out.setdefault("between", (a, b))
                continue
        if m and re.search(r"\bfr(?:o)?m\s", m.group(0), re.I) and _clean(body):
            # 'from A' alone, or 'Tallapoosa Side from Roy Brown Rd': onward.
            out.setdefault("between", (_clean(body), None))
            continue
        m = re.search(
            r"(?:^|\s)(?:off|meets?(?:\s+at)?|bus stop(?:\s+at)?|at|in|on|near)\s+(.+)",
            c,
            re.I,
        )
        phrase = m.group(1) if m else c
        for part in phrase.split(","):
            part = _clean(part)
            if part:
                out["near"] = (*out["near"], part)
    if unread:
        out["note"] = "; ".join(unread)
    return out


def _split_code(text: str | None, codes: set[str]) -> tuple[str | None, str]:
    """The school code in a table cell, and the cell's other characters.

    A long range in the listing overflows into the code column, and the PDF
    interleaves the two strings character by character ("5C,4E0S7" is "CES"
    woven into "405,407"). A code is recovered when it is an in-order
    subsequence of the cell: the longest such code wins, and two codes of that
    length make the cell ambiguous (None). The leftover characters belong to
    the range text ("405,407", "Even").
    """
    text = text or ""
    if text.strip() in codes:
        return text.strip(), ""
    found: list[tuple[str, list[int]]] = []
    for code in codes:
        pos, i = [], 0
        for k, ch in enumerate(text):
            if i < len(code) and ch == code[i]:
                pos.append(k)
                i += 1
        if i == len(code):
            found.append((code, pos))
    if not found:
        return None, text
    longest = max(len(c) for c, _ in found)
    top = [f for f in found if len(f[0]) == longest]
    if len(top) != 1:
        return None, text
    code, pos = top[0]
    taken = set(pos)
    return code, "".join(ch for k, ch in enumerate(text) if k not in taken)


def troup_pdf(path: Path, params: dict) -> tuple[list[Row], dict]:
    """Troup County: a Google Sheets PDF, four columns — 'STREET (Town)',
    range qualifier, elementary code, 'MIDDLE/HIGH' codes. A long range
    overflows into the code columns (see ``_split_code``); a row readable at
    only some levels keeps those levels (the listing gives some streets their
    elementary and their middle/high schools on separate rows)."""
    import pdfplumber

    elem = set(params["codes"]["elementary"])
    mid = set(params["codes"]["middle"])
    high = set(params["codes"]["high"])
    fixes = params.get("code_fixes") or {}
    rows: list[Row] = []
    dropped = partial = recovered = 0
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for cells in table:
                    if len(cells) < 4 or not cells[0] or not (cells[2] or cells[3]):
                        continue
                    e_cell = fixes.get((cells[2] or "").strip(), cells[2])
                    mh_cell = cells[3] or ""
                    for bad, good in fixes.items():
                        mh_cell = mh_cell.replace(bad, good)
                    e, e_rest = _split_code(e_cell, elem)
                    # "MIDDLE/HIGH": the slash survives overflow, so each code is
                    # sought on its own side ("LCM/THS" also holds "CMS").
                    left, slash, right = mh_cell.rpartition("/")
                    if not slash:
                        left, right = mh_cell, ""
                    m, m_rest = _split_code(left, mid)
                    h, h_rest = _split_code(right, high)
                    mh_rest = f"{m_rest} {h_rest}"
                    schools = {
                        lv: c
                        for lv, c in (("elementary", e), ("middle", m), ("high", h))
                        if c
                    }
                    if not schools:
                        dropped += 1
                        continue
                    if len(schools) < 3:
                        partial += 1
                    if e_rest.strip() or mh_rest.strip(" /"):
                        recovered += 1
                    name = " ".join(cells[0].split())
                    mt = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", name)
                    street, town = (mt.group(1), mt.group(2)) if mt else (name, None)
                    note: dict = {}
                    if town and re.search(r"\bOF\b|^OFF\b", town.upper()):
                        # "(North of West Point)", "(Off Old Pyne Rd)": a note
                        note, town = qualifier(town), None
                    numbers = " ".join(
                        [cells[1] or "", e_rest.strip(), mh_rest.strip(" /")]
                    )
                    low, high_n, parity = _range(numbers)
                    rows.append(
                        Row(
                            street=street,
                            city=town,
                            low=low,
                            high=high_n,
                            parity=parity,
                            schools=schools,
                            near=note.get("near", ()),
                            beyond=note.get("beyond"),
                            between=note.get("between"),
                            note=note.get("note"),
                        )
                    )
    return rows, {
        "rows_dropped_unreadable": dropped,
        "rows_some_levels_only": partial,
        "rows_code_cells_with_overflow": recovered,
    }


def catoosa_pdf(path: Path, params: dict) -> tuple[list[Row], dict]:
    """Catoosa County: a report with columns Street Name | Even Start End |
    Odd Start End | Elem Middle High. Each line is one row per parity."""
    import pdfplumber

    codes = {lv: set(params["codes"][lv]) for lv in ("elementary", "middle", "high")}
    rows: list[Row] = []
    dropped = 0
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for line in (page.extract_text() or "").splitlines():
                m = re.match(
                    r"^(?P<street>[A-Z0-9][A-Z0-9 .'&/-]*?)((?:\s+\d+){0,4})"
                    r"\s+(?P<e>[A-Z]{2,4})\s+(?P<m>[A-Z]{2,4})\s+(?P<h>[A-Z]{2,4})$",
                    line.strip(),
                )
                if not m or m.group("street").upper().startswith(
                    ("STREET NAME", "EVEN ")
                ):
                    continue
                schools = {
                    "elementary": m.group("e"),
                    "middle": m.group("m"),
                    "high": m.group("h"),
                }
                if any(schools[lv] not in codes[lv] for lv in codes):
                    dropped += 1
                    continue
                nums = [int(n) for n in m.group(2).split()]
                street = m.group("street").strip()
                z = re.match(r"^(.*?)\s+(\d{5})$", street)  # "GROVE ST 30736"
                street, zip_ = (z.group(1), z.group(2)) if z else (street, None)
                if len(nums) == 4:
                    sides = [("even", nums[0], nums[1]), ("odd", nums[2], nums[3])]
                elif len(nums) == 2:
                    sides = [(None, min(nums), max(nums))]
                else:
                    sides = [(None, None, None)]
                for parity, low, high in sides:
                    if low == 0 and high == 0:
                        continue  # "0 0": no addresses on that side
                    rows.append(
                        Row(
                            street=street,
                            low=low,
                            high=high,
                            parity=parity,
                            zip=zip_,
                            schools=schools,
                        )
                    )
    return rows, {"rows_dropped_unreadable": dropped}


def _csv_rows(path: Path) -> list[list[str]]:
    import csv

    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


# Walker's road names carry free-text qualifiers after the name: "(off X Rd.)",
# "Off X", "From X to Y", "By X", or just a run of spaces.
_WALKER_QUALIFIER = re.compile(r"\s{2,}|\s*\(|\s+(?:off|from|by|btw)\b", re.IGNORECASE)
# A numbered highway's name ('Hwy 27', 'W Hwy 136', 'Hwy 411 N') and what runs
# on after it ('Hwy 27 Kay Conley to Farming Rock Rd.').
_HIGHWAY_HEAD = re.compile(
    r"^((?:[NSEW]\.?\s+)?(?:state\s+(?:rte|route|hwy|highway)|us\s+(?:hwy|highway|rte)"
    r"|ga|sr|us|hwy|highway)[\s.-]*\d+[A-Z]?\b(?:\s+[NSEW]\b\.?)?)\s+(?![NSEW]\b\.?\s*$)(.+)$",
    re.IGNORECASE,
)


def _note_fields(text: str | None) -> dict:
    """``qualifier`` as ``Row`` keyword arguments."""
    q = qualifier(text)
    return {
        k: q[k]
        for k in ("near", "between", "beyond", "low", "high", "parity", "note")
        if k in q
    }


def walker_csv(path: Path, params: dict) -> tuple[list[Row], dict]:
    """Walker County: road name with a free-text note ('from Hwy 136 to
    McCarter Rd', 'Off Lytle Rd.', 'Rossville'; ``qualifier``), then
    elementary, middle and high codes. Rows coded for the Chickamauga City
    carve-out (another district) are skipped."""
    codes = {lv: set(params["codes"][lv]) for lv in ("elementary", "middle", "high")}
    fixes = params.get("code_fixes") or {}
    other = set(params.get("other_district_codes") or [])
    rows: list[Row] = []
    dropped = other_district = 0
    for cells in _csv_rows(path)[1:]:
        if len(cells) < 4 or not cells[0].strip():
            continue
        vals = [fixes.get(c.strip(), c.strip()) for c in cells[1:4]]
        if any(v in other for v in vals):
            other_district += 1
            continue
        schools = dict(zip(("elementary", "middle", "high"), vals, strict=True))
        if any(schools[lv] not in codes[lv] for lv in codes):
            dropped += 1
            continue
        cell = cells[0].strip()
        m = _WALKER_QUALIFIER.search(cell)
        street, note = (cell[: m.start()], cell[m.start() :]) if m else (cell, "")
        head = _HIGHWAY_HEAD.match(street)
        if head:
            street, note = head.group(1), f"{head.group(2)} {note}"
        rows.append(Row(street=street, schools=schools, **_note_fields(note)))
    return rows, {
        "rows_dropped_unreadable": dropped,
        "rows_other_district": other_district,
    }


def haralson_csv(path: Path, params: dict) -> tuple[list[Row], dict]:
    """Haralson County: street (with a stop or segment note in parentheses or
    after '-': 'Meet @ Ball Park Rd', 'GA-120 to Tallapoosa River', a town;
    ``qualifier``) and a bus route code whose letter is the side of the
    county: B (Buchanan) or T (Tallapoosa). The side is the elementary
    attendance area; 'A / B' names two streets. A street split at a bridge is
    one 'NOTE' row naming both sides ('(N. of Bridge B7) (S. of Bridge T11)')."""
    rows: list[Row] = []
    dropped = 0
    for cells in _csv_rows(path)[1:]:
        if len(cells) < 2 or not cells[0].strip():
            continue
        cell = cells[0].strip()
        m = re.search(r"\s*\(|\s*-\s", cell)
        name, note = (cell[: m.start()], cell[m.end() :]) if m else (cell, "")
        if m and m.group(0).strip() == "(":
            note = "(" + note
        if cells[1].strip().upper() == "NOTE":
            sides = re.findall(
                r"\(\s*([NSEW])\.?\s+of\s+([^()]*?)\s+([BT])-?\d+\s*\)", note, re.I
            )
            for compass, landmark, side in sides:
                rows.append(
                    Row(
                        street=name.strip(),
                        schools={"elementary": side.upper()},
                        beyond=(compass.upper(), landmark),
                    )
                )
            dropped += not sides
            continue
        side = cells[1].strip()[:1].upper()
        if side not in ("B", "T"):
            dropped += 1
            continue
        for street in name.split("/"):
            if street.strip():
                rows.append(
                    Row(
                        street=street.strip(),
                        schools={"elementary": side},
                        **_note_fields(note),
                    )
                )
    return rows, {"rows_dropped_unreadable": dropped}


def murray_pdf(path: Path, params: dict) -> tuple[list[Row], dict]:
    """Murray County: a table 'Street or Road Name | Elementary | Middle |
    High' with school short names; a street may end in a house-number range
    ('3rd Ave N 1128-1224') and carry a side ('Hwy 411 N (Even)') or a note in
    parentheses; '***' marks a meet-the-bus street."""
    import pdfplumber

    levels = ("elementary", "middle", "high")
    # Some cells come out letter-spaced ('E t o n'): match with spaces removed.
    codes = {lv: {c.replace(" ", ""): c for c in params["codes"][lv]} for lv in levels}
    rows: list[Row] = []
    dropped = 0
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for cells in table:
                    if len(cells) < 4 or not cells[0] or not cells[1]:
                        continue
                    keys = ["".join((c or "").split()) for c in cells[1:4]]
                    schools = {lv: codes[lv].get(k, k) for lv, k in zip(levels, keys)}
                    if any(schools[lv] not in codes[lv].values() for lv in levels):
                        if cells[0].strip() != "Street or Road Name":
                            dropped += 1
                        continue
                    name = " ".join(cells[0].replace("*", " ").split())
                    m = re.match(r"^(.*?)\s+(\d+)\s*-\s*(\d+)$", name)
                    street, low, high = (
                        (m.group(1), int(m.group(2)), int(m.group(3)))
                        if m
                        else (name, None, None)
                    )
                    # '(Odd)', '(Even)', '(Charles to Dogwood St)', 'Left Side'.
                    groups = [f"({g})" for g in re.findall(r"\(([^)]*)\)", street)]
                    street = re.sub(
                        r"\s*\([^)]*\)|\s+(?:left|right) side\b", "", street
                    )
                    street = " ".join(street.split())
                    head = _HIGHWAY_HEAD.match(street)
                    if head:  # 'Hwy 411 N Alt 52 to Chestnut. Left'
                        street = head.group(1)
                        groups.append(head.group(2))
                    note = _note_fields(" ".join(groups))
                    rows.append(
                        Row(street=street, low=low, high=high, schools=schools, **note)
                    )
    return rows, {"rows_dropped_unreadable": dropped}


def sheet_rows_csv(path: Path, params: dict) -> tuple[list[Row], dict]:
    """A workbook kept as CSV rows ``[worksheet, street]`` (``xlsx_keep_columns``),
    each worksheet listing the roads of one school or of a middle/high pair
    (Gordon's road listing): ``sheets`` maps a worksheet name to its
    ``{level: code}``. A cell naming a road and its access ('AZALEA DR / OFF
    RIPS RD') gives the road before the slash; formula cells are skipped."""
    sheets = params["sheets"]
    rows: list[Row] = []
    skipped = 0
    for cells in _csv_rows(path):
        if len(cells) < 2:
            continue
        spec = sheets.get(cells[0].strip())
        street = cells[1].strip()
        if spec is None or not street or street.startswith("="):
            skipped += 1
            continue
        name = street.split("/")[0].strip()
        if name:
            rows.append(Row(street=name, schools=dict(spec)))
    return rows, {"rows_skipped": skipped}


def rockdale_xlsx(path: Path, params: dict) -> tuple[list[Row], dict]:
    """Rockdale County: a street / house-range table in two halves of eight
    columns (street, suffix, from, to, ZIP, elementary, middle, high), one per
    side of the street; the side's parity is its range's. The school names are
    the zone names (``aliases`` map them)."""
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows: list[Row] = []
    dropped = 0
    for row in wb.worksheets[0].iter_rows(min_row=2, values_only=True):
        for off in (0, 9):
            cells = list(row[off : off + 8]) + [None] * 8
            name, suffix, lo, hi, zip_, *schools = cells[:8]
            if not name or not str(name).strip():
                continue
            try:
                lo_n, hi_n = int(lo), int(hi)
            except (TypeError, ValueError):
                dropped += 1
                continue
            names = {
                lv: " ".join(str(v).split())
                for lv, v in zip(("elementary", "middle", "high"), schools)
                if v and str(v).strip() and str(v).strip() != "<Null>"
            }
            if len(names) < 3:
                dropped += 1
                continue
            street = f"{str(name).strip()} {str(suffix or '').strip()}".strip()
            # One side of the street: both ends share a parity.
            same_side = lo_n % 2 == hi_n % 2
            parity = ("even" if lo_n % 2 == 0 else "odd") if same_side else None
            rows.append(
                Row(
                    street=street,
                    schools=names,
                    low=min(lo_n, hi_n),
                    high=max(lo_n, hi_n),
                    parity=parity,
                    zip=str(int(zip_)) if zip_ else None,
                )
            )
    return rows, {"rows_dropped_unreadable": dropped}


def qualified_rows(street: str, qual: str, schools: dict[str, str]) -> list[Row]:
    """Rows of one listed street and its qualifier (``one_zone_pdf``)."""
    qual = " ".join((qual or "").split())
    if not qual or "EXCLUDING" in qual.upper() or "ALL ADDRESSES" in qual.upper():
        return [Row(street=street, schools=dict(schools))]
    rows: list[Row] = []
    for part in qual.split("&"):
        t = part.upper()
        parity = (
            "even"
            if re.search(r"\bEVEN\b", t)
            else "odd"
            if re.search(r"\bODD\b", t)
            else None
        )
        ranges = re.findall(r"(\d+)\s*-\s*(\d+)", part)
        # Single house numbers only inside parentheses: 'Interstate 85' is a road.
        inside = " ".join(re.findall(r"\(([^)]*)\)", part))
        singles = [] if ranges else [int(n) for n in re.findall(r"\b(\d+)\b", inside)]
        spans = [tuple(sorted((int(a), int(b)))) for a, b in ranges] or [
            (n, n) for n in singles
        ]
        if not spans:
            rows.append(Row(street=street, schools=dict(schools), parity=parity))
        for lo, hi in spans:
            rows.append(
                Row(
                    street=street, schools=dict(schools), low=lo, high=hi, parity=parity
                )
            )
    return rows


def one_zone_pdf(path: Path, params: dict) -> tuple[list[Row], dict]:
    """A PDF table of the streets of one zone, street then qualifier (Coweta's
    2021 'Northgate High School OPTION 2' street list): every row is the
    ``schools`` given (``{level: code}``). A qualifier's house-number ranges
    ('(3967-5439)', '237-251 (ODD NUMBERS ONLY) & 242-244 (EVEN NUMBERS
    ONLY)': one row per '&' part) and odd/even side ('(EVEN NUMBERS)') are
    kept; house numbers listed one by one ('(8, 17, 22)') give a row each; any
    other qualifier ('EXCLUDING ...', '(ALL ADDRESSES)', a from-to by road
    names alone) keeps the whole street; the first two are counted."""
    import pdfplumber

    schools = dict(params["schools"])
    rows: list[Row] = []
    whole = 0
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for cells in table:
                    if not cells or not cells[0]:
                        continue
                    street = " ".join(cells[0].split())
                    if street.upper().startswith("STREET NAME"):
                        continue
                    qual = cells[1] if len(cells) > 1 and cells[1] else ""
                    up = qual.upper()
                    whole += "EXCLUDING" in up or "ALL ADDRESSES" in up
                    rows += qualified_rows(street, qual, schools)
    return rows, {"rows_qualifier_ignored": whole}


def zone_range_csv(path: Path, params: dict) -> tuple[list[Row], dict]:
    """A table kept as CSV rows ``[zone code, street, low, high]``
    (``pdf_line_pattern``: Lee's bus-route street tables, 'W ACACIA CT
    100-117'). ``zones`` maps a code to the zone name, the same at every level
    the source reads. A parenthesised note on the street ('ARMENA RD (N)', 'LEE
    AVE (city limits)') and a trailing '-all ages' are dropped; '(odd)' and
    '(even)' give the side."""
    zones = params["zones"]
    rows: list[Row] = []
    dropped = 0
    for cells in _csv_rows(path):
        if len(cells) < 4 or cells[0].strip() not in zones:
            dropped += 1
            continue
        code, street, lo, hi = (c.strip() for c in cells[:4])
        parity = (
            "odd"
            if re.search(r"\(odd\)", street, re.IGNORECASE)
            else "even"
            if re.search(r"\(even\)", street, re.IGNORECASE)
            else None
        )
        street = re.sub(r"\(.*?\)", " ", street)
        street = re.sub(r"\s*-\s*all ages.*$", "", street, flags=re.IGNORECASE)
        street = " ".join(street.split())
        try:
            lo_n, hi_n = int(lo), int(hi)
        except ValueError:
            dropped += 1
            continue
        if not street:
            dropped += 1
            continue
        name = zones[code]
        rows.append(
            Row(
                street=street,
                schools={lv: name for lv in ("elementary", "middle", "high")},
                low=min(lo_n, hi_n),
                high=max(lo_n, hi_n),
                parity=parity,
            )
        )
    return rows, {"rows_dropped_unreadable": dropped}


def _clarke_params(text: str) -> str:
    """A street index's house-number words in ``qualifier``'s terms: 'Below
    1000' and '1745 and below' are 'up to', 'Above 3668' is 'and above'."""
    t = re.sub(
        r"\bbelow\s+(\d+)", lambda m: f"up to {int(m.group(1)) - 1}", text, flags=re.I
    )
    t = re.sub(r"(\d+)\s+and\s+(?:below|under|lower)", r"up to \1", t, flags=re.I)
    t = re.sub(
        r"\babove\s+(\d+)", lambda m: f"{int(m.group(1)) + 1} and above", t, flags=re.I
    )
    return t


def columns_csv(path: Path, params: dict) -> tuple[list[Row], dict]:
    """A street index kept as CSV rows ``[street, parameters, elementary,
    middle, high]`` (``pdf_columns``: Clarke's 2026-27 street index). The
    school cells must be one of ``codes`` per level; the parameters cell is a
    house-number range ('Below 1000', '201 and above, odd'), a ZIP code
    ('30605 zip code') or a note (``qualifier``)."""
    levels = ("elementary", "middle", "high")
    codes = {lv: set(params["codes"][lv]) for lv in levels}
    rows: list[Row] = []
    dropped = 0
    for cells in _csv_rows(path):
        if len(cells) < 5 or not cells[0].strip():
            continue
        schools = dict(
            zip(levels, (" ".join(c.split()) for c in cells[2:5]), strict=True)
        )
        if any(schools[lv] not in codes[lv] for lv in levels):
            if cells[0].strip() not in ("Street",):
                dropped += 1
            continue
        street = " ".join(cells[0].split())
        par = " ".join(cells[1].split())
        zip_ = None
        m = re.search(r"\b(30\d{3})\b", par)
        if m and not re.search(r"\d\s*(?:to|-|and)\s*\d", par):
            zip_, par = m.group(1), ""
        note = _note_fields(_clarke_params(par)) if par else {}
        rows.append(Row(street=street, schools=schools, zip=zip_, **note))
    return rows, {"rows_dropped_unreadable": dropped}


def bus_columns_csv(path: Path, params: dict) -> tuple[list[Row], dict]:
    """A bus road list kept as CSV rows ``[worksheet, road, *bus cells]``
    (``xlsx_keep_columns``: McDuffie's 'Buses Assigned to Streets and Roads'):
    ``bus_columns`` maps a zone name to the positions (in the kept cells after
    the road) of the columns of its schools' buses. A road gets a row for each
    zone one of whose buses serves it (a road served by both zones' buses
    credits neither); a road no listed bus serves is skipped."""
    zones = params["bus_columns"]
    rows: list[Row] = []
    skipped = 0
    for cells in _csv_rows(path):
        if len(cells) < 2:
            continue
        street = " ".join(cells[1].split()).rstrip(".")
        buses = cells[2:]
        served = [
            z
            for z, cols in zones.items()
            if any(i < len(buses) and buses[i].strip() for i in cols)
        ]
        if not street or not served or street.lower() == "road/street":
            skipped += 1
            continue
        for z in served:
            rows.append(Row(street=street, schools={lv: z for lv in ("elementary",)}))
    return rows, {"rows_skipped": skipped}


FORMATS = {
    "troup_pdf": troup_pdf,
    "catoosa_pdf": catoosa_pdf,
    "walker_csv": walker_csv,
    "haralson_csv": haralson_csv,
    "murray_pdf": murray_pdf,
    "sheet_rows_csv": sheet_rows_csv,
    "rockdale_xlsx": rockdale_xlsx,
    "one_zone_pdf": one_zone_pdf,
    "zone_range_csv": zone_range_csv,
    "columns_csv": columns_csv,
    "bus_columns_csv": bus_columns_csv,
}
