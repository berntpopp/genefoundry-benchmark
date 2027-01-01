"""Pool for the time-split classification set: every expert-panel (3-star) ClinVar variant
of the genes below with the date the panel last evaluated it. Source: the GeneFoundry
gateway (clinvar_get_variants_by_gene, clinvar_get_variant). Prints counts only; the rows
go to pool.jsonl, which holds future sealed items and is not to be read by hand.

Usage (from the repo root, credentials in the environment):
    uv run --no-sync python data/skills/germline-classification/timesplit/build_pool.py
"""

import asyncio
import json
import os
from collections import Counter
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client

from gfbench.conditions import (
    DEFAULT_MCP_URL,
    _mint_service_account_token,
    _static_token,
)

HERE = Path(__file__).parent
# genes with a ClinGen variant curation expert panel (from memory; a gene without
# expert-panel records simply contributes nothing)
GENES = [
    "ATM",
    "BRCA1",
    "BRCA2",
    "PALB2",
    "TP53",
    "PTEN",
    "CDH1",
    "MLH1",
    "MSH2",
    "MSH6",
    "PMS2",
    "APC",
    "MUTYH",
    "RUNX1",
    "DICER1",
    "VHL",
    "RB1",
    "MYH7",
    "MYBPC3",
    "TNNT2",
    "TNNI3",
    "ACTC1",
    "TPM1",
    "MYL2",
    "MYL3",
    "LDLR",
    "FBN1",
    "KCNQ1",
    "KCNH2",
    "SCN5A",
    "RYR1",
    "GAA",
    "PAH",
    "IDUA",
    "GALT",
    "ACADVL",
    "HNF1A",
    "HNF4A",
    "GCK",
    "PTPN11",
    "RAF1",
    "SOS1",
    "BRAF",
    "KRAS",
    "HRAS",
    "MAP2K1",
    "MAP2K2",
    "RIT1",
    "SHOC2",
    "USH2A",
    "CDH23",
    "MYO7A",
    "GJB2",
    "SLC26A4",
    "MECP2",
    "CDKL5",
    "FOXG1",
    "TCF4",
    "UBE3A",
    "SLC9A6",
    "SCN1A",
    "SCN2A",
    "ITGA2B",
    "ITGB3",
    "F8",
    "F9",
    "VWF",
    "ETHE1",
    "PDHA1",
    "POLG",
    "SLC19A3",
    "COL4A3",
    "COL4A4",
    "COL4A5",
    "CFTR",
    "OTC",
    "ABCA4",
    "RPE65",
    "ELN",
    "ENG",
    "ACVRL1",
    "GLA",
    "NF1",
    "SMAD4",
    "BMPR1A",
]


def _token() -> str:
    cid, sec = (
        os.environ.get("GENEFOUNDRY_M2M_CLIENT_ID"),
        os.environ.get("GENEFOUNDRY_M2M_CLIENT_SECRET"),
    )
    return _mint_service_account_token(cid, sec) if cid and sec else _static_token()


async def _call(session: ClientSession, tool: str, arguments: dict) -> dict:
    result = await session.call_tool(
        "call_tool", {"name": tool, "arguments": arguments}
    )
    return json.loads(result.content[0].text)


def _session():
    client = create_mcp_http_client(headers={"Authorization": f"Bearer {_token()}"})
    return streamable_http_client(DEFAULT_MCP_URL, http_client=client)


async def gene_rows(gene: str) -> list[dict]:
    async with _session() as (r, w, *_), ClientSession(r, w) as s:
        await s.initialize()
        listed, offset = [], 0
        while True:
            page = await _call(
                s,
                "clinvar_get_variants_by_gene",
                {"gene_symbol": gene, "min_stars": 3, "limit": 100, "offset": offset},
            )
            listed += [v for v in page.get("results", []) if v.get("star_rating") == 3]
            if not page.get("has_more"):
                break
            offset = page["next_offset"]
    rows = []
    for start in range(
        0, len(listed), 500
    ):  # a fresh token per 500 records: large genes outlive one
        async with _session() as (r, w, *_), ClientSession(r, w) as s:
            await s.initialize()
            for v in listed[start : start + 500]:
                record = await _call(
                    s,
                    "clinvar_get_variant",
                    {"identifier": v["vcv_accession"], "response_mode": "standard"},
                )
                rows.append(
                    {
                        "gene_symbol": gene,
                        "vcv": v["vcv_accession"],
                        "variation_id": v["variation_id"],
                        "hgvs": v["name"],
                        "classification": v["classification"],
                        "review_status": v["review_status"],
                        "last_evaluated": record.get("last_evaluated"),
                        "clinvar_release_date": (record.get("_meta") or {}).get(
                            "clinvar_release_date"
                        ),
                    }
                )
    return rows


async def main() -> None:
    out = HERE / "pool.jsonl"
    done = (
        {json.loads(line)["gene_symbol"] for line in out.read_text().splitlines()}
        if out.exists()
        else set()
    )
    for gene in GENES:
        if gene in done:
            continue
        try:
            rows = await gene_rows(gene)
        except Exception as error:  # noqa: BLE001  one gene failing must not lose the others
            print(gene, "FAILED", type(error).__name__)
            continue
        with out.open("a") as handle:
            handle.writelines(json.dumps(row) + "\n" for row in rows)
        print(gene, len(rows), flush=True)
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    print("total", len(rows), "genes", len({r["gene_symbol"] for r in rows}))
    print(
        "by year:", sorted(Counter(str(r["last_evaluated"])[:4] for r in rows).items())
    )
    print(
        "2026 by month:",
        sorted(
            Counter(
                str(r["last_evaluated"])[:7]
                for r in rows
                if str(r["last_evaluated"]).startswith("2026")
            ).items()
        ),
    )


asyncio.run(main())
