"""Across-model spread per server and server/model variance shares (bench issue #65).

Reads only results/<split>_<model>/samples.csv (per-sample scores); prints a YAML block of
curated entries `spread.<split>.<suite>` and `variance.<split>.<suite>`. Cell value = mean over
items of the item's mean score over passes; bootstrap = 10,000 resamples of items, shared by
all cells so differences are paired.

Usage: python experiments/2026-11-20-final/spread_variance.py [--servers gf,marrvel_mcp,...]
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

RESULTS = Path(__file__).parent / "results"
MODELS = ["anthropic_claude-haiku-5.5", "openai_gpt-6-luna", "openai_gpt-oss-120b"]
ARM = {
    "gf": "genefoundry",
    "marrvel_mcp": "competitor_marrvel_mcp",
    "tooluniverse": "competitor_tooluniverse",
    "biomcp": "competitor_biomcp",
    "closed": "closed_book",
}
SETS = [
    ("heldout", "rare_core"),
    ("heldout", "genehop_core"),
    ("heldout", "geneturing_core"),
    ("dev", "marrvel_core"),
]
DRAWS = 10_000


def item_means(
    split: str, suite: str, servers: list[str], budget3x: frozenset = frozenset()
) -> tuple[list[str], np.ndarray] | None:
    """Array [items, servers, models] of per-item mean scores; None if a cell is missing.
    Cells (model, server) in `budget3x` are read from results/<split>-budget3x_<model> (#68)."""
    cells: dict[tuple[str, str], dict[str, list[float]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for m in MODELS:
        for r in csv.DictReader(open(RESULTS / f"{split}_{m}" / "samples.csv")):
            if r["split"] == split and r["suite"] == suite and r["score"] != "":
                cells[(r["condition"], m)][r["item"]].append(float(r["score"]))
    for m, s in budget3x:
        if split != "heldout" or suite != "rare_core":
            continue
        cells[(ARM[s], m)] = defaultdict(list)
        for r in csv.DictReader(open(RESULTS / f"{split}-budget3x_{m}" / "samples.csv")):
            if r["condition"] == ARM[s] and r["suite"] == suite and r["score"] != "":
                cells[(ARM[s], m)][r["item"]].append(float(r["score"]))
    keys = [(ARM[s], m) for s in servers for m in MODELS]
    if any(k not in cells for k in keys):
        return None
    items = sorted(set.intersection(*(set(cells[k]) for k in keys)))
    a = np.array(
        [
            [[np.mean(cells[(ARM[s], m)][i]) for m in MODELS] for s in servers]
            for i in items
        ]
    )
    return items, a


def shares(cell: np.ndarray) -> tuple[float, float, float]:
    """Two-way decomposition of a servers x models table of means (no replication)."""
    g = cell.mean()
    ss_s = cell.shape[1] * ((cell.mean(1) - g) ** 2).sum()
    ss_m = cell.shape[0] * ((cell.mean(0) - g) ** 2).sum()
    ss_t = ((cell - g) ** 2).sum()
    if ss_t == 0:
        return 0.0, 0.0, 0.0
    return ss_s / ss_t, ss_m / ss_t, (ss_t - ss_s - ss_m) / ss_t


def ci(x: np.ndarray) -> tuple[float, float]:
    return float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))


def analyse(
    a: np.ndarray, servers: list[str], rng: np.random.Generator
) -> dict[str, float]:
    idx = rng.integers(0, a.shape[0], size=(DRAWS, a.shape[0]))
    boot = a[idx].mean(1)  # [draws, servers, models]
    point = a.mean(0)
    out: dict[str, float] = {"items_n": a.shape[0]}
    rng_pt = point.max(1) - point.min(1)
    rng_bs = boot.max(2) - boot.min(2)
    for k, s in enumerate(servers):
        out[f"{s}_model_range"] = rng_pt[k]
        if s != "gf":
            d = rng_bs[:, k] - rng_bs[:, 0]
            out[f"diff_range_{s}"] = rng_pt[k] - rng_pt[0]
            out[f"diff_range_{s}_lo"], out[f"diff_range_{s}_hi"] = ci(d)
    return out


def variance(
    a: np.ndarray, rng: np.random.Generator, suffix: str = ""
) -> dict[str, float]:
    idx = rng.integers(0, a.shape[0], size=(DRAWS, a.shape[0]))
    boot = np.array([shares(c) for c in a[idx].mean(1)])
    pt = shares(a.mean(0))
    out: dict[str, float] = {}
    for j, name in enumerate(("server_share", "model_share", "interaction_share")):
        out[name + suffix] = pt[j]
        out[f"{name}{suffix}_lo"], out[f"{name}{suffix}_hi"] = ci(boot[:, j])
    out["p_server_gt_model" + suffix] = float((boot[:, 0] > boot[:, 1]).mean())
    # leave one model / one server out: range of the server share (point estimates)
    loo = [shares(np.delete(a.mean(0), k, axis=1))[0] for k in range(a.shape[2])]
    loo += (
        [shares(np.delete(a.mean(0), k, axis=0))[0] for k in range(a.shape[1])]
        if a.shape[1] > 2
        else []
    )
    out[f"server_share{suffix}_loo_min"], out[f"server_share{suffix}_loo_max"] = (
        min(loo),
        max(loo),
    )
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--servers", default="gf,marrvel_mcp,tooluniverse")
    p.add_argument("--budget3x", default="", help="MODEL:SERVER,... cells at 3x limits")
    args = p.parse_args()
    servers = args.servers.split(",")
    b3 = frozenset(tuple(c.split(":")) for c in args.budget3x.split(",") if c)
    rng = np.random.default_rng(20261126)
    src = "experiments/2026-11-20-final/spread_variance.py --servers " + ",".join(
        servers
    )
    if b3:
        src += " --budget3x " + args.budget3x
    for split, suite in SETS:
        if b3 and (split, suite) != ("heldout", "rare_core"):
            continue
        got = item_means(split, suite, servers, b3)
        if got is None:
            continue
        _, a = got
        name = suite.removesuffix("_core").replace("rare", "rare")
        spread = analyse(a, servers, rng)
        var = variance(a, rng)
        with_closed = item_means(split, suite, servers + ["closed"], b3)
        if with_closed:
            var |= variance(with_closed[1], rng, "_with_closed")
        for kind, vals in (("spread", spread), ("variance", var)):
            v = ", ".join(
                f"{k}: {round(x, 4) if isinstance(x, float) else x}"
                for k, x in vals.items()
            )
            print(f"""- id: {kind}.{split}.{name}
  group: mechanism
  split: {split}
  source: "{src}; results/{split}_<model>/samples.csv; bootstrap over items, {DRAWS} draws, seed 20261126"
  caveat: "three panel models (Claude Haiku 5.5, GPT-6 Luna, gpt-oss 120B); cell = mean over items of the item's mean over passes; {"range = max minus min accuracy across models per server; diff_range = other server minus GeneFoundry" if kind == "spread" else "two-way decomposition of the server x model table of cell means (no replication, so the interaction share is the residual); p_server_gt_model = bootstrap share of draws with server share above model share; loo = leave one model or server out, point estimates"}"
  values: {{{v}}}""")


if __name__ == "__main__":
    main()


def test_shares_on_a_synthetic_table() -> None:
    server_only = np.array([[1.0, 1.0], [0.0, 0.0]])
    assert shares(server_only) == (1.0, 0.0, 0.0)
    model_only = server_only.T
    assert shares(model_only) == (0.0, 1.0, 0.0)
    s, m, i = shares(np.array([[1.0, 0.0], [0.0, 1.0]]))
    assert (s, m, round(i, 6)) == (0.0, 0.0, 1.0)
