"""Which bronze directories a topic reads.

By default a topic reads its own directory, ``data/bronze/{main}/{sub}/{topic}``.
A topic built from shared bronze (a source that feeds several topics, landed
once in a directory named for the source) has no directory of its own; its
``topic-status.yaml`` entry names the directories it reads instead:

    health/oasis/premature_death_ypll_nchs_rankable:
      approved: false
      bronze:
      - health/oasis/dtt_mortality
      - health/oasis/dtt_population

Each item is a ``{main}/{sub}/{topic}`` path under ``data/bronze/``. When the
field is present it is the complete list: a topic that reads its own
directory as well as a shared one lists both.

The freshness gate (``scripts/check_bronze_freshness.py``), ``/next-topic``,
``/pipeline-status`` and the pipeline skills all resolve bronze through this
module, so they agree. From the shell:

    uv run python -m src.utils.bronze_dirs health oasis deaths_by_cause_nchs_rankable
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
STATUS_FILE = REPO / "topic-status.yaml"
BRONZE_ROOT = REPO / "data" / "bronze"


class BronzeFieldError(ValueError):
    """A ``bronze:`` field that is not a list of ``{main}/{sub}/{topic}`` paths."""


def load_status(status_file: Path = STATUS_FILE) -> dict[str, dict]:
    """The ``topics`` mapping of ``topic-status.yaml`` ({} when absent)."""
    if not status_file.exists():
        return {}
    data = yaml.safe_load(status_file.read_text()) or {}
    return data.get("topics") or {}


def declared_bronze(entry: dict | None, key: str) -> list[str] | None:
    """The entry's ``bronze:`` list, validated; None when it has no field."""
    if not entry or "bronze" not in entry:
        return None
    value = entry["bronze"]
    if not isinstance(value, list) or not value:
        raise BronzeFieldError(
            f"{key}: `bronze:` must be a non-empty list of main/sub/topic paths"
        )
    paths = []
    for item in value:
        parts = str(item).strip("/").split("/")
        if not isinstance(item, str) or len(parts) != 3 or not all(parts):
            raise BronzeFieldError(
                f"{key}: `bronze:` item {item!r} is not a main/sub/topic path"
            )
        paths.append("/".join(parts))
    if len(set(paths)) != len(paths):
        raise BronzeFieldError(f"{key}: `bronze:` lists a directory twice")
    return paths


def bronze_keys(
    main_topic: str,
    sub_topic: str,
    topic: str,
    *,
    status: dict[str, dict] | None = None,
) -> list[str]:
    """The ``{main}/{sub}/{topic}`` bronze paths the topic reads, in order."""
    key = f"{main_topic}/{sub_topic}/{topic}"
    topics = load_status() if status is None else status
    declared = declared_bronze(topics.get(key), key)
    return declared if declared is not None else [key]


def bronze_dirs(
    main_topic: str,
    sub_topic: str,
    topic: str,
    *,
    status: dict[str, dict] | None = None,
    bronze_root: Path = BRONZE_ROOT,
) -> list[Path]:
    """The bronze directories the topic reads, in order."""
    return [
        bronze_root / k
        for k in bronze_keys(main_topic, sub_topic, topic, status=status)
    ]


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 3:
        print("usage: python -m src.utils.bronze_dirs MAIN SUB TOPIC", file=sys.stderr)
        return 2
    try:
        for path in bronze_dirs(*args):
            print(path.relative_to(REPO).as_posix())
    except BronzeFieldError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
