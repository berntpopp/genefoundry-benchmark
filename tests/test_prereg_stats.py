"""Known-answer tests for the W4 protocol statistics on synthetic data."""

import math
from collections.abc import Callable

import pytest

from gfbench.prereg_stats import (
    above_floor,
    best_comparator,
    bootstrap_diff,
    cohen_kappa,
    convergence,
    dated_memory,
    every_model,
    flip_rate,
    pooled_convergence,
    ratio_diff,
    tost,
)
from gfbench.scorers import riskcalc_value

ITEMS = [f"i{k:03d}" for k in range(60)]
D = 2000


def scores(fn: Callable[[int], float]) -> dict[str, float]:
    return {i: float(fn(k)) for k, i in enumerate(ITEMS)}


def test_diff_known_answer() -> None:
    out = bootstrap_diff(scores(lambda k: 0), scores(lambda k: 1), draws=D)
    assert (out["delta"], out["lo"], out["hi"], out["p"]) == (1.0, 1.0, 1.0, 0.0)
    half = bootstrap_diff(scores(lambda k: 0), scores(lambda k: k % 2), draws=D)
    assert half["delta"] == 0.5 and half["lo"] < 0.5 < half["hi"]


def test_cluster_bootstrap_is_wider_when_clusters_are_correlated() -> None:
    # ten clusters of six items; the difference is all-or-nothing within a cluster
    clusters = {i: f"g{k // 6}" for k, i in enumerate(ITEMS)}
    a, b = scores(lambda k: 0), scores(lambda k: (k // 6) % 2)
    flat = bootstrap_diff(a, b, draws=D)
    clus = bootstrap_diff(a, b, clusters, draws=D)
    assert clus["n_clusters"] == 10 and flat["delta"] == clus["delta"] == 0.5
    assert clus["hi"] - clus["lo"] > 1.5 * (flat["hi"] - flat["lo"])


def test_tost_uses_90_percent_interval() -> None:
    a = scores(lambda k: k % 2)
    same = tost(a, a, 0.10, draws=D)
    assert same["equivalent"] and same["lo"] == same["hi"] == 0.0
    shifted = tost(a, scores(lambda k: 1), 0.10, draws=D)
    assert not shifted["equivalent"]
    noisy_b = scores(lambda k: (k // 2) % 2)
    ci90 = tost(a, noisy_b, 0.5, draws=D)
    ci95 = bootstrap_diff(a, noisy_b, draws=D)
    assert ci90["hi"] - ci90["lo"] < ci95["hi"] - ci95["lo"]


def test_every_model_rule() -> None:
    assert every_model([{"lo": 0.1}, {"lo": 0.01}])
    assert not every_model([{"lo": 0.1}, {"lo": -0.01}])
    assert not every_model([])


def panel() -> dict[str, dict[str, dict[str, float]]]:
    # GeneFoundry: all three models at 0.8; comparators: models spread out
    gf = {m: scores(lambda k: k % 5 != 0) for m in ("m1", "m2", "m3")}
    spread = {
        "m1": scores(lambda k: k % 5 == 0),
        "m2": scores(lambda k: k % 2),
        "m3": scores(lambda k: k % 5 != 0),
    }
    weak = {m: scores(lambda k: k % 10 == 0) for m in ("m1", "m2", "m3")}
    return {"genefoundry": gf, "competitor_a": spread, "competitor_b": weak}


def test_best_comparator_keeps_labels_apart() -> None:
    assert best_comparator(panel(), ["competitor_a", "competitor_b"]) == "competitor_a"


def test_convergence_known_answer() -> None:
    out = convergence(panel(), "genefoundry", "competitor_a", draws=D)
    assert out["sd_arm"] == 0.0 and out["range_arm"] == 0.0
    assert out["range_ref"] == pytest.approx(0.6)
    assert out["sd_diff"] < 0 and out["sd_hi"] < 0 and out["range_hi"] < 0
    logit = convergence(panel(), "genefoundry", "competitor_a", logit=True, draws=D)
    assert logit["sd_arm"] == 0.0 and logit["sd_hi"] < 0


def test_pooled_convergence_headline() -> None:
    p = panel()
    out = pooled_convergence(
        [(p, "genefoundry", "competitor_a"), (p, "genefoundry", "competitor_a")],
        draws=D,
    )
    assert out["streams"] == 2 and out["sd_diff"] < 0 and out["hi"] < 0


def test_riskcalc_locked_parser() -> None:
    prob = {"answer": 0.3865, "metric": "rel", "tolerance": 0.01}
    assert riskcalc_value('{"answers": ["0.3870"]}', prob) == 1.0
    assert riskcalc_value('```json\n{"answers": ["0.3865"]}\n```', prob) == 1.0
    assert riskcalc_value('{"answers": ["0.40"]}', prob) == 0.0
    for bad in (
        '{"answers": ["38.65%"]}',
        '{"answers": ["63/163"]}',
        '{"answers": ["0.3865", "0.39"]}',
        '{"answers": ["about 0.3865"]}',
    ):
        assert riskcalc_value(bad, prob) == 0.0
    # one rule for every arm: a JSON object inside prose, or the bare submitted string
    assert (
        riskcalc_value('```json\n{"answers": ["0.3865"]}\n```\nThe prior is 2/3.', prob)
        == 1.0
    )
    assert (
        riskcalc_value("0.3865", prob) == 1.0
    )  # tool arm, answer through the submit tool
    assert riskcalc_value("about 0.3865", prob) == 0.0
    assert riskcalc_value("0.3865, 0.39", prob) == 0.0
    assert riskcalc_value("", prob) == 0.0
    lod = {"answer": 0.02, "metric": "abs", "tolerance": 0.05}
    assert riskcalc_value('{"answers": ["-0.02"]}', lod) == 1.0
    assert riskcalc_value('{"answers": ["0.08"]}', lod) == 0.0


def test_best_comparator_reselected_inside_draws() -> None:
    p = panel()
    # competitor_a dominates competitor_b everywhere: the list gives the single-arm answer
    one = convergence(p, "genefoundry", "competitor_a", draws=D)
    both = convergence(p, "genefoundry", ["competitor_b", "competitor_a"], draws=D)
    assert both["ref"] == "competitor_a"
    assert (both["sd_diff"], both["sd_lo"], both["sd_hi"]) == (
        one["sd_diff"],
        one["sd_lo"],
        one["sd_hi"],
    )
    # on items 0-29 competitor_b is best, on 30-59 competitor_a: selection follows the items
    half = {m: scores(lambda k: k < 30) for m in ("m1", "m2", "m3")}
    other = {m: scores(lambda k: k >= 30 and k % 2 == 0) for m in ("m1", "m2", "m3")}
    q = {"genefoundry": p["genefoundry"], "competitor_b": half, "competitor_a": other}
    assert best_comparator(q, ["competitor_a", "competitor_b"], ["m1"], ITEMS[:30]) == (
        "competitor_b"
    )
    assert best_comparator(q, ["competitor_a", "competitor_b"], ["m1"], ITEMS[30:]) == (
        "competitor_a"
    )


def test_logit_is_finite_at_zero_and_one() -> None:
    p = {
        "genefoundry": {m: scores(lambda k: 1) for m in ("m1", "m2")},
        "competitor_a": {"m1": scores(lambda k: 0), "m2": scores(lambda k: 1)},
    }
    out = convergence(p, "genefoundry", "competitor_a", logit=True, draws=D)
    # Haldane-Anscombe: logit(60.5 / 61) - logit(0.5 / 61), SD of two values = gap / sqrt 2
    gap = 2 * math.log(60.5 / 0.5)
    assert out["sd_arm"] == 0.0 and out["sd_ref"] == pytest.approx(gap / math.sqrt(2))


def test_floor_rule_for_comparators() -> None:
    p = panel()
    p["competitor_c"] = {m: scores(lambda k: 0) for m in ("m1", "m2", "m3")}
    assert above_floor(p, ["competitor_a", "competitor_b", "competitor_c"]) == [
        "competitor_a"
    ]


def test_dated_memory_oracles() -> None:
    # 30 pairs: changed item c<k> went old -> new; unchanged partner u<k> has class new
    pairs = [(f"c{k}", f"u{k}", "VUS") for k in range(30)]
    dated = {
        **{f"c{k}": ["VUS"] * 3 for k in range(30)},
        **{f"u{k}": ["LB"] * 3 for k in range(30)},
    }
    current = {i: ["LB"] * 3 for k in range(30) for i in (f"c{k}", f"u{k}")}
    prior = {i: ["VUS"] * 3 for k in range(30) for i in (f"c{k}", f"u{k}")}
    assert dated_memory(pairs, dated, draws=D)["delta"] == 1.0
    assert dated_memory(pairs, current, draws=D)["delta"] == 0.0
    assert dated_memory(pairs, prior, draws=D)["delta"] == 0.0


def test_ratio_diff_is_a_micro_ratio_over_reports() -> None:
    # report r0 has 4 errors, r1 has 1, r2 is a clean control (0 errors, kept, adds nothing)
    closed = {"r0": (1.0, 4.0), "r1": (0.0, 1.0), "r2": (0.0, 0.0)}
    gf = {"r0": (4.0, 4.0), "r1": (1.0, 1.0), "r2": (0.0, 0.0)}
    out = ratio_diff(closed, gf, draws=D)
    assert out["a"] == pytest.approx(0.2) and out["b"] == 1.0
    assert out["delta"] == pytest.approx(0.8) and out["n_clusters"] == 3
    assert out["lo"] <= 0.8 <= out["hi"]


def test_cohen_kappa_known_answer() -> None:
    # dev tag check of W4-4: 11 both lookup, 34 both read, 6 and 2 disagreements -> 0.63
    rule = ["L"] * 11 + ["R"] * 34 + ["R"] * 6 + ["L"] * 2
    tags = ["L"] * 11 + ["R"] * 34 + ["L"] * 6 + ["R"] * 2
    assert cohen_kappa(rule, tags) == pytest.approx(0.631, abs=0.001)
    assert cohen_kappa(["a", "b"], ["a", "b"]) == 1.0
    assert cohen_kappa(["a", "a"], ["a", "a"]) == 1.0


def test_flip_rate() -> None:
    assert flip_rate(scores(lambda k: k % 2), scores(lambda k: (k + 1) % 2)) == 1.0
    assert flip_rate(scores(lambda k: 1), scores(lambda k: k % 4 != 0)) == 0.25
