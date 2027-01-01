"""Matched Inspect tasks for somatic variant tiering by tumour type (skill test set)."""

from inspect_ai import Task, task

from gfbench.conditions import Condition, build_condition
from gfbench.datasets import load_somatic_samples
from gfbench.scorers import somatic_tier
from gfbench.tasks.common import GENERATION_CONFIG, protocol_kwargs, with_skill
from gfbench.tasks.literature import SKILL_SET_SYSTEM_MESSAGE

_SUITE = "somatic_core"


def build_somatic_task(condition: Condition, protocol: str, split: str) -> Task:
    """Build a somatic interpretation task for one tool-access condition."""
    bundle = build_condition(condition)
    metadata = {"condition": bundle.metadata["condition"], "suite": _SUITE}
    system, metadata = with_skill(SKILL_SET_SYSTEM_MESSAGE, metadata)
    return Task(
        dataset=load_somatic_samples(split),
        scorer=somatic_tier(),
        metadata=metadata,
        **protocol_kwargs(protocol, bundle, system, GENERATION_CONFIG),
    )


@task
def somatic_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """Tier somatic variants without external tools."""
    return build_somatic_task(Condition.CLOSED_BOOK, protocol, split)


@task
def somatic_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """Tier somatic variants with the GeneFoundry MCP."""
    return build_somatic_task(Condition.GENEFOUNDRY, protocol, split)
