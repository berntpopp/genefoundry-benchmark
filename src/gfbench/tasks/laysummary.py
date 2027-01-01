"""Matched Inspect tasks for plain-language summaries of genetic results (skill test set)."""

from inspect_ai import Task, task

from gfbench.conditions import Condition, build_condition
from gfbench.datasets import load_laysummary_samples
from gfbench.scorers import laysummary_checks
from gfbench.tasks.common import GENERATION_CONFIG, protocol_kwargs, with_skill
from gfbench.tasks.literature import SKILL_SET_SYSTEM_MESSAGE

_SUITE = "laysummary_core"


def build_laysummary_task(
    condition: Condition, protocol: str, split: str, lang: str = "en"
) -> Task:
    """Build a lay-summary task for one tool-access condition."""
    bundle = build_condition(condition)
    # one suite per language, so arms of different languages are never pooled
    suite = _SUITE if lang == "en" else f"laysummary_{lang}_core"
    metadata = {"condition": bundle.metadata["condition"], "suite": suite}
    system, metadata = with_skill(SKILL_SET_SYSTEM_MESSAGE, metadata)
    return Task(
        dataset=load_laysummary_samples(split, lang),
        scorer=laysummary_checks(),
        metadata=metadata,
        **protocol_kwargs(protocol, bundle, system, GENERATION_CONFIG),
    )


@task
def laysummary_closed_book(
    protocol: str = "v3", split: str = "dev", lang: str = "en"
) -> Task:
    """Write lay summaries without external tools."""
    return build_laysummary_task(Condition.CLOSED_BOOK, protocol, split, lang)


@task
def laysummary_genefoundry(
    protocol: str = "v3", split: str = "dev", lang: str = "en"
) -> Task:
    """Write lay summaries with the GeneFoundry MCP."""
    return build_laysummary_task(Condition.GENEFOUNDRY, protocol, split, lang)
