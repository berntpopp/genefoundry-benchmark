"""Tests for matched MARRVEL and GeneHop Inspect task definitions."""

import re
from collections.abc import Callable
from typing import Any, cast

import pytest
from inspect_ai import Task

from gfbench.conditions import Condition
from gfbench.tasks import genehop, marrvel
from gfbench.tasks.common import MAX_GENERATION_TOKENS, SYSTEM_MESSAGE


@pytest.fixture
def configured_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Provide the public settings required to construct enabled tasks."""
    monkeypatch.setenv("GENEFOUNDRY_BENCH_TOKEN", "test-token")
    monkeypatch.setenv("GFBENCH_GRADER_MODEL", "mockllm/grader")


def _solver_params(task: Task, index: int) -> dict[str, Any]:
    solvers = list(cast(Any, task.solver))
    return cast(dict[str, Any], solvers[index].__registry_params__)


@pytest.mark.usefixtures("configured_environment")
@pytest.mark.parametrize(
    ("builder", "suite"),
    [
        (marrvel.build_marrvel_task, "marrvel_core"),
        (genehop.build_genehop_task, "genehop_core"),
    ],
)
def test_condition_pairs_have_identical_experimental_inputs(
    builder: Callable[[Condition], Task], suite: str
) -> None:
    closed_book = builder(Condition.CLOSED_BOOK)
    genefoundry = builder(Condition.GENEFOUNDRY)

    assert [sample.id for sample in closed_book.dataset] == [
        sample.id for sample in genefoundry.dataset
    ]
    assert [sample.target for sample in closed_book.dataset] == [
        sample.target for sample in genefoundry.dataset
    ]
    assert closed_book.config == genefoundry.config
    assert closed_book.config.temperature == 0
    assert closed_book.config.max_tokens == MAX_GENERATION_TOKENS == 4096
    expected_system_message = (
        genehop.GENEHOP_SYSTEM_MESSAGE if suite == "genehop_core" else SYSTEM_MESSAGE
    )
    assert (
        _solver_params(closed_book, 0)
        == _solver_params(genefoundry, 0)
        == {"template": expected_system_message}
    )
    assert (
        closed_book.turn_limit,
        closed_book.message_limit,
        closed_book.time_limit,
    ) == (10, 20, 120)
    assert (
        genefoundry.turn_limit,
        genefoundry.message_limit,
        genefoundry.time_limit,
    ) == (10, 20, 120)
    assert _solver_params(closed_book, 1)["tools"] == [[]]
    assert len(_solver_params(genefoundry, 1)["tools"][0]) == 1
    assert closed_book.metadata == {"condition": "closed_book", "suite": suite}
    assert genefoundry.metadata == {
        "condition": "genefoundry",
        "suite": suite,
        "mcp_url": "https://genefoundry.org/mcp",
    }


def test_marrvel_requires_a_grader_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GFBENCH_GRADER_MODEL", raising=False)

    with pytest.raises(RuntimeError, match="GFBENCH_GRADER_MODEL"):
        marrvel.build_marrvel_task(Condition.CLOSED_BOOK)


def test_genehop_requires_a_grader_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GFBENCH_GRADER_MODEL", raising=False)

    with pytest.raises(RuntimeError, match="GFBENCH_GRADER_MODEL"):
        genehop.build_genehop_task(Condition.CLOSED_BOOK)


def test_marrvel_uses_configured_grader_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    grader_model = "mockllm/custom-grader"
    monkeypatch.setenv("GFBENCH_GRADER_MODEL", grader_model)

    task = marrvel.build_marrvel_task(Condition.CLOSED_BOOK)

    assert task.model_roles is not None
    assert str(task.model_roles["grader"]) == grader_model
    assert isinstance(task.scorer, list)
    scorer = cast(Any, task.scorer[0])
    assert scorer.__registry_info__.name == "inspect_ai/model_graded_fact"
    assert scorer.__registry_params__["model_role"] == "grader"
    assert scorer.__registry_params__["grade_pattern"] == (
        r"(?im)\*{0,2}GRADE\*{0,2}\s*:\s*([CI])\b"
    )


def test_marrvel_grade_pattern_accepts_markdown_wrapped_grade() -> None:
    match = re.search(marrvel._GRADE_PATTERN, "**GRADE**: C")

    assert match is not None
    assert match.group(1) == "C"


@pytest.mark.usefixtures("configured_environment")
def test_marrvel_requests_a_strict_json_array_response() -> None:
    task = marrvel.build_marrvel_task(Condition.CLOSED_BOOK)

    assert task.config.response_schema is not None
    assert task.config.response_schema.name == "marrvel_answers"
    assert task.config.response_schema.strict is True
    assert task.config.response_schema.json_schema.model_dump(exclude_none=True) == {
        "type": "object",
        "properties": {"answers": {"type": "array", "items": {"type": "string"}}},
        "required": ["answers"],
        "additionalProperties": False,
    }


@pytest.mark.usefixtures("configured_environment")
def test_genehop_uses_both_deterministic_scorers() -> None:
    task = genehop.build_genehop_task(Condition.CLOSED_BOOK)

    assert isinstance(task.scorer, list)
    assert [cast(Any, scorer).__registry_info__.name for scorer in task.scorer] == [
        "gfbench/genehop_exact_set",
        "gfbench/genehop_text_f1",
        "inspect_ai/model_graded_fact",
    ]
    rubric_scorer = cast(Any, task.scorer[2])
    assert rubric_scorer.__registry_params__["model_role"] == "grader"
    assert rubric_scorer.__registry_params__["partial_credit"] is True


@pytest.mark.usefixtures("configured_environment")
def test_genehop_requests_a_strict_json_array_response() -> None:
    task = genehop.build_genehop_task(Condition.CLOSED_BOOK)

    assert task.config.response_schema is not None
    assert task.config.response_schema.name == "genehop_answers"
    assert task.config.response_schema.strict is True
    assert task.config.response_schema.json_schema.model_dump(exclude_none=True) == {
        "type": "object",
        "properties": {"answers": {"type": "array", "items": {"type": "string"}}},
        "required": ["answers"],
        "additionalProperties": False,
    }


@pytest.mark.usefixtures("configured_environment")
def test_genehop_requires_final_answers_without_working() -> None:
    task = genehop.build_genehop_task(Condition.CLOSED_BOOK)
    prompt = _solver_params(task, 0)["template"]

    assert "Reason privately" in prompt
    assert "final answer strings" in prompt
    assert "Do not include" in prompt


def test_task_module_exposes_exactly_the_decorated_tasks() -> None:
    task_functions = {
        name
        for module in (marrvel, genehop)
        for name, value in vars(module).items()
        if (
            callable(value)
            and getattr(getattr(value, "__registry_info__", None), "type", None)
            == "task"
        )
    }

    assert task_functions == {
        "marrvel_closed_book",
        "marrvel_genefoundry",
        "genehop_closed_book",
        "genehop_genefoundry",
        "marrvel_web_search",
        "genehop_web_search",
        "marrvel_web_search_blocked",
        "genehop_web_search_blocked",
        "marrvel_competitor",
        "genehop_competitor",
        "marrvel_genefoundry_search_only",
        "genehop_genefoundry_search_only",
    }


def test_protocol_v2_submits_through_a_tool_without_answer_schema(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GFBENCH_GRADER_MODEL", "mockllm/model")
    from gfbench.conditions import Condition
    from gfbench.tasks.marrvel import build_marrvel_task

    v1 = build_marrvel_task(Condition.CLOSED_BOOK)
    v2 = build_marrvel_task(Condition.CLOSED_BOOK, protocol="v2")
    assert v1.config.response_schema is not None and v1.time_limit == 120
    assert v2.config.response_schema is None
    assert (v2.working_limit, v2.time_limit, v2.message_limit) == (300, None, 40)
    with pytest.raises(ValueError):
        build_marrvel_task(Condition.CLOSED_BOOK, protocol="v9")


@pytest.mark.usefixtures("configured_environment")
@pytest.mark.parametrize(
    ("module_name", "suite", "scorer_name", "dev_items"),
    [
        ("geneturing", "geneturing_core", "geneturing_match", 175),
        ("rare", "rare_core", "rare_gene_match", 25),
    ],
)
def test_deterministic_suites_expose_matched_arms_without_a_grader(
    monkeypatch: pytest.MonkeyPatch,
    module_name: str,
    suite: str,
    scorer_name: str,
    dev_items: int,
) -> None:
    import importlib

    from inspect_ai import Task as InspectTask

    monkeypatch.delenv("GFBENCH_GRADER_MODEL")
    module = importlib.import_module(f"gfbench.tasks.{module_name}")
    closed: InspectTask = getattr(module, f"{module_name}_closed_book")(
        protocol="v2", split="dev"
    )
    enabled: InspectTask = getattr(module, f"{module_name}_genefoundry")(
        protocol="v2", split="dev"
    )

    assert len(closed.dataset) == len(enabled.dataset) == dev_items
    assert [s.id for s in closed.dataset] == [s.id for s in enabled.dataset]
    assert closed.metadata == {"condition": "closed_book", "suite": suite}
    assert enabled.metadata is not None and enabled.metadata["suite"] == suite
    assert closed.config == enabled.config and closed.working_limit == 300
    assert closed.scorer is not None
    assert [cast(Any, s).__registry_info__.name for s in closed.scorer] == [
        f"gfbench/{scorer_name}"
    ]


def test_protocol_v3_closed_book_has_no_tools_and_tool_arm_matches_v2(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GFBENCH_GRADER_MODEL", "mockllm/model")
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_ID", "id")
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_SECRET", "secret")
    from gfbench.tasks.marrvel import build_marrvel_task

    closed = build_marrvel_task(Condition.CLOSED_BOOK, protocol="v3")
    live_v3 = build_marrvel_task(Condition.GENEFOUNDRY, protocol="v3")
    live_v2 = build_marrvel_task(Condition.GENEFOUNDRY, protocol="v2")
    assert (closed.working_limit, closed.message_limit) == (300, 40)
    assert closed.config.response_schema is None
    assert (live_v3.working_limit, live_v3.message_limit) == (
        live_v2.working_limit,
        live_v2.message_limit,
    )


def test_v3_closed_book_prompt_says_no_tools_and_rejects_unknown_prompts() -> None:
    from gfbench.conditions import ConditionBundle
    from gfbench.tasks import common

    bundle = ConditionBundle(name=Condition.CLOSED_BOOK)
    assert common._TOOLS_SENTENCE in common.SYSTEM_MESSAGE
    common.protocol_kwargs(
        "v3", bundle, common.SYSTEM_MESSAGE, common.GENERATION_CONFIG
    )
    with pytest.raises(ValueError, match="tools sentence"):
        common.protocol_kwargs("v3", bundle, "Answer.", common.GENERATION_CONFIG)


def test_web_search_arm_has_no_tools_enables_the_web_plugin_and_needs_v3() -> None:
    from gfbench.conditions import ConditionBundle
    from gfbench.tasks import common

    bundle = ConditionBundle(name=Condition.WEB_SEARCH)
    kwargs = common.protocol_kwargs(
        "v3", bundle, common.SYSTEM_MESSAGE, common.GENERATION_CONFIG
    )
    assert kwargs["config"].extra_body == {"plugins": [{"id": "web"}]}
    assert kwargs["config"].temperature == 0
    closed = common.protocol_kwargs(
        "v3",
        ConditionBundle(name=Condition.CLOSED_BOOK),
        common.SYSTEM_MESSAGE,
        common.GENERATION_CONFIG,
    )
    assert closed["config"].extra_body is None
    with pytest.raises(ValueError, match="only in protocol v3"):
        common.protocol_kwargs(
            "v2", bundle, common.SYSTEM_MESSAGE, common.GENERATION_CONFIG
        )


def test_blocked_web_arm_uses_exa_and_excludes_benchmark_hosts() -> None:
    from gfbench.conditions import ConditionBundle
    from gfbench.tasks import common

    kwargs = common.protocol_kwargs(
        "v3",
        ConditionBundle(name=Condition.WEB_SEARCH_BLOCKED),
        common.SYSTEM_MESSAGE,
        common.GENERATION_CONFIG,
    )
    (plugin,) = kwargs["config"].extra_body["plugins"]
    assert plugin["engine"] == "exa"
    assert {"huggingface.co", "github.com"} <= set(plugin["exclude_domains"])


def test_output_budget_can_be_raised_for_a_whole_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib

    from gfbench.tasks import common

    monkeypatch.setenv("GFBENCH_MAX_TOKENS", "16384")
    try:
        assert importlib.reload(common).GENERATION_CONFIG.max_tokens == 16384
    finally:
        monkeypatch.delenv("GFBENCH_MAX_TOKENS")
        importlib.reload(common)


def test_withheld_arm_blanks_echoed_clinvar_classes() -> None:
    from gfbench.conditions import _redact

    plain = '{"id": "rs1", "clin_sig": ["likely_pathogenic"], "clin_sig_allele": "T:x"}'
    assert _redact(plain) == '{"id": "rs1", "clin_sig": null, "clin_sig_allele": null}'
    nested = r'{"result": "{\"clinical_significance\": \"Pathogenic\", \"af\": 0.1}"}'
    assert (
        _redact(nested)
        == r'{"result": "{\"clinical_significance\": null, \"af\": 0.1}"}'
    )


def test_push_footer_goes_on_the_first_result_only() -> None:
    from inspect_ai.util import Store

    from gfbench.conditions import _append_once

    state = Store()
    assert _append_once("r1", "SKILL", state) == "r1\n\nSKILL"
    assert _append_once("r2", "SKILL", state) == "r2"
    parts = _append_once(["part"], "SKILL", Store())
    assert parts[0] == "part" and parts[1].text == "SKILL"


def test_local_skill_tools_list_one_tool_per_skill_or_one_host_tool(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    from inspect_ai.tool import ToolDef

    from gfbench.conditions import _local_skill_tools

    (tmp_path / "a-b.md").write_text(
        "---\nname: a-b\ndescription: Use when X\n---\nbody"
    )
    monkeypatch.setenv("GFBENCH_LOCAL_SKILLS_DIR", str(tmp_path))
    monkeypatch.setenv("GFBENCH_LOCAL_SKILLS_STYLE", "listed")
    (listed,) = (ToolDef(t) for t in _local_skill_tools())
    assert (listed.name, listed.description) == ("skill_a_b", "Use when X")
    monkeypatch.setenv("GFBENCH_LOCAL_SKILLS_STYLE", "host")
    (host,) = (ToolDef(t) for t in _local_skill_tools())
    assert host.name == "skill" and "<name>a-b</name>" in host.description
    (tmp_path / "desc.txt").write_text("Load a skill")
    monkeypatch.setenv("GFBENCH_LOCAL_SKILLS_DESC", str(tmp_path / "desc.txt"))
    (described,) = (ToolDef(t) for t in _local_skill_tools())  # still host style
    assert described.description == "Load a skill"
    assert list(described.parameters.properties) == ["command"]
    monkeypatch.setenv("GFBENCH_LOCAL_SKILLS_STYLE", "router")
    (router,) = (ToolDef(t) for t in _local_skill_tools())
    assert (router.name, router.description) == ("skill", "Load a skill")
    assert router.parameters.properties["name"].enum == ["a-b"]


def test_description_suffix_goes_on_the_named_tool_only(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    from inspect_ai.tool import ToolDef

    from gfbench.conditions import _described, _returning

    (tmp_path / "s.txt").write_text(" Load the skill first.")
    monkeypatch.setenv("GFBENCH_DESC_SUFFIX_TOOL", "a")
    monkeypatch.setenv("GFBENCH_DESC_SUFFIX_FILE", str(tmp_path / "s.txt"))
    a, b = (ToolDef(_described(_returning(n, "Does x.", "r"))) for n in ("a", "b"))
    assert (a.description, b.description) == (
        "Does x. Load the skill first.",
        "Does x.",
    )


def test_cli_agent_runs_isolated_with_only_the_genefoundry_server() -> None:
    from gfbench.tasks.cli_agent import claude_command

    command = claude_command("system", "question", "/tmp/mcp.json")
    joined = " ".join(command)
    assert (
        "--strict-mcp-config" in command and "--allowedTools mcp__genefoundry" in joined
    )
    assert command[command.index("--tools") + 1] == ""  # no built-in tools
    assert (
        command[command.index("--setting-sources") + 1] == ""
    )  # no hooks, plugins, memory
    assert command[command.index("--system-prompt") + 1].startswith("system")
