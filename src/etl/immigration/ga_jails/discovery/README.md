# Discovery sweep — how the § 42-4-16 reports are found

These modules are the acquisition pipeline for
`immigration/ga_jails/quarterly_detainer_reports`. Unlike every other bronze
topic in this repo, there is no source page to download from: the statute makes
each of Georgia's ~159 county jails and its municipal detention facilities post
its own PDF to its own website, with no template, no naming convention, no index
and no registry. Acquisition is a web sweep, and it is inherently incomplete —
see the topic's `bronze-data-structure.md` for what it reached and what it did
not.

Run the whole thing through `download.py --discover`; the stages below are
separable so a failed one can be resumed without repeating the others. Every
stage caches to `.detainer-sweep/` (gitignored) and is safe to re-run: results
are keyed by host/URL and already-processed inputs are skipped.

| Stage | Module | What it does |
|-------|--------|--------------|
| 1 | `stage1_domains.py` | Web-search each county for its official county + sheriff domains |
| 2a | `crawl.py` | Breadth-first crawl of each domain for HB 1105 pages and the documents they link |
| 2b | `stage2b_search.py` | Search *within* each county's own domains (reaches pages the link graph does not) |
| 2c | `stage2c_gap.py` | Unrestricted per-county search — the only stage that finds consolidated governments whose domain never says the county's name (Athens-Clarke on `accgov.com`) |
| 3a | `seedcrawl.py` | Expand every page a search returned into the documents it links |
| 3b | `collect.py` | Merge all channels into one deduplicated candidate list, including direct documents returned by either search channel |
| 4 | `harvest.py` | Download each candidate and extract text from PDFs, Word, Excel, HTML, and standalone report images |
| 5 | `classify.py` | Decide which documents are filings; read facility, calendar year and quarter off each |
| 3c | `indexpages.py` | Pull *every* document link off a confirmed index page — a page that is nothing but the reports labels each link "Download" |
| 3d | `render.py` | Re-fetch, in a real browser, pages whose links JavaScript injects or whose CDN refuses scripted clients; capture document links and likely full-page report images |
| 6 | `materialize.py` | Copy confirmed filings into bronze under stable names; emit `report_index.csv` |
| 7 | `make_links_doc.py` | Regenerate `docs/ga-quarterly-detainer-links.md` from that index |

**Requires** `TAVILY_API_KEY` in the environment, plus `pdftotext` and
`tesseract` on `PATH` (`poppler-utils`, `tesseract-ocr`).

Two design notes worth keeping:

- **`as_completed`, never `ThreadPoolExecutor.map`.** Results are written as
  they finish; `map` yields in submission order, so one slow county site stalls
  the whole write stream and the sweep looks hung when it is not.
- **A per-host wall-clock budget** (`crawl.HOST_BUDGET_S`). A handful of county
  sites accept a connection and never answer; without the budget one of them
  holds a worker for the length of the run.
- **County attribution comes from the document, never the discovery path.**
  The per-county search is semantic and returns the same well-indexed pages
  whichever county is named, so attributing by "the county I was searching for"
  is worthless — it labelled Fulton's filings "Bacon". `classify.county_from_text`
  reads the county off the report header; the hostname is the fallback.
- **`render.py` waits on `domcontentloaded`, not `networkidle`.** Wix and
  similar hosts hold a long-poll open forever, so `networkidle` never fires and
  the page times out having captured nothing. Gwinnett — the county with the
  most ICE detainers in the state — was found only after this changed.
