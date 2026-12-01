"""Download CMS data.cms.gov sources for the health domain.

Georgia filters are queries, not changes: each saved page is the API
response, byte for byte. The Medicare enrollment and geographic variation
directories also hold ``dataset_meta.json``: the dataset's
``data-viewer?size=0`` response as served, saved with the pages, which names
the release the pages came from (``data_file_name``, the CSV's modified time
and SHA-1) and lists every column with its type.

Topics (``data/bronze/health/cms/{topic}/``):

- ``medicare_monthly_enrollment`` (C3; feeds ``medicare_enrollment`` and
  ``medicare_dual_eligibles``): Medicare Monthly Enrollment, dataset
  ``d7fabe1e-d19b-4333-9eff-e80e0643f2fd`` (the "latest" pointer), filtered
  to ``BENE_STATE_ABRVTN=GA``: the county rows (``BENE_GEO_LVL=County``,
  ``enrollment_county_p001.json`` ...) and the state rows
  (``BENE_GEO_LVL=State``, ``enrollment_state_p001.json``), paged with
  ``size``/``offset`` (5,000 rows a page) until exhausted. Monthly rows plus
  an annual row per year (``MONTH`` = "Year"), January 2013 to the latest
  release month. The row count is checked against the API's ``/stats``
  count and the (YEAR, MONTH, FIPS) keys for uniqueness; the release name is
  checked before and after paging so every page comes from one release.
  Plus CMS's data dictionary and methodology PDFs, under their served names.
- ``geographic_variation`` (C4; feeds the four Medicare spending and use
  topics): Medicare Geographic Variation by National, State & County, dataset
  ``6219697b-8f6c-4164-bed4-cd9317c58ebc``. Georgia county rows
  (``BENE_GEO_LVL = County`` and ``BENE_GEO_DESC`` starting ``GA-``; 160 a
  year, the 159 counties plus ``GA-UNKNOWN``) in ``gv_county_ga.json`` and
  the Georgia state rows (``BENE_GEO_LVL=State``, ``BENE_GEO_DESC=GA``; one
  per year per age level) in ``gv_state_ga.json``. Plus CMS's data
  dictionary and methods paper PDFs for the release, under their served
  names.

- ``provider_of_services`` (D1, shared: the ``health_facilities`` dimension
  and ``certified_facilities_by_county``): national CSVs kept whole, as
  served. ``qies/``: "Provider of Services File - Quality Improvement and
  Evaluation System" (series ``8ba0f9b4-9493-4aa0-9f82-44ea9468d1b5``, the
  hospital and non-hospital facility file), every quarterly release from
  2020-Q1 to the latest. ``iqies/``: "Provider of Services File - Internet
  Quality Improvement and Evaluation System" (series
  ``086e48c4-87a6-4be1-8823-29e8da8f225b``), every release (from 2023-Q4).
  Release CSV URLs come from the data.cms.gov ``/data.json`` catalog (one
  dataset version per quarter); each CSV is checked against the size and
  SHA-1 its version's ``data-viewer`` metadata gives. CMS has been moving
  provider types from QIES to iQIES quarter by quarter, so a type's rows sit
  in different files over time (see the bronze structure report). Plus the
  documents the releases list (layouts, dictionaries, methodology).
  ``hospital_enrollments/``: Hospital Enrollments (series
  ``f6f6505c-e8b0-4d57-b258-e2b94133aaf2``; carries the Rural Emergency
  Hospital conversion flag), current release only, with its dictionary and
  guidance PDFs.
- ``hospital_care_compare`` (D3, shared: the five hospital quality topics):
  Provider Data Catalog datastore query pages (1,500 rows a page, in
  ``record_number`` order) of the Georgia rows (``state`` = GA) of Hospital
  General Information ``xubh-q36u``, HCAHPS ``dgck-syfz``, Complications and
  Deaths ``ynj2-r877``, Unplanned Hospital Visits ``632h-zaca`` (30-day
  readmission and return-visit measures), Healthcare Associated Infections
  ``77hc-ibv8``, Timely and Effective Care ``yv7e-xc69``, Medicare Spending
  Per Beneficiary ``rrqw-56er`` and the Hospital Readmissions Reduction
  Program ``9n3s-kdb3`` (excess readmission ratios), plus the national
  Footnote Crosswalk ``y9us-9xdf``, each with its metastore record
  (``{slug}_metadata.json``). Plus ``archives/``: the national annual
  hospital archive zips 2019-2026 from the archived-data page's API.
- ``nursing_home_compare`` (D5, shared: the nursing-home rating, deficiency
  and penalty topics): Georgia rows of Provider Information ``4pq5-n9py``,
  Health Deficiencies ``r5ix-sfxw``, Penalties ``g6vv-u9sr``, MDS Quality
  Measures ``djen-97ju`` and Ownership ``y2hd-n93e``, as above.
- ``nursing_home_staffing`` (D5): Payroll Based Journal Daily Nurse Staffing
  (series ``7e0d53ba-8f02-4c66-98a5-14a1c997c50d``), every quarterly release
  2017Q1 to the latest, Georgia rows from the data API
  (``pbj_daily_nurse_staffing_{YYYYQn}_ga_p001.json`` ..., 5,000 rows a page)
  with each release's ``data-viewer`` metadata
  (``..._{YYYYQn}_meta.json``, written last), plus the dictionary and
  methodology PDFs.
- ``home_health_quality`` (``6jpm-sxkc``), ``hospice_quality``
  (``yc9t-dgbk``, ``252m-zfp9``), ``dialysis_facility_quality``
  (``23ew-n7w9``) and ``inpatient_rehab_quality`` (``7t8x-u3ir`` general
  information, ``v9e4-nwhh`` provider data) (D6): Georgia rows of the
  current Provider Data Catalog release, as for the hospital datasets.
- ``medicare_clinicians`` (C6.3): the Doctors and Clinicians National
  Downloadable File (``mj5m-pzi6``), the full national CSV as a dated
  snapshot (``DAC_NationalDownloadableFile_YYYY-MM-DD.csv``, UTC pull date)
  with its metastore record. The phone column (``Telephone Number``; every
  column whose name mentions a phone is dropped, and the pull fails if none
  is found) is removed while streaming the CSV from a scratch copy in
  ``data/_scratch/health/cms/`` (data-model decision 9); nothing else
  changes. A re-run skips a release already saved. The same directory holds
  the Census Geocoder batch requests and responses for each snapshot's
  Georgia practice addresses (``census_geocoder_YYYY-MM-DD_batchNN_*.csv``),
  written by ``src/etl/health/cms/geocode_clinicians.py``; both scripts
  regenerate ``_provenance.md`` through :func:`clinicians_provenance`.

The two Medicare directories are fetched as a unit: when ``dataset_meta.json``
(written last) exists the topic is skipped; ``--force`` deletes the old pages
first. Provider Data Catalog datasets and PBJ quarters are skipped one by one
when their metadata file (written last) exists; CSVs and zips are skipped
when on disk.

Usage:
    uv run python -m src.etl.health.cms.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/cms/download.py"
SUB_DIR = dl.BRONZE_ROOT / "cms"
TOPICS = (
    "medicare_monthly_enrollment",
    "geographic_variation",
    "provider_of_services",
    "hospital_care_compare",
    "nursing_home_compare",
    "nursing_home_staffing",
    "home_health_quality",
    "hospice_quality",
    "dialysis_facility_quality",
    "inpatient_rehab_quality",
    "medicare_clinicians",
)

API = "https://data.cms.gov/data-api/v1/dataset"
PAGE_SIZE = 5000
META_FILE = "dataset_meta.json"
CITATION_ME = "Centers for Medicare & Medicaid Services, Medicare Monthly Enrollment."
CITATION_GV = (
    "Centers for Medicare & Medicaid Services, Medicare Geographic Variation - "
    "by National, State & County."
)

ME_ID = "d7fabe1e-d19b-4333-9eff-e80e0643f2fd"
ME_PAGE = (
    "https://data.cms.gov/summary-statistics-on-beneficiary-enrollment/"
    "medicare-and-medicaid-reports/medicare-monthly-enrollment"
)
ME_DICTIONARY = (
    "https://data.cms.gov/resources/medicare-monthly-enrollment-data-dictionary"
)
ME_METHODOLOGY = (
    "https://data.cms.gov/resources/medicare-monthly-enrollment-methodology"
)
# The PDFs those two resource pages offer as "Download".
ME_DOCS = {
    "https://data.cms.gov/sites/default/files/2025-12/"
    "Medicare%20Monthly%20Enrollment%20Data%20Dictionary.pdf": (
        f"CMS data dictionary for Medicare Monthly Enrollment (from {ME_DICTIONARY})"
    ),
    "https://data.cms.gov/sites/default/files/2024-06/"
    "b7a86e30-1e72-49aa-bf0f-68d6f1206467/MME_RY24_Methodology_20240627_508.pdf": (
        f"CMS methodology for Medicare Monthly Enrollment (from {ME_METHODOLOGY})"
    ),
}
ME_LEVELS = {"county": "County", "state": "State"}

GV_ID = "6219697b-8f6c-4164-bed4-cd9317c58ebc"
GV_PAGE = (
    "https://data.cms.gov/summary-statistics-on-use-and-payments/"
    "medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county"
)
GV_COUNTY_PARAMS = [
    ("filter[a][condition][path]", "BENE_GEO_LVL"),
    ("filter[a][condition][operator]", "="),
    ("filter[a][condition][value]", "County"),
    ("filter[b][condition][path]", "BENE_GEO_DESC"),
    ("filter[b][condition][operator]", "STARTS_WITH"),
    ("filter[b][condition][value]", "GA-"),
]
GV_STATE_PARAMS = [("filter[BENE_GEO_LVL]", "State"), ("filter[BENE_GEO_DESC]", "GA")]
# The 2014-2024 release's documents (linked from the dataset page and the
# data.cms.gov /data.json catalog: describedBy + references).
GV_FILES_ROOT = "https://data.cms.gov/sites/default/files/2026-05"
GV_DICTIONARY_URL = (
    f"{GV_FILES_ROOT}/267755af-8e26-4bcd-a3ea-fef41c96b7fc/2014-2024%20Original"
    "%20Medicare%20Geographic%20Variation%20Data%20Dictionary.pdf"
)
GV_METHODS_URL = (
    f"{GV_FILES_ROOT}/Original%20Medicare%20Geographic%20Variation%20Public%20Use"
    "%20File%20Methods%20Paper.pdf"
)
GV_DOCS = {
    GV_DICTIONARY_URL: (
        "CMS data dictionary for the 2014-2024 Geographic Variation public use file"
    ),
    GV_METHODS_URL: "CMS methods paper for the Geographic Variation public use file",
}


def _query_url(
    dataset: str, params: list[tuple[str, str]], suffix: str = "data"
) -> str:
    """The verbatim (unencoded) query URL recorded in provenance."""
    return f"{API}/{dataset}/{suffix}?" + "&".join(f"{k}={v}" for k, v in params)


def _meta(sess, dataset: str) -> bytes:
    body = dl.get(sess, f"{API}/{dataset}/data-viewer", params={"size": "0"}).content
    meta = json.loads(body)["meta"]
    if not meta.get("success") or "data_file_name" not in meta:
        raise RuntimeError(f"{dataset}: unexpected data-viewer response")
    return body


def _release(meta_body: bytes) -> str:
    return json.loads(meta_body)["meta"]["data_file_name"]


def _count(sess, dataset: str, params: list[tuple[str, str]]) -> int:
    return int(
        dl.get(sess, f"{API}/{dataset}/data/stats", params=params).json()["found_rows"]
    )


def _pages(
    sess, dataset: str, params: list[tuple[str, str]], expected: int
) -> list[bytes]:
    """Every page of a filtered query, as served, until a short page."""
    pages: list[bytes] = []
    offset = 0
    while True:
        query = [*params, ("size", str(PAGE_SIZE)), ("offset", str(offset))]
        body = dl.get(sess, f"{API}/{dataset}/data", params=query).content
        rows = json.loads(body)
        if rows:
            pages.append(body)
        offset += len(rows)
        if len(rows) < PAGE_SIZE:
            break
    if offset != expected:
        raise RuntimeError(f"{dataset}: expected {expected} rows, paged {offset}")
    return pages


def _fresh(out: Path, force: bool, pattern: str) -> bool:
    """True when the topic must be fetched; clears old pages on --force."""
    if (out / META_FILE).exists() and not force:
        logger.info("exists, skipping: %s", out)
        return False
    for old in out.glob(pattern):
        old.unlink()
    (out / META_FILE).unlink(missing_ok=True)
    return True


def _doc_name(url: str) -> str:
    """The served file name of a document URL."""
    return unquote(url.rsplit("/", 1)[1])


def _docs(out: Path, docs: dict[str, str], force: bool) -> list[dl.Source]:
    """Download the documents (skip-existing) and return their provenance rows."""
    sess = dl.session()
    for url in docs:
        dl.download(sess, url, out / _doc_name(url), force=force)
    return [dl.Source(_doc_name(url), desc, url) for url, desc in docs.items()]


def _release_note(out: Path) -> list[str]:
    path = out / META_FILE
    if not path.exists():
        return []
    meta = json.loads(path.read_bytes())["meta"]
    file_meta = meta.get("data_file_meta_data", {})
    modified = dt.datetime.fromtimestamp(
        int(file_meta.get("csvFileModifiedTime", 0)), dt.UTC
    )
    return [
        f"Release: `{meta['data_file_name']}` (from `{META_FILE}`; CSV modified "
        f"{modified:%Y-%m-%d %H:%M} UTC, SHA-1 "
        f"{file_meta.get('csvFileSHA1')}); full file "
        f"https://data.cms.gov{meta['data_file_url']}",
    ]


def medicare_monthly_enrollment(force: bool) -> None:
    out = SUB_DIR / "medicare_monthly_enrollment"
    if _fresh(out, force, "enrollment_*_p*.json"):
        sess = dl.session()
        meta = _meta(sess, ME_ID)
        written: list[tuple[str, bytes]] = []
        for slug, level in ME_LEVELS.items():
            params = [
                ("filter[BENE_STATE_ABRVTN]", "GA"),
                ("filter[BENE_GEO_LVL]", level),
            ]
            expected = _count(sess, ME_ID, params)
            pages = _pages(sess, ME_ID, params, expected)
            rows = [r for body in pages for r in json.loads(body)]
            keys = {(r["YEAR"], r["MONTH"], r["BENE_FIPS_CD"]) for r in rows}
            if len(keys) != len(rows):
                raise RuntimeError(
                    f"{level}: duplicate (YEAR, MONTH, FIPS) keys across pages"
                )
            logger.info("%s rows: %d in %d page(s)", level, len(rows), len(pages))
            written += [
                (f"enrollment_{slug}_p{i:03d}.json", b) for i, b in enumerate(pages, 1)
            ]
        if _release(_meta(sess, ME_ID)) != _release(meta):
            raise RuntimeError("a new release was published while paging; re-run")
        for name, body in written:
            dl.write_bytes_atomic(out / name, body)
        dl.write_bytes_atomic(out / META_FILE, meta)
    sources = [
        dl.Source(
            f"enrollment_{slug}_p???.json",
            f"Medicare Monthly Enrollment, Georgia {level.lower()} rows, API pages of "
            f"{PAGE_SIZE} rows (offset 0, {PAGE_SIZE}, ...), as served",
            _query_url(
                ME_ID,
                [
                    ("filter[BENE_STATE_ABRVTN]", "GA"),
                    ("filter[BENE_GEO_LVL]", level),
                    ("size", str(PAGE_SIZE)),
                    ("offset", "{0,5000,...}"),
                ],
            ),
            method="scripted fetch, data.cms.gov data API (Georgia filter)",
        )
        for slug, level in ME_LEVELS.items()
    ]
    sources += _docs(out, ME_DOCS, force)
    sources.append(
        dl.Source(
            META_FILE,
            "The dataset's data-viewer metadata (release "
            "file name, columns and types), as served",
            f"{API}/{ME_ID}/data-viewer?size=0",
        )
    )
    dl.write_provenance(
        out,
        topic="health/cms/medicare_monthly_enrollment",
        script=SCRIPT,
        sources=sources,
        landing_page=ME_PAGE,
        coverage=(
            "Georgia state and county rows, monthly plus one annual row per year "
            '(`MONTH` = "Year"), January 2013 to the release month in '
            "`dataset_meta.json`"
        ),
        citation=CITATION_ME,
        notes=[
            *_release_note(out),
            f'Dataset `{ME_ID}` is data.cms.gov\'s "latest" pointer; it moves to '
            "each new monthly release, and every release carries the full history "
            "from 2013. Re-run with `--force` to replace the pages with a newer "
            "release.",
            "Page files concatenate to the full result; the row count was checked "
            "against the API's `/data/stats` `found_rows`.",
        ],
    )


def geographic_variation(force: bool) -> None:
    out = SUB_DIR / "geographic_variation"
    if _fresh(out, force, "gv_*_ga.json"):
        sess = dl.session()
        meta = _meta(sess, GV_ID)
        for name, params in (
            ("gv_county_ga.json", GV_COUNTY_PARAMS),
            ("gv_state_ga.json", GV_STATE_PARAMS),
        ):
            expected = _count(sess, GV_ID, params)
            pages = _pages(sess, GV_ID, params, expected)
            if len(pages) != 1:
                raise RuntimeError(f"{name}: {expected} rows need {len(pages)} pages")
            logger.info("%s: %d rows", name, expected)
            dl.write_bytes_atomic(out / name, pages[0])
        dl.write_bytes_atomic(out / META_FILE, meta)
    doc_sources = _docs(out, GV_DOCS, force)
    sources = [
        dl.Source(
            "gv_county_ga.json",
            "Medicare Geographic Variation, Georgia county rows (BENE_GEO_LVL = "
            "County, BENE_GEO_DESC starts with GA-), one API response as served",
            _query_url(GV_ID, [*GV_COUNTY_PARAMS, ("size", str(PAGE_SIZE))]),
            method="scripted fetch, data.cms.gov data API (Georgia filter)",
        ),
        dl.Source(
            "gv_state_ga.json",
            "Medicare Geographic Variation, Georgia state rows (BENE_GEO_LVL = State, "
            "BENE_GEO_DESC = GA), one API response as served",
            _query_url(GV_ID, [*GV_STATE_PARAMS, ("size", str(PAGE_SIZE))]),
            method="scripted fetch, data.cms.gov data API (Georgia filter)",
        ),
        *doc_sources,
        dl.Source(
            META_FILE,
            "The dataset's data-viewer metadata (release file name, "
            "columns and types), as served",
            f"{API}/{GV_ID}/data-viewer?size=0",
        ),
    ]
    dl.write_provenance(
        out,
        topic="health/cms/geographic_variation",
        script=SCRIPT,
        sources=sources,
        landing_page=GV_PAGE,
        coverage=(
            "Georgia county rows (All ages only) and state rows (All, <65, >=65), "
            "2014-2024 (2024 released 2026-05-15)"
        ),
        citation=CITATION_GV,
        notes=[
            *_release_note(out),
            f'Dataset `{GV_ID}` is data.cms.gov\'s "latest" pointer to the '
            "2014-2024 release; the data API serves the same rows as the national CSV.",
            "The national and other states' rows were not pulled (the national CSV "
            "linked from `dataset_meta.json` has them).",
        ],
    )


# --- data.cms.gov dataset series (versions from the /data.json catalog) -----

CATALOG_URL = "https://data.cms.gov/data.json"
RESOURCES_API = "https://data.cms.gov/data-api/v1/dataset-resources"
DOC_SUFFIXES = (".pdf", ".xlsx", ".docx", ".zip")

POS_SERIES = {
    # subdirectory: (catalog series title, "latest" dataset id, first year)
    "qies": (
        "Provider of Services File - Quality Improvement and Evaluation System",
        "8ba0f9b4-9493-4aa0-9f82-44ea9468d1b5",
        2020,
    ),
    "iqies": (
        "Provider of Services File - Internet Quality Improvement and "
        "Evaluation System",
        "086e48c4-87a6-4be1-8823-29e8da8f225b",
        2020,
    ),
}
POS_PAGES = {
    "qies": "https://data.cms.gov/provider-characteristics/hospitals-and-other-"
    "facilities/provider-of-services-file-quality-improvement-and-evaluation-system",
    "iqies": "https://data.cms.gov/provider-characteristics/hospitals-and-other-"
    "facilities/provider-of-services-file-internet-quality-improvement-and-"
    "evaluation-system",
}
HOSP_ENROLL_ID = "f6f6505c-e8b0-4d57-b258-e2b94133aaf2"
HOSP_ENROLL_PAGE = (
    "https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/"
    "hospital-enrollments"
)
PBJ_SERIES = "Payroll Based Journal Daily Nurse Staffing"
PBJ_ID = "7e0d53ba-8f02-4c66-98a5-14a1c997c50d"
PBJ_PAGE = (
    "https://data.cms.gov/quality-of-care/payroll-based-journal-daily-nurse-staffing"
)


@dataclass(frozen=True)
class Version:
    """One release of a data.cms.gov dataset series, from the catalog."""

    label: str  # the catalog title's date suffix, e.g. "2026-07-01"
    period: str  # the release's quarter from its temporal start, e.g. "2026Q3"
    uuid: str  # the version's data-api dataset id
    csv_url: str  # the release CSV (catalog distribution downloadURL)


def _catalog(sess) -> dict:
    return dl.get(sess, CATALOG_URL, timeout=600).json()


def _versions(catalog: dict, series: str, latest_id: str) -> list[Version]:
    """Every release of ``series`` in the catalog, oldest first."""
    out = []
    for ds in catalog["dataset"]:
        title = ds["title"]
        if not title.startswith(f"{series} : "):
            continue
        dist = ds.get("distribution", [])
        csvs = [x["downloadURL"] for x in dist if x.get("mediaType") == "text/csv"]
        apis = [
            re.search(r"/dataset/([0-9a-f-]{36})/", x["accessURL"]).group(1)
            for x in dist
            if x.get("format") == "API"
        ]
        if len(csvs) != 1 or not apis:
            raise RuntimeError(f"{title}: expected one CSV and an API distribution")
        # The newest release lists the series' "latest" id and its own id.
        uuid = next((a for a in apis if a != latest_id), apis[0])
        start = dt.date.fromisoformat(ds["temporal"][0]["startDate"])
        period = f"{start.year}Q{(start.month - 1) // 3 + 1}"
        out.append(Version(title.split(" : ", 1)[1], period, uuid, csvs[0]))
    out.sort(key=lambda v: (v.period, v.label))
    periods = [v.period for v in out]
    if len(set(periods)) != len(periods):
        raise RuntimeError(f"{series}: two releases share a quarter: {periods}")
    return out


def _resources(sess, uuid: str) -> list[dict]:
    """The dataset-resources list of a release (its CSV and documents)."""
    return dl.get(sess, f"{RESOURCES_API}/{uuid}").json()["data"]


def _sha1(path: Path) -> str:
    digest = hashlib.sha1()  # noqa: S324 - CMS publishes SHA-1 checksums
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download_release(sess, version: Version, dest: Path, force: bool) -> None:
    """Download a release CSV and check it against CMS's size and SHA-1."""
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest)
        return
    file_meta = json.loads(_meta(sess, version.uuid))["meta"]["data_file_meta_data"]
    dl.download(sess, version.csv_url, dest, force=True, timeout=900)
    size, sha1 = file_meta.get("csvFileSize"), file_meta.get("csvFileSHA1")
    if size is not None and dest.stat().st_size != int(size):
        dest.unlink()
        raise RuntimeError(f"{dest.name}: {dest.stat().st_size} bytes, CMS says {size}")
    if sha1 and _sha1(dest) != sha1:
        dest.unlink()
        raise RuntimeError(f"{dest.name}: SHA-1 differs from CMS's {sha1}")


