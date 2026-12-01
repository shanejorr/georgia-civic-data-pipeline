"""Stage 2c — per-county web search with no domain restriction.

Stage 2b could only search domains whose hostname contains the county name.
That misses every county whose government sits on a differently-named domain —
Athens-Clarke on accgov.com, Augusta-Richmond on augustaga.gov, Macon-Bibb on
maconbibb.us — which is exactly where some of the fullest report runs are.
"""

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

import polars as pl

from .paths import CACHE as ROOT  # noqa: E402
from .paths import COUNTIES_PARQUET  # noqa: E402
from .tavily import search

OUT = ROOT / "gap_hits.jsonl"

COUNTIES = (
    pl.read_parquet(COUNTIES_PARQUET).sort("county_name")["county_name"].to_list()
)

JUNK = re.compile(
    r"(facebook|twitter|x\.com|instagram|youtube|linkedin|wikipedia|reddit|"
    r"legis\.ga\.gov|law\.justia|casetext|ballotpedia|legiscan|billtrack|"
    r"jailexchange|arrests\.org|mugshot|bailbond|vinelink|city-data|"
    r"countyoffice\.org|usa\.com|niche\.com|zillow|yelp|glassdoor|indeed)",
    re.I,
)

QUERIES = [
    '"{c} County" Georgia HB 1105 quarterly jail report immigration detainers',
    '{c} County Georgia sheriff "Criminal Alien Track and Report" quarterly report',
]


def go(county):
    hits = []
    for tpl in QUERIES:
        for r in search(tpl.format(c=county), max_results=10).get("results", []):
            u = r["url"]
            if JUNK.search(urlparse(u).netloc):
                continue
            hits.append(
                {
                    "county": county,
                    "url": u,
                    "title": (r.get("title") or "")[:200],
                    "content": (r.get("content") or "")[:400],
                }
            )
    return hits


if __name__ == "__main__":
    done = set()
    if OUT.exists():
        done = {
            json.loads(line)["county"]
            for line in OUT.read_text().splitlines()
            if line.strip()
        }
    todo = [c for c in COUNTIES if c not in done]
    print(f"counties todo: {len(todo)}", flush=True)
    with OUT.open("a") as fh, ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(go, c): c for c in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                for h in fut.result():
                    fh.write(json.dumps(h) + "\n")
            except Exception as e:  # noqa: BLE001
                print("ERR", futs[fut], str(e)[:100], flush=True)
            fh.flush()
            if i % 25 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    print("done")
