"""Topic names are unique across main_topics.

A topic's name, the last part of its ``main_topic/sub_topic/topic`` key, must
mean one dataset everywhere it stands alone: gold and contract file names, MCP
and Data Talk dataset names, links and stories. So no two
``topic-status.yaml`` entries, in any domain and retired tombstones included,
share one (Shane, 2026-10-30; root ``CLAUDE.md``, "Data Hierarchy").

Pure helpers, no I/O. The rule is enforced by
``tests/test_topic_names_unique.py`` (the tracker and the committed
contracts), ``scripts/sync_topic_status.py`` (refuses to add a clashing bronze
dir), ``scripts/approve_topic.py`` (refuses to approve one) and
``src.api.registry.build_registry`` (refuses to build).
"""

from __future__ import annotations

from collections.abc import Iterable

RULE = (
    "topic names must be unique across every main_topic, because one bare "
    "name must mean one dataset in file names, MCP and Data Talk dataset "
    "names, links and stories (root CLAUDE.md, 'Data Hierarchy')"
)


def topic_name(key: str) -> str:
    """The topic name of a ``main/sub/topic`` (or ``main/topic``) key."""
    return key.strip("/").rsplit("/", 1)[-1]


def shared_topic_names(keys: Iterable[str]) -> dict[str, list[str]]:
    """Each topic name more than one key uses, with those keys (sorted)."""
    by_name: dict[str, set[str]] = {}
    for key in keys:
        by_name.setdefault(topic_name(key), set()).add(key)
    return {
        name: sorted(found) for name, found in sorted(by_name.items()) if len(found) > 1
    }


def name_clashes(key: str, keys: Iterable[str]) -> list[str]:
    """The keys other than ``key`` that use ``key``'s topic name (sorted)."""
    name = topic_name(key)
    return sorted({k for k in keys if k != key and topic_name(k) == name})


def clash_message(name: str, keys: Iterable[str]) -> str:
    """One line naming a shared topic name, its keys and the rule."""
    return f"topic name '{name}' is used by {', '.join(sorted(keys))}; {RULE}"
