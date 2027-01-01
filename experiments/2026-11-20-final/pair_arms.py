"""Paired difference of two arms that live in different result folders (Phase A), totals only.

Each arm is DIR:CONDITION[:SPLIT], DIR holding a samples.csv from gfbench.analysis. Item value
= mean score over passes; difference A minus B over the items both arms scored; percentile
bootstrap over items (10,000 draws, seed 20261126). Also prints each arm's calls, tokens,
limit share and failed-call share. Prints one JSON line.

Usage: python experiments/2026-11-20-final/pair_arms.py --suite rare_core A_SPEC B_SPEC
"""

import argparse
import csv
import json
from collections import defaultdict

import numpy as np


def load(spec: str, suite: str) -> tuple[dict[str, float], dict[str, float]]:
    folder, condition, *rest = spec.split(":")
    split = rest[0] if rest else None
    scores: dict[str, list[float]] = defaultdict(list)
    calls = tokens = limits = errors = n = 0.0
    for r in csv.DictReader(open(f"{folder}/samples.csv")):
        if (
            r["suite"] != suite
            or r["condition"] != condition
            or (split and r["split"] != split)
        ):
            continue
        n += 1
        calls += int(r["tool_calls"])
        tokens += int(r["tokens"])
        limits += r["limit"] != ""
        errors += int(r["tool_errors"])
        if r["score"] != "":
            scores[r["item"]].append(float(r["score"]))
    if not n:
        raise SystemExit(f"no samples for {spec} in {suite}")
    effort = {
        "samples_n": int(n),
        "calls": round(calls / n, 1),
        "tokens_k": round(tokens / n / 1000),
        "limit_pct": round(100 * limits / n, 1),
        "failed_calls_pct": round(100 * errors / calls, 1) if calls else 0.0,
    }
    return {i: float(np.mean(v)) for i, v in scores.items()}, effort


def paired(a: dict[str, float], b: dict[str, float]) -> dict[str, float]:
    items = sorted(set(a) & set(b))
    d = np.array([a[i] - b[i] for i in items])
    boot = d[
        np.random.default_rng(20261126).integers(0, len(d), (10_000, len(d)))
    ].mean(1)
    return {
        "n": len(items),
        "a": round(float(np.mean([a[i] for i in items])), 4),
        "b": round(float(np.mean([b[i] for i in items])), 4),
        "diff": round(float(d.mean()), 4),
        "diff_lo": round(float(np.percentile(boot, 2.5)), 4),
        "diff_hi": round(float(np.percentile(boot, 97.5)), 4),
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--suite", required=True)
    p.add_argument("a")
    p.add_argument("b")
    x = p.parse_args()
    (a, ea), (b, eb) = load(x.a, x.suite), load(x.b, x.suite)
    print(
        json.dumps({"a": x.a, "b": x.b, **paired(a, b), "a_effort": ea, "b_effort": eb})
    )


if __name__ == "__main__":
    main()


def test_paired_difference() -> None:
    r = paired({"1": 1.0, "2": 0.0, "3": 1.0}, {"1": 0.0, "2": 0.0, "4": 1.0})
    assert (r["n"], r["a"], r["b"], r["diff"]) == (2, 0.5, 0.0, 0.5)
