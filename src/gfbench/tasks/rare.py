"""Matched Inspect tasks for the rare-disease causal-gene suite (Biomni-Eval1)."""

from inspect_ai import Task, task

from gfbench.conditions import Condition, build_condition
from gfbench.datasets import load_rare_samples, rare_symbol_samples
from gfbench.scorers import rare_gene_match, rare_symbol_match
from gfbench.tasks.common import GENERATION_CONFIG, protocol_kwargs, with_skill

_SUITE = "rare_core"
RARE_SYSTEM_MESSAGE = (
    "Answer the research genetics question accurately. Use only the tools made "
    "available in this run. If evidence is unavailable, say so rather than "
    "inventing it. Return only the Ensembl gene ID (ENSG...) of the single causal "
    "gene, chosen from the candidate genes."
)


RARE_SYMBOL_SYSTEM_MESSAGE = RARE_SYSTEM_MESSAGE.replace(
    "the Ensembl gene ID (ENSG...)",
    "the gene symbol, as written in the candidate list,",
)


def build_rare_task(
    condition: Condition, protocol: str = "v1", split: str = "all", ids: str = "ensembl"
) -> Task:
    """Build a rare-disease task for one tool-access condition.

    ids="symbol" renders the candidates as HGNC symbols (suite rare_symbol_core, #69).
    """
    if ids not in ("ensembl", "symbol"):
        raise ValueError(f"unknown ids {ids!r}; expected 'ensembl' or 'symbol'")
    symbol = ids == "symbol"
    bundle = build_condition(condition)
    # the bundle's label, so competitor_<name> and router-mode arms are told apart
    metadata = {
        "condition": bundle.metadata["condition"],
        "suite": "rare_symbol_core" if symbol else _SUITE,
    }
    if "mcp_url" in bundle.metadata:
        metadata["mcp_url"] = bundle.metadata["mcp_url"]
    system, metadata = with_skill(
        RARE_SYMBOL_SYSTEM_MESSAGE if symbol else RARE_SYSTEM_MESSAGE, metadata
    )
    samples = load_rare_samples(split)
    return Task(
        dataset=rare_symbol_samples(samples) if symbol else samples,
        scorer=rare_symbol_match() if symbol else rare_gene_match(),
        metadata=metadata,
        **protocol_kwargs(protocol, bundle, system, GENERATION_CONFIG),
    )


@task
def rare_closed_book(
    protocol: str = "v1", split: str = "all", ids: str = "ensembl"
) -> Task:
    """Evaluate rare-disease causal-gene questions without external tools."""
    return build_rare_task(Condition.CLOSED_BOOK, protocol, split, ids)


@task
def rare_genefoundry(
    protocol: str = "v1", split: str = "all", ids: str = "ensembl"
) -> Task:
    """Evaluate rare-disease causal-gene questions with the GeneFoundry MCP enabled."""
    return build_rare_task(Condition.GENEFOUNDRY, protocol, split, ids)


@task
def rare_competitor(
    protocol: str = "v3", split: str = "all", ids: str = "ensembl"
) -> Task:
    """Evaluate rare-disease questions with a competing MCP server (GFBENCH_COMPETITOR_*)."""
    return build_rare_task(Condition.COMPETITOR, protocol, split, ids)
