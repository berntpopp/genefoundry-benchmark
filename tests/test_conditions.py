import asyncio
from typing import Any, cast

import pytest

from gfbench import conditions


@pytest.fixture(autouse=True)
def _empty_tools_cache() -> None:
    conditions._TOOLS_CACHE.clear()


def test_condition_bundle_defaults_to_empty_metadata_and_is_frozen() -> None:
    bundle = conditions.ConditionBundle(name=conditions.Condition.CLOSED_BOOK)

    assert bundle.metadata == {}
    attribute_name = "name"
    with pytest.raises(AttributeError):
        setattr(bundle, attribute_name, conditions.Condition.GENEFOUNDRY)


def test_closed_book_exposes_no_tools_and_only_public_metadata() -> None:
    bundle = conditions.build_condition(conditions.Condition.CLOSED_BOOK)

    assert bundle.name is conditions.Condition.CLOSED_BOOK
    assert bundle.tools == ()
    assert bundle.metadata == {"condition": "closed_book"}


def test_genefoundry_requires_token_before_mcp_initialization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GENEFOUNDRY_BENCH_TOKEN", raising=False)
    calls: list[dict[str, Any]] = []

    def unexpected_mcp_initialization(**kwargs: Any) -> object:
        calls.append(kwargs)
        return object()

    monkeypatch.setattr(conditions, "mcp_server_http", unexpected_mcp_initialization)

    with pytest.raises(RuntimeError, match="GENEFOUNDRY_BENCH_TOKEN"):
        conditions.build_condition(conditions.Condition.GENEFOUNDRY)

    assert calls == []


def test_genefoundry_rejects_empty_token_before_mcp_initialization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GENEFOUNDRY_BENCH_TOKEN", "")
    calls: list[dict[str, Any]] = []

    def unexpected_mcp_initialization(**kwargs: Any) -> object:
        calls.append(kwargs)
        return object()

    monkeypatch.setattr(conditions, "mcp_server_http", unexpected_mcp_initialization)

    with pytest.raises(RuntimeError, match="GENEFOUNDRY_BENCH_TOKEN"):
        conditions.build_condition(conditions.Condition.GENEFOUNDRY)

    assert calls == []


def test_genefoundry_requires_static_token_or_complete_service_account(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GENEFOUNDRY_BENCH_TOKEN", raising=False)
    monkeypatch.delenv("GENEFOUNDRY_M2M_CLIENT_ID", raising=False)
    monkeypatch.delenv("GENEFOUNDRY_M2M_CLIENT_SECRET", raising=False)

    with pytest.raises(RuntimeError, match="GENEFOUNDRY_M2M_CLIENT_ID"):
        conditions.build_condition(conditions.Condition.GENEFOUNDRY)


def test_genefoundry_mints_a_fresh_service_account_token_per_sample(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GENEFOUNDRY_BENCH_TOKEN", raising=False)
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_ID", "gfbench")
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_SECRET", "secret-never-public")
    request_calls: list[dict[str, Any]] = []
    mcp_calls: list[dict[str, Any]] = []

    class TokenResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, str]:
            return {"access_token": "minted-bearer"}

    def fake_post(**kwargs: Any) -> TokenResponse:
        request_calls.append(kwargs)
        return TokenResponse()

    class FakeMCPServer:
        async def tools(self) -> list[object]:
            return []

    def fake_mcp_server_http(**kwargs: Any) -> FakeMCPServer:
        mcp_calls.append(kwargs)
        return FakeMCPServer()

    monkeypatch.setattr(conditions.httpx, "post", fake_post)
    monkeypatch.setattr(conditions, "mcp_server_http", fake_mcp_server_http)

    bundle = conditions.build_condition(conditions.Condition.GENEFOUNDRY)

    clock = [0.0]
    monkeypatch.setattr(conditions.time, "monotonic", lambda: clock[0])
    asyncio.run(bundle.tools[0].tools())  # type: ignore[union-attr]
    asyncio.run(bundle.tools[0].tools())  # type: ignore[union-attr]  # cached: no second mint or listing
    assert len(request_calls) == 1
    clock[0] = conditions._TOOLS_TTL + 1
    asyncio.run(bundle.tools[0].tools())  # type: ignore[union-attr]

    assert request_calls == [
        {
            "url": conditions.DEFAULT_TOKEN_URL,
            "data": {
                "grant_type": "client_credentials",
                "client_id": "gfbench",
                "client_secret": "secret-never-public",
            },
            "timeout": 10,
            "follow_redirects": False,
        }
        for _ in range(2)
    ]
    assert [call["authorization"] for call in mcp_calls] == [
        "minted-bearer",
        "minted-bearer",
    ]


def test_service_account_takes_precedence_over_static_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GENEFOUNDRY_BENCH_TOKEN", "static-bearer")
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_ID", "gfbench")
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_SECRET", "secret-never-public")

    request_calls: list[dict[str, Any]] = []
    mcp_calls: list[dict[str, Any]] = []

    class TokenResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, str]:
            return {"access_token": "fresh-bearer"}

    class FakeMCPServer:
        async def tools(self) -> list[object]:
            return []

    def fake_post(**kwargs: Any) -> TokenResponse:
        request_calls.append(kwargs)
        return TokenResponse()

    def fake_mcp_server_http(**kwargs: Any) -> FakeMCPServer:
        mcp_calls.append(kwargs)
        return FakeMCPServer()

    monkeypatch.setattr(conditions.httpx, "post", fake_post)
    monkeypatch.setattr(conditions, "mcp_server_http", fake_mcp_server_http)
    bundle = conditions.build_condition(conditions.Condition.GENEFOUNDRY)

    assert request_calls == []
    asyncio.run(bundle.tools[0].tools())  # type: ignore[union-attr]
    assert len(request_calls) == 1
    assert mcp_calls[0]["authorization"] == "fresh-bearer"


