---
name: setup-domain
description: Register a new main_topic (data domain) so topics can be pipelined under it. Covers the validator domain config, the ETL domain package, and every shared surface that names the set of domains. Run once per domain, before its first bronze topic.
argument-hint: "<main_topic> (e.g. immigration)"
allowed-tools: ["Read", "Write", "Edit", "Bash", "Glob", "Grep"]
---

# Set Up a Data Domain

Register a new `main_topic` — the top level of the
`main_topic / sub_topic / topic` hierarchy. Run this **once per domain**,
before its first bronze topic. It is scaffolding only: no bronze, no
`transform.py`, no dataset contract.

A domain is cheap to serve — the registry, router factory, contract emitter,
and Data Explorer are all generic over `main_topic`. What is *not* generic is
a short list of places that name the domain set explicitly. One of them is a
hard gate; several are silent.

| Gate | Failure mode |
|------|--------------|
| `DOMAIN_CONFIGS` (`src/utils/validators.py`) | **Hard.** `run_topic_validation` raises `GoldValidationError` for every topic under an unregistered domain. Loud and obvious. |
| Data Talk planner/digest prose | **Silent.** The planner resolves place names by domain ("county ONLY for datasets whose levels include counties"). An unlisted domain misroutes "Fulton" and answers confidently from the wrong geography. |
| Data Explorer strings + search synonyms | **Silent.** The domain is simply invisible or unsearchable in the UI. |

## Input

Argument: `$ARGUMENTS` — the new `main_topic`, snake_case.

Two things must be settled before writing any code. **Ask the user; do not
guess.**

1. **Geography grain of the domain's facts.** County / state / tract are free —
   they FK to existing global dimensions. Any other entity (a facility, court,
   field office, agency) needs either a new domain dimension or a
   crosswalk to county, which is a **separate and much larger task** than this
   one. Stop and say so rather than scaffolding around an unresolved grain.
2. **Year semantics.** Calendar, fiscal, survey vintage, or school year. This
   goes in the domain doc, the contracts, and Data Talk's year prose.

## Step 0: Read the precedent

Two commits bracket the full surface area of a domain — one adds, one removes:

```bash
git show 3f9d06e5 --stat   # scaffolding a county-grain domain (criminal_justice)
git show 6c93b128 --stat   # removing that same domain — the complete inverse map
```

Then derive the **current** surface rather than trusting any list, including
this one. Grep for an existing domain literal across the source tree:

```bash
grep -rln "'census'\|\"census\"\|census data\|Census data" src/ scripts/ \
  --include="*.py" --include="*.txt" | grep -v "src/etl/census"
grep -rln "census\|education" web/src/lib/strings.ts web/src/lib/dashboard/search.ts
```

That returns the live list of files that name the domain set. Work from it.
If it turns up a file this skill does not mention, the skill is stale — handle
the file and say so in your report.

## Step 1: The hard gate — domain config

Add `<DOMAIN>_DOMAIN_CONFIG` in `src/utils/validators.py` and register it in
`DOMAIN_CONFIGS`. Copy the closest existing config; `git show
3f9d06e5:src/utils/validators.py` has the county-grain one.

Four keys, all required:

- `expected_column_prefix` — the leading fact columns in order (`year`, then
  geography FKs).
- `forbidden_fact_columns` — name/label columns that must never appear in a
  fact table (they belong in dimensions). Include every `*_name` the source
  publishes.
- `id_rules` — FK column → expected string length (`county_fips`: 5,
  `tract_geoid`: 11).
- `detail_level_geography_rules` — per detail level, which geography FKs are
  `"null"` vs `"not_null"`. With multiple FK columns the invariant is
  **exactly one non-NULL per row**; state-level rows have all of them NULL.

Getting `detail_level_geography_rules` wrong produces a validator that accepts
bad geography silently. Write it from the source's actual level set, not from
what a sibling domain happens to have.

## Step 2: Detail-level file map

`src/utils/transformers.py` holds `EDUCATION_DETAIL_LEVEL_FILES` /
`CENSUS_DETAIL_LEVEL_FILES` — detail level → output parquet filename. Reuse an
existing map if the level set matches exactly; add a new one if it does not.
`export_to_parquet` (`src/utils/transformers.py`) defaults to the education map, so a domain with a
different level set **must** pass its own.

## Step 3: The ETL domain package

Create `src/etl/{domain}/`:

