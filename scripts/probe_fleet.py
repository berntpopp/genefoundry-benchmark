"""Probe the live GeneFoundry gateway over one MCP session (1 HTTP request per call).

Usage (needs .env exported):
  uv run python scripts/probe_fleet.py tools OUT.json            # listed tools + descriptions
  uv run python scripts/probe_fleet.py calls IN.jsonl OUT.jsonl  # replay {"name","arguments"} lines

Research use; paced under the gateway's 120 requests/min limit. Dev-split inputs only.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client

from gfbench.conditions import DEFAULT_MCP_URL, _mint_service_account_token

_PACE = float(os.environ.get("GFBENCH_PROBE_PACE", "0.7"))  # seconds between calls


async def main() -> None:
    mode, *paths = sys.argv[1:]
    token = _mint_service_account_token(
        os.environ["GENEFOUNDRY_M2M_CLIENT_ID"],
        os.environ["GENEFOUNDRY_M2M_CLIENT_SECRET"],
    )
    client = create_mcp_http_client(headers={"Authorization": f"Bearer {token}"})
    url = os.environ.get("GENEFOUNDRY_MCP_URL", DEFAULT_MCP_URL)
    async with (
        streamable_http_client(url, http_client=client) as (read, write, *_),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        if mode == "tools":
            tools = (await session.list_tools()).tools
            Path(paths[0]).write_text(
                json.dumps([t.model_dump(mode="json") for t in tools], indent=1)
            )
            return
        with Path(paths[1]).open("w") as out:  # noqa: ASYNC230 - one-off probe, blocking writes are fine
            for line in Path(paths[0]).read_text().splitlines():
                call = json.loads(line)
                try:
                    result = await session.call_tool(call["name"], call["arguments"])
                    text = "".join(getattr(c, "text", "") for c in result.content)
                    record = {
                        **call,
                        "is_error": bool(result.is_error),
                        "text": text,
                    }
                except Exception as error:  # noqa: BLE001 - recorded, the probe goes on
                    record = {**call, "is_error": True, "text": f"EXC {error}"}
                out.write(json.dumps(record) + "\n")
                out.flush()
                await asyncio.sleep(_PACE)


if __name__ == "__main__":
    asyncio.run(main())
