"""Matched Inspect tasks for reviewing synthetic lab reports with planted errors (skill test set)."""

from inspect_ai import Task, task

from gfbench.conditions import Condition, build_condition
from gfbench.datasets import load_reportreview_samples
from gfbench.scorers import report_review
from gfbench.tasks.common import GENERATION_CONFIG, protocol_kwargs, with_skill

_SUITE = "reportreview_core"
REPORTREVIEW_SYSTEM_MESSAGE = (
    "Answer the research genetics question accurately. Use only the tools made "
    "available in this run. If evidence is unavailable, say so rather than "
    "inventing it. Review this genetic laboratory report for errors before sign-out. "
    "Return only a markdown table with the columns | Severity | Quote | Problem |, one "
    "row per error: Severity is Critical, Major or Minor, Quote is the erroneous text "
    "copied verbatim from the report. If the report has no errors, return the table "
    "header with no rows."
)


def build_reportreview_task(condition: Condition, protocol: str, split: str) -> Task:
    """Build a report-review task for one tool-access condition."""
    bundle = build_condition(condition)
    metadata = {"condition": bundle.metadata["condition"], "suite": _SUITE}
    system, metadata = with_skill(REPORTREVIEW_SYSTEM_MESSAGE, metadata)
    return Task(
        dataset=load_reportreview_samples(split),
        scorer=report_review(),
        metadata=metadata,
        **protocol_kwargs(protocol, bundle, system, GENERATION_CONFIG),
    )


@task
def reportreview_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """Review reports without external tools."""
    return build_reportreview_task(Condition.CLOSED_BOOK, protocol, split)


@task
def reportreview_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """Review reports with the GeneFoundry MCP enabled."""
    return build_reportreview_task(Condition.GENEFOUNDRY, protocol, split)


@task
def reportreview_competitor(protocol: str = "v3", split: str = "dev") -> Task:
    """Review lab reports with a comparator server (GFBENCH_COMPETITOR_*), skills off (W4-4)."""
    return build_reportreview_task(Condition.COMPETITOR, protocol, split)