- `__init__.py`
- `CLAUDE.md` — the domain doc. Model it on `src/etl/census/CLAUDE.md`: what
  the domain is, the fact key columns table, detail levels and geography
  nulling, year semantics, suppression conventions, and any domain-specific
  vocabulary. Keep it short; it grows as topics land.
- `AGENTS.md` — a symlink: `ln -s CLAUDE.md AGENTS.md`

Topic names are unique across domains (root `CLAUDE.md`, "Data Hierarchy"),
so the new domain's topics may not reuse a name any `topic-status.yaml` entry
holds; a subject another domain already covers takes a qualified name
(`census/pep/estimated_births` beside `health/oasis/births`).

## Step 4: Data Talk (the silent gate)

These carry hand-written prose naming the domains and their geography levels.
Update every one that the Step 0 grep returned:

- `src/datatalk/planner.py` — the geography-resolution instruction. **This is
  the one that causes wrong answers if skipped.**
- `src/datatalk/digest.py` — the domain list in the catalog digest.
- `src/datatalk/system_prompt.txt` — domain list and year semantics.
- `src/datatalk/executor.py` — place-name ambiguity commentary.
- `src/datatalk/analysis/catalog.py` — check for domain-specific dispatch notes.

## Step 5: API and MCP discoverability

- `src/api/main.py` `openapi_tags` — add a tag for the domain. Routes already
  tag themselves via `spec.main_topic` (`src/api/router_factory.py`), so this
  affects docs only.
- `src/mcp/server.py` — several tool field descriptions enumerate the valid
  main topics and default to `"education"`. Update the **descriptions**; leave
  the defaults alone.
- `src/mcp/usage_doc.py`, `src/mcp/link_query/discovery.py` — check for domain
  lists.

## Step 6: Web (bilingual)

- `web/src/lib/strings.ts` — the domain card (title + blurb). **Both `EN` and
  `ES`**, per the i18n rule in the root `CLAUDE.md`. Set `live: false` until
  the first topic is actually approved and served.
- `web/src/lib/dashboard/search.ts` — Data Explorer synonym maps
  (`SYNONYMS_EN` / `SYNONYMS_ES`). Add the lay terms a visitor would type for
  this domain that do not already appear in dataset titles.

## Step 7: Internal docs

- Root `CLAUDE.md` — the Project Overview line names the covered domains.
- `src/utils/demographics.py` / `src/utils/crosswalks.py` — only if the domain
  introduces demographic vocabulary or geography name resolution the shared
  helpers do not cover yet.
- The skills in `.claude/skills/` use domains as *examples* only. Edit them only if this domain introduces a convention the
  `data-cleaning-standards` skill does not already cover.

## If the domain needs its own dimension

Only when the grain is an entity with no existing dimension. This is
additional work beyond the steps above, and it is worth pushing back on: a
crosswalk to county is usually cheaper and links better across domains. If a
dimension is genuinely required, it must also be registered in:

- `src/utils/dimension_contracts.py` → `dimension_source_dirs()`
- `scripts/generate_dimension_contracts.py`
- `scripts/check_contracts.py`
- `scripts/approve_topic.py` (hash baselines)

## Out of scope

- Anything under `data/`, `contracts/`, or `topic-status.yaml` — those come
  with the first topic, via `/full-pipeline` and `/approve-topic`.
- `README.md` and `mirror/README.public.md` — public claims about what the
  platform serves. Leave them until the first topic is approved and served.
- R2 — gold and bronze buckets are shared; the domain is just a new key
  prefix. No infrastructure change of any kind.
- Data Talk eval baselines (`evals/datatalk/`) — they shift when real data
  lands, not at setup.

## Verify

```bash
uv run ruff check src/ && uv run ruff format --check src/
uv run pytest
uv run python -c "from src.utils.validators import DOMAIN_CONFIGS; print(sorted(DOMAIN_CONFIGS))"
cd web && npm test
```

No topic exists yet, so end-to-end validation cannot run. Confirm instead that
both suites are green and that `DOMAIN_CONFIGS` resolves the new domain.

## Report

State what you changed, what you deliberately deferred to the first-topic
work, and the judgment call you made on `detail_level_geography_rules`. Flag
two follow-ups for the user:

- The org wiki positioning note
  (`~/projects/_georgia-civic-data/knowledge/products/georgia-civic-data/`) —
  a new domain changes what the product publicly covers, and the marketing
  agents work from the wiki, not from this repo.
- `README.md` / `mirror/README.public.md` / the `live: true` flag in
  `strings.ts`, all of which wait for the first served topic.

Commit with a `feat({domain}):` subject.
