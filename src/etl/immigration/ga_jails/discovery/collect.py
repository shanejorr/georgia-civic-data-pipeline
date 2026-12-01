"""Stage 3b — merge every discovery channel into one candidate document list."""

import json
import re
from urllib.parse import urlparse

from .paths import CACHE as ROOT  # noqa: E402

DOMAINS = json.loads((ROOT / "county_domains.json").read_text())

HOST_COUNTY = {}
for county, hosts in DOMAINS.items():
    for h in hosts:
        HOST_COUNTY.setdefault(h, county)


def host_of(u):
    return urlparse(u).netloc.lower().removeprefix("www.")


def main():
    cands = {}

    def add(url, label, frm, county=None):
        url = url.split("#")[0]
        h = host_of(url)
        c = county or HOST_COUNTY.get(h)
        prev = cands.get(url)
        if prev is None:
            cands[url] = {
                "url": url,
                "label": label,
                "from": frm,
                "host": h,
                "county": c,
            }
        else:
            if not prev.get("label") and label:
                prev["label"] = label
            if not prev.get("county") and c:
                prev["county"] = c

    # 1. crawler
    f = ROOT / "crawl_results.jsonl"
    if f.exists():
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            for d in r["docs"]:
                add(
                    d["url"],
                    d.get("label", ""),
                    d.get("from", ""),
                    HOST_COUNTY.get(r["host"]),
                )

    # A document found on a page that a county-scoped search returned is
    # attributed to that county even when the host name never mentions it
    # (Athens-Clarke publishes on accgov.com).
    pagemap = {}
    pm = ROOT / "gap_pagemap.json"
    if pm.exists():
        pagemap = json.loads(pm.read_text())

    # 2. seed-page expansion (search hits + manual seeds + gap search)
    for name in ("seed_docs.jsonl", "gap_seed_docs.jsonl"):
        f = ROOT / name
        if f.exists():
            for line in f.read_text().splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                for d in r["docs"]:
                    add(
                        d["url"],
                        d.get("label", ""),
                        d.get("from", ""),
                        pagemap.get(r.get("seed", "")),
                    )

    # 3. search hits that are themselves documents. This applies to both the
    # official-domain search and the unrestricted gap search; previously the
    # latter was only expanded as an HTML seed, so a direct PDF result that
    # returned 403 to the seed-page client was silently lost.
    for name in ("search_hits.jsonl", "gap_hits.jsonl"):
        f = ROOT / name
        if not f.exists():
            continue
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if re.search(
                r"(\.(?:pdf|xlsx?|png|jpe?g)($|\?)|/DocumentCenter/View/|"
                r"/media/|showdocument|/download)",
                r["url"],
                re.I,
            ):
                add(r["url"], r.get("title", ""), "search", r.get("county"))

    # 3b. exhaustive link pull from confirmed index pages
    f = ROOT / "index_docs.jsonl"
    if f.exists():
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            for d in r.get("docs", []):
                add(
                    d["url"],
                    d.get("label", ""),
                    d.get("from", ""),
                    pagemap.get(r["page"]),
                )
            # A jurisdiction that publishes only an HTML table has no PDF to
            # collect; the page itself is the filing. Where the page links PDFs
            # too, those are the filings and the page is just their index.
            if r.get("self_document") and not r.get("docs"):
                add(r["page"], "HTML report page", r["page"], pagemap.get(r["page"]))

    # 3c. browser-rendered pages (JavaScript-injected links, CDN-blocked sites)
    # A link to the enrolled bill is not a filing, and its presence must not
    # make a page look like an index of filings — Paulding publishes its numbers
    # as an HTML table whose only outbound document is the statute.
    statute_link = re.compile(
        r"(legis\.ga\.gov|legiscan|-HB1105-Enrolled|House-Bill-1105\.pdf)", re.I
    )
    for name in ("rendered_docs.jsonl", "rendered2.jsonl"):
        f = ROOT / name
        if not f.exists():
            continue
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            real = [d for d in r.get("docs", []) if not statute_link.search(d["url"])]
            for d in real:
                add(
                    d["url"],
                    d.get("label", ""),
                    d.get("from", ""),
                    pagemap.get(r["page"]),
                )
            if r.get("self_document") and not real:
                add(r["page"], "HTML report page", r["page"], pagemap.get(r["page"]))

    # 4. URLs known from prior manual research — belt and braces, so a
    # jurisdiction we already know publishes cannot be lost to a crawl gap.
    f = ROOT / "known_docs.jsonl"
    if f.exists():
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            d = json.loads(line)
            add(d["url"], d.get("label", ""), d.get("from", ""), d.get("county"))

    out = ROOT / "candidates.jsonl"
    with out.open("w") as fh:
        for c in cands.values():
            fh.write(json.dumps(c) + "\n")
    print(f"candidates: {len(cands)}")
    unknown = sum(1 for c in cands.values() if not c["county"])
    print(f"  without a county attribution: {unknown}")


if __name__ == "__main__":
    main()