def _docs_of(sess, uuids: list[str], data_urls: set[str]) -> dict[str, str]:
    """{url: resource name} of every document the releases list (deduplicated)."""
    docs: dict[str, str] = {}
    for uuid in uuids:
        for res in _resources(sess, uuid):
            url = res["downloadURL"]
            if url in data_urls or not url.lower().endswith(DOC_SUFFIXES):
                continue
            docs.setdefault(url, res["name"])
    return docs


def _doc_file_names(urls: list[str]) -> dict[str, str]:
    """Served file name per URL; a name two URLs share gets its upload month."""
    names = {u: _doc_name(u) for u in urls}
    counts = collections.Counter(names.values())
    for url, name in names.items():
        if counts[name] > 1:
            month = re.search(r"/files/(\d{4}-\d{2})/", url).group(1)
            names[url] = f"{month}_{name}"
    return names


def provider_of_services(force: bool) -> None:
    out = SUB_DIR / "provider_of_services"
    sess = dl.session()
    catalog = _catalog(sess)
    sources: list[dl.Source] = []
    notes: list[str] = []
    for sub, (series, latest_id, first_year) in POS_SERIES.items():
        versions = [
            v
            for v in _versions(catalog, series, latest_id)
            if int(v.period[:4]) >= first_year
        ]
        for v in versions:
            dest = out / sub / _doc_name(v.csv_url)
            _download_release(sess, v, dest, force)
            sources.append(
                dl.Source(
                    f"{sub}/{dest.name}",
                    f"{series}, {v.period} release (catalog version "
                    f"{v.label}, data-api id `{v.uuid}`), national CSV as served",
                    v.csv_url,
                )
            )
        data_urls = {v.csv_url for v in versions}
        docs = _docs_of(sess, [v.uuid for v in versions], data_urls)
        names = _doc_file_names(list(docs))
        for url, res_name in docs.items():
            dl.download(sess, url, out / sub / names[url], force=force)
            sources.append(
                dl.Source(
                    f"{sub}/{names[url]}",
                    f"CMS document listed with the {series} releases: {res_name}",
                    url,
                )
            )
        notes.append(
            f"`{sub}/`: {series} (series `{latest_id}`), every quarterly release "
            f"from {versions[0].period} to {versions[-1].period} "
            f"({len(versions)} files); each CSV was checked against the size and "
            "SHA-1 in its release's data-api `data-viewer` metadata."
        )
    # Hospital Enrollments: the current release only.
    meta = json.loads(_meta(sess, HOSP_ENROLL_ID))["meta"]
    current = f"https://data.cms.gov{meta['data_file_url']}"
    resources = _resources(sess, HOSP_ENROLL_ID)
    if current not in {r["downloadURL"] for r in resources}:
        raise RuntimeError("Hospital Enrollments: data file not in its resources")
    he_dir = out / "hospital_enrollments"
    dest = he_dir / _doc_name(current)
    if not dest.exists() or force:
        for old in he_dir.glob("Hospital_Enrollments_*.csv"):
            old.unlink()
    dl.download(sess, current, dest, force=force)
    sources.append(
        dl.Source(
            f"hospital_enrollments/{dest.name}",
            f"Hospital Enrollments, current release ({meta['data_file_name']}; "
            f"series `{HOSP_ENROLL_ID}`), national CSV as served",
            current,
        )
    )
    for res in resources:
        url = res["downloadURL"]
        if url.lower().endswith(".pdf"):
            dl.download(sess, url, he_dir / _doc_name(url), force=force)
            sources.append(
                dl.Source(
                    f"hospital_enrollments/{_doc_name(url)}",
                    f"CMS document listed with Hospital Enrollments: {res['name']}",
                    url,
                )
            )
    dl.write_provenance(
        out,
        topic="health/cms/provider_of_services",
        script=SCRIPT,
        sources=sources,
        landing_page=(
            f"{POS_PAGES['qies']} ; {POS_PAGES['iqies']} ; {HOSP_ENROLL_PAGE} "
            f"(release lists: {CATALOG_URL})"
        ),
        coverage=(
            "National facility rows. POS QIES and iQIES: every quarterly release "
            "from 2020 to the latest (iQIES starts with its first release); "
            "Hospital Enrollments: the current release only"
        ),
        citation=(
            "Centers for Medicare & Medicaid Services, Provider of Services File "
            "(QIES and iQIES) and Hospital Enrollments, data.cms.gov."
        ),
        notes=[
            *notes,
            "Release CSV URLs come from each release's `distribution` "
            f"(`downloadURL`) in the data.cms.gov catalog {CATALOG_URL}; the "
            "documents from each release's "
            f"`{RESOURCES_API}/{{id}}` list.",
            "Hospital Enrollments is a monthly snapshot without history in bronze: "
            "a re-run replaces the CSV with the then-current release.",
        ],
    )


