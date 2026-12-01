"""Stage 3a — expand search hits (and hand-seeded index pages) into document
links, by fetching each page and applying the same link rules as the crawler."""

from __future__ import annotations

import json
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

warnings.filterwarnings("ignore")
from .crawl import DOCLIKE, QUARTER, SKIP, TOPIC, UA, norm  # noqa: E402


def expand(url: str) -> dict:
    out = {"seed": url, "docs": [], "ok": False}
    try:
        with httpx.Client(
            headers={"User-Agent": UA},
            verify=False,
            follow_redirects=True,
            timeout=httpx.Timeout(15.0, read=20.0),
        ) as c:
            r = c.get(url)
            if r.status_code >= 400:
                out["status"] = r.status_code
                return out
            ct = r.headers.get("content-type", "").lower()
            if "html" not in ct:
                # The hit is itself a document.
                out["docs"].append({"url": norm(str(r.url)), "label": "", "from": url})
                out["ok"] = True
                return out
            html = r.text
    except Exception as e:  # noqa: BLE001
        out["error"] = str(e)[:150]
        return out
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)[:400000]
    is_topic = bool(TOPIC.search(text))
    out["ok"] = True
    out["topic"] = is_topic
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if SKIP.search(href):
            continue
        nxt = norm(urljoin(str(r.url), href))
        if urlparse(nxt).scheme not in ("http", "https"):
            continue
        label = a.get_text(" ", strip=True)[:200]
        blob = f"{label} {unquote(nxt)}"
        if DOCLIKE.search(nxt) and (
            TOPIC.search(blob) or (is_topic and QUARTER.search(blob))
        ):
            out["docs"].append({"url": nxt, "label": label, "from": url})
    return out


if __name__ == "__main__":
    seeds = [s.strip() for s in Path(sys.argv[1]).read_text().splitlines() if s.strip()]
    outfile = Path(sys.argv[2])
    done = set()
    if outfile.exists():
        done = {
            json.loads(line)["seed"]
            for line in outfile.read_text().splitlines()
            if line.strip()
        }
    todo = [s for s in dict.fromkeys(seeds) if s not in done]
    print(f"seeds {len(seeds)} todo {len(todo)}", flush=True)
    from concurrent.futures import as_completed

    # as_completed, not map: one slow-drip server must not hold back every
    # finished result behind it (a chunked response that trickles under the
    # read timeout can otherwise stall the whole write stream).
    with outfile.open("a") as fh, ThreadPoolExecutor(max_workers=24) as ex:
        futs = {ex.submit(expand, s): s for s in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {
                    "seed": futs[fut],
                    "docs": [],
                    "ok": False,
                    "error": str(e)[:150],
                }
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            if i % 100 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    print("done")
