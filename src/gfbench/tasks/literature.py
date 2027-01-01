"""Matched Inspect tasks for literature claim checking (skill test set)."""

from inspect_ai import Task, task

from gfbench.conditions import Condition, build_condition
from gfbench.datasets import load_literature_samples
from gfbench.scorers import literature_match
from gfbench.tasks.common import GENERATION_CONFIG, protocol_kwargs, with_skill

_SUITE = "literature_core"
SKILL_SET_SYSTEM_MESSAGE = (
    "Answer the research genetics question accurately. Use only the tools made "
    "available in this run. If evidence is unavailable, say so rather than "
    "inventing it. Follow the answer format the question asks for."
)


def build_literature_task(condition: Condition, protocol: str, split: str) -> Task:
    """Build a literature claim-check task for one tool-access condition."""
    bundle = build_condition(condition)
    metadata = {"condition": bundle.metadata["condition"], "suite": _SUITE}
    system, metadata = with_skill(SKILL_SET_SYSTEM_MESSAGE, metadata)
    return Task(
        dataset=load_literature_samples(split),
        scorer=literature_match(),
        metadata=metadata,
        **protocol_kwargs(protocol, bundle, system, GENERATION_CONFIG),
    )


@task
def literature_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """Check literature claims without external tools."""
    return build_literature_task(Condition.CLOSED_BOOK, protocol, split)


@task
def literature_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """Check literature claims with the GeneFoundry MCP."""
    return build_literature_task(Condition.GENEFOUNDRY, protocol, split)