# --- Provider Data Catalog (Care Compare) ------------------------------------

PDC_ROOT = "https://data.cms.gov/provider-data"
PDC_QUERY = f"{PDC_ROOT}/api/1/datastore/query"
PDC_ITEM = f"{PDC_ROOT}/api/1/metastore/schemas/dataset/items"
PDC_LIMIT = 1500  # the datastore's maximum page size
PDC_GA = [
    ("conditions[0][property]", "state"),
    ("conditions[0][value]", "GA"),
    ("conditions[0][operator]", "="),
]
PDC_SORT = [
    ("sorts[0][property]", "record_number"),
    ("sorts[0][order]", "asc"),
    ("rowIds", "true"),
]
PDC_CITATION = "Centers for Medicare & Medicaid Services, Provider Data Catalog"

HOSPITAL_DATASETS = {
    "hospital_general_information": "xubh-q36u",
    "hcahps_hospital": "dgck-syfz",
    "complications_and_deaths_hospital": "ynj2-r877",
    "unplanned_hospital_visits_hospital": "632h-zaca",
    "healthcare_associated_infections_hospital": "77hc-ibv8",
    "timely_and_effective_care_hospital": "yv7e-xc69",
    "medicare_spending_per_beneficiary_hospital": "rrqw-56er",
    "hospital_readmissions_reduction_program": "9n3s-kdb3",
}
# National only (no state column): decodes every hospital file's footnote codes.
HOSPITAL_FOOTNOTES = {"footnote_crosswalk": "y9us-9xdf"}
ARCHIVE_API = f"{PDC_ROOT}/api/1/archive/aggregate/theme/hospitals/relative"
ARCHIVE_YEARS = range(2019, 2027)
NURSING_HOME_DATASETS = {
    "provider_information": "4pq5-n9py",
    "health_deficiencies": "r5ix-sfxw",
    "penalties": "g6vv-u9sr",
    "mds_quality_measures": "djen-97ju",
    "ownership": "y2hd-n93e",
}
FACILITY_TYPE_DATASETS = {
    "home_health_quality": {"home_health_care_agencies": "6jpm-sxkc"},
    "hospice_quality": {
        "hospice_general_information": "yc9t-dgbk",
        "hospice_provider_data": "252m-zfp9",
    },
    "dialysis_facility_quality": {"dialysis_facility_listing": "23ew-n7w9"},
    "inpatient_rehab_quality": {
        "irf_general_information": "7t8x-u3ir",
        "irf_provider_data": "v9e4-nwhh",
    },
}


