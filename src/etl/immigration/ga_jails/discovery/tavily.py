"""Thin Tavily client with an on-disk cache, so a re-run costs nothing."""

import hashlib
import json
import os
import time

import httpx

from .paths import CACHE as _SWEEP_CACHE

CACHE = _SWEEP_CACHE / "cache" / "tavily"
CACHE.mkdir(parents=True, exist_ok=True)
KEY = os.environ["TAVILY_API_KEY"]


def search(query, max_results=10, depth="basic", include_domains=None):
    payload = {
        "query": query,
        "max_results": max_results,
        "search_depth": depth,
    }
    if include_domains:
        payload["include_domains"] = include_domains
    h = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:24]
    fp = CACHE / f"{h}.json"
    if fp.exists():
        return json.loads(fp.read_text())
    for attempt in range(4):
        try:
            r = httpx.post(
                "https://api.tavily.com/search",
                json=payload,
                headers={"Authorization": f"Bearer {KEY}"},
                timeout=60,
            )
            if r.status_code == 429:
                time.sleep(4 * (attempt + 1))
                continue
            r.raise_for_status()
            data = r.json()
            fp.write_text(json.dumps(data))
            return data
        except Exception as e:  # noqa: BLE001
            if attempt == 3:
                return {"results": [], "error": str(e)}
            time.sleep(3 * (attempt + 1))
    return {"results": []}
