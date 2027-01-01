"""Matched Inspect tasks for the fleet-answerable GeneTuring tasks."""

from inspect_ai import Task, task

from gfbench.conditions import Condition, build_condition
from gfbench.datasets import load_geneturing_samples
from gfbench.scorers import geneturing_match
from gfbench.tasks.common import GENERATION_CONFIG, protocol_kwargs

_SUITE = "geneturing_core"
GENETURING_SYSTEM_MESSAGE = (
    "Answer the research genetics question accurately. Use only the tools made "
    "available in this run. If evidence is unavailable, say so rather than "
    "inventing it. Return only the final answer strings: an official gene symbol "
    "(one string per gene), a chromosome such as chr1, or Yes or No."
)


def build_geneturing_task(
    condition: Condition, protocol: str = "v1", split: str = "all"
) -> Task:
    """Build a GeneTuring task for one tool-access condition."""
    bundle = build_condition(condition)
    metadata = {"condition": bundle.metadata["condition"], "suite": _SUITE}
    if bundle.name is Condition.GENEFOUNDRY:
        metadata["mcp_url"] = bundle.metadata["mcp_url"]
    return Task(
        dataset=load_geneturing_samples(split),
        scorer=geneturing_match(),
        metadata=metadata,
        **protocol_kwargs(
            protocol, bundle, GENETURING_SYSTEM_MESSAGE, GENERATION_CONFIG
        ),
    )


@task
def geneturing_closed_book(protocol: str = "v1", split: str = "all") -> Task:
    """Evaluate GeneTuring questions without external tools."""
    return build_geneturing_task(Condition.CLOSED_BOOK, protocol, split)


@task
def geneturing_genefoundry(protocol: str = "v1", split: str = "all") -> Task:
    """Evaluate GeneTuring questions with the GeneFoundry MCP enabled."""
    return build_geneturing_task(Condition.GENEFOUNDRY, protocol, split)


@task
def geneturing_competitor(protocol: str = "v3", split: str = "all") -> Task:
    """Evaluate GeneTuring questions with a competing MCP server (GFBENCH_COMPETITOR_*)."""
    return build_geneturing_task(Condition.COMPETITOR, protocol, split)
