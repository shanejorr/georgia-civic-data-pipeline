"""Stage 3 — download candidate documents, extract their text (OCR when the PDF
is a scan), and decide whether each one is an HB 1105 quarterly jail report."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

warnings.filterwarnings("ignore")

from .paths import CACHE as ROOT  # noqa: E402

STAGE = ROOT / "staging"
TEXT = ROOT / "text"
for d in (STAGE, TEXT):
    d.mkdir(parents=True, exist_ok=True)

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/140.0.0.0 Safari/537.36"
)
MAX_BYTES = 40 * 1024 * 1024

# A real filing names the statute (or the Act) *and* carries the statutory table.
STATUTE = re.compile(r"(1105|42\s*-\s*4\s*-\s*16|criminal\s+alien\s+track)", re.I)
TABLE = re.compile(
    r"(inmates?\s+booked|law\s+enforcement\s+support\s+center|\bLESC\b|"
    r"immigration\s+detainers?)",
    re.I,
)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def download(url: str) -> dict:
    rec = {"url": url}
    try:
        with httpx.Client(
            headers={"User-Agent": UA}, verify=False, follow_redirects=True, timeout=60
        ) as c:
            r = c.get(url)
            rec["status"] = r.status_code
            if r.status_code >= 400:
                return rec
            body = r.content[:MAX_BYTES]
            rec["final_url"] = str(r.url)
            rec["content_type"] = r.headers.get("content-type", "")
            rec["bytes"] = len(body)
            # Format is sniffed from the bytes, never from the URL or the
            # Content-Type header: jurisdictions post the same filing as PDF,
            # Word, or a photograph of a printout, often with a .pdf-less URL.
            if body[:4] == b"%PDF":
                rec["kind"] = "pdf"
            elif body[:2] == b"PK" and b"word/document.xml" in body[:8000]:
                rec["kind"] = "docx"
            elif body[:2] == b"PK" and b"xl/workbook.xml" in body:
                rec["kind"] = "xlsx"
            elif body[:3] == b"\xff\xd8\xff" or body[:8] == b"\x89PNG\r\n\x1a\n":
                rec["kind"] = "image"
            elif (
                b"<html" in body[:2000].lower()
                or b"<!doctype html" in body[:2000].lower()
            ):
                rec["kind"] = "html"
            else:
                rec["kind"] = "other"
            rec["sha256"] = sha256_bytes(body)
            ext = {
                "pdf": ".pdf",
                "html": ".html",
                "docx": ".docx",
                "xlsx": ".xlsx",
                "image": ".jpg" if body[:2] == b"\xff\xd8" else ".png",
            }.get(rec["kind"], ".bin")
            fp = STAGE / f"{rec['sha256']}{ext}"
            if not fp.exists():
                fp.write_bytes(body)
            rec["path"] = str(fp)
    except Exception as e:  # noqa: BLE001
        rec["error"] = str(e)[:200]
    return rec


def pdf_text(path: Path) -> tuple[str, str]:
    """Return (text, method). Falls back to OCR for scanned filings."""
    try:
        out = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"], capture_output=True, timeout=120
        )
        txt = out.stdout.decode("utf-8", "replace")
    except Exception:
        txt = ""
    if len(txt.strip()) >= 120:
        return txt, "pdftotext"
    with tempfile.TemporaryDirectory() as td:
        try:
            subprocess.run(
                [
                    "pdftoppm",
                    "-r",
                    "300",
                    "-png",
                    "-f",
                    "1",
                    "-l",
                    "2",
                    str(path),
                    f"{td}/pg",
                ],
                capture_output=True,
                timeout=300,
            )
            chunks = []
            for png in sorted(Path(td).glob("pg*.png")):
                o = subprocess.run(
                    ["tesseract", str(png), "-", "--psm", "6"],
                    capture_output=True,
                    timeout=300,
                )
                chunks.append(o.stdout.decode("utf-8", "replace"))
            ocr = "\n".join(chunks)
        except Exception:
            ocr = ""
    if len(ocr.strip()) > len(txt.strip()):
        return ocr, "ocr"
    return txt, "pdftotext"


def docx_text(path: Path) -> tuple[str, str]:
    """A .docx is a zip of XML; pull the paragraph text without a dependency."""
    import zipfile

    try:
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml").decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return "", "docx"
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
    return re.sub(r"<[^>]+>", "", xml), "docx"


def xlsx_text(path: Path) -> tuple[str, str]:
    """Preserve sheet rows while rendering workbook cells as classifier text."""
    import openpyxl

    try:
        workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    except Exception:  # noqa: BLE001
        return "", "xlsx"
    lines = []
    for sheet in workbook.worksheets:
        lines.append(sheet.title)
        for row in sheet.iter_rows(values_only=True):
            values = [str(value) for value in row if value is not None]
            if values:
                lines.append(" ".join(values))
    workbook.close()
    return "\n".join(lines), "xlsx"


def image_text(path: Path) -> tuple[str, str]:
    try:
        o = subprocess.run(
            ["tesseract", str(path), "-", "--psm", "6"],
            capture_output=True,
            timeout=300,
        )
        return o.stdout.decode("utf-8", "replace"), "ocr"
    except Exception:  # noqa: BLE001
        return "", "ocr"


def html_text(path: Path) -> tuple[str, str]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    return soup.get_text("\n", strip=True), "html"


def process(cand: dict) -> dict:
    rec = download(cand["url"])
    rec.update(
        {k: cand.get(k) for k in ("label", "from", "host", "county", "alternate_urls")}
    )
    if "path" not in rec:
        return rec
    p = Path(rec["path"])
    if rec["kind"] == "pdf":
        txt, method = pdf_text(p)
    elif rec["kind"] == "html":
        txt, method = html_text(p)
    elif rec["kind"] == "docx":
        txt, method = docx_text(p)
    elif rec["kind"] == "xlsx":
        txt, method = xlsx_text(p)
    elif rec["kind"] == "image":
        txt, method = image_text(p)
    else:
        txt, method = "", "none"
    rec["text_method"] = method
    rec["text_len"] = len(txt.strip())
    tf = TEXT / f"{rec['sha256']}.txt"
    tf.write_text(txt)
    rec["text_path"] = str(tf)
    rec["is_report"] = bool(STATUTE.search(txt) and TABLE.search(txt))
    return rec


if __name__ == "__main__":
    cands = [
        json.loads(line)
        for line in Path(sys.argv[1]).read_text().splitlines()
        if line.strip()
    ]
    outfile = Path(sys.argv[2])
    done = set()
    if outfile.exists():
        done = {
            json.loads(line)["url"]
            for line in outfile.read_text().splitlines()
            if line.strip()
        }
    todo = [c for c in cands if c["url"] not in done]
    print(
        f"candidates: {len(cands)}  cached: {len(done)}  todo: {len(todo)}", flush=True
    )
    from concurrent.futures import as_completed

    with outfile.open("a") as fh, ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(process, c): c for c in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"url": futs[fut]["url"], "error": str(e)[:200]}
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            if i % 50 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    print("done")
