# Data Review: births

**Date**: 2026-10-30
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: BLOCKED
**Claims**: N/A
**Must-fix count**: 0
**Blocker**: `transform.py` is newer than the transform manifest; gold is stale and must be re-generated before review.

## Summary

The review could not start because the topic's artifacts are stale. The transform source file was modified after the manifest and validation were produced, so any claims extracted from the manifest or contract would be claims about an older generation of gold. Re-run `uv run python -m src.etl.health.oasis.births.transform` (which self-validates) and then re-invoke the data-review-kimi skill.

## Blocker Evidence

```text
transform mtime : 2026-10-30T03:30:07.566292+00:00
manifest gen    : 2026-10-30T03:23:12.739877+00:00
validation ts   : 2026-10-30T03:23:13.017872+00:00
validation pass : True
STALE
read_loss: 0 events, 0 unacknowledged
```

`transform.py` mtime (`03:30:07`) is after manifest `generated_at` (`03:23:12`). Although `_validation.json` passed and is newer than the manifest, the transform source itself changed after the gold run, so the manifest no longer reflects the current transform logic.

## Preconditions Checked

| Precondition | Result |
|---|---|
| `transform.py` exists | Yes (`src/etl/health/oasis/births/transform.py`) |
| Gold parquet exists | Yes (`data/gold/health/births/year=2000/` … `year=2025/`) |
| Contract exists | Yes (`contracts/health/births.odcs.yaml`) |
| Manifest exists | Yes (`data/gold/health/births/_transform_manifest.json`) |
| Validation exists | Yes (`data/gold/health/births/_validation.json`) |
| Validation passed | Yes (`"passed": true`) |
| Read loss acknowledged | Yes (0 events) |
| Freshness | **FAILED** — transform source newer than manifest |

## Required Fixes

None — review blocked pending a fresh transform run.

## Notes

- Shared bronze directories: `data/bronze/health/oasis/dtt_birth`, `data/bronze/health/oasis/dtt_population`.
- No claim register, universal probes, shadow recomputation, or code audit were performed because the preconditions require fresh gold.
