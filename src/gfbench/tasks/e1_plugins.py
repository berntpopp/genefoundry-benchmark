"""E1 curation tasks (docs/prereg/E1_plugins.md): plug-in gain on the NDD and kidney sets.

Arms differ only in the tool surface, set in the environment (README rules, E1 section 4):
the registry served by the second router instance (GENEFOUNDRY_MCP_URL), its label
(GFBENCH_ARM_TAG=R30 or R33), the withheld prefixes
(GFBENCH_BLOCKED_TOOL_PREFIXES=clingen_,gencc_,panelapp_,orphanet_) and the leak filter
(GFBENCH_LEAK_SPEC=experiments/2026-12-w3/e1_leak_spec.json). Scoring is rule-based with the
committed synonym table; there is no LLM judge.
"""

import json
import os
import re
from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.scorer import Score, Scorer, Target, accuracy, scorer, stderr
from inspect_ai.solver import TaskState

from gfbench.conditions import Condition, build_condition
from gfbench.datasets import load_e1_curation_samples
from gfbench.tasks.common import GENERATION_CONFIG, protocol_kwargs
from gfbench.tasks.literature import SKILL_SET_SYSTEM_MESSAGE

_SUITE = "e1_curation_core"
_SYNONYMS = (
    Path(__file__).resolve().parents[3] / "experiments/2026-12-w3/e1_synonyms.json"
)
_FIELD = {
    "inheritance": "inheritance",
    "group": "group",
    "evidence_yes": "evidence",
    "evidence_no": "evidence",
}


def _synonyms() -> dict[str, dict[str, list[str]]]:
    data: dict[str, dict[str, list[str]]] = json.loads(_SYNONYMS.read_text())
    return data


def answer_text(completion: str) -> str:
    """The first string of the JSON ``answers`` array, else the whole completion."""
    match = re.search(r"\{.*\}", completion, re.DOTALL)
    if match:
        try:
            answers = json.loads(match.group(0)).get("answers")
            if isinstance(answers, list) and answers:
                return str(answers[0])
        except (ValueError, AttributeError):
            pass
    return completion


def classes(text: str, kind: str) -> set[str]:
    """Every class of the item type whose listed form occurs as a whole phrase in ``text``."""
    norm = " " + " ".join(re.sub(r"[^a-z0-9\- ]+", " ", text.lower()).split()) + " "
    found = {
        cls
        for cls, forms in _synonyms()[_FIELD[kind]].items()
        if any(f" {form} " in norm for form in forms)
    }
    if kind == "inheritance" and "XL" in found:
        found -= {"AD", "AR"}  # "X-linked recessive" names XL, not AR
    if _FIELD[kind] == "evidence" and " not supported " in norm:
        found -= {"yes"}  # "not supported" contains "supported"
    return found


def e1_value(completion: str, target: str, kind: str) -> tuple[float, set[str]]:
    found = classes(answer_text(completion), kind)
    return (1.0 if found == {target} else 0.0), found


@scorer(metrics=[accuracy(), stderr()])
def e1_class_match() -> Scorer:
    """1 if exactly one class is found and it is the target; else 0."""

    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        kind = str(state.metadata["type"])
        value, found = e1_value(completion, target.text, kind)
        meta: dict[str, object] = {"type": kind, "classes": sorted(found)}
        if not found:
            meta["outcome"] = "not_attempted"
        return Score(value=value, answer=completion, metadata=meta)

    return score


def build_e1_task(condition: Condition, protocol: str, split: str) -> Task:
    if split in ("heldout", "all") and not os.environ.get("GFBENCH_E1_SEALED"):
        raise RuntimeError("the held-out E1 run needs GFBENCH_E1_SEALED")
    bundle = build_condition(condition)
    return Task(
        dataset=load_e1_curation_samples(split),
        scorer=e1_class_match(),
        metadata={"condition": bundle.metadata["condition"], "suite": _SUITE},
        **protocol_kwargs(
            protocol, bundle, SKILL_SET_SYSTEM_MESSAGE, GENERATION_CONFIG
        ),
    )


@task
def e1_curation_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """E1 curation items without external tools (arm 1)."""
    return build_e1_task(Condition.CLOSED_BOOK, protocol, split)


@task
def e1_curation_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """E1 curation items through the GeneFoundry gateway (arms R30 and R33 by environment)."""
    return build_e1_task(Condition.GENEFOUNDRY, protocol, split)
