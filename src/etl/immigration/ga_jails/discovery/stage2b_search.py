"""Stage 2b — search each county's own domains for HB 1105 report pages.

Complements the crawler: catches pages the crawler's link graph never reaches
(orphaned uploads, news posts, deep document centers).
"""

import json
from concurrent.futures import ThreadPoolExecutor

from .paths import CACHE as ROOT  # noqa: E402
from .tavily import search

DOMAINS = json.loads((ROOT / "county_domains.json").read_text())
OUT = ROOT / "search_hits.jsonl"

QUERIES = [
    "HB 1105 quarterly jail report immigration detainers",
    "Georgia Criminal Alien Track and Report Act quarterly report inmates booked LESC",
]


def go(item):
    county, hosts = item
    hits = []
    if not hosts:
        return hits
    for q in QUERIES:
        for r in search(q, max_results=10, include_domains=hosts[:4]).get(
            "results", []
        ):
            hits.append(
                {
                    "county": county,
                    "url": r["url"],
                    "title": r.get("title", "")[:200],
                    "query": q,
                }
            )
    return hits


if __name__ == "__main__":
    done_counties = set()
    if OUT.exists():
        done_counties = {
            json.loads(line)["county"]
            for line in OUT.read_text().splitlines()
            if line.strip()
        }
    items = [(c, h) for c, h in sorted(DOMAINS.items())]
    with OUT.open("a") as fh, ThreadPoolExecutor(max_workers=8) as ex:
        for hits in ex.map(go, items):
            for h in hits:
                fh.write(json.dumps(h) + "\n")
    print("hits:", sum(1 for _ in OUT.open()))