def _pdc_item(sess, dataset: str) -> bytes:
    body = dl.get(sess, f"{PDC_ITEM}/{dataset}").content
    if json.loads(body).get("identifier") != dataset:
        raise RuntimeError(f"{dataset}: unexpected metastore response")
    return body


def _pdc_pages(sess, dataset: str, georgia: bool) -> list[bytes]:
    """Every page of the dataset's (Georgia) rows, as served, in record order.

    The first page also carries the datastore ``schema`` block (column
    types and descriptions); later pages leave it out.
    """
    conditions = PDC_GA if georgia else []
    pages: list[bytes] = []
    seen: set[str] = set()
    expected = None
    offset = 0
    while expected is None or offset < expected:
        query = [
            *conditions,
            *PDC_SORT,
            ("limit", str(PDC_LIMIT)),
            ("offset", str(offset)),
            ("count", "true"),
            ("schema", "true" if offset == 0 else "false"),
        ]
        body = dl.get(sess, f"{PDC_QUERY}/{dataset}/0", params=query).content
        page = json.loads(body)
        expected = int(page["count"])
        rows = page["results"]
        if georgia and any(r["state"] != "GA" for r in rows):
            raise RuntimeError(f"{dataset}: non-GA row in a Georgia page")
        seen.update(r["record_number"] for r in rows)
        pages.append(body)
        offset += len(rows)
        if not rows:
            break
    if offset != expected or len(seen) != expected:
        raise RuntimeError(
            f"{dataset}: count {expected}, paged {offset}, distinct {len(seen)}"
        )
    return pages