def test_genefoundry_uses_default_public_url_and_expected_mcp_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GENEFOUNDRY_BENCH_TOKEN", "sentinel-token")
    monkeypatch.delenv("GENEFOUNDRY_MCP_URL", raising=False)
    calls: list[dict[str, Any]] = []
    tool_source = object()

    def fake_mcp_server_http(**kwargs: Any) -> object:
        calls.append(kwargs)
        return tool_source

    monkeypatch.setattr(conditions, "mcp_server_http", fake_mcp_server_http)

    bundle = conditions.build_condition(conditions.Condition.GENEFOUNDRY)

    assert conditions.DEFAULT_MCP_URL == "https://genefoundry.org/mcp"
    assert calls == [
        {
            "name": "genefoundry",
            "url": "https://genefoundry.org/mcp",
            "authorization": "sentinel-token",
            "timeout": 10,
            "sse_read_timeout": 120,
            "headers": None,
        }
    ]
    assert bundle.tools == (tool_source,)
    assert bundle.metadata == {
        "condition": "genefoundry",
        "mcp_url": "https://genefoundry.org/mcp",
    }


def test_genefoundry_constructs_mcp_tool_source_locally(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GENEFOUNDRY_BENCH_TOKEN", "sentinel-token")
    monkeypatch.delenv("GENEFOUNDRY_MCP_URL", raising=False)

    bundle = conditions.build_condition(conditions.Condition.GENEFOUNDRY)

    assert len(bundle.tools) == 1
    assert bundle.metadata == {
        "condition": "genefoundry",
        "mcp_url": "https://genefoundry.org/mcp",
    }


def test_genefoundry_uses_public_url_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GENEFOUNDRY_BENCH_TOKEN", "sentinel-token")
    monkeypatch.setenv("GENEFOUNDRY_MCP_URL", "https://example.test/custom-mcp")
    calls: list[dict[str, Any]] = []

    def fake_mcp_server_http(**kwargs: Any) -> object:
        calls.append(kwargs)
        return object()

    monkeypatch.setattr(conditions, "mcp_server_http", fake_mcp_server_http)

    bundle = conditions.build_condition(conditions.Condition.GENEFOUNDRY)

    assert calls[0]["url"] == "https://example.test/custom-mcp"
    assert bundle.metadata == {
        "condition": "genefoundry",
        "mcp_url": "https://example.test/custom-mcp",
    }


def test_genefoundry_bundle_does_not_expose_token_in_metadata_or_repr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sentinel_token = "sentinel-token-never-public"
    monkeypatch.setenv("GENEFOUNDRY_BENCH_TOKEN", sentinel_token)

    class TokenLeakingToolSource:
        def __repr__(self) -> str:
            return sentinel_token

    def fake_mcp_server_http(**kwargs: Any) -> object:
        return TokenLeakingToolSource()

    monkeypatch.setattr(conditions, "mcp_server_http", fake_mcp_server_http)

    bundle = conditions.build_condition(conditions.Condition.GENEFOUNDRY)

    assert sentinel_token not in bundle.metadata.values()
    assert sentinel_token not in repr(bundle)


def test_service_account_tool_source_holds_no_credential(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Inspect writes solver arguments (this object's fields) into the eval log.
    import dataclasses

    monkeypatch.delenv("GENEFOUNDRY_BENCH_TOKEN", raising=False)
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_ID", "client-never-logged")
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_SECRET", "secret-never-logged")
    (source,) = conditions.build_condition(conditions.Condition.GENEFOUNDRY).tools
    assert "never-logged" not in repr(dataclasses.asdict(cast(Any, source)))


def test_tool_discovery_backs_off_and_reports_the_server_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FlakyServer:
        calls = 0

        async def tools(self) -> list[str]:
            FlakyServer.calls += 1
            if FlakyServer.calls < 3:
                raise RuntimeError("Server returned an error response")
            return ["tool"]

    async def no_sleep(_: float) -> None:
        return None

    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_ID", "id")
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_SECRET", "secret")
    monkeypatch.setattr(conditions, "_mint_service_account_token", lambda *_: "t")
    monkeypatch.setattr(conditions, "_mcp_server", lambda *_: FlakyServer())
    monkeypatch.setattr(conditions, "_retrying", lambda tool: tool)
    monkeypatch.setattr(conditions.asyncio, "sleep", no_sleep)
    source = conditions._ServiceAccountToolSource("https://example.invalid/mcp")
    assert asyncio.run(source.tools()) == ["tool"]

    FlakyServer.calls = -100
    conditions._TOOLS_CACHE.clear()
    with pytest.raises(RuntimeError, match="initialisation failed 4 times"):
        asyncio.run(source.tools())


def test_tool_calls_retry_gateway_rejections_then_surface_a_tool_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from inspect_ai.tool import ToolDef, ToolError

    async def no_sleep(_: float) -> None:
        return None

    monkeypatch.setattr(conditions.asyncio, "sleep", no_sleep)
    monkeypatch.setattr(conditions, "report_sample_waiting_time", lambda _: None)
    calls = {"n": 0, "fail": 2}

    async def lookup(gene: str) -> str:
        """Look up a gene.

        Args:
            gene: Gene symbol.
        """
        calls["n"] += 1
        if calls["n"] <= calls["fail"]:
            raise ExceptionGroup("g", [RuntimeError(conditions._GATEWAY_REJECT)])
        return gene

    tool = conditions._retrying(ToolDef(lookup, name="lookup").as_tool())
    assert ToolDef(tool).name == "lookup"
    assert asyncio.run(cast(Any, tool)(gene="TP53")) == "TP53"
    assert calls["n"] == 3

    calls.update(n=0, fail=99)
    with pytest.raises(ToolError, match="after 4 attempts"):
        asyncio.run(cast(Any, tool)(gene="TP53"))

    async def broken(gene: str) -> str:
        """Fail.

        Args:
            gene: Gene symbol.
        """
        raise ValueError("other")

    with pytest.raises(ValueError, match="other"):
        asyncio.run(
            cast(Any, conditions._retrying(ToolDef(broken, name="b").as_tool()))(
                gene="x"
            )
        )


def test_competitor_arm_needs_a_name_and_command_and_labels_itself(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GFBENCH_COMPETITOR_NAME", raising=False)
    monkeypatch.delenv("GFBENCH_COMPETITOR_COMMAND", raising=False)
    with pytest.raises(RuntimeError, match="GFBENCH_COMPETITOR_NAME"):
        conditions.build_condition(conditions.Condition.COMPETITOR)

    calls: list[dict[str, Any]] = []

    def fake_stdio(**kwargs: Any) -> str:
        calls.append(kwargs)
        return "srv"

    monkeypatch.setattr(conditions, "mcp_server_stdio", fake_stdio)
    monkeypatch.setenv("GFBENCH_COMPETITOR_NAME", "tooluniverse")
    monkeypatch.setenv(
        "GFBENCH_COMPETITOR_COMMAND", "uvx --from tooluniverse srv --compact-mode"
    )
    bundle = conditions.build_condition(conditions.Condition.COMPETITOR)
    assert bundle.metadata["condition"] == "competitor_tooluniverse"
    assert calls == [
        {
            "name": "tooluniverse",
            "command": "uvx",
            "args": ["--from", "tooluniverse", "srv", "--compact-mode"],
        }
    ]
    monkeypatch.setenv("GFBENCH_COMPETITOR_PLUS_GF_TOOLS", "hpo_a, hpo_b")
    bundle = conditions.build_condition(conditions.Condition.COMPETITOR)
    assert bundle.metadata["condition"] == "competitor_tooluniverse_plus_gf2"
    assert bundle.tools[1].only == ("hpo_a", "hpo_b")  # type: ignore[union-attr]


def test_search_only_source_lists_just_the_two_meta_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from inspect_ai.tool import ToolDef

    def make(name: str) -> Any:
        async def run(query: str) -> str:
            """Run.

            Args:
                query: Text.
            """
            return query

        return ToolDef(run, name=name).as_tool()

    async def fake_all(self: Any) -> list[Any]:
        return [make(n) for n in ("search_tools", "call_tool", "hgnc_resolve_symbol")]

    monkeypatch.setattr(conditions._ServiceAccountToolSource, "_all_tools", fake_all)
    full = conditions._ServiceAccountToolSource("https://example.invalid/mcp")
    lean = conditions._ServiceAccountToolSource(
        "https://example.invalid/mcp", ("search_tools", "call_tool")
    )
    assert len(asyncio.run(full.tools())) == 3
    assert [ToolDef(t).name for t in asyncio.run(lean.tools())] == [
        "search_tools",
        "call_tool",
    ]


def test_pinned_mode_sets_header_and_arm_label(monkeypatch: pytest.MonkeyPatch) -> None:
    from gfbench import conditions

    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_ID", "id")
    monkeypatch.setenv("GENEFOUNDRY_M2M_CLIENT_SECRET", "secret")
    monkeypatch.setenv("GFBENCH_PINNED_MODE", "minimal")
    assert conditions._pinned_mode_headers() == {"X-GF-Pinned-Mode": "minimal"}
    bundle = conditions.build_condition(conditions.Condition.GENEFOUNDRY)
    assert bundle.metadata["condition"] == "genefoundry_pins_minimal"
    monkeypatch.setenv("GFBENCH_PINNED_MODE", "bogus")
    with pytest.raises(RuntimeError):
        conditions.build_condition(conditions.Condition.GENEFOUNDRY)
    monkeypatch.setenv("GFBENCH_PINNED_MODE", "minimal")
    monkeypatch.setenv("GFBENCH_SCHEMA_MODE", "slim")
    assert conditions._pinned_mode_headers() == {
        "X-GF-Pinned-Mode": "minimal",
        "X-GF-Schema-Mode": "slim",
    }
    bundle = conditions.build_condition(conditions.Condition.GENEFOUNDRY)
    assert bundle.metadata["condition"] == "genefoundry_pins_minimal_schema_slim"
    monkeypatch.delenv("GFBENCH_PINNED_MODE")
    monkeypatch.delenv("GFBENCH_SCHEMA_MODE")
    assert conditions._pinned_mode_headers() is None


def test_named_rate_limit_rejections_are_retried(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from inspect_ai.tool import ToolDef

    monkeypatch.setattr(conditions, "_CALL_RETRY_DELAYS", (0, 0))
    calls = []

    async def flaky(query: str) -> str:
        """Look something up.

        Args:
            query: what to look up
        """
        calls.append(query)
        if len(calls) == 1:
            raise RuntimeError("rate limit exceeded; retry after 4 s")
        return "ok"

    wrapped = ToolDef(conditions._retrying(ToolDef(flaky).as_tool())).tool
    assert asyncio.run(wrapped(query="x")) == "ok"
    assert len(calls) == 2
