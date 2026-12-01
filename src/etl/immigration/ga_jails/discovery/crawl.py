"""Stage 2 — crawl each county/sheriff domain for HB 1105 quarterly-report pages
and the report files they link to.

Politeness: one worker per host, small per-host page budget, browser UA.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from collections import deque
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent
PAGES = ROOT / "cache" / "pages"
PAGES.mkdir(parents=True, exist_ok=True)

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/140.0.0.0 Safari/537.36"
)

# Anchor text / URL signals that a link leads toward the HB 1105 material.
TOPIC = re.compile(
    r"(hb[\s._-]*1105|h\.?b\.?[\s._-]*1105|house[\s_-]*bill[\s_-]*1105|"
    r"42[\s._-]*4[\s._-]*16|42-1-11|criminal[\s_-]*alien|track[\s_-]*and[\s_-]*report|"
    r"immigration|detainer|foreign[\s_-]*born|illegal[\s_-]*alien|287)",
    re.I,
)
QUARTER = re.compile(r"(quarter|qtr|\bq[1-4]\b|1st|2nd|3rd|4th)", re.I)
# Nav links worth expanding from a homepage even without a topic keyword.
NAV = re.compile(
    r"(sheriff|jail|detention|corrections|inmate|report|transparen|public[\s_-]*record|"
    r"document|news|department|government|law[\s_-]*enforcement|about|resource|"
    r"press|announce|division|service|compliance)",
    re.I,
)
SKIP = re.compile(
    r"(\.(gif|svg|webp|zip|pptx?|mp[34]|mov|avi|css|js|ico)$"
    r"|mailto:|tel:|javascript:|/feed/?$|#|facebook\.com|twitter\.com|instagram|youtube)",
    re.I,
)
DOCLIKE = re.compile(
    r"(\.(?:pdf|docx?|xlsx?|png|jpe?g)($|\?)|/DocumentCenter/View/|/download|/wp-content/uploads/|"
    r"/files/|/media/|/document/|/uploads/|showdocument|viewfile|getfile)",
    re.I,
)

MAX_PAGES = 90
TIMEOUT = 12.0
# Wall-clock budget per host. Without it a single slow site (or one that
# black-holes connections) can hold a worker for the length of the sweep.
HOST_BUDGET_S = 300.0


def norm(u: str) -> str:
    u = u.split("#")[0].strip()
    pr = urlparse(u)
    if pr.netloc.lower().startswith("www."):
        u = pr._replace(netloc=pr.netloc[4:]).geturl()
    return u.rstrip("/") or u


def fetch(client: httpx.Client, url: str):
    try:
        r = client.get(url, timeout=TIMEOUT, follow_redirects=True)
        ct = r.headers.get("content-type", "")
        if r.status_code >= 400:
            return None, ct, r.status_code
        if "html" not in ct.lower():
            return None, ct, r.status_code
        return r.text, ct, r.status_code
    except Exception:
        return None, "", 0


def crawl_host(host: str) -> dict:
    out = {"host": host, "pages": [], "docs": [], "errors": []}
    seen: set[str] = set()
    seeds = [f"https://{host}/", f"https://www.{host}/"]
    guesses = [
        "hb1105",
        "hb-1105",
        "HB1105",
        "hb_1105",
        "house-bill-1105",
        "housebill1105",
        "hb1105-quarterly-reports",
        "gahb1105",
        "georgia-hb1105-quarterly-reports",
        "immigration",
        "immigration-reports",
        "immigration-compliance",
        "criminal-alien-track-and-report-act",
        "quarterly-reports",
        "jail-reports",
        "sheriff/hb1105",
        "jail/hb1105",
    ]
    q: deque[tuple[str, int]] = deque()
    for s in seeds:
        q.append((s, 0))
    for g in guesses:
        q.append((f"https://{host}/{g}", 1))

    n = 0
    deadline = time.monotonic() + HOST_BUDGET_S
    with httpx.Client(
        headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"},
        verify=False,
        follow_redirects=True,
    ) as client:
        while q and n < MAX_PAGES and time.monotonic() < deadline:
            url, depth = q.popleft()
            url = norm(url)
            if url in seen:
                continue
            seen.add(url)
            html, ct, code = fetch(client, url)
            n += 1
            if html is None:
                continue
            soup = BeautifulSoup(html, "html.parser")
            text = soup.get_text(" ", strip=True)[:400000]
            is_topic = bool(TOPIC.search(text)) and bool(
                re.search(r"1105|42-4-16|criminal alien|detainer", text, re.I)
            )
            page_rec = {
                "url": url,
                "title": (soup.title.string or "").strip()[:160]
                if soup.title and soup.title.string
                else "",
                "topic": is_topic,
            }
            if is_topic:
                out["pages"].append(page_rec)

            for a in soup.find_all("a", href=True):
                href = a["href"]
                if SKIP.search(href):
                    continue
                nxt = norm(urljoin(url, href))
                p = urlparse(nxt)
                if p.scheme not in ("http", "https"):
                    continue
                nhost = p.netloc.lower().removeprefix("www.")
                label = a.get_text(" ", strip=True)[:200]
                blob = f"{label} {unquote(nxt)}"
                if DOCLIKE.search(nxt):
                    # A document link is kept when the link itself names the
                    # subject, or when it sits on a topic page and reads like a
                    # quarterly filing. Page-topic alone is too loose: a county
                    # homepage mentioning HB 1105 in its nav would drag in every
                    # unrelated PDF on the site.
                    if TOPIC.search(blob) or (is_topic and QUARTER.search(blob)):
                        out["docs"].append({"url": nxt, "label": label, "from": url})
                    continue
                if nhost != host:
                    continue
                if nxt in seen:
                    continue
                if TOPIC.search(blob):
                    q.appendleft((nxt, depth + 1))
                elif depth < 1 and NAV.search(blob):
                    q.append((nxt, depth + 1))
    out["fetched"] = n
    seen_doc = set()
    docs = []
    for d in out["docs"]:
        if d["url"] in seen_doc:
            continue
        seen_doc.add(d["url"])
        docs.append(d)
    out["docs"] = docs
    seen_pg = set()
    pages = []
    for pg in out["pages"]:
        if pg["url"] in seen_pg:
            continue
        seen_pg.add(pg["url"])
        pages.append(pg)
    out["pages"] = pages
    return out


if __name__ == "__main__":
    import warnings

    warnings.filterwarnings("ignore")
    from concurrent.futures import ThreadPoolExecutor

    domains = json.loads((ROOT / sys.argv[1]).read_text())
    hosts = (
        sorted({h for hs in domains.values() for h in hs})
        if isinstance(next(iter(domains.values())), list)
        else sorted(domains)
    )
    outfile = ROOT / sys.argv[2]
    done = {}
    if outfile.exists():
        done = {
            r["host"]: r
            for r in (
                json.loads(line)
                for line in outfile.read_text().splitlines()
                if line.strip()
            )
        }
    todo = [h for h in hosts if h not in done]
    print(f"hosts: {len(hosts)}  cached: {len(done)}  todo: {len(todo)}", flush=True)
    from concurrent.futures import as_completed

    lock = threading.Lock()
    with outfile.open("a") as fh, ThreadPoolExecutor(max_workers=16) as ex:
        futs = {ex.submit(crawl_host, h): h for h in todo}
        # as_completed, not map: map yields in submission order, so one slow
        # host blocks every finished result behind it from being written.
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {
                    "host": futs[fut],
                    "pages": [],
                    "docs": [],
                    "errors": [str(e)[:150]],
                    "fetched": 0,
                }
            with lock:
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
            if i % 25 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    print("done")
