"""Read-only snapshots of committed contracts for cross-contract assertions.

Do not use this cache for temporary contracts or parser/registry unit tests:
those must exercise production loading and edits directly.
"""

from functools import cache
from pathlib import Path

import yaml


@cache
def committed_contract(path: Path) -> dict:
    return yaml.safe_load(path.read_text())
