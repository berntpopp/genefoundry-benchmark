"""Matched Inspect tasks for the MARRVEL-compatible benchmark subset."""

import os

from inspect_ai import Task, task
from inspect_ai.model import GenerateConfig, ResponseSchema
from inspect_ai.scorer import model_graded_fact
from inspect_ai.util import JSONSchema

from gfbench.conditions import Condition, ConditionBundle, build_condition
from gfbench.datasets import load_marrvel_samples
from gfbench.tasks.common import (
    MAX_GENERATION_TOKENS,
    SYSTEM_MESSAGE,
    protocol_kwargs,
    with_skill,
)

_SUITE = "marrvel_core"
_GRADE_PATTERN = r"(?im)\*{0,2}GRADE\*{0,2}\s*:\s*([CI])\b"
_MARRVEL_GENERATION_CONFIG = GenerateConfig(
    temperature=0,
    max_tokens=MAX_GENERATION_TOKENS,
    response_schema=ResponseSchema(
        name="marrvel_answers",
        description="A JSON object containing the answer strings.",
        json_schema=JSONSchema(
            type="object",
            properties={
                "answers": JSONSchema(type="array", items=JSONSchema(type="string"))
            },
            required=["answers"],
            additionalProperties=False,
        ),
        strict=True,
    ),
)


def build_marrvel_task(
    condition: Condition, protocol: str = "v1", split: str = "all"
) -> Task:
    """Build a MARRVEL task for one tool-access condition."""
    grader_model = os.environ.get("GFBENCH_GRADER_MODEL")
    if not grader_model:
        raise RuntimeError("GFBENCH_GRADER_MODEL is required for MARRVEL scoring")

    bundle = build_condition(condition)
    system, metadata = with_skill(SYSTEM_MESSAGE, _task_metadata(bundle))
    return Task(
        dataset=load_marrvel_samples(split),
        scorer=model_graded_fact(
            model_role="grader",
            grade_pattern=_GRADE_PATTERN,
        ),
        model_roles={"grader": grader_model},
        metadata=metadata,
        **protocol_kwargs(protocol, bundle, system, _MARRVEL_GENERATION_CONFIG),
    )


@task
def marrvel_closed_book(protocol: str = "v1", split: str = "all") -> Task:
    """Evaluate MARRVEL questions without external tools."""
    return build_marrvel_task(Condition.CLOSED_BOOK, protocol, split)


@task
def marrvel_genefoundry(protocol: str = "v1", split: str = "all") -> Task:
    """Evaluate MARRVEL questions with the GeneFoundry MCP enabled."""
    return build_marrvel_task(Condition.GENEFOUNDRY, protocol, split)


@task
def marrvel_web_search(protocol: str = "v3", split: str = "all") -> Task:
    """Evaluate marrvel questions with provider web search and no MCP (competitor arm)."""
    return build_marrvel_task(Condition.WEB_SEARCH, protocol, split)


@task
def marrvel_web_search_blocked(protocol: str = "v3", split: str = "all") -> Task:
    """As marrvel_web_search, with hosts of benchmark answer files excluded."""
    return build_marrvel_task(Condition.WEB_SEARCH_BLOCKED, protocol, split)


@task
def marrvel_competitor(protocol: str = "v3", split: str = "all") -> Task:
    """Evaluate marrvel questions with a competing MCP server (GFBENCH_COMPETITOR_*)."""
    return build_marrvel_task(Condition.COMPETITOR, protocol, split)


@task
def marrvel_genefoundry_search_only(protocol: str = "v3", split: str = "all") -> Task:
    """As marrvel_genefoundry, listing only search_tools and call_tool (no pinned tools)."""
    return build_marrvel_task(Condition.GENEFOUNDRY_SEARCH_ONLY, protocol, split)


def _task_metadata(bundle: ConditionBundle) -> dict[str, str]:
    metadata = {"condition": bundle.metadata["condition"], "suite": _SUITE}
    if "mcp_url" in bundle.metadata:
        metadata["mcp_url"] = bundle.metadata["mcp_url"]
    return metadata