def _pdc_query_url(dataset: str, georgia: bool) -> str:
    params = [*(PDC_GA if georgia else []), *PDC_SORT, ("limit", str(PDC_LIMIT))]
    params += [
        ("offset", "{0,1500,...}"),
        ("count", "true"),
        ("schema", "{true on the first page, false after}"),
    ]
    return f"{PDC_QUERY}/{dataset}/0?" + "&".join(f"{k}={v}" for k, v in params)


def _pdc_fetch(out: Path, slug: str, dataset: str, georgia: bool, force: bool):
    """Pages + metastore item of one dataset; skipped when the item exists."""
    item_path = out / f"{slug}_metadata.json"
    if item_path.exists() and not force:
        logger.info("exists, skipping: %s", item_path)
        return
    for old in out.glob(f"{slug}_*p???.json"):
        old.unlink()
    sess = dl.session()
    item = _pdc_item(sess, dataset)
    pages = _pdc_pages(sess, dataset, georgia)
    if json.loads(_pdc_item(sess, dataset))["modified"] != json.loads(item)["modified"]:
        raise RuntimeError(f"{dataset}: a new release was published while paging")
    tag = "ga" if georgia else "all"
    for i, body in enumerate(pages, 1):
        dl.write_bytes_atomic(out / f"{slug}_{tag}_p{i:03d}.json", body)
    dl.write_bytes_atomic(item_path, item)
    logger.info("%s (%s): %d page(s)", slug, dataset, len(pages))


