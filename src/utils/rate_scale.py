"""A rate column's per-N scale: the one place it is read.

A rate metric is ``scale * numerator / denominator`` on every row, so several
rows pool as ``scale * SUM(numerator) / SUM(denominator)``. The unit names the
rate's class, never its per-N factor; the factor lives in the column name
(``death_rate_per_100k``, ``net_international_migration_rate_per_1k``,
``er_visits_per_1000_beneficiaries``). This module reads it from there:

- ``rate_per_population`` / ``signed_rate_per_population``: the factor the name
  spells (``per_1k`` / ``per_1000`` -> 1,000, ``per_10k`` -> 10,000,
  ``per_100k`` / ``per_100000`` / ``per_100_000`` -> 100,000). A name that
  spells none is UNKNOWN (``None``), never a silent 1: pooling would come back
  1,000 or 100,000 times off. The contract emitter refuses to write such a
  column, and a test over every committed contract keeps it so.
- ``proportion`` / ``ratio``: 1 (a share on the 0-1 scale; ``ratio`` is a
  rescaled 0-100 percentage, divided by 100 at transform time). A name
  spelling a per-N factor contradicts the unit, so it is unknown too.
- anything else (``rate_per_area`` people per square mile, ``currency``
  dollars per beneficiary, ...): the factor the name spells, else 1.

Consumers: MCP ``aggregate(agg='weighted_rate')`` (``src/mcp/tools.py``), its
advisories, Data Talk's pooled figure (``src/datatalk/pooled.py``) and
statistical analysis (the Poisson fit's ``per``, ``src/datatalk/analysis/``),
and the contract emitter's check (``src/utils/contract_emitter.py``).
"""

from __future__ import annotations

import re

# Population-scaled rates: the per-N factor is required in the name.
POPULATION_RATE_UNITS: frozenset[str] = frozenset(
    {"rate_per_population", "signed_rate_per_population"}
)
# Shares on the 0-1 scale: scale 1 by definition.
SHARE_UNITS: frozenset[str] = frozenset({"proportion", "ratio"})

# ``per_<digits>`` with an optional k (thousand) / m (million) suffix and
# optional thousands underscores (``per_100_000``), bounded by ``_`` or the
# ends of the name: per_1k, per_1000, per_10k, per_100k, per_1000_beneficiaries.
_PER_N = re.compile(r"(?:^|_)per_(\d+(?:_\d{3})*)(k|m)?(?=_|$)")
_SUFFIX = {"": 1, "k": 1_000, "m": 1_000_000}


def name_factors(name: str) -> set[int]:
    """Every per-N factor ``name`` spells (empty when none)."""
    return {
        int(digits.replace("_", "")) * _SUFFIX[suffix]
        for digits, suffix in _PER_N.findall(name or "")
    }


def rate_scale(name: str, unit: str | None) -> int | None:
    """The factor a rate column carries over its parts: ``value = scale *
    numerator / denominator``. ``None`` when it cannot be told (a
    per-population rate whose name spells no factor, a share whose name
    spells one, or a name spelling two different factors)."""
    factors = name_factors(name)
    if len(factors) > 1 or 0 in factors:
        return None
    spelled = next(iter(factors), None)
    if unit in POPULATION_RATE_UNITS:
        return spelled
    if unit in SHARE_UNITS:
        return 1 if spelled is None else None
    return 1 if spelled is None else spelled


def per_phrase(scale: int) -> str:
    """``'per 1,000'`` (``''`` for scale 1, which needs no words)."""
    return "" if scale == 1 else f"per {scale:,}"


def pooled_formula(numerator: str, denominator: str, scale: int) -> str:
    """The pooled rate as SQL-valid text: ``SUM(num) / SUM(den)``, or
    ``1000 * SUM(num) / SUM(den)`` for a rate per 1,000."""
    base = f"SUM({numerator}) / SUM({denominator})"
    return base if scale == 1 else f"{scale} * {base}"
