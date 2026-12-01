"""Download HRSA data.hrsa.gov sources for the health domain.

All files come from HRSA's Data Download page
(https://data.hrsa.gov/data/download), which serves national files rebuilt
daily under ``https://data.hrsa.gov/DataDownload/DD_Files/``. They are kept
whole (every state) as served; the transforms filter to Georgia. hrsa.gov
(the main site) refuses scripted requests, but data.hrsa.gov serves these
files to a plain scripted GET.

Topics (``data/bronze/health/hrsa/{topic}/``; ``docs/health-data-sources.md``
C1 and C6.1):

- ``hpsa_designations``: the three Health Professional Shortage Area detail
  files, ``BCD_HPSA_FCT_DET_PC.csv`` (primary care), ``_DH.csv`` (dental) and
  ``_MH.csv`` (mental health): one row per designation component, withdrawn
  designations kept with their dates. Plus HRSA's data dictionary for them,
  ``HPSA_DATAMART_METADATA.XLSX``. Files are replaced daily in place, so a
  pull is the state of the designations on its retrieval date.
- ``mua_designations``: ``MUA_DET.csv``, Medically Underserved Areas and
  Populations, one row per designation component, plus its data dictionary
  ``MUA_DATAMART_METADATA.XLSX``.
- ``health_center_sites``: a dated snapshot
  ``Health_Center_Service_Delivery_and_LookAlike_Sites_YYYY-MM-DD.csv`` of
  every Health Center Program (FQHC) and Look-Alike site. HRSA publishes the
  current state only, so history exists only from the first snapshot. The
  ``Site Telephone Number`` column is removed before writing (data-model
  decision 9, personal data); nothing else is dropped (the congressional
  representatives' names are public officials and stay). Plus the file's
  data dictionary,
  ``Health_Center_Service_Delivery_and_LookAlike_Sites_Data_Download_Metadata.xlsx``,
  as served.
- ``health_center_patients``: the Uniform Data System (UDS) workbooks from
  the same page's "Health Center Program Uniform Data System (UDS) Awardees
  and Look-Alikes" dataset, one per reporting year, national:
  ``H80-{YYYY}.xlsx`` (Health Center Program awardees, 2000-2025; the page
  also lists 1999, not pulled under the 2000 start) and ``LAL-{YYYY}.xlsx``
  (Look-Alikes, 2012-2025), from ``/DataDownload/StaticDocuments/``. Each
  workbook holds the UDS tables per awardee (patients by age, sex, race,
  insurance, services, staffing, costs, clinical measures) and, from 2008,
  the ``HealthCenterZipCodes`` sheet (patients per awardee x ZIP code, by
  insurance from 2014). **Personal data (data-model decision 9):** the
  awardee-information sheet (``tblGranteeInfo`` 2000-2010, ``GranteeInfo``
  2011, ``HealthCenterInfo`` from 2012) names a contact, executive director
  or project director with phone, extension, fax and e-mail; those columns
  are deleted with openpyxl (load, delete, save) before the workbook is
  written. The ``Edits`` sheet (2014, 2024, 2025 and several Look-Alike
  years) has free-text comment columns that staff sign with their names and
  phone numbers; they are deleted too. Any e-mail address or phone-number
  pattern left in another cell (phone numbers typed into Medicaid-number
  fields, a survey tool's address in a free-text answer) is replaced by
  ``[redacted]``. Everything else is kept. The saved workbook is a re-saved
  file: bytes differ from the served file; values do not, apart from the
  removals, which the script checks cell by cell against the served workbook
  before writing, along with a scan of every sheet for any remaining e-mail
  or phone pattern. Each saved workbook carries a custom document property
  recording the served URL, SHA-256 and size and what was removed.

Usage:
    uv run python -m src.etl.health.hrsa.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import io
import json
import logging
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import openpyxl
from openpyxl.packaging.custom import StringProperty

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/hrsa/download.py"
SUB_DIR = dl.BRONZE_ROOT / "hrsa"
TOPICS = (
    "hpsa_designations",
    "mua_designations",
    "health_center_sites",
    "health_center_patients",
)

DD_ROOT = "https://data.hrsa.gov/DataDownload/DD_Files"
DOWNLOAD_PAGE = "https://data.hrsa.gov/data/download"
CITATION = "Health Resources and Services Administration, data.hrsa.gov Data Downloads."

_PER_COMPONENT = "detail (one row per designation component)"
HPSA_FILES = {
    "BCD_HPSA_FCT_DET_PC.csv": f"Primary care HPSAs, {_PER_COMPONENT}",
    "BCD_HPSA_FCT_DET_DH.csv": f"Dental health HPSAs, {_PER_COMPONENT}",
    "BCD_HPSA_FCT_DET_MH.csv": f"Mental health HPSAs, {_PER_COMPONENT}",
    "HPSA_DATAMART_METADATA.XLSX": "HRSA data dictionary for the HPSA detail files",
}
MUA_FILES = {
    "MUA_DET.csv": f"Medically Underserved Areas/Populations, {_PER_COMPONENT}",
    "MUA_DATAMART_METADATA.XLSX": "HRSA data dictionary for the MUA/P detail file",
}
SITES_STEM = "Health_Center_Service_Delivery_and_LookAlike_Sites"
SITES_CSV = f"{SITES_STEM}.csv"
SITES_DICT = f"{SITES_STEM}_Data_Download_Metadata.xlsx"
# Personal data (decision 9): the site phone number. Every phone/fax column
# in the served header; drop_csv_columns raises if none is present.
SITES_PHONE_COLUMNS = ("Site Telephone Number",)


def _plain_files(
    topic: str, files: dict[str, str], coverage: str, notes: list[str], force: bool
) -> None:
    out = SUB_DIR / topic
    sess = dl.session()
    for name in files:
        dl.download(sess, f"{DD_ROOT}/{name}", out / name, force=force)
    dl.write_provenance(
        out,
        topic=f"health/hrsa/{topic}",
        script=SCRIPT,
        sources=[
            dl.Source(name, desc, f"{DD_ROOT}/{name}") for name, desc in files.items()
        ],
        landing_page=DOWNLOAD_PAGE,
        coverage=coverage,
        citation=CITATION,
        notes=notes,
    )


def hpsa_designations(force: bool) -> None:
    _plain_files(
        "hpsa_designations",
        HPSA_FILES,
        "Every HPSA designation in the U.S. and territories, current and withdrawn "
        "(withdrawn rows keep their designation and withdrawal dates)",
        [
            "National files, kept whole as served; Georgia is `Primary State "
            "Abbreviation` = GA (filter in the transform).",
            "HRSA rebuilds these files daily in place; the retrieval date is the "
            "state of the designations.",
            "One row per designation component (county, tract, facility, ...): "
            "dedupe on the HPSA ID for designation counts.",
        ],
        force,
    )


def mua_designations(force: bool) -> None:
    _plain_files(
        "mua_designations",
        MUA_FILES,
        "Every MUA/P designation in the U.S. and territories, current and withdrawn",
        [
            "National file, kept whole as served; filter to Georgia in the transform.",
            "HRSA rebuilds this file daily in place; the retrieval date is the "
            "state of the designations.",
        ],
        force,
    )


def health_center_sites(force: bool) -> None:
    out = SUB_DIR / "health_center_sites"
    sess = dl.session()
    stamp = dl.today()
    dest = out / f"{SITES_STEM}_{stamp}.csv"
    if dest.exists() and not force:
        logger.info("exists, skipping: %s", dest)
    else:
        resp = dl.get(sess, f"{DD_ROOT}/{SITES_CSV}")
        text = resp.content.decode("utf-8")
        dropped = dl.drop_csv_columns(
            io.StringIO(text, newline=""), dest, SITES_PHONE_COLUMNS
        )
        logger.info("%s: dropped %s", dest.name, dropped)
    dl.download(sess, f"{DD_ROOT}/{SITES_DICT}", out / SITES_DICT, force=force)
    dl.write_provenance(
        out,
        topic="health/hrsa/health_center_sites",
        script=SCRIPT,
        sources=[
            dl.Source(
                f"{SITES_STEM}_????-??-??.csv",
                "HRSA Health Center Program service delivery and Look-Alike sites "
                "(national, all sites), dated snapshot; column `Site Telephone "
                "Number` removed (personal data), nothing else changed",
                f"{DD_ROOT}/{SITES_CSV}",
                method="scripted fetch, phone column stripped before writing",
            ),
            dl.Source(
                SITES_DICT,
                "HRSA data dictionary for the sites file",
                f"{DD_ROOT}/{SITES_DICT}",
            ),
        ],
        landing_page=DOWNLOAD_PAGE,
        coverage=(
            "Snapshot of every Health Center Program (FQHC) and Look-Alike site "
            "in scope on the date in the file name; HRSA publishes no history"
        ),
        citation=CITATION,
        notes=[
            "The date in each snapshot's file name is the retrieval date (UTC). "
            "HRSA rebuilds the file daily; snapshot periodically to build history.",
            "Dropped column (data-model decision 9): `Site Telephone Number` (the "
            "only phone or fax column in the served header). The congressional "
            "representatives' and senators' names are kept as served.",
            "Because one column was removed, the file was re-written by Python's "
            "`csv` module: values are unchanged, but quoting is minimal (the served "
            "file quotes every field) and line endings are LF (served: CRLF). The "
            "served header's trailing empty column name (a trailing comma) is kept.",
        ],
    )


# --- UDS workbooks (health_center_patients) ---------------------------------

UDS_ROOT = "https://data.hrsa.gov/DataDownload/StaticDocuments"
# Years as listed on the Data Download page (checked 2026-10-24): H80
# 1999-2025 (1999 not pulled: the 2000 start), LAL 2012-2025.
UDS_FILES = tuple(f"H80-{y}.xlsx" for y in range(2000, 2026)) + tuple(
    f"LAL-{y}.xlsx" for y in range(2012, 2026)
)
# The awardee-information sheet, by era: tblGranteeInfo (2000-2010),
# GranteeInfo (2011), HealthCenterInfo (2012 on).
UDS_INFO_SHEET = re.compile(r"^(tbl)?(grantee|healthcenter)info$", re.IGNORECASE)
# Personal columns in that sheet: the contact / executive director / project
# director's name, phone, extension, fax and e-mail. The contact's ZIP code
# (2000-2007 ``gi_txtContactZipCode``) is not a name, phone or e-mail and is
# kept.
UDS_PERSONAL_COLUMN = re.compile(r"contact|director|phone|fax|e-?mail", re.IGNORECASE)
# The ``Edits`` sheet (some years) carries free-text comments from health
# center staff and HRSA reviewers, which are signed with names, titles and
# phone numbers: those comment columns are removed too.
UDS_EDITS_SHEET = "Edits"
UDS_COMMENT_COLUMN = re.compile(r"comment", re.IGNORECASE)
# Patterns no saved workbook may contain anywhere (all sheets). A match left
# in any other cell (a phone number typed into a Medicaid-number field, a
# survey tool's e-mail address in a free-text answer) is replaced by
# REDACTED, and the cell is recorded.
EMAIL_RE = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"
)
PHONE_RE = re.compile(r"(?<!\d)(?:\(\d{3}\)\s*|\d{3}[-.\s/])\d{3}[-.\s]\d{4}(?!\d)")
REDACTED = "[redacted]"
PROVENANCE_PROP = "georgia_civic_data_provenance"


class InfoSheetMismatch(ValueError):
    """The saved information sheet does not match the served one."""


def _is_personal(header: object) -> bool:
    name = str(header or "")
    return bool(UDS_PERSONAL_COLUMN.search(name)) and "zip" not in name.lower()


def _redact(value: object) -> object:
    if not isinstance(value, str):
        return value
    return PHONE_RE.sub(REDACTED, EMAIL_RE.sub(REDACTED, value))


def _trim(row: tuple) -> tuple:
    """A row with empty strings as empty cells and no trailing empty cells.

    openpyxl writes an empty-string cell as an empty cell, and read-only
    rows pad to the sheet width; neither is a change of value.
    """
    cells = [None if v == "" else v for v in row]
    while cells and cells[-1] is None:
        cells.pop()
    return tuple(cells)


def _columns_to_drop(ws) -> list[int]:
    """1-based positions of the personal columns of an information/Edits sheet."""
    header = [cell.value for cell in ws[1]]
    if UDS_INFO_SHEET.match(ws.title):
        return [i for i, h in enumerate(header, start=1) if _is_personal(h)]
    if ws.title == UDS_EDITS_SHEET:
        return [
            i
            for i, h in enumerate(header, start=1)
            if UDS_COMMENT_COLUMN.search(str(h or ""))
        ]
    return []


def strip_uds_workbook(
    body: bytes, url: str, *, whole_sheet: bool = False
) -> tuple[bytes, dict]:
    """Remove the personal data from a served UDS workbook.

    Deletes the personal columns of the information sheet (or, with
    ``whole_sheet``, the sheet itself) and the comment columns of the Edits
    sheet, then replaces any e-mail or phone pattern left in another cell
    with ``[redacted]``. Returns the re-saved workbook and a record of what
    was removed, which is also stored in its custom document properties.
    """
    wb = openpyxl.load_workbook(io.BytesIO(body))
    info = [ws.title for ws in wb.worksheets if UDS_INFO_SHEET.match(ws.title)]
    if len(info) != 1:
        raise ValueError(f"expected one information sheet, got {wb.sheetnames}")
    record = {
        "served_url": url,
        "served_sha256": hashlib.sha256(body).hexdigest(),
        "served_bytes": len(body),
        "stripped_on": dl.today(),
        "info_sheet": info[0],
        "removed_sheets": [],
        "removed_columns": {},
        "removed_positions": {},
        "redacted_cells": {},
    }
    if not _columns_to_drop(wb[info[0]]):
        raise ValueError(f"{info[0]}: no personal column found")
    if whole_sheet:
        del wb[info[0]]
        record["removed_sheets"].append(info[0])
    for ws in wb.worksheets:
        drop = _columns_to_drop(ws)
        if not drop:
            continue
        header = [cell.value for cell in ws[1]]
        record["removed_columns"][ws.title] = [header[i - 1] for i in drop]
        record["removed_positions"][ws.title] = drop
        for idx in reversed(drop):
            ws.delete_cols(idx)
    for ws in wb.worksheets:
        header = [cell.value for cell in ws[1]]
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                new = _redact(cell.value)
                if new != cell.value:
                    cell.value = new
                    col = header[cell.column - 1] if cell.column <= len(header) else ""
                    key = f"{ws.title} / {col}"
                    record["redacted_cells"][key] = (
                        record["redacted_cells"].get(key, 0) + 1
                    )
    wb.custom_doc_props.append(
        StringProperty(name=PROVENANCE_PROP, value=json.dumps(record))
    )
    out = io.BytesIO()
    wb.save(out)
    wb.close()
    return out.getvalue(), record


def verify_uds_workbook(served: bytes, saved: bytes, record: dict) -> None:
    """Check the saved workbook against the served one, cell by cell.

    Each saved sheet must equal the served sheet minus the removed columns,
    with only the recorded redactions; removed sheets must be absent; and no
    string cell anywhere may contain an e-mail address or a phone-number
    pattern. Raises :class:`InfoSheetMismatch` for a problem in the
    information sheet, ``ValueError`` for any other.
    """
    a = openpyxl.load_workbook(io.BytesIO(served), read_only=True)
    b = openpyxl.load_workbook(io.BytesIO(saved), read_only=True)
    expected = [n for n in a.sheetnames if n not in record["removed_sheets"]]
    if b.sheetnames != expected:
        raise ValueError(f"sheet list changed: {b.sheetnames} != {expected}")
    redacted = 0
    for name in b.sheetnames:
        err = InfoSheetMismatch if name == record["info_sheet"] else ValueError
        drop0 = {i - 1 for i in record["removed_positions"].get(name, [])}
        rows_b = b[name].iter_rows(values_only=True)
        n = 0
        for ra in a[name].iter_rows(values_only=True):
            n += 1
            rb = next(rows_b, None)
            ra = tuple(v for i, v in enumerate(ra) if i not in drop0)
            if n > 1:
                red = tuple(_redact(v) for v in ra)
                redacted += sum(x != y for x, y in zip(ra, red, strict=True))
                ra = red
            if rb is None:  # served trailing empty rows are not written
                rb = ()
            if _trim(ra) != _trim(rb):
                raise err(f"{name} row {n} differs from the served workbook")
            for v in rb:
                if isinstance(v, str) and (EMAIL_RE.search(v) or PHONE_RE.search(v)):
                    raise err(f"{name} row {n}: e-mail/phone pattern {v[:60]!r}")
        extra = next(rows_b, None)
        if extra is not None and _trim(extra):
            raise err(f"{name}: saved workbook has extra rows")
    a.close()
    b.close()
    if redacted != sum(record["redacted_cells"].values()):
        raise ValueError(f"redacted {redacted} cells, record says otherwise")


def uds_record(path: Path) -> dict:
    """The provenance record stored in a saved workbook's custom properties."""
    with zipfile.ZipFile(path) as zf:
        root = ElementTree.fromstring(zf.read("docProps/custom.xml"))
    for prop in root:
        if prop.get("name") == PROVENANCE_PROP:
            return json.loads("".join(prop.itertext()))
    raise ValueError(f"{path}: no {PROVENANCE_PROP} property")


