"""OASIS Alzheimer's disease and related dementias (ADRD): the shared cause list.

The three ADRD Data Table Tool modules (deaths ``mortalityadrd``, hospital
discharges ``dischargeadrd``, ER visits ``eradrd``) serve one cause list,
``ADRD Causes``: each module's ``config/data/causeMortalityADRD.json`` is the
same file (checked 2026-10-28). This module pins that list once, for the
three ``dementia_*`` rate topics, which read it through the OASIS rate-topic
helper (``_rate_topic.py``):

- :data:`TREE`, the page's list in its order: the ``All ADRD Causes`` total,
  then 8 groups, three of them with causes listed under them. The labels are
  the ones OASIS *returns* (the response row headers); the page and the
  request spell one of them differently (:data:`PAGE_VALUE_ALIASES`).
- :func:`cause_list`, the helper's nested :class:`~_rate_topic.CauseList`,
  optionally without causes a topic does not serve.
- :func:`check_page_cause_tree`, the helper's page check with that alias:
  ``_rate_topic.check_page_cause_tree`` compares the page's values with the
  response labels and so cannot read this list.
- :data:`ICD10`, the code each label names: our reading of the labels, which
  are ICD-10 (and ICD-10-CM) titles; OASIS publishes no code list for these
  modules (no definitions page; the mortality page links only its known data
  issues, ``/dtt/content/KDIADRDMort.htm``).

What the list holds differs by module, so each topic checks it: in the deaths
module (ICD-10 underlying cause) the 8 groups add up exactly to ``All ADRD
Causes`` and 9 causes never have a death, while the catalog
(``docs/health-data-sources.md`` B7) found the hospital modules' causes do not
always add up to their parents or the total.
"""

from __future__ import annotations

import json
from collections.abc import Collection, Sequence
from pathlib import Path

from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _rate_topic as rt

SOURCE = "ADRD Causes"  # the request's CauseSource
SLUG = "adrdcauses"  # file-name part (_dtt.cause_source_slug)
TOTAL_LABEL = "All ADRD Causes"  # the request's CauseParentFirstItem

# The page's list after its total, in its order: group label -> [(label,
# code), ...], the group first, then the causes listed under it. Labels are
# OASIS's response row headers.
TREE: dict[str, list[tuple[str, str]]] = {
    "Creutzfeldt-Jakob Disease": [
        ("Creutzfeldt-Jakob Disease", "creutzfeldt_jakob_disease"),
    ],
    "Vascular Dementia": [("Vascular Dementia", "vascular_dementia")],
    "Dementia in Other Diseases": [
        ("Dementia in Other Diseases", "dementia_in_other_diseases"),
        ("Dementia with Anxiety", "dementia_with_anxiety"),
        (
            "Dementia with Behavioral Disturbance",
            "dementia_with_behavioral_disturbance",
        ),
        ("Dementia with Mood Disturbance", "dementia_with_mood_disturbance"),
        ("Dementia with Psychotic Disturbance", "dementia_with_psychotic_disturbance"),
        (
            "Dementia Without Behavioral Disturbance",
            "dementia_without_behavioral_disturbance",
        ),
    ],
    "Unspecified Dementia": [("Unspecified Dementia", "unspecified_dementia")],
    "Huntington's Disease": [("Huntington's Disease", "huntingtons_disease")],
    "Parkinson's Disease Only": [
        ("Parkinson's Disease Only", "parkinsons_disease_only"),
    ],
    "Alzheimer's Disease": [
        ("Alzheimer's Disease", "alzheimers_disease"),
        ("Alzheimer's Disease with Early Onset", "alzheimers_disease_early_onset"),
        ("Alzheimer's Disease with Late Onset", "alzheimers_disease_late_onset"),
        ("Other Alzheimer's Disease", "other_alzheimers_disease"),
        ("Alzheimer's Disease, Unspecified", "alzheimers_disease_unspecified"),
    ],
    "Other Degenerative Diseases of the Nervous System": [
        (
            "Other Degenerative Diseases of the Nervous System",
            "other_degenerative_nervous_system_diseases",
        ),
        ("Frontotemporal Dementia", "frontotemporal_dementia"),
        ("Senile Degeneration of Brain", "senile_degeneration_of_brain"),
        (
            "Degeneration of Nervous System Due to Alcohol",
            "alcoholic_degeneration_of_nervous_system",
        ),
        (
            "Other Specified Degenerative Disease of Nervous System",
            "other_specified_degenerative_nervous_system_diseases",
        ),
        (
            "Neurocognitive Disorder with Lewy Bodies",
            "neurocognitive_disorder_with_lewy_bodies",
        ),
        ("Corticobasal Degeneration", "corticobasal_degeneration"),
        (
            "Degenerative Disease of Nervous System",
            "degenerative_nervous_system_disease_unspecified",
        ),
    ],
}

# The page (and so the request's CauseTypes) spells these values differently
# from the label OASIS returns: page value -> response label.
PAGE_VALUE_ALIASES: dict[str, str] = {
    "Degeneration of Nervous System due to Alcohol": (
        "Degeneration of Nervous System Due to Alcohol"
    ),
}

