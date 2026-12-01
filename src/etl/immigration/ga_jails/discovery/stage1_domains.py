"""Stage 1 — find each Georgia county's official county / sheriff web domains."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

import polars as pl

from .paths import CACHE as ROOT  # noqa: E402
from .paths import COUNTIES_PARQUET  # noqa: E402
from .tavily import search

OUT = ROOT / "county_domains.json"

COUNTIES = (
    pl.read_parquet(COUNTIES_PARQUET).sort("county_name")["county_name"].to_list()
)

BAD_HOST = re.compile(
    r"(facebook|twitter|x\.com|instagram|youtube|linkedin|wikipedia|yelp|indeed|"
    r"tripadvisor|city-data|usa\.com|countyoffice|publicrecords|vinelink|"
    r"georgia\.gov$|gasheriffs|glassdoor|niche\.com|zillow|realtor|ancestry|"
    r"legis\.ga\.gov|law\.justia|casetext|ballotpedia|jailexchange|inmate|"
    r"bailbond|arrests\.org|mugshot|patch\.com|news|wsbtv|11alive|fox5|ajc\.com)",
    re.I,
)


def host_of(u):
    try:
        return urlparse(u).netloc.lower().removeprefix("www.")
    except Exception:
        return ""


def looks_official(host, county):
    slug = county.lower().replace(" ", "").replace(".", "")
    h = host.replace("-", "").replace(".", "")
    if BAD_HOST.search(host):
        return False
    return slug in h or host.endswith(".ga.gov")


def find(county):
    hosts = {}
    queries = [
        f"{county} County Georgia Sheriff's Office official website",
        f"{county} County Georgia government official website",
    ]
    for q in queries:
        for r in search(q, max_results=8).get("results", []):
            h = host_of(r["url"])
            if h and looks_official(h, county):
                hosts[h] = hosts.get(h, 0) + 1
    return county, sorted(hosts, key=lambda h: -hosts[h])


if __name__ == "__main__":
    res = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        for county, hosts in ex.map(find, COUNTIES):
            res[county] = hosts
    OUT.write_text(json.dumps(res, indent=1))
    n_empty = [c for c, h in res.items() if not h]
    print(f"counties: {len(res)}  with domains: {len(res) - len(n_empty)}")
    print("no domain:", ", ".join(n_empty) if n_empty else "none")
