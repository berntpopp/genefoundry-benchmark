"""Matched Inspect tasks for the W4 minimum suite (docs/prereg/W4-*).

Every family has three arms with identical prompts: closed book, GeneFoundry and a comparator
server (GFBENCH_COMPETITOR_*). Sealed runs read items from $GFBENCH_W4_SEALED_DIR.
"""

from collections.abc import Callable
from functools import partial

from inspect_ai import Task, task
from inspect_ai.scorer import Scorer

from gfbench.conditions import Condition, build_condition
from gfbench.datasets import load_w4_samples
from gfbench.scorers import riskcalc_match, tier_match, w4_match
from gfbench.tasks.common import GENERATION_CONFIG, protocol_kwargs

_PREFIX = (
    "Answer the research genetics question accurately. Use only the tools made "
    "available in this run. If evidence is unavailable, say so rather than "
    "inventing it."
)
# family -> (suite label, task-specific system sentence, scorer factory)
FAMILIES: dict[str, tuple[str, str, Callable[[], Scorer]]] = {
    "clinvar": (
        "w4_clinvar",
        (
            "Return only one of: pathogenic, likely pathogenic, uncertain significance, "
            "likely benign, benign."
        ),
        tier_match,
    ),
    "riskcalc": (
        "w4_riskcalc",
        "Follow the answer format given in the question.",
        riskcalc_match,
    ),
    **{
        fam: (
            f"w4_{fam}",
            "Follow the answer format given in the question.",
            partial(w4_match, fam),
        )
        for fam in ("blat", "pcr", "hgvs", "liftover")
    },
}


def build_w4_task(family: str, condition: Condition, protocol: str, split: str) -> Task:
    """One W4 family under one tool-access condition."""
    suite, sentence, make_scorer = FAMILIES[family]
    bundle = build_condition(condition)
    system = f"{_PREFIX} {sentence}"
    return Task(
        dataset=load_w4_samples(family, split),
        scorer=make_scorer(),
        metadata={"condition": bundle.metadata["condition"], "suite": suite},
        **protocol_kwargs(protocol, bundle, system, GENERATION_CONFIG),
    )


@task
def w4_clinvar_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-3 ClinVar currency, no tools."""
    return build_w4_task("clinvar", Condition.CLOSED_BOOK, protocol, split)


@task
def w4_clinvar_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-3 ClinVar currency with the GeneFoundry MCP."""
    return build_w4_task("clinvar", Condition.GENEFOUNDRY, protocol, split)


@task
def w4_clinvar_competitor(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-3 ClinVar currency with a comparator server (GFBENCH_COMPETITOR_*)."""
    return build_w4_task("clinvar", Condition.COMPETITOR, protocol, split)


@task
def w4_riskcalc_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-5 risk arithmetic, no tools."""
    return build_w4_task("riskcalc", Condition.CLOSED_BOOK, protocol, split)


@task
def w4_riskcalc_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-5 risk arithmetic with the GeneFoundry MCP."""
    return build_w4_task("riskcalc", Condition.GENEFOUNDRY, protocol, split)


@task
def w4_blat_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-1 BLAT, no tools."""
    return build_w4_task("blat", Condition.CLOSED_BOOK, protocol, split)


@task
def w4_blat_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-1 BLAT, with the GeneFoundry MCP."""
    return build_w4_task("blat", Condition.GENEFOUNDRY, protocol, split)


@task
def w4_blat_competitor(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-1 BLAT, with a comparator server (GFBENCH_COMPETITOR_*)."""
    return build_w4_task("blat", Condition.COMPETITOR, protocol, split)


@task
def w4_pcr_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-1 PCR, no tools."""
    return build_w4_task("pcr", Condition.CLOSED_BOOK, protocol, split)


@task
def w4_pcr_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-1 PCR, with the GeneFoundry MCP."""
    return build_w4_task("pcr", Condition.GENEFOUNDRY, protocol, split)


@task
def w4_pcr_competitor(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-1 PCR, with a comparator server (GFBENCH_COMPETITOR_*)."""
    return build_w4_task("pcr", Condition.COMPETITOR, protocol, split)


@task
def w4_hgvs_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-2 HGVS, no tools."""
    return build_w4_task("hgvs", Condition.CLOSED_BOOK, protocol, split)


@task
def w4_hgvs_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-2 HGVS, with the GeneFoundry MCP."""
    return build_w4_task("hgvs", Condition.GENEFOUNDRY, protocol, split)


@task
def w4_hgvs_competitor(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-2 HGVS, with a comparator server (GFBENCH_COMPETITOR_*)."""
    return build_w4_task("hgvs", Condition.COMPETITOR, protocol, split)


@task
def w4_liftover_closed_book(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-2 liftover, no tools."""
    return build_w4_task("liftover", Condition.CLOSED_BOOK, protocol, split)


@task
def w4_liftover_genefoundry(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-2 liftover, with the GeneFoundry MCP."""
    return build_w4_task("liftover", Condition.GENEFOUNDRY, protocol, split)


@task
def w4_liftover_competitor(protocol: str = "v3", split: str = "dev") -> Task:
    """W4-2 liftover, with a comparator server (GFBENCH_COMPETITOR_*)."""
    return build_w4_task("liftover", Condition.COMPETITOR, protocol, split)