def _strip_and_verify(served: bytes, url: str) -> tuple[bytes, dict]:
    saved, record = strip_uds_workbook(served, url)
    gc.collect()
    try:
        verify_uds_workbook(served, saved, record)
    except InfoSheetMismatch as exc:
        logger.warning(
            "%s: column deletion failed verification (%s); removing the whole %s sheet",
            url,
            exc,
            record["info_sheet"],
        )
        saved, record = strip_uds_workbook(served, url, whole_sheet=True)
        gc.collect()
        verify_uds_workbook(served, saved, record)
    return saved, record


def _describe(rec: dict) -> str:
    parts = [f"`{s}` (whole sheet removed)" for s in rec["removed_sheets"]]
    for sheet, cols in rec["removed_columns"].items():
        parts.append(f"`{sheet}`: " + ", ".join(f"`{c}`" for c in cols))
    if rec["redacted_cells"]:
        parts.append(
            "pattern redacted in "
            + ", ".join(f"{k} ({v})" for k, v in rec["redacted_cells"].items())
        )
    return "; ".join(parts)


def health_center_patients(force: bool) -> None:
    out = SUB_DIR / "health_center_patients"
    sess = dl.session()
    for name in UDS_FILES:
        dest = out / name
        if dest.exists() and dest.stat().st_size > 0 and not force:
            logger.info("exists, skipping: %s", dest)
            continue
        url = f"{UDS_ROOT}/{name}"
        served = dl.get(sess, url).content
        saved, record = _strip_and_verify(served, url)
        dl.write_bytes_atomic(dest, saved)
        logger.info(
            "%s: %s (served %.1f MB, saved %.1f MB)",
            name,
            _describe(record),
            len(served) / 1024**2,
            len(saved) / 1024**2,
        )
        del served, saved
        gc.collect()

    removal_lines = []
    for name in UDS_FILES:
        path = out / name
        if path.exists():
            rec = uds_record(path)
            removal_lines.append(
                f"`{name}`: {_describe(rec)}. Served file SHA-256 "
                f"{rec['served_sha256']} ({rec['served_bytes']:,} bytes)."
            )
    dl.write_provenance(
        out,
        topic="health/hrsa/health_center_patients",
        script=SCRIPT,
        sources=[
            dl.Source(
                "H80-????.xlsx",
                "HRSA Uniform Data System (UDS), Health Center Program awardees, "
                "one workbook per reporting year 2000-2025 (national); personal "
                "data removed (see the notes), workbook re-saved",
                f"{UDS_ROOT}/H80-{{YYYY}}.xlsx",
                method="scripted fetch, personal data stripped before writing",
            ),
            dl.Source(
                "LAL-????.xlsx",
                "HRSA Uniform Data System (UDS), Health Center Program Look-Alikes, "
                "one workbook per reporting year 2012-2025 (national); personal "
                "data removed (see the notes), workbook re-saved",
                f"{UDS_ROOT}/LAL-{{YYYY}}.xlsx",
                method="scripted fetch, personal data stripped before writing",
            ),
        ],
        landing_page=DOWNLOAD_PAGE
        + " (dataset: Health Center Program Uniform Data System (UDS) Awardees "
        "and Look-Alikes)",
        coverage=(
            "UDS reporting years 2000-2025 (awardees) and 2012-2025 (Look-Alikes), "
            "every health center in the U.S. and territories"
        ),
        citation=(
            "Health Resources and Services Administration, Bureau of Primary "
            "Health Care, Uniform Data System (UDS), data.hrsa.gov."
        ),
        notes=[
            "Personal data (data-model decision 9): the contact / executive "
            "director / project director name, phone, extension, fax and e-mail "
            "columns of the awardee-information sheet, and the free-text comment "
            "columns of the `Edits` sheet (signed by staff with names and phone "
            "numbers), are deleted with openpyxl before writing; an e-mail or "
            "phone-number pattern in any other cell is replaced by `[redacted]`. "
            "Nothing else is removed or changed (cells holding an empty string "
            "are written as empty cells).",
            "These are re-saved workbooks, not the served bytes: the SHA-256 "
            "checksums below are of the saved files, and the served file's "
            "checksum is recorded per file here and in each workbook's custom "
            f"document property `{PROVENANCE_PROP}`. Before writing, the script "
            "checks every cell of every sheet against the served workbook and "
            "that no e-mail address or phone-number pattern remains in any sheet.",
            "HRSA's usage terms: any alteration of the original data is the "
            "user's responsibility.",
            "Removed, per file:",
            *removal_lines,
        ],
    )


RUNNERS = {
    "hpsa_designations": hpsa_designations,
    "mua_designations": mua_designations,
    "health_center_sites": health_center_sites,
    "health_center_patients": health_center_patients,
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--topics", help=f"comma list of {TOPICS}")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for topic in dl.parse_topics(args.topics, TOPICS):
        RUNNERS[topic](args.force)


if __name__ == "__main__":
    main()
