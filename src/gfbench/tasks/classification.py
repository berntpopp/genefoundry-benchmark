"""Matched Inspect tasks for five-tier germline variant classification (skill test set)."""

from inspect_ai import Task, task

from gfbench.conditions import Condition, build_condition
from gfbench.datasets import load_classification_samples
from gfbench.scorers import tier_match
from gfbench.tasks.common import GENERATION_CONFIG, protocol_kwargs, with_skill

_SUITE = "classification_core"
CLASSIFICATION_SYSTEM_MESSAGE = (
    "Answer the research genetics question accurately. Use only the tools made "
    "available in this run. If evidence is unavailable, say so rather than "
    "inventing it. Classify the germline variant by the ACMG/AMP five-tier scheme "
    "from the evidence you can gather. Return only one of: pathogenic, likely "
    "pathogenic, uncertain significance, likely benign, benign."
)


def build_classification_task(condition: Condition, protocol: str, split: str) -> Task:
    """Build a classification task for one tool-access condition."""
    bundle = build_condition(condition)
    metadata = {"condition": bundle.metadata["condition"], "suite": _SUITE}
    system, metadata = with_skill(CLASSIFICATION_SYSTEM_MESSAGE, metadata)
    return Task(
        dataset=load_classification_samples(split),
        scorer=tier_match(),
        metadata=metadata,
        **protocol_kwargs(protocol, bundle, system, GENERATION_CONFIG),
    )


@task
def classification_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """Classify variants without external tools."""
    return build_classification_task(Condition.CLOSED_BOOK, protocol, split)


@task
def classification_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """Classify variants with the GeneFoundry MCP (set GFBENCH_BLOCKED_TOOL_PREFIXES to withhold the gold source)."""
    return build_classification_task(Condition.GENEFOUNDRY, protocol, split)