def _pdc_sources(out: Path, slug: str, dataset: str, georgia: bool) -> list[dl.Source]:
    item_path = out / f"{slug}_metadata.json"
    title = json.loads(item_path.read_bytes())["title"] if item_path.exists() else slug
    tag = "ga" if georgia else "all"
    scope = "Georgia rows (`state` = GA)" if georgia else "every row (national)"
    return [
        dl.Source(
            f"{slug}_{tag}_p???.json",
            f"{title} (`{dataset}`), {scope}, datastore query pages of up to "
            f"{PDC_LIMIT} rows in `record_number` order, as served",
            _pdc_query_url(dataset, georgia),
            method="scripted fetch, Provider Data Catalog datastore API"
            + (" (Georgia filter)" if georgia else ""),
        ),
        dl.Source(
            item_path.name,
            f"{title}: the dataset's metastore record (release dates, "
            "download URL, description), as served",
            f"{PDC_ITEM}/{dataset}",
        ),
    ]


def _pdc_release_notes(out: Path, datasets: dict[str, str]) -> list[str]:
    notes = []
    for slug, dataset in datasets.items():
        path = out / f"{slug}_metadata.json"
        if not path.exists():
            continue
        item = json.loads(path.read_bytes())
        url = item["distribution"][0]["downloadURL"]
        notes.append(
            f"`{dataset}` {item['title']}: modified {item.get('modified')}, "
            f"released {item.get('released')}; the full national CSV of this "
            f"release is {url}"
        )
    return notes


def _pdc_dictionaries(
    out: Path, datasets: dict[str, str], force: bool
) -> list[dl.Source]:
    """Download each dataset's data dictionary (its ``describedBy``), once per URL."""
    urls: dict[str, list[str]] = {}
    for slug, dataset in datasets.items():
        path = out / f"{slug}_metadata.json"
        if not path.exists():
            continue
        for dist in json.loads(path.read_bytes())["distribution"]:
            if dist.get("describedBy"):
                urls.setdefault(dist["describedBy"], []).append(dataset)
    names = {_doc_name(u) for u in urls}
    if len(names) != len(urls):
        raise RuntimeError(f"two dictionaries share a file name: {sorted(urls)}")
    sess = dl.session()
    sources = []
    for url, ids in urls.items():
        dl.download(sess, url, out / _doc_name(url), force=force)
        sources.append(
            dl.Source(
                _doc_name(url),
                "CMS data dictionary named by the metastore record "
                f"(`describedBy`) of {', '.join(f'`{i}`' for i in ids)}",
                url,
            )
        )
    return sources


def _pdc_topic(
    out: Path,
    topic: str,
    datasets: dict[str, str],
    force: bool,
    *,
    national: dict[str, str] | None = None,
    coverage: str,
    extra_sources: list[dl.Source] = (),
    extra_notes: list[str] = (),
) -> None:
    national = national or {}
    sources: list[dl.Source] = []
    for slug, dataset in datasets.items():
        _pdc_fetch(out, slug, dataset, True, force)
        sources += _pdc_sources(out, slug, dataset, True)
    for slug, dataset in national.items():
        _pdc_fetch(out, slug, dataset, False, force)
        sources += _pdc_sources(out, slug, dataset, False)
    sources += _pdc_dictionaries(out, {**datasets, **national}, force)
    landing = " ; ".join(
        f"{PDC_ROOT}/dataset/{d}" for d in [*datasets.values(), *national.values()]
    )
    dl.write_provenance(
        out,
        topic=topic,
        script=SCRIPT,
        sources=[*sources, *extra_sources],
        landing_page=landing,
        coverage=coverage,
        citation=f"{PDC_CITATION} (Care Compare), data.cms.gov/provider-data.",
        notes=[
            *_pdc_release_notes(out, {**datasets, **national}),
            "Each dataset is a current snapshot (CMS replaces it at each refresh); "
            "a dataset is skipped when its `_metadata.json` (written last) exists, "
            "and `--force` replaces its pages with the then-current release. The "
            "page count was checked against the query's `count` and the distinct "
            "`record_number`s, and the release date before and after paging.",
            *extra_notes,
        ],
    )


