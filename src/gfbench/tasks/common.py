"""Shared task configuration for matched benchmark conditions."""

import os
from pathlib import Path
from typing import Any

from inspect_ai.agent import AgentPrompt, AgentSubmit, react
from inspect_ai.model import GenerateConfig
from inspect_ai.solver import Solver, generate, system_message, use_tools

from gfbench.conditions import Condition, ConditionBundle

# 4096 cut off 15-100% of no-tools answers of reasoning models (2026-11-20), which
# understated that baseline; GFBENCH_MAX_TOKENS raises the budget for every arm of a run.
MAX_GENERATION_TOKENS = int(os.environ.get("GFBENCH_MAX_TOKENS", "4096"))
"""Per-call output budget, including provider reasoning tokens where applicable."""

SYSTEM_MESSAGE = (
    "Answer the research genetics question accurately. Use only the tools made "
    "available in this run. If evidence is unavailable, say so rather than inventing it."
)
_TOOLS_SENTENCE = "Use only the tools made available in this run."
# Told to use tools it does not have, Gemma 4 31B planned a tool call and returned an
# empty answer in 51 of 63 closed-book MARRVEL samples (2026-11-19), and gpt-oss 120B
# invented calls. The closed-book arm therefore says plainly that there are none.
_NO_TOOLS_SENTENCE = (
    "No tools or external data are available in this run: answer directly from your "
    "own knowledge."
)
_WEB_SENTENCE = (
    "Web search results are provided in this run: use them, and no other tools exist."
)
# Hosts that publish benchmark question-and-answer files. GPT-6 Luna cited the MARRVEL
# answer file on huggingface.co in the open web arm (2026-11-19). Not exhaustive: a
# mirror or a paper table can still leak, so this arm bounds the leak, it does not end it.
WEB_BLOCKED_DOMAINS = (
    "huggingface.co",
    "github.com",
    "githubusercontent.com",
    "github.io",
    "gitlab.com",
    "kaggle.com",
    "paperswithcode.com",
    "arxiv.org",
    "zenodo.org",
    "figshare.com",
    "osf.io",
)
_WEB_ARMS = (Condition.WEB_SEARCH, Condition.WEB_SEARCH_BLOCKED)


def provider_pin(order: str | None = None) -> dict[str, Any]:
    """OpenRouter provider pinning (W4 M4): GFBENCH_PROVIDER_ORDER="Anthropic" (comma list)
    becomes {"provider": {"order": [...], "allow_fallbacks": false}}; unset, nothing is sent,
    so cluster (Ollama) runs and earlier runs are unchanged."""
    raw = os.environ.get("GFBENCH_PROVIDER_ORDER", "") if order is None else order
    names = [n.strip() for n in raw.split(",") if n.strip()]
    return {"provider": {"order": names, "allow_fallbacks": False}} if names else {}


GENERATION_CONFIG = GenerateConfig(
    temperature=0, max_tokens=MAX_GENERATION_TOKENS, extra_body=provider_pin() or None
)


def matched_solver(
    bundle: ConditionBundle,
    system_prompt: str = SYSTEM_MESSAGE,
) -> list[Solver]:
    """Return the condition-independent solver chain for a task."""
    return [
        system_message(system_prompt),
        use_tools(bundle.tools),
        generate(tool_calls="loop"),
    ]


def protocol_kwargs(
    protocol: str,
    bundle: ConditionBundle,
    system_prompt: str,
    v1_config: GenerateConfig,
) -> dict[str, Any]:
    """Return the Task solver, config, and limits for a versioned protocol.

    v1 (2026-07): generate loop, provider-enforced JSON answer schema, 120 s wall clock.
    v2 (2026-11): the answer is submitted through a tool, so the same protocol runs on
    providers that reject the schema, a tool loop has a defined end, and upstream waits
    count against working time only. Never pool v1 and v2 results.
    """
    if bundle.name in _WEB_ARMS and protocol != "v3":
        raise ValueError("the web_search arm exists only in protocol v3")
    if protocol == "v1":
        return {
            "solver": matched_solver(bundle, system_prompt),
            "config": v1_config,
            "turn_limit": 10,
            "message_limit": 20,
            "time_limit": 120,
        }
    if protocol == "v2":
        return {
            "solver": react(
                prompt=AgentPrompt(
                    instructions=system_prompt,
                    handoff_prompt=None,
                    assistant_prompt=None,
                ),
                tools=list(bundle.tools),
                submit=AgentSubmit(answer_only=True),
            ),
            "config": GENERATION_CONFIG,
            "message_limit": 40,
            "working_limit": 300,
        }
    if protocol == "v3":
        # v2 gave the closed-book arm a submit tool; local models then invented data
        # tools and ran into the limit (17-20% of closed-book samples for Gemma 4),
        # which depressed the baseline. v3 keeps the tool arm of v2 and gives the
        # closed-book arm no tools at all: one plain generation, same prompt and limits.
        if not bundle.tools:
            if _TOOLS_SENTENCE not in system_prompt:
                raise ValueError("system prompt lacks the tools sentence to replace")
            web = bundle.name in _WEB_ARMS
            plugin: dict[str, Any] = {"id": "web"}
            if bundle.name is Condition.WEB_SEARCH_BLOCKED:
                # the domain filter needs the Exa engine; provider-native search ignores it
                plugin |= {
                    "engine": "exa",
                    "exclude_domains": list(WEB_BLOCKED_DOMAINS),
                }
            closed_prompt = system_prompt.replace(
                _TOOLS_SENTENCE, _WEB_SENTENCE if web else _NO_TOOLS_SENTENCE
            )
            # ponytail: OpenRouter's web plugin only; other providers need their own
            # search tool here before this arm can run on them
            config = GENERATION_CONFIG.merge(
                GenerateConfig(
                    extra_body={"plugins": [plugin], **provider_pin()} if web else None
                )
            )
            return {
                "solver": [system_message(closed_prompt), generate()],
                "config": config,
                "message_limit": 40,
                "working_limit": 300,
            }
        if os.environ.get("GFBENCH_CLI_AGENT"):
            from gfbench.tasks.cli_agent import cli_agent

            return {"solver": cli_agent(system_prompt), "config": GENERATION_CONFIG}
        return protocol_kwargs("v2", bundle, system_prompt, v1_config)
    raise ValueError(f"unknown protocol {protocol!r}; expected 'v1', 'v2' or 'v3'")


def with_skill(
    system_prompt: str, metadata: dict[str, str]
) -> tuple[str, dict[str, str]]:
    """A/B of a workflow skill: GFBENCH_SKILL_FILE's text in front of the unchanged task
    prompt, as its own arm (``genefoundry_skill``); other arms are returned untouched."""
    skill = os.environ.get("GFBENCH_SKILL_FILE")
    if not skill or not metadata["condition"].startswith("genefoundry"):
        return system_prompt, metadata
    return (
        Path(skill).read_text() + "\n\n" + system_prompt,
        # GFBENCH_SKILL_TAG tells two versions of a skill apart in one log directory
        {
            **metadata,
            "condition": metadata["condition"]
            + "_skill"
            + os.environ.get("GFBENCH_SKILL_TAG", ""),
        },
    )
