"""Ranking tool alone, no model (bench issue #66): totals only.

Per patient case: hpo_score_genes_for_phenotypes(hpo_ids=case terms, candidate_genes=the case's
candidates as HGNC symbols, limit=100), one call, rank 1 is the answer. Candidates are mapped
offline (data/biomni/rare_ensembl_to_hgnc_symbol.json); unmapped ids are passed as given and
the tool reports them unranked. Prints counts; with --per-item-out the per-case outcome
(0/1, close_call) goes to a file for pairing and is not printed.

Usage: python experiments/2026-11-20-final/rank_tool_alone.py --split dev|heldout [--per-item-out F]
"""

import argparse
import asyncio
import json
import os
import re
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client

from gfbench.conditions import DEFAULT_MCP_URL, _mint_service_account_token
from gfbench.datasets import load_rare_samples

MAP = json.loads(
    (
        Path(__file__).parents[2] / "data/biomni/rare_ensembl_to_hgnc_symbol.json"
    ).read_text()
)["map"]


def case_args(text: str) -> tuple[list[str], list[str]]:
    head, cands = text.split("Candidate genes:")
    hpo = re.findall(r"HP:\d{7}", head)
    ens = re.findall(r"ENSG\d{11}", cands)
    return hpo, ens


def top1(result: dict, sym_to_ens: dict[str, str]) -> tuple[str | None, bool]:
    rows = result.get("genes") or []
    if not rows:
        return None, False
    first = rows[0]
    key = first.get("input_id") or first.get("gene")
    return sym_to_ens.get(key, key), bool(result.get("close_call"))


async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--split", required=True, choices=["dev", "heldout"])
    p.add_argument("--per-item-out")
    a = p.parse_args()
    token = _mint_service_account_token(
        os.environ["GENEFOUNDRY_M2M_CLIENT_ID"],
        os.environ["GENEFOUNDRY_M2M_CLIENT_SECRET"],
    )
    client = create_mcp_http_client(
        headers={"Authorization": f"Bearer {token}", "X-GF-Skills": "off"}
    )
    url = os.environ.get("GENEFOUNDRY_MCP_URL", DEFAULT_MCP_URL)
    n = right = close = right_close = errors = 0
    rows = []
    meta: dict = {}
    async with (
        streamable_http_client(url, http_client=client) as (read, write, *_),
        ClientSession(read, write) as s,
    ):
        init = await s.initialize()
        meta["router"] = getattr(init.server_info, "version", None)
        for case in load_rare_samples(a.split):
            hpo, ens = case_args(case.input)
            syms = [MAP.get(e, e) for e in ens]
            sym_to_ens = {MAP.get(e, e): e for e in ens}
            res = await s.call_tool(
                "hpo_score_genes_for_phenotypes",
                {
                    "hpo_ids": hpo,
                    "candidate_genes": syms,
                    "limit": 100,
                    "response_mode": "standard",
                },
            )
            text = "".join(getattr(c, "text", "") for c in res.content)
            gold = case.target[0] if isinstance(case.target, list) else case.target
            try:
                body = json.loads(text)
                body = body.get("data", body)
                pick, cc = top1(body, sym_to_ens)
                meta.setdefault("hpo_version", body.get("hpo_version"))
            except (json.JSONDecodeError, AttributeError):
                pick, cc, errors = None, False, errors + 1
            ok = pick == gold
            n += 1
            right += ok
            close += cc
            right_close += ok and cc
            rows.append({"item": str(case.id), "tool_alone": int(ok), "close_call": cc})
            await asyncio.sleep(0.7)
    if a.per_item_out:
        Path(a.per_item_out).write_text(json.dumps(rows))
    print(
        json.dumps(
            {
                "split": a.split,
                "n": n,
                "top1_n": right,
                "close_call_n": close,
                "top1_in_close_call_n": right_close,
                "errors_n": errors,
                **meta,
            }
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
