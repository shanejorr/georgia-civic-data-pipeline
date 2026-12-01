"""Stage 3c — pull *every* document link off a confirmed report index page.

The general crawler keeps a document link only when the link itself names the
subject or reads like a quarterly filing. That is the right rule for a whole
site, and the wrong rule for a page that is nothing but the reports: DeKalb
labels each quarter's link "Download" and puts the quarter in an <h2> above it,
so a label-based filter sees nothing. On a page already confirmed to be the
HB 1105 index, take everything and let the PDF-text classifier decide.

Such a page is also, for some jurisdictions, the report itself — Coffee,
Paulding and Forsyth publish an HTML table and no PDF at all — so the page is
saved as its own candidate document.
"""

from __future__ import annotations

import json
import re
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

warnings.filterwarnings("ignore")
from .crawl import DOCLIKE, SKIP, UA, norm  # noqa: E402

# A page qualifies as an index when it names the statute and lays out more than
# one reporting period — that pairing is what a bare "Download" link needs.
STATUTE = re.compile(
    r"(hb\s*1105|house\s+bill\s+1105|42-4-16|criminal\s+alien\s+track)", re.I
)
QUARTER_HDR = re.compile(
    r"(\b(1st|2nd|3rd|4th|first|second|third|fourth)\s+quarter\b|\bquarter\s*[1-4]\b|\bq[1-4]\s*20\d\d)",
    re.I,
)


def scrape(url: str) -> dict:
    out = {"page": url, "docs": [], "is_index": False}
    try:
        with httpx.Client(
            headers={"User-Agent": UA},
            verify=False,
            follow_redirects=True,
            timeout=httpx.Timeout(15.0, read=25.0),
        ) as c:
            r = c.get(url)
            if r.status_code >= 400:
                out["status"] = r.status_code
                return out
            if "html" not in r.headers.get("content-type", "").lower():
                return out
            html, final = r.text, str(r.url)
    except Exception as e:  # noqa: BLE001
        out["error"] = str(e)[:150]
        return out

    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    periods = len(set(m.group(0).lower() for m in QUARTER_HDR.finditer(text)))
    out["is_index"] = bool(STATUTE.search(text)) and periods >= 1
    if not out["is_index"]:
        return out
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if SKIP.search(href):
            continue
        nxt = norm(urljoin(final, href))
        if urlparse(nxt).scheme not in ("http", "https"):
            continue
        if DOCLIKE.search(nxt):
            out["docs"].append(
                {"url": nxt, "label": a.get_text(" ", strip=True)[:200], "from": url}
            )
    # The page may be the filing itself (an HTML table, no PDF anywhere).
    out["self_document"] = bool(
        re.search(
            r"(inmates?\s+booked|law\s+enforcement\s+support\s+center|\bLESC\b)",
            text,
            re.I,
        )
    )
    return out


if __name__ == "__main__":
    pages = [p.strip() for p in Path(sys.argv[1]).read_text().splitlines() if p.strip()]
    outfile = Path(sys.argv[2])
    done = set()
    if outfile.exists():
        done = {
            json.loads(line)["page"]
            for line in outfile.read_text().splitlines()
            if line.strip()
        }
    todo = [p for p in dict.fromkeys(pages) if p not in done]
    print(f"index pages: {len(pages)} todo {len(todo)}", flush=True)
    with outfile.open("a") as fh, ThreadPoolExecutor(max_workers=16) as ex:
        futs = {ex.submit(scrape, p): p for p in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"page": futs[fut], "docs": [], "error": str(e)[:150]}
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            if i % 50 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    print("done")