def hospital_care_compare(force: bool) -> None:
    out = SUB_DIR / "hospital_care_compare"
    sess = dl.session()
    listing = dl.get(sess, ARCHIVE_API).json()["data"]
    annual = {
        int(x["date"][:4]): x
        for x in listing
        if x["type"] == "annual_theme" and int(x["date"][:4]) in ARCHIVE_YEARS
    }
    missing = sorted(set(ARCHIVE_YEARS) - set(annual))
    if missing:
        raise RuntimeError(f"hospital archives: no annual zip for {missing}")
    archive_sources = []
    archive_notes = []
    for year, x in sorted(annual.items()):
        url = f"https://data.cms.gov{x['url']}"
        dest = out / "archives" / _doc_name(url)
        dl.download(sess, url, dest, force=force, timeout=900)
        if dest.stat().st_size != int(x["size"]):
            archive_notes.append(
                f"`archives/{dest.name}`: {dest.stat().st_size} bytes on disk, the "
                f"archive list now says {x['size']} (a newer build; `--force` "
                "re-downloads)"
            )
        archive_sources.append(
            dl.Source(
                f"archives/{dest.name}",
                f"Care Compare hospitals annual archive {year} ({x['name']}; "
                f"archive date {x['date']}), national zip as served",
                url,
            )
        )
    _pdc_topic(
        out,
        "health/cms/hospital_care_compare",
        HOSPITAL_DATASETS,
        force,
        national=HOSPITAL_FOOTNOTES,
        coverage=(
            "Current release: Georgia hospital rows of eight hospital datasets, plus "
            "the national footnote crosswalk. History: the national annual "
            f"hospital archive zips {ARCHIVE_YEARS[0]}-{ARCHIVE_YEARS[-1]}"
        ),
        extra_sources=archive_sources,
        extra_notes=[
            "Annual archive zips are listed by "
            f"{ARCHIVE_API} (page: {PDC_ROOT}/archived-data/hospitals); each "
            "bundles every hospital-theme release CMS published that year. The "
            "current year's zip grows with each release (re-pull with `--force`).",
            *archive_notes,
        ],
    )


def nursing_home_compare(force: bool) -> None:
    _pdc_topic(
        SUB_DIR / "nursing_home_compare",
        "health/cms/nursing_home_compare",
        NURSING_HOME_DATASETS,
        force,
        coverage="Current release: Georgia nursing home rows of five datasets",
    )


def _facility_type(topic: str):
    def run(force: bool) -> None:
        _pdc_topic(
            SUB_DIR / topic,
            f"health/cms/{topic}",
            FACILITY_TYPE_DATASETS[topic],
            force,
            coverage="Current release: Georgia rows",
        )

    run.__name__ = topic
    return run


# --- Payroll-Based Journal daily nurse staffing ------------------------------


def nursing_home_staffing(force: bool) -> None:
    out = SUB_DIR / "nursing_home_staffing"
    sess = dl.session()
    versions = _versions(_catalog(sess), PBJ_SERIES, PBJ_ID)
    sources: list[dl.Source] = []
    for v in versions:
        stem = f"pbj_daily_nurse_staffing_{v.period}"
        meta_path = out / f"{stem}_meta.json"
        state_col = None
        if not meta_path.exists() or force:
            for old in out.glob(f"{stem}_ga_p???.json"):
                old.unlink()
            meta = _meta(sess, v.uuid)
            headers = json.loads(meta)["meta"]["headers"]
            state_col = next(h for h in headers if h.upper() == "STATE")
            params = [(f"filter[{state_col}]", "GA")]
            pages = _pages(sess, v.uuid, params, _count(sess, v.uuid, params))
            rows = [r for body in pages for r in json.loads(body)]
            prov = next(h for h in headers if h.upper() == "PROVNUM")
            day = next(h for h in headers if h.upper() == "WORKDATE")
            if len({(r[prov], r[day]) for r in rows}) != len(rows):
                raise RuntimeError(f"{v.period}: duplicate (PROVNUM, WorkDate) rows")
            if _release(_meta(sess, v.uuid)) != _release(meta):
                raise RuntimeError(f"{v.period}: release changed while paging")
            for i, body in enumerate(pages, 1):
                dl.write_bytes_atomic(out / f"{stem}_ga_p{i:03d}.json", body)
            dl.write_bytes_atomic(meta_path, meta)
            logger.info("%s: %d rows in %d page(s)", v.period, len(rows), len(pages))
        headers = json.loads(meta_path.read_bytes())["meta"]["headers"]
        state_col = next(h for h in headers if h.upper() == "STATE")
        sources += [
            dl.Source(
                f"{stem}_ga_p???.json",
                f"{PBJ_SERIES}, {v.period} release (catalog version {v.label}; "
                f"`{_release(meta_path.read_bytes())}`), Georgia rows, API pages of "
                f"{PAGE_SIZE} rows, as served",
                _query_url(
                    v.uuid,
                    [
                        (f"filter[{state_col}]", "GA"),
                        ("size", str(PAGE_SIZE)),
                        ("offset", "{0,5000,...}"),
                    ],
                ),
                method="scripted fetch, data.cms.gov data API (Georgia filter)",
            ),
            dl.Source(
                meta_path.name,
                f"The {v.period} release's data-viewer metadata (file name, "
                "columns, types, size and SHA-1 of the national CSV), as served",
                f"{API}/{v.uuid}/data-viewer?size=0",
            ),
        ]
    latest = versions[-1]
    docs = _docs_of(sess, [latest.uuid], {latest.csv_url})
    for url, name in docs.items():
        dl.download(sess, url, out / _doc_name(url), force=force)
        sources.append(dl.Source(_doc_name(url), f"CMS document: {name}", url))
    dl.write_provenance(
        out,
        topic="health/cms/nursing_home_staffing",
        script=SCRIPT,
        sources=sources,
        landing_page=f"{PBJ_PAGE} (release list: {CATALOG_URL})",
        coverage=(
            f"Georgia nursing home x day rows, {versions[0].period} to "
            f"{versions[-1].period} (one data.cms.gov release per quarter)"
        ),
        citation=f"Centers for Medicare & Medicaid Services, {PBJ_SERIES}.",
        notes=[
            "Each quarter is its own data.cms.gov dataset version; the version ids "
            f"come from the catalog {CATALOG_URL} (series `{PBJ_ID}`). Every "
            "quarter's pages were checked against `/data/stats` `found_rows` and "
            "for unique (PROVNUM, WorkDate) keys.",
            "The state column is `state` in some releases and `STATE` in others; "
            "each URL above uses the release's own spelling.",
        ],
    )


# --- Doctors and Clinicians National Downloadable File -----------------------

CLINICIANS_ID = "mj5m-pzi6"
CLINICIANS_DIR = SUB_DIR / "medicare_clinicians"
CLINICIANS_STEM = "DAC_NationalDownloadableFile"
SCRATCH = Path("data/_scratch/health/cms")
PHONE_PATTERN = re.compile(r"phone|telephone|\bfax\b", re.IGNORECASE)

