"""Stage 3d — re-fetch pages a plain HTTP client cannot read.

Two failure modes need a real browser: a jurisdiction whose report links are
injected by JavaScript (Newton's OCV platform ships an empty <body> to httpx),
and one whose CDN answers a scripted request with 403 while serving the page
to a browser (Bryan). Both are common enough among Georgia county sites that
skipping them would lose whole counties, not stray quarters.

Saves the *rendered* HTML so the artifact is the page as published, and pulls
document links plus likely full-page report images out of the live DOM.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

from .paths import CACHE as ROOT  # noqa: E402

RENDERED = ROOT / "rendered"
RENDERED.mkdir(parents=True, exist_ok=True)

DOCLIKE = re.compile(
    r"(\.(?:pdf|docx?|xlsx?)($|\?)|/DocumentCenter/View/|/download|/wp-content/uploads/|/files/|"
    r"/media/|/document/|/uploads/|showdocument|viewfile|getfile|"
    r"public\.content\.myocv\.com|cdn\.myocv\.com)",
    re.I,
)
IMAGE_LIKE = re.compile(r"\.(?:png|jpe?g|tiff?)(?:$|\?)", re.I)
IMAGE_HINT = re.compile(r"(alien|immig|detainer|quarter|report|hb.?1105)", re.I)
STATUTE = re.compile(
    r"(hb\s*1105|house\s+bill\s+1105|42-4-16|criminal\s+alien\s+track)", re.I
)
FILING = re.compile(
    r"(inmates?\s+booked|law\s+enforcement\s+support\s+center|\bLESC\b|"
    r"immigration\s+detainers?|alien\s+quer)",
    re.I,
)


def run(urls: list[str], outfile: Path) -> None:
    done = set()
    if outfile.exists():
        done = {
            json.loads(line)["page"]
            for line in outfile.read_text().splitlines()
            if line.strip()
        }
    todo = [u for u in dict.fromkeys(urls) if u not in done]
    print(f"render: {len(todo)} pages", flush=True)
    with sync_playwright() as pw, outfile.open("a") as fh:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
            ),
            ignore_https_errors=True,
            viewport={"width": 1440, "height": 2000},
        )
        for i, url in enumerate(todo, 1):
            rec: dict = {"page": url, "docs": []}
            page = ctx.new_page()
            try:
                # Wix and similar SPA hosts hold a long-poll open forever, so
                # "networkidle" never fires and the page times out with nothing
                # captured. Wait for the DOM, then give the client router a
                # moment to paint.
                page.goto(url, wait_until="domcontentloaded", timeout=45000)
                try:
                    page.wait_for_load_state("networkidle", timeout=8000)
                except Exception:  # noqa: BLE001
                    pass
                page.wait_for_timeout(3500)
                html = page.content()
                text = page.inner_text("body")
                links = page.eval_on_selector_all(
                    "a[href]",
                    "els => els.map(a => [a.textContent.trim().slice(0,200), a.href])",
                )
                images = page.eval_on_selector_all(
                    "img[src]",
                    "els => els.map(img => ["
                    "(img.alt || img.title || '').trim().slice(0,200), img.src, "
                    "img.naturalWidth, img.naturalHeight])",
                )
                rec["is_index"] = bool(STATUTE.search(text))
                rec["self_document"] = bool(
                    STATUTE.search(text) and FILING.search(text)
                )
                for label, href in links:
                    if not href or urlparse(href).scheme not in ("http", "https"):
                        continue
                    if DOCLIKE.search(href):
                        rec["docs"].append(
                            {"url": urljoin(url, href), "label": label, "from": url}
                        )
                if rec["is_index"]:
                    for label, src, width, height in images:
                        if not src or urlparse(src).scheme not in ("http", "https"):
                            continue
                        if not IMAGE_LIKE.search(src):
                            continue
                        if not (
                            IMAGE_HINT.search(f"{label} {src}")
                            or (width or 0) * (height or 0) >= 300_000
                        ):
                            continue
                        rec["docs"].append(
                            {
                                "url": urljoin(url, src),
                                "label": label or "embedded report image",
                                "from": url,
                            }
                        )
                rec["docs"] = list(
                    {document["url"]: document for document in rec["docs"]}.values()
                )
                stem = re.sub(r"[^a-z0-9]+", "_", url.lower())[-90:].strip("_")
                fp = RENDERED / f"{stem}.html"
                fp.write_text(html)
                rec["html_path"] = str(fp)
            except Exception as e:  # noqa: BLE001
                rec["error"] = str(e)[:200]
            finally:
                page.close()
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            print(
                f"  {i}/{len(todo)} {url[:80]} docs={len(rec['docs'])} "
                f"{rec.get('error', '')}",
                flush=True,
            )
        browser.close()


if __name__ == "__main__":
    run(
        [u.strip() for u in Path(sys.argv[1]).read_text().splitlines() if u.strip()],
        Path(sys.argv[2]),
    )
