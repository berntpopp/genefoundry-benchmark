"""A command-line coding agent as the solver (GFBENCH_CLI_AGENT=claude), for models that
are reachable only through a subscription. A separate condition, never pooled with the
API arms: the agent has its own loop and context handling, and no shared limits."""

import asyncio
import json
import os
import tempfile
from pathlib import Path

from inspect_ai.model import ModelOutput
from inspect_ai.solver import Generate, Solver, TaskState, solver

from gfbench.conditions import (
    DEFAULT_MCP_URL,
    _mint_service_account_token,
    _pinned_mode_headers,
    _static_token,
)

CLI_TIMEOUT = 600  # s per sample; the service-account token outlives it
_ANSWER = "\n\nYour final message is the submitted answer: give only the answer there."


def _token() -> str:
    cid, secret = (
        os.environ.get("GENEFOUNDRY_M2M_CLIENT_ID"),
        os.environ.get("GENEFOUNDRY_M2M_CLIENT_SECRET"),
    )
    return (
        _mint_service_account_token(cid, secret) if cid and secret else _static_token()
    )


def claude_command(system_prompt: str, question: str, mcp_config: str) -> list[str]:
    """Claude Code in print mode with the GeneFoundry server as its only tools."""
    return [
        "claude", "-p", question,
        "--model", os.environ.get("GFBENCH_CLI_MODEL", "claude-opus-5-5"),
        "--system-prompt", system_prompt + _ANSWER,
        "--mcp-config", mcp_config, "--strict-mcp-config",
        "--tools", "", "--allowedTools", "mcp__genefoundry",
        # no user or project settings: no hooks, plugins, memory or CLAUDE.md
        "--setting-sources", "", "--disable-slash-commands",
        "--no-session-persistence", "--output-format", "json",
    ]  # fmt: skip


AGY_SERVER = (
    "genefoundry-bench"  # the only enabled entry in the agy server list during a run
)
_AGY_OWN = (
    "/.gemini/antigravity-cli/mcp/"  # the client reads its tool descriptors from here
)


def agy_command(system_prompt: str, question: str) -> list[str]:
    """Antigravity CLI in print mode; it has no system-prompt option, so the prompt leads."""
    allow = json.dumps({"permissions": {"allow": [f"mcp({AGY_SERVER}/*)"]}})
    return [
        "agy", "-p", system_prompt + _ANSWER + "\n\n" + question,
        "--model", os.environ.get("GFBENCH_CLI_MODEL", "gemini-4-neon-medium"),
        "--settings", allow, "--disable-slash-commands", "--output-format", "stream-json",
    ]  # fmt: skip


async def _run(
    command: list[str], cwd: str, env: dict[str, str]
) -> tuple[bytes, bytes, bool]:
    process = await asyncio.create_subprocess_exec(
        *command, cwd=cwd, env=env,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )  # fmt: skip
    try:
        out, err = await asyncio.wait_for(process.communicate(), CLI_TIMEOUT)
        return out, err, False
    except TimeoutError:
        process.kill()
        return b"", b"", True


async def _agy(system_prompt: str, question: str, work: str) -> dict[str, object]:
    # agy keeps servers in the account's stored list: refresh the token of our entry per case
    headers = {"Authorization": f"Bearer {_token()}", **(_pinned_mode_headers() or {})}
    url = os.environ.get("GENEFOUNDRY_MCP_URL", DEFAULT_MCP_URL)
    add = ["agy", "mcp", "add"]
    for key, value in headers.items():
        add += ["-H", f"{key}: {value}"]
    await _run([*add, AGY_SERVER, url], work, dict(os.environ))
    out, err, timed_out = await _run(
        agy_command(system_prompt, question), work, dict(os.environ)
    )
    result: dict[str, object] = {
        "result": "",
        "subtype": "timeout" if timed_out else "no_result",
    }
    tools: list[str] = []
    for line in out.decode(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        step = event.get("step_update") or {}
        if step.get("step_type") == "tool" and step.get("state") != "ACTIVE":
            info = step.get("tool_info") or {}
            params = info.get("parameters") or {}
            name = str(step.get("tool_name"))
            if name == "call_mcp_tool":
                name = f"mcp:{params.get('ToolName')}"
            elif _AGY_OWN not in str(params.get("Path", _AGY_OWN)):
                name += ":outside"  # a built-in tool that touched something else
            tools.append(name + ("!" if step.get("state") == "ERROR" else ""))
        if event.get("event") == "result":
            final = event["result"]
            result = {
                "result": final.get("response") or "",
                "subtype": str(final.get("status", "")).lower(),
                "num_turns": len(tools) + 1,
                "duration_ms": int(float(final.get("duration_seconds") or 0) * 1000),
                "usage": final.get("usage"),
            }
    result["tools"] = tools
    if not result["result"] and err:
        result["stderr"] = err.decode(errors="replace")[-500:]
    return result


async def _claude(system_prompt: str, question: str, work: str) -> dict[str, object]:
    config = Path(work) / "mcp.json"
    config.touch(mode=0o600)
    headers = {"Authorization": f"Bearer {_token()}", **(_pinned_mode_headers() or {})}
    url = os.environ.get("GENEFOUNDRY_MCP_URL", DEFAULT_MCP_URL)
    server = {"type": "http", "url": url, "headers": headers}
    config.write_text(json.dumps({"mcpServers": {"genefoundry": server}}))
    # an API key in the environment would bill the API instead of the subscription
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}
    out, err, timed_out = await _run(
        claude_command(system_prompt, question, str(config)), work, env
    )
    if timed_out:
        return {"result": "", "subtype": "timeout"}
    try:
        result: dict[str, object] = json.loads(out)
    except json.JSONDecodeError:
        return {"result": "", "subtype": "no_json", "stderr": err.decode()[-500:]}
    return result


@solver
def cli_agent(system_prompt: str) -> Solver:
    async def solve(state: TaskState, generate: Generate) -> TaskState:
        with tempfile.TemporaryDirectory() as work:
            if os.environ.get("GFBENCH_CLI_AGENT") == "agy":
                result = await _agy(system_prompt, state.user_prompt.text, work)
            else:
                result = await _claude(system_prompt, state.user_prompt.text, work)
        state.output = ModelOutput.from_content(
            str(state.model), str(result.get("result") or "")
        )
        state.metadata["cli"] = {
            k: result.get(k)
            for k in (
                "subtype",
                "is_error",
                "num_turns",
                "duration_ms",
                "total_cost_usd",
                "usage",
                "tools",
                "stderr",
            )
        }
        return state

    return solve
