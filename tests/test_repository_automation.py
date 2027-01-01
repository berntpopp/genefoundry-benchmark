from __future__ import annotations

import re
from pathlib import Path
from typing import Any, cast

import pytest
import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
CI_PATH = ROOT / ".github/workflows/ci.yml"
SECURITY_PATH = ROOT / ".github/workflows/security.yml"
DEPENDABOT_PATH = ROOT / ".github/dependabot.yml"

CHECKOUT = "actions/checkout@"
SETUP_PYTHON = "actions/setup-python@"
SETUP_UV = "astral-sh/setup-uv@"
CODEQL = "github/codeql-action/{phase}@"
DEPENDENCY_REVIEW = "actions/dependency-review-action@"
FULL_SHA_ACTION = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
GHAS_CONDITION = (
    "!github.event.repository.private || vars.GFBENCH_GHAS_ENABLED == 'true'"
)
NATIVE_CHECKS = {
    "uv run pytest -q",
    "uv run ruff check .",
    "uv run ruff format --check .",
    "uv run mypy src tests",
    "uv run inspect list tasks src/gfbench/tasks",
}


def _load(path: Path) -> dict[str, Any]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def _steps(workflow: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        step
        for job in workflow["jobs"].values()
        for step in job.get("steps", [])
        if isinstance(step, dict)
    ]


def _uses(workflow: dict[str, Any]) -> list[str]:
    return [str(step["uses"]) for step in _steps(workflow) if "uses" in step]


def _runs(workflow: dict[str, Any]) -> list[str]:
    return [str(step["run"]).strip() for step in _steps(workflow) if "run" in step]


def _triggers(workflow: dict[str, Any]) -> dict[str, Any]:
    # PyYAML follows YAML 1.1 and parses the plain key `on` as boolean true.
    yaml_mapping = cast(dict[Any, Any], workflow)
    triggers = yaml_mapping.get("on", yaml_mapping.get(True))
    assert isinstance(triggers, dict)
    return triggers


@pytest.mark.parametrize("path", [CI_PATH, SECURITY_PATH, DEPENDABOT_PATH])
def test_required_repository_automation_file_exists(path: Path) -> None:
    assert path.is_file(), (
        f"missing repository automation file: {path.relative_to(ROOT)}"
    )


def test_ci_is_exact_offline_native_gate() -> None:
    workflow = _load(CI_PATH)
    assert workflow["permissions"] == {"contents": "read"}
    assert set(workflow["jobs"]) == {"offline-checks"}

    job = workflow["jobs"]["offline-checks"]
    assert job["name"] == "Offline checks"
    assert job["timeout-minutes"] == 15
    assert "env" not in workflow
    assert "env" not in job

    steps = _steps(workflow)
    checkout = next(
        step for step in steps if str(step.get("uses", "")).startswith(CHECKOUT)
    )
    assert checkout["with"] == {"persist-credentials": False}

    setup_python = next(
        step for step in steps if str(step.get("uses", "")).startswith(SETUP_PYTHON)
    )
    assert setup_python["with"] == {"python-version": "3.12"}

    setup_uv = next(
        step for step in steps if str(step.get("uses", "")).startswith(SETUP_UV)
    )
    assert setup_uv["with"] == {"version": "0.8.7", "enable-cache": False}

    runs = _runs(workflow)
    assert "uv sync --group dev --frozen" in runs
    assert NATIVE_CHECKS <= set(runs)
    assert all("inspect eval" not in run and "inspect view" not in run for run in runs)

    triggers = _triggers(workflow)
    assert set(triggers) == {"pull_request", "push"}
    assert triggers["push"] == {"branches": ["main"]}


def test_workflows_use_only_full_sha_pinned_actions_and_safe_checkouts() -> None:
    for workflow in (_load(CI_PATH), _load(SECURITY_PATH)):
        uses = _uses(workflow)
        assert uses
        assert all(FULL_SHA_ACTION.fullmatch(action) for action in uses)
        for step in _steps(workflow):
            if str(step.get("uses", "")).startswith("actions/checkout@"):
                assert step.get("with", {}).get("persist-credentials") is False