# ICD-10 code each label names (our reading: every label is the title of an
# ICD-10 or ICD-10-CM code; OASIS publishes no code list). "CM" marks codes
# that exist only in ICD-10-CM, the clinical modification used for hospital
# records; deaths are coded in ICD-10.
ICD10: dict[str, str] = {
    "creutzfeldt_jakob_disease": "A81.0",
    "vascular_dementia": "F01",
    "dementia_in_other_diseases": "F02",
    "dementia_with_anxiety": "CM subcode of F02/F03",
    "dementia_with_behavioral_disturbance": "CM subcode of F02/F03",
    "dementia_with_mood_disturbance": "CM subcode of F02/F03",
    "dementia_with_psychotic_disturbance": "CM subcode of F02/F03",
    "dementia_without_behavioral_disturbance": "CM subcode of F02/F03",
    "unspecified_dementia": "F03",
    "huntingtons_disease": "G10",
    "parkinsons_disease_only": "G20",
    "alzheimers_disease": "G30",
    "alzheimers_disease_early_onset": "G30.0",
    "alzheimers_disease_late_onset": "G30.1",
    "other_alzheimers_disease": "G30.8",
    "alzheimers_disease_unspecified": "G30.9",
    "other_degenerative_nervous_system_diseases": "G31",
    "frontotemporal_dementia": "CM G31.09",
    "senile_degeneration_of_brain": "G31.1",
    "alcoholic_degeneration_of_nervous_system": "G31.2",
    "other_specified_degenerative_nervous_system_diseases": "G31.8",
    "neurocognitive_disorder_with_lewy_bodies": "CM G31.83",
    "corticobasal_degeneration": "CM G31.85",
    "degenerative_nervous_system_disease_unspecified": "G31.9",
}


def cause_list(drop: Collection[str] = (), *, selected_total: bool = True):
    """The nested ``ADRD Causes`` list (``rt.CauseList.nested``), without the
    codes in ``drop``. A dropped group must drop every cause listed under it.

    The full list (``drop`` empty) is the one a topic *reads* with: the
    helper maps every label a response carries and checks OASIS's ``Selected
    Causes Total`` against the sum of the selected listed causes (the deaths
    module returns that row on every response that selects several causes;
    ``selected_total=True`` stops the run on one without it).
    """
    unknown = set(drop) - set(ICD10)
    if unknown:
        raise ValueError(f"not ADRD codes: {sorted(unknown)}")
    tree: dict[str, list[tuple[str, str]]] = {}
    for group, members in TREE.items():
        kept = [(label, code) for label, code in members if code not in drop]
        if members[0][1] in drop:
            if kept:
                raise ValueError(f"{group}: dropped, but not its causes {kept}")
            continue
        tree[group] = kept
    return rt.CauseList.nested(
        SOURCE, SLUG, TOTAL_LABEL, tree, selected_total=selected_total
    )


def check_page_cause_tree(bronze_dir: Path, module: str) -> dict[str, list[str]]:
    """Stop unless the page's cause list is :data:`TREE` exactly (groups,
    members, order), reading each page value through
    :data:`PAGE_VALUE_ALIASES`. Returns the page's hierarchy as response
    labels, for the manifest."""
    script = rt.page_script(bronze_dir, module)
    path = bronze_dir / "config" / script.catalog["causes"]
    page = json.loads(path.read_text(encoding="utf-8-sig"))[SOURCE]
    served = {
        PAGE_VALUE_ALIASES.get(g, g): [
            PAGE_VALUE_ALIASES.get(item["value"], item["value"]) for item in items
        ]
        for g, items in page.items()
    }
    pinned = {TOTAL_LABEL: [TOTAL_LABEL]} | {
        group: [label for label, _ in members] for group, members in TREE.items()
    }
    if served != pinned or list(served) != list(pinned):
        raise ValueError(
            f"{SOURCE}: the page's list differs from _adrd.TREE; update the tree, "
            f"the codes and the prose. Page: {served}"
        )
    return served


# The F02 subcodes ICD-10-CM added on 2022-10-01 (F02.82-F02.84 and the
# severity codes F02.A-, F02.B-, F02.C-; our reading of the labels and of the
# ER module's definitions page): no hospital stay or ER visit could carry
# them before 2022. Shane's rule (2026-10-29, decision 1): their rows of
# 2016-2021 are dropped, not served as zeros; 2022 stays (October-December
# only, caveated by each topic). Deaths never carry an F02 code.
F02_OCTOBER_2022 = (
    "dementia_with_anxiety",
    "dementia_with_mood_disturbance",
    "dementia_with_psychotic_disturbance",
)
F02_RECORDED_FROM = 2022
F02_REASON = (
    "code_added_october_2022 (decision 1, Shane 2026-10-29): an ICD-10-CM F02 "
    "subcode added on 2022-10-01, so no stay or visit could carry it before "
    "2022; its rows (0 in every place and group) are dropped, not served as "
    "zeros"
)


def f02_drop_rules(years: Sequence[int], codes: Collection[str] = F02_OCTOBER_2022):
    """``_hospital.DropRule`` s for ``codes`` (of :data:`F02_OCTOBER_2022`) in
    ``years`` before :data:`F02_RECORDED_FROM`."""
    unknown = set(codes) - set(F02_OCTOBER_2022)
    if unknown:
        raise ValueError(f"not October-2022 F02 codes: {sorted(unknown)}")
    early = tuple(y for y in years if y < F02_RECORDED_FROM)
    if not early:
        return ()
    return tuple(hosp.DropRule("cause", c, early, F02_REASON) for c in codes)
