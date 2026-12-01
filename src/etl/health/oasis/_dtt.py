"""Pure logic for the OASIS Data Table Tool extractor: page config, payloads, decoding.

OASIS (``oasis.state.ga.us``) answers each Data Table Tool page's "Get Data"
button with ``POST /dtt/<Module>/GetData``: a JSON body built in the browser
by the page's own script (``/dtt/js/wq.page.<module>.js``,
``buildGetDataPayload``) from the page's select lists, which are filled from
option lists (``/dtt/data/*.json``, named in the script's ``WQ.catalog``).
This module reproduces that in Python, from the same files, so a payload is
exactly what the page would send for the same selections:

- :func:`parse_page_script` reads the script: catalog, GetData endpoint, the
  payload template (field -> DOM expression) and the row-dimension rules
  (``rowDimsBuilder``), which say which lists appear as row headers.
- :func:`parse_page_html` reads which ``<select>`` and stratify checkboxes the
  page actually has. A payload field whose control is absent is sent the way
  jQuery would produce it (``[]``, ``""``, or omitted for a checkbox).
- :class:`DttPage` builds payloads: every list at its first ("All") option,
  except the breakdown's lists, which get every option, with their stratify
  box ticked.
- :func:`decode` turns a raw response back into rows, using the request body:
  ``null`` is zero, negative codes are reasons a cell has no value, and the
  "Selected ... Total" / "County Summary" rows are flagged as summaries.

Nothing here does I/O; ``download.py`` fetches and writes.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field

# --- cell codes (/dtt/js/info-tooltips.js NEG_TIPS; wq-page-common.js) ------

#: Negative codes in value cells: the reason no number is shown.
NEG_CODES: dict[int, str] = {
    -1: "no rate: population denominator not available for the selected race(s)",
    -2: "no rate: population denominator is zero",
    -3: "no rate: numerator greater than denominator",
    -4: "too many missing records (>20%) to report a valid figure",
    -5: "rate suppressed: based on 1-4 events (shown as *)",
    -6: "no number or rate: population under 100",
    -7: "no data: fewer than 5 cases",
    -8: "no data: high share of records with missing, unknown or invalid entries",
}

#: Significance-flag codes of the "standard ratio" measures (SMR/SDR).
FLAG_CODES: dict[int, str] = {
    -2147483648: "Low",
    2147483648: "High",
    1073741824: "Expected",
    -99: "N/A",
}

#: Row-header labels OASIS adds for totals over the selected values.
SUMMARY_LABEL_RE = re.compile(r"^(Selected .* Total|.* Summary)$")

# select id -> catalog key of the option list that fills it
SELECT_CATALOG_KEY: dict[str, str] = {
    "lstMeasure": "measures",
    "lstGeo": "geographies",
    "lstTime": "times",
    "lstAge": "ages",
    "lstRace": "races",
    "lstEthnicity": "ethnicities",
    "lstSex": "sexes",
    "lstEducation": "educations",
    "lstSES": "ses",
    "lstPayor": "payors",
    "lst1": "causes",
    "lstGestation": "gestations",
    "lstBirthweight": "birthweights",
}
# dropdown id -> the list whose option group it chooses
DROPDOWN_FOR_LIST: dict[str, str] = {
    "drpGeoType": "lstGeo",
    "drpAgeType": "lstAge",
    "drp1": "lst1",
}

# Breakdowns: list ids that get every option, and the stratify boxes to tick.
# Race x ethnicity is crossed; everything else is one-way
# (docs/health-data-sources.md, "Demographics"). The age crosses are the
# life-table inputs (A4) only.
BREAKDOWNS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "none": ((), ()),
    "race-eth": (("lstRace", "lstEthnicity"), ()),
    "sex": (("lstSex",), ()),
    "ses": (("lstSES",), ("chkStratifySES",)),
    "payer": (("lstPayor",), ("chkStratifyPayor",)),
    "mage": (("lstAge",), ("chkStratifyAge",)),
    "gestation": (("lstGestation",), ("chkStratifyGestation",)),
    "birthweight": (("lstBirthweight",), ("chkStratifyBirthweight",)),
    "age-sex": (("lstAge", "lstSex"), ("chkStratifyAge",)),
    "age-race-eth": (("lstAge", "lstRace", "lstEthnicity"), ("chkStratifyAge",)),
}


class PageConfigError(ValueError):
    """The page script or HTML no longer has the shape this parser expects."""


# --- parsing the page ---------------------------------------------------------


def _split_top_level(text: str, sep: str) -> list[str]:
    """Split ``text`` on ``sep`` outside brackets and quotes."""
    parts, depth, quote, buf = [], 0, "", []
    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and i + 1 < len(text):
                buf.append(text[i + 1])
                i += 1
            elif ch == quote:
                quote = ""
        elif ch in "'\"`":
            quote = ch
            buf.append(ch)
        elif ch in "([{":
            depth += 1
            buf.append(ch)
        elif ch in ")]}":
            depth -= 1
            buf.append(ch)
        elif ch == sep and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    if "".join(buf).strip():
        parts.append("".join(buf))
    return parts


def _object_body(text: str, start: int) -> str:
    """The text inside the ``{...}`` that opens at or after ``start``."""
    open_at = text.index("{", start)
    depth, quote = 0, ""
    for i in range(open_at, len(text)):
        ch = text[i]
        if quote:
            if ch == quote and text[i - 1] != "\\":
                quote = ""
        elif ch in "'\"`":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_at + 1 : i]
    raise PageConfigError("unbalanced braces")


_EXPR_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("text", re.compile(r"^\$\('#(\w+) option:selected'\)\.text\(\)$")),
    ("first", re.compile(r"^\$\('#(\w+) option:first'\)\.val\(\)\s*\|\|\s*''$")),
    ("list", re.compile(r"^\$\('#(\w+)'\)\.val\(\)\s*\|\|\s*\[\]$")),
    ("checked", re.compile(r"^\$\('#(\w+)'\)\.prop\('checked'\)$")),
    ("checked", re.compile(r"^\$\('#(\w+)'\)\.is\(':checked'\)$")),
)
_IIFE_LIST_RE = re.compile(
    r"^\(function \(\) \{.*?\$\('#(\w+)'\)\.val\(\).*\}\)\(\)$", re.S
)


@dataclass(frozen=True)
class PayloadField:
    """One payload field: ``kind`` in text/first/list/checked/literal."""

    name: str
    kind: str
    target: str | bool  # a DOM id, or the literal value


@dataclass(frozen=True)
class RowDimRule:
    """``rowDimsBuilder``: dim ``name`` appears when ``payload_key`` has more
    than one value (and, if set, ``stratify_key`` is true)."""

    name: str
    payload_key: str
    stratify_key: str | None


@dataclass(frozen=True)
class PageScript:
    module: str
    endpoint: str
    catalog: dict[str, str]
    payload: tuple[PayloadField, ...]
    row_dims: tuple[RowDimRule, ...]


def parse_page_script(js: str) -> PageScript:
    """Parse ``wq.page.<module>.js`` into catalog, endpoint, payload and row dims."""
    js = js.lstrip("﻿")
    m = re.search(r'window\.WQ\.pageNS = "(\w+)"', js)
    if not m:
        raise PageConfigError("pageNS not found")
    module = m.group(1)
    m = re.search(
        r"window\.WQ\.catalog = Object\.assign\(\{\}, window\.WQ\.catalog \|\| \{\},",
        js,
    )
    if not m:
        raise PageConfigError("catalog not found")
    catalog = dict(re.findall(r'(\w+):\s*"([^"]+)"', _object_body(js, m.end())))
    m = re.search(r'window\.WQ\.getDataUrl = window\.WQ\.appUrl\("([^"]+)"\)', js)
    if not m:
        raise PageConfigError("getDataUrl not found")
    endpoint = m.group(1)

    m = re.search(r"buildGetDataPayload:\s*function\s*\(\)\s*\{\s*return\s*", js)
    if not m:
        raise PageConfigError("buildGetDataPayload not found")
    body = re.sub(r"//[^\n]*", "", _object_body(js, m.end()))
    fields = []
    for part in _split_top_level(body, ","):
        if not part.strip():
            continue
        key, expr = _kv(part)
        fields.append(_parse_field(key, expr))

    m = re.search(
        r"rowDimsBuilder:\s*function\s*\(p\)\s*\{(.*?)return rowDims;", js, re.S
    )
    if not m:
        raise PageConfigError("rowDimsBuilder not found")
    rules = [
        RowDimRule(name, key, strat or None)
        for key, strat, name in re.findall(
            r"if \(\(p\.(\w+) \|\| \[\]\)\.length > 1(?: && p\.(\w+))?\) "
            r"rowDims\.push\('([^']+)'\)",
            m.group(1),
        )
    ]
    if not rules:
        raise PageConfigError("no row-dimension rules parsed")
    return PageScript(module, endpoint, catalog, tuple(fields), tuple(rules))


def _kv(part: str) -> tuple[str, str]:
    pieces = _split_top_level(part, ":")
    if len(pieces) < 2:
        raise PageConfigError(f"not a key: value pair: {part.strip()[:80]}")
    return pieces[0].strip(), ":".join(pieces[1:]).strip()


def _parse_field(key: str, expr: str) -> PayloadField:
    expr = " ".join(expr.split())
    if expr in ("true", "false"):
        return PayloadField(key, "literal", expr == "true")
    for kind, pat in _EXPR_PATTERNS:
        m = pat.match(expr)
        if m:
            return PayloadField(key, kind, m.group(1))
    m = _IIFE_LIST_RE.match(expr)
    if m:
        return PayloadField(key, "list", m.group(1))
    raise PageConfigError(f"unrecognized payload expression for {key}: {expr[:120]}")


@dataclass(frozen=True)
class PageHtml:
    page_key: str
    selects: frozenset[str]
    checkboxes: frozenset[str]
    anti_token: str | None


def parse_page_html(html: str) -> PageHtml:
    """Which controls the page has, its page key and anti-forgery token."""
    m = re.search(r'data-page-key="(\w+)"', html)
    if not m:
        raise PageConfigError("data-page-key not found")
    anti = re.search(r'data-anti="([^"]+)"', html)
    return PageHtml(
        page_key=m.group(1),
        selects=frozenset(re.findall(r'<select id="(\w+)"', html)),
        checkboxes=frozenset(re.findall(r'<input type="checkbox" id="(\w+)"', html)),
        anti_token=anti.group(1) if anti else None,
    )


# --- option lists -------------------------------------------------------------


def _values(items: Sequence) -> list[str]:
    out = []
    for item in items:
        if isinstance(item, dict):
            out.append(str(item.get("value", item.get("name", ""))))
        else:
            out.append(str(item))
    return out


def flatten_causes(data) -> list[str]:
    """Cause values in the order ``populateCauseList`` shows them, deduplicated.

    A categorized source (``{category: [items]}``) lists the category whose
    name starts with "All" first, then the rest in order.
    """
    if isinstance(data, list):
        values = _values(data)
    else:
        keys = list(data)
        all_key = next((k for k in keys if re.match(r"^All\b", k, re.I)), None)
        ordered = ([all_key] if all_key else []) + [k for k in keys if k != all_key]
        values = [v for k in ordered for v in _values(data[k])]
    seen: set[str] = set()
    return [v for v in values if not (v in seen or seen.add(v))]


@dataclass
class DttPage:
    """A Data Table Tool page: its script, its controls and its option lists."""

    script: PageScript
    html: PageHtml
    options: dict[str, object]  # catalog key -> parsed JSON

    # --- option access ---
    def group_keys(self, list_id: str) -> list[str]:
        """Option groups of the dropdown for ``list_id`` (geo, age, causes)."""
        data = self.options.get(SELECT_CATALOG_KEY[list_id])
        return list(data) if isinstance(data, dict) else []

    def list_values(self, list_id: str, group: str | None = None) -> list[str]:
        """The option values of a list, as the page fills it."""
        if list_id not in self.html.selects:
            return []
        data = self.options.get(SELECT_CATALOG_KEY[list_id])
        if data is None:
            return []
        if list_id == "lst1":
            return flatten_causes(
                data[group] if isinstance(data, dict) and group else data
            )
        if list_id == "lstSex" and isinstance(data, dict):
            return _values(data["SexStd" if self.html.page_key == "STD" else "Sex"])
        if isinstance(data, dict):
            if group is None:
                raise PageConfigError(f"{list_id} needs an option group: {list(data)}")
            return _values(data[group])
        return _values(data)

    def has_list(self, list_id: str) -> bool:
        return list_id in self.html.selects

    def offers(self, breakdown: str) -> bool:
        lists, _ = BREAKDOWNS[breakdown]
        return all(self.has_list(lst) for lst in lists)

    # --- payload ---
    def build_payload(
        self,
        *,
        geographies: Sequence[str],
        year: str,
        measures: Sequence[str],
        breakdown: str = "none",
        geo_group: str = "Counties",
        age_group: str | None = None,
        cause_source: str | None = None,
        causes: Sequence[str] = (),
    ) -> dict:
        """The JSON body the page sends for these selections.

        Every list not named by ``breakdown`` stays at its first option; the
        breakdown's lists get every option and its stratify boxes are ticked.
        """
        expand, stratify = BREAKDOWNS[breakdown]
        for lst in expand:
            if not self.has_list(lst):
                raise PageConfigError(
                    f"{self.script.module} has no {lst} for {breakdown}"
                )
        dropdown_choice = {
            "drpGeoType": geo_group,
            "drpAgeType": age_group,
            "drp1": cause_source,
        }
        for dd, lst in DROPDOWN_FOR_LIST.items():
            if dd in self.html.selects and dropdown_choice[dd] is None:
                keys = self.group_keys(lst)
                dropdown_choice[dd] = keys[0] if keys else None
        group_for = {lst: dropdown_choice[dd] for dd, lst in DROPDOWN_FOR_LIST.items()}

        explicit = {
            "lstGeo": list(geographies),
            "lstTime": [year],
            "lstMeasure": list(measures),
        }
        if self.has_list("lst1"):
            explicit["lst1"] = (
                list(causes) or self.list_values("lst1", group_for["lst1"])[:1]
            )

        payload: dict = {}
        for f in self.script.payload:
            if f.kind == "literal":
                payload[f.name] = f.target
            elif f.kind == "checked":
                if f.target in self.html.checkboxes:
                    payload[f.name] = f.target in stratify
            elif f.kind == "text":
                payload[f.name] = (
                    dropdown_choice.get(f.target) or ""
                    if f.target in self.html.selects
                    else ""
                )
            elif f.kind == "first":
                vals = self.list_values(f.target, group_for.get(f.target))
                payload[f.name] = vals[0] if vals else ""
            elif f.kind == "list":
                lst = f.target
                if not self.has_list(lst):
                    payload[f.name] = []
                elif lst in explicit:
                    payload[f.name] = explicit[lst]
                else:
                    vals = self.list_values(lst, group_for.get(lst))
                    payload[f.name] = vals if lst in expand else vals[:1]
            else:  # pragma: no cover - parse_page_script rejects others
                raise PageConfigError(f.kind)
        return payload

    def row_dims(self, payload: dict) -> list[str]:
        """Row-header dimensions for ``payload`` (the page's ``rowDimsBuilder``)."""
        return row_dims(self.script.row_dims, payload)


def row_dims(rules: Sequence[RowDimRule], payload: dict) -> list[str]:
    dims = ["Geography"]
    for rule in rules:
        if len(payload.get(rule.payload_key) or []) > 1 and (
            rule.stratify_key is None or payload.get(rule.stratify_key)
        ):
            dims.append(rule.name)
    return dims


def expected_rows(
    payload: dict,
    dims: Sequence[str],
    rules: Sequence[RowDimRule],
    *,
    cause_total: bool = True,
) -> int:
    """Row count OASIS returns for ``payload``.

    Each row dimension contributes its selected values plus a "Selected ...
    Total" row when more than one value is chosen (geography: a "County
    Summary" row). Some modules (infant deaths, ACSC, ADRD) add no total row
    for causes: pass ``cause_total=False`` for those.
    """
    by_name = {r.name: r.payload_key for r in rules}
    n = 1
    for dim in dims:
        values = payload["Geographies"] if dim == "Geography" else payload[by_name[dim]]
        k = len(values)
        total = k > 1 and (cause_total or dim != "Cause")
        n *= k + (1 if total else 0)
    return n


def allowed_row_counts(
    payload: dict, dims: Sequence[str], rules: Sequence[RowDimRule]
) -> set[int]:
    """Row counts a valid response may have (with or without a cause total)."""
    return {
        expected_rows(payload, dims, rules, cause_total=True),
        expected_rows(payload, dims, rules, cause_total=False),
    }


# --- naming ---------------------------------------------------------------------

CAUSE_SOURCE_SLUGS: dict[str, str] = {
    "OASIS Detailed Causes": "detailed",
    "Georgia Rankable Causes": "garank",
    "NCHS Rankable Causes": "nchs",
}


def cause_source_slug(source: str) -> str:
    """Short, stable file-name part for a cause source."""
    if source in CAUSE_SOURCE_SLUGS:
        return CAUSE_SOURCE_SLUGS[source]
    return re.sub(r"[^a-z0-9]+", "", source.lower())[:12] or "causes"


def file_stem(
    module: str, year: str, breakdown: str, cause_source: str | None, batch: int | None
) -> str:
    """``mortality_2024_nchs_c03_race-eth``; cause-less modules omit grouping/batch."""
    parts = [module, str(year)]
    if cause_source is not None and batch is not None:
        parts += [cause_source_slug(cause_source), f"c{batch:02d}"]
    parts.append(breakdown)
    return "_".join(parts)


# --- decoding -----------------------------------------------------------------------


@dataclass
class Cell:
    """One decoded value: ``value`` is None when ``code`` explains why."""

    value: float | None
    code: int | None = None
    reason: str | None = None


@dataclass
class DecodedRow:
    headers: dict[str, str]
    cells: dict[str, Cell]  # measure value -> cell (single-year requests)
    is_summary: bool = False
    year_cells: dict[str, dict[str, Cell]] = field(default_factory=dict)


def decode_cell(raw, *, flags: bool = False) -> Cell:
    """``null`` -> 0; a negative code -> no value + reason.

    With ``flags`` (a significance measure), the SMR/SDR flag codes decode
    too; elsewhere such numbers are ordinary values.
    """
    if raw is None:
        return Cell(0)
    if isinstance(raw, (int, float)) and float(raw).is_integer():
        code = int(raw)
        if flags and code in FLAG_CODES:
            return Cell(None, code, f"significance flag: {FLAG_CODES[code]}")
        if code in NEG_CODES:
            return Cell(None, code, NEG_CODES[code])
    return Cell(raw)


def decode(
    request: dict, response: dict, rules: Sequence[RowDimRule], *, is_flag_measure=None
) -> list[DecodedRow]:
    """Decode a GetData response with the request body that produced it.

    ``values`` is row-major: for each row, for each year column (the selected
    years in ascending order, then "Selected Years Total" when more than one),
    for each measure in request order. Raises if the counts disagree.

    ``is_flag_measure(measure) -> bool`` marks measures whose values are
    significance codes; by default a measure name containing "Significance".
    """
    is_flag_measure = is_flag_measure or (lambda m: "Significance" in m)
    measures = list(request["Measure"])
    years = sorted(request["Times"], key=lambda y: int(re.sub(r"\D", "", y) or 0))
    year_cols = response.get("colYears") or response.get("ColYears") or years
    year_cols = [str(y) for y in year_cols]
    if len(year_cols) > 1 and not (
        response.get("colYears") or response.get("ColYears")
    ):
        year_cols.append("Selected Years Total")
    dims = row_dims(rules, request)
    headers = response["rowHeaders"]
    values = response["values"]
    per_row = len(year_cols) * len(measures)
    block = len(headers) * per_row
    if not block or len(values) % block:
        raise ValueError(
            f"value count {len(values)} is not a multiple of rows {len(headers)} x "
            f"years {len(year_cols)} x measures {len(measures)}"
        )
    # The births and ACSC modules return the whole value list twice; the page
    # reads the first copy. Every copy must agree with it.
    for c in range(1, len(values) // block):
        _check_copy(values[:block], values[c * block : (c + 1) * block])
    rows = []
    for r, hdr in enumerate(headers):
        if len(hdr) != len(dims):
            raise ValueError(f"row {r} has {len(hdr)} headers for dims {dims}: {hdr}")
        by_year: dict[str, dict[str, Cell]] = {}
        for y, ycol in enumerate(year_cols):
            cells = {}
            for m, measure in enumerate(measures):
                raw = values[r * per_row + y * len(measures) + m]
                cells[measure] = decode_cell(raw, flags=is_flag_measure(measure))
            by_year[ycol] = cells
        labels = dict(zip(dims, hdr))
        rows.append(
            DecodedRow(
                headers=labels,
                cells=by_year[year_cols[0]] if len(year_cols) == 1 else {},
                is_summary=any(SUMMARY_LABEL_RE.match(str(v)) for v in hdr),
                year_cells=by_year,
            )
        )
    return rows


def _check_copy(first: list, other: list) -> None:
    """The repeated block is a display copy: floats rounded to 15 digits, ``null``
    as 0 and a negative code as its display string (``-5`` -> ``*``)."""
    for i, (a, b) in enumerate(zip(first, other, strict=True)):
        a, b = (0 if a is None else a), (0 if b is None else b)
        if a == b:
            continue
        if isinstance(a, int) and a in NEG_CODES and isinstance(b, str):
            continue
        numeric = all(isinstance(x, (int, float)) for x in (a, b))
        if not numeric or abs(a - b) > 1e-9 * max(1.0, abs(a), abs(b)):
            raise ValueError(f"repeated value block differs at {i}: {a!r} vs {b!r}")


def dumps_request(payload: dict) -> bytes:
    """The exact bytes sent as the request body (and saved as the sidecar)."""
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode(
        "utf-8"
    )
