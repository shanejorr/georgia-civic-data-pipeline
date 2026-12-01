"""Every gosa contract keeps the publisher's acronyms as tags.

The emitter derives one tag from the long publisher name ("governor's office of
education and workforce strategy"); readers and older docs still search by GOSA
and GOEWS, so each gosa transform passes ``tags=SOURCE_TAGS``.
"""

from pathlib import Path

from src.etl.education.gosa import SOURCE_TAGS
from tests.support.contracts import committed_contract

CONTRACTS = Path(__file__).resolve().parent.parent / "contracts" / "education"


def _sub_topic(doc: dict) -> str | None:
    for cp in doc["schema"][0].get("customProperties") or []:
        if cp["property"] == "sub_topic":
            return cp["value"]
    return None


def test_gosa_contracts_carry_source_tags():
    contracts = [
        (p, committed_contract(p)) for p in sorted(CONTRACTS.glob("*.odcs.yaml"))
    ]
    gosa = [(p, doc) for p, doc in contracts if _sub_topic(doc) == "gosa"]
    assert len(gosa) >= 30
    for path, doc in gosa:
        assert set(SOURCE_TAGS) <= set(doc["tags"]), f"{path.name} tags {doc['tags']}"