# Census Geocoder batch geocoding of the clinicians' Georgia practice
# addresses (geocode_clinicians.py; decision 2a, 2026-10-29). Current address
# ranges, 2020 Census geographies (2020 counties, tracts and blocks).
GEOCODER_URL = "https://geocoding.geo.census.gov/geocoder/geographies/addressbatch"
GEOCODER_BENCHMARK = "Public_AR_Current"
GEOCODER_VINTAGE = "Census2020_Current"
GEOCODER_PREFIX = "census_geocoder"
GEOCODER_SCRIPT = "src/etl/health/cms/geocode_clinicians.py"


def medicare_clinicians(force: bool) -> None:
    out = CLINICIANS_DIR
    sess = dl.session()
    item = _pdc_item(sess, CLINICIANS_ID)
    meta = json.loads(item)
    url = meta["distribution"][0]["downloadURL"]
    stem = Path(_doc_name(url)).stem
    if stem != CLINICIANS_STEM:
        raise RuntimeError(f"file name changed: {stem} (expected {CLINICIANS_STEM})")
    saved = sorted(out.glob(f"{stem}_metadata_*.json"))
    if (
        saved
        and not force
        and json.loads(saved[-1].read_bytes())["modified"] == meta["modified"]
    ):
        logger.info("release %s already saved: %s", meta["modified"], saved[-1])
    else:
        date = dl.today()
        raw = SCRATCH / f"{stem}_{date}_raw.csv"
        dl.download(sess, url, raw, force=True, timeout=900)
        with raw.open(encoding="utf-8", newline="") as fh:
            header = next(csv.reader(fh))
        phones = [h for h in header if PHONE_PATTERN.search(h)]
        if not phones:
            raise RuntimeError(f"no phone column found in {header}")
        dropped = dl.drop_csv_columns(raw, out / f"{stem}_{date}.csv", phones)
        logger.info("dropped %s", dropped)
        raw.unlink()
        dl.write_bytes_atomic(out / f"{stem}_metadata_{date}.json", item)
    clinicians_provenance(SCRIPT)


def _geocoder_sources(out: Path, date: str) -> list[dl.Source]:
    """The Census Geocoder batch files of one snapshot (none if not geocoded)."""
    base = f"{GEOCODER_PREFIX}_{date}_batch*"
    if not sorted(out.glob(f"{base}_request.csv")):
        return []
    params = (
        f"POST multipart form: addressFile = the request file, benchmark = "
        f"`{GEOCODER_BENCHMARK}`, vintage = `{GEOCODER_VINTAGE}`"
    )
    return [
        dl.Source(
            f"{base}_request.csv",
            f"Census Geocoder batch request: the distinct Georgia practice "
            f"addresses of the {date} snapshot (Unique ID, street = `adr_ln_1`, "
            "`City/Town`, `State`, 5-digit ZIP; no header), as sent",
            GEOCODER_URL,
            method=f"generated by `{GEOCODER_SCRIPT}`; {params}",
        ),
        dl.Source(
            f"{base}_response.csv",
            "Census Geocoder batch response to the request file of the same "
            "batch, as served (2020 Census state, county, tract and block "
            "of each matched address)",
            GEOCODER_URL,
            method=f"scripted POST; {params}",
        ),
    ]


def clinicians_provenance(script: str) -> None:
    """Regenerate the clinicians directory's ``_provenance.md``: every
    snapshot's CSV and metastore record, and its Census Geocoder batches."""
    out = CLINICIANS_DIR
    stem = CLINICIANS_STEM
    sources = []
    for path in sorted(out.glob(f"{stem}_metadata_*.json")):
        date = path.stem.rsplit("_", 1)[1]
        m = json.loads(path.read_bytes())
        sources += [
            dl.Source(
                f"{stem}_{date}.csv",
                f"{m['title']} (`{CLINICIANS_ID}`), release modified "
                f"{m['modified']}, full national CSV with the phone column "
                "(`Telephone Number`) removed before writing",
                m["distribution"][0]["downloadURL"],
                method="scripted fetch; phone column dropped (data-model decision 9)",
            ),
            dl.Source(
                path.name,
                f"The dataset's metastore record at the {date} pull, as served",
                f"{PDC_ITEM}/{CLINICIANS_ID}",
            ),
            *_geocoder_sources(out, date),
        ]
    dl.write_provenance(
        out,
        topic="health/cms/medicare_clinicians",
        script=script,
        sources=sources,
        landing_page=f"{PDC_ROOT}/dataset/{CLINICIANS_ID}",
        coverage=(
            "National: every Medicare-enrolled clinician x enrollment x group x "
            "practice address, one dated snapshot per pull"
        ),
        citation=(
            f"{PDC_CITATION}, Doctors and Clinicians National Downloadable File."
        ),
        notes=[
            "Snapshot-only source: CMS replaces the file monthly and keeps no "
            "history, so each pull is saved under the pull date (UTC). A re-run "
            "skips a release already saved (same metastore `modified`).",
            "The only change from the served file: every column whose name "
            "mentions a phone (`Telephone Number`) was removed by streaming the "
            "CSV through `_download.drop_csv_columns` (values re-quoted "
            "minimally, rows otherwise unchanged).",
            f"Census Geocoder batches (`{GEOCODER_PREFIX}_<snapshot>_batchNN_"
            f"request.csv` / `_response.csv`, `{GEOCODER_SCRIPT}`): each "
            "snapshot's distinct Georgia practice addresses (street, city, "
            "state, ZIP5; rows without a street are not sent), sorted by "
            "Unique ID (the first 16 hex digits of the SHA-1 of "
            "`street|city|state|zip5`, upper-cased with whitespace collapsed) "
            "and sent in batches of at most 10,000, "
            f"one at a time, to {GEOCODER_URL} (no token) with benchmark "
            f"`{GEOCODER_BENCHMARK}` (current address ranges) and vintage "
            f"`{GEOCODER_VINTAGE}` (2020 Census counties, tracts and blocks). "
            "Responses are kept as served; an existing batch is skipped "
            "unless `--force`.",
        ],
    )


RUNNERS = {
    "medicare_monthly_enrollment": medicare_monthly_enrollment,
    "geographic_variation": geographic_variation,
    "provider_of_services": provider_of_services,
    "hospital_care_compare": hospital_care_compare,
    "nursing_home_compare": nursing_home_compare,
    "nursing_home_staffing": nursing_home_staffing,
    **{topic: _facility_type(topic) for topic in FACILITY_TYPE_DATASETS},
    "medicare_clinicians": medicare_clinicians,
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
