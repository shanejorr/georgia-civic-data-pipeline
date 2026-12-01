# `ga_jails` — Georgia local quarterly detainer reports

Bronze acquisition for the reports every Georgia county jail and municipal
detention facility must publish under **O.C.G.A. § 42-4-16** (HB 1105, the
Georgia Criminal Alien Track and Report Act of 2024).

**Collected but not served.** The resulting topic,
`immigration/ga_jails/quarterly_detainer_reports`, is approved and keeps its
gold, contract, and drift baseline, but carries `serve: false` in
`topic-status.yaml`: coverage is too partial and uneven (91 of 159 counties,
few complete runs) to put in front of the REST API, MCP, Data Talk, or the Data
Explorer. Keep collecting; delete the `serve: false` line to expose it.

There is no central repository: every jurisdiction posts its own PDF to its own
website on its own schedule. Acquisition is therefore a **web sweep**, not a
download from a source page, and it runs in two modes.

```bash
# Re-fetch the reports already catalogued (verifies checksums, reports drift)
uv run python -m src.etl.immigration.ga_jails.download --refresh

# Re-run the discovery sweep from scratch (slow — hours; needs TAVILY_API_KEY)
uv run python -m src.etl.immigration.ga_jails.download --discover
```

`--refresh` is the routine path: it walks `report_index.csv` in the bronze
directory, re-downloads each `source_url`, and reports any file whose bytes
changed or whose URL has gone dead. `--discover` re-runs the full pipeline in
`discovery/` (domain discovery → site crawl → search → document harvest with
OCR → classification) and appends anything new.

The full account of what the sweep found, what it missed, and why is in the
bronze directory's `bronze-data-structure.md`.