def test_security_has_paired_capability_gated_scanners() -> None:
    workflow = _load(SECURITY_PATH)
    assert workflow["permissions"] == {"contents": "read"}
    assert set(workflow["jobs"]) == {"codeql", "dependency-review"}
    triggers = _triggers(workflow)
    assert set(triggers) == {"pull_request", "push", "schedule"}
    assert triggers["push"] == {"branches": ["main"]}
    assert triggers["schedule"] == [{"cron": "17 3 * * 1"}]

    codeql = workflow["jobs"]["codeql"]
    assert codeql["if"] == GHAS_CONDITION
    assert codeql["permissions"] == {
        "actions": "read",
        "contents": "read",
        "security-events": "write",
    }
    codeql_uses = [str(step["uses"]) for step in codeql["steps"] if "uses" in step]
    assert any(action.startswith(CODEQL.format(phase="init")) for action in codeql_uses)
    assert any(
        action.startswith(CODEQL.format(phase="analyze")) for action in codeql_uses
    )
    codeql_revisions = {
        action.rsplit("@", 1)[1]
        for action in codeql_uses
        if action.startswith("github/codeql-action/")
    }
    assert len(codeql_revisions) == 1

    review = workflow["jobs"]["dependency-review"]
    assert review["if"] == f"github.event_name == 'pull_request' && ({GHAS_CONDITION})"
    assert review["permissions"] == {"contents": "read"}
    assert any(
        str(step["uses"]).startswith(DEPENDENCY_REVIEW)
        for step in review["steps"]
        if "uses" in step
    )


def test_workflows_do_not_publish_or_load_benchmark_secrets() -> None:
    forbidden_actions = (
        "actions/upload-artifact",
        "actions/download-artifact",
        "actions/attest-",
        "docker/",
        "softprops/action-gh-release",
    )
    forbidden_text = (
        "GFBENCH_EVAL_MODEL",
        "GFBENCH_GRADER_MODEL",
        "GENEFOUNDRY_M2M_CLIENT_ID",
        "GENEFOUNDRY_M2M_CLIENT_SECRET",
        "GENEFOUNDRY_BENCH_TOKEN",
        "OPENROUTER_API_KEY",
        "secrets.",
        "logs/",
        "data/",
    )
    for path in (CI_PATH, SECURITY_PATH):
        workflow = _load(path)
        actions = _uses(workflow)
        assert not any(action.startswith(forbidden_actions) for action in actions)
        serialized = yaml.safe_dump(workflow)
        assert not any(text in serialized for text in forbidden_text)

    security = _load(SECURITY_PATH)
    write_permissions = [
        (name, value)
        for job in security["jobs"].values()
        for name, value in job.get("permissions", {}).items()
        if value == "write"
    ]
    assert write_permissions == [("security-events", "write")]


def test_dependabot_is_bounded_to_weekly_uv_and_actions_updates() -> None:
    config = _load(DEPENDABOT_PATH)
    assert config["version"] == 2
    updates = config["updates"]
    assert isinstance(updates, list)
    assert {update["package-ecosystem"] for update in updates} == {
        "uv",
        "github-actions",
    }
    for update in updates:
        assert update["directory"] == "/"
        assert update["schedule"]["interval"] == "weekly"
        assert update["schedule"]["day"] == "monday"
        assert update["schedule"]["timezone"] == "Europe/Berlin"
        assert 1 <= update["open-pull-requests-limit"] <= 5


def test_results_workflow_is_pinned_and_writes_only_from_main_or_a_tag() -> None:
    workflow = _load(ROOT / ".github/workflows/results.yml")
    assert workflow["permissions"] == {"contents": "read"}
    assert all(FULL_SHA_ACTION.fullmatch(action) for action in _uses(workflow))
    assert set(_triggers(workflow)) == {"push", "workflow_dispatch"}
    assert "secrets." not in yaml.safe_dump(workflow)
    assert not any(
        "inspect eval" in run or "--execute" in run for run in _runs(workflow)
    )
